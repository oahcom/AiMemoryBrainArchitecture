#!/usr/bin/env python3
"""Render the work-item INDEX table from the AID directories.

The table's membership and its first column are a function of the tree:
one row per `14-ai-development/work-items/AID-*/manifest.yaml`, order and
editorial prose untouched. This tool is the only thing that needs to add a
row, so a pull request runs one command instead of hand-composing nine
cells in a file every other pull request also edits.

Ownership split, which is why the render is byte-identical today:

- Rows that already exist are copied verbatim. Nine of the cells carry
  editorial prose (status, evidence, notes, review, acceptance) that has
  no authoritative manifest field; a renderer that "rebuilt" them would be
  inventing governance text, and `--check` would no longer be a reference
  point for the migration.
- Only rows that are *missing* are derived, and only from manifest values
  that exist. A field the manifest does not carry renders as
  `NOT_RECORDED`; nothing is inferred.

Usage:
    python scripts/render_work_item_index.py            # dry run, print diff
    python scripts/render_work_item_index.py --write     # rewrite INDEX.md
    python scripts/render_work_item_index.py --check      # exit 1 if stale
    python scripts/render_work_item_index.py --prune      # dry run, also show
                                                          # rows that would go
    python scripts/render_work_item_index.py --write --prune

`--prune` is the one deletion this tool performs, and it is narrow on purpose:
a row is removed only when its AID has no `14-ai-development/work-items/AID-*`
directory at all. A row whose directory exists is never touched, no matter what
its cells say -- renaming, reordering or reformatting stays editorial. If more
than `MAX_PRUNE_ROWS` rows would go at once the render aborts instead of
deleting: a mass deletion is far more likely to be a wrong working tree than a
dozen deleted work items.

`--prune` without `--write` is a dry run; it only prints the diff. `--check`
never prunes, so its meaning (report missing rows) is unchanged.

Exit codes: 0 in sync, 1 stale (dry run and --check), 2 usage error,
3 the prune safety valve refused, 4 `--check` found unresolved conflict
markers in INDEX.md (reported with line numbers).
"""

from __future__ import annotations

import argparse
import difflib
import re
import sys
from pathlib import Path

WORK_ITEMS_DIR = Path("14-ai-development/work-items")
INDEX_PATH = WORK_ITEMS_DIR / "INDEX.md"

ROW_ID_RE = re.compile(
    r"^\|\s*\[\s*(AID-[0-9]{4}-[0-9]{3,4})\s*\]"
)

# Match standalone Git conflict marker lines, not marker-like text in cells.
CONFLICT_MARKER_RE = re.compile(
    r"^[ \t]*(?:<{7}(?:[ \t].*)?|={7}[ \t]*|>{7}(?:[ \t].*)?)$"
)

NOT_RECORDED = "NOT_RECORDED"
NOT_ASSIGNED = "NOT_ASSIGNED"

# Ceiling for one prune pass. Deleting more rows than this in one run is far
# more likely to be a wrong working tree (a checkout missing the directories)
# than a batch of removed work items, so the render refuses and changes nothing.
MAX_PRUNE_ROWS = 5


class PruneRefused(Exception):
    """The prune pass would delete more rows than the safety valve allows."""


def _cell(value: object) -> str:
    """One Markdown table cell: one line, pipes escaped, no padding."""
    if value is None:
        return NOT_RECORDED
    text = " ".join(str(value).split())
    if not text:
        return NOT_RECORDED
    return text.replace("|", "\\|")


def _nested(mapping: object, *keys: str) -> object:
    for key in keys:
        if not isinstance(mapping, dict):
            return None
        mapping = mapping.get(key)
    return mapping


def _prompt_cell(manifest: dict) -> str:
    name = Path(str(manifest.get("prompt_file") or "prompt-v1.md")).name
    parts = [name]
    digest = manifest.get("prompt_sha256")
    if digest:
        parts.append("SHA-256 `%s`" % digest)
    size = _nested(manifest, "session_evidence")
    if isinstance(size, list) and size and isinstance(size[0], dict):
        size = size[0].get("executed_prompt_bytes")
        if isinstance(size, int):
            parts.append("%d bytes" % size)
    blob = manifest.get("prompt_file_blob_sha")
    if blob:
        parts.append("blob pin `%s`" % blob)
    provenance = None
    evidence = _nested(manifest, "session_evidence")
    if isinstance(evidence, list) and evidence and isinstance(evidence[0], dict):
        provenance = evidence[0].get("executed_prompt_provenance")
    parts.append("provenance %s" % (provenance or NOT_RECORDED))
    return " \u2014 ".join(parts)


def render_row(aid: str, manifest: dict) -> str:
    """One nine-cell row, derived only from values the manifest carries."""
    review_status = _nested(manifest, "review", "status") or NOT_RECORDED
    reviewer = (_nested(manifest, "review", "reviewer_identity")
                or NOT_ASSIGNED)
    acceptance = manifest.get("acceptance_authority") or NOT_ASSIGNED
    cells = [
        "[%s](%s/manifest.yaml)" % (aid, aid),
        _cell(manifest.get("title")),
        _cell(manifest.get("sponsor") or NOT_ASSIGNED),
        _cell("%s / %s" % (manifest.get("class") or NOT_RECORDED,
                           manifest.get("risk") or NOT_RECORDED)),
        _cell(manifest.get("status")),
        _prompt_cell(manifest),
        _cell(NOT_RECORDED),
        _cell("%s \u2014 %s" % (review_status, reviewer)),
        _cell(acceptance),
    ]
    return "| " + " | ".join(cells) + " |"


def _read(path: Path) -> str:
    with path.open(encoding="utf-8", newline="") as handle:
        return handle.read()


def _load_manifest(path: Path) -> dict:
    try:
        import yaml
    except ImportError as exc:  # pragma: no cover - environment failure
        raise SystemExit(
            "PyYAML is required to derive a new row: %s" % exc
        )
    data = yaml.safe_load(_read(path))
    return data if isinstance(data, dict) else {}


def _row_id(line: str) -> str | None:
    """The AID this line registers, or None when it is not a table row."""
    match = ROW_ID_RE.match(line)
    return match.group(1) if match else None


def _aid_sort_key(aid: str) -> tuple:
    """Sort AID identifiers by numeric year and sequence."""
    match = re.fullmatch(r"AID-([0-9]{4})-([0-9]{3,4})", aid)
    if match is None:
        return (1, aid)
    return (0, int(match.group(1)), int(match.group(2)))

def _scan(lines: list[str]) -> tuple[dict[str, int], int]:
    """Map each AID seen in the table to its first line, and the last row line."""
    seen: dict[str, int] = {}
    last_row = -1
    for position, line in enumerate(lines):
        aid = _row_id(line)
        if aid is None:
            continue
        seen.setdefault(aid, position)
        last_row = position
    return seen, last_row


def _aid_sort_key(aid: str) -> tuple:
    """Sort AID identifiers by numeric year and sequence."""
    match = re.fullmatch(r"AID-([0-9]{4})-([0-9]{3,4})", aid)
    if match is None:
        return (1, aid)
    return (0, int(match.group(1)), int(match.group(2)))


def conflict_markers(text: str) -> list[tuple[int, str]]:
    """Find unresolved merge markers that rendering would otherwise preserve.

    Non-table lines are editorial content and must remain untouched by the
    renderer, so --check needs an independent integrity check for these lines.
    """
    return [
        (number, line.strip())
        for number, line in enumerate(text.splitlines(), 1)
        if CONFLICT_MARKER_RE.match(line)
    ]


def render(root: Path, prune: bool = False) -> str:
    """Return INDEX.md content with one row per AID directory.

    `prune` additionally drops rows whose AID has no work-item directory. It
    never touches a row whose directory exists, and it never rewrites a cell.
    """
    index_path = root / INDEX_PATH
    text = _read(index_path)
    lines = text.splitlines(keepends=True)
    eol = "\r\n" if text.endswith("\r\n") else "\n"

    seen, last_row = _scan(lines)

    work_items = root / WORK_ITEMS_DIR
    if prune:
        registered_dirs = {path.name for path in work_items.glob("AID-*")
                           if path.is_dir()}
        phantom = {aid for aid in seen if aid not in registered_dirs}
        if len(phantom) > MAX_PRUNE_ROWS:
            raise PruneRefused(
                "%d INDEX.md rows have no work-item directory (limit %d): %s. "
                "Refusing to prune; check the working tree first."
                % (len(phantom), MAX_PRUNE_ROWS, ", ".join(sorted(phantom)))
            )
        if phantom:
            lines = [line for line in lines if _row_id(line) not in phantom]
            seen, last_row = _scan(lines)

    missing = sorted(
        (
            path.parent.name
            for path in work_items.glob("AID-*/manifest.yaml")
            if path.parent.name not in seen
        ),
        key=_aid_sort_key,
    )
    if not missing:
        return "".join(lines) if prune else text

    if last_row < 0:
        raise SystemExit("%s has no AID rows to anchor the table on" % INDEX_PATH)

    addition = []
    for aid in missing:
        manifest = _load_manifest(work_items / aid / "manifest.yaml")
        addition.append(render_row(aid, manifest) + eol)

    head = lines[: last_row + 1]
    tail = lines[last_row + 1:]
    if not head[-1].endswith(("\n", "\r")):
        head[-1] += eol
    return "".join(head + addition + tail)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--write", action="store_true",
                        help="rewrite INDEX.md instead of printing a diff")
    parser.add_argument("--check", action="store_true",
                        help="exit 1 when INDEX.md is not what render() yields")
    parser.add_argument("--prune", action="store_true",
                        help="also drop rows whose AID has no work-item "
                             "directory (dry run unless --write is given)")
    options = parser.parse_args(argv)
    if options.write and options.check:
        parser.error("--write and --check are mutually exclusive")
    if options.prune and options.check:
        parser.error("--check reports missing rows and never prunes; "
                     "run --prune on its own to see what it would delete")

    root = Path.cwd()
    index_path = root / INDEX_PATH
    if not index_path.is_file():
        print("missing %s" % INDEX_PATH)
        return 2

    current = _read(index_path)

    if options.check:
        markers = conflict_markers(current)
        if markers:
            for number, content in markers:
                print(
                    "%s:%d: unresolved conflict marker: %s"
                    % (INDEX_PATH, number, content[:160])
                )
            print(
                "INDEX.md has %d unresolved conflict marker line(s); "
                "resolve them before --check can pass."
                % len(markers)
            )
            return 4

    try:
        rendered = render(root, prune=options.prune)
    except PruneRefused as exc:
        print("refusing to prune: %s" % exc, file=sys.stderr)
        return 3

    if current == rendered:
        print("INDEX.md is up to date with %d work-item directories"
              % len(list((root / WORK_ITEMS_DIR).glob("AID-*/manifest.yaml"))))
        return 0

    if options.write:
        with index_path.open("w", encoding="utf-8", newline="") as handle:
            handle.write(rendered)
        print("rewrote %s" % INDEX_PATH)
        return 0

    for line in difflib.unified_diff(
        current.splitlines(keepends=True),
        rendered.splitlines(keepends=True),
        fromfile=str(INDEX_PATH),
        tofile=str(INDEX_PATH) + " (rendered)",
    ):
        sys.stdout.write(line)
    print("\nRun: python scripts/render_work_item_index.py --write%s"
          % (" --prune" if options.prune else ""))
    return 1


if __name__ == "__main__":
    sys.exit(main())
