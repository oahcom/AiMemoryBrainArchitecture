#!/usr/bin/env python3
"""Mainline-promotable copy of the fail-closed 5-hard-proof sync verifier.

This additive module carries the release-empty 5-proof subsystem to main without
reopening release/modify conflicts. The canonical release gate keeps using
scripts/ci/trusted_main_sync.py with identical proof semantics.

Fail-closed 5-hard-proof verifier for zero-diff main -> release/* sync PRs.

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
  5. Zero extra file changes relative to the CURRENT `base_sha` and CURRENT
     `main_sha`. Path A/B use the clean mechanical
     `git merge-tree --write-tree base_sha main_sha`. A main ancestor head must
     merge with the current base to that exact tree; a 2-parent clean merge
     snapshot must have exactly that tree. A release-train single-parent linear
     sync commit (parent `base`/ancestor, unique valid `Synced-Main-SHA` trailer
     ancestor of current main) uses the incremental
     `git merge-tree --write-tree --merge-base=<prev trusted sync marker>
     base_sha main_sha` (or the default merge-base when no previous marker
     exists) and must have exactly that tree; when the incremental merge
     conflicts it must have exactly the deterministic `-X ours` tree (keeping
     release-side conflicted paths while still applying non-conflicting main
     changes). Any stale snapshot tree is denied with
     `DENY_STALE_MAIN_SNAPSHOT`.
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
SYNCED_MAIN_TRAILER_KEY = "Synced-Main-SHA"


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


def _git_parents(repo_root: str, rev: str) -> list[str] | None:
    proc = _run_git(repo_root, ["rev-list", "--parents", "-n", "1", rev])
    if proc.returncode != 0:
        return None
    tokens = proc.stdout.strip().split()
    if not tokens or tokens[0].lower() != rev.lower():
        return None
    return [token.lower() for token in tokens[1:]]


def _git_trailer_values(repo_root: str, rev: str, key: str) -> list[str] | None:
    proc = _run_git(
        repo_root,
        ["show", "-s", f"--format=%(trailers:key={key},valueonly)", rev],
    )
    if proc.returncode != 0:
        return None
    return [line.strip().lower() for line in proc.stdout.splitlines() if line.strip()]


def _commit_identity_trusted(
    commit_fetcher: Callable[[str], Mapping[str, object]],
    commit_sha: str,
    allowed_author: AbstractSet[str],
    allowed_committer: AbstractSet[str],
) -> bool:
    try:
        meta = commit_fetcher(commit_sha)
    except (OSError, ValueError, urlerror.URLError):
        return False
    if not isinstance(meta, Mapping):
        return False
    author_obj = meta.get("author") if isinstance(meta.get("author"), Mapping) else {}
    committer_obj = meta.get("committer") if isinstance(meta.get("committer"), Mapping) else {}
    author = str(author_obj.get("login") or "").strip().lower()
    committer = str(committer_obj.get("login") or "").strip().lower()
    return author in allowed_author and committer in allowed_committer


def _merge_tree_conflict_paths(stdout: str) -> list[str]:
    """Extract conflicted paths from `git merge-tree --write-tree` output.

    An empty result is treated as an unparseable/fail-closed merge by callers.
    """
    paths: list[str] = []
    for line in stdout.splitlines()[1:]:
        if "\t" not in line:
            continue
        meta, raw_path = line.split("\t", 1)
        tokens = meta.split()
        path = raw_path.strip()
        if len(tokens) < 3 or not tokens[-1].isdigit() or not path:
            continue
        if path.startswith("/") or ".." in path.split("/"):
            continue
        if path not in paths:
            paths.append(path)
    return paths


def _is_valid_incremental_base(
    repo_root: str,
    *,
    prev_sha: str,
    main_sha: str,
    release_sha: str,
    merge_base: str,
) -> bool:
    if prev_sha == main_sha or not SHA_RE.fullmatch(prev_sha):
        return False
    if _git_commit_sha(repo_root, prev_sha) != prev_sha:
        return False
    if not _git_is_ancestor(repo_root, prev_sha, main_sha):
        return False
    if _git_is_ancestor(repo_root, prev_sha, release_sha):
        return False
    fp_proc = _run_git(repo_root, ["rev-list", "--first-parent", f"{merge_base}..{main_sha}"])
    if fp_proc.returncode != 0:
        return False
    return prev_sha in {line.strip().lower() for line in fp_proc.stdout.splitlines() if line.strip()}


def _find_previous_trusted_synced_main_sha(
    repo_root: str,
    *,
    release_sha: str,
    main_sha: str,
    allowed_author: AbstractSet[str],
    allowed_committer: AbstractSet[str],
    commit_fetcher: Callable[[str], Mapping[str, object]] | None,
) -> str | None:
    """Mirror release_train_main_sync._find_latest_trusted_synced_main_sha."""
    if commit_fetcher is None:
        return None
    mb_proc = _run_git(repo_root, ["merge-base", main_sha, release_sha])
    if mb_proc.returncode != 0:
        return None
    merge_base = mb_proc.stdout.strip().lower()
    if not SHA_RE.fullmatch(merge_base):
        return None
    log_proc = _run_git(
        repo_root,
        [
            "log",
            "--first-parent",
            "--format=%x1e%H%x1f%(trailers:key=Synced-Main-SHA,valueonly)",
            f"{merge_base}..{release_sha}",
        ],
    )
    if log_proc.returncode != 0:
        return None
    for record in log_proc.stdout.split("\x1e"):
        if not record.strip():
            continue
        parts = record.split("\x1f", 1)
        if len(parts) != 2:
            continue
        commit_sha = parts[0].strip().lower()
        raw_vals = [line.strip().lower() for line in parts[1].splitlines() if line.strip()]
        if not raw_vals or not SHA_RE.fullmatch(commit_sha):
            continue
        if not _commit_identity_trusted(commit_fetcher, commit_sha, allowed_author, allowed_committer):
            continue
        if any(not SHA_RE.fullmatch(val) for val in raw_vals) or len(set(raw_vals)) != 1:
            return None
        prev_sha = raw_vals[-1]
        if _is_valid_incremental_base(
            repo_root,
            prev_sha=prev_sha,
            main_sha=main_sha,
            release_sha=release_sha,
            merge_base=merge_base,
        ):
            return prev_sha
        return None
    return None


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
    allowed_committers = allowed | TRUSTED_COMMITTER_EXTRAS
    fetcher: Callable[[str], Mapping[str, object]] | None = commit_fetcher
    if non_main_commits:
        token = github_token if github_token is not None else (
            os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
        )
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

    # Proof 5 (core defense): Zero extra file changes relative to current
    # base_sha and current main_sha. Ancestry alone is not enough: a stale
    # snapshot could re-introduce content main has since reverted.
    # Path A/B use the default DAG merge-base; Path C is an incremental
    # release-train sync and must use the previous trusted sync marker as
    # --merge-base (computed below), not the default DAG merge-base.
    actual_tree = _git_tree_sha(repo_root, head_sha) or ""
    default_merge_proc = _run_git(
        repo_root, ["merge-tree", "--write-tree", base_sha, main_sha]
    )
    default_clean_tree = (
        default_merge_proc.stdout.splitlines()[0].strip().lower()
        if default_merge_proc.returncode == 0 and default_merge_proc.stdout.strip()
        else ""
    )
    default_merge_clean = SHA_RE.fullmatch(default_clean_tree) is not None

    # Path A: head_sha is directly an ancestor of origin/main (pure main history).
    # Require merging that snapshot into the current base to equal the current
    # base/main merge-tree; an older main ancestor with different content is stale.
    if _git_is_ancestor(repo_root, head_sha, main_sha):
        if not default_merge_clean:
            return _deny(
                "DENY_NON_CLEAN_MERGE",
                f"current base/main merge-tree ({base_sha[:12]}, {main_sha[:12]}) is not clean; "
                "only release-train single-parent sync commits may resolve conflicts",
                pr_number=pr_number,
                base_ref=base_ref,
                head_ref=head_ref,
                base_sha=base_sha,
                head_sha=head_sha,
                main_sha=main_sha,
            )
        head_merge_proc = _run_git(
            repo_root, ["merge-tree", "--write-tree", base_sha, head_sha]
        )
        head_merge_tree = (
            head_merge_proc.stdout.splitlines()[0].strip().lower()
            if head_merge_proc.returncode == 0 and head_merge_proc.stdout.strip()
            else ""
        )
        if not SHA_RE.fullmatch(head_merge_tree) or head_merge_tree != default_clean_tree:
            return _deny(
                "DENY_STALE_MAIN_SNAPSHOT",
                f"head {head_sha[:12]} is an ancestor of {main_ref} {main_sha[:12]} but its merge "
                f"with base {base_sha[:12]} ({head_merge_tree[:12] or 'conflict'}) does not equal "
                f"current base/main merge-tree {default_clean_tree[:12]} (stale main snapshot)",
                pr_number=pr_number,
                base_ref=base_ref,
                head_ref=head_ref,
                base_sha=base_sha,
                head_sha=head_sha,
                main_sha=main_sha,
            )
        head_tree = _git_tree_sha(repo_root, head_sha) or ""
        main_tree = _git_tree_sha(repo_root, main_sha) or ""
        if (
            not SHA_RE.fullmatch(head_tree)
            or not SHA_RE.fullmatch(main_tree)
            or head_tree != main_tree
        ):
            return _deny(
                "DENY_STALE_MAIN_SNAPSHOT",
                f"head {head_sha[:12]} is an ancestor of {main_ref} {main_sha[:12]} but head tree "
                f"{head_tree[:12]} differs from current main tree {main_tree[:12]} "
                "(stale main snapshot)",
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
                f"(head {head_sha[:12]} is an ancestor of {main_ref} {main_sha[:12]} and its merge "
                f"with base matches current base/main merge-tree {default_clean_tree[:12]})"
            ),
            proof_code="EXEMPT_MAIN_ANCESTOR",
            pr_number=pr_number,
            base_ref=base_ref,
            head_ref=head_ref,
            base_sha=base_sha,
            head_sha=head_sha,
            main_sha=main_sha,
        )

    parents = _git_parents(repo_root, head_sha)
    if parents is None:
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

    # Path C: release-train linear sync commit shape.
    # release_train_main_sync._create_linear_sync_commit writes a single-parent
    # commit (parent == release tip) with a Synced-Main-SHA trailer and the tree
    # produced by replaying/incrementally merging main since the last trusted
    # sync marker. Verify exactly that invariant; anything else fails closed.
    if len(parents) == 1:
        parent_sha = parents[0]
        if not _git_is_ancestor(repo_root, parent_sha, base_sha):
            return _deny(
                "DENY_EXTRA_FILE_CHANGES",
                f"single-parent head {head_sha[:12]} parent {parent_sha[:12]} is not {base_sha[:12]} or an ancestor of base",
                pr_number=pr_number,
                base_ref=base_ref,
                head_ref=head_ref,
                base_sha=base_sha,
                head_sha=head_sha,
                main_sha=main_sha,
            )
        trailer_vals = _git_trailer_values(repo_root, head_sha, SYNCED_MAIN_TRAILER_KEY)
        if (
            trailer_vals is None
            or not trailer_vals
            or any(not SHA_RE.fullmatch(val) for val in trailer_vals)
            or len(set(trailer_vals)) != 1
        ):
            return _deny(
                "DENY_EXTRA_FILE_CHANGES",
                f"single-parent head {head_sha[:12]} lacks exactly one valid Synced-Main-SHA trailer",
                pr_number=pr_number,
                base_ref=base_ref,
                head_ref=head_ref,
                base_sha=base_sha,
                head_sha=head_sha,
                main_sha=main_sha,
            )
        synced_main_sha = trailer_vals[-1]
        if not _git_commit_sha(repo_root, synced_main_sha) or not _git_is_ancestor(
            repo_root, synced_main_sha, main_sha
        ):
            return _deny(
                "DENY_EXTRA_FILE_CHANGES",
                f"single-parent sync trailer Synced-Main-SHA {synced_main_sha[:12]} is not an ancestor of {main_ref} {main_sha[:12]}",
                pr_number=pr_number,
                base_ref=base_ref,
                head_ref=head_ref,
                base_sha=base_sha,
                head_sha=head_sha,
                main_sha=main_sha,
            )
        prev_synced_main = _find_previous_trusted_synced_main_sha(
            repo_root,
            release_sha=base_sha,
            main_sha=main_sha,
            allowed_author=allowed,
            allowed_committer=allowed_committers,
            commit_fetcher=fetcher,
        )
        merge_tree_args = ["merge-tree", "--write-tree"]
        if prev_synced_main:
            merge_tree_args.append(f"--merge-base={prev_synced_main}")
        merge_tree_args.extend([base_sha, main_sha])
        merge_tree_proc = _run_git(repo_root, merge_tree_args)
        merge_base_note = (
            f" merge-base={prev_synced_main[:12]}" if prev_synced_main else " merge-base=default"
        )
        if merge_tree_proc.returncode == 0:
            expected_tree = (
                merge_tree_proc.stdout.splitlines()[0].strip().lower()
                if merge_tree_proc.stdout.strip()
                else ""
            )
            if SHA_RE.fullmatch(expected_tree) and expected_tree == actual_tree:
                return TrustedMainSyncDecision(
                    exempt=True,
                    reason=(
                        f"5-proof verified zero-diff main->release sync "
                        f"(single-parent train sync {head_sha[:12]} parent={parent_sha[:12]} "
                        f"synced-main={synced_main_sha[:12]} tree={actual_tree[:12]} "
                        f"matches clean incremental merge-tree{merge_base_note})"
                    ),
                    proof_code="EXEMPT_TRUSTED_LINEAR_SYNC",
                    pr_number=pr_number,
                    base_ref=base_ref,
                    head_ref=head_ref,
                    base_sha=base_sha,
                    head_sha=head_sha,
                    main_sha=main_sha,
                )
            if synced_main_sha != main_sha:
                return _deny(
                    "DENY_STALE_MAIN_SNAPSHOT",
                    f"single-parent sync commit {head_sha[:12]} uses stale Synced-Main-SHA "
                    f"{synced_main_sha[:12]} (current {main_ref} {main_sha[:12]}) and tree "
                    f"{actual_tree[:12]} does not equal current incremental merge-tree "
                    f"{expected_tree[:12]} of base {base_sha[:12]} and main {main_sha[:12]}"
                    f"{merge_base_note}",
                    pr_number=pr_number,
                    base_ref=base_ref,
                    head_ref=head_ref,
                    base_sha=base_sha,
                    head_sha=head_sha,
                    main_sha=main_sha,
                )
            return _deny(
                "DENY_EXTRA_FILE_CHANGES",
                f"single-parent sync commit {head_sha[:12]} tree {actual_tree[:12]} differs from clean "
                f"incremental merge-tree {expected_tree[:12]} (extra/manual edits detected)",
                pr_number=pr_number,
                base_ref=base_ref,
                head_ref=head_ref,
                base_sha=base_sha,
                head_sha=head_sha,
                main_sha=main_sha,
            )

        # Conflict shape: release_train_main_sync resolves ancestor-prefix
        # conflicts deterministically with `--ours` (keeps the release/base
        # side) while still applying non-conflicting main changes. Compute that
        # exact deterministic `-X ours` tree with the same incremental
        # --merge-base and require head^{tree} to match it byte for byte.
        # A bare base_tree commit must not be accepted when it would bypass
        # non-conflicting main changes.
        conflict_paths = _merge_tree_conflict_paths(merge_tree_proc.stdout)
        if merge_tree_proc.returncode != 1 or not conflict_paths:
            return _deny(
                "DENY_NON_CLEAN_MERGE",
                f"merge-tree --write-tree failed for current base={base_sha[:12]} "
                f"main={main_sha[:12]} merge-base={(prev_synced_main or 'default')[:12]} "
                f"(rc={merge_tree_proc.returncode})",
                pr_number=pr_number,
                base_ref=base_ref,
                head_ref=head_ref,
                base_sha=base_sha,
                head_sha=head_sha,
                main_sha=main_sha,
            )
        ours_args = ["merge-tree", "--write-tree"]
        if prev_synced_main:
            ours_args.append(f"--merge-base={prev_synced_main}")
        ours_args.extend(["-X", "ours", base_sha, main_sha])
        ours_proc = _run_git(repo_root, ours_args)
        ours_tree = (
            ours_proc.stdout.splitlines()[0].strip().lower()
            if ours_proc.returncode == 0 and ours_proc.stdout.strip()
            else ""
        )
        if not SHA_RE.fullmatch(ours_tree):
            return _deny(
                "DENY_NON_CLEAN_MERGE",
                f"deterministic -X ours merge-tree failed for current base={base_sha[:12]} "
                f"main={main_sha[:12]} merge-base={(prev_synced_main or 'default')[:12]} "
                f"(rc={ours_proc.returncode})",
                pr_number=pr_number,
                base_ref=base_ref,
                head_ref=head_ref,
                base_sha=base_sha,
                head_sha=head_sha,
                main_sha=main_sha,
            )
        base_tree = _git_tree_sha(repo_root, base_sha) or ""
        if SHA_RE.fullmatch(actual_tree) and actual_tree == ours_tree:
            if SHA_RE.fullmatch(base_tree) and ours_tree == base_tree:
                ours_tree_note = "equals base tree"
            else:
                ours_tree_note = f"equals deterministic --ours tree {ours_tree[:12]}"
            return TrustedMainSyncDecision(
                exempt=True,
                reason=(
                    f"5-proof verified zero-diff main->release sync "
                    f"(single-parent train sync {head_sha[:12]} parent={parent_sha[:12]} "
                    f"synced-main={synced_main_sha[:12]} tree={actual_tree[:12]} {ours_tree_note} "
                    f"after ours-resolution of {len(conflict_paths)} conflicted path(s){merge_base_note})"
                ),
                proof_code="EXEMPT_TRUSTED_LINEAR_SYNC_OURS_CONFLICT",
                pr_number=pr_number,
                base_ref=base_ref,
                head_ref=head_ref,
                base_sha=base_sha,
                head_sha=head_sha,
                main_sha=main_sha,
            )
        if synced_main_sha != main_sha:
            return _deny(
                "DENY_STALE_MAIN_SNAPSHOT",
                f"single-parent sync commit {head_sha[:12]} uses stale Synced-Main-SHA "
                f"{synced_main_sha[:12]} (current {main_ref} {main_sha[:12]}) and tree "
                f"{actual_tree[:12]} does not equal current deterministic --ours tree "
                f"{ours_tree[:12]} (base {base_sha[:12]} main {main_sha[:12]}{merge_base_note})",
                pr_number=pr_number,
                base_ref=base_ref,
                head_ref=head_ref,
                base_sha=base_sha,
                head_sha=head_sha,
                main_sha=main_sha,
            )
        if SHA_RE.fullmatch(base_tree) and ours_tree == base_tree:
            deny_reason = (
                f"single-parent sync commit {head_sha[:12]} conflicts with synced main and its tree "
                f"{actual_tree[:12]} is not identical to base tree {base_tree[:12]} "
                f"(ours-resolved sync must keep every path at base/release state)"
            )
        else:
            deny_reason = (
                f"single-parent sync commit {head_sha[:12]} conflicts with synced main and its tree "
                f"{actual_tree[:12]} does not equal deterministic --ours tree {ours_tree[:12]} "
                f"(cannot bypass non-conflicting main changes; base tree {base_tree[:12]})"
            )
        return _deny(
            "DENY_EXTRA_FILE_CHANGES",
            deny_reason,
            pr_number=pr_number,
            base_ref=base_ref,
            head_ref=head_ref,
            base_sha=base_sha,
            head_sha=head_sha,
            main_sha=main_sha,
        )

    # Path B: head_sha is a clean 2-parent merge of (ancestor of base, ancestor of main)
    # whose mechanical `git merge-tree --write-tree p1 p2` matches head_sha^{tree}.
    if len(parents) != 2:
        return _deny(
            "DENY_EXTRA_FILE_CHANGES",
            f"head {head_sha[:12]} is neither an ancestor of {main_ref}, a 2-parent merge commit, nor a single-parent train sync commit",
            pr_number=pr_number,
            base_ref=base_ref,
            head_ref=head_ref,
            base_sha=base_sha,
            head_sha=head_sha,
            main_sha=main_sha,
        )
    p1, p2 = parents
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
    if not default_merge_clean:
        return _deny(
            "DENY_NON_CLEAN_MERGE",
            f"current base/main merge-tree ({base_sha[:12]}, {main_sha[:12]}) is not clean; "
            f"clean 2-parent snapshot {head_sha[:12]} cannot be accepted",
            pr_number=pr_number,
            base_ref=base_ref,
            head_ref=head_ref,
            base_sha=base_sha,
            head_sha=head_sha,
            main_sha=main_sha,
        )
    if actual_tree != default_clean_tree:
        return _deny(
            "DENY_STALE_MAIN_SNAPSHOT",
            f"merge commit {head_sha[:12]} tree {actual_tree[:12]} does not match current base/main "
            f"merge-tree {default_clean_tree[:12]} (stale base/main snapshot)",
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
            f"(clean 2-parent merge {head_sha[:12]} tree={actual_tree[:12]} matches current base/main "
            f"merge-tree of {base_sha[:12]} and {main_sha[:12]})"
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
