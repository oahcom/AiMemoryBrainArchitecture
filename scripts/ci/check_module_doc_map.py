#!/usr/bin/env python3
"""Validate the one-to-one mapping between workspace crates and documentation roots.

Exit codes:
    0: All mapping checks passed.
    1: One or more mapping violations were detected.
    2: Required input is missing or cannot be parsed.
"""

import argparse
import sys
import tempfile
from pathlib import Path

try:
    from ._module_doc_map_core import (
        CELL_PATTERN,
        CHECK_BIJECTION,
        CHECK_CRATE_MANIFESTS,
        CHECK_DOC_ROOTS,
        CHECK_ROW_COUNT,
        MAPPING_RELATIVE_PATH,
        SEPARATOR_CELL_PATTERN,
        InputError,
        add_result,
        check_bijection,
        check_crate_manifests,
        check_documentation_roots,
        check_row_count,
        check_row_uniqueness,
        count_problems,
        discover_crates,
        emit_json,
        emit_text,
        find_header_columns,
        is_separator_row,
        parse_mapping_table,
        parse_markdown_cell,
        split_table_cells,
        validate_mapping,
    )
except ImportError:
    _SCRIPT_DIR = str(Path(__file__).resolve().parent)
    if _SCRIPT_DIR not in sys.path:
        sys.path.insert(0, _SCRIPT_DIR)
    from _module_doc_map_core import (  # type: ignore[no-redef]
        CELL_PATTERN,
        CHECK_BIJECTION,
        CHECK_CRATE_MANIFESTS,
        CHECK_DOC_ROOTS,
        CHECK_ROW_COUNT,
        MAPPING_RELATIVE_PATH,
        SEPARATOR_CELL_PATTERN,
        InputError,
        add_result,
        check_bijection,
        check_crate_manifests,
        check_documentation_roots,
        check_row_count,
        check_row_uniqueness,
        count_problems,
        discover_crates,
        emit_json,
        emit_text,
        find_header_columns,
        is_separator_row,
        parse_mapping_table,
        parse_markdown_cell,
        split_table_cells,
        validate_mapping,
    )

__all__ = [
    "CELL_PATTERN",
    "CHECK_BIJECTION",
    "CHECK_CRATE_MANIFESTS",
    "CHECK_DOC_ROOTS",
    "CHECK_ROW_COUNT",
    "MAPPING_RELATIVE_PATH",
    "SEPARATOR_CELL_PATTERN",
    "InputError",
    "add_result",
    "check_bijection",
    "check_crate_manifests",
    "check_documentation_roots",
    "check_row_count",
    "check_row_uniqueness",
    "count_problems",
    "discover_crates",
    "emit_json",
    "emit_text",
    "find_header_columns",
    "is_separator_row",
    "parse_mapping_table",
    "parse_markdown_cell",
    "split_table_cells",
    "validate_mapping",
    "create_self_test_fixture",
    "main",
    "parse_arguments",
    "repository_root",
    "run_self_tests",
    "self_test_passed",
]


def parse_arguments():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description=(
            "Validate the one-to-one mapping between workspace crates "
            "and documentation roots."
        )
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output machine-readable JSON results.",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run offline self-tests using temporary fixture repositories.",
    )
    return parser.parse_args()


def repository_root():
    """Locate the repository root relative to this script."""
    return Path(__file__).resolve().parents[2]


def create_self_test_fixture(root, crate_count=14):
    """Create a temporary repository with a complete mapping fixture."""
    root.mkdir(parents=True, exist_ok=True)
    (root / "Cargo.toml").write_text(
        '[workspace]\nmembers = ["crates/*"]\n',
        encoding="utf-8",
    )
    crates_directory = root / "crates"
    crates_directory.mkdir(parents=True, exist_ok=True)

    rows = []

    for index in range(1, crate_count + 1):
        crate_name = "fixture-crate-{:02d}".format(index)
        doc_root = "fixture-doc-{:02d}".format(index)

        crate_directory = crates_directory / crate_name
        crate_directory.mkdir(parents=True, exist_ok=True)
        (crate_directory / "Cargo.toml").write_text(
            '[package]\nname = "{}"\nversion = "0.1.0"\nedition = "2021"\n'.format(
                crate_name
            ),
            encoding="utf-8",
        )

        (root / doc_root).mkdir(parents=True, exist_ok=True)

        rows.append(
            "| {} | `{}` | `{}` | fixture | fixture | DECIDED |".format(
                index,
                doc_root,
                crate_name,
            )
        )

    markdown = "\n".join(
        [
            "# Fixture Module Documentation Map",
            "",
            "| # | 文档根路径 | 承载 crate | crate 职责 | 文档职责 | 状态 |",
            "|---:|---|---|---|---|---|",
            *rows,
            "",
        ]
    )

    mapping_file = root / MAPPING_RELATIVE_PATH
    mapping_file.parent.mkdir(parents=True, exist_ok=True)
    mapping_file.write_text(markdown, encoding="utf-8")

    return mapping_file, rows


def self_test_passed(root, mapping_file):
    """Return whether a fixture repository passes every mapping check."""
    try:
        result = validate_mapping(root, mapping_file)
    except InputError:
        return False

    return result[0] == 0


def run_self_tests():
    """Exercise the mapping checker against isolated temporary repositories."""
    cases = 0
    failures = []

    def record(case_name, passed):
        nonlocal cases
        cases += 1
        if not passed:
            failures.append(case_name)
            print("SELF-TEST FAIL: {}".format(case_name), file=sys.stderr)

    with tempfile.TemporaryDirectory(
        prefix="module-doc-map-self-test-"
    ) as temp:
        base = Path(temp)

        # Case 1: all fourteen rows form a valid one-to-one mapping.
        valid_root = base / "valid"
        valid_mapping, _ = create_self_test_fixture(valid_root)
        valid = self_test_passed(valid_root, valid_mapping)
        record("14-row bijection passes", valid)

        # Case 2: deleting one row must fail row-count and bijection checks.
        missing_row_root = base / "missing-row"
        missing_row_mapping, rows = create_self_test_fixture(
            missing_row_root
        )
        missing_row_mapping.write_text(
            missing_row_mapping.read_text(encoding="utf-8").replace(
                rows[0] + "\n",
                "",
                1,
            ),
            encoding="utf-8",
        )

        try:
            missing_result = validate_mapping(
                missing_row_root,
                missing_row_mapping,
            )
            missing_row_fails = (
                missing_result[0] == 1
                and any(
                    item["check_id"] == CHECK_ROW_COUNT
                    and item["status"] == "FAIL"
                    for item in missing_result[1]
                )
                and any(
                    item["check_id"] == CHECK_BIJECTION
                    and item["status"] == "FAIL"
                    for item in missing_result[1]
                )
            )
        except InputError:
            missing_row_fails = False

        record("deleting a mapping row fails", missing_row_fails)

        # Case 3: a mapped documentation root that does not exist must fail.
        missing_doc_root = base / "missing-doc-root"
        missing_doc_mapping, _ = create_self_test_fixture(
            missing_doc_root
        )
        missing_doc_rows = parse_mapping_table(
            missing_doc_mapping.read_text(encoding="utf-8")
        )
        missing_doc_path = (
            missing_doc_root / missing_doc_rows[0]["doc_root"]
        )

        import shutil

        shutil.rmtree(missing_doc_path)

        try:
            doc_result = validate_mapping(
                missing_doc_root,
                missing_doc_mapping,
            )
            missing_doc_fails = (
                doc_result[0] == 1
                and any(
                    item["check_id"] == CHECK_DOC_ROOTS
                    and item["status"] == "FAIL"
                    for item in doc_result[1]
                )
            )
        except InputError:
            missing_doc_fails = False

        record("missing documentation root fails", missing_doc_fails)

        # Case 4: repeating a crate must fail the bijection check.
        duplicate_root = base / "duplicate-crate"
        duplicate_mapping, duplicate_rows = create_self_test_fixture(
            duplicate_root
        )
        duplicate_markdown = duplicate_mapping.read_text(
            encoding="utf-8"
        ).replace(
            duplicate_rows[1],
            duplicate_rows[1].replace(
                "`fixture-crate-02`",
                "`fixture-crate-01`",
            ),
            1,
        )
        duplicate_mapping.write_text(
            duplicate_markdown,
            encoding="utf-8",
        )

        try:
            duplicate_result = validate_mapping(
                duplicate_root,
                duplicate_mapping,
            )
            duplicate_fails = (
                duplicate_result[0] == 1
                and any(
                    item["check_id"] == CHECK_BIJECTION
                    and item["status"] == "FAIL"
                    and "duplicate crate" in item["detail"]
                    for item in duplicate_result[1]
                )
            )
        except InputError:
            duplicate_fails = False

        record("duplicate crate fails", duplicate_fails)

        # Case 5: a mapped crate without Cargo.toml must fail.
        missing_manifest_root = base / "missing-manifest"
        missing_manifest_mapping, _ = create_self_test_fixture(
            missing_manifest_root
        )
        missing_manifest = (
            missing_manifest_root
            / "crates"
            / "fixture-crate-01"
            / "Cargo.toml"
        )
        missing_manifest.unlink()

        try:
            manifest_result = validate_mapping(
                missing_manifest_root,
                missing_manifest_mapping,
            )
            manifest_fails = (
                manifest_result[0] == 1
                and any(
                    item["check_id"] == CHECK_CRATE_MANIFESTS
                    and item["status"] == "FAIL"
                    and "fixture-crate-01" in item["detail"]
                    for item in manifest_result[1]
                )
            )
        except InputError:
            manifest_fails = False

        record("missing Cargo.toml fails", manifest_fails)

        # Case 6: pure-architecture state (both Cargo.toml and crates/ absent) passes.
        pure_arch_root = base / "pure-arch"
        pure_arch_mapping, _ = create_self_test_fixture(pure_arch_root)
        (pure_arch_root / "Cargo.toml").unlink()
        shutil.rmtree(pure_arch_root / "crates")
        try:
            pure_arch_result = validate_mapping(
                pure_arch_root,
                pure_arch_mapping,
            )
            pure_arch_passes = (
                pure_arch_result[0] == 0
                and pure_arch_result[3] == 0
            )
        except InputError:
            pure_arch_passes = False
        record("pure-architecture dual-absent state passes", pure_arch_passes)

        # Case 7: single-sided workspace absence must fail closed with InputError.
        only_cargo_root = base / "only-cargo"
        only_cargo_mapping, _ = create_self_test_fixture(only_cargo_root)
        shutil.rmtree(only_cargo_root / "crates")
        only_cargo_fails = False
        try:
            validate_mapping(only_cargo_root, only_cargo_mapping)
        except InputError:
            only_cargo_fails = True
        record("Cargo.toml without crates/ fails closed", only_cargo_fails)

        only_crates_root = base / "only-crates"
        only_crates_mapping, _ = create_self_test_fixture(only_crates_root)
        (only_crates_root / "Cargo.toml").unlink()
        only_crates_fails = False
        try:
            validate_mapping(only_crates_root, only_crates_mapping)
        except InputError:
            only_crates_fails = True
        record("crates/ without Cargo.toml fails closed", only_crates_fails)

        # Case 8: pure-architecture mode must still fail on duplicate crate rows.
        pure_dup_crate_root = base / "pure-dup-crate"
        pure_dup_crate_mapping, pure_dup_crate_rows = create_self_test_fixture(
            pure_dup_crate_root
        )
        (pure_dup_crate_root / "Cargo.toml").unlink()
        shutil.rmtree(pure_dup_crate_root / "crates")
        pure_dup_crate_mapping.write_text(
            pure_dup_crate_mapping.read_text(encoding="utf-8").replace(
                pure_dup_crate_rows[1],
                pure_dup_crate_rows[1].replace(
                    "`fixture-crate-02`",
                    "`fixture-crate-01`",
                ),
                1,
            ),
            encoding="utf-8",
        )
        try:
            pure_dup_crate_result = validate_mapping(
                pure_dup_crate_root,
                pure_dup_crate_mapping,
            )
            pure_dup_crate_fails = (
                pure_dup_crate_result[0] == 1
                and any(
                    item["check_id"] == CHECK_BIJECTION
                    and item["status"] == "FAIL"
                    and "duplicate crate" in item["detail"]
                    for item in pure_dup_crate_result[1]
                )
            )
        except InputError:
            pure_dup_crate_fails = False
        record(
            "pure-architecture duplicate crate fails",
            pure_dup_crate_fails,
        )

        # Case 9: pure-architecture mode must still fail on duplicate doc_root rows.
        pure_dup_doc_root = base / "pure-dup-doc"
        pure_dup_doc_mapping, pure_dup_doc_rows = create_self_test_fixture(
            pure_dup_doc_root
        )
        (pure_dup_doc_root / "Cargo.toml").unlink()
        shutil.rmtree(pure_dup_doc_root / "crates")
        pure_dup_doc_mapping.write_text(
            pure_dup_doc_mapping.read_text(encoding="utf-8").replace(
                pure_dup_doc_rows[1],
                pure_dup_doc_rows[1].replace(
                    "`fixture-doc-02`",
                    "`fixture-doc-01`",
                ),
                1,
            ),
            encoding="utf-8",
        )
        try:
            pure_dup_doc_result = validate_mapping(
                pure_dup_doc_root,
                pure_dup_doc_mapping,
            )
            pure_dup_doc_fails = (
                pure_dup_doc_result[0] == 1
                and any(
                    item["check_id"] == CHECK_BIJECTION
                    and item["status"] == "FAIL"
                    and "duplicate documentation root" in item["detail"]
                    for item in pure_dup_doc_result[1]
                )
            )
        except InputError:
            pure_dup_doc_fails = False
        record(
            "pure-architecture duplicate documentation root fails",
            pure_dup_doc_fails,
        )

        # Case 10: wrong file types for Cargo.toml or crates must fail closed with InputError.
        cargo_dir_root = base / "cargo-is-dir"
        cargo_dir_mapping, _ = create_self_test_fixture(cargo_dir_root)
        (cargo_dir_root / "Cargo.toml").unlink()
        shutil.rmtree(cargo_dir_root / "crates")
        (cargo_dir_root / "Cargo.toml").mkdir()
        cargo_dir_fails = False
        try:
            validate_mapping(cargo_dir_root, cargo_dir_mapping)
        except InputError:
            cargo_dir_fails = True
        record("Cargo.toml directory fails closed", cargo_dir_fails)

        crates_file_root = base / "crates-is-file"
        crates_file_mapping, _ = create_self_test_fixture(crates_file_root)
        (crates_file_root / "Cargo.toml").unlink()
        shutil.rmtree(crates_file_root / "crates")
        (crates_file_root / "crates").write_text("not a dir\n", encoding="utf-8")
        crates_file_fails = False
        try:
            validate_mapping(crates_file_root, crates_file_mapping)
        except InputError:
            crates_file_fails = True
        record("crates regular file fails closed", crates_file_fails)

    if failures:
        return 1

    print("SELF-TEST PASS: {} cases".format(cases))
    return 0


def main():
    """Run all mapping checks."""
    arguments = parse_arguments()

    if arguments.self_test:
        return run_self_tests()

    root = repository_root()
    mapping_file = root / MAPPING_RELATIVE_PATH

    try:
        (
            exit_code,
            results,
            rows,
            crates,
            doc_roots,
            problems,
        ) = validate_mapping(root, mapping_file)
    except InputError as error:
        print("FAIL input {}".format(error))
        print("RESULT: FAIL (1 problems)")
        return 2

    if arguments.json:
        emit_json(
            results,
            rows,
            crates,
            doc_roots,
            problems,
        )
    else:
        emit_text(
            results,
            rows,
            crates,
            doc_roots,
            problems,
        )

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
