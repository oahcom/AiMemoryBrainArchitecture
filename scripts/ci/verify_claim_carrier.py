#!/usr/bin/env python3
"""Fail-closed validator for the #262 AC6 claim carrier.

The carrier (`reviews/architecture/claim-verification/claims.yaml`) records, for
every assertion of the independent review in issue comment 7153382475, the exact
source line it rests on. This script re-derives the answer from the tree instead
of trusting the record: it never rewrites the data and never repairs a line
number, so a drifted anchor fails here instead of passing silently.

What it checks
--------------
C1_SCHEMA                required fields present, `verdict` in the enumeration, ids unique
C2_PATH_EXISTS           the file of `path_line` exists under `--root`
C3_LINE_IN_RANGE         1 <= line <= number of lines in that file
C4_QUOTE_MATCHES_LINE    `quote` equals that line as a whole line (NFKC, trailing
                         whitespace ignored) -- not a substring match
C5_VERDICT_CONSISTENCY   VERIFIED / MISMATCH / PARTIAL need a `path_line`;
                         NOT_REPRODUCIBLE needs a `note` explaining why
C6_COUNTS_DECLARED       header `counts:` equals the tallies actually present
C7_COMMENT_DECLARATION   the comment's own 22/18/1/1/2 arithmetic is internally
                         consistent, and `anchor_rows` equals the rows on disk

C4 is the rule that matters. A containment test would accept a true prefix, and
a true prefix is exactly how a shortened or invented quote survives review.

Exit codes
----------
0  every rule passed
1  one or more rules failed (one `C<n>_<NAME> <id> <reason>` line each)
2  unreadable input or bad CLI arguments
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import unicodedata
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover - environment guard
    print("ERROR: PyYAML is required: python -m pip install PyYAML", file=sys.stderr)
    raise SystemExit(2)

VERDICTS = ("VERIFIED", "MISMATCH", "PARTIAL", "NOT_REPRODUCIBLE")
NO_PATH = "NO_PATH"
REQUIRED_FIELDS = ("id", "assertion", "path_line", "quote", "verdict", "note")
COUNT_KEYS = ("verified", "mismatch", "partial", "not_reproducible")
PATH_LINE = re.compile(r"^(?P<path>.+):(?P<line>\d+)$")
MIN_NOTE_CHARS = 12

DEFAULT_DATA = Path("reviews/architecture/claim-verification/claims.yaml")


def norm(text: str) -> str:
    """Normalize a line for whole-line comparison: NFKC, trailing whitespace out."""
    return unicodedata.normalize("NFKC", text or "").rstrip()


def _failures(rule: str, object_id: str, reason: str) -> str:
    return f"{rule} {object_id} {reason}"


def _tally(claims: list[dict[str, Any]]) -> dict[str, int]:
    tally = {key: 0 for key in COUNT_KEYS}
    for claim in claims:
        verdict = claim.get("verdict")
        if verdict in VERDICTS:
            tally[verdict.lower()] += 1
    return tally


def _resolve(root: Path, relative: str) -> Path | None:
    """Resolve a carrier path inside `root`; None if it escapes the root."""
    candidate = (root / relative).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError:
        return None
    return candidate


def _source_commit(root: Path, data: Any) -> tuple[bool, str | None]:
    """Return (is_git_repo, resolved_commit) for the declared source snapshot.

    A non-Git root intentionally uses the filesystem fallback for synthetic
    tests. Once `root` is inside a Git worktree, however, an absent, malformed,
    or unavailable declared commit must not silently select the worktree.
    """
    try:
        repository = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--is-inside-work-tree"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except OSError:
        # Git inspection could not be performed; fail closed rather than
        # treating an indeterminate root as a synthetic non-Git directory.
        return True, None

    git_entry_exists = (root / ".git").exists() or (root / ".git").is_symlink()

    if repository.returncode != 0:
        # Permit filesystem fallback only when Git positively identifies a
        # non-repository and no .git entry exists at the root.
        if (
            "not a git repository" in repository.stderr.lower()
            and not git_entry_exists
        ):
            return False, None
        return True, None

    if repository.stdout.strip() != "true":
        return True, None

    source = data.get("source") if isinstance(data, dict) else None
    commit = source.get("read_at_commit") if isinstance(source, dict) else None
    if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-fA-F]{40}", commit):
        return True, None

    try:
        result = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--verify", "--quiet", f"{commit}^{{commit}}"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except OSError:
        return True, None
    if result.returncode != 0:
        return True, None
    resolved = result.stdout.strip()
    if not re.fullmatch(r"[0-9a-fA-F]{40}", resolved):
        return True, None
    return True, resolved


def _read_source_lines(
    root: Path,
    relative: str,
    resolved: Path,
    source_commit: str | None,
    is_git_repo: bool,
) -> list[str] | None:
    """Read a claim source from its declared Git snapshot or the filesystem fallback."""
    if source_commit is not None:
        try:
            result = subprocess.run(
                ["git", "-C", str(root), "show", f"{source_commit}:{relative}"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
        except OSError:
            return None
        if result.returncode != 0:
            return None
        return result.stdout.splitlines()

    # Filesystem fallback is reserved for synthetic roots that are not Git
    # repositories. A Git repository with an invalid/unavailable declared
    # snapshot must fail closed instead of validating against its worktree.
    if is_git_repo:
        return None
    if not resolved.is_file():
        return None
    return resolved.read_text(encoding="utf-8", errors="replace").splitlines()


def validate(root: Path, data: Any) -> list[str]:
    """Return every rule violation; an empty list means the carrier holds."""
    problems: list[str] = []

    if not isinstance(data, dict):
        return [_failures("C1_SCHEMA", "carrier", "top level is not a mapping")]

    raw_claims = data.get("claims")
    if not isinstance(raw_claims, list) or not raw_claims:
        return [_failures("C1_SCHEMA", "carrier", "`claims` is missing or empty")]

    claims: list[dict[str, Any]] = [c for c in raw_claims if isinstance(c, dict)]
    is_git_repo, source_commit = _source_commit(root, data)
    if is_git_repo and source_commit is None:
        problems.append(
            _failures(
                "C2_PATH_EXISTS",
                "carrier",
                "`source.read_at_commit` is missing, malformed, or unavailable in this Git repository",
            )
        )
    if len(claims) != len(raw_claims):
        problems.append(
            _failures("C1_SCHEMA", "carrier", "`claims` contains a non-mapping entry")
        )

    # ---- C1_SCHEMA ------------------------------------------------------
    seen: set[str] = set()
    for index, claim in enumerate(claims):
        claim_id = claim.get("id")
        label = claim_id if isinstance(claim_id, str) and claim_id else f"row[{index}]"
        missing = [field for field in REQUIRED_FIELDS if field not in claim]
        if missing:
            problems.append(
                _failures("C1_SCHEMA", label, "missing field(s): " + ", ".join(missing))
            )
            continue
        if not isinstance(claim_id, str) or not claim_id.strip():
            problems.append(_failures("C1_SCHEMA", label, "`id` is empty"))
        elif claim_id in seen:
            problems.append(_failures("C1_SCHEMA", label, "duplicate `id`"))
        else:
            seen.add(claim_id)
        if not isinstance(claim.get("assertion"), str) or not claim["assertion"].strip():
            problems.append(_failures("C1_SCHEMA", label, "`assertion` is empty"))
        if claim.get("verdict") not in VERDICTS:
            problems.append(
                _failures(
                    "C1_SCHEMA",
                    label,
                    f"`verdict` not in {list(VERDICTS)}: {claim.get('verdict')!r}",
                )
            )
        if not isinstance(claim.get("path_line"), str):
            problems.append(_failures("C1_SCHEMA", label, "`path_line` is not a string"))
        if not isinstance(claim.get("note"), str):
            problems.append(_failures("C1_SCHEMA", label, "`note` is not a string"))
        if claim.get("quote") is not None and not isinstance(claim.get("quote"), str):
            problems.append(_failures("C1_SCHEMA", label, "`quote` is not a string or null"))

    # ---- C2 / C3 / C4 ---------------------------------------------------
    for claim in claims:
        claim_id = claim.get("id") if isinstance(claim.get("id"), str) else "row"
        path_line = claim.get("path_line")
        quote = claim.get("quote")
        if not isinstance(path_line, str):
            continue
        if path_line == NO_PATH:
            if norm(quote or ""):
                problems.append(
                    _failures(
                        "C4_QUOTE_MATCHES_LINE",
                        claim_id,
                        "NO_PATH row carries a quote; nothing to match it against",
                    )
                )
            continue

        match = PATH_LINE.match(path_line)
        if not match:
            problems.append(
                _failures("C2_PATH_EXISTS", claim_id, f"not `path:line`: {path_line!r}")
            )
            continue
        relative, number = match.group("path"), int(match.group("line"))

        resolved = _resolve(root, relative)
        if resolved is None:
            problems.append(
                _failures("C2_PATH_EXISTS", claim_id, f"path escapes the root: {relative}")
            )
            continue

        # Do not emit a second per-claim path error or consult the worktree
        # after the carrier-level fail-closed snapshot-resolution error.
        if is_git_repo and source_commit is None:
            continue

        lines = _read_source_lines(root, relative, resolved, source_commit, is_git_repo)
        if lines is None:
            if source_commit is None:
                reason = f"no such file: {relative}"
            else:
                reason = f"no such file at source commit {source_commit}: {relative}"
            problems.append(_failures("C2_PATH_EXISTS", claim_id, reason))
            continue

        if number < 1 or number > len(lines):
            problems.append(
                _failures(
                    "C3_LINE_IN_RANGE",
                    claim_id,
                    f"{relative} has {len(lines)} lines, cited {number}",
                )
            )
            continue

        actual = lines[number - 1]
        if norm(actual) != norm(quote or ""):
            problems.append(
                _failures(
                    "C4_QUOTE_MATCHES_LINE",
                    claim_id,
                    f"{path_line} reads {actual[:90]!r}, quote is {(quote or '')[:90]!r}",
                )
            )

    # ---- C5_VERDICT_CONSISTENCY ----------------------------------------
    # A VERIFIED row normally has to point at a line. The one exception is a
    # claim of the form "no such symbol anywhere", which has no line to point
    # at: those rows must record the search that established the absence, so a
    # bare VERIFIED / NO_PATH row still fails.
    for claim in claims:
        claim_id = claim.get("id") if isinstance(claim.get("id"), str) else "row"
        verdict = claim.get("verdict")
        path_line = claim.get("path_line")
        note = claim.get("note") if isinstance(claim.get("note"), str) else ""
        if verdict in ("VERIFIED", "MISMATCH", "PARTIAL") and path_line == NO_PATH:
            if verdict != "VERIFIED" or "git grep" not in note:
                problems.append(
                    _failures("C5_VERDICT_CONSISTENCY", claim_id, f"{verdict} without a path_line")
                )
        if verdict == "NOT_REPRODUCIBLE" and len(note.strip()) < MIN_NOTE_CHARS:
            problems.append(
                _failures(
                    "C5_VERDICT_CONSISTENCY",
                    claim_id,
                    "NOT_REPRODUCIBLE without a note explaining why",
                )
            )

    # ---- C6_COUNTS_DECLARED --------------------------------------------
    declared = data.get("counts")
    if not isinstance(declared, dict):
        problems.append(_failures("C6_COUNTS_DECLARED", "carrier", "`counts` is missing"))
    else:
        tally = _tally(claims)
        for key in COUNT_KEYS:
            value = declared.get(key)
            if not isinstance(value, int):
                problems.append(
                    _failures("C6_COUNTS_DECLARED", key, f"not an integer: {value!r}")
                )
            elif value != tally[key]:
                problems.append(
                    _failures(
                        "C6_COUNTS_DECLARED",
                        key,
                        f"declared {value}, actual {tally[key]}",
                    )
                )
        total = declared.get("total")
        if total is not None and total != len(claims):
            problems.append(
                _failures(
                    "C6_COUNTS_DECLARED",
                    "total",
                    f"declared {total}, actual {len(claims)}",
                )
            )

    # ---- C7_COMMENT_DECLARATION ----------------------------------------
    declaration = data.get("comment_declaration")
    if not isinstance(declaration, dict):
        problems.append(
            _failures("C7_COMMENT_DECLARATION", "carrier", "`comment_declaration` is missing")
        )
    else:
        values = {}
        for key in ("total",) + COUNT_KEYS:
            value = declaration.get(key)
            if not isinstance(value, int):
                problems.append(
                    _failures("C7_COMMENT_DECLARATION", key, f"not an integer: {value!r}")
                )
            else:
                values[key] = value
        if len(values) == len(COUNT_KEYS) + 1:
            parts = sum(values[key] for key in COUNT_KEYS)
            if parts != values["total"]:
                problems.append(
                    _failures(
                        "C7_COMMENT_DECLARATION",
                        "total",
                        f"{values['total']} != {'+'.join(str(values[k]) for k in COUNT_KEYS)}={parts}",
                    )
                )
    anchor_rows = data.get("anchor_rows")
    if not isinstance(anchor_rows, int):
        problems.append(
            _failures("C7_COMMENT_DECLARATION", "anchor_rows", "missing or not an integer")
        )
    elif anchor_rows != len(claims):
        problems.append(
            _failures(
                "C7_COMMENT_DECLARATION",
                "anchor_rows",
                f"declared {anchor_rows}, actual {len(claims)}",
            )
        )

    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--data", type=Path, default=None, help=f"default: <root>/{DEFAULT_DATA}")
    args = parser.parse_args(argv)

    root = args.root.resolve()
    data_path = args.data or (root / DEFAULT_DATA)
    try:
        data = yaml.safe_load(data_path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as error:
        print(f"ERROR: cannot read {data_path}: {error}", file=sys.stderr)
        return 2

    problems = validate(root, data)
    for problem in problems:
        print(problem)
    if problems:
        print(f"CLAIM CARRIER FAIL  {len(problems)} violation(s)", file=sys.stderr)
        return 1

    claims = data["claims"]
    tally = _tally(claims)
    print(
        "CLAIM CARRIER PASS  "
        f"anchors={len(claims)}  "
        + "  ".join(f"{key}={tally[key]}" for key in COUNT_KEYS)
        + "  C1-C7 satisfied"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
