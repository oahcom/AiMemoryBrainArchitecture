#!/usr/bin/env python3
"""Regression tests for GOV-DOC-001 BILINGUAL-MANIFEST: COMPLETE declarations."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from test_check_bilingual_docs import (  # noqa: E402
    GATE,
    commit_file,
    git,
    make_repo,
    run_gate,
)


class CompleteManifestDeclarationTests(unittest.TestCase):
    """Regression tests for Issue #477: line-anchored COMPLETE manifest parsing."""

    SRC_REL = "00-governance/fixture.md"
    EN_REL = "docs/en/00-governance/fixture.md"
    ZH_REL = "docs/zh-CN/00-governance/fixture.md"

    def _commit_pair(self, root: Path) -> tuple[str, str]:
        make_repo(root)
        for rel, text in (
            (self.SRC_REL, "# Fixture\n\nInitial source.\n"),
            (self.EN_REL, "# Fixture\n\nInitial English body.\n"),
            (self.ZH_REL, "# 样例\n\n初始中文正文。\n"),
        ):
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "seed paired docs")
        base = git(root, "rev-parse", "HEAD")
        for rel, text in (
            (self.SRC_REL, "# Fixture\n\nUpdated source.\n"),
            (self.EN_REL, "# Fixture\n\nUpdated English body.\n"),
            (self.ZH_REL, "# 样例\n\n更新后的中文正文。\n"),
        ):
            (root / rel).write_text(text, encoding="utf-8")
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "update paired docs")
        return base, git(root, "rev-parse", "HEAD")

    def test_negation_substring_does_not_satisfy_complete_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base, head = self._commit_pair(root)
            body = "BILINGUAL-MANIFEST: COMPLETE 目前还不成立，本 PR 只改了一侧。"
            code, combined = run_gate(root, base, head, body=body)
        self.assertEqual(code, 1, combined)
        self.assertIn("COMPLETE manifest", combined)

    def test_unfilled_pr_template_line_does_not_satisfy_complete_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base, head = self._commit_pair(root)
            body = "- Manifest: BILINGUAL-MANIFEST: COMPLETE | PENDING | BILINGUAL-EXCEPTION: APPROVED"
            code, combined = run_gate(root, base, head, body=body)
        self.assertEqual(code, 1, combined)

    def test_duplicate_complete_manifest_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base, head = self._commit_pair(root)
            body = "BILINGUAL-MANIFEST: COMPLETE\n\nBILINGUAL-MANIFEST: COMPLETE\n"
            code, combined = run_gate(root, base, head, body=body)
        self.assertEqual(code, 1, combined)
        self.assertIn("Duplicate", combined)

    def test_valid_manifest_does_not_exempt_single_sided_mirror_edit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = make_repo(root)
            head = commit_file(root, self.EN_REL)
            body = (
                "BILINGUAL-MANIFEST: COMPLETE\n"
                "- Semantic parity reviewed by: reviewer-session-1\n"
                "- Pairs covered: all pairs in this PR\n"
            )
            code, combined = run_gate(root, base, head, body=body)
        self.assertEqual(code, 1, combined)

    def test_line_anchored_and_template_manifest_with_attribution_pass(self) -> None:
        for marker in (
            "BILINGUAL-MANIFEST: COMPLETE",
            "- Manifest: BILINGUAL-MANIFEST: COMPLETE",
        ):
            with self.subTest(marker=marker):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    base, head = self._commit_pair(root)
                    body = (
                        f"{marker}\n"
                        "- Semantic parity reviewed by: reviewer-session-1\n"
                        "- Pairs covered: all pairs in this PR\n"
                    )
                    code, combined = run_gate(root, base, head, body=body)
                self.assertEqual(code, 0, combined)
                self.assertIn(
                    "This is a structural gate only; semantic parity requires independent review.",
                    combined,
                )

    def test_placeholder_attribution_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base, head = self._commit_pair(root)
            body = (
                "BILINGUAL-MANIFEST: COMPLETE\n"
                "- Semantic parity reviewed by: TBD\n"
                "- Pairs covered: all pairs in this PR\n"
            )
            code, combined = run_gate(root, base, head, body=body)
        self.assertEqual(code, 1, combined)
        self.assertIn("Semantic parity reviewed by:", combined)

    def test_missing_attribution_fields_fail_closed(self) -> None:
        cases = (
            ("bare_complete", "BILINGUAL-MANIFEST: COMPLETE\n"),
            (
                "missing_pairs",
                "BILINGUAL-MANIFEST: COMPLETE\n"
                "- Semantic parity reviewed by: reviewer-session-1\n",
            ),
            (
                "missing_reviewer",
                "BILINGUAL-MANIFEST: COMPLETE\n"
                "- Pairs covered: docs/en/00-governance/fixture.md <-> docs/zh-CN/00-governance/fixture.md\n",
            ),
        )
        for name, body in cases:
            with self.subTest(case=name):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    base, head = self._commit_pair(root)
                    code, combined = run_gate(root, base, head, body=body)
                self.assertEqual(code, 1, combined)
                self.assertIn("Missing required", combined)

    def test_compound_pending_and_template_placeholders_fail_closed(self) -> None:
        cases = (
            ("pending-3acct-independent-review", "all pairs"),
            ("TBD (review pending)", "all pairs"),
            ("<reviewer-session>", "all pairs"),
            ("reviewer-session-1", "PENDING: all pairs"),
            ("reviewer-session-1", "<路径列表>"),
            ("待审", "all pairs"),
            ("待评审", "all pairs"),
            ("未评审", "all pairs"),
            ("待复核", "all pairs"),
            ("未经评审", "all pairs"),
        )
        for reviewer, pairs in cases:
            with self.subTest(reviewer=reviewer, pairs=pairs):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    base, head = self._commit_pair(root)
                    body = (
                        "BILINGUAL-MANIFEST: COMPLETE\n"
                        f"- Semantic parity reviewed by: {reviewer}\n"
                        f"- Pairs covered: {pairs}\n"
                    )
                    code, combined = run_gate(root, base, head, body=body)
                self.assertEqual(code, 1, combined)
                self.assertIn("non-placeholder", combined)

    def test_duplicate_attribution_fields_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base, head = self._commit_pair(root)
            body = (
                "BILINGUAL-MANIFEST: COMPLETE\n"
                "- Semantic parity reviewed by: reviewer-session-1\n"
                "- Semantic parity reviewed by: reviewer-session-2\n"
                "- Pairs covered: docs/en/00-governance/fixture.md <-> docs/zh-CN/00-governance/fixture.md\n"
            )
            code, combined = run_gate(root, base, head, body=body)
        self.assertEqual(code, 1, combined)
        self.assertIn("Duplicate '- Semantic parity reviewed by:'", combined)

    def test_crlf_and_indentation_with_arrow_pairs_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base, head = self._commit_pair(root)
            body = (
                "  - Manifest: BILINGUAL-MANIFEST: COMPLETE  \r\n"
                "  - Semantic parity reviewed by: acct3, acct10 (independent review)\r\n"
                "  - Pairs covered: docs/en/00-governance/fixture.md <-> docs/zh-CN/00-governance/fixture.md\r\n"
            )
            code, combined = run_gate(root, base, head, body=body)
        self.assertEqual(code, 0, combined)

    def test_non_complete_pr_with_unfilled_template_attribution_not_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = make_repo(root)
            head = commit_file(root, "scripts/non_doc_helper.py")
            body = (
                "- Manifest: BILINGUAL-MANIFEST: PENDING\n"
                "- Semantic parity reviewed by:\n"
                "- Pairs covered: <paths>\n"
            )
            code, combined = run_gate(root, base, head, body=body)
        self.assertEqual(code, 0, combined)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, base = self._commit_pair(root)
            (root / self.EN_REL).write_text("# Fixture\n\nEnglish-only update.\n", encoding="utf-8")
            git(root, "add", "-A")
            git(root, "commit", "-q", "-m", "en-only update")
            head = git(root, "rev-parse", "HEAD")
            body = (
                "BILINGUAL-EXCEPTION: APPROVED\n"
                "- Exception Owner: @owner\n"
                "- Authoritative language/version: en v1\n"
                "- Missing counterpart path: docs/zh-CN/00-governance/fixture.md\n"
                "- Exact source revision: abc1234\n"
                "- Due date (YYYY-MM-DD): 2026-12-31\n"
                "- Tracking Issue/PR: #477\n"
                "- Approval evidence: owner-comment-1\n"
                "- Semantic parity reviewed by:\n"
                "- Pairs covered:\n"
            )
            code, combined = run_gate(root, base, head, body=body)
        self.assertEqual(code, 0, combined)

    def test_fenced_code_block_example_does_not_satisfy_complete_manifest(self) -> None:
        for fence in ("```text", "~~~"):
            close = fence[:3]
            with self.subTest(fence=fence):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    base, head = self._commit_pair(root)
                    body = (
                        "Documentation example only:\n"
                        f"{fence}\n"
                        "BILINGUAL-MANIFEST: COMPLETE\n"
                        "- Semantic parity reviewed by: reviewer-session-1\n"
                        "- Pairs covered: all pairs in this PR\n"
                        f"{close}\n"
                    )
                    code, combined = run_gate(root, base, head, body=body)
                self.assertEqual(code, 1, combined)
                self.assertIn("COMPLETE manifest", combined)

    def test_simultaneous_complete_and_approved_exception_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = make_repo(root)
            head = commit_file(root, self.EN_REL)
            body = (
                "BILINGUAL-MANIFEST: COMPLETE\n"
                "- Semantic parity reviewed by: reviewer-session-1\n"
                "- Pairs covered: docs/en/00-governance/fixture.md\n"
                "BILINGUAL-EXCEPTION: APPROVED\n"
                "- Exception Owner: @owner\n"
                "- Authoritative language/version: en v1\n"
                "- Missing counterpart path: docs/zh-CN/00-governance/fixture.md\n"
                "- Exact source revision: abc1234\n"
                "- Due date (YYYY-MM-DD): 2026-12-31\n"
                "- Tracking Issue/PR: #477\n"
                "- Approval evidence: owner-comment-1\n"
            )
            code, combined = run_gate(root, base, head, body=body)
        self.assertEqual(code, 1, combined)
        self.assertIn("cannot declare both", combined)

    def test_pairs_covered_requires_paths_or_all_pairs_scope(self) -> None:
        bad_values = (
            "looks good to me",
            "reviewed docs/en/example.md and other unrelated items",
            "docs/../secret.md",
        )
        for value in bad_values:
            with self.subTest(value=value):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    base, head = self._commit_pair(root)
                    body = (
                        "BILINGUAL-MANIFEST: COMPLETE\n"
                        "- Semantic parity reviewed by: reviewer-session-1\n"
                        f"- Pairs covered: {value}\n"
                    )
                    code, combined = run_gate(root, base, head, body=body)
                self.assertEqual(code, 1, combined)
                self.assertIn("Pairs covered:", combined)

    def test_indented_code_and_html_comment_do_not_satisfy_complete_manifest(self) -> None:
        cases = (
            (
                "four_space_indented",
                "    BILINGUAL-MANIFEST: COMPLETE\n"
                "    - Semantic parity reviewed by: reviewer-session-1\n"
                "    - Pairs covered: all pairs in this PR\n",
            ),
            (
                "tab_indented",
                "\tBILINGUAL-MANIFEST: COMPLETE\n"
                "\t- Semantic parity reviewed by: reviewer-session-1\n"
                "\t- Pairs covered: all pairs in this PR\n",
            ),
            (
                "html_comment",
                "<!--\n"
                "BILINGUAL-MANIFEST: COMPLETE\n"
                "- Semantic parity reviewed by: reviewer-session-1\n"
                "- Pairs covered: all pairs in this PR\n"
                "-->\n",
            ),
            (
                "unclosed_html_comment",
                "<!-- hidden comment without closing marker\n"
                "BILINGUAL-MANIFEST: COMPLETE\n"
                "- Semantic parity reviewed by: reviewer-session-1\n"
                "- Pairs covered: all pairs in this PR\n",
            ),
        )
        for name, body in cases:
            with self.subTest(case=name):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    base, head = self._commit_pair(root)
                    code, combined = run_gate(root, base, head, body=body)
                self.assertEqual(code, 1, combined)
                self.assertIn("COMPLETE manifest", combined)

    def test_exception_negation_fenced_and_duplicate_do_not_bypass_gate(self) -> None:
        fields = (
            "- Exception Owner: @owner\n"
            "- Authoritative language/version: en v1\n"
            "- Missing counterpart path: docs/zh-CN/00-governance/fixture.md\n"
            "- Exact source revision: abc1234\n"
            "- Due date (YYYY-MM-DD): 2026-12-31\n"
            "- Tracking Issue/PR: #477\n"
            "- Approval evidence: owner-comment-1\n"
        )
        cases = (
            ("negation_prose", "This PR does not declare BILINGUAL-EXCEPTION: APPROVED.\n" + fields),
            ("fenced_code", "```text\nBILINGUAL-EXCEPTION: APPROVED\n```\n" + fields),
            (
                "indented_closing_backtick_fence",
                "```text\nexample\n    ```\nBILINGUAL-EXCEPTION: APPROVED\n" + fields + "```\n",
            ),
            (
                "indented_closing_tilde_fence",
                "~~~text\nexample\n    ~~~\nBILINGUAL-EXCEPTION: APPROVED\n" + fields + "~~~\n",
            ),
            ("mixed_indent_code", "   \tBILINGUAL-EXCEPTION: APPROVED\n" + fields),
            ("unclosed_html_comment", "<!-- hidden\nBILINGUAL-EXCEPTION: APPROVED\n" + fields),
            ("duplicate", "BILINGUAL-EXCEPTION: APPROVED\nBILINGUAL-EXCEPTION: APPROVED\n" + fields),
            (
                "duplicate_field",
                "BILINGUAL-EXCEPTION: APPROVED\n"
                + fields
                + "- Exception Owner: TBD\n",
            ),
            (
                "invented_label_suffix",
                "BILINGUAL-EXCEPTION: APPROVED\n"
                + fields.replace(
                    "- Approval evidence: owner-comment-1\n",
                    "- Approval evidence (invented): owner-comment-1\n",
                ),
            ),
            (
                "angle_placeholder",
                "BILINGUAL-EXCEPTION: APPROVED\n"
                + fields.replace("- Exception Owner: @owner\n", "- Exception Owner: <owner>\n"),
            ),
            (
                "compound_placeholder",
                "BILINGUAL-EXCEPTION: APPROVED\n"
                + fields.replace("- Exception Owner: @owner\n", "- Exception Owner: pending-owner\n"),
            ),
            (
                "unverified_placeholder",
                "BILINGUAL-EXCEPTION: APPROVED\n"
                + fields.replace("- Approval evidence: owner-comment-1\n", "- Approval evidence: UNVERIFIED\n"),
            ),
            (
                "due_date_trailing_garbage",
                "BILINGUAL-EXCEPTION: APPROVED\n"
                + fields.replace("- Due date (YYYY-MM-DD): 2026-12-31\n", "- Due date (YYYY-MM-DD): 2026-12-31garbage\n"),
            ),
            (
                "impossible_calendar_date",
                "BILINGUAL-EXCEPTION: APPROVED\n"
                + fields.replace("- Due date (YYYY-MM-DD): 2026-12-31\n", "- Due date (YYYY-MM-DD): 2026-02-30\n"),
            ),
            (
                "unsafe_missing_path",
                "BILINGUAL-EXCEPTION: APPROVED\n"
                + fields.replace(
                    "- Missing counterpart path: docs/zh-CN/00-governance/fixture.md\n",
                    "- Missing counterpart path: ../../outside.md\n",
                ),
            ),
            (
                "all_pairs_missing_path",
                "BILINGUAL-EXCEPTION: APPROVED\n"
                + fields.replace(
                    "- Missing counterpart path: docs/zh-CN/00-governance/fixture.md\n",
                    "- Missing counterpart path: all pairs in this PR\n",
                ),
            ),
        )
        for name, body in cases:
            with self.subTest(case=name):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    _, base = self._commit_pair(root)
                    (root / self.EN_REL).write_text("# Fixture\n\nEnglish-only update.\n", encoding="utf-8")
                    git(root, "add", "-A")
                    git(root, "commit", "-q", "-m", "en-only update")
                    head = git(root, "rev-parse", "HEAD")
                    code, combined = run_gate(root, base, head, body=body)
                self.assertEqual(code, 1, combined)

    def test_pairs_covered_accepts_root_file_and_double_dot_filename(self) -> None:
        for value in ("README.md", "docs/foo..bar.md"):
            with self.subTest(value=value):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    base, head = self._commit_pair(root)
                    body = (
                        "BILINGUAL-MANIFEST: COMPLETE\n"
                        "- Semantic parity reviewed by: reviewer-session-1\n"
                        f"- Pairs covered: {value}\n"
                    )
                    code, combined = run_gate(root, base, head, body=body)
                self.assertEqual(code, 0, combined)

    def test_mixed_whitespace_indented_complete_manifest_is_ignored(self) -> None:
        for prefix in ("   \t", " \t", "  \t"):
            with self.subTest(prefix=repr(prefix)):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    base, head = self._commit_pair(root)
                    body = (
                        f"{prefix}BILINGUAL-MANIFEST: COMPLETE\n"
                        "- Semantic parity reviewed by: reviewer-session-1\n"
                        "- Pairs covered: all pairs in this PR\n"
                    )
                    code, combined = run_gate(root, base, head, body=body)
                self.assertEqual(code, 1, combined)
                self.assertIn("COMPLETE manifest", combined)

    def test_indented_closing_fence_does_not_close_code_block(self) -> None:
        cases = (
            (
                "backtick_4_spaces",
                "```text\nexample only\n    ```\n"
                "BILINGUAL-MANIFEST: COMPLETE\n"
                "- Semantic parity reviewed by: reviewer-session-1\n"
                "- Pairs covered: all pairs in this PR\n"
                "```\n",
            ),
            (
                "tilde_4_spaces",
                "~~~text\nexample only\n    ~~~\n"
                "BILINGUAL-MANIFEST: COMPLETE\n"
                "- Semantic parity reviewed by: reviewer-session-1\n"
                "- Pairs covered: all pairs in this PR\n"
                "~~~\n",
            ),
            (
                "backtick_mixed_tab_indent",
                "```text\nexample only\n   \t```\n"
                "BILINGUAL-MANIFEST: COMPLETE\n"
                "- Semantic parity reviewed by: reviewer-session-1\n"
                "- Pairs covered: all pairs in this PR\n"
                "```\n",
            ),
        )
        for name, body in cases:
            with self.subTest(case=name):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    base, head = self._commit_pair(root)
                    code, combined = run_gate(root, base, head, body=body)
                self.assertEqual(code, 1, combined)
                self.assertIn("COMPLETE manifest", combined)


    def test_complete_manifest_rejects_explicit_unreviewed_reviewer_values(self) -> None:
        rejected_reviewers = (
            "no one",
            "NO ONE",
            "no-one",
            "nobody",
            "Nobody",
            "not reviewed",
            "Not-Reviewed",
            "unreviewed",
            "UNREVIEWED",
            "not assigned",
            "unassigned",
            "无人审查",
            "not checked",
            "not-checked",
            "not_checked",
            "not verified",
            "Not-Verified",
            "not_verified",
            "not yet reviewed",
            "not-yet-reviewed",
            "not_yet_reviewed",
            "not performed",
            "not-performed",
            "not_performed",
            "not completed",
            "not-completed",
            "not_completed",
            "skipped",
            "SKIPPED",
            "尚未审查",
            "本PR尚未审查",
            "未核验",
            "语义未核验",
        )
        for reviewer in rejected_reviewers:
            with self.subTest(reviewer=reviewer):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    base, head = self._commit_pair(root)
                    body = (
                        "BILINGUAL-MANIFEST: COMPLETE\n"
                        f"- Semantic parity reviewed by: {reviewer}\n"
                        "- Pairs covered: all pairs in this PR\n"
                    )
                    code, combined = run_gate(root, base, head, body=body)
                self.assertEqual(code, 1, combined)
                self.assertIn("placeholder", combined.lower())

    def test_complete_manifest_rejects_sentence_punctuation_bypass_values(self) -> None:
        rejected_reviewers = (
            "not reviewed.",
            "nobody.",
            "unreviewed!",
            "TBD.",
            "未审查。",
            "TODO?",
            "skipped!",
            "no one.",
            "尚未审查！",
            "未核验？",
            "TBD—",
            "TBD–",
            "TBD…",
            "not reviewed—",
            "nobody—",
            "未复核",
            "未经审查",
            "待确认",
            "待补充",
            "待填写",
            "未确定",
        )
        for reviewer in rejected_reviewers:
            with self.subTest(reviewer=reviewer):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    base, head = self._commit_pair(root)
                    body = (
                        "BILINGUAL-MANIFEST: COMPLETE\n"
                        f"- Semantic parity reviewed by: {reviewer}\n"
                        "- Pairs covered: all pairs in this PR\n"
                    )
                    code, combined = run_gate(root, base, head, body=body)
                self.assertEqual(code, 1, combined)
                self.assertIn("placeholder", combined.lower())

    def test_container_fenced_code_blocks_do_not_satisfy_complete_or_exception(self) -> None:
        complete_cases = (
            (
                "unordered_list_backtick_fence",
                "- ```text\n"
                "  BILINGUAL-MANIFEST: COMPLETE\n"
                "  - Semantic parity reviewed by: reviewer-session-1\n"
                "  - Pairs covered: all pairs in this PR\n"
                "  ```\n",
            ),
            (
                "ordered_list_backtick_fence",
                "1. ```text\n"
                "   BILINGUAL-MANIFEST: COMPLETE\n"
                "   - Semantic parity reviewed by: reviewer-session-1\n"
                "   - Pairs covered: all pairs in this PR\n"
                "   ```\n",
            ),
            (
                "blockquote_tilde_fence",
                "> ~~~text\n"
                "BILINGUAL-MANIFEST: COMPLETE\n"
                "- Semantic parity reviewed by: reviewer-session-1\n"
                "- Pairs covered: all pairs in this PR\n"
                "> ~~~\n",
            ),
        )
        for name, body in complete_cases:
            with self.subTest(case=name):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    base, head = self._commit_pair(root)
                    code, combined = run_gate(root, base, head, body=body)
                self.assertEqual(code, 1, combined)
                self.assertIn("COMPLETE manifest", combined)

        fields = (
            "  - Exception Owner: @owner\n"
            "  - Authoritative language/version: en v1\n"
            "  - Missing counterpart path: docs/zh-CN/00-governance/fixture.md\n"
            "  - Exact source revision: abc1234\n"
            "  - Due date (YYYY-MM-DD): 2026-12-31\n"
            "  - Tracking Issue/PR: #477\n"
            "  - Approval evidence: owner-comment-1\n"
        )
        exception_cases = (
            ("unordered_list_exception_fence", "- ```text\n  BILINGUAL-EXCEPTION: APPROVED\n" + fields + "  ```\n"),
            ("blockquote_exception_fence", "> ```text\nBILINGUAL-EXCEPTION: APPROVED\n" + fields + "> ```\n"),
        )
        for name, body in exception_cases:
            with self.subTest(case=name):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    _, base = self._commit_pair(root)
                    (root / self.EN_REL).write_text("# Fixture\n\nEnglish-only update.\n", encoding="utf-8")
                    git(root, "add", "-A")
                    git(root, "commit", "-q", "-m", "en-only update")
                    head = git(root, "rev-parse", "HEAD")
                    code, combined = run_gate(root, base, head, body=body)
                self.assertEqual(code, 1, combined)

    def test_nested_list_fenced_block_closes_cleanly_before_real_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base, head = self._commit_pair(root)
            body = (
                "- - ```text\n"
                "      example only\n"
                "    ```\n"
                "BILINGUAL-MANIFEST: COMPLETE\n"
                "- Semantic parity reviewed by: reviewer-session-1\n"
                "- Pairs covered: all pairs in this PR\n"
            )
            code, combined = run_gate(root, base, head, body=body)
        self.assertEqual(code, 0, combined)

    def test_mismatched_container_closing_fence_does_not_bypass_gate(self) -> None:
        cases = (
            (
                "unquoted_fence_after_blockquote_fence",
                "> ```text\n"
                "> example only\n"
                "```\n"
                "BILINGUAL-MANIFEST: COMPLETE\n"
                "- Semantic parity reviewed by: reviewer-session-1\n"
                "- Pairs covered: all pairs in this PR\n",
            ),
            (
                "unindented_fence_after_list_fence",
                "- ```text\n"
                "  example only\n"
                "```\n"
                "BILINGUAL-MANIFEST: COMPLETE\n"
                "- Semantic parity reviewed by: reviewer-session-1\n"
                "- Pairs covered: all pairs in this PR\n",
            ),
        )
        for name, body in cases:
            with self.subTest(case=name):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    base, head = self._commit_pair(root)
                    code, combined = run_gate(root, base, head, body=body)
                self.assertEqual(code, 1, combined)
                self.assertIn("COMPLETE manifest", combined)

    def test_raw_html_block_declarations_are_ignored_fail_closed(self) -> None:
        cases = (
            (
                "pre_block_multiline",
                "<pre>\n"
                "BILINGUAL-MANIFEST: COMPLETE\n"
                "</pre>\n"
                "- Semantic parity reviewed by: reviewer-session-1\n"
                "- Pairs covered: all pairs in this PR\n",
            ),
            (
                "pre_block_with_attrs_uppercase",
                "<PRE class=\"example\">\n"
                "BILINGUAL-MANIFEST: COMPLETE\n"
                "</PRE>\n"
                "- Semantic parity reviewed by: reviewer-session-1\n"
                "- Pairs covered: all pairs in this PR\n",
            ),
            (
                "script_block",
                "<script>\n"
                "BILINGUAL-MANIFEST: COMPLETE\n"
                "</script>\n"
                "- Semantic parity reviewed by: reviewer-session-1\n"
                "- Pairs covered: all pairs in this PR\n",
            ),
            (
                "style_block",
                "<style>\n"
                "BILINGUAL-MANIFEST: COMPLETE\n"
                "</style>\n"
                "- Semantic parity reviewed by: reviewer-session-1\n"
                "- Pairs covered: all pairs in this PR\n",
            ),
            (
                "textarea_block",
                "<textarea>\n"
                "BILINGUAL-MANIFEST: COMPLETE\n"
                "</textarea>\n"
                "- Semantic parity reviewed by: reviewer-session-1\n"
                "- Pairs covered: all pairs in this PR\n",
            ),
            (
                "unclosed_pre_block_fail_closed",
                "<pre>\n"
                "BILINGUAL-MANIFEST: COMPLETE\n"
                "- Semantic parity reviewed by: reviewer-session-1\n"
                "- Pairs covered: all pairs in this PR\n",
            ),
            (
                "blockquote_nested_pre_block",
                "> <pre>\n"
                "> BILINGUAL-MANIFEST: COMPLETE\n"
                "> </pre>\n"
                "- Semantic parity reviewed by: reviewer-session-1\n"
                "- Pairs covered: all pairs in this PR\n",
            ),
        )
        for name, body in cases:
            with self.subTest(case=name):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    base, head = self._commit_pair(root)
                    code, combined = run_gate(root, base, head, body=body)
                self.assertEqual(code, 1, combined)
                self.assertIn("COMPLETE manifest", combined)

    def test_real_manifest_outside_raw_html_block_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base, head = self._commit_pair(root)
            body = (
                "<pre>\n"
                "BILINGUAL-MANIFEST: COMPLETE\n"
                "</pre>\n"
                "BILINGUAL-MANIFEST: COMPLETE\n"
                "- Semantic parity reviewed by: reviewer-session-1\n"
                "- Pairs covered: all pairs in this PR\n"
            )
            code, combined = run_gate(root, base, head, body=body)
        self.assertEqual(code, 0, combined)

if __name__ == "__main__":
    unittest.main(verbosity=2)
