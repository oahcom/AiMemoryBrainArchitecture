"""Contract and boundary tests for scripts/ci/_audit_cache_validation.py (stdlib-only)."""

from __future__ import annotations

import copy
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.ci import _audit_cache_validation as acv


def _make_valid_summary(
    rows: list[dict[str, object]] | None = None,
) -> dict[str, object]:
    if rows is None:
        rows = [
            {
                "manifest": "14-ai-development/work-items/AID-2028-001/manifest.yaml",
                "work_item_id": "AID-2028-001",
                "primary_status": "TRACEABLE",
                "prompt_dimension": "PINNED_OK",
                "commit_dimension": "REACHABLE",
                "findings": [],
                "initial_registration_eligible": True,
            },
            {
                "manifest": "14-ai-development/work-items/AID-2028-002/manifest.yaml",
                "work_item_id": "AID-2028-002",
                "primary_status": "DIGEST_UNPINNED",
                "prompt_dimension": "HEAD_MATCH",
                "commit_dimension": "ABSENT",
                "findings": ["digest_unpinned", "commit_absent"],
                "initial_registration_eligible": False,
            },
        ]
    primary_counts = {k: 0 for k in acv.PRIMARY}
    matrix_counts = {
        p: {c: 0 for c in acv.COMMIT_DIMENSIONS} for p in acv.PROMPT_DIMENSIONS
    }
    findings_counts = {f: 0 for f in acv.FINDINGS}
    for row in rows:
        primary_counts[str(row["primary_status"])] += 1
        matrix_counts[str(row["prompt_dimension"])][str(row["commit_dimension"])] += 1
        for finding in row["findings"]:  # type: ignore[union-attr]
            findings_counts[str(finding)] += 1
    return {
        "manifest_count": len(rows),
        "manifests": rows,
        "primary_status": primary_counts,
        "matrix": matrix_counts,
        "findings": findings_counts,
    }


def _init_temp_git_repo(root: Path) -> str:
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "Test Bot",
        "GIT_AUTHOR_EMAIL": "test@example.com",
        "GIT_COMMITTER_NAME": "Test Bot",
        "GIT_COMMITTER_EMAIL": "test@example.com",
    }
    subprocess.run(["git", "init", "-q"], cwd=root, check=True, env=env)
    m1 = root / "work-items" / "AID-1" / "manifest.yaml"
    m2 = root / "work-items" / "AID-2" / "manifest.yaml"
    m1.parent.mkdir(parents=True, exist_ok=True)
    m2.parent.mkdir(parents=True, exist_ok=True)
    m1.write_text("id: AID-1\n", encoding="utf-8")
    m2.write_text("id: AID-2\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=root, check=True, env=env)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=root, check=True, env=env)
    proc = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
        env=env,
    )
    return proc.stdout.strip()


class TestManifestBlobShas(unittest.TestCase):
    def test_empty_paths_returns_empty_dict_without_git(self) -> None:
        self.assertEqual(acv.manifest_blob_shas(Path("/nonexistent"), "HEAD", []), {})

    def test_resolves_exact_blob_shas_in_real_repo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            head = _init_temp_git_repo(root)
            paths = [
                "work-items/AID-1/manifest.yaml",
                "work-items/AID-2/manifest.yaml",
            ]
            blobs = acv.manifest_blob_shas(root, head, paths)
            self.assertEqual(set(blobs.keys()), set(paths))
            for sha in blobs.values():
                self.assertRegex(sha, r"^[0-9a-f]{40}$")
            self.assertNotEqual(blobs[paths[0]], blobs[paths[1]])

    def test_missing_path_or_bad_commit_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            head = _init_temp_git_repo(root)
            with self.assertRaisesRegex(RuntimeError, "does not match expected paths"):
                acv.manifest_blob_shas(
                    root,
                    head,
                    ["work-items/AID-1/manifest.yaml", "work-items/MISSING/manifest.yaml"],
                )
            with self.assertRaisesRegex(RuntimeError, "failed to resolve manifest blob SHAs"):
                acv.manifest_blob_shas(
                    root,
                    "0" * 40,
                    ["work-items/AID-1/manifest.yaml"],
                )


class TestValidateAuditCacheSummary(unittest.TestCase):
    def test_valid_summary_with_expected_paths_and_blobs(self) -> None:
        summary = _make_valid_summary()
        paths = [
            "14-ai-development/work-items/AID-2028-001/manifest.yaml",
            "14-ai-development/work-items/AID-2028-002/manifest.yaml",
        ]
        blobs = {paths[0]: "a" * 40, paths[1]: "b" * 40}
        acv.validate_audit_cache_summary(
            summary,
            expected_manifest_paths=paths,
            cached_manifest_blobs=dict(blobs),
            expected_manifest_blobs=blobs,
        )

    def test_rejects_non_dict_and_bool_manifest_count(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "invalid audit-cache summary payload"):
            acv.validate_audit_cache_summary("not-a-dict")

        summary = _make_valid_summary(rows=[_make_valid_summary()["manifests"][0]])  # type: ignore[index]
        summary["manifest_count"] = True
        with self.assertRaisesRegex(RuntimeError, "invalid audit-cache summary payload"):
            acv.validate_audit_cache_summary(summary)

    def test_rejects_manifest_count_mismatch_and_duplicates(self) -> None:
        summary = _make_valid_summary()
        summary["manifest_count"] = 99
        with self.assertRaisesRegex(RuntimeError, "manifest_count"):
            acv.validate_audit_cache_summary(summary)

        dup = _make_valid_summary()
        dup["manifests"][1]["manifest"] = dup["manifests"][0]["manifest"]  # type: ignore[index]
        with self.assertRaisesRegex(RuntimeError, "duplicate audit-cache manifest entry"):
            acv.validate_audit_cache_summary(dup)

    def test_rejects_invalid_row_fields(self) -> None:
        cases = [
            ("primary_status", "BOGUS", "primary_status"),
            ("prompt_dimension", "BOGUS", "prompt_dimension"),
            ("commit_dimension", "BOGUS", "commit_dimension"),
            ("findings", ["unknown_finding"], "findings"),
            ("initial_registration_eligible", 1, "initial_registration_eligible"),
            ("work_item_id", "   ", "work_item_id"),
            ("manifest", "", "manifest path"),
        ]
        for field, bad_val, pattern in cases:
            with self.subTest(field=field):
                summary = _make_valid_summary()
                summary["manifests"][0][field] = bad_val  # type: ignore[index]
                with self.assertRaisesRegex(RuntimeError, pattern):
                    acv.validate_audit_cache_summary(summary)

    def test_rejects_tally_and_path_and_blob_mismatches(self) -> None:
        summary = _make_valid_summary()
        bad_primary = copy.deepcopy(summary)
        bad_primary["primary_status"]["TRACEABLE"] = 0  # type: ignore[index]
        with self.assertRaisesRegex(RuntimeError, "primary_status counts"):
            acv.validate_audit_cache_summary(bad_primary)

        bad_matrix = copy.deepcopy(summary)
        bad_matrix["matrix"]["PINNED_OK"]["REACHABLE"] = 5  # type: ignore[index]
        with self.assertRaisesRegex(RuntimeError, "matrix counts"):
            acv.validate_audit_cache_summary(bad_matrix)

        bad_findings = copy.deepcopy(summary)
        bad_findings["findings"]["digest_unpinned"] = 0  # type: ignore[index]
        with self.assertRaisesRegex(RuntimeError, "findings counts"):
            acv.validate_audit_cache_summary(bad_findings)

        with self.assertRaisesRegex(RuntimeError, "do not match repository manifest set"):
            acv.validate_audit_cache_summary(
                summary,
                expected_manifest_paths=["only-one/manifest.yaml"],
            )

        expected_blobs = {
            "14-ai-development/work-items/AID-2028-001/manifest.yaml": "a" * 40,
            "14-ai-development/work-items/AID-2028-002/manifest.yaml": "b" * 40,
        }
        with self.assertRaisesRegex(RuntimeError, "missing or invalid audit-cache manifest_blobs"):
            acv.validate_audit_cache_summary(
                summary,
                cached_manifest_blobs=None,
                expected_manifest_blobs=expected_blobs,
            )
        with self.assertRaisesRegex(RuntimeError, "manifest_blobs keys do not match"):
            acv.validate_audit_cache_summary(
                summary,
                cached_manifest_blobs={"other": "a" * 40},
                expected_manifest_blobs=expected_blobs,
            )
        tampered_blobs = dict(expected_blobs)
        tampered_blobs["14-ai-development/work-items/AID-2028-001/manifest.yaml"] = "c" * 40
        with self.assertRaisesRegex(RuntimeError, "manifest blob SHA mismatch"):
            acv.validate_audit_cache_summary(
                summary,
                cached_manifest_blobs=tampered_blobs,
                expected_manifest_blobs=expected_blobs,
            )


class TestSignedAuditCacheHmac(unittest.TestCase):
    def test_require_hmac_key_fails_closed_when_missing_or_blank(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, acv.AUDIT_CACHE_HMAC_ENV):
                acv.require_audit_cache_hmac_key()
        with mock.patch.dict(os.environ, {acv.AUDIT_CACHE_HMAC_ENV: "   "}, clear=True):
            with self.assertRaisesRegex(RuntimeError, acv.AUDIT_CACHE_HMAC_ENV):
                acv.require_audit_cache_hmac_key()

    def test_build_and_verify_round_trip_and_tamper_detection(self) -> None:
        summary = _make_valid_summary()
        blobs = {"m1": "a" * 40}
        with mock.patch.dict(os.environ, {acv.AUDIT_CACHE_HMAC_ENV: "ephemeral-secret-key"}, clear=True):
            signed = acv.build_signed_audit_cache("1" * 40, "2" * 40, blobs, summary)
            self.assertEqual(acv.verify_signed_audit_cache(signed), signed)

            # Bool True must be rejected even though True == 1 in Python
            bool_ver = copy.deepcopy(signed)
            bool_ver["schema_version"] = True
            with self.assertRaisesRegex(RuntimeError, "invalid audit-cache schema_version"):
                acv.verify_signed_audit_cache(bool_ver)

            # Wrong schema version
            v2 = copy.deepcopy(signed)
            v2["schema_version"] = 2
            with self.assertRaisesRegex(RuntimeError, "invalid audit-cache schema_version"):
                acv.verify_signed_audit_cache(v2)

            # Malformed hmac format
            bad_fmt = copy.deepcopy(signed)
            bad_fmt["hmac_sha256"] = "not-hex64"
            with self.assertRaisesRegex(RuntimeError, "missing or invalid audit-cache hmac_sha256"):
                acv.verify_signed_audit_cache(bad_fmt)

            # Tampered field fails HMAC check
            tampered = copy.deepcopy(signed)
            tampered["commit"] = "3" * 40
            with self.assertRaisesRegex(RuntimeError, "verification failed"):
                acv.verify_signed_audit_cache(tampered)

        # Different key fails verification
        with mock.patch.dict(os.environ, {acv.AUDIT_CACHE_HMAC_ENV: "different-secret-key"}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "verification failed"):
                acv.verify_signed_audit_cache(signed)


if __name__ == "__main__":
    unittest.main()
