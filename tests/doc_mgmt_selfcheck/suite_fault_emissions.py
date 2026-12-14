"""Controlled fault injection and unbound emissions self-checks."""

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

def run_fault_injection() -> None:
    """T92a-T92d: the gate's own error paths, reached by controlled injection.

    These cases are **not** evidence that any of these failures happens
    naturally in CI, and nothing here fabricates such a claim. Each case
    patches exactly one seam for the duration of one call, delegates every
    other input to the original implementation, and restores the attribute in
    a `finally`.

    Each case also asserts that the inputs it did *not* target still reached
    the real implementation. A patch that swallowed every call would produce
    the same diagnostic while proving nothing about the branch under test --
    which is the failure mode these assertions exist to catch.
    """
    print("fault injection (T92a-T92d, controlled)")

    import check_document_management as gate

    def posix(path) -> str:
        return Path(str(path)).as_posix()

    def git_fixture(tmp: str) -> tuple[Path, str]:
        root = _repo(tmp)
        _git(root, "init", "-q")
        _git(root, "config", "user.email", "gate@example.invalid")
        _git(root, "config", "user.name", "gate")
        (root / "00-governance" / "seed.md").write_text(doc(BASE), encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "seed")
        return root, _git(root, "rev-parse", "HEAD")

    def capture(root: Path, *extra: str) -> tuple[int, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = run_gate(root, *extra)
        return code, out.getvalue() + err.getvalue()

    def _summary_counts(line: str) -> tuple[int, int]:
        """(governed, classified) parsed from the gate's own count line."""
        m = re.search(
            r"GOV-DOC-002: (\d+) governed documents, (\d+) classified", line
        )
        assert m, f"count line not understood: {line!r}"
        return int(m.group(1)), int(m.group(2))

    # T92a: `git()` cannot start the process at all. The caller must refuse
    # with its own diagnostic rather than let the OSError escape as a
    # traceback, and the seam must not swallow git commands it does not target.
    with tempfile.TemporaryDirectory() as tmp:
        root, base = git_fixture(tmp)
        real_run = gate.subprocess.run

        def failing_run(args, *a, **k):
            if args[:1] == ["git"] and "rev-parse" in args:
                raise FileNotFoundError(2, "No such file or directory", "git")
            return real_run(args, *a, **k)

        gate.subprocess.run = failing_run
        try:
            delegated = gate.git(root, "log", "-1", "--format=%H")
            code, text = capture(root, "--require-changed", base)
        finally:
            gate.subprocess.run = real_run

        prefix = "ERROR: incremental changed-path selection failed:"
        refused = [
            line for line in text.splitlines() if line.strip().startswith(prefix)
        ]
        record(
            "T92a git() spawn failure is refused by the caller, not raised",
            code == 1
            and len(refused) == 1
            and "does not resolve to a commit" in refused[0]
            and "Traceback" not in text,
            f"  exit {code}, matching lines {refused}, output {text!r}",
        )
        record(
            "T92a the seam delegates git commands it does not target",
            isinstance(delegated, str) and len(delegated) == 40
            and all(c in "0123456789abcdef" for c in delegated),
            f"  `git log -1 --format=%H` returned {delegated!r} while patched",
        )
        record(
            "T92a subprocess.run is restored after the case",
            gate.subprocess.run is real_run,
            "  the patch outlived its case",
        )

    # T92b: one governed path cannot be resolved while the set is built. It
    # must leave a DM-01 problem AND stay out of the target list -- both sides,
    # because either alone is satisfiable by a wrong implementation.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        victim = root / "00-governance" / "a.md"
        victim.write_text(doc(BASE), encoding="utf-8")

        baseline, _ = gate.collect_governed(root)
        real_resolve = Path.resolve
        targeted: list[str] = []

        def failing_resolve(self, *a, **k):
            if posix(self).endswith("00-governance/a.md"):
                targeted.append(posix(self))
                raise OSError(2, "No such file or directory")
            return real_resolve(self, *a, **k)

        Path.resolve = failing_resolve
        try:
            targets, problems = gate.collect_governed(root)
        finally:
            Path.resolve = real_resolve

        unresolved = [p for p in problems if p.startswith("DM-01 cannot resolve ")]
        survivors = [posix(t) for t in targets]
        record(
            "T92b an unresolvable governed path is reported, not silently dropped",
            len(unresolved) == 1
            and "00-governance/a.md" in posix(unresolved[0])
            and "No such file or directory" in unresolved[0],
            f"  problems {problems}",
        )
        record(
            "T92b the unresolvable path does not enter the target list",
            not any(s.endswith("00-governance/a.md") for s in survivors)
            and len(targets) == len(baseline) - 1,
            f"  {len(baseline)} before, {len(targets)} after: {survivors}",
        )
        expected = [
            posix(b) for b in baseline if not posix(b).endswith("00-governance/a.md")
        ]
        record(
            "T92b the other targets survive the failure, in the same order",
            survivors == expected and len(expected) >= 1,
            f"  expected {expected}, survivors {survivors}",
        )
        record(
            "T92b the injection intercepted exactly one path",
            len(targeted) == 1,
            f"  intercepted {targeted}",
        )
        record(
            "T92b Path.resolve is restored after the case",
            Path.resolve is real_resolve,
            "  the patch outlived its case",
        )

    # T92c: untracked enumeration fails. The two diff calls must still be
    # delegated, or the test would be pinning the diff-failure branch instead.
    with tempfile.TemporaryDirectory() as tmp:
        root, base = git_fixture(tmp)
        real_git = gate.git
        seen: list[list[str]] = []

        def failing_git(r, *args, **k):
            seen.append(list(args))
            if args[:1] == ("ls-files",):
                return None
            return real_git(r, *args, **k)

        gate.git = failing_git
        try:
            try:
                gate.changed_paths(root, base)
                raised = ""
            except ValueError as exc:
                raised = str(exc)
            direct_calls = list(seen)
            code, text = capture(root, "--require-changed", base)
        finally:
            gate.git = real_git

        record(
            "T92c untracked enumeration failure raises the untracked diagnostic",
            raised == "cannot enumerate untracked paths",
            f"  raised {raised!r}",
        )
        record(
            "T92c the failure is not the diff diagnostic",
            "refusing a semantically different diff" not in raised
            and len([c for c in direct_calls if c[:1] == ["diff"]]) == 2
            and [c[:1] for c in direct_calls]
                == [["rev-parse"], ["diff"], ["diff"], ["ls-files"]],
            f"  direct calls {direct_calls}",
        )
        record(
            "T92c the public path turns it into a selection error, not a traceback",
            code == 1
            and "ERROR: incremental changed-path selection failed: "
                "cannot enumerate untracked paths" in text
            and "Traceback" not in text,
            f"  exit {code}, output {text!r}",
        )
        record(
            "T92c git is restored after the case",
            gate.git is real_git,
            "  the patch outlived its case",
        )

    # T92d: one target stops being a regular file between collection and use.
    # The narrow condition is the whole point: every other path must reach the
    # real `Path.is_file()`, and `collect_governed()` must be unaffected.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        victim = root / "00-governance" / "a.md"
        later = root / "00-governance" / "z.md"
        victim.write_text(doc(BASE), encoding="utf-8")
        later.write_text(doc(BASE), encoding="utf-8")

        collected, _ = gate.collect_governed(root)
        base_code, base_text = capture(root)
        base_summary = next(
            line for line in base_text.splitlines() if line.startswith("GOV-DOC-002:")
        )
        real_is_file = Path.is_file
        intercepted: list[str] = []

        def failing_is_file(self, *a, **k):
            intercepted.append(posix(self))
            if posix(self).endswith("00-governance/a.md"):
                return False
            return real_is_file(self, *a, **k)

        Path.is_file = failing_is_file
        try:
            code, text = capture(root)
            after, _ = gate.collect_governed(root)
        finally:
            Path.is_file = real_is_file

        not_a_file = [
            line.strip() for line in text.splitlines() if "DM-01 not a file:" in line
        ]
        accounting = [
            line.strip() for line in text.splitlines()
            if "DM-01 accounting:" in line
        ]
        summary = next(
            line for line in text.splitlines() if line.startswith("GOV-DOC-002:")
        )
        record(
            "T92d a target that is no longer a regular file is reported by path",
            code == 1
            and len(not_a_file) == 1
            and "00-governance/a.md" in posix(not_a_file[0])
            and "Traceback" not in text,
            f"  exit {code}, lines {not_a_file}, output {text!r}",
        )
        # The refusal must not shrink the denominator: the accounting identity
        # still counts the hidden file as governed, so the run cannot report a
        # smaller, cleaner tree after one target was refused.
        record(
            "T92d the refusal does not shrink the governed count",
            len(accounting) == 1
            and "3 classified + 0 categorized + 0 unclassified + 0 evidence-exempt != 4 governed" in accounting[0],
            f"  accounting {accounting}",
        )
        base_total, base_classified = _summary_counts(base_summary)
        patched_total, patched_classified = _summary_counts(summary)
        record(
            "T92d the remaining targets are still processed after the refusal",
            base_code == 0
            and patched_total == base_total
            and patched_classified == base_classified - 1,
            f"  baseline exit {base_code} {base_summary!r}, patched {summary!r}",
        )
        record(
            "T92d collect_governed() is unchanged by the injection",
            [posix(p) for p in after] == [posix(p) for p in collected],
            f"  {len(collected)} before, {len(after)} after",
        )
        record(
            "T92d every other path reaches the real Path.is_file()",
            len([p for p in intercepted if p.endswith("00-governance/a.md")]) == 1
            and any(p.endswith("00-governance/z.md") for p in intercepted),
            f"  intercepted {intercepted}",
        )
        record(
            "T92d Path.is_file is restored after the case",
            Path.is_file is real_is_file,
            "  the patch outlived its case",
        )


# --------------------------------------------------------------------------
# 5z. Bind the gate's reachable unbound emissions (issue #827)
#
# Issue #827 asked one question per error message: if this statement were
# deleted, would any test turn red? A mechanical audit at `origin/main`
# dc826e4e extracted all 99 message literals the gate can emit, replaced each
# emission with `None` in an isolated tree, and ran this suite. 38 came back
# UNBOUND -- the suite stayed green with the statement gone.
#
# Every case below builds the input that makes one of those 38 speak and
# asserts on that message specifically. The pattern is the emission's own
# literal with each `{}` turned into `.+`, so deleting the statement makes the
# case fail *and names the sentence it bound*.
#
# One of the 38 is deliberately not bound, and is not tested here:
# `DM-01 outside the repository root`. Every target reaching that branch comes
# from `collect_governed()`, which yields paths rooted at `root`, and
# `main()` resolves `--root` before scanning; `scan_root()` skips symlinks
# rather than following them. No document, registry or directory layout can
# make `path.relative_to(root)` fail. It is a defensive branch, left in place
# (issue #827 says not to delete dead code in this change) and recorded as
# unreachable in the work item rather than bound by a fabricated test.
# --------------------------------------------------------------------------

def _bind(name: str, emitted: list[str], pattern: str) -> None:
    """Record one case: `pattern` must match an emitted message.

    Matching allows the `<rel>: ` prefix the gate puts on per-document
    errors, so a pattern can be written exactly as the statement spells it.
    """
    try:
        for line in emitted:
            if re.search(r"(?:^|: )" + pattern + r"$", line.strip()):
                record(name, True)
                return
        raise AssertionError(
            f"no emitted message matched {pattern!r}; emitted {emitted!r}"
        )
    except AssertionError as exc:
        record(name, False, f"  AssertionError: {exc}")


def _gate_lines(root: Path, *extra: str) -> list[str]:
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        run_gate(root, *extra)
    return (out.getvalue() + err.getvalue()).splitlines()


def _write_registry(root: Path, body: str) -> None:
    (root / "00-governance" / "document-scope-registry.yaml").write_text(
        f'registry_version: "{REGISTRY_VERSION}"\n' + body, encoding="utf-8"
    )


def _revoked(**fields) -> str:
    """BASE with a Revoked decision and exactly the revocation fields given."""
    block = "".join(f"        {key}: {value}\n" for key, value in fields.items())
    return BASE.replace(
        "      decision_status: Draft",
        "      decision_status: Revoked\n      revocation:\n" + block,
    )


def _resolution(omit: str = "", selected: str = "00-governance/a.md") -> str:
    """BASE carrying a Resolved conflict and a resolution block."""
    fields = {
        "resolution_decision_id": '"GOV-CONF-001"',
        "resolved_date": '"2026-11-20"',
        "selected_document": f'"{selected}"',
    }
    fields.pop(omit, None)
    block = "".join(f"      {key}: {value}\n" for key, value in fields.items())
    return BASE.replace(
        "canonical_conflict_status: None",
        "canonical_conflict_status: Resolved\n"
        "    canonical_conflict_resolution:\n" + block,
    )


def run_unbound_emissions() -> None:
    print("unbound emissions (issue #827)")

    # --- document-level: one fixture per message -------------------------

    def doc_bind(name: str, text: str, pattern: str) -> None:
        errors, _ = check_document(FILE, text)
        _bind(name, errors, pattern)

    doc_bind(
        "T94 DM-04 Revoked without revocation_decision_id is named",
        doc(_revoked(revoked_date='"2026-01-01"', revocation_reason='"withdrawn"')),
        r"DM\-04 Revoked requires revocation\.revocation_decision_id",
    )
    doc_bind(
        "T95 DM-04 Revoked without revoked_date is named",
        doc(_revoked(
            revocation_decision_id='"GOV-REV-001"', revocation_reason='"withdrawn"')),
        r"DM\-04 Revoked requires revocation\.revoked_date",
    )
    doc_bind(
        "T96 DM-04 Revoked without revocation_reason is named",
        doc(_revoked(
            revocation_decision_id='"GOV-REV-001"', revoked_date='"2026-01-01"')),
        r"DM\-04 Revoked requires revocation\.revocation_reason",
    )
    doc_bind(
        "T97 DM-06 a blank keyword entry is named",
        doc(CANONICAL.replace("      - entity", '      - ""')),
        r"DM\-06 canonical_scope_keywords entries must be non\-empty strings",
    )
    for omit, rule in (
        ("resolution_decision_id", "resolution_decision_id"),
        ("resolved_date", "resolved_date"),
        ("selected_document", "selected_document"),
    ):
        doc_bind(
            f"T98 DM-11 a resolution without {rule} is named",
            doc(_resolution(omit=omit)),
            rf"DM\-11 resolution requires {rule}",
        )

    # --- repository-level ------------------------------------------------

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "00-governance" / "bad.md").write_bytes(
            b"---\ndocument_metadata:\n  domain: \xff\xfe\n---\n"
        )
        _bind(
            "T99 DM-01 a non-UTF-8 governed file is reported by path",
            _gate_lines(root),
            r"DM\-01 not valid UTF\-8: .+",
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "00-governance" / "a.md").write_text(
            doc(BASE + "\n  bilingual_counterpart:\n    en:\n      - docs/en/x.md"),
            encoding="utf-8",
        )
        _bind(
            "T100 DM-01 a non-string counterpart path is named",
            _gate_lines(root),
            r"DM\-01 .+ bilingual_counterpart\.en must be a string path, got list",
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        for name in ("a.md", "b.md"):
            (root / "00-governance" / name).write_text(
                doc(_revoked(
                    revocation_decision_id='"GOV-REV-001"',
                    revoked_date='"2026-01-01"',
                    revocation_reason='"withdrawn"')),
                encoding="utf-8",
            )
        _bind(
            "T101 DM-04 a reused revocation_decision_id is reported",
            _gate_lines(root),
            r"DM\-04 revocation_decision_id .+ reused by .+ and .+",
        )

    # DM-10: a file pinned to a commit that predates it. The commit exists, so
    # the pin resolves; the file is absent from it, so the approval cannot be
    # bound. Both halves matter, and only the second is this message.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        _git(root, "init", "-q")
        _git(root, "config", "user.email", "gate@example.invalid")
        _git(root, "config", "user.name", "gate")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "seed without late.md")
        early = _git(root, "rev-parse", "HEAD")
        (root / "00-governance" / "late.md").write_text(
            doc(APPROVED.replace('"deadbeef"', f'"{early}"')), encoding="utf-8"
        )
        _bind(
            "T102 DM-10 an approval pinned before the file existed is named",
            _gate_lines(root),
            r"DM\-10 .+ did not exist at approved_version .+; the approval "
            r"cannot be bound to that version",
        )

    # DM-11 cross-document: a resolution naming a file that does not declare
    # the scope, and one naming a file that is not the unique Canonical.
    scope_body = BASE.replace("    canonical_conflict_status: None\n", "").replace(
        "canonical_status: Non-Canonical",
        'canonical_status: Candidate\n'
        '    canonical_scope_id: "architecture/dup"\n'
        + "    canonical_conflict_status: Resolved\n"
        "    canonical_conflict_resolution:\n"
        '      resolution_decision_id: "GOV-CONF-001"\n'
        '      resolved_date: "2026-11-20"\n'
        '      selected_document: "SEL"\n',
    )
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "00-governance" / "a.md").write_text(
            doc(scope_body.replace("SEL", "00-governance/b.md")), encoding="utf-8")
        (root / "00-governance" / "b.md").write_text(doc(BASE), encoding="utf-8")
        _bind(
            "T103 DM-11 a resolution selecting a non-member of the scope is named",
            _gate_lines(root),
            r"DM\-11 scope .+ resolution selects .+, which does not declare "
            r"this scope",
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        for name in ("a.md", "b.md"):
            (root / "00-governance" / name).write_text(
                doc(scope_body.replace("SEL", "00-governance/b.md")),
                encoding="utf-8",
            )
        _bind(
            "T104 DM-11 a resolution selecting a non-Canonical document is named",
            _gate_lines(root),
            r"DM\-11 scope .+ resolution selects .+, which is not the unique "
            r"Canonical document \(.+\)",
        )

    # DM-12 mirror links. Each case below isolates one link defect; the
    # surrounding group is otherwise well formed, so no neighbouring DM-12
    # diagnostic can satisfy the case.
    def mirror(extra: str) -> str:
        return BASE + "\n  bilingual_counterpart:\n" + extra

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "00-governance" / "a.md").write_text(
            doc(mirror('    en: "docs/en/nope.md"')), encoding="utf-8")
        _bind(
            "T105 DM-12 a counterpart that does not exist is named",
            _gate_lines(root),
            r"DM\-12 .+: counterpart .+ is not a regular repository file",
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "00-governance" / "a.md").write_text(doc(BASE), encoding="utf-8")
        (root / "00-governance" / "b.md").write_text(
            doc(mirror('    en: "00-governance/a.md"')), encoding="utf-8")
        _bind(
            "T106 DM-12 a counterpart outside the mirror root is named",
            _gate_lines(root),
            r"DM\-12 .+: bilingual_counterpart\.en must point under "
            r"docs/en/, got .+",
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "00-governance" / "a.md").write_text(
            doc(mirror('    en: "00-governance/a.md"')), encoding="utf-8")
        _bind(
            "T107 DM-12 a counterpart pointing at itself is named",
            _gate_lines(root),
            r"DM\-12 .+: bilingual_counterpart\.en points to itself",
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "docs" / "en").mkdir(parents=True, exist_ok=True)
        (root / "docs" / "zh-CN").mkdir(parents=True, exist_ok=True)
        (root / "00-governance" / "a.md").write_text(
            doc(CANONICAL + '\n  bilingual_counterpart:\n    en: "docs/en/a.md"\n'),
            encoding="utf-8")
        (root / "docs" / "en" / "a.md").write_text(
            doc(CANONICAL + '\n  bilingual_counterpart:\n'
                            '    source: "00-governance/a.md"\n'),
            encoding="utf-8")
        _bind(
            "T108 DM-12 two Canonical claims in one group are named",
            _gate_lines(root),
            r"DM\-12 .+: both a document and its mirror claim Canonical \(.+\)",
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "docs" / "en").mkdir(parents=True, exist_ok=True)
        (root / "docs" / "zh-CN").mkdir(parents=True, exist_ok=True)
        (root / "docs" / "en" / "a.md").write_text(
            doc(mirror('    source: "docs/en/b.md"')), encoding="utf-8")
        _bind(
            "T109 DM-12 a mirror naming a mirror as its source is named",
            _gate_lines(root),
            r"DM\-12 .+: source must be the authoritative file, not a mirror "
            r"\(.+\)",
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "docs" / "en").mkdir(parents=True, exist_ok=True)
        (root / "docs" / "zh-CN").mkdir(parents=True, exist_ok=True)
        (root / "00-governance" / "a.md").write_text(
            doc(mirror('    en: "docs/en/a.md"')), encoding="utf-8")
        (root / "docs" / "en" / "a.md").write_text(
            doc(BASE.replace("  role: design-specification", "  role: reference")
                + '\n  bilingual_counterpart:\n    source: "00-governance/a.md"\n'),
            encoding="utf-8")
        _bind(
            "T110 DM-12 a field disagreeing across a group is named",
            _gate_lines(root),
            r"DM\-12 .+: role .+ disagrees with .+ \(.+\)",
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "00-governance" / "a.md").write_text(
            doc(BASE), encoding="utf-8")
        (root / "00-governance" / "b.md").write_text(
            doc(BASE.replace(
                "    approval:\n      decision_status: Draft",
                '    bilingual_counterpart:\n      en: "docs/en/b.md"\n'
                "    approval:\n      decision_status: Draft")), encoding="utf-8")
        (root / "docs" / "en").mkdir(parents=True, exist_ok=True)
        (root / "docs" / "zh-CN").mkdir(parents=True, exist_ok=True)
        (root / "docs" / "en" / "b.md").write_text(
            doc(mirror('    source: "00-governance/b.md"')), encoding="utf-8")
        (root / "docs" / "en" / "a.md").write_text(
            doc(mirror('    source: "00-governance/a.md"\n    zh-CN: "docs/en/b.md"')),
            encoding="utf-8")
        _bind(
            "T111 DM-12 a link to a third party's mirror is named",
            _gate_lines(root),
            r"DM\-12 .+ -> .+: neither its source \(.+\) nor a sibling mirror "
            r"of it \(.+\)",
        )

    for label, body, pattern in (
        (
            "T112 DM-13 a document superseding itself is named",
            "    supersession:\n      supersedes:\n        - 00-governance/a.md\n",
            r"DM\-13 .+: a document cannot supersede itself",
        ),
        (
            "T113 DM-13 a non-list supersedes is named",
            "    supersession:\n      supersedes: 00-governance/a.md\n",
            r"DM\-13 .+: supersedes must be a list",
        ),
    ):
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            (root / "00-governance" / "a.md").write_text(
                doc(BASE.replace(
                    "    approval:\n      decision_status: Draft",
                    body + "    approval:\n      decision_status: Draft")),
                encoding="utf-8")
            _bind(label, _gate_lines(root), pattern)

    # DM-14 registry shape. Each fixture carries the offending key alone, so
    # the shape error is the only one the case can be satisfied by.
    for label, body, pattern in (
        (
            "T114 DM-14 a backlog entry that is not a mapping is named",
            'governed:\n  - 00-governance\nbacklog:\n  docs: 1\n',
            r"DM\-14 backlog 'docs' must be a mapping with a count",
        ),
        (
            "T115 DM-14 a backlog entry with no reason is named",
            "governed:\n  - 00-governance\nbacklog:\n  docs:\n    documents: 1\n"
            '    reason_zh: "\u5c1a\u672a\u5206\u7c7b"\n',
            r"DM\-14 backlog 'docs' has no reason",
        ),
        (
            "T116 DM-14 a backlog entry with no reason_zh is named",
            "governed:\n  - 00-governance\nbacklog:\n  docs:\n    documents: 1\n"
            '    reason: "not classified yet"\n',
            r"DM\-14 backlog 'docs' has no reason_zh \(GOV\-DOC\-001\)",
        ),
        (
            "T117 DM-14 an excluded entry that is not a mapping is named",
            'governed:\n  - 00-governance\nexcluded:\n  tools: 1\n',
            r"DM\-14 excluded 'tools' must be a mapping with a reason",
        ),
        (
            "T118 DM-14 an excluded entry with no reason_zh is named",
            "governed:\n  - 00-governance\nexcluded:\n  tools:\n"
            '    kind: not-documentation\n    reason: "not documentation"\n',
            r"DM\-14 excluded 'tools' has no reason_zh \(GOV\-DOC\-001\)",
        ),
        (
            "T119 DM-14 an excluded entry with an unknown kind is named",
            "governed:\n  - 00-governance\nexcluded:\n  tools:\n"
            '    kind: whatever\n    reason: "not documentation"\n'
            '    reason_zh: "\u975e\u6587\u6863"\n',
            r"DM\-14 excluded 'tools' must declare kind one of .+, got 'whatever'",
        ),
        (
            "T120 DM-14 a backlog that is not a mapping is named",
            "governed:\n  - 00-governance\nbacklog: 5\n",
            r"DM\-14 .+ backlog must be a mapping",
        ),
        (
            "T121 DM-14 an excluded that is not a mapping is named",
            "governed:\n  - 00-governance\nexcluded: 5\n",
            r"DM\-14 .+ excluded must be a mapping",
        ),
        (
            "T122 DM-14 a governed_files that is not a sequence is named",
            "governed:\n  - 00-governance\ngoverned_files: 5\n",
            r"DM\-14 .+ governed_files must be a sequence",
        ),
        (
            "T123 DM-14 an empty governed list is named",
            "governed:\n",
            r"DM\-14 .+ must declare a non\-empty governed list",
        ),
        (
            "T124 DM-14 a governed root also declared backlog is named",
            'governed:\n  - 00-governance\nbacklog:\n  "00-governance":\n'
            "    documents: 1\n"
            '    reason: "x"\n    reason_zh: "y"\n',
            r"DM\-14 \['00\-governance'\] are both governed and backlog; pick one",
        ),
        (
            "T125 DM-14 a governed root also excluded is named",
            'governed:\n  - 00-governance\nexcluded:\n  "00-governance":\n'
            '    kind: not-documentation\n    reason: "x"\n    reason_zh: "y"\n',
            r"DM\-14 \['00\-governance'\] are both governed\-or\-backlog and "
            r"excluded",
        ),
        (
            "T126 DM-14 a registry disagreeing with NORMATIVE_ROOTS is named",
            "governed:\n  - 00-governance\n",
            r"DM\-14 scope registry and NORMATIVE_ROOTS disagree; "
            r"declared\-only .+, enforced\-only .+",
        ),
    ):
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            _write_registry(root, body)
            _bind(label, _gate_lines(root), pattern)

    # A governed file whose top-level directory is accounted for by nothing.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "15-orphan").mkdir()
        (root / "15-orphan" / "x.md").write_text(doc(BASE), encoding="utf-8")
        import check_document_management as gate
        original = gate.GOVERNED_FILES
        gate.GOVERNED_FILES = ("15-orphan/x.md",)
        try:
            emitted = gate.check_scope_registry(root)
        finally:
            gate.GOVERNED_FILES = original
        _bind(
            "T127 DM-14 a governed file in an unaccounted directory is named",
            emitted,
            r"DM\-14 governed file 15\-orphan/x\.md sits in 15\-orphan, which is "
            r"neither governed, backlog nor excluded: declare the directory's "
            r"status first",
        )

    # A symlinked mirror. The registry would otherwise assert that docs/en
    # exists while the scanner refuses to descend into it.
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as outside:
        root = _repo(tmp)
        Path(outside, "a.md").write_text(doc(BASE), encoding="utf-8")
        target = root / "docs" / "en"
        shutil.rmtree(target)
        if _create_symlink_or_skip(
            "T128 DM-14 a symlinked mirror directory is named",
            target,
            Path(outside),
            target_is_directory=True,
        ):
            _bind(
                "T128 DM-14 a symlinked mirror directory is named",
                _gate_lines(root),
                r"DM\-14 bilingual mirror directory docs/en is a symbolic link; "
                r"a mirror must be real content of this repository",
            )
