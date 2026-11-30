#!/usr/bin/env python3
"""Regression tests for optional blob-pin registration validation."""
from __future__ import annotations

import unittest

from manifest_blob_pin_discovery import Candidate
from manifest_blob_pin_findings import Tally
from manifest_blob_pin_registration import (
    REASONS,
    RegistrationIssue,
    registration_findings,
    validate_registrations,
)


MANIFEST = "14-ai-development/work-items/AID-2026-1350/manifest.yaml"

EXPECTED_REASONS = (
    "INVALID_PIN_ID",
    "MISSING_FIELD_PATH",
    "REGISTRATION_TARGET_MISSING",
    "REGISTRATION_TARGET_NOT_CANDIDATE",
    "DUPLICATE_REGISTRATION",
    "AMBIGUOUS_REGISTRATION_BINDING",
    "MALFORMED_REGISTRATION",
)


def candidate(
    field: str,
    kind: str = "hex64",
    category: str = "mapping_hex",
    manifest: str = MANIFEST,
) -> Candidate:
    return Candidate(
        manifest=manifest,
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
            candidate(
                "evidence.sentinel",
                kind="sentinel",
                category="sentinel",
            ),
        ]
        self.document = {
            "evidence": {
                "blob": "a" * 64,
                "sentinel": "NOT_VERIFIED",
                "ordinary_value": "not-a-digest",
            },
            "related_evidence": [
                {"blob": "b" * 64},
                {"blob": "c" * 64},
            ],
        }

    def validate(
        self,
        registrations: object,
        document_fields: dict | None = None,
        candidates: list[Candidate] | None = None,
    ) -> list[RegistrationIssue]:
        document = dict(self.document if document_fields is None else document_fields)
        document["blob_pins"] = registrations
        return validate_registrations(
            document,
            MANIFEST,
            self.candidates if candidates is None else candidates,
        )

    def test_reason_vocabulary_is_exactly_the_seven_contract_codes(self) -> None:
        self.assertEqual(REASONS, EXPECTED_REASONS)
        self.assertEqual(len(REASONS), 7)
        self.assertEqual(len(set(REASONS)), 7)

    def test_missing_blob_pins_is_valid_and_has_no_issue(self) -> None:
        issues = validate_registrations(
            self.document,
            MANIFEST,
            self.candidates,
        )
        self.assertEqual(issues, [])

    def test_empty_blob_pins_is_valid_and_has_no_issue(self) -> None:
        self.assertEqual(self.validate([]), [])

    def test_none_blob_pins_is_valid_and_has_no_issue(self) -> None:
        self.assertEqual(self.validate(None), [])

    def test_non_list_blob_pins_is_malformed_registration(self) -> None:
        issues = self.validate({"pin_id": "pin-001"})
        self.assertEqual(reasons(issues), ["MALFORMED_REGISTRATION"])
        self.assertEqual(issues[0].manifest, MANIFEST)
        self.assertEqual(issues[0].field, "blob_pins")
        self.assertEqual(issues[0].pin_id, "")

    def test_non_mapping_record_is_malformed_registration(self) -> None:
        issues = self.validate([None])
        self.assertEqual(reasons(issues), ["MALFORMED_REGISTRATION"])
        self.assertEqual(issues[0].field, "blob_pins[0]")

    def test_list_record_is_malformed_registration(self) -> None:
        issues = self.validate([[]])
        self.assertEqual(reasons(issues), ["MALFORMED_REGISTRATION"])
        self.assertEqual(issues[0].field, "blob_pins[0]")

    def test_missing_pin_id_is_invalid_pin_id(self) -> None:
        issues = self.validate([
            {"field_path": "evidence.blob"},
        ])
        self.assertEqual(reasons(issues), ["INVALID_PIN_ID"])
        self.assertEqual(issues[0].pin_id, "")

    def test_empty_pin_id_is_invalid_pin_id(self) -> None:
        issues = self.validate([
            registration(pin_id=""),
        ])
        self.assertEqual(reasons(issues), ["INVALID_PIN_ID"])

    def test_whitespace_pin_id_is_invalid_pin_id(self) -> None:
        issues = self.validate([
            registration(pin_id="   "),
        ])
        self.assertEqual(reasons(issues), ["INVALID_PIN_ID"])

    def test_non_string_pin_id_is_invalid_pin_id(self) -> None:
        issues = self.validate([
            registration(pin_id=123),
        ])
        self.assertEqual(reasons(issues), ["INVALID_PIN_ID"])

    def test_missing_field_path_is_missing_field_path(self) -> None:
        issues = self.validate([
            {"pin_id": "pin-001"},
        ])
        self.assertEqual(reasons(issues), ["MISSING_FIELD_PATH"])
        self.assertEqual(issues[0].pin_id, "pin-001")

    def test_empty_field_path_is_missing_field_path(self) -> None:
        issues = self.validate([
            registration(field_path=""),
        ])
        self.assertEqual(reasons(issues), ["MISSING_FIELD_PATH"])

    def test_whitespace_field_path_is_missing_field_path(self) -> None:
        issues = self.validate([
            registration(field_path="   "),
        ])
        self.assertEqual(reasons(issues), ["MISSING_FIELD_PATH"])

    def test_non_string_field_path_is_missing_field_path(self) -> None:
        issues = self.validate([
            registration(field_path=123),
        ])
        self.assertEqual(reasons(issues), ["MISSING_FIELD_PATH"])

    def test_nonexistent_target_is_registration_target_missing(self) -> None:
        issues = self.validate([
            registration(field_path="evidence.does_not_exist"),
        ])
        self.assertEqual(
            reasons(issues),
            ["REGISTRATION_TARGET_MISSING"],
        )
        self.assertEqual(issues[0].field, "blob_pins[0]")


    def test_candidate_from_another_manifest_does_not_match(self) -> None:
        other_manifest_candidate = candidate(
            "evidence.blob",
            manifest="another/manifest.yaml",
        )
        issues = self.validate(
            [registration()],
            candidates=[other_manifest_candidate],
        )
        self.assertEqual(
            reasons(issues),
            ["REGISTRATION_TARGET_NOT_CANDIDATE"],
        )

    def test_existing_non_candidate_target_is_not_candidate(self) -> None:
        issues = self.validate([
            registration(field_path="evidence.ordinary_value"),
        ])
        self.assertEqual(
            reasons(issues),
            ["REGISTRATION_TARGET_NOT_CANDIDATE"],
        )
        self.assertEqual(issues[0].field, "blob_pins[0]")


    def test_sentinel_target_is_not_candidate(self) -> None:
        issues = self.validate([
            registration(field_path="evidence.sentinel"),
        ])
        self.assertEqual(
            reasons(issues),
            ["REGISTRATION_TARGET_NOT_CANDIDATE"],
        )

    def test_ambiguous_candidate_binding_has_stable_reason(self) -> None:
        ambiguous_candidates = [
            candidate("evidence.blob"),
            candidate("evidence.blob"),
        ]
        issues = self.validate(
            [registration()],
            candidates=ambiguous_candidates,
        )
        self.assertEqual(
            reasons(issues),
            ["AMBIGUOUS_REGISTRATION_BINDING"],
        )
        self.assertEqual(issues[0].field, "blob_pins[0]")


    def test_duplicate_pin_id_reports_only_later_registration(self) -> None:
        issues = self.validate([
            registration("pin-001", "evidence.blob"),
            registration("pin-001", "related_evidence[0].blob"),
        ])
        self.assertEqual(
            reasons(issues),
            ["DUPLICATE_REGISTRATION"],
        )
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0].field, "blob_pins[1]")


    def test_duplicate_field_path_reports_only_later_registration(self) -> None:
        issues = self.validate([
            registration("pin-001", "evidence.blob"),
            registration("pin-002", "evidence.blob"),
        ])
        self.assertEqual(
            reasons(issues),
            ["DUPLICATE_REGISTRATION"],
        )
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0].pin_id, "pin-002")
        self.assertEqual(issues[0].field, "blob_pins[1]")


    def test_duplicate_registration_reports_one_issue_per_conflicting_later_record(
        self,
    ) -> None:
        issues = self.validate([
            registration("pin-001", "evidence.blob"),
            registration("pin-002", "evidence.blob"),
            registration("pin-003", "evidence.blob"),
        ])
        self.assertEqual(
            reasons(issues),
            [
                "DUPLICATE_REGISTRATION",
                "DUPLICATE_REGISTRATION",
            ],
        )
        self.assertEqual(len(issues), 2)
        self.assertEqual(
            [issue.pin_id for issue in issues],
            ["pin-002", "pin-003"],
        )

    def test_duplicate_pin_id_and_duplicate_path_still_report_once(self) -> None:
        issues = self.validate([
            registration("pin-001", "evidence.blob"),
            registration("pin-001", "evidence.blob"),
        ])
        self.assertEqual(
            reasons(issues),
            ["DUPLICATE_REGISTRATION"],
        )
        self.assertEqual(len(issues), 1)

    def test_valid_registrations_have_no_issues(self) -> None:
        issues = self.validate([
            registration("pin-001", "evidence.blob"),
            registration("pin-002", "related_evidence[0].blob"),
            registration("pin-003", "related_evidence[1].blob"),
        ])
        self.assertEqual(issues, [])

    def test_issue_order_matches_registration_input_order(self) -> None:
        issues = self.validate([
            registration("pin-001", "evidence.does_not_exist"),
            registration("", "evidence.blob"),
            registration("pin-003", "evidence.sentinel"),
            None,
            registration("pin-005", "related_evidence[1].blob"),
        ])
        self.assertEqual(
            reasons(issues),
            [
                "REGISTRATION_TARGET_MISSING",
                "INVALID_PIN_ID",
                "REGISTRATION_TARGET_NOT_CANDIDATE",
                "MALFORMED_REGISTRATION",
            ],
        )
        self.assertEqual(
            [issue.field for issue in issues],
            [
                "blob_pins[0]",
                "blob_pins[1]",
                "blob_pins[2]",
                "blob_pins[3]",
            ],
        )


    def test_each_malformed_registration_occurrence_has_one_issue(self) -> None:
        issues = self.validate([
            None,
            registration("pin-001", "evidence.does_not_exist"),
            [],
            registration("", "evidence.blob"),
        ])
        self.assertEqual(
            reasons(issues),
            [
                "MALFORMED_REGISTRATION",
                "REGISTRATION_TARGET_MISSING",
                "MALFORMED_REGISTRATION",
                "INVALID_PIN_ID",
            ],
        )
        self.assertEqual(len(issues), 4)
        self.assertEqual(
            [issue.field for issue in issues],
            [
                "blob_pins[0]",
                "blob_pins[1]",
                "blob_pins[2]",
                "blob_pins[3]",
            ],
        )
        self.assertEqual(
            len({issue.field for issue in issues}),
            4,
        )


    def test_issue_contains_manifest_and_structural_field(self) -> None:
        issues = self.validate([
            registration("pin-001", "evidence.does_not_exist"),
        ])
        self.assertEqual(
            issues,
            [
                RegistrationIssue(
                    manifest=MANIFEST,
                    field="blob_pins[0]",
                    pin_id="pin-001",
                    reason="REGISTRATION_TARGET_MISSING",
                )
            ],
        )


    def test_all_seven_reason_codes_are_reachable_from_registration_inputs(
        self,
    ) -> None:
        ambiguous_candidates = [
            candidate("evidence.blob"),
            candidate("evidence.blob"),
        ]

        triggered = {
            "INVALID_PIN_ID": self.validate([
                registration("", "evidence.blob"),
            ]),
            "MISSING_FIELD_PATH": self.validate([
                {"pin_id": "pin-missing-path"},
            ]),
            "REGISTRATION_TARGET_MISSING": self.validate([
                registration("pin-missing-target", "evidence.absent"),
            ]),
            "REGISTRATION_TARGET_NOT_CANDIDATE": self.validate([
                registration("pin-non-candidate", "evidence.ordinary_value"),
            ]),
            "DUPLICATE_REGISTRATION": self.validate([
                registration("pin-duplicate-1", "evidence.blob"),
                registration("pin-duplicate-2", "evidence.blob"),
            ]),
            "AMBIGUOUS_REGISTRATION_BINDING": self.validate(
                [registration()],
                candidates=ambiguous_candidates,
            ),
            "MALFORMED_REGISTRATION": self.validate([None]),
        }

        self.assertEqual(set(triggered), set(EXPECTED_REASONS))
        for reason in EXPECTED_REASONS:
            with self.subTest(reason=reason):
                self.assertTrue(
                    triggered[reason],
                    msg=f"no registration input triggered {reason}",
                )
                self.assertTrue(
                    all(issue.reason == reason for issue in triggered[reason]),
                    msg=f"unexpected reason returned for {reason}",
                )

        observed = {
            issue.reason
            for issues in triggered.values()
            for issue in issues
        }
        self.assertEqual(observed, set(EXPECTED_REASONS))
        self.assertEqual(observed, set(REASONS))

    def test_registration_findings_convert_all_seven_reasons(self) -> None:
        issues = [
            RegistrationIssue(
                manifest=MANIFEST,
                field=f"blob_pins[{index}]",
                pin_id=f"pin-{index:03d}",
                reason=reason,
            )
            for index, reason in enumerate(EXPECTED_REASONS)
        ]

        findings = registration_findings(issues, MANIFEST)

        self.assertEqual(len(findings), 7)
        self.assertEqual(
            [finding.reason for finding in findings],
            list(EXPECTED_REASONS),
        )
        self.assertEqual(
            {finding.classification for finding in findings},
            {"UNCLASSIFIED"},
        )

        for issue, finding in zip(issues, findings):
            with self.subTest(reason=issue.reason):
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
                self.assertIn(f"reason={issue.reason}", body)

    def test_registration_findings_fallback_to_manifest_path(self) -> None:
        issue = RegistrationIssue(
            manifest="",
            field="blob_pins[0]",
            pin_id="",
            reason="MALFORMED_REGISTRATION",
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
            for index, reason in enumerate(EXPECTED_REASONS)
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
            for index, reason in enumerate(EXPECTED_REASONS)
        ]
        findings = registration_findings(issues, MANIFEST)

        tally = Tally()
        for finding in findings:
            tally.add(finding)

        self.assertEqual(tally.unclassified, 7)
        self.assertGreaterEqual(tally.candidate_instances, 7)


if __name__ == "__main__":
    unittest.main()
