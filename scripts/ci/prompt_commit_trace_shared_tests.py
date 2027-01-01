"""Shared prompt-to-commit trace regression tests used by release and main."""
from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path

import yaml

from scripts.ci.check_prompt_commit_trace import (
    audit,
    classify_primary,
    ratchet_violations,
    summarize,
)


class ComparisonBaseTests(unittest.TestCase):
    """A stale branch must not be blamed for fixes main landed after it forked."""

    def _git(self, root, *args):
        import subprocess

        return subprocess.run(
            ["git", "-c", "user.email=test@example.invalid",
             "-c", "user.name=test", *args],
            cwd=root, check=True, stdout=subprocess.PIPE,
        ).stdout.decode().strip()

    def test_live_main_base_misattributes_later_fixes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            work = root / "14-ai-development/work-items/AID-2026-999"
            work.mkdir(parents=True)
            (work / "prompt-v1.md").write_bytes(b"prompt\n")
            (work / "manifest.yaml").write_text(
                yaml.safe_dump({
                    "work_item_id": "AID-2026-999",
                    "implementation": {"status": "DISPATCHED"},
                }, sort_keys=False),
                encoding="utf-8",
            )
            (root / "README.md").write_text("base\n", encoding="utf-8")
            self._git(root, "init", "-q", "-b", "main")
            self._git(root, "add", "-A")
            self._git(root, "commit", "-qm", "B0")
            base = self._git(root, "rev-parse", "HEAD")

            (work / "manifest.yaml").write_text(
                yaml.safe_dump({
                    "work_item_id": "AID-2026-999",
                    "prompt_file": (
                        "14-ai-development/work-items/AID-2026-999/prompt-v1.md"
                    ),
                    "prompt_sha256": hashlib.sha256(b"prompt\n").hexdigest(),
                    "implementation": {"status": "DISPATCHED"},
                }, sort_keys=False),
                encoding="utf-8",
            )
            self._git(root, "add", "-A")
            self._git(root, "commit", "-qm", "M2 fixes the digest")
            main_tip = self._git(root, "rev-parse", "HEAD")

            self._git(root, "checkout", "-q", "-b", "pr", base)
            (root / "README.md").write_text("base\npr\n", encoding="utf-8")
            self._git(root, "add", "-A")
            self._git(root, "commit", "-qm", "P2 unrelated edit")
            head = self._git(root, "rev-parse", "HEAD")

            rows = summarize(audit(root, head, base))
            live = summarize(audit(root, main_tip, main_tip))
            merge_base = summarize(audit(root, base, base))

            # rebuild the snapshot shape ratchet_violations expects
            live_snapshot = {"manifests": {
                row["work_item_id"]: {
                    "primary_status": row["primary_status"],
                    "findings": row["findings"],
                }
                for row in live["manifests"]
            }}
            base_snapshot = {"manifests": {
                row["work_item_id"]: {
                    "primary_status": row["primary_status"],
                    "findings": row["findings"],
                }
                for row in merge_base["manifests"]
            }}
            live_ids = {row["work_item_id"] for row in live["manifests"]}
            base_ids = {row["work_item_id"] for row in merge_base["manifests"]}

            self.assertIn(
                "NEW_FINDINGS:AID-2026-999:digest_absent",
                ratchet_violations(
                    rows,
                    live_snapshot,
                    live_ids,
                    {
                        row["work_item_id"]: row["findings"]
                        for row in live["manifests"]
                    },
                ),
            )
            self.assertEqual(
                ratchet_violations(
                    rows,
                    base_snapshot,
                    base_ids,
                    {
                        row["work_item_id"]: row["findings"]
                        for row in merge_base["manifests"]
                    },
                ),
                [],
            )

    def test_historical_base_snapshot_prevents_stale_baseline_false_findings(self):
        work_ids = ("AID-2026-101", "AID-2026-102")

        stale_findings = ["digest_unpinned", "commit_absent"]
        measured_findings = [
            "digest_unpinned",
            "commit_absent",
            "digest_head_mismatch",
            "digest_pinned_mismatch",
        ]

        stale_committed_baseline = {
            "manifests": {
                work_id: {
                    "primary_status": "NO_TRACE",
                    "findings": stale_findings,
                }
                for work_id in work_ids
            }
        }

        # This is the snapshot produced by the current checker at the
        # historical comparison base, not a newly committed baseline.
        measured_historical_base = {
            "manifests": {
                work_id: {
                    "primary_status": "NO_TRACE",
                    "findings": measured_findings,
                }
                for work_id in work_ids
            }
        }

        historical_head_result = {
            "manifests": [
                {
                    "work_item_id": work_id,
                    "primary_status": "NO_TRACE",
                    "findings": measured_findings,
                }
                for work_id in work_ids
            ]
        }

        base_manifest_ids = set(work_ids)

        # The measured base snapshot carries the same findings, so neither
        # manifest is a new finding.
        self.assertEqual(
            ratchet_violations(
                historical_head_result,
                stale_committed_baseline,
                base_manifest_ids,
                {
                    work_id: measured_findings
                    for work_id in work_ids
                },
            ),
            [],
        )

        # The historical regression must compare against the current
        # checker's measured state at the historical base.
        self.assertEqual(
            ratchet_violations(
                historical_head_result,
                measured_historical_base,
                base_manifest_ids,
                {
                    work_id: measured_findings
                    for work_id in work_ids
                },
            ),
            [],
        )


class HistoricalWorkflowContractTests(unittest.TestCase):
    def test_historical_ratchet_uses_measured_base_snapshot(self):
        workflow = (
            Path(__file__).resolve().parents[2]
            / ".github/workflows/gates.yml"
        )
        content = workflow.read_text(encoding="utf-8")

        marker = (
            "- name: Reproduce the historical "
            "#1453 false-new-manifest failure"
        )
        start = content.index(marker)
        next_step = content.find("\n      - name:", start + len(marker))
        step = content[start:] if next_step == -1 else content[start:next_step]

        self.assertIn(
            '--baseline "$RUNNER_TEMP/historical-base-snapshot.json"',
            step,
        )
        self.assertIn(
            '--base-snapshot "$RUNNER_TEMP/historical-base-snapshot.json"',
            step,
        )
        self.assertNotIn("historical-committed-baseline.json", step)
        self.assertIn(
            'grep -Eq "RATCHET NEW_FINDINGS:AID-2026-10(1|2):"',
            step,
        )




class RatchetBaseSnapshotTests(unittest.TestCase):
    def _run(
        self,
        *,
        old_findings,
        base_findings,
        head_findings,
        old_status="NO_TRACE",
        head_status="NO_TRACE",
    ):
        work_id = "AID-2026-064"
        result = {"manifests": [{
            "work_item_id": work_id,
            "primary_status": head_status,
            "findings": head_findings,
        }]}
        baseline = {"manifests": {work_id: {
            "primary_status": old_status,
            "findings": old_findings,
        }}}
        return ratchet_violations(
            result,
            baseline,
            {work_id},
            {work_id: base_findings},
        )

    def test_finding_already_present_on_base_is_not_new(self):
        violations = self._run(
            old_findings=["digest_unpinned", "commit_absent"],
            base_findings=[
                "digest_unpinned",
                "digest_head_mismatch",
                "digest_pinned_mismatch",
                "commit_absent",
            ],
            head_findings=[
                "digest_unpinned",
                "digest_head_mismatch",
                "digest_pinned_mismatch",
                "commit_absent",
            ],
        )
        self.assertEqual(violations, [])

    def test_finding_absent_from_base_remains_new(self):
        violations = self._run(
            old_findings=["digest_unpinned", "commit_absent"],
            base_findings=["digest_unpinned", "commit_absent"],
            head_findings=[
                "digest_unpinned",
                "commit_absent",
                "commit_unresolvable",
            ],
        )
        self.assertEqual(
            violations,
            ["NEW_FINDINGS:AID-2026-064:commit_unresolvable"],
        )

    def test_severity_regression_remains_red(self):
        violations = self._run(
            old_findings=["digest_not_verified"],
            base_findings=["digest_not_verified"],
            head_findings=["digest_not_verified"],
            old_status="TRACEABLE",
            head_status="DIGEST_UNPINNED",
        )
        self.assertEqual(
            violations,
            ["REGRESSION:AID-2026-064:TRACEABLE->DIGEST_UNPINNED"],
        )

    def test_unpinned_migration_still_suppressed_when_absent_from_base(self):
        violations = self._run(
            old_findings=["digest_not_verified"],
            base_findings=["digest_not_verified"],
            head_findings=["digest_not_verified", "digest_unpinned"],
        )
        self.assertEqual(violations, [])

    def test_unpinned_migration_does_not_hide_other_new_findings(self):
        violations = self._run(
            old_findings=["digest_not_verified"],
            base_findings=["digest_not_verified"],
            head_findings=[
                "digest_not_verified",
                "digest_unpinned",
                "commit_unresolvable",
            ],
        )
        self.assertEqual(
            violations,
            ["NEW_FINDINGS:AID-2026-064:commit_unresolvable"],
        )

    def test_unpinned_is_not_migration_after_prior_pin_failure(self):
        violations = self._run(
            old_findings=[
                "digest_not_verified",
                "digest_pinned_mismatch",
            ],
            base_findings=[
                "digest_not_verified",
                "digest_pinned_mismatch",
            ],
            head_findings=[
                "digest_not_verified",
                "digest_pinned_mismatch",
                "digest_unpinned",
            ],
        )
        self.assertEqual(
            violations,
            ["NEW_FINDINGS:AID-2026-064:digest_unpinned"],
        )


class Wave3NestedPinCompletenessTests(unittest.TestCase):
    def _classify(self, **overrides):
        args = {
            "digest_present": True,
            "implementation_present": True,
            "any_pin": True,
            "pinned_ok": True,
            "unpinned_mismatch": False,
            "commit_reachable": True,
            "all_pinned": True,
            "has_invalid_digest": False,
        }
        args.update(overrides)
        return classify_primary(**args)

    def test_mixed_top_level_pinned_and_nested_unpinned_matching_head(self):
        self.assertEqual(
            self._classify(all_pinned=False),
            "DIGEST_UNPINNED",
        )

    def test_malformed_nested_digest_is_digest_mismatch(self):
        self.assertEqual(
            self._classify(has_invalid_digest=True),
            "DIGEST_MISMATCH",
        )

    def test_missing_nested_digest_is_digest_mismatch(self):
        self.assertEqual(
            self._classify(pinned_ok=False),
            "DIGEST_MISMATCH",
        )

    def test_nested_pinned_bytes_mismatch_is_digest_mismatch(self):
        self.assertEqual(
            self._classify(unpinned_mismatch=True),
            "DIGEST_MISMATCH",
        )

    def test_all_pinned_matching_is_traceable_and_pinned_ok(self):
        self.assertEqual(self._classify(), "TRACEABLE")
