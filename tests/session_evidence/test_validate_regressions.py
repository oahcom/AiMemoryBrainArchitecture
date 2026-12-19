"""Regression tests for session evidence blockers and markdown declarations."""

import contextlib
import hashlib
import io
import os
import re
import tempfile
import unittest
from datetime import timedelta
from unittest import mock

from scripts.governance.session_evidence import validate
from tests.session_evidence import support
from tests.session_evidence.support import (
    EFFECTIVE_AT,
    EVIDENCE_A,
    EVIDENCE_B,
    EVIDENCE_TEXT_A,
    HEAD_SHA,
    ISSUE_BODY_NO,
    ISSUE_BODY_UNDECLARED,
    ISSUE_BODY_YES,
    MANIFEST,
    PROMPT_A,
    PROMPT_B,
    PROMPT_BYTES_A,
    PROMPT_BYTES_B,
    REPOSITORY,
    issue_url,
    make_blob,
    make_entry,
    make_manifest,
    make_pr_body,
    make_valid_world,
)

from tests.session_evidence.validate_test_helpers import (
    _install_evidence_text,
    _install_manifest_text,
    _install_text,
    run_validator,
)

class SessionEvidenceBlockerRegressionTests(unittest.TestCase):
    """Regressions for the 2026-11-30 Session Evidence blocker triage.

    Each test pins one accepted ruling: `issue_refs: []` is legal, Markdown
    emphasis around a label is presentation only, and `Session evidence` is an
    exact alias of `Session evidence reference(s)`. None of these widen the
    value requirements.
    """

    def setUp(self):
        self.environment = mock.patch.dict(
            os.environ,
            {
                "AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC": EFFECTIVE_AT,
                "GITHUB_TOKEN": "offline-test-token",
                "GITHUB_REPOSITORY": REPOSITORY,
                "PR_NUMBER": "101",
            },
            clear=False,
        )
        self.environment.start()
        self.addCleanup(self.environment.stop)
        os.environ.pop("GITHUB_STEP_SUMMARY", None)

    def patch_validate(self, name, value):
        patcher = mock.patch.object(validate, name, value)
        patcher.start()
        self.addCleanup(patcher.stop)

    def install_world(self, world):
        self.patch_validate("gh_api", world["api"])
        self.patch_validate("gh_tree", world["tree"])
        self.patch_validate("gh_blob_text", world["blob_text"])
        return world

    def make_valid_world(self, **kwargs):
        return self.install_world(support.make_valid_world(**kwargs))

    def capture_validator(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = run_validator()
        return result, output.getvalue()

    @staticmethod
    def _manifest_with_inline_empty_issue_refs(entry):
        text = support.make_manifest([entry])
        return text.replace(
            '    issue_refs:\n      - "%s"\n' % entry["issue_refs"][0],
            "    issue_refs: []\n",
        )

    # --- A: `issue_refs: []` is a legal spelling -------------------------

    def test_manifest_accepts_inline_empty_issue_refs(self):
        entry = support.make_entry(101)
        entries = validate.parse_manifest_session_entries(
            self._manifest_with_inline_empty_issue_refs(entry),
            MANIFEST,
        )
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["issue_refs"], [])

    def test_manifest_accepts_empty_block_issue_refs(self):
        entry = support.make_entry(101)
        text = support.make_manifest([entry]).replace(
            '    issue_refs:\n      - "%s"\n' % entry["issue_refs"][0],
            "    issue_refs:\n",
        )
        entries = validate.parse_manifest_session_entries(text, MANIFEST)
        self.assertEqual(entries[0]["issue_refs"], [])

    def test_manifest_accepts_non_empty_block_issue_refs(self):
        entry = support.make_entry(101)
        entries = validate.parse_manifest_session_entries(
            support.make_manifest([entry]),
            MANIFEST,
        )
        self.assertEqual(entries[0]["issue_refs"], [entry["issue_refs"][0]])

    def test_manifest_rejects_duplicate_issue_refs_declarations(self):
        entry = support.make_entry(101)
        text = support.make_manifest([entry]).replace(
            '    issue_refs:\n      - "%s"\n' % entry["issue_refs"][0],
            "    issue_refs: []\n"
            "    issue_refs:\n"
            '      - "%s"\n' % entry["issue_refs"][0],
        )
        with self.assertRaises(validate.ValidationError) as raised:
            validate.parse_manifest_session_entries(text, MANIFEST)
        self.assertIn("duplicate field issue_refs", str(raised.exception))

    def test_manifest_rejects_inline_then_block_issue_refs(self):
        entry = support.make_entry(101)
        text = support.make_manifest([entry]).replace(
            '    issue_refs:\n      - "%s"\n' % entry["issue_refs"][0],
            "    issue_refs:\n"
            '      - "%s"\n'
            "    issue_refs: []\n" % entry["issue_refs"][0],
        )
        with self.assertRaises(validate.ValidationError) as raised:
            validate.parse_manifest_session_entries(text, MANIFEST)
        self.assertIn("duplicate field issue_refs", str(raised.exception))

    def test_inline_empty_issue_refs_keeps_mapping_consistency(self):
        # A pre-policy Issue with no declaration: the manifest entry carries
        # no issue_refs and the PR row is LEGACY_UNDECLARED/N/A. The historical
        # path must still resolve, which proves the empty list did not disable
        # the OD-A2/OD-A3 mapping checks.
        entry = support.make_entry(101)
        world = self.make_valid_world(
            entries=[entry],
            issue_created="2031-01-01T00:00:00Z",
            issue_body=ISSUE_BODY_UNDECLARED,
            pr_body=support.make_pr_body(
                number=101,
                refs=[EVIDENCE_A],
                issue_status="LEGACY_UNDECLARED",
                issue_refs=[],
            ),
        )
        _install_text(
            world,
            MANIFEST,
            self._manifest_with_inline_empty_issue_refs(entry),
        )
        result, output = self.capture_validator()
        self.assertEqual(result, 0, output)
        self.assertIn("AI-SESSION-EVIDENCE: NOT_APPLICABLE", output)

    # --- B: Markdown emphasis around a label -----------------------------

    def test_bold_label_inline_field_is_recognised(self):
        body = "- **AI-assisted work:** YES"
        self.assertEqual(
            validate._extract_field(body, "AI-assisted work"),
            "YES",
        )

    def test_underscore_label_inline_field_is_recognised(self):
        body = "- __AI-assisted work__: NO"
        self.assertEqual(
            validate._extract_field(body, "AI-assisted work"),
            "NO",
        )

    def test_bold_label_heading_field_is_recognised(self):
        body = "## **AI-assisted work**\n\nYES\n"
        self.assertEqual(
            validate._extract_field(body, "AI-assisted work"),
            "YES",
        )

    def test_bold_label_does_not_hide_an_unknown_field(self):
        body = "- **Made-up field:** YES"
        self.assertIsNone(validate._extract_field(body, "AI-assisted work"))

    def test_bold_value_still_fails_the_yes_no_enumeration(self):
        body = "- **AI-assisted work:** MAYBE"
        with self.assertRaises(validate.ValidationError) as raised:
            validate._parse_status(
                validate._extract_field(body, "AI-assisted work"),
                "PR",
            )
        self.assertIn("AI-assisted work must be YES or NO", str(raised.exception))

    def test_bold_label_full_run_still_requires_evidence(self):
        world = self.make_valid_world()
        world["pr"]["body"] = world["pr"]["body"].replace(
            "## AI-assisted work\n\nYES",
            "- **AI-assisted work:** YES",
        )
        result, output = self.capture_validator()
        self.assertEqual(result, 0, output)

    # --- C: exact `Session evidence` alias --------------------------------

    def test_short_session_evidence_alias_is_read(self):
        body = f"- **Session evidence:** {EVIDENCE_A}"
        self.assertEqual(
            validate._extract_field(body, "Session evidence reference(s)"),
            EVIDENCE_A,
        )

    def test_long_session_evidence_name_still_works(self):
        body = f"- Session evidence reference(s): {EVIDENCE_A}"
        self.assertEqual(
            validate._extract_field(body, "Session evidence reference(s)"),
            EVIDENCE_A,
        )

    def test_alias_is_one_field_not_two(self):
        # Both spellings resolve through the same canonical label, so a value
        # written under the short form is the value the long form reads.
        body = f"- Session evidence: {EVIDENCE_A}"
        self.assertEqual(
            validate._extract_field(body, "Session evidence reference(s)"),
            validate._extract_field(body, "Session evidence"),
        )

    def test_session_evidence_section_heading_is_not_the_field(self):
        # A prose section titled "Session evidence" must not be captured as
        # the reference list; only the inline bullet declares the field.
        body = (
            "- **Session evidence:** "
            f"{EVIDENCE_A}\n"
            "\n"
            "## Session Evidence\n"
            "\n"
            "This section explains the evidence in prose.\n"
        )
        self.assertEqual(
            validate._extract_field(body, "Session evidence reference(s)"),
            EVIDENCE_A,
        )

    def test_alias_with_empty_value_fails(self):
        body = "- Session evidence:\n- AI-assisted work: YES"
        with self.assertRaises(validate.ValidationError) as raised:
            validate._parse_reference_lines(
                validate._extract_field(body, "Session evidence reference(s)"),
                "PR",
            )
        self.assertIn("no evidence references", str(raised.exception))

    def test_alias_yes_with_na_still_fails(self):
        world = self.make_valid_world()
        world["pr"]["body"] = world["pr"]["body"].replace(
            f"## Session evidence reference(s)\n\n{EVIDENCE_A}",
            "## Session evidence reference(s)\n\nN/A",
        )
        result, output = self.capture_validator()
        self.assertNotEqual(result, 0, output)
        self.assertIn("PR: YES requires evidence references", output)

    def test_alias_yes_with_missing_path_still_fails(self):
        missing = "14-ai-development/work-items/AID-2026-001/evidence/absent.md"
        world = self.make_valid_world()
        world["pr"]["body"] = world["pr"]["body"].replace(
            f"## Session evidence reference(s)\n\n{EVIDENCE_A}",
            f"## Session evidence reference(s)\n\n{missing}",
        )
        result, output = self.capture_validator()
        self.assertNotEqual(result, 0, output)
        self.assertIn("path does not exist in PR Head Git tree", output)


class NoRelatedIssueDeclarationTests(unittest.TestCase):
    def test_exact_none_is_accepted(self):
        body = (
            "## Related issue(s)\n"
            "NONE\n"
        )
        self.assertEqual(
            validate.parse_related_issues(body, REPOSITORY),
            [],
        )

    def test_empty_related_issue_field_is_rejected(self):
        body = "## Related issue(s)\n\n"
        with self.assertRaisesRegex(
            validate.ValidationError,
            "no parseable Related Issues",
        ):
            validate.parse_related_issues(body, REPOSITORY)

    def test_malformed_none_values_are_rejected(self):
        for value in (
            "none",
            "NONE.",
            "NONE, #101",
            "NONE —no related Issue",
            "NONE #101",
        ):
            with self.subTest(value=value):
                body = f"Related issue(s): {value}\n"
                with self.assertRaises(validate.ValidationError):
                    validate.parse_related_issues(body, REPOSITORY)

    def test_owning_issue_alias_cannot_declare_none(self):
        body = "Owning Issue: NONE\n"
        with self.assertRaisesRegex(
            validate.ValidationError,
            "canonical Related issue",
        ):
            validate.parse_related_issues(body, REPOSITORY)

    def test_none_and_a_second_heading_field_are_ambiguous(self):
        body = (
            "Related issue(s): NONE\n"
            "## Related issue(s)\n"
            "#101\n"
        )
        with self.assertRaises(validate.ValidationError):
            validate.parse_related_issues(body, REPOSITORY)

    def test_empty_mapping_table_is_accepted_only_with_none(self):
        body = (
            "Related issue(s): NONE\n\n"
            "| Related Issue | Issue AI-assisted work | "
            "Evidence refs for this Issue |\n"
            "| --- | --- | --- |\n"
        )
        self.assertEqual(
            validate.parse_pr_issue_table(body, REPOSITORY),
            {},
        )

    def test_empty_mapping_table_without_none_is_rejected(self):
        body = (
            "Related issue(s): #101\n\n"
            "| Related Issue | Issue AI-assisted work | "
            "Evidence refs for this Issue |\n"
            "| --- | --- | --- |\n"
        )
        with self.assertRaisesRegex(
            validate.ValidationError,
            "no Issue rows",
        ):
            validate.parse_pr_issue_table(body, REPOSITORY)

    def test_none_with_mapping_data_row_is_rejected(self):
        body = (
            "Related issue(s): NONE\n\n"
            "| Related Issue | Issue AI-assisted work | "
            "Evidence refs for this Issue |\n"
            "| --- | --- | --- |\n"
            "| #101 | LEGACY_UNDECLARED | N/A |\n"
        )
        with self.assertRaisesRegex(
            validate.ValidationError,
            "cannot be combined",
        ):
            validate.parse_pr_issue_table(body, REPOSITORY)

    def test_none_with_empty_mapping_table_and_following_two_column_tables(self):
        body = (
            "## Related issue(s)\n\n"
            "NONE\n\n"
            "## AI-assisted work\n\n"
            "NO\n\n"
            "## Session evidence reference(s)\n\n"
            "N/A\n\n"
            "| Related Issue | Issue AI-assisted work | "
            "Evidence refs for this Issue |\n"
            "| --- | --- | --- |\n"
            "\n"
            "## Verification\n\n"
            "| Command | Result |\n"
            "| --- | --- |\n"
            "| pytest | pass |\n\n"
            "| State | APPROVED_TOOLS_CATALOG_SHA256 |\n"
            "| --- | --- |\n"
            "| APPROVED | deadbeef |\n"
        )
        self.assertEqual(
            validate.parse_pr_issue_table(body, REPOSITORY),
            {},
        )

    def test_mapping_table_with_three_column_data_row_is_accepted(self):
        body = (
            "| Related Issue | Issue AI-assisted work | "
            "Evidence refs for this Issue |\n"
            "| --- | --- | --- |\n"
            "| https://github.com/oahcom/"
            "AiMemoryBrainArchitecture/issues/101 | "
            "YES | evidence.md |\n"
        )
        self.assertEqual(
            validate.parse_pr_issue_table(body, REPOSITORY),
            {101: ("YES", ["evidence.md"])},
        )

    def test_mapping_table_rejects_two_column_data_row(self):
        body = (
            "| Related Issue | Issue AI-assisted work | "
            "Evidence refs for this Issue |\n"
            "| --- | --- | --- |\n"
            "| https://github.com/oahcom/"
            "AiMemoryBrainArchitecture/issues/101 | "
            "YES | evidence.md |\n"
            "| Command | Result |\n"
        )
        with self.assertRaisesRegex(
            validate.ValidationError,
            "each row must have exactly three columns",
        ):
            validate.parse_pr_issue_table(body, REPOSITORY)

    def test_none_with_empty_mapping_table_and_following_prose_is_accepted(self):
        body = (
            "Related issue(s): NONE\n\n"
            "| Related Issue | Issue AI-assisted work | "
            "Evidence refs for this Issue |\n"
            "| --- | --- | --- |\n"
            "\n"
            "Some prose paragraph after the table.\n"
        )
        self.assertEqual(
            validate.parse_pr_issue_table(body, REPOSITORY),
            {},
        )


if __name__ == "__main__":
    unittest.main()

class MarkdownSessionEvidenceRegressionTests(unittest.TestCase):

    def test_inline_code_mask_uses_real_backreference(self):
        line = "The example is `Session evidence reference(s):` here"
        masked = validate._mask_inline_code_spans(line)
        self.assertEqual(len(masked), len(line))
        self.assertNotIn("Session evidence reference(s)", masked)

    def test_inline_code_label_is_not_a_field_declaration(self):
        body = (
            "## Session evidence reference(s)\n"
            "- <P>\n"
            "- `AI-assisted work`: YES\n"
        )
        self.assertEqual(
            validate._extract_field(
                body,
                "Session evidence reference(s)",
            ),
            "- <P>",
        )
        self.assertIsNone(
            validate._extract_field(body, "AI-assisted work")
        )

    def test_bold_field_terminates_previous_field(self):
        body = (
            "## Session evidence reference(s)\n"
            "- <P>\n"
            "**AI-assisted work:** YES\n"
        )
        self.assertEqual(
            validate._extract_field(
                body,
                "Session evidence reference(s)",
            ),
            "- <P>",
        )
        self.assertEqual(
            validate._extract_field(body, "AI-assisted work"),
            "YES",
        )

    def test_backtick_wrapped_field_is_not_a_declaration(self):
        body = (
            "## Session evidence reference(s)\n"
            "- <P>\n"
            "- `AI-assisted work`: YES\n"
        )
        self.assertIsNone(
            validate._extract_field(body, "AI-assisted work")
        )

    def test_four_space_indented_code_does_not_declare_field(self):
        body = (
            "Example:\n"
            "\n"
            "    AI-assisted work: YES\n"
        )
        self.assertIsNone(
            validate._extract_field(body, "AI-assisted work")
        )

    def test_indented_fence_inside_list_is_ignored(self):
        body = (
            "## Session evidence reference(s)\n"
            "- real-path\n"
            "\n"
            "    ```text\n"
            "    AI-assisted work: YES\n"
            "    ```\n"
        )
        self.assertEqual(
            validate._extract_field(
                body,
                "Session evidence reference(s)",
            ),
            "- real-path",
        )

    def test_list_continuation_is_not_indented_code(self):
        body = (
            "## Session evidence reference(s)\n"
            "- first-path\n"
            "    continuation text\n"
        )
        self.assertEqual(
            validate._extract_field(
                body,
                "Session evidence reference(s)",
            ),
            "- first-path\n    continuation text",
        )

    def test_fenced_mapping_example_does_not_win(self):
        body = (
            "```markdown\n"
            "| Related Issue | Issue AI-assisted work | "
            "Evidence refs for this Issue |\n"
            "| --- | --- | --- |\n"
            "| #9999 | YES | fake-path |\n"
            "```\n"
            "\n"
            "| Related Issue | Issue AI-assisted work | "
            "Evidence refs for this Issue |\n"
            "| --- | --- | --- |\n"
            "| #1700 | YES | real-path |\n"
        )
        self.assertEqual(
            validate.parse_pr_issue_table(body, REPOSITORY),
            {1700: ("YES", ["real-path"])},
        )

    def test_inline_code_issue_reference_is_ignored(self):
        body = (
            "## Related issue(s)\n"
            "- #1700 (see `#1` doc)\n"
        )
        self.assertEqual(
            validate.parse_related_issues(body, REPOSITORY),
            [1700],
        )

    def test_escaped_issue_hash_is_not_a_reference(self):
        body = "## Related issue(s)\n- \\#123\n"
        with self.assertRaisesRegex(
            validate.ValidationError,
            "no parseable Related Issues",
        ):
            validate.parse_related_issues(body, REPOSITORY)

    def test_reference_line_normalization(self):
        cases = (
            ("- `P`", ["P"]),
            ("- **`P`**", ["P"]),
            ("- `P`.", ["P"]),
            ("+ `P`", ["P"]),
            ("- [P](https://example.invalid)", ["P"]),
            ("- <code>P</code>", ["P"]),
        )
        for source, expected in cases:
            with self.subTest(source=source):
                self.assertEqual(
                    validate._parse_reference_lines(source, "test"),
                    expected,
                )

    def test_reference_with_trailing_comment_is_rejected(self):
        with self.assertRaises(validate.ValidationError):
            validate._parse_reference_lines(
                "- `P` (round 2)",
                "test",
            )

    def test_inline_code_none_is_not_no_issue_declaration(self):
        body = "## Related issue(s)\n- `NONE`\n"
        with self.assertRaises(validate.ValidationError):
            validate.parse_related_issues(body, REPOSITORY)

    def test_duplicate_real_none_declarations_still_fail(self):
        body = (
            "Related issue(s): NONE\n"
            "## Related issue(s)\n"
            "NONE\n"
        )
        with self.assertRaises(validate.ValidationError):
            validate.parse_related_issues(body, REPOSITORY)

    def test_manifest_issue_refs_inline_empty_list_is_accepted(self):
        entry = support.make_entry(1700)
        manifest = support.make_manifest([entry])
        manifest = manifest.replace(
            "    issue_refs:\n"
            f'      - "{validate._canonical_issue_url(1700, REPOSITORY)}"\n',
            "    issue_refs: []\n",
        )
        result = validate.parse_manifest_session_entries(
            manifest,
            "manifest.yaml",
        )
        self.assertEqual(result[0]["issue_refs"], [])

    def test_manifest_issue_refs_eight_space_items_are_accepted(self):
        entry = support.make_entry(1700)
        manifest = support.make_manifest([entry])
        manifest = manifest.replace(
            "      - ",
            "        - ",
        )
        result = validate.parse_manifest_session_entries(
            manifest,
            "manifest.yaml",
        )
        self.assertEqual(
            result[0]["issue_refs"],
            [validate._canonical_issue_url(1700, REPOSITORY)],
        )

    def test_manifest_duplicate_issue_refs_declaration_is_rejected(self):
        entry = support.make_entry(1700)
        manifest = support.make_manifest([entry])
        manifest = manifest.replace(
            "    issue_refs:\n",
            "    issue_refs: []\n    issue_refs:\n",
            1,
        )
        with self.assertRaises(validate.ValidationError):
            validate.parse_manifest_session_entries(
                manifest,
                "manifest.yaml",
            )
