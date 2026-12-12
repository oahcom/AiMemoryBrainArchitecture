#!/usr/bin/env python3
"""Fail-closed validation of path claims in a pull-request body.

What it checks
--------------
Bare repository paths must exist in HEAD_SHA.
path:line claims must exist and reference an in-range line.
path §section claims must reference an existing heading.
Optional backtick-delimited quotes immediately following path:line claims
must equal the complete referenced line after Unicode NFKC normalization
and removal of trailing whitespace.

Examples and pasted command output live in fences; the fence is the
documented escape hatch, and it is the only one. Inline backticks are
not an escape hatch: a backticked path is still a claim.

Fenced blocks opened by ``` or ~~~ are excluded through their matching
closing fence. An unterminated fence excludes everything through EOF.

Exit codes
----------
0: All extracted claims verified.
1: One or more claim violations, including an empty body.
2: Invalid arguments, missing required input, or a Git/input failure.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path
from typing import NamedTuple


TOP_LEVEL_TREES = (
    "00-governance",
    "01-system-architecture",
    "08-bmcp-protocol",
    "13-engineering-decisions",
    "14-ai-development",
    "reviews",
    "scripts",
    "tests",
    "governance",
    "experiments",
    ".github",
    "crates",
    "docs",
)

EXTENSIONS = (
    "md", "py", "yaml", "yml", "json", "txt",
    "toml", "rs", "sh", "ts", "tsx", "js",
)

ROOT_PATTERN = "|".join(re.escape(item) for item in TOP_LEVEL_TREES)
EXT_PATTERN = "|".join(EXTENSIONS)

# Repository path components use an explicit character allowlist.
# This intentionally excludes Markdown/HTML separators such as backticks,
# semicolons, commas, ideographic commas, and angle brackets.
#
# Preserve the existing supported filename characters:
# letters, digits, -, _, ., ~, @, +, (, ), [, ], {, }.
PATH_COMPONENT = r"[A-Za-z0-9._~@+(){}\[\]-]+"

PATH_RE = re.compile(
    rf"(?<![A-Za-z0-9_./-])"
    rf"(?P<path>(?:{ROOT_PATTERN})/"
    rf"{PATH_COMPONENT}(?:/{PATH_COMPONENT})*"
    rf"\.(?:{EXT_PATTERN}))"
    rf"(?::(?P<line>[0-9]+)(?:-(?P<end>[0-9]+))?)?"
)

# Match candidate path-like tokens (including commas) so shell-style brace
# expansions such as ``dir/{a.md,b.md}`` and malformed brace expressions are
# detected intact rather than truncated at the first comma into a misleading
# CLAIM_PATH_MISSING diagnostic (issue #1764).
BRACE_CANDIDATE_RE = re.compile(
    rf"(?<![A-Za-z0-9_./-])"
    rf"(?P<expr>(?:{ROOT_PATTERN})/"
    rf"[A-Za-z0-9._~@+(){{}}\[\],-]+"
    rf"(?:/[A-Za-z0-9._~@+(){{}}\[\],-]+)*)"
)

BR_RE = re.compile(r"<br\s*/?>", re.IGNORECASE)
BASH_SEQUENCE_BRACE_RE = re.compile(
    r"^(?:[+-]?\d+\.\.[+-]?\d+|[A-Za-z]\.\.[A-Za-z])(?:\.\.[+-]?\d+)?$"
)

SECTION_RE = re.compile(
    r"§([A-Z]|[0-9]+(?:\.[0-9]+)*)(?![A-Za-z0-9_])"
)

TRAILING_PUNCTUATION = ".,;:)]>\"'*`"
IMMEDIATE_QUOTE_RE = re.compile(r"`([^`]*)`")


class Claim(NamedTuple):
    path: str
    line: int | None
    range_end: int | None
    quote: str | None
    section: str | None


class Violation(NamedTuple):
    code: str
    path: str
    line: int
    message: str
    claimed: str | None = None
    actual: str | None = None


class InputError(Exception):
    """An input or Git operation could not be evaluated safely."""


def normalize_line(value: str) -> str:
    """Apply the claim-carrier C4 comparison normalization."""
    return unicodedata.normalize("NFKC", value).rstrip()


def strip_fenced_blocks(body: str) -> list[str]:
    """Return body lines outside fenced code blocks."""
    result: list[str] = []
    fence: str | None = None

    for line in body.splitlines():
        stripped = line.strip()

        if fence is not None:
            if stripped.startswith(fence):
                fence = None
            continue

        if stripped.startswith("```"):
            fence = "```"
            continue

        if stripped.startswith("~~~"):
            fence = "~~~"
            continue

        result.append(line)

    return result


def skip_claim_suffix(text: str, position: int) -> int:
    """Skip trailing punctuation/backticks and following whitespace."""
    while (
        position < len(text)
        and text[position] in TRAILING_PUNCTUATION
    ):
        position += 1

    while position < len(text) and text[position].isspace():
        position += 1

    return position


def extract_immediate_quote(text: str, position: int) -> str | None:
    """Extract a quote only when it immediately follows the claim."""
    position = skip_claim_suffix(text, position)

    if position < len(text) and text[position] in "-—–:":
        position += 1
        while position < len(text) and text[position].isspace():
            position += 1

    quote_match = IMMEDIATE_QUOTE_RE.match(text, position)

    if quote_match:
        return quote_match.group(1)

    return None


def extract_section(text: str, position: int) -> str | None:
    """Extract an immediately following section marker and identifier."""
    position = skip_claim_suffix(text, position)
    section_match = SECTION_RE.match(text, position)

    if section_match:
        return section_match.group(1)

    return None


def _trim_outer_punctuation(expr: str) -> str:
    """Strip trailing sentence punctuation outside any open brace group."""
    depth = 0
    for ch in expr:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth = max(0, depth - 1)
    if depth != 0:
        return expr
    return expr.rstrip(".,")


def _is_unsupported_brace_expression(expr: str) -> bool:
    """Return True for brace-expanded or malformed-brace path expressions.

    Preserves balanced single-token literal braces such as ``{curly}.md``
    while rejecting multi-entry shell brace expansions (``{a,b,c}``),
    bash sequence expansions (``{1..5}``, ``{a..z}``, ``{01..10..2}``),
    empty braces (``{}``), nested braces (``{a,{b,c}}``), and unbalanced
    braces (unclosed ``{`` or unmatched ``}``).
    """
    if "{" not in expr and "}" not in expr:
        return False

    depth = 0
    group_start = -1

    for idx, ch in enumerate(expr):
        if ch == "{":
            if depth > 0:
                return True
            depth = 1
            group_start = idx
        elif ch == "}":
            if depth == 0:
                return True
            inner = expr[group_start + 1 : idx]
            if (
                not inner
                or "," in inner
                or BASH_SEQUENCE_BRACE_RE.fullmatch(inner)
            ):
                return True
            depth = 0
            group_start = -1

    return depth != 0


def extract_claims_and_syntax_violations(
    body: str,
) -> tuple[list[Claim], list[Violation]]:
    """Extract valid path claims and syntax violations for brace expressions."""
    claims: list[Claim] = []
    syntax_violations: dict[tuple[str, str, int, str], Violation] = {}

    for line in strip_fenced_blocks(body):
        for text in BR_RE.split(line):
            blocked_spans: list[tuple[int, int]] = []

            for brace_match in BRACE_CANDIDATE_RE.finditer(text):
                raw_expr = brace_match.group("expr")
                expr = _trim_outer_punctuation(raw_expr)
                span_start = brace_match.start()
                # Do not treat a surrounding wrapper "{valid/path.md}" as a
                # malformed brace expression when the opening "{" precedes it.
                if (
                    "{" not in expr
                    and expr.endswith("}")
                    and span_start > 0
                    and text[span_start - 1] == "{"
                ):
                    wrapped_expr = f"{{{expr}"
                    if not _is_unsupported_brace_expression(wrapped_expr):
                        continue
                    expr = wrapped_expr
                    span_start -= 1

                if _is_unsupported_brace_expression(expr):
                    span_end = span_start + len(expr)
                    blocked_spans.append((span_start, span_end))
                    violation = Violation(
                        "CLAIM_BRACE_EXPANSION_UNSUPPORTED",
                        expr,
                        0,
                        (
                            f"CLAIM_BRACE_EXPANSION_UNSUPPORTED {expr}: "
                            "brace-expanded or malformed brace path claims "
                            "are not supported; write each path as a separate "
                            "literal path claim"
                        ),
                    )
                    syntax_violations[violation_key(violation)] = violation

            for match in PATH_RE.finditer(text):
                if any(
                    match.start() < end and match.end() > start
                    for start, end in blocked_spans
                ):
                    continue

                path = match.group("path")
                line_text = match.group("line")
                end_text = match.group("end")

                quote = None
                section = None

                if line_text is not None:
                    quote = extract_immediate_quote(text, match.end())
                else:
                    section = extract_section(text, match.end())

                claims.append(
                    Claim(
                        path=path,
                        line=int(line_text) if line_text else None,
                        range_end=int(end_text) if end_text else None,
                        quote=quote,
                        section=section,
                    )
                )

    return claims, sorted(
        syntax_violations.values(),
        key=lambda item: (
            item.code,
            item.path,
            item.line,
            item.claimed or "",
        ),
    )


def extract_claims(body: str) -> list[Claim]:
    """Extract bare paths, path:line, and path §section occurrences."""
    claims, _ = extract_claims_and_syntax_violations(body)
    return claims


def git(
    root: Path,
    *arguments: str,
    check: bool = True,
) -> subprocess.CompletedProcess[bytes]:
    """Run Git without a shell and preserve binary file contents."""
    try:
        result = subprocess.run(
            ["git", *arguments],
            cwd=root,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
    except (OSError, ValueError) as exc:
        raise InputError(f"cannot execute git: {exc}") from exc

    if check and result.returncode != 0:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise InputError(
            f"git {' '.join(arguments)} failed"
            + (f": {detail}" if detail else "")
        )

    return result


def validate_head(root: Path, sha: str) -> None:
    """Verify that the supplied object is an available commit."""
    result = git(root, "cat-file", "-e", f"{sha}^{{commit}}", check=False)

    if result.returncode != 0:
        raise InputError(f"HEAD_SHA is not an available commit: {sha}")


def read_claimed_file(
    root: Path,
    sha: str,
    path: str,
) -> list[str] | None:
    """Return file lines, None for a genuinely missing tree path."""
    result = git(
        root,
        "cat-file",
        "-e",
        f"{sha}:{path}",
        check=False,
    )

    if result.returncode != 0:
        # A valid commit has already been established. Verify the path
        # independently so an unexpected Git/object failure is not
        # silently misreported as a missing file.
        listing = git(
            root,
            "ls-tree",
            "-r",
            "--full-tree",
            "--name-only",
            sha,
            "--",
            path,
        )

        entries = listing.stdout.decode("utf-8", errors="strict").splitlines()

        if path not in entries:
            return None

        raise InputError(
            f"git cat-file failed for an existing path: {path}"
        )

    shown = git(root, "show", f"{sha}:{path}")

    try:
        content = shown.stdout.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise InputError(f"file is not valid UTF-8: {path}") from exc

    return content.splitlines()


def violation_key(violation: Violation) -> tuple[str, str, int, str]:
    return (
        violation.code,
        violation.path,
        violation.line,
        violation.claimed or "",
    )


def check_claims(
    root: Path,
    sha: str,
    claims: list[Claim],
) -> tuple[int, list[Violation]]:
    """Validate all claim occurrences and collect distinct violations."""
    verified = 0
    violations: dict[tuple[str, str, int, str], Violation] = {}
    file_cache: dict[str, list[str] | None] = {}

    for claim in claims:
        if claim.path not in file_cache:
            file_cache[claim.path] = read_claimed_file(
                root, sha, claim.path
            )

        lines = file_cache[claim.path]
        claim_violations: list[Violation] = []

        if lines is None:
            claim_violations.append(
                Violation(
                    "CLAIM_PATH_MISSING",
                    claim.path,
                    claim.line or 0,
                    f"CLAIM_PATH_MISSING {claim.path}",
                )
            )
        elif claim.section is not None:
            heading_pattern = re.compile(
                rf"^#{{1,6}}\s*{re.escape(claim.section)}(?:[.\s]|$)"
            )

            if not any(
                heading_pattern.match(line.lstrip())
                for line in lines
            ):
                claim_violations.append(
                    Violation(
                        "CLAIM_SECTION_MISSING",
                        claim.path,
                        0,
                        (
                            f"CLAIM_SECTION_MISSING "
                            f"{claim.path} §{claim.section}"
                        ),
                    )
                )
        elif claim.line is not None:
            line_number = claim.line

            if line_number < 1 or line_number > len(lines):
                claim_violations.append(
                    Violation(
                        "CLAIM_LINE_OUT_OF_RANGE",
                        claim.path,
                        line_number,
                        (
                            f"CLAIM_LINE_OUT_OF_RANGE "
                            f"{claim.path}:{line_number} "
                            f"(file has {len(lines)} lines)"
                        ),
                    )
                )
            elif claim.quote is not None:
                actual = lines[line_number - 1]

                if normalize_line(claim.quote) != normalize_line(actual):
                    claim_violations.append(
                        Violation(
                            "CLAIM_QUOTE_MISMATCH",
                            claim.path,
                            line_number,
                            (
                                f"CLAIM_QUOTE_MISMATCH "
                                f"{claim.path}:{line_number}"
                            ),
                            claim.quote,
                            actual,
                        )
                    )

        if claim_violations:
            for violation in claim_violations:
                violations[violation_key(violation)] = violation
        else:
            verified += 1

    return verified, sorted(
        violations.values(),
        key=lambda item: (
            item.code,
            item.path,
            item.line,
            item.claimed or "",
        ),
    )


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate PR body path claims against a Git tree."
    )
    parser.add_argument("--head", help="HEAD_SHA override for tests")
    body_group = parser.add_mutually_exclusive_group()
    body_group.add_argument("--body", help="PR_BODY override for tests")
    body_group.add_argument("--body-file", help="Read body from a file")
    parser.add_argument("--root", default=".", help="Git repository root")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    try:
        args = parse_args(argv)

        sha = args.head if args.head is not None else os.environ.get(
            "HEAD_SHA", ""
        )

        if not re.fullmatch(r"[0-9a-fA-F]{40,64}", sha):
            print("ERROR: HEAD_SHA is absent or invalid", file=sys.stderr)
            return 2

        if args.body is not None:
            body = args.body
        elif args.body_file is not None:
            try:
                body = Path(args.body_file).read_text(encoding="utf-8")
            except (OSError, UnicodeError) as exc:
                raise InputError(f"cannot read body file: {exc}") from exc
        else:
            if "PR_BODY" not in os.environ:
                print("ERROR: PR_BODY is unset", file=sys.stderr)
                return 2
            body = os.environ["PR_BODY"]

        if not isinstance(body, str):
            raise InputError("PR body is not text")

        if not body.strip():
            print("PR_BODY_EMPTY")
            print(
                "PR body path claims: 0/0 claims verified "
                "(0 bare path, 0 path:line, 0 section), 1 violations"
            )
            return 1

        root = Path(args.root).resolve()

        if not root.is_dir():
            raise InputError(f"repository root is not a directory: {root}")

        claims, syntax_violations = extract_claims_and_syntax_violations(body)
        validate_head(root, sha)

        bare_count = sum(
            claim.line is None and claim.section is None
            for claim in claims
        )
        line_count = sum(
            claim.line is not None
            for claim in claims
        )
        section_count = sum(
            claim.section is not None
            for claim in claims
        )

        verified, claim_violations = check_claims(root, sha, claims)
        combined = {
            violation_key(v): v
            for v in (*syntax_violations, *claim_violations)
        }
        violations = sorted(
            combined.values(),
            key=lambda item: (
                item.code,
                item.path,
                item.line,
                item.claimed or "",
            ),
        )

        for violation in violations:
            print(violation.message)

            if violation.code == "CLAIM_QUOTE_MISMATCH":
                print(f"  claimed: {violation.claimed}")
                print(f"  actual:  {violation.actual}")

        print(
            f"PR body path claims: {verified}/{len(claims)} claims verified "
            f"({bare_count} bare path, {line_count} path:line, "
            f"{section_count} section), {len(violations)} violations"
        )

        return 1 if violations else 0

    except InputError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
