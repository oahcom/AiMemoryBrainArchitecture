from __future__ import annotations
import argparse, datetime as dt, json, os, re, subprocess, sys
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from urllib import error as urlerr, parse as urlparse, request as urlreq

REF_RE = re.compile(r"(?i)\b(?P<kw>closes?|fixes?|resolves?|refs?|related[ \t]+issues?(?:\(s\))?)\s*:?[ \t]+(?P<refs>#[1-9][0-9]*(?:[ \t]*,[ \t]*#[1-9][0-9]*|[ \t]+#[1-9][0-9]*)*)")
try:
    from markdown_strip import strip_markdown_blocks
except ModuleNotFoundError:
    from scripts.ci.markdown_strip import strip_markdown_blocks

INLINE_RE = re.compile(r"(`+)(.*?)\1", re.S)
INLINE_ISSUE_NUM_RE = re.compile(r"^#[1-9][0-9]*$")
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
SHA_RE = re.compile(r"^[0-9a-fA-F]{40}$")
ZERO_SHA = "0" * 40
WEBHOOK_COMMIT_CAP = 20
EXEMPTION_LABEL = "no-issue-required"
STAGE_LABELS = {"linked_in_review": "issue-sync:in-review", "integrated_daily_branch": "issue-sync:integrated", "in_release_train": "issue-sync:in-train", "released_to_main": "issue-sync:released", "returned_blocked": "issue-sync:blocked"}
STATUS_LABELS = frozenset(STAGE_LABELS.values())

class ValidationError(ValueError):
    pass

class GitHubAPIError(RuntimeError):
    pass

class ExemptedPR(Exception):
    pass

def _maybe_exempt_trusted_main_sync(
    payload: Mapping[str, object],
    *,
    event_name: str,
    repository: str,
    repo_root: str = ".",
    github_token: str | None = None,
) -> str | None:
    pr = payload.get("pull_request")
    if not isinstance(pr, Mapping):
        return None
    labels = {str(x.get("name", "")) for x in pr.get("labels") or [] if isinstance(x, Mapping)}
    body = str(pr.get("body") or "")
    references = parse_issue_references(body)
    if "no-issue-required" in labels:
        if references:
            raise ValidationError(
                "Conflicting PR-Issue metadata: 'no-issue-required' label cannot be combined with explicit issue reference(s) ("
                + ", ".join(f"#{n}" for n in references)
                + "); remove either the label or the issue reference(s)."
            )
        return None
    if references:
        return None
    try:
        from trusted_main_sync import evaluate_trusted_main_sync
    except ModuleNotFoundError:
        from scripts.ci.trusted_main_sync import evaluate_trusted_main_sync
    decision = evaluate_trusted_main_sync(
        payload,
        event_name=event_name,
        repository=repository,
        repo_root=repo_root,
        github_token=github_token,
    )
    return f"EXEMPTED: {decision.proof_code} ({decision.reason})" if decision.exempt else None

def _issue_error(issue: Mapping[str, object] | None) -> str | None:
    if issue is None:
        return "not found"
    if "pull_request" in issue or issue.get("is_pull_request"):
        return "pull request, not an issue"
    return None if issue.get("state") in ("open", "closed") else "invalid issue state"

def _strip_inline_code_and_html_comments(text: str) -> str:
    """Single-pass lexical scan stripping HTML comments and inline code spans."""
    out: list[str] = []
    n = len(text)
    i = 0
    while i < n:
        if text.startswith("<!--", i):
            end = text.find("-->", i + 4)
            if end == -1:
                break
            i = end + 3
            continue
        if text[i] == "`":
            tick_end = i
            while tick_end < n and text[tick_end] == "`":
                tick_end += 1
            tick_len = tick_end - i
            search = tick_end
            close_start = -1
            while search < n:
                pos = text.find("`", search)
                if pos == -1:
                    break
                run_end = pos
                while run_end < n and text[run_end] == "`":
                    run_end += 1
                if run_end - pos == tick_len:
                    close_start = pos
                    break
                search = run_end
            if close_start != -1:
                inner = text[tick_end:close_start]
                if INLINE_ISSUE_NUM_RE.fullmatch(inner):
                    out.append(inner)
                i = close_start + tick_len
            else:
                out.append(text[i:tick_end])
                i = tick_end
            continue
        out.append(text[i])
        i += 1
    return "".join(out)

def _without_code(body: str) -> str:
    return _strip_inline_code_and_html_comments("\n".join(strip_markdown_blocks(body)))

def parse_issue_reference_details(body: str) -> tuple[tuple[int, bool], ...]:
    if not isinstance(body, str):
        raise TypeError("PR body must be text")
    details: dict[int, bool] = {}
    for match in REF_RE.finditer(_without_code(body)):
        kw = match.group("kw").casefold()
        is_closing = kw not in ("ref", "refs") and not kw.startswith("related")
        for raw in re.findall(r"#([1-9][0-9]*)", match.group("refs")):
            details[int(raw)] = details.get(int(raw), False) or is_closing
    return tuple(details.items())

def parse_issue_references(body: str) -> tuple[int, ...]:
    return tuple(num for num, _ in parse_issue_reference_details(body))

@dataclass(frozen=True)
class LinkValidation:
    valid: bool
    issue_numbers: tuple[int, ...]
    exempt: bool = False
    audit: str = ""

def validate_pr_issue_links(body: str, labels: Iterable[str] = (), resolver: Callable[[int], Mapping[str, object] | None] | None = None) -> LinkValidation:
    nums = parse_issue_references(body)
    if EXEMPTION_LABEL in {str(x).casefold() for x in labels}:
        if nums:
            raise ValidationError(
                "Conflicting PR-Issue metadata: 'no-issue-required' label cannot be combined with explicit issue reference(s) ("
                + ", ".join(f"#{n}" for n in nums)
                + "); remove either the label or the issue reference(s)."
            )
        return LinkValidation(True, (), True, "EXEMPTED: no-issue-required label present; audit trace retained.")
    if not nums:
        raise ValidationError("PR-Issue link required: add 'Closes #123' or 'Refs #123' to the PR body, or obtain the explicit no-issue-required exemption label.")
    if resolver and (bad := [f"#{n} ({err})" for n in nums if (err := _issue_error(resolver(n)))]):
        raise ValidationError("Invalid same-repository issue reference(s): " + ", ".join(bad) + ".")
    return LinkValidation(True, nums, False, "VALID: " + ", ".join(f"#{n}" for n in nums))

@dataclass(frozen=True)
class LifecycleEvent:
    pr_number: int
    issue_numbers: tuple[int, ...]
    stage: str
    branch: str
    commit_sha: str
    pr_url: str
    reason: str = ""
    tags: tuple[str, ...] = ()
    timestamp: dt.datetime | None = None
    closing_issue_numbers: tuple[int, ...] = ()

    def __post_init__(self) -> None:
        if self.stage not in STAGE_LABELS or self.pr_number < 1 or not self.issue_numbers or not self.branch or not self.pr_url.startswith("https://"):
            raise ValueError("valid stage, PR number, linked issues, branch, and HTTPS PR URL required")
        if not SHA_RE.fullmatch(self.commit_sha):
            raise ValueError("commit_sha must be exactly 40 hexadecimal characters")

def render_status_comment(event: LifecycleEvent) -> str:
    stamp = event.timestamp or dt.datetime.now(dt.timezone.utc)
    if stamp.tzinfo is None:
        raise ValueError("timestamp must be timezone-aware")
    iso = stamp.astimezone(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    marker = f"<!-- aimba-issue-sync:pr={event.pr_number}:stage={event.stage}:sha={event.commit_sha[:12].lower()} -->"
    return "\n".join((marker, f"### Release train status: {event.stage}", f"- PR: [#{event.pr_number}]({event.pr_url})", f"- Branch: `{event.branch}`", f"- Commit: `{event.commit_sha.lower()}`", f"- Updated: {iso}", f"- Reason: {event.reason.strip() or 'No additional reason supplied.'}", f"- Tags: {', '.join(sorted(set(event.tags))) or 'none'}"))

class LifecycleSyncEngine:
    def __init__(self, client) -> None:
        self.client = client

    @staticmethod
    def _is_superseded(labels: set[str], stage: str) -> bool:
        return (
            ("issue-sync:released" in labels and stage != "released_to_main")
            or ("issue-sync:integrated" in labels and stage in ("linked_in_review", "in_release_train"))
            or ("issue-sync:in-train" in labels and stage == "linked_in_review")
        )

    def sync(self, event: LifecycleEvent) -> tuple[int, ...]:
        body, target = render_status_comment(event), STAGE_LABELS[event.stage]
        marker = body.splitlines()[0]
        issues = {n: self.client.get_issue(n) for n in event.issue_numbers}
        if bad := [f"#{n}" for n, issue in issues.items() if _issue_error(issue)]:
            raise ValidationError("cannot synchronize missing/non-issue " + ", ".join(bad))
        for n, issue in issues.items():
            labels = set(self.client.list_labels(n))
            if self._is_superseded(labels, event.stage):
                continue
            if target not in labels:
                self.client.add_label(n, target)
            pre_comment_status = set(self.client.list_labels(n)) & STATUS_LABELS
            if self._is_superseded(pre_comment_status, event.stage):
                if target in pre_comment_status:
                    self.client.remove_label(n, target)
                continue
            if not any(marker in c for c in self.client.list_comments(n)):
                self.client.add_comment(n, body)
            after_status = set(self.client.list_labels(n)) & STATUS_LABELS
            if self._is_superseded(after_status, event.stage):
                if target in after_status:
                    self.client.remove_label(n, target)
                continue
            if target in after_status:
                for stale in sorted(after_status - {target}):
                    self.client.remove_label(n, stale)
            if event.stage == "released_to_main" and n in event.closing_issue_numbers and issue.get("state") != "closed":
                self.client.close_issue(n)
        return event.issue_numbers

COMMITS_FALLBACK_MAX_PAGES = 20


class GitHubIssueClient:
    def __init__(self, repository: str, token: str | None = None, api_url: str = "https://api.github.com") -> None:
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
            raise ValueError("repository must be owner/name")
        self.repository, self.token, self.api_url = repository, token, api_url.rstrip("/")

    def _request(self, method: str, path: str, payload=None, ignore: tuple[str, ...] = ()):
        data = json.dumps(payload).encode() if payload is not None else None
        headers = {"Accept": "application/vnd.github+json", "User-Agent": "AiMemoryBrainArchitecture-pr-issue-lifecycle", "X-GitHub-Api-Version": "2022-11-28", **({"Authorization": f"Bearer {self.token}"} if self.token else {}), **({"Content-Type": "application/json"} if data is not None else {})}
        req = urlreq.Request(f"{self.api_url}/repos/{self.repository}{path}", data=data, method=method, headers=headers)
        try:
            with urlreq.urlopen(req, timeout=20) as resp:
                raw = resp.read()
                return json.loads(raw) if raw else None
        except (urlerr.HTTPError, urlerr.URLError, TimeoutError) as exc:
            detail = exc.read().decode("utf-8", "replace") if isinstance(exc, urlerr.HTTPError) and exc.fp else ""
            msg = f"GitHub API {method} {path} failed: {exc} {detail}".strip()
            if ignore and all(s in msg.lower() for s in ignore):
                return None
            raise GitHubAPIError(msg) from exc

    def _all_pages(self, path: str) -> list:
        items, page = [], 1
        while True:
            batch = self._request("GET", f"{path}?per_page=100&page={page}")
            if not isinstance(batch, list):
                raise GitHubAPIError(f"GitHub API returned a non-list for {path}")
            items.extend(batch)
            if len(batch) < 100:
                return items
            page += 1

    def get_issue(self, n: int):
        return self._request("GET", f"/issues/{n}", ignore=("http error 404",))
    def list_labels(self, n: int) -> list[str]:
        return [x["name"] for x in self._all_pages(f"/issues/{n}/labels")]
    def list_comments(self, n: int) -> list[str]:
        return [x.get("body", "") for x in self._all_pages(f"/issues/{n}/comments")]
    def list_comment_records(self, n: int) -> list[dict[str, object]]:
        return [
            {
                "body": x.get("body", ""),
                "author_association": x.get("author_association", ""),
                "user": x.get("user") or {},
            }
            for x in self._all_pages(f"/issues/{n}/comments")
        ]
    def add_comment(self, n: int, body: str) -> None:
        self._request("POST", f"/issues/{n}/comments", {"body": body})
    def add_label(self, n: int, label: str) -> None:
        self._request("POST", "/labels", {"name": label, "color": "ededed", "description": "Managed by PR-Issue lifecycle"}, ignore=("http error 422", "already_exists"))
        self._request("POST", f"/issues/{n}/labels", {"labels": [label]})
    def close_issue(self, n: int) -> None:
        self._request("PATCH", f"/issues/{n}", {"state": "closed"})
    def get_pull_request(self, n: int):
        return self._request("GET", f"/pulls/{n}")
    def pulls_for_commit(self, sha: str):
        return self._all_pages(f"/commits/{sha}/pulls")
    def compare_commits(self, base: str, head: str) -> dict:
        commits, page, status, total_commits = [], 1, "", 0
        while True:
            resp = self._request("GET", f"/compare/{base}...{head}?per_page=100&page={page}")
            if not isinstance(resp, Mapping):
                raise GitHubAPIError(f"GitHub API returned a non-object for /compare/{base}...{head}")
            status = str(resp.get("status", ""))
            total_commits = int(resp.get("total_commits", 0))
            batch = resp.get("commits")
            if not isinstance(batch, list):
                raise GitHubAPIError(f"GitHub API returned non-list commits for /compare/{base}...{head}")
            commits.extend(batch)
            if not batch or len(commits) >= total_commits or len(batch) < 100:
                return {"status": status, "total_commits": total_commits, "commits": commits}
            page += 1
    def list_commits_between(
        self,
        base: str,
        head: str,
        max_pages: int = COMMITS_FALLBACK_MAX_PAGES,
        expected_count: int | None = None,
    ) -> list[str]:
        base_lc, head_lc = base.lower(), head.lower()
        if base_lc == head_lc:
            return []
        parents_map: dict[str, list[str]] = {}
        seen_order: list[str] = []

        def _reachable(start: str) -> tuple[set[str], set[str]]:
            visited: set[str] = set()
            unresolved: set[str] = set()
            stack = [start]
            while stack:
                node = stack.pop()
                if node in visited:
                    continue
                visited.add(node)
                if node not in parents_map:
                    unresolved.add(node)
                    continue
                for parent in parents_map[node]:
                    if parent not in visited:
                        stack.append(parent)
            return visited, unresolved

        def _evaluate() -> tuple[set[str], set[str], set[str]]:
            base_anc, base_unres = _reachable(base_lc)
            head_anc, _ = _reachable(head_lc)
            cand = head_anc - base_anc
            cand_unres = {n for n in cand if n not in parents_map}
            return cand, cand_unres, base_unres

        for page in range(1, max_pages + 1):
            batch = self._request("GET", f"/commits?sha={urlparse.quote(head_lc, safe='')}&per_page=100&page={page}")
            if not isinstance(batch, list):
                raise GitHubAPIError(f"GitHub API returned a non-list for /commits?sha={head_lc}")
            if not batch:
                break
            for item in batch:
                if not isinstance(item, Mapping):
                    raise GitHubAPIError(f"GitHub API returned a non-object commit entry for /commits?sha={head_lc}")
                sha = str(item.get("sha") or "").strip().lower()
                if not SHA_RE.fullmatch(sha):
                    raise GitHubAPIError(f"GitHub API returned malformed commit sha {sha!r} for /commits?sha={head_lc}")
                raw_parents = item.get("parents")
                if not isinstance(raw_parents, list):
                    raise GitHubAPIError(f"GitHub API commit {sha} missing parents list for /commits?sha={head_lc}")
                parent_shas: list[str] = []
                for p in raw_parents:
                    if not isinstance(p, Mapping):
                        raise GitHubAPIError(f"GitHub API commit {sha} has non-object parent entry")
                    p_sha = str(p.get("sha") or "").strip().lower()
                    if not SHA_RE.fullmatch(p_sha):
                        raise GitHubAPIError(f"GitHub API commit {sha} has malformed parent sha {p_sha!r}")
                    parent_shas.append(p_sha)
                if sha not in parents_map:
                    seen_order.append(sha)
                parents_map[sha] = parent_shas
            candidate, cand_unres, base_unres = _evaluate()
            if base_lc in parents_map and not cand_unres:
                if not base_unres or (expected_count is not None and len(candidate) == expected_count):
                    return [s for s in seen_order if s in candidate]
            if len(batch) < 100:
                break
        candidate, cand_unres, base_unres = _evaluate()
        if (
            base_lc in parents_map
            and not cand_unres
            and (expected_count is None or len(candidate) == expected_count)
        ):
            return [s for s in seen_order if s in candidate]
        raise ValidationError(
            f"GitHub /commits fallback could not close frontier from {head_lc} to base {base_lc} "
            f"within {max_pages} pages ({len(candidate)} commits collected, {len(cand_unres)} unclosed, "
            f"base_seen={base_lc in parents_map}, base_unres={len(base_unres)})"
        )
    def remove_label(self, n: int, label: str) -> None:
        self._request("DELETE", f"/issues/{n}/labels/{urlparse.quote(label, safe='')}", ignore=("http error 404",))

def _is_pr_merged(pr: Mapping[str, object]) -> bool:
    return bool(pr.get("merged")) if "merged" in pr else bool(pr.get("merged_at"))

def event_from_payload(payload: Mapping[str, object], stage: str | None = None, reason: str = "", resolver: Callable[[int], Mapping[str, object] | None] | None = None, verified_push_branch: str | None = None) -> LifecycleEvent:
    pr = payload.get("pull_request") or {}
    if not pr:
        raise ValidationError("event does not contain pull_request context")
    labels, body = [x.get("name", "") for x in pr.get("labels") or []], str(pr.get("body") or "")
    checked = validate_pr_issue_links(body, labels, resolver=resolver)
    if checked.exempt:
        raise ExemptedPR(checked.audit)
    closing = tuple(num for num, is_close in parse_issue_reference_details(body) if is_close)
    action, base, merged = str(payload.get("action", "")), str((pr.get("base") or {}).get("ref", "")), _is_pr_merged(pr)
    if stage is None:
        if action == "workflow_dispatch":
            raise ValidationError("workflow_dispatch requires an explicit lifecycle stage")
        if action == "closed" and merged and (base == "main" or base.startswith("release/")):
            stage = "released_to_main" if base == "main" else "integrated_daily_branch"
        elif any(x in labels for x in ("owner-blocked", "release-blocked")) or (action == "closed" and not merged):
            stage = "returned_blocked"
        else:
            stage = "in_release_train" if "release-train" in labels else "linked_in_review"
    else:
        stage = stage.strip()
        if stage not in STAGE_LABELS or (stage in ("released_to_main", "integrated_daily_branch") and not merged):
            raise ValidationError(f"invalid lifecycle stage or unmerged PR: {stage!r}")
        if stage == "released_to_main" and not ((base == "main" or base.startswith("release/")) if verified_push_branch == "main" else base == "main"):
            raise ValidationError(f"released_to_main requires base branch 'main', got {base!r}")
        if stage == "integrated_daily_branch" and (not base.startswith("release/") or (verified_push_branch and base != verified_push_branch)):
            raise ValidationError(f"integrated_daily_branch requires matching 'release/*' base branch, got {base!r}")
    head = pr.get("head") or {}
    return LifecycleEvent(int(pr["number"]), checked.issue_numbers, stage, str(head.get("ref", "unknown")), str(head.get("sha", "")), str(pr.get("html_url", "")), reason or f"GitHub pull_request action: {action or 'workflow_dispatch'}", tuple(labels), closing_issue_numbers=closing)

def require_same_repo_head(payload: Mapping[str, object], repository: str) -> None:
    if not repository or (((payload.get("pull_request") or {}).get("head") or {}).get("repo") or {}).get("full_name") != repository:
        raise ValidationError("pull_request_target rejected: head repository must match GITHUB_REPOSITORY")

def _sync_push(client: GitHubIssueClient, payload: Mapping[str, object], branch: str, reason: str) -> str:
    stage = "released_to_main" if branch == "main" else ("integrated_daily_branch" if branch.startswith("release/") else "")
    if not stage:
        raise ValidationError(f"lifecycle sync is not enabled for pushed branch {branch!r}")
    before = str(payload.get("before") or "").strip().lower()
    after = str(payload.get("after") or (payload.get("head_commit") or {}).get("id") or "").strip().lower()
    if after == ZERO_SHA:
        raise ValidationError(f"cannot synchronize deleted branch {branch!r} (after is zero SHA)")
    if payload.get("forced") is True:
        raise ValidationError(f"force-push on {branch!r} rejected: cannot safely synchronize non-linear history ({before}...{after})")
    if SHA_RE.fullmatch(before) and before != ZERO_SHA and SHA_RE.fullmatch(after) and before != after:
        compared = client.compare_commits(before, after)
        status = str(compared.get("status", ""))
        if status in ("diverged", "behind"):
            raise ValidationError(f"non-fast-forward push ({status}) on {branch!r} for {before}...{after}")
        raw_ids = [str(item.get("sha") or item.get("id") or "") for item in compared.get("commits") or []]
        shas = list(dict.fromkeys(c.lower() for c in raw_ids if SHA_RE.fullmatch(c)))
        total_commits = int(compared.get("total_commits", len(shas)))
        if len(shas) > total_commits:
            raise ValidationError(
                f"GitHub Compare API returned {len(shas)} commits for {before}...{after}, exceeding total_commits={total_commits}"
            )
        if total_commits > len(shas):
            if status == "ahead":
                shas = client.list_commits_between(before, after, expected_count=total_commits)
                if len(shas) != total_commits:
                    raise ValidationError(
                        f"GitHub /commits fallback returned {len(shas)} commits for {before}...{after}, expected total_commits={total_commits}"
                    )
            else:
                raise ValidationError(f"GitHub Compare API truncated commit range for {before}...{after} (status={status!r}): returned {len(shas)} of {total_commits} commits")
    else:
        payload_commits = payload.get("commits") or []
        if len(payload_commits) >= WEBHOOK_COMMIT_CAP:
            raise ValidationError(f"push payload on {branch!r} reached {WEBHOOK_COMMIT_CAP}-commit webhook truncation limit without a valid compare base SHA")
        raw_ids = [str(item.get("id", "")) for item in payload_commits] + [after]
        shas = list(dict.fromkeys(c.lower() for c in raw_ids if SHA_RE.fullmatch(c) and c != ZERO_SHA))
    pushed, prs = set(shas), {}
    for sha in shas:
        for pr in client.pulls_for_commit(sha):
            pr_base = str((pr.get("base") or {}).get("ref", ""))
            base_ok = (pr_base == "main" or pr_base.startswith("release/")) if branch == "main" else (pr_base == branch)
            if _is_pr_merged(pr) and base_ok and str(pr.get("merge_commit_sha") or (pr.get("head") or {}).get("sha") or "").lower() in pushed:
                prs[int(pr["number"])] = pr
    updated, exempted, failures = [], 0, []
    for pr_num, pr in prs.items():
        try:
            updated.extend(LifecycleSyncEngine(client).sync(event_from_payload({"action": "closed", "pull_request": pr}, stage, reason or f"Promoted to {branch}", verified_push_branch=branch)))
        except ExemptedPR as exc:
            exempted += 1
            print(str(exc))
        except (ValidationError, GitHubAPIError) as exc:
            failures.append(f"PR #{pr_num}: {exc}")
    if failures:
        summary = f"{stage} synchronized to {len(set(updated))} Issue(s) ({exempted} exempted) before failing on {len(failures)} PR(s): " + "; ".join(failures)
        raise ValidationError(summary)
    return f"{stage} synchronized to {len(set(updated))} Issue(s) ({exempted} exempted)." if prs else f"No qualifying merged PRs for {branch} push; skipped."

def _run_remediation_gate_in_process(
    payload: Mapping[str, object],
    issue_numbers: tuple[int, ...],
    *,
    index_path: str = "",
    index_ref: str = "",
    repo_root: str = ".",
    base_ref: str = "",
    require_index: bool = False,
    require_evidence: bool = False,
    comments_fetcher: Callable[[int], Sequence[str | Mapping[str, object]]] | None = None,
    pr_fetcher: Callable[[int], Mapping[str, object] | None] | None = None,
    session_provenance_db: str = "",
    require_session_provenance: bool = True,
) -> str | None:
    try:
        from scripts.ci.remediation_net_diff import build_sqlite_session_verifier
        from scripts.ci.same_issue_remediation_gate import (
            RemediationGateError,
            evaluate_same_issue_remediation_gate,
        )
        from scripts.ci.unverified_index import (
            IndexSchemaError,
            load_unverified_index,
            load_unverified_index_from_git_ref,
        )
    except ImportError:
        from remediation_net_diff import build_sqlite_session_verifier  # type: ignore[no-redef]
        from same_issue_remediation_gate import (  # type: ignore[no-redef]
            RemediationGateError,
            evaluate_same_issue_remediation_gate,
        )
        from unverified_index import (  # type: ignore[no-redef]
            IndexSchemaError,
            load_unverified_index,
            load_unverified_index_from_git_ref,
        )

    pr = payload.get("pull_request") or {}
    base = pr.get("base") or {}
    head = pr.get("head") or {}
    base_branch = str(base.get("ref", "")).strip()
    expected_release = base_branch if base_branch.startswith("release/") else None

    idx = None
    try:
        if index_path:
            idx = load_unverified_index(index_path, expected_release_branch=expected_release)
        elif index_ref:
            idx = load_unverified_index_from_git_ref(
                repo_root, index_ref, expected_release_branch=expected_release
            )
    except IndexSchemaError as exc:
        raise ValidationError(f"Unverified index validation failed: {exc}") from exc

    if idx is None:
        if require_index:
            raise ValidationError(
                "Same-Issue Remediation Gate Fail-Closed: unverified-index.json is required but unavailable."
            )
        return None

    pr_base_sha = str(base.get("sha") or "").strip() or None
    pr_head_sha = str(head.get("sha") or "").strip() or None
    resolved_target_ref = base_ref
    if not resolved_target_ref and base_branch:
        candidate_ref = f"origin/{base_branch}"
        chk = subprocess.run(["git", "-C", str(repo_root), "rev-parse", "--verify", "--quiet", candidate_ref], capture_output=True, text=True, check=False)
        resolved_target_ref = candidate_ref if chk.returncode == 0 else (pr_base_sha or candidate_ref)
    evidence_comments: Sequence[str | Mapping[str, object]] = ()
    if require_evidence and comments_fetcher is not None:
        try:
            evidence_comments = tuple(comments_fetcher(int(pr["number"])))
        except (OSError, ValueError, GitHubAPIError) as exc:
            raise ValidationError(
                f"Same-Issue Remediation Gate Fail-Closed: failed to fetch PR comments for evidence verification: {exc}"
            ) from exc
    sess_verifier = build_sqlite_session_verifier(session_provenance_db) if session_provenance_db else None
    pr_issue_cache: dict[int, tuple[int, ...]] = {}

    def _resolve_pr_issues(candidate_pr: int) -> tuple[int, ...]:
        if candidate_pr in pr_issue_cache:
            return pr_issue_cache[candidate_pr]
        assert pr_fetcher is not None
        pr_obj = pr_fetcher(candidate_pr)
        if not isinstance(pr_obj, Mapping):
            raise ValidationError(f"PR #{candidate_pr} metadata unavailable for watermark delta scan")
        combined = f"{pr_obj.get('title') or ''}\n{pr_obj.get('body') or ''}"
        nums = tuple(dict.fromkeys(parse_issue_references(combined)))
        pr_issue_cache[candidate_pr] = nums
        return nums

    try:
        res = evaluate_same_issue_remediation_gate(
            pr_number=int(pr["number"]),
            pr_body=str(pr.get("body") or ""),
            issue_numbers=issue_numbers,
            index=idx,
            repo_root=repo_root if (resolved_target_ref or (pr_base_sha and pr_head_sha)) else None,
            target_ref=resolved_target_ref or None,
            pr_base_sha=pr_base_sha,
            pr_head_sha=pr_head_sha,
            evidence_comments=evidence_comments,
            strip_code_fn=_without_code,
            issue_parser=parse_issue_references,
            require_evidence_on_remediation=require_evidence,
            session_verifier=sess_verifier,
            require_session_verifier=require_session_provenance,
            pr_issue_resolver=_resolve_pr_issues if pr_fetcher is not None else None,
        )
    except RemediationGateError as exc:
        raise ValidationError(str(exc)) from exc
    return res.audit


def _run_remediation_clearance_in_process(
    payload: Mapping[str, object],
    issue_numbers: tuple[int, ...],
    *,
    index_path: str = "",
    index_ref: str = "",
    repo_root: str = ".",
    comments_fetcher: Callable[[int], Sequence[str | Mapping[str, object]]] | None = None,
    session_provenance_db: str = "",
    require_session_provenance: bool = True,
    reverted_prs: Mapping[int, str] | None = None,
) -> dict[str, object]:
    try:
        from scripts.ci.remediation_net_diff import (
            RemediationEvidenceError,
            build_sqlite_session_verifier,
            filter_authorized_comments,
            parse_review_evidence,
        )
        from scripts.ci.same_issue_remediation_gate import (
            RemediationGateError,
            evaluate_remediation_clearance,
        )
        from scripts.ci.unverified_index import (
            IndexSchemaError,
            load_unverified_index,
            load_unverified_index_from_git_ref,
        )
    except ImportError:
        from remediation_net_diff import (  # type: ignore[no-redef]
            RemediationEvidenceError,
            build_sqlite_session_verifier,
            filter_authorized_comments,
            parse_review_evidence,
        )
        from same_issue_remediation_gate import (  # type: ignore[no-redef]
            RemediationGateError,
            evaluate_remediation_clearance,
        )
        from unverified_index import (  # type: ignore[no-redef]
            IndexSchemaError,
            load_unverified_index,
            load_unverified_index_from_git_ref,
        )

    pr = payload.get("pull_request") or {}
    base = pr.get("base") or {}
    head = pr.get("head") or {}
    base_branch = str(base.get("ref", "")).strip()
    expected_release = base_branch if base_branch.startswith("release/") else None
    try:
        if index_path:
            idx = load_unverified_index(index_path, expected_release_branch=expected_release)
        elif index_ref:
            idx = load_unverified_index_from_git_ref(
                repo_root, index_ref, expected_release_branch=expected_release
            )
        else:
            raise ValidationError(
                "Remediation clearance requires --unverified-index or --unverified-index-ref"
            )
    except IndexSchemaError as exc:
        raise ValidationError(f"Unverified index validation failed: {exc}") from exc

    pr_num = int(pr["number"])
    pr_base_sha = str(base.get("sha") or "").strip() or None
    pr_head_sha = str(head.get("sha") or "").strip().lower() or None
    predecessors = tuple(
        e for e in idx.entries if e.pr != pr_num and (set(e.issues) & set(issue_numbers))
    )
    raw_comments_field = pr.get("comments")
    raw_comments: Sequence[str | Mapping[str, object]] = (
        tuple(raw_comments_field)  # type: ignore[arg-type]
        if isinstance(raw_comments_field, (list, tuple))
        else ()
    )
    if not raw_comments and comments_fetcher is not None:
        try:
            raw_comments = tuple(comments_fetcher(pr_num))
        except (OSError, ValueError, GitHubAPIError) as exc:
            raise ValidationError(
                f"Remediation clearance Fail-Closed: failed to fetch PR comments: {exc}"
            ) from exc
    raw_sess_verifier = build_sqlite_session_verifier(session_provenance_db) if session_provenance_db else None
    sess_cache: dict[tuple[str | None, ...], tuple[bool, str]] = {}

    def _cached_sess_verifier(ev: Mapping[str, str], cand_head: str) -> tuple[bool, str]:
        if raw_sess_verifier is None:
            raise RuntimeError("cached session verifier invoked without raw_sess_verifier")
        r1_sha = ev.get("reviewer_1_reply_sha256")
        r2_sha = ev.get("reviewer_2_reply_sha256")
        cache_key = (
            cand_head.strip().lower(),
            str(ev.get("worker_session") or "").strip().lower(),
            str(ev.get("reviewer_1") or "").strip().lower(),
            str(ev.get("reviewer_2") or "").strip().lower(),
            str(ev.get("reviewer_1_reply") or ""),
            str(ev.get("reviewer_2_reply") or ""),
            None if r1_sha is None else str(r1_sha).strip().lower(),
            None if r2_sha is None else str(r2_sha).strip().lower(),
        )
        if cache_key not in sess_cache:
            sess_cache[cache_key] = raw_sess_verifier(ev, cand_head)
        return sess_cache[cache_key]

    sess_verifier = _cached_sess_verifier if raw_sess_verifier is not None else None

    def _sqlite_ssot_verifier(cand_pr: int, cand_head: str) -> tuple[bool, str]:
        if sess_verifier is None:
            return False, "session_provenance_db is required for SQLite SSOT verification"
        auth_comments = filter_authorized_comments(raw_comments)
        if not auth_comments:
            return False, f"PR #{cand_pr} has no authorized AIMBA_REVIEW_EVIDENCE comments"
        last_err = "no AIMBA_REVIEW_EVIDENCE found"
        for c in reversed(auth_comments):
            try:
                ev = parse_review_evidence(c)
                if str(ev.get("head_sha") or "").strip().lower() != cand_head.lower():
                    last_err = f"head_sha mismatch for PR #{cand_pr}"
                    continue
                ok, msg = sess_verifier(ev, cand_head)
                if ok:
                    return True, msg
                last_err = msg
            except RemediationEvidenceError as exc:
                last_err = str(exc)
        return False, last_err

    candidate_pr = {
        "number": pr_num,
        "head_sha": pr_head_sha or "",
        "body": str(pr.get("body") or ""),
        "comments": raw_comments,
    }
    try:
        dec = evaluate_remediation_clearance(
            candidate_pr=candidate_pr,
            unverified_predecessors=predecessors,
            sqlite_verifier=_sqlite_ssot_verifier,
            issue_parser=parse_issue_references,
            strip_code_fn=_without_code,
            repo_root=repo_root if (pr_base_sha and pr_head_sha) else None,
            pr_base_sha=pr_base_sha,
            pr_head_sha=pr_head_sha,
            is_explicit_revert_of=reverted_prs,
            session_verifier=sess_verifier,
            require_session_verifier=require_session_provenance,
        )
    except RemediationGateError as exc:
        raise ValidationError(str(exc)) from exc
    return {
        "pr": pr_num,
        "sqlite_verified": dec.sqlite_verified,
        "cleared_prs": list(dec.cleared_prs),
        "uncleared_reasons": {str(k): v for k, v in dec.uncleared_reasons.items()},
        "remediation_base_sha": dec.remediation_base_sha,
        "net_diff_sha256": dec.net_diff_sha256,
    }

def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for opt, kw in (
        ("--event-path", {"default": os.environ.get("GITHUB_EVENT_PATH")}),
        ("--stage", {}),
        ("--pr-number", {"type": int}),
        ("--reason", {"default": os.environ.get("LIFECYCLE_REASON", "")}),
        ("--validate-only", {"action": "store_true"}),
        ("--evaluate-remediation-clearance", {"action": "store_true"}),
        ("--reverted-pr", {"action": "append", "default": []}),
        ("--repo", {"dest": "repository", "default": os.environ.get("GITHUB_REPOSITORY", "")}),
        ("--unverified-index", {"default": os.environ.get("AIMBA_UNVERIFIED_INDEX_PATH", "")}),
        ("--unverified-index-ref", {"default": os.environ.get("AIMBA_UNVERIFIED_INDEX_REF", "")}),
        ("--repo-root", {"default": "."}),
        ("--base-ref", {"default": os.environ.get("AIMBA_RELEASE_BASE_REF", "")}),
        ("--require-unverified-index", {"action": "store_true"}),
        ("--require-remediation-evidence", {"action": "store_true"}),
        ("--session-provenance-db", {"default": os.environ.get("AIMBA_SESSION_PROVENANCE_DB", "")}),
        ("--require-session-provenance", {"action": "store_true"}),
    ):
        parser.add_argument(opt, **kw)
    if not any("--repo-root" in opt.option_strings for opt in parser._actions):
        parser.add_argument("--repo-root", default=".")
    args = parser.parse_args(argv)
    try:
        if not args.event_path:
            raise ValidationError("GITHUB_EVENT_PATH/--event-path required")
        with open(args.event_path, encoding="utf-8") as fh:
            payload = json.load(fh)
        ev_name = os.environ.get("GITHUB_EVENT_NAME", "")
        trusted_sync_audit = _maybe_exempt_trusted_main_sync(
            payload,
            event_name=ev_name,
            repository=getattr(args, "repository", ""),
            repo_root=getattr(args, "repo_root", "."),
            github_token=os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN"),
        )
        if trusted_sync_audit:
            raise ExemptedPR(trusted_sync_audit)
        if ev_name == "workflow_dispatch" and not (args.stage or "").strip():
            raise ValidationError("workflow_dispatch requires an explicit --stage")
        if ev_name in ("pull_request", "pull_request_target") and not args.validate_only:
            require_same_repo_head(payload, args.repository)
        if args.evaluate_remediation_clearance:
            tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or None
            gh_client = GitHubIssueClient(args.repository, token=tok) if args.repository else None
            ev = event_from_payload(payload, args.stage, args.reason, resolver=gh_client.get_issue if gh_client else None)
            reverted_map: dict[int, str] = {}
            for spec in args.reverted_pr or ():
                if "=" not in spec:
                    raise ValidationError(f"Invalid --reverted-pr value {spec!r}; expected PR=COMMIT_SHA")
                pr_s, sha_s = spec.split("=", 1)
                reverted_map[int(pr_s)] = sha_s.strip().lower()
            clearance = _run_remediation_clearance_in_process(
                payload,
                ev.issue_numbers,
                index_path=args.unverified_index,
                index_ref=args.unverified_index_ref,
                repo_root=args.repo_root,
                comments_fetcher=gh_client.list_comment_records if gh_client else None,
                session_provenance_db=args.session_provenance_db,
                require_session_provenance=True,
                reverted_prs=reverted_map,
            )
            print(json.dumps(clearance, sort_keys=True))
            return 0 if (clearance["sqlite_verified"] and not clearance["uncleared_reasons"]) else 1
        if args.validate_only:
            tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or None
            gh_client = GitHubIssueClient(args.repository, token=tok) if args.repository else None
            ev = event_from_payload(payload, args.stage, args.reason, resolver=gh_client.get_issue if gh_client else None)
            rem_audit = _run_remediation_gate_in_process(
                payload,
                ev.issue_numbers,
                index_path=args.unverified_index,
                index_ref=args.unverified_index_ref,
                repo_root=args.repo_root,
                base_ref=args.base_ref,
                require_index=args.require_unverified_index,
                require_evidence=args.require_remediation_evidence,
                comments_fetcher=gh_client.list_comment_records if gh_client else None,
                pr_fetcher=gh_client.get_pull_request if gh_client else None,
                session_provenance_db=args.session_provenance_db,
                require_session_provenance=(args.require_session_provenance or args.require_remediation_evidence),
            )
            print("PR-Issue validation passed: " + ", ".join(f"#{n}" for n in ev.issue_numbers))
            if rem_audit:
                print(rem_audit)
            return 0
        if not (token := os.environ.get("GITHUB_TOKEN")) or not args.repository:
            raise ValidationError("GITHUB_TOKEN and GITHUB_REPOSITORY required")
        client = GitHubIssueClient(args.repository, token)
        if not payload.get("pull_request") and args.pr_number:
            payload = {"action": "workflow_dispatch", "pull_request": client.get_pull_request(args.pr_number)}
        ref = str(payload.get("ref", ""))
        if (ev_name == "push" or (ev_name not in ("pull_request", "pull_request_target") and "commits" in payload)) and ref.startswith("refs/heads/"):
            print(_sync_push(client, payload, ref.removeprefix("refs/heads/"), args.reason))
            return 0
        ev = event_from_payload(payload, args.stage, args.reason)
        print(f"Lifecycle stage {ev.stage} synchronized to {len(LifecycleSyncEngine(client).sync(ev))} issue(s).")
        return 0
    except ExemptedPR as exc:
        print(str(exc))
        return 0
    except (OSError, ValueError, KeyError, TypeError, GitHubAPIError) as exc:
        print(f"::error::{exc}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
