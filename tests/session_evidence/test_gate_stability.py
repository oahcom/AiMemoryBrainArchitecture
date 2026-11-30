"""Focused regression tests for Issue declaration stability (#1626)."""

import unittest
from types import SimpleNamespace

from scripts.governance.session_evidence import validate
from tests.session_evidence import support


EFFECTIVE_AT = validate.parse_utc_timestamp("2099-01-01T00:00:00Z")


def make_issue(number, created_at, body):
    created = validate.parse_utc_timestamp(created_at)
    return validate.IssueRecord(
        number=number,
        url=support.issue_url(number),
        created_at=created,
        body=body,
        is_historical=created < EFFECTIVE_AT,
    )


def make_context(issue):
    return SimpleNamespace(
        issues={issue.number: issue},
        pr_number=1,
        effective_at=EFFECTIVE_AT,
        pr_created_at=validate.parse_utc_timestamp(
            "2098-06-01T00:00:00Z"
        ),
    )


class IssueDeclarationStabilityTests(unittest.TestCase):
    def test_historical_issue_later_filled_yes_keeps_legacy_mapping(self):
        issue = make_issue(
            101,
            "2098-01-01T00:00:00Z",
            support.ISSUE_BODY_YES,
        )
        validate.check_03_issue_policy_declarations(
            make_context(issue),
            {101: ("LEGACY_UNDECLARED", [])},
        )

    def test_post_policy_issue_rejects_legacy_undeclared(self):
        issue = make_issue(
            102,
            "2099-01-01T00:00:00Z",
            support.ISSUE_BODY_UNDECLARED,
        )
        with self.assertRaises(validate.ValidationError):
            validate.check_03_issue_policy_declarations(
                make_context(issue),
                {102: ("LEGACY_UNDECLARED", [])},
            )

    def test_historical_legacy_mapping_requires_na_references(self):
        issue = make_issue(
            103,
            "2098-01-01T00:00:00Z",
            support.ISSUE_BODY_UNDECLARED,
        )
        with self.assertRaises(validate.ValidationError):
            validate.check_03_issue_policy_declarations(
                make_context(issue),
                {103: ("LEGACY_UNDECLARED", [support.EVIDENCE_A])},
            )

    def test_historical_no_declaration_rejects_yes_mapping(self):
        issue = make_issue(
            104,
            "2098-01-01T00:00:00Z",
            support.ISSUE_BODY_NO,
        )
        with self.assertRaises(validate.ValidationError):
            validate.check_03_issue_policy_declarations(
                make_context(issue),
                {104: ("YES", [support.EVIDENCE_A])},
            )


if __name__ == "__main__":
    unittest.main()
