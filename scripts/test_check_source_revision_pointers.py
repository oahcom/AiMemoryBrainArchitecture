#!/usr/bin/env python3
"""Self-check for scripts/check_source_revision_pointers.py.

Two defects are pinned here, both invisible from the exit code alone before
the fix:

  * a document with two `Source revision` records had every record compared
    against the first `Source:` link, so the second pointer was verified
    against -- and blamed on -- the first pointer's file;
  * a pointer whose value is not a 40-character blob (`main`, `HEAD`, a tag)
    was printed as NON_BLOB_REFERENCE and left out of BAD, so the scan exited
    0 while a pointer that resolves to nothing stayed live.

Fixtures are throwaway git repositories under the system temporary directory;
no network, no third-party packages.

    python3 scripts/test_check_source_revision_pointers.py
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("check_source_revision_pointers.py").resolve()
REPO_ROOT = SCRIPT.parents[1]
SEG456_SCRIPT = REPO_ROOT / "scripts" / "ci" / "run_pr_gate_segments_456.sh"
CI_SEGMENT_LIB = REPO_ROOT / "scripts" / "ci" / "ci_segment_lib.sh"
PR_GATE_WORKFLOW = REPO_ROOT / ".github" / "workflows" / "pr-gate.yml"

TRACKED = ("00-governance/a.md", "00-governance/b.md")


class SourceRevisionPointerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        for directory in ("docs/en", "docs/zh-CN", "00-governance"):
            (self.root / directory).mkdir(parents=True)
        self.git("init", "-q")
        self.git("config", "user.email", "source-revision-test@example.invalid")
        self.git("config", "user.name", "Source Revision Test")
        for path in TRACKED:
            (self.root / path).write_text(f"{path}\n", encoding="utf-8")
        self.git("add", "--", *TRACKED)
        self.git("commit", "-qm", "seed")
        self.blob = {path: self.blob_of(path) for path in TRACKED}

    def tearDown(self) -> None:
        self.temp.cleanup()

    def git(self, *args: str) -> str:
        return subprocess.run(
            ["git", *args],
            cwd=self.root,
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
        ).stdout.strip()

    def blob_of(self, path: str) -> str:
        return self.git("rev-parse", f"HEAD:{path}")

    def write_doc(self, rel: str, text: str) -> None:
        target = self.root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def scan(self, *extra_args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(self.root), *extra_args],
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

    def two_pointer_doc(self, first: str, second: str) -> str:
        return (
            "---\ntitle: two pointers\n---\n\n"
            f"- Source revision: {first}\n"
            "- Source: [a](../../00-governance/a.md)\n\n"
            f"- Source revision: {second}\n"
            "- Source: [b](../../00-governance/b.md)\n"
        )

    def test_each_pointer_is_compared_to_its_own_source(self) -> None:
        """The pinned defect: `links[0]` verified b's pointer against a's blob."""
        self.write_doc(
            "docs/en/two.md",
            self.two_pointer_doc(self.blob[TRACKED[0]], self.blob[TRACKED[1]]),
        )

        proc = self.scan()

        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("ACCURATE=2", proc.stdout)
        self.assertIn("STALE=0", proc.stdout)

    def test_a_wrong_second_pointer_is_blamed_on_its_own_source(self) -> None:
        wrong = "1" * 40
        self.write_doc(
            "docs/en/two.md",
            self.two_pointer_doc(self.blob[TRACKED[0]], wrong),
        )

        proc = self.scan()

        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("STALE=1", proc.stdout)
        stale = [line for line in proc.stdout.splitlines() if line.startswith("STALE ")]
        self.assertEqual(len(stale), 1, proc.stdout)
        self.assertIn("00-governance/b.md", stale[0])
        self.assertNotIn("00-governance/a.md", stale[0])

    def test_movable_reference_fails_the_scan(self) -> None:
        """`Source revision: main` resolves to nothing; it cannot pass silently."""
        self.write_doc(
            "docs/en/movable.md",
            "---\ntitle: movable\n---\n\n"
            "- Source revision: main\n"
            "- Source: [a](../../00-governance/a.md)\n",
        )

        proc = self.scan()

        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("NON_BLOB_REFERENCE=1", proc.stdout)
        self.assertIn("BAD=1", proc.stdout)
        self.assertIn("NON_BLOB_REFERENCE docs/en/movable.md", proc.stdout)

    def test_a_second_pointer_with_no_source_line_of_its_own_is_unresolved(self) -> None:
        self.write_doc(
            "docs/en/half.md",
            "---\ntitle: half\n---\n\n"
            f"- Source revision: {self.blob[TRACKED[0]]}\n"
            "- Source: [a](../../00-governance/a.md)\n\n"
            f"- Source revision: {self.blob[TRACKED[1]]}\n",
        )

        proc = self.scan()

        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("ACCURATE=1", proc.stdout)
        self.assertIn("UNRESOLVED=1", proc.stdout)
        unresolved = [
            line for line in proc.stdout.splitlines()
            if line.startswith("UNRESOLVED ")
        ]
        self.assertEqual(len(unresolved), 1, proc.stdout)
        self.assertIn("NO_SOURCE_LINK", unresolved[0])

    def test_both_language_trees_are_scanned(self) -> None:
        self.write_doc(
            "docs/zh-CN/two.md",
            self.two_pointer_doc(self.blob[TRACKED[0]], self.blob[TRACKED[1]]),
        )

        proc = self.scan()

        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("ACCURATE=2", proc.stdout)

    def test_base_ref_ratchet_passes_preexisting_base_stale_pointer(self) -> None:
        wrong = "1" * 40
        self.write_doc(
            "docs/en/two.md",
            self.two_pointer_doc(self.blob[TRACKED[0]], wrong),
        )
        self.git("add", "docs/en/two.md")
        self.git("commit", "-qm", "base with preexisting stale pointer")
        base_sha = self.git("rev-parse", "HEAD")

        # Unrelated commit on HEAD does not touch the stale pointer.
        self.write_doc(
            "docs/zh-CN/clean.md",
            self.two_pointer_doc(self.blob[TRACKED[0]], self.blob[TRACKED[1]]),
        )
        self.git("add", "docs/zh-CN/clean.md")
        self.git("commit", "-qm", "add clean doc")

        proc = self.scan("--base-ref", base_sha)

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn(f"BASE_REF={base_sha}", proc.stdout)
        self.assertIn("BAD=1", proc.stdout)
        self.assertIn("BASE_BAD=1", proc.stdout)
        self.assertIn("GRANDFATHERED_BAD=1", proc.stdout)
        self.assertIn("NEW_BAD=0", proc.stdout)
        self.assertIn("GRANDFATHERED_BASE_DEBT STALE docs/en/two.md", proc.stdout)

    def test_base_ref_ratchet_fails_on_newly_introduced_stale_pointer(self) -> None:
        wrong = "1" * 40
        self.write_doc(
            "docs/en/two.md",
            self.two_pointer_doc(self.blob[TRACKED[0]], wrong),
        )
        self.git("add", "docs/en/two.md")
        self.git("commit", "-qm", "base with preexisting stale pointer")
        base_sha = self.git("rev-parse", "HEAD")

        # PR introduces a new stale pointer in zh-CN.
        self.write_doc(
            "docs/zh-CN/new_stale.md",
            self.two_pointer_doc(self.blob[TRACKED[0]], "2" * 40),
        )
        self.git("add", "docs/zh-CN/new_stale.md")
        self.git("commit", "-qm", "introduce new stale pointer")

        proc = self.scan("--base-ref", base_sha)

        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("BAD=2", proc.stdout)
        self.assertIn("BASE_BAD=1", proc.stdout)
        self.assertIn("GRANDFATHERED_BAD=1", proc.stdout)
        self.assertIn("NEW_BAD=1", proc.stdout)
        self.assertIn("NEW_BAD_POINTER STALE docs/zh-CN/new_stale.md", proc.stdout)

    def test_base_ref_ratchet_fails_when_preexisting_stale_source_drifts_further(self) -> None:
        wrong = "1" * 40
        self.write_doc(
            "docs/en/two.md",
            self.two_pointer_doc(self.blob[TRACKED[0]], wrong),
        )
        self.git("add", "docs/en/two.md")
        self.git("commit", "-qm", "base with preexisting stale pointer")
        base_sha = self.git("rev-parse", "HEAD")

        # Modify tracked source file b.md so actual blob changes -> further drift.
        (self.root / TRACKED[1]).write_text("00-governance/b.md updated\n", encoding="utf-8")
        self.git("add", TRACKED[1])
        self.git("commit", "-qm", "modify b.md without updating pointer")

        proc = self.scan("--base-ref", base_sha)

        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("GRANDFATHERED_BAD=0", proc.stdout)
        self.assertIn("NEW_BAD=1", proc.stdout)
        self.assertIn("NEW_BAD_POINTER STALE docs/en/two.md", proc.stdout)

    def test_base_ref_ratchet_fails_closed_on_unreadable_or_invalid_ref(self) -> None:
        for bad_ref in ("nonexistent-ref-deadbeef", "", "0" * 40):
            with self.subTest(bad_ref=bad_ref):
                proc = self.scan("--base-ref", bad_ref)
                self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
                self.assertIn("ERROR: base-ref ratchet failed closed:", proc.stderr)

    def test_default_mode_without_base_ref_still_fails_on_committed_stale_pointer(self) -> None:
        wrong = "1" * 40
        self.write_doc(
            "docs/en/two.md",
            self.two_pointer_doc(self.blob[TRACKED[0]], wrong),
        )
        self.git("add", "docs/en/two.md")
        self.git("commit", "-qm", "committed stale pointer")

        proc = self.scan()

        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("STALE=1", proc.stdout)
        self.assertIn("BAD=1", proc.stdout)
        self.assertNotIn("GRANDFATHERED_BAD=", proc.stdout)


class SourceRevisionPointerWorkflowIntegrationTests(unittest.TestCase):
    """Real subprocess/git tests for run_pr_gate_segments_456.sh base-ref resolution."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        for directory in ("docs/en", "docs/zh-CN", "00-governance", "scripts/ci"):
            (self.root / directory).mkdir(parents=True)
        shutil.copy2(SCRIPT, self.root / "scripts" / "check_source_revision_pointers.py")
        shutil.copy2(CI_SEGMENT_LIB, self.root / "scripts" / "ci" / "ci_segment_lib.sh")
        self.git("init", "-q", "-b", "release/2026-12-21")
        self.git("config", "user.email", "source-revision-test@example.invalid")
        self.git("config", "user.name", "Source Revision Test")
        for path in TRACKED:
            (self.root / path).write_text(f"{path}\n", encoding="utf-8")
        self.git("add", "--", *TRACKED)
        self.git("commit", "-qm", "seed tracked sources")
        self.blob = {path: self.git("rev-parse", f"HEAD:{path}") for path in TRACKED}

        # Base branch has a pre-existing stale pointer.
        self.write_doc(
            "docs/en/two.md",
            "---\ntitle: two pointers\n---\n\n"
            f"- Source revision: {self.blob[TRACKED[0]]}\n"
            "- Source: [a](../../00-governance/a.md)\n\n"
            f"- Source revision: {'1' * 40}\n"
            "- Source: [b](../../00-governance/b.md)\n",
        )
        self.git("add", "docs/en/two.md")
        self.git("commit", "-qm", "base commit with preexisting stale pointer")
        self.base_sha = self.git("rev-parse", "HEAD")

        # Create feature branch with an unrelated clean doc.
        self.git("checkout", "-qb", "fix/test-ratchet")
        self.write_doc(
            "docs/zh-CN/clean.md",
            "---\ntitle: clean\n---\n\n"
            f"- Source revision: {self.blob[TRACKED[0]]}\n"
            "- Source: [a](../../00-governance/a.md)\n",
        )
        self.git("add", "docs/zh-CN/clean.md")
        self.git("commit", "-qm", "add clean doc on head")
        self.head_sha = self.git("rev-parse", "HEAD")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def git(self, *args: str) -> str:
        return subprocess.run(
            ["git", *args],
            cwd=self.root,
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
        ).stdout.strip()

    def write_doc(self, rel: str, text: str) -> None:
        target = self.root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def _extract_source_revision_block(self) -> str:
        text = SEG456_SCRIPT.read_text(encoding="utf-8")
        match = re.search(
            r"run_check \"source_revision_pointers\" bash -euo pipefail -c '([^']+)'",
            text,
            re.DOTALL,
        )
        self.assertIsNotNone(match, "source_revision_pointers block not found in run_pr_gate_segments_456.sh")
        block = match.group(1)
        self.assertIn("python3 scripts/test_check_source_revision_pointers.py", block)
        # Avoid recursive self-invocation when running inside this test suite.
        lines = [
            line for line in block.splitlines()
            if "python3 scripts/test_check_source_revision_pointers.py" not in line
        ]
        return "\n".join(lines)

    def _run_block(self, env_overrides: dict[str, str]) -> subprocess.CompletedProcess[str]:
        block = self._extract_source_revision_block()
        env = {
            k: v
            for k, v in os.environ.items()
            if not k.startswith(("GITHUB_", "PR_", "MERGE_GROUP_", "SEG4_", "MG_"))
            and k not in {"EVENT_NAME", "EVENT_BEFORE", "PUSH_BEFORE", "BASELINE_REF"}
        }
        env.update(env_overrides)
        return subprocess.run(
            ["bash", "-euo", "pipefail", "-c", block],
            cwd=self.root,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )

    def test_pull_request_merge_group_and_push_resolve_real_base_sha(self) -> None:
        cases = [
            (
                "pull_request",
                {
                    "GITHUB_EVENT_NAME": "pull_request",
                    "PR_BASE_SHA": self.base_sha,
                    "MERGE_GROUP_BASE_SHA": "",
                    "PUSH_BEFORE": "",
                },
            ),
            (
                "merge_group_with_empty_pr_base_sha",
                {
                    "GITHUB_EVENT_NAME": "merge_group",
                    "PR_BASE_SHA": "",
                    "MERGE_GROUP_BASE_SHA": self.base_sha,
                    "MG_BASE": self.base_sha,
                    "SEG4_PR_BASE_SHA": self.base_sha,
                    "PUSH_BEFORE": "",
                },
            ),
            (
                "merge_group_via_seg4_fallback",
                {
                    "GITHUB_EVENT_NAME": "merge_group",
                    "PR_BASE_SHA": "",
                    "MERGE_GROUP_BASE_SHA": "",
                    "MG_BASE": "",
                    "SEG4_PR_BASE_SHA": self.base_sha,
                },
            ),
            (
                "push_with_empty_pr_base_sha",
                {
                    "GITHUB_EVENT_NAME": "push",
                    "PR_BASE_SHA": "",
                    "MERGE_GROUP_BASE_SHA": "",
                    "PUSH_BEFORE": self.base_sha,
                    "EVENT_BEFORE": self.base_sha,
                    "SEG4_PR_BASE_SHA": self.base_sha,
                },
            ),
        ]
        for label, env_vars in cases:
            with self.subTest(case=label):
                proc = self._run_block(env_vars)
                self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                self.assertIn(f"BASE_REF={self.base_sha}", proc.stdout)
                self.assertIn("GRANDFATHERED_BAD=1", proc.stdout)
                self.assertIn("NEW_BAD=0", proc.stdout)

    def test_merge_group_and_push_fail_on_newly_introduced_stale_pointer(self) -> None:
        self.write_doc(
            "docs/zh-CN/new_stale.md",
            "---\ntitle: new stale\n---\n\n"
            f"- Source revision: {'2' * 40}\n"
            "- Source: [b](../../00-governance/b.md)\n",
        )
        self.git("add", "docs/zh-CN/new_stale.md")
        self.git("commit", "-qm", "introduce new stale pointer")

        for event_name, env_vars in (
            ("merge_group", {"GITHUB_EVENT_NAME": "merge_group", "PR_BASE_SHA": "", "MERGE_GROUP_BASE_SHA": self.base_sha}),
            ("push", {"GITHUB_EVENT_NAME": "push", "PR_BASE_SHA": "", "PUSH_BEFORE": self.base_sha}),
        ):
            with self.subTest(event=event_name):
                proc = self._run_block(env_vars)
                self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                self.assertIn(f"BASE_REF={self.base_sha}", proc.stdout)
                self.assertIn("NEW_BAD=1", proc.stdout)
                self.assertIn("NEW_BAD_POINTER STALE docs/zh-CN/new_stale.md", proc.stdout)

    def test_missing_or_zero_base_sha_fails_closed_for_ratcheted_events(self) -> None:
        for event_name in ("pull_request", "merge_group", "push"):
            for bad_val in ("", "0" * 40):
                with self.subTest(event=event_name, bad_val=bad_val):
                    proc = self._run_block(
                        {
                            "GITHUB_EVENT_NAME": event_name,
                            "PR_BASE_SHA": bad_val,
                            "MERGE_GROUP_BASE_SHA": bad_val,
                            "MG_BASE": bad_val,
                            "PUSH_BEFORE": bad_val,
                            "EVENT_BEFORE": bad_val,
                            "SEG4_PR_BASE_SHA": bad_val,
                            "BASELINE_REF": bad_val,
                        }
                    )
                    self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
                    self.assertIn("source_revision_pointers ratchet failed closed", proc.stderr)

    def test_workflow_dispatch_runs_full_scan_without_base_ref(self) -> None:
        proc = self._run_block({"GITHUB_EVENT_NAME": "workflow_dispatch"})
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("BAD=1", proc.stdout)
        self.assertNotIn("GRANDFATHERED_BAD=", proc.stdout)

    def test_pr_gate_workflow_exports_base_sha_env_vars_to_seg456(self) -> None:
        wf_text = PR_GATE_WORKFLOW.read_text(encoding="utf-8")
        for key in (
            "MERGE_GROUP_BASE_SHA: ${{ github.event.merge_group.base_sha }}",
            "PUSH_BEFORE: ${{ steps.push_before.outputs.before_sha }}",
            "SEG4_PR_BASE_SHA: ${{ github.event.merge_group.base_sha || github.event.pull_request.base.sha || steps.push_before.outputs.before_sha }}",
            "PR_BASE_SHA: ${{ github.event.pull_request.base.sha }}",
        ):
            self.assertIn(key, wf_text)


if __name__ == "__main__":
    unittest.main()
