#!/usr/bin/env python3
"""Regression tests for GOV-DOC-001 changed-path fail-closed behavior."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).with_name("check_bilingual_docs.py")
SPEC = importlib.util.spec_from_file_location("check_bilingual_docs_under_test", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
GATE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GATE)

PUSH_DECLARATION_NOTICE = (
    "::notice::push event: PR body manifest requirement is not applicable; pairing checks still enforced"
)


def git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), *args],
        check=True,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    return result.stdout.strip()


def make_repo(root: Path) -> str:
    git(root, "init", "-q")
    git(root, "config", "user.email", "gate@example.invalid")
    git(root, "config", "user.name", "gate-test")
    (root / "seed.txt").write_text("seed\n", encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "seed")
    return git(root, "rev-parse", "HEAD")


def commit_file(root: Path, rel: str) -> str:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# fixture\n", encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", f"add {rel}")
    return git(root, "rev-parse", "HEAD")


def run_gate(
    root: Path,
    base: str,
    head: str,
    body: str = "",
    baseline: tuple[str, ...] = (),
    ratchet_baseline: tuple[str, ...] | None = None,
    event: str = "pull_request",
) -> tuple[int, str]:
    """Run main() over a fixture repo with real-repository checks stubbed out."""
    baseline_path = root / "scripts" / "bilingual-baseline.txt"
    baseline_path.parent.mkdir(parents=True, exist_ok=True)
    baseline_path.write_text(
        "".join(f"{entry}\n" for entry in baseline), encoding="utf-8"
    )
    # The ratchet copy defaults to the same entries; pass ratchet_baseline to
    # exercise the cross-copy comparison.
    ratchet_path = root / "scripts" / "ci" / "baselines" / "bilingual-docs.txt"
    ratchet_path.parent.mkdir(parents=True, exist_ok=True)
    ratchet_entries = baseline if ratchet_baseline is None else ratchet_baseline
    ratchet_path.write_text(
        "".join(f"{entry}\n" for entry in ratchet_entries), encoding="utf-8"
    )
    output, errors = io.StringIO(), io.StringIO()
    with (
        patch.object(GATE, "ROOT", root),
        patch.object(GATE, "BASELINE_PATH", baseline_path),
        patch.object(GATE, "CI_BASELINE_PATH", ratchet_path),
        patch.object(GATE, "_require_full_git_history"),
        patch.object(GATE, "check_prompt_library", return_value=[]),
        patch.object(GATE, "check_embedded_registration_history", return_value=[]),
        # GITHUB_EVENT_NAME is pinned: this suite also runs under the push
        # trigger, where an inherited value would silently change the verdict.
        patch.dict(os.environ, {
            "BASE_SHA": base,
            "HEAD_SHA": head,
            "PR_BODY": body,
            "GITHUB_EVENT_NAME": event,
        }),
        patch.object(sys, "argv", ["check_bilingual_docs.py"]),
        contextlib.redirect_stdout(output),
        contextlib.redirect_stderr(errors),
    ):
        code = GATE.main()
    return code, output.getvalue() + errors.getvalue()


BASELINE_HEADER = (
    "# Frozen inventory of pre-existing bilingual documentation gaps.\n"
    "# This baseline may only shrink; entries must never be added.\n"
    "# Regenerate only when explicitly adopting a new baseline.\n"
)


def run_write_baseline(
    root: Path, gaps: tuple[str, ...], baseline: tuple[str, ...]
) -> tuple[int, str, Path]:
    """Run write_baseline() over a committed fixture baseline."""
    baseline_path = root / "scripts" / "bilingual-baseline.txt"
    baseline_path.parent.mkdir(parents=True, exist_ok=True)
    baseline_path.write_text(
        BASELINE_HEADER + "".join(f"{entry}\n" for entry in baseline),
        encoding="utf-8",
    )
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "baseline")
    output, errors = io.StringIO(), io.StringIO()
    with (
        patch.object(GATE, "ROOT", root),
        patch.object(GATE, "BASELINE_PATH", baseline_path),
        patch.object(GATE, "current_bilingual_gaps", return_value=set(gaps)),
        contextlib.redirect_stdout(output),
        contextlib.redirect_stderr(errors),
    ):
        code = GATE.write_baseline()
    return code, output.getvalue() + errors.getvalue(), baseline_path



class ChangedPathTests(unittest.TestCase):
    def test_same_head_is_not_applicable_not_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            head = make_repo(root)
            output, errors = io.StringIO(), io.StringIO()
            with (
                patch.object(GATE, "ROOT", root),
                patch.object(GATE, "_require_full_git_history"),
                patch.dict(os.environ, {"BASE_SHA": head, "HEAD_SHA": head}),
                patch.object(sys, "argv", ["check_bilingual_docs.py"]),
                contextlib.redirect_stdout(output),
                contextlib.redirect_stderr(errors),
            ):
                code = GATE.main()
            combined = output.getvalue() + errors.getvalue()
            self.assertEqual(code, 2, combined)
            self.assertIn("NOT_APPLICABLE", combined)
            self.assertNotIn("PASS", combined)

    def test_invalid_base_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            head = make_repo(root)
            output, errors = io.StringIO(), io.StringIO()
            with (
                patch.object(GATE, "ROOT", root),
                patch.object(GATE, "_require_full_git_history"),
                patch.dict(os.environ, {"BASE_SHA": "deadbeef", "HEAD_SHA": head}),
                patch.object(sys, "argv", ["check_bilingual_docs.py"]),
                contextlib.redirect_stdout(output),
                contextlib.redirect_stderr(errors),
            ):
                code = GATE.main()
            combined = output.getvalue() + errors.getvalue()
            self.assertEqual(code, 2, combined)
            self.assertIn("Unable to determine changed paths", combined)

    def test_nonempty_code_only_change_is_not_empty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = make_repo(root)
            (root / "src").mkdir()
            (root / "src" / "only.rs").write_text("// code-only\n", encoding="utf-8")
            git(root, "add", "-A")
            git(root, "commit", "-q", "-m", "code-only")
            head = git(root, "rev-parse", "HEAD")
            with (
                patch.object(GATE, "ROOT", root),
                patch.dict(os.environ, {"BASE_SHA": base, "HEAD_SHA": head}),
            ):
                self.assertEqual(GATE.changed_status(), {"src/only.rs": "A"})

    def test_pair_exempt_work_item_doc_needs_no_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = make_repo(root)
            head = commit_file(root, "14-ai-development/work-items/INDEX.md")
            code, combined = run_gate(root, base, head)
            self.assertEqual(code, 0, combined)
            self.assertNotIn("BILINGUAL-MANIFEST", combined)

    def test_pair_exempt_adr_needs_no_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = make_repo(root)
            head = commit_file(root, "14-ai-development/adr/ADR-001-fixture.md")
            code, combined = run_gate(root, base, head)
            self.assertEqual(code, 0, combined)

    def test_non_exempt_14_doc_still_needs_manifest(self) -> None:
        rel = "14-ai-development/spec-fixture.md"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = make_repo(root)
            head = commit_file(root, rel)
            code, combined = run_gate(root, base, head, baseline=(rel,))
            self.assertEqual(code, 1, combined)
            self.assertIn(rel, combined)

    def test_pair_checked_normative_doc_still_needs_manifest(self) -> None:
        rel = "06-memory-context/context-implementation-coverage.md"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = make_repo(root)
            head = commit_file(root, rel)
            code, combined = run_gate(root, base, head, baseline=(rel,))
            self.assertEqual(code, 1, combined)
            self.assertIn(rel, combined)
            self.assertIn("BILINGUAL-MANIFEST: COMPLETE", combined)


class PushEventDeclarationTests(unittest.TestCase):
    """A push carries no PR body; the declaration verdict must say so.

    #2537 taught that a skipped check has to report NOT_APPLICABLE, never PASS.
    0a48887f99 taught that judging a bodyless event's missing BILINGUAL-MANIFEST
    turns this required context red on every merge into main.
    """

    REL = "14-ai-development/spec-fixture.md"

    def _change(self, root: Path) -> tuple[str, str]:
        base = make_repo(root)
        return base, commit_file(root, self.REL)

    def test_pull_request_without_manifest_still_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base, head = self._change(root)
            code, combined = run_gate(
                root, base, head, baseline=(self.REL,), event="pull_request"
            )
        self.assertEqual(code, 1, combined)
        self.assertIn("BILINGUAL-MANIFEST: COMPLETE", combined)

    def test_push_without_manifest_is_not_applicable_not_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base, head = self._change(root)
            code, combined = run_gate(
                root, base, head, baseline=(self.REL,), event="push"
            )
        self.assertEqual(code, 0, combined)
        self.assertIn(PUSH_DECLARATION_NOTICE, combined.splitlines())
        self.assertNotIn("::error::", combined)

    def test_push_declares_neither_manifest_nor_exception(self) -> None:
        # The squash message GitHub writes is not the PR body, so neither the
        # body nor the commit it lands can carry the declaration.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base, head = self._change(root)
            message = git(root, "log", "-1", "--format=%B", head)
            code, combined = run_gate(
                root, base, head, baseline=(self.REL,), event="push"
            )
        self.assertNotIn("BILINGUAL-MANIFEST", message)
        self.assertEqual(code, 0, combined)
        self.assertIn(PUSH_DECLARATION_NOTICE, combined.splitlines())
        self.assertIn(
            "PR-body declarations NOT_APPLICABLE (push event)", combined
        )

    def test_push_still_fails_a_structural_violation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = make_repo(root)
            head = commit_file(root, "docs/en/unpaired-fixture.md")
            code, combined = run_gate(root, base, head, event="push")
        self.assertEqual(code, 1, combined)
        self.assertIn("requires all counterparts changed", combined)


class BaselineCopyConsistencyTests(unittest.TestCase):
    """The two frozen inventories must hold the same entry set."""

    def test_identical_copies_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_repo(root)
            gap = "06-memory-context/context-gap-fixture.md"
            base = commit_file(root, gap)
            head = commit_file(root, "14-ai-development/work-items/INDEX.md")
            code, combined = run_gate(root, base, head, baseline=(gap,))
            self.assertEqual(code, 0, combined)
            self.assertNotIn("baseline copies disagree", combined)

    def test_entry_only_in_frozen_copy_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = make_repo(root)
            head = commit_file(root, "14-ai-development/work-items/INDEX.md")
            code, combined = run_gate(
                root,
                base,
                head,
                baseline=("a/x.md", "b/y.md"),
                ratchet_baseline=("a/x.md",),
            )
            self.assertEqual(code, 2, combined)
            self.assertIn("::error::", combined)
            self.assertIn(
                "present only in scripts/bilingual-baseline.txt: b/y.md", combined
            )

    def test_entry_only_in_ratchet_copy_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = make_repo(root)
            head = commit_file(root, "14-ai-development/work-items/INDEX.md")
            code, combined = run_gate(
                root,
                base,
                head,
                baseline=("a/x.md",),
                ratchet_baseline=("a/x.md", "b/y.md"),
            )
            self.assertEqual(code, 2, combined)
            self.assertIn(
                "present only in scripts/ci/baselines/bilingual-docs.txt: b/y.md",
                combined,
            )

    def test_comments_and_blanks_are_not_entries(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            frozen = root / "scripts" / "bilingual-baseline.txt"
            ratchet = root / "scripts" / "ci" / "baselines" / "bilingual-docs.txt"
            ratchet.parent.mkdir(parents=True)
            frozen.parent.mkdir(parents=True, exist_ok=True)
            frozen.write_text("# header\n\na/x.md\n", encoding="utf-8")
            ratchet.write_text("a/x.md\n\n# other header\n", encoding="utf-8")
            with (
                patch.object(GATE, "ROOT", root),
                patch.object(GATE, "BASELINE_PATH", frozen),
                patch.object(GATE, "CI_BASELINE_PATH", ratchet),
            ):
                self.assertEqual(GATE.check_baseline_copies_agree(), [])

    def test_missing_ratchet_copy_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            frozen = root / "scripts" / "bilingual-baseline.txt"
            frozen.parent.mkdir(parents=True, exist_ok=True)
            frozen.write_text("a/x.md\n", encoding="utf-8")
            with (
                patch.object(GATE, "ROOT", root),
                patch.object(GATE, "BASELINE_PATH", frozen),
                patch.object(GATE, "CI_BASELINE_PATH", root / "scripts" / "ci" / "baselines" / "bilingual-docs.txt"),
            ):
                errors = GATE.check_baseline_copies_agree()
            self.assertEqual(len(errors), 1, errors)
            self.assertIn("ratchet baseline is missing", errors[0])


class BaselineCopyRegistryTests(unittest.TestCase):
    """Every copy of the frozen inventory is declared, marked, or red."""

    COPIES = {relative: role for relative, role, _why in GATE.BASELINE_COPIES}
    BMCP_EN = "reviews/bmcp-architecture-followup/BMCP-ARCH-001.en.md"
    BMCP_ZH = "reviews/bmcp-architecture-followup/BMCP-ARCH-001.zh-CN.md"
    REGISTER = "14-ai-development/governance-register/evidence/main-paths.json"
    SNAPSHOT = "00-governance/reports/gov-doc-001-full-scan-2026-11-20.md"

    def _write(self, root: Path, relative: str, text: str) -> None:
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def _tree(
        self,
        root: Path,
        authority: tuple[str, ...],
        live: tuple[str, ...] | None = None,
    ) -> None:
        """Write the two baselines plus every declared copy that a test needs."""
        frozen = root / "scripts" / "bilingual-baseline.txt"
        frozen.parent.mkdir(parents=True, exist_ok=True)
        entries = authority if live is None else live
        frozen.write_text("".join(f"{entry}\n" for entry in entries), encoding="utf-8")
        ratchet = root / "scripts" / "ci" / "baselines" / "bilingual-docs.txt"
        ratchet.parent.mkdir(parents=True, exist_ok=True)
        ratchet.write_text("".join(f"{entry}\n" for entry in authority), encoding="utf-8")

    def _check(self, root: Path) -> tuple[list[str], str]:
        output = io.StringIO()
        with (
            patch.object(GATE, "ROOT", root),
            patch.object(GATE, "BASELINE_PATH", root / "scripts" / "bilingual-baseline.txt"),
            patch.object(
                GATE,
                "CI_BASELINE_PATH",
                root / "scripts" / "ci" / "baselines" / "bilingual-docs.txt",
            ),
            contextlib.redirect_stdout(output),
        ):
            errors = GATE.check_baseline_copies_agree()
        return errors, output.getvalue()

    def test_registry_declares_every_role(self) -> None:
        """The registry names one authority, one live copy, and the rest."""
        roles = [role for _relative, role, _why in GATE.BASELINE_COPIES]
        self.assertEqual(roles.count("authority"), 1, roles)
        self.assertEqual(
            [relative for relative, role, _w in GATE.BASELINE_COPIES if role == "authority"],
            ["scripts/ci/baselines/bilingual-docs.txt"],
        )
        self.assertIn("live", roles)
        self.assertEqual(len(set(self.COPIES)), len(GATE.BASELINE_COPIES))

    def test_all_declared_copies_agreeing_passes(self) -> None:
        entries = ("a/x.md", "b/y.md")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._tree(root, entries)
            self._write(
                root,
                self.BMCP_EN,
                "| 01 | `a/x.md` |\n"
                f"> {GATE.BASELINE_COPY_MARKER}\n",
            )
            self._write(
                root,
                self.BMCP_ZH,
                "| 01 | `a/x.md` |\n"
                f"> {GATE.BASELINE_COPY_MARKER}\n",
            )
            self._write(root, self.REGISTER, '[\n"a/x.md",\n"b/y.md",\n"c/z.md"\n]\n')
            self._write(
                root,
                self.SNAPSHOT,
                "- Source revision / 扫描源 Commit: "
                "`568b847ce39f30071f35355ee0fb6f2300e00708`\n"
                "| 1 | `a/x.md` |\n",
            )
            errors, output = self._check(root)
            self.assertEqual(errors, [])
            self.assertNotIn("::error::", output)

    def test_historical_snapshot_without_marker_fails(self) -> None:
        """The drifted 81-entry snapshot must carry the marker, not just exist."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._tree(root, ("a/x.md",))
            self._write(root, self.BMCP_EN, "| 01 | `a/x.md` |\n")
            errors, _output = self._check(root)
            self.assertEqual(len(errors), 1, errors)
            self.assertIn(self.BMCP_EN, errors[0])
            self.assertIn(GATE.BASELINE_COPY_MARKER, errors[0])

    def test_historical_snapshot_drift_is_a_notice_not_an_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._tree(root, ("a/x.md", "b/y.md"))
            self._write(
                root,
                self.BMCP_EN,
                f"> {GATE.BASELINE_COPY_MARKER}\n"
                "| 01 | `a/x.md` |\n| 02 | `c/z.md` |\n",
            )
            errors, output = self._check(root)
            self.assertEqual(errors, [])
            self.assertIn("::notice::", output)
            self.assertIn("informational only", output)
            self.assertIn(self.BMCP_EN, output)

    def test_register_missing_a_frozen_entry_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._tree(root, ("a/x.md", "b/y.md"))
            self._write(root, self.REGISTER, '[\n"a/x.md"\n]\n')
            errors, _output = self._check(root)
            self.assertEqual(len(errors), 1, errors)
            self.assertIn("b/y.md", errors[0])
            self.assertIn(self.REGISTER, errors[0])

    def test_snapshot_without_revision_declaration_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._tree(root, ("a/x.md",))
            self._write(root, self.SNAPSHOT, "| 1 | `a/x.md` |\n")
            errors, _output = self._check(root)
            self.assertEqual(len(errors), 1, errors)
            self.assertIn(self.SNAPSHOT, errors[0])
            self.assertIn("source revision", errors[0])

    def test_undeclared_copy_of_the_inventory_fails(self) -> None:
        """A new copy that nobody declared is red even when it mostly agrees."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_repo(root)
            self._tree(root, ("a/x.md",))
            self._write(root, "notes/inventory.md", "- `a/x.md`\n- `b/drift.md`\n")
            git(root, "add", "-A")
            git(root, "commit", "-q", "-m", "undeclared copy")
            errors, _output = self._check(root)
            self.assertEqual(len(errors), 1, errors)
            self.assertIn("notes/inventory.md", errors[0])
            self.assertIn("not a declared copy", errors[0])

    def test_marked_undeclared_snapshot_is_a_notice(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_repo(root)
            self._tree(root, ("a/x.md",))
            self._write(
                root,
                "notes/inventory.md",
                f"> {GATE.BASELINE_COPY_MARKER}\n- `a/x.md`\n- `b/drift.md`\n",
            )
            git(root, "add", "-A")
            git(root, "commit", "-q", "-m", "marked snapshot")
            errors, output = self._check(root)
            self.assertEqual(errors, [])
            self.assertIn("notes/inventory.md", output)

    def test_this_repository_has_no_undeclared_inventory_copy(self) -> None:
        """The real tree keeps exactly the copies the registry declares."""
        authority = GATE.read_baseline_entries(GATE.CI_BASELINE_PATH)
        self.assertIsNotNone(authority)
        declared = {relative for relative, _role, _why in GATE.BASELINE_COPIES}
        self.assertEqual(GATE._undeclared_copies(authority, declared), [])

    def test_entry_shapes_are_read_from_every_copy_format(self) -> None:
        text = (
            "00-governance/a.md\n"
            "| 07 | `06-memory-context/b.md` | note |\n"
            '  "13-engineering-decisions/c.md",\n'
            "- `13-engineering-decisions/d.md`\n"
        )
        self.assertEqual(
            GATE.inventory_entries_in(text),
            {
                "00-governance/a.md",
                "06-memory-context/b.md",
                "13-engineering-decisions/c.md",
                "13-engineering-decisions/d.md",
            },
        )


class WriteBaselineShrinkOnlyTests(unittest.TestCase):
    """`--write-baseline` must refuse to raise the frozen inventory."""

    def test_added_entry_refuses_and_leaves_file_untouched(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_repo(root)
            code, combined, baseline_path = run_write_baseline(
                root, gaps=("a/x.md", "b/new.md"), baseline=("a/x.md",)
            )
            self.assertEqual(code, 2, combined)
            self.assertIn("may only shrink", combined)
            self.assertIn("b/new.md", combined)
            self.assertNotIn("baseline written", combined)
            self.assertEqual(
                baseline_path.read_text(encoding="utf-8"),
                BASELINE_HEADER + "a/x.md\n",
            )

    def test_shrinking_set_is_written(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_repo(root)
            code, combined, baseline_path = run_write_baseline(
                root, gaps=("a/x.md",), baseline=("a/x.md", "b/y.md")
            )
            self.assertEqual(code, 0, combined)
            self.assertIn("baseline written: 1 entries", combined)
            self.assertEqual(
                baseline_path.read_text(encoding="utf-8"),
                BASELINE_HEADER + "a/x.md\n",
            )

    def test_missing_current_baseline_refuses(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_repo(root)
            baseline_path = root / "scripts" / "bilingual-baseline.txt"
            output, errors = io.StringIO(), io.StringIO()
            with (
                patch.object(GATE, "ROOT", root),
                patch.object(GATE, "BASELINE_PATH", baseline_path),
                patch.object(GATE, "current_bilingual_gaps", return_value={"a/x.md"}),
                contextlib.redirect_stdout(output),
                contextlib.redirect_stderr(errors),
            ):
                code = GATE.write_baseline()
            combined = output.getvalue() + errors.getvalue()
            self.assertEqual(code, 2, combined)
            self.assertIn("cannot prove the new baseline only shrinks", combined)
            self.assertFalse(baseline_path.exists())


class GitOutputDecodingTests(unittest.TestCase):
    """Git output is decoded as UTF-8, never with the console's locale codec."""

    def test_undecodable_blob_names_the_decode_failure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_repo(root)
            # A blob Git stores happily and no UTF-8 reader can decode. On a
            # GBK console `text=True` raised UnicodeDecodeError and `git show`
            # returned None; the caller then crashed (AID-173) or, in DM-10,
            # reported a file absent that it had never read.
            stored = subprocess.run(
                ["git", "-C", str(root), "hash-object", "-w", "--stdin"],
                input=b"---\ndocument_metadata:\n\xff\xfe not utf-8\n---\n",
                capture_output=True,
                check=True,
            ).stdout.decode("ascii").strip()
            with patch.object(GATE, "ROOT", root):
                with self.assertRaises(GATE.GitOutputDecodeError) as caught:
                    GATE._git_log_output("show", stored)
            message = str(caught.exception)
            self.assertIn("decode", message)
            self.assertNotIn("not exist", message)

    def test_main_reports_decode_failure_as_incomplete(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = make_repo(root)
            head = commit_file(root, "docs/zh-CN/00-governance/x.md")
            baseline_path = root / "scripts" / "bilingual-baseline.txt"
            baseline_path.parent.mkdir(parents=True, exist_ok=True)
            baseline_path.write_text("", encoding="utf-8")
            ratchet_path = root / "scripts" / "ci" / "baselines" / "bilingual-docs.txt"
            ratchet_path.parent.mkdir(parents=True, exist_ok=True)
            ratchet_path.write_text("", encoding="utf-8")
            output, errors = io.StringIO(), io.StringIO()
            with (
                patch.object(GATE, "ROOT", root),
                patch.object(GATE, "BASELINE_PATH", baseline_path),
                patch.object(GATE, "CI_BASELINE_PATH", ratchet_path),
                patch.object(GATE, "_require_full_git_history"),
                patch.object(GATE, "check_prompt_library", return_value=[]),
                patch.object(
                    GATE,
                    "check_embedded_registration_history",
                    side_effect=GATE.GitOutputDecodeError(
                        "git output decode failed (utf-8) while reading git show"
                    ),
                ),
                patch.dict(os.environ, {"BASE_SHA": base, "HEAD_SHA": head}),
                patch.object(sys, "argv", ["check_bilingual_docs.py"]),
                contextlib.redirect_stdout(output),
                contextlib.redirect_stderr(errors),
            ):
                code = GATE.main()
            combined = output.getvalue() + errors.getvalue()
            # Incomplete (2), not a content verdict (1), and not a traceback.
            self.assertEqual(code, 2, combined)
            self.assertIn("decode", combined)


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


if __name__ == "__main__":
    unittest.main(verbosity=2)
