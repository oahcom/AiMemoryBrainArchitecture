#!/usr/bin/env python3
"""Tests for the review-contract baseline, its parser and its ratchet.

The ratchet is a set relation, so most of this file tests a pure function. The
tree-reading cases use a throwaway Git repository: the gate input must come from
the named commits, never from the working tree.
"""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_repository_hygiene as hygiene  # noqa: E402


MANIFEST = "14-ai-development/work-items/AID-2026-001/manifest.yaml"
OTHER_MANIFEST = "14-ai-development/work-items/AID-2026-002/manifest.yaml"

VALID_REVIEW = (
    "review:\n"
    "  required: true\n"
    "  status: PENDING\n"
    "  implementation_identity: NOT_AVAILABLE\n"
    "  reviewer_identity: NOT_AVAILABLE\n"
    "  evidence_refs: []\n"
    "  blocker_reason: null\n"
    "  exception_ref: null\n"
    "  reviewed_base_sha: null\n"
    "  reviewed_head_sha: null\n"
)

NINE_KEY_CODES = frozenset()


def baseline_text(entries=()):
    return hygiene._serialize_review_baseline(frozenset(entries))


def git(repo, *args):
    return subprocess.run(
        ["git", *args],
        cwd=repo,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
        encoding="utf-8",
        errors="replace",
    ).stdout.strip()


class ReviewRatchetTests(unittest.TestCase):
    """A-T: the set relations, with no Git and no filesystem."""

    def evaluate(self, baseline_base, baseline_head, findings_base, findings_head):
        return hygiene.evaluate_review_ratchet(
            baseline_base,
            baseline_head,
            findings_base,
            findings_head,
        )

    # A: a new noncompliant manifest is not covered by anything.
    def test_new_invalid_manifest_is_rejected(self):
        findings_head = {(MANIFEST, "REVIEW_NODE_MISSING")}
        result = self.evaluate(set(), set(), set(), findings_head)

        self.assertEqual(result["new_findings"], findings_head)
        self.assertFalse(result["passed"])

    # B: existing debt, unchanged, is still exempt.
    def test_existing_invalid_manifest_unchanged_is_allowed(self):
        debt = {(MANIFEST, "REVIEW_NODE_MISSING")}
        result = self.evaluate(debt, debt, debt, debt)

        self.assertEqual(result["effective_baseline"], debt)
        self.assertEqual(result["new_findings"], set())
        self.assertTrue(result["passed"])

    # C: a repaired manifest keeps the base-tree exemption for this PR and
    # loses it on the next one, because the next base tree no longer has the
    # finding.
    def test_fixed_manifest_shrinks_effective_baseline(self):
        debt = {(MANIFEST, "REVIEW_NODE_MISSING")}
        result = self.evaluate(debt, debt, debt, set())

        self.assertEqual(result["effective_baseline"], debt)
        self.assertEqual(result["new_findings"], set())
        self.assertTrue(result["passed"])

    # D: the baseline file itself may not grow.
    def test_baseline_growth_is_rejected(self):
        old = {(MANIFEST, "REVIEW_NODE_MISSING")}
        expanded = old | {(OTHER_MANIFEST, "REVIEW_NODE_MISSING")}
        result = self.evaluate(old, expanded, old, old)

        self.assertEqual(result["baseline_growth"], expanded - old)
        self.assertFalse(result["passed"])

    # E: the defect this design exists for. One violation morphing into
    # another is not "the same debt".
    def test_existing_violation_cannot_morph_into_another_violation(self):
        old = {(MANIFEST, "REVIEW_NODE_MISSING")}
        changed = {(MANIFEST, "REVIEW_NODE_NOT_MAPPING")}
        result = self.evaluate(old, old, old, changed)

        self.assertEqual(result["new_findings"], changed)
        self.assertFalse(result["passed"])

    # F: keeping the old violation while adding a new one is also growth.
    def test_existing_violation_plus_a_new_one_is_rejected(self):
        old = {(MANIFEST, "REVIEW_NODE_MISSING")}
        combined = old | {(MANIFEST, "REVIEW_FIELD_MISSING_REQUIRED")}
        result = self.evaluate(old, old, old, combined)

        self.assertEqual(
            result["new_findings"],
            {(MANIFEST, "REVIEW_FIELD_MISSING_REQUIRED")},
        )
        self.assertFalse(result["passed"])

    # G: stale entries exempt nothing and are not a failure.
    def test_stale_baseline_entry_is_not_a_failure(self):
        stale = {(MANIFEST, "REVIEW_NODE_MISSING")}
        result = self.evaluate(stale, stale, set(), set())

        self.assertEqual(result["stale_baseline"], stale)
        self.assertEqual(result["effective_baseline"], set())
        self.assertTrue(result["passed"])

    # M: removing debt is always allowed.
    def test_head_removing_a_violation_is_allowed(self):
        debt = {
            (MANIFEST, "REVIEW_NODE_MISSING"),
            (MANIFEST, "REVIEW_FIELD_MISSING_REQUIRED"),
        }
        result = self.evaluate(debt, debt, debt, {(MANIFEST, "REVIEW_NODE_MISSING")})

        self.assertEqual(result["new_findings"], set())
        self.assertTrue(result["passed"])

    # N: a stale entry does not restore an exemption the base tree lost.
    def test_stale_entry_does_not_restore_an_exemption(self):
        recorded = {(MANIFEST, "REVIEW_NODE_MISSING")}
        result = self.evaluate(recorded, recorded, set(), recorded)

        self.assertEqual(result["new_findings"], recorded)
        self.assertFalse(result["passed"])

    # T: shrinking the file is allowed.
    def test_baseline_shrink_is_allowed(self):
        old = {
            (MANIFEST, "REVIEW_NODE_MISSING"),
            (OTHER_MANIFEST, "REVIEW_NODE_MISSING"),
        }
        shrunk = {(MANIFEST, "REVIEW_NODE_MISSING")}
        result = self.evaluate(old, shrunk, old, shrunk)

        self.assertEqual(result["baseline_growth"], set())
        self.assertEqual(result["new_findings"], set())
        self.assertTrue(result["passed"])


class ReviewNodeTests(unittest.TestCase):
    """O-Q: the nine-key mapping is the only compliant shape."""

    def codes(self, text):
        return hygiene._review_violation_codes(text)

    def test_valid_nine_key_mapping_has_no_codes(self):
        self.assertEqual(self.codes(VALID_REVIEW), NINE_KEY_CODES)

    # O: the legacy bare scalar used to pass. It does not any more.
    def test_bare_pending_scalar_is_not_a_mapping(self):
        self.assertEqual(
            self.codes("review: PENDING\n"),
            {"REVIEW_NODE_NOT_MAPPING"},
        )

    def test_quoted_pending_scalar_is_not_a_mapping(self):
        self.assertEqual(
            self.codes("review: 'PENDING'\n"),
            {"REVIEW_NODE_NOT_MAPPING"},
        )

    # P: a half-built mapping is missing keys, not compliant.
    def test_partial_mapping_reports_every_missing_key(self):
        found = self.codes("review:\n  status: PENDING\n")
        self.assertIn("REVIEW_FIELD_MISSING_REQUIRED", found)
        self.assertIn("REVIEW_FIELD_MISSING_IMPLEMENTATION_IDENTITY", found)
        self.assertNotIn("REVIEW_FIELD_MISSING_STATUS", found)
        self.assertNotIn("REVIEW_NODE_NOT_MAPPING", found)

    # Q: all nine keys present, semantics invalid.
    def test_status_outside_the_contract_is_rejected(self):
        found = self.codes(VALID_REVIEW.replace("status: PENDING", "status: APPROVED"))
        self.assertEqual(found, {"REVIEW_STATUS_INVALID"})

    def test_passed_without_evidence_is_rejected(self):
        found = self.codes(
            VALID_REVIEW.replace("status: PENDING", "status: PASSED")
        )
        self.assertEqual(found, {"REVIEW_STATE_INVARIANT"})

    def test_unknown_field_is_reported_once(self):
        found = self.codes(
            VALID_REVIEW + "  note: legacy\n  report_ref: x.md\n"
        )
        self.assertEqual(found, {"REVIEW_FIELD_UNKNOWN"})

    def test_absent_node_is_reported_as_missing(self):
        self.assertEqual(
            self.codes("work_item_id: AID-2026-001\n"),
            {"REVIEW_NODE_MISSING"},
        )


class ReviewBaselineParserTests(unittest.TestCase):
    """The baseline is a machine input; every deviation fails closed."""

    ENTRY = (MANIFEST, "REVIEW_NODE_MISSING")

    def assert_rejected(self, text, fragment):
        with self.assertRaises(RuntimeError) as raised:
            hygiene._parse_review_baseline(text)
        self.assertIn(fragment, str(raised.exception))

    def test_round_trip(self):
        entries = {self.ENTRY, (OTHER_MANIFEST, "REVIEW_NODE_NOT_MAPPING")}
        text = hygiene._serialize_review_baseline(entries)
        self.assertEqual(hygiene._parse_review_baseline(text), entries)

    def test_empty_baseline_is_valid(self):
        self.assertEqual(hygiene._parse_review_baseline(baseline_text()), frozenset())

    def test_bom_is_rejected(self):
        self.assert_rejected("\ufeff" + baseline_text([self.ENTRY]), "BOM")

    def test_crlf_is_rejected(self):
        self.assert_rejected(
            baseline_text([self.ENTRY]).replace("\n", "\r\n"),
            "LF line endings",
        )

    def test_missing_final_newline_is_rejected(self):
        self.assert_rejected(
            baseline_text([self.ENTRY]).rstrip("\n"),
            "must end with a newline",
        )

    def test_duplicate_identity_is_rejected(self):
        self.assert_rejected(
            baseline_text([self.ENTRY]) + f"{MANIFEST}\tREVIEW_NODE_MISSING\n",
            "duplicate identity",
        )

    def test_unsorted_entries_are_rejected(self):
        text = (
            baseline_text()
            + f"{OTHER_MANIFEST}\tREVIEW_NODE_MISSING\n"
            + f"{MANIFEST}\tREVIEW_NODE_MISSING\n"
        )
        self.assert_rejected(text, "not sorted")

    def test_unknown_code_is_rejected(self):
        self.assert_rejected(
            baseline_text() + f"{MANIFEST}\tREVIEW_CONTRACT_INVALID\n",
            "unknown violation code",
        )

    def test_missing_header_line_is_rejected(self):
        text = baseline_text([self.ENTRY]).split("\n")
        del text[2]
        self.assert_rejected("\n".join(text), "header")

    def test_modified_header_line_is_rejected(self):
        text = baseline_text([self.ENTRY]).replace(
            "# Ratchet rule:",
            "# Ratchet rule (edited):",
        )
        self.assert_rejected(text, "header")

    def test_extra_header_comment_is_rejected(self):
        text = baseline_text([self.ENTRY]).replace(
            "# Encoding:",
            "# Extra line\n# Encoding:",
        )
        self.assert_rejected(text, "header")

    def test_empty_path_is_rejected(self):
        self.assert_rejected(
            baseline_text() + "\tREVIEW_NODE_MISSING\n",
            "empty path",
        )

    def test_two_tabs_are_rejected(self):
        self.assert_rejected(
            baseline_text() + f"{MANIFEST}\tREVIEW_NODE_MISSING\textra\n",
            "exactly one TAB",
        )

    def test_empty_code_is_rejected(self):
        self.assert_rejected(
            baseline_text() + f"{MANIFEST}\t\n",
            "empty code",
        )

    def test_trailing_whitespace_is_rejected(self):
        self.assert_rejected(
            baseline_text() + f"{MANIFEST}\tREVIEW_NODE_MISSING \n",
            "trailing whitespace",
        )

    def test_absolute_path_is_rejected(self):
        self.assert_rejected(
            baseline_text() + "/" + MANIFEST + "\tREVIEW_NODE_MISSING\n",
            "not a work-item manifest path",
        )

    def test_path_traversal_is_rejected(self):
        self.assert_rejected(
            baseline_text()
            + "../14-ai-development/work-items/AID-2026-001/manifest.yaml"
            + "\tREVIEW_NODE_MISSING\n",
            "not a work-item manifest path",
        )

    def test_non_manifest_path_is_rejected(self):
        self.assert_rejected(
            baseline_text() + "README.md\tREVIEW_NODE_MISSING\n",
            "not a work-item manifest path",
        )


class ReviewBaselineTreeTests(unittest.TestCase):
    """H, R, S and the bootstrap transition, against real Git trees."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        git(self.repo, "init", "-q")
        git(self.repo, "config", "user.name", "Review Baseline Test")
        git(self.repo, "config", "user.email", "review@example.invalid")
        frozen = (
            hygiene.REVIEW_CONTRACT_FREEZE_COMMIT,
            hygiene.REVIEW_CONTRACT_FROZEN_FINDING_COUNT,
        )
        self.addCleanup(self.restore_freeze, frozen)

    @staticmethod
    def restore_freeze(frozen):
        (
            hygiene.REVIEW_CONTRACT_FREEZE_COMMIT,
            hygiene.REVIEW_CONTRACT_FROZEN_FINDING_COUNT,
        ) = frozen

    def freeze(self, commit, count):
        """Anchor bootstrap to a fixture snapshot instead of the real one."""
        hygiene.REVIEW_CONTRACT_FREEZE_COMMIT = commit
        hygiene.REVIEW_CONTRACT_FROZEN_FINDING_COUNT = count
        return commit

    def tearDown(self):
        self.tmp.cleanup()

    def commit(self, files):
        for relative, text in files.items():
            target = self.repo / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(text.encode("utf-8"))
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "--allow-empty", "-m", "fixture")
        return git(self.repo, "rev-parse", "HEAD")

    def check(self, base, head):
        return hygiene.check_review_contract(
            str(self.repo),
            base,
            head,
            hygiene.tree_paths(str(self.repo), head),
        )

    # H: no recorded authority anywhere is not "nothing to check".
    def test_baseline_absent_from_both_trees_is_incomplete(self):
        base = self.commit({MANIFEST: "work_item_id: AID-2026-001\n"})
        head = self.commit({MANIFEST: "work_item_id: AID-2026-001\n"})

        with self.assertRaises(RuntimeError) as raised:
            self.check(base, head)
        self.assertIn("absent from both", str(raised.exception))

    # S: deleting the baseline is not a way to reset the debt.
    def test_deleted_baseline_is_incomplete(self):
        base = self.commit({
            MANIFEST: "work_item_id: AID-2026-001\n",
            hygiene.REVIEW_BASELINE_PATH: baseline_text(
                [(MANIFEST, "REVIEW_NODE_MISSING")]
            ),
        })
        head = self.commit({
            MANIFEST: "work_item_id: AID-2026-001\n",
        })
        (self.repo / hygiene.REVIEW_BASELINE_PATH).unlink()
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "delete baseline")
        head = git(self.repo, "rev-parse", "HEAD")

        with self.assertRaises(RuntimeError) as raised:
            self.check(base, head)
        self.assertIn("must never be removed", str(raised.exception))

    # R: the working tree is not a gate input.
    def test_working_tree_baseline_does_not_stand_in_for_the_tree(self):
        base = self.commit({MANIFEST: "work_item_id: AID-2026-001\n"})
        head = self.commit({MANIFEST: "work_item_id: AID-2026-001\n"})
        (self.repo / hygiene.REVIEW_BASELINE_PATH).parent.mkdir(
            parents=True, exist_ok=True
        )
        (self.repo / hygiene.REVIEW_BASELINE_PATH).write_bytes(
            baseline_text([(MANIFEST, "REVIEW_NODE_MISSING")]).encode("utf-8")
        )

        with self.assertRaises(RuntimeError):
            self.check(base, head)

    def test_bootstrap_transition_accepts_exactly_the_frozen_debt(self):
        freeze = self.freeze(
            self.commit({MANIFEST: "work_item_id: AID-2026-001\n"}),
            1,
        )
        head = self.commit({
            MANIFEST: "work_item_id: AID-2026-001\n",
            hygiene.REVIEW_BASELINE_PATH: baseline_text(
                [(MANIFEST, "REVIEW_NODE_MISSING")]
            ),
        })

        self.assertEqual(self.check(freeze, head), [])

    def test_bootstrap_transition_rejects_a_missing_entry(self):
        freeze = self.freeze(
            self.commit({
                MANIFEST: "work_item_id: AID-2026-001\n",
                OTHER_MANIFEST: "work_item_id: AID-2026-002\n",
            }),
            2,
        )
        head = self.commit({
            MANIFEST: "work_item_id: AID-2026-001\n",
            OTHER_MANIFEST: "work_item_id: AID-2026-002\n",
            hygiene.REVIEW_BASELINE_PATH: baseline_text(
                [(MANIFEST, "REVIEW_NODE_MISSING")]
            ),
        })

        violations = self.check(freeze, head)
        self.assertTrue(
            any("was left out of the baseline" in line for line in violations),
            violations,
        )

    def test_bootstrap_transition_rejects_an_entry_that_is_not_frozen_debt(self):
        freeze = self.freeze(self.commit({MANIFEST: VALID_REVIEW}), 0)
        head = self.commit({
            MANIFEST: VALID_REVIEW,
            hygiene.REVIEW_BASELINE_PATH: baseline_text(
                [(MANIFEST, "REVIEW_NODE_MISSING")]
            ),
        })

        violations = self.check(freeze, head)
        self.assertTrue(
            any("is not in the frozen debt snapshot" in line for line in violations),
            violations,
        )

    def test_bootstrap_transition_rejects_a_post_freeze_violation(self):
        freeze = self.freeze(
            self.commit({MANIFEST: "work_item_id: AID-2026-001\n"}),
            1,
        )
        head = self.commit({
            MANIFEST: "work_item_id: AID-2026-001\n",
            OTHER_MANIFEST: "work_item_id: AID-2026-002\n",
            hygiene.REVIEW_BASELINE_PATH: baseline_text(
                [(MANIFEST, "REVIEW_NODE_MISSING")]
            ),
        })

        violations = self.check(freeze, head)
        self.assertTrue(
            any(
                "appeared after the freeze commit" in line
                for line in violations
            ),
            violations,
        )

    # A post-freeze violation already on the base branch is not history, even
    # when the head repairs it: F_base must stay inside the frozen snapshot, so
    # the repair has to land on main first.
    def test_post_freeze_violation_on_base_is_rejected_even_if_head_repairs_it(self):
        freeze = self.freeze(
            self.commit({MANIFEST: "work_item_id: AID-2026-001\n"}),
            1,
        )
        base = self.commit({
            MANIFEST: "work_item_id: AID-2026-001\n",
            OTHER_MANIFEST: "work_item_id: AID-2026-002\n",
        })
        head = self.commit({
            MANIFEST: "work_item_id: AID-2026-001\n",
            OTHER_MANIFEST: VALID_REVIEW,
            hygiene.REVIEW_BASELINE_PATH: baseline_text(
                [(MANIFEST, "REVIEW_NODE_MISSING")]
            ),
        })

        violations = self.check(base, head)
        self.assertTrue(
            any(
                "post-freeze violation on the base tree" in line
                for line in violations
            ),
            violations,
        )

    # A head may not resurrect a frozen violation the base tree repaired.
    def test_frozen_violation_cannot_reappear_in_head(self):
        freeze = self.freeze(
            self.commit({
                MANIFEST: "work_item_id: AID-2026-001\n",
                OTHER_MANIFEST: "work_item_id: AID-2026-002\n",
            }),
            2,
        )
        base = self.commit({
            MANIFEST: "work_item_id: AID-2026-001\n",
            OTHER_MANIFEST: VALID_REVIEW,
        })
        head = self.commit({
            MANIFEST: "work_item_id: AID-2026-001\n",
            OTHER_MANIFEST: "work_item_id: AID-2026-002\n",
            hygiene.REVIEW_BASELINE_PATH: baseline_text([
                (MANIFEST, "REVIEW_NODE_MISSING"),
                (OTHER_MANIFEST, "REVIEW_NODE_MISSING"),
            ]),
        })

        violations = self.check(base, head)
        self.assertTrue(
            any("cannot reappear" in line for line in violations),
            violations,
        )

    # The defect this anchor exists for: a violation that landed on main after
    # the freeze must never be absorbed just because it sits in the base tree.
    def test_post_freeze_violation_present_on_base_is_not_grandfathered(self):
        freeze = self.freeze(
            self.commit({MANIFEST: "work_item_id: AID-2026-001\n"}),
            1,
        )
        base = self.commit({
            MANIFEST: "work_item_id: AID-2026-001\n",
            OTHER_MANIFEST: "work_item_id: AID-2026-002\n",
        })
        head = self.commit({
            MANIFEST: "work_item_id: AID-2026-001\n",
            OTHER_MANIFEST: "work_item_id: AID-2026-002\n",
            hygiene.REVIEW_BASELINE_PATH: baseline_text(
                [(MANIFEST, "REVIEW_NODE_MISSING")]
            ),
        })

        violations = self.check(base, head)
        self.assertTrue(
            any(
                "appeared after the freeze commit" in line
                for line in violations
            ),
            violations,
        )

    # A second post-freeze violation is caught the same way as the first.
    def test_second_post_freeze_violation_is_rejected(self):
        freeze = self.freeze(
            self.commit({MANIFEST: "work_item_id: AID-2026-001\n"}),
            1,
        )
        head = self.commit({
            MANIFEST: "work_item_id: AID-2026-001\n",
            OTHER_MANIFEST: "work_item_id: AID-2026-002\n",
            "14-ai-development/work-items/AID-2026-003/manifest.yaml": (
                "work_item_id: AID-2026-003\n"
            ),
            hygiene.REVIEW_BASELINE_PATH: baseline_text(
                [(MANIFEST, "REVIEW_NODE_MISSING")]
            ),
        })

        violations = self.check(freeze, head)
        self.assertEqual(
            sum(
                "appeared after the freeze commit" in line
                for line in violations
            ),
            2,
        )

    # A snapshot that does not reproduce its recorded size is INCOMPLETE, not
    # "close enough" -- an unreadable history must never read as green.
    def test_freeze_snapshot_of_the_wrong_size_is_incomplete(self):
        freeze = self.commit({MANIFEST: "work_item_id: AID-2026-001\n"})
        self.freeze(freeze, 1137)
        head = self.commit({
            MANIFEST: "work_item_id: AID-2026-001\n",
            hygiene.REVIEW_BASELINE_PATH: baseline_text(
                [(MANIFEST, "REVIEW_NODE_MISSING")]
            ),
        })

        with self.assertRaises(RuntimeError) as raised:
            self.check(freeze, head)
        self.assertIn("freeze snapshot is incomplete", str(raised.exception))

    def test_absent_freeze_commit_is_incomplete(self):
        self.freeze("0" * 40, 1137)
        base = self.commit({MANIFEST: "work_item_id: AID-2026-001\n"})
        head = self.commit({
            MANIFEST: "work_item_id: AID-2026-001\n",
            hygiene.REVIEW_BASELINE_PATH: baseline_text(
                [(MANIFEST, "REVIEW_NODE_MISSING")]
            ),
        })

        with self.assertRaises(RuntimeError):
            self.check(base, head)

    # The AC4 manifest-schema grandfather report is a different gate's input.
    # Its presence must not decide review-contract bootstrap mode.
    def test_bootstrap_ignores_the_ac4_schema_baseline(self):
        freeze = self.freeze(
            self.commit({MANIFEST: "work_item_id: AID-2026-001\n"}),
            1,
        )
        head = self.commit({
            MANIFEST: "work_item_id: AID-2026-001\n",
            hygiene.REVIEW_BASELINE_PATH: baseline_text(
                [(MANIFEST, "REVIEW_NODE_MISSING")]
            ),
            "14-ai-development/reports/work-item-manifest-ac4-baseline.json": (
                '{"baseline_tree":"'
                '5be0d93f305ca0c1790abe41b4eb23cd7c71a6a0",'
                '"cohort_tree":"e47dd6f0"}\n'
            ),
        })

        self.assertEqual(self.check(freeze, head), [])

    def test_ordinary_ratchet_ignores_the_ac4_schema_baseline(self):
        base = self.commit({
            MANIFEST: "work_item_id: AID-2026-001\n",
            hygiene.REVIEW_BASELINE_PATH: baseline_text(
                [(MANIFEST, "REVIEW_NODE_MISSING")]
            ),
            "14-ai-development/reports/work-item-manifest-ac4-baseline.json": (
                '{"baseline_tree":"'
                '5be0d93f305ca0c1790abe41b4eb23cd7c71a6a0",'
                '"cohort_tree":"e47dd6f0"}\n'
            ),
        })
        head = self.commit({
            MANIFEST: "work_item_id: AID-2026-001\n",
            "README.md": "unrelated change\n",
        })

        self.assertEqual(self.check(base, head), [])

    def test_regression_and_growth_are_both_reported(self):
        base = self.commit({
            MANIFEST: "work_item_id: AID-2026-001\n",
            hygiene.REVIEW_BASELINE_PATH: baseline_text(
                [(MANIFEST, "REVIEW_NODE_MISSING")]
            ),
        })
        head = self.commit({
            MANIFEST: "work_item_id: AID-2026-001\n",
            OTHER_MANIFEST: "work_item_id: AID-2026-002\n",
            hygiene.REVIEW_BASELINE_PATH: baseline_text([
                (MANIFEST, "REVIEW_NODE_MISSING"),
                (OTHER_MANIFEST, "REVIEW_NODE_MISSING"),
            ]),
        })

        violations = self.check(base, head)
        self.assertTrue(
            any(line.startswith("review baseline growth:") for line in violations),
            violations,
        )
        self.assertTrue(
            any(
                line.startswith("review contract regression:")
                for line in violations
            ),
            violations,
        )


if __name__ == "__main__":
    unittest.main()
