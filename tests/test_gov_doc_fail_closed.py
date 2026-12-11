#!/usr/bin/env python3
"""Fail-closed relation forwarding tests for scripts/gov_doc_fail_closed.py.

Verifies that DM-07, DM-11, DM-12, and DM-13 violations reported by
check_scope_and_relations() are all forwarded fail-closed (never silently
dropped) and that compliant groups pass cleanly.
"""
from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from gov_doc_fail_closed import report_group, validate_group  # noqa: E402

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = "00-governance/architecture-document-metadata.schema.yaml"


def _render_doc(
    *,
    canonical_status: str = "Non-Canonical",
    canonical_scope: str | None = None,
    canonical_scope_id: str | None = None,
    canonical_scope_keywords: list[str] | None = None,
    canonical_conflict_status: str = "None",
    canonical_conflict_resolution: dict | None = None,
    bilingual_counterpart: dict | None = None,
    supersedes: list[str] | None = None,
    supersession_reason: str | None = None,
    effective_date: str | None = None,
    title: str = "Fixture Document",
) -> str:
    lines = [
        "---",
        "document_metadata:",
        '  steward: "A — Principal Integration / Architecture Governance"',
        "  domain: architecture",
        "  role: reference",
        "  lifecycle:",
        "    approval:",
        "      decision_status: Draft",
        "    evidence_verification:",
        "      verification_status: Unverified",
        "    usage_status: Active",
        "    modification_status: Modified",
        "    supersession:",
    ]
    if supersedes:
        lines.append("      supersedes:")
        for target in supersedes:
            lines.append(f'        - "{target}"')
    else:
        lines.append("      supersedes: []")
    if supersession_reason is not None:
        lines.append(f'      supersession_reason: "{supersession_reason}"')
    else:
        lines.append("      supersession_reason: null")
    if effective_date is not None:
        lines.append(f'      effective_date: "{effective_date}"')
    else:
        lines.append("      effective_date: null")
    lines.extend([
        "  authority:",
        f"    canonical_status: {canonical_status}",
    ])
    if canonical_scope is not None:
        lines.append(f'    canonical_scope: "{canonical_scope}"')
    if canonical_scope_id is not None:
        lines.append(f'    canonical_scope_id: "{canonical_scope_id}"')
    if canonical_scope_keywords is not None:
        lines.append("    canonical_scope_keywords:")
        for kw in canonical_scope_keywords:
            lines.append(f'      - "{kw}"')
    lines.extend([
        f"    canonical_conflict_status: {canonical_conflict_status}",
        "    normative_status: Informative",
    ])
    if canonical_conflict_resolution is not None:
        lines.append("    canonical_conflict_resolution:")
        for key, value in canonical_conflict_resolution.items():
            if isinstance(value, list):
                lines.append(f"      {key}:")
                for item in value:
                    lines.append(f'        - "{item}"')
            else:
                lines.append(f'      {key}: "{value}"')
    if bilingual_counterpart is not None:
        lines.append("  bilingual_counterpart:")
        for key, value in bilingual_counterpart.items():
            if value is None:
                lines.append(f"    {key}: null")
            else:
                lines.append(f'    {key}: "{value}"')
    lines.extend(["---", "", f"# {title}", ""])
    return "\n".join(lines)


class GovDocFailClosedRelationTests(unittest.TestCase):
    def _make_root(self) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        schema_target = root / SCHEMA_PATH
        schema_target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPOSITORY_ROOT / SCHEMA_PATH, schema_target)
        return root

    def _write(self, root: Path, rel: str, content: str) -> None:
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8", newline="\n")

    def test_compliant_group_passes(self) -> None:
        root = self._make_root()
        src = "01-system-architecture/sample.md"
        en = "docs/en/01-system-architecture/sample.md"
        self._write(
            root,
            src,
            _render_doc(
                canonical_status="Canonical",
                canonical_scope="Sample scope",
                canonical_scope_id="architecture/sample-scope",
                canonical_scope_keywords=["sample"],
                bilingual_counterpart={"source": None, "en": en, "zh-CN": None},
                title="Sample Source",
            ),
        )
        self._write(
            root,
            en,
            _render_doc(
                canonical_status="Non-Canonical",
                canonical_scope="Sample scope",
                canonical_scope_id="architecture/sample-scope",
                canonical_scope_keywords=["sample"],
                bilingual_counterpart={"source": src, "en": None, "zh-CN": None},
                title="Sample Mirror",
            ),
        )
        files = (src, en)
        self.assertEqual(validate_group(root, files), [])
        self.assertEqual(report_group(root, files), 0)

    def test_dm07_duplicate_canonical_scope_fails_closed(self) -> None:
        root = self._make_root()
        doc_a = "01-system-architecture/alpha.md"
        doc_b = "01-system-architecture/beta.md"
        for rel, title in ((doc_a, "Alpha"), (doc_b, "Beta")):
            self._write(
                root,
                rel,
                _render_doc(
                    canonical_status="Canonical",
                    canonical_scope="Shared scope",
                    canonical_scope_id="architecture/shared-scope",
                    canonical_scope_keywords=["shared"],
                    title=title,
                ),
            )
        files = (doc_a, doc_b)
        errors = validate_group(root, files)
        self.assertTrue(
            any(err.startswith("FAIL_CLOSED: DM-07 ") for err in errors),
            errors,
        )
        self.assertEqual(report_group(root, files), 1)

    def test_dm11_resolution_not_matching_unique_canonical_fails_closed(self) -> None:
        root = self._make_root()
        doc_a = "01-system-architecture/res-a.md"
        doc_b = "01-system-architecture/res-b.md"
        self._write(
            root,
            doc_a,
            _render_doc(
                canonical_status="Canonical",
                canonical_scope="Conflict scope",
                canonical_scope_id="architecture/conflict-scope",
                canonical_scope_keywords=["conflict"],
                canonical_conflict_status="Resolved",
                canonical_conflict_resolution={
                    "selected_document": doc_b,
                    "resolution_decision_id": "DEC-FIXTURE-01",
                    "resolved_date": "2026-12-12",
                    "resolution_evidence": ["01-system-architecture/res-a.md"],
                },
                title="Res A",
            ),
        )
        self._write(
            root,
            doc_b,
            _render_doc(
                canonical_status="Non-Canonical",
                canonical_scope="Conflict scope",
                canonical_scope_id="architecture/conflict-scope",
                canonical_scope_keywords=["conflict"],
                canonical_conflict_status="None",
                title="Res B",
            ),
        )
        files = (doc_a, doc_b)
        errors = validate_group(root, files)
        self.assertTrue(
            any(err.startswith("FAIL_CLOSED: DM-11 ") for err in errors),
            errors,
        )
        self.assertEqual(report_group(root, files), 1)

    def test_dm12_counterpart_mismatch_fails_closed(self) -> None:
        root = self._make_root()
        src = "01-system-architecture/src.md"
        other = "01-system-architecture/other.md"
        en = "docs/en/01-system-architecture/src.md"
        self._write(
            root,
            src,
            _render_doc(
                bilingual_counterpart={"source": src, "en": en, "zh-CN": None},
                title="Src",
            ),
        )
        self._write(root, other, _render_doc(title="Other"))
        self._write(
            root,
            en,
            _render_doc(
                bilingual_counterpart={"source": other, "en": None, "zh-CN": None},
                title="Wrong Source Mirror",
            ),
        )
        files = (src, other, en)
        errors = validate_group(root, files)
        self.assertTrue(
            any(err.startswith("FAIL_CLOSED: DM-12 ") for err in errors),
            errors,
        )
        self.assertEqual(report_group(root, files), 1)

    def test_dm13_supersession_cycle_and_missing_target_fails_closed(self) -> None:
        root = self._make_root()
        doc_a = "01-system-architecture/cyc-a.md"
        doc_b = "01-system-architecture/cyc-b.md"
        self._write(
            root,
            doc_a,
            _render_doc(
                supersedes=[doc_b],
                supersession_reason="Fixture cycle A -> B",
                effective_date="2026-12-12",
                title="Cycle A",
            ),
        )
        self._write(
            root,
            doc_b,
            _render_doc(
                supersedes=[doc_a],
                supersession_reason="Fixture cycle B -> A",
                effective_date="2026-12-12",
                title="Cycle B",
            ),
        )
        cycle_errors = validate_group(root, (doc_a, doc_b))
        self.assertTrue(
            any("DM-13 supersession cycle:" in err and err.startswith("FAIL_CLOSED: ") for err in cycle_errors),
            cycle_errors,
        )
        self.assertEqual(report_group(root, (doc_a, doc_b)), 1)

        doc_missing = "01-system-architecture/dangling.md"
        self._write(
            root,
            doc_missing,
            _render_doc(
                supersedes=["01-system-architecture/does-not-exist.md"],
                supersession_reason="Fixture dangling supersession target",
                effective_date="2026-12-12",
                title="Dangling",
            ),
        )
        missing_errors = validate_group(root, (doc_missing,))
        self.assertTrue(
            any("DM-13 " in err and err.startswith("FAIL_CLOSED: ") for err in missing_errors),
            missing_errors,
        )
        self.assertEqual(report_group(root, (doc_missing,)), 1)


if __name__ == "__main__":
    unittest.main()
