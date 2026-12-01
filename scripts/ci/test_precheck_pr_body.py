from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from scripts.ci import check_work_item_claims as claim_checker
from scripts.ci.precheck_pr_body import (
    AI_SESSION_EVIDENCE_EFFECTIVE_AT_ENV,
    AID_CLAIM_REF_PREFIX,
    Preflight,
)

REPOSITORY = "oahcom/AiMemoryBrainArchitecture"
EVIDENCE_PATH = "scripts/governance/session_evidence/session.md"

VALID_BODY = f"""\
## Summary

A representative PR description for the local preflight.

## Related issue(s)

- #1128

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |
| #1128 | LEGACY_UNDECLARED | N/A |

## AI-assisted work

YES

## Session evidence reference(s)

{EVIDENCE_PATH}
"""


def git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), *args],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def make_claim_repo(
    root: Path,
    status: str = "CLAIMED",
    pull_request: int = 1620,
) -> None:
    """Create a base ref and an authoritative A claim ref in a test repository."""
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    git(root, "config", "user.name", "Preflight Test")
    git(root, "config", "user.email", "test@example.invalid")

    (root / "seed.txt").write_text("seed\n", encoding="utf-8")
    git(root, "add", "seed.txt")
    git(root, "commit", "-q", "-m", "initial commit")
    base_sha = git(root, "rev-parse", "HEAD")
    git(root, "update-ref", "refs/remotes/origin/main", base_sha)

    record_path = root / claim_checker.RECORD_PATH_TEMPLATE.format(
        work_item_id="AID-2026-385"
    )
    record_path.parent.mkdir(parents=True, exist_ok=True)
    record_path.write_text(
        f"""\
schema_version: 1
work_item_id: AID-2026-385
status: {status}
claim:
  principal: test-principal
  actor: test-actor
  created_at: '2026-11-29T06:56:55Z'
  expires_at: '2026-12-13T06:56:55Z'
  nonce: test-nonce
  pull_request_number: {pull_request}
target:
  manifest_path: 14-ai-development/work-items/AID-2026-385/manifest.yaml
provenance:
  claim_commit: SELF
""",
        encoding="utf-8",
    )
    git(root, "add", claim_checker.RECORD_PATH_TEMPLATE.format(
        work_item_id="AID-2026-385"
    ))
    git(root, "commit", "-q", "-m", "create claim record")
    claim_sha = git(root, "rev-parse", "HEAD")
    git(
        root,
        "update-ref",
        f"{AID_CLAIM_REF_PREFIX}AID-2026-385",
        claim_sha,
    )


@unittest.skipUnless(shutil.which("git"), "git is required for claim tests")
class PrecheckPRBodyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.environment = patch.dict(
            os.environ,
            {AI_SESSION_EVIDENCE_EFFECTIVE_AT_ENV: "2099-01-01T00:00:00Z"},
        )
        self.environment.start()
        self.addCleanup(self.environment.stop)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def make_preflight(
        self,
        body: str = VALID_BODY,
        work_item: str = "AID-2026-385",
        pull_request: int | None = 1620,
        now: datetime | None = None,
        base_ref: str = "origin/main",
    ) -> Preflight:
        evidence = self.root / EVIDENCE_PATH
        evidence.parent.mkdir(parents=True, exist_ok=True)
        evidence.write_text("session evidence\n", encoding="utf-8")
        clock = (
            (lambda: now)
            if now is not None
            else (lambda: datetime(2026, 11, 29, tzinfo=timezone.utc))
        )
        return Preflight(
            body,
            work_item,
            self.root,
            pull_request=pull_request,
            clock=clock,
            base_ref=base_ref,
        )

    def test_conformant_body_passes(self) -> None:
        make_claim_repo(self.root)
        self.assertEqual(self.make_preflight().run(), 0)

    def test_missing_mapping_table_fails(self) -> None:
        body = VALID_BODY.replace(
            "| Related Issue | Issue AI-assisted work | "
            "Evidence refs for this Issue |\n| --- | --- | --- |\n"
            f"| #1128 | LEGACY_UNDECLARED | N/A |\n",
            "",
        )
        preflight = self.make_preflight(body)
        preflight.check_body()
        self.assertTrue(any("ISSUE_MAPPING" in e for e in preflight.errors))

    def test_comma_separated_issues_with_two_row_table_fails_on_duplicate_row(
        self,
    ) -> None:
        body = VALID_BODY.replace("- #1128", "- #1128, #1139").replace(
            "| #1128 | LEGACY_UNDECLARED | N/A |",
            "| #1128 | LEGACY_UNDECLARED | N/A |\n"
            "| #1128 | LEGACY_UNDECLARED | N/A |",
        )
        preflight = self.make_preflight(body)
        preflight.check_body()
        self.assertTrue(any("ISSUE_MAPPING" in e for e in preflight.errors))

    def test_duplicate_related_issue_sections_use_first(self) -> None:
        preflight = self.make_preflight(
            VALID_BODY + "\n## Related issue(s)\n\n- #9999\n"
        )
        preflight.check_body()
        self.assertFalse(any("9999" in e for e in preflight.errors))

    def test_yes_without_evidence_path_fails(self) -> None:
        body = VALID_BODY.replace(f"\n{EVIDENCE_PATH}\n", "\nN/A\n")
        preflight = self.make_preflight(body)
        preflight.check_body()
        self.assertTrue(any("SESSION_EVIDENCE_REQUIRED" in e for e in preflight.errors))

    def test_legacy_undeclared_mapping_with_na_passes(self) -> None:
        body = VALID_BODY.replace("\nYES\n", "\nNO\n", 1).replace(
            f"\n{EVIDENCE_PATH}\n", "\nN/A\n", 1
        )
        preflight = self.make_preflight(body)
        preflight.check_body()
        self.assertFalse(any(
            "ISSUE_MAPPING" in e or "SESSION_EVIDENCE" in e
            for e in preflight.errors
        ))

    def test_historical_issue_legacy_undeclared_with_na_passes(self) -> None:
        preflight = self.make_preflight()
        preflight.check_body()
        self.assertFalse(any(
            "ISSUE_MAPPING_HISTORICAL_RULE" in e for e in preflight.errors
        ))

    def test_historical_issue_yes_fails_with_historical_rule_code(self) -> None:
        body = VALID_BODY.replace(
            "| #1128 | LEGACY_UNDECLARED | N/A |",
            f"| #1128 | YES | {EVIDENCE_PATH} |",
        )
        preflight = self.make_preflight(body)
        preflight.check_body()
        self.assertTrue(any(
            "ISSUE_MAPPING_HISTORICAL_RULE" in e and "Issue #1128" in e
            for e in preflight.errors
        ))

    def test_historical_issue_no_fails(self) -> None:
        body = VALID_BODY.replace(
            "| #1128 | LEGACY_UNDECLARED | N/A |",
            "| #1128 | NO | N/A |",
        )
        preflight = self.make_preflight(body)
        preflight.check_body()
        self.assertTrue(any(
            "ISSUE_MAPPING_HISTORICAL_RULE" in e and "Issue #1128" in e
            for e in preflight.errors
        ))

    def test_historical_issue_with_multiple_evidence_paths_fails(self) -> None:
        body = VALID_BODY.replace(
            "| #1128 | LEGACY_UNDECLARED | N/A |",
            f"| #1128 | LEGACY_UNDECLARED | {EVIDENCE_PATH}; {EVIDENCE_PATH} |",
        )
        preflight = self.make_preflight(body)
        preflight.check_body()
        self.assertTrue(any(
            "ISSUE_MAPPING: Issue #1128: LEGACY_UNDECLARED requires N/A" in e
            for e in preflight.errors
        ))

    def test_effective_instant_is_read_from_environment(self) -> None:
        os.environ[AI_SESSION_EVIDENCE_EFFECTIVE_AT_ENV] = "2026-11-28T00:00:00Z"
        preflight = self.make_preflight()
        preflight.check_body()
        self.assertTrue(any(
            "ISSUE_MAPPING_CREATION_DATE_REQUIRED" in e for e in preflight.errors
        ))

    def test_unparseable_effective_instant_is_a_violation(self) -> None:
        os.environ[AI_SESSION_EVIDENCE_EFFECTIVE_AT_ENV] = "not-a-timestamp"
        preflight = self.make_preflight()
        preflight.check_body()
        self.assertTrue(any(
            "ISSUE_MAPPING_EFFECTIVE_AT" in e
            and AI_SESSION_EVIDENCE_EFFECTIVE_AT_ENV in e
            for e in preflight.errors
        ))

    def test_effective_instant_in_future_applies_historical_rule(self) -> None:
        os.environ[AI_SESSION_EVIDENCE_EFFECTIVE_AT_ENV] = "2026-12-01T00:00:00Z"
        body = VALID_BODY.replace(
            "| #1128 | LEGACY_UNDECLARED | N/A |",
            f"| #1128 | YES | {EVIDENCE_PATH} |",
        )
        preflight = self.make_preflight(body)
        preflight.check_body()
        self.assertTrue(any(
            "ISSUE_MAPPING_HISTORICAL_RULE" in e for e in preflight.errors
        ))

    def test_effective_instant_at_now_requires_creation_date(self) -> None:
        os.environ[AI_SESSION_EVIDENCE_EFFECTIVE_AT_ENV] = "2026-11-29T00:00:00Z"
        preflight = self.make_preflight(
            now=datetime(2026, 11, 29, tzinfo=timezone.utc)
        )
        preflight.check_body()
        self.assertTrue(any(
            "ISSUE_MAPPING_CREATION_DATE_REQUIRED" in e for e in preflight.errors
        ))

    def test_backticks_around_ai_status_are_rejected(self) -> None:
        preflight = self.make_preflight(VALID_BODY.replace("\nYES\n", "\n`YES`\n", 1))
        preflight.check_body()
        self.assertTrue(any("AI_ASSISTED_WORK" in e for e in preflight.errors))

    def test_missing_evidence_file_fails(self) -> None:
        body = VALID_BODY.replace(
            EVIDENCE_PATH, "scripts/governance/session_evidence/missing.md"
        )
        preflight = self.make_preflight(body)
        preflight.check_body()
        self.assertTrue(any("SESSION_EVIDENCE_PATH" in e for e in preflight.errors))

    def test_present_unexpired_claim_passes(self) -> None:
        make_claim_repo(self.root)
        preflight = self.make_preflight()
        preflight.check_local_claim()
        self.assertEqual(preflight.errors, [])

    def test_expired_claim_fails_with_distinct_code(self) -> None:
        make_claim_repo(self.root, status="EXPIRED")
        preflight = self.make_preflight()
        preflight.check_local_claim()
        self.assertTrue(any("AID_ALREADY_CLAIMED" in e for e in preflight.errors))
        self.assertFalse(any("WORK_ITEM_ID_UNREGISTERED" in e for e in preflight.errors))

    def test_absent_claim_id_fails_as_unregistered(self) -> None:
        make_claim_repo(self.root)
        preflight = self.make_preflight(work_item="AID-2026-999")
        preflight.check_local_claim()
        self.assertTrue(any(
            "WORK_ITEM_ID_UNREGISTERED" in e for e in preflight.errors
        ))

    def test_none_with_empty_mapping_table_passes_body_checks(self) -> None:
        body = VALID_BODY.replace("- #1128", "NONE").replace(
            "| #1128 | LEGACY_UNDECLARED | N/A |", ""
        )
        preflight = self.make_preflight(body)
        preflight.check_body()
        self.assertFalse(any(
            "RELATED_ISSUES:" in e or "ISSUE_MAPPING:" in e
            for e in preflight.errors
        ))

    def test_empty_related_issue_field_fails(self) -> None:
        preflight = self.make_preflight(VALID_BODY.replace("- #1128", ""))
        preflight.check_body()
        self.assertTrue(any("RELATED_ISSUES:" in e for e in preflight.errors))

    def test_malformed_none_fails(self) -> None:
        preflight = self.make_preflight(VALID_BODY.replace("- #1128", "NONE, #1128"))
        preflight.check_body()
        self.assertTrue(any("RELATED_ISSUES:" in e for e in preflight.errors))

    def test_owning_issue_none_alias_fails(self) -> None:
        body = VALID_BODY.replace(
            "## Related issue(s)\n\n- #1128", "## Owning Issue\n\nNONE"
        )
        preflight = self.make_preflight(body)
        preflight.check_body()
        self.assertTrue(any("RELATED_ISSUES:" in e for e in preflight.errors))

    def test_none_with_mapping_row_fails(self) -> None:
        preflight = self.make_preflight(VALID_BODY.replace("- #1128", "NONE"))
        preflight.check_body()
        self.assertTrue(any("ISSUE_MAPPING:" in e for e in preflight.errors))

    def test_none_without_mapping_table_fails(self) -> None:
        body = VALID_BODY.replace("- #1128", "NONE").replace(
            "| Related Issue | Issue AI-assisted work | "
            "Evidence refs for this Issue |\n| --- | --- | --- |\n"
            f"| #1128 | YES | {EVIDENCE_PATH} |\n",
            "",
        )
        preflight = self.make_preflight(body)
        preflight.check_body()
        self.assertTrue(any("ISSUE_MAPPING:" in e for e in preflight.errors))

    # New regression coverage for Issue #1772.

    def test_base_ref_missing_is_incomplete_exit_two(self) -> None:
        make_claim_repo(self.root)
        preflight = self.make_preflight(base_ref="refs/heads/does-not-exist")
        self.assertEqual(preflight.run(), 2)
        self.assertTrue(any(
            "WORK_ITEM_ID_BASE_INCOMPLETE" in e for e in preflight.errors
        ))

    def test_base_tree_ownership_without_claim_passes_claim_check(self):
        from pathlib import Path
        from scripts.ci import check_work_item_claims as claim_checker
        from scripts.ci import precheck_pr_body as precheck_module

        work_item = "AID-2026-385"
        make_claim_repo(self.root)

        a_ref = f"{precheck_module.AID_CLAIM_REF_PREFIX}{work_item}"
        git(self.root, "update-ref", "-d", a_ref)

        manifest_path = (
            Path(claim_checker.MANIFEST_ROOT)
            / work_item
            / "manifest.yaml"
        )
        manifest_file = self.root / manifest_path
        manifest_file.parent.mkdir(parents=True, exist_ok=True)
        manifest_file.write_text(
            f"work_item_id: {work_item}\n"
            "title: Base-owned work item\n",
            encoding="utf-8",
        )
        git(self.root, "add", str(manifest_path))
        git(
            self.root,
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.invalid",
            "commit",
            "-m",
            "add base-owned work-item manifest",
        )
        git(
            self.root,
            "update-ref",
            "refs/remotes/origin/main",
            git(self.root, "rev-parse", "HEAD"),
        )

        preflight = self.make_preflight(
            body=VALID_BODY,
            work_item=work_item,
            pull_request=1620,
        )

        self.assertEqual(preflight.run(), 0)
        self.assertEqual(preflight.errors, [])

    def test_base_owned_id_with_a_claim_is_tree_mismatch(self) -> None:
        make_claim_repo(self.root)
        manifest = self.root / "14-ai-development/work-items/AID-2026-385/manifest.yaml"
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text("work_item_id: AID-2026-385\n", encoding="utf-8")
        git(self.root, "add", "14-ai-development/work-items/AID-2026-385/manifest.yaml")
        git(self.root, "commit", "-q", "-m", "base owns claimed id")
        base_sha = git(self.root, "rev-parse", "HEAD")
        git(self.root, "update-ref", "refs/remotes/origin/main", base_sha)
        preflight = self.make_preflight()
        preflight.check_local_claim()
        self.assertTrue(any("CLAIM_TREE_MISMATCH" in e for e in preflight.errors))

    def test_pull_request_binding_uses_authoritative_record(self) -> None:
        make_claim_repo(self.root, pull_request=1620)
        preflight = self.make_preflight(pull_request=9999)
        preflight.check_local_claim()
        self.assertTrue(any("CLAIM_INVALID" in e for e in preflight.errors))

    def test_unreadable_a_record_is_incomplete(self) -> None:
        make_claim_repo(self.root)
        git(
            self.root,
            "update-ref",
            f"{AID_CLAIM_REF_PREFIX}AID-2026-385",
            git(self.root, "rev-parse", "refs/remotes/origin/main"),
        )
        preflight = self.make_preflight()
        preflight.check_local_claim()
        self.assertTrue(any(
            "WORK_ITEM_ID_CLAIM_INCOMPLETE" in e for e in preflight.errors
        ))


    def test_b_projection_without_a_or_base_ownership_is_not_authoritative(self):
        from unittest.mock import patch
        from scripts.ci import check_work_item_claims as claim_checker
        from scripts.ci import precheck_pr_body as precheck_module

        work_item = "AID-2026-385"
        make_claim_repo(self.root)

        a_ref = f"{precheck_module.AID_CLAIM_REF_PREFIX}{work_item}"
        claim_sha = git(self.root, "rev-parse", a_ref)

        git(self.root, "update-ref", "-d", a_ref)
        git(
            self.root,
            "update-ref",
            f"refs/aid-claims-check/{work_item}",
            claim_sha,
        )

        preflight = self.make_preflight(
            body=VALID_BODY,
            work_item=work_item,
            pull_request=1620,
        )

        with (
            patch.object(
                claim_checker,
                "read_record",
                side_effect=AssertionError("B must not authorize or read a claim"),
            ) as read_record,
            patch.object(
                claim_checker,
                "validate_record",
                side_effect=AssertionError("B must not authorize or validate a claim"),
            ) as validate_record,
        ):
            self.assertEqual(preflight.run(), 1)

        self.assertTrue(
            any("WORK_ITEM_ID_UNREGISTERED" in error for error in preflight.errors),
            preflight.errors,
        )
        read_record.assert_not_called()
        validate_record.assert_not_called()

    def test_valid_a_record_wins_when_b_points_to_a_different_sha(self):
        from unittest.mock import patch
        from scripts.ci import check_work_item_claims as claim_checker
        from scripts.ci import precheck_pr_body as precheck_module

        work_item = "AID-2026-385"
        pull_request = 1620
        make_claim_repo(
            self.root,
            status="CLAIMED",
            pull_request=pull_request,
        )

        a_ref = f"{precheck_module.AID_CLAIM_REF_PREFIX}{work_item}"
        a_sha = git(self.root, "rev-parse", a_ref)
        base_sha = git(self.root, "rev-parse", "refs/remotes/origin/main")

        self.assertNotEqual(a_sha, base_sha)
        git(
            self.root,
            "update-ref",
            f"refs/aid-claims-check/{work_item}",
            base_sha,
        )

        preflight = self.make_preflight(
            body=VALID_BODY,
            work_item=work_item,
            pull_request=pull_request,
        )

        original_read_record = claim_checker.read_record
        with patch.object(
            claim_checker,
            "read_record",
            wraps=original_read_record,
        ) as read_record:
            self.assertEqual(preflight.run(), 0)

        self.assertEqual(preflight.errors, [])
        read_record.assert_called()
        self.assertEqual(read_record.call_args_list[0].args[0], a_sha)

    def test_base_a_and_differing_b_produce_authoritative_tree_mismatch(self):
        from pathlib import Path
        from unittest.mock import patch
        from scripts.ci import check_work_item_claims as claim_checker
        from scripts.ci import precheck_pr_body as precheck_module

        work_item = "AID-2026-385"
        make_claim_repo(self.root)

        a_ref = f"{precheck_module.AID_CLAIM_REF_PREFIX}{work_item}"
        a_sha = git(self.root, "rev-parse", a_ref)
        seed_sha = git(self.root, "rev-parse", "refs/remotes/origin/main")

        manifest_path = (
            Path(claim_checker.MANIFEST_ROOT)
            / work_item
            / "manifest.yaml"
        )
        manifest_file = self.root / manifest_path
        manifest_file.parent.mkdir(parents=True, exist_ok=True)
        manifest_file.write_text(
            f"work_item_id: {work_item}\n"
            "title: Base-owned work item\n",
            encoding="utf-8",
        )
        git(self.root, "add", str(manifest_path))
        git(
            self.root,
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.invalid",
            "commit",
            "-m",
            "add base-owned work-item manifest",
        )
        base_sha = git(self.root, "rev-parse", "HEAD")
        git(self.root, "update-ref", "refs/remotes/origin/main", base_sha)

        git(
            self.root,
            "update-ref",
            f"refs/aid-claims-check/{work_item}",
            seed_sha,
        )
        self.assertNotEqual(seed_sha, a_sha)
        self.assertNotEqual(seed_sha, base_sha)

        preflight = self.make_preflight(
            body=VALID_BODY,
            work_item=work_item,
            pull_request=1620,
        )

        with (
            patch.object(
                claim_checker,
                "read_record",
                side_effect=AssertionError(
                    "D+A mismatch must be detected before reading A"
                ),
            ) as read_record,
            patch.object(
                claim_checker,
                "validate_record",
                side_effect=AssertionError(
                    "D+A mismatch must be detected before validating A"
                ),
            ) as validate_record,
        ):
            self.assertEqual(preflight.run(), 1)

        self.assertEqual(len(preflight.errors), 1, preflight.errors)
        self.assertIn("CLAIM_TREE_MISMATCH", preflight.errors[0])
        self.assertIn(
            f"the id is already present in the base tree at {manifest_path.as_posix()}; "
            "a claim cannot authorise an id the tree already owns",
            preflight.errors[0],
        )
        read_record.assert_not_called()
        validate_record.assert_not_called()


if __name__ == "__main__":
    unittest.main()
