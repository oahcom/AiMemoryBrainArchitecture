"""Guard pure-architecture roadmap boundaries and V3 14-crate/DDL topology."""

from pathlib import Path
import re
import tempfile
import tomllib
import unittest


ROOT = Path(__file__).resolve().parents[2]
CARGO_TOML = ROOT / "Cargo.toml"
ROADMAP = ROOT / "ARCHITECTURE_ROADMAP.md"
V3_CONTRACT_EN = (
    ROOT / "13-engineering-decisions" / "architecture-freeze-v3-contract.en.md"
)
V3_CONTRACT_ZH = (
    ROOT / "13-engineering-decisions" / "architecture-freeze-v3-contract.md"
)

EXPECTED_PHYSICAL_CRATE_COUNT = 14
EXPECTED_BENCH_MEMBER = "benchmarks/brain-bench"
DDL_OWNERS = (
    "crates/memory-storage-sqlite",
    "crates/memory-event-store-sqlite",
)
RUNTIME_CRATE = "crates/memory-runtime"


def _collect_cargo_dependency_names(
    cargo_manifest: dict[str, object],
    workspace_dependencies: dict[str, object] | None = None,
) -> set[str]:
    """Collect dependency aliases, renames, and workspace-inherited package names."""
    scopes = [cargo_manifest]
    target_tables = cargo_manifest.get("target")
    if isinstance(target_tables, dict):
        scopes.extend(
            target_table
            for target_table in target_tables.values()
            if isinstance(target_table, dict)
        )

    ws_deps = workspace_dependencies if isinstance(workspace_dependencies, dict) else {}
    dependency_names: set[str] = set()
    for scope in scopes:
        for section_name in (
            "dependencies",
            "dev-dependencies",
            "build-dependencies",
        ):
            dependencies = scope.get(section_name)
            if not isinstance(dependencies, dict):
                continue
            for dependency_name, specification in dependencies.items():
                if isinstance(dependency_name, str):
                    dependency_names.add(dependency_name)
                if isinstance(specification, dict):
                    package_name = specification.get("package")
                    if isinstance(package_name, str):
                        dependency_names.add(package_name)
                    if specification.get("workspace") is True:
                        ws_key = package_name if isinstance(package_name, str) else dependency_name
                        ws_spec = ws_deps.get(ws_key) if isinstance(ws_key, str) else None
                        if isinstance(ws_spec, dict):
                            ws_pkg = ws_spec.get("package")
                            if isinstance(ws_pkg, str):
                                dependency_names.add(ws_pkg)
                            ws_path = ws_spec.get("path")
                            if isinstance(ws_path, str) and ws_path.strip():
                                dependency_names.add(Path(ws_path).name)
    return dependency_names
SQLITE_DDL_RE = re.compile(
    r"\bCREATE\s+(?:TEMP(?:ORARY)?\s+|VIRTUAL\s+)?TABLE\b", re.IGNORECASE
)
CRATE_ROW_RE = re.compile(r"^\|\s*`([^`]+)`\s*\|(.*)$", re.MULTILINE)


def _strip_rust_comments(source: str) -> str:
    """Strip Rust // line and nested /* ... */ block comments while preserving literals."""
    out: list[str] = []
    i = 0
    n = len(source)
    while i < n:
        ch = source[i]
        if ch == "/" and i + 1 < n and source[i + 1] == "/":
            nl = source.find("\n", i + 2)
            if nl == -1:
                break
            out.append("\n")
            i = nl + 1
            continue
        if ch == "/" and i + 1 < n and source[i + 1] == "*":
            depth = 1
            i += 2
            while i < n and depth > 0:
                if source[i] == "/" and i + 1 < n and source[i + 1] == "*":
                    depth += 1
                    i += 2
                elif source[i] == "*" and i + 1 < n and source[i + 1] == "/":
                    depth -= 1
                    i += 2
                else:
                    i += 1
            out.append(" ")
            continue
        if ch == "r" and (
            i == 0
            or not (source[i - 1].isalnum() or source[i - 1] == "_")
            or (
                source[i - 1] in ("b", "c")
                and (
                    i == 1
                    or not (source[i - 2].isalnum() or source[i - 2] == "_")
                )
            )
        ):
            j = i + 1
            while j < n and source[j] == "#":
                j += 1
            if j < n and source[j] == '"':
                closing = '"' + "#" * (j - i - 1)
                end = source.find(closing, j + 1)
                if end == -1:
                    out.append(source[i:])
                    break
                end += len(closing)
                out.append(source[i:end])
                i = end
                continue
        if ch == '"':
            j = i + 1
            while j < n:
                if source[j] == "\\" and j + 1 < n:
                    j += 2
                elif source[j] == '"':
                    j += 1
                    break
                else:
                    j += 1
            out.append(source[i:j])
            i = j
            continue
        if ch == "'":
            if i + 3 < n and source[i + 1] == "\\" and source[i + 3] == "'":
                out.append(source[i : i + 4])
                i += 4
                continue
            if i + 2 < n and source[i + 1] != "'" and source[i + 2] == "'":
                out.append(source[i : i + 3])
                i += 3
                continue
        out.append(ch)
        i += 1
    return "".join(out)


def _extract_section(text: str, heading: str, next_heading_prefix: str) -> str:
    start = text.find(heading)
    if start == -1:
        raise AssertionError(f"Missing required section heading: {heading}")

    section_start = start + len(heading)
    next_section = text.find(next_heading_prefix, section_start)
    if next_section == -1:
        raise AssertionError(
            f"Missing required closing section boundary: {next_heading_prefix!r}"
        )

    return text[section_start:next_section]


def _extract_crate_table_rows(section: str) -> dict[str, str]:
    rows: dict[str, str] = {}
    for match in CRATE_ROW_RE.finditer(section):
        member_name = match.group(1).strip()
        if member_name in rows:
            raise AssertionError(
                f"Duplicate crate table row in V3 freeze contract section: {member_name}"
            )
        rows[member_name] = match.group(2).strip()
    return rows


def _resolve_rust_workspace_availability(cargo_toml: Path, crates_dir: Path) -> bool:
    """Return True if both Cargo.toml and crates/ exist, False if both are absent, else fail closed."""
    has_cargo_toml = cargo_toml.is_file()
    has_crates_dir = crates_dir.is_dir()
    if has_cargo_toml != has_crates_dir:
        raise AssertionError(
            "Inconsistent Rust workspace state: Cargo.toml and crates/ must either "
            f"both exist or both be absent (cargo_toml={has_cargo_toml}, crates_dir={has_crates_dir})"
        )
    return has_cargo_toml


class RoadmapCrateTopologyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rust_workspace_available = _resolve_rust_workspace_availability(
            CARGO_TOML, ROOT / "crates"
        )
        cls.cargo = {}
        cls.members = []
        if cls.rust_workspace_available:
            with CARGO_TOML.open("rb") as cargo_file:
                cls.cargo = tomllib.load(cargo_file)
            cls.members = cls.cargo.get("workspace", {}).get("members", [])

        cls.roadmap_text = ROADMAP.read_text(encoding="utf-8")
        cls.v3_en_section = _extract_section(
            V3_CONTRACT_EN.read_text(encoding="utf-8"),
            "## #2180 — Workspace Architecture, Dependency DAG and Single Write Coordinator",
            "\n## #2181 ",
        )
        cls.v3_zh_section = _extract_section(
            V3_CONTRACT_ZH.read_text(encoding="utf-8"),
            "## 3.1 `#2180` — 14-Crate（+ `brain-bench`）Workspace DAG、所有权与单一 SQLite UoW",
            "\n## 3.2 ",
        )
        cls.v3_en_rows = _extract_crate_table_rows(cls.v3_en_section)
        cls.v3_zh_rows = _extract_crate_table_rows(cls.v3_zh_section)

    def _physical_crate_directories(self) -> list[Path]:
        """Expand Cargo workspace crate-member patterns to physical crate dirs."""
        crate_directories = set()

        for member in self.members:
            if not isinstance(member, str) or not member.startswith("crates/"):
                continue

            for path in ROOT.glob(member):
                if path.is_dir() and (path / "Cargo.toml").is_file():
                    crate_directories.add(path.resolve())

        return sorted(crate_directories)

    def test_workspace_defines_fourteen_physical_crates(self):
        if not self.rust_workspace_available:
            self.skipTest("Rust workspace retired under #3043")

        crate_directories = self._physical_crate_directories()
        self.assertEqual(
            len(crate_directories),
            EXPECTED_PHYSICAL_CRATE_COUNT,
            "Cargo.toml workspace crates/* must resolve to exactly 14 "
            "physical crate directories containing Cargo.toml files",
        )
        self.assertIn(
            EXPECTED_BENCH_MEMBER,
            self.members,
            f"Cargo.toml workspace members must include {EXPECTED_BENCH_MEMBER}",
        )

    def test_roadmap_preserves_pure_architecture_core_sections_and_v3_pointer(self):
        required_headings = (
            "## 0. Three-layer architecture authority boundary",
            "### 1.4 A1-1 Fail-closed authority rules",
            "## 2. Strategic Architecture Pillars",
            "### 2.1 Logical Module Navigation",
            "## 3. Five Architecture Milestones",
            "## 8. Reference Documents",
            "## 3. 五个架构里程碑",
        )
        for heading in required_headings:
            with self.subTest(heading=heading):
                self.assertIn(
                    heading,
                    self.roadmap_text,
                    f"ARCHITECTURE_ROADMAP.md is missing required V3 pure-architecture heading: {heading}",
                )

        self.assertIn(
            "`13-engineering-decisions/architecture-freeze-v3-contract.md`",
            self.roadmap_text,
            "ARCHITECTURE_ROADMAP.md must reference the normative V3 Freeze Contract",
        )
        self.assertNotIn(
            "## 3. Logical Pillars → Physical Crates (DECIDED)",
            self.roadmap_text,
            "ARCHITECTURE_ROADMAP.md must not re-introduce the abolished physical-crate Section 3 (FC-2/FC-3)",
        )

    def test_v3_freeze_contract_declares_fourteen_physical_crates(self):
        self.assertIn(
            "all 14 workspace crates plus `benchmarks/brain-bench`",
            self.v3_en_section,
        )
        self.assertIn(
            "全部 14 个 workspace crates + `benchmarks/brain-bench`",
            self.v3_zh_section,
        )

    def test_v3_freeze_contract_lists_every_physical_crate(self):
        self.assertEqual(
            set(self.v3_en_rows),
            set(self.v3_zh_rows),
            "Frozen 14-crate tables in EN and ZH V3 contracts must match exactly",
        )
        self.assertEqual(
            len(self.v3_en_rows),
            EXPECTED_PHYSICAL_CRATE_COUNT + 1,
            "Frozen V3 contract crate table must list exactly 14 physical crates plus brain-bench",
        )
        self.assertIn(
            EXPECTED_BENCH_MEMBER,
            self.v3_en_rows,
            f"Frozen V3 contract crate table must include {EXPECTED_BENCH_MEMBER}",
        )
        if not self.rust_workspace_available:
            self.skipTest("Rust workspace retired under #3043")

        crate_directories = self._physical_crate_directories()

        self.assertEqual(
            len(crate_directories),
            EXPECTED_PHYSICAL_CRATE_COUNT,
            "Cannot validate V3 contract coverage unless the workspace resolves "
            "to exactly 14 physical crates",
        )

        expected_members = [crate_dir.name for crate_dir in crate_directories] + [
            EXPECTED_BENCH_MEMBER
        ]
        for label, rows in (
            ("architecture-freeze-v3-contract.en.md", self.v3_en_rows),
            ("architecture-freeze-v3-contract.md", self.v3_zh_rows),
        ):
            with self.subTest(contract=label, check="exact_member_set"):
                self.assertEqual(
                    set(rows),
                    set(expected_members),
                    f"Frozen 14-crate table in {label} must match workspace members "
                    f"exactly (extra={sorted(set(rows) - set(expected_members))}, "
                    f"missing={sorted(set(expected_members) - set(rows))})",
                )
            for member_name in expected_members:
                with self.subTest(contract=label, member=member_name):
                    self.assertIn(
                        member_name,
                        rows,
                        f"{member_name} is missing from the frozen 14-crate table in {label}",
                    )

    def test_v3_freeze_contract_declares_sqlite_ddl_owners_and_runtime_boundary(self):
        storage_en = self.v3_en_rows["memory-storage-sqlite"]
        self.assertIn("`SqliteUnitOfWork`", storage_en)
        self.assertIn("canonical tables", storage_en)
        self.assertIn("FTS5 tables", storage_en)

        event_en = self.v3_en_rows["memory-event-store-sqlite"]
        self.assertIn("Sole physical adapter for the seven Ports", event_en)
        self.assertIn("`AdmissionStore` tables", event_en)
        self.assertIn("strictly to share the UoW handle", event_en)

        compiler_en = self.v3_en_rows["memory-compiler"]
        self.assertIn("Removes `rusqlite`", compiler_en)
        self.assertIn(
            "Moves the eight `AdmissionStore` SQLite table DDL definitions to `memory-event-store-sqlite`",
            compiler_en,
        )

        runtime_en = self.v3_en_rows["memory-runtime"]
        self.assertIn(
            "Depends on `memory-domain`, `memory-authorization`, and `memory-store`",
            runtime_en,
        )
        self.assertIn("Sole `VerifiedReadAuthority` verification boundary", runtime_en)
        self.assertNotIn("sqlite", runtime_en.lower())
        self.assertNotIn("ddl", runtime_en.lower())

        storage_zh = self.v3_zh_rows["memory-storage-sqlite"]
        self.assertIn("`SqliteUnitOfWork`", storage_zh)
        self.assertIn("canonical tables", storage_zh)
        self.assertIn("FTS5 tables", storage_zh)

        event_zh = self.v3_zh_rows["memory-event-store-sqlite"]
        self.assertIn("7 个 Ports 的唯一物理适配器", event_zh)
        self.assertIn("`AdmissionStore` tables", event_zh)
        self.assertIn("共享 `SqliteUnitOfWork` handle", event_zh)

        compiler_zh = self.v3_zh_rows["memory-compiler"]
        self.assertIn("移除 `rusqlite`", compiler_zh)
        self.assertIn("DDL 转移至 `memory-event-store-sqlite`", compiler_zh)

        runtime_zh = self.v3_zh_rows["memory-runtime"]
        self.assertIn("`memory-domain`、`memory-authorization`、`memory-store`", runtime_zh)
        self.assertIn("`VerifiedReadAuthority` 的唯一验证边界", runtime_zh)
        self.assertNotIn("sqlite", runtime_zh.lower())
        self.assertNotIn("ddl", runtime_zh.lower())

    def test_workspace_restricts_sqlite_ddl_strictly_to_two_owners_and_excludes_runtime(self):
        if not self.rust_workspace_available:
            self.skipTest("Rust workspace retired under #3043")

        ddl_crates = set()
        for crate_directory in self._physical_crate_directories():
            relative_path = crate_directory.relative_to(ROOT).as_posix()
            src_dir = crate_directory / "src"
            if not src_dir.is_dir():
                continue

            for rs_file in src_dir.rglob("*.rs"):
                stripped = _strip_rust_comments(rs_file.read_text(encoding="utf-8"))
                if SQLITE_DDL_RE.search(stripped):
                    ddl_crates.add(relative_path)
                    break

        self.assertEqual(
            ddl_crates,
            set(DDL_OWNERS),
            "SQLite DDL ownership in crates/*/src must be strictly restricted to "
            f"{sorted(DDL_OWNERS)}, found {sorted(ddl_crates)}",
        )
        self.assertNotIn(
            RUNTIME_CRATE,
            ddl_crates,
            f"{RUNTIME_CRATE} owns runtime retrieval contracts only and must hold no DDL",
        )

        with (ROOT / RUNTIME_CRATE / "Cargo.toml").open("rb") as runtime_cargo_file:
            runtime_cargo = tomllib.load(runtime_cargo_file)
        workspace_deps = self.cargo.get("workspace", {}).get("dependencies")
        runtime_deps = _collect_cargo_dependency_names(
            runtime_cargo,
            workspace_deps if isinstance(workspace_deps, dict) else None,
        )
        for forbidden_dep in (
            "rusqlite",
            "memory-storage-sqlite",
            "memory-event-store-sqlite",
        ):
            with self.subTest(forbidden_dep=forbidden_dep):
                self.assertNotIn(
                    forbidden_dep,
                    runtime_deps,
                    f"{RUNTIME_CRATE}/Cargo.toml must not depend on {forbidden_dep}",
                )

    def test_collect_cargo_dependency_names_covers_all_scopes_and_renames(self):
        manifest = {
            "dependencies": {"normal-dep": "1"},
            "dev-dependencies": {"dev-dep": "2"},
            "build-dependencies": {"build-dep": "3"},
            "target": {
                'cfg(target_os = "linux")': {
                    "dependencies": {
                        "linux-dep": "4",
                        "sqlite_alias": {"package": "rusqlite", "version": "0.32"},
                    }
                },
                "cfg(unix)": {
                    "dev-dependencies": {"unix-dev-dep": "5"},
                    "build-dependencies": {"unix-build-dep": "6"},
                },
            },
        }
        manifest["dependencies"]["ws_sqlite"] = {"workspace": True}
        manifest["dependencies"]["local_ws_alias"] = {
            "workspace": True,
            "package": "ws_storage",
        }
        workspace_deps = {
            "ws_sqlite": {"package": "rusqlite", "version": "0.32"},
            "ws_storage": {"path": "crates/memory-storage-sqlite"},
        }
        self.assertEqual(
            _collect_cargo_dependency_names(manifest, workspace_deps),
            {
                "normal-dep",
                "ws_sqlite",
                "local_ws_alias",
                "ws_storage",
                "memory-storage-sqlite",
                "dev-dep",
                "build-dep",
                "linux-dep",
                "sqlite_alias",
                "rusqlite",
                "unix-dev-dep",
                "unix-build-dep",
            },
        )

    def test_strip_rust_comments_and_sqlite_ddl_regex_self_checks(self):
        commented_only = (
            "// CREATE TABLE false_positive_line (id INT);\n"
            "/* CREATE VIRTUAL TABLE false_positive_block USING fts5(body); */\n"
            "/* outer /* CREATE TEMPORARY TABLE nested_block (id INT); */ still_comment */\n"
            "const QUOTE: char = '\"';\n"
            "// CREATE TEMP TABLE after_char_quote (id INT);\n"
        )
        self.assertIsNone(SQLITE_DDL_RE.search(_strip_rust_comments(commented_only)))

        for label, snippet in (
            ("plain_table", 'const SQL: &str = "CREATE TABLE t (id INT);";'),
            ("temp_table", 'const SQL: &str = "CREATE TEMP TABLE t (id INT);";'),
            (
                "temporary_table",
                'const SQL: &str = r#"CREATE TEMPORARY TABLE t (id INT); // not a rust comment"#;',
            ),
            (
                "virtual_table",
                'const SQL: &str = "CREATE VIRTUAL TABLE t USING fts5(x); /* not a rust comment */";',
            ),
        ):
            with self.subTest(case=label):
                self.assertIsNotNone(
                    SQLITE_DDL_RE.search(_strip_rust_comments(snippet)),
                    f"Expected SQLITE_DDL_RE to match {label}",
                )

    def test_section_and_table_extractors_fail_closed(self):
        with self.assertRaises(AssertionError):
            _extract_section("## A\ncontent without next heading", "## A", "\n## B ")
        with self.assertRaises(AssertionError):
            _extract_crate_table_rows(
                "| `memory-domain` | first |\n| `memory-domain` | duplicate |\n"
            )

    def test_resolve_rust_workspace_availability_fails_closed_on_partial_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cargo = root / "Cargo.toml"
            crates = root / "crates"

            self.assertFalse(_resolve_rust_workspace_availability(cargo, crates))

            cargo.write_text("[workspace]\n", encoding="utf-8")
            with self.assertRaises(AssertionError):
                _resolve_rust_workspace_availability(cargo, crates)

            crates.mkdir()
            self.assertTrue(_resolve_rust_workspace_availability(cargo, crates))

            cargo.unlink()
            with self.assertRaises(AssertionError):
                _resolve_rust_workspace_availability(cargo, crates)


if __name__ == "__main__":
    unittest.main()
