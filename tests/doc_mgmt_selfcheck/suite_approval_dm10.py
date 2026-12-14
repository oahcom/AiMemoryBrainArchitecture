"""DM-10 approval binding, locale decoding, scope, prose census, and shallow history self-checks."""

from __future__ import annotations

import ast
import errno
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from .common import (
    ALLOWED_SKIPS,
    APPROVED,
    BASE,
    CANONICAL,
    ENFORCED_ROOTS,
    EXPECTED_AGGREGATE,
    FILE,
    GOVERNED_FILES,
    NO_AUTHORITATIVE_SOURCE,
    ParseError,
    REGISTRY_VERSION,
    REPO_ROOT,
    RESULTS,
    RESULTS_BY_NAME,
    SCRIPTS_DIR,
    SKIPPED,
    SUITE_DIR,
    UNEXPECTED_SKIPS,
    _create_symlink_or_skip,
    _git,
    _is_symlink_unavailable_error,
    _repo,
    body_hash,
    capture_gate,
    check_document,
    doc,
    evidence_yaml,
    expect,
    expect_gate,
    gate_main,
    gate_roots,
    governed_files,
    parse_yaml_subset,
    prompt_snapshot,
    read_metadata,
    record,
    registry_text,
    rel_path,
    resolve_canonical,
    run_gate,
    skip,
    steward_baseline_errors,
)

def run_approval_binding() -> None:
    print("DM-10 version-bound approval")
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        _git(root, "init", "-q")
        _git(root, "config", "user.email", "gate@example.invalid")
        _git(root, "config", "user.name", "gate")
        target = root / "00-governance" / "a.md"

        body_approved = "body: approved text"
        template = doc(APPROVED.replace('"deadbeef"', '"SHA"'))
        target.write_text(template.replace("# Title", body_approved), encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "approved")
        sha = _git(root, "rev-parse", "HEAD")
        target.write_text(
            template.replace('"SHA"', f'"{sha}"').replace("# Title", body_approved),
            encoding="utf-8",
        )
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "record approval")
        expect_gate("unchanged body keeps approval valid", root, 0)

        target.write_text(
            template.replace('"SHA"', f'"{sha}"').replace("# Title", "edited text"),
            encoding="utf-8",
        )
        expect_gate(
            "edited body invalidates approval",
            root,
            1,
            msg=(
                "00-governance/a.md: DM-10 content changed after "
                "approved_version: modification_status MUST be Pending-Reapproval"
            ),
        )

        honest = (
            target.read_text(encoding="utf-8")
            .replace("modification_status: Unchanged", "modification_status: Pending-Reapproval")
            .replace(
                "approval_applicability: Applicable-To-Current-Version",
                "approval_applicability: Not-Applicable-To-Current-Version",
            )
        )
        target.write_text(honest, encoding="utf-8")
        expect_gate("honest downgrade is accepted", root, 0)

        unknown = honest.replace(f'"{sha}"', '"0000000000000000000000000000000000000000"')
        target.write_text(unknown, encoding="utf-8")
        expect_gate("unresolvable approved_version fails", root, 1)

        # T11: a branch name is not a commit id; it can move.
        moving = honest.replace(f'"{sha}"', '"main"')
        target.write_text(moving, encoding="utf-8")
        expect_gate("T11 mutable ref as approved_version fails", root, 1)


# --------------------------------------------------------------------------
# 5d. Git output decoding: locale-independent, and never a content verdict
# --------------------------------------------------------------------------

def run_git_decode_locale() -> None:
    """T95: an undecodable read is INCOMPLETE, never "the file was absent".

    Measured on a GBK console: `subprocess(text=True)` decoded git's stdout with
    the console codec, a UTF-8 document raised UnicodeDecodeError in the reader
    thread, `stdout` arrived as None, and DM-10 reported nine documents as
    "did not exist at approved_version" while `git cat-file -e` says every one
    of them exists at its pin. A decode failure and a real absence must not
    share a message, and neither may become a crash.
    """
    print("git output decoding (T95, locale-independent)")

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        _git(root, "init", "-q")
        _git(root, "config", "user.email", "gate@example.invalid")
        _git(root, "config", "user.name", "gate")
        target = root / "00-governance" / "a.md"
        # Git stores these bytes happily; no UTF-8 reader can decode them.
        target.write_bytes(b"---\ndocument_metadata:\n\xff\xfe not utf-8\n---\n")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "approved version with non-UTF-8 bytes")
        pinned = _git(root, "rev-parse", "HEAD")

        target.write_text(
            doc(APPROVED.replace('"deadbeef"', f'"{pinned}"')), encoding="utf-8"
        )
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "record approval")

        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = run_gate(root)
        output = stdout.getvalue() + stderr.getvalue()
        record(
            "T95a an undecodable approved version is INCOMPLETE (exit 2)",
            code == 2,
            f"  gate returned {code}, expected 2; output {output[-600:]!r}",
        )
        record(
            "T95a a decode failure is named, and absence is not asserted",
            "decode" in output and "did not exist" not in output,
            f"  output {output[-600:]!r}",
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        _git(root, "init", "-q")
        _git(root, "config", "user.email", "gate@example.invalid")
        _git(root, "config", "user.name", "gate")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "seed without the governed file")
        before = _git(root, "rev-parse", "HEAD")
        (root / "00-governance" / "a.md").write_text(
            doc(APPROVED.replace('"deadbeef"', f'"{before}"')), encoding="utf-8"
        )
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "record approval")
        # The counterfactual: the message T95a removes must still exist for the
        # case where it is true, or the guard became a blanket silence.
        expect_gate(
            "T95b a pin that genuinely lacks the file still says it did not exist",
            root,
            1,
            msg=(
                "00-governance/a.md: DM-10 00-governance/a.md did not exist at "
                f"approved_version {before[:12]}"
            ),
        )


# --------------------------------------------------------------------------
# 5a. Approval scope (issue #833): the declared scope must be one the gate
#     honours. `Selected-sections` and `Selected-assets` were declarable for
#     months and never read: DM-10 hashed the whole body either way, so an edit
#     outside the "selected" part failed (pretending the scope held) and a
#     section list naming nothing was accepted (pretending the scope held).
#     Both directions were silent, so these cases bind the declaration itself.
# --------------------------------------------------------------------------

def run_approval_scope() -> None:
    print("approval scope (#833)")

    # (a) A value the gate cannot honour is refused by name, so it cannot be
    # read as a narrower approval than the one DM-10 checks.
    for scope in ("Selected-sections", "Selected-assets"):
        expect(
            f"T86 {scope} scope is refused, not reinterpreted",
            doc(APPROVED.replace("type: Full-document", f"type: {scope}")),
            "not implemented",
        )
        # Reverting the gate to the old enumeration makes the case above record
        # a failure: `expect()` sees no error at all.
    record(
        "T86 a refused scope names only Full-document as honoured",
        "Only 'Full-document' is honoured" in "".join(
            check_document(FILE, doc(APPROVED.replace(
                "type: Full-document", "type: Selected-sections")))[0]
        ),
        "  the diagnostic does not say what is honoured",
    )

    # (b) The two lists those scopes were declared with are gone: #904 removed
    # them from the schema and the corpus together, because with the values gone
    # they could only ever be empty. `run_scope_key_removal()` binds that.

    # (c) Control: `Full-document` behaves exactly as before. An unchanged body
    # passes; an edited body still fails DM-10, and fails with DM-10 rather than
    # with a scope diagnostic.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        _git(root, "init", "-q")
        _git(root, "config", "user.email", "gate@example.invalid")
        _git(root, "config", "user.name", "gate")
        target = root / "00-governance" / "a.md"
        body = "body: approved text"
        template = doc(APPROVED.replace('"deadbeef"', '"SHA"'))
        target.write_text(template.replace("# Title", body), encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "approved")
        sha = _git(root, "rev-parse", "HEAD")
        recorded = template.replace('"SHA"', f'"{sha}"')
        target.write_text(recorded.replace("# Title", body), encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "record approval")
        expect_gate("T88 Full-document with an unchanged body still passes",
                    root, 0)
        target.write_text(recorded.replace("# Title", "edited text"),
                          encoding="utf-8")
        code, out, err = _run_capture(root)
        output = out + err
        record("T88 Full-document with an edited body still fails DM-10",
               code == 1 and "DM-10 content changed after approved_version" in output,
               f"  exit {code}, DM-10 present: "
               f"{'DM-10 content changed after approved_version' in output}")


# --------------------------------------------------------------------------
# 5a-2. Approval scope keys (issue #904). Ruling 76 in #833 ordered the two
#     dead keys removed from `SCOPE_KEYS` AND from the corpus in the same
#     change; #888 removed the values and left the keys, so every approved
#     document carried two empty lists that declared nothing. These cases fail
#     if either key is readmitted to the gate, which is the only thing that
#     could let the shape back into the corpus unnoticed.
# --------------------------------------------------------------------------

def run_scope_key_removal() -> None:
    print("approval scope keys (#904)")
    import check_document_management as gate

    def refuse(name: str, injected: str) -> None:
        text = doc(APPROVED.replace(
            "        type: Full-document\n",
            f"        type: Full-document\n        {injected}\n",
        ))
        key = injected.split(":")[0]
        try:
            errors, _ = check_document(FILE, text)
            assert errors, f"a document carrying {key} was accepted by the gate"
            assert any("approval_scope" in e and "unknown key" in e for e in errors), \
                f"no approval_scope unknown-key diagnostic for {key}: {errors}"
        except AssertionError as exc:
            record(name, False, f"  AssertionError: {exc}")
            return
        record(name, True)

    refuse("T94 a document carrying included_sections is refused",
           "included_sections: []")
    refuse("T94 a document carrying included_assets is refused",
           "included_assets: []")
    refuse("T94 a non-empty included_sections is refused, not reinterpreted",
           "included_sections:\n          - nowhere.md")

    try:
        assert gate.SCOPE_KEYS == {"type"}, (
            "SCOPE_KEYS readmits "
            f"{sorted(set(gate.SCOPE_KEYS) - {'type'})}; #904 removed those keys "
            "from the corpus in the same change"
        )
    except AssertionError as exc:
        record("T94 SCOPE_KEYS admits only 'type'", False, f"  AssertionError: {exc}")
    else:
        record("T94 SCOPE_KEYS admits only 'type'", True)

    # Control: the shape the corpus actually uses is still accepted, so the
    # cases above are not passing because the fixture is broken.
    expect("T94 the corpus shape (type only) is still accepted",
           doc(APPROVED), expect_clean=True)

# --------------------------------------------------------------------------
# 5b. DM-10 scope: an incremental run blames only the documents it touched
#     (issue #808). A stale pin on an untouched document is counted, not
#     charged to whichever pull request happens to run the gate.
# --------------------------------------------------------------------------

# Exactly ONE DM-10 error per document: stale (the recorded content-hash is not
# the body's), honest about the modification, but still presenting the approval
# as applicable. The count assertions below are per-error, so a fixture that
# emitted two errors per document would make "1" pass for the wrong reason.
DM10_STALE = (
    APPROVED.replace("scheme: git", "scheme: content-hash")
    .replace('"deadbeef"', '"' + "0" * 64 + '"')
    .replace("modification_status: Unchanged", "modification_status: Pending-Reapproval")
)
DM10_COUNT_ONE = "DM-10 out-of-scope stale bindings: 1"
DM10_ERROR = "DM-10 content changed after approved_version"

def _dm10_repo(tmp: str) -> tuple[Path, str]:
    """A repository whose out-of-scope document `b.md` already carries a stale pin."""
    root = _repo(tmp)
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "gate@example.invalid")
    _git(root, "config", "user.name", "gate")
    (root / "00-governance" / "b.md").write_text(doc(DM10_STALE), encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "seed with a stale pin")
    return root, _git(root, "rev-parse", "HEAD")

def _run_capture(root: Path, *extra: str) -> tuple[int, str, str]:
    import contextlib
    import io

    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = run_gate(root, *extra)
    return code, out.getvalue(), err.getvalue()

def test_incremental_in_scope_stale_pin_still_fails() -> None:
    """The verdict narrows the scope; it does not switch the gate off."""
    with tempfile.TemporaryDirectory() as tmp:
        root, base = _dm10_repo(tmp)
        (root / "00-governance" / "a.md").write_text(doc(DM10_STALE), encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "touch a")
        code, out, err = _run_capture(root, "--require-changed", base)
        in_scope = f"00-governance/a.md: {DM10_ERROR}"
        # Errors go to stderr; checking the merged stream could not tell a
        # refusal from a note about the same document.
        refused = in_scope in err
        record(
            "T81 incremental run still fails a stale pin on a document it changed",
            code == 1 and refused,
            f"  gate returned {code}, expected 1; in-scope diagnostic on stderr: {refused}",
        )

def test_incremental_out_of_scope_stale_pin_is_counted_not_failed() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root, base = _dm10_repo(tmp)
        (root / "notes.txt").write_text("unrelated change\n", encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "touch nothing governed")
        code, out, err = _run_capture(root, "--require-changed", base)
        # The ruling asks for two things joined by "and": a note naming the
        # document, and a counted line. A number alone says how many, not which.
        # The count is asserted exactly: one stale pin must yield exactly one
        # note. "a note exists" would also pass if the collector swallowed every
        # governed document, which is the mistake T84's sibling catches.
        # Filtered on the note prefix, not on "DM-10 out-of-scope" anywhere: the
        # count line is itself "DM-10 out-of-scope stale bindings: N", so a
        # substring match counts it as a note and every run reports two. The
        # trailing space is deliberate too: the "approval binding NOT VERIFIED"
        # note is f"DM-10 {rel}: ...", which would match this prefix for a
        # document under an `out-of-scope/` directory.
        dm10_notes = [l for l in out.splitlines() if l.startswith("  note: DM-10 out-of-scope ")]
        noted = len(dm10_notes) == 1 and "00-governance/b.md" in dm10_notes[0]
        counted = DM10_COUNT_ONE in out.splitlines()
        leaked = f"00-governance/b.md: {DM10_ERROR}" in err
        record(
            "T82 incremental run counts an out-of-scope stale pin instead of failing it",
            code == 0 and counted and noted and not leaked,
            f"  gate returned {code}, expected 0; count line exact: {counted}; "
            f"out-of-scope notes: {len(dm10_notes)} (want 1, naming b.md); "
            f"DM-10 error on stderr: {leaked}",
        )

def test_whole_tree_run_still_reports_every_stale_pin() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root, _ = _dm10_repo(tmp)
        code, out, err = _run_capture(root)
        reported = f"00-governance/b.md: {DM10_ERROR}"
        record(
            "T83 whole-tree run still reports every stale pin",
            code == 1 and reported in err,
            f"  gate returned {code}, expected 1; b.md diagnostic on stderr: "
            f"{reported in err}",
        )

def test_incremental_one_in_scope_one_out_of_scope() -> None:
    """Classified per document, not as one global either/or."""
    with tempfile.TemporaryDirectory() as tmp:
        root, base = _dm10_repo(tmp)
        (root / "00-governance" / "a.md").write_text(doc(DM10_STALE), encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "touch a only")
        code, out, err = _run_capture(root, "--require-changed", base)
        in_scope = f"00-governance/a.md: {DM10_ERROR}" in err
        out_of_scope = f"00-governance/b.md: {DM10_ERROR}" in err
        # Exactly one note, and it belongs to the untouched document: an
        # implementation that noted both documents, or neither, or duplicated
        # the line, all keep "some note exists" true while being wrong. Same
        # prefix rule as T82 -- see the comment there for the two traps.
        dm10_notes = [l for l in out.splitlines() if l.startswith("  note: DM-10 out-of-scope ")]
        noted = len(dm10_notes) == 1 and "00-governance/b.md" in dm10_notes[0]
        counted = DM10_COUNT_ONE in out.splitlines()
        record(
            "T84 one in-scope and one out-of-scope stale pin are classified per document",
            code == 1 and in_scope and not out_of_scope and noted and counted,
            f"  gate returned {code}, expected 1; a.md on stderr: {in_scope}; "
            f"b.md on stderr: {out_of_scope}; out-of-scope notes: {len(dm10_notes)} "
            f"(want 1, naming b.md only); count line exactly 1: {counted}",
        )

def test_incremental_zero_out_of_scope_still_prints_the_count() -> None:
    """A missing line cannot be told apart from a run that never looked."""
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        _git(root, "init", "-q")
        _git(root, "config", "user.email", "gate@example.invalid")
        _git(root, "config", "user.name", "gate")
        (root / "00-governance" / "b.md").write_text(doc(BASE), encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "seed, no approvals")
        base = _git(root, "rev-parse", "HEAD")
        (root / "notes.txt").write_text("unrelated change\n", encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "touch nothing governed")
        code, out, err = _run_capture(root, "--require-changed", base)
        zero = "DM-10 out-of-scope stale bindings: 0"
        record(
            "T85 incremental run with no out-of-scope stale pin prints the zero count",
            code == 0 and zero in (out + err).splitlines(),
            f"  gate returned {code}, expected 0; zero count line present: "
            f"{zero in (out + err).splitlines()}",
        )

def test_out_of_scope_stale_pin_emits_both_a_note_and_a_count() -> None:
    """The ruling's sentence joins two things with "and"; assert both.

    #862 shipped the counted line alone. A suite that asserts only the count
    stays green when the note disappears, which is exactly how that happened.
    This case is the regression gate for the half nobody was watching: the
    note must exist, it must name the document, and it must never be an error.
    """
    with tempfile.TemporaryDirectory() as tmp:
        root, base = _dm10_repo(tmp)
        (root / "notes.txt").write_text("unrelated change\n", encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "touch nothing governed")
        code, out, err = _run_capture(root, "--require-changed", base)
        note_lines = [
            line for line in out.splitlines()
            if line.startswith("  note: DM-10 out-of-scope 00-governance/b.md:")
        ]
        count_lines = [line for line in out.splitlines() if line == DM10_COUNT_ONE]
        # The error form puts the sentence on stderr. The note must not appear
        # there: a note that also fails the run is the bug this issue fixes.
        on_stderr = "DM-10 out-of-scope" in err
        record(
            "T86 an out-of-scope stale pin is both noted and counted, never failed",
            code == 0 and len(note_lines) == 1 and len(count_lines) == 1
            and not on_stderr,
            f"  gate returned {code}, expected 0; note lines: {len(note_lines)}; "
            f"count lines: {len(count_lines)}; on stderr: {on_stderr}",
        )

def run_dm10_scope() -> None:
    print("DM-10 scope (issue #808)")
    test_incremental_in_scope_stale_pin_still_fails()
    test_incremental_out_of_scope_stale_pin_is_counted_not_failed()
    test_whole_tree_run_still_reports_every_stale_pin()
    test_incremental_one_in_scope_one_out_of_scope()
    test_incremental_zero_out_of_scope_still_prints_the_count()
    test_out_of_scope_stale_pin_emits_both_a_note_and_a_count()

def run_prose_status_census() -> None:
    print("prose-only document status (issue #481)")
    test_prose_only_work_item_status_is_counted_not_blocking()
    test_frontmatter_clears_the_prose_only_count()
    test_prose_only_status_counts_files_outside_work_items()
    test_prose_only_survives_malformed_front_matter()

def test_prose_only_work_item_status_is_counted_not_blocking() -> None:
    """A prose-only status is counted, never failed.

    The defect is that DM-02 is structurally blind to these files, not that 89
    of them are "wrong". Reporting them as errors would turn the gate red for
    every unrelated change, so the count must arrive as a notice, and an
    increment that does not touch the file must still pass.
    """
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        _git(root, "init", "-q")
        _git(root, "config", "user.email", "gate@example.invalid")
        _git(root, "config", "user.name", "gate")
        # Deliberately outside the historical-archive roots: this case is about
        # the prose-only census, and a work-item file is a frozen archive record
        # that DM-14 now refuses to see deleted. The census is path-agnostic.
        work = root / "00-governance"
        work_item = work / "prose-only-status.md"
        work_item.write_text(
            "# AID-X\n\n- Status: PROPOSED — pending owner adoption\n", encoding="utf-8"
        )
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "seed with a prose-only work item")
        base = _git(root, "rev-parse", "HEAD")
        (root / "notes.txt").write_text("unrelated change\n", encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "touch nothing governed")
        code_with, out, err = _run_capture(root, "--require-changed", base)
        work_item.unlink()
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "drop the work item")
        code_without, out_zero, _ = _run_capture(root, "--require-changed", base)
        counted = any(
            line.startswith("::notice::advisory (non-blocking): 1 governed document(s)")
            for line in out.splitlines()
        )
        zero = any(
            line.startswith("::notice::advisory (non-blocking): 0 governed document(s)")
            for line in out_zero.splitlines()
        )
        named = any(
            "x1 PROPOSED — pending owner adoption" in line for line in out.splitlines()
        )
        on_stderr = "advisory" in err
        record(
            "T87 prose-only work-item status is counted as advisory, never failed",
            code_with == 0 and code_without == 0 and counted and zero and named
            and not on_stderr,
            f"  exit with={code_with} without={code_without}, expected 0 both; "
            f"count line: {counted}; zero line when absent: {zero}; "
            f"value printed: {named}; on stderr: {on_stderr}",
        )

def test_frontmatter_clears_the_prose_only_count() -> None:
    """The ratchet can go down only by conversion, so conversion must count.

    A file that carries both a metadata block and the original prose line is no
    longer prose-only: the human record stays, and DM-02 now sees the status.
    """
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        work = root / "14-ai-development" / "work-items"
        work.mkdir(parents=True, exist_ok=True)
        (work / "AID-Y.md").write_text(
            doc(BASE) + "\n- Status: PROPOSED — pending owner adoption\n",
            encoding="utf-8",
        )
        _code, out, _err = _run_capture(root)
        zero = any(
            line.startswith("::notice::advisory (non-blocking): 0 governed document(s)")
            for line in out.splitlines()
        )
        no_values = not any("x1 PROPOSED" in line for line in out.splitlines())
        record(
            "T88 front-matter plus the original prose line is no longer prose-only",
            zero and no_values,
            f"  zero count line: {zero}; value lines absent: {no_values}",
        )

def test_prose_only_status_counts_files_outside_work_items() -> None:
    """The population is the governed set, not one directory (issue #481).

    A census that only walked `14-ai-development/work-items/` reported 5 files
    while the same class sat in `14-ai-development/adr/` and at the top level
    of `14-ai-development/`. The count claims to measure "files DM-02 cannot
    see", so it must cover exactly the files DM-02 is applied to.
    """
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        adr = root / "14-ai-development" / "adr"
        adr.mkdir(parents=True, exist_ok=True)
        (adr / "ADR-X.en.md").write_text(
            "# ADR-X\n\n- Status: PROPOSED — decision pending\n", encoding="utf-8"
        )
        (root / "14-ai-development" / "TOP-LEVEL.md").write_text(
            "# TOP-LEVEL\n\n- Status: PROPOSED — decision pending\n", encoding="utf-8"
        )
        _code, out, _err = _run_capture(root)
        counted = any(
            line.startswith("::notice::advisory (non-blocking): 2 governed document(s)")
            for line in out.splitlines()
        )
        record(
            "T89 prose-only status outside work-items is counted too",
            counted,
            f"  expected '2 governed document(s)', got: "
            f"{[l for l in out.splitlines() if 'governed document(s)' in l]}",
        )


def test_prose_only_survives_malformed_front_matter() -> None:
    """Malformed metadata remains a DM-01 failure without crashing the census.

    The authoritative scan reports duplicate YAML keys on stderr. The
    advisory census must independently survive the same ParseError and
    continue counting unrelated prose-only documents.
    """
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)

        malformed = root / "00-governance" / "malformed.md"
        malformed.write_text(
            doc(
                BASE
                + '  steward: "first steward"\n'
                + '  steward: "second steward"'
            ),
            encoding="utf-8",
        )

        work = root / "14-ai-development" / "work-items"
        work.mkdir(parents=True, exist_ok=True)
        prose_only = work / "AID-X.md"
        prose_only.write_text(
            "# AID-X\n\n"
            "- Status: PROPOSED — pending owner adoption\n",
            encoding="utf-8",
        )

        code, out, err = _run_capture(root)
        combined = out + err

        fail_reported = "FAIL: " in err
        dm01_reported = "DM-01 frontmatter unparseable" in err
        traceback_present = (
            "Traceback (most recent call last)" in combined
        )
        notice_lines = [
            line
            for line in out.splitlines()
            if line.startswith(
                "::notice::advisory (non-blocking):"
            )
        ]
        census_counted = any(
            "1 governed document(s)" in line
            for line in notice_lines
        )

        ok = (
            code == 1
            and fail_reported
            and dm01_reported
            and not traceback_present
            and bool(notice_lines)
            and census_counted
        )

        record(
            "T130 prose-only census survives malformed front matter",
            ok,
            f"  exit={code} (expected 1 for authoritative DM-01 failure); "
            f"FAIL reported on stderr={fail_reported}; "
            f"DM-01 reported on stderr={dm01_reported}; "
            f"traceback in combined output={traceback_present}; "
            f"advisory notice lines={notice_lines!r}; "
            f"expected independent census count=1: {census_counted}",
        )

def run_shallow_history() -> None:
    """T70: an unanswerable question from a shallow clone is not a violation."""
    print("shallow history (exit 2, never a fabricated DM-10)")
    import check_document_management as gate

    real_git = gate.git

    def pretending_shallow(root_arg, *args, **kwargs):
        if args[:2] == ("rev-parse", "--is-shallow-repository"):
            return "true\n"
        return real_git(root_arg, *args, **kwargs)

    def pretending_garbage(root_arg, *args, **kwargs):
        if args[:2] == ("rev-parse", "--is-shallow-repository"):
            return "perhaps\n"
        return real_git(root_arg, *args, **kwargs)

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        _git(root, "init", "-q")
        _git(root, "config", "user.email", "gate@example.invalid")
        _git(root, "config", "user.name", "gate")
        target = root / "00-governance" / "a.md"
        body = "body: approved text"
        template = doc(APPROVED.replace('"deadbeef"', '"SHA"'))
        target.write_text(template.replace("# Title", body), encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "approved")
        sha = _git(root, "rev-parse", "HEAD")
        target.write_text(
            template.replace('"SHA"', f'"{sha}"').replace("# Title", body),
            encoding="utf-8",
        )
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "record approval")

        import contextlib
        import io

        def capture(*extra: str) -> tuple[int, str]:
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = run_gate(root, *extra)
            return code, out.getvalue() + err.getvalue()

        try:
            # Benign shallow: history is truncated but every pin resolves, so
            # the gate's verdict is exactly its full-clone verdict. Refusing
            # here would be a capability regression, not a safety win.
            gate.git = pretending_shallow
            code, output = capture()
            record("T70 benign shallow clone still produces its normal verdict",
                   code == 0, f"  gate returned {code}: {output.strip()[:200]}")

            code, output = capture("--require-changed", "no-such-ref")
            record("T70 shallow clone does not call an upstream ref a bad ref",
                   code == 2 and "does not resolve to a commit" not in output
                   and "shallow" in output,
                   f"  gate returned {code}: {output.strip()[:200]}")

            # The defect: a pin that cannot resolve because history is cut off.
            fabricated = (
                target.read_text(encoding="utf-8")
                .replace(f'"{sha}"', '"0000000000000000000000000000000000000000"')
            )
            target.write_text(fabricated, encoding="utf-8")

            code, output = capture()
            record("T70 unresolvable pin on a shallow clone exits 2 (INCOMPLETE)",
                   code == 2, f"  gate returned {code}")
            record("T70 shallow clone reports no fabricated DM-10 violation",
                   "is not a commit in this repository" not in output,
                   f"  output: {output.strip()[:200]}")
            record("T70 shallow clone names the condition and the remedy",
                   "shallow" in output and "git fetch --unshallow" in output,
                   f"  output: {output.strip()[:200]}")

            gate.git = pretending_garbage
            code, output = capture()
            record("T70 undeterminable history fails closed at 2", code == 2,
                   f"  gate returned {code}")
        finally:
            gate.git = real_git

        # Control: complete history still rejects the same fabricated pin.
        # The guard must not have weakened DM-10.
        code, output = capture()
        record("T70 full history still rejects a fabricated approved_version",
               code == 1 and "is not a commit in this repository" in output,
               f"  gate returned {code}: {output.strip()[:200]}")
