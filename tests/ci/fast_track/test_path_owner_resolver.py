"""Unit tests for scripts.ci.fast_track.path_owner_resolver (stdlib unittest)."""

from __future__ import annotations

import unittest

from scripts.ci.fast_track.path_owner_resolver import (
    ChangedFile,
    DIRECTORY_TO_OWNER,
    LAYER_TO_OWNER,
    PathResolutionError,
    resolve_owners_for_changes,
)


class TestPathOwnerResolver(unittest.TestCase):
    def test_l01_layer_matrix_a_through_i(self) -> None:
        self.assertEqual(set(LAYER_TO_OWNER.keys()), set("ABCDEFGHI"))
        for layer in "ABCDEFGHI":
            res = resolve_owners_for_changes([f"{layer}/spec.md"])
            self.assertEqual(res.required_owners, (layer,))
            self.assertEqual(res.required_owner_labels, (f"owner:{layer}",))

    def test_real_aimba_directory_to_owner_mappings(self) -> None:
        expected_cases = [
            ("01-system-architecture/overview.md", ("A",)),
            ("11-roadmap-and-phases/phase1.md", ("A",)),
            ("12-testing-and-acceptance/plan.md", ("A",)),
            ("13-engineering-decisions/adr-001.md", ("A",)),
            ("ARCHITECTURE_ROADMAP.md", ("A",)),
            ("docs/en/ARCHITECTURE_ROADMAP.md", ("A",)),
            ("02-domain-model/entities.md", ("B",)),
            ("07-agent-integration/adapter.md", ("C",)),
            ("03-memory-brain/core.md", ("D",)),
            ("04-memory-compiler/ir.md", ("E",)),
            ("05-memory-runtime/foo.md", ("F",)),
            ("06-memory-context/window.md", ("G",)),
            ("08-bmcp-protocol/spec.md", ("H",)),
            ("docs/zh-CN/00-governance/charter.md", ("I",)),
            ("09-security-governance/policy.md", ("I",)),
            ("10-storage-consistency/wal.md", ("I",)),
            ("14-ai-development/workflow.md", ("I",)),
            (".github/workflows/ci.yml", ("I",)),
            ("scripts/tools/check.py", ("I",)),
            ("tests/unit/sample.py", ("I",)),
            (".governance/rules.md", ("I",)),
        ]
        self.assertIn("05-memory-runtime", DIRECTORY_TO_OWNER)
        for path, expected_owners in expected_cases:
            res = resolve_owners_for_changes([path])
            self.assertEqual(res.required_owners, expected_owners, msg=f"Path: {path}")

    def test_docs_en_and_zh_cn_stripping(self) -> None:
        res_en = resolve_owners_for_changes(["docs/en/B/overview.md"])
        self.assertEqual(res_en.required_owners, ("B",))

        res_zh = resolve_owners_for_changes(["docs/zh-CN/C-memory/design.md"])
        self.assertEqual(res_zh.required_owners, ("C",))
        self.assertEqual(res_zh.required_owner_labels, ("owner:C",))

        res_zh_real = resolve_owners_for_changes(["docs/zh-CN/03-memory-brain/bar.md"])
        self.assertEqual(res_zh_real.required_owners, ("D",))
        self.assertEqual(res_zh_real.required_owner_labels, ("owner:D",))

    def test_high_risk_overlay_forget_fence_auth_adds_d_and_i(self) -> None:
        for keyword in ("Forget", "fence", "Auth"):
            res = resolve_owners_for_changes([f"docs/zh-CN/B/{keyword}_flow.md"])
            self.assertEqual(res.required_owners, ("B", "D", "I"))
            self.assertEqual(
                res.required_owner_labels, ("owner:B", "owner:D", "owner:I")
            )
            self.assertIn("security_forget_fence_auth", res.triggered_overlays)

    def test_high_risk_overlay_fast_track_ratchet_receipt_adds_i(self) -> None:
        for keyword in ("fast-track", "ratchet", "receipt"):
            res = resolve_owners_for_changes([f"E/{keyword}_policy.md"])
            self.assertEqual(res.required_owners, ("E", "I"))
            self.assertIn("governance_fast_track_ratchet_receipt", res.triggered_overlays)

    def test_owner_label_union_adds_without_removing(self) -> None:
        res = resolve_owners_for_changes(
            ["A/core.md"],
            pr_labels=["fast-track", "owner:F", "owner:A"],
        )
        self.assertEqual(res.required_owners, ("A", "F"))
        self.assertEqual(res.required_owner_labels, ("owner:A", "owner:F"))

    def test_invalid_owner_label_fails_closed(self) -> None:
        with self.assertRaises(PathResolutionError):
            resolve_owners_for_changes(["A/core.md"], pr_labels=["owner:Z"])

    def test_rename_dual_path_unions_both_owners(self) -> None:
        res = resolve_owners_for_changes(
            [
                ChangedFile(
                    filename="docs/en/E/moved.md",
                    previous_filename="docs/zh-CN/A/old.md",
                    status="renamed",
                )
            ]
        )
        self.assertEqual(res.required_owners, ("A", "E"))

    def test_rename_escape_from_crates_or_unmapped_fails_closed(self) -> None:
        with self.assertRaises(PathResolutionError):
            resolve_owners_for_changes(
                [
                    {
                        "filename": "A/safe_target.md",
                        "previous_filename": "crates/core/src/lib.rs",
                        "status": "renamed",
                    }
                ]
            )

        with self.assertRaises(PathResolutionError):
            resolve_owners_for_changes(
                [
                    {
                        "filename": "A/safe_target.md",
                        "previous_filename": "unmapped/secret.md",
                        "status": "renamed",
                    }
                ]
            )

    def test_crates_forbidden_fails_closed(self) -> None:
        for bad in ("crates/engine/src/main.rs", "crates/Cargo.toml"):
            with self.assertRaises(PathResolutionError):
                resolve_owners_for_changes([bad])

    def test_unmapped_paths_fail_closed(self) -> None:
        unmapped_cases = [
            "README.md",
            "unknown/file.md",
            "docs/fr/A/spec.md",
            "docs/en/Z/spec.md",
            "docs/en/A",
        ]
        for bad_path in unmapped_cases:
            with self.assertRaises(PathResolutionError, msg=f"Should fail: {bad_path}"):
                resolve_owners_for_changes([bad_path])

    def test_path_traversal_and_empty_set_fail_closed(self) -> None:
        with self.assertRaises(PathResolutionError):
            resolve_owners_for_changes([])

        traversal_cases = [
            "../A/spec.md",
            "A/../crates/lib.rs",
            "/A/spec.md",
            "A\\spec.md",
            "A/spec\x00.md",
            "   ",
        ]
        for bad_path in traversal_cases:
            with self.assertRaises(PathResolutionError, msg=f"Should fail: {bad_path}"):
                resolve_owners_for_changes([bad_path])


if __name__ == "__main__":
    unittest.main()
