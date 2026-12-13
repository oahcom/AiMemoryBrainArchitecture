"""Fail-Closed Same-Issue Remediation Gate and Downstream Anti-Laundering Clearance.

Implements:
- ``Remediates: #A1, #A2`` parser stripped of Markdown code/comments/blockquotes.
- Upstream PR admission gate combining O(1) ``unverified-index.json`` lookup,
  pure-local Git watermark incremental scan, multi-predecessor chain coverage,
  multi-issue/rollup intersection semantics, and deterministic net-diff evidence
  verification.
- Downstream ``release_train.py`` clearance evaluator enforcing read-only SQLite
  SSOT verification (never trusting the index to waive verification) and full
  file-set coverage (preventing partial fixes from laundering an unverified PR).
"""
from __future__ import annotations

import subprocess

import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

try:
    from scripts.ci.remediation_net_diff import (
        NetDiffError,
        RemediationEvidenceError,
        compute_net_diff,
        filter_authorized_comments,
        parse_review_evidence,
        validate_remediation_review_evidence,
    )
    from scripts.ci.unverified_index import (
        DeltaCandidate,
        UnverifiedEntry,
        UnverifiedIndex,
        WatermarkScanError,
        scan_watermark_delta,
    )
except ImportError:
    from remediation_net_diff import (  # type: ignore[no-redef]
        NetDiffError,
        RemediationEvidenceError,
        compute_net_diff,
        filter_authorized_comments,
        parse_review_evidence,
        validate_remediation_review_evidence,
    )
    from unverified_index import (  # type: ignore[no-redef]
        DeltaCandidate,
        UnverifiedEntry,
        UnverifiedIndex,
        WatermarkScanError,
        scan_watermark_delta,
    )

REMEDIATES_RE = re.compile(
    r"(?i)\bremediates\s*:[ \t]*(?P<refs>#[1-9][0-9]*(?:[ \t]*,[ \t]*#[1-9][0-9]*|[ \t]+#[1-9][0-9]*)*)"
)
_BLOCKQUOTE_LINE_RE = re.compile(r"^[ \t]{0,3}>")


class RemediationGateError(ValueError):
    """Fail-Closed admission error emitted when same-issue remediation rules fail."""


@dataclass(frozen=True)
class RemediationGateResult:
    """Structured outcome of the upstream Same-Issue Remediation Gate."""

    allowed: bool
    blocking_entries: tuple[UnverifiedEntry, ...]
    declared_remediates: tuple[int, ...]
    matched_issues: tuple[int, ...]
    remediation_base_sha: str | None = None
    net_diff_sha256: str | None = None
    isolated_mode: str | None = None
    audit: str = ""


@dataclass(frozen=True)
class ClearanceDecision:
    """Downstream release_train.py clearance outcome (SQLite SSOT + anti-laundering)."""

    cleared_prs: tuple[int, ...]
    uncleared_reasons: Mapping[int, str]
    sqlite_verified: bool
    remediation_base_sha: str | None = None
    net_diff_sha256: str | None = None


_BQ_PREFIX_RE = re.compile(r"^(?:[ \t]{0,3}>[ \t]?)*")
_BQ_FENCE_RE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})")
_BQ_FENCE_CLOSE_RE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})[ \t]*$")
_BQ_NONPARA_RE = re.compile(
    r"^[ ]{0,3}(?:#{1,6}(?:[ \t]+|$)|(?:\*[ \t]*){3,}$|(?:-[ \t]*){3,}$|(?:_[ \t]*){3,}$)"
)
_BQ_LIST_ITEM_RE = re.compile(r"^[ ]{0,3}(?:[-*+][ \t]+|1[.)][ \t]+)")


def _strip_blockquotes(text: str) -> str:
    """Strip Markdown blockquotes including CommonMark lazy-continuation lines."""
    kept: list[str] = []
    fence: tuple[str, int, int] | None = None
    para: dict[int, bool] = {}
    indented: set[int] = set()
    bq_para_open = False
    for line in text.splitlines():
        prefix = _BQ_PREFIX_RE.match(line).group(0)
        depth, content = prefix.count(">"), line[len(prefix) :]
        if fence and depth < fence[2]:
            fence = None
            bq_para_open = False
        if fence:
            m = _BQ_FENCE_CLOSE_RE.fullmatch(content)
            if (
                depth >= fence[2]
                and m
                and m.group(1)[0] == fence[0]
                and len(m.group(1)) >= fence[1]
            ):
                para[fence[2]] = False
                fence = None
            if depth == 0:
                kept.append(line)
            continue
        if opened := _BQ_FENCE_RE.match(content):
            fence = (opened.group(1)[0], len(opened.group(1)), depth)
            bq_para_open = False
            if depth == 0:
                kept.append(line)
            continue
        is_blank = not content.strip(" \t")
        exp = content.expandtabs(4)
        cols = len(exp) - len(exp.lstrip(" "))
        if depth == 0 and bq_para_open:
            if is_blank or _BQ_NONPARA_RE.match(content) or _BQ_LIST_ITEM_RE.match(content):
                bq_para_open = False
            else:
                para[0] = False
                continue
        if depth in indented and (is_blank or cols >= 4):
            if depth > 0:
                bq_para_open = False
            else:
                kept.append(line)
            continue
        indented.discard(depth)
        if cols >= 4 and not para.get(depth, False):
            indented.add(depth)
            if depth > 0:
                bq_para_open = False
            else:
                kept.append(line)
            continue
        para[depth] = not (is_blank or bool(_BQ_NONPARA_RE.match(content)))
        if depth > 0:
            bq_para_open = para[depth]
            para[0] = False
            continue
        bq_para_open = False
        kept.append(line)
    return "\n".join(kept)


def parse_remediates_references(
    body: str,
    *,
    strip_code_fn: Callable[[str], str] | None = None,
) -> tuple[int, ...]:
    """Parse ``Remediates: #A1, #A2`` PR numbers from a PR body (code/comments/blockquotes stripped)."""
    if not isinstance(body, str):
        raise TypeError("PR body must be text")
    cleaned = strip_code_fn(body) if strip_code_fn is not None else body
    cleaned = _strip_blockquotes(cleaned)
    found: list[int] = []
    for match in REMEDIATES_RE.finditer(cleaned):
        for raw in re.findall(r"#([1-9][0-9]*)", match.group("refs")):
            found.append(int(raw))
    return tuple(dict.fromkeys(found))


def _format_blocking_guidance(
    *,
    pr_number: int,
    matched_issues: Sequence[int],
    blocking_entries: Sequence[UnverifiedEntry],
    missing_prs: Sequence[int],
) -> str:
    issue_list = ", ".join(f"#{i}" for i in sorted(set(matched_issues)))
    all_required = ", ".join(f"#{e.pr}" for e in blocking_entries)
    missing_str = ", ".join(f"#{p}" for p in missing_prs)
    details = "; ".join(
        f"PR #{e.pr} (commit_sha={e.commit_sha}, parent_sha={e.parent_sha}, "
        f"issues=[{', '.join(f'#{i}' for i in e.issues)}], files={len(e.files)})"
        for e in blocking_entries
    )
    return (
        f"Same-Issue Remediation Gate BLOCKED PR #{pr_number}: overlapping issue(s) [{issue_list}] "
        f"have unverified predecessor(s) on the release branch missing from 'Remediates:': [{missing_str}]. "
        f"Blocking chain: {details}. "
        f"Unblock action: add 'Remediates: {all_required}' to the PR body, review the isolated net diff "
        f"covering all predecessor paths, and bind remediation_base_sha + net_diff_sha256 in AIMBA_REVIEW_EVIDENCE."
    )


def evaluate_same_issue_remediation_gate(
    *,
    pr_number: int,
    pr_body: str,
    issue_numbers: Sequence[int],
    index: UnverifiedIndex | None = None,
    repo_root: str | Path | None = None,
    target_ref: str | None = None,
    pr_base_sha: str | None = None,
    pr_head_sha: str | None = None,
    evidence_comments: Sequence[str | Mapping[str, object]] = (),
    strip_code_fn: Callable[[str], str] | None = None,
    issue_parser: Callable[[str], tuple[int, ...]] | None = None,
    on_demand_verifier: Callable[[DeltaCandidate], bool] | None = None,
    pr_issue_resolver: Callable[[int], Iterable[int]] | None = None,
    require_evidence_on_remediation: bool = False,
    session_verifier: Callable[[Mapping[str, str], str], tuple[bool, str]] | None = None,
    require_session_verifier: bool = True,
) -> RemediationGateResult:
    """Evaluate the upstream Fail-Closed Same-Issue Remediation Gate."""
    issue_tuple = tuple(dict.fromkeys(int(i) for i in issue_numbers))
    if not issue_tuple:
        return RemediationGateResult(True, (), (), (), audit="NO_ISSUES: remediation gate skipped.")

    entries: list[UnverifiedEntry] = []
    seen_keys: set[tuple[int, str]] = set()
    if index is not None:
        for entry in index.find_by_issues(issue_tuple):
            if entry.pr == pr_number:
                continue
            key = (entry.pr, entry.commit_sha)
            if key not in seen_keys:
                seen_keys.add(key)
                entries.append(entry)

        if repo_root is not None and target_ref:
            try:
                delta_entries = scan_watermark_delta(
                    repo_root,
                    index.watermark_sha,
                    target_ref,
                    issue_tuple,
                    existing_commits=[e.commit_sha for e in index.entries],
                    issue_parser=issue_parser,
                    on_demand_verifier=on_demand_verifier,
                    pr_issue_resolver=pr_issue_resolver,
                )
            except WatermarkScanError as exc:
                raise RemediationGateError(f"Watermark incremental scan failed (Fail-Closed): {exc}") from exc
            for entry in delta_entries:
                if entry.pr == pr_number:
                    continue
                key = (entry.pr, entry.commit_sha)
                if key not in seen_keys:
                    seen_keys.add(key)
                    entries.append(entry)

    if not entries:
        return RemediationGateResult(
            allowed=True,
            blocking_entries=(),
            declared_remediates=parse_remediates_references(pr_body, strip_code_fn=strip_code_fn),
            matched_issues=(),
            audit="CLEAR: no unverified same-issue predecessors found.",
        )

    issue_set = set(issue_tuple)
    matched_issues = tuple(sorted({i for e in entries for i in e.issues if i in issue_set}))
    declared = parse_remediates_references(pr_body, strip_code_fn=strip_code_fn)
    if pr_number in declared:
        raise RemediationGateError(
            f"Same-Issue Remediation Gate BLOCKED PR #{pr_number}: "
            f"self-remediation ('Remediates: #{pr_number}') is prohibited."
        )

    required_prs = [e.pr for e in entries]
    missing_prs = [p for p in required_prs if p not in set(declared)]
    if missing_prs:
        raise RemediationGateError(
            _format_blocking_guidance(
                pr_number=pr_number,
                matched_issues=matched_issues,
                blocking_entries=entries,
                missing_prs=missing_prs,
            )
        )

    rem_base_sha: str | None = None
    net_digest: str | None = None
    iso_mode: str | None = None
    if repo_root is not None and pr_base_sha and pr_head_sha:
        try:
            net_res = compute_net_diff(
                repo_root,
                predecessor_commits=[e.commit_sha for e in entries],
                pr_base_sha=pr_base_sha,
                pr_head_sha=pr_head_sha,
            )
        except NetDiffError as exc:
            raise RemediationGateError(f"Net diff isolation failed (Fail-Closed): {exc}") from exc
        rem_base_sha = net_res.remediation_base_sha
        net_digest = net_res.net_diff_sha256
        iso_mode = net_res.isolated_mode

    if require_evidence_on_remediation or evidence_comments:
        if not (rem_base_sha and net_digest and pr_head_sha):
            raise RemediationGateError(
                "Remediation AIMBA_REVIEW_EVIDENCE validation requires local Git net diff context "
                "(repo_root, pr_base_sha, pr_head_sha)."
            )
        authorized_comments = filter_authorized_comments(evidence_comments)
        if not authorized_comments:
            raise RemediationGateError(
                f"Same-Issue Remediation Gate BLOCKED PR #{pr_number}: "
                f"missing authorized AIMBA_REVIEW_EVIDENCE binding remediation_base_sha={rem_base_sha} "
                f"and net_diff_sha256={net_digest}."
            )
        last_err: Exception | None = None
        verified_ev = False
        for comment in reversed(authorized_comments):
            try:
                ev = parse_review_evidence(comment)
                validate_remediation_review_evidence(
                    ev,
                    expected_head_sha=pr_head_sha,
                    expected_remediation_base_sha=rem_base_sha,
                    expected_net_diff_sha256=net_digest,
                    session_verifier=session_verifier,
                    require_session_verifier=require_session_verifier,
                )
                verified_ev = True
                break
            except RemediationEvidenceError as exc:
                last_err = exc
        if not verified_ev:
            raise RemediationGateError(
                f"Same-Issue Remediation Gate BLOCKED PR #{pr_number}: "
                f"invalid remediation AIMBA_REVIEW_EVIDENCE: {last_err}"
            ) from last_err

    return RemediationGateResult(
        allowed=True,
        blocking_entries=tuple(entries),
        declared_remediates=declared,
        matched_issues=matched_issues,
        remediation_base_sha=rem_base_sha,
        net_diff_sha256=net_digest,
        isolated_mode=iso_mode,
        audit=(
            f"REMEDIATION_ADMITTED: PR #{pr_number} covers all predecessor(s) "
            f"[{', '.join(f'#{e.pr}' for e in entries)}]"
        ),
    )


def _verify_git_revert_of_commit(
    repo_root: str | Path,
    predecessor_sha: str,
    pr_base_sha: str,
    pr_head_sha: str,
) -> tuple[bool, str]:
    """Verify via Git history that pr_head_sha genuinely reverts predecessor_sha (fail-closed)."""
    root = str(repo_root)
    anc = subprocess.run(
        ["git", "-C", root, "merge-base", "--is-ancestor", predecessor_sha, pr_base_sha],
        capture_output=True, text=True, check=False,
    )
    if anc.returncode != 0:
        return False, f"predecessor {predecessor_sha[:12]} is not an ancestor of base {pr_base_sha[:12]}"
    parent = subprocess.run(
        ["git", "-C", root, "rev-parse", "--verify", f"{predecessor_sha}^1"],
        capture_output=True, text=True, check=False,
    )
    if parent.returncode != 0:
        return False, f"cannot resolve first parent of predecessor {predecessor_sha[:12]}"
    parent_sha = parent.stdout.strip()
    changed = subprocess.run(
        ["git", "-C", root, "diff", "--name-only", parent_sha, predecessor_sha],
        capture_output=True, text=True, check=False,
    )
    if changed.returncode != 0:
        return False, f"cannot list predecessor changed files: {changed.stderr.strip()}"
    pred_files = [ln.strip() for ln in changed.stdout.splitlines() if ln.strip()]
    if not pred_files:
        return False, f"predecessor {predecessor_sha[:12]} has no changed files to revert"
    restored = subprocess.run(
        ["git", "-C", root, "diff", "--quiet", parent_sha, pr_head_sha, "--", *pred_files],
        capture_output=True, text=True, check=False,
    )
    if restored.returncode != 0:
        return False, f"head {pr_head_sha[:12]} does not restore predecessor {predecessor_sha[:12]} files to {parent_sha[:12]}"
    return True, "ok"


def evaluate_remediation_clearance(
    *,
    candidate_pr: Mapping[str, object],
    unverified_predecessors: Sequence[UnverifiedEntry],
    sqlite_verifier: Callable[[int, str], tuple[bool, str]],
    issue_parser: Callable[[str], tuple[int, ...]],
    strip_code_fn: Callable[[str], str] | None = None,
    repo_root: str | Path | None = None,
    pr_base_sha: str | None = None,
    pr_head_sha: str | None = None,
    reviewed_net_files: Iterable[str] | None = None,
    is_explicit_revert_of: Mapping[int, str] | None = None,
    session_verifier: Callable[[Mapping[str, str], str], tuple[bool, str]] | None = None,
    require_session_verifier: bool = True,
) -> ClearanceDecision:
    """Downstream ``release_train.py`` clearance evaluator (SQLite SSOT + anti-laundering).

    Invariants (Fail-Closed):
    - Never trusts ``unverified-index.json`` to waive verification; ``sqlite_verifier``
      is always executed as the final SSOT verdict.
    - Parses candidate PR issues strictly via ``issue_parser(body)`` (never GraphQL
      ``closingIssuesReferences``).
    - Retires predecessor ``#A`` ONLY when ``#B`` is SQLite-verified AND either
      (a) explicitly reverts ``#A``'s commit, or (b) declares ``Remediates: #A``
      and ``#B``'s verified net diff covers 100% of ``#A``'s changed file set.
    """
    if not callable(sqlite_verifier):
        raise RemediationGateError("sqlite_verifier callable is required (SSOT Fail-Closed)")
    pr_num = int(candidate_pr["number"])  # type: ignore[arg-type]
    head_sha = str(pr_head_sha or candidate_pr.get("head_sha") or "").strip().lower()
    pr_body = str(candidate_pr.get("body") or "")
    raw_comments: Sequence[str | Mapping[str, object]] = tuple(candidate_pr.get("comments") or ())  # type: ignore[arg-type]

    # Step 1: Always verify candidate PR against read-only SQLite SSOT.
    try:
        ok, reason = sqlite_verifier(pr_num, head_sha)
    except Exception as exc:
        ok, reason = False, f"sqlite_verifier exception: {exc}"
    if not ok:
        return ClearanceDecision(
            cleared_prs=(),
            uncleared_reasons={
                e.pr: f"candidate PR #{pr_num} failed SQLite SSOT verification: {reason}"
                for e in unverified_predecessors
            },
            sqlite_verified=False,
        )

    # Step 2: Parse issues & Remediates from PR body only (never closingIssuesReferences).
    candidate_issues = set(issue_parser(pr_body))
    declared_remediates = set(parse_remediates_references(pr_body, strip_code_fn=strip_code_fn))
    explicit_reverts = dict(is_explicit_revert_of or {})

    # Step 3: Compute deterministic net diff & validate AIMBA_REVIEW_EVIDENCE when git context is supplied.
    rem_base_sha: str | None = None
    net_digest: str | None = None
    effective_reviewed_files: set[str] | None = (
        set(reviewed_net_files) if reviewed_net_files is not None else None
    )
    if repo_root is not None and pr_base_sha and head_sha:
        try:
            net_res = compute_net_diff(
                repo_root,
                predecessor_commits=[e.commit_sha for e in unverified_predecessors],
                pr_base_sha=pr_base_sha,
                pr_head_sha=head_sha,
            )
        except NetDiffError as exc:
            return ClearanceDecision(
                cleared_prs=(),
                uncleared_reasons={e.pr: f"net diff recomputation failed: {exc}" for e in unverified_predecessors},
                sqlite_verified=True,
            )
        rem_base_sha = net_res.remediation_base_sha
        net_digest = net_res.net_diff_sha256
        if effective_reviewed_files is None:
            # Anti-laundering: use ONLY files modified by the candidate remediation PR,
            # never the predecessor union (predecessor files cannot self-satisfy coverage).
            effective_reviewed_files = set(net_res.remediation_pr_paths)
        # Validate AIMBA_REVIEW_EVIDENCE binds remediation_base_sha + net_diff_sha256.
        ev_ok = False
        authorized_comments = filter_authorized_comments(raw_comments)
        ev_err = (
            "missing authorized AIMBA_REVIEW_EVIDENCE"
            if not authorized_comments
            else "missing AIMBA_REVIEW_EVIDENCE"
        )
        for comment in reversed(authorized_comments):
            try:
                ev = parse_review_evidence(comment)
                validate_remediation_review_evidence(
                    ev,
                    expected_head_sha=head_sha,
                    expected_remediation_base_sha=rem_base_sha,
                    expected_net_diff_sha256=net_digest,
                    session_verifier=session_verifier,
                    require_session_verifier=require_session_verifier,
                )
                ev_ok = True
                break
            except RemediationEvidenceError as exc:
                ev_err = str(exc)
        if not ev_ok:
            return ClearanceDecision(
                cleared_prs=(),
                uncleared_reasons={
                    e.pr: f"candidate PR #{pr_num} missing valid net-diff AIMBA_REVIEW_EVIDENCE: {ev_err}"
                    for e in unverified_predecessors
                },
                sqlite_verified=True,
                remediation_base_sha=rem_base_sha,
                net_diff_sha256=net_digest,
            )

    # Step 4: Per-predecessor anti-laundering clearance check.
    cleared: list[int] = []
    uncleared: dict[int, str] = {}
    for entry in unverified_predecessors:
        if explicit_reverts.get(entry.pr, "").lower() == entry.commit_sha:
            if repo_root is not None and pr_base_sha and head_sha:
                rev_ok, rev_reason = _verify_git_revert_of_commit(
                    repo_root, entry.commit_sha, pr_base_sha, head_sha
                )
                if not rev_ok:
                    uncleared[entry.pr] = f"explicit_revert_unverified_in_git: {rev_reason}"
                    continue
            cleared.append(entry.pr)
            continue
        if entry.pr not in declared_remediates:
            uncleared[entry.pr] = f"PR #{pr_num} does not declare 'Remediates: #{entry.pr}'"
            continue
        if not (candidate_issues & set(entry.issues)):
            uncleared[entry.pr] = (
                f"PR #{pr_num} body issues {sorted(candidate_issues)} do not intersect "
                f"predecessor PR #{entry.pr} issues {list(entry.issues)}"
            )
            continue
        if effective_reviewed_files is None:
            uncleared[entry.pr] = (
                f"cannot verify anti-laundering file coverage for PR #{entry.pr}: "
                "reviewed_net_files not provided"
            )
            continue
        uncovered = sorted(set(entry.files) - effective_reviewed_files)
        if uncovered:
            uncleared[entry.pr] = (
                f"partial_remediation_cannot_launder_predecessor: PR #{pr_num} net diff does not "
                f"cover all changed files of PR #{entry.pr}; uncovered={uncovered}"
            )
            continue
        cleared.append(entry.pr)

    return ClearanceDecision(
        cleared_prs=tuple(cleared),
        uncleared_reasons=uncleared,
        sqlite_verified=True,
        remediation_base_sha=rem_base_sha,
        net_diff_sha256=net_digest,
    )
