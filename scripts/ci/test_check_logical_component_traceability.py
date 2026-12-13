#!/usr/bin/env python3
"""Unit tests for scripts/ci/check_logical_component_traceability.py (#1181)."""

from __future__ import annotations

import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import check_logical_component_traceability as mod


REPO_ROOT = Path(__file__).resolve().parents[2]


class LogicalComponentTraceabilityTest(unittest.TestCase):
    def _copy_arch_docs(self, tmp: Path) -> Path:
        arch = tmp / "01-system-architecture"
        arch.mkdir(parents=True, exist_ok=True)
        for name in ("component-interactions.md", "responsibility-matrix.md"):
            shutil.copy2(REPO_ROOT / "01-system-architecture" / name, arch / name)
        return tmp

    def _copy_attributed_arch_docs(self, tmp: Path) -> Path:
        root = self._copy_arch_docs(tmp)
        ci_path = root / "01-system-architecture/component-interactions.md"
        ci_text = ci_path.read_text(encoding="utf-8")
        if "OBS[Memory Observer]" in ci_text:
            ci_text = ci_text.replace("OBS[Memory Observer]", "OBS[Memory Observer (Owner F)]", 1)
            ci_text = ci_text.replace(
                "| Memory Observer |",
                "| Memory Observer (subcomponent of Memory Runtime / Owner F) |",
                1,
            )
            ci_path.write_text(ci_text, encoding="utf-8")
        rm_path = root / "01-system-architecture/responsibility-matrix.md"
        rm_text = rm_path.read_text(encoding="utf-8")
        if "memory observer" not in rm_text.lower():
            rm_text = rm_text.replace(
                "Owner F owns activation policy;",
                "Owner F owns activation policy and Memory Observer subcomponent;",
                1,
            )
            rm_path.write_text(rm_text, encoding="utf-8")
        return root

    def test_real_repo_reflects_memory_observer_attribution_state(self) -> None:
        ci_text = (REPO_ROOT / "01-system-architecture/component-interactions.md").read_text(encoding="utf-8")
        components, findings = mod.check_traceability(REPO_ROOT)
        self.assertEqual(len(components), 17)
        if "OBS[Memory Observer (Owner F)]" in ci_text:
            self.assertEqual(findings, [], msg=f"Unexpected findings: {findings}")
            self.assertIn("Memory Observer (Owner F)", components)
            self.assertEqual(mod.main(["--repo-root", str(REPO_ROOT)]), 0)
        else:
            # Fail closed until PR #3986 lands explicit Owner F subcomponent attribution.
            codes = {(f.code, f.component) for f in findings}
            self.assertIn(("MISSING_OWNER_MAPPING", "Memory Observer"), codes)
            self.assertEqual(mod.main(["--repo-root", str(REPO_ROOT)]), 1)

    def test_fails_closed_on_unattributed_legacy_memory_observer(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._copy_attributed_arch_docs(Path(td))
            ci_path = root / "01-system-architecture/component-interactions.md"
            ci_text = ci_path.read_text(encoding="utf-8")
            ci_text = ci_text.replace("OBS[Memory Observer (Owner F)]", "OBS[Memory Observer]", 1)
            ci_text = ci_text.replace(
                "| Memory Observer (subcomponent of Memory Runtime / Owner F) |",
                "| Memory Observer |",
                1,
            )
            ci_path.write_text(ci_text, encoding="utf-8")

            _, findings = mod.check_traceability(root)
            codes = {(f.code, f.component) for f in findings}
            self.assertIn(("MISSING_OWNER_MAPPING", "Memory Observer"), codes)
            self.assertEqual(mod.main(["--repo-root", str(root)]), 1)

    def test_fails_closed_when_component_missing_io_contract_and_owner(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._copy_arch_docs(Path(td))
            ci_path = root / "01-system-architecture/component-interactions.md"
            text = ci_path.read_text(encoding="utf-8")
            mutated = re.sub(
                r"(    OBS\[Memory Observer(?: \(Owner F\))?\]\n)",
                r"\1    GHOST[Unowned Phantom Component]\n",
                text,
                count=1,
            )
            self.assertNotEqual(text, mutated)
            ci_path.write_text(mutated, encoding="utf-8")

            _, findings = mod.check_traceability(root)
            codes = {(f.code, f.component) for f in findings}
            self.assertIn(("MISSING_IO_CONTRACT", "Unowned Phantom Component"), codes)
            self.assertIn(("MISSING_OWNER_MAPPING", "Unowned Phantom Component"), codes)
            self.assertEqual(mod.main(["--repo-root", str(root)]), 1)

    def test_fails_closed_on_placeholder_inputs_or_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._copy_arch_docs(Path(td))
            ci_path = root / "01-system-architecture/component-interactions.md"
            text = ci_path.read_text(encoding="utf-8")
            mutated = re.sub(
                r"^(\| Memory Observer(?: \(subcomponent of Memory Runtime / Owner F\))? \|)[^|\n]+\|[^|\n]+\|",
                r"\1 TBD | N/A |",
                text,
                count=1,
                flags=re.MULTILINE,
            )
            self.assertNotEqual(text, mutated)
            ci_path.write_text(mutated, encoding="utf-8")

            _, findings = mod.check_traceability(root)
            codes = {f.code for f in findings if f.component.startswith("Memory Observer")}
            self.assertIn("EMPTY_INPUT_CONTRACT", codes)
            self.assertIn("EMPTY_OUTPUT_CONTRACT", codes)

    def test_fails_closed_when_owner_assignment_removed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._copy_arch_docs(Path(td))
            rm_path = root / "01-system-architecture/responsibility-matrix.md"
            text = rm_path.read_text(encoding="utf-8")
            mutated = text.replace("| Retrieval | Owner F |", "| Retrieval | UNOWNED |")
            self.assertNotEqual(text, mutated)
            rm_path.write_text(mutated, encoding="utf-8")

            _, findings = mod.check_traceability(root)
            codes = {(f.code, f.component) for f in findings}
            self.assertIn(("MISSING_OWNER_MAPPING", "Retrieval"), codes)

    def test_fails_closed_when_subcomponent_attribution_removed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._copy_arch_docs(Path(td))
            ci_path = root / "01-system-architecture/component-interactions.md"
            ci_text = ci_path.read_text(encoding="utf-8")
            if "OBS[Memory Observer]" in ci_text:
                ci_text = ci_text.replace("OBS[Memory Observer]", "OBS[Memory Observer (Owner F)]", 1)
                ci_text = ci_text.replace(
                    "| Memory Observer |",
                    "| Memory Observer (subcomponent of Memory Runtime / Owner F) |",
                    1,
                )
                ci_path.write_text(ci_text, encoding="utf-8")

            rm_path = root / "01-system-architecture/responsibility-matrix.md"
            rm_text = rm_path.read_text(encoding="utf-8")
            mutated = rm_text.replace("Memory Observer", "Redacted Component")
            rm_path.write_text(mutated, encoding="utf-8")

            _, findings = mod.check_traceability(root)
            codes = {(f.code, f.component) for f in findings}
            self.assertIn(("MISSING_SUBCOMPONENT_OWNERSHIP", "Memory Observer (Owner F)"), codes)

    def test_captures_inline_node_and_edge_declarations_and_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._copy_arch_docs(Path(td))
            ci_path = root / "01-system-architecture/component-interactions.md"
            text = ci_path.read_text(encoding="utf-8")
            mutated = text.replace(
                "  GW --> ING\n",
                '  PG["Inline Phantom Left"] --> ING\n'
                '  GW -->|dispatches| PHR["Inline Phantom Right"]\n'
                '  GW --> MID(Inline Rounded Node) --> RET\n',
                1,
            )
            self.assertNotEqual(text, mutated)
            ci_path.write_text(mutated, encoding="utf-8")

            components, findings = mod.check_traceability(root)
            for expected in ("Inline Phantom Left", "Inline Phantom Right", "Inline Rounded Node"):
                self.assertIn(expected, components)
            codes = {(f.code, f.component) for f in findings}
            self.assertIn(("MISSING_IO_CONTRACT", "Inline Phantom Left"), codes)
            self.assertIn(("MISSING_OWNER_MAPPING", "Inline Phantom Left"), codes)
            self.assertIn(("MISSING_IO_CONTRACT", "Inline Phantom Right"), codes)
            self.assertIn(("MISSING_OWNER_MAPPING", "Inline Phantom Right"), codes)
            self.assertIn(("MISSING_IO_CONTRACT", "Inline Rounded Node"), codes)
            self.assertIn(("MISSING_OWNER_MAPPING", "Inline Rounded Node"), codes)
            self.assertEqual(mod.main(["--repo-root", str(root)]), 1)

    def test_inline_known_components_with_edges_pass_without_duplicates(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._copy_attributed_arch_docs(Path(td))
            ci_path = root / "01-system-architecture/component-interactions.md"
            text = ci_path.read_text(encoding="utf-8")
            mutated = text.replace(
                "  GW --> ING\n",
                '  GW["Protocol Gateway / BMCP"] --> ING["Event Ingestion"]\n',
                1,
            )
            self.assertNotEqual(text, mutated)
            ci_path.write_text(mutated, encoding="utf-8")

            components, findings = mod.check_traceability(root)
            self.assertEqual(findings, [], msg=f"Unexpected findings: {findings}")
            self.assertEqual(len(components), 17)
            self.assertEqual(mod.main(["--repo-root", str(root)]), 0)

    def test_fails_closed_on_malformed_or_unparseable_mermaid_nodes(self) -> None:
        adversarial_lines = [
            '  PG["Unclosed Quote] --> ING',
            "  PG[Unclosed Bracket --> ING",
            "  GW --> PG[Extra Closing]]",
            "  PG[] --> ING",
            '  PG[""] --> ING',
            "  PG[Nested [Bracket]] --> ING",
            "  GW -->|unclosed edge label ING",
            "  GW -->",
        ]
        for bad_line in adversarial_lines:
            with self.subTest(bad_line=bad_line):
                with tempfile.TemporaryDirectory() as td:
                    root = self._copy_arch_docs(Path(td))
                    ci_path = root / "01-system-architecture/component-interactions.md"
                    text = ci_path.read_text(encoding="utf-8")
                    mutated = text.replace("  GW --> ING\n", f"{bad_line}\n", 1)
                    self.assertNotEqual(text, mutated)
                    ci_path.write_text(mutated, encoding="utf-8")

                    _, findings = mod.check_traceability(root)
                    self.assertTrue(
                        any(f.code == "MALFORMED_MERMAID_NODE" for f in findings),
                        msg=f"Expected MALFORMED_MERMAID_NODE for {bad_line!r}, got {findings}",
                    )
                    self.assertEqual(mod.main(["--repo-root", str(root)]), 1)
                    with self.assertRaises(mod.MermaidParseError):
                        mod.parse_mermaid_logical_components(mutated)

    def test_fails_closed_on_unclosed_mermaid_fence_or_subgraph(self) -> None:
        unclosed_fence = "```mermaid\nflowchart TB\n  GW[Protocol Gateway / BMCP]\n"
        with self.assertRaises(mod.MermaidParseError):
            mod.parse_mermaid_logical_components(unclosed_fence)

        unclosed_subgraph = "```mermaid\nflowchart TB\n  subgraph Integration\n    GW[Protocol Gateway / BMCP]\n```\n"
        with self.assertRaises(mod.MermaidParseError):
            mod.parse_mermaid_logical_components(unclosed_subgraph)


    def test_placeholder_suffix_and_owner_bypass_rejected(self) -> None:
        # P1-01 adversarial placeholder bypasses
        for bad in (
            "TBD (pending design)",
            "N/A — to be defined",
            "TODO: fill in later",
            "UNASSIGNED - pending",
            "none (to be determined)",
        ):
            self.assertTrue(mod._is_placeholder(bad), f"Expected placeholder for {bad!r}")
        for good in (
            "Normalized Event stream, Policy context",
            "Canonical MemoryVersion / RelationRevisionRef",
        ):
            self.assertFalse(mod._is_placeholder(good), f"Unexpected placeholder for {good!r}")

        # P1-02 adversarial Owner bypasses
        for bad_po, bad_bd in (
            ("UNASSIGNED (Owner A)", "Some boundary"),
            ("UNOWNED — formerly Owner B", "Some boundary"),
            ("TBD (Owner C)", "Some boundary"),
            ("See Owner D notes", "Some boundary"),
            ("Joint", "UNASSIGNED (Owner E)"),
            ("Joint", "See Owner D notes"),
            ("Joint", "Refer to Owner A"),
        ):
            self.assertFalse(
                mod._has_valid_owner(bad_po, bad_bd),
                f"Expected invalid owner for ({bad_po!r}, {bad_bd!r})",
            )
        for good_po, good_bd in (
            ("Owner F (Memory Runtime)", "Owns retrieval and activation"),
            ("**Owner B** (Domain Model)", "Owns entities"),
            ("Joint (Owner B / Owner D)", "Shared boundary"),
            ("Joint", "Owner D owns logical fence; Owner I owns policy"),
        ):
            self.assertTrue(
                mod._has_valid_owner(good_po, good_bd),
                f"Expected valid owner for ({good_po!r}, {good_bd!r})",
            )


    def test_fails_closed_on_duplicate_io_contract_key_or_appended_table(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._copy_arch_docs(Path(td))
            ci_path = root / "01-system-architecture/component-interactions.md"
            text = ci_path.read_text(encoding="utf-8")

            mutated_row = text.replace(
                "| Retrieval Engine |",
                "| Retrieval Engine | TBD | TBD | none | none |\n| Retrieval Engine |",
                1,
            )
            self.assertNotEqual(text, mutated_row)
            ci_path.write_text(mutated_row, encoding="utf-8")
            _, findings = mod.check_traceability(root)
            codes = {f.code for f in findings}
            self.assertIn("DUPLICATE_IO_CONTRACT_KEY", codes)
            self.assertIn("EMPTY_INPUT_CONTRACT", codes)
            self.assertEqual(mod.main(["--repo-root", str(root)]), 1)
            with self.assertRaises(mod.TraceabilityTableError):
                mod.parse_io_contracts(mutated_row)

            mutated_table = (
                text
                + "\n\n| Component | Inputs | Outputs |\n"
                + "| --- | --- | --- |\n"
                + "| Synthetic Extra | Event | Result |\n"
            )
            ci_path.write_text(mutated_table, encoding="utf-8")
            _, findings = mod.check_traceability(root)
            codes = {f.code for f in findings}
            self.assertIn("DUPLICATE_IO_CONTRACT_TABLE", codes)
            self.assertEqual(mod.main(["--repo-root", str(root)]), 1)
            with self.assertRaises(mod.TraceabilityTableError):
                mod.parse_io_contracts(mutated_table)

    def test_fails_closed_on_duplicate_owner_crosswalk_key_or_appended_table(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._copy_arch_docs(Path(td))
            rm_path = root / "01-system-architecture/responsibility-matrix.md"
            text = rm_path.read_text(encoding="utf-8")

            mutated_row = text.replace(
                "| Retrieval | Owner F |",
                "| Retrieval | UNOWNED | none | none |\n| Retrieval | Owner F |",
                1,
            )
            self.assertNotEqual(text, mutated_row)
            rm_path.write_text(mutated_row, encoding="utf-8")
            _, findings = mod.check_traceability(root)
            codes = {f.code for f in findings}
            self.assertIn("DUPLICATE_OWNER_CROSSWALK_KEY", codes)
            self.assertIn("MISSING_OWNER_MAPPING", codes)
            self.assertEqual(mod.main(["--repo-root", str(root)]), 1)
            with self.assertRaises(mod.TraceabilityTableError):
                mod.parse_owner_crosswalk(mutated_row)

            mutated_table = (
                text
                + "\n\n| Capability Column | Primary Owner(s) | Authority Boundary |\n"
                + "| --- | --- | --- |\n"
                + "| Synthetic Cap | Owner A | Owns synthetic capability |\n"
            )
            rm_path.write_text(mutated_table, encoding="utf-8")
            _, findings = mod.check_traceability(root)
            codes = {f.code for f in findings}
            self.assertIn("DUPLICATE_OWNER_CROSSWALK_TABLE", codes)
            self.assertEqual(mod.main(["--repo-root", str(root)]), 1)
            with self.assertRaises(mod.TraceabilityTableError):
                mod.parse_owner_crosswalk(mutated_table)


if __name__ == "__main__":
    unittest.main()
