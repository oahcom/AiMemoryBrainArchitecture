"""Tests for the create-only claim tool, the claim checker and the workflow."""
from __future__ import annotations

import base64
import contextlib
import hashlib
import http.client
import io
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import check_work_item_claims as checker  # noqa: E402
import claim_work_item_id as claim_tool  # noqa: E402
from claim_work_item_id_test_fixtures import (  # noqa: E402
    CountingApi,
    FakeApi,
    GitFixture,
    REPO_ROOT,
    WORKFLOW,
    manifest,
    quarantine_for,
    record_for,
    stage0_manifest,
)

class TreeOccupancyTests(unittest.TestCase):
    """p77: the id must be absent from the authoritative tree, not just unref'd."""

    def setUp(self):
        self.fixture = GitFixture()
        self.fixture.write("README.md", "base\n")
        self.base = self.fixture.commit("base")

    def tearDown(self):
        self.fixture.close()

    def request(self, api, work_item_id="AID-2026-382", **overrides):
        kwargs = dict(
            work_item_id=work_item_id,
            manifest_path=f"14-ai-development/work-items/{work_item_id}/manifest.yaml",
            issue_number=1532,
            source_branch="work/x",
            expires_days=14,
            base_ref="main",
        )
        kwargs.update(overrides)
        return claim_tool.claim(api, **kwargs)

    def check(self, head, **overrides):
        kwargs = dict(
            base_ref=self.base,
            head_ref=head,
            remote=self.fixture.path,
            pull_request=None,
            verify_all=False,
            repo=self.fixture.path,
        )
        kwargs.update(overrides)
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = checker.check(**kwargs)
        return code, buffer.getvalue()

    # ---- writer -------------------------------------------------------

    def test_claim_rejected_when_manifest_exists_in_base_tree(self):
        """Regression for the real AID-2026-382 accident."""
        api = FakeApi(
            {"refs/heads/main": "base"},
            tree={
                "14-ai-development/work-items/AID-2026-382/manifest.yaml":
                    "work_item_id: AID-2026-382\ntitle: t\n",
                "14-ai-development/work-items/INDEX.md":
                    "| [AID-2026-382](AID-2026-382/manifest.yaml) | t |\n",
            },
        )
        code, report = self.request(api, nonce="4" * 32)
        self.assertEqual(code, 4)
        self.assertEqual(report["result"], "ID_ALREADY_PRESENT_IN_BASE_TREE")
        self.assertIn("ID_ALREADY_PRESENT_IN_BASE_TREE", report["reason"])
        self.assertEqual(api.create_calls, [])
        self.assertEqual(api.deleted, [])
        self.assertNotIn("refs/heads/aid-claims/AID-2026-382", api.refs)

    def test_claim_rejected_when_index_already_registers_id(self):
        api = FakeApi(
            {"refs/heads/main": "base"},
            tree={
                "14-ai-development/work-items/INDEX.md":
                    "| [AID-2026-382](AID-2026-382/manifest.yaml) | t |\n",
            },
        )
        code, report = self.request(api, nonce="5" * 32)
        self.assertEqual(code, 4)
        self.assertIn("INDEX.md", report["reason"])
        self.assertEqual(api.create_calls, [])

    def test_claim_rejected_when_manifest_declares_id_under_wrong_directory(self):
        api = FakeApi(
            {"refs/heads/main": "base"},
            tree={
                "14-ai-development/work-items/AID-2026-999/manifest.yaml":
                    "work_item_id: AID-2026-382\ntitle: t\n",
            },
        )
        code, report = self.request(api, nonce="6" * 32)
        self.assertEqual(code, 4)
        self.assertIn("AID-2026-999", report["reason"])
        self.assertEqual(api.create_calls, [])

    def test_claim_rejected_when_tree_response_is_truncated(self):
        api = FakeApi({"refs/heads/main": "base"}, truncated=True)
        with self.assertRaises(claim_tool.ApiError):
            self.request(api, nonce="7" * 32)
        self.assertEqual(api.create_calls, [])

    # ---- checker ------------------------------------------------------

    def test_claim_for_existing_base_manifest_is_history_when_merged(self):
        """Regression: base owns the id, a claim exists, the PR registers it.

        Rewritten on 2026-12-01. This test used to assert CLAIM_TREE_MISMATCH
        for any claim whose id was already on the base tree. The claim refs are
        protected against deletion (ruleset 28372909), so a ref whose pull
        request has merged can never be removed and made every later pull
        request that touched the same work item fail. The claim is now history
        when its pull request merged, and a contest only when it is still held.
        """
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-382/manifest.yaml",
            manifest("AID-2026-382"),
        )
        base = self.fixture.commit("base owns 382")
        self.fixture.claim(
            "AID-2026-382",
            record_for("AID-2026-382", claim={"pull_request_number": 42}),
        )
        self.fixture.write(
            "14-ai-development/work-items/INDEX.md",
            "| [AID-2026-382](AID-2026-382/manifest.yaml) | t |\n",
        )
        head = self.fixture.commit("register 382 again")
        code, output = self.check(
            head, base_ref=base, pull_request=43, pr_states={42: "MERGED"}
        )
        self.assertEqual(code, 0, output)
        self.assertNotIn("CLAIM_TREE_MISMATCH", output)

    def test_updating_existing_claimed_manifest_does_not_trigger_tree_mismatch(self):
        """Maintaining a manifest whose id the base tree already owns is not a claim.

        Since #1889 the checker needs a readable merge state for a claim on a
        base-tree id, so the fixture carries one: merged is history, not a
        contest. Every assertion below is unchanged.
        """
        aid = "AID-2026-382"
        self.fixture.write(
            f"14-ai-development/work-items/{aid}/manifest.yaml",
            manifest(aid),
        )
        base = self.fixture.commit("base owns the id")
        self.fixture.claim(aid, record_for(aid, claim={"pull_request_number": 42}))
        self.fixture.write(
            f"14-ai-development/work-items/{aid}/manifest.yaml",
            manifest(aid) + "carrier:\n  merge_method: merge_commit\n",
        )
        head = self.fixture.commit("update carrier")
        code, output = self.check(
            head, base_ref=base, pull_request=43, pr_states={42: "MERGED"}
        )
        self.assertEqual(code, 0, output)
        self.assertNotIn("CLAIM_TREE_MISMATCH", output)

    def test_index_adding_existing_claimed_id_still_triggers_tree_mismatch(self):
        aid = "AID-2026-382"
        self.fixture.write(
            f"14-ai-development/work-items/{aid}/manifest.yaml",
            manifest(aid),
        )
        base = self.fixture.commit("base owns the id")
        self.fixture.claim(aid, record_for(aid, claim={"pull_request_number": 41}))
        self.fixture.write(
            "14-ai-development/work-items/INDEX.md",
            f"| [{aid}]({aid}/manifest.yaml) | t |\n",
        )
        head = self.fixture.commit("register the id again")
        code, output = self.check(
            head, base_ref=base, pull_request=42, pr_states={41: "OPEN"}
        )
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_TREE_MISMATCH", output)

    def test_adding_duplicate_manifest_for_existing_claimed_id_triggers_mismatch(self):
        aid = "AID-2026-382"
        self.fixture.write(
            f"14-ai-development/work-items/{aid}/manifest.yaml",
            manifest(aid),
        )
        base = self.fixture.commit("base owns the id")
        self.fixture.claim(aid, record_for(aid, claim={"pull_request_number": 41}))
        self.fixture.write(
            f"14-ai-development/work-items/{aid}/manifest.yml",
            manifest(aid),
        )
        head = self.fixture.commit("duplicate manifest")
        code, output = self.check(
            head, base_ref=base, pull_request=42, pr_states={41: "OPEN"}
        )
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_TREE_MISMATCH", output)

    def test_checker_rejects_claim_without_candidate_manifest(self):
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-381/manifest.yaml",
            manifest("AID-2026-381"),
        )
        base = self.fixture.commit("base owns 381")
        self.fixture.claim("AID-2026-381", record_for("AID-2026-381"))
        os.remove(
            os.path.join(
                self.fixture.path,
                "14-ai-development/work-items/AID-2026-381/manifest.yaml",
            )
        )
        head = self.fixture.commit("delete 381 manifest")
        code, output = self.check(head, base_ref=base)
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_TREE_MISMATCH", output)

    def test_checker_rejects_manifest_without_claim(self):
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-381/manifest.yaml",
            manifest("AID-2026-381"),
        )
        head = self.fixture.commit("add 381 without claim")
        code, output = self.check(head)
        self.assertEqual(code, 1, output)
        self.assertIn("UNCLAIMED_ID", output)

    def test_checker_rejects_manifest_directory_id_mismatch(self):
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-999/manifest.yaml",
            manifest("AID-2026-381"),
        )
        head = self.fixture.commit("wrong directory")
        code, output = self.check(head)
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_TREE_MISMATCH", output)

    def test_checker_rejects_claim_target_path_mismatch(self):
        self.fixture.claim(
            "AID-2026-381",
            record_for(
                "AID-2026-381",
                target={
                    "manifest_path":
                        "14-ai-development/work-items/AID-2026-999/manifest.yaml"
                },
            ),
        )
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-381/manifest.yaml",
            manifest("AID-2026-381"),
        )
        head = self.fixture.commit("add 381")
        code, output = self.check(head)
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_TREE_MISMATCH", output)

    def test_checker_ignores_base_edits_to_an_untouched_manifest(self):
        """A stale branch must not look like it reverted main's own edits."""
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-381/manifest.yaml",
            manifest("AID-2026-381"),
        )
        fork = self.fixture.commit("base owns 381")
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-381/manifest.yaml",
            manifest("AID-2026-381") + "note: edited on main after the fork\n",
        )
        self.fixture.commit("main edits 381 after the fork")
        self.fixture.git("checkout", "-q", "-b", "topic", fork)
        self.fixture.claim("AID-2026-382", record_for("AID-2026-382"))
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-382/manifest.yaml",
            manifest("AID-2026-382"),
        )
        head = self.fixture.commit("add 382 on a stale branch")
        code, output = self.check(head, base_ref="main")
        self.assertEqual(code, 0, output)
        self.assertIn("PASS", output)

    def test_checker_ignores_manifests_inherited_from_base(self):
        """A merged-in base manifest is not this change's registration."""
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-381/manifest.yaml",
            manifest("AID-2026-381"),
        )
        fork = self.fixture.commit("fork")
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-382/manifest.yaml",
            manifest("AID-2026-382"),
        )
        self.fixture.write(
            "14-ai-development/work-items/INDEX.md",
            "| [AID-2026-382](AID-2026-382/manifest.yaml) | t |\n",
        )
        self.fixture.commit("main registers 382 after the fork")
        self.fixture.git("checkout", "-q", "-b", "topic", fork)
        self.fixture.claim("AID-2026-383", record_for("AID-2026-383"))
        # The branch carries main's files unchanged, as a merge would.
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-382/manifest.yaml",
            manifest("AID-2026-382"),
        )
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-383/manifest.yaml",
            manifest("AID-2026-383"),
        )
        self.fixture.write(
            "14-ai-development/work-items/INDEX.md",
            "| [AID-2026-382](AID-2026-382/manifest.yaml) | t |\n"
            "| [AID-2026-383](AID-2026-383/manifest.yaml) | t |\n",
        )
        head = self.fixture.commit("add 383")
        code, output = self.check(head, base_ref="main")
        self.assertEqual(code, 0, output)
        self.assertIn("PASS", output)

    def test_checker_accepts_one_new_manifest_with_matching_claim(self):
        self.fixture.claim("AID-2026-381", record_for("AID-2026-381"))
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-381/manifest.yaml",
            manifest("AID-2026-381"),
        )
        head = self.fixture.commit("add 381 with claim")
        code, output = self.check(head)
        self.assertEqual(code, 0, output)
        self.assertIn("PASS", output)

    def test_legacy_aid_only_manifest_can_be_updated(self):
        path = "14-ai-development/work-items/AID-2026-381/manifest.yaml"
        self.fixture.write(path, "aid: AID-2026-381\ntitle: before\n")
        self.base = self.fixture.commit("legacy aid-only base")

        self.fixture.write(path, "aid: AID-2026-381\ntitle: after\n")
        head = self.fixture.commit("update legacy manifest")

        code, output = self.check(head)
        self.assertEqual(code, 0, output)
        self.assertNotIn("declares None", output)

    def test_legacy_aid_only_manifest_with_matching_directory_has_no_mismatch(self):
        path = "14-ai-development/work-items/AID-2026-381/manifest.yaml"
        self.fixture.write(path, "aid: AID-2026-381\ntitle: t\n")
        self.base = self.fixture.commit("legacy aid-only manifest on base")

        self.fixture.write(path, "aid: AID-2026-381\ntitle: t2\n")
        head = self.fixture.commit("edit legacy aid-only manifest")
        code, output = self.check(head)
        self.assertEqual(code, 0, output)
        self.assertNotIn("CLAIM_TREE_MISMATCH", output)

    def test_matching_work_item_id_and_aid_are_accepted(self):
        path = "14-ai-development/work-items/AID-2026-381/manifest.yaml"
        self.fixture.write(
            path, "work_item_id: AID-2026-381\naid: AID-2026-381\ntitle: t\n"
        )
        self.base = self.fixture.commit("matching identity fields on base")

        self.fixture.write(
            path, "work_item_id: AID-2026-381\naid: AID-2026-381\ntitle: t2\n"
        )
        head = self.fixture.commit("edit matching identity fields")
        code, output = self.check(head)
        self.assertEqual(code, 0, output)
        self.assertNotIn("CLAIM_TREE_MISMATCH", output)

    def test_conflicting_work_item_id_and_aid_are_rejected(self):
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-381/manifest.yaml",
            "work_item_id: AID-2026-381\naid: AID-2026-382\ntitle: t\n",
        )
        head = self.fixture.commit("conflicting identity fields")
        code, output = self.check(head)
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_TREE_MISMATCH", output)
        self.assertIn("identity conflict", output)

    def test_manifest_without_both_identity_fields_is_rejected(self):
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-381/manifest.yaml",
            "title: t\n",
        )
        head = self.fixture.commit("manifest without identity")
        code, output = self.check(head)
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_TREE_MISMATCH", output)

    def test_new_legacy_aid_only_id_still_requires_claim(self):
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-381/manifest.yaml",
            "aid: AID-2026-381\ntitle: t\n",
        )
        head = self.fixture.commit("new legacy aid-only manifest")
        code, output = self.check(head)
        self.assertEqual(code, 1, output)
        self.assertIn("UNCLAIMED_ID", output)


    def test_stage0_proposed_id_is_accepted_without_tree_mismatch(self):
        path = "14-ai-development/work-items/AID-2026-381/manifest.yaml"
        self.fixture.write(path, stage0_manifest("AID-2026-381"))
        self.base = self.fixture.commit("stage0 registration base")

        self.fixture.write(
            path,
            stage0_manifest("AID-2026-381").replace(
                'registration_status: "PENDING_COORDINATOR_REGISTRATION"',
                'registration_status: "UPDATED_REGISTRATION"',
            ),
        )
        head = self.fixture.commit("update stage0 registration")

        code, output = self.check(head)
        self.assertEqual(code, 0, output)
        # The change holds no claim ref, so nothing was verified: the verdict
        # must not read as a PASS. What this fixture proves is the absence of a
        # tree mismatch, which is asserted directly.
        self.assertNotIn("VIOLATION", output)
        self.assertNotIn("CLAIM_TREE_MISMATCH", output)

    def test_stage0_missing_proposed_id_is_rejected(self):
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-381/manifest.yaml",
            """manifest_version: "1.0"
record_type: "STAGE_0_WORK_ITEM_REGISTRATION"
registration_stage: "STAGE_0"
registration_status: "PENDING_COORDINATOR_REGISTRATION"
work_item:
  title: "Missing proposed identity"
""",
        )
        head = self.fixture.commit("stage0 registration without proposed id")

        code, output = self.check(head)
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_TREE_MISMATCH", output)
        self.assertIn("None", output)

    def test_stage0_invalid_proposed_id_is_rejected(self):
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-381/manifest.yaml",
            stage0_manifest("NOT-A-VALID-AID"),
        )
        head = self.fixture.commit("stage0 registration with invalid proposed id")

        code, output = self.check(head)
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_TREE_MISMATCH", output)
        self.assertIn("NOT-A-VALID-AID", output)

    def test_ordinary_manifest_does_not_fall_back_to_nested_proposed_id(self):
        path = "14-ai-development/work-items/AID-2026-381/manifest.yaml"
        self.fixture.write(
            path,
            """work_item_id: AID-2026-381
aid: AID-2026-381
title: Ordinary manifest
work_item:
  proposed_id: AID-2026-382
""",
        )
        self.base = self.fixture.commit("ordinary flat identity base")

        self.fixture.write(
            path,
            """work_item_id: AID-2026-381
aid: AID-2026-381
title: Updated ordinary manifest
work_item:
  proposed_id: AID-2026-382
""",
        )
        head = self.fixture.commit("update ordinary flat identity")

        code, output = self.check(head)
        self.assertEqual(code, 0, output)
        # No claim ref: nothing was verified, so no PASS may be printed.
        self.assertNotIn("VIOLATION", output)
        self.assertNotIn("CLAIM_TREE_MISMATCH", output)

    def test_stage0_top_level_identity_ignores_unapproved_nested_identity(self):
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-381/manifest.yaml",
            """work_item_id: AID-2026-381
record_type: "STAGE_0_WORK_ITEM_REGISTRATION"
work_item:
  proposed_id: AID-2026-382
  title: Unapproved nested identity candidate
""",
        )
        head = self.fixture.commit("stage0 unapproved nested identity")

        code, output = self.check(head)
        self.assertEqual(code, 0, output)
        self.assertIn("PASS", output)
        self.assertNotIn("CLAIM_TREE_MISMATCH", output)
        self.assertNotIn("INCOMPLETE", output)

    def test_stage0_approved_proposed_id_conflicting_with_top_level_is_rejected(self):
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-381/manifest.yaml",
            """work_item_id: AID-2026-381
record_type: "STAGE_0_WORK_ITEM_REGISTRATION"
work_item:
  proposed_id: AID-2026-382
  identifier_status: coordinator_verified_unique_see_identifier_evidence
  title: Approved but conflicting nested identity
""",
        )
        head = self.fixture.commit("stage0 approved conflicting identity fields")

        code, output = self.check(head)
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_TREE_MISMATCH", output)
        self.assertIn("AID-2026-381", output)
        self.assertIn("AID-2026-382", output)

    def test_stage0_aid_2026_025_date_only_change_has_no_tree_mismatch(self):
        path = (
            "14-ai-development/work-items/AID-2026-025/manifest.yaml"
        )
        original = """manifest_version: "1.0"
record_type: "STAGE_0_WORK_ITEM_REGISTRATION"
registration_stage: "STAGE_0"
registration_status: "PENDING_COORDINATOR_REGISTRATION"

work_item:
  proposed_id: "AID-2026-025"
  identifier_status: "coordinator_verified_unique_see_identifier_evidence"
  title: "REQ-08 Identity and Security Contract Before Portable Memory Exchange"
  requirement_id: "REQ-08"
  requirement_issue: "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/348"
  related_requirements:
    - id: "REQ-07"
      issue: "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/347"
    - id: "REQ-09"
      issue: "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/349"
  coordination_issue: "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/345"
  work_class: "ARCHITECTURE_DESIGN"
  risk_level: "R3_SECURITY_AND_PROTOCOL"
  priority: "PENDING_AUTHORITY_DECISION"

repository:
  name: "oahcom/AiMemoryBrainArchitecture"
  url: "https://github.com/oahcom/AiMemoryBrainArchitecture"
  baseline_branch: "main"
  baseline_commit: "c970c4a61b623c1f127624f60666b0a27e7e0594"
  known_architecture_invariants: "33b037318e459ebb73bea33b3186f31a41d5dcfe"
"""
        self.fixture.write(path, original)
        self.base = self.fixture.commit("AID-2026-025 Stage 0 base")

        updated = original.replace(
            '\nrepository:\n',
            '\ndate: "2026-11-20"\nrepository:\n',
            1,
        )
        self.fixture.write(path, updated)
        head = self.fixture.commit("insert date into AID-2026-025")

        code, output = self.check(head)
        self.assertEqual(code, 0, output)
        # No claim ref: nothing was verified, so no PASS may be printed.
        self.assertNotIn("VIOLATION", output)
        self.assertNotIn("CLAIM_TREE_MISMATCH", output)

    def test_stage0_missing_identifier_status_fails_incomplete(self):
        work_item_id = "AID-2026-422"
        path = (
            "14-ai-development/work-items/"
            f"{work_item_id}/manifest.yaml"
        )
        self.fixture.write(
            path,
            stage0_manifest(work_item_id, identifier_status=None),
        )
        head = self.fixture.commit("stage0 without identifier status")

        code, output = self.check(head)

        self.assertEqual(code, 2, output)
        self.assertIn("WORK ITEM ID CLAIM: INCOMPLETE", output)
        self.assertIn("identifier_status", output)
        self.assertNotIn("CLAIM_TREE_MISMATCH", output)

    def test_stage0_wrong_identifier_status_fails_incomplete(self):
        work_item_id = "AID-2026-422"
        path = (
            "14-ai-development/work-items/"
            f"{work_item_id}/manifest.yaml"
        )
        self.fixture.write(
            path,
            stage0_manifest(
                work_item_id,
                identifier_status="unverified",
            ),
        )
        head = self.fixture.commit("stage0 with unverified identifier status")

        code, output = self.check(head)

        self.assertEqual(code, 2, output)
        self.assertIn("WORK ITEM ID CLAIM: INCOMPLETE", output)
        self.assertIn("identifier_status", output)
        self.assertNotIn("CLAIM_TREE_MISMATCH", output)

    def test_stage0_top_level_identity_ignores_unapproved_nested_identity(self):
        work_item_id = "AID-2026-422"
        path = (
            "14-ai-development/work-items/"
            f"{work_item_id}/manifest.yaml"
        )
        content = (
            f"work_item_id: {work_item_id}\n"
            + stage0_manifest(
                "AID-2026-999",
                identifier_status="unverified",
            )
        )
        self.fixture.claim(work_item_id, record_for(work_item_id))
        self.fixture.write(path, content)
        head = self.fixture.commit(
            "stage0 top-level identity with unapproved nested declaration"
        )

        code, output = self.check(head)

        self.assertEqual(code, 0, output)
        self.assertIn("PASS", output)
        self.assertNotIn("CLAIM_TREE_MISMATCH", output)
        self.assertNotIn("INCOMPLETE", output)

    def test_stage0_approved_nested_invalid_id_is_rejected(self):
        work_item_id = "AID-2026-422"
        path = (
            "14-ai-development/work-items/"
            f"{work_item_id}/manifest.yaml"
        )
        self.fixture.write(
            path,
            stage0_manifest(
                "NOT-AN-AID",
                identifier_status=(
                    "coordinator_verified_unique_see_identifier_evidence"
                ),
            ),
        )
        head = self.fixture.commit(
            "stage0 with approved but invalid proposed identity"
        )

        code, output = self.check(head)

        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_TREE_MISMATCH", output)
        self.assertIn("NOT-AN-AID", output)
        self.assertNotIn("WORK ITEM ID CLAIM: INCOMPLETE", output)

