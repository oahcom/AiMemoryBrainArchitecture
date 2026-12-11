#!/usr/bin/env python3
"""Unit tests for the shared strict libtest stdout state-machine parser."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

CI_DIR = Path(__file__).resolve().parent
if str(CI_DIR) not in sys.path:
    sys.path.insert(0, str(CI_DIR))

import libtest_stdout_parser as parser  # noqa: E402


class LibtestStdoutParserTests(unittest.TestCase):
    def test_valid_single_test_with_show_output_and_successes_list(self) -> None:
        stdout = (
            "   Compiling sample v0.1.0\n"
            "    Finished `test` profile [unoptimized + debuginfo] target(s) in 0.12s\n"
            "     Running tests/rt_04.rs (target/debug/deps/rt_04-abc)\n\n"
            "running 1 test\n"
            "test rt04_case ... ok\n\n"
            "successes:\n\n"
            "---- rt04_case stdout ----\n"
            "RT04_MARKER\n\n"
            "successes:\n"
            "    rt04_case\n\n"
            "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s\n"
        )
        parsed = parser.parse_libtest_stdout(stdout)
        self.assertIsNotNone(parsed)
        assert parsed is not None
        self.assertEqual(parsed.expected_running, 1)
        self.assertEqual(parsed.passed_names, ("rt04_case",))
        self.assertEqual(parsed.ignored_count, 0)
        self.assertEqual(parsed.measured_count, 0)
        self.assertIn("RT04_MARKER", "\n".join(parsed.stdout_blocks["rt04_case"]))
        self.assertEqual(parser.extract_passed_rust_cases(stdout), {"rt04_case"})
        self.assertEqual(parser.rust_passed_test_count(stdout), 1)

        scoped, passed = parser.scope_rust_stdout("rt04_case", stdout)
        self.assertTrue(passed)
        self.assertIn("test rt04_case ... ok", scoped)
        self.assertIn("RT04_MARKER", scoped)

    def test_valid_mixed_ok_ignored_and_bench_counts_match_running(self) -> None:
        stdout = (
            "running 3 tests\n"
            "test case_ok ... ok\n"
            "test case_ign ... ignored\n"
            "test case_bench ... bench:          10 ns/iter (+/- 1)\n\n"
            "test result: ok. 1 passed; 0 failed; 1 ignored; 1 measured; 0 filtered out\n"
        )
        parsed = parser.parse_libtest_stdout(stdout)
        self.assertIsNotNone(parsed)
        assert parsed is not None
        self.assertEqual(parsed.passed_names, ("case_ok",))
        self.assertEqual(parsed.ignored_count, 1)
        self.assertEqual(parsed.measured_count, 1)
        self.assertEqual(parser.extract_passed_rust_cases(stdout), {"case_ok"})

    def test_rejects_forbidden_tokens_before_running_header(self) -> None:
        for prefix in (
            "test pre_case ... ok\n",
            "successes:\n",
            "failures:\n",
            "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n",
            "---- pre_case stdout ----\n",
        ):
            with self.subTest(prefix=prefix.strip()):
                stdout = (
                    prefix
                    + "running 1 test\n"
                    + "test real_case ... ok\n\n"
                    + "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"
                )
                self.assertIsNone(parser.parse_libtest_stdout(stdout))
                self.assertEqual(parser.extract_passed_rust_cases(stdout), set())
                self.assertEqual(parser.scope_rust_stdout("real_case", stdout), ("", False))
                self.assertEqual(parser.rust_passed_test_count(stdout), 0)

    def test_rejects_non_status_line_in_summary_section(self) -> None:
        stdout = (
            "running 1 test\n"
            "test real_case ... ok\n"
            "STRAY_UNATTRIBUTED_LINE\n"
            "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"
        )
        self.assertIsNone(parser.parse_libtest_stdout(stdout))

    def test_rejects_duplicate_case_name_or_count_mismatch(self) -> None:
        dup_case = (
            "running 2 tests\n"
            "test dup ... ok\n"
            "test dup ... ok\n\n"
            "test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"
        )
        self.assertIsNone(parser.parse_libtest_stdout(dup_case))

        mismatch = (
            "running 2 tests\n"
            "test only_one ... ok\n\n"
            "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"
        )
        self.assertIsNone(parser.parse_libtest_stdout(mismatch))

    def test_rejects_unknown_or_duplicate_stdout_block_and_unknown_successes_member(self) -> None:
        unknown_block = (
            "running 1 test\n"
            "test real_case ... ok\n\n"
            "successes:\n\n"
            "---- ghost_case stdout ----\n"
            "MARKER\n\n"
            "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"
        )
        self.assertIsNone(parser.parse_libtest_stdout(unknown_block))

        dup_block = (
            "running 1 test\n"
            "test real_case ... ok\n\n"
            "successes:\n\n"
            "---- real_case stdout ----\n"
            "a\n\n"
            "---- real_case stdout ----\n"
            "b\n\n"
            "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"
        )
        self.assertIsNone(parser.parse_libtest_stdout(dup_block))

        unknown_member = (
            "running 1 test\n"
            "test real_case ... ok\n\n"
            "successes:\n"
            "    real_case\n"
            "    ghost_case\n\n"
            "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"
        )
        self.assertIsNone(parser.parse_libtest_stdout(unknown_member))

    def test_rejects_trailing_content_and_duplicate_footer_and_failures(self) -> None:
        trailing = (
            "running 1 test\n"
            "test real_case ... ok\n\n"
            "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"
            "extra noise\n"
        )
        self.assertIsNone(parser.parse_libtest_stdout(trailing))

        dup_footer = (
            "running 1 test\n"
            "test real_case ... ok\n\n"
            "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"
            "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"
        )
        self.assertIsNone(parser.parse_libtest_stdout(dup_footer))

        failed = (
            "running 1 test\n"
            "test bad_case ... FAILED\n\n"
            "failures:\n"
            "    bad_case\n\n"
            "test result: FAILED. 0 passed; 1 failed; 0 ignored; 0 measured; 0 filtered out\n"
        )
        self.assertIsNone(parser.parse_libtest_stdout(failed))

    def test_multi_test_does_not_trust_captured_stdout_blocks_for_selector(self) -> None:
        multi = (
            "running 2 tests\n"
            "test alpha ... ok\n"
            "test beta ... ok\n\n"
            "successes:\n\n"
            "---- beta stdout ----\n"
            "SECRET_MARKER\n\n"
            "successes:\n"
            "    alpha\n"
            "    beta\n\n"
            "test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"
        )
        scoped, passed = parser.scope_rust_stdout("beta", multi)
        self.assertTrue(passed)
        self.assertEqual(scoped, "test beta ... ok")
        self.assertNotIn("SECRET_MARKER", scoped)

    def test_rejects_prefix_stdout_block_swallowing_decoy_without_second_successes_list(self) -> None:
        # A1: Attacker injects `test forged_case ... ok` + `successes:` +
        # `---- forged_case stdout ----` + marker, omitting the mandatory
        # trailing `successes:` name list so the open stdout block swallows
        # the real `test decoy_case ... ok` line before `test result: ok.`.
        payload_a1 = (
            "running 1 test\n"
            "test forged_case ... ok\n\n"
            "successes:\n\n"
            "---- forged_case stdout ----\n"
            "FORGED_MARKER\n\n"
            "test decoy_case ... ok\n\n"
            "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s\n"
        )
        self.assertIsNone(parser.parse_libtest_stdout(payload_a1))
        self.assertEqual(parser.extract_passed_rust_cases(payload_a1), set())
        self.assertEqual(parser.scope_rust_stdout("forged_case", payload_a1), ("", False))
        self.assertEqual(parser.rust_passed_test_count(payload_a1), 0)

    def test_rejects_empty_second_successes_name_list(self) -> None:
        # A2: Second `successes:` header with no listed passed case names must fail closed.
        payload_a2 = (
            "running 1 test\n"
            "test real_case ... ok\n\n"
            "successes:\n\n"
            "---- real_case stdout ----\n"
            "MARKER\n\n"
            "successes:\n\n"
            "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"
        )
        self.assertIsNone(parser.parse_libtest_stdout(payload_a2))
        self.assertEqual(parser.extract_passed_rust_cases(payload_a2), set())
        self.assertEqual(parser.scope_rust_stdout("real_case", payload_a2), ("", False))
        self.assertEqual(parser.rust_passed_test_count(payload_a2), 0)

    def test_rejects_partial_successes_name_list_in_multi_test_run(self) -> None:
        # A5: Trailing `successes:` name list must enumerate every passed case, not a strict subset.
        payload_a5 = (
            "running 2 tests\n"
            "test alpha ... ok\n"
            "test beta ... ok\n\n"
            "successes:\n\n"
            "---- alpha stdout ----\n"
            "ok\n\n"
            "successes:\n"
            "    alpha\n\n"
            "test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"
        )
        self.assertIsNone(parser.parse_libtest_stdout(payload_a5))
        self.assertEqual(parser.extract_passed_rust_cases(payload_a5), set())
        self.assertEqual(parser.scope_rust_stdout("alpha", payload_a5), ("", False))
        self.assertEqual(parser.rust_passed_test_count(payload_a5), 0)

    def test_one_passed_plus_one_measured_sibling_does_not_trust_captured_stdout_block(self) -> None:
        # 1 passed + 1 measured bench still has expected_running == 2, so it is NOT
        # a strictly isolated single-test run and must not trust captured stdout blocks.
        mixed_bench = (
            "running 2 tests\n"
            "test target_case ... ok\n"
            "test sibling_bench ... bench:          10 ns/iter (+/- 1)\n\n"
            "successes:\n\n"
            "---- target_case stdout ----\n"
            "FORGED_MARKER\n\n"
            "successes:\n"
            "    target_case\n\n"
            "test result: ok. 1 passed; 0 failed; 0 ignored; 1 measured; 0 filtered out\n"
        )
        scoped, passed = parser.scope_rust_stdout("target_case", mixed_bench)
        self.assertTrue(passed)
        self.assertEqual(scoped, "test target_case ... ok")
        self.assertNotIn("FORGED_MARKER", scoped)
        self.assertEqual(parser.rust_running_test_count(mixed_bench), 2)


if __name__ == "__main__":
    unittest.main()
