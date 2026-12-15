"""Closure-evidence evaluation, generation models, enforcement, and fixture client."""

from __future__ import annotations

import logging
import re
import urllib.parse
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Mapping, Sequence


if __package__:
    from scripts.ci.issue_closure_reconcile import (
        filter_fixture_closed_issues,
        lookup_fixture_issue,
    )
else:
    from issue_closure_reconcile import (
        filter_fixture_closed_issues,
        lookup_fixture_issue,
    )

REOPEN_LABEL = "closure-audit-reopened"
WAIVER_LABELS = frozenset({
    "closure-waived",
    "duplicate",
    "invalid",
    "wontfix",
})
WAIVER_STATE_REASONS = frozenset({"not_planned", "duplicate"})

logger = logging.getLogger(__name__)


class AuditState(str, Enum):
    OBSERVED_CLOSED = "OBSERVED_CLOSED"
    CLOSURE_GENERATION_IDENTIFIED = "CLOSURE_GENERATION_IDENTIFIED"
    AUDIT_PENDING = "AUDIT_PENDING"
    AUDIT_VERIFIED = "AUDIT_VERIFIED"
    AUDIT_ENFORCED_REOPENED = "AUDIT_ENFORCED_REOPENED"
    AUDIT_RETRYABLE_FAILURE = "AUDIT_RETRYABLE_FAILURE"
    AUDIT_PERMANENT_FAILURE = "AUDIT_PERMANENT_FAILURE"


class AuditError(Exception):
    """Base class for classified audit failures."""


class RetryableAuditError(AuditError):
    """The audit could not complete and may safely be retried."""


class PermanentAuditError(AuditError):
    """The supplied target or its evidence cannot pass this audit."""


class StaleGenerationError(AuditError):
    """The Issue changed generation while the audit was running."""


@dataclass
class AuditContext:
    state: AuditState | None = None
    state_history: list[str] = field(default_factory=list)

    def transition(self, state: AuditState) -> None:
        if self.state == state:
            return
        self.state = state
        self.state_history.append(state.value)


@dataclass
class TimelineEvidence:
    events: list[dict[str, Any]]
    pages_fetched: int
    events_seen: int
    duplicate_events_skipped: int


@dataclass
class AuditResult:
    issue_number: int
    state: AuditState
    verdict: str
    closure_generation: dict[str, Any] | None
    start_generation: dict[str, Any] | None
    end_generation: dict[str, Any] | None
    state_history: list[str]
    pages_fetched: int
    events_seen: int
    duplicate_events_skipped: int
    stale_generation: bool = False
    error: str | None = None
    enforcement_action: str | None = None
    evidence_status: str | None = None

    def as_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "issue_number": self.issue_number,
            "state": self.state.value,
            "verdict": self.verdict,
            "closure_generation": self.closure_generation,
            "start_generation": self.start_generation,
            "end_generation": self.end_generation,
            "state_history": list(self.state_history),
            "pages_fetched": self.pages_fetched,
            "events_seen": self.events_seen,
            "duplicate_events_skipped": self.duplicate_events_skipped,
            "stale_generation": self.stale_generation,
            "error": self.error,
        }
        if self.enforcement_action is not None:
            payload["enforcement_action"] = self.enforcement_action
        if self.evidence_status is not None:
            payload["evidence_status"] = self.evidence_status
        return payload


def _parse_timestamp(value: Any, field_name: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise PermanentAuditError(f"missing or invalid {field_name} timestamp")
    candidate = value.strip()
    if candidate.endswith("Z"):
        candidate = candidate[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(candidate)
    except ValueError as exc:
        raise PermanentAuditError(
            f"malformed {field_name} timestamp: {value!r}"
        ) from exc
    if parsed.tzinfo is None:
        raise PermanentAuditError(f"{field_name} timestamp has no timezone")
    return parsed.astimezone(timezone.utc)


def _timestamp_text(value: datetime) -> str:
    return value.isoformat(timespec="microseconds").replace("+00:00", "Z")


def _positive_int(value: Any, field_name: str) -> int:
    if isinstance(value, bool):
        raise PermanentAuditError(f"{field_name} must be a positive integer")
    try:
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise PermanentAuditError(
            f"{field_name} must be a positive integer"
        ) from exc
    if parsed <= 0:
        raise PermanentAuditError(f"{field_name} must be a positive integer")
    return parsed


def _issue_generation(issue: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(issue, Mapping):
        raise PermanentAuditError("Issue response is not an object")

    state = issue.get("state")
    if state != "closed":
        raise StaleGenerationError(
            f"Issue is no longer closed (state={state!r})"
        )

    closed_at = _parse_timestamp(issue.get("closed_at"), "closed_at")
    return {
        "issue_closed_at": _timestamp_text(closed_at),
    }


def _event_generation(
    issue: Mapping[str, Any],
    events: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Return the latest valid closure generation from a complete timeline."""
    closed_events = [
        event for event in events
        if isinstance(event, Mapping) and event.get("event") == "closed"
    ]
    if not closed_events:
        raise PermanentAuditError("timeline contains no closed event")

    parsed_events: list[tuple[datetime, Mapping[str, Any]]] = []
    for event in closed_events:
        event_id = event.get("id")
        if not isinstance(event_id, int) or isinstance(event_id, bool):
            raise PermanentAuditError("closed event is missing a valid id")
        created_at = _parse_timestamp(event.get("created_at"), "event.created_at")
        parsed_events.append((created_at, event))

    latest_time = max(item[0] for item in parsed_events)
    latest = [event for created, event in parsed_events if created == latest_time]
    if len(latest) != 1:
        raise PermanentAuditError(
            "timeline has ambiguous latest closed events with identical timestamps"
        )

    for timeline_event in events:
        if (
            isinstance(timeline_event, Mapping)
            and timeline_event.get("event") == "reopened"
        ):
            reopened_at = _parse_timestamp(
                timeline_event.get("created_at"),
                "reopened_event.created_at",
            )
            if reopened_at > latest_time:
                raise PermanentAuditError(
                    "timeline contains a reopened event after the latest closed event "
                    "while Issue state is closed"
                )

    event = latest[0]
    actor = event.get("actor")
    if not isinstance(actor, Mapping):
        raise PermanentAuditError("latest closed event is missing actor")
    actor_id = actor.get("id")
    if actor_id is None or isinstance(actor_id, bool):
        raise PermanentAuditError("latest closed event actor is missing id")

    issue_closed_at = _parse_timestamp(issue.get("closed_at"), "closed_at")
    return {
        "latest_closed_event_id": event.get("id"),
        "issue_closed_at": _timestamp_text(issue_closed_at),
        "closed_at": _timestamp_text(latest_time),
        "actor_id": actor_id,
    }


def _generation_from_observation(
    issue: Mapping[str, Any],
    events: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    _issue_generation(issue)
    return _event_generation(issue, events)


def _issue_label_names(issue: Mapping[str, Any]) -> set[str]:
    raw_labels = issue.get("labels")
    if not isinstance(raw_labels, list):
        return set()
    names: set[str] = set()
    for item in raw_labels:
        if isinstance(item, str) and item.strip():
            names.add(item.strip().lower())
        elif isinstance(item, Mapping):
            name = item.get("name")
            if isinstance(name, str) and name.strip():
                names.add(name.strip().lower())
    return names


def _extract_pr_number(
    src_issue: Mapping[str, Any] | None,
    pr: Mapping[str, Any] | None,
) -> int | None:
    src_has_pr_marker = isinstance(src_issue, Mapping) and isinstance(
        src_issue.get("pull_request"), Mapping
    )
    for candidate in (
        src_issue.get("number") if src_has_pr_marker else None,
        pr.get("number") if isinstance(pr, Mapping) else None,
    ):
        if isinstance(candidate, int) and not isinstance(candidate, bool) and candidate > 0:
            return candidate
    if isinstance(pr, Mapping):
        for url_key in ("url", "html_url"):
            url_val = pr.get(url_key)
            if isinstance(url_val, str):
                match = re.search(r"/(?:pulls|pull)/(\d+)(?:$|[/?#])", url_val)
                if match:
                    return int(match.group(1))
    return None


def _normalize_repo_name(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip()
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", cleaned):
        return None
    owner, repository = cleaned.split("/", 1)
    if owner in {".", ".."} or repository in {".", ".."}:
        return None
    return cleaned.lower()


def _extract_repo_from_pr_url(url_val: str) -> str | None:
    parsed = urllib.parse.urlparse(url_val.strip())
    path = parsed.path or ""
    api_match = re.search(r"/repos/([^/]+/[^/]+)/(?:pulls|issues)/\d+(?:$|/)", path)
    if api_match:
        return _normalize_repo_name(api_match.group(1))
    web_match = re.match(r"^/([^/]+/[^/]+)/(?:pull|pulls|issues)/\d+(?:$|/)", path)
    if web_match:
        return _normalize_repo_name(web_match.group(1))
    return None


def _is_other_repo_source(
    src_issue: Mapping[str, Any] | None,
    repo: str | None,
    pr_snippet: Mapping[str, Any] | None = None,
) -> bool:
    """Fail-closed repository ownership check for PR/issue evidence sources."""
    repo_lower = _normalize_repo_name(repo)
    if repo_lower is None:
        return True

    matched = False

    def _accept(candidate: str | None) -> bool:
        nonlocal matched
        if candidate is None or candidate != repo_lower:
            return False
        matched = True
        return True

    def _parse_repo_url(val: Any, *, web: bool = False) -> str | None:
        if not isinstance(val, str) or not val.strip():
            return None
        path = urllib.parse.urlparse(val.strip()).path or ""
        match = re.match(r"^(?:/api/v3)?/repos/([^/]+/[^/]+)/?$", path)
        if match is None and web:
            match = re.match(r"^/([^/]+/[^/]+)/?$", path)
        return _normalize_repo_name(match.group(1)) if match else None

    def _check_repo_obj(repo_obj: Any) -> bool:
        if not isinstance(repo_obj, Mapping):
            return False
        checks = (
            ("full_name", _normalize_repo_name),
            ("url", lambda v: _parse_repo_url(v)),
            ("html_url", lambda v: _parse_repo_url(v, web=True)),
        )
        saw = False
        for key, parser in checks:
            if repo_obj.get(key) is not None:
                saw = True
                if not _accept(parser(repo_obj.get(key))):
                    return False
        return saw

    def _check_container(
        obj: Mapping[str, Any] | None, url_keys: tuple[str, ...]
    ) -> bool:
        if not isinstance(obj, Mapping):
            return True
        if obj.get("repository") is not None and not _check_repo_obj(
            obj.get("repository")
        ):
            return False
        if obj.get("repository_url") is not None and not _accept(
            _parse_repo_url(obj.get("repository_url"))
        ):
            return False
        for key in url_keys:
            val = obj.get(key)
            if val is not None:
                parsed = _extract_repo_from_pr_url(val) if isinstance(val, str) else None
                if not _accept(parsed):
                    return False
        return True

    if not _check_container(src_issue, ("url", "html_url")):
        return True
    if not _check_container(pr_snippet, ("url", "html_url", "issue_url")):
        return True
    if isinstance(pr_snippet, Mapping) and pr_snippet.get("base") is not None:
        base_obj = pr_snippet.get("base")
        if not isinstance(base_obj, Mapping):
            return True
        if base_obj.get("repo") is not None and not _check_repo_obj(
            base_obj.get("repo")
        ):
            return True

    return not matched


def _has_closure_evidence(
    issue: Mapping[str, Any],
    events: Sequence[Mapping[str, Any]],
    *,
    client: Any = None,
    repo: str | None = None,
    main_branch: str = "main",
) -> tuple[bool, str]:
    """Check whether a closed Issue has verifiable main-branch merge evidence or a waiver."""
    state_reason = str(issue.get("state_reason") or "").strip().lower()
    if state_reason in WAIVER_STATE_REASONS:
        return True, f"WAIVED_STATE_REASON:{state_reason}"

    labels = _issue_label_names(issue)
    waiver_hit = sorted(labels.intersection(WAIVER_LABELS))
    if waiver_hit:
        return True, f"WAIVED_LABEL:{waiver_hit[0]}"

    commit_in_main_cache: dict[str, bool] = {}
    pr_cache: dict[int, dict[str, Any] | None] = {}
    non_main_pr_reason: str | None = None
    non_main_commit_reason: str | None = None
    unmerged_pr_reason: str | None = None

    def _commit_in_main(commit_sha: str) -> bool:
        sha = commit_sha.strip()
        if not sha or client is None or not repo:
            return False
        if sha not in commit_in_main_cache:
            status = client.compare_commit_to_main(repo, sha, main_branch=main_branch)
            commit_in_main_cache[sha] = status in ("ahead", "identical")
        return commit_in_main_cache[sha]

    def _resolve_pr(
        src_issue: Mapping[str, Any] | None,
        pr_snippet: Mapping[str, Any] | None,
    ) -> tuple[int | None, Mapping[str, Any] | None]:
        pr_number = _extract_pr_number(src_issue, pr_snippet)
        if isinstance(pr_snippet, Mapping):
            has_base = isinstance(pr_snippet.get("base"), Mapping) and bool(
                pr_snippet.get("base", {}).get("ref")
            )
            has_merged_at = "merged_at" in pr_snippet
            if has_merged_at and not pr_snippet.get("merged_at"):
                return pr_number, pr_snippet
            if has_base and has_merged_at:
                return pr_number, pr_snippet
        if pr_number is not None and client is not None and repo:
            if pr_number not in pr_cache:
                pr_cache[pr_number] = client.get_pull_request(repo, pr_number)
            fetched = pr_cache[pr_number]
            if isinstance(fetched, Mapping):
                return pr_number, fetched
        return pr_number, pr_snippet if isinstance(pr_snippet, Mapping) else None

    def _evaluate_pr_evidence(
        src_issue: Mapping[str, Any] | None,
        pr_snippet: Mapping[str, Any] | None,
    ) -> tuple[bool, str | None]:
        nonlocal non_main_pr_reason, unmerged_pr_reason
        if not isinstance(pr_snippet, Mapping):
            return False, None
        if _is_other_repo_source(src_issue, repo, pr_snippet):
            return False, None
        pr_number, pr_data = _resolve_pr(src_issue, pr_snippet)
        pr_tag = f"#{pr_number}" if pr_number is not None else "unknown"
        if not isinstance(pr_data, Mapping):
            return False, None

        merged_at = pr_data.get("merged_at")
        if not isinstance(merged_at, str) or not merged_at.strip():
            if unmerged_pr_reason is None:
                unmerged_pr_reason = f"PR_NOT_MERGED:{pr_tag}"
            return False, None

        base = pr_data.get("base")
        base_ref = str(base.get("ref") or "").strip() if isinstance(base, Mapping) else ""
        if base_ref == main_branch:
            return True, f"EVIDENCE_PR_MERGED_TO_MAIN:{pr_tag}"

        merge_commit_sha = pr_data.get("merge_commit_sha")
        if isinstance(merge_commit_sha, str) and merge_commit_sha.strip():
            sha = merge_commit_sha.strip()
            if _commit_in_main(sha):
                return True, f"EVIDENCE_PR_PROMOTED_TO_MAIN:{pr_tag}:{sha[:12]}"

        if non_main_pr_reason is None:
            target = base_ref or "unknown"
            non_main_pr_reason = f"PR_MERGED_TO_NON_MAIN_ONLY:{pr_tag}->{target}"
        return False, None

    for event in events:
        if not isinstance(event, Mapping):
            continue
        kind = event.get("event")
        if kind == "closed":
            commit_id = event.get("commit_id")
            if isinstance(commit_id, str) and commit_id.strip():
                sha = commit_id.strip()
                if _commit_in_main(sha):
                    return True, f"EVIDENCE_COMMIT_IN_MAIN:{sha[:12]}"
                if non_main_commit_reason is None:
                    non_main_commit_reason = f"COMMIT_NOT_IN_MAIN:{sha[:12]}"
            source = event.get("source")
            if isinstance(source, Mapping):
                src_issue = source.get("issue")
                if isinstance(src_issue, Mapping) and isinstance(
                    src_issue.get("pull_request"), Mapping
                ):
                    ok, reason = _evaluate_pr_evidence(
                        src_issue, src_issue.get("pull_request")
                    )
                    if ok and reason:
                        return True, reason
        elif kind == "connected":
            source = event.get("source")
            src_issue = source.get("issue") if isinstance(source, Mapping) else None
            pr_src_issue: Mapping[str, Any] | None = None
            pr_snippet: Mapping[str, Any] | None = None
            if isinstance(src_issue, Mapping) and isinstance(
                src_issue.get("pull_request"), Mapping
            ):
                pr_src_issue = src_issue
                pr_snippet = src_issue.get("pull_request")
            elif isinstance(event.get("pull_request"), Mapping):
                pr_snippet = event.get("pull_request")
            if pr_snippet is not None:
                ok, reason = _evaluate_pr_evidence(pr_src_issue, pr_snippet)
                if ok and reason:
                    return True, reason
        elif kind == "cross-referenced":
            source = event.get("source")
            if isinstance(source, Mapping):
                src_issue = source.get("issue")
                if isinstance(src_issue, Mapping):
                    pr = src_issue.get("pull_request")
                    if isinstance(pr, Mapping):
                        ok, reason = _evaluate_pr_evidence(src_issue, pr)
                        if ok and reason:
                            return True, reason

    if non_main_pr_reason is not None:
        return False, non_main_pr_reason
    if non_main_commit_reason is not None:
        return False, non_main_commit_reason
    if unmerged_pr_reason is not None:
        return False, unmerged_pr_reason
    return False, "MISSING_CLOSURE_EVIDENCE"


def _generation_marker(latest_closed_event_id: int) -> str:
    return f"<!-- aimba-closure-audit:gen={latest_closed_event_id} -->"


class FixtureClient:
    """Deterministic fixture-backed client used by unit tests and local runs."""

    def __init__(self, fixture: Mapping[str, Any]) -> None:
        self.fixture = fixture
        self.phase_calls: dict[int, int] = {}
        self.timeline_calls: dict[int, int] = {}
        self.comments: list[dict[str, Any]] = [
            dict(c) for c in fixture.get("comments", []) if isinstance(c, Mapping)
        ]
        self.deleted_comment_ids: list[int] = []
        self.reopened_issues: list[int] = []
        self.added_labels: list[tuple[int, list[str]]] = []
        self._next_comment_id = 9000

    def _error(self, issue_number: int, phase: str) -> None:
        del issue_number
        configured = self.fixture.get("simulate_error")
        if not configured:
            return
        if isinstance(configured, str):
            kind = configured
        elif isinstance(configured, Mapping):
            kind = configured.get(phase) or configured.get("all")
        else:
            kind = None
        if not kind:
            return
        if kind in ("network", "network_unreachable", "timeout", "dns", "url"):
            raise RetryableAuditError(f"fixture simulated {kind}")
        if kind in ("invalid_json", "http_401", "http_403", "http_429", "http_500", "http_503"):
            raise RetryableAuditError(f"fixture simulated {kind}")
        if kind in ("http_404", "http_410", "http_422", "invalid_parameters"):
            raise PermanentAuditError(f"fixture simulated {kind}")
        if kind == "missing_issue":
            raise PermanentAuditError("fixture Issue not found")
        raise PermanentAuditError(f"unknown fixture error: {kind}")

    def get_issue(self, repo: str, issue_number: int) -> dict[str, Any]:
        del repo
        call = self.phase_calls.get(issue_number, 0)
        if call == 0:
            phase = "initial"
        elif call == 1:
            phase = "final"
        else:
            phase = "pre_write"
        self._error(issue_number, phase)
        self.phase_calls[issue_number] = call + 1

        if call == 0:
            issue = self.fixture.get("issue")
        elif call == 1:
            issue = self.fixture.get("recheck_issue", self.fixture.get("issue"))
        else:
            issue = self.fixture.get(
                "pre_write_issue",
                self.fixture.get("recheck_issue", self.fixture.get("issue")),
            )

        if issue is None:
            issue = lookup_fixture_issue(self.fixture, issue_number)

        if (
            isinstance(issue, Mapping)
            and str(issue.get("number", issue_number)) != str(issue_number)
        ):
            raise PermanentAuditError(
                "fixture Issue number does not match request"
            )
        if not isinstance(issue, Mapping):
            raise PermanentAuditError("fixture is missing Issue object")
        return dict(issue)

    def list_comments(self, repo: str, issue_number: int) -> list[dict[str, Any]]:
        del repo
        self._error(issue_number, "list_comments")
        return [dict(c) for c in self.comments]

    def create_comment(self, repo: str, issue_number: int, body: str) -> int:
        del repo
        self._error(issue_number, "create_comment")
        self._next_comment_id += 1
        cid = self._next_comment_id
        self.comments.append({"id": cid, "body": body})
        return cid

    def delete_comment(self, repo: str, comment_id: int) -> None:
        del repo
        self.deleted_comment_ids.append(comment_id)
        self.comments = [c for c in self.comments if c.get("id") != comment_id]

    def reopen_issue(self, repo: str, issue_number: int) -> dict[str, Any]:
        del repo
        self._error(issue_number, "reopen")
        self.reopened_issues.append(issue_number)
        return {"number": issue_number, "state": "open"}

    def add_labels(self, repo: str, issue_number: int, labels: Sequence[str]) -> None:
        del repo
        self._error(issue_number, "add_labels")
        self.added_labels.append((issue_number, list(labels)))

    def compare_commit_to_main(
        self,
        repo: str,
        commit_sha: str,
        main_branch: str = "main",
    ) -> str:
        del repo, main_branch
        self._error(0, "compare")
        sha = commit_sha.strip()
        statuses = self.fixture.get("compare_statuses")
        if isinstance(statuses, Mapping) and sha in statuses:
            return str(statuses[sha]).strip().lower()
        commits_in_main = self.fixture.get("commits_in_main")
        if isinstance(commits_in_main, list) and sha in commits_in_main:
            return "ahead"
        return "behind"

    def get_pull_request(self, repo: str, pr_number: int) -> dict[str, Any]:
        del repo
        self._error(pr_number, "get_pull_request")
        prs = self.fixture.get("pull_requests")
        if isinstance(prs, Mapping):
            for key in (str(pr_number), pr_number):
                if key in prs and isinstance(prs[key], Mapping):
                    return dict(prs[key])
        raise PermanentAuditError(f"fixture PR #{pr_number} not found")

    def get_timeline(self, repo: str, issue_number: int) -> TimelineEvidence:
        del repo
        call = self.timeline_calls.get(issue_number, 0)
        if call == 0:
            phase = "initial"
        elif call == 1:
            phase = "final"
        else:
            phase = "pre_write"
        self._error(issue_number, phase)
        self.timeline_calls[issue_number] = call + 1

        if call == 0:
            pages = self.fixture.get(
                "initial_pages",
                self.fixture.get("timeline_pages"),
            )
        elif call == 1:
            pages = self.fixture.get(
                "final_pages",
                self.fixture.get(
                    "recheck_timeline_pages",
                    self.fixture.get("timeline_pages"),
                ),
            )
        else:
            pages = self.fixture.get(
                "pre_write_timeline_pages",
                self.fixture.get(
                    "final_pages",
                    self.fixture.get(
                        "recheck_timeline_pages",
                        self.fixture.get("timeline_pages"),
                    ),
                ),
            )
        if pages is None and isinstance(self.fixture.get("timelines"), Mapping):
            pages = self.fixture["timelines"].get(str(issue_number))
        if pages is None:
            raise PermanentAuditError("fixture is missing timeline pages")
        if isinstance(pages, list) and (
            not pages or isinstance(pages[0], dict)
        ):
            if not pages:
                normalized_pages: list[list[dict[str, Any]]] = [[]]
            else:
                normalized_pages = [pages]
        elif isinstance(pages, list):
            normalized_pages = pages
        else:
            raise PermanentAuditError(
                "fixture timeline pages must be an array"
            )

        events: list[dict[str, Any]] = []
        seen: set[Any] = set()
        events_seen = 0
        duplicates = 0
        for page in normalized_pages:
            if not isinstance(page, list):
                raise PermanentAuditError(
                    "fixture timeline page must be an array"
                )
            for event in page:
                events_seen += 1
                if not isinstance(event, dict):
                    raise PermanentAuditError(
                        "fixture event must be an object"
                    )
                event_id = event.get("id")
                is_closed_event = event.get("event") == "closed"
                if is_closed_event and (
                    not isinstance(event_id, int) or isinstance(event_id, bool)
                ):
                    raise PermanentAuditError(
                        "fixture closed event is missing a valid id"
                    )
                if isinstance(event_id, int) and not isinstance(event_id, bool):
                    if event_id in seen:
                        duplicates += 1
                        continue
                    seen.add(event_id)
                events.append(event)

        return TimelineEvidence(
            events=events,
            pages_fetched=len(normalized_pages),
            events_seen=events_seen,
            duplicate_events_skipped=duplicates,
        )

    def list_closed_issues(
        self, repo: str, max_issues: int, *, since: str | None = None
    ) -> list[dict[str, Any]]:
        del repo
        return filter_fixture_closed_issues(
            self.fixture, max_issues, since=since,
            parse_ts_fn=_parse_timestamp, permanent_error_cls=PermanentAuditError,
        )

def _enforce_missing_evidence(
    client: Any,
    repo: str,
    issue_number: int,
    expected_generation: Mapping[str, Any],
    evidence_status: str = "MISSING_CLOSURE_EVIDENCE",
) -> tuple[str, str]:
    """Enforce closure gate with idempotency, pre-write recheck, and fail-closed reopen-first ordering."""
    event_id = int(expected_generation["latest_closed_event_id"])
    marker = _generation_marker(event_id)

    # 1. Idempotency + live state check: only skip if marker exists AND Issue is already open.
    # If a marker exists while the Issue is still closed, continue crash-recovery reopen.
    comments = client.list_comments(repo, issue_number)
    has_marker = any(marker in str(c.get("body") or "") for c in comments)

    # 2. Pre-write live state & full generation recheck immediately before mutating.
    latest_issue = client.get_issue(repo, issue_number)
    if has_marker and latest_issue.get("state") != "closed":
        return "SKIPPED_ALREADY_ENFORCED", evidence_status
    _issue_generation(latest_issue)
    latest_timeline = client.get_timeline(repo, issue_number)
    latest_generation = _generation_from_observation(latest_issue, latest_timeline.events)
    if (
        latest_generation.get("issue_closed_at") != expected_generation.get("issue_closed_at")
        or latest_generation.get("latest_closed_event_id")
        != expected_generation.get("latest_closed_event_id")
        or latest_generation.get("actor_id") != expected_generation.get("actor_id")
    ):
        raise StaleGenerationError(
            "Issue closure generation changed immediately before enforcement write"
        )

    # 2b. Pre-write waiver & closure-evidence recheck on latest snapshot before mutating.
    latest_has_evidence, latest_evidence_status = _has_closure_evidence(
        latest_issue,
        latest_timeline.events,
        client=client,
        repo=repo,
    )
    if latest_has_evidence:
        if latest_evidence_status.startswith("WAIVED_"):
            return "SKIPPED_WAIVED_BEFORE_WRITE", latest_evidence_status
        return "SKIPPED_EVIDENCE_FOUND_BEFORE_WRITE", latest_evidence_status
    evidence_status = latest_evidence_status

    # 2c. Immediate pre-reopen re-verification after cross-network evidence checks
    # to minimize the TOCTOU window before mutating Issue state.
    confirm_issue = client.get_issue(repo, issue_number)
    if has_marker and confirm_issue.get("state") != "closed":
        return "SKIPPED_ALREADY_ENFORCED", evidence_status
    confirm_waived, confirm_waiver_status = _has_closure_evidence(confirm_issue, ())
    if confirm_waived:
        return "SKIPPED_WAIVED_BEFORE_WRITE", confirm_waiver_status
    _issue_generation(confirm_issue)
    confirm_timeline = client.get_timeline(repo, issue_number)
    confirm_generation = _generation_from_observation(confirm_issue, confirm_timeline.events)
    if (
        confirm_generation.get("issue_closed_at") != expected_generation.get("issue_closed_at")
        or confirm_generation.get("latest_closed_event_id")
        != expected_generation.get("latest_closed_event_id")
        or confirm_generation.get("actor_id") != expected_generation.get("actor_id")
    ):
        raise StaleGenerationError(
            "Issue closure generation changed immediately before enforcement write"
        )
    confirm_has_evidence, confirm_evidence_status = _has_closure_evidence(
        confirm_issue,
        confirm_timeline.events,
        client=client,
        repo=repo,
    )
    if confirm_has_evidence:
        if confirm_evidence_status.startswith("WAIVED_"):
            return "SKIPPED_WAIVED_BEFORE_WRITE", confirm_evidence_status
        return "SKIPPED_EVIDENCE_FOUND_BEFORE_WRITE", confirm_evidence_status
    evidence_status = confirm_evidence_status

    # 3. Reopen Issue first -> write completion marker comment (if absent) -> label.
    if evidence_status.startswith("PR_MERGED_TO_NON_MAIN_ONLY:") or evidence_status.startswith(
        "COMMIT_NOT_IN_MAIN:"
    ):
        reason_line = (
            f"This Issue was closed (closure event `{event_id}`), but the linked PR/commit "
            f"has only landed on a non-`main` branch and has **not** yet been promoted into `main` "
            f"(`{evidence_status}`)."
        )
    elif evidence_status.startswith("PR_NOT_MERGED:"):
        reason_line = (
            f"This Issue was closed (closure event `{event_id}`), but the linked PR was closed "
            f"without being merged into `main` (`{evidence_status}`)."
        )
    else:
        reason_line = (
            f"This Issue was closed (closure event `{event_id}`) without a linked PR/commit "
            f"merged into `main`, or explicit waiver (`not_planned`, `duplicate`, or `closure-waived`) "
            f"(`{evidence_status}`)."
        )

    comment_body = (
        f"{marker}\n"
        f"### Issue Closure Audit — Reopened (Missing `main`-Branch Merge Evidence)\n\n"
        f"{reason_line}\n\n"
        f"To close this Issue validly:\n"
        f"- Promote the linked PR/commit into `main` via the daily release train, **or**\n"
        f"- Close with reason `not_planned`/`duplicate`, or add label `closure-waived`.\n"
    )

    client.reopen_issue(repo, issue_number)
    if not has_marker:
        comment_error: Exception | None = None
        max_attempts = 2
        for attempt in range(1, max_attempts + 1):
            try:
                client.create_comment(repo, issue_number, comment_body)
                comment_error = None
                break
            except RetryableAuditError as exc:
                comment_error = exc
                logger.warning(
                    "create_comment retry %d/%d failed after reopen on %s#%d: %s",
                    attempt,
                    max_attempts,
                    repo,
                    issue_number,
                    exc,
                )
            except Exception as exc:
                comment_error = exc
                logger.warning(
                    "create_comment failed non-retryably after reopen on %s#%d: %s",
                    repo,
                    issue_number,
                    exc,
                )
                break
        if comment_error is not None:
            logger.error(
                "COMPENSATION_ALERT: Issue %s#%d was reopened (event=%d) but audit marker comment could not be posted: %s",
                repo,
                issue_number,
                event_id,
                comment_error,
            )
            if isinstance(comment_error, RetryableAuditError):
                raise RetryableAuditError(
                    f"Issue #{issue_number} reopened without audit marker comment: "
                    f"create_comment failed after {max_attempts} attempts: {comment_error}"
                ) from comment_error
            if isinstance(comment_error, PermanentAuditError):
                raise PermanentAuditError(
                    f"Issue #{issue_number} reopened without audit marker comment: {comment_error}"
                ) from comment_error
            raise PermanentAuditError(
                f"Issue #{issue_number} reopened without audit marker comment: "
                f"unexpected create_comment failure: {comment_error}"
            ) from comment_error

    try:
        client.add_labels(repo, issue_number, [REOPEN_LABEL])
    except Exception:
        # Reopen already succeeded; label addition is best-effort.
        pass
    return "REOPENED_MISSING_EVIDENCE", evidence_status


