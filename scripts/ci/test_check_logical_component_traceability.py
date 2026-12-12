#!/usr/bin/env python3
"""Unit tests for scripts/ci/check_logical_component_traceability.py (#1181)."""

from __future__ import annotations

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

    def test_real_repo_passes_all_named_components(self) -> None:
        components, findings = mod.check_traceability(REPO_ROOT)
        self.assertEqual(findings, [], msg=f"Unexpected findings: {findings}")
        self.assertEqual(len(components), 17)
        self.assertIn("Memory Observer (Owner F)", components)
        self.assertEqual(mod.main(["--repo-root", str(REPO_ROOT)]), 0)

    def test_fails_closed_when_component_missing_io_contract_and_owner(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = self._copy_arch_docs(Path(td))
            ci_path = root / "01-system-architecture/component-interactions.md"
            text = ci_path.read_text(encoding="utf-8")
            mutated = text.replace(
                "    OBS[Memory Observer (Owner F)]\n",
                "    OBS[Memory Observer (Owner F)]\n    GHOST[Unowned Phantom Component]\n",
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
            mutated = text.replace(
                "| Memory Observer (subcomponent of Memory Runtime / Owner F) | Normalized telemetry, observed state changes, retrieval/activation triggers, freshness and uncertainty signals | Bounded signals to F activation/ranking (transient) and E normal Event ingress route (durable memory-producing observations); never canonical writes |",
                "| Memory Observer (subcomponent of Memory Runtime / Owner F) | TBD | N/A |",
            )
            self.assertNotEqual(text, mutated)
            ci_path.write_text(mutated, encoding="utf-8")

            _, findings = mod.check_traceability(root)
            codes = {(f.code, f.component) for f in findings}
            self.assertIn(("EMPTY_INPUT_CONTRACT", "Memory Observer (Owner F)"), codes)
            self.assertIn(("EMPTY_OUTPUT_CONTRACT", "Memory Observer (Owner F)"), codes)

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
            rm_path = root / "01-system-architecture/responsibility-matrix.md"
            text = rm_path.read_text(encoding="utf-8")
            mutated = text.replace("Memory Observer", "Redacted Component")
            self.assertNotEqual(text, mutated)
            rm_path.write_text(mutated, encoding="utf-8")

            _, findings = mod.check_traceability(root)
            codes = {(f.code, f.component) for f in findings}
            self.assertIn(("MISSING_SUBCOMPONENT_OWNERSHIP", "Memory Observer (Owner F)"), codes)


if __name__ == "__main__":
    unittest.main()
