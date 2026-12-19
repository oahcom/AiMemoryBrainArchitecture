#!/usr/bin/env python3
"""Workflow contract, authority projection, and history regression tests for work-item uniqueness.

Run: python3 scripts/ci/test_work_item_uniqueness_workflow_and_history.py
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
import unittest
from pathlib import Path

_CI_DIR = str(Path(__file__).resolve().parent)
if _CI_DIR not in sys.path:
    sys.path.insert(0, _CI_DIR)

from work_item_uniqueness_test_helpers import (
    FIRST_PARENT_WINDOW,
    LEDGER,
    LEGACY,
    OLD_RULE_FALSE_POSITIVE_IDS,
    RECORD,
    REPO,
    REPOSITORY,
    SCRIPT,
    WORKFLOW,
    UniquenessAssertionsMixin,
    allocated_projection,
    check_with_authority,
    claimed_record,
    commit_file,
    git,
    init_repo,
    invoke,
    ledger,
    record,
    run_checker,
)


class WorkItemUniquenessWorkflowTests(UniquenessAssertionsMixin, unittest.TestCase):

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
            self.assertTrue("in-tree ledger bootstrap is retired" in result.stdout and "origin/work-item-claims" in result.stdout)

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
        self.assertIn("cancel-in-progress: false", workflow)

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

    # Acceptance row 7: the pull_request enforcement command must use
    # github.sha, which identifies the generated merge candidate. Reverting
    # to github.event.pull_request.head.sha makes this assertion fail.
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


class SharedIdHistoryRegression(unittest.TestCase):
    """Old rule versus new rule on the pinned first-parent window of main.

    The old rule counted a modified or deleted path under a shared id as a
    competing declaration. The new rule must pass those commits and must still
    reject a candidate tree that declares one id twice.
    """

    @classmethod
    def setUpClass(cls):
        missing = [
            sha
            for head, base in FIRST_PARENT_WINDOW
            for sha in (head, base)
            if subprocess.run(
                ["git", "cat-file", "-e", f"{sha}^{{commit}}"],
                cwd=REPO,
                capture_output=True,
            ).returncode
        ]
        if missing:
            raise RuntimeError(
                "the pinned regression window is not present in this clone "
                f"(missing {missing[0]}); CI must fetch full history with "
                "fetch-depth: 0 rather than skip this regression"
            )

        cls.rows = []

        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = [
                (
                    head,
                    base,
                    executor.submit(run_checker, LEGACY, REPO, base, head, echo=False),
                    executor.submit(run_checker, SCRIPT, REPO, base, head, echo=False),
                )
                for head, base in FIRST_PARENT_WINDOW
            ]
            cls.rows = [
                (head, base, old_future.result(), new_future.result())
                for head, base, old_future, new_future in futures
            ]

        print("\ncommit     base       verdict_old  verdict_new  triggering_ids")
        for head, base, old, new in cls.rows:
            ids = [
                line.split(": ", 1)[1].split(" ", 1)[0]
                for line in old.stdout.splitlines()
                if line.startswith("VIOLATION: ")
            ]
            print(
                f"{head[:9]}  {base[:9]}  "
                f"{'VIOLATION' if old.returncode == 1 else 'PASS':<12}"
                f"{'VIOLATION' if new.returncode == 1 else 'PASS':<12}"
                f"{len(ids)} id(s)"
            )
            for work_item_id in ids:
                print(f"    {work_item_id}")

        cls.old_red = {
            head: old
            for head, _, old, _ in cls.rows
            if old.returncode != 0
        }
        cls.new_red = {
            head: new
            for head, _, _, new in cls.rows
            if new.returncode != 0
        }

        print(
            f"[regression] rows={len(cls.rows)} "
            f"old_red={len(cls.old_red)} old_pass={len(cls.rows) - len(cls.old_red)} "
            f"new_red={len(cls.new_red)} new_pass={len(cls.rows) - len(cls.new_red)}"
        )

    def test_old_rule_rejected_exactly_the_pinned_commits(self):
        self.assertEqual(
            set(self.old_red),
            set(OLD_RULE_FALSE_POSITIVE_IDS),
            "the old rule's verdicts on this window changed; re-measure before "
            "trusting the comparison",
        )

    def test_old_rule_false_positives_are_shared_id_changes(self):
        for head, output in self.old_red.items():
            self.assertEqual(
                output.returncode,
                1,
                f"{head}: expected the old rule to reject",
            )
            self.assertIn(
                "modifies or deletes a record the target branch already owns",
                output.stdout,
                f"{head}: expected a shared-id M/D verdict",
            )

    def test_new_rule_passes_every_commit_in_the_window(self):
        self.assertEqual(
            self.new_red,
            {},
            "the new rule rejected a commit: "
            + "; ".join(
                f"{head}: {output.stdout.strip()}"
                for head, output in self.new_red.items()
            ),
        )

    def test_new_rule_reports_no_duplicate_declarations(self):
        for head, _, _, new in self.rows:
            self.assertIn("duplicate_declarations=0", new.stdout)
        self.assertNotIn(
            "VIOLATION",
            "".join(new.stdout for _, _, _, new in self.rows),
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
