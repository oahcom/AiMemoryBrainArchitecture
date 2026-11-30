#!/usr/bin/env python3
"""Migrate explicitly allowlisted, mechanically resolvable legacy findings.

The command defaults to dry-run. Applying changes requires --apply, an explicit
--aid allowlist, a 40-character resolution commit, and resolution evidence.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml


REPOSITORY = "oahcom/AiMemoryBrainArchitecture"
AID_PATTERN = re.compile(r"^AID-\d{4}-\d{3,}$")
COMMIT_PATTERN = re.compile(r"^[0-9a-fA-F]{40}$")
SAFE_YAML_SCALAR = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]*$")
ALLOWED_RULES = {
    "top_level.repository.required",
    "top_level.work_item_id.required",
}


class MigrationError(Exception):
    """Raised when a migration cannot be safely planned or applied."""


def finding_id(manifest_path: str, rule_id: str, pointer: str) -> str:
    material = f"{manifest_path}\n{rule_id}\n{pointer}".encode("utf-8")
    return hashlib.sha256(material).hexdigest()


def _load_yaml(content: bytes, relative: str) -> dict[str, Any]:
    try:
        value = yaml.safe_load(content)
    except yaml.YAMLError as exc:
        raise MigrationError(f"{relative}: invalid YAML: {exc}") from exc
    if value is None:
        value = {}
    if not isinstance(value, dict):
        raise MigrationError(f"{relative}: manifest root must be a mapping")
    return value


def _insert_root_key(content: bytes, key: str, value: str) -> bytes:
    """Insert one root key without changing existing line endings or bytes."""
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise MigrationError(f"manifest is not UTF-8: {exc}") from exc

    newline = "\r\n" if b"\r\n" in content else "\n"
    # Keep the repository identifier quoted for deterministic compatibility;
    # AID work-item identifiers use safe plain scalars.
    scalar = (
        json.dumps(value, ensure_ascii=False)
        if key == "repository" or not SAFE_YAML_SCALAR.fullmatch(value)
        else value
    )
    line = f"{key}: {scalar}{newline}"

    if not text:
        return line.encode("utf-8")

    if text.startswith("---\r\n"):
        offset = len("---\r\n")
    elif text.startswith("---\n"):
        offset = len("---\n")
    else:
        offset = 0
    return (text[:offset] + line + text[offset:]).encode("utf-8")


def _ledger_entries(ledger: Any) -> list[dict[str, Any]]:
    if isinstance(ledger, list):
        entries = ledger
    elif isinstance(ledger, dict):
        entries = ledger.get("findings")
        if entries is None:
            entries = ledger.get("entries")
    else:
        entries = None

    if not isinstance(entries, list):
        raise MigrationError(
            "ledger must be a JSON list or contain a 'findings'/'entries' list"
        )
    if any(not isinstance(entry, dict) for entry in entries):
        raise MigrationError("every ledger finding must be a JSON object")
    return entries


def _entry_aid(entry: dict[str, Any], relative: str) -> str:
    explicit = entry.get("aid") or entry.get("work_item_id")
    if explicit:
        return str(explicit)
    for part in Path(relative).parts:
        if AID_PATTERN.fullmatch(part):
            return part
    return ""


def _parse_allowlist(values: list[str]) -> set[str]:
    result: set[str] = set()
    for value in values:
        result.update(item.strip() for item in value.split(",") if item.strip())
    return result


def _candidate_for_entry(
    root: Path, entry: dict[str, Any]
) -> tuple[Path, bytes, bytes]:
    relative = entry.get("manifest_path")
    rule = entry.get("rule_id")
    if not isinstance(relative, str) or not relative:
        raise MigrationError(f"{entry.get('finding_id')}: missing manifest_path")
    if rule not in ALLOWED_RULES:
        raise MigrationError(
            f"{entry.get('finding_id')}: rule is not allowlisted: {rule}"
        )

    relative_path = Path(relative)
    if relative_path.is_absolute() or ".." in relative_path.parts:
        raise MigrationError(f"unsafe manifest path: {relative}")

    path = (root / relative_path).resolve()
    try:
        path.relative_to(root)
    except ValueError as exc:
        raise MigrationError(f"manifest path escapes repository root: {relative}") from exc

    if not path.is_file():
        raise MigrationError(
            f"{entry.get('finding_id')}: manifest does not exist: {relative}"
        )

    directory_id = path.parent.name
    if (
        rule == "top_level.work_item_id.required"
        and directory_id == "AID-2026-025"
    ):
        raise MigrationError(
            f"{entry.get('finding_id')}: AID-2026-025 is excluded "
            "(CLAIM_TREE_MISMATCH)"
        )

    original = path.read_bytes()
    document = _load_yaml(original, relative)

    if rule == "top_level.repository.required":
        if "repository" in document:
            if document["repository"] != REPOSITORY:
                raise MigrationError(
                    f"{entry.get('finding_id')}: repository finding no longer "
                    "exists and current value does not match the migration value"
                )
            # The equivalent manifest edit is already present; only the ledger
            # disposition remains pending.
            updated = original
        else:
            updated = _insert_root_key(original, "repository", REPOSITORY)
    else:
        if "work_item_id" in document:
            if document["work_item_id"] != directory_id:
                raise MigrationError(
                    f"{entry.get('finding_id')}: work_item_id finding no longer "
                    "exists and current value does not match the directory AID"
                )
            updated = original
        else:
            if "aid" in document:
                raise MigrationError(
                    f"{entry.get('finding_id')}: work_item_id finding no longer "
                    "exists (aid is present but work_item_id is absent)"
                )
            if not AID_PATTERN.fullmatch(directory_id):
                raise MigrationError(
                    f"{entry.get('finding_id')}: directory name is not a valid AID: "
                    f"{directory_id}"
                )
            updated = _insert_root_key(original, "work_item_id", directory_id)

    return path, original, updated


def migrate(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    if not root.is_dir():
        raise MigrationError(f"repository root does not exist: {root}")

    ledger_argument = Path(args.ledger)
    ledger_path = (
        ledger_argument.resolve()
        if ledger_argument.is_absolute()
        else (root / ledger_argument).resolve()
    )
    if not ledger_path.is_file():
        raise MigrationError(f"ledger does not exist: {ledger_path}")

    try:
        ledger_bytes = ledger_path.read_bytes()
        ledger = json.loads(ledger_bytes.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise MigrationError(f"cannot read ledger {ledger_path}: {exc}") from exc

    entries = _ledger_entries(ledger)
    allowlist = _parse_allowlist(args.aid)

    if args.apply:
        if not allowlist:
            raise MigrationError("--apply requires an explicit --aid allowlist")
        if not args.resolution_commit or not COMMIT_PATTERN.fullmatch(
            args.resolution_commit
        ):
            raise MigrationError(
                "--apply requires --resolution-commit with exactly 40 hex characters"
            )
        if not args.resolution_evidence or not args.resolution_evidence.strip():
            raise MigrationError("--apply requires non-empty --resolution-evidence")

    # Reject the excluded work item only when it is selected.
    for entry in entries:
        if entry.get("disposition") == "MIGRATED":
            continue
        if entry.get("rule_id") != "top_level.work_item_id.required":
            continue
        manifest_path = entry.get("manifest_path")
        if not isinstance(manifest_path, str):
            continue
        if Path(manifest_path).parent.name != "AID-2026-025":
            continue
        if allowlist and "AID-2026-025" not in allowlist:
            continue
        raise MigrationError(
            f"{entry.get('finding_id')}: AID-2026-025 is excluded "
            "(CLAIM_TREE_MISMATCH)"
        )

    if not allowlist:
        print("No eligible findings selected.")
        return 0

    changes: list[tuple[Path, bytes, bytes]] = []
    selected_entries: list[dict[str, Any]] = []

    for entry in entries:
        if entry.get("disposition") == "MIGRATED":
            continue

        relative = entry.get("manifest_path")
        rule = entry.get("rule_id")

        if rule not in ALLOWED_RULES:
            if args.only == rule:
                raise MigrationError(
                    f"{entry.get('finding_id')}: rule is not allowlisted: {rule}"
                )
            continue

        if not isinstance(relative, str):
            continue

        aid = _entry_aid(entry, relative)
        if aid not in allowlist:
            continue
        if args.only and args.only not in relative and args.only not in str(rule):
            continue

        path, before, after = _candidate_for_entry(root, entry)
        if before != after:
            changes.append((path, before, after))
        else:
            print(
                f"ALREADY APPLIED, LEDGER PENDING "
                f"{entry['manifest_path']} ({entry['rule_id']})"
            )
        selected_entries.append(entry)

    if not selected_entries:
        print("No eligible findings selected.")
        return 0

    for entry in selected_entries:
        # Already-applied entries were reported above and need no manifest write.
        if not any(
            path == (root / entry["manifest_path"]).resolve()
            for path, _before, _after in changes
        ):
            continue
        print(f"WOULD UPDATE {entry['manifest_path']} ({entry['rule_id']})")

    print(
        f"planned={len(changes)} "
        f"migrated={len(selected_entries) if args.apply else 0} "
        f"pending_ledger={len(selected_entries) if not args.apply else 0}"
    )
    if not args.apply:
        return 0

    for entry in selected_entries:
        entry["disposition"] = "MIGRATED"
        entry["resolution_commit"] = args.resolution_commit.lower()
        entry["resolution_evidence"] = args.resolution_evidence.strip()

    try:
        serialized_ledger = (
            json.dumps(ledger, ensure_ascii=False, indent=2) + "\n"
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise MigrationError(f"cannot serialize updated ledger: {exc}") from exc

    write_targets = list(changes)
    # Even when every manifest edit was already present, the ledger still
    # needs its disposition and resolution metadata updated.
    write_targets.append((ledger_path, ledger_bytes, serialized_ledger))

    # Register each attempted write before writing it. If write_bytes partially
    # writes and then raises, rollback still restores the original bytes.
    written: list[tuple[Path, bytes]] = []
    try:
        for path, before, after in write_targets:
            written.append((path, before))
            path.write_bytes(after)
    except OSError as exc:
        rollback_errors: list[str] = []
        for path, before in reversed(written):
            try:
                path.write_bytes(before)
            except OSError as rollback_exc:  # pragma: no cover
                rollback_errors.append(f"{path}: {rollback_exc}")
        suffix = (
            "; rollback failures: " + "; ".join(rollback_errors)
            if rollback_errors else ""
        )
        raise MigrationError(
            f"write failed; rollback attempted: {exc}{suffix}"
        ) from exc

    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        default=".",
    )
    parser.add_argument(
        "--ledger",
        default="14-ai-development/legacy-findings-ledger.json",
    )
    parser.add_argument("--aid", action="append", default=[])
    parser.add_argument("--only")
    parser.add_argument("--resolution-commit")
    parser.add_argument("--resolution-evidence")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--dry-run", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return migrate(args)
    except MigrationError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
