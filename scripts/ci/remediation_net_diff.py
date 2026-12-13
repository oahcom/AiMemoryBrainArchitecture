"""Deterministic commit/path-level net diff isolation and AIMBA_REVIEW_EVIDENCE checks.

Eliminates cross-PR contamination from naive linear ``git diff parent(#A)..HEAD(#B)``:
1. Computes the exact union path set touched by ``{#A1..#Ak, #B}``.
2. When no unrelated intermediate commit between ``remediation_base_sha`` and
   ``pr_base_sha`` touches any path in ``target_paths``, emits a canonical
   path-scoped diff ``remediation_base_sha..pr_head_sha -- <target_paths>``.
3. When an unrelated intermediate commit ALSO touches a path in ``target_paths``,
   constructs an isolated temporary Git worktree at ``remediation_base_sha``,
   replays ONLY ``{#A1..#Ak, #B}`` commits in order, and diffs against
   ``remediation_base_sha`` so zero unrelated PR hunks leak into the net diff
   or ``net_diff_sha256``.
4. Validates ``remediation_base_sha`` and ``net_diff_sha256`` bindings inside
   ``AIMBA_REVIEW_EVIDENCE`` comments (Fail-Closed).
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import shutil
import subprocess
import tempfile
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

SHA40_RE = re.compile(r"^[0-9a-fA-F]{40}$")
SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")
UUID_RE = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")
TRUSTED_COMMENT_ASSOCIATIONS = frozenset({"OWNER", "MEMBER", "COLLABORATOR"})
AIMBA_EVIDENCE_RE = re.compile(
    r"<!--\s*AIMBA_REVIEW_EVIDENCE:\s*(\{.*?\})\s*-->",
    re.DOTALL,
)
CANONICAL_DIFF_FLAGS: tuple[str, ...] = (
    "--binary",
    "--full-index",
    "--no-ext-diff",
    "--no-color",
    "--no-renames",
    "--src-prefix=a/",
    "--dst-prefix=b/",
)


class NetDiffError(RuntimeError):
    """Raised when deterministic net diff isolation cannot be computed safely."""


class RemediationEvidenceError(ValueError):
    """Raised when AIMBA_REVIEW_EVIDENCE fails remediation binding validation."""


@dataclass(frozen=True)
class NetDiffResult:
    """Deterministic commit/path-scoped net diff and digest for a remediation chain."""

    remediation_base_sha: str
    head_sha: str
    chain_commits: tuple[str, ...]
    target_paths: tuple[str, ...]
    isolated_mode: str
    diff_bytes: bytes
    net_diff_sha256: str
    predecessor_paths: tuple[str, ...] = ()
    remediation_pr_paths: tuple[str, ...] = ()


def _validate_sha40(value: object, name: str) -> str:
    if not isinstance(value, str) or not SHA40_RE.fullmatch(value.strip()):
        raise NetDiffError(f"{name} must be a 40-char hex SHA, got {value!r}")
    return value.strip().lower()


def _run_git(
    repo_root: str | Path,
    args: Sequence[str],
    *,
    binary: bool = False,
) -> subprocess.CompletedProcess[Any]:
    return subprocess.run(
        ["git", "--literal-pathspecs", "-C", str(repo_root), *args],
        capture_output=True,
        text=not binary,
        check=False,
    )


def _is_ancestor(repo_root: str | Path, ancestor: str, descendant: str) -> bool:
    proc = _run_git(repo_root, ["merge-base", "--is-ancestor", ancestor, descendant])
    return proc.returncode == 0


def _first_parent(repo_root: str | Path, commit_sha: str) -> str:
    proc = _run_git(repo_root, ["rev-parse", "--verify", f"{commit_sha}^1"])
    if proc.returncode != 0 or not SHA40_RE.fullmatch(proc.stdout.strip()):
        raise NetDiffError(f"unable to resolve first parent of commit {commit_sha}")
    return proc.stdout.strip().lower()


def _commit_files(repo_root: str | Path, commit_sha: str) -> tuple[str, ...]:
    proc = _run_git(
        repo_root,
        ["diff-tree", "--no-commit-id", "--name-only", "--no-renames", "-r", "-m", "--first-parent", commit_sha],
    )
    if proc.returncode != 0:
        raise NetDiffError(f"git diff-tree failed for {commit_sha}: {proc.stderr.strip()}")
    return tuple(dict.fromkeys(line.strip() for line in proc.stdout.splitlines() if line.strip()))


def _range_diff_files(repo_root: str | Path, base_sha: str, head_sha: str) -> tuple[str, ...]:
    proc = _run_git(
        repo_root,
        ["diff", "--name-only", "--no-renames", "-z", base_sha, head_sha],
        binary=True,
    )
    if proc.returncode != 0:
        stderr_txt = proc.stderr.decode("utf-8", "replace").strip()
        raise NetDiffError(f"git diff --name-only failed for {base_sha}..{head_sha}: {stderr_txt}")
    raw = bytes(proc.stdout)
    return tuple(dict.fromkeys(p.decode("utf-8", "surrogateescape") for p in raw.split(b"\0") if p))


def _range_commits(repo_root: str | Path, base_sha: str, head_sha: str) -> tuple[str, ...]:
    proc = _run_git(repo_root, ["rev-list", "--reverse", "--first-parent", f"{base_sha}..{head_sha}"])
    if proc.returncode != 0:
        raise NetDiffError(
            f"git rev-list failed for {base_sha}..{head_sha}: {proc.stderr.strip()}"
        )
    return tuple(line.strip().lower() for line in proc.stdout.splitlines() if line.strip())


def _commit_parents(repo_root: str | Path, commit_sha: str) -> tuple[str, ...]:
    proc = _run_git(repo_root, ["rev-list", "--parents", "-n", "1", commit_sha])
    if proc.returncode != 0:
        raise NetDiffError(
            f"git rev-list --parents failed for {commit_sha}: {proc.stderr.strip()}"
        )
    parts = [p.strip().lower() for p in proc.stdout.strip().split() if p.strip()]
    return tuple(parts[1:])


def _pr_authored_commits(repo_root: str | Path, base_sha: str, head_sha: str) -> tuple[str, ...]:
    proc = _run_git(repo_root, ["rev-list", "--reverse", "--no-merges", f"{base_sha}..{head_sha}"])
    if proc.returncode != 0:
        raise NetDiffError(
            f"git rev-list --no-merges failed for {base_sha}..{head_sha}: {proc.stderr.strip()}"
        )
    commits = tuple(line.strip().lower() for line in proc.stdout.splitlines() if line.strip())
    if commits:
        return commits
    return _range_commits(repo_root, base_sha, head_sha)


def _resolve_earliest_base(
    repo_root: str | Path,
    predecessor_commits: Sequence[str],
    pr_head_sha: str,
    explicit_base: str | None,
) -> tuple[str, tuple[str, ...]]:
    ordered_preds: list[str] = []
    parents: list[str] = []
    for raw_c in predecessor_commits:
        c = _validate_sha40(raw_c, "predecessor_commit")
        if not _is_ancestor(repo_root, c, pr_head_sha):
            raise NetDiffError(
                f"predecessor commit {c} is not an ancestor of PR HEAD {pr_head_sha}"
            )
        if c not in ordered_preds:
            ordered_preds.append(c)
            parents.append(_first_parent(repo_root, c))

    # Pick the earliest parent (ancestor of all other predecessor parents).
    earliest = parents[0]
    for candidate in parents[1:]:
        if _is_ancestor(repo_root, candidate, earliest):
            earliest = candidate
        elif not _is_ancestor(repo_root, earliest, candidate):
            mb = _run_git(repo_root, ["merge-base", earliest, candidate])
            if mb.returncode != 0 or not SHA40_RE.fullmatch(mb.stdout.strip()):
                raise NetDiffError(
                    f"unable to determine common ancestor for predecessor parents {earliest} and {candidate}"
                )
            earliest = mb.stdout.strip().lower()

    if explicit_base is not None:
        exp = _validate_sha40(explicit_base, "remediation_base_sha")
        if exp != earliest:
            raise NetDiffError(
                f"explicit remediation_base_sha {exp} does not match earliest predecessor parent {earliest}"
            )

    # Order predecessors chronologically along earliest..pr_head_sha.
    chrono = _range_commits(repo_root, earliest, pr_head_sha)
    pred_set = set(ordered_preds)
    sorted_preds = tuple(c for c in chrono if c in pred_set)
    if len(sorted_preds) != len(pred_set):
        missing = sorted(pred_set - set(sorted_preds))
        raise NetDiffError(
            f"predecessor commit(s) not on first-parent ancestry {earliest}..{pr_head_sha}: {missing}"
        )
    return earliest, sorted_preds


def _compute_isolated_replay_diff(
    repo_root: str | Path,
    remediation_base_sha: str,
    chain_commits: Sequence[str],
    target_paths: Sequence[str],
    *,
    pr_base_sha: str | None = None,
    predecessor_set: frozenset[str] = frozenset(),
) -> bytes:
    """Replay ONLY ``chain_commits`` onto ``remediation_base_sha`` in a temp worktree."""
    tmp_dir = Path(tempfile.mkdtemp(prefix="aimba-netdiff-"))
    wt_dir = tmp_dir / "wt"
    try:
        add_proc = _run_git(
            repo_root,
            ["worktree", "add", "--detach", "--no-checkout", str(wt_dir), remediation_base_sha],
        )
        if add_proc.returncode != 0:
            raise NetDiffError(f"failed to create isolated worktree: {add_proc.stderr.strip()}")
        co_proc = _run_git(wt_dir, ["checkout", remediation_base_sha, "--", "."])
        if co_proc.returncode != 0:
            raise NetDiffError(f"failed to checkout base tree: {co_proc.stderr.strip()}")
        for commit_sha in chain_commits:
            parents = _commit_parents(repo_root, commit_sha)
            if len(parents) > 1:
                if (
                    pr_base_sha is not None
                    and commit_sha not in predecessor_set
                    and any(_is_ancestor(repo_root, p, pr_base_sha) for p in parents[1:])
                ):
                    continue
                cp_args = ["cherry-pick", "-m", "1", "--no-commit", "--allow-empty", commit_sha]
            else:
                cp_args = ["cherry-pick", "--no-commit", "--allow-empty", commit_sha]
            cp_proc = _run_git(wt_dir, cp_args)
            if cp_proc.returncode != 0:
                raise NetDiffError(
                    f"isolated net-diff replay conflicted while applying chain commit "
                    f"{commit_sha}: {cp_proc.stderr.strip()}"
                )
        diff_proc = _run_git(
            wt_dir,
            ["diff", "--cached", *CANONICAL_DIFF_FLAGS, remediation_base_sha, "--", *target_paths],
            binary=True,
        )
        if diff_proc.returncode != 0:
            stderr_txt = diff_proc.stderr.decode("utf-8", "replace")
            raise NetDiffError(f"isolated net-diff failed: {stderr_txt.strip()}")
        return bytes(diff_proc.stdout)
    finally:
        _run_git(repo_root, ["worktree", "remove", "--force", str(wt_dir)])
        shutil.rmtree(tmp_dir, ignore_errors=True)


def compute_net_diff(
    repo_root: str | Path,
    *,
    predecessor_commits: Sequence[str],
    pr_base_sha: str,
    pr_head_sha: str,
    remediation_base_sha: str | None = None,
) -> NetDiffResult:
    """Compute deterministic commit/path-isolated net diff and ``net_diff_sha256``.

    Strictly excludes unrelated intermediate PRs between ``parent(#A1)`` and ``#B``.
    """
    if not predecessor_commits:
        raise NetDiffError("predecessor_commits must be non-empty")
    base_b = _validate_sha40(pr_base_sha, "pr_base_sha")
    head_b = _validate_sha40(pr_head_sha, "pr_head_sha")
    if not _is_ancestor(repo_root, base_b, head_b):
        raise NetDiffError(f"pr_base_sha {base_b} is not an ancestor of pr_head_sha {head_b}")

    earliest_base, sorted_preds = _resolve_earliest_base(
        repo_root, predecessor_commits, head_b, remediation_base_sha
    )
    pr_commits = _pr_authored_commits(repo_root, base_b, head_b)
    if not pr_commits:
        raise NetDiffError(f"remediation PR has no commits in {base_b}..{head_b}")

    chain_commits = tuple(dict.fromkeys([*sorted_preds, *pr_commits]))
    chain_set = set(chain_commits)

    pred_path_set: set[str] = set()
    for c in sorted_preds:
        pred_path_set.update(_commit_files(repo_root, c))
    rem_authored_paths: set[str] = set()
    for c in pr_commits:
        rem_authored_paths.update(_commit_files(repo_root, c))
    # Anti-laundering: only count PR-authored files that retain a non-empty final net diff
    # between pr_base_sha and pr_head_sha (touch-and-revert commits cannot satisfy coverage).
    rem_net_paths = set(_range_diff_files(repo_root, base_b, head_b))
    rem_path_set: set[str] = rem_authored_paths & rem_net_paths
    path_set: set[str] = pred_path_set | rem_path_set
    predecessor_paths = tuple(sorted(pred_path_set))
    remediation_pr_paths = tuple(sorted(rem_path_set))
    target_paths = tuple(sorted(path_set))
    if not target_paths:
        raise NetDiffError("remediation chain touches zero files")

    # Detect whether any unrelated intermediate commit in earliest_base..base_b touched target_paths.
    intermediate = _range_commits(repo_root, earliest_base, base_b)
    overlapping_unrelated: list[str] = []
    for c in intermediate:
        if c in chain_set:
            continue
        if set(_commit_files(repo_root, c)) & path_set:
            overlapping_unrelated.append(c)

    if not overlapping_unrelated:
        diff_proc = _run_git(
            repo_root,
            ["diff", *CANONICAL_DIFF_FLAGS, earliest_base, head_b, "--", *target_paths],
            binary=True,
        )
        if diff_proc.returncode != 0:
            stderr_txt = diff_proc.stderr.decode("utf-8", "replace")
            raise NetDiffError(f"path-scoped net diff failed: {stderr_txt.strip()}")
        diff_bytes = bytes(diff_proc.stdout)
        mode = "path_scoped"
    else:
        diff_bytes = _compute_isolated_replay_diff(
            repo_root,
            earliest_base,
            chain_commits,
            target_paths,
            pr_base_sha=base_b,
            predecessor_set=frozenset(sorted_preds),
        )
        mode = "commit_replay_isolated"

    digest = hashlib.sha256(diff_bytes).hexdigest()
    return NetDiffResult(
        remediation_base_sha=earliest_base,
        head_sha=head_b,
        chain_commits=chain_commits,
        target_paths=target_paths,
        isolated_mode=mode,
        diff_bytes=diff_bytes,
        net_diff_sha256=digest,
        predecessor_paths=predecessor_paths,
        remediation_pr_paths=remediation_pr_paths,
    )


def parse_review_evidence(comment_text: str) -> dict[str, Any]:
    """Extract and parse the JSON payload from an ``AIMBA_REVIEW_EVIDENCE`` comment."""
    if not isinstance(comment_text, str):
        raise RemediationEvidenceError("comment_text must be a string")
    matches = AIMBA_EVIDENCE_RE.findall(comment_text)
    if not matches:
        raise RemediationEvidenceError("AIMBA_REVIEW_EVIDENCE marker not found")
    try:
        payload = json.loads(matches[-1])
    except json.JSONDecodeError as exc:
        raise RemediationEvidenceError(f"malformed AIMBA_REVIEW_EVIDENCE JSON: {exc}") from exc
    if not isinstance(payload, dict):
        raise RemediationEvidenceError("AIMBA_REVIEW_EVIDENCE payload must be a JSON object")
    return payload



_FINAL_APPROVE_LINE = "FINAL_VERDICT: APPROVE"
_VERDICT_LINE_RE = re.compile(
    r"^(?:[-*#>\s`*]*)?(?:FINAL[_\s-]?VERDICT|VERDICT|最终裁决|裁决)[*`_\s]*[:：]",
    re.IGNORECASE,
)
_NEGATIVE_VERDICT_RE = re.compile(
    r"(?:\b(?:REQUEST_CHANGES|CHANGES_REQUESTED|REJECT|REJECTED|PROHIBITED|BLOCKED|DENIED)\b|不通过|需修改|拒绝|驳回|否决|阻塞)",
    re.IGNORECASE,
)


def validate_reviewer_reply_approval(
    role: str,
    reply: object,
    *,
    expected_head_sha: str | None = None,
) -> str:
    """Validate that a reviewer reply is a SHA-bound, clean FINAL_VERDICT: APPROVE and return its SHA-256."""
    if not isinstance(reply, str) or not reply.strip():
        raise RemediationEvidenceError(
            f"AIMBA_REVIEW_EVIDENCE missing or empty {role}_reply"
        )
    non_empty = [ln.strip() for ln in reply.splitlines() if ln.strip()]
    if not non_empty or non_empty[-1] != _FINAL_APPROVE_LINE:
        raise RemediationEvidenceError(
            f"AIMBA_REVIEW_EVIDENCE {role}_reply must end with exact '{_FINAL_APPROVE_LINE}'"
        )
    for line in non_empty:
        if _VERDICT_LINE_RE.match(line) and _NEGATIVE_VERDICT_RE.search(line):
            raise RemediationEvidenceError(
                f"AIMBA_REVIEW_EVIDENCE {role}_reply contains negative/blocking verdict token"
            )
    if expected_head_sha is not None and expected_head_sha.strip().lower() not in reply.lower():
        raise RemediationEvidenceError(
            f"AIMBA_REVIEW_EVIDENCE {role}_reply is not bound to expected head_sha {expected_head_sha[:12]}"
        )
    return hashlib.sha256(reply.encode("utf-8")).hexdigest()


def validate_remediation_review_evidence(
    evidence: Mapping[str, object],
    *,
    expected_head_sha: str,
    expected_remediation_base_sha: str,
    expected_net_diff_sha256: str,
    session_verifier: Callable[[Mapping[str, str], str], tuple[bool, str]] | None = None,
    require_session_verifier: bool = True,
) -> None:
    """Fail-Closed validation of ``AIMBA_REVIEW_EVIDENCE`` remediation bindings."""
    if not isinstance(evidence, Mapping):
        raise RemediationEvidenceError("evidence must be a mapping")

    exp_head = _validate_sha40(expected_head_sha, "expected_head_sha")
    exp_base = _validate_sha40(expected_remediation_base_sha, "expected_remediation_base_sha")
    if not isinstance(expected_net_diff_sha256, str) or not SHA256_RE.fullmatch(expected_net_diff_sha256.strip()):
        raise RemediationEvidenceError("expected_net_diff_sha256 must be a 64-char hex digest")
    exp_digest = expected_net_diff_sha256.strip().lower()

    head_sha = str(evidence.get("head_sha") or "").strip().lower()
    if not SHA40_RE.fullmatch(head_sha) or head_sha != exp_head:
        raise RemediationEvidenceError(
            f"AIMBA_REVIEW_EVIDENCE head_sha mismatch: got {head_sha!r}, expected {exp_head!r}"
        )

    verdict = str(evidence.get("verdict") or "").strip()
    if verdict != "APPROVE_2X":
        raise RemediationEvidenceError(
            f"AIMBA_REVIEW_EVIDENCE verdict must be 'APPROVE_2X', got {verdict!r}"
        )

    session_fields = (
        ("worker_session", str(evidence.get("worker_session") or "").strip()),
        ("reviewer_1", str(evidence.get("reviewer_1") or "").strip()),
        ("reviewer_2", str(evidence.get("reviewer_2") or "").strip()),
    )
    for field_name, val in session_fields:
        if not val or not UUID_RE.fullmatch(val):
            raise RemediationEvidenceError(
                f"AIMBA_REVIEW_EVIDENCE {field_name} must be a canonical UUID, got {val!r}"
            )
    if len({val.lower() for _, val in session_fields}) != 3:
        raise RemediationEvidenceError(
            "AIMBA_REVIEW_EVIDENCE requires 3 distinct UUID sessions "
            "(worker_session, reviewer_1, reviewer_2)"
        )

    rem_base = str(evidence.get("remediation_base_sha") or "").strip().lower()
    if not SHA40_RE.fullmatch(rem_base):
        raise RemediationEvidenceError(
            f"AIMBA_REVIEW_EVIDENCE missing or invalid remediation_base_sha: {rem_base!r}"
        )
    if rem_base != exp_base:
        raise RemediationEvidenceError(
            f"AIMBA_REVIEW_EVIDENCE remediation_base_sha mismatch: got {rem_base!r}, expected {exp_base!r}"
        )

    net_sha = str(evidence.get("net_diff_sha256") or "").strip().lower()
    if not SHA256_RE.fullmatch(net_sha):
        raise RemediationEvidenceError(
            f"AIMBA_REVIEW_EVIDENCE missing or invalid net_diff_sha256: {net_sha!r}"
        )
    if net_sha != exp_digest:
        raise RemediationEvidenceError(
            f"AIMBA_REVIEW_EVIDENCE net_diff_sha256 mismatch: got {net_sha!r}, expected {exp_digest!r}"
        )

    r1_reply_sha = validate_reviewer_reply_approval(
        "reviewer_1", evidence.get("reviewer_1_reply"), expected_head_sha=exp_head
    )
    r2_reply_sha = validate_reviewer_reply_approval(
        "reviewer_2", evidence.get("reviewer_2_reply"), expected_head_sha=exp_head
    )
    if r1_reply_sha == r2_reply_sha:
        raise RemediationEvidenceError(
            "AIMBA_REVIEW_EVIDENCE reviewer_1_reply and reviewer_2_reply must be distinct independent reviews"
        )
    for role, computed_sha in (("reviewer_1", r1_reply_sha), ("reviewer_2", r2_reply_sha)):
        declared = evidence.get(f"{role}_reply_sha256")
        if declared is not None:
            declared_norm = str(declared).strip().lower()
            if not SHA256_RE.fullmatch(declared_norm) or declared_norm != computed_sha:
                raise RemediationEvidenceError(
                    f"AIMBA_REVIEW_EVIDENCE {role}_reply_sha256 mismatch: got {declared_norm!r}, expected {computed_sha!r}"
                )

    if session_verifier is None:
        if require_session_verifier:
            raise RemediationEvidenceError(
                "AIMBA_REVIEW_EVIDENCE Fail-Closed: authoritative session_verifier is required but unavailable"
            )
    else:
        ev_map = {k: str(v) for k, v in evidence.items() if v is not None}
        ok_s, s_reason = session_verifier(ev_map, exp_head)
        if not ok_s:
            raise RemediationEvidenceError(
                f"AIMBA_REVIEW_EVIDENCE session provenance failed: {s_reason}"
            )


def filter_authorized_comments(
    comments: Sequence[str | Mapping[str, object]],
    *,
    allowed_associations: frozenset[str] = TRUSTED_COMMENT_ASSOCIATIONS,
    allowed_authors: frozenset[str] | None = None,
) -> tuple[str, ...]:
    """Filter comment records by author association/allowlist (Fail-Closed on untrusted records).

    Plain ``str`` entries are preserved for backwards compatibility with legacy callers;
    structured comment dicts MUST carry an authorized ``author_association`` (default:
    OWNER/MEMBER/COLLABORATOR) or match ``allowed_authors``.
    """
    authorized: list[str] = []
    for item in comments:
        if isinstance(item, str):
            authorized.append(item)
            continue
        if not isinstance(item, Mapping):
            continue
        assoc = str(item.get("author_association") or "").strip().upper()
        user_obj = item.get("user")
        author = (
            str(user_obj.get("login") or "").strip().lower()
            if isinstance(user_obj, Mapping)
            else str(item.get("author") or "").strip().lower()
        )
        if allowed_authors is not None and author in {a.lower() for a in allowed_authors}:
            authorized.append(str(item.get("body") or ""))
        elif assoc in allowed_associations:
            authorized.append(str(item.get("body") or ""))
    return tuple(authorized)


def build_sqlite_session_verifier(
    db_path: str | Path,
) -> Callable[[Mapping[str, str], str], tuple[bool, str]]:
    """Build a read-only SQLite SSOT session-provenance verifier (Fail-Closed).

    Verifies against ``chatgpt_jobs`` in the authoritative ``so-mcp`` SQLite database:
    - ``worker_session`` has at least one succeeded ``session.send`` job.
    - ``reviewer_1`` and ``reviewer_2`` each have a succeeded ``session.create`` and a
      succeeded ``session.send`` job bound to ``expected_head_sha`` with durable reply receipt.
    - All 3 session UUIDs are distinct; missing/unreadable DB or missing rows fail closed.
    """
    resolved = Path(db_path)

    def _verify(ev: Mapping[str, str], expected_head_sha: str) -> tuple[bool, str]:
        if not resolved.is_file():
            return False, f"session provenance SQLite DB not found: {resolved}"
        head = expected_head_sha.strip().lower()
        worker = str(ev.get("worker_session") or "").strip().lower()
        rev1 = str(ev.get("reviewer_1") or "").strip().lower()
        rev2 = str(ev.get("reviewer_2") or "").strip().lower()
        if not all(UUID_RE.fullmatch(s) for s in (worker, rev1, rev2)) or len({worker, rev1, rev2}) != 3:
            return False, "worker_session, reviewer_1, and reviewer_2 must be 3 distinct canonical UUIDs"
        try:
            con = sqlite3.connect(f"file:{resolved}?mode=ro", uri=True)
            try:
                cur = con.cursor()
                cur.execute(
                    "SELECT COUNT(*) FROM chatgpt_jobs WHERE lower(conversation_id) = ? "
                    "AND operation = 'session.send' AND status = 'succeeded'",
                    (worker,),
                )
                if int(cur.fetchone()[0]) < 1:
                    return False, f"worker_session {worker} has no succeeded session.send in SQLite SSOT"

                cur.execute("PRAGMA table_info(chatgpt_jobs)")
                cols = {str(r[1]) for r in cur.fetchall()}
                req_col = "arguments_json" if "arguments_json" in cols else "request_json"
                has_resolved = "resolved_account" in cols
                has_requested = "requested_account" in cols
                if not (has_resolved and has_requested):
                    return (
                        False,
                        "chatgpt_jobs schema must contain both resolved_account and requested_account columns for reviewer account verification",
                    )
                acct_expr = "COALESCE(NULLIF(TRIM(resolved_account), ''), NULLIF(TRIM(requested_account), ''))"
                reply_digests: set[str] = set()
                reviewer_accounts: list[str] = []
                for role, sess_id in (("reviewer_1", rev1), ("reviewer_2", rev2)):
                    try:
                        expected_reply_digest = validate_reviewer_reply_approval(
                            role, ev.get(f"{role}_reply"), expected_head_sha=head
                        )
                    except RemediationEvidenceError as exc:
                        return False, str(exc)
                    declared_digest = ev.get(f"{role}_reply_sha256")
                    if declared_digest is not None and str(declared_digest).strip().lower() != expected_reply_digest:
                        return False, f"{role}_reply_sha256 does not match {role}_reply content digest"

                    cur.execute(
                        "SELECT COUNT(*) FROM chatgpt_jobs WHERE lower(conversation_id) = ? "
                        "AND operation = 'session.create' AND status = 'succeeded'",
                        (sess_id,),
                    )
                    if int(cur.fetchone()[0]) < 1:
                        return False, f"{role} {sess_id} has no succeeded cold-start session.create in SQLite SSOT"
                    cur.execute(
                        f"SELECT {req_col}, result_json, {acct_expr} FROM chatgpt_jobs "
                        "WHERE lower(conversation_id) = ? AND operation = 'session.send' "
                        "AND status = 'succeeded' ORDER BY created_at DESC",
                        (sess_id,),
                    )
                    rows = cur.fetchall()
                    matched_digest: str | None = None
                    matched_acct: str | None = None
                    for req_raw, res_raw, acct_val in rows:
                        req_txt = str(req_raw or "")
                        if head not in req_txt.lower():
                            continue
                        try:
                            res_obj = json.loads(res_raw or "{}")
                        except json.JSONDecodeError:
                            continue
                        if not isinstance(res_obj, dict):
                            continue
                        digest = str(res_obj.get("reply_sha256") or "").strip().lower()
                        if (
                            res_obj.get("receipt_durable") is True
                            and SHA256_RE.fullmatch(digest)
                            and digest == expected_reply_digest
                        ):
                            matched_digest = digest
                            if acct_val:
                                matched_acct = str(acct_val).strip().lower()
                            break
                    if not matched_digest:
                        return (
                            False,
                            f"{role} {sess_id} lacks a durable SHA-bound ({head[:12]}) session.send receipt matching {role}_reply digest in SQLite SSOT",
                        )
                    if not matched_acct:
                        return (
                            False,
                            f"{role} {sess_id} lacks a non-empty reviewer account in SQLite SSOT",
                        )
                    reply_digests.add(matched_digest)
                    reviewer_accounts.append(matched_acct)
                if len(reply_digests) != 2:
                    return False, "reviewer_1 and reviewer_2 must have distinct durable reply_sha256 digests"
                if len(reviewer_accounts) != 2 or reviewer_accounts[0] == reviewer_accounts[1]:
                    return False, "reviewer_1 and reviewer_2 must use distinct reviewer accounts"
            finally:
                con.close()
        except sqlite3.Error as exc:
            return False, f"SQLite session provenance error: {exc}"
        return True, "ok"

    return _verify
