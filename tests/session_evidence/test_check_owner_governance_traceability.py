from __future__ import annotations

import io
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
CI_DIR = SCRIPTS_DIR / "ci"

for candidate in (str(SCRIPTS_DIR), str(CI_DIR)):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

import check_owner_governance_traceability as checker


STEWARD = "user-authorized operator (delegated by account owner)"


def governed_frontmatter(
    *,
    role: str = "work-record",
    steward: str | None = STEWARD,
    decision_status: str = "Draft",
    approver: str | None = "NOT_ASSIGNED",
) -> str:
    steward_line = (
        f'  steward: "{steward}"\n'
        if steward is not None
        else ""
    )

    approver_line = (
        f'      approver: "{approver}"\n'
        if approver is not None
        else ""
    )

    return (
        "---\n"
        "document_metadata:\n"
        "  domain: ai-development\n"
        f"  role: {role}\n"
        f"{steward_line}"
        "  lifecycle:\n"
        "    approval:\n"
        f"      decision_status: {decision_status}\n"
        f"{approver_line}"
        "---\n"
    )


def write(root: Path, relative: str, content: str) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def git_commit(root: Path, message: str) -> str:
    git(root, "add", "-A")
    git(root, "commit", "-m", message)
    return git(root, "rev-parse", "HEAD")


def scan(root: Path):
    paths = checker.markdown_files(root)
    records, text_cache = checker.load_document_records(root, paths)
    return records, text_cache, checker.collect_findings(
        root, records, text_cache
    )


class OwnerGovernanceTraceabilityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()

    def tearDown(self):
        self.temp.cleanup()

    def codes_and_paths(self, findings):
        return {
            (finding.code, finding.path)
            for finding in findings
        }

    def test_canonical_approver_is_offline_verifiable(self):
        write(
            self.root,
            "approved-canonical.md",
            governed_frontmatter(
                decision_status="Approved",
                approver="USER-PRINCIPAL-DELEGATED",
            ),
        )
        _, _, findings = scan(self.root)
        self.assertNotIn(
            (
                "APPROVAL_AUTHORITY_UNRESOLVED",
                "approved-canonical.md",
            ),
            self.codes_and_paths(findings),
        )

    def test_repository_decision_record_path_is_offline_verifiable(self):
        write(
            self.root,
            "decisions/approval.md",
            governed_frontmatter(role="decision-record"),
        )
        write(
            self.root,
            "approved-by-path.md",
            governed_frontmatter(
                decision_status="Approved",
                approver="decisions/approval.md#approval",
            ),
        )
        _, _, findings = scan(self.root)
        self.assertNotIn(
            (
                "APPROVAL_AUTHORITY_UNRESOLVED",
                "approved-by-path.md",
            ),
            self.codes_and_paths(findings),
        )

    def test_numbered_external_issue_authority_is_reported(self):
        write(
            self.root,
            "approved-external.md",
            governed_frontmatter(
                decision_status="Approved",
                approver=(
                    "Project Owner delegate under Issue #305 "
                    "comment 7042461592"
                ),
            ),
        )
        _, _, findings = scan(self.root)
        matching = [
            finding for finding in findings
            if finding.code == "APPROVAL_AUTHORITY_UNRESOLVED"
        ]
        self.assertEqual(len(matching), 1)
        self.assertEqual(matching[0].path, "approved-external.md")
        self.assertEqual(
            matching[0].detail,
            "external authority not verifiable offline",
        )

    def test_unqualified_standing_instruction_is_not_an_approver(self):
        write(
            self.root,
            "approved-standing-instruction.md",
            governed_frontmatter(
                decision_status="Approved",
                approver="standing instruction from the owner",
            ),
        )
        _, _, findings = scan(self.root)
        self.assertIn(
            (
                "APPROVAL_AUTHORITY_UNRESOLVED",
                "approved-standing-instruction.md",
            ),
            self.codes_and_paths(findings),
        )

    def test_bilingual_decision_mirrors_are_one_identity(self):
        content = (
            governed_frontmatter(
                role="decision-record",
                decision_status="Approved",
                approver="USER-PRINCIPAL-DELEGATED",
            )
            + "\nDecision ID: DEC-2026-900\n"
            + "Decision: authorize the controlled merge.\n"
        )
        write(self.root, "docs/en/x.md", content)
        write(self.root, "docs/zh-CN/x.md", content)

        _, _, findings = scan(self.root)
        matching = [
            finding for finding in findings
            if finding.code == "DECISION_UNCONSUMED"
        ]
        self.assertEqual(len(matching), 1)
        self.assertEqual(matching[0].path, "x.md")
        self.assertEqual(
            matching[0].files,
            ("docs/en/x.md", "docs/zh-CN/x.md"),
        )

    def test_census_json_is_not_a_decision_consumer(self):
        content = (
            governed_frontmatter(
                role="decision-record",
                decision_status="Approved",
                approver="USER-PRINCIPAL-DELEGATED",
            )
            + "\nDecision ID: OA-CENSUS-1\n"
        )
        write(
            self.root,
            "00-governance/decisions/census-decision.md",
            content,
        )
        write(
            self.root,
            "14-ai-development/reports/steward-adoption-baseline.json",
            '{"decision": "census-decision", "id": "OA-CENSUS-1"}\n',
        )

        _, _, findings = scan(self.root)
        self.assertIn(
            (
                "DECISION_UNCONSUMED",
                "00-governance/decisions/census-decision.md",
            ),
            self.codes_and_paths(findings),
        )

    def test_draft_decision_is_exempt(self):
        content = (
            governed_frontmatter(
                role="decision-record",
                decision_status="Draft",
            )
            + "\nDecision ID: DEC-DRAFT-1\n"
        )

        write(
            self.root,
            "00-governance/decisions/draft.md",
            content,
        )

        _, _, findings = scan(self.root)

        matching = [
            finding for finding in findings
            if finding.path
            == "00-governance/decisions/draft.md"
        ]

        self.assertEqual(len(matching), 1)

        exemption = matching[0]

        self.assertEqual(
            exemption.code,
            "DECISION_EXEMPT",
        )
        self.assertTrue(exemption.exempt)
        self.assertEqual(exemption.status, "Draft")

        self.assertIn(
            "canonical steward",
            exemption.reason,
        )
        self.assertIn(
            "approver is required only",
            exemption.reason,
        )

        self.assertEqual(
            exemption.as_json()["disposition"],
            "EXEMPT",
        )

        self.assertNotIn(
            (
                "DECISION_UNCONSUMED",
                "00-governance/decisions/draft.md",
            ),
            self.codes_and_paths(findings),
        )

    def test_draft_missing_steward_is_not_exempt(self):
        content = (
            governed_frontmatter(
                role="decision-record",
                decision_status="Draft",
                steward=None,
                approver=None,
            )
            + "\nDecision ID: DEC-DRAFT-MISSING-STEWARD\n"
        )

        write(
            self.root,
            "00-governance/decisions/draft-missing-steward.md",
            content,
        )

        _, _, findings = scan(self.root)

        matching = [
            finding for finding in findings
            if finding.path
            == "00-governance/decisions/draft-missing-steward.md"
        ]

        self.assertEqual(len(matching), 1)

        finding = matching[0]

        self.assertEqual(
            finding.code,
            "DECISION_EXEMPTION_UNJUDGEABLE",
        )
        self.assertFalse(finding.exempt)
        self.assertEqual(finding.status, "Draft")
        self.assertIn(
            "steward",
            finding.reason,
        )
        self.assertIsNone(
            finding.as_json().get("disposition"),
        )

    def test_draft_without_approver_is_exempt_when_steward_is_valid(self):
        content = (
            governed_frontmatter(
                role="decision-record",
                decision_status="Draft",
                approver=None,
            )
            + "\nDecision ID: DEC-DRAFT-NO-APPROVER\n"
        )

        write(
            self.root,
            "00-governance/decisions/draft-no-approver.md",
            content,
        )

        _, _, findings = scan(self.root)

        matching = [
            finding for finding in findings
            if finding.path
            == "00-governance/decisions/draft-no-approver.md"
        ]

        self.assertEqual(len(matching), 1)

        exemption = matching[0]

        self.assertEqual(
            exemption.code,
            "DECISION_EXEMPT",
        )
        self.assertTrue(exemption.exempt)
        self.assertEqual(exemption.status, "Draft")
        self.assertIn(
            "approver is required only",
            exemption.reason,
        )

    def test_governance_register_is_not_a_decision_identity(self):
        content = (
            governed_frontmatter(
                role="governance-register",
                decision_status="Draft",
            )
            + "\n# Decision Register\n"
        )

        write(
            self.root,
            "13-engineering-decisions/decision-register.md",
            content,
        )

        _, _, findings = scan(self.root)

        decision_findings = [
            finding for finding in findings
            if finding.path
            == "13-engineering-decisions/decision-register.md"
            and finding.code in {
                "DECISION_EXEMPT",
                "DECISION_EXEMPTION_UNJUDGEABLE",
                "DECISION_UNCONSUMED",
            }
        ]

        self.assertEqual(decision_findings, [])

    def test_under_review_without_approver_is_explicitly_exempt(self):
        content = """---
document_metadata:
  domain: ai-development
  role: decision-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Under-Review
      evidence_reference:
        - "14-ai-development/work-items/AID-1/session-evidence.md"
      revocation: null
---
Decision ID: DEC-UNDER-REVIEW-1
"""

        write(
            self.root,
            "00-governance/decisions/under-review.md",
            content,
        )

        _, _, findings = scan(self.root)

        matching = [
            finding for finding in findings
            if finding.path
            == "00-governance/decisions/under-review.md"
        ]

        self.assertEqual(len(matching), 1)

        exemption = matching[0]

        self.assertEqual(
            exemption.code,
            "DECISION_EXEMPT",
        )
        self.assertTrue(exemption.exempt)
        self.assertEqual(
            exemption.status,
            "Under-Review",
        )
        self.assertIn(
            "approver is not required",
            exemption.reason,
        )

    def test_under_review_missing_evidence_is_not_exempt(self):
        content = """---
document_metadata:
  domain: ai-development
  role: decision-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Under-Review
      revocation: null
---
Decision ID: DEC-UNDER-REVIEW-MISSING-EVIDENCE
"""

        write(
            self.root,
            "00-governance/decisions/under-review-missing-evidence.md",
            content,
        )

        _, _, findings = scan(self.root)

        matching = [
            finding for finding in findings
            if finding.path
            == "00-governance/decisions/under-review-missing-evidence.md"
        ]

        self.assertEqual(len(matching), 1)

        finding = matching[0]

        self.assertEqual(
            finding.code,
            "DECISION_EXEMPTION_UNJUDGEABLE",
        )
        self.assertFalse(finding.exempt)
        self.assertEqual(
            finding.status,
            "Under-Review",
        )
        self.assertIn(
            "evidence_reference",
            finding.reason,
        )

    def test_noncanonical_steward_is_reported(self):
        write(
            self.root,
            "bad-steward.md",
            governed_frontmatter(steward="someone claiming authority"),
        )
        _, _, findings = scan(self.root)
        self.assertIn(
            ("STEWARD_UNAUTHORIZED", "bad-steward.md"),
            self.codes_and_paths(findings),
        )

    def test_duplicate_steward_parse_error_is_a_finding_not_incomplete(self):
        content = """---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "USER-PRINCIPAL-DELEGATED"
  steward: "not-authorized"
---
Body.
"""
        write(self.root, "duplicate.md", content)

        records, _, findings = scan(self.root)
        self.assertTrue(records["duplicate.md"].governed)
        self.assertTrue(records["duplicate.md"].parse_failed)

        matching = [
            finding for finding in findings
            if finding.code == "STEWARD_UNAUTHORIZED"
        ]
        self.assertEqual(len(matching), 1)
        self.assertEqual(matching[0].path, "duplicate.md")
        self.assertIn("duplicate steward keys", matching[0].detail)
        self.assertEqual(matching[0].files, ("duplicate.md",))

    def test_steward_bilingual_mirrors_report_once_at_canonical_path(self):
        content = governed_frontmatter(steward="noncanonical steward")
        write(
            self.root,
            "00-governance/decisions/merge-auth.md",
            content,
        )
        write(
            self.root,
            "docs/en/00-governance/decisions/merge-auth.md",
            content,
        )
        write(
            self.root,
            "docs/zh-CN/00-governance/decisions/merge-auth.md",
            content,
        )

        _, _, findings = scan(self.root)
        matching = [
            finding for finding in findings
            if finding.code == "STEWARD_UNAUTHORIZED"
        ]
        self.assertEqual(len(matching), 1)
        self.assertEqual(
            matching[0].path,
            "00-governance/decisions/merge-auth.md",
        )
        self.assertEqual(
            matching[0].files,
            (
                "00-governance/decisions/merge-auth.md",
                "docs/en/00-governance/decisions/merge-auth.md",
                "docs/zh-CN/00-governance/decisions/merge-auth.md",
            ),
        )

    def test_steward_dot_language_suffixes_are_grouped(self):
        write(
            self.root,
            "14-ai-development/reports/report.en.md",
            governed_frontmatter(steward="bad value"),
        )
        write(
            self.root,
            "14-ai-development/reports/report.zh-CN.md",
            governed_frontmatter(steward=STEWARD),
        )

        _, _, findings = scan(self.root)
        matching = [
            finding for finding in findings
            if finding.code == "STEWARD_UNAUTHORIZED"
        ]
        self.assertEqual(len(matching), 1)
        self.assertEqual(
            matching[0].path,
            "14-ai-development/reports/report.en.md",
        )
        self.assertEqual(
            matching[0].files,
            ("14-ai-development/reports/report.en.md",),
        )

    def test_steward_mirror_only_group_uses_existing_file_path(self):
        write(
            self.root,
            "14-ai-development/reports/mirror-only.en.md",
            governed_frontmatter(steward="bad value"),
        )
        write(
            self.root,
            "14-ai-development/reports/mirror-only.zh-CN.md",
            governed_frontmatter(steward="bad value"),
        )
        _, _, findings = scan(self.root)
        matching = [
            finding for finding in findings
            if finding.code == "STEWARD_UNAUTHORIZED"
        ]
        self.assertEqual(len(matching), 1)
        self.assertEqual(
            matching[0].path,
            "14-ai-development/reports/mirror-only.en.md",
        )
        self.assertTrue((self.root / matching[0].path).is_file())
        self.assertEqual(
            matching[0].files,
            (
                "14-ai-development/reports/mirror-only.en.md",
                "14-ai-development/reports/mirror-only.zh-CN.md",
            ),
        )

    def test_distinct_work_item_documents_remain_distinct_steward_findings(self):
        for name in (
            "evidence.md",
            "prompt-v1.md",
            "session-evidence.md",
        ):
            write(
                self.root,
                f"14-ai-development/work-items/AID-2026-013/{name}",
                governed_frontmatter(steward="bad value"),
            )

        _, _, findings = scan(self.root)
        matching = [
            finding for finding in findings
            if finding.code == "STEWARD_UNAUTHORIZED"
        ]
        self.assertEqual(len(matching), 3)
        self.assertEqual(
            {finding.path for finding in matching},
            {
                "14-ai-development/work-items/AID-2026-013/evidence.md",
                "14-ai-development/work-items/AID-2026-013/prompt-v1.md",
                "14-ai-development/work-items/AID-2026-013/session-evidence.md",
            },
        )

    def test_fenced_code_steward_example_is_ignored(self):
        write(
            self.root,
            "example.md",
            """# Example

```yaml
document_metadata:
  steward: "not-authorized"
  steward: "also-not-authorized"
```
""",
        )
        _, _, findings = scan(self.root)
        self.assertNotIn(
            ("STEWARD_UNAUTHORIZED", "example.md"),
            self.codes_and_paths(findings),
        )

    def test_flat_frontmatter_is_not_treated_as_governed_metadata(self):
        write(
            self.root,
            "flat.md",
            """---
role: work-record
steward: "not-authorized"
---
Ordinary flat frontmatter.
""",
        )
        records, _, findings = scan(self.root)
        self.assertIsNone(records["flat.md"].metadata)
        self.assertFalse(records["flat.md"].governed)
        self.assertFalse(records["flat.md"].parse_failed)
        self.assertEqual(findings, [])

    def test_aid_2026_264_style_manifest_and_index_consume_decision(self):
        decision = (
            governed_frontmatter(
                role="decision-record",
                decision_status="Approved",
                approver="USER-PRINCIPAL-DELEGATED",
            )
            + "\nDecision ID: DEC-AID-264\n"
        )
        write(
            self.root,
            "00-governance/decisions/aid-264.md",
            decision,
        )
        write(
            self.root,
            "14-ai-development/work-items/AID-2026-264/manifest.yaml",
            "work_item_id: AID-2026-264\nsource_decision: DEC-AID-264\n",
        )
        write(
            self.root,
            "14-ai-development/work-items/INDEX.md",
            "| AID-2026-264 | DEC-AID-264 | consumed |\n",
        )

        _, _, findings = scan(self.root)
        self.assertNotIn(
            (
                "DECISION_UNCONSUMED",
                "00-governance/decisions/aid-264.md",
            ),
            self.codes_and_paths(findings),
        )

    def test_baseline_new_and_stale_entries_both_fail_exact_set(self):
        write(
            self.root,
            "bad.md",
            governed_frontmatter(steward="bad steward"),
        )
        baseline = self.root / "baseline.txt"
        baseline.write_text(
            "# measured\n"
            "STEWARD_UNAUTHORIZED\tstale.md\n",
            encoding="utf-8",
        )
        args = SimpleNamespace(
            root=self.root,
            baseline=baseline,
            write_baseline=None,
            require_changed=None,
            json=False,
        )
        self.assertEqual(checker.run(args), 1)

    def test_baseline_pass_stdout_does_not_print_registered_findings(self):
        write(
            self.root,
            "bad.md",
            governed_frontmatter(steward="bad steward"),
        )
        baseline = self.root / "baseline.txt"
        baseline.write_text(
            "STEWARD_UNAUTHORIZED\tbad.md\n",
            encoding="utf-8",
        )
        args = SimpleNamespace(
            root=self.root,
            baseline=baseline,
            write_baseline=None,
            require_changed=None,
            json=False,
        )
        output = io.StringIO()
        with redirect_stdout(output):
            result = checker.run(args)
        self.assertEqual(result, 0)
        self.assertEqual(
            output.getvalue(),
            "PASS\t0 findings added, 0 stale\n",
        )
        self.assertNotIn(
            "STEWARD_UNAUTHORIZED\tbad.md",
            output.getvalue(),
        )

    def test_missing_baseline_returns_incomplete_exit_code(self):
        args = SimpleNamespace(
            root=self.root,
            baseline=self.root / "missing-baseline.txt",
            write_baseline=None,
            require_changed=None,
            json=False,
        )
        with self.assertRaises(checker.IncompleteError):
            checker.run(args)

    def test_incremental_mode_rejects_new_unauthorized_steward(self):
        git(self.root, "init")
        git(self.root, "config", "user.name", "Test")
        git(self.root, "config", "user.email", "test@example.invalid")

        write(
            self.root,
            "governed.md",
            governed_frontmatter(steward=STEWARD),
        )
        baseline = self.root / "baseline.txt"
        baseline.write_text("# measured\n", encoding="utf-8")

        base = git_commit(self.root, "base with authorized steward")

        write(
            self.root,
            "governed.md",
            governed_frontmatter(
                steward="NEW UNAUTHORIZED DELEGATED OWNER"
            ),
        )
        git_commit(self.root, "introduce unauthorized steward")

        args = SimpleNamespace(
            root=self.root,
            baseline=baseline,
            write_baseline=None,
            require_changed=base,
            json=False,
        )

        output = io.StringIO()
        with redirect_stdout(output):
            result = checker.run(args)

        self.assertEqual(result, 1)
        self.assertIn(
            "NEW\tSTEWARD_UNAUTHORIZED\tgoverned.md",
            output.getvalue(),
        )

    def test_incremental_mode_ignores_untouched_existing_findings(self):
        git(self.root, "init")
        git(self.root, "config", "user.name", "Test")
        git(self.root, "config", "user.email", "test@example.invalid")

        write(
            self.root,
            "existing-bad.md",
            governed_frontmatter(steward="legacy unauthorized steward"),
        )
        baseline = self.root / "baseline.txt"
        baseline.write_text("# measured\n", encoding="utf-8")

        base = git_commit(self.root, "base containing existing debt")

        write(
            self.root,
            "unrelated.md",
            "# unrelated change\n",
        )
        git_commit(self.root, "unrelated PR change")

        args = SimpleNamespace(
            root=self.root,
            baseline=baseline,
            write_baseline=None,
            require_changed=base,
            json=False,
        )

        output = io.StringIO()
        with redirect_stdout(output):
            result = checker.run(args)

        self.assertEqual(result, 0)
        self.assertEqual(
            output.getvalue(),
            "PASS\t0 findings added, 0 stale\n",
        )

    def test_full_tree_mode_still_detects_untouched_existing_debt(self):
        git(self.root, "init")
        git(self.root, "config", "user.name", "Test")
        git(self.root, "config", "user.email", "test@example.invalid")

        write(
            self.root,
            "existing-bad.md",
            governed_frontmatter(steward="legacy unauthorized steward"),
        )
        baseline = self.root / "baseline.txt"
        baseline.write_text("# measured\n", encoding="utf-8")

        git_commit(self.root, "base containing unauthorized steward")

        args = SimpleNamespace(
            root=self.root,
            baseline=baseline,
            write_baseline=None,
            require_changed=None,
            json=False,
        )

        output = io.StringIO()
        with redirect_stdout(output):
            result = checker.run(args)

        self.assertEqual(result, 1)
        self.assertIn(
            "NEW\tSTEWARD_UNAUTHORIZED\texisting-bad.md",
            output.getvalue(),
        )

    def test_write_baseline_excludes_exempt_findings(self):
        findings = [
            checker.Finding(
                "DECISION_EXEMPT",
                "draft.md",
                "draft exemption",
                ("draft.md",),
                exempt=True,
                status="Draft",
                reason="required fields are complete",
            ),
            checker.Finding(
                "DECISION_UNCONSUMED",
                "decision.md",
                "unused",
                ("decision.md",),
            ),
        ]

        baseline = self.root / "baseline.txt"

        checker.write_baseline(baseline, findings)

        content = baseline.read_text(encoding="utf-8")

        self.assertIn(
            "DECISION_UNCONSUMED\tdecision.md",
            content,
        )
        self.assertNotIn(
            "DECISION_EXEMPT",
            content,
        )

    def test_run_prints_explicit_exempt_record(self):
        content = (
            governed_frontmatter(
                role="decision-record",
                decision_status="Draft",
            )
            + "\nDecision ID: DEC-DRAFT-OUTPUT\n"
        )

        write(
            self.root,
            "draft.md",
            content,
        )

        baseline = self.root / "baseline.txt"
        baseline.write_text(
            "# measured\n",
            encoding="utf-8",
        )

        args = SimpleNamespace(
            root=self.root,
            baseline=baseline,
            write_baseline=None,
            require_changed=None,
            json=False,
        )

        output = io.StringIO()

        with redirect_stdout(output):
            result = checker.run(args)

        self.assertEqual(result, 0)
        self.assertIn(
            "EXEMPT\tDECISION_EXEMPT\tdraft.md\tstatus=Draft",
            output.getvalue(),
        )
        self.assertIn(
            "reason=",
            output.getvalue(),
        )
        self.assertIn(
            "PASS\t0 findings added, 0 stale",
            output.getvalue(),
        )

    def test_run_json_separates_exemptions_from_findings(self):
        import json

        content = (
            governed_frontmatter(
                role="decision-record",
                decision_status="Draft",
            )
            + "\nDecision ID: DEC-DRAFT-JSON\n"
        )

        write(
            self.root,
            "draft-json.md",
            content,
        )

        baseline = self.root / "baseline.txt"
        baseline.write_text(
            "# measured\n",
            encoding="utf-8",
        )

        args = SimpleNamespace(
            root=self.root,
            baseline=baseline,
            write_baseline=None,
            require_changed=None,
            json=True,
        )

        output = io.StringIO()

        with redirect_stdout(output):
            result = checker.run(args)

        self.assertEqual(result, 0)

        payload = json.loads(output.getvalue())

        self.assertEqual(payload["findings"], [])
        self.assertEqual(len(payload["exemptions"]), 1)

        exemption = payload["exemptions"][0]

        self.assertEqual(
            exemption["code"],
            "DECISION_EXEMPT",
        )
        self.assertEqual(
            exemption["status"],
            "Draft",
        )
        self.assertEqual(
            exemption["disposition"],
            "EXEMPT",
        )
        self.assertTrue(exemption["reason"])

    def test_write_baseline_uses_measured_header_and_sorted_entries(self):
        findings = [
            checker.Finding(
                "STEWARD_UNAUTHORIZED",
                "z.md",
                "bad",
                ("z.md",),
            ),
            checker.Finding(
                "DECISION_UNCONSUMED",
                "a.md",
                "unused",
                ("a.md",),
            ),
        ]
        baseline = self.root / "baseline.txt"
        baseline.write_text(
            "# Initial values below are inferred from the supplied inventory, not a complete\n"
            "# path census. First landing MUST replace these entries using measured output:\n"
            "# Retained explanatory comment one.\n"
            "# Retained explanatory comment two.\n"
            "# Retained explanatory comment three.\n"
            "OLD\told.md\n",
            encoding="utf-8",
        )

        checker.write_baseline(baseline, findings)
        first = baseline.read_text(encoding="utf-8")
        checker.write_baseline(baseline, findings)
        second = baseline.read_text(encoding="utf-8")

        self.assertEqual(first, second)
        self.assertTrue(first.startswith(
            "# Measured set: generated by --write-baseline against the tree at this commit.\n"
            "# Regenerate with: python scripts/ci/check_owner_governance_traceability.py --write-baseline scripts/ci/baselines/owner-governance-traceability.txt\n"
        ))
        self.assertNotIn("inferred", first.lower())
        self.assertIn("# Retained explanatory comment one.\n", first)
        self.assertIn("# Retained explanatory comment two.\n", first)
        self.assertIn("# Retained explanatory comment three.\n", first)
        self.assertTrue(
            first.rstrip().endswith("STEWARD_UNAUTHORIZED\tz.md")
        )

    def test_markdown_file_enumeration_excludes_non_markdown_and_pruned_dirs(self):
        write(self.root, "keep.md", "# keep\n")
        write(
            self.root,
            "14-ai-development/work-items/AID-1/manifest.yaml",
            "id: AID-1\n",
        )
        write(self.root, "ignore.txt", "not markdown\n")
        write(self.root, ".git/config", "internal\n")
        write(self.root, ".venv/lib/site.py", "internal\n")
        write(
            self.root,
            "node_modules/pkg/readme.md",
            "# internal\n",
        )
        write(self.root, "target/generated.md", "# internal\n")
        write(self.root, "__pycache__/cached.md", "# internal\n")

        paths = {
            path.relative_to(self.root).as_posix()
            for path in checker.markdown_files(self.root)
        }
        self.assertEqual(
            paths,
            {
                "keep.md",
                "14-ai-development/work-items/AID-1/manifest.yaml",
            },
        )

    def test_load_document_records_accepts_unresolved_short_root_alias(self):
        write(
            self.root,
            "alias-regression.md",
            governed_frontmatter(),
        )

        unresolved_root = Path(self.temp.name)
        paths = checker.markdown_files(unresolved_root)
        records, text_cache = checker.load_document_records(
            unresolved_root,
            paths,
        )

        self.assertIn("alias-regression.md", records)
        self.assertIn("alias-regression.md", text_cache)
        self.assertEqual(
            records["alias-regression.md"].path,
            "alias-regression.md",
        )


if __name__ == "__main__":
    unittest.main()
