"""Guard the DECIDED logical-pillar to physical-crate topology in the roadmap."""

from pathlib import Path
import tomllib
import unittest


ROOT = Path(__file__).resolve().parents[2]
CARGO_TOML = ROOT / "Cargo.toml"
ROADMAP = ROOT / "ARCHITECTURE_ROADMAP.md"

EXPECTED_PHYSICAL_CRATE_COUNT = 14
DDL_OWNERS = (
    "crates/memory-storage-sqlite",
    "crates/memory-event-store-sqlite",
)


class RoadmapCrateTopologyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with CARGO_TOML.open("rb") as cargo_file:
            cls.cargo = tomllib.load(cargo_file)

        cls.members = cls.cargo.get("workspace", {}).get("members", [])
        cls.section = cls._read_section_three()

    @staticmethod
    def _read_section_three():
        roadmap = ROADMAP.read_text(encoding="utf-8")
        heading = "## 3. Logical Pillars → Physical Crates (DECIDED)"
        start = roadmap.find(heading)

        if start == -1:
            raise AssertionError(
                f"Missing required roadmap section heading: {heading}"
            )

        section_start = start + len(heading)
        next_section = roadmap.find("\n## ", section_start)
        if next_section == -1:
            return roadmap[section_start:]

        return roadmap[section_start:next_section]

    def _physical_crate_directories(self):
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
        crate_directories = self._physical_crate_directories()
        self.assertEqual(
            len(crate_directories),
            EXPECTED_PHYSICAL_CRATE_COUNT,
            "Cargo.toml workspace crates/* must resolve to exactly 14 "
            "physical crate directories containing Cargo.toml files",
        )

    def test_section_three_lists_every_physical_crate(self):
        crate_directories = self._physical_crate_directories()

        self.assertEqual(
            len(crate_directories),
            EXPECTED_PHYSICAL_CRATE_COUNT,
            "Cannot validate roadmap coverage unless the workspace resolves "
            "to exactly 14 physical crates",
        )

        for crate_directory in crate_directories:
            relative_path = crate_directory.relative_to(ROOT).as_posix()
            with self.subTest(crate=relative_path):
                self.assertIn(
                    f"`{relative_path}`",
                    self.section,
                    f"{relative_path} is missing from ARCHITECTURE_ROADMAP.md "
                    "Section 3",
                )

    def test_section_three_declares_fourteen_physical_crates(self):
        self.assertIn("All 14 physical Crates", self.section)

    def test_section_three_declares_only_the_two_sqlite_ddl_owners(self):
        for ddl_owner in DDL_OWNERS:
            with self.subTest(ddl_owner=ddl_owner):
                self.assertIn(
                    f"`{ddl_owner}`",
                    self.section,
                    f"{ddl_owner} must be declared as a DDL owner in Section 3",
                )

        self.assertIn(
            "DDL ownership is strictly restricted to "
            "`crates/memory-storage-sqlite` and "
            "`crates/memory-event-store-sqlite`",
            self.section,
        )
        self.assertIn(
            "`crates/memory-runtime` owns runtime retrieval contracts only "
            "and holds no DDL",
            self.section,
        )


if __name__ == "__main__":
    unittest.main()
