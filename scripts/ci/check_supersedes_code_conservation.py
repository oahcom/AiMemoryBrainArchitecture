#!/usr/bin/env python3
"""Fail-closed supersedes_commits code conservation and release-branch 0-diff trap gate."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

NON_SUBSTANTIVE_PREFIXES = (
    "14-ai-development/reports/",
    "docs/en/14-ai-development/reports/",
    "docs/zh-CN/14-ai-development/reports/",
    "14-ai-development/work-items/",
    "docs/en/14-ai-development/work-items/",
    "docs/zh-CN/14-ai-development/work-items/",
)

HEX_SHA_RE = re.compile(r"^[0-9a-fA-F]{7,40}$")
LINE_SUPERSEDES_RE = re.compile(
    r"(?im)^[ \t]*(?:supersedes_commits?|aimba-supersedes-commits?)[ \t]*:[ \t]*(.*)$"
)
HTML_SUPERSEDES_RE = re.compile(
    r"(?is)<!--\s*aimba-supersedes-commits?\s*:\s*(.*?)\s*-->"
)
HTML_COMMENT_RE = re.compile(r"<!--.*?(?:-->|\Z)", re.DOTALL)
TOKEN_SPLIT_RE = re.compile(r"[\s,;]+")


@dataclass(frozen=True)
class ConservationResult:
    ok: bool
    declared_commits: tuple[str, ...]
    errors: tuple[str, ...]
    summary: str


def is_substantive_path(path: str) -> bool:
    """Return True unless path is pure report or work-item metadata."""
    normalized = path.replace("\\", "/").lstrip("./")
    return not any(normalized.startswith(prefix) for prefix in NON_SUBSTANTIVE_PREFIXES)


def strip_fenced_code_blocks(text: str) -> str:
    """Remove fenced markdown code blocks while preserving prose and HTML comments."""
    lines: list[str] = []
    fence_char: str | None = None
    fence_len = 0
    for line in text.splitlines():
        if fence_char is not None:
            closing = re.match(r"^ {0,3}(`+|~+)[ \t]*$", line)
            if closing and closing.group(1)[0] == fence_char and len(closing.group(1)) >= fence_len:
                fence_char, fence_len = None, 0
            continue
        opening = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if opening and (opening.group(1)[0] == "~" or "`" not in opening.group(2)):
            fence_char, fence_len = opening.group(1)[0], len(opening.group(1))
            continue
        lines.append(line)
    return "\n".join(lines)


def _parse_sha_list(raw_value: str, source_label: str) -> tuple[list[str], list[str]]:
    tokens: list[str] = []
    errors: list[str] = []
    cleaned = raw_value.strip()
    if not cleaned:
        errors.append(f"Empty supersedes_commits declaration in {source_label}.")
        return tokens, errors
    for tok in TOKEN_SPLIT_RE.split(cleaned):
        if not tok:
            continue
        if not HEX_SHA_RE.fullmatch(tok):
            errors.append(f"Invalid supersedes commit SHA token {tok!r} in {source_label}.")
        else:
            tokens.append(tok.lower())
    if not tokens and not errors:
        errors.append(f"Empty supersedes_commits declaration in {source_label}.")
    return tokens, errors


def extract_supersedes_tokens(text: str, source_label: str = "PR") -> tuple[list[str], list[str]]:
    """Extract declared supersedes commit SHA tokens and syntax errors from text."""
    if not text:
        return [], []
    unfenced = strip_fenced_code_blocks(text)
    tokens: list[str] = []
    errors: list[str] = []
    seen: set[str] = set()

    for match in HTML_SUPERSEDES_RE.finditer(unfenced):
        parsed, errs = _parse_sha_list(match.group(1), source_label)
        errors.extend(errs)
        for tok in parsed:
            if tok not in seen:
                seen.add(tok)
                tokens.append(tok)

    without_comments = HTML_COMMENT_RE.sub("", unfenced)
    for match in LINE_SUPERSEDES_RE.finditer(without_comments):
        parsed, errs = _parse_sha_list(match.group(1), source_label)
        errors.extend(errs)
        for tok in parsed:
            if tok not in seen:
                seen.add(tok)
                tokens.append(tok)

    return tokens, errors


def _run_git(
    repo_root: Path,
    args: list[str],
    *,
    binary: bool = False,
    input_bytes: bytes | None = None,
) -> subprocess.CompletedProcess[Any]:
    return subprocess.run(
        ["git", "-C", str(repo_root), *args],
        check=False,
        capture_output=True,
        text=not binary,
        input=input_bytes,
        timeout=30,
    )


def resolve_commit(repo_root: Path, ref: str) -> str | None:
    proc = _run_git(repo_root, ["rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"])
    if proc.returncode != 0:
        return None
    sha = proc.stdout.strip().lower()
    return sha if len(sha) == 40 else None


def is_ancestor(repo_root: Path, ancestor: str, descendant: str) -> bool:
    proc = _run_git(repo_root, ["merge-base", "--is-ancestor", ancestor, descendant])
    return proc.returncode == 0


def collect_commit_messages(repo_root: Path, base_sha: str, head_sha: str) -> str:
    proc = _run_git(repo_root, ["log", "--format=%B", f"{base_sha}..{head_sha}"])
    if proc.returncode != 0:
        raise RuntimeError(f"git log failed for {base_sha}..{head_sha}: {proc.stderr.strip()}")
    return proc.stdout


def _parse_nul_name_status(raw: bytes) -> list[tuple[str, str]]:
    parts = raw.split(b"\0")
    entries: list[tuple[str, str]] = []
    idx = 0
    while idx + 1 < len(parts):
        status = parts[idx].decode("utf-8", errors="replace")
        if not status:
            idx += 1
            continue
        path = parts[idx + 1].decode("utf-8", errors="surrogateescape")
        entries.append((status, path))
        idx += 2
    return entries


def commit_substantive_files(repo_root: Path, commit_sha: str) -> list[str]:
    """Return sorted substantive files added or modified by commit_sha."""
    proc = _run_git(
        repo_root,
        [
            "diff-tree",
            "--no-commit-id",
            "--name-status",
            "--no-renames",
            "-z",
            "-r",
            "-m",
            "--first-parent",
            "--root",
            commit_sha,
        ],
        binary=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"git diff-tree failed for {commit_sha}")
    paths = {
        path
        for status, path in _parse_nul_name_status(proc.stdout)
        if status in ("A", "M", "T") and is_substantive_path(path)
    }
    return sorted(paths)


def pr_changed_files(repo_root: Path, base_sha: str, head_sha: str) -> set[str]:
    """Return paths explicitly added or modified in the PR's real diff (base..HEAD)."""
    mb = _run_git(repo_root, ["merge-base", base_sha, head_sha])
    diff_base = mb.stdout.strip() if mb.returncode == 0 and mb.stdout.strip() else base_sha
    proc = _run_git(
        repo_root,
        ["diff", "--name-status", "--no-renames", "-z", diff_base, head_sha],
        binary=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"git diff failed for {diff_base}..{head_sha}")
    return {
        path
        for status, path in _parse_nul_name_status(proc.stdout)
        if status in ("A", "M", "T")
    }


def _blob_oid(repo_root: Path, rev: str, path: str) -> str | None:
    proc = _run_git(repo_root, ["rev-parse", "--verify", "--quiet", f"{rev}:{path}"])
    if proc.returncode != 0:
        return None
    oid = proc.stdout.strip()
    return oid or None


def file_satisfied_in_main(
    repo_root: Path,
    old_sha: str,
    main_sha: str,
    path: str,
) -> bool:
    """Return True if path's change from old_sha is already present on main_sha."""
    if is_ancestor(repo_root, old_sha, main_sha):
        return True

    old_blob = _blob_oid(repo_root, old_sha, path)
    main_blob = _blob_oid(repo_root, main_sha, path)
    if old_blob is None or main_blob is None:
        return False
    if old_blob == main_blob:
        return True

    parent_sha = resolve_commit(repo_root, f"{old_sha}^")
    if parent_sha is None:
        return False

    patch_proc = _run_git(
        repo_root,
        ["diff", "-U0", "--binary", parent_sha, old_sha, "--", path],
        binary=True,
    )
    if patch_proc.returncode != 0 or not patch_proc.stdout:
        return False

    main_content = _run_git(repo_root, ["cat-file", "blob", main_blob], binary=True)
    if main_content.returncode != 0:
        return False

    with tempfile.TemporaryDirectory(prefix="aimba-supersedes-") as tmp:
        tmp_path = Path(tmp)
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(main_content.stdout)
        apply_proc = subprocess.run(
            ["git", "apply", "--reverse", "--check", "--unidiff-zero", "--unsafe-paths"],
            cwd=str(tmp_path),
            input=patch_proc.stdout,
            capture_output=True,
            check=False,
            timeout=30,
        )
        return apply_proc.returncode == 0


def evaluate_supersedes_conservation(
    *,
    repo_root: Path,
    base_ref: str,
    base_sha: str,
    head_sha: str,
    pr_body: str,
    main_ref: str = "origin/main",
) -> ConservationResult:
    """Evaluate supersedes_commits code conservation and release-branch 0-diff trap."""
    resolved_base = resolve_commit(repo_root, base_sha)
    if resolved_base is None:
        return ConservationResult(
            ok=False,
            declared_commits=(),
            errors=(f"Cannot resolve PR base commit {base_sha!r}.",),
            summary=f"FAIL-CLOSED: cannot resolve PR base commit {base_sha!r}.",
        )
    resolved_head = resolve_commit(repo_root, head_sha)
    if resolved_head is None:
        return ConservationResult(
            ok=False,
            declared_commits=(),
            errors=(f"Cannot resolve PR head commit {head_sha!r}.",),
            summary=f"FAIL-CLOSED: cannot resolve PR head commit {head_sha!r}.",
        )

    body_tokens, body_errors = extract_supersedes_tokens(pr_body, "PR body")
    commit_messages = collect_commit_messages(repo_root, resolved_base, resolved_head)
    msg_tokens, msg_errors = extract_supersedes_tokens(commit_messages, "commit messages")

    parse_errors = [*body_errors, *msg_errors]
    raw_tokens: list[str] = []
    seen_raw: set[str] = set()
    for tok in [*body_tokens, *msg_tokens]:
        if tok not in seen_raw:
            seen_raw.add(tok)
            raw_tokens.append(tok)

    if not raw_tokens and not parse_errors:
        return ConservationResult(
            ok=True,
            declared_commits=(),
            errors=(),
            summary="PASS: no supersedes_commits declared.",
        )

    if parse_errors:
        return ConservationResult(
            ok=False,
            declared_commits=tuple(raw_tokens),
            errors=tuple(parse_errors),
            summary="FAIL-CLOSED: malformed supersedes_commits declaration.",
        )

    main_sha = resolve_commit(repo_root, main_ref)
    if main_sha is None:
        err = f"Cannot resolve main ref {main_ref!r} to verify supersedes_commits conservation."
        return ConservationResult(
            ok=False,
            declared_commits=tuple(raw_tokens),
            errors=(err,),
            summary=f"FAIL-CLOSED: {err}",
        )

    errors: list[str] = []
    resolved_commits: list[str] = []
    seen_full: set[str] = set()
    for tok in raw_tokens:
        full_sha = resolve_commit(repo_root, tok)
        if full_sha is None:
            errors.append(
                f"UNRESOLVABLE_SUPERSEDES_COMMIT: declared supersedes commit {tok!r} "
                "does not resolve to a valid commit in the repository."
            )
            continue
        if full_sha not in seen_full:
            seen_full.add(full_sha)
            resolved_commits.append(full_sha)

    pr_diff_files = pr_changed_files(repo_root, resolved_base, resolved_head)
    is_release_target = base_ref.startswith("release/")

    for old_sha in resolved_commits:
        substantive = commit_substantive_files(repo_root, old_sha)
        unlanded_in_main = [
            path
            for path in substantive
            if not file_satisfied_in_main(repo_root, old_sha, main_sha, path)
        ]

        if (
            is_release_target
            and is_ancestor(repo_root, old_sha, resolved_base)
            and not is_ancestor(repo_root, old_sha, main_sha)
            and unlanded_in_main
        ):
            errors.append(
                f"RELEASE_ANCESTOR_ZERO_DIFF_TRAP: supersedes commit {old_sha} is already "
                f"an ancestor of target {base_ref!r}, is NOT an ancestor of {main_ref!r}, "
                f"and has {len(unlanded_in_main)} substantive file(s) not landed on "
                f"{main_ref!r}: {', '.join(unlanded_in_main)}. Merging a supersedes PR "
                f"targeting {base_ref!r} would cause replay onto main to skip {old_sha} "
                "and permanently lose these files."
            )

        missing = [path for path in unlanded_in_main if path not in pr_diff_files]
        if missing:
            errors.append(
                f"CODE_CONSERVATION_VIOLATION: supersedes commit {old_sha} has "
                f"{len(missing)} substantive file(s) neither satisfied on {main_ref!r} "
                f"nor added/modified in PR diff ({resolved_base[:12]}..{resolved_head[:12]}): "
                f"{', '.join(missing)}."
            )

    if errors:
        return ConservationResult(
            ok=False,
            declared_commits=tuple(resolved_commits),
            errors=tuple(errors),
            summary=(
                f"FAIL-CLOSED: supersedes_commits conservation failed with "
                f"{len(errors)} violation(s)."
            ),
        )

    return ConservationResult(
        ok=True,
        declared_commits=tuple(resolved_commits),
        errors=(),
        summary=(
            f"PASS: verified supersedes_commits code conservation for "
            f"{len(resolved_commits)} commit(s)."
        ),
    )


def load_pr_event(event_path: str) -> tuple[str, str, str, str]:
    """Load (base_ref, base_sha, head_sha, pr_body) from a GitHub pull_request event JSON."""
    data = json.loads(Path(event_path).read_text(encoding="utf-8"))
    pr = data.get("pull_request")
    if not isinstance(pr, dict):
        raise ValueError("Missing pull_request object in event payload.")
    base = pr.get("base")
    head = pr.get("head")
    if not isinstance(base, dict) or not isinstance(head, dict):
        raise ValueError("Missing pull_request.base or pull_request.head in event payload.")
    base_ref = base.get("ref")
    base_sha = base.get("sha")
    head_sha = head.get("sha")
    if not all(isinstance(v, str) and v.strip() for v in (base_ref, base_sha, head_sha)):
        raise ValueError("Invalid base.ref, base.sha, or head.sha in event payload.")
    body = pr.get("body")
    if body is None:
        body = ""
    if not isinstance(body, str):
        raise ValueError("Invalid pull_request.body in event payload.")
    return base_ref.strip(), base_sha.strip(), head_sha.strip(), body


def _write_summary(result: ConservationResult) -> None:
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary_path:
        return
    with open(summary_path, "a", encoding="utf-8") as stream:
        stream.write(f"### Supersedes Code Conservation Gate\n\n- **Result**: {result.summary}\n")
        for err in result.errors:
            stream.write(f"- **Violation**: {err}\n")
        stream.write("\n")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--event-path", help="Path to GitHub pull_request event JSON.")
    parser.add_argument("--repo-root", default=".", help="Git repository root (default: .).")
    parser.add_argument("--main-ref", default="origin/main", help="Main ref (default: origin/main).")
    parser.add_argument("--base-ref", help="Target PR base branch name (e.g. release/2026-12-18).")
    parser.add_argument("--base-sha", help="Target PR base commit SHA.")
    parser.add_argument("--head-sha", help="PR head commit SHA.")
    parser.add_argument("--pr-body", default=None, help="PR body text.")
    parser.add_argument("--pr-body-file", help="Path to file containing PR body text.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        if args.event_path:
            base_ref, base_sha, head_sha, pr_body = load_pr_event(args.event_path)
        else:
            if not (args.base_ref and args.base_sha and args.head_sha):
                raise ValueError(
                    "Provide either --event-path or all of --base-ref, --base-sha, and --head-sha."
                )
            base_ref, base_sha, head_sha = args.base_ref, args.base_sha, args.head_sha
            if args.pr_body_file:
                pr_body = Path(args.pr_body_file).read_text(encoding="utf-8")
            else:
                pr_body = args.pr_body or ""

        result = evaluate_supersedes_conservation(
            repo_root=Path(args.repo_root),
            base_ref=base_ref,
            base_sha=base_sha,
            head_sha=head_sha,
            pr_body=pr_body,
            main_ref=args.main_ref,
        )
    except Exception as exc:
        print(f"::error::Supersedes Code Conservation Gate failed closed: {exc}", file=sys.stderr)
        return 1

    _write_summary(result)
    if result.ok:
        print(result.summary)
        return 0

    print(f"::error::{result.summary}", file=sys.stderr)
    for err in result.errors:
        print(f"::error::{err}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
