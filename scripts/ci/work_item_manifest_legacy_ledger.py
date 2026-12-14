#!/usr/bin/env python3
"""Explicit legacy cohort and finding-disposition ledger validation."""
from __future__ import annotations

import argparse
import datetime
import json
import os
from pathlib import Path, PurePosixPath
import sys
from typing import Any

try:
    from scripts.ci.work_item_manifest_schema_core import (
        AC4,
        COHORT_KEYS,
        DEFAULT_COHORT,
        DEFAULT_LEDGER,
        FIX_ID_RE,
        Finding,
        GitCommandError,
        GitOutputDecodeError,
        LEDGER_DISPOSITIONS,
        LEDGER_ENTRY_KEYS,
        LEDGER_GENERATED_BY,
        LEDGER_PLACEHOLDERS,
        LegacyConfigurationError,
        OTHER_SCHEMA,
        ROOT,
        SchemaConfigurationError,
        WORK_ITEM_ID_RE,
        discover_manifest_paths,
        git_resolve_tree,
        git_tree_paths,
        is_ac4,
        validate_text_findings,
    )
    from scripts.ci.work_item_manifest_schema_validator import (
        finding_identity,
    )
except ImportError:
    import sys as _sys
    from pathlib import Path as _Path
    _ci_dir = str(_Path(__file__).resolve().parent)
    if _ci_dir not in _sys.path:
        _sys.path.insert(0, _ci_dir)
    from work_item_manifest_schema_core import (
        AC4,
        COHORT_KEYS,
        DEFAULT_COHORT,
        DEFAULT_LEDGER,
        FIX_ID_RE,
        Finding,
        GitCommandError,
        GitOutputDecodeError,
        LEDGER_DISPOSITIONS,
        LEDGER_ENTRY_KEYS,
        LEDGER_GENERATED_BY,
        LEDGER_PLACEHOLDERS,
        LegacyConfigurationError,
        OTHER_SCHEMA,
        ROOT,
        SchemaConfigurationError,
        WORK_ITEM_ID_RE,
        discover_manifest_paths,
        git_resolve_tree,
        git_tree_paths,
        is_ac4,
        validate_text_findings,
    )
    from work_item_manifest_schema_validator import finding_identity
try:
    from scripts.ci.work_item_manifest_schema_validator import (
        collect_findings,
        finding_id,
        load_manifest_schema,
    )
except ImportError:
    import sys as _sys
    from pathlib import Path as _Path
    _ci_dir = str(_Path(__file__).resolve().parent)
    if _ci_dir not in _sys.path:
        _sys.path.insert(0, _ci_dir)
    from work_item_manifest_schema_validator import (
        collect_findings,
        finding_id,
        load_manifest_schema,
    )

# ---------------------------------------------------------------------------
# Explicit legacy cohort and finding-disposition ledger.
# ---------------------------------------------------------------------------

def _read_json(path: Path, label: str) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise LegacyConfigurationError(f"cannot load {label} {path}: {exc}") from exc


def load_cohort(path: Path, root: Path) -> dict:
    cohort = _read_json(path, "legacy cohort")
    if not isinstance(cohort, dict):
        raise LegacyConfigurationError("legacy cohort root must be an object")
    if set(cohort) != COHORT_KEYS:
        raise LegacyConfigurationError(
            "legacy cohort keys must be exactly "
            f"{sorted(COHORT_KEYS)}; found {sorted(cohort)}"
        )
    if cohort["schema_version"] != 1:
        raise LegacyConfigurationError("unsupported legacy cohort schema_version")
    for key in ("baseline_commit", "baseline_tree", "cohort_tree"):
        value = cohort[key]
        if not isinstance(value, str) or not value:
            raise LegacyConfigurationError(f"cohort.{key} must be a non-empty string")
    paths = cohort["manifest_paths"]
    if (
        not isinstance(paths, list)
        or any(not isinstance(p, str) or not p for p in paths)
        or len(paths) != len(set(paths))
    ):
        raise LegacyConfigurationError(
            "cohort.manifest_paths must be a unique sequence of non-empty paths"
        )
    if paths != sorted(paths):
        raise LegacyConfigurationError("cohort.manifest_paths must be sorted")
    for rel in paths:
        p = PurePosixPath(rel)
        if (
            p.is_absolute() or ".." in p.parts or "\\" in rel
            or not rel.startswith("14-ai-development/work-items/")
            or not rel.endswith("/manifest.yaml")
        ):
            raise LegacyConfigurationError(f"invalid cohort manifest path: {rel}")

    resolved_baseline_tree = git_resolve_tree(root, cohort["baseline_commit"])
    if resolved_baseline_tree != cohort["baseline_tree"]:
        raise LegacyConfigurationError(
            "cohort baseline_tree does not match baseline_commit: "
            f"declared={cohort['baseline_tree']} resolved={resolved_baseline_tree}"
        )
    actual_cohort_paths = discover_manifest_paths(
        git_tree_paths(root, cohort["cohort_tree"])
    )
    if set(actual_cohort_paths) != set(paths):
        missing = sorted(set(actual_cohort_paths) - set(paths))
        extra = sorted(set(paths) - set(actual_cohort_paths))
        raise LegacyConfigurationError(
            "cohort manifest_paths do not match cohort_tree enumeration: "
            f"missing={missing} extra={extra}"
        )
    return cohort


def _ledger_entry(finding: dict[str, str]) -> dict[str, Any]:
    identity = finding_identity(finding)
    return {
        "finding_id": finding_id(identity),
        "manifest_path": identity[0],
        "rule_id": identity[1],
        "pointer": identity[2],
        "disposition": "OPEN",
        "rationale": LEDGER_PLACEHOLDERS["rationale"],
        "accountable_owner": LEDGER_PLACEHOLDERS["accountable_owner"],
        "migration_plan": LEDGER_PLACEHOLDERS["migration_plan"],
        "resolution_commit": None,
        "resolution_evidence": None,
    }


def generate_ledger(
    baseline_findings: dict[tuple[str, str, str], dict[str, str]],
    cohort: dict,
    cohort_path: Path,
) -> dict:
    return {
        "schema_version": 1,
        "baseline_commit": cohort["baseline_commit"],
        "cohort": cohort_path.as_posix(),
        "generated_by": LEDGER_GENERATED_BY,
        "entries": [
            _ledger_entry(baseline_findings[key])
            for key in sorted(baseline_findings)
        ],
    }


def _nonempty_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_ledger(
    ledger: Any,
    baseline_findings: dict[tuple[str, str, str], dict[str, str]],
    current_findings: dict[tuple[str, str, str], dict[str, str]],
    expected_baseline_commit: str,
    expected_cohort_path: str,
) -> tuple[list[dict[str, str]], dict[tuple[str, str, str], dict[str, Any]]]:
    errors: list[dict[str, str]] = []

    def error(code: str, message: str, finding_key: str = "") -> None:
        errors.append({
            "code": code,
            "finding_id": finding_key,
            "message": message,
        })

    if not isinstance(ledger, dict):
        error("INCOMPLETE_LEDGER_ENTRY", "ledger root must be a versioned object")
        return errors, {}
    expected_top = {
        "schema_version", "baseline_commit", "cohort", "generated_by", "entries",
    }
    if set(ledger) != expected_top:
        error(
            "INCOMPLETE_LEDGER_ENTRY",
            "ledger top-level keys must be exactly "
            f"{sorted(expected_top)}",
        )
    if ledger.get("schema_version") != 1:
        error("INCOMPLETE_LEDGER_ENTRY", "ledger schema_version must be 1")
    if ledger.get("baseline_commit") != expected_baseline_commit:
        error(
            "INCOMPLETE_LEDGER_ENTRY",
            "ledger baseline_commit does not match cohort baseline_commit",
        )
    if ledger.get("cohort") != expected_cohort_path:
        error("INCOMPLETE_LEDGER_ENTRY", "ledger cohort path does not match --legacy-cohort")
    if not _nonempty_text(ledger.get("generated_by")):
        error("INCOMPLETE_LEDGER_ENTRY", "ledger generated_by must be non-empty")
    entries = ledger.get("entries")
    if not isinstance(entries, list):
        error("INCOMPLETE_LEDGER_ENTRY", "ledger entries must be an array")
        return errors, {}

    baseline_ids = {finding_id(key): key for key in baseline_findings}
    seen: dict[tuple[str, str, str], dict[str, Any]] = {}
    seen_ids: set[str] = set()

    for index, entry in enumerate(entries):
        label = f"entries[{index}]"
        if not isinstance(entry, dict):
            error("INCOMPLETE_LEDGER_ENTRY", f"{label} must be an object")
            continue
        if set(entry) != LEDGER_ENTRY_KEYS:
            error(
                "INCOMPLETE_LEDGER_ENTRY",
                f"{label} keys must be exactly {sorted(LEDGER_ENTRY_KEYS)}",
                str(entry.get("finding_id", "")),
            )
        required_identity = ("manifest_path", "rule_id", "pointer")
        if any(not _nonempty_text(entry.get(k)) for k in required_identity):
            error("INCOMPLETE_LEDGER_ENTRY", f"{label} has incomplete identity")
            continue
        identity = (
            entry["manifest_path"], entry["rule_id"], entry["pointer"],
        )
        expected_id = finding_id(identity)
        supplied_id = entry.get("finding_id")
        if supplied_id != expected_id:
            error(
                "INCOMPLETE_LEDGER_ENTRY",
                f"{label} finding_id does not match its identity",
                str(supplied_id or ""),
            )
        if expected_id in seen_ids:
            error("DUPLICATE_LEDGER_ENTRY", f"duplicate ledger identity at {label}", expected_id)
            continue
        seen_ids.add(expected_id)
        if expected_id not in baseline_ids:
            error("ORPHAN_LEDGER_ENTRY", f"{label} is not present in baseline findings", expected_id)
        else:
            seen[identity] = entry

        disposition = entry.get("disposition")
        if disposition not in LEDGER_DISPOSITIONS:
            error(
                "INCOMPLETE_LEDGER_ENTRY",
                f"{label} disposition must be one of {sorted(LEDGER_DISPOSITIONS)}",
                expected_id,
            )
            continue

        for field in ("rationale", "accountable_owner", "migration_plan"):
            value = entry.get(field)
            if (
                not _nonempty_text(value)
                or value == LEDGER_PLACEHOLDERS[field]
            ):
                error(
                    "INCOMPLETE_LEDGER_ENTRY",
                    f"{label} {field} is missing or still contains its draft placeholder",
                    expected_id,
                )

        present_now = identity in current_findings
        if disposition == "MIGRATED":
            if present_now:
                error(
                    "INCOMPLETE_LEDGER_ENTRY",
                    f"{label} is MIGRATED but the same finding still exists",
                    expected_id,
                )
            if not _nonempty_text(entry.get("resolution_commit")):
                error(
                    "INCOMPLETE_LEDGER_ENTRY",
                    f"{label} MIGRATED entry requires resolution_commit",
                    expected_id,
                )
            if not _nonempty_text(entry.get("resolution_evidence")):
                error(
                    "INCOMPLETE_LEDGER_ENTRY",
                    f"{label} MIGRATED entry requires resolution_evidence",
                    expected_id,
                )
        else:
            if not present_now:
                error(
                    "INCOMPLETE_LEDGER_ENTRY",
                    f"{label} is {disposition} but the finding has disappeared; use MIGRATED",
                    expected_id,
                )
            if entry.get("resolution_commit") is not None:
                error(
                    "INCOMPLETE_LEDGER_ENTRY",
                    f"{label} non-MIGRATED entry must have null resolution_commit",
                    expected_id,
                )
            if entry.get("resolution_evidence") is not None:
                error(
                    "INCOMPLETE_LEDGER_ENTRY",
                    f"{label} non-MIGRATED entry must have null resolution_evidence",
                    expected_id,
                )

    for identity in sorted(baseline_findings):
        expected_id = finding_id(identity)
        if expected_id not in seen_ids:
            error(
                "MISSING_LEDGER_ENTRY",
                "baseline finding has no ledger entry",
                expected_id,
            )
    return errors, seen


def _write_json_atomic(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(
        json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def run_legacy_governance(args: argparse.Namespace) -> int:
    cohort_path = args.legacy_cohort or (args.root / DEFAULT_COHORT)
    cohort_path = cohort_path.resolve() if not cohort_path.is_absolute() else cohort_path
    ledger_path = args.legacy_ledger or (args.root / DEFAULT_LEDGER)
    ledger_path = ledger_path.resolve() if not ledger_path.is_absolute() else ledger_path

    try:
        cohort = load_cohort(cohort_path, args.root)
        current_tree_paths = git_tree_paths(args.root, args.tree)
        current_manifest_paths = discover_manifest_paths(current_tree_paths)
        baseline_tree = cohort["baseline_tree"]
        baseline_tree_paths = git_tree_paths(args.root, baseline_tree)

        cohort_paths = cohort["manifest_paths"]
        baseline_schema = load_manifest_schema(args.root, args.tree)
        # Deliberately use the current tree's schema for both sides.
        baseline_findings = collect_findings(
            args.root, baseline_tree, cohort_paths,
            baseline_schema, baseline_tree_paths,
        )
        current_cohort_findings = collect_findings(
            args.root, args.tree, cohort_paths,
            baseline_schema, current_tree_paths,
        )
        outside_paths = sorted(set(current_manifest_paths) - set(cohort_paths))
        outside_findings = collect_findings(
            args.root, args.tree, outside_paths,
            baseline_schema, current_tree_paths,
        )
    except (
        LegacyConfigurationError, SchemaConfigurationError, GitCommandError,
        GitOutputDecodeError, OSError, ValueError,
    ) as exc:
        print(f"ERROR: legacy cohort validation could not complete: {exc}", file=sys.stderr)
        return 2

    if args.generate_ledger:
        if args.legacy_ledger:
            print(
                "ERROR: --generate-ledger cannot be combined with --legacy-ledger",
                file=sys.stderr,
            )
            return 2
        payload = generate_ledger(baseline_findings, cohort, cohort_path)
        output_path = args.generate_ledger
        if not output_path.is_absolute():
            output_path = args.root / output_path
        try:
            _write_json_atomic(output_path, payload)
        except OSError as exc:
            print(f"ERROR: cannot write generated ledger: {exc}", file=sys.stderr)
            return 2
        print(
            f"generated legacy ledger draft: entries={len(payload['entries'])} "
            f"path={output_path}"
        )
        return 0

    if args.legacy_ledger:
        ledger_path = args.legacy_ledger
    ledger = _read_json(ledger_path, "legacy disposition ledger")
    ledger_errors, ledger_entries = validate_ledger(
        ledger,
        baseline_findings,
        current_cohort_findings,
        cohort["baseline_commit"],
        cohort_path.relative_to(args.root).as_posix()
        if cohort_path.is_relative_to(args.root)
        else cohort_path.as_posix(),
    )

    baseline_keys = set(baseline_findings)
    current_keys = set(current_cohort_findings)
    regressions = current_keys - baseline_keys
    outside_keys = set(outside_findings)
    new_keys = regressions | outside_keys

    ac4_new = sum(
        1 for key in new_keys
        if (
            (current_cohort_findings.get(key) or outside_findings.get(key))["category"]
            == "AC4"
        )
    )
    other_new = len(new_keys) - ac4_new
    migrated_or_accepted = sum(
        1 for key, entry in ledger_entries.items()
        if entry.get("disposition") in {"MIGRATED", "ACCEPTED_RISK"}
    )
    disposition_pct = (
        round(100.0 * migrated_or_accepted / len(baseline_keys), 2)
        if baseline_keys else 100.0
    )

    ledger_covered = sum(
        1 for key in baseline_keys
        if key in ledger_entries
    )
    ledger_coverage_pct = (
        round(100.0 * ledger_covered / len(baseline_keys), 2)
        if baseline_keys else 100.0
    )
    no_new = not new_keys

    report = {
        "tree": args.tree,
        "baseline_commit": cohort["baseline_commit"],
        "baseline_tree": baseline_tree,
        "cohort_tree": cohort["cohort_tree"],
        "new_manifests": len(outside_paths),
        "legacy_manifests": len(cohort_paths),
        "ac4_new": ac4_new,
        "other_new": other_new,
        "legacy_baseline_findings": len(baseline_findings),
        "legacy_current_findings": len(current_cohort_findings),
        "legacy_regressions": len(regressions),
        "legacy_ledger_entries": len(ledger_entries),
        "legacy_disposition": disposition_pct,
        "legacy_ledger_coverage": ledger_coverage_pct,
        "no_new_legacy_violations": no_new,
        "ledger_errors": ledger_errors,
    }

    if args.report_output:
        report_path = args.report_output
        if not report_path.is_absolute():
            report_path = args.root / report_path
        try:
            _write_json_atomic(report_path, report)
        except OSError as exc:
            print(f"ERROR: cannot write report: {exc}", file=sys.stderr)
            return 2

    print(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2))
    if ledger_errors:
        print(
            "ERROR: legacy disposition ledger validation failed: "
            f"errors={len(ledger_errors)}",
            file=sys.stderr,
        )
        return 1
    if not no_new:
        print(
            "ERROR: new Work Item manifest findings detected: "
            f"ac4_new={ac4_new} other_new={other_new}",
            file=sys.stderr,
        )
        return 1
    return 0
