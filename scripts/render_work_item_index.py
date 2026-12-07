#!/usr/bin/env python3
"""Render the work-item INDEX table from the AID directories.

Valid `manifest.yaml` files under `14-ai-development/work-items/AID-*` are
the authoritative registrations. INDEX rows are an optional historical and
editorial snapshot; this tool can append manifest-backed rows on demand while
preserving existing hand-maintained cells.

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
never prunes and validates physical rows, links, duplicate identities, and
manifest-backed directory identities without requiring snapshot parity.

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

from traceability_helpers import (
    manifest_identity_error, reject_symlink_path,
    safe_work_item_manifest_path, stage0_nested_scalars,
)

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


def _load_manifest(path: Path, expected_aid: str | None = None) -> dict:
    """Load and validate one manifest before it can influence a render."""
    try:
        import yaml
        from yaml.nodes import MappingNode, ScalarNode
    except ImportError as exc:  # pragma: no cover - environment failure
        raise RuntimeError("PyYAML is required to validate manifests: %s" % exc)
    try:
        manifest_text = _read(path)
        data = yaml.safe_load(manifest_text)
        root_node = yaml.compose(manifest_text, Loader=yaml.SafeLoader)
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        raise ValueError("invalid manifest YAML: %s" % exc) from exc
    if not isinstance(data, dict):
        raise ValueError("manifest root must be a YAML mapping")
    if not isinstance(root_node, MappingNode):
        raise ValueError("manifest root must be a YAML mapping")

    identity_keys = {
        "work_item_id", "aid", "record_type",
        "registration_status", "date", "title",
    }
    seen_identity_keys = set()
    for key_node, _ in root_node.value:
        if not isinstance(key_node, ScalarNode) or key_node.value not in identity_keys:
            continue
        key = key_node.value
        if key in seen_identity_keys:
            raise ValueError("duplicate manifest identity key %s" % key)
        seen_identity_keys.add(key)

    aid = expected_aid or path.parent.name
    identity_fields = dict(data)
    identity_fields.update(stage0_nested_scalars(manifest_text.splitlines()))
    error = manifest_identity_error(aid, identity_fields)
    if error:
        raise ValueError("manifest %s" % error)
    return data


def _load_all_manifests(root: Path) -> dict[str, dict]:
    """Validate every manifest before render/write; no partial output is allowed."""
    manifests = {}
    work_items_root = root / WORK_ITEMS_DIR
    reject_symlink_path(work_items_root, "work-items directory", root)
    reject_symlink_path(root / INDEX_PATH, "INDEX.md", root)
    resolved_root = work_items_root.resolve()
    for directory in sorted(work_items_root.glob("AID-*")):
        if directory.is_symlink():
            raise ValueError("refusing symlink AID directory: %s" % directory)
        if not directory.is_dir():
            continue
        manifest = directory / "manifest.yaml"
        if not manifest.exists() and not manifest.is_symlink():
            continue
        if manifest.is_symlink():
            raise ValueError("refusing symlink manifest: %s" % manifest)
        try:
            manifest.resolve().relative_to(resolved_root)
        except ValueError as exc:
            raise ValueError("manifest escapes work-items directory: %s" % manifest) from exc
        manifests[directory.name] = _load_manifest(manifest, directory.name)
    return manifests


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
    """Return a deterministic snapshot with rows for manifest-backed AIDs.

    `prune` additionally drops rows whose AID has no work-item directory. It
    never touches a row whose directory exists, and it never rewrites a cell.
    """
    reject_symlink_path(root / WORK_ITEMS_DIR, "work-items directory", root)
    reject_symlink_path(root / INDEX_PATH, "INDEX.md", root)
    # Validate the complete manifest set before computing any output. This
    # prevents --write from persisting a partial/empty row on malformed input.
    manifests = _load_all_manifests(root)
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
        (aid for aid in manifests if aid not in seen),
        key=_aid_sort_key,
    )
    if not missing:
        return "".join(lines) if prune else text

    if last_row < 0:
        raise SystemExit("%s has no AID rows to anchor the table on" % INDEX_PATH)

    addition = []
    for aid in missing:
        addition.append(render_row(aid, manifests[aid]) + eol)

    head = lines[: last_row + 1]
    tail = lines[last_row + 1:]
    if not head[-1].endswith(("\n", "\r")):
        head[-1] += eol
    return "".join(head + addition + tail)


def validate_snapshot(root: Path, text: str) -> list[str]:
    """Fail closed on duplicate, dangling, or identity-mismatched AID rows.

    Manifest-backed AID directories are authoritative registrations and need
    not appear in this historical snapshot. Existing physical rows remain
    valid only while their target directory exists and their link identity is
    consistent. Legacy AID directories without manifests still need a row.
    """
    errors: list[str] = []
    entries: dict[str, str] = {}
    for line_number, line in enumerate(text.splitlines(), 1):
        aid = _row_id(line)
        if aid is None:
            continue
        match = re.search(r"\[\s*(AID-[0-9]{4}-[0-9]{3,4})\s*\]\(([^)]+)\)", line)
        if not match:
            errors.append("line %d: malformed AID row" % line_number)
            continue
        linked_id, target = match.groups()
        if linked_id in entries:
            errors.append("line %d: duplicate AID row %s" % (line_number, linked_id))
        entries[linked_id] = target
        parts = Path(target).parts
        if not parts or parts[0] != linked_id or Path(target).is_absolute() or ".." in parts:
            errors.append("line %d: AID/link identity mismatch %s -> %s" % (line_number, linked_id, target))
            continue
        directory = root / WORK_ITEMS_DIR / linked_id
        if not directory.is_dir():
            errors.append("line %d: AID row %s has no directory" % (line_number, linked_id))
            continue
        try:
            reject_symlink_path(
                root / WORK_ITEMS_DIR / target, "INDEX target", root
            )
            target_path = safe_work_item_manifest_path(root, target)
        except ValueError as exc:
            errors.append(
                "line %d: unsafe AID target %s: %s"
                % (line_number, target, exc)
            )
            continue
        if target_path is None:
            errors.append(
                "line %d: AID target escapes work-items: %s"
                % (line_number, target)
            )
            continue
        if not target_path.exists():
            errors.append("line %d: dangling AID target %s" % (line_number, target))

    for directory in sorted(path for path in (root / WORK_ITEMS_DIR).glob("AID-*") if path.is_dir()):
        manifest = directory / "manifest.yaml"
        if manifest.is_file():
            try:
                data = _load_manifest(manifest, directory.name)
            except Exception as exc:
                errors.append("%s: invalid manifest: %s" % (manifest, exc))
                continue
        elif directory.name not in entries:
            errors.append("%s: directory has neither manifest.yaml nor INDEX row" % directory)
    return errors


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
    try:
        reject_symlink_path(root / WORK_ITEMS_DIR, "work-items directory", root)
        reject_symlink_path(index_path, "INDEX.md", root)
    except ValueError as exc:
        print("refusing to access work-item paths: %s" % exc, file=sys.stderr)
        return 1
    if not index_path.is_file():
        print("missing %s" % INDEX_PATH)
        return 2

    current = _read(index_path)

    if options.check:
        markers = conflict_markers(current)
        try:
            # Keep --check on the same complete manifest/symlink boundary as
            # render and --write; snapshot-only validation is not sufficient.
            _load_all_manifests(root)
            errors = validate_snapshot(root, current)
        except (ValueError, RuntimeError) as exc:
            errors = ["refusing to check: %s" % exc]
        for number, content in markers:
            errors.append("%s:%d: unresolved conflict marker: %s" % (INDEX_PATH, number, content[:160]))
        if errors:
            for error in errors:
                print("%s" % error, file=sys.stderr)
            return 4 if markers else 1
        print("INDEX.md snapshot is structurally valid; manifest-backed AID directories are authoritative")
        return 0

    try:
        rendered = render(root, prune=options.prune)
    except PruneRefused as exc:
        print("refusing to prune: %s" % exc, file=sys.stderr)
        return 3
    except (ValueError, RuntimeError) as exc:
        print("refusing to render: %s" % exc, file=sys.stderr)
        return 1

    if options.write:
        errors = validate_snapshot(root, rendered)
        if errors:
            for error in errors:
                print("%s" % error, file=sys.stderr)
            return 1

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
