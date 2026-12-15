"""Git-verified baseline bootstrap, freeze, and atomic write helpers for session identity ratchet.

Extracted from ``scripts/ci/check_session_identity.py`` to keep that module
within size bounds while preserving CLI and Python API compatibility.
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable


def write_baseline_bytes(path: Path, identities: set[str], header: str) -> None:
    """Atomically write the sorted session-identity baseline file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    body = header
    if identities:
        body += "\n".join(sorted(identities)) + "\n"
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            tmp_path = Path(handle.name)
            handle.write(body)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, path)
    except BaseException:
        if tmp_path is not None:
            try:
                tmp_path.unlink(missing_ok=True)
            except OSError:
                pass
        raise


def bootstrap_baseline(
    root: Path,
    baseline_path: Path,
    base_ref: str | None,
    current_violations: list[Any],
    *,
    git_fn: Callable[..., Any],
    git_text_fn: Callable[..., str],
    baseline_repo_path_fn: Callable[[Path, Path], str],
    extract_archive_fn: Callable[[Path, str], Path],
    scan_tree_fn: Callable[[Path], tuple[list[Any], int]],
    identities_fn: Callable[[list[Any]], set[str]],
    parse_baseline_fn: Callable[[Path], set[str]],
    write_baseline_bytes_fn: Callable[[Path, set[str]], None],
) -> int:
    """Create the baseline from a verified target-branch Git tree."""
    if not base_ref:
        print(
            "ERROR: --bootstrap-baseline requires --base-ref REF",
            file=sys.stderr,
        )
        return 2

    try:
        shallow = git_text_fn(root, "rev-parse", "--is-shallow-repository")
        if shallow == "true":
            raise RuntimeError(
                "shallow repository; fetch complete history before bootstrap"
            )

        resolved_ref = git_text_fn(
            root, "rev-parse", "--verify", f"{base_ref}^{{commit}}"
        )
        git_text_fn(root, "merge-base", "HEAD", resolved_ref)

        baseline_repo_path = baseline_repo_path_fn(root, baseline_path)
        exists_in_base = git_fn(
            root,
            "cat-file",
            "-e",
            f"{resolved_ref}:{baseline_repo_path}",
        )
        if exists_in_base.returncode == 0:
            raise RuntimeError(
                "bootstrap refused: target base tree already contains "
                f"{baseline_repo_path}; baseline deletion cannot reset the ratchet"
            )

        # Distinguish a genuinely absent path from an invalid/unreadable tree.
        git_text_fn(root, "cat-file", "-e", f"{resolved_ref}^{{tree}}")

        base_root = extract_archive_fn(root, resolved_ref)
        try:
            base_violations, _ = scan_tree_fn(base_root)
        finally:
            shutil.rmtree(base_root, ignore_errors=True)

        if any(v.code == "SESSION_YAML_INVALID" for v in base_violations):
            raise RuntimeError(
                "bootstrap refused: target base tree contains invalid manifest YAML"
            )

        base_identities = identities_fn(base_violations)

        if any(v.code == "SESSION_YAML_INVALID" for v in current_violations):
            raise RuntimeError(
                "bootstrap refused: current tree contains SESSION_YAML_INVALID"
            )

        current_identities = identities_fn(current_violations)
        introduced = current_identities - base_identities
        if introduced:
            print(
                "ERROR: bootstrap refused; current tree contains violations "
                "not present in the target base tree:",
                file=sys.stderr,
            )
            for identity in sorted(introduced):
                print(f"  {identity}", file=sys.stderr)
            return 1

        # A previous successful bootstrap in this working tree is accepted
        # only when its bytes parse to exactly the same base-tree debt set.
        if baseline_path.exists():
            existing = parse_baseline_fn(baseline_path)
            if existing != base_identities:
                raise RuntimeError(
                    "bootstrap refused: existing working-tree baseline "
                    "does not exactly match the target base tree"
                )

        write_baseline_bytes_fn(baseline_path, base_identities)
        print(
            f"SESSION IDENTITY BASELINE: bootstrapped {len(base_identities)} "
            f"entries from {resolved_ref} into {baseline_path.as_posix()}"
        )
        return 0

    except (OSError, UnicodeError, ValueError, RuntimeError) as exc:
        print(f"ERROR: bootstrap cannot verify Git base: {exc}", file=sys.stderr)
        return 2


def freeze_baseline(
    root: Path,
    baseline_path: Path,
    target_ref: str,
    current_violations: list[Any],
    *,
    git_fn: Callable[..., Any],
    git_text_fn: Callable[..., str],
    baseline_repo_path_fn: Callable[[Path, Path], str],
    extract_archive_fn: Callable[[Path, str], Path],
    scan_tree_fn: Callable[[Path], tuple[list[Any], int]],
    identities_fn: Callable[[list[Any]], set[str]],
    write_baseline_bytes_fn: Callable[[Path, set[str]], None],
) -> int:
    """Update an existing baseline strictly from a verified target-ref Git tree.

    Freeze rules (issue #1548):
    1. Resolve target_ref to a commit, reject shallow repositories, and require
       a merge base with HEAD.
    2. Require the baseline file to exist in target_ref's Git tree,
       independently of its working-tree existence.
    3. Recompute violations exclusively from target_ref's work-items tree using
       git archive and scan_tree.
    4. Reject invalid YAML in target_ref or the current tree.
    5. Require current_tree_violations - ref_tree_violations to be empty.
    6. Print every rejected identity and exit 1 without modifying baseline
       bytes when the difference is nonempty.
    7. Write the sorted target_ref-derived identity set only after every
       validation succeeds.
    8. Remain idempotent for repeated freezes from the same target_ref.
    """
    if not target_ref or not target_ref.strip():
        print("ERROR: --freeze-from requires a non-empty REF", file=sys.stderr)
        return 2

    try:
        shallow = git_text_fn(root, "rev-parse", "--is-shallow-repository")
        if shallow == "true":
            raise RuntimeError(
                "shallow repository; fetch complete history before freeze"
            )

        resolved_ref = git_text_fn(
            root,
            "rev-parse",
            "--verify",
            f"{target_ref}^{{commit}}",
        )
        git_text_fn(root, "merge-base", "HEAD", resolved_ref)

        baseline_repo_path = baseline_repo_path_fn(root, baseline_path)
        # Verify target_ref tree is readable before checking baseline presence.
        git_text_fn(root, "cat-file", "-e", f"{resolved_ref}^{{tree}}")

        exists_in_ref = git_fn(
            root,
            "cat-file",
            "-e",
            f"{resolved_ref}:{baseline_repo_path}",
        )
        if exists_in_ref.returncode != 0:
            raise RuntimeError(
                f"freeze refused: target ref {target_ref} does not contain "
                f"{baseline_repo_path}; use --bootstrap-baseline --base-ref REF "
                "for initial creation"
            )

        ref_root = extract_archive_fn(root, resolved_ref)
        try:
            ref_violations, _ = scan_tree_fn(ref_root)
        finally:
            shutil.rmtree(ref_root, ignore_errors=True)

        if any(v.code == "SESSION_YAML_INVALID" for v in ref_violations):
            raise RuntimeError(
                "freeze refused: target ref tree contains invalid manifest YAML"
            )

        if any(v.code == "SESSION_YAML_INVALID" for v in current_violations):
            raise RuntimeError(
                "freeze refused: current tree contains SESSION_YAML_INVALID"
            )

        ref_identities = identities_fn(ref_violations)
        current_identities = identities_fn(current_violations)
        introduced = current_identities - ref_identities
        if introduced:
            print(
                "ERROR: freeze refused; current tree contains violations "
                "not present in the target ref tree:",
                file=sys.stderr,
            )
            for identity in sorted(introduced):
                print(f"  {identity}", file=sys.stderr)
            return 1

        write_baseline_bytes_fn(baseline_path, ref_identities)
        print(
            f"SESSION IDENTITY BASELINE: froze {len(ref_identities)} "
            f"entries from {resolved_ref} into {baseline_path.as_posix()}"
        )
        return 0

    except (OSError, UnicodeError, ValueError, RuntimeError) as exc:
        print(f"ERROR: freeze cannot verify Git ref: {exc}", file=sys.stderr)
        return 2
