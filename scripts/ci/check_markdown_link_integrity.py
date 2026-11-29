#!/usr/bin/env python3
"""Enforce a shrink-only ratchet for dangling Markdown path references."""

from __future__ import annotations

import argparse
import os
import posixpath
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[2]
BASELINE_PATH = (
    ROOT / "scripts" / "ci" / "baselines" / "dangling-markdown-refs.txt"
)
GIT_TEXT_ENCODING = "utf-8"

FENCE_OPEN_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
INLINE_CODE_RE = re.compile(r"(`+)(?!`)([^\n]*?)(?<!`)\1(?!`)")
INLINE_LINK_RE = re.compile(
    r"\]\(\s*(<[^>\n]*>|[^\s)]+)"
    r"(?:\s+(?:\"[^\"\n]*\"|'[^'\n]*'|\([^()\n]*\)))?\s*\)"
)
REFERENCE_DEF_RE = re.compile(
    r"^ {0,3}\[[^\]\n]+\]:[ \t]*(<[^>\n]*>|[^\s]+)",
    re.MULTILINE,
)


class GitOutputDecodeError(RuntimeError):
    """Git returned content that is not valid UTF-8."""


def decode_git_output(raw: bytes, what: str) -> str:
    try:
        return raw.decode(GIT_TEXT_ENCODING)
    except UnicodeDecodeError as exc:
        raise GitOutputDecodeError(
            f"git output decode failed ({GIT_TEXT_ENCODING}) "
            f"while reading {what}: {exc}"
        ) from None


def mask_code(markdown: str) -> str:
    """Remove fenced blocks and inline code while preserving line structure."""
    lines = markdown.splitlines(keepends=True)
    masked: list[str] = []
    fence_char: str | None = None
    fence_length = 0

    for line in lines:
        if fence_char is not None:
            masked.append("\n" if line.endswith("\n") else "")
            closing = re.match(
                r"^ {0,3}(" + re.escape(fence_char) + r"+)[ \t]*$",
                line.rstrip("\r\n"),
            )
            if closing and len(closing.group(1)) >= fence_length:
                fence_char = None
                fence_length = 0
            continue

        opening = FENCE_OPEN_RE.match(line.rstrip("\r\n"))
        if opening:
            marker = opening.group(1)
            fence_char = marker[0]
            fence_length = len(marker)
            masked.append("\n" if line.endswith("\n") else "")
            continue

        masked.append(INLINE_CODE_RE.sub("", line))

    return "".join(masked)


def extract_markdown_references(markdown: str) -> set[str]:
    """Extract path references as original-target strings."""
    source = mask_code(markdown)
    references: set[str] = set()

    for match in INLINE_LINK_RE.finditer(source):
        target = match.group(1)

        # Angle brackets and braces in inline-link targets denote templates
        # or placeholders under this check's extraction policy. Reject them
        # before any attempt to unwrap optional syntax.
        if "<" in target or "{" in target:
            continue

        references.add(target)

    for match in REFERENCE_DEF_RE.finditer(source):
        target = match.group(1)

        # Angle brackets are valid optional delimiters in reference
        # definitions, so unwrap them here rather than rejecting the target.
        if target.startswith("<") and target.endswith(">"):
            target = target[1:-1]

        references.add(target)

    return references


def resolve_markdown_target(
    source_path: str,
    raw_target: str,
    files: set[str],
    directories: set[str],
) -> str | None:
    """Return the normalized dangling target path, or None if it resolves."""
    target = raw_target.strip()

    if not target or "<" in target or "{" in target:
        return None

    if re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", target):
        return None

    if target.startswith("#"):
        return None

    target = target.split("#", 1)[0].split("?", 1)[0]
    target = unquote(target)

    if not target:
        return None

    if target.startswith("/"):
        resolved = posixpath.normpath(target.lstrip("/"))
    else:
        resolved = posixpath.normpath(
            posixpath.join(posixpath.dirname(source_path), target)
        )

    # Preserve the normalized escape path. Removing leading ".." segments
    # would incorrectly turn an out-of-repository reference into an
    # apparently repository-relative path.
    if resolved == ".." or resolved.startswith("../"):
        return resolved

    if resolved not in files and resolved not in directories:
        return resolved

    return None


def dangling_references(
    markdown_files: dict[str, str],
    files: set[str],
    directories: set[str],
) -> set[str]:
    """Return dangling references in path<TAB>original-target format."""
    findings: set[str] = set()

    for source_path, content in markdown_files.items():
        for target in extract_markdown_references(content):
            if resolve_markdown_target(
                source_path, target, files, directories
            ) is not None:
                findings.add(f"{source_path}\t{target}")

    return findings


def read_baseline(path: Path) -> tuple[set[str] | None, str | None]:
    """Read and validate a non-empty, duplicate-free baseline."""
    if not path.is_file():
        return None, f"baseline is missing: {path}"

    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as exc:
        return None, f"unable to read baseline: {exc}"

    if not lines or not any(line.strip() for line in lines):
        return None, f"baseline is empty: {path}"

    entries = [line for line in lines if line.strip()]

    duplicates = sorted(
        entry for entry in set(entries) if entries.count(entry) > 1
    )
    if duplicates:
        return None, (
            "baseline contains duplicate entries: "
            + "; ".join(duplicates)
        )

    malformed = [
        entry for entry in entries
        if "\t" not in entry
        or not entry.split("\t", 1)[0]
        or not entry.split("\t", 1)[1]
    ]
    if malformed:
        return None, (
            "baseline contains malformed entries: "
            + "; ".join(malformed)
        )

    return set(entries), None


def check_ratchet(
    current: set[str],
    baseline: set[str],
) -> list[str]:
    """Report new findings and baseline entries that have disappeared."""
    errors: list[str] = []

    for entry in sorted(current - baseline):
        source, target = entry.split("\t", 1)
        errors.append(
            f"new dangling Markdown reference: {source} -> {target}"
        )

    for entry in sorted(baseline - current):
        source, target = entry.split("\t", 1)
        errors.append(
            f"baseline entry is no longer dangling; remove it from "
            f"the baseline: {source} -> {target}"
        )

    return errors


def git_output(*args: str) -> bytes:
    result = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )
    return result.stdout


def read_git_tree(tree: str) -> tuple[dict[str, str], set[str], set[str]]:
    """Read Markdown blobs and directory names exclusively from Git objects."""
    raw = git_output(
        "ls-tree", "-r", "-z", "--name-only", tree
    )

    paths = {
        decode_git_output(item, "git ls-tree path")
        for item in raw.split(b"\0")
        if item
    }

    files = paths
    directories: set[str] = set()

    for path in paths:
        parts = path.split("/")
        for index in range(1, len(parts)):
            directories.add("/".join(parts[:index]))

    markdown_files: dict[str, str] = {}

    for path in sorted(paths):
        if not path.endswith(".md"):
            continue

        content = git_output("show", f"{tree}:{path}")
        markdown_files[path] = decode_git_output(
            content, f"git show {tree}:{path}"
        )

    return markdown_files, files, directories


def write_baseline(
    current: set[str],
    baseline_path: Path = BASELINE_PATH,
) -> int:
    """Write a baseline only when the existing inventory can shrink."""
    temporary_path: str | None = None

    try:
        status_result = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=all"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            encoding=GIT_TEXT_ENCODING,
            errors="replace",
        )
        dirty_status = status_result.stdout

        if dirty_status:
            print(
                "baseline write refused: working tree is not clean; "
                "git status --porcelain --untracked-files=all:\n"
                + dirty_status.rstrip("\n"),
                file=sys.stderr,
            )
            return 2

        previous, error = read_baseline(baseline_path)

        if previous is None:
            print(
                "baseline write refused: cannot prove the new baseline "
                f"only shrinks: {error}",
                file=sys.stderr,
            )
            return 2

        added = sorted(current - previous)

        if added:
            print(
                "baseline write refused: the regenerated baseline would "
                f"add {len(added)} entr"
                f"{'y' if len(added) == 1 else 'ies'}; "
                "this baseline may only shrink:",
                file=sys.stderr,
            )
            for entry in added:
                print(f"  + {entry}", file=sys.stderr)
            return 2

        content = "".join(entry + "\n" for entry in sorted(current))

        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=baseline_path.parent,
            prefix=f".{baseline_path.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            temporary_path = temporary_file.name
            temporary_file.write(content)
            temporary_file.flush()
            os.fsync(temporary_file.fileno())

        os.replace(temporary_path, baseline_path)
        temporary_path = None

        print(f"baseline written: {len(current)} entries")
        return 0

    except (OSError, subprocess.CalledProcessError, RuntimeError) as exc:
        detail = str(exc)
        if isinstance(exc, subprocess.CalledProcessError):
            detail = (
                f"{exc}; stdout={exc.stdout!r}; stderr={exc.stderr!r}"
            )
        print(f"baseline write refused: {detail}", file=sys.stderr)
        return 2

    finally:
        if temporary_path is not None:
            try:
                os.unlink(temporary_path)
            except FileNotFoundError:
                pass
            except OSError as cleanup_error:
                print(
                    "baseline write refused: unable to remove temporary "
                    f"file {temporary_path}: {cleanup_error}",
                    file=sys.stderr,
                )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check Markdown path references using a shrink-only ratchet."
    )
    parser.add_argument(
        "--tree",
        default="HEAD",
        help="Git tree or commit to inspect (default: HEAD)",
    )
    parser.add_argument(
        "--write-baseline",
        action="store_true",
        help="Shrink the committed baseline after verifying no new findings",
    )
    args = parser.parse_args(argv)

    baseline, baseline_error = read_baseline(BASELINE_PATH)
    if baseline is None:
        print(f"::error::INCOMPLETE: {baseline_error}", file=sys.stderr)
        return 2

    try:
        markdown_files, files, directories = read_git_tree(args.tree)
        current = dangling_references(
            markdown_files, files, directories
        )
    except (
        OSError,
        subprocess.CalledProcessError,
        RuntimeError,
    ) as exc:
        print(
            f"::error::INCOMPLETE: unable to inspect Git tree "
            f"{args.tree}: {exc}",
            file=sys.stderr,
        )
        return 2

    if args.write_baseline:
        return write_baseline(current)

    errors = check_ratchet(current, baseline)

    for error in errors:
        print(f"::error::{error}", file=sys.stderr)

    if errors:
        return 1

    print(
        "Markdown link integrity: PASS "
        f"({len(current)} pre-existing dangling references)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
