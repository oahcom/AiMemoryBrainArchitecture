#!/usr/bin/env python3
"""Unit tests for check_pr_body_path_claims.py."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path

from check_pr_body_path_claims import extract_claims, main


class CheckPRBodyPathClaimsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if shutil.which("git") is None:
            raise unittest.SkipTest("git is not available on PATH")

        cls.temp_dir = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temp_dir.name)

        cls._git("init", "-q")

        (cls.root / "reviews/x").mkdir(parents=True)
        (cls.root / "scripts/ci").mkdir(parents=True)

        (cls.root / "reviews/x/REVIEW.md").write_text(
            "# A\n"
            "second line\n"
            "third line text\n"
            "## B. Fixture heading\n"
            "fifth line\n",
            encoding="utf-8",
        )

        (cls.root / "scripts/ci/thing.py").write_text(
            "print('fixture')\n",
            encoding="utf-8",
        )

        cls._git(
            "-c", "user.email=test@example.com",
            "-c", "user.name=Test",
            "add", ".",
        )
        cls._git(
            "-c", "user.email=test@example.com",
            "-c", "user.name=Test",
            "commit", "-m", "fixture",
        )

        cls.sha = cls._git("rev-parse", "HEAD").strip()
        cls.addClassCleanup(cls.temp_dir.cleanup)

    @classmethod
    def _git(cls, *args: str) -> str:
        result = subprocess.run(
            ["git", *args],
            cwd=cls.root,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=True,
        )
        return result.stdout

    def run_gate(self, body: str, *extra: str) -> tuple[int, str]:
        output = StringIO()

        with redirect_stdout(output):
            result = main(
                [
                    "--root", str(self.root),
                    "--head", self.sha,
                    "--body", body,
                    *extra,
                ]
            )

        return result, output.getvalue()

    def test_bare_path_exists_passes(self) -> None:
        code, output = self.run_gate(
            "Reviewed reviews/x/REVIEW.md."
        )

        self.assertEqual(code, 0)
        self.assertIn("1/1 claims verified", output)
        self.assertIn("(1 bare path, 0 path:line, 0 section)", output)

    def test_bare_path_missing_exits_1(self) -> None:
        code, output = self.run_gate(
            "Reviewed reviews/x/MISSING.md."
        )

        self.assertEqual(code, 1)
        self.assertIn(
            "CLAIM_PATH_MISSING reviews/x/MISSING.md",
            output,
        )

    def test_path_line_in_range_without_quote_passes(self) -> None:
        code, output = self.run_gate(
            "See reviews/x/REVIEW.md:3 for details."
        )

        self.assertEqual(code, 0)
        self.assertIn("1/1 claims verified", output)
        self.assertIn("(0 bare path, 1 path:line, 0 section)", output)

    def test_path_line_out_of_range_exits_1(self) -> None:
        code, output = self.run_gate(
            "See reviews/x/REVIEW.md:999."
        )

        self.assertEqual(code, 1)
        self.assertIn(
            "CLAIM_LINE_OUT_OF_RANGE reviews/x/REVIEW.md:999 "
            "(file has 5 lines)",
            output,
        )

    def test_quote_matches_line_passes(self) -> None:
        code, output = self.run_gate(
            "`reviews/x/REVIEW.md:3` `third line text`"
        )

        self.assertEqual(code, 0)
        self.assertIn("1/1 claims verified", output)

    def test_quote_mismatch_exits_1(self) -> None:
        code, output = self.run_gate(
            "`reviews/x/REVIEW.md:3` `third line`"
        )

        self.assertEqual(code, 1)
        self.assertIn(
            "CLAIM_QUOTE_MISMATCH reviews/x/REVIEW.md:3",
            output,
        )
        self.assertIn("  claimed: third line", output)
        self.assertIn("  actual:  third line text", output)

    def test_claim_followed_by_another_claim_has_no_quote(self) -> None:
        code, output = self.run_gate(
            "`reviews/x/REVIEW.md:3` — R-08 row, evidence "
            "`scripts/ci/thing.py:1`"
        )

        self.assertEqual(code, 0)
        self.assertIn("2/2 claims verified", output)
        self.assertNotIn("CLAIM_QUOTE_MISMATCH", output)

    def test_fenced_block_claims_are_not_checked(self) -> None:
        body = (
            "Normal text.\n"
            "```text\n"
            "reviews/x/MISSING.md\n"
            "`reviews/x/REVIEW.md:3` `wrong quote`\n"
            "```\n"
        )

        code, output = self.run_gate(body)

        self.assertEqual(code, 0)
        self.assertIn("0/0 claims verified", output)
        self.assertIn(
            "(0 bare path, 0 path:line, 0 section)",
            output,
        )
        self.assertNotIn("CLAIM_PATH_MISSING", output)
        self.assertNotIn("CLAIM_QUOTE_MISMATCH", output)

    def test_missing_head_sha_exits_2(self) -> None:
        stdout = StringIO()
        stderr = StringIO()

        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = main(
                [
                    "--root", str(self.root),
                    "--head", "invalid",
                    "--body", "reviews/x/REVIEW.md",
                ]
            )

        self.assertEqual(code, 2)
        self.assertIn("ERROR:", stderr.getvalue())

    def test_empty_body_exits_1(self) -> None:
        code, output = self.run_gate("")

        self.assertEqual(code, 1)
        self.assertIn("PR_BODY_EMPTY", output)
        self.assertIn(
            "PR body path claims: 0/0 claims verified "
            "(0 bare path, 0 path:line, 0 section), 1 violations",
            output,
        )

    def test_section_claim_exists_passes(self) -> None:
        code, output = self.run_gate(
            "`reviews/x/REVIEW.md` §A"
        )

        self.assertEqual(code, 0)
        self.assertIn("1/1 claims verified", output)
        self.assertIn("(0 bare path, 0 path:line, 1 section)", output)

    def test_section_claim_missing_exits_1(self) -> None:
        code, output = self.run_gate(
            "`reviews/x/REVIEW.md` §D"
        )

        self.assertEqual(code, 1)
        self.assertIn(
            "CLAIM_SECTION_MISSING reviews/x/REVIEW.md §D",
            output,
        )

    def test_section_marker_without_path_is_ignored(self) -> None:
        code, output = self.run_gate(
            "§D of both registers"
        )

        self.assertEqual(code, 0)
        self.assertIn("0/0 claims verified", output)
        self.assertNotIn("CLAIM_SECTION_MISSING", output)

    def test_two_existing_paths_separated_by_br_pass(self) -> None:
        code, output = self.run_gate(
            "| #1569 | YES | "
            "reviews/x/REVIEW.md<br>scripts/ci/thing.py |"
        )

        self.assertEqual(code, 0)
        self.assertIn("2/2 claims verified", output)
        self.assertIn(
            "(2 bare path, 0 path:line, 0 section)",
            output,
        )
        self.assertNotIn("CLAIM_PATH_MISSING", output)

    def test_br_separated_paths_report_only_missing_path(self) -> None:
        code, output = self.run_gate(
            "| #1569 | YES | "
            "reviews/x/REVIEW.md<br>reviews/x/MISSING.md |"
        )

        self.assertEqual(code, 1)
        self.assertIn(
            "CLAIM_PATH_MISSING reviews/x/MISSING.md",
            output,
        )
        self.assertNotIn(
            "CLAIM_PATH_MISSING reviews/x/REVIEW.md<br>",
            output,
        )
        self.assertNotIn(
            "reviews/x/REVIEW.md<br>reviews/x/MISSING.md",
            output,
        )
        self.assertIn("1/2 claims verified", output)
        self.assertIn(
            "(2 bare path, 0 path:line, 0 section), 1 violations",
            output,
        )

    def test_br_variants_are_case_insensitive_separators(self) -> None:
        code, output = self.run_gate(
            "reviews/x/REVIEW.md<BR/>"
            "scripts/ci/thing.py<Br />"
            "reviews/x/REVIEW.md<br>"
            "scripts/ci/thing.py"
        )

        self.assertEqual(code, 0)
        self.assertIn("4/4 claims verified", output)
        self.assertIn(
            "(4 bare path, 0 path:line, 0 section)",
            output,
        )
        self.assertNotIn("CLAIM_PATH_MISSING", output)

    def test_fullwidth_semicolon_separated_backticked_paths_are_independent(
        self,
    ) -> None:
        code, output = self.run_gate(
            "`reviews/x/REVIEW.md`；"
            "`scripts/ci/thing.py`"
        )

        self.assertEqual(code, 0)
        self.assertIn("2/2 claims verified", output)
        self.assertIn(
            "(2 bare path, 0 path:line, 0 section)",
            output,
        )

    def test_single_backticked_path_counts_as_one_claim(self) -> None:
        code, output = self.run_gate(
            "`reviews/x/REVIEW.md`"
        )

        self.assertEqual(code, 0)
        self.assertIn("1/1 claims verified", output)
        self.assertIn(
            "(1 bare path, 0 path:line, 0 section)",
            output,
        )

    def test_path_line_and_section_suffixes_survive_separators(
        self,
    ) -> None:
        code, output = self.run_gate(
            "`reviews/x/REVIEW.md:3`；"
            "`reviews/x/REVIEW.md` §A"
        )

        self.assertEqual(code, 0)
        self.assertIn("2/2 claims verified", output)
        self.assertIn(
            "(0 bare path, 1 path:line, 1 section)",
            output,
        )

    def test_existing_supported_path_characters_are_preserved(
        self,
    ) -> None:
        path = (
            "reviews/x/"
            "name-with_under.score~tilde@at+plus"
            "(round)[square]{curly}.md"
        )

        claims = extract_claims(path)

        self.assertEqual(len(claims), 1)
        self.assertEqual(claims[0].path, path)
        self.assertIsNone(claims[0].line)
        self.assertIsNone(claims[0].section)

    def test_markdown_punctuation_is_not_part_of_path(self) -> None:
        body = (
            "reviews/x/REVIEW.md；"
            "scripts/ci/thing.py，"
            "reviews/x/REVIEW.md、"
            "scripts/ci/thing.py"
        )

        claims = extract_claims(body)

        self.assertEqual(
            [claim.path for claim in claims],
            [
                "reviews/x/REVIEW.md",
                "scripts/ci/thing.py",
                "reviews/x/REVIEW.md",
                "scripts/ci/thing.py",
            ],
        )

    def test_brace_expanded_path_claim_is_rejected_without_truncation(
        self,
    ) -> None:
        expr = (
            "14-ai-development/work-items/AID-2026-432/"
            "{manifest.yaml,prompt-v1.md,session-evidence.md}"
        )
        code, output = self.run_gate(f"Updated `{expr}`.")

        self.assertEqual(code, 1)
        self.assertIn(
            f"CLAIM_BRACE_EXPANSION_UNSUPPORTED {expr}",
            output,
        )
        self.assertIn("separate literal path claim", output)
        self.assertNotIn("CLAIM_PATH_MISSING", output)
        self.assertEqual(extract_claims(f"Updated `{expr}`."), [])

    def test_separate_literal_paths_are_accepted(self) -> None:
        code, output = self.run_gate(
            "Updated `reviews/x/REVIEW.md`, `scripts/ci/thing.py`, "
            "and `reviews/x/REVIEW.md:3`."
        )

        self.assertEqual(code, 0)
        self.assertIn("3/3 claims verified", output)
        self.assertNotIn("CLAIM_BRACE_EXPANSION_UNSUPPORTED", output)

    def test_malformed_brace_expressions_are_rejected(self) -> None:
        malformed_cases = (
            "14-ai-development/work-items/AID-2026-432/{manifest.yaml,prompt-v1.md",
            "reviews/x/{REVIEW.md",
            "reviews/x/REVIEW}.md",
            "reviews/x/{}.md",
            "reviews/x/{a,{b,c}}.md",
            "reviews/x/{REVIEW.md,}",
        )
        for expr in malformed_cases:
            with self.subTest(expr=expr):
                code, output = self.run_gate(f"See `{expr}`.")
                self.assertEqual(code, 1, output)
                self.assertIn("CLAIM_BRACE_EXPANSION_UNSUPPORTED", output)
                self.assertIn("separate literal path claim", output)
                self.assertNotIn("CLAIM_PATH_MISSING", output)

    def test_bash_sequence_brace_expansions_are_rejected(self) -> None:
        sequence_cases = (
            "reviews/x/item-{1..5}.md",
            "reviews/x/item-{a..z}.md",
            "reviews/x/item-{A..Z}.md",
            "reviews/x/item-{01..10..2}.md",
            "reviews/x/item-{-2..2..1}.md",
        )
        for expr in sequence_cases:
            with self.subTest(expr=expr):
                code, output = self.run_gate(f"Updated `{expr}`.")
                self.assertEqual(code, 1, output)
                self.assertIn(
                    f"CLAIM_BRACE_EXPANSION_UNSUPPORTED {expr}",
                    output,
                )
                self.assertIn("separate literal path claim", output)
                self.assertNotIn("CLAIM_PATH_MISSING", output)
                self.assertEqual(extract_claims(f"Updated `{expr}`."), [])

    def test_brace_expression_inside_fenced_block_is_ignored(self) -> None:
        body = (
            "Example:\n"
            "```text\n"
            "14-ai-development/work-items/AID-2026-432/"
            "{manifest.yaml,prompt-v1.md,session-evidence.md}\n"
            "```\n"
            "Literal path: `reviews/x/REVIEW.md`.\n"
        )
        code, output = self.run_gate(body)

        self.assertEqual(code, 0, output)
        self.assertIn("1/1 claims verified", output)
        self.assertNotIn("CLAIM_BRACE_EXPANSION_UNSUPPORTED", output)

    def test_top_level_brace_expansion_rejected_even_when_both_files_exist(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            (repo / "reviews").mkdir(parents=True)
            (repo / "reviews/a.md").write_text("# A\n", encoding="utf-8")
            (repo / "reviews/b.md").write_text("# B\n", encoding="utf-8")
            subprocess.run(
                [
                    "git",
                    "-c",
                    "user.email=test@example.com",
                    "-c",
                    "user.name=Test",
                    "add",
                    ".",
                ],
                cwd=repo,
                check=True,
            )
            subprocess.run(
                [
                    "git",
                    "-c",
                    "user.email=test@example.com",
                    "-c",
                    "user.name=Test",
                    "commit",
                    "-q",
                    "-m",
                    "fixture",
                ],
                cwd=repo,
                check=True,
            )
            sha = subprocess.check_output(
                ["git", "rev-parse", "HEAD"],
                cwd=repo,
                text=True,
            ).strip()

            def run_in_repo(body: str) -> tuple[int, str]:
                buf = StringIO()
                with redirect_stdout(buf):
                    rc = main(
                        [
                            "--root",
                            str(repo),
                            "--head",
                            sha,
                            "--body",
                            body,
                        ]
                    )
                return rc, buf.getvalue()

            # Multi-path brace expansion must be rejected even when both files exist.
            expr = "{reviews/a.md,reviews/b.md}"
            code, output = run_in_repo(f"Updated `{expr}`.")
            self.assertEqual(code, 1, output)
            self.assertIn(
                f"CLAIM_BRACE_EXPANSION_UNSUPPORTED {expr}",
                output,
            )
            self.assertNotIn("CLAIM_PATH_MISSING", output)
            self.assertEqual(extract_claims(f"Updated `{expr}`."), [])

            # Genuine single-path wrapper remains accepted.
            ok_code, ok_output = run_in_repo("Updated `{reviews/a.md}`.")
            self.assertEqual(ok_code, 0, ok_output)
            self.assertIn("1/1 claims verified", ok_output)


if __name__ == "__main__":
    unittest.main()
