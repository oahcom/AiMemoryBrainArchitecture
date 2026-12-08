#!/usr/bin/env python3
"""Atomic GitHub Issue claim & Fail-Open baseline sync CLI for local agents (#2696).

Implements first-writer-wins atomic Issue claiming via GitHub Issue comments:
  1. Checks Issue is open and not already actively claimed by another session.
  2. Posts a structured claim marker comment `<!-- aimba-issue-claim:session=<id> -->`.
  3. Re-reads Issue comments to detect concurrent claim races: the active claim
     comment with the lowest GitHub comment ID wins. Any concurrent loser
     automatically deletes its own claim comment and exits non-zero.
  4. Adds the `in-progress` label on winning claim.
  5. Optional `--sync-baseline` performs a Fail-Open fetch of
     `baseline-digest:baseline-digest.md` into `.aimba/baseline_digest.md`.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import subprocess
import re
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

API_VERSION = "2022-11-28"
USER_AGENT = "aimba-claim-issue/1.0"
CLAIM_LABEL = "in-progress"
DEFAULT_CLAIM_TTL_HOURS = 24.0
CLAIM_MARKER_RE = re.compile(r"<!--\s*aimba-issue-claim:session=([^\s>]+)\s*-->")
RELEASE_MARKER_RE = re.compile(r"<!--\s*aimba-issue-release:session=([^\s>]+)\s*-->")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pure_arch_policy as pap


class ClaimError(RuntimeError):
    """Raised when an atomic Issue claim fails or loses a race."""


@dataclass
class ClaimResult:
    issue_number: int
    session_id: str
    action: str
    comment_id: int | None = None
    winner_session: str | None = None
    baseline_synced: bool = False
    baseline_summary: dict[str, Any] | None = None


class GitHubClaimClient:
    """Minimal GitHub REST client for atomic Issue claiming."""

    def __init__(
        self,
        token: str | None,
        api_url: str = "https://api.github.com",
        timeout: float = 15.0,
    ) -> None:
        self.token = token
        self.api_url = api_url.rstrip("/")
        self.timeout = timeout

    def _request(
        self,
        path: str,
        method: str = "GET",
        body: Mapping[str, Any] | None = None,
    ) -> Any:
        url = f"{self.api_url}{path}"
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": API_VERSION,
            "User-Agent": USER_AGENT,
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        data = json.dumps(body).encode("utf-8") if body is not None else None
        if data is not None:
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read()
        except urllib.error.HTTPError as exc:
            detail = exc.read(1024).decode("utf-8", errors="replace")
            raise ClaimError(f"GitHub API HTTP {exc.code}: {detail}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise ClaimError(f"GitHub API transport error: {exc}") from exc
        return json.loads(raw.decode("utf-8")) if raw else {}

    def get_issue(self, repo: str, issue_number: int) -> dict[str, Any]:
        return dict(self._request(f"/repos/{repo}/issues/{issue_number}"))

    def list_comments(self, repo: str, issue_number: int) -> list[dict[str, Any]]:
        comments: list[dict[str, Any]] = []
        page = 1
        while True:
            data = self._request(
                f"/repos/{repo}/issues/{issue_number}/comments?per_page=100&page={page}"
            )
            batch = [dict(c) for c in (data or []) if isinstance(c, Mapping)]
            comments.extend(batch)
            if len(batch) < 100 or page >= 50:
                break
            page += 1
        return comments

    def create_comment(self, repo: str, issue_number: int, body: str) -> int:
        resp = self._request(
            f"/repos/{repo}/issues/{issue_number}/comments",
            method="POST",
            body={"body": body},
        )
        return int(resp["id"])

    def delete_comment(self, repo: str, comment_id: int) -> None:
        self._request(f"/repos/{repo}/issues/comments/{comment_id}", method="DELETE")

    def add_labels(self, repo: str, issue_number: int, labels: Sequence[str]) -> None:
        self._request(
            f"/repos/{repo}/issues/{issue_number}/labels",
            method="POST",
            body={"labels": list(labels)},
        )

    def remove_label(self, repo: str, issue_number: int, label: str) -> None:
        try:
            self._request(
                f"/repos/{repo}/issues/{issue_number}/labels/{label}",
                method="DELETE",
            )
        except ClaimError:
            pass

    def fetch_baseline_digest(
        self,
        repo: str,
        ref: str = "baseline-digest",
        path: str = "baseline-digest.md",
    ) -> str:
        resp = self._request(f"/repos/{repo}/contents/{path}?ref={ref}")
        encoded = str(resp.get("content") or "")
        return base64.b64decode(encoded).decode("utf-8")


def _is_comment_expired(
    comment: Mapping[str, Any],
    *,
    ttl_hours: float | None,
    now: datetime | None,
) -> bool:
    if ttl_hours is None or ttl_hours <= 0:
        return False
    raw_ts = str(comment.get("created_at") or "").strip()
    if not raw_ts:
        return False
    try:
        ts = datetime.fromisoformat(raw_ts.replace("Z", "+00:00"))
    except ValueError:
        return False
    ref_now = now or datetime.now(timezone.utc)
    return (ref_now - ts).total_seconds() > ttl_hours * 3600.0


def active_claims(
    comments: Sequence[Mapping[str, Any]],
    *,
    ttl_hours: float | None = DEFAULT_CLAIM_TTL_HOURS,
    now: datetime | None = None,
) -> list[tuple[int, str]]:
    """Return active unexpired (comment_id, session_id) pairs ordered by ascending comment_id."""
    released_sessions: set[str] = set()
    claims: list[tuple[int, str]] = []
    ordered = sorted(
        (c for c in comments if isinstance(c.get("id"), int)),
        key=lambda c: int(c["id"]),
    )
    for comment in ordered:
        cid = int(comment["id"])
        body = str(comment.get("body") or "")
        rel = RELEASE_MARKER_RE.search(body)
        if rel:
            released_sessions.add(rel.group(1))
            claims = [(c_id, s_id) for c_id, s_id in claims if s_id != rel.group(1)]
            continue
        clm = CLAIM_MARKER_RE.search(body)
        if clm:
            if _is_comment_expired(comment, ttl_hours=ttl_hours, now=now):
                continue
            sid = clm.group(1)
            released_sessions.discard(sid)
            claims.append((cid, sid))
    return claims


def sync_baseline_fail_open(
    client: Any,
    repo: str,
    dest: Path,
) -> bool:
    """Best-effort Fail-Open baseline digest sync; never raises."""
    try:
        content = client.fetch_baseline_digest(repo)
        if not content.strip():
            return False
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(dest.suffix + ".tmp")
        tmp.write_text(content, encoding="utf-8")
        tmp.replace(dest)
        return True
    except Exception:
        return False


def _extract_baseline_summary(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return None
        return {
            "head_sha": data.get("head_sha"),
            "release_train_rules": data.get("release_train_rules"),
            "architecture_red_lines": data.get("architecture_red_lines"),
            "bilingual_and_ci_rules": data.get("bilingual_and_ci_rules"),
            "active_prompts": data.get("active_prompts"),
        }
    except Exception:
        return None


def claim_issue(
    client: Any,
    repo: str,
    issue_number: int,
    session_id: str,
    *,
    force: bool = False,
    sync_baseline_path: Path | None = None,
) -> ClaimResult:
    """Atomically claim an open GitHub Issue using first-writer-wins comment ordering."""
    baseline_synced = False
    baseline_summary: dict[str, Any] | None = None
    if sync_baseline_path is not None:
        baseline_synced = sync_baseline_fail_open(client, repo, sync_baseline_path)
        if sync_baseline_path.is_file():
            baseline_summary = _extract_baseline_summary(sync_baseline_path)

    issue = client.get_issue(repo, issue_number)
    raw_labels = issue.get("labels")
    if not isinstance(raw_labels, list) or any(
        not isinstance(label, Mapping) or not isinstance(label.get("name"), str) or not label.get("name", "").strip()
        for label in raw_labels
    ):
        raise ClaimError(f"Issue #{issue_number} has missing or malformed labels; refusing claim")
    issue_labels = [str(label["name"]).strip() for label in raw_labels]
    present_blockers = sorted(
        {label.strip().casefold() for label in issue_labels} & pap.ABSOLUTE_BLOCKING_LABELS
    )
    if pap.has_absolute_blocker(issue_labels):
        raise ClaimError(
            f"Issue #{issue_number} is blocked by policy label(s): {', '.join(present_blockers)}"
        )
    if issue.get("state") != "open":
        raise ClaimError(
            f"Issue #{issue_number} is not open (state={issue.get('state')!r})"
        )

    existing = active_claims(client.list_comments(repo, issue_number))
    if existing and not force:
        winner_cid, winner_sid = existing[0]
        if winner_sid == session_id:
            return ClaimResult(
                issue_number=issue_number,
                session_id=session_id,
                action="ALREADY_CLAIMED_BY_SELF",
                comment_id=winner_cid,
                winner_session=winner_sid,
                baseline_synced=baseline_synced,
        baseline_summary=baseline_summary,
            )
        raise ClaimError(
            f"Issue #{issue_number} is already claimed by session {winner_sid!r} "
            f"(comment {winner_cid})"
        )

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    marker = f"<!-- aimba-issue-claim:session={session_id} -->"
    body = (
        f"{marker}\n"
        f"Claimed by session `{session_id}` at `{now}` via atomic claim CLI."
    )
    my_comment_id = client.create_comment(repo, issue_number, body)

    # First-writer-wins race verification: re-read comments and verify we hold the lowest ID.
    post_claims = active_claims(client.list_comments(repo, issue_number))
    if not post_claims:
        raise ClaimError("claim comment disappeared immediately after write")

    winner_cid, winner_sid = post_claims[0]
    if winner_sid != session_id and not force:
        try:
            client.delete_comment(repo, my_comment_id)
        except Exception:
            pass
        raise ClaimError(
            f"Lost concurrent claim race on Issue #{issue_number} to session "
            f"{winner_sid!r} (comment {winner_cid}); rolled back comment {my_comment_id}"
        )

    client.add_labels(repo, issue_number, [CLAIM_LABEL])
    return ClaimResult(
        issue_number=issue_number,
        session_id=session_id,
        action="CLAIMED",
        comment_id=my_comment_id,
        winner_session=session_id,
        baseline_synced=baseline_synced,
        baseline_summary=baseline_summary,
    )


def release_issue(
    client: Any,
    repo: str,
    issue_number: int,
    session_id: str,
) -> ClaimResult:
    """Release an active Issue claim held by `session_id`."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    body = (
        f"<!-- aimba-issue-release:session={session_id} -->\n"
        f"Released claim by session `{session_id}` at `{now}`."
    )
    cid = client.create_comment(repo, issue_number, body)
    client.remove_label(repo, issue_number, CLAIM_LABEL)
    return ClaimResult(
        issue_number=issue_number,
        session_id=session_id,
        action="RELEASED",
        comment_id=cid,
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Atomic GitHub Issue claim & Fail-Open baseline sync CLI."
    )
    parser.add_argument(
        "--repo",
        default=os.environ.get("GITHUB_REPOSITORY", "oahcom/AiMemoryBrainArchitecture"),
    )
    parser.add_argument("--issue", type=int, required=True, help="GitHub Issue number")
    parser.add_argument("--session", required=True, help="Unique agent session ID")
    parser.add_argument("--release", action="store_true", help="Release an active claim")
    parser.add_argument("--force", action="store_true", help="Override existing claim")
    parser.add_argument(
        "--sync-baseline",
        default=".aimba/baseline_digest.md",
        help="Path for Fail-Open baseline digest sync (empty string to skip)",
    )
    return parser


def _resolve_github_token() -> str | None:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        return token.strip() or None
    try:
        proc = subprocess.run(
            ["gh", "auth", "token"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return proc.stdout.strip()
    except OSError:
        pass
    return None


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    token = _resolve_github_token()
    client = GitHubClaimClient(token=token)
    try:
        if args.release:
            res = release_issue(client, args.repo, args.issue, args.session)
        else:
            sync_path = Path(args.sync_baseline) if args.sync_baseline else None
            res = claim_issue(
                client,
                args.repo,
                args.issue,
                args.session,
                force=bool(args.force),
                sync_baseline_path=sync_path,
            )
    except ClaimError as exc:
        print(f"claim_issue error: {exc}", file=sys.stderr)
        return 1

    print(
        json.dumps(
            {
                "issue_number": res.issue_number,
                "session_id": res.session_id,
                "action": res.action,
                "comment_id": res.comment_id,
                "winner_session": res.winner_session,
                "baseline_synced": res.baseline_synced,
                "baseline_summary": res.baseline_summary,
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
