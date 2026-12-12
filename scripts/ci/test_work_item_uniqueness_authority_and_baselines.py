#!/usr/bin/env python3
"""A-claim authorisation, B-projection ownership, and baseline exemption tests for work-item uniqueness.

Run: python3 scripts/ci/test_work_item_uniqueness_authority_and_baselines.py
"""
from __future__ import annotations

import contextlib
import io
import os
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

_CI_DIR = str(Path(__file__).resolve().parent)
if _CI_DIR not in sys.path:
    sys.path.insert(0, _CI_DIR)

import check_work_item_uniqueness as checker
from check_work_item_uniqueness import a_claim_authorises
from work_item_uniqueness_test_helpers import (
    OTHER_RECORD,
    RECORD,
    REPOSITORY,
    WORKFLOW,
    allocated_projection,
    check_with_authority,
    claimed_record,
    commit_file,
    delete_path,
    git,
    init_repo,
    record,
)


class AClaimBranchAuthorisationTests(unittest.TestCase):
    """A claims use explicit PR identity or exact PR_BOUND event evidence."""

    WORK_ITEM_ID = "AID-2026-279"
    CLAIM_REF_SHA = "1" * 40

    def make_record(
        self,
        *,
        status: str = "CLAIMED",
        pull_request_number: int | None = None,
        source_branch: str | None = "fix/example",
    ) -> dict:
        return {
            "work_item_id": self.WORK_ITEM_ID,
            "status": status,
            "claim": {
                "pull_request_number": pull_request_number,
                "source_branch": source_branch,
            },
        }

    def make_event(
        self,
        *,
        pull_request: int = 42,
        claim_ref_sha: str | None = None,
        event_type: str = "PR_BOUND",
        work_item_id: str | None = None,
    ) -> dict:
        return {
            "event_type": event_type,
            "work_item_id": work_item_id or self.WORK_ITEM_ID,
            "related_pr": pull_request,
            "claim_ref_sha": claim_ref_sha or self.CLAIM_REF_SHA,
        }

    def test_explicit_matching_pr_binding_authorises(self):
        record = self.make_record(pull_request_number=42)

        self.assertTrue(
            a_claim_authorises(
                record,
                42,
                events=None,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )

    def test_unbound_claim_is_not_authorised_by_source_branch_alone(self):
        record = self.make_record(
            pull_request_number=None,
            source_branch="fix/example",
        )

        self.assertFalse(
            a_claim_authorises(
                record,
                42,
                events=None,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )

    def test_exact_pr_bound_event_authorises_unbound_claim(self):
        record = self.make_record(pull_request_number=None)
        events = {
            self.WORK_ITEM_ID: [
                self.make_event(),
            ],
        }

        self.assertTrue(
            a_claim_authorises(
                record,
                42,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )

    def test_event_for_another_pr_does_not_authorise(self):
        record = self.make_record(pull_request_number=None)
        events = {
            self.WORK_ITEM_ID: [
                self.make_event(pull_request=41),
            ],
        }

        self.assertFalse(
            a_claim_authorises(
                record,
                42,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )

    def test_event_for_another_claim_sha_does_not_authorise(self):
        record = self.make_record(pull_request_number=None)
        events = {
            self.WORK_ITEM_ID: [
                self.make_event(claim_ref_sha="2" * 40),
            ],
        }

        self.assertFalse(
            a_claim_authorises(
                record,
                42,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )

    def test_event_for_another_work_item_does_not_authorise(self):
        record = self.make_record(pull_request_number=None)
        events = {
            self.WORK_ITEM_ID: [
                self.make_event(work_item_id="AID-2026-280"),
            ],
        }

        self.assertFalse(
            a_claim_authorises(
                record,
                42,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )

    def test_non_pr_bound_event_does_not_authorise(self):
        record = self.make_record(pull_request_number=None)
        events = {
            self.WORK_ITEM_ID: [
                self.make_event(event_type="RENEWED"),
            ],
        }

        self.assertFalse(
            a_claim_authorises(
                record,
                42,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )

    def test_duplicate_matching_events_are_ambiguous(self):
        record = self.make_record(pull_request_number=None)
        event = self.make_event()
        events = {
            self.WORK_ITEM_ID: [
                event,
                dict(event),
            ],
        }

        self.assertFalse(
            a_claim_authorises(
                record,
                42,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )

    def test_terminal_claim_never_authorises(self):
        for status in ("MERGED", "ABANDONED", "EXPIRED"):
            with self.subTest(status=status):
                record = self.make_record(
                    status=status,
                    pull_request_number=None,
                )
                events = {
                    self.WORK_ITEM_ID: [
                        self.make_event(),
                    ],
                }

                self.assertFalse(
                    a_claim_authorises(
                        record,
                        42,
                        events=events,
                        claim_ref_sha=self.CLAIM_REF_SHA,
                    )
                )

    def test_post_merge_push_preserves_existing_authorisation(self):
        record = self.make_record(
            pull_request_number=None,
            source_branch=None,
        )

        self.assertTrue(
            a_claim_authorises(
                record,
                None,
                events=None,
                claim_ref_sha=None,
            )
        )

    def test_post_merge_push_still_rejects_terminal_claim(self):
        record = self.make_record(
            status="MERGED",
            pull_request_number=None,
            source_branch=None,
        )

        self.assertFalse(
            a_claim_authorises(
                record,
                None,
                events=None,
                claim_ref_sha=None,
            )
        )

class AClaimBranchWorkflowTests(unittest.TestCase):
    """Both uniqueness workflow jobs pass head-ref identity for PR candidates."""

    def test_both_jobs_pass_head_ref_for_pr_and_merge_group(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")

        self.assertIn(
            "PR_HEAD_REF: ${{ github.event.pull_request.head.ref || github.event.merge_group.head_ref }}",
            workflow,
        )
        self.assertIn(
            'BRANCH="${MG_HEAD_REF#refs/heads/}"',
            workflow,
        )

        # document-management and work-item-uniqueness each invoke the
        # checker once for pull_request and once for merge_group.
        self.assertEqual(
            workflow.count('--pull-request-head-ref "$PR_HEAD_REF"'),
            2,
        )
        self.assertEqual(
            workflow.count('--pull-request-head-ref "$BRANCH"'),
            2,
        )
        self.assertEqual(
            workflow.count("--pull-request-head-ref"),
            4,
        )

        # Both required-context jobs independently validate and resolve
        # the PR context before their business steps.
        self.assertEqual(
            workflow.count("python3 scripts/ci/pr_context.py --github-env"),
            2,
        )
        self.assertEqual(
            workflow.count("Self-check PR context resolution"),
            2,
        )

        # The helper must forward optional arguments to the checker.
        self.assertIn(
            '"$@"',
            workflow,
        )

    def test_push_paths_do_not_pass_head_ref(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")

        # Job 1: work-item-uniqueness uses a shell case statement.
        case_dispatches = workflow.split('case "$EVENT_NAME" in')[1:]
        self.assertEqual(len(case_dispatches), 1)

        case_push = case_dispatches[0].split("            push)", 1)
        self.assertEqual(len(case_push), 2)
        case_push_block = case_push[1].split("            *)", 1)[0]

        self.assertNotIn(
            "--pull-request-head-ref",
            case_push_block,
            "work-item-uniqueness push path must not pass --pull-request-head-ref",
        )

        # Job 2: document-management uses an if/elif event dispatch chain.
        if_dispatches = workflow.split(
            'if [ "$EVENT_NAME" = "pull_request" ]; then'
        )[1:]
        self.assertEqual(len(if_dispatches), 1)

        if_dispatch = if_dispatches[0]
        push_branch = if_dispatch.split(
            'elif [ "$EVENT_NAME" = "push" ]; then',
            1,
        )
        self.assertEqual(len(push_branch), 2)

        # Stop at the next event branch or the end of this dispatch block.
        push_block = push_branch[1].split(
            'elif [ "$EVENT_NAME" =',
            1,
        )[0].split("\n          else", 1)[0]

        self.assertNotIn(
            "--pull-request-head-ref",
            push_block,
            "document-management push path must not pass --pull-request-head-ref",
        )


class BProjectionOwnershipTests(unittest.TestCase):
    """Null-bound B projections require exact corresponding A-branch evidence."""

    _UNSET = object()

    def setUp(self):
        from check_work_item_uniqueness import is_own_claim

        self.is_own_claim = is_own_claim
        self.pull_request = 1840
        self.head_ref = "fix/claim-null-pr-authorization"
        self.work_item_id = "AID-2026-491"

        self.b_claim = {
            "work_item_id": self.work_item_id,
            "status": "CLAIMED",
            "repository": REPOSITORY,
            "pull_request": None,
            "reservation": {
                "method": "git-ref",
                "ref": f"refs/heads/aid-claims/{self.work_item_id}",
            },
        }

        self.a_record = {
            "work_item_id": self.work_item_id,
            "status": "CLAIMED",
            "claim": {
                "pull_request_number": None,
                "source_branch": self.head_ref,
            },
        }

    def owns(
        self,
        *,
        claim=_UNSET,
        a_record=_UNSET,
        pull_request=_UNSET,
        repository=_UNSET,
        head_ref=_UNSET,
    ):
        return self.is_own_claim(
            self.b_claim if claim is self._UNSET else claim,
            self.pull_request if pull_request is self._UNSET else pull_request,
            REPOSITORY if repository is self._UNSET else repository,
            self.a_record if a_record is self._UNSET else a_record,
            self.head_ref if head_ref is self._UNSET else head_ref,
        )

    def test_explicit_b_binding_to_current_pr_is_own_without_a_fallback(self):
        claim = {
            **self.b_claim,
            "pull_request": self.pull_request,
        }

        self.assertTrue(
            self.is_own_claim(
                claim,
                self.pull_request,
                REPOSITORY,
                None,
                None,
            )
        )

    def test_explicit_b_binding_to_another_pr_is_not_overridden_by_branch(self):
        claim = {
            **self.b_claim,
            "pull_request": 1818,
        }

        self.assertFalse(self.owns(claim=claim))

    def test_null_bound_projection_with_matching_a_branch_is_own(self):
        self.assertTrue(self.owns())

    def test_null_bound_projection_with_mismatched_a_branch_is_not_own(self):
        a_record = {
            **self.a_record,
            "claim": {
                **self.a_record["claim"],
                "source_branch": "fix/some-other-branch",
            },
        }

        self.assertFalse(self.owns(a_record=a_record))

    def test_null_bound_projection_with_missing_or_empty_a_branch_is_not_own(self):
        for source_branch in (None, ""):
            with self.subTest(source_branch=source_branch):
                a_record = {
                    **self.a_record,
                    "claim": {
                        **self.a_record["claim"],
                        "source_branch": source_branch,
                    },
                }

                self.assertFalse(self.owns(a_record=a_record))

    def test_null_bound_projection_with_manual_a_branch_is_not_own(self):
        a_record = {
            **self.a_record,
            "claim": {
                **self.a_record["claim"],
                "source_branch": "manual",
            },
        }

        self.assertFalse(self.owns(a_record=a_record))

    def test_null_bound_projection_with_non_string_a_branch_is_not_own(self):
        a_record = {
            **self.a_record,
            "claim": {
                **self.a_record["claim"],
                "source_branch": 42,
            },
        }

        self.assertFalse(self.owns(a_record=a_record))

    def test_null_bound_projection_without_a_record_is_not_own(self):
        self.assertFalse(self.owns(a_record=None))

    def test_null_bound_projection_with_wrong_a_record_id_is_not_own(self):
        a_record = {
            **self.a_record,
            "work_item_id": "AID-2026-999",
        }

        self.assertFalse(self.owns(a_record=a_record))

    def test_null_bound_projection_with_terminal_a_record_is_not_own(self):
        a_record = {
            **self.a_record,
            "status": "MERGED",
        }

        self.assertFalse(self.owns(a_record=a_record))

    def test_null_bound_projection_without_a_claim_mapping_is_not_own(self):
        a_record = {
            **self.a_record,
            "claim": None,
        }

        self.assertFalse(self.owns(a_record=a_record))

    def test_null_bound_projection_with_conflicting_a_pr_binding_is_not_own(self):
        a_record = {
            **self.a_record,
            "claim": {
                **self.a_record["claim"],
                "pull_request_number": 1818,
            },
        }

        self.assertFalse(self.owns(a_record=a_record))

    def test_null_bound_projection_with_matching_a_pr_binding_is_own(self):
        a_record = {
            **self.a_record,
            "claim": {
                **self.a_record["claim"],
                "pull_request_number": self.pull_request,
            },
        }

        self.assertTrue(self.owns(a_record=a_record))

    def test_null_bound_projection_with_wrong_reservation_ref_is_not_own(self):
        claim = {
            **self.b_claim,
            "reservation": {
                "method": "git-ref",
                "ref": "refs/heads/work-item-claims",
            },
        }

        self.assertFalse(self.owns(claim=claim))

    def test_null_bound_projection_without_reservation_mapping_is_not_own(self):
        claim = {
            **self.b_claim,
            "reservation": None,
        }

        self.assertFalse(self.owns(claim=claim))

    def test_null_bound_projection_from_another_repository_is_not_own(self):
        self.assertFalse(
            self.owns(repository="another-owner/another-repository")
        )

    def test_null_bound_projection_without_pull_request_identity_is_not_own(self):
        self.assertFalse(self.owns(pull_request=None))

    def test_null_bound_projection_without_head_ref_is_not_own(self):
        for head_ref in (None, ""):
            with self.subTest(head_ref=head_ref):
                self.assertFalse(self.owns(head_ref=head_ref))


class TouchedManifestOwnershipTests(unittest.TestCase):
    """Ownership is required only for touched existing manifests in PR mode."""

    def make_existing(self, repo: Path) -> tuple[str, str]:
        base = commit_file(
            repo, RECORD, record("AID-2026-279"), "existing manifest",
        )
        return base, "AID-2026-279"

    def test_non_owner_pr_cannot_modify_shared_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            base, work_item_id = self.make_existing(repo)
            head = commit_file(
                repo, RECORD, record(work_item_id, "changed"), "modify",
            )
            result, output = check_with_authority(
                repo, base, head,
                a_records={work_item_id: claimed_record(work_item_id, 7)},
                a_claims={work_item_id: "a" * 40},
            )
            self.assertEqual(result, 1, output)
            self.assertIn("WORK_ITEM_MANIFEST_NOT_OWNED", output)

    def test_unclaimed_pr_cannot_modify_legacy_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            base, work_item_id = self.make_existing(repo)
            head = commit_file(
                repo, RECORD, record(work_item_id, "changed"), "modify",
            )
            result, output = check_with_authority(repo, base, head)
            self.assertEqual(result, 1, output)
            self.assertIn("WORK_ITEM_MANIFEST_NOT_OWNED", output)

    def test_non_owner_pr_cannot_delete_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            base, work_item_id = self.make_existing(repo)
            head = delete_path(repo, RECORD, "delete")
            result, output = check_with_authority(
                repo, base, head,
                a_records={work_item_id: claimed_record(work_item_id, 7)},
                a_claims={work_item_id: "a" * 40},
            )
            self.assertEqual(result, 1, output)
            self.assertIn("WORK_ITEM_MANIFEST_NOT_OWNED", output)
            self.assertIn("action=D", output)

    def test_rename_requires_old_owner_and_new_allocation(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            base, old_id = self.make_existing(repo)
            new_id = "AID-2026-280"
            new_path = f"14-ai-development/work-items/{new_id}/manifest.yaml"
            (repo / new_path).parent.mkdir(parents=True, exist_ok=True)
            git(repo, "mv", RECORD, new_path)
            git(repo, "commit", "-m", "rename manifest")
            head = git(repo, "rev-parse", "HEAD")
            sha = "b" * 40
            result, output = check_with_authority(
                repo, base, head,
                a_records={new_id: claimed_record(new_id, 42)},
                a_claims={new_id: sha},
                claims=[allocated_projection(new_id, sha)],
            )
            self.assertEqual(result, 1, output)
            self.assertIn("WORK_ITEM_MANIFEST_NOT_OWNED", output)
            self.assertIn(old_id, output)

    def test_owner_pr_can_modify_its_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            base, work_item_id = self.make_existing(repo)
            head = commit_file(
                repo, RECORD, record(work_item_id, "changed"), "modify",
            )
            result, output = check_with_authority(
                repo, base, head,
                a_records={work_item_id: claimed_record(work_item_id, 42)},
                a_claims={work_item_id: "a" * 40},
            )
            self.assertEqual(result, 0, output)

    def test_owner_pr_can_delete_its_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            base, work_item_id = self.make_existing(repo)
            head = delete_path(repo, RECORD, "delete")
            result, output = check_with_authority(
                repo, base, head,
                a_records={work_item_id: claimed_record(work_item_id, 42)},
                a_claims={work_item_id: "a" * 40},
            )
            self.assertEqual(result, 0, output)

    def test_trusted_write_maintainer_can_make_existing_manifest_maintenance_edit(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            base, work_item_id = self.make_existing(repo)
            head = commit_file(
                repo, RECORD, record(work_item_id, "maintenance"), "maintain",
            )
            result, output = check_with_authority(
                repo, base, head,
                a_records={work_item_id: claimed_record(work_item_id, 7)},
                a_claims={work_item_id: "a" * 40},
                maintenance_authorized=True,
            )
            self.assertEqual(result, 0, output)

    def test_unchanged_manifest_does_not_require_ownership_check(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            base, _ = self.make_existing(repo)
            result, output = check_with_authority(repo, base, base)
            self.assertEqual(result, 0, output)


class OrphanClaimRefBaselineTests(unittest.TestCase):
    """A claim ref that never carried a record is exempt only when pinned."""

    def read_records(
        self, repo: Path, sha: str, baseline: str
    ) -> tuple[dict, list[str]]:
        path = repo / checker.ORPHAN_BASELINE
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(baseline, encoding="utf-8")
        previous = Path.cwd()
        os.chdir(repo)
        try:
            return checker.read_aid_claim_records({"AID-2026-279": sha})
        finally:
            os.chdir(previous)

    def orphan_tip(self, repo: Path) -> str:
        sha = commit_file(repo, "marker.txt", "orphan\n", "orphan tip")
        git(repo, "update-ref", "refs/heads/aid-claims/AID-2026-279", sha)
        return sha

    def test_registered_orphan_ref_is_skipped(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            sha = self.orphan_tip(repo)
            records, problems = self.read_records(
                repo, sha, f"AID-2026-279 {sha}\n"
            )
            self.assertEqual(problems, [])
            self.assertEqual(records, {})

    def test_unregistered_orphan_ref_is_still_invalid(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            sha = self.orphan_tip(repo)
            records, problems = self.read_records(repo, sha, "")
            self.assertEqual(records, {})
            self.assertTrue(
                any("exactly one of records/" in p for p in problems), problems
            )

    def test_orphan_exemption_pinned_to_the_wrong_tip_is_invalid(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            sha = self.orphan_tip(repo)
            records, problems = self.read_records(
                repo, sha, f"AID-2026-279 {'0' * 40}\n"
            )
            self.assertEqual(records, {})
            self.assertTrue(
                any("exactly one of records/" in p for p in problems), problems
            )


    def test_aid_2027_1054_exact_sha_pin_passes_and_wrong_sha_fails_closed(self):
        pinned_sha = "6981b9e68e08f44008cd4b823d2a2f4e0d14cde4"
        baseline = f"AID-2027-1054 {pinned_sha}\n"
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            real_sha = commit_file(repo, "marker.txt", "orphan-1054\n", "orphan 1054")
            git(repo, "update-ref", "refs/heads/aid-claims/AID-2027-1054", real_sha)
            path = repo / checker.ORPHAN_BASELINE
            path.parent.mkdir(parents=True, exist_ok=True)
            previous = Path.cwd()
            os.chdir(repo)
            try:
                # Exact tip SHA pin passes cleanly.
                path.write_text(f"AID-2027-1054 {real_sha}\n", encoding="utf-8")
                records, problems = checker.read_aid_claim_records(
                    {"AID-2027-1054": real_sha}
                )
                self.assertEqual(problems, [])
                self.assertEqual(records, {})

                # Any different tip SHA still fails closed with CLAIM_INVALID.
                path.write_text(baseline, encoding="utf-8")
                self.assertNotEqual(real_sha, pinned_sha)
                records_bad, problems_bad = checker.read_aid_claim_records(
                    {"AID-2027-1054": real_sha}
                )
                self.assertEqual(records_bad, {})
                self.assertTrue(
                    any(
                        "CLAIM_INVALID AID-2027-1054" in p
                        and "exactly one of records/" in p
                        for p in problems_bad
                    ),
                    problems_bad,
                )
            finally:
                os.chdir(previous)



    def test_aid_2027_1066_exact_sha_pin_passes_and_wrong_sha_fails_closed(self):
        pinned_sha = "c72d25639571977d978ce85e9683b10e2ee5b4bd"
        baseline = f"AID-2027-1066 {pinned_sha}\n"
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            real_sha = commit_file(repo, "marker.txt", "orphan-1066\n", "orphan 1066")
            git(repo, "update-ref", "refs/heads/aid-claims/AID-2027-1066", real_sha)
            path = repo / checker.ORPHAN_BASELINE
            path.parent.mkdir(parents=True, exist_ok=True)
            previous = Path.cwd()
            os.chdir(repo)
            try:
                path.write_text(f"AID-2027-1066 {real_sha}\n", encoding="utf-8")
                records, problems = checker.read_aid_claim_records(
                    {"AID-2027-1066": real_sha}
                )
                self.assertEqual(problems, [])
                self.assertEqual(records, {})

                path.write_text(baseline, encoding="utf-8")
                self.assertNotEqual(real_sha, pinned_sha)
                records_bad, problems_bad = checker.read_aid_claim_records(
                    {"AID-2027-1066": real_sha}
                )
                self.assertEqual(records_bad, {})
                self.assertTrue(
                    any(
                        "CLAIM_INVALID AID-2027-1066" in p
                        and "exactly one of records/" in p
                        for p in problems_bad
                    ),
                    problems_bad,
                )
            finally:
                os.chdir(previous)


    def test_production_orphan_baseline_pins_aid_2027_1054_and_1066(self):
        baseline_path = (
            Path(__file__).resolve().parent / "baselines" / "aid-claim-orphan-refs.txt"
        )
        entries = {}
        for raw_line in baseline_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            self.assertEqual(len(parts), 2, f"Malformed baseline entry: {raw_line!r}")
            entries[parts[0]] = parts[1]
        self.assertEqual(
            entries.get("AID-2027-1054"),
            "6981b9e68e08f44008cd4b823d2a2f4e0d14cde4",
        )
        self.assertEqual(
            entries.get("AID-2027-1066"),
            "c72d25639571977d978ce85e9683b10e2ee5b4bd",
        )



class LegacyLowercaseClaimedBaselineTests(unittest.TestCase):
    """Legacy lowercase status: claimed is exempt only when exact SHA is pinned."""

    def read_records(
        self, repo: Path, work_item_id: str, sha: str, baseline: dict[str, str]
    ) -> tuple[dict, list[str]]:
        previous = Path.cwd()
        os.chdir(repo)
        try:
            with unittest.mock.patch.dict(
                checker.LEGACY_LOWERCASE_CLAIMED_BASELINE, baseline, clear=True
            ):
                return checker.read_aid_claim_records({work_item_id: sha})
        finally:
            os.chdir(previous)

    def lowercase_claimed_tip(self, repo: Path, work_item_id: str) -> str:
        record_path = f"scripts/ci/aid-claims/records/{work_item_id}.yaml"
        sha = commit_file(
            repo,
            record_path,
            f"work_item_id: {work_item_id}\nstatus: claimed\npull_request: 17\n",
            "legacy lowercase claimed tip",
        )
        git(repo, "update-ref", f"refs/heads/aid-claims/{work_item_id}", sha)
        return sha

    def test_pinned_lowercase_claimed_ref_is_normalized_and_accepted(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            work_item_id = "AID-2027-201"
            sha = self.lowercase_claimed_tip(repo, work_item_id)
            records, problems = self.read_records(
                repo, work_item_id, sha, {work_item_id: sha}
            )
            self.assertEqual(problems, [])
            self.assertEqual(records[work_item_id]["status"], "CLAIMED")

    def test_wrong_sha_for_lowercase_claimed_ref_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            work_item_id = "AID-2027-201"
            sha = self.lowercase_claimed_tip(repo, work_item_id)
            records, problems = self.read_records(
                repo, work_item_id, sha, {work_item_id: "0" * 40}
            )
            self.assertEqual(records, {})
            self.assertTrue(
                any("unknown status 'claimed'" in p for p in problems), problems
            )

    def test_unregistered_lowercase_claimed_ref_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            work_item_id = "AID-2026-279"
            sha = self.lowercase_claimed_tip(repo, work_item_id)
            records, problems = self.read_records(repo, work_item_id, sha, {})
            self.assertEqual(records, {})
            self.assertTrue(
                any("unknown status 'claimed'" in p for p in problems), problems
            )


    def test_pinned_aid_2027_902_lowercase_claimed_ref_is_accepted(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            work_item_id = "AID-2027-902"
            sha = self.lowercase_claimed_tip(repo, work_item_id)
            records, problems = self.read_records(
                repo, work_item_id, sha, {work_item_id: sha}
            )
            self.assertEqual(problems, [])
            self.assertEqual(records[work_item_id]["status"], "CLAIMED")

    def test_wrong_sha_for_aid_2027_902_lowercase_claimed_ref_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            work_item_id = "AID-2027-902"
            sha = self.lowercase_claimed_tip(repo, work_item_id)
            records, problems = self.read_records(
                repo, work_item_id, sha, {work_item_id: "1" * 40}
            )
            self.assertEqual(records, {})
            self.assertTrue(
                any("unknown status 'claimed'" in p for p in problems), problems
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
