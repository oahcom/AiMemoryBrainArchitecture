#!/usr/bin/env python3
"""Unit tests for Schema v4 DM-12 pairing_mode and gov_doc_fail_closed DM-07/11/12/13."""
from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import check_document_management as gate  # noqa: E402
from gov_doc_fail_closed import report_group, validate_group  # noqa: E402

SCHEMA_REL = "00-governance/architecture-document-metadata.schema.yaml"


def _doc_block(
    *,
    canonical: str = "Non-Canonical",
    scope_id: str | None = None,
    conflict: str = "None",
    supersedes: list[str] | None = None,
    bc_lines: str = "",
) -> str:
    scope_block = ""
    if canonical == "Canonical" and scope_id:
        scope_block = (
            '    canonical_scope: "Test scope"\n'
            f'    canonical_scope_id: "{scope_id}"\n'
            "    canonical_scope_keywords:\n"
            "      - test\n"
        )
    sup_lines = "      supersedes: []\n"
    if supersedes:
        items = "".join(f'        - "{s}"\n' for s in supersedes)
        sup_lines = f"      supersedes:\n{items}"
    return (
        "---\n"
        "document_metadata:\n"
        '  steward: "Architecture Governance"\n'
        "  domain: architecture\n"
        "  role: reference\n"
        "  lifecycle:\n"
        "    approval:\n"
        "      decision_status: Draft\n"
        "    evidence_verification:\n"
        "      verification_status: Unverified\n"
        "    usage_status: Active\n"
        "    modification_status: Unchanged\n"
        "    supersession:\n"
        f"{sup_lines}"
        "  authority:\n"
        f"    canonical_status: {canonical}\n"
        f"{scope_block}"
        f"    canonical_conflict_status: {conflict}\n"
        "    normative_status: Informative\n"
        f"{bc_lines}"
        "---\n\n# Fixture\n"
    )


class SchemaV4AndFailClosedTests(unittest.TestCase):
    def make_root(self) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        target = root / SCHEMA_REL
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO_ROOT / SCHEMA_REL, target)
        return root

    def _write(self, root: Path, rel: str, content: str) -> None:
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8", newline="\n")

    def _run_dm12(self, root: Path, files: tuple[str, ...]) -> list[str]:
        docs = {}
        errors: list[str] = []
        for rel in files:
            text = (root / rel).read_text(encoding="utf-8")
            doc_errs, meta = gate.check_document(root / rel, text, root)
            errors.extend(doc_errs)
            if meta is not None:
                docs[rel] = meta
        errors.extend(gate.check_scope_and_relations(root, docs))
        return errors

    def test_side_by_side_valid_pair_passes(self) -> None:
        root = self.make_root()
        a = "01-system-architecture/sample.md"
        b = "01-system-architecture/sample.zh-CN.md"
        self._write(
            root,
            a,
            _doc_block(
                canonical="Canonical",
                scope_id="architecture/sample-sbs",
                bc_lines=(
                    "  bilingual_counterpart:\n"
                    "    pairing_mode: side-by-side\n"
                    f'    zh-CN: "{b}"\n'
                ),
            ),
        )
        self._write(
            root,
            b,
            _doc_block(
                bc_lines=(
                    "  bilingual_counterpart:\n"
                    "    pairing_mode: side-by-side\n"
                    f'    source: "{a}"\n'
                ),
            ),
        )
        self.assertEqual(self._run_dm12(root, (a, b)), [])

    def test_side_by_side_null_counterpart_fails(self) -> None:
        root = self.make_root()
        a = "01-system-architecture/sample.md"
        self._write(
            root,
            a,
            _doc_block(
                bc_lines=(
                    "  bilingual_counterpart:\n"
                    "    pairing_mode: side-by-side\n"
                    "    source: null\n"
                    "    en: null\n"
                    "    zh-CN: null\n"
                ),
            ),
        )
        errs = self._run_dm12(root, (a,))
        self.assertTrue(any("pairing_mode 'side-by-side'" in e for e in errs), errs)

    def test_side_by_side_pointing_to_docs_mirror_fails(self) -> None:
        root = self.make_root()
        a = "01-system-architecture/sample.md"
        b = "docs/zh-CN/01-system-architecture/sample.md"
        self._write(
            root,
            a,
            _doc_block(
                bc_lines=(
                    "  bilingual_counterpart:\n"
                    "    pairing_mode: side-by-side\n"
                    f'    zh-CN: "{b}"\n'
                ),
            ),
        )
        self._write(
            root,
            b,
            _doc_block(
                bc_lines=(
                    "  bilingual_counterpart:\n"
                    "    pairing_mode: mirror\n"
                    f'    source: "{a}"\n'
                ),
            ),
        )
        errs = self._run_dm12(root, (a, b))
        self.assertTrue(any("same directory" in e for e in errs), errs)

    def test_mirror_valid_and_missing_counterpart_fails(self) -> None:
        root = self.make_root()
        a = "01-system-architecture/m.md"
        b = "docs/zh-CN/01-system-architecture/m.md"
        self._write(
            root,
            a,
            _doc_block(
                bc_lines=(
                    "  bilingual_counterpart:\n"
                    "    pairing_mode: mirror\n"
                    f'    zh-CN: "{b}"\n'
                ),
            ),
        )
        self._write(
            root,
            b,
            _doc_block(
                bc_lines=(
                    "  bilingual_counterpart:\n"
                    "    pairing_mode: mirror\n"
                    f'    source: "{a}"\n'
                ),
            ),
        )
        self.assertEqual(self._run_dm12(root, (a, b)), [])

        # Missing target fails
        (root / b).unlink()
        errs = self._run_dm12(root, (a,))
        self.assertTrue(errs)

    def test_embedded_and_exempt_modes(self) -> None:
        root = self.make_root()
        emb = "00-governance/emb.md"
        ex_ok = "00-governance/ex-ok.md"
        ex_bad = "00-governance/ex-bad.md"
        self._write(
            root,
            emb,
            _doc_block(
                bc_lines=(
                    "  bilingual_counterpart:\n"
                    "    pairing_mode: embedded\n"
                ),
            ),
        )
        self._write(
            root,
            ex_ok,
            _doc_block(
                bc_lines=(
                    "  bilingual_counterpart:\n"
                    "    pairing_mode: exempt\n"
                    '    exempt_reason: "Machine-generated register"\n'
                ),
            ),
        )
        self.assertEqual(self._run_dm12(root, (emb, ex_ok)), [])

        self._write(
            root,
            ex_bad,
            _doc_block(
                bc_lines=(
                    "  bilingual_counterpart:\n"
                    "    pairing_mode: exempt\n"
                    "    exempt_reason: null\n"
                ),
            ),
        )
        errs = self._run_dm12(root, (ex_bad,))
        self.assertTrue(any("exempt_reason" in e for e in errs), errs)

    def test_gov_doc_fail_closed_forwards_dm07_dm11_dm13(self) -> None:
        # DM-07: duplicate Canonical for same canonical_scope_id
        root = self.make_root()
        f1 = "01-system-architecture/c1.md"
        f2 = "01-system-architecture/c2.md"
        self._write(root, f1, _doc_block(canonical="Canonical", scope_id="architecture/dup"))
        self._write(root, f2, _doc_block(canonical="Canonical", scope_id="architecture/dup"))
        errs = validate_group(root, (f1, f2))
        self.assertTrue(any(e.startswith("FAIL_CLOSED: DM-07 ") for e in errs), errs)
        self.assertEqual(report_group(root, (f1, f2)), 1)

        # DM-11: Under-Review conflict with Canonical
        root11 = self.make_root()
        u1 = "01-system-architecture/u1.md"
        self._write(
            root11,
            u1,
            _doc_block(canonical="Canonical", scope_id="architecture/u1", conflict="Under-Review"),
        )
        errs11 = validate_group(root11, (u1,))
        self.assertTrue(
            any(e.startswith("FAIL_CLOSED:") and "DM-11" in e for e in errs11),
            errs11,
        )
        self.assertEqual(report_group(root11, (u1,)), 1)

        # DM-13: supersession cycle
        root13 = self.make_root()
        s1 = "01-system-architecture/s1.md"
        s2 = "01-system-architecture/s2.md"
        self._write(root13, s1, _doc_block(supersedes=[s2]))
        self._write(root13, s2, _doc_block(supersedes=[s1]))
        errs13 = validate_group(root13, (s1, s2))
        self.assertTrue(any(e.startswith("FAIL_CLOSED: DM-13 ") for e in errs13), errs13)


    def test_group_pairing_mode_mismatch_fails_closed(self) -> None:
        root = self.make_root()
        a = "01-system-architecture/pair.en.md"
        b = "01-system-architecture/pair.zh-CN.md"
        self._write(root, a, _doc_block(bc_lines=f'  bilingual_counterpart:\n    pairing_mode: side-by-side\n    zh-CN: "{b}"\n'))
        self._write(root, b, _doc_block(bc_lines=f'  bilingual_counterpart:\n    source: "{a}"\n'))
        errs = self._run_dm12(root, (a, b))
        self.assertTrue(any("pairing_mode" in e and "disagrees" in e for e in errs), errs)

        root2 = self.make_root()
        c = "01-system-architecture/pair2.en.md"
        d = "01-system-architecture/pair2.zh-CN.md"
        self._write(root2, c, _doc_block(bc_lines=f'  bilingual_counterpart:\n    pairing_mode: side-by-side\n    zh-CN: "{d}"\n'))
        self._write(root2, d, _doc_block(bc_lines='  bilingual_counterpart:\n    pairing_mode: embedded\n'))
        errs2 = self._run_dm12(root2, (c, d))
        self.assertTrue(any("pairing_mode" in e and "disagrees" in e for e in errs2), errs2)



    def test_side_by_side_stem_mismatch_fails(self) -> None:
        root = self.make_root()
        a = "01-system-architecture/alpha.md"
        b = "01-system-architecture/beta.zh-CN.md"
        self._write(
            root,
            a,
            _doc_block(
                canonical="Canonical",
                scope_id="architecture/sbs-stem-mismatch",
                bc_lines=(
                    "  bilingual_counterpart:\n"
                    "    pairing_mode: side-by-side\n"
                    f'    zh-CN: "{b}"\n'
                ),
            ),
        )
        self._write(
            root,
            b,
            _doc_block(
                bc_lines=(
                    "  bilingual_counterpart:\n"
                    "    pairing_mode: side-by-side\n"
                    f'    source: "{a}"\n'
                ),
            ),
        )
        errs = self._run_dm12(root, (a, b))
        self.assertTrue(any("stem mismatch" in e for e in errs), errs)

    def test_side_by_side_wrong_language_suffix_fails(self) -> None:
        root = self.make_root()
        a = "01-system-architecture/alpha.md"
        b = "01-system-architecture/alpha.en.md"
        self._write(
            root,
            a,
            _doc_block(
                canonical="Canonical",
                scope_id="architecture/sbs-lang-mismatch",
                bc_lines=(
                    "  bilingual_counterpart:\n"
                    "    pairing_mode: side-by-side\n"
                    f'    zh-CN: "{b}"\n'
                ),
            ),
        )
        self._write(
            root,
            b,
            _doc_block(
                bc_lines=(
                    "  bilingual_counterpart:\n"
                    "    pairing_mode: side-by-side\n"
                    f'    source: "{a}"\n'
                ),
            ),
        )
        errs = self._run_dm12(root, (a, b))
        self.assertTrue(any("use .zh-CN.md or .md suffix" in e for e in errs), errs)


if __name__ == "__main__":
    unittest.main()
