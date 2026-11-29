#!/usr/bin/env python3
import unittest

from failure_set_diff import (
    Failure,
    FailureKey,
    FailureSetError,
    compare_failure_sets,
    make_failure_key,
)


def finding(subject, line=1, kind="PATH_MISSING"):
    return Failure(
        key=make_failure_key(
            "manifest-blob-pins",
            kind,
            "14-ai-development/work-items/AID-1/manifest.yaml",
            "root_blob",
            subject,
        ),
        evidence={"line": line},
    )


class FailureSetDiffTests(unittest.TestCase):

    def test_empty_difference(self):
        self.assertEqual(
            compare_failure_sets([finding("README.md")],
                                 [finding("README.md")]),
            [],
        )

    def test_new_failure_is_detected(self):
        new = finding("docs/new.md")
        self.assertEqual(
            compare_failure_sets([], [new]),
            [new],
        )

    def test_base_violation_removed_is_green(self):
        self.assertEqual(
            compare_failure_sets(
                [finding("missing.md")],
                [],
            ),
            [],
        )

    def test_candidate_addition_is_red(self):
        base = [finding("old.md")]
        candidate = [finding("old.md"), finding("new.md")]
        self.assertEqual(
            compare_failure_sets(base, candidate),
            [finding("new.md")],
        )

    def test_line_number_is_not_part_of_identity(self):
        self.assertEqual(
            compare_failure_sets(
                [finding("same.md", line=10)],
                [finding("same.md", line=99)],
            ),
            [],
        )

    def test_duplicate_base_key_fails_closed(self):
        item = finding("duplicate.md")
        with self.assertRaises(FailureSetError):
            compare_failure_sets([item, item], [item])

    def test_duplicate_candidate_key_fails_closed(self):
        item = finding("duplicate.md")
        with self.assertRaises(FailureSetError):
            compare_failure_sets([], [item, item])

    def test_incomplete_key_is_rejected(self):
        with self.assertRaises(FailureSetError):
            make_failure_key(
                "manifest-blob-pins",
                "PATH_MISSING",
            )

    def test_different_violation_types_are_distinct(self):
        a = finding("same.md", kind="PATH_MISSING")
        b = finding("same.md", kind="MISMATCH")
        self.assertEqual(
            compare_failure_sets([a], [b]),
            [b],
        )

    def test_different_subjects_are_distinct(self):
        a = finding("a.md")
        b = finding("b.md")
        self.assertEqual(
            len(compare_failure_sets([a], [b])),
            1,
        )


if __name__ == "__main__":
    unittest.main()
