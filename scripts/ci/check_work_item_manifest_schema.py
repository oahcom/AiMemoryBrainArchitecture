#!/usr/bin/env python3
"""Validate Work Item manifests and enforce an explicit legacy-finding ratchet."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
from typing import Any

try:
    from scripts.ci.work_item_manifest_schema_core import (
        AC4,
        COHORT_KEYS,
        DEFAULT_COHORT,
        DEFAULT_LEDGER,
        DOC_RELATIONSHIPS,
        FIX_ID_RE,
        Finding,
        GitCommandError,
        GitOutputDecodeError,
        IMPL_STATUSES,
        LEDGER_DISPOSITIONS,
        LEDGER_ENTRY_KEYS,
        LEDGER_GENERATED_BY,
        LEDGER_PLACEHOLDERS,
        LegacyConfigurationError,
        OTHER_SCHEMA,
        REQUIRED,
        ROOT,
        GLOB,
        SCHEMA_FIELD_KEYS,
        SCHEMA_PATH,
        SCHEMA_ROOT_KEYS,
        SchemaConfigurationError,
        STAGE0_RECORD_TYPE,
        APPROVED_STAGE0_IDENTIFIER_STATUS,
        UniqueKeyLoader,
        WORK_ITEM_ID_RE,
        _BASE_SAFE_LOADER,
        _DERUST_CUTOFF_COMMIT,
        _DERUST_CUTOFF_DATE,
        _HEX_SHA_RE,
        _HISTORICAL_BLOB_CACHE,
        _HISTORICAL_TREE_CACHE,
        _ISO_DATE_RE,
        _RETIRED_DERUST_PATHS,
        _RETIRED_DERUST_PREFIXES,
        _git_historical_tree_paths,
        _git_path_existed_at_commit,
        _is_retired_derust_doc_path,
        _mapping,
        _parse_yaml,
        _stage0_identity_state,
        _valid_identity_candidate,
        git_resolve_tree,
        git_show,
        git_tree_paths,
        discover_manifest_paths,
        is_ac4,
        validate,
        validate_findings,
        validate_text,
        validate_text_findings,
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
        DOC_RELATIONSHIPS,
        FIX_ID_RE,
        Finding,
        GitCommandError,
        GitOutputDecodeError,
        IMPL_STATUSES,
        LEDGER_DISPOSITIONS,
        LEDGER_ENTRY_KEYS,
        LEDGER_GENERATED_BY,
        LEDGER_PLACEHOLDERS,
        LegacyConfigurationError,
        OTHER_SCHEMA,
        REQUIRED,
        ROOT,
        GLOB,
        SCHEMA_FIELD_KEYS,
        SCHEMA_PATH,
        SCHEMA_ROOT_KEYS,
        SchemaConfigurationError,
        STAGE0_RECORD_TYPE,
        APPROVED_STAGE0_IDENTIFIER_STATUS,
        UniqueKeyLoader,
        WORK_ITEM_ID_RE,
        _BASE_SAFE_LOADER,
        _DERUST_CUTOFF_COMMIT,
        _DERUST_CUTOFF_DATE,
        _HEX_SHA_RE,
        _HISTORICAL_BLOB_CACHE,
        _HISTORICAL_TREE_CACHE,
        _ISO_DATE_RE,
        _RETIRED_DERUST_PATHS,
        _RETIRED_DERUST_PREFIXES,
        _git_historical_tree_paths,
        _git_path_existed_at_commit,
        _is_retired_derust_doc_path,
        _mapping,
        _parse_yaml,
        _stage0_identity_state,
        _valid_identity_candidate,
        git_resolve_tree,
        git_show,
        git_tree_paths,
        discover_manifest_paths,
        is_ac4,
        validate,
        validate_findings,
        validate_text,
        validate_text_findings,
    )
try:
    from scripts.ci.work_item_manifest_schema_validator import (
        _finding,
        _json_report,
        _pointer,
        _require_mapping,
        _require_string_list,
        _schema_error,
        collect_findings,
        finding_id,
        finding_identity,
        load_manifest_schema,
        run_all_manifests,
        validate_against_schema,
        validate_schema_definition,
    )
except ImportError:
    import sys as _sys
    from pathlib import Path as _Path
    _ci_dir = str(_Path(__file__).resolve().parent)
    if _ci_dir not in _sys.path:
        _sys.path.insert(0, _ci_dir)
    from work_item_manifest_schema_validator import (
        _finding,
        _json_report,
        _pointer,
        _require_mapping,
        _require_string_list,
        _schema_error,
        collect_findings,
        finding_id,
        finding_identity,
        load_manifest_schema,
        run_all_manifests,
        validate_against_schema,
        validate_schema_definition,
    )
try:
    from scripts.ci.work_item_manifest_legacy_ledger import (
        _ledger_entry,
        _nonempty_text,
        _read_json,
        _write_json_atomic,
        generate_ledger,
        load_cohort,
        run_legacy_governance,
        validate_ledger,
    )
except ImportError:
    import sys as _sys
    from pathlib import Path as _Path
    _ci_dir = str(_Path(__file__).resolve().parent)
    if _ci_dir not in _sys.path:
        _sys.path.insert(0, _ci_dir)
    from work_item_manifest_legacy_ledger import (
        _ledger_entry,
        _nonempty_text,
        _read_json,
        _write_json_atomic,
        generate_ledger,
        load_cohort,
        run_legacy_governance,
        validate_ledger,
    )

def run_git_utf8(args: list[str], root: Path) -> str:
    """Run Git using strict UTF-8 for repository data."""
    result = subprocess.run(
        args, cwd=root, capture_output=True, text=False, check=False,
    )
    try:
        stdout = result.stdout.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise GitOutputDecodeError(args, "stdout", exc) from exc
    stderr = result.stderr.decode("utf-8", errors="replace")
    if result.returncode != 0:
        raise GitCommandError(args, result.returncode, stderr)
    return stdout

# ---------------------------------------------------------------------------
# Legacy CLI path. Existing --tree/--baseline/--batch-report callers retain
# their original behavior unless an explicit new legacy option is selected.
# ---------------------------------------------------------------------------

def git_tree_contents(
    root: Path, tree: str, paths: list[str],
) -> dict[str, str]:
    """Read many blobs from one tree through a single `git cat-file --batch`."""
    request = "".join(f"{tree}:{path}\n" for path in paths).encode("utf-8")
    result = subprocess.run(
        ["git", "cat-file", "--batch"], cwd=root,
        input=request, capture_output=True, check=False,
    )
    if result.returncode != 0:
        raise GitCommandError(
            ["git", "cat-file", "--batch"], result.returncode,
            result.stderr.decode("utf-8", errors="replace"),
        )
    contents: dict[str, str] = {}
    offset = 0
    for path in paths:
        header_end = result.stdout.index(b"\n", offset)
        header = result.stdout[offset:header_end].decode("utf-8").split()
        if len(header) < 3 or header[1] != "blob":
            raise GitCommandError(
                ["git", "cat-file", "--batch"], 1, f"{tree}:{path} {header}",
            )
        body_start = header_end + 1
        body_end = body_start + int(header[2])
        try:
            contents[path] = result.stdout[body_start:body_end].decode("utf-8")
        except UnicodeDecodeError as exc:
            raise GitOutputDecodeError(
                ["git", "cat-file", "--batch"], "stdout", exc,
            ) from exc
        offset = body_end + 1
    return contents


def read_manifest_findings(
    root: Path,
    tree: str,
    rel: str,
    tree_paths: set[str],
    *,
    workspace: bool,
    contents: dict[str, str] | None = None,
) -> list[Finding]:
    """Validate one manifest from the selected source, never mixing sources."""
    if workspace:
        return validate_findings(root / rel, tree_paths, root=root)
    try:
        if contents is None:
            contents = git_tree_contents(root, tree, [rel])
        return validate_text_findings(contents[rel], rel, tree_paths, root=root)
    except GitOutputDecodeError as exc:
        return [Finding(
            "git output decode failed: "
            f"stream={exc.stream} encoding=utf-8 offset={exc.error.start}"
        )]
    except (OSError, GitCommandError) as exc:
        return [Finding(f"read error: {exc}")]


def run_legacy(args: argparse.Namespace) -> int:
    if args.workspace:
        tree_paths = [
            path.relative_to(args.root).as_posix()
            for path in sorted(args.root.rglob("*"))
            if path.is_file() and ".git" not in path.relative_to(args.root).parts
        ]
        selected_paths = [
            path.relative_to(args.root).as_posix()
            for path in sorted(args.root.glob(GLOB))
        ]
        scope = args.root / GLOB
    else:
        try:
            tree_paths = git_tree_paths(args.root, args.tree)
        except GitOutputDecodeError as exc:
            print(
                "ERROR: git output decode failed: "
                f"stream={exc.stream} encoding=utf-8 offset={exc.error.start}",
                file=sys.stderr,
            )
            return 2
        except (OSError, GitCommandError) as exc:
            print(f"ERROR: cannot enumerate git tree {args.tree}: {exc}", file=sys.stderr)
            return 2

        selected_paths = discover_manifest_paths(tree_paths)
        scope = args.tree
    if not selected_paths:
        print(f"ERROR: no manifests found: {scope}", file=sys.stderr)
        return 2

    baseline = None
    baseline_tree = None
    baseline_paths: set[str] = set()
    baseline_manifest_paths: set[str] = set()
    baseline_errors: dict[str, set[str]] = {}
    if args.baseline:
        try:
            baseline = json.loads(args.baseline.read_text(encoding="utf-8"))
            baseline_tree = baseline["baseline_tree"]
            baseline_paths = git_tree_paths(args.root, baseline_tree)
            baseline_manifest_paths = set(
                discover_manifest_paths(baseline_paths)
            )
            for rel in sorted(baseline_manifest_paths):
                try:
                    baseline_errors[rel] = set(
                        validate_text(
                            git_show(args.root, baseline_tree, rel), rel, baseline_paths,
                        )
                    )
                except (OSError, GitCommandError, GitOutputDecodeError):
                    baseline_errors[rel] = {"baseline manifest could not be read"}
        except (
            OSError, UnicodeError, ValueError, KeyError,
            GitCommandError, GitOutputDecodeError,
        ) as exc:
            print(f"ERROR: cannot load baseline: {exc}", file=sys.stderr)
            return 2

    if args.batch_report:
        if baseline is None:
            print("ERROR: --batch-report requires --baseline", file=sys.stderr)
            return 2
        try:
            cohort_tree = baseline["cohort_tree"]
            cohort_paths = discover_manifest_paths(git_tree_paths(args.root, cohort_tree))
            if len(cohort_paths) != 83:
                raise ValueError(
                    f"expected 83 cohort manifests, found {len(cohort_paths)}"
                )
            print("AC4 migration batch comparison (baseline tree -> current tree):")
            before_contents = git_tree_contents(
                args.root, baseline_tree, cohort_paths,
            )
            after_contents = (
                {} if args.workspace
                else git_tree_contents(args.root, args.tree, cohort_paths)
            )
            for batch_no, start in enumerate((0, 21, 42, 63), start=1):
                batch_size = 21 if batch_no < 4 else 20
                batch = cohort_paths[start:start + batch_size]
                before_bad, after_bad = [], []
                for rel in batch:
                    before_findings = validate_text_findings(
                        before_contents[rel], rel, baseline_paths,
                    )
                    after_findings = read_manifest_findings(
                        args.root, args.tree, rel, tree_paths,
                        workspace=args.workspace, contents=after_contents,
                    )
                    if any(is_ac4(finding) for finding in before_findings):
                        before_bad.append(rel)
                    if any(is_ac4(finding) for finding in after_findings):
                        after_bad.append(rel)
                print(
                    f"  batch {batch_no}/4: total={len(batch)} "
                    f"before_AC4_violations={len(before_bad)} "
                    f"after_AC4_violations={len(after_bad)} "
                    f"resolved={len(before_bad) - len(after_bad)}"
                )
                for rel in before_bad:
                    print(f"    BEFORE {rel}: missing/invalid documentation reference")
                for rel in after_bad:
                    print(f"    AFTER  {rel}: AC4 documentation violation remains")
        except (
            KeyError, ValueError, OSError, GitCommandError, GitOutputDecodeError,
        ) as exc:
            print(f"ERROR: cannot produce batch report: {exc}", file=sys.stderr)
            return 2

    compliant, ac4, other, regressions = [], [], [], []
    new_manifest_noncompliance: list[tuple[str, list[str]]] = []
    try:
        contents = (
            {} if args.workspace
            else git_tree_contents(args.root, args.tree, selected_paths)
        )
    except GitOutputDecodeError as exc:
        print(
            "ERROR: git output decode failed: "
            f"stream={exc.stream} encoding=utf-8 offset={exc.error.start}",
            file=sys.stderr,
        )
        return 2
    except (OSError, GitCommandError) as exc:
        print(f"ERROR: cannot read git tree {args.tree}: {exc}", file=sys.stderr)
        return 2
    for rel in selected_paths:
        findings = read_manifest_findings(
            args.root, args.tree, rel, tree_paths,
            workspace=args.workspace, contents=contents,
        )
        errors = [finding.message for finding in findings]
        if not errors:
            compliant.append(rel)
        ac4_errors = [f.message for f in findings if is_ac4(f)]
        other_errors = [f.message for f in findings if not is_ac4(f)]
        if ac4_errors:
            ac4.append((rel, ac4_errors))
        if other_errors:
            other.append((rel, other_errors))
        if baseline_tree and rel not in baseline_manifest_paths:
            # A manifest absent from the baseline tree has no baseline findings
            # to differ from; its violations are entry noncompliance, not a
            # legacy regression. Membership is decided by tree path presence,
            # never by comparing error text.
            if errors:
                new_manifest_noncompliance.append((rel, errors))
            continue
        old = baseline_errors.get(rel, set()) if baseline_tree else set()
        for error in errors:
            if error not in old:
                regressions.append((rel, error))

    print(f"Manifest schema v2: total={len(selected_paths)} compliant={len(compliant)}")
    print(f"AC4 violations: {len(ac4)} manifest(s)")
    for rel, errors in ac4:
        print(f"  {rel}")
        for error in errors:
            print(f"    - {error}")
    print(f"Other schema violations: {len(other)} manifest(s)")
    for rel, errors in other:
        print(f"  {rel}")
        for error in errors:
            print(f"    - {error}")
    new_findings = sum(len(errors) for _, errors in new_manifest_noncompliance)
    new_manifests = len(new_manifest_noncompliance)
    print(
        f"new_manifest_noncompliance: {new_findings} across {new_manifests} manifests "
        f"({new_manifests} not present in baseline tree)"
    )
    for rel, errors in new_manifest_noncompliance:
        print(f"  {rel}")
        for error in errors:
            print(f"    - {error}")
    print(f"regressions: {len(regressions)}")
    for rel, error in regressions:
        print(f"  {rel}: {error}")
    if baseline_tree:
        print(f"Legacy ratchet baseline tree: {baseline_tree}")
        print("Legacy ratchet is not repository-wide conformance.")
    print("Read-only: no manifest or repository file is modified.")
    if new_manifest_noncompliance:
        print(
            "ERROR: new Work Item manifests must be schema-compliant on entry: "
            f"new_manifest_noncompliance={new_findings} "
            f"manifests={new_manifests}",
            file=sys.stderr,
        )
    return 1 if (regressions or new_manifest_noncompliance) else 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument(
        "--tree", default="HEAD",
        help="Git tree-ish used for manifest content and path checks",
    )
    parser.add_argument(
        "--workspace", action="store_true",
        help=(
            "Legacy manifest gate only: discover manifests and read content "
            "from the working tree instead of the selected Git tree"
        ),
    )
    parser.add_argument("--baseline", type=Path, help="legacy compatibility baseline JSON")
    parser.add_argument("--batch-report", action="store_true")
    parser.add_argument("--all-manifests", action="store_true")
    parser.add_argument("--schema-driven", action="store_true")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--report", action="store_true")

    parser.add_argument("--legacy-baseline", type=Path)
    parser.add_argument("--legacy-cohort", type=Path)
    parser.add_argument("--legacy-ledger", type=Path)
    parser.add_argument("--generate-ledger", type=Path, nargs="?", const=Path(DEFAULT_LEDGER))
    parser.add_argument("--report-output", type=Path)

    args = parser.parse_args()
    new_mode = any((
        args.legacy_baseline, args.legacy_cohort, args.legacy_ledger,
        args.generate_ledger, args.report_output,
    ))
    if args.workspace and (new_mode or args.all_manifests):
        parser.error("--workspace is only accepted by the legacy manifest gate")
    if new_mode:
        if args.all_manifests or args.schema_driven or args.strict or args.report:
            parser.error("legacy cohort options cannot be combined with --all-manifests mode")
        if args.baseline or args.batch_report:
            parser.error("legacy cohort options cannot be combined with --baseline/--batch-report")
        if args.legacy_baseline:
            # --legacy-baseline is accepted as an explicit baseline commit/tree
            # selector; the cohort remains authoritative and must agree with it.
            cohort_path = args.legacy_cohort or (args.root / DEFAULT_COHORT)
            try:
                cohort_obj = _read_json(cohort_path, "legacy cohort")
                declared = cohort_obj.get("baseline_commit") or cohort_obj.get("baseline_tree")
                if args.legacy_baseline.as_posix() not in {
                    str(declared), str(cohort_obj.get("baseline_tree")),
                }:
                    parser.error("--legacy-baseline does not match cohort baseline")
            except LegacyConfigurationError as exc:
                parser.error(str(exc))
        return run_legacy_governance(args)

    if args.all_manifests:
        if args.baseline:
            parser.error(
                "--baseline is not accepted with --all-manifests; "
                "the full-tree result must not be suppressed by a ratchet"
            )
        if args.batch_report:
            parser.error("--batch-report is a legacy-mode option")
        return run_all_manifests(args)
    if args.schema_driven or args.strict or args.report:
        parser.error("--schema-driven, --strict, and --report require --all-manifests")
    return run_legacy(args)


if __name__ == "__main__":
    raise SystemExit(main())
