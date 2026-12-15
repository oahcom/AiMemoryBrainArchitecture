#!/usr/bin/env python3
"""Split module from scripts/ci/test_work_item_uniqueness.py."""
from __future__ import annotations

import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

_CI_DIR = str(Path(__file__).resolve().parent)
if _CI_DIR not in sys.path:
    sys.path.insert(0, _CI_DIR)

from work_item_uniqueness_test_support import (  # noqa: E402
    FIRST_PARENT_WINDOW, ITEM, LEDGER, LEGACY, OLD_RULE_FALSE_POSITIVE_IDS, OTHER_ITEM, OTHER_RECORD, RECORD, REPO, REPOSITORY, SCRIPT, WORKFLOW, a_claim_authorises, allocated_projection, check_with_authority, checker, claimed_record, commit_file, delete_path, git, init_repo, invoke, ledger, record, run_checker,
)


class _ClaimLedgerAndWorkflowTestsMixin:

    # Positive case: the id is already owned by the base tip and the candidate
    # adds a second record path for it. The evaluated tree is the merge
    # candidate the workflow checks, so it contains both records.
    def test_merge_candidate_with_two_paths_for_one_id_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))

            base = commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "target owns the id",
            )

            git(repo, "checkout", "-b", "topic")
            commit_file(
                repo,
                OTHER_RECORD,
                record("AID-2026-279"),
                "candidate re-declares it elsewhere",
            )

            git(repo, "checkout", "-")
            git(repo, "merge", "--no-ff", "topic", "-m", "merge candidate")

            candidate = git(repo, "rev-parse", "HEAD")

            result = invoke(repo, base, candidate)

            self.assertViolation(result)
            self.assertIn("duplicate_declarations=1", result.stdout)
            self.assertIn(RECORD, result.stdout)
            self.assertIn(OTHER_RECORD, result.stdout)

    def test_race_replay_rejects_second_candidate_on_fresh_base(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, old_base = init_repo(Path(temp))

            git(repo, "branch", "candidate-a", old_base)
            git(repo, "branch", "candidate-b", old_base)

            git(repo, "checkout", "candidate-a")
            head_a = commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "candidate A",
            )

            git(repo, "checkout", "candidate-b")
            commit_file(
                repo,
                OTHER_RECORD,
                record("AID-2026-279"),
                "candidate B",
            )

            first = invoke(repo, old_base, head_a)
            self.assertPass(first)

            git(repo, "checkout", "-b", "main-after-a", head_a)
            latest = git(repo, "rev-parse", "HEAD")

            git(repo, "merge", "--no-ff", "candidate-b", "-m", "merge candidate B")
            merged = git(repo, "rev-parse", "HEAD")

            fresh_second = invoke(repo, latest, merged)

            self.assertViolation(fresh_second)
            self.assertIn("duplicate_declarations=1", fresh_second.stdout)

    # Positive case: a blocking claim owned by another pull request.
    def test_id_claimed_by_another_pull_request_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))

            base = commit_file(
                repo,
                LEDGER,
                ledger(("AID-2026-279", "CLAIMED", 9999, REPOSITORY)),
                "ledger",
            )

            head = commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "candidate declares a claimed id",
            )

            result = invoke(repo, base, head)

            self.assertViolation(result)
            self.assertIn("is already CLAIMED in the claim ledger", result.stdout)

    # ABANDONED is a permanent tombstone, not a release: the id is never
    # reissued (DUAL-AUTHORITY Q1/Q5).
    def test_abandoned_claim_blocks_forever(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))

            base = commit_file(
                repo,
                LEDGER,
                ledger(("AID-2026-279", "ABANDONED", 9999, REPOSITORY)),
                "ledger",
            )

            head = commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "candidate",
            )

            result = invoke(repo, base, head)

            self.assertViolation(result)
            self.assertIn("ABANDONED", result.stdout)

    def test_own_claim_is_not_a_conflict(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))

            base = commit_file(
                repo,
                LEDGER,
                ledger(("AID-2026-279", "CLAIMED", 42, REPOSITORY)),
                "ledger",
            )

            head = commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "candidate",
            )

            result = invoke(
                repo,
                base,
                head,
                extra=["--pull-request", "42", "--repository", REPOSITORY],
            )

            self.assertPass(result)

    def test_same_pull_request_number_in_another_repository_is_not_exempt(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))

            base = commit_file(
                repo,
                LEDGER,
                ledger(("AID-2026-279", "CLAIMED", 42, REPOSITORY)),
                "ledger",
            )

            head = commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "candidate",
            )

            result = invoke(
                repo,
                base,
                head,
                extra=["--pull-request", "42", "--repository", "other/repo"],
            )

            self.assertViolation(result)

    def test_post_merge_push_skips_ownership_but_keeps_authoritative_projection(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            repo, base = init_repo(root)

            work_item_id = "AID-2026-471"
            pull_request = 42
            prefix = "refs/heads/test-aid-claims/"

            # The candidate introduces one new canonical record.
            head = commit_file(
                repo,
                f"14-ai-development/work-items/{work_item_id}/manifest.yaml",
                record(work_item_id),
                "introduce candidate work item",
            )

            # Construct the actual bare remote consumed by the checker.
            bare = root / "claims.git"
            git(repo, "init", "--bare", str(bare))

            # Build an A-claim commit on an independent repository.
            a_repo = root / "a-claim"
            a_repo.mkdir()
            git(a_repo, "init", "-q")
            git(a_repo, "config", "user.email", "gate-test@example.invalid")
            git(a_repo, "config", "user.name", "Gate Test")

            a_sha = commit_file(
                a_repo,
                f"scripts/ci/aid-claims/records/{work_item_id}.yaml",
                (
                    f"work_item_id: {work_item_id}\n"
                    "status: CLAIMED\n"
                    "claim:\n"
                    f"  pull_request_number: {pull_request}\n"
                ),
                "create A allocation",
            )

            git(a_repo, "remote", "add", "origin", str(bare))
            git(
                a_repo,
                "push",
                "origin",
                f"{a_sha}:{prefix}{work_item_id}",
            )

            # Build the B projection, pointing at the exact A commit.
            ledger_repo = root / "ledger"
            ledger_repo.mkdir()
            git(ledger_repo, "init", "-q")
            git(
                ledger_repo,
                "config",
                "user.email",
                "gate-test@example.invalid",
            )
            git(ledger_repo, "config", "user.name", "Gate Test")

            ledger_content = (
                "schema_version: 1\n"
                "claims:\n"
                f"  - work_item_id: {work_item_id}\n"
                "    status: CLAIMED\n"
                f"    pull_request: {pull_request}\n"
                f"    repository: {REPOSITORY}\n"
                "    reservation:\n"
                f"      ref: {prefix}{work_item_id}\n"
                f"      ref_commit_sha: {a_sha}\n"
            )

            ledger_sha = commit_file(
                ledger_repo,
                LEDGER,
                ledger_content,
                "create B projection",
            )

            git(ledger_repo, "remote", "add", "origin", str(bare))
            git(
                ledger_repo,
                "push",
                "origin",
                f"{ledger_sha}:refs/heads/work-item-claims",
            )

            # Make the authoritative ledger available under the exact
            # remote-tracking ref used by the production workflow.
            git(repo, "remote", "add", "origin", str(bare))
            git(
                repo,
                "fetch",
                "origin",
                "+refs/heads/work-item-claims:"
                "refs/remotes/origin/work-item-claims",
            )

            authoritative_args = [
                "--registry-ref",
                "refs/remotes/origin/work-item-claims",
                "--remote",
                "origin",
                "--aid-claims-prefix",
                prefix,
            ]

            # PUSH: no PR identity, but both authoritative sources remain
            # enabled. This is the invocation shape used after a merge.
            push_result = invoke(
                repo,
                base,
                head,
                extra=authoritative_args,
            )

            self.assertPass(push_result)
            self.assertIn("introduced=1", push_result.stdout)
            self.assertIn("claim_refs=1", push_result.stdout)
            self.assertIn(
                "refs/remotes/origin/work-item-claims",
                push_result.stdout,
            )
            self.assertNotIn(
                "is already CLAIMED in the claim ledger",
                push_result.stdout,
            )

            # Exact PR identity and repository: still authorised.
            own_pr_result = invoke(
                repo,
                base,
                head,
                extra=authoritative_args + [
                    "--pull-request",
                    str(pull_request),
                    "--repository",
                    REPOSITORY,
                ],
            )

            self.assertPass(own_pr_result)

            # Same PR number, wrong repository: must remain rejected.
            foreign_pr_result = invoke(
                repo,
                base,
                head,
                extra=authoritative_args + [
                    "--pull-request",
                    str(pull_request),
                    "--repository",
                    "other/repository",
                ],
            )

            self.assertViolation(foreign_pr_result)
            self.assertIn(
                f"{work_item_id} is already CLAIMED in the claim ledger",
                foreign_pr_result.stdout,
            )

    def test_pull_request_without_repository_is_incomplete(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, base = init_repo(Path(temp))
            head = commit_file(repo, RECORD, record("AID-2026-279"), "item")

            result = invoke(repo, base, head, extra=["--pull-request", "42"])

            self.assertIncomplete(result)
            self.assertIn("requires --repository", result.stdout)

    # The candidate may not supply the ledger that decides its own occupancy.
    def test_candidate_supplied_ledger_is_not_authoritative(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, base = init_repo(Path(temp))

            head = commit_file(
                repo,
                LEDGER,
                ledger(("AID-2026-279", "CLAIMED", 9999, REPOSITORY)),
                "candidate adds a ledger",
            )
            head = commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "candidate record",
            )

            result = invoke(repo, base, head)

            self.assertIncomplete(result)
            self.assertIn("bootstrap requires explicit authorization", result.stdout)

    def test_missing_base_is_incomplete(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            head = git(repo, "rev-parse", "HEAD")

            result = invoke(repo, None, head)

            self.assertIncomplete(result)
            self.assertIn("missing required ref(s): --base", result.stdout)

    # Acceptance row 2: the workflow must fetch the target branch before making
    # its decision, and serialize per candidate. Serializing by target branch
    # let one pending slot replace queued runs, so a stale verdict could
    # outlive the base it was computed against.
    def test_workflow_serializes_by_target_and_fetches_latest_base(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")

        self.assertIn(
            "group: ${{ github.workflow }}-${{ github.event_name }}-${{ "
            "github.event.pull_request.number || github.ref_name }}",
            workflow,
        )
        self.assertIn("cancel-in-progress: ${{ github.event_name == 'pull_request' }}", workflow)

        enforcement_marker = (
            "- name: Enforce work-item uniqueness against the current target base"
        )
        enforcement_position = workflow.index(enforcement_marker)

        run_marker = "run: |"
        run_position = workflow.index(run_marker, enforcement_position)
        run_start = run_position + len(run_marker)

        next_step = workflow.find("\n      - name:", run_start)
        self.assertNotEqual(
            next_step,
            -1,
            "The enforcement step must be followed by another workflow step",
        )

        run_script = workflow[run_start:next_step]

        fetch = (
            'git fetch origin '
            '"+refs/heads/${BASE_REF}:refs/remotes/origin/${BASE_REF}"'
        )
        checker = "scripts/ci/check_work_item_uniqueness.py"

        self.assertIn(fetch, run_script)
        self.assertIn(checker, run_script)
        self.assertIn(
            '--base "refs/remotes/origin/$BASE_REF"',
            run_script,
        )

        # The fetch and decision intentionally share one step. Compare their
        # positions inside that step's target-branch branch, not against the
        # step name: the push branch legitimately has no fetch.
        branch_start = run_script.index(
            'if [ "$EVENT_NAME" = "pull_request" ]; then'
        )
        branch_end = run_script.index("\n          else", branch_start)
        branch = run_script[branch_start:branch_end]

        self.assertIn(fetch, branch)
        self.assertIn(checker, branch)
        self.assertLess(branch.index(fetch), branch.index(checker))

    # Acceptance row 7: the pull_request enforcement command must pass
    # github.sha (the generated merge candidate) to --head, never PR head SHA.
    def test_workflow_checks_github_merge_candidate_not_pr_head(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        enforcement_step = workflow.split("Enforce work-item uniqueness")[1].split(
            "- name:"
        )[0]
        enforcement_run = enforcement_step.split("run: |", 1)[-1]

        self.assertIn("CANDIDATE_SHA: ${{ github.sha }}", enforcement_step)
        self.assertIn('--head "$CANDIDATE_SHA"', enforcement_run)
        self.assertNotIn(
            "CANDIDATE_SHA: ${{ github.event.pull_request.head.sha",
            enforcement_step,
        )
        self.assertNotIn("github.event.pull_request.head.sha", enforcement_run)
        self.assertNotIn('--head "$PR_HEAD_SHA"', enforcement_run)
        self.assertIn("github.event.pull_request.base.ref", enforcement_step)
        # The event payload's base SHA can be stale by the time the job runs.
        # The step may export it for other steps, but the decision itself must
        # diff against the freshly fetched branch ref.
        self.assertNotIn("$PR_BASE", enforcement_run)

        self.assertLess(
            workflow.index("- name: Self-check the gate"),
            workflow.index("- name: Self-test work-item uniqueness gate"),
        )
        self.assertLess(
            workflow.index("- name: Self-test work-item uniqueness gate"),
            workflow.index(
                "- name: Enforce work-item uniqueness against the current target base"
            ),
        )

    # The merge-group path must evaluate the queue's candidate SHA and
    # serialize on the queue's target branch, not on the candidate ref.
    def test_merge_group_uses_head_sha_and_base_ref(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")

        consolidated = (
            REPO / ".github" / "workflows" / "ci-docs-protocol-hygiene.yml"
        ).read_text(encoding="utf-8")
        pr_gate = (
            REPO / ".github" / "workflows" / "pr-gate.yml"
        ).read_text(encoding="utf-8")
        self.assertTrue(
            "  merge_group:\n    types: [checks_requested]" in workflow
            or "  merge_group:\n    types: [checks_requested]" in consolidated
            or "  merge_group:\n    types: [checks_requested]" in pr_gate,
            "merge_group checks_requested trigger must be active in document-management.yml, ci-docs-protocol-hygiene.yml, or pr-gate.yml",
        )
        self.assertIn(
            "MG_BASE: ${{ github.event.merge_group.base_sha }}",
            workflow,
        )
        self.assertIn(
            "MG_HEAD: ${{ github.event.merge_group.head_sha }}",
            workflow,
        )
        self.assertIn(
            '--base "$MG_BASE" \\\n              --head "$MG_HEAD"',
            workflow,
        )
        self.assertIn(
            "EVENT_NAME: ${{ github.event_name }}",
            workflow,
        )
        self.assertNotIn(
            "group: ${{ github.workflow }}-${{ github.ref }}",
            workflow,
        )

    # Acceptance row 7: the checker must evaluate a GitHub-style merge
    # candidate whose first parent is the target base, not merely the PR head.
    def test_merge_candidate_sha_is_checked(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, base = init_repo(Path(temp))

            git(repo, "checkout", "-b", "topic")

            commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "candidate item",
            )

            git(repo, "checkout", "-")
            git(repo, "merge", "--no-ff", "topic", "-m", "merge candidate")

            candidate = git(repo, "rev-parse", "HEAD")

            self.assertEqual(
                git(repo, "rev-parse", f"{candidate}^1"),
                base,
            )

            result = invoke(repo, base, candidate)

            self.assertPass(result)
            self.assertIn(f"head={candidate}", result.stdout)
            self.assertIn("introduced=1", result.stdout)
