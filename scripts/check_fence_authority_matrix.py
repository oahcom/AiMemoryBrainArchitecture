#!/usr/bin/env python3
"""Read-only audit: does any non-D path issue outward-visible Fence/Cursor values?

Authority: AID-2026-707/prompt-v1.md:84-91 (D is the sole logical Fence/Cursor
issuer; storage must not create, issue or advance logical generation/cursor
values) and 10-storage-consistency/storage-physical-consistency-contract.md:294,
315,367.

Scope: production Rust only. Anything under `tests/` or after a `#[cfg(test)]`
marker in a file is a test double and out of scope -- the gate is about
shipped issuance, and test fixtures legitimately fake counters.

Exit codes: 0 = no non-D issuance site found, 1 = at least one found (printed as
`file:line`), 2 = scan could not be performed.

Not wired into CI by design; run it by hand:

    python scripts/check_fence_authority_matrix.py
    python scripts/check_fence_authority_matrix.py --root <repo>
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

# Each rule: (id, compiled pattern, why it is a non-D issuance site).
RULES = [
    (
        "LOCAL_FENCE_SEQUENCE",
        re.compile(r"MAX\(fence_sequence\)"),
        "storage derives the next logical fence sequence from its own rows",
    ),
    (
        "LOCAL_GENERATION_SEQUENCE",
        re.compile(r"MAX\(generation\)"),
        "storage derives a logical generation from its own rows",
    ),
    (
        "LOCAL_COUNTER_ADVANCE",
        re.compile(r"UPDATE\s+fence_meta\s+SET\s+next_seq", re.IGNORECASE),
        "storage advances its own fence counter",
    ),
    (
        "LOCAL_COUNTER_ADVANCE",
        re.compile(r"next_seq\s*\+\s*1"),
        "storage advances its own fence counter",
    ),
    (
        "LOCAL_FENCE_INCREMENT",
        re.compile(r"fence_generation\s*[:=]\s*[A-Za-z_][A-Za-z0-9_.()]*\s*\+\s*1"),
        "a non-D component increments a logical fence generation",
    ),
    (
        "LOCAL_SEQUENCE_INCREMENT",
        re.compile(r"protocol_sequence\s*[:=]\s*[A-Za-z_][A-Za-z0-9_.()]*\s*\+\s*1"),
        "a non-D component increments its own logical sequence",
    ),
    (
        "LOCAL_ALLOCATOR",
        re.compile(r"fn\s+allocate_fence_sequence"),
        "an in-process allocator mints fence sequences",
    ),
]

CFG_TEST = re.compile(r"^\s*#\[cfg\(test\)\]\s*$")
TEST_MOD = re.compile(r"^\s*mod\s+\w*tests?\s*\{")


def production_lines(path: Path):
    """Yield (lineno, line) for the shipped part of a Rust file.

    Only a trailing `#[cfg(test)] mod tests { .. }` block is skipped. A
    `#[cfg(test)]` on a single helper function does not end the shipped code,
    and treating it as the end silently dropped every hit after it.
    """
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as error:
        raise SystemExit(f"::error:: cannot read {path}: {error}")
    lines = text.splitlines()
    cutoff = len(lines)
    for index, line in enumerate(lines):
        if not CFG_TEST.match(line):
            continue
        for follow in lines[index + 1:]:
            if not follow.strip() or follow.lstrip().startswith("#["):
                continue
            if TEST_MOD.match(follow):
                cutoff = index
            break
        if cutoff != len(lines):
            break
    for lineno, line in enumerate(lines[:cutoff], 1):
        yield lineno, line


def scan(root: Path) -> list[tuple[str, int, str, str]]:
    crates = root / "crates"
    if not crates.is_dir():
        raise SystemExit(f"::error:: no crates/ directory under {root}")
    findings = []
    for path in sorted(crates.rglob("*.rs")):
        parts = {part.lower() for part in path.parts}
        if "tests" in parts or "benches" in parts or "examples" in parts:
            continue
        for lineno, line in production_lines(path):
            for rule_id, pattern, why in RULES:
                if pattern.search(line):
                    rel = path.relative_to(root).as_posix()
                    findings.append((rel, lineno, rule_id, why))
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        default=str(Path(__file__).resolve().parent.parent),
        help="repository root (default: parent of scripts/)",
    )
    args = parser.parse_args()

    findings = scan(Path(args.root).resolve())
    if not findings:
        print("fence authority matrix: OK - no non-D issuance site in production code")
        return 0

    print(
        "fence authority matrix: FAIL - %d non-D Fence/Cursor issuance site(s) "
        "violate D-sole-issuer (AID-2026-707:84-91)" % len(findings)
    )
    for rel, lineno, rule_id, why in findings:
        print(f"{rel}:{lineno}: {rule_id} - {why}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
