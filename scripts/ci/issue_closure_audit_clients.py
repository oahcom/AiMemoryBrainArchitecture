"""Leaf module: constants, error types, and GitHub/fixture clients for check_issue_closure_audit."""

from __future__ import annotations

import http.client
import json
from pathlib import Path
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Mapping, Sequence

try:
    from scripts.ci.issue_closure_reconcile import (
        filter_fixture_closed_issues,
        list_closed_issues_paginated,
        lookup_fixture_issue,
    )
except ImportError:
    from issue_closure_reconcile import (
        filter_fixture_closed_issues,
        list_closed_issues_paginated,
        lookup_fixture_issue,
    )

API_VERSION = "2022-11-28"
USER_AGENT = "issue-closure-audit/1.1"
PER_PAGE = 100
MAX_TIMELINE_PAGES = 1000
MAX_ISSUE_LIST_PAGES = 20
MAX_COMMENT_PAGES = 20
DEFAULT_MAX_ISSUES = 100
REOPEN_LABEL = "closure-audit-reopened"
WAIVER_LABELS = frozenset({
    "closure-waived",
    "duplicate",
    "invalid",
    "wontfix",
})
WAIVER_STATE_REASONS = frozenset({"not_planned", "duplicate"})



class AuditError(Exception):
    """Base class for classified audit failures."""


class RetryableAuditError(AuditError):
    """The audit could not complete and may safely be retried."""


class PermanentAuditError(AuditError):
    """The supplied target or its evidence cannot pass this audit."""


class StaleGenerationError(AuditError):
    """The Issue changed generation while the audit was running."""


@dataclass
class TimelineEvidence:
    events: list[dict[str, Any]]
    pages_fetched: int
    events_seen: int
    duplicate_events_skipped: int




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



def _parse_link_header(value: str | None) -> dict[str, str]:
    """Parse RFC 8288 Link relations sufficiently for GitHub pagination."""
    links: dict[str, str] = {}
    if not value:
        return links

    for part in value.split(","):
        match = re.match(r'\s*<([^>]+)>\s*;(.*)$', part.strip())
        if not match:
            continue
        url, parameters = match.groups()
        rel_match = re.search(r'\brel\s*=\s*"?([^";]+)"?', parameters)
        if rel_match:
            for relation in rel_match.group(1).split():
                links[relation] = url
    return links


def _next_page_url(link_header: str | None) -> str | None:
    return _parse_link_header(link_header).get("next")


class GitHubClient:
    """GitHub REST client supporting read-only audit and gated enforcement writes."""

    def __init__(
        self,
        token: str | None,
        api_url: str = "https://api.github.com",
        timeout: float = 20.0,
    ) -> None:
        self.api_url = api_url.rstrip("/")
        self.timeout = timeout
        self.token = token

    def _validate_next_page_url(self, next_url: str) -> str:
        """Reject pagination URLs that would send credentials to another origin."""
        try:
            expected = urllib.parse.urlsplit(self.api_url)
            candidate = urllib.parse.urlsplit(next_url)
            expected_port = expected.port
            candidate_port = candidate.port
        except ValueError as exc:
            raise PermanentAuditError(
                f"pagination URL has an invalid origin: {next_url!r}"
            ) from exc

        def normalized_port(parsed: urllib.parse.SplitResult, port: int | None) -> int | None:
            if port is not None:
                return port
            if parsed.scheme.lower() == "https":
                return 443
            if parsed.scheme.lower() == "http":
                return 80
            return None

        if (
            not candidate.scheme
            or not candidate.hostname
            or candidate.username is not None
            or candidate.password is not None
            or candidate.scheme.lower() != expected.scheme.lower()
            or candidate.hostname.lower() != (expected.hostname or "").lower()
            or normalized_port(candidate, candidate_port)
            != normalized_port(expected, expected_port)
        ):
            raise PermanentAuditError(
                f"pagination URL is not same-origin with the GitHub API: {next_url!r}"
            )
        return next_url

    def _request(
        self,
        url: str,
        method: str = "GET",
        body: Mapping[str, Any] | None = None,
    ) -> tuple[Any, str | None]:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": API_VERSION,
            "User-Agent": USER_AGENT,
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        data: bytes | None = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"

        request = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                raw = response.read()
                link_header = response.headers.get("Link")
        except urllib.error.HTTPError as exc:
            status = exc.code
            resp_body = ""
            try:
                resp_body = exc.read(2048).decode("utf-8", errors="replace")
            except Exception:
                pass
            message = f"GitHub API HTTP {status}"
            if resp_body:
                message += f": {resp_body}"
            if status in (401, 403, 429) or status >= 500:
                raise RetryableAuditError(message) from exc
            if status in (404, 410, 422):
                raise PermanentAuditError(message) from exc
            raise PermanentAuditError(message) from exc
        except http.client.HTTPException as exc:
            raise RetryableAuditError(
                f"GitHub API transport failure: {exc}"
            ) from exc
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            raise RetryableAuditError(
                f"GitHub API transport failure: {exc}"
            ) from exc

        if not raw:
            return {}, link_header
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RetryableAuditError(
                f"GitHub API returned invalid JSON: {exc}"
            ) from exc
        return payload, link_header

    def get_issue(self, repo: str, issue_number: int) -> dict[str, Any]:
        url = f"{self.api_url}/repos/{repo}/issues/{issue_number}"
        payload, _ = self._request(url)
        if not isinstance(payload, dict):
            raise RetryableAuditError("Issue API response is not a JSON object")
        return payload

    def list_comments(self, repo: str, issue_number: int) -> list[dict[str, Any]]:
        url = (
            f"{self.api_url}/repos/{repo}/issues/{issue_number}/comments"
            f"?per_page={PER_PAGE}&page=1"
        )
        comments: list[dict[str, Any]] = []
        pages = 0
        while True:
            if pages >= MAX_COMMENT_PAGES:
                raise RetryableAuditError(
                    f"comments pagination exceeded {MAX_COMMENT_PAGES} pages"
                )
            payload, link_header = self._request(url)
            pages += 1
            if not isinstance(payload, list):
                raise RetryableAuditError("comments API response is not a JSON array")
            comments.extend(c for c in payload if isinstance(c, dict))
            next_url = _next_page_url(link_header)
            if not next_url:
                break
            url = self._validate_next_page_url(next_url)
        return comments

    def create_comment(self, repo: str, issue_number: int, body: str) -> int:
        url = f"{self.api_url}/repos/{repo}/issues/{issue_number}/comments"
        payload, _ = self._request(url, method="POST", body={"body": body})
        if not isinstance(payload, dict) or not isinstance(payload.get("id"), int):
            raise RetryableAuditError("create comment response missing integer id")
        return int(payload["id"])

    def delete_comment(self, repo: str, comment_id: int) -> None:
        url = f"{self.api_url}/repos/{repo}/issues/comments/{comment_id}"
        self._request(url, method="DELETE")

    def reopen_issue(self, repo: str, issue_number: int) -> dict[str, Any]:
        url = f"{self.api_url}/repos/{repo}/issues/{issue_number}"
        payload, _ = self._request(url, method="PATCH", body={"state": "open"})
        if not isinstance(payload, dict):
            raise RetryableAuditError("reopen Issue response is not a JSON object")
        return payload

    def add_labels(self, repo: str, issue_number: int, labels: Sequence[str]) -> None:
        url = f"{self.api_url}/repos/{repo}/issues/{issue_number}/labels"
        self._request(url, method="POST", body={"labels": list(labels)})

    def compare_commit_to_main(
        self,
        repo: str,
        commit_sha: str,
        main_branch: str = "main",
    ) -> str:
        base = urllib.parse.quote(commit_sha.strip(), safe="")
        head = urllib.parse.quote(main_branch.strip(), safe="")
        url = f"{self.api_url}/repos/{repo}/compare/{base}...{head}"
        try:
            payload, _ = self._request(url)
        except PermanentAuditError as exc:
            message = str(exc)
            if "HTTP 404" in message or "HTTP 422" in message:
                return "not_found"
            raise
        if not isinstance(payload, dict):
            raise RetryableAuditError("compare API response is not a JSON object")
        status = payload.get("status")
        if not isinstance(status, str) or not status.strip():
            raise RetryableAuditError("compare API response missing status")
        return status.strip().lower()

    def get_pull_request(self, repo: str, pr_number: int) -> dict[str, Any]:
        url = f"{self.api_url}/repos/{repo}/pulls/{pr_number}"
        payload, _ = self._request(url)
        if not isinstance(payload, dict):
            raise RetryableAuditError("pull request API response is not a JSON object")
        return payload

    def get_timeline(self, repo: str, issue_number: int) -> TimelineEvidence:
        url = (
            f"{self.api_url}/repos/{repo}/issues/{issue_number}/timeline"
            f"?per_page={PER_PAGE}&page=1"
        )
        events: list[dict[str, Any]] = []
        seen_ids: set[Any] = set()
        pages_fetched = 0
        events_seen = 0
        duplicates = 0
        page_number = 1

        while True:
            if pages_fetched >= MAX_TIMELINE_PAGES:
                raise RetryableAuditError(
                    f"timeline pagination exceeded {MAX_TIMELINE_PAGES} pages"
                )

            payload, link_header = self._request(url)
            pages_fetched += 1
            if not isinstance(payload, list):
                raise RetryableAuditError(
                    "timeline API response is not a JSON array"
                )
            if not payload:
                break

            for event in payload:
                events_seen += 1
                if not isinstance(event, dict):
                    raise PermanentAuditError(
                        "timeline contains a non-object event"
                    )
                event_id = event.get("id")
                is_closed_event = event.get("event") == "closed"
                if is_closed_event and (
                    not isinstance(event_id, int) or isinstance(event_id, bool)
                ):
                    raise PermanentAuditError(
                        "closed event is missing a valid id"
                    )
                if isinstance(event_id, int) and not isinstance(event_id, bool):
                    if event_id in seen_ids:
                        duplicates += 1
                        continue
                    seen_ids.add(event_id)
                events.append(event)

            next_url = _next_page_url(link_header)
            if next_url:
                url = self._validate_next_page_url(next_url)
                page_number += 1
                continue

            if len(payload) < PER_PAGE:
                break

            page_number += 1
            parsed = urllib.parse.urlsplit(url)
            query = urllib.parse.parse_qs(parsed.query)
            query["page"] = [str(page_number)]
            url = urllib.parse.urlunsplit((
                parsed.scheme,
                parsed.netloc,
                parsed.path,
                urllib.parse.urlencode(query, doseq=True),
                parsed.fragment,
            ))

        return TimelineEvidence(
            events=events,
            pages_fetched=pages_fetched,
            events_seen=events_seen,
            duplicate_events_skipped=duplicates,
        )

    def list_closed_issues(
        self, repo: str, max_issues: int, *, since: str | None = None
    ) -> list[dict[str, Any]]:
        return list_closed_issues_paginated(
            self, repo, max_issues, since=since, per_page=PER_PAGE,
            max_pages=MAX_ISSUE_LIST_PAGES, next_page_url_fn=_next_page_url,
            retryable_error_cls=RetryableAuditError, permanent_error_cls=PermanentAuditError,
        )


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

def _write_json(path: str, payload: Mapping[str, Any]) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(destination.name + ".tmp")
    temporary.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    temporary.replace(destination)


def _step_summary(results: Sequence[Any], *, enforce: bool = False) -> str:
    counts: dict[str, int] = {}
    for result in results:
        counts[result.verdict] = counts.get(result.verdict, 0) + 1

    lines = [
        "## Issue Closure Audit",
        "",
        "| Issue | State | Verdict | Closure event | Stale | Error |",
        "|---:|---|---|---:|:---:|---|",
    ]
    for result in results:
        generation = result.closure_generation or {}
        event_id = generation.get("latest_closed_event_id", "")
        error = (result.error or "").replace("|", "\\|").replace("\n", " ")
        lines.append(
            f"| {result.issue_number} | `{result.state.value}` "
            f"| `{result.verdict}` | {event_id} "
            f"| {'yes' if result.stale_generation else 'no'} | {error} |"
        )

    lines.extend(["", "### Totals", ""])
    for verdict in sorted(counts):
        lines.append(f"- `{verdict}`: {counts[verdict]}")
    lines.extend([
        f"- Timeline pages fetched: {sum(r.pages_fetched for r in results)}",
        f"- Timeline events seen: {sum(r.events_seen for r in results)}",
        "- Duplicate events skipped: "
        f"{sum(r.duplicate_events_skipped for r in results)}",
        "",
        (
            "Enforcement mode enabled: closures without merged PR/commit evidence or waiver are reopened."
            if enforce
            else "This workflow performs read-only GitHub API requests."
        ),
        "",
    ])
    return "\n".join(lines)


def _append_step_summary(
    path: str | None,
    results: Sequence[Any],
    *,
    enforce: bool = False,
) -> None:
    if not path:
        return
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("a", encoding="utf-8") as stream:
        stream.write(_step_summary(results, enforce=enforce))


def _load_fixture(path: str) -> FixtureClient:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except OSError as exc:
        raise PermanentAuditError(
            f"cannot read fixture {path!r}: {exc}"
        ) from exc
    except json.JSONDecodeError as exc:
        raise PermanentAuditError(f"fixture is invalid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise PermanentAuditError("fixture root must be a JSON object")
    return FixtureClient(data)


def _validate_repo(repo: str) -> str:
    value = repo.strip()
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", value):
        raise PermanentAuditError(
            "repository must have the OWNER/REPOSITORY form"
        )

    owner, repository = value.split("/", 1)
    if owner in {".", ".."} or repository in {".", ".."}:
        raise PermanentAuditError(
            "repository owner and name must not be dot path segments"
        )
    return value
