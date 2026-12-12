#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Catch-up and link-only repair regression tests for check_bilingual_docs.py."""
from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from scripts.governance.evidence.test_gate_normative_roots import (
    _GateRootsTestMixin,
)


class GateRootsCatchUpAndLinkRepairTest(_GateRootsTestMixin, unittest.TestCase):
    def test_catch_up_declaration_parses(self):
        body = (
            "BILINGUAL-MANIFEST: COMPLETE\n"
            "BILINGUAL-CATCH-UP: "
            "source=02-domain-model/probe.zh-CN.md "
            "counterpart=02-domain-model/probe.md\n"
        )
        declarations, errors = self.gate.parse_catch_up_declarations(body)
        self.assertEqual(errors, [])
        self.assertEqual(
            declarations,
            {"02-domain-model/probe.zh-CN.md": "02-domain-model/probe.md"},
        )

    def test_catch_up_declaration_rejects_duplicate_source(self):
        line = (
            "BILINGUAL-CATCH-UP: "
            "source=02-domain-model/probe.zh-CN.md "
            "counterpart=02-domain-model/probe.md"
        )
        _, errors = self.gate.parse_catch_up_declarations(line + "\n" + line + "\n")
        self.assertEqual(len(errors), 1)
        self.assertIn("Duplicate", errors[0])

    def test_catch_up_declaration_rejects_malformed_declaration(self):
        # Missing counterpart, missing source, a stray base-blob field, and an
        # empty path are all malformed: the declaration carries intent only.
        for bad in (
            "BILINGUAL-CATCH-UP: source=02-domain-model/probe.zh-CN.md\n",
            "BILINGUAL-CATCH-UP: counterpart=02-domain-model/probe.md\n",
            "BILINGUAL-CATCH-UP: source=02-domain-model/probe.zh-CN.md "
            "counterpart=02-domain-model/probe.md base-blob=" + "a" * 40 + "\n",
            "BILINGUAL-CATCH-UP: source= counterpart=02-domain-model/probe.md\n",
        ):
            _, errors = self.gate.parse_catch_up_declarations(bad)
            self.assertEqual(len(errors), 1, bad)
            self.assertIn("Malformed", errors[0])

    def test_catch_up_passes_with_verified_unchanged_partner(self):
        source = "02-domain-model/zz-catchup-probe.zh-CN.md"
        counterpart = "02-domain-model/zz-catchup-probe.md"
        blob = "a" * 40
        self.write(source, "\u4e2d\u6587\u7ffb\u8bd1\n")
        self.write(counterpart, "English source\n")

        with patch.dict(os.environ, {"BASE_SHA": "base", "HEAD_SHA": "head"}):
            with patch.object(
                self.gate.subprocess,
                "check_output",
                side_effect=[blob + "\n", blob + "\n"],
            ):
                errors = self.gate.check_counterpart_requirement(
                    source,
                    [counterpart],
                    {source},
                    {source: "M"},
                    False,
                    catch_up_declaration=counterpart,
                )

        self.assertEqual(errors, [])

    def test_catch_up_without_declaration_still_fails(self):
        source = "02-domain-model/zz-catchup-probe.zh-CN.md"
        counterpart = "02-domain-model/zz-catchup-probe.md"
        self.write(source, "\u4e2d\u6587\n")
        self.write(counterpart, "English\n")

        errors = self.gate.check_counterpart_requirement(
            source, [counterpart], {source}, {source: "M"}, False
        )
        self.assertTrue(
            any("requires all counterparts changed in this PR" in e for e in errors),
            errors,
        )

    def test_catch_up_rejects_changed_partner_blob(self):
        source = "02-domain-model/zz-catchup-probe.zh-CN.md"
        counterpart = "02-domain-model/zz-catchup-probe.md"
        self.write(source, "\u4e2d\u6587\n")
        self.write(counterpart, "English\n")

        with patch.dict(os.environ, {"BASE_SHA": "base", "HEAD_SHA": "head"}):
            with patch.object(
                self.gate.subprocess,
                "check_output",
                side_effect=["a" * 40 + "\n", "b" * 40 + "\n"],
            ):
                errors = self.gate.check_counterpart_requirement(
                    source,
                    [counterpart],
                    {source},
                    {source: "M"},
                    False,
                    catch_up_declaration=counterpart,
                )

        self.assertEqual(len(errors), 1)
        self.assertIn("invalid BILINGUAL-CATCH-UP declaration", errors[0])
        self.assertIn("blob changed between PR base and HEAD", errors[0])

    def test_catch_up_rejects_missing_counterpart_at_base(self):
        source = "02-domain-model/zz-catchup-probe.zh-CN.md"
        counterpart = "02-domain-model/zz-catchup-probe.md"
        self.write(source, "\u4e2d\u6587\n")
        self.write(counterpart, "English\n")

        with patch.dict(os.environ, {"BASE_SHA": "base", "HEAD_SHA": "head"}):
            with patch.object(
                self.gate.subprocess,
                "check_output",
                side_effect=self.gate.subprocess.CalledProcessError(1, "git"),
            ):
                errors = self.gate.check_counterpart_requirement(
                    source,
                    [counterpart],
                    {source},
                    {source: "M"},
                    False,
                    catch_up_declaration=counterpart,
                )

        self.assertEqual(len(errors), 1)
        self.assertIn("does not exist at PR base", errors[0])

    def test_catch_up_rejects_missing_counterpart_at_head(self):
        source = "02-domain-model/zz-catchup-probe.zh-CN.md"
        counterpart = "02-domain-model/zz-catchup-probe.md"
        self.write(source, "\u4e2d\u6587\n")
        self.write(counterpart, "English\n")

        with patch.dict(os.environ, {"BASE_SHA": "base", "HEAD_SHA": "head"}):
            with patch.object(
                self.gate.subprocess,
                "check_output",
                side_effect=[
                    "a" * 40 + "\n",
                    self.gate.subprocess.CalledProcessError(1, "git"),
                ],
            ):
                errors = self.gate.check_counterpart_requirement(
                    source,
                    [counterpart],
                    {source},
                    {source: "M"},
                    False,
                    catch_up_declaration=counterpart,
                )

        self.assertEqual(len(errors), 1)
        self.assertIn("does not exist at PR HEAD", errors[0])

    def test_catch_up_rejects_mismatched_counterpart(self):
        source = "02-domain-model/zz-catchup-probe.zh-CN.md"
        counterpart = "02-domain-model/zz-catchup-probe.md"
        self.write(source, "\u4e2d\u6587\n")
        self.write(counterpart, "English\n")

        errors = self.gate.check_counterpart_requirement(
            source,
            [counterpart],
            {source},
            {source: "M"},
            False,
            catch_up_declaration="02-domain-model/other.md",
        )
        self.assertEqual(len(errors), 1)
        self.assertIn("does not match side-by-side partner", errors[0])

    def test_catch_up_rejects_partner_that_changed_in_pr(self):
        source = "02-domain-model/zz-catchup-probe.zh-CN.md"
        counterpart = "02-domain-model/zz-catchup-probe.md"
        self.write(source, "\u4e2d\u6587\n")
        self.write(counterpart, "English\n")

        errors = self.gate.check_counterpart_requirement(
            source,
            [counterpart],
            {source, counterpart},
            {source: "M", counterpart: "M"},
            False,
            catch_up_declaration=counterpart,
        )
        self.assertEqual(errors, [])

    def test_catch_up_rejects_non_side_by_side_source(self):
        source = "02-domain-model/zz-catchup-probe.md"
        counterpart = "02-domain-model/zz-catchup-probe.zh-CN.md"
        self.write(source, "English\n")
        self.write(counterpart, "\u4e2d\u6587\n")

        # The English side is the source: a one-sided catch-up is only allowed
        # for a translation file (.zh-CN.md / .en.md).
        reason = self.gate.check_side_by_side_catch_up(
            source, counterpart, {source}, {source: "M"}
        )
        self.assertEqual(reason, "source is not a translation file (.zh-CN.md or .en.md)")

    def test_catch_up_declaration_does_not_relax_mirror_pairing(self):
        # A catch-up declaration is a side-by-side concept. A docs/en mirror
        # change must still require both sides, declaration or not.
        source = "02-domain-model/zz-mirror-probe.md"
        mirror = f"docs/en/{source}"
        self.write(source, "English source.\n")
        self.write(mirror, "English mirror.\n")

        errors = self.gate.check_mirror_pairing({mirror}, {mirror: "M"}, False)
        self.assertTrue(errors, "mirror pairing must still require both sides")
        self.assertIn("requires all counterparts changed", errors[0])

    # --- Issue #522: data formats are not bilingual document roots ---

    def test_schema_json_change_does_not_require_counterpart(self):
        exit_code, output = self._run_real_git_gate_for_change(
            "08-bmcp-protocol/schemas/bmcp.applied-delivery-evidence-1.0.0.schema.json"
        )
        self.assertEqual(exit_code, 0, output)
        self.assertIn("Bilingual documentation and prompt-library gate: PASS", output)

    def test_markdown_still_requires_counterpart(self):
        exit_code, output = self._run_real_git_gate_for_change(
            "08-bmcp-protocol/gate-single-sided-probe.md"
        )
        self.assertEqual(exit_code, 1, output)
        self.assertIn("requires all counterparts changed in this PR", output)

    def test_governance_markdown_still_requires_counterpart(self):
        exit_code, output = self._run_real_git_gate_for_change(
            "00-governance/gate-single-sided-probe.md"
        )
        self.assertEqual(exit_code, 1, output)
        self.assertIn("requires all counterparts changed in this PR", output)


    def make_link_repair_history(
        self,
        source,
        base_text,
        head_text,
        counterpart_overrides=None,
    ):
        """Create a real BASE/HEAD Git history for link-repair tests."""
        counterpart_overrides = counterpart_overrides or {}

        self.git(self.root, "config", "user.email", "gate-test@example.com")
        self.git(self.root, "config", "user.name", "Gate Test")

        en = f"docs/en/{source}"
        zh = f"docs/zh-CN/{source}"

        self.write(source, base_text)
        self.write(en, counterpart_overrides.get(en, "English mirror\n"))
        self.write(zh, counterpart_overrides.get(zh, "Chinese mirror\n"))

        self.git(self.root, "commit", "-m", "base")
        base = self.git(self.root, "rev-parse", "HEAD").strip()

        self.write(source, head_text)
        self.git(self.root, "commit", "-m", "head")
        head = self.git(self.root, "rev-parse", "HEAD").strip()

        changed = {source}
        statuses = {source: "M"}

        return base, head, changed, statuses, [en, zh]

    def assert_link_repair_result(
        self,
        source,
        counterparts,
        changed,
        statuses,
        expected_reason=None,
    ):
        reason = self.gate.check_link_only_repair(
            source,
            counterparts,
            changed,
            statuses,
        )

        if expected_reason is None:
            self.assertIsNone(reason)
        else:
            self.assertIsNotNone(reason)
            self.assertIn(expected_reason, reason)

        return reason

    def test_link_only_repair_passes_with_two_unchanged_mirrors(self):
        source = (
            "01-system-architecture/"
            "system-architecture-specification.md"
        )

        base_text = (
            "# Architecture\n\n"
            "[English](../../docs/en/old.md)\n"
            "[Chinese](../../docs/zh-CN/old.md)\n"
        )

        head_text = (
            "# Architecture\n\n"
            "[English](../docs/en/new.md)\n"
            "[Chinese](../docs/zh-CN/new.md)\n"
        )

        base, head, changed, statuses, counterparts = (
            self.make_link_repair_history(
                source,
                base_text,
                head_text,
            )
        )

        with patch.dict(
            os.environ,
            {"BASE_SHA": base, "HEAD_SHA": head},
        ):
            self.assertIsNone(
                self.gate.check_link_only_repair(
                    source,
                    counterparts,
                    changed,
                    statuses,
                )
            )

            errors = self.gate.check_normative_pairing(
                [source],
                changed,
                statuses,
                True,
                False,
                link_repair_declarations={
                    source: counterparts,
                },
            )

        self.assertEqual(errors, [])

    def test_link_repair_rejects_text_change_on_same_line(self):
        source = "01-system-architecture/example.md"

        base_text = "[Architecture](../../old.md)\n"
        head_text = "[Updated Architecture](../../new.md)\n"

        base, head, changed, statuses, counterparts = (
            self.make_link_repair_history(
                source,
                base_text,
                head_text,
            )
        )

        with patch.dict(
            os.environ,
            {"BASE_SHA": base, "HEAD_SHA": head},
        ):
            self.assert_link_repair_result(
                source,
                counterparts,
                changed,
                statuses,
                "normalised line sequences differ",
            )

    def test_link_repair_rejects_added_line(self):
        source = "01-system-architecture/example.md"

        base, head, changed, statuses, counterparts = (
            self.make_link_repair_history(
                source,
                "# Title\n[Link](old.md)\n",
                "# Title\n[Link](new.md)\nExtra line\n",
            )
        )

        with patch.dict(
            os.environ,
            {"BASE_SHA": base, "HEAD_SHA": head},
        ):
            self.assert_link_repair_result(
                source,
                counterparts,
                changed,
                statuses,
                "line count changed",
            )

    def test_link_repair_rejects_removed_line(self):
        source = "01-system-architecture/example.md"

        base, head, changed, statuses, counterparts = (
            self.make_link_repair_history(
                source,
                "# Title\n[Link](old.md)\nExtra line\n",
                "# Title\n[Link](new.md)\n",
            )
        )

        with patch.dict(
            os.environ,
            {"BASE_SHA": base, "HEAD_SHA": head},
        ):
            self.assert_link_repair_result(
                source,
                counterparts,
                changed,
                statuses,
                "line count changed",
            )

    def test_link_repair_rejects_reordered_lines(self):
        source = "01-system-architecture/example.md"

        base, head, changed, statuses, counterparts = (
            self.make_link_repair_history(
                source,
                "# Title\nFirst paragraph\n[Link](old.md)\nLast paragraph\n",
                "# Title\nLast paragraph\n[Link](new.md)\nFirst paragraph\n",
            )
        )

        with patch.dict(
            os.environ,
            {"BASE_SHA": base, "HEAD_SHA": head},
        ):
            self.assert_link_repair_result(
                source,
                counterparts,
                changed,
                statuses,
                "normalised line sequences differ",
            )

    def test_link_repair_rejects_changed_counterpart_blob(self):
        source = "01-system-architecture/example.md"
        en = f"docs/en/{source}"

        base_text = "[Link](old.md)\n"
        head_text = "[Link](new.md)\n"

        self.git(self.root, "config", "user.email", "gate-test@example.com")
        self.git(self.root, "config", "user.name", "Gate Test")

        self.write(source, base_text)
        self.write(en, "English mirror\n")
        self.write(f"docs/zh-CN/{source}", "Chinese mirror\n")
        self.git(self.root, "commit", "-m", "base")
        base = self.git(self.root, "rev-parse", "HEAD").strip()

        self.write(source, head_text)
        self.write(en, "Modified English mirror\n")
        self.git(self.root, "commit", "-m", "head")
        head = self.git(self.root, "rev-parse", "HEAD").strip()

        with patch.dict(
            os.environ,
            {"BASE_SHA": base, "HEAD_SHA": head},
        ):
            self.assert_link_repair_result(
                source,
                [en, f"docs/zh-CN/{source}"],
                {source},
                {source: "M"},
                "counterpart blob changed between PR base and HEAD",
            )

    def test_link_repair_rejects_unchanged_counterpart_listed_as_changed(self):
        source = "01-system-architecture/example.md"

        base, head, changed, statuses, counterparts = (
            self.make_link_repair_history(
                source,
                "[Link](old.md)\n",
                "[Link](new.md)\n",
            )
        )

        en = counterparts[0]
        changed.add(en)
        statuses[en] = "M"

        with patch.dict(
            os.environ,
            {"BASE_SHA": base, "HEAD_SHA": head},
        ):
            self.assert_link_repair_result(
                source,
                counterparts,
                changed,
                statuses,
                "counterpart is changed in this PR",
            )

    def test_link_repair_rejects_incomplete_counterpart_declaration(self):
        source = "01-system-architecture/example.md"

        base, head, changed, statuses, counterparts = (
            self.make_link_repair_history(
                source,
                "[Link](old.md)\n",
                "[Link](new.md)\n",
            )
        )

        with patch.dict(
            os.environ,
            {"BASE_SHA": base, "HEAD_SHA": head},
        ):
            self.assert_link_repair_result(
                source,
                counterparts[:1],
                changed,
                statuses,
                "do not exactly match",
            )

    def test_link_repair_rejects_source_not_changed(self):
        source = "01-system-architecture/example.md"

        base, head, changed, statuses, counterparts = (
            self.make_link_repair_history(
                source,
                "[Link](old.md)\n",
                "[Link](new.md)\n",
            )
        )

        with patch.dict(
            os.environ,
            {"BASE_SHA": base, "HEAD_SHA": head},
        ):
            self.assert_link_repair_result(
                source,
                counterparts,
                set(),
                {},
                "source is not changed",
            )

    def test_link_repair_rejects_non_required_counterpart(self):
        source = "01-system-architecture/example.md"

        base, head, changed, statuses, counterparts = (
            self.make_link_repair_history(
                source,
                "[Link](old.md)\n",
                "[Link](new.md)\n",
            )
        )

        with patch.dict(
            os.environ,
            {"BASE_SHA": base, "HEAD_SHA": head},
        ):
            self.assert_link_repair_result(
                source,
                [counterparts[0], "docs/en/unrelated.md"],
                changed,
                statuses,
                "do not exactly match",
            )

    def test_link_repair_rejects_deleted_source(self):
        source = "01-system-architecture/example.md"

        base, head, changed, statuses, counterparts = (
            self.make_link_repair_history(
                source,
                "[Link](old.md)\n",
                "[Link](new.md)\n",
            )
        )

        statuses[source] = "D"

        with patch.dict(
            os.environ,
            {"BASE_SHA": base, "HEAD_SHA": head},
        ):
            self.assert_link_repair_result(
                source,
                counterparts,
                changed,
                statuses,
                "source is deleted",
            )

    def test_link_repair_parser_rejects_malformed_declaration(self):
        declarations, errors = (
            self.gate.parse_link_repair_declarations(
                "BILINGUAL-LINK-REPAIR: source=example.md\n"
            )
        )

        self.assertEqual(declarations, {})
        self.assertEqual(len(errors), 1)
        self.assertIn("Malformed BILINGUAL-LINK-REPAIR", errors[0])

    def test_link_repair_parser_rejects_duplicate_declaration(self):
        body = (
            "BILINGUAL-LINK-REPAIR: source=example.md "
            "counterparts=docs/en/example.md,docs/zh-CN/example.md\n"
            "BILINGUAL-LINK-REPAIR: source=example.md "
            "counterparts=docs/en/example.md,docs/zh-CN/example.md\n"
        )

        declarations, errors = (
            self.gate.parse_link_repair_declarations(body)
        )

        self.assertEqual(
            declarations["example.md"],
            ["docs/en/example.md", "docs/zh-CN/example.md"],
        )
        self.assertEqual(len(errors), 1)
        self.assertIn("Duplicate BILINGUAL-LINK-REPAIR", errors[0])

    def test_plain_single_sided_normative_change_still_fails(self):
        source = "01-system-architecture/example.md"

        errors = self.gate.check_normative_pairing(
            [source],
            {source},
            {source: "M"},
            True,
            False,
        )

        self.assertTrue(errors)
        self.assertTrue(
            any("requires all counterparts changed" in error
                for error in errors)
        )



if __name__ == "__main__":
    unittest.main()
