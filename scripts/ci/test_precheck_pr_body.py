from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from scripts.ci.precheck_pr_body import (
    AI_SESSION_EVIDENCE_EFFECTIVE_AT_ENV,
    ALLOCATION_REF_PREFIX,
    CLAIM_LEDGER,
    CLAIM_REF,
    Preflight,
)


REPOSITORY = "oahcom/AiMemoryBrainArchitecture"

LEDGER_HEADER = """\
schema_version: 2
registry:
  repository: oahcom/AiMemoryBrainArchitecture
  canonical_branch: work-item-claims
  canonical_path: 14-ai-development/work-items/registry/work-item-claims.yaml
  policy: atomic-single-owner
  created_at: '2026-11-28T04:53:18Z'
  updated_at: '2026-11-29T07:15:00Z'
claims:
"""

CLAIM_ENTRY = """\
- work_item_id: AID-2026-385
  status: CLAIMED
  repository: oahcom/AiMemoryBrainArchitecture
  pull_request: 1620
  owner_work_item: AID-2026-385
  claimed_at: '2026-11-29T06:56:55Z'
  updated_at: '2026-11-29T06:56:55Z'
  expires_at: '2026-12-13T06:56:55Z'
  head_sha: null
  merge_commit_sha: null
  reservation:
    method: git-ref
    ref: refs/heads/work-item-claims
    ref_commit_sha: null
  evidence:
  - type: pull-request
    reference: https://github.com/oahcom/AiMemoryBrainArchitecture/pull/1620
    description: Authoritative claim request
  history: []
"""

ALLOCATION_RECORD_TEMPLATE = """\
claim:
  work_item_id: AID-2026-385
  pull_request_number: {pull_request}
"""

EVIDENCE_PATH = (
    "scripts/governance/session_evidence/session.md"
)

# The mapping row is historical because the test clock precedes the
# effective instant. The PR itself can still be AI-assisted and provide
# session evidence; those are separate requirements.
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


def make_claim_repo(root: Path, ledger: str) -> None:
    subprocess.run(
        ["git", "init", "-q", str(root)],
        check=True,
    )
    git(root, "config", "user.name", "Preflight Test")
    git(root, "config", "user.email", "test@example.invalid")

    (root / "seed.txt").write_text("seed\n", encoding="utf-8")
    git(root, "add", "seed.txt")
    git(root, "commit", "-q", "-m", "initial commit")
    git(root, "checkout", "-q", "-b", "work-item-claims")

    ledger_path = root / CLAIM_LEDGER
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    ledger_path.write_text(ledger, encoding="utf-8")
    git(root, "add", CLAIM_LEDGER)
    git(root, "commit", "-q", "-m", "add work-item claims")

    head = git(root, "rev-parse", "HEAD")
    git(root, "update-ref", CLAIM_REF, head)

    record_path = (
        root
        / "scripts/ci/aid-claims/records/AID-2026-385.yaml"
    )
    record_path.parent.mkdir(parents=True, exist_ok=True)
    record_path.write_text(
        ALLOCATION_RECORD_TEMPLATE.format(pull_request=1620),
        encoding="utf-8",
    )
    git(root, "add", "scripts/ci/aid-claims/records/AID-2026-385.yaml")
    git(root, "commit", "-q", "-m", "add A-side allocation record")
    git(root, "update-ref", f"{ALLOCATION_REF_PREFIX}AID-2026-385", "HEAD")


@unittest.skipUnless(shutil.which("git"), "git is required for claim-ledger tests")
class PrecheckPRBodyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

        self.environment = patch.dict(
            os.environ,
            {
                AI_SESSION_EVIDENCE_EFFECTIVE_AT_ENV:
                    "2099-01-01T00:00:00Z"
            },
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
        )

    def test_conformant_body_passes(self) -> None:
        make_claim_repo(self.root, LEDGER_HEADER + CLAIM_ENTRY)
        preflight = self.make_preflight()
        self.assertEqual(preflight.run(), 0)

    def test_missing_mapping_table_fails(self) -> None:
        body = VALID_BODY.replace(
            (
                "| Related Issue | Issue AI-assisted work | "
                "Evidence refs for this Issue |\n"
                "| --- | --- | --- |\n"
                f"| #1128 | LEGACY_UNDECLARED | N/A |\n"
            ),
            "",
        )
        preflight = self.make_preflight(body)
        preflight.check_body()
        self.assertTrue(
            any("ISSUE_MAPPING" in error for error in preflight.errors),
            preflight.errors,
        )

    def test_comma_separated_issues_with_two_row_table_fails_on_duplicate_row(
        self,
    ) -> None:
        body = VALID_BODY.replace(
            "- #1128",
            "- #1128, #1139",
        ).replace(
            "| #1128 | LEGACY_UNDECLARED | N/A |",
            (
                "| #1128 | LEGACY_UNDECLARED | N/A |\n"
                "| #1128 | LEGACY_UNDECLARED | N/A |"
            ),
        )
        preflight = self.make_preflight(body)
        preflight.check_body()
        self.assertTrue(
            any("ISSUE_MAPPING" in error for error in preflight.errors),
            preflight.errors,
        )

    def test_duplicate_related_issue_sections_use_first(self) -> None:
        body = VALID_BODY + "\n## Related issue(s)\n\n- #9999\n"
        preflight = self.make_preflight(body)
        preflight.check_body()
        self.assertFalse(
            any("9999" in error for error in preflight.errors),
            preflight.errors,
        )

    def test_yes_without_evidence_path_fails(self) -> None:
        body = VALID_BODY.replace(
            f"\n{EVIDENCE_PATH}\n",
            "\nN/A\n",
        )
        preflight = self.make_preflight(body)
        preflight.check_body()
        self.assertTrue(
            any(
                "SESSION_EVIDENCE_REQUIRED" in error
                for error in preflight.errors
            ),
            preflight.errors,
        )

    def test_legacy_undeclared_mapping_with_na_passes(self) -> None:
        body = VALID_BODY.replace(
            "\nYES\n",
            "\nNO\n",
            1,
        ).replace(
            f"\n{EVIDENCE_PATH}\n",
            "\nN/A\n",
            1,
        )
        preflight = self.make_preflight(body)
        preflight.check_body()
        self.assertFalse(
            any(
                "ISSUE_MAPPING" in error
                or "SESSION_EVIDENCE" in error
                for error in preflight.errors
            ),
            preflight.errors,
        )

    def test_historical_issue_legacy_undeclared_with_na_passes(self) -> None:
        preflight = self.make_preflight()
        preflight.check_body()
        self.assertFalse(
            any(
                "ISSUE_MAPPING_HISTORICAL_RULE" in error
                for error in preflight.errors
            ),
            preflight.errors,
        )

    def test_historical_issue_yes_fails_with_historical_rule_code(self) -> None:
        body = VALID_BODY.replace(
            "| #1128 | LEGACY_UNDECLARED | N/A |",
            f"| #1128 | YES | {EVIDENCE_PATH} |",
        )
        preflight = self.make_preflight(body)
        preflight.check_body()
        self.assertTrue(
            any(
                "ISSUE_MAPPING_HISTORICAL_RULE" in error
                and "Issue #1128" in error
                for error in preflight.errors
            ),
            preflight.errors,
        )

    def test_historical_issue_no_fails(self) -> None:
        body = VALID_BODY.replace(
            "| #1128 | LEGACY_UNDECLARED | N/A |",
            "| #1128 | NO | N/A |",
        )
        preflight = self.make_preflight(body)
        preflight.check_body()
        self.assertTrue(
            any(
                "ISSUE_MAPPING_HISTORICAL_RULE" in error
                and "Issue #1128" in error
                for error in preflight.errors
            ),
            preflight.errors,
        )

    def test_historical_issue_with_multiple_evidence_paths_fails(self) -> None:
        body = VALID_BODY.replace(
            "| #1128 | LEGACY_UNDECLARED | N/A |",
            (
                f"| #1128 | LEGACY_UNDECLARED | "
                f"{EVIDENCE_PATH}; {EVIDENCE_PATH} |"
            ),
        )
        preflight = self.make_preflight(body)
        preflight.check_body()
        self.assertTrue(
            any(
                "ISSUE_MAPPING: Issue #1128: LEGACY_UNDECLARED requires N/A" in error
                for error in preflight.errors
            ),
            preflight.errors,
        )

    def test_effective_instant_is_read_from_environment(self) -> None:
        os.environ[AI_SESSION_EVIDENCE_EFFECTIVE_AT_ENV] = (
            "2026-11-28T00:00:00Z"
        )
        preflight = self.make_preflight()
        preflight.check_body()
        self.assertTrue(
            any(
                "ISSUE_MAPPING_CREATION_DATE_REQUIRED" in error
                for error in preflight.errors
            ),
            preflight.errors,
        )

    def test_unparseable_effective_instant_is_a_violation(self) -> None:
        os.environ[AI_SESSION_EVIDENCE_EFFECTIVE_AT_ENV] = (
            "not-a-timestamp"
        )
        preflight = self.make_preflight()
        preflight.check_body()
        self.assertTrue(
            any(
                "ISSUE_MAPPING_EFFECTIVE_AT" in error
                and AI_SESSION_EVIDENCE_EFFECTIVE_AT_ENV in error
                for error in preflight.errors
            ),
            preflight.errors,
        )

    def test_effective_instant_in_future_applies_historical_rule(self) -> None:
        os.environ[AI_SESSION_EVIDENCE_EFFECTIVE_AT_ENV] = (
            "2026-12-01T00:00:00Z"
        )
        preflight = self.make_preflight()
        body = VALID_BODY.replace(
            "| #1128 | LEGACY_UNDECLARED | N/A |",
            f"| #1128 | YES | {EVIDENCE_PATH} |",
        )
        preflight = self.make_preflight(body)
        preflight.check_body()
        self.assertTrue(
            any(
                "ISSUE_MAPPING_HISTORICAL_RULE" in error
                for error in preflight.errors
            ),
            preflight.errors,
        )

    def test_effective_instant_at_now_requires_creation_date(self) -> None:
        os.environ[AI_SESSION_EVIDENCE_EFFECTIVE_AT_ENV] = (
            "2026-11-29T00:00:00Z"
        )
        preflight = self.make_preflight(
            now=datetime(2026, 11, 29, tzinfo=timezone.utc)
        )
        preflight.check_body()
        self.assertTrue(
            any(
                "ISSUE_MAPPING_CREATION_DATE_REQUIRED" in error
                for error in preflight.errors
            ),
            preflight.errors,
        )

    def test_backticks_around_ai_status_are_rejected(self) -> None:
        body = VALID_BODY.replace(
            "\nYES\n",
            "\n`YES`\n",
            1,
        )
        preflight = self.make_preflight(body)
        preflight.check_body()
        self.assertTrue(
            any("AI_ASSISTED_WORK" in error for error in preflight.errors),
            preflight.errors,
        )

    def test_missing_evidence_file_fails(self) -> None:
        body = VALID_BODY.replace(
            EVIDENCE_PATH,
            "scripts/governance/session_evidence/missing.md",
        )
        preflight = self.make_preflight(body)
        preflight.check_body()
        self.assertTrue(
            any(
                "SESSION_EVIDENCE_PATH" in error
                for error in preflight.errors
            ),
            preflight.errors,
        )

    def test_present_unexpired_claim_passes(self) -> None:
        make_claim_repo(self.root, LEDGER_HEADER + CLAIM_ENTRY)
        preflight = self.make_preflight()
        preflight.check_local_claim()
        self.assertEqual(preflight.errors, [])

    def test_missing_allocation_ref_fails_closed(self) -> None:
        make_claim_repo(self.root, LEDGER_HEADER + CLAIM_ENTRY)
        git(self.root, "update-ref", "-d", f"{ALLOCATION_REF_PREFIX}AID-2026-385")
        preflight = self.make_preflight()
        preflight.check_local_claim()
        self.assertTrue(
            any(
                "WORK_ITEM_ID_ALLOCATION_UNAVAILABLE" in error
                for error in preflight.errors
            ),
            preflight.errors,
        )

    def test_missing_allocation_record_fails_closed(self) -> None:
        make_claim_repo(self.root, LEDGER_HEADER + CLAIM_ENTRY)
        initial_commit = git(self.root, "rev-list", "--max-parents=0", "HEAD")
        git(
            self.root,
            "update-ref",
            f"{ALLOCATION_REF_PREFIX}AID-2026-385",
            initial_commit,
        )
        preflight = self.make_preflight()
        preflight.check_local_claim()
        self.assertTrue(
            any(
                "WORK_ITEM_ID_ALLOCATION_UNAVAILABLE" in error
                for error in preflight.errors
            ),
            preflight.errors,
        )

    def test_unbound_allocation_pr_fails_closed(self) -> None:
        make_claim_repo(self.root, LEDGER_HEADER + CLAIM_ENTRY)
        record_path = (
            self.root
            / "scripts/ci/aid-claims/records/AID-2026-385.yaml"
        )
        record_path.write_text(
            ALLOCATION_RECORD_TEMPLATE.format(pull_request="null"),
            encoding="utf-8",
        )
        git(self.root, "add", "scripts/ci/aid-claims/records/AID-2026-385.yaml")
        git(self.root, "commit", "-q", "-m", "remove A-side PR binding")
        git(
            self.root,
            "update-ref",
            f"{ALLOCATION_REF_PREFIX}AID-2026-385",
            "HEAD",
        )
        preflight = self.make_preflight()
        preflight.check_local_claim()
        self.assertTrue(
            any(
                "WORK_ITEM_ID_ALLOCATION_PR_UNBOUND" in error
                for error in preflight.errors
            ),
            preflight.errors,
        )

    def test_allocation_pr_mismatch_fails_closed(self) -> None:
        make_claim_repo(self.root, LEDGER_HEADER + CLAIM_ENTRY)
        record_path = (
            self.root
            / "scripts/ci/aid-claims/records/AID-2026-385.yaml"
        )
        record_path.write_text(
            ALLOCATION_RECORD_TEMPLATE.format(pull_request=9999),
            encoding="utf-8",
        )
        git(self.root, "add", "scripts/ci/aid-claims/records/AID-2026-385.yaml")
        git(self.root, "commit", "-q", "-m", "change A-side PR binding")
        git(
            self.root,
            "update-ref",
            f"{ALLOCATION_REF_PREFIX}AID-2026-385",
            "HEAD",
        )
        preflight = self.make_preflight()
        preflight.check_local_claim()
        self.assertTrue(
            any(
                "WORK_ITEM_ID_ALLOCATION_PR_MISMATCH" in error
                for error in preflight.errors
            ),
            preflight.errors,
        )

    def test_ledger_pr_unbound_fails_closed(self) -> None:
        unbound = CLAIM_ENTRY.replace("  pull_request: 1620\n", "")
        make_claim_repo(self.root, LEDGER_HEADER + unbound)
        preflight = self.make_preflight()
        preflight.check_local_claim()
        self.assertTrue(
            any(
                "WORK_ITEM_ID_LEDGER_PR_UNBOUND" in error
                for error in preflight.errors
            ),
            preflight.errors,
        )

    def test_ledger_pr_mismatch_fails_closed(self) -> None:
        mismatched = CLAIM_ENTRY.replace(
            "  pull_request: 1620\n",
            "  pull_request: 9999\n",
        )
        make_claim_repo(self.root, LEDGER_HEADER + mismatched)
        preflight = self.make_preflight()
        preflight.check_local_claim()
        self.assertTrue(
            any(
                "WORK_ITEM_ID_CLAIM_PR_MISMATCH" in error
                for error in preflight.errors
            ),
            preflight.errors,
        )

    def test_expired_claim_fails_with_distinct_code(self) -> None:
        expired = CLAIM_ENTRY.replace(
            "'2026-12-13T06:56:55Z'",
            "'2000-12-13T06:56:55Z'",
        )
        make_claim_repo(self.root, LEDGER_HEADER + expired)
        preflight = self.make_preflight()
        preflight.check_local_claim()
        self.assertTrue(
            any(
                "WORK_ITEM_ID_CLAIM_EXPIRED" in error
                for error in preflight.errors
            ),
            preflight.errors,
        )
        self.assertTrue(
            any(
                "2000-12-13T06:56:55Z" in error
                for error in preflight.errors
            ),
            preflight.errors,
        )
        self.assertFalse(
            any(
                "WORK_ITEM_ID_UNREGISTERED" in error
                for error in preflight.errors
            ),
            preflight.errors,
        )

    def test_absent_claim_id_fails_as_unregistered(self) -> None:
        make_claim_repo(self.root, LEDGER_HEADER + CLAIM_ENTRY)
        preflight = self.make_preflight(work_item="AID-2026-999")
        preflight.check_local_claim()
        self.assertTrue(
            any(
                "WORK_ITEM_ID_ALLOCATION_UNAVAILABLE" in error
                for error in preflight.errors
            ),
            preflight.errors,
        )

    def test_none_with_empty_mapping_table_passes_body_checks(self) -> None:
        body = VALID_BODY.replace(
            "- #1128",
            "NONE",
        ).replace(
            "| #1128 | LEGACY_UNDECLARED | N/A |",
            "",
        )
        preflight = self.make_preflight(body)
        preflight.check_body()
        self.assertFalse(
            any(
                "RELATED_ISSUES:" in error
                or "ISSUE_MAPPING:" in error
                for error in preflight.errors
            ),
            preflight.errors,
        )

    def test_empty_related_issue_field_fails(self) -> None:
        body = VALID_BODY.replace("- #1128", "")
        preflight = self.make_preflight(body)
        preflight.check_body()
        self.assertTrue(
            any("RELATED_ISSUES:" in error for error in preflight.errors),
            preflight.errors,
        )

    def test_malformed_none_fails(self) -> None:
        body = VALID_BODY.replace("- #1128", "NONE, #1128")
        preflight = self.make_preflight(body)
        preflight.check_body()
        self.assertTrue(
            any("RELATED_ISSUES:" in error for error in preflight.errors),
            preflight.errors,
        )

    def test_owning_issue_none_alias_fails(self) -> None:
        body = VALID_BODY.replace(
            "## Related issue(s)\n\n- #1128",
            "## Owning Issue\n\nNONE",
        )
        preflight = self.make_preflight(body)
        preflight.check_body()
        self.assertTrue(
            any("RELATED_ISSUES:" in error for error in preflight.errors),
            preflight.errors,
        )

    def test_none_with_mapping_row_fails(self) -> None:
        body = VALID_BODY.replace("- #1128", "NONE")
        preflight = self.make_preflight(body)
        preflight.check_body()
        self.assertTrue(
            any("ISSUE_MAPPING:" in error for error in preflight.errors),
            preflight.errors,
        )

    def test_none_without_mapping_table_fails(self) -> None:
        body = VALID_BODY.replace(
            "- #1128",
            "NONE",
        ).replace(
            (
                "| Related Issue | Issue AI-assisted work | "
                "Evidence refs for this Issue |\n"
                "| --- | --- | --- |\n"
                f"| #1128 | YES | {EVIDENCE_PATH} |\n"
            ),
            "",
        )
        preflight = self.make_preflight(body)
        preflight.check_body()
        self.assertTrue(
            any("ISSUE_MAPPING:" in error for error in preflight.errors),
            preflight.errors,
        )


if __name__ == "__main__":
    unittest.main()
