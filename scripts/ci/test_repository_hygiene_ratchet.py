from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.ci.filter_manifest_blob_pin_diagnostics import (
    classify,
    is_summary,
)


ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github" / "workflows" / "repository-hygiene.yml"
RATCHET = ROOT / "scripts" / "ci" / "gate_ratchet.py"

_STRIPPED_CI_ENV_PREFIXES = ("GITHUB_", "PR_", "MERGE_GROUP_", "SEG4_")
_STRIPPED_CI_ENV_KEYS = frozenset(
    {
        "HEAD_SHA",
        "BASE_SHA",
        "BASE_REF",
        "BASELINE_REF",
        "EVENT_NAME",
        "EVENT_BEFORE",
        "PUSH_BEFORE",
        "CANDIDATE_SHA",
        "DOC_LINK_BASELINE",
    }
)


def _clean_ci_env(**overrides: str) -> dict[str, str]:
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(_STRIPPED_CI_ENV_PREFIXES)
        and k not in _STRIPPED_CI_ENV_KEYS
    }
    env.update(overrides)
    return env


class ManifestBlobPinDiagnosticFilterTests(unittest.TestCase):
    def test_blob_field_path_missing_is_blob_scope(self):
        self.assertEqual(
            classify(
                "PATH_MISSING blob_sha256 path=<not-declared> declared=abc"
            ),
            "blob",
        )
        self.assertEqual(
            classify(
                "PATH_MISSING bytes path=<not-declared> declared=123"
            ),
            "blob",
        )

    def test_prompt_snapshot_path_missing_is_not_blob_scope(self):
        self.assertEqual(
            classify(
                "PATH_MISSING path=14-ai-development/work-items/"
                "AID-2026-261/prompt-v1.md; declared=0000"
            ),
            "other",
        )
        self.assertEqual(
            classify(
                "PATH_MISSING manifest=14-ai-development/work-items/AID-2026-261/"
                "manifest.yaml field=blob_sha256 "
                "classification=PATH_MISSING reason=TARGET_MISSING"
            ),
            "blob",
        )
        self.assertEqual(
            classify(
                "MISMATCH manifest=14-ai-development/work-items/AID-2026-261/"
                "manifest.yaml field=blob_sha256 classification=MISMATCH "
                "reason=DIGEST_MISMATCH"
            ),
            "blob",
        )
        for line in (
            "sixclass: candidate_instances=1 verified=1 mismatch=0 "
            "path_missing=0 unresolved=0 non_blob=0 unclassified=0",
            "conservation_classifications=1=1+0+0+0+0+0 pins_total=1 "
            "candidate_instances_equals_pins_total=True",
            "integrity: silent=0 unclassified=0 "
            "duplicate_classifications=0 duplicate_occurrence_ids=0",
            "ledger_violations=0",
        ):
            with self.subTest(line=line):
                self.assertEqual(classify(line), "other")

    def test_ledger_violation_is_unresolved_scope(self):
        self.assertIsNone(
            classify("VIOLATION ledger=/tmp/ledger.yaml: invalid row")
        )
        self.assertIsNone(
            classify(
                "VIOLATION ledger row does not authorize actual blob"
            )
        )
        self.assertIsNone(
            classify(
                "VIOLATION ledger repin is not a matching first-parent"
            )
        )

    def test_blob_diagnostics_are_blob_scope(self):
        for line in (
            "MISMATCH blob_sha256 manifest=x",
            "UNBOUND_BLOB_SHA256 manifest=x",
            "PATH_MISSING manifest=x field=blob_sha256 "
            "classification=PATH_MISSING reason=TARGET_MISSING",
            "MISMATCH manifest=x field=blob_sha256 "
            "classification=MISMATCH reason=DIGEST_MISMATCH",
        ):
            with self.subTest(line=line):
                self.assertEqual(classify(line), "blob")

        for line in (
            "NON_BLOB path=x",
            "PATH_MISSING path=<p>; declared=<s>",
        ):
            with self.subTest(line=line):
                self.assertEqual(classify(line), "other")

    def test_bare_incomplete_fails_closed(self):
        """#1350: bare INCOMPLETE means an unfinished check, not ratchet debt."""
        self.assertIsNone(classify("INCOMPLETE ledger cannot be read"))

    def test_checker_summary_is_not_a_failure_item(self):
        self.assertTrue(
            is_summary(
                "main=695040001604bc7555a4cb763b1fe370b021b740 "
                "manifests=181 pins=332 ok=332 mismatch=0 "
                "path_missing=0 incomplete=0 unbound=0"
            )
        )
        self.assertEqual(
            classify(
                "main=695040001604bc7555a4cb763b1fe370b021b740 "
                "manifests=181 pins=332 ok=332 mismatch=0 "
                "path_missing=0 incomplete=0 unbound=0"
            ),
            "other",
        )
        self.assertTrue(is_summary("ledger_records=2"))
        self.assertEqual(classify("ledger_records=2"), "other")

    def test_unknown_path_missing_kind_fails_closed(self):
        self.assertIsNone(
            classify("PATH_MISSING unrelated_field path=x declared=y")
        )


class RepositoryHygieneWorkflowWiringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workflow = WORKFLOW.read_text(encoding="utf-8")
        cls.ratchet = RATCHET.read_text(encoding="utf-8")

    def _step(self, name: str, next_name: str | None = None) -> str:
        marker = f"      - name: {name}\n"
        self.assertIn(marker, self.workflow)
        start = self.workflow.index(marker)

        if next_name is None:
            return self.workflow[start:]

        next_marker = f"      - name: {next_name}\n"
        self.assertIn(next_marker, self.workflow[start + len(marker):])
        end = self.workflow.index(next_marker, start + len(marker))
        return self.workflow[start:end]

    def test_candidate_scan_retains_diff_base(self):
        measure = self._step(
            "Measure manifest blob-pin baseline and negative sample",
            "Ratchet manifest blob pins",
        )
        self.assertIn('--diff-base "$BASE_SHA"', measure)

    def test_base_measurement_remains_advisory(self):
        measure = self._step(
            "Measure manifest blob-pin baseline and negative sample",
            "Ratchet manifest blob pins",
        )
        self.assertIn('if [ "$base_status" -gt 1 ]; then', measure)
        self.assertIn("echo \"::warning::Base manifest blob-pin measurement", measure)
        self.assertIn("The base measurement is advisory", measure)
        self.assertNotIn('if [ "$base_status" -gt 1 ]; then\n            exit', measure)

    def test_candidate_exit_one_remains_ratchet_adjudicated(self):
        measure = self._step(
            "Measure manifest blob-pin baseline and negative sample",
            "Ratchet manifest blob pins",
        )
        self.assertIn('[ "$candidate_status" -gt 1 ]', measure)
        self.assertNotIn('[ "$candidate_status" -ne 0 ]', measure)

    def test_blob_ratchet_uses_diagnostic_filter(self):
        step = self._step(
            "Ratchet manifest blob pins",
            "Ratchet unresolved manifest blob-pin diagnostics",
        )
        self.assertIn("--baseline-id manifest-blob-pins", step)
        self.assertIn("--scope blob", step)
        self.assertIn(
            "filter_manifest_blob_pin_diagnostics.py",
            step,
        )
        self.assertNotIn("sed -n", step)

    def test_unresolved_ratchet_is_wired(self):
        step = self._step(
            "Ratchet unresolved manifest blob-pin diagnostics",
            "Self-check manifest blob pin verification",
        )
        self.assertIn(
            "--baseline-id manifest-blob-pins-unresolved",
            step,
        )
        self.assertIn(
            "scripts/ci/baselines/manifest-blob-pins-unresolved.txt",
            step,
        )
        self.assertIn("--scope unresolved", step)

    def test_original_blob_pin_self_checks_are_retained(self):
        step = self._step(
            "Self-check manifest blob pin verification",
            "Self-check repository hygiene ratchet wiring",
        )
        self.assertIn(
            "python3 scripts/ci/test_check_manifest_blob_pins.py",
            step,
        )
        self.assertIn(
            "python3 scripts/ci/test_failure_set_diff.py",
            step,
        )
        self.assertIn(
            "python3 tests/test_manifest_pin_ledger.py",
            step,
        )

    def test_gate_ratchet_preserves_incomplete_exit_two(self):
        self.assertIn(
            "if proc.returncode not in (0, 1):",
            self.ratchet,
        )
        self.assertIn(
            "return 2",
            self.ratchet,
        )

    def test_push_before_rejects_non_all_zero_non_40_hex_and_allows_fallback(self):
        step = self._step(
            "Resolve effective push before SHA",
            "Self-check the gate",
        )
        self.assertIn("source scripts/ci/ci_segment_lib.sh", step)
        self.assertIn("resolve_push_before_sha", step)
        lib_path = Path(__file__).resolve().parent / "ci_segment_lib.sh"
        helper = lib_path.read_text(encoding="utf-8")
        self.assertIn('[[ "$before_sha" =~ ^[0-9a-f]{40}$ ]]', helper)
        self.assertIn("INCOMPLETE: push.before unavailable", helper)
        self.assertIn("git merge-base --is-ancestor", helper)
        script = f"source '{lib_path}' && resolve_push_before_sha\n"

        with tempfile.TemporaryDirectory() as tmp_dir:
            base_dir = Path(tmp_dir)
            remote = base_dir / "remote.git"
            repo = base_dir / "work"
            gh_out = base_dir / "github_output.txt"
            subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True, text=True)
            subprocess.run(["git", "init", str(repo)], check=True, capture_output=True, text=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.email", "t@example.invalid"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.name", "Test"], check=True)
            subprocess.run(["git", "-C", str(repo), "checkout", "-b", "main"], check=True, capture_output=True)
            (repo / "README.md").write_text("main\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "add", "README.md"], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-m", "main"], check=True, capture_output=True)
            main_sha = subprocess.run(
                ["git", "-C", str(repo), "rev-parse", "HEAD"], check=True, capture_output=True, text=True
            ).stdout.strip()
            subprocess.run(["git", "-C", str(repo), "remote", "add", "origin", str(remote)], check=True)
            subprocess.run(["git", "-C", str(repo), "push", "-u", "origin", "main"], check=True, capture_output=True)
            (repo / "f.txt").write_text("f\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "add", "f.txt"], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-m", "head"], check=True, capture_output=True)

            for bad_ref in ("", "null", "HEAD~1", "0" * 39 + "g", "A" * 40):
                with self.subTest(bad_ref=bad_ref):
                    gh_out.write_text("", encoding="utf-8")
                    env = _clean_ci_env(GITHUB_EVENT_NAME="push", EVENT_BEFORE=bad_ref, GITHUB_OUTPUT=str(gh_out))
                    proc = subprocess.run(["bash", "-c", script], cwd=repo, env=env, capture_output=True, text=True)
                    self.assertEqual(proc.returncode, 2, proc.stderr)
                    self.assertIn("INCOMPLETE: push.before unavailable", proc.stderr)

            for ref in ("0" * 40, "f" * 40, main_sha):
                with self.subTest(ref=ref):
                    gh_out.write_text("", encoding="utf-8")
                    env = _clean_ci_env(GITHUB_EVENT_NAME="push", EVENT_BEFORE=ref, GITHUB_OUTPUT=str(gh_out))
                    proc = subprocess.run(["bash", "-c", script], cwd=repo, env=env, capture_output=True, text=True)
                    self.assertEqual(proc.returncode, 0, proc.stderr)
                    self.assertEqual(gh_out.read_text(encoding="utf-8").strip(), f"before_sha={main_sha}")

            # Existing non-ancestor commit must trigger fallback
            subprocess.run(["git", "-C", str(repo), "checkout", "-b", "side-non-ancestor", main_sha], check=True, capture_output=True)
            (repo / "side.txt").write_text("side\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "add", "side.txt"], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-m", "side"], check=True, capture_output=True)
            side_sha = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
            subprocess.run(["git", "-C", str(repo), "checkout", "main"], check=True, capture_output=True)
            gh_out.write_text("", encoding="utf-8")
            env = _clean_ci_env(GITHUB_EVENT_NAME="push", EVENT_BEFORE=side_sha, GITHUB_OUTPUT=str(gh_out))
            proc = subprocess.run(["bash", "-c", script], cwd=repo, env=env, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(gh_out.read_text(encoding="utf-8").strip(), f"before_sha={main_sha}")

            # Protected branches (main, release/*) must fail closed (exit 2) on orphan or non-ancestor before SHA
            for extra_env in (
                {"GITHUB_REF": "refs/heads/main"},
                {"GITHUB_REF_NAME": "main"},
                {"REF_NAME": "main"},
                {"REF_NAME": "release/2026-12-13"},
                {"GITHUB_REF": "refs/heads/release/2026-12-13"},
            ):
                for bad_sha in ("f" * 40, side_sha):
                    env = _clean_ci_env(GITHUB_EVENT_NAME="push", EVENT_BEFORE=bad_sha, GITHUB_OUTPUT=str(gh_out), **extra_env)
                    proc = subprocess.run(["bash", "-c", script], cwd=repo, env=env, capture_output=True, text=True)
                    self.assertEqual(proc.returncode, 2, proc.stderr)
                    self.assertIn("INCOMPLETE:", proc.stderr)

            subprocess.run(["git", "-C", str(repo), "push", "origin", "main"], check=True, capture_output=True)
            env = _clean_ci_env(GITHUB_EVENT_NAME="push", EVENT_BEFORE="f" * 40, GITHUB_OUTPUT=str(gh_out), GITHUB_REF="refs/heads/feat", GITHUB_REF_NAME="feat")
            proc = subprocess.run(["bash", "-c", script], cwd=repo, env=env, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertIn("self-anchors to HEAD", proc.stderr)

            # Missing origin/main must fail closed (exit 2)
            subprocess.run(["git", "-C", str(repo), "update-ref", "-d", "refs/remotes/origin/main"], check=True)
            subprocess.run(["git", "--git-dir", str(remote), "update-ref", "-d", "refs/heads/main"], check=True)
            env = _clean_ci_env(GITHUB_EVENT_NAME="push", EVENT_BEFORE="f" * 40, GITHUB_OUTPUT=str(gh_out), GITHUB_REF="refs/heads/feat", GITHUB_REF_NAME="feat")
            proc = subprocess.run(["bash", "-c", script], cwd=repo, env=env, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertIn("INCOMPLETE:", proc.stderr)


if __name__ == "__main__":
    unittest.main()
