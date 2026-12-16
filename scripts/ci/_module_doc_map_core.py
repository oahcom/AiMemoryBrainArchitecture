"""Core Markdown table parsing, workspace validation, and emitters for MODULE_DOC_MAP.md."""

import json
import re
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
