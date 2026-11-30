---
document_metadata:
  steward: "user-authorized operator (delegated by account owner)"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-424/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Records the composite task input supplied for AID-2026-424; it is a concatenation of retained instruction files, not a byte-for-byte chat transcript."
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Recorded task input for AID-2026-424 Stage-0 work-item identity consistency work"
    canonical_scope_id: "ai-development/aid-2026-424-prompt-snapshot"
    canonical_scope_keywords:
      - "prompt"
      - "stage-0"
      - "work-item-identity"
      - "claim"
      - "uniqueness"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

<!-- prompt-snapshot: concatenation of three executed task-bearing instruction files; not a single-message transcript -->
<!-- snapshot-scope: includes the task-bearing instruction files listed below; payload-only preceding shards of 122b are intentionally excluded -->
<!-- source 1/3: 122a-claim-id.md -->
<!-- source-bytes: 20910 -->
<!-- source-sha256: 498f7041ed8c4a345c01cfb0d5b71294c3877a99d9768bf8eaac7a6f23944dfb -->
<!-- source-reply: reply-6b0b9a72-143801.md -->

<!-- source 2/3: 122b-4.md -->
<!-- source-bytes: 12479 -->
<!-- source-sha256: ea966d73b77cd1684b88eb3232bf476d342b96d6e6c843f3acdd058e3fe95dd3 -->
<!-- source-reply: reply-6b0b9a72-145622.md -->
<!-- source-note: the first three 122b shards were payload-only and are not represented as independent task instructions in this snapshot -->

<!-- source 3/3: 122c-2.md -->
<!-- source-bytes: 14923 -->
<!-- source-sha256: b4a8bb25fef6970c5a410bd06fc22dfb59cda2e5186088c54864222f8dc47a91 -->
<!-- source-reply: reply-6b0d1ce0-145553.md -->

<!-- snapshot-integrity: calculate prompt-v1.md SHA-256, byte count, and Git blob SHA from the final concatenated file; source-file hashes above identify the inputs, not the concatenated output -->
<!-- executed-prompt-provenance: NOT_VERIFIED -->
# 122a — AID-2026-424 第 1/3 个文件：`scripts/ci/claim_work_item_id.py` 全文

规则：顶层 `work_item_id` / `aid` 行为不变；嵌套 `work_item.proposed_id` 仅当 `work_item.identifier_status == "coordinator_verified_unique_see_identifier_evidence"` 时算有效身份；缺失或错误状态时不得静默采信，走既有拒绝路径。不得改 `check_work_item_claims.py`。

缺陷：`DECLARED_ID_RE` 只匹配行首 `work_item_id:`，扫不到嵌套 `work_item.proposed_id`；非 canonical 路径下会放行重复 id。

请输出：
1. 完整替换文本（注明替换哪个常量/函数，或插入位置），可直接落盘。
2. 该文件对应的测试函数完整源码（新增或替换），覆盖：合法 STAGE_0 嵌套被识别；缺 `identifier_status` 时不采信；状态值错误时不采信；普通扁平 manifest 行为不变。
3. 改动后该脚本在本仓库 `HEAD` 上的预期结果（exit code + 关键计数）。

## 全文

```python
#!/usr/bin/env python3
"""Claim a work-item id by creating a create-only git ref.

The only atomic step is the ``POST /git/refs`` on
``refs/heads/aid-claims/<AID>``. GitHub answers ``201`` to exactly one creator
of a given ref name; every later creator gets ``409`` or ``422``. Nothing else
in this tool decides ownership: the candidate commit, the upload and the pull
request all sit outside the critical section.

Execution order (p76 section 1):
  1. validate the id, the authenticated caller identity and the request context;
  2. publish the candidate commit that carries the claim record;
  3. create the claim ref with a create-only POST;
  4. only a ``201`` prints ``CLAIMED``;
  5. ``409``/``422`` prints ``ALREADY_CLAIMED`` after reading the existing ref,
     and never rewrites, overwrites or deletes it;
  6. delete the candidate ref; a failed cleanup is candidate litter only.

Exit codes: 0 CLAIMED, 3 ALREADY_CLAIMED, 4 ID_ALREADY_PRESENT_IN_BASE_TREE,
2 ERROR (nothing was decided).
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import secrets
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

AID_RE = re.compile(r"AID-[0-9]{4}-[0-9]{3}\Z")
CLAIM_REF_PREFIX = "refs/heads/aid-claims/"
CANDIDATE_REF_PREFIX = "refs/heads/aid-claim-candidates/"
RECORD_PATH_TEMPLATE = "scripts/ci/aid-claims/records/{work_item_id}.yaml"
KNOWN_STATUSES = frozenset({"CLAIMED", "MERGED", "ABANDONED", "EXPIRED"})
EXIT_CLAIMED = 0
EXIT_ERROR = 2
EXIT_ALREADY_CLAIMED = 3


class ApiError(RuntimeError):
    """The API could not answer; no verdict may be reported."""


class IdAlreadyPresentInTree(RuntimeError):
    """The id is already occupied by the authoritative tree.

    Raised before any candidate commit, candidate ref or claim ref exists, so a
    rejected request leaves no trace on the server.
    """


EXIT_ID_ALREADY_PRESENT_IN_TREE = 4
TREE_MANIFEST_ROOT = "14-ai-development/work-items"
TREE_INDEX_PATH = f"{TREE_MANIFEST_ROOT}/INDEX.md"
TREE_MANIFEST_RE = re.compile(
    rf"^{TREE_MANIFEST_ROOT}/AID-[0-9]{{4}}-[0-9]{{3}}/manifest\.ya?ml$"
)
DECLARED_ID_RE = re.compile(r"^work_item_id:\s*[\"']?(AID-[0-9]{4}-[0-9]{3})[\"']?\s*$", re.M)
INDEX_ID_RE = re.compile(
    r"\[(AID-[0-9]{4}-[0-9]{3})\]\((AID-[0-9]{4}-[0-9]{3})/manifest\.ya?ml\)"
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def rfc3339(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def manifest_path_for(work_item_id: str) -> str:
    return f"14-ai-development/work-items/{work_item_id}/manifest.yaml"


def validate_request(
    work_item_id: str,
    manifest_path: str,
    issue_number: int | None,
    source_branch: str,
    expires_days: int,
    principal: str,
    declared_principal: str | None,
) -> list[str]:
    """Step 1. Return the list of context problems; empty means valid."""
    problems: list[str] = []
    if not AID_RE.match(work_item_id):
        problems.append(f"work_item_id {work_item_id!r} is not AID-YYYY-NNN")
    if manifest_path != manifest_path_for(work_item_id):
        problems.append(
            f"manifest_path {manifest_path!r} must be "
            f"{manifest_path_for(work_item_id)!r} for {work_item_id}"
        )
    if issue_number is not None and issue_number <= 0:
        problems.append(f"issue_number {issue_number!r} is not a positive integer")
    if not source_branch.strip():
        problems.append("source_branch is empty")
    if expires_days <= 0:
        problems.append(f"expires_days {expires_days!r} is not positive")
    if not principal:
        problems.append("the authenticated caller identity is empty")
    if declared_principal is not None and declared_principal != principal:
        problems.append(
            f"--principal {declared_principal!r} disagrees with the "
            f"authenticated identity {principal!r}; the caller's own claim "
            "about who it is is not evidence"
        )
    return problems


def render_record(
    *,
    work_item_id: str,
    principal: str,
    actor: str,
    issue_number: int | None,
    source_branch: str,
    created_at: datetime,
    expires_at: datetime,
    nonce: str,
    manifest_path: str,
) -> str:
    """The immutable claim record. Deterministic for a given nonce and clock."""
    issue = "null" if issue_number is None else str(issue_number)
    return (
        "schema_version: 1\n"
        f"work_item_id: {work_item_id}\n"
        "status: CLAIMED\n"
        "\n"
        "claim:\n"
        f"  principal: {principal}\n"
        f"  actor: {actor}\n"
        f"  issue_number: {issue}\n"
        "  pull_request_number: null\n"
        f"  source_branch: {source_branch}\n"
        f'  created_at: "{rfc3339(created_at)}"\n'
        f'  expires_at: "{rfc3339(expires_at)}"\n'
        f'  nonce: "{nonce}"\n'
        "\n"
        "target:\n"
        f"  manifest_path: {manifest_path}\n"
        "\n"
        "provenance:\n"
        "  kind: live_claim\n"
        "  claim_commit: SELF\n"
        "  claim_commit_derivation: ref_object_sha\n"
    )


def classify_create(status: int) -> str:
    if status == 201:
        return "CLAIMED"
    if status in (409, 422):
        return "ALREADY_CLAIMED"
    raise ApiError(f"unexpected create-ref status {status}: no occupancy verdict")


class GitHub:
    """Minimal REST client. The only place that talks to the network."""

    def __init__(self, api_url: str, repository: str, token: str) -> None:
        self.api_url = api_url.rstrip("/")
        self.repository = repository
        self.token = token

    def call(self, method: str, path: str, body: dict | None = None) -> tuple[int, object]:
        url = self.api_url + path
        data = None if body is None else json.dumps(body).encode("utf-8")
        request = urllib.request.Request(url, data=data, method=method)
        request.add_header("Accept", "application/vnd.github+json")
        request.add_header("X-GitHub-Api-Version", "2022-11-28")
        request.add_header("Authorization", f"Bearer {self.token}")
        if data is not None:
            request.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                payload = response.read()
                return response.status, (json.loads(payload) if payload else None)
        except urllib.error.HTTPError as exc:
            payload = exc.read()
            try:
                parsed = json.loads(payload) if payload else None
            except json.JSONDecodeError:
                parsed = payload.decode("utf-8", "replace")
            return exc.code, parsed
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise ApiError(f"{method} {path}: {type(exc).__name__}: {exc}") from exc

    def repo_path(self, suffix: str) -> str:
        return f"/repos/{self.repository}{suffix}"


def resolve_base_commit(api, base_ref: str) -> str:
    status, data = api.call("GET", api.repo_path(f"/git/ref/heads/{base_ref}"))
    if status != 200 or not isinstance(data, dict):
        raise ApiError(f"cannot resolve base ref {base_ref}: HTTP {status}")
    return data["object"]["sha"]


def base_tree_entries(api, base_sha: str) -> dict[str, str]:
    """Every blob path in the base commit's tree, or an error.

    A truncated listing is not a partial answer: it is an unreadable tree, and
    the claim must not proceed on it.
    """
    status, commit = api.call("GET", api.repo_path(f"/git/commits/{base_sha}"))
    if status != 200 or not isinstance(commit, dict):
        raise ApiError(f"cannot read base commit {base_sha}: HTTP {status}")
    tree_sha = commit["tree"]["sha"]
    status, data = api.call("GET", api.repo_path(f"/git/trees/{tree_sha}?recursive=1"))
    if status != 200 or not isinstance(data, dict):
        raise ApiError(f"cannot read base tree {tree_sha}: HTTP {status}")
    if data.get("truncated"):
        raise ApiError(
            f"base tree {tree_sha} listing is truncated; the tree cannot be "
            "inspected completely, so no occupancy verdict is possible"
        )
    entries: dict[str, str] = {}
    for item in data.get("tree", []):
        if item.get("type") == "blob":
            entries[item["path"]] = item["sha"]
    return entries


def _blob_text(api, blob_sha: str) -> str:
    status, data = api.call("GET", api.repo_path(f"/git/blobs/{blob_sha}"))
    if status != 200 or not isinstance(data, dict):
        raise ApiError(f"cannot read blob {blob_sha}: HTTP {status}")
    try:
        return base64.b64decode(data.get("content", "")).decode("utf-8", "replace")
    except (ValueError, UnicodeDecodeError) as exc:
        raise ApiError(f"cannot decode blob {blob_sha}: {exc}") from exc


def check_id_absent_from_tree(api, *, base_sha: str, work_item_id: str) -> None:
    """Refuse an id the authoritative tree already owns.

    Three independent signals, any one of which is enough: the canonical
    manifest path exists, some manifest declares the id (even under a different
    directory), or INDEX already registers it.
    """
    entries = base_tree_entries(api, base_sha)

    canonical = f"{TREE_MANIFEST_ROOT}/{work_item_id}/manifest.yaml"
    if canonical in entries:
        raise IdAlreadyPresentInTree(
            f"ID_ALREADY_PRESENT_IN_BASE_TREE: {work_item_id} "
            f"(canonical manifest {canonical} exists at base {base_sha})"
        )

    manifests = sorted(path for path in entries if TREE_MANIFEST_RE.match(path))

    def declared_id(path: str) -> tuple[str, str | None]:
        match = DECLARED_ID_RE.search(_blob_text(api, entries[path]))
        return path, (match.group(1) if match else None)

    if manifests:
        with ThreadPoolExecutor(max_workers=8) as pool:
            for path, declared in pool.map(declared_id, manifests):
                if declared == work_item_id:
                    raise IdAlreadyPresentInTree(
                        f"ID_ALREADY_PRESENT_IN_BASE_TREE: {work_item_id} "
                        f"(declared by {path} at base {base_sha})"
                    )

    index_sha = entries.get(TREE_INDEX_PATH)
    if index_sha is not None:
        registered = {
            match.group(1) for match in INDEX_ID_RE.finditer(_blob_text(api, index_sha))
        }
        if work_item_id in registered:
            raise IdAlreadyPresentInTree(
                f"ID_ALREADY_PRESENT_IN_BASE_TREE: {work_item_id} "
                f"(registered in {TREE_INDEX_PATH} at base {base_sha})"
            )


def publish_candidate(api, *, base_sha: str, record_path: str, record_text: str, message: str) -> str:
    """Step 2: build the commit and make its objects exist on GitHub."""
    status, base_commit = api.call("GET", api.repo_path(f"/git/commits/{base_sha}"))
    if status != 200:
        raise ApiError(f"cannot read base commit {base_sha}: HTTP {status}")
    base_tree = base_commit["tree"]["sha"]

    status, blob = api.call(
        "POST",
        api.repo_path("/git/blobs"),
        {"content": record_text, "encoding": "utf-8"},
    )
    if status != 201:
        raise ApiError(f"cannot create claim blob: HTTP {status} {blob}")

    status, tree = api.call(
        "POST",
        api.repo_path("/git/trees"),
        {
            "base_tree": base_tree,
            "tree": [
                {"path": record_path, "mode": "100644", "type": "blob", "sha": blob["sha"]}
            ],
        },
    )
    if status != 201:
        raise ApiError(f"cannot create claim tree: HTTP {status} {tree}")

    status, commit = api.call(
        "POST",
        api.repo_path("/git/commits"),
        {"message": message, "tree": tree["sha"], "parents": [base_sha]},
    )
    if status != 201:
        raise ApiError(f"cannot create claim commit: HTTP {status} {commit}")
    return commit["sha"]


def read_existing_claim(api, claim_ref: str) -> dict:
    """Step 5: read-only inspection of the ref that beat us."""
    suffix = claim_ref[len("refs/heads/") :]
    status, data = api.call("GET", api.repo_path(f"/git/ref/heads/{suffix}"))
    if status != 200 or not isinstance(data, dict):
        return {"ref": claim_ref, "sha": None, "readable": False}
    return {"ref": claim_ref, "sha": data["object"]["sha"], "readable": True}


def claim(
    api,
    *,
    work_item_id: str,
    manifest_path: str,
    issue_number: int | None,
    source_branch: str,
    expires_days: int,
    base_ref: str,
    declared_principal: str | None = None,
    nonce: str | None = None,
    keep_candidate: bool = False,
    now: datetime | None = None,
) -> tuple[int, dict]:
    """Run the six steps. Returns (exit_code, report)."""
    status, user = api.call("GET", "/user")
    if status != 200 or not isinstance(user, dict):
        raise ApiError(f"cannot authenticate the caller: HTTP {status}")
    principal = user.get("login")
    if not principal:
        raise ApiError("authenticated user payload carries no login")

    problems = validate_request(
        work_item_id,
        manifest_path,
        issue_number,
        source_branch,
        expires_days,
        principal,
        declared_principal,
    )
    if problems:
        return EXIT_ERROR, {"result": "ERROR", "problems": problems}

    created_at = now or utc_now()
    expires_at = created_at + timedelta(days=expires_days)
    nonce = nonce or secrets.token_hex(16)
    record_text = render_record(
        work_item_id=work_item_id,
        principal=principal,
        actor=principal,
        issue_number=issue_number,
        source_branch=source_branch,
        created_at=created_at,
        expires_at=expires_at,
        nonce=nonce,
        manifest_path=manifest_path,
    )
    record_path = RECORD_PATH_TEMPLATE.format(work_item_id=work_item_id)
    claim_ref = CLAIM_REF_PREFIX + work_item_id
    candidate_ref = CANDIDATE_REF_PREFIX + f"{work_item_id}-{nonce[:12]}"

    base_sha = resolve_base_commit(api, base_ref)

    # Tree preflight: an id the authoritative tree already owns can never be
    # claimed, no matter how many create-only requests race for it. This runs
    # before any blob, tree, commit or candidate ref exists.
    try:
        check_id_absent_from_tree(api, base_sha=base_sha, work_item_id=work_item_id)
    except IdAlreadyPresentInTree as exc:
        return EXIT_ID_ALREADY_PRESENT_IN_TREE, {
            "result": "ID_ALREADY_PRESENT_IN_BASE_TREE",
            "work_item_id": work_item_id,
            "base_ref": base_ref,
            "base_sha": base_sha,
            "reason": str(exc),
        }

    candidate_sha = publish_candidate(
        api,
        base_sha=base_sha,
        record_path=record_path,
        record_text=record_text,
        message=f"claim({work_item_id}): create-only claim record",
    )
    status, created = api.call(
        "POST",
        api.repo_path("/git/refs"),
        {"ref": candidate_ref, "sha": candidate_sha},
    )
    if status != 201:
        raise ApiError(f"cannot publish candidate ref {candidate_ref}: HTTP {status} {created}")

    # ---- critical section: exactly one request may create this ref name ----
    create_status, create_body = api.call(
        "POST",
        api.repo_path("/git/refs"),
        {"ref": claim_ref, "sha": candidate_sha},
    )
    verdict = classify_create(create_status)

    report = {
        "work_item_id": work_item_id,
        "claim_ref": claim_ref,
        "candidate_ref": candidate_ref,
        "candidate_sha": candidate_sha,
        "create_status": create_status,
        "record": record_text,
    }

    if verdict == "CLAIMED":
        report.update(
            result="CLAIMED",
            claim_commit=create_body.get("object", {}).get("sha", candidate_sha),
            principal=principal,
            expires_at=rfc3339(expires_at),
        )
        code = EXIT_CLAIMED
    else:
        existing = read_existing_claim(api, claim_ref)
        report.update(
            result="ALREADY_CLAIMED",
            existing=existing,
            create_error=create_body,
        )
        code = EXIT_ALREADY_CLAIMED

    if not keep_candidate:
        cleanup_status, _ = api.call(
            "DELETE", api.repo_path(f"/git/refs/{candidate_ref[len('refs/'):]}")
        )
        report["candidate_cleanup_status"] = cleanup_status
        if cleanup_status not in (204, 200, 404):
            report["candidate_cleanup_warning"] = (
                "candidate ref was not deleted; candidate litter only, the claim "
                "ref is unaffected"
            )
    return code, report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("claim", help="claim one work-item id")
    p.add_argument("--work-item-id", required=True)
    p.add_argument("--manifest-path")
    p.add_argument("--issue", type=int, default=None)
    p.add_argument("--source-branch", default="")
    p.add_argument("--expires-days", type=int, default=14)
    p.add_argument("--base-ref", default="main")
    p.add_argument("--principal", default=None, help="only accepted if it matches the token")
    p.add_argument("--nonce", default=None)
    p.add_argument("--keep-candidate", action="store_true")
    p.add_argument("--repository", default=os.environ.get("GITHUB_REPOSITORY", ""))
    p.add_argument("--api-url", default=os.environ.get("GITHUB_API_URL", "https://api.github.com"))
    p.add_argument("--token-env", default="GITHUB_TOKEN")
    p.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    token = os.environ.get(args.token_env) or os.environ.get("GH_TOKEN") or ""
    if not token:
        print(f"ERROR: no token in ${args.token_env} or $GH_TOKEN", file=sys.stderr)
        return EXIT_ERROR
    if not args.repository:
        print("ERROR: --repository or $GITHUB_REPOSITORY is required", file=sys.stderr)
        return EXIT_ERROR

    manifest_path = args.manifest_path or manifest_path_for(args.work_item_id)
    api = GitHub(args.api_url, args.repository, token)
    try:
        code, report = claim(
            api,
            work_item_id=args.work_item_id,
            manifest_path=manifest_path,
            issue_number=args.issue,
            source_branch=args.source_branch,
            expires_days=args.expires_days,
            base_ref=args.base_ref,
            declared_principal=args.principal,
            nonce=args.nonce,
            keep_candidate=args.keep_candidate,
        )
    except ApiError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return EXIT_ERROR

    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print(f"{report['result']} {report.get('work_item_id', args.work_item_id)}")
        print(f"claim_ref: {report.get('claim_ref')}")
        print(f"create_status: {report.get('create_status')}")
        if report["result"] == "CLAIMED":
            print(f"claim_commit: {report['claim_commit']}")
            print(f"expires_at: {report['expires_at']}")
        elif report["result"] == "ID_ALREADY_PRESENT_IN_BASE_TREE":
            print(f"base_sha: {report.get('base_sha')}")
            print(f"reason: {report.get('reason')}")
            print("no candidate ref, claim ref or claim commit was created")
        else:
            existing = report.get("existing", {})
            print(f"existing_ref_sha: {existing.get('sha')}")
            print("the existing claim ref was not modified")
        if report.get("problems"):
            for problem in report["problems"]:
                print(f"problem: {problem}")
    return code


if __name__ == "__main__":
    sys.exit(main())

```
# 122b-4/4 — AID-2026-424：`scripts/ci/check_work_item_manifest_schema.py` 全文分片

这是同一个文件（共 4 个分片）的第 4 片，紧接着上一片，中间没有省略、没有重排、没有做任何修改。
文件总行数 1466。

**这是最后一片。** 收到后按本片末尾的任务要求输出完整可落盘源码。

```python
def run_legacy(args: argparse.Namespace) -> int:
    paths = sorted(args.root.glob(GLOB))
    if not paths:
        print(f"ERROR: no manifests found: {args.root / GLOB}", file=sys.stderr)
        return 2
    try:
        tree_paths = git_tree_paths(args.root, args.tree)
    except GitOutputDecodeError as exc:
        print(
            "ERROR: git output decode failed: "
            f"stream={exc.stream} encoding=utf-8 offset={exc.error.start}",
            file=sys.stderr,
        )
        return 2
    except (OSError, GitCommandError) as exc:
        print(f"ERROR: cannot enumerate git tree {args.tree}: {exc}", file=sys.stderr)
        return 2

    baseline = None
    baseline_tree = None
    baseline_paths: set[str] = set()
    baseline_errors: dict[str, set[str]] = {}
    if args.baseline:
        try:
            baseline = json.loads(args.baseline.read_text(encoding="utf-8"))
            baseline_tree = baseline["baseline_tree"]
            baseline_paths = git_tree_paths(args.root, baseline_tree)
            manifest_paths = discover_manifest_paths(baseline_paths)
            for rel in manifest_paths:
                try:
                    baseline_errors[rel] = set(
                        validate_text(
                            git_show(args.root, baseline_tree, rel), rel, baseline_paths,
                        )
                    )
                except (OSError, GitCommandError, GitOutputDecodeError):
                    baseline_errors[rel] = {"baseline manifest could not be read"}
        except (
            OSError, UnicodeError, ValueError, KeyError,
            GitCommandError, GitOutputDecodeError,
        ) as exc:
            print(f"ERROR: cannot load baseline: {exc}", file=sys.stderr)
            return 2

    if args.batch_report:
        if baseline is None:
            print("ERROR: --batch-report requires --baseline", file=sys.stderr)
            return 2
        try:
            cohort_tree = baseline["cohort_tree"]
            cohort_paths = discover_manifest_paths(git_tree_paths(args.root, cohort_tree))
            if len(cohort_paths) != 83:
                raise ValueError(
                    f"expected 83 cohort manifests, found {len(cohort_paths)}"
                )
            print("AC4 migration batch comparison (baseline tree -> current tree):")
            for batch_no, start in enumerate((0, 21, 42, 63), start=1):
                batch_size = 21 if batch_no < 4 else 20
                batch = cohort_paths[start:start + batch_size]
                before_bad, after_bad = [], []
                for rel in batch:
                    before_errors = validate_text(
                        git_show(args.root, baseline_tree, rel), rel, baseline_paths,
                    )
                    after_errors = validate(args.root / rel, tree_paths)
                    if any(is_ac4(error) for error in before_errors):
                        before_bad.append(rel)
                    if any(is_ac4(error) for error in after_errors):
                        after_bad.append(rel)
                print(
                    f"  batch {batch_no}/4: total={len(batch)} "
                    f"before_AC4_violations={len(before_bad)} "
                    f"after_AC4_violations={len(after_bad)} "
                    f"resolved={len(before_bad) - len(after_bad)}"
                )
                for rel in before_bad:
                    print(f"    BEFORE {rel}: missing/invalid documentation reference")
                for rel in after_bad:
                    print(f"    AFTER  {rel}: AC4 documentation violation remains")
        except (
            KeyError, ValueError, OSError, GitCommandError, GitOutputDecodeError,
        ) as exc:
            print(f"ERROR: cannot produce batch report: {exc}", file=sys.stderr)
            return 2

    compliant, ac4, other, regressions = [], [], [], []
    for path in paths:
        rel = path.relative_to(args.root).as_posix()
        errors = validate(path, tree_paths)
        if not errors:
            compliant.append(rel)
        ac4_errors = [error for error in errors if is_ac4(error)]
        other_errors = [error for error in errors if not is_ac4(error)]
        if ac4_errors:
            ac4.append((rel, ac4_errors))
        if other_errors:
            other.append((rel, other_errors))
        old = baseline_errors.get(rel, set()) if baseline_tree else set()
        for error in errors:
            if error not in old:
                regressions.append((rel, error))

    print(f"Manifest schema v2: total={len(paths)} compliant={len(compliant)}")
    print(f"AC4 violations: {len(ac4)} manifest(s)")
    for rel, errors in ac4:
        print(f"  {rel}")
        for error in errors:
            print(f"    - {error}")
    print(f"Other schema violations: {len(other)} manifest(s)")
    for rel, errors in other:
        print(f"  {rel}")
        for error in errors:
            print(f"    - {error}")
    print(f"Legacy ratchet new regressions: {len(regressions)}")
    for rel, error in regressions:
        print(f"  {rel}: {error}")
    if baseline_tree:
        print(f"Legacy ratchet baseline tree: {baseline_tree}")
        print("Legacy ratchet is not repository-wide conformance.")
    print("Read-only: no manifest or repository file is modified.")
    return 1 if regressions else 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument(
        "--tree", default="HEAD",
        help="Git tree-ish used for manifest content and path checks",
    )
    parser.add_argument("--baseline", type=Path, help="legacy compatibility baseline JSON")
    parser.add_argument("--batch-report", action="store_true")
    parser.add_argument("--all-manifests", action="store_true")
    parser.add_argument("--schema-driven", action="store_true")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--report", action="store_true")

    parser.add_argument("--legacy-baseline", type=Path)
    parser.add_argument("--legacy-cohort", type=Path)
    parser.add_argument("--legacy-ledger", type=Path)
    parser.add_argument("--generate-ledger", type=Path, nargs="?", const=Path(DEFAULT_LEDGER))
    parser.add_argument("--report-output", type=Path)

    args = parser.parse_args()
    new_mode = any((
        args.legacy_baseline, args.legacy_cohort, args.legacy_ledger,
        args.generate_ledger, args.report_output,
    ))
    if new_mode:
        if args.all_manifests or args.schema_driven or args.strict or args.report:
            parser.error("legacy cohort options cannot be combined with --all-manifests mode")
        if args.baseline or args.batch_report:
            parser.error("legacy cohort options cannot be combined with --baseline/--batch-report")
        if args.legacy_baseline:
            # --legacy-baseline is accepted as an explicit baseline commit/tree
            # selector; the cohort remains authoritative and must agree with it.
            cohort_path = args.legacy_cohort or (args.root / DEFAULT_COHORT)
            try:
                cohort_obj = _read_json(cohort_path, "legacy cohort")
                declared = cohort_obj.get("baseline_commit") or cohort_obj.get("baseline_tree")
                if args.legacy_baseline.as_posix() not in {
                    str(declared), str(cohort_obj.get("baseline_tree")),
                }:
                    parser.error("--legacy-baseline does not match cohort baseline")
            except LegacyConfigurationError as exc:
                parser.error(str(exc))
        return run_legacy_governance(args)

    if args.all_manifests:
        if args.baseline:
            parser.error(
                "--baseline is not accepted with --all-manifests; "
                "the full-tree result must not be suppressed by a ratchet"
            )
        if args.batch_report:
            parser.error("--batch-report is a legacy-mode option")
        return run_all_manifests(args)
    if args.schema_driven or args.strict or args.report:
        parser.error("--schema-driven, --strict, and --report require --all-manifests")
    return run_legacy(args)


if __name__ == "__main__":
    raise SystemExit(main())
```

## 任务：只改 `scripts/ci/check_work_item_manifest_schema.py`（外加它的测试文件）

背景（已定，不必重新讨论，也不要改这些文件）：

- 权威语义 `00-governance/registry-migration/policy.md:67-88`：嵌套 `work_item.proposed_id` 仅当同一 `work_item` 块中的 `identifier_status` **精确等于** `coordinator_verified_unique_see_identifier_evidence` 时才算有效身份；顶层 `work_item_id` / `aid` 优先，冲突即无效。
- 权威实现先例：`scripts/ci/check_work_item_registry.py::manifest_identity`（已合并）。语义要点：收集顶层 `work_item_id`、`aid`，加上（仅当嵌套状态精确匹配时的）`work_item.proposed_id`；候选全部为合法 AID、且去重后恰有 1 个才返回该 id，否则返回 `None`。
- 同批已落盘：`scripts/ci/claim_work_item_id.py`（49 tests 全绿；行为：顶层身份不变；嵌套仅在精确状态下才算身份；未批准嵌套命中待 claim id 时走既有 `ApiError` 路径 exit 2）。
- `scripts/ci/check_work_item_claims.py`（#1739 已合并）已按同一语义修好，**不要改**。
- 本文件当前缺陷：`validate_text` 无条件要求 `REQUIRED` 里的顶层 `work_item_id`，因此合法的 STAGE_0 嵌套记录（顶层只有 `record_type`，身份在 `work_item.proposed_id`）被判 `missing required top-level key: work_item_id`；现在靠 legacy ratchet 掩盖，任何新增的 STAGE_0 嵌套记录会直接判红。

要求：

1. 改动后，对 `record_type == "STAGE_0_WORK_ITEM_REGISTRATION"` 且嵌套 `work_item.identifier_status` 精确等于批准值的记录，不得再报 `missing required top-level key: work_item_id`。
2. 顶层 `work_item_id` 存在时行为完全不变；顶层与已批准嵌套冲突时按 `manifest_identity` 的既有语义处理（不得放宽为「任取其一」），并给出明确错误文本。
3. 嵌套 `proposed_id` 存在但 `identifier_status` 缺失或不等于批准值时：**不得**静默当作有效身份；走既有错误收集路径给出明确错误（不得抛未捕获异常）。非 STAGE_0 记录不把嵌套 `work_item.proposed_id` 当身份。
4. 不改 legacy ratchet 判据、不改 baseline 文件 `14-ai-development/reports/work-item-manifest-ac4-baseline.json`、不新增容忍规则：新出现的 finding 一律照旧判红，ratchet 只能变严不能变松。
5. `--all-manifests` / schema-driven 路径的语义不动，除非身份判定必须经过它（说明理由）。
6. 只改这一个源文件；测试只加到已有的 `scripts/test_check_work_item_manifest_schema.py`（该文件已由 `gates.yml:365` 执行；`check_test_reachability.py` 要求测试文件可达，**不要新建 test 文件**，也不要改 workflow）。

输出（不许省略号、不许伪代码、不许「其余不变」式省略）：

1. 每个改动点的**完整替换源码**，标明「整段替换第 X–Y 行」或「在第 Z 行之后插入」，行号对应上面 4 片里的原文行号。
2. 新增测试的**完整函数源码**，明确插入到 `scripts/test_check_work_item_manifest_schema.py` 的哪个类/位置，覆盖：STAGE_0 嵌套已批准 → 不再报缺 `work_item_id`；嵌套缺 `identifier_status` → 报错且非静默通过；嵌套 `identifier_status` 值错误 → 报错；顶层身份 + 合法嵌套 → 行为不变；顶层与已批准嵌套冲突 → 报错；普通扁平 manifest 缺 `work_item_id` → 仍报错。
3. 改动后 `python scripts/ci/check_work_item_manifest_schema.py --tree HEAD --baseline 14-ai-development/reports/work-item-manifest-ac4-baseline.json` 的**预期 exit code 与关键计数**（要求 `Legacy ratchet new regressions: 0`），以及 `--batch-report` 变体的预期。
4. 自检命令清单（源文件自查 + 测试文件）。
# 122c-2/2 — AID-2026-424：`scripts/ci/check_work_item_uniqueness.py` 全文分片

这是同一个文件（共 2 个分片）的第 2 片，紧接着上一片，中间没有省略、没有重排、没有做任何修改。
文件总行数 591。

**这是最后一片。** 收到后按本片末尾的任务要求输出完整可落盘源码。

```python
 {registry} does not declare schema_version: 1")
    claims = data.get("claims")
    if not isinstance(claims, list):
        raise Incomplete(f"registry {registry} does not declare a claims list")
    parsed: list[dict] = []
    for index, claim in enumerate(claims):
        if not isinstance(claim, dict):
            raise Incomplete(f"registry {registry} claims[{index}] is not a mapping")
        work_item_id = claim.get("work_item_id")
        status = claim.get("status")
        if not valid_work_item_id(work_item_id):
            raise Incomplete(
                f"registry {registry} claims[{index}] has no valid work_item_id"
            )
        if status not in KNOWN_STATUSES:
            raise Incomplete(
                f"registry {registry} claims[{index}] has unknown status {status!r}"
            )
        parsed.append(claim)
    return parsed, source


def load_authoritative_registry(
    ref: str, registry: str
) -> tuple[list[dict], str]:
    """Read the claim ledger from its dedicated ref.

    The ref is the single authoritative source: a candidate pull request cannot
    supply or edit it. A missing or unreadable ref, a missing file, an
    unsupported schema, or a claim that is missing required fields is
    ``Incomplete`` — never a PASS. Two current claims for one id are a data
    corruption the loader reports as a violation, not as a priority contest.
    """
    probe = run_git("rev-parse", "--verify", f"{ref}^{{commit}}")
    if probe.returncode:
        raise Incomplete(
            f"authoritative ledger ref {ref} cannot be resolved: "
            f"{probe.stderr.decode('utf-8', 'replace').strip()}"
        )
    commit = probe.stdout.decode("utf-8", "strict").strip()
    text = blob_at(commit, registry)
    if text is None:
        raise Incomplete(f"registry {registry} is absent from {ref} ({commit})")
    try:
        data = load_yaml(text.encode("utf-8"))
    except Exception as exc:  # noqa: BLE001 - any parse failure is INCOMPLETE
        raise Incomplete(
            f"registry {registry} on {ref} is unreadable: {type(exc).__name__}: {exc}"
        ) from exc
    if not isinstance(data, dict):
        raise Incomplete(f"registry {registry} on {ref} is not a mapping")
    schema_version = data.get("schema_version")
    if schema_version not in (1, 2):
        raise Incomplete(
            f"registry {registry} on {ref} declares unsupported "
            f"schema_version {schema_version!r}"
        )
    claims = data.get("claims")
    if not isinstance(claims, list):
        raise Incomplete(f"registry {registry} on {ref} declares no claims list")

    parsed: list[dict] = []
    seen: dict[str, int] = {}
    for index, claim in enumerate(claims):
        if not isinstance(claim, dict):
            raise Incomplete(f"registry claims[{index}] on {ref} is not a mapping")
        work_item_id = claim.get("work_item_id")
        status = claim.get("status")
        if not valid_work_item_id(work_item_id):
            raise Incomplete(
                f"registry claims[{index}] on {ref} has no valid work_item_id"
            )
        if status not in KNOWN_STATUSES:
            raise Incomplete(
                f"registry claims[{index}] on {ref} has unknown status {status!r}"
            )
        if schema_version == 2:
            missing = [
                key
                for key in ("repository", "owner_work_item", "claimed_at", "updated_at")
                if not claim.get(key)
            ]
            if status in BLOCKING_STATUSES and not claim.get("repository"):
                missing.append("repository")
            if missing:
                raise Incomplete(
                    f"registry claim {work_item_id} on {ref} is missing "
                    f"{', '.join(sorted(set(missing)))}"
                )
        seen[work_item_id] = seen.get(work_item_id, 0) + 1
        parsed.append(claim)
    duplicates = sorted(key for key, count in seen.items() if count > 1)
    if duplicates:
        raise DuplicateClaims(
            "registry holds more than one current claim for "
            + ", ".join(duplicates)
        )
    return parsed, f"{ref} ({commit})"


class DuplicateClaims(Incomplete):
    """Two current claims for one id: a violation, not an unreadable input."""


def is_own_claim(claim: dict, pull_request: int | None, repository: str | None) -> bool:
    """Only a CLAIMED record owned by this exact pull request is exempt.

    ``MERGED`` is permanent ownership and is never exempted; a released claim
    cannot be revived by the identity that released it; and a missing identity
    never defaults to ownership.
    """
    return (
        claim.get("status") == "CLAIMED"
        and pull_request is not None
        and repository is not None
        and claim.get("pull_request") == pull_request
        and claim.get("repository") == repository
    )


def check(
    base_ref: str,
    head_ref: str,
    registry: str = DEFAULT_REGISTRY,
    pull_request: int | None = None,
    repository: str | None = None,
    registry_ref: str | None = None,
) -> int:
    try:
        if pull_request is not None and not repository:
            raise Incomplete(
                "--pull-request requires --repository: a pull request number "
                "alone cannot identify the claiming repository"
            )

        base = resolve_commit(base_ref, "base")
        head = resolve_commit(head_ref, "candidate")

        git("cat-file", "-e", f"{base}^{{commit}}")
        git("cat-file", "-e", f"{head}^{{commit}}")

        base_map, base_problems = build_id_map(base)
        head_map, head_problems = build_id_map(head)
        if registry_ref:
            claims, registry_source = load_authoritative_registry(
                registry_ref, registry
            )
        else:
            claims, registry_source = load_claims(base, head, registry)
    except DuplicateClaims as exc:
        print(f"VIOLATION: DUPLICATE_CURRENT_CLAIM {exc}")
        print("WORK-ITEM UNIQUENESS: VIOLATION (authoritative ledger)")
        return 1
    except Incomplete as exc:
        print(f"WORK-ITEM UNIQUENESS: INCOMPLETE ({exc})")
        return 2

    # 1. Duplicate declarations inside the candidate tree.
    duplicates = {
        work_item_id: sorted(paths)
        for work_item_id, paths in head_map.items()
        if len(paths) > 1
    }

    # 2. Ids the candidate introduces, and ids both trees declare.
    introduced = set(head_map) - set(base_map)
    shared = set(head_map) & set(base_map)

    summary = (
        f"base={base} head={head} candidate_ids={len(head_map)} "
        f"target_ids={len(base_map)} introduced={len(introduced)} "
        f"shared={len(shared)} "
        f"duplicate_declarations={len(duplicates)} registry={registry_source}"
    )

    # Duplicate declarations and identity constraints are independent checks;
    # both are reported in one run, and neither classification depends on the
    # other.
    violations: list[str] = []
    for work_item_id, paths in sorted(duplicates.items()):
        violations.append(
            f"DUPLICATE_WORK_ITEM_ID {work_item_id} is declared by "
            f"{len(paths)} record paths in the candidate tree: "
            f"{', '.join(paths)}"
        )
    for tree, problems in ((base, base_problems), (head, head_problems)):
        for path, code, detail in problems:
            violations.append(f"{code} {path} on {tree}: {detail}")

    if violations:
        for violation in violations:
            print(f"VIOLATION: {violation}")
        print(f"WORK-ITEM UNIQUENESS: VIOLATION ({summary})")
        return 1

    # A shared id is a single record, not a competing claim: the duplicate
    # check above already rejected a second path, so every shared id now has
    # exactly one declaration in the candidate tree.
    for work_item_id in shared:
        assert len(head_map[work_item_id]) == 1

    blocked: dict[str, dict] = {}
    for claim in claims:
        if claim["status"] not in BLOCKING_STATUSES:
            continue
        if is_own_claim(claim, pull_request, repository):
            continue
        blocked.setdefault(claim["work_item_id"], claim)

    violations: list[str] = []
    for work_item_id in sorted(introduced):
        claim = blocked.get(work_item_id)
        if claim is not None:
            violations.append(
                f"{work_item_id} is already {claim['status']} in the claim "
                f"ledger by pull request {claim.get('pull_request')} "
                f"({claim.get('repository')})"
            )

    if registry_ref:
        registered = {claim["work_item_id"]: claim for claim in claims}
        for work_item_id in sorted(introduced):
            claim = registered.get(work_item_id)
            if claim is None:
                violations.append(
                    f"WORK_ITEM_ID_UNREGISTERED {work_item_id} is introduced by "
                    f"the candidate but has no claim in {registry_source}; claim "
                    "the id on the authoritative ledger before adding the record"
                )
            elif claim["status"] in RELEASED_STATUSES:
                violations.append(
                    f"WORK_ITEM_ID_RELEASED {work_item_id} was released as "
                    f"{claim['status']} (pull request {claim.get('pull_request')}); "
                    "claim it again instead of reusing the released record"
                )

    if violations:
        for violation in violations:
            print(f"VIOLATION: {violation}")
        print(f"WORK-ITEM UNIQUENESS: VIOLATION ({summary})")
        return 1

    print(f"WORK-ITEM UNIQUENESS: PASS ({summary})")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", help="latest target-branch commit")
    parser.add_argument("--head", help="candidate commit")
    parser.add_argument(
        "--registry", default=DEFAULT_REGISTRY, help="claim ledger path"
    )
    parser.add_argument(
        "--registry-ref",
        default=None,
        help=(
            "authoritative ledger ref (for example origin/work-item-claims); "
            "when set, the ledger is read from this ref and a newly introduced "
            "id must carry a blocking claim"
        ),
    )
    parser.add_argument(
        "--pull-request",
        type=int,
        default=None,
        help="candidate pull request number; its own claim is not a conflict",
    )
    parser.add_argument(
        "--repository",
        default=None,
        help="owner/name; only used with --pull-request",
    )
    args = parser.parse_args(argv)

    if not args.base or not args.head:
        missing = [
            name
            for name, value in (
                ("--base", args.base),
                ("--head", args.head),
            )
            if not value
        ]
        print(
            "WORK-ITEM UNIQUENESS: INCOMPLETE "
            f"(missing required ref(s): {', '.join(missing)})"
        )
        return 2

    return check(
        args.base,
        args.head,
        args.registry,
        args.pull_request,
        args.repository,
        args.registry_ref,
    )


if __name__ == "__main__":
    sys.exit(main())
```

## 任务：只改 `scripts/ci/check_work_item_uniqueness.py`（外加它的测试文件）

背景（已定，不必重新讨论，也不要改这些文件）：

- 权威语义 `00-governance/registry-migration/policy.md:67-88`：嵌套 `work_item.proposed_id` 仅当同一 `work_item` 块中的 `identifier_status` **精确等于** `coordinator_verified_unique_see_identifier_evidence` 时才算有效身份；顶层 `work_item_id` / `aid` 优先，冲突即无效。
- 权威实现先例：`scripts/ci/check_work_item_registry.py::manifest_identity`（已合并）。要点：候选集 = 顶层 `work_item_id` + 顶层 `aid` + （仅当嵌套 `identifier_status` 精确匹配时的）`work_item.proposed_id`；全部合法且去重后恰 1 个才返回 id，否则 `None`。
- 同批已落盘：`scripts/ci/claim_work_item_id.py`（49 tests 全绿）；`scripts/ci/check_work_item_claims.py`（#1739 已合并，**勿改**）；`scripts/ci/check_work_item_manifest_schema.py` 由另一路并行处理（**这份分片里它不属于你的改动范围**）。
- 本文件当前缺陷（`record_identity`，第 137–169 行）：它把 `work_item.proposed_id` / `work_item.work_item_id` / `work_item.id` **无条件**当候选，完全不看 `identifier_status`，与 policy 不一致；也就是说未批准的嵌套身份会被静默采信，参与重复判定。

要求：

1. 嵌套身份仅在 `record_type == "STAGE_0_WORK_ITEM_REGISTRATION"`（若该字段在记录中存在）且 `work_item.identifier_status` 精确等于批准值时才参与；顶层 `work_item_id` / `aid` 优先且行为不变。
2. 只有嵌套候选、但 `identifier_status` 缺失或值错误时：不得静默采信；返回既有 `(None, reason)` 违约路径，reason 文本要明确指出是 `work_item.proposed_id` 且缺少/错误的 `identifier_status`（保持既有违约聚合方式，不新增异常类型）。
3. 顶层存在且合法时，即使嵌套未批准，也不因嵌套而把记录判为违约（顶层优先）。
4. 不得放宽任何既有拒绝条件；不得改 baseline / workflow / `check_test_reachability` 相关文件。
5. 测试只加到已有的 `scripts/ci/test_work_item_uniqueness.py`（已由 `document-management.yml:42,221` 执行，**不要新建 test 文件**）。

输出（不许省略号、不许伪代码、不许「其余不变」式省略）：

1. 每个改动点的**完整替换源码**，标明「整段替换第 X–Y 行」或「在第 Z 行之后插入」，行号对应上面 2 片里的原文行号。
2. 新增测试的**完整函数源码**及插入位置，覆盖：嵌套已批准 → 识别为身份；嵌套缺 `identifier_status` → 违约（非静默、非放行）；嵌套状态值错误 → 违约；顶层 + 未批准嵌套 → 按顶层正常识别；扁平 `work_item_id` / `aid` → 行为不变；同一 id 在两条记录里重复仍被判重复。
3. 改动后 `python scripts/ci/check_work_item_uniqueness.py --base origin/main --head origin/main` 的**预期 exit code 与计数**（要求 exit 0、`PASS`、`candidate_ids 218`、`target_ids 218`），若有记录会因此从「有身份」变成「违约」请显式指出是哪条并给出证据。
4. 自检命令清单。
