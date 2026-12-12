#!/usr/bin/env python3
"""Validate the one-to-one mapping between workspace crates and documentation roots.

Exit codes:
    0: All mapping checks passed.
    1: One or more mapping violations were detected.
    2: Required input is missing or cannot be parsed.
"""

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path


CHECK_CRATE_MANIFESTS = "crate-manifests"
CHECK_DOC_ROOTS = "documentation-roots"
CHECK_BIJECTION = "bijection"
CHECK_ROW_COUNT = "row-count"

SEPARATOR_CELL_PATTERN = re.compile(r"^:?-+:?$")
CELL_PATTERN = re.compile(r"^\s*`([^`]+)`\s*$")

MAPPING_RELATIVE_PATH = Path(
    "01-system-architecture"
) / "governance" / "MODULE_DOC_MAP.md"


class InputError(Exception):
    """Raised when the mapping input cannot be read or parsed."""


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


def split_table_cells(line):
    """Split a Markdown table row into cells."""
    stripped = line.strip()

    if not stripped.startswith("|") or not stripped.endswith("|"):
        return None

    return [
        cell.strip()
        for cell in stripped[1:-1].split("|")
    ]


def is_separator_row(cells):
    """Return whether all cells form a Markdown separator row."""
    return bool(cells) and all(
        SEPARATOR_CELL_PATTERN.fullmatch(cell) is not None
        for cell in cells
    )


def parse_markdown_cell(cell):
    """Return the value inside a Markdown code span, or None."""
    match = CELL_PATTERN.fullmatch(cell)
    if match is None:
        return None
    return match.group(1)


def find_header_columns(cells):
    """Find documentation-root and crate columns from header cell contents."""
    doc_root_column = None
    crate_candidates = []
    preferred_crate_column = None

    for index, cell in enumerate(cells):
        if "文档根路径" in cell and doc_root_column is None:
            doc_root_column = index

        if "crate" in cell and "承载" in cell:
            crate_candidates.append(index)

            if "承载 crate" in cell and preferred_crate_column is None:
                preferred_crate_column = index

    if doc_root_column is None or not crate_candidates:
        return None

    if preferred_crate_column is not None:
        crate_column = preferred_crate_column
    else:
        fallback_candidates = [
            index
            for index, cell in enumerate(cells)
            if "crate" in cell and "职责" not in cell
        ]

        if not fallback_candidates:
            return None

        crate_column = fallback_candidates[0]

    if doc_root_column == crate_column:
        return None

    return doc_root_column, crate_column


def parse_mapping_table(markdown):
    """Extract documentation-root and crate pairs from the mapping table."""
    lines = markdown.splitlines()
    header_index = None
    root_column = None
    crate_column = None

    for index, line in enumerate(lines):
        cells = split_table_cells(line)

        if cells is None or is_separator_row(cells):
            continue

        columns = find_header_columns(cells)

        if columns is not None:
            header_index = index
            root_column, crate_column = columns
            break

    if header_index is None:
        raise InputError(
            "No Markdown table header containing a documentation-root "
            "column and a carrier crate column was found."
        )

    rows = []

    for line_number, line in enumerate(
        lines[header_index + 1:],
        start=header_index + 2,
    ):
        cells = split_table_cells(line)

        if cells is None:
            if rows:
                break
            continue

        if is_separator_row(cells):
            continue

        required_column = max(root_column, crate_column)

        if len(cells) <= required_column:
            raise InputError(
                "Table row {} does not contain required columns.".format(
                    line_number
                )
            )

        doc_root = parse_markdown_cell(cells[root_column])
        crate_name = parse_markdown_cell(cells[crate_column])

        if doc_root is None or crate_name is None:
            raise InputError(
                "Table row {} must use backtick-delimited values "
                "for documentation root and crate.".format(line_number)
            )

        if not doc_root or not crate_name:
            raise InputError(
                "Table row {} contains an empty mapping value.".format(
                    line_number
                )
            )

        rows.append(
            {
                "line": line_number,
                "doc_root": doc_root,
                "crate": crate_name,
            }
        )

    if not rows:
        raise InputError("The mapping table contains no data rows.")

    return rows


def discover_crates(root):
    """Discover all direct child crate directories containing Cargo.toml."""
    crates_directory = root / "crates"

    if not crates_directory.exists():
        raise InputError("Required crates directory does not exist.")

    if not crates_directory.is_dir():
        raise InputError("Required crates path is not a directory.")

    try:
        directories = sorted(
            path
            for path in crates_directory.iterdir()
            if path.is_dir()
        )
    except OSError as error:
        raise InputError(
            "Cannot read crates directory: {}".format(error)
        ) from error

    crates = []

    for directory in directories:
        manifest = directory / "Cargo.toml"

        try:
            if manifest.is_file():
                crates.append(directory.name)
        except OSError as error:
            raise InputError(
                "Cannot inspect crate manifest {}: {}".format(
                    manifest.as_posix(),
                    error,
                )
            ) from error

    return crates


def add_result(results, check_id, passed, detail):
    """Append one check result."""
    results.append(
        {
            "check_id": check_id,
            "status": "PASS" if passed else "FAIL",
            "detail": detail,
        }
    )


def check_crate_manifests(root, rows, discovered_crates, results):
    """Check that every mapped crate has a Cargo.toml manifest."""
    mapped_crates = []
    failed = False

    for row in rows:
        crate_name = row["crate"]
        manifest = root / "crates" / crate_name / "Cargo.toml"

        try:
            exists = manifest.is_file()
        except OSError:
            exists = False

        if not exists:
            failed = True
            add_result(
                results,
                CHECK_CRATE_MANIFESTS,
                False,
                "line {}: missing crates/{}/Cargo.toml".format(
                    row["line"],
                    crate_name,
                ),
            )
        else:
            mapped_crates.append(crate_name)

    mapped_set = set(mapped_crates)
    discovered_set = set(discovered_crates)

    for crate_name in sorted(discovered_set - mapped_set):
        failed = True
        add_result(
            results,
            CHECK_CRATE_MANIFESTS,
            False,
            "crate is not mapped: {}".format(crate_name),
        )

    if not failed:
        add_result(
            results,
            CHECK_CRATE_MANIFESTS,
            True,
            "{} mapped crate manifests exist; {} workspace crates discovered".format(
                len(mapped_crates),
                len(discovered_crates),
            ),
        )


def check_documentation_roots(root, rows, results):
    """Check that every mapped documentation root exists as a directory."""
    failed = False

    for row in rows:
        doc_root = row["doc_root"]
        path = root / doc_root

        try:
            exists = path.exists() and path.is_dir()
        except OSError:
            exists = False

        if not exists:
            failed = True
            add_result(
                results,
                CHECK_DOC_ROOTS,
                False,
                "line {}: documentation root is missing or not a directory: {}".format(
                    row["line"],
                    doc_root,
                ),
            )

    if not failed:
        add_result(
            results,
            CHECK_DOC_ROOTS,
            True,
            "{} documentation roots exist and are directories".format(
                len(rows)
            ),
        )


def check_row_uniqueness(rows, results):
    """Validate that crate names and documentation roots are unique across rows."""
    problems = 0

    crate_rows = {}
    doc_root_rows = {}

    for row in rows:
        crate_rows.setdefault(row["crate"], []).append(row["line"])
        doc_root_rows.setdefault(row["doc_root"], []).append(row["line"])

    for crate_name, line_numbers in sorted(crate_rows.items()):
        if len(line_numbers) > 1:
            problems += 1
            add_result(
                results,
                CHECK_BIJECTION,
                False,
                "duplicate crate {} on lines {}".format(
                    crate_name,
                    ", ".join(str(number) for number in line_numbers),
                ),
            )

    for doc_root, line_numbers in sorted(doc_root_rows.items()):
        if len(line_numbers) > 1:
            problems += 1
            add_result(
                results,
                CHECK_BIJECTION,
                False,
                "duplicate documentation root {} on lines {}".format(
                    doc_root,
                    ", ".join(str(number) for number in line_numbers),
                ),
            )

    return problems, crate_rows, doc_root_rows


def check_bijection(rows, discovered_crates, results):
    """Validate uniqueness and row-by-row crate/document pairing."""
    problems, crate_rows, _ = check_row_uniqueness(rows, results)

    discovered_set = set(discovered_crates)
    mapped_set = set(crate_rows)

    for crate_name in sorted(discovered_set - mapped_set):
        problems += 1
        add_result(
            results,
            CHECK_BIJECTION,
            False,
            "unmapped workspace crate: {}".format(crate_name),
        )

    for crate_name in sorted(mapped_set - discovered_set):
        problems += 1
        add_result(
            results,
            CHECK_BIJECTION,
            False,
            "mapping references a non-existent workspace crate: {}".format(
                crate_name
            ),
        )

    if len(rows) != len(discovered_crates):
        problems += 1
        add_result(
            results,
            CHECK_BIJECTION,
            False,
            "row count {} differs from workspace crate count {}".format(
                len(rows),
                len(discovered_crates),
            ),
        )

    if not problems:
        paired_crates = set()
        paired_doc_roots = set()
        valid_pairs = 0

        for row in rows:
            crate_name = row["crate"]
            doc_root = row["doc_root"]

            if crate_name in paired_crates:
                problems += 1
                add_result(
                    results,
                    CHECK_BIJECTION,
                    False,
                    "crate paired more than once at line {}".format(
                        row["line"]
                    ),
                )
                continue

            if doc_root in paired_doc_roots:
                problems += 1
                add_result(
                    results,
                    CHECK_BIJECTION,
                    False,
                    "documentation root paired more than once at line {}".format(
                        row["line"]
                    ),
                )
                continue

            paired_crates.add(crate_name)
            paired_doc_roots.add(doc_root)
            valid_pairs += 1

        if not problems:
            add_result(
                results,
                CHECK_BIJECTION,
                True,
                "{} unique row-by-row crate/document pairs validated".format(
                    valid_pairs
                ),
            )


def check_row_count(rows, discovered_crates, results):
    """Check that mapping row count equals discovered workspace crate count."""
    row_count = len(rows)
    crate_count = len(discovered_crates)

    if row_count != crate_count:
        add_result(
            results,
            CHECK_ROW_COUNT,
            False,
            "mapping has {} rows; crates/* contains {} directories with Cargo.toml".format(
                row_count,
                crate_count,
            ),
        )
    else:
        add_result(
            results,
            CHECK_ROW_COUNT,
            True,
            "{} mapping rows match {} workspace crates".format(
                row_count,
                crate_count,
            ),
        )


def count_problems(results):
    """Count individual failed checks."""
    return sum(
        1
        for result in results
        if result["status"] == "FAIL"
    )


def validate_mapping(root, mapping_file):
    """Read and validate a mapping file against a repository tree."""
    if not mapping_file.is_file():
        raise InputError(
            "MODULE_DOC_MAP.md does not exist: {}".format(
                mapping_file.as_posix()
            )
        )

    try:
        markdown = mapping_file.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        raise InputError(
            "cannot read MODULE_DOC_MAP.md: {}".format(error)
        ) from error

    rows = parse_mapping_table(markdown)
    cargo_toml_path = root / "Cargo.toml"
    crates_dir_path = root / "crates"
    cargo_toml_exists = cargo_toml_path.exists() or cargo_toml_path.is_symlink()
    crates_dir_exists = crates_dir_path.exists() or crates_dir_path.is_symlink()

    if cargo_toml_exists and not cargo_toml_path.is_file():
        raise InputError(
            "Invalid Rust workspace state: Cargo.toml exists but is not a regular file."
        )
    if crates_dir_exists and not crates_dir_path.is_dir():
        raise InputError(
            "Invalid Rust workspace state: crates exists but is not a directory."
        )

    has_cargo_toml = cargo_toml_exists
    has_crates_dir = crates_dir_exists
    if has_cargo_toml != has_crates_dir:
        raise InputError(
            "Inconsistent Rust workspace state: Cargo.toml (exists={}) and "
            "crates/ (exists={}) must either both exist or both be absent.".format(
                has_cargo_toml,
                has_crates_dir,
            )
        )

    results = []
    if not has_cargo_toml and not has_crates_dir:
        check_documentation_roots(
            root,
            rows,
            results,
        )
        uniqueness_problems, _, _ = check_row_uniqueness(rows, results)
        add_result(
            results,
            CHECK_CRATE_MANIFESTS,
            True,
            "pure-architecture state (Cargo.toml and crates/ absent); crate manifest check skipped",
        )
        if uniqueness_problems == 0:
            add_result(
                results,
                CHECK_BIJECTION,
                True,
                "pure-architecture state (Cargo.toml and crates/ absent); row uniqueness validated, crate bijection check skipped",
            )
        add_result(
            results,
            CHECK_ROW_COUNT,
            True,
            "pure-architecture state (Cargo.toml and crates/ absent); crate row-count check skipped",
        )
        problems = count_problems(results)
        doc_roots = len(set(row["doc_root"] for row in rows))
        return (
            1 if problems else 0,
            results,
            len(rows),
            0,
            doc_roots,
            problems,
        )

    discovered_crates = discover_crates(root)

    check_crate_manifests(
        root,
        rows,
        discovered_crates,
        results,
    )

    check_documentation_roots(
        root,
        rows,
        results,
    )

    check_bijection(
        rows,
        discovered_crates,
        results,
    )

    check_row_count(
        rows,
        discovered_crates,
        results,
    )

    problems = count_problems(results)
    doc_roots = len(set(row["doc_root"] for row in rows))

    return (
        1 if problems else 0,
        results,
        len(rows),
        len(discovered_crates),
        doc_roots,
        problems,
    )


def emit_text(results, rows, crates, doc_roots, problems):
    """Print the human-readable report."""
    for result in results:
        print(
            "{} {} {}".format(
                result["status"],
                result["check_id"],
                result["detail"],
            )
        )

    if problems == 0:
        print(
            "RESULT: PASS ({} rows, {} crates, {} doc roots)".format(
                rows,
                crates,
                doc_roots,
            )
        )
    else:
        print("RESULT: FAIL ({} problems)".format(problems))


def emit_json(results, rows, crates, doc_roots, problems):
    """Print the machine-readable report."""
    payload = {
        "status": "PASS" if problems == 0 else "FAIL",
        "rows": rows,
        "crates": crates,
        "doc_roots": doc_roots,
        "problems": problems,
        "checks": results,
    }

    print(
        json.dumps(
            payload,
            ensure_ascii=True,
            indent=2,
        )
    )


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
