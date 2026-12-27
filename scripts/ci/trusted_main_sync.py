#!/usr/bin/env python3
"""Fail-closed 5-hard-proof verifier for zero-diff main -> release/* sync PRs.

Used by PR-Issue linkage, GOV-DOC-001, and Test reachability gates to exempt
pure, trusted `main -> release/YYYY-MM-DD` back-sync PRs without weakening
normal PR governance or allowing branch-name-only bypasses.

All five proofs MUST hold simultaneously (fail-closed on any missing/invalid
input, shallow checkout, git error, or unverifiable commit identity):
  1. Same-repo `pull_request` event (`head.repo == base.repo == repository`).
  2. `base.ref` matches `release/YYYY-MM-DD` with a valid calendar date.
  3. `head.ref` matches `sync/main-to-release-YYYY-MM-DD` with a valid date
     that strictly matches `base.ref`'s `YYYY-MM-DD`.
  4. PR author and all non-`origin/main` commit authors/committers are in the
     trusted release-train login set (`web-flow` allowed as committer).
  5. Zero extra file changes relative to `origin/main` and `base` (`head_sha`
     is an ancestor of `origin/main`, OR a clean 2-parent merge of an ancestor
     of `base` and an ancestor of `origin/main` whose `merge-tree --write-tree`
     equals `head_sha^{tree}`).
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import os
import re
import subprocess
import sys
from typing import AbstractSet, Callable, Mapping, Sequence
from urllib import error as urlerror
from urllib import parse as urlparse
from urllib import request as urlrequest

try:
    from markdown_strip import parse_iso_calendar_date
except ModuleNotFoundError:
    from scripts.ci.markdown_strip import parse_iso_calendar_date

RELEASE_BRANCH_RE = re.compile(r"^release/(\d{4}-\d{2}-\d{2})$")
SYNC_HEAD_BRANCH_RE = re.compile(r"^sync/main-to-release-(\d{4}-\d{2}-\d{2})$")
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
DEFAULT_TRUSTED_LOGINS: frozenset[str] = frozenset(
    {
        "oahcom",
        "aimba-release-train",
        "github-actions[bot]",
    }
)
TRUSTED_COMMITTER_EXTRAS: frozenset[str] = frozenset({"web-flow"})
MAX_NON_MAIN_COMMITS = 20


@dataclass(frozen=True)
class TrustedMainSyncDecision:
    exempt: bool
    reason: str
    proof_code: str
    pr_number: int | None = None
    base_ref: str = ""
    head_ref: str = ""
    base_sha: str = ""
    head_sha: str = ""
    main_sha: str = ""


def resolve_trusted_logins(
    trusted_logins: AbstractSet[str] | None = None,
    env_value: str | None = None,
) -> frozenset[str]:
    if trusted_logins is not None:
        return frozenset(
            cleaned
            for item in trusted_logins
            if (cleaned := str(item).strip().lower())
        )
    merged = {x.strip().lower() for x in DEFAULT_TRUSTED_LOGINS if x.strip()}
    raw_env = (
        os.environ.get("AIMBA_OWNER_GATE_TRUSTED_LOGINS", "")
        if env_value is None
        else env_value
    )
    for item in raw_env.split(","):
        cleaned = item.strip().lower()
        if cleaned:
            merged.add(cleaned)
    return frozenset(merged)


def _run_git(repo_root: str, args: Sequence[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", repo_root, *args],
        capture_output=True,
        text=True,
        check=False,
    )


def _git_commit_sha(repo_root: str, rev: str) -> str | None:
    proc = _run_git(repo_root, ["rev-parse", "--verify", f"{rev}^{{commit}}"])
    if proc.returncode != 0:
        return None
    sha = proc.stdout.strip().lower()
    return sha if SHA_RE.fullmatch(sha) else None


def _git_tree_sha(repo_root: str, rev: str) -> str | None:
    proc = _run_git(repo_root, ["rev-parse", "--verify", f"{rev}^{{tree}}"])
    if proc.returncode != 0:
        return None
    sha = proc.stdout.strip().lower()
    return sha if SHA_RE.fullmatch(sha) else None


def _git_is_ancestor(repo_root: str, ancestor: str, descendant: str) -> bool:
    proc = _run_git(repo_root, ["merge-base", "--is-ancestor", ancestor, descendant])
    return proc.returncode == 0


def _fetch_github_commit(
    repository: str,
    sha: str,
    token: str,
    api_base: str = "https://api.github.com",
) -> Mapping[str, object]:
    url = (
        f"{api_base.rstrip('/')}/repos/{repository}/commits/"
        f"{urlparse.quote(sha, safe='')}"
    )
    req = urlrequest.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "aimba-trusted-main-sync",
        },
        method="GET",
    )
    with urlrequest.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if not isinstance(data, Mapping):
        raise ValueError(f"GitHub commit API returned non-object for {sha}")
    return data


def _deny(
    code: str,
    reason: str,
    *,
    pr_number: int | None = None,
    base_ref: str = "",
    head_ref: str = "",
    base_sha: str = "",
    head_sha: str = "",
    main_sha: str = "",
) -> TrustedMainSyncDecision:
    return TrustedMainSyncDecision(
        exempt=False,
        reason=reason,
        proof_code=code,
        pr_number=pr_number,
        base_ref=base_ref,
        head_ref=head_ref,
        base_sha=base_sha,
        head_sha=head_sha,
        main_sha=main_sha,
    )


def evaluate_trusted_main_sync(
    payload: Mapping[str, object],
    *,
    event_name: str,
    repository: str,
    repo_root: str = ".",
    main_ref: str = "origin/main",
    trusted_logins: AbstractSet[str] | None = None,
    github_token: str | None = None,
    api_base: str = "https://api.github.com",
    commit_fetcher: Callable[[str], Mapping[str, object]] | None = None,
) -> TrustedMainSyncDecision:
    """Evaluate all 5 hard proofs for a trusted zero-diff main->release/* sync PR."""
    # Proof 1: Same-repo pull_request event (reject forks and non-PR events).
    if event_name != "pull_request":
        return _deny("DENY_EVENT_NAME", f"event_name must be 'pull_request', got {event_name!r}")
    pr = payload.get("pull_request")
    if not isinstance(pr, Mapping):
        return _deny("DENY_MISSING_PR", "event payload missing pull_request object")

    raw_num = pr.get("number")
    pr_number = int(raw_num) if isinstance(raw_num, int) else None
    repo_norm = (repository or "").strip().lower()
    base_obj = pr.get("base") if isinstance(pr.get("base"), Mapping) else {}
    head_obj = pr.get("head") if isinstance(pr.get("head"), Mapping) else {}
    base_ref = str(base_obj.get("ref") or "").strip()
    head_ref = str(head_obj.get("ref") or "").strip()
    base_sha = str(base_obj.get("sha") or "").strip().lower()
    head_sha = str(head_obj.get("sha") or "").strip().lower()
    base_repo = str(((base_obj.get("repo") or {}) if isinstance(base_obj.get("repo"), Mapping) else {}).get("full_name") or "").strip().lower()
    head_repo = str(((head_obj.get("repo") or {}) if isinstance(head_obj.get("repo"), Mapping) else {}).get("full_name") or "").strip().lower()

    if not repo_norm or not base_repo or not head_repo or head_repo != base_repo or head_repo != repo_norm:
        return _deny(
            "DENY_NOT_SAME_REPO",
            f"fork or repo mismatch: head_repo={head_repo!r}, base_repo={base_repo!r}, repository={repo_norm!r}",
            pr_number=pr_number,
            base_ref=base_ref,
            head_ref=head_ref,
            base_sha=base_sha,
            head_sha=head_sha,
        )

    # Proof 2: base.ref matches release/YYYY-MM-DD with a valid calendar date.
    base_match = RELEASE_BRANCH_RE.fullmatch(base_ref)
    if not base_match or parse_iso_calendar_date(base_match.group(1)) is None:
        return _deny(
            "DENY_BASE_REF",
            f"base.ref {base_ref!r} does not match valid release/YYYY-MM-DD",
            pr_number=pr_number,
            base_ref=base_ref,
            head_ref=head_ref,
            base_sha=base_sha,
            head_sha=head_sha,
        )

    # Proof 3: head.ref matches sync/main-to-release-YYYY-MM-DD with a valid date.
    head_match = SYNC_HEAD_BRANCH_RE.fullmatch(head_ref)
    if not head_match or parse_iso_calendar_date(head_match.group(1)) is None:
        return _deny(
            "DENY_HEAD_REF",
            f"head.ref {head_ref!r} does not match valid sync/main-to-release-YYYY-MM-DD",
            pr_number=pr_number,
            base_ref=base_ref,
            head_ref=head_ref,
            base_sha=base_sha,
            head_sha=head_sha,
        )
    if base_match.group(1) != head_match.group(1):
        return _deny(
            "DENY_DATE_MISMATCH",
            f"base.ref date {base_match.group(1)!r} does not match head.ref date {head_match.group(1)!r}",
            pr_number=pr_number,
            base_ref=base_ref,
            head_ref=head_ref,
            base_sha=base_sha,
            head_sha=head_sha,
        )

    # Proof 4 (part A): PR author must belong to trusted release-train logins.
    allowed = resolve_trusted_logins(trusted_logins)
    pr_user = pr.get("user") if isinstance(pr.get("user"), Mapping) else {}
    pr_author = str(pr_user.get("login") or "").strip().lower()
    if not pr_author or pr_author not in allowed:
        return _deny(
            "DENY_UNTRUSTED_PR_AUTHOR",
            f"PR author {pr_author!r} is not in trusted login set",
            pr_number=pr_number,
            base_ref=base_ref,
            head_ref=head_ref,
            base_sha=base_sha,
            head_sha=head_sha,
        )

    # Git history completeness & commit resolution (fail-closed on shallow repo).
    if not SHA_RE.fullmatch(base_sha) or not SHA_RE.fullmatch(head_sha):
        return _deny(
            "DENY_INVALID_SHA",
            f"invalid base/head SHA: base={base_sha!r}, head={head_sha!r}",
            pr_number=pr_number,
            base_ref=base_ref,
            head_ref=head_ref,
            base_sha=base_sha,
            head_sha=head_sha,
        )
    shallow_proc = _run_git(repo_root, ["rev-parse", "--is-shallow-repository"])
    if shallow_proc.returncode != 0 or shallow_proc.stdout.strip().lower() != "false":
        return _deny(
            "DENY_SHALLOW_OR_BAD_REPO",
            f"refusing exemption on shallow or unreadable git repository ({repo_root})",
            pr_number=pr_number,
            base_ref=base_ref,
            head_ref=head_ref,
            base_sha=base_sha,
            head_sha=head_sha,
        )
    main_sha = _git_commit_sha(repo_root, main_ref)
    if not main_sha:
        return _deny(
            "DENY_MAIN_REF_MISSING",
            f"unable to resolve main_ref {main_ref!r} to a commit",
            pr_number=pr_number,
            base_ref=base_ref,
            head_ref=head_ref,
            base_sha=base_sha,
            head_sha=head_sha,
        )
    if not _git_commit_sha(repo_root, base_sha) or not _git_commit_sha(repo_root, head_sha):
        return _deny(
            "DENY_COMMIT_MISSING",
            f"base_sha ({base_sha}) or head_sha ({head_sha}) missing from local git history",
            pr_number=pr_number,
            base_ref=base_ref,
            head_ref=head_ref,
            base_sha=base_sha,
            head_sha=head_sha,
            main_sha=main_sha,
        )

    # Proof 4 (part B): Verify every non-main commit's author and committer via API.
    non_main_proc = _run_git(
        repo_root, ["rev-list", f"{base_sha}..{head_sha}", "--not", main_sha]
    )
    if non_main_proc.returncode != 0:
        return _deny(
            "DENY_GIT_REV_LIST_FAILED",
            f"git rev-list failed: {non_main_proc.stderr.strip()}",
            pr_number=pr_number,
            base_ref=base_ref,
            head_ref=head_ref,
            base_sha=base_sha,
            head_sha=head_sha,
            main_sha=main_sha,
        )
    non_main_commits = [
        line.strip().lower()
        for line in non_main_proc.stdout.splitlines()
        if line.strip()
    ]
    if len(non_main_commits) > MAX_NON_MAIN_COMMITS:
        return _deny(
            "DENY_TOO_MANY_NON_MAIN_COMMITS",
            f"non-main commit count {len(non_main_commits)} exceeds cap {MAX_NON_MAIN_COMMITS}",
            pr_number=pr_number,
            base_ref=base_ref,
            head_ref=head_ref,
            base_sha=base_sha,
            head_sha=head_sha,
            main_sha=main_sha,
        )
    if non_main_commits:
        token = github_token if github_token is not None else (
            os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
        )
        fetcher = commit_fetcher
        if fetcher is None:
            if not token:
                return _deny(
                    "DENY_UNVERIFIABLE_COMMITTER",
                    "GITHUB_TOKEN unavailable to verify non-main commit author/committer",
                    pr_number=pr_number,
                    base_ref=base_ref,
                    head_ref=head_ref,
                    base_sha=base_sha,
                    head_sha=head_sha,
                    main_sha=main_sha,
                )
            fetcher = lambda sha: _fetch_github_commit(repository, sha, token, api_base)
        allowed_committers = allowed | TRUSTED_COMMITTER_EXTRAS
        for commit_sha in non_main_commits:
            try:
                meta = fetcher(commit_sha)
            except (OSError, ValueError, urlerror.URLError) as exc:
                return _deny(
                    "DENY_COMMIT_API_ERROR",
                    f"failed to verify commit {commit_sha} via GitHub API: {exc}",
                    pr_number=pr_number,
                    base_ref=base_ref,
                    head_ref=head_ref,
                    base_sha=base_sha,
                    head_sha=head_sha,
                    main_sha=main_sha,
                )
            c_author_obj = meta.get("author") if isinstance(meta.get("author"), Mapping) else {}
            c_committer_obj = meta.get("committer") if isinstance(meta.get("committer"), Mapping) else {}
            c_author = str(c_author_obj.get("login") or "").strip().lower()
            c_committer = str(c_committer_obj.get("login") or "").strip().lower()
            if c_author not in allowed or c_committer not in allowed_committers:
                return _deny(
                    "DENY_UNTRUSTED_COMMIT_IDENTITY",
                    f"non-main commit {commit_sha} has untrusted identity "
                    f"(author={c_author!r}, committer={c_committer!r})",
                    pr_number=pr_number,
                    base_ref=base_ref,
                    head_ref=head_ref,
                    base_sha=base_sha,
                    head_sha=head_sha,
                    main_sha=main_sha,
                )

    # Proof 5 (core defense): Zero extra file changes relative to origin/main & base.
    # Path A: head_sha is directly an ancestor of origin/main (pure main history).
    if _git_is_ancestor(repo_root, head_sha, main_sha):
        return TrustedMainSyncDecision(
            exempt=True,
            reason=(
                f"5-proof verified zero-diff main->release sync "
                f"(head {head_sha[:12]} is an ancestor of {main_ref} {main_sha[:12]})"
            ),
            proof_code="EXEMPT_MAIN_ANCESTOR",
            pr_number=pr_number,
            base_ref=base_ref,
            head_ref=head_ref,
            base_sha=base_sha,
            head_sha=head_sha,
            main_sha=main_sha,
        )

    # Path B: head_sha is a clean 2-parent merge of (ancestor of base, ancestor of main)
    # whose mechanical `git merge-tree --write-tree p1 p2` matches head_sha^{tree}.
    parents_proc = _run_git(repo_root, ["rev-list", "--parents", "-n", "1", head_sha])
    if parents_proc.returncode != 0:
        return _deny(
            "DENY_GIT_PARENTS_FAILED",
            f"failed to inspect parents of {head_sha}",
            pr_number=pr_number,
            base_ref=base_ref,
            head_ref=head_ref,
            base_sha=base_sha,
            head_sha=head_sha,
            main_sha=main_sha,
        )
    tokens = parents_proc.stdout.strip().split()
    if len(tokens) != 3 or tokens[0].lower() != head_sha:
        return _deny(
            "DENY_EXTRA_FILE_CHANGES",
            f"head {head_sha[:12]} is neither an ancestor of {main_ref} nor a 2-parent merge commit",
            pr_number=pr_number,
            base_ref=base_ref,
            head_ref=head_ref,
            base_sha=base_sha,
            head_sha=head_sha,
            main_sha=main_sha,
        )
    p1, p2 = tokens[1].lower(), tokens[2].lower()
    parents_match = (
        (_git_is_ancestor(repo_root, p1, base_sha) and _git_is_ancestor(repo_root, p2, main_sha))
        or (_git_is_ancestor(repo_root, p2, base_sha) and _git_is_ancestor(repo_root, p1, main_sha))
    )
    if not parents_match:
        return _deny(
            "DENY_EXTRA_OR_UNVERIFIED_PARENTS",
            f"merge commit {head_sha[:12]} parents ({p1[:12]}, {p2[:12]}) do not map strictly to (base, {main_ref})",
            pr_number=pr_number,
            base_ref=base_ref,
            head_ref=head_ref,
            base_sha=base_sha,
            head_sha=head_sha,
            main_sha=main_sha,
        )
    merge_tree_proc = _run_git(repo_root, ["merge-tree", "--write-tree", p1, p2])
    if merge_tree_proc.returncode != 0:
        return _deny(
            "DENY_NON_CLEAN_MERGE",
            f"merge-tree --write-tree failed for ({p1[:12]}, {p2[:12]})",
            pr_number=pr_number,
            base_ref=base_ref,
            head_ref=head_ref,
            base_sha=base_sha,
            head_sha=head_sha,
            main_sha=main_sha,
        )
    expected_tree = merge_tree_proc.stdout.splitlines()[0].strip().lower() if merge_tree_proc.stdout.strip() else ""
    actual_tree = _git_tree_sha(repo_root, head_sha) or ""
    if not SHA_RE.fullmatch(expected_tree) or expected_tree != actual_tree:
        return _deny(
            "DENY_EXTRA_FILE_CHANGES",
            f"merge commit {head_sha[:12]} tree {actual_tree[:12]} differs from clean merge-tree {expected_tree[:12]} (extra/manual edits detected)",
            pr_number=pr_number,
            base_ref=base_ref,
            head_ref=head_ref,
            base_sha=base_sha,
            head_sha=head_sha,
            main_sha=main_sha,
        )

    return TrustedMainSyncDecision(
        exempt=True,
        reason=(
            f"5-proof verified zero-diff main->release sync "
            f"(clean 2-parent merge {head_sha[:12]} tree={actual_tree[:12]} matches merge-tree of {p1[:12]} and {p2[:12]})"
        ),
        proof_code="EXEMPT_CLEAN_MAIN_MERGE",
        pr_number=pr_number,
        base_ref=base_ref,
        head_ref=head_ref,
        base_sha=base_sha,
        head_sha=head_sha,
        main_sha=main_sha,
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--event-path", default=os.environ.get("GITHUB_EVENT_PATH", ""))
    parser.add_argument("--event-name", default=os.environ.get("GITHUB_EVENT_NAME", ""))
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""))
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--main-ref", default="origin/main")
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)

    if not args.event_path or not os.path.isfile(args.event_path):
        decision = _deny("DENY_MISSING_EVENT_PATH", f"event path missing or unreadable: {args.event_path!r}")
    else:
        try:
            with open(args.event_path, encoding="utf-8") as fh:
                payload = json.load(fh)
            if not isinstance(payload, Mapping):
                raise ValueError("event payload is not a JSON object")
        except (OSError, ValueError) as exc:
            decision = _deny("DENY_BAD_EVENT_PAYLOAD", f"failed to read event payload: {exc}")
        else:
            decision = evaluate_trusted_main_sync(
                payload,
                event_name=args.event_name,
                repository=args.repo,
                repo_root=args.repo_root,
                main_ref=args.main_ref,
            )

    if args.as_json:
        print(
            json.dumps(
                {
                    "exempt": decision.exempt,
                    "proof_code": decision.proof_code,
                    "reason": decision.reason,
                    "pr_number": decision.pr_number,
                    "base_ref": decision.base_ref,
                    "head_ref": decision.head_ref,
                    "base_sha": decision.base_sha,
                    "head_sha": decision.head_sha,
                    "main_sha": decision.main_sha,
                },
                sort_keys=True,
            )
        )
    else:
        stream = sys.stdout if decision.exempt else sys.stderr
        print(f"{decision.proof_code}: {decision.reason}", file=stream)
    return 0 if decision.exempt else 1


if __name__ == "__main__":
    raise SystemExit(main())
