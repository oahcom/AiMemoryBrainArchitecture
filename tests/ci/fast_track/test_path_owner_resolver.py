"""Unit tests for scripts.ci.fast_track.path_owner_resolver (stdlib unittest)."""

from __future__ import annotations

import unittest
import json
from pathlib import Path
from unittest import mock

from scripts.ci.fast_track.path_owner_resolver import (
    ChangedFile,
    DIRECTORY_TO_OWNER,
    LAYER_TO_OWNER,
    PathResolutionError,
    RELEASE_OWNERS_CONFIG_PATH,
    resolve_owners_for_changes,
)


class TestPathOwnerResolver(unittest.TestCase):
    def test_l01_layer_matrix_a_through_i(self) -> None:
        self.assertEqual(set(LAYER_TO_OWNER.keys()), set("ABCDEFGHI"))
        representative = {
            "A": "01-system-architecture/spec.md",
            "B": "02-domain-model/spec.md",
            "C": "07-agent-integration/spec.md",
            "D": "03-memory-brain/spec.md",
            "E": "04-memory-compiler/spec.md",
            "F": "05-memory-runtime/spec.md",
            "G": "06-memory-context/spec.md",
            "H": "08-bmcp-protocol/spec.md",
            "I": "00-governance/spec.md",
        }
        for layer, path in representative.items():
            res = resolve_owners_for_changes([path])
            self.assertEqual(res.required_owners, (layer,))
            self.assertEqual(res.required_owner_labels, (f"owner:{layer}",))

    def test_p1_8_layer_letter_prefix_fallback_removed(self) -> None:
        # No undocumented `<A-I>[-_].*` top-level fallback: only real directories
        # or mapped root files may resolve, everything else fails closed.
        for bad_path in ("A/spec.md", "B/overview.md", "C-memory/design.md", "I/x.md"):
            with self.assertRaises(PathResolutionError, msg=f"Should fail: {bad_path}"):
                resolve_owners_for_changes([bad_path])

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
            ("10-storage-consistency/wal.md", ("D",)),
            ("14-ai-development/workflow.md", ("I",)),
            (".github/workflows/ci.yml", ("A", "I")),
            ("scripts/tools/check.py", ("A", "I")),
            ("tests/unit/sample.py", ("I",)),
            (".governance/rules.md", ("I",)),
            ("trusted-roots/approval-signers.json", ("I",)),
        ]
        self.assertIn("05-memory-runtime", DIRECTORY_TO_OWNER)
        for path, expected_owners in expected_cases:
            res = resolve_owners_for_changes([path])
            self.assertEqual(res.required_owners, expected_owners, msg=f"Path: {path}")

    def test_docs_en_and_zh_cn_stripping(self) -> None:
        res_en = resolve_owners_for_changes(["docs/en/02-domain-model/overview.md"])
        self.assertEqual(res_en.required_owners, ("B",))

        res_zh = resolve_owners_for_changes(["docs/zh-CN/07-agent-integration/design.md"])
        self.assertEqual(res_zh.required_owners, ("C",))
        self.assertEqual(res_zh.required_owner_labels, ("owner:C",))

        res_zh_real = resolve_owners_for_changes(["docs/zh-CN/03-memory-brain/bar.md"])
        self.assertEqual(res_zh_real.required_owners, ("D",))
        self.assertEqual(res_zh_real.required_owner_labels, ("owner:D",))

        # Locale prefixes strip to authoritative directories, never to bare letters.
        with self.assertRaises(PathResolutionError):
            resolve_owners_for_changes(["docs/en/B/overview.md"])

    def test_high_risk_overlay_forget_fence_auth_adds_d_and_i(self) -> None:
        for keyword in ("Forget", "fence", "Auth"):
            res = resolve_owners_for_changes(
                [f"docs/zh-CN/02-domain-model/{keyword}_flow.md"]
            )
            self.assertEqual(res.required_owners, ("B", "D", "I"))
            self.assertEqual(
                res.required_owner_labels, ("owner:B", "owner:D", "owner:I")
            )
            self.assertIn("security_forget_fence_auth", res.triggered_overlays)

    def test_high_risk_overlay_fast_track_ratchet_receipt_adds_i(self) -> None:
        for keyword in ("fast-track", "ratchet", "receipt"):
            res = resolve_owners_for_changes([f"04-memory-compiler/{keyword}_policy.md"])
            self.assertEqual(res.required_owners, ("E", "I"))
            self.assertIn("governance_fast_track_ratchet_receipt", res.triggered_overlays)

    def test_p1_4_session_identity_overlay_adds_i(self) -> None:
        for filename in ("session_identity.md", "session-identity-notes.md"):
            res = resolve_owners_for_changes([f"04-memory-compiler/{filename}"])
            self.assertEqual(res.required_owners, ("E", "I"), msg=filename)
            self.assertIn("governance_fast_track_ratchet_receipt", res.triggered_overlays)

    def test_owner_label_union_adds_without_removing(self) -> None:
        res = resolve_owners_for_changes(
            ["01-system-architecture/core.md"],
            pr_labels=["fast-track", "owner:F", "owner:A"],
        )
        self.assertEqual(res.required_owners, ("A", "F"))
        self.assertEqual(res.required_owner_labels, ("owner:A", "owner:F"))

    def test_invalid_owner_label_fails_closed(self) -> None:
        with self.assertRaises(PathResolutionError):
            resolve_owners_for_changes(
                ["01-system-architecture/core.md"], pr_labels=["owner:Z"]
            )

    def test_rename_dual_path_unions_both_owners(self) -> None:
        res = resolve_owners_for_changes(
            [
                ChangedFile(
                    filename="docs/en/04-memory-compiler/moved.md",
                    previous_filename="docs/zh-CN/01-system-architecture/old.md",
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
                        "filename": "01-system-architecture/safe_target.md",
                        "previous_filename": "crates/core/src/lib.rs",
                        "status": "renamed",
                    }
                ]
            )

        with self.assertRaises(PathResolutionError):
            resolve_owners_for_changes(
                [
                    {
                        "filename": "01-system-architecture/safe_target.md",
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
            "../01-system-architecture/spec.md",
            "01-system-architecture/../crates/lib.rs",
            "/01-system-architecture/spec.md",
            "01-system-architecture\\spec.md",
            "01-system-architecture/spec\x00.md",
            "   ",
        ]
        for bad_path in traversal_cases:
            with self.assertRaises(PathResolutionError, msg=f"Should fail: {bad_path}"):
                resolve_owners_for_changes([bad_path])

    def test_ssot_consistency_with_release_owners_json(self) -> None:
        cfg = json.loads(Path(RELEASE_OWNERS_CONFIG_PATH).read_text(encoding="utf-8"))
        owners_cfg = cfg["owners"]
        self.assertEqual(set(LAYER_TO_OWNER.keys()), set(owners_cfg.keys()))
        for owner_id, entry in owners_cfg.items():
            for prefix in entry["path_prefixes"]:
                if prefix.startswith("crates/"):
                    with self.assertRaises(PathResolutionError):
                        resolve_owners_for_changes([f"{prefix}lib.rs"])
                    continue
                sample_path = f"{prefix.rstrip('/')}/sample_doc.md"
                res = resolve_owners_for_changes([sample_path])
                self.assertIn(
                    owner_id,
                    res.required_owners,
                    msg=f"SSOT mismatch for {sample_path}: expected {owner_id}, got {res.required_owners}",
                )
        # Bilateral keywords from release-owners.json (Owner I) trigger overlay.
        res_kw = resolve_owners_for_changes(["03-memory-brain/retention_policy.md"])
        self.assertEqual(res_kw.required_owners, ("D", "I"))

    def test_r2_p1_5_ci_workflow_and_script_security_overlay_adds_i(self) -> None:
        for ci_path in (
            ".github/workflows/ci.yml",
            "scripts/ci/check_guard.py",
        ):
            res = resolve_owners_for_changes([ci_path])
            self.assertEqual(res.required_owners, ("A", "I"), msg=ci_path)
            self.assertIn("ci_workflow_and_script_security", res.triggered_overlays)

        # tests/ is owned by Owner I per release-owners.json SSOT; tests/ci/* still triggers the CI security overlay.
        res_tests_ci = resolve_owners_for_changes(["tests/ci/test_guard.py"])
        self.assertEqual(res_tests_ci.required_owners, ("I",))
        self.assertIn("ci_workflow_and_script_security", res_tests_ci.triggered_overlays)

        # Non-CI scripts remain Owner A; non-CI tests remain Owner I per release-owners.json SSOT.
        res_scripts = resolve_owners_for_changes(["scripts/tools/check.py"])
        self.assertEqual(res_scripts.required_owners, ("A", "I"))
        res_tests = resolve_owners_for_changes(["tests/unit/sample.py"])
        self.assertEqual(res_tests.required_owners, ("I",))

    def test_r2_p1_5_longest_prefix_matching_supports_distinct_subdirs(self) -> None:
        custom_map = dict(DIRECTORY_TO_OWNER)
        custom_map["scripts/security"] = "I"
        with mock.patch(
            "scripts.ci.fast_track.path_owner_resolver.DIRECTORY_TO_OWNER",
            custom_map,
        ):
            res_sec = resolve_owners_for_changes(["scripts/security/audit.py"])
            self.assertEqual(res_sec.required_owners, ("I",))
            res_tools = resolve_owners_for_changes(["scripts/tools/check.py"])
            self.assertEqual(res_tools.required_owners, ("A", "I"))


if __name__ == "__main__":
    unittest.main()
