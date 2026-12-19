#!/usr/bin/env python3
"""Split tests for trusted-roots admission and review validator SHA-256."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
CI_DIR = SCRIPTS_DIR / "ci"
sys.path.insert(0, str(SCRIPTS_DIR))
sys.path.insert(0, str(CI_DIR))

import check_repository_hygiene  # noqa: E402
import hygiene_review_ratchet  # noqa: E402
import test_check_repository_hygiene as tcrh  # noqa: E402


class TrustedRootsAdmissionTests(unittest.TestCase):
    def setUp(self):
        self._fixture = tcrh.RepositoryHygieneTests("runTest")
        self._fixture.setUp()

    def tearDown(self):
        self._fixture.tearDown()

    def test_trusted_roots_approval_signers_exact_path_admission(self):
        exact_path = "trusted-roots/approval-signers.json"
        self.assertTrue(
            check_repository_hygiene.is_allowed_new_path(exact_path),
            msg=f"exact trusted-roots signer registry path must be admitted: {exact_path}",
        )
        disallowed_paths = (
            "trusted-roots/other.json",
            "trusted-roots/approval-signers.json.bak",
            "trusted-roots/sub/approval-signers.json",
            "other/trusted-roots/approval-signers.json",
            "trusted-roots/approval-signers.yaml",
            "trusted-roots/approval-signers.txt",
        )
        for path in disallowed_paths:
            with self.subTest(path=path):
                self.assertFalse(
                    check_repository_hygiene.is_allowed_new_path(path),
                    msg=f"non-exact trusted-roots path must be refused: {path}",
                )

        base = self._fixture.seed_base()
        head_ok = self._fixture.commit({
            exact_path: "{\"signers\": []}\n",
        })
        self._fixture.assert_admission_passes(base, head_ok)

        head_bad = self._fixture.commit({
            "trusted-roots/other.json": "{\"signers\": []}\n",
        })
        self._fixture.assert_admission_fails(head_ok, head_bad, "trusted-roots/other.json")


class ReviewValidatorSha256Tests(unittest.TestCase):
    def test_validator_sha256_covers_all_validator_modules_deterministically(self):
        expected_modules = (
            "check_repository_hygiene.py",
            "hygiene_manifest_checks.py",
            "hygiene_path_admission.py",
            "hygiene_review_parser.py",
            "hygiene_review_ratchet.py",
        )
        self.assertEqual(
            tuple(sorted(hygiene_review_ratchet.REVIEW_VALIDATOR_MODULE_NAMES)),
            expected_modules,
        )
        self.assertIn(
            "hygiene_path_admission.py",
            hygiene_review_ratchet.REVIEW_VALIDATOR_MODULE_NAMES,
        )

        live_digest_a = hygiene_review_ratchet.compute_review_validator_sha256()
        live_digest_b = hygiene_review_ratchet.compute_review_validator_sha256()
        self.assertEqual(live_digest_a, live_digest_b)
        self.assertEqual(len(live_digest_a), 64)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            for name in expected_modules:
                (tmp_dir / name).write_text(f"# {name}\n", encoding="utf-8")

            baseline_digest = hygiene_review_ratchet.compute_review_validator_sha256(
                tmp_dir
            )
            self.assertEqual(
                baseline_digest,
                hygiene_review_ratchet.compute_review_validator_sha256(tmp_dir),
            )

            for name in expected_modules:
                with self.subTest(mutated_module=name):
                    original = (tmp_dir / name).read_text(encoding="utf-8")
                    try:
                        (tmp_dir / name).write_text(
                            original + "# mutated\n", encoding="utf-8"
                        )
                        mutated_digest = (
                            hygiene_review_ratchet.compute_review_validator_sha256(
                                tmp_dir
                            )
                        )
                        self.assertNotEqual(mutated_digest, baseline_digest)
                    finally:
                        (tmp_dir / name).write_text(original, encoding="utf-8")

            (tmp_dir / expected_modules[0]).unlink()
            with self.assertRaises(RuntimeError):
                hygiene_review_ratchet.compute_review_validator_sha256(tmp_dir)


if __name__ == "__main__":
    unittest.main(verbosity=2)
