#!/usr/bin/env python3
"""Heading-normalization tests for session-evidence validation (issue #1779)."""
from __future__ import annotations

import contextlib
import io
import os
import unittest
from unittest import mock

from scripts.governance.session_evidence import validate
from tests.session_evidence.test_validate import (
    EFFECTIVE_AT,
    REPOSITORY,
    _install_evidence_text,
    make_valid_world,
    run_validator,
)


class SessionEvidenceHeadingNormalizationTests(unittest.TestCase):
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
        self.patch_validate("gh_graphql", world["graphql"])
        self.patch_validate("gh_tree", world["tree"])
        self.patch_validate("gh_blob_text", world["blob_text"])
        return world

    def capture_validator(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = run_validator()
        return result, output.getvalue()

    def test_evidence_document_accepts_numbered_required_headings(self):
        # Issue #1779: explicitly supported numeric prefixes such as
        # "## 1. Session role / use case", "## 3. Actual AI input", and
        # "## 4.1. AI-visible output" normalize to the exact required heading.
        cases = [
            (
                "single_level_dotted",
                """## 1. Session role / use case

IMPLEMENTER — repository implementation.

## 3. Actual AI input

The actual prompt supplied to the AI:
Review the implementation requirements and produce the requested work.

## 4. AI-visible output

The actual output returned by the AI:
The implementation was completed and the validation results were reported.
""",
            ),
            (
                "multi_level_dotted",
                """### 1.1 Session role

IMPLEMENTER — repository implementation.

### 2.3. Actual AI input

The actual prompt supplied to the AI:
Review the implementation requirements and produce the requested work.

### 2.4 AI-visible output

The actual output returned by the AI:
The implementation was completed and the validation results were reported.
""",
            ),
            (
                "numbered_role_and_emphasis",
                """## 1. Role

IMPLEMENTER — repository implementation.

## **3. Actual AI input**

The actual prompt supplied to the AI:
Review the implementation requirements and produce the requested work.

## 4. **AI-visible output**

The actual output returned by the AI:
The implementation was completed and the validation results were reported.
""",
            ),
        ]
        for label, evidence_text in cases:
            with self.subTest(case=label):
                world = make_valid_world()
                _install_evidence_text(world, evidence_text)
                self.install_world(world)
                result, output = self.capture_validator()
                self.assertEqual(result, 0, output)

    def test_evidence_document_negative_control_aid_2026_435_missing_input(self):
        # Issue #1779 negative control (PR #1728 / AID-2026-435): a document
        # that omits the required "Actual AI input" section must remain
        # rejected by the real validator entry point.
        world = make_valid_world()
        _install_evidence_text(
            world,
            """# Session role / use case

Documentation-only branch-protection fact synchronization.

## Work-item identity

| Field | Value |
| --- | --- |
| Work item ID | AID-2026-435 |

## AI-visible output

Returned OLD/NEW replacement blocks for the specified source lines.

## Execution and evidence status

All details recorded.
""",
        )
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertNotEqual(result, 0)
        self.assertIn("missing required section Actual AI input", output)

    def test_evidence_document_rejects_unsupported_numbering_and_similar_headings(self):
        # Issue #1779: unsupported punctuation, non-numeric prefixes, body
        # text, level-7 headings, and partial/approximate titles must fail.
        rejected_inputs = [
            ("paren_prefix", "## 3) Actual AI input\n\nPrompt text.\n"),
            ("colon_prefix", "## 3: Actual AI input\n\nPrompt text.\n"),
            ("dash_prefix", "## 3 - Actual AI input\n\nPrompt text.\n"),
            ("bare_integer", "## 3 Actual AI input\n\nPrompt text.\n"),
            ("roman_prefix", "## III. Actual AI input\n\nPrompt text.\n"),
            ("similar_title", "## 3. Actual AI input notes\n\nPrompt text.\n"),
            ("body_text_only", "3. Actual AI input\n\nPrompt text.\n"),
            ("level_7_heading", "####### 3. Actual AI input\n\nPrompt text.\n"),
        ]
        for label, bad_section in rejected_inputs:
            with self.subTest(case=label):
                world = make_valid_world()
                _install_evidence_text(
                    world,
                    f"""# 1. Session role / use case

IMPLEMENTER — repository implementation.

{bad_section}
## 4. AI-visible output

The actual output returned by the AI:
The implementation was completed and the validation results were reported.
""",
                )
                self.install_world(world)
                result, output = self.capture_validator()
                self.assertNotEqual(result, 0, output)
                self.assertIn("missing required section Actual AI input", output)


class MarkdownHeadingNormalizationRegressionTests(unittest.TestCase):
    def test_fenced_role_heading_does_not_satisfy_evidence_role_requirement(self):
        evidence_doc = (
            "# Session Evidence\n\n"
            "```markdown\n"
            "## Session role / use case\n"
            "Example inside fenced code block\n"
            "```\n\n"
            "## Actual AI input\n"
            "Prompt text.\n\n"
            "## AI-visible output\n"
            "Output text.\n"
        )
        with self.assertRaisesRegex(
            validate.ValidationError,
            "missing Session role / use case",
        ):
            validate._validate_evidence_document(
                evidence_doc,
                "evidence.md",
            )

    def test_tilde_fenced_role_heading_does_not_satisfy_evidence_role_requirement(self):
        evidence_doc = (
            "# Session Evidence\n\n"
            "~~~markdown\n"
            "## 1. Session role / use case\n"
            "Example inside tilde fenced code block\n"
            "~~~\n\n"
            "## Actual AI input\n"
            "Prompt text.\n\n"
            "## AI-visible output\n"
            "Output text.\n"
        )
        with self.assertRaisesRegex(
            validate.ValidationError,
            "missing Session role / use case",
        ):
            validate._validate_evidence_document(
                evidence_doc,
                "evidence.md",
            )

    def test_approximate_role_headings_are_rejected(self):
        for bad_heading in (
            "## Session role / use case notes",
            "## 1. Session role / use case notes",
            "## Role playing",
            "## Session role: extra context",
            "## Role summary",
        ):
            with self.subTest(bad_heading=bad_heading):
                evidence_doc = (
                    "# Session Evidence\n\n"
                    f"{bad_heading}\n"
                    "Not an exact role heading.\n\n"
                    "## Actual AI input\n"
                    "Prompt text.\n\n"
                    "## AI-visible output\n"
                    "Output text.\n"
                )
                with self.assertRaisesRegex(
                    validate.ValidationError,
                    "missing Session role / use case",
                ):
                    validate._validate_evidence_document(
                        evidence_doc,
                        "evidence.md",
                    )




class ParseEvidenceRegionFencedCodeTests(unittest.TestCase):
    """Regression tests for fenced code block handling in _parse_evidence_region."""

    def test_fenced_heading_cannot_satisfy_required_section(self) -> None:
        doc = (
            "## 1. Session role\n"
            "Reviewer\n\n"
            "```markdown\n"
            "## 2. Actual AI input\n"
            "fake fenced input\n"
            "```\n\n"
            "## 3. AI-visible output\n"
            "real output\n"
        )
        with self.assertRaises(validate.ValidationError) as ctx:
            validate._validate_evidence_document(doc, "fenced-bypass.md")
        self.assertIn("missing required section Actual AI input", str(ctx.exception))

    def test_fenced_hash_comment_does_not_truncate_section(self) -> None:
        doc = (
            "## 1. Session role\n"
            "Reviewer\n\n"
            "## 2. Actual AI input\n"
            "```bash\n"
            "# not a markdown heading\n"
            "echo hello\n"
            "```\n\n"
            "## 3. AI-visible output\n"
            "```python\n"
            "# also not a heading\n"
            "print('ok')\n"
            "```\n"
        )
        validate._validate_evidence_document(doc, "fenced-body.md")


if __name__ == "__main__":
    unittest.main()
