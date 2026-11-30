#!/usr/bin/env python3
"""Regression tests for optional blob-pin registration validation."""
from __future__ import annotations

import unittest

from manifest_blob_pin_discovery import Candidate
from manifest_blob_pin_findings import (
    Finding,
    Tally,
)
from manifest_blob_pin_registration import (
    REASONS,
    RegistrationIssue,
    registration_findings,
    validate_registrations,
)


MANIFEST = "14-ai-development/work-items/AID-2026-1350/manifest.yaml"


def candidate(
    field: str,
    kind: str = "hex64",
    category: str = "mapping_hex",
) -> Candidate:
    return Candidate(
        manifest=MANIFEST,
        field=field,
        value="a" * 64,
        kind=kind,
        category=category,
    )


def registration(
    pin_id: object = "pin-001",
    field_path: object = "evidence.blob",
) -> dict:
    return {
        "pin_id": pin_id,
        "field_path": field_path,
    }


def reasons(issues: list[RegistrationIssue]) -> list[str]:
    return [issue.reason for issue in issues]


class ValidateRegistrationsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.candidates = [
            candidate("evidence.blob"),
            candidate("related_evidence[0].blob"),
            candidate("related_evidence[1].blob"),
            candidate("evidence.sentinel", kind="sentinel",
                      category="sentinel"),
        ]

    def validate(self, registrations: object) -> list[RegistrationIssue]:
        return validate_registrations(
            {"blob_pins": registrations},
            MANIFEST,
            self.candidates,
        )

    def test_missing_blob_pins(self) -> None:
        self.assertEqual(
            validate_registrations({}, MANIFEST, self.candidates),
            [],
        )

    def test_empty_blob_pins(self) -> None:
        self.assertEqual(self.validate([]), [])

    def test_none_blob_pins(self) -> None:
        self.assertEqual(self.validate(None), [])

    def test_non_list_blob_pins(self) -> None:
        issues = self.validate({"pin_id": "pin-001"})
        self.assertEqual(reasons(issues), ["MALFORMED_RECORD"])
        self.assertEqual(issues[0].field, "blob_pins")

    def test_non_mapping_record(self) -> None:
        issues = self.validate([None])
        self.assertEqual(reasons(issues), ["MALFORMED_RECORD"])
        self.assertEqual(issues[0].field, "blob_pins[0]")

    def test_missing_pin_id(self) -> None:
        issues = self.validate([
            {"field_path": "evidence.blob"},
        ])
        self.assertEqual(reasons(issues), ["MISSING_PIN_ID"])
        self.assertEqual(issues[0].pin_id, "")

    def test_empty_pin_id(self) -> None:
        issues = self.validate([
            registration(pin_id=""),
        ])
        self.assertEqual(reasons(issues), ["MISSING_PIN_ID"])

    def test_non_string_pin_id(self) -> None:
        issues = self.validate([
            registration(pin_id=123),
        ])
        self.assertEqual(reasons(issues), ["MISSING_PIN_ID"])

    def test_missing_field_path(self) -> None:
        issues = self.validate([
            {"pin_id": "pin-001"},
        ])
        self.assertEqual(reasons(issues), ["MISSING_FIELD_PATH"])

    def test_empty_field_path(self) -> None:
        issues = self.validate([
            registration(field_path=""),
        ])
        self.assertEqual(reasons(issues), ["MISSING_FIELD_PATH"])

    def test_non_string_field_path(self) -> None:
        issues = self.validate([
            registration(field_path=123),
        ])
        self.assertEqual(reasons(issues), ["MISSING_FIELD_PATH"])

    def test_nonexistent_candidate_path(self) -> None:
        issues = self.validate([
            registration(field_path="evidence.missing"),
        ])
        self.assertEqual(reasons(issues), ["NO_SUCH_CANDIDATE"])

    def test_candidate_from_another_manifest_does_not_match(self) -> None:
        candidates = [
            Candidate(
                manifest="another/manifest.yaml",
                field="evidence.blob",
                value="a" * 64,
                kind="hex64",
                category="mapping_hex",
            )
        ]
        issues = validate_registrations(
            {"blob_pins": [registration()]},
            MANIFEST,
            candidates,
        )
        self.assertEqual(reasons(issues), ["NO_SUCH_CANDIDATE"])

    def test_sentinel_is_not_a_candidate(self) -> None:
        issues = self.validate([
            registration(field_path="evidence.sentinel"),
        ])
        self.assertEqual(reasons(issues), ["NON_CANDIDATE_TARGET"])

    def test_duplicate_pin_id_reports_second_registration(self) -> None:
        issues = self.validate([
            registration("pin-001", "evidence.blob"),
            registration("pin-001", "evidence.blob"),
        ])
        self.assertEqual(reasons(issues), ["DUPLICATE_PIN_ID"])

    def test_duplicate_registration_different_pin_ids_same_path(self) -> None:
        issues = self.validate([
            registration("pin-001", "evidence.blob"),
            registration("pin-002", "evidence.blob"),
        ])
        self.assertEqual(
            reasons(issues),
            ["DUPLICATE_REGISTRATION", "DUPLICATE_REGISTRATION"],
        )

    def test_duplicate_field_path_reports_both(self) -> None:
        issues = self.validate([
            registration("pin-001", "evidence.blob"),
            registration("pin-002", "evidence.blob"),
        ])
        self.assertEqual(
            reasons(issues),
            ["DUPLICATE_REGISTRATION", "DUPLICATE_REGISTRATION"],
        )

    def test_pin_id_across_distinct_paths_reports_duplicate_pin_id(self) -> None:
        issues = self.validate([
            registration("pin-001", "evidence.blob"),
            registration("pin-001", "related_evidence[0].blob"),
        ])
        self.assertEqual(reasons(issues), ["DUPLICATE_PIN_ID"])



    def test_valid_registration_has_no_issue(self) -> None:
        issues = self.validate([
            registration("pin-001", "evidence.blob"),
            registration("pin-002", "related_evidence[0].blob"),
        ])
        self.assertEqual(issues, [])

    def test_malformed_record_counted_independently(self) -> None:
        issues = self.validate([
            None,
            registration("pin-001", "evidence.missing"),
            [],
        ])
        self.assertEqual(
            reasons(issues),
            [
                "MALFORMED_RECORD",
                "NO_SUCH_CANDIDATE",
                "MALFORMED_RECORD",
            ],
        )

    def test_issue_order_matches_input_order(self) -> None:
        issues = self.validate([
            registration("pin-001", "evidence.missing"),
            registration("", "evidence.blob"),
            registration("pin-003", "evidence.sentinel"),
            None,
            registration("pin-005", "related_evidence[1].blob"),
        ])
        self.assertEqual(
            reasons(issues),
            [
                "NO_SUCH_CANDIDATE",
                "MISSING_PIN_ID",
                "NON_CANDIDATE_TARGET",
                "MALFORMED_RECORD",
            ],
        )

    def test_issue_contains_manifest_and_structural_field(self) -> None:
        issues = self.validate([
            registration("pin-001", "evidence.missing"),
        ])
        self.assertEqual(
            issues,
            [
                RegistrationIssue(
                    manifest=MANIFEST,
                    field="evidence.missing",
                    pin_id="pin-001",
                    reason="NO_SUCH_CANDIDATE",
                )
            ],
        )

    def test_registration_findings_cover_all_eight_reasons(self) -> None:
        issues = [
            RegistrationIssue(
                manifest=MANIFEST,
                field=f"blob_pins[{index}]",
                pin_id=f"pin-{index:03d}",
                reason=reason,
            )
            for index, reason in enumerate(REASONS)
        ]

        findings = registration_findings(issues, MANIFEST)

        self.assertEqual(len(findings), 8)
        self.assertTrue(
            all(finding.classification == "UNCLASSIFIED"
                for finding in findings)
        )

        for issue, finding in zip(issues, findings):
            self.assertEqual(finding.manifest, issue.manifest)
            self.assertEqual(finding.field, issue.field)
            self.assertEqual(finding.reason, issue.reason)
            self.assertEqual(finding.declared, issue.pin_id)
            self.assertEqual(finding.actual, "")
            self.assertEqual(finding.path, "")
            self.assertEqual(finding.object_type, "")
            self.assertEqual(finding.algorithm, "registration")

            line = finding.render_line()
            body = finding.render_body()

            self.assertTrue(line.startswith("UNCLASSIFIED "))
            self.assertIn("manifest=", body)
            self.assertIn("field=", body)
            self.assertIn("classification=UNCLASSIFIED", body)
            self.assertIn("reason=", body)

    def test_registration_findings_fallback_to_manifest_path(self) -> None:
        issue = RegistrationIssue(
            manifest="",
            field="blob_pins[0]",
            pin_id="pin-001",
            reason="MALFORMED_RECORD",
        )

        findings = registration_findings([issue], MANIFEST)

        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].manifest, MANIFEST)

    def test_registration_findings_preserve_issue_order(self) -> None:
        issues = [
            RegistrationIssue(
                manifest=MANIFEST,
                field=f"blob_pins[{index}]",
                pin_id=f"pin-{index:03d}",
                reason=reason,
            )
            for index, reason in enumerate(REASONS)
        ]

        findings = registration_findings(issues, MANIFEST)

        self.assertEqual(
            [finding.reason for finding in findings],
            [issue.reason for issue in issues],
        )

    def test_registration_findings_accumulate_in_tally(self) -> None:
        issues = [
            RegistrationIssue(
                manifest=MANIFEST,
                field=f"blob_pins[{index}]",
                pin_id=f"pin-{index:03d}",
                reason=reason,
            )
            for index, reason in enumerate(REASONS)
        ]
        findings = registration_findings(issues, MANIFEST)

        tally = Tally()
        for finding in findings:
            tally.add(finding)

        self.assertEqual(tally.unclassified, len(issues))
        self.assertGreaterEqual(tally.candidate_instances, len(issues))


if __name__ == "__main__":
    unittest.main()
