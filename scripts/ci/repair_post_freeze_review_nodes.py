#!/usr/bin/env python3
"""Insert the nine-key `review:` node into the eight post-freeze stub manifests.

The review-contract ratchet refuses debt that appeared after the freeze commit,
so these manifests cannot be grandfathered: the only repair is the data itself.
This tool writes that data and nothing else.

Scope is a fixed list, not a repository scan. A scanner would keep "fixing" the
next stub that lands and would silently turn a targeted repair into a policy
decision; a reviewer must add a path here deliberately.

The node is written only into a manifest that declares no `review:` node at all.
A manifest that already carries one is SKIP_EXISTING and is never edited, so a
second run is a no-op by construction rather than by diffing.

Every transformed manifest is re-parsed with the checker's own `_review_node()`
before anything is written: the tool cannot disagree with the gate about what a
compliant node is. Any target that fails self-verification aborts the whole run
with no files written.
"""

from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT_DIR = Path(__file__).resolve().parent

sys.path.insert(0, str(SCRIPT_DIR))
import check_repository_hygiene as hygiene  # noqa: E402


TARGET_IDS = (
    "813",
    "814",
    "815",
    "816",
    "817",
    "818",
    "819",
    "821",
)
TARGETS = tuple(
    f"14-ai-development/work-items/AID-2026-{aid}/manifest.yaml"
    for aid in TARGET_IDS
)

# `status: PENDING` because no independent review record exists for any of these
# work items. `BLOCKED` would require a non-empty blocker_reason and
# exception_ref, i.e. an invented blocker; `PASSED` would assert a review that
# never happened.
REVIEW_BLOCK = (
    "review:\n"
    "  required: true\n"
    "  status: PENDING\n"
    "  implementation_identity: NOT_AVAILABLE\n"
    "  reviewer_identity: NOT_ASSIGNED\n"
    "  evidence_refs: []\n"
    "  blocker_reason: null\n"
    "  exception_ref: null\n"
    "  reviewed_base_sha: null\n"
    "  reviewed_head_sha: null\n"
)

EXPECTED_VALUES = {
    "required": True,
    "status": "PENDING",
    "implementation_identity": "NOT_AVAILABLE",
    "reviewer_identity": "NOT_ASSIGNED",
    "evidence_refs": [],
    "blocker_reason": None,
    "exception_ref": None,
    "reviewed_base_sha": None,
    "reviewed_head_sha": None,
}


class RepairRefused(Exception):
    """Raised when the repair cannot be applied safely."""


def _read(path: Path) -> str:
    """Read without newline translation: the bytes on disk are the contract."""
    with open(path, "r", encoding="utf-8", newline="") as handle:
        return handle.read()


def _write(path: Path, text: str) -> None:
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def _inserted(original: str) -> str:
    """Return the manifest with exactly one appended review node."""
    text = original
    if not text.endswith("\n"):
        text += "\n"
    return text + "\n" + REVIEW_BLOCK


def _verify(path: str, text: str) -> None:
    """Refuse to accept a manifest the checker would not read as compliant."""
    codes, values = hygiene._review_node(text)
    if codes:
        raise RepairRefused(
            f"'{path}' still reports {sorted(codes)} after insertion"
        )
    if values != EXPECTED_VALUES:
        raise RepairRefused(
            f"'{path}' parses to an unexpected node: {values!r}"
        )


def main() -> int:
    prepared = []
    skipped = []

    for path in TARGETS:
        target = ROOT / path
        if not target.is_file():
            raise RepairRefused(f"'{path}' does not exist")
        original = _read(target)
        if "\r" in original:
            raise RepairRefused(f"'{path}' is not LF; refusing to rewrite it")

        codes, _values = hygiene._review_node(original)
        if not codes:
            skipped.append(path)
            continue
        if codes != frozenset({"REVIEW_NODE_MISSING"}):
            raise RepairRefused(
                f"'{path}' reports {sorted(codes)}, not REVIEW_NODE_MISSING; "
                "refusing to guess at a different violation"
            )

        updated = _inserted(original)
        _verify(path, updated)
        prepared.append((target, original, updated))

    for target, original, updated in prepared:
        _write(target, updated)

        # Read back from disk: a write that did not land is not a repair.
        landed = _read(target)
        if landed != updated:
            raise RepairRefused(f"'{target.name}' did not round-trip on disk")

    for path in skipped:
        print(f"SKIP_EXISTING {path}")
    for target, _original, _updated in prepared:
        print("INSERT " + target.relative_to(ROOT).as_posix())

    print(f"review_repair_inserted={len(prepared)}")
    print(f"review_repair_skipped={len(skipped)}")
    print(f"review_repair_targets={len(TARGETS)}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RepairRefused as exc:
        print(f"::error::review repair refused: {exc}", file=sys.stderr)
        raise SystemExit(1)
