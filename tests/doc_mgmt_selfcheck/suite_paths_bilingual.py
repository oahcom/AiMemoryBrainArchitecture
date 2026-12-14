"""Changed paths, path safety, body hash equivalence, and bilingual closure self-checks."""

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

def run_changed_paths() -> None:
    """T01: a filename with a space must not dodge --require-changed."""
    print("changed-path parsing")
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        _git(root, "init", "-q")
        _git(root, "config", "user.email", "gate@example.invalid")
        _git(root, "config", "user.name", "gate")
        (root / "00-governance" / "seed.md").write_text(doc(BASE), encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "seed")
        base = _git(root, "rev-parse", "HEAD")
        (root / "00-governance" / "new policy.md").write_text("# no metadata\n", encoding="utf-8")
        expect_gate(
            "T01 spaced filename without metadata fails",
            root, 1, "--require-changed", base,
        )

    # S1-03: deleting metadata from an already-classified file. The increment
    # only requires metadata on changed files, so the question is whether a
    # removal counts as a change. It must: otherwise the cheapest way to escape
    # the gate would be to delete the block that proves you complied.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        _git(root, "init", "-q")
        _git(root, "config", "user.email", "gate@example.invalid")
        _git(root, "config", "user.name", "gate")
        victim = root / "00-governance" / "was-classified.md"
        victim.write_text(doc(BASE), encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "seed")
        base = _git(root, "rev-parse", "HEAD")
        victim.write_text("# metadata deleted\n", encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "strip metadata")
        expect_gate(
            "T48 removing metadata from a classified file fails the increment",
            root, 1, "--require-changed", base,
        )

    # Empty increments are not successful verification. Use a complete Git
    # fixture with no unrelated DM-10 failures so the assertion tests only the
    # changed-set behavior.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        _git(root, "init", "-q")
        _git(root, "config", "user.email", "gate@example.invalid")
        _git(root, "config", "user.name", "gate")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "seed")
        head = _git(root, "rev-parse", "HEAD")
        expect_gate(
            "T72 same-HEAD increment is NOT_APPLICABLE (exit 3), never PASS",
            root, 3, "--require-changed", head,
        )

    # A pathspec is not a commit ref. It must be rejected before diffing;
    # otherwise the old two-dot fallback interprets it as a path filter.
    for bad_ref, label in (("docs", "path-like ref"), ("deadbeef", "invalid ref")):
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            _git(root, "init", "-q")
            _git(root, "config", "user.email", "gate@example.invalid")
            _git(root, "config", "user.name", "gate")
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", "seed")
            expect_gate(
                f"T73 {label} is rejected before diff (ERROR, exit 1)",
                root, 1, "--require-changed", bad_ref,
            )

    # A real non-empty code-only change remains a valid incremental run. The
    # gate must distinguish it from an empty diff rather than rejecting every
    # change set that contains no governed Markdown.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        _git(root, "init", "-q")
        _git(root, "config", "user.email", "gate@example.invalid")
        _git(root, "config", "user.name", "gate")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "seed")
        base = _git(root, "rev-parse", "HEAD")
        (root / "tools" / "only.rs").write_text("// code-only change\n", encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "code only")
        expect_gate(
            "T74 non-empty code-only increment remains applicable",
            root, 0, "--require-changed", base,
        )

    # A deletion-only increment is a real increment. The diff is non-empty, the
    # verification ran, and no surviving path needed classifying -- so it
    # passes. It must NOT be reported as NOT_APPLICABLE: that verdict means "no
    # diff to inspect", and reusing it here failed CI on every PR that only
    # removed files, forever. This is the regression that made the distinction
    # necessary; keep it pinned.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        _git(root, "init", "-q")
        _git(root, "config", "user.email", "gate@example.invalid")
        _git(root, "config", "user.name", "gate")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "seed")
        scratch = root / "tools" / "scratch-output.txt"
        scratch.write_text("captured tool output\n", encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "add scratch file")
        # Base is taken AFTER the file exists, so base...HEAD is purely the
        # deletion. Basing before the addition would make add+delete cancel to
        # an empty diff and test the same-HEAD case instead of this one.
        base = _git(root, "rev-parse", "HEAD")
        scratch.unlink()
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "drop scratch file")
        expect_gate(
            "T75 deletion-only increment is verified, not NOT_APPLICABLE",
            root, 0, "--require-changed", base,
        )

    # Deleting a governed, classified document. Recorded decision, not an
    # accident: a deleted path is not in `requirable`, so this gate does not
    # require metadata on it and does not block the removal. That is a KNOWN
    # HOLE -- removing a governed document escapes classification review via
    # this gate -- and it is deliberately NOT changed here. Pinned so that
    # changing it later is a visible decision rather than a silent drift.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        _git(root, "init", "-q")
        _git(root, "config", "user.email", "gate@example.invalid")
        _git(root, "config", "user.name", "gate")
        victim = root / "00-governance" / "classified-then-removed.md"
        victim.write_text(doc(BASE), encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "seed")
        base = _git(root, "rev-parse", "HEAD")
        victim.unlink()
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "remove governed document")
        expect_gate(
            "T76 deleting a governed classified document is not blocked by this gate",
            root, 0, "--require-changed", base,
        )

    # T77: a deletion combined with a Markdown modification is not
    # deletion-only; it remains an ordinary applicable increment.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        _git(root, "init", "-q")
        _git(root, "config", "user.email", "gate@example.invalid")
        _git(root, "config", "user.name", "gate")
        victim = root / "_dm.txt"
        victim.write_text("temporary gate output\n", encoding="utf-8")
        readme = root / "README.md"
        readme.write_text("# Original README\n", encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "seed")
        base = _git(root, "rev-parse", "HEAD")
        victim.unlink()
        readme.write_text("# Updated README\n", encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "delete output and modify README")
        import contextlib
        import io

        captured_stdout = io.StringIO()
        captured_stderr = io.StringIO()
        with contextlib.redirect_stdout(captured_stdout), contextlib.redirect_stderr(captured_stderr):
            code = run_gate(root, "--require-changed", base)

        output = captured_stdout.getvalue() + captured_stderr.getvalue()
        deletion_only_message = "the increment contained only deletions"

        record(
            "T77 deletion plus Markdown modification remains applicable",
            code == 0 and deletion_only_message not in output,
            (
                f"  gate returned {code}, expected 0; "
                f"deletion-only message present: "
                f"{deletion_only_message in output}"
            ),
        )

    # T78: a deletion combined with a code-only modification is not
    # deletion-only; the existing code-only incremental behavior is preserved.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        _git(root, "init", "-q")
        _git(root, "config", "user.email", "gate@example.invalid")
        _git(root, "config", "user.name", "gate")
        victim = root / "_dm.txt"
        victim.write_text("temporary gate output\n", encoding="utf-8")
        code = root / "tools" / "only.rs"
        code.parent.mkdir(parents=True, exist_ok=True)
        code.write_text("// original\n", encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "seed")
        base = _git(root, "rev-parse", "HEAD")
        victim.unlink()
        code.write_text("// modified\n", encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "delete output and modify code")
        import contextlib
        import io

        captured_stdout = io.StringIO()
        captured_stderr = io.StringIO()
        with contextlib.redirect_stdout(captured_stdout), contextlib.redirect_stderr(captured_stderr):
            code = run_gate(root, "--require-changed", base)

        output = captured_stdout.getvalue() + captured_stderr.getvalue()
        deletion_only_message = "the increment contained only deletions"

        record(
            "T78 deletion plus code-only modification remains applicable",
            code == 0 and deletion_only_message not in output,
            (
                f"  gate returned {code}, expected 0; "
                f"deletion-only message present: "
                f"{deletion_only_message in output}"
            ),
        )

    # T80: a deletion must not let a newly added unclassified governed
    # document escape validation in the same increment.
    with tempfile.TemporaryDirectory() as tmp:
        import contextlib
        import io

        root = _repo(tmp)
        _git(root, "init", "-q")
        _git(root, "config", "user.email", "gate@example.invalid")
        _git(root, "config", "user.name", "gate")

        scratch = root / "tools" / "scratch-output.txt"
        scratch.write_text("captured tool output\n", encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "seed deletion target")
        base = _git(root, "rev-parse", "HEAD")

        scratch.unlink()
        unclassified = root / "00-governance" / "unclassified-new.md"
        unclassified.write_text("# no metadata\n", encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "delete scratch and add unclassified document")

        import contextlib
        import io

        captured_stdout = io.StringIO()
        captured_stderr = io.StringIO()
        with contextlib.redirect_stdout(captured_stdout), contextlib.redirect_stderr(captured_stderr):
            code = run_gate(root, "--require-changed", base)

        output = captured_stdout.getvalue() + captured_stderr.getvalue()
        expected_error = (
            "DM-01 missing document_metadata block: "
            "00-governance/unclassified-new.md"
        )
        record(
            "T80 deletion plus unclassified governed document still fails DM-01",
            code == 1 and expected_error in output,
            (
                f"  gate returned {code}, expected 1; "
                f"expected DM-01 diagnostic present: "
                f"{expected_error in output}"
            ),
        )


def run_path_safety() -> None:
    """T14/T15: a path reference is validated, never silently rewritten.

    `lstrip("./")` takes a character set, so "../../x.md" would collapse to
    "x.md" and an illegal reference would become a legal-looking one.
    """
    print("path normalisation")
    for bad in (
        "../../00-governance/a.md",
        "/etc/passwd",
        "C:/Windows/system.ini",
        "././00-governance/a.md",
        "00-governance/../../etc/passwd",
        "a//b.md",
        "./a.md/",
        "..\\..\\a.md",
        "a.md\x00b.md",
    ):
        errs: list[str] = []
        got = rel_path(bad, "test", errs)
        record(
            f"T14 rejects unsafe path {bad!r}",
            got is None and bool(errs),
            f"  got {got!r}, errors {errs}",
        )
    record("T14 accepts a clean relative path",
           rel_path("00-governance/a.md", "test", []) == "00-governance/a.md")
    record("T14 accepts a single ./ prefix",
           rel_path("./00-governance/a.md", "test", []) == "00-governance/a.md")

def run_body_hash_equivalence() -> None:
    """T16: only the equivalences the policy names may collapse two bodies."""
    print("body hash equivalence")
    record("T16 CRLF is the same body as LF",
           body_hash("a\r\nb\r\n") == body_hash("a\nb\n"))
    record("T16 bare CR is the same body as LF",
           body_hash("a\rb\r") == body_hash("a\nb\n"))
    record("T16 trailing spaces are ignored",
           body_hash("a  \nb\t\n") == body_hash("a\nb\n"))
    record("T16 leading blank lines are ignored",
           body_hash("\n\na\nb\n") == body_hash("a\nb\n"))
    record("T16 leading spaces on a non-blank line are NOT ignored",
           body_hash("  a\n") != body_hash("a\n"))
    for name, sep in (("U+2028", "\u2028"), ("U+2029", "\u2029"),
                      ("U+000B", "\x0b"), ("U+000C", "\x0c"),
                      ("U+001C", "\x1c"), ("U+0085", "\x85")):
        record(
            f"T16 {name} is NOT a line break",
            body_hash(f"alpha{sep}beta") != body_hash("alpha\nbeta"),
            "  a Unicode line separator collapsed two different bodies",
        )

def run_bilingual_closure() -> None:
    """T17/T18: a mirror whose source declares nothing is an error."""
    print("DM-12 group closure")
    mirror = (
        "  domain: architecture\n"
        "  role: design-specification\n"
        "  lifecycle:\n"
        "    approval:\n"
        "      decision_status: Draft\n"
        "    evidence_verification:\n"
        "      verification_status: Unverified\n"
        "    usage_status: Active\n"
        "    modification_status: Unchanged\n"
        "  authority:\n"
        "    canonical_status: Non-Canonical\n"
        "    normative_status: Informative\n"
        "    canonical_conflict_status: None\n"
    )
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "docs" / "en" / "00-governance").mkdir(parents=True)
        (root / "docs" / "zh-CN" / "00-governance").mkdir(parents=True)
        # Source exists and is classified, but declares no counterpart at all.
        (root / "00-governance" / "src.md").write_text(doc(mirror), encoding="utf-8")
        (root / "docs" / "en" / "00-governance" / "src.md").write_text(
            doc(mirror + '  bilingual_counterpart:\n    source: "00-governance/src.md"\n'),
            encoding="utf-8",
        )
        expect_gate(
            "T17 mirror whose source lists nothing is an error", root, 1
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "docs" / "en" / "00-governance").mkdir(parents=True)
        # The source exists but carries no metadata, so it cannot be a group
        # member. The mirror must not be silently accepted.
        (root / "00-governance" / "src.md").write_text("# no metadata\n", encoding="utf-8")
        (root / "docs" / "en" / "00-governance" / "src.md").write_text(
            doc(mirror + '  bilingual_counterpart:\n    source: "00-governance/src.md"\n'),
            encoding="utf-8",
        )
        expect_gate(
            "T18 mirror naming an unclassified source is an error", root, 1
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "docs" / "en" / "00-governance").mkdir(parents=True)
        # A mirror that declares nothing is in no group at all: no source can
        # list it, so the closure check above would never look at it.
        (root / "docs" / "en" / "00-governance" / "orphan.md").write_text(
            doc(mirror), encoding="utf-8"
        )
        expect_gate("T20 mirror with no declared source is an error", root, 1)

    # T20a/T20b: the two DM-12 sites that no case observed.
    #
    # Both were established by deleting the branch and watching the suite stay
    # green (#827 AC-A). Each inputs one thing -- a mapping where a path must
    # be, a source that names a mirror -- so the assertion names this site and
    # not a neighbour that fires on the same document.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "00-governance" / "a.md").write_text(doc(BASE.replace(
            "  role: design-specification\n",
            "  role: design-specification\n"
            "  bilingual_counterpart:\n    en:\n      nested: x\n",
        )), encoding="utf-8")
        # Two emitters refuse this document: the schema typing pass says
        # `must be nullable-string`, and the path resolver says the thing
        # below. Asserting the resolver's wording is what binds the resolver.
        expect_gate(
            "T20a a counterpart path that is a mapping is refused by the resolver",
            root, 1,
            msg="DM-01 00-governance/a.md: bilingual_counterpart.en must be a string path, got dict",
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "00-governance" / "a.md").write_text(doc(BASE.replace(
            "  role: design-specification\n",
            "  role: design-specification\n"
            '  bilingual_counterpart:\n    source: "docs/en/a.md"\n',
        )), encoding="utf-8")
        expect_gate(
            "T20b a source that names a mirror is refused by name",
            root, 1,
            msg=("DM-12 00-governance/a.md: source must be the authoritative "
                 "file, not a mirror"),
        )

    # T21a-T21h: DM-12 models additional mirrors beyond the en / zh-CN slots,
    # and explicit source-less groups that declare the absence of a canonical
    # root instead of leaving a mirror outside every group. Each case varies
    # exactly one property so a failure names the rule that broke.
    source_with_mirrors = (
        '  bilingual_counterpart:\n'
        '    source: null\n'
        '    en: "docs/en/00-governance/a.md"\n'
        '    zh-CN: "docs/zh-CN/00-governance/a.md"\n'
        '    mirrors:\n'
        '      - "docs/en/00-governance/extra.md"\n'
    )
    source_without_mirrors = (
        '  bilingual_counterpart:\n'
        '    source: null\n'
        '    en: "docs/en/00-governance/a.md"\n'
        '    zh-CN: "docs/zh-CN/00-governance/a.md"\n'
    )
    en_mirror = (
        '  bilingual_counterpart:\n'
        '    source: "00-governance/src.md"\n'
        '    en: null\n'
        '    zh-CN: "docs/zh-CN/00-governance/a.md"\n'
    )
    zh_mirror = (
        '  bilingual_counterpart:\n'
        '    source: "00-governance/src.md"\n'
        '    en: "docs/en/00-governance/a.md"\n'
        '    zh-CN: null\n'
    )
    extra_mirror = (
        '  bilingual_counterpart:\n'
        '    source: "00-governance/src.md"\n'
        '    en: null\n'
        '    zh-CN: null\n'
    )

    def mirror_repo(tmp: str, source: str, extra_meta: str | None = None) -> Path:
        root = _repo(tmp)
        (root / "docs" / "en" / "00-governance").mkdir(parents=True)
        (root / "docs" / "zh-CN" / "00-governance").mkdir(parents=True)
        (root / "00-governance" / "src.md").write_text(
            doc(BASE + source), encoding="utf-8"
        )
        (root / "docs" / "en" / "00-governance" / "a.md").write_text(
            doc(BASE + en_mirror), encoding="utf-8"
        )
        (root / "docs" / "zh-CN" / "00-governance" / "a.md").write_text(
            doc(BASE + zh_mirror), encoding="utf-8"
        )
        if extra_meta is not None:
            (root / "docs" / "en" / "00-governance" / "extra.md").write_text(
                extra_meta, encoding="utf-8"
            )
        return root

    with tempfile.TemporaryDirectory() as tmp:
        root = mirror_repo(tmp, source_with_mirrors, doc(BASE + extra_mirror))
        expect_gate(
            "T21a source declares and closes an additional mirror", root, 0
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = mirror_repo(tmp, source_without_mirrors, doc(BASE + extra_mirror))
        expect_gate(
            "T21b an undeclared third mirror is rejected", root, 1
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = mirror_repo(tmp, source_with_mirrors, "# no metadata\n")
        expect_gate(
            "T21c an additional mirror without metadata is rejected", root, 1
        )

    absence = (
        '  bilingual_counterpart:\n'
        '    source: NO_AUTHORITATIVE_SOURCE\n'
        '    source_absence_reason: "No authoritative source has been established."\n'
        '    en: null\n'
        '    zh-CN: "docs/zh-CN/00-governance/a.md"\n'
    )
    absence_zh = (
        '  bilingual_counterpart:\n'
        '    source: NO_AUTHORITATIVE_SOURCE\n'
        '    source_absence_reason: "No authoritative source has been established."\n'
        '    en: "docs/en/00-governance/a.md"\n'
        '    zh-CN: null\n'
    )

    def sourceless_repo(tmp: str, en_meta: str, zh_meta: str) -> Path:
        root = _repo(tmp)
        (root / "docs" / "en" / "00-governance").mkdir(parents=True)
        (root / "docs" / "zh-CN" / "00-governance").mkdir(parents=True)
        (root / "docs" / "en" / "00-governance" / "a.md").write_text(
            doc(en_meta), encoding="utf-8"
        )
        (root / "docs" / "zh-CN" / "00-governance" / "a.md").write_text(
            doc(zh_meta), encoding="utf-8"
        )
        return root

    with tempfile.TemporaryDirectory() as tmp:
        root = sourceless_repo(tmp, BASE + absence, BASE + absence_zh)
        expect_gate(
            "T21d reciprocal source-less bilingual pair is accepted", root, 0
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = sourceless_repo(
            tmp,
            BASE + absence.replace(
                '    source_absence_reason: "No authoritative source has been established."\n',
                "",
            ),
            BASE + absence_zh.replace(
                '    source_absence_reason: "No authoritative source has been established."\n',
                "",
            ),
        )
        expect_gate(
            "T21e source-less sentinel without a reason is rejected", root, 1
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "docs" / "en" / "00-governance").mkdir(parents=True)
        (root / "docs" / "en" / "00-governance" / "a.md").write_text(
            doc(BASE + absence.replace(
                '    zh-CN: "docs/zh-CN/00-governance/a.md"\n',
                "    zh-CN: null\n",
            )),
            encoding="utf-8",
        )
        expect_gate(
            "T21f isolated source-less mirror is rejected", root, 1
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = sourceless_repo(
            tmp,
            BASE + absence,
            BASE.replace("role: design-specification", "role: reference")
            + absence_zh,
        )
        expect_gate(
            "T21g source-less members with inconsistent metadata are rejected",
            root, 1,
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "docs" / "en" / "00-governance").mkdir(parents=True)
        (root / "docs" / "en" / "00-governance" / "a.md").write_text(
            doc(BASE + (
                '  bilingual_counterpart:\n'
                '    source: null\n'
                '    source_absence_reason: "reason without the sentinel"\n'
                '    en: null\n'
                '    zh-CN: null\n'
            )),
            encoding="utf-8",
        )
        expect_gate(
            "T21h source-absence reason without sentinel is rejected", root, 1
        )
