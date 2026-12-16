#!/usr/bin/env python3
"""Safely repin exactly the manifest byte-count mismatches in the baseline.

Default mode is read-only. Use --apply to write the authorized manifest files.
The two AID-2026-261 PATH_MISSING sentinel rows are deliberately preserved.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import yaml

try:
    from ._repin_manifest_blob_pins_core import (
        BASELINE_DEFAULT,
        CHECKER_DEFAULT,
        EXPECTED_SENTINELS,
        EXPECTED_SENTINEL_ROWS,
        HEX40,
        HEX64,
        LEDGER_MISSING_INCOMPLETE_RE,
        MANIFEST_ROOT,
        MISMATCH_RE,
        MISSING_RE,
        SENTINEL_DECLARATIONS,
        SENTINEL_PATH,
        SESSION_BYTES_FIELD_RE,
        AuthorizedPin,
        CannotComplete,
        Git,
        Pin,
        Refused,
        algorithm_for_declaration,
        compute_actual,
        git_blob_sha1,
        iter_pairs,
        load_baseline,
        node_mapping_value,
        node_sequence_item,
        run_checker,
        scalar_text,
        validate_baseline_and_checker,
        validate_baseline_shape,
    )
except ImportError:
    _SCRIPT_DIR = str(Path(__file__).resolve().parent)
    if _SCRIPT_DIR not in sys.path:
        sys.path.insert(0, _SCRIPT_DIR)
    from _repin_manifest_blob_pins_core import (  # type: ignore[no-redef]
        BASELINE_DEFAULT,
        CHECKER_DEFAULT,
        EXPECTED_SENTINELS,
        EXPECTED_SENTINEL_ROWS,
        HEX40,
        HEX64,
        LEDGER_MISSING_INCOMPLETE_RE,
        MANIFEST_ROOT,
        MISMATCH_RE,
        MISSING_RE,
        SENTINEL_DECLARATIONS,
        SENTINEL_PATH,
        SESSION_BYTES_FIELD_RE,
        AuthorizedPin,
        CannotComplete,
        Git,
        Pin,
        Refused,
        algorithm_for_declaration,
        compute_actual,
        git_blob_sha1,
        iter_pairs,
        load_baseline,
        node_mapping_value,
        node_sequence_item,
        run_checker,
        scalar_text,
        validate_baseline_and_checker,
        validate_baseline_shape,
    )

__all__ = [
    "AuthorizedPin",
    "BASELINE_DEFAULT",
    "CHECKER_DEFAULT",
    "CannotComplete",
    "EXPECTED_SENTINELS",
    "EXPECTED_SENTINEL_ROWS",
    "Git",
    "HEX40",
    "HEX64",
    "LEDGER_MISSING_INCOMPLETE_RE",
    "MANIFEST_ROOT",
    "MISMATCH_RE",
    "MISSING_RE",
    "Pin",
    "Refused",
    "SENTINEL_DECLARATIONS",
    "SENTINEL_PATH",
    "SESSION_BYTES_FIELD_RE",
    "algorithm_for_declaration",
    "char_offset_to_byte",
    "compute_actual",
    "emit_ledger",
    "git_blob_sha1",
    "iter_pairs",
    "load_baseline",
    "locate_authorized_pins",
    "main",
    "node_mapping_value",
    "node_sequence_item",
    "parse_args",
    "pin_values_for_manifest",
    "prepare_modified_files",
    "quote_scalar",
    "run_checker",
    "scalar_text",
    "validate_baseline_and_checker",
    "validate_baseline_shape",
    "verify_modified_files",
]


def locate_authorized_pins(
    git: Git,
    commit: str,
    baseline_mismatches: list[dict[str, str]],
) -> list[AuthorizedPin]:
    manifest_paths = [
        path for path in git.tree_paths(commit)
        if (
            path.startswith(MANIFEST_ROOT + "/")
            and path.endswith("/manifest.yaml")
        )
    ]
    if not manifest_paths:
        raise CannotComplete(
            f"no manifests found in commit {commit}"
        )

    candidates: list[Pin] = []
    for manifest_path in manifest_paths:
        raw = git.blob(commit, manifest_path)
        try:
            text = raw.decode("utf-8")
            data = yaml.safe_load(text)
            root_node = yaml.compose(text)
        except (UnicodeError, yaml.YAMLError) as exc:
            raise Refused(
                f"manifest={manifest_path}: YAML cannot be parsed: {exc}"
            ) from exc

        if (
            not isinstance(data, dict)
            or not isinstance(root_node, yaml.MappingNode)
        ):
            continue

        candidates.extend(
            iter_pairs(manifest_path, data, root_node)
        )

    authorized: list[AuthorizedPin] = []
    for row in baseline_mismatches:
        field = row["field"]
        path = row["path"]
        declared = row["declared"]
        expected_actual = row["actual"]

        matches = [
            candidate for candidate in candidates
            if candidate.identity == (field, path, declared)
        ]
        if len(matches) != 1:
            reason = (
                "no matching manifest pin"
                if not matches
                else "ambiguous manifest pin"
            )
            print(
                f"REFUSED field={field} path={path} "
                f"declared={declared} reason={reason} "
                f"matches={len(matches)}",
                file=sys.stderr,
            )
            raise Refused(
                f"expected exactly one owner for "
                f"({field}, {path}, {declared}); found {len(matches)}"
            )

        pin = matches[0]
        algorithm = algorithm_for_declaration(declared)
        if algorithm != "bytes":
            raise Refused(
                f"unexpected pin algorithm for this migration: {algorithm}"
            )

        actual = compute_actual(
            git,
            commit,
            path,
            algorithm,
        )
        if actual != expected_actual:
            raise Refused(
                f"baseline actual value differs from committed source bytes "
                f"for {path}: baseline={expected_actual} computed={actual}"
            )

        authorized.append(
            AuthorizedPin(
                pin=Pin(
                    manifest=pin.manifest,
                    field=pin.field,
                    path=pin.path,
                    declared=pin.declared,
                    algorithm=algorithm,
                    node=pin.node,
                ),
                actual=actual,
            )
        )

    if len(authorized) != len(baseline_mismatches):
        raise Refused(
            "authorized pin count differs from the parsed baseline MISMATCH count"
        )

    identities = [
        (item.pin.manifest, item.pin.field, item.pin.path)
        for item in authorized
    ]
    if len(set(identities)) != len(identities):
        raise Refused(
            "authorized manifest pin identities are not unique"
        )

    return authorized


def quote_scalar(value: str, style: str | None) -> str:
    if style == "'":
        return "'" + value.replace("'", "''") + "'"
    if style == '"':
        return json.dumps(value, ensure_ascii=False)
    return value


def char_offset_to_byte(text: str, char_offset: int) -> int:
    return len(text[:char_offset].encode("utf-8"))


def pin_values_for_manifest(
    raw: bytes,
    manifest: str,
) -> Counter:
    try:
        text = raw.decode("utf-8")
        data = yaml.safe_load(text)
        node = yaml.compose(text)
    except (UnicodeError, yaml.YAMLError) as exc:
        raise Refused(
            f"manifest={manifest}: post-write YAML parse failed: {exc}"
        ) from exc

    if (
        not isinstance(data, dict)
        or not isinstance(node, yaml.MappingNode)
    ):
        raise Refused(
            f"manifest={manifest}: YAML root is not a mapping"
        )

    return Counter(
        (pin.field, pin.path, pin.declared)
        for pin in iter_pairs(manifest, data, node)
    )


def prepare_modified_files(
    git: Git,
    commit: str,
    authorized: list[AuthorizedPin],
) -> tuple[
    dict[str, bytes],
    dict[str, bytes],
    dict[str, Counter],
]:
    by_manifest: dict[str, list[AuthorizedPin]] = {}
    for item in authorized:
        by_manifest.setdefault(item.pin.manifest, []).append(item)

    originals: dict[str, bytes] = {}
    modified: dict[str, bytes] = {}
    before_pin_values: dict[str, Counter] = {}

    for manifest, pins in by_manifest.items():
        committed = git.blob(commit, manifest)
        worktree_path = git.root / manifest
        try:
            worktree = worktree_path.read_bytes()
        except OSError as exc:
            raise Refused(
                f"manifest={manifest}: cannot read worktree file: {exc}"
            ) from exc

        if worktree != committed:
            raise Refused(
                f"manifest={manifest}: worktree bytes differ from "
                "--commit tree; refusing to overwrite local changes"
            )

        try:
            text = committed.decode("utf-8")
            data = yaml.safe_load(text)
            root_node = yaml.compose(text)
        except (UnicodeError, yaml.YAMLError) as exc:
            raise Refused(
                f"manifest={manifest}: cannot parse committed YAML: {exc}"
            ) from exc

        if (
            not isinstance(data, dict)
            or not isinstance(root_node, yaml.MappingNode)
        ):
            raise Refused(
                f"manifest={manifest}: committed YAML root is not a mapping"
            )

        originals[manifest] = committed
        before_pin_values[manifest] = pin_values_for_manifest(
            committed,
            manifest,
        )

        edits: list[tuple[int, int, bytes]] = []
        for item in pins:
            node = item.pin.node
            if not isinstance(node, yaml.ScalarNode):
                raise Refused(
                    f"manifest={manifest} field={item.pin.field} "
                    f"path={item.pin.path}: target pin is not a scalar"
                )

            replacement = quote_scalar(
                item.actual,
                node.style,
            ).encode("utf-8")
            start = char_offset_to_byte(
                text,
                node.start_mark.index,
            )
            end = char_offset_to_byte(
                text,
                node.end_mark.index,
            )
            edits.append((start, end, replacement))

        edits.sort(key=lambda entry: entry[0], reverse=True)
        result = committed
        previous_start = len(committed) + 1

        for start, end, replacement in edits:
            if end > previous_start or start > end:
                raise Refused(
                    f"manifest={manifest}: overlapping or invalid scalar edits"
                )
            result = result[:start] + replacement + result[end:]
            previous_start = start

        modified[manifest] = result

    return originals, modified, before_pin_values


def verify_modified_files(
    modified: dict[str, bytes],
    before_pin_values: dict[str, Counter],
    authorized: list[AuthorizedPin],
) -> None:
    expected_changes: dict[str, Counter] = {}

    for item in authorized:
        manifest = item.pin.manifest
        delta = expected_changes.setdefault(manifest, Counter())
        delta[(item.pin.field, item.pin.path, item.pin.declared)] -= 1
        delta[(item.pin.field, item.pin.path, item.actual)] += 1

    for manifest, raw in modified.items():
        after = pin_values_for_manifest(raw, manifest)
        before = before_pin_values[manifest]

        actual_delta = after - before
        reverse_delta = before - after
        signed_actual = actual_delta.copy()
        for key, count in reverse_delta.items():
            signed_actual[key] -= count

        expected = expected_changes.get(manifest, Counter())
        if (
            +signed_actual != +expected
            or +expected != +signed_actual
        ):
            raise Refused(
                f"manifest={manifest}: post-write pin inventory differs "
                "from the exact baseline-authorized change set"
            )

    for item in authorized:
        after = pin_values_for_manifest(
            modified[item.pin.manifest],
            item.pin.manifest,
        )
        target = (
            item.pin.field,
            item.pin.path,
            item.actual,
        )
        if target not in after:
            raise Refused(
                f"manifest={item.pin.manifest} field={item.pin.field} "
                f"path={item.pin.path}: new value {item.actual} "
                "not found after rewrite"
            )


def emit_ledger(
    authorized: list[AuthorizedPin],
    repin_commit: str,
) -> None:
    for item in sorted(
        authorized,
        key=lambda entry: (
            entry.pin.manifest,
            entry.pin.field,
            entry.pin.path,
        ),
    ):
        print(
            f"|{item.pin.manifest}|{item.pin.field}|{item.pin.path}|"
            f"{item.pin.reference_mode}|{item.pin.declared}|"
            f"{item.actual}|{repin_commit}|"
        )


def parse_args(argv: list[str] | None = None):
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help="repository root (default: inferred from this script)",
    )
    parser.add_argument(
        "--baseline",
        default=BASELINE_DEFAULT,
        help=f"baseline path in the selected Git commit (default: {BASELINE_DEFAULT})",
    )
    parser.add_argument(
        "--commit",
        default="HEAD",
        help="commit whose tree supplies manifests and source bytes (default: HEAD)",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="write the baseline-authorized scalar replacements to the worktree",
    )
    parser.add_argument(
        "--emit-ledger",
        action="store_true",
        help="print the Markdown ledger rows; does not write files",
    )
    parser.add_argument(
        "--repin-commit",
        help="full 40-character SHA recorded in emitted ledger rows",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    root = args.root.resolve()

    if args.emit_ledger:
        if args.apply:
            print(
                "REFUSED: --emit-ledger and --apply cannot be combined",
                file=sys.stderr,
            )
            return 3
        if (
            not args.repin_commit
            or not HEX40.fullmatch(args.repin_commit)
        ):
            print(
                "REFUSED: --emit-ledger requires --repin-commit "
                "with a full 40-hex SHA",
                file=sys.stderr,
            )
            return 3
    elif args.repin_commit:
        print(
            "REFUSED: --repin-commit is only valid with --emit-ledger",
            file=sys.stderr,
        )
        return 3

    try:
        git = Git(root)
        commit = git.resolve_commit(args.commit)

        if args.emit_ledger:
            repin_commit = git.resolve_commit(args.repin_commit)
            if repin_commit != args.repin_commit:
                raise Refused(
                    "--repin-commit must be the exact full lowercase commit SHA"
                )
            repin_parent = git.first_parent(repin_commit)
            if repin_parent != commit:
                raise Refused(
                    "--repin-commit must be a direct child of --commit: "
                    f"parent={repin_parent} source={commit}"
                )

        baseline_mismatches, baseline_missing, baseline_other = load_baseline(
            git,
            commit,
            args.baseline,
        )

        checker_lines, checker_status = run_checker(root, commit)
        validate_baseline_and_checker(
            baseline_mismatches,
            baseline_missing,
            baseline_other,
            checker_lines,
            checker_status,
        )

        authorized = locate_authorized_pins(
            git,
            commit,
            baseline_mismatches,
        )

        manifest_counts = Counter(
            item.pin.manifest for item in authorized
        )
        if not manifest_counts:
            raise Refused("no manifest files are authorized for repinning")

        if args.emit_ledger:
            emit_ledger(authorized, args.repin_commit)
            return 0

        originals, modified, before_pin_values = prepare_modified_files(
            git,
            commit,
            authorized,
        )
        verify_modified_files(
            modified,
            before_pin_values,
            authorized,
        )

        if args.apply:
            written: list[str] = []
            try:
                for manifest in sorted(modified):
                    path = root / manifest
                    path.write_bytes(modified[manifest])
                    written.append(manifest)

                for manifest in sorted(modified):
                    on_disk = (root / manifest).read_bytes()
                    if on_disk != modified[manifest]:
                        raise Refused(
                            f"manifest={manifest}: on-disk bytes differ after write"
                        )

                verify_modified_files(
                    {
                        name: (root / name).read_bytes()
                        for name in modified
                    },
                    before_pin_values,
                    authorized,
                )
            except Exception as exc:
                if written:
                    print(
                        "WRITE_SELF_CHECK_FAILED; files written and requiring "
                        "manual rollback:",
                        file=sys.stderr,
                    )
                    for manifest in written:
                        print(f"written={manifest}", file=sys.stderr)

                if isinstance(exc, Refused):
                    raise
                raise Refused(
                    f"write or post-write self-check failed: {exc}"
                ) from exc

        print(f"baseline_commit={commit}")
        print(f"mode={'APPLY' if args.apply else 'DRY_RUN'}")
        print(f"authorized_pins={len(authorized)}")
        print(f"touched_manifests={len(manifest_counts)}")
        print(f"touched_pins={len(authorized)}")
        print("refused=0")
        print(f"sentinels_preserved={len(baseline_missing)}")

        for manifest in sorted(manifest_counts):
            print(
                f"manifest_pins={manifest_counts[manifest]}:{manifest}"
            )

        return 0

    except Refused as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 3
    except (
        CannotComplete,
        OSError,
        UnicodeError,
        subprocess.SubprocessError,
    ) as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
