"""Golden corpus, schema fail-closed, symlink/scan boundaries, and declared-but-unread self-checks."""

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

# --------------------------------------------------------------------------
# Golden corpus: hand-written inputs with hand-written expected verdicts.
#
# This is the independent oracle T19 cannot be. T19 compares the schema against
# the gate's own constants, so if both are wrong in the same way it passes.
# Here the expectation is written by hand from the policy text, before looking
# at the implementation, and is deliberately not derived from any gate
# constant. If the gate and this table disagree, one of them is wrong and a
# human has to decide which -- that is the point.
#
# Each entry: (label, metadata body, should_pass, expected error fragment)
# `expected` is empty when should_pass is True.
# --------------------------------------------------------------------------
GOLDEN = [
    (
        "minimal Draft document is valid",
        "  domain: architecture\n"
        "  role: reference\n"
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
        "    canonical_conflict_status: None\n",
        True,
        "",
    ),
    (
        "unknown domain is rejected",
        "  domain: made-up-domain\n"
        "  role: reference\n"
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
        "    canonical_conflict_status: None\n",
        False,
        "not in enumeration",
    ),
    (
        "Approved without a version is rejected",
        "  domain: architecture\n"
        "  role: reference\n"
        "  lifecycle:\n"
        "    approval:\n"
        "      decision_status: Approved\n"
        "    evidence_verification:\n"
        "      verification_status: Verified\n"
        "    usage_status: Active\n"
        "    modification_status: Unchanged\n"
        "  authority:\n"
        "    canonical_status: Non-Canonical\n"
        "    normative_status: Informative\n"
        "    canonical_conflict_status: None\n",
        False,
        "approved_version",
    ),
    (
        "Revoked without a revocation block is rejected",
        "  domain: architecture\n"
        "  role: reference\n"
        "  lifecycle:\n"
        "    approval:\n"
        "      decision_status: Revoked\n"
        "    evidence_verification:\n"
        "      verification_status: Unverified\n"
        "    usage_status: Active\n"
        "    modification_status: Unchanged\n"
        "  authority:\n"
        "    canonical_status: Non-Canonical\n"
        "    normative_status: Informative\n"
        "    canonical_conflict_status: None\n",
        False,
        "revocation",
    ),
    (
        "Archived without a date is rejected",
        "  domain: architecture\n"
        "  role: reference\n"
        "  lifecycle:\n"
        "    approval:\n"
        "      decision_status: Draft\n"
        "    evidence_verification:\n"
        "      verification_status: Unverified\n"
        "    usage_status: Archived\n"
        "    modification_status: Unchanged\n"
        "  authority:\n"
        "    canonical_status: Non-Canonical\n"
        "    normative_status: Informative\n"
        "    canonical_conflict_status: None\n",
        False,
        "archived_date",
    ),
    (
        "Canonical without a scope id is rejected",
        "  domain: architecture\n"
        "  role: reference\n"
        "  lifecycle:\n"
        "    approval:\n"
        "      decision_status: Draft\n"
        "    evidence_verification:\n"
        "      verification_status: Unverified\n"
        "    usage_status: Active\n"
        "    modification_status: Unchanged\n"
        "  authority:\n"
        "    canonical_status: Canonical\n"
        "    normative_status: Normative\n"
        "    canonical_conflict_status: None\n",
        False,
        "canonical_scope_id",
    ),
    (
        "Canonical while under conflict is rejected",
        "  domain: architecture\n"
        "  role: reference\n"
        "  lifecycle:\n"
        "    approval:\n"
        "      decision_status: Draft\n"
        "    evidence_verification:\n"
        "      verification_status: Unverified\n"
        "    usage_status: Active\n"
        "    modification_status: Unchanged\n"
        "  authority:\n"
        "    canonical_status: Canonical\n"
        "    canonical_scope: \"Architecture: x\"\n"
        "    canonical_scope_id: \"architecture/x\"\n"
        "    canonical_scope_keywords:\n"
        "      - x\n"
        "    normative_status: Normative\n"
        "    canonical_conflict_status: Under-Review\n",
        False,
        "MUST NOT be Canonical",
    ),
    (
        "hand-written superseded_by is rejected",
        "  domain: architecture\n"
        "  role: reference\n"
        "  lifecycle:\n"
        "    approval:\n"
        "      decision_status: Draft\n"
        "    evidence_verification:\n"
        "      verification_status: Unverified\n"
        "    usage_status: Active\n"
        "    modification_status: Unchanged\n"
        "    supersession:\n"
        "      superseded_by: \"00-governance/other.md\"\n"
        "  authority:\n"
        "    canonical_status: Non-Canonical\n"
        "    normative_status: Informative\n"
        "    canonical_conflict_status: None\n",
        False,
        "CI-derived",
    ),
    (
        "scope id whose prefix contradicts the domain is rejected",
        "  domain: protocol\n"
        "  role: reference\n"
        "  lifecycle:\n"
        "    approval:\n"
        "      decision_status: Draft\n"
        "    evidence_verification:\n"
        "      verification_status: Unverified\n"
        "    usage_status: Active\n"
        "    modification_status: Unchanged\n"
        "  authority:\n"
        "    canonical_status: Canonical\n"
        "    canonical_scope: \"Architecture: x\"\n"
        "    canonical_scope_id: \"architecture/x\"\n"
        "    canonical_scope_keywords:\n"
        "      - x\n"
        "    normative_status: Normative\n"
        "    canonical_conflict_status: None\n",
        False,
        "must equal the declared domain",
    ),
    (
        "selected-assets scope without assets is rejected",
        "  domain: architecture\n"
        "  role: reference\n"
        "  lifecycle:\n"
        "    approval:\n"
        "      decision_status: Approved\n"
        "      approved_version:\n"
        "        scheme: git\n"
        "        value: \"0000000000000000000000000000000000000000\"\n"
        "      approval_scope:\n"
        "        type: Selected-assets\n"
        "      approval_applicability: Applicable-To-Current-Version\n"
        "    evidence_verification:\n"
        "      verification_status: Verified\n"
        "    usage_status: Active\n"
        "    modification_status: Unchanged\n"
        "  authority:\n"
        "    canonical_status: Non-Canonical\n"
        "    normative_status: Informative\n"
        "    canonical_conflict_status: None\n",
        False,
        "Selected-assets' is not implemented",
    ),
    (
        "selected-sections scope without sections is rejected",
        "  domain: architecture\n"
        "  role: reference\n"
        "  lifecycle:\n"
        "    approval:\n"
        "      decision_status: Approved\n"
        "      approved_version:\n"
        "        scheme: git\n"
        "        value: \"0000000000000000000000000000000000000000\"\n"
        "      approval_scope:\n"
        "        type: Selected-sections\n"
        "      approval_applicability: Applicable-To-Current-Version\n"
        "    evidence_verification:\n"
        "      verification_status: Verified\n"
        "    usage_status: Active\n"
        "    modification_status: Unchanged\n"
        "  authority:\n"
        "    canonical_status: Non-Canonical\n"
        "    normative_status: Informative\n"
        "    canonical_conflict_status: None\n",
        False,
        "Selected-sections' is not implemented",
    ),
]

# DM-09 needs the body, not just the metadata: the rule is "a file carrying the
# generated marker MUST NOT be Normative or Canonical". These three cases are
# the three dispositions the policy names, and each is written from the policy
# text rather than from GENERATED_MARKER's pattern.
GENERATED_MARKER_TEXT = "<!-- GENERATED FILE - DO NOT EDIT -->\n"

GOLDEN_GENERATED = [
    (
        "generated artifact claiming Canonical is rejected",
        "  domain: architecture\n"
        "  role: reference\n"
        "  lifecycle:\n"
        "    approval:\n"
        "      decision_status: Draft\n"
        "    evidence_verification:\n"
        "      verification_status: Unverified\n"
        "    usage_status: Active\n"
        "    modification_status: Unchanged\n"
        "  authority:\n"
        "    canonical_status: Canonical\n"
        "    canonical_scope: \"Architecture: x\"\n"
        "    canonical_scope_id: \"architecture/x\"\n"
        "    canonical_scope_keywords:\n"
        "      - x\n"
        "    normative_status: Informative\n"
        "    canonical_conflict_status: None\n",
        False,
        "generated artifact",
    ),
    (
        "generated artifact claiming Normative is rejected",
        "  domain: architecture\n"
        "  role: reference\n"
        "  lifecycle:\n"
        "    approval:\n"
        "      decision_status: Draft\n"
        "    evidence_verification:\n"
        "      verification_status: Unverified\n"
        "    usage_status: Active\n"
        "    modification_status: Unchanged\n"
        "  authority:\n"
        "    canonical_status: Non-Canonical\n"
        "    normative_status: Normative\n"
        "    canonical_conflict_status: None\n",
        False,
        "generated artifact",
    ),
    (
        "generated artifact that stays Informative is accepted",
        "  domain: architecture\n"
        "  role: reference\n"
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
        "    canonical_conflict_status: None\n",
        True,
        "",
    ),
]

def run_golden_corpus() -> None:
    """T32: hand-written expectations, independent of the gate's constants."""
    print("golden corpus")
    for label, body, should_pass, fragment in GOLDEN:
        errs, meta = check_document(FILE, doc(body))
        if meta is None:
            record(f"T32 {label}", False, "  metadata did not parse")
            continue
        if should_pass:
            record(f"T32 {label}", not errs, f"  got {errs}")
        else:
            record(
                f"T32 {label}",
                any(fragment in e for e in errs),
                f"  wanted {fragment!r}, got {errs}",
            )

    # DM-09 is about the body, so these need the marker in the file itself.
    for label, body, should_pass, fragment in GOLDEN_GENERATED:
        text = doc(body).replace("# Title\n", "# Title\n\n" + GENERATED_MARKER_TEXT, 1)
        errs, meta = check_document(FILE, text)
        if meta is None:
            record(f"T32 {label}", False, "  metadata did not parse")
            continue
        if should_pass:
            record(f"T32 {label}", not errs, f"  got {errs}")
        else:
            record(
                f"T32 {label}",
                any(fragment in e for e in errs),
                f"  wanted {fragment!r}, got {errs}",
            )

def run_schema_fail_closed() -> None:
    """P1-04: a schema that declares nothing must not read as "no rules".

    `fields: {}` parses, is a dict, and leaves check_kinds() with nothing to
    check. Every type and required rule would pass silently. These cases pin
    the runtime guard, not just the self-check.
    """
    print("schema fail-closed")
    import check_document_management as gate

    real = REPO_ROOT / gate.SCHEMA_FILE

    def with_schema(body: str) -> tuple[int, str]:
        """Run the gate against a temp repo whose schema file is `body`."""
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            (root / "00-governance" / gate.SCHEMA_FILE.split("/")[-1]).write_text(
                body, encoding="utf-8"
            )
            (root / "00-governance" / "a.md").write_text(doc(BASE), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(real.parent.parent / "scripts" / "check_document_management.py"),
                 "--root", str(root)],
                capture_output=True, text=True,
            )
            return proc.returncode, (proc.stdout + proc.stderr)

    # Empty fields: must stop, not silently check nothing.
    code, out = with_schema('schema_version: "4"\nfields: {}\n')
    record("T33 empty fields stops the gate",
           code != 0 and "no fields mapping" in out or "no longer declares" in out,
           f"  exit {code}: {out.strip()[:160]}")

    # Fields without the four dimensions: also must stop.
    code, out = with_schema(
        'schema_version: "4"\nfields:\n  domain:\n    kind: string\n'
    )
    record("T34 schema missing the four dimensions stops the gate",
           code != 0 and ("no longer declares" in out or "fewer than" in out),
           f"  exit {code}: {out.strip()[:160]}")

    # A required leaf absent from the document must be reported, by path.
    missing = doc(
        "  domain: architecture\n"
        "  role: reference\n"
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
    # `approval_scope` is not required for Draft (DM-03 covers Approved), so
    # drop a leaf that is: `authority.normative_status`.
    missing = missing.replace("    normative_status: Informative\n", "")
    errs, _ = check_document(FILE, missing)
    record("T35 absent required leaf is an error naming its path",
           any("missing required field" in e and "normative_status" in e for e in errs),
           f"  got {errs}")

def run_symlink_boundary() -> None:
    """P1-02: a directory symlink must not silently extend the governed set.

    DM-14 asks every top-level directory to be declared. Path.is_dir()
    follows symlinks, so an external directory symlink must not become
    a governed root or cause files outside the repository to be scanned.
    """
    print("symlink boundary")
    import check_document_management as gate

    # T36/T37 share one directory symlink prerequisite, but remain
    # independently accounted-for test cases.
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as outside:
        root = _repo(tmp)
        victim = Path(outside) / "leaked.md"
        victim.write_text(doc(BASE), encoding="utf-8")
        link = root / "15-linked"

        directory_symlink_created = True
        try:
            link.symlink_to(Path(outside), target_is_directory=True)
        except NotImplementedError:
            directory_symlink_created = False
        except OSError as exc:
            if not _is_symlink_unavailable_error(exc):
                raise
            directory_symlink_created = False

        if not directory_symlink_created:
            skip(
                "T36 directory symlink is rejected as a governed root",
                "symlink creation unavailable on this platform",
            )
        else:
            (root / "00-governance" / "document-scope-registry.yaml").write_text(
                registry_text(ENFORCED_ROOTS + ["15-linked"]),
                encoding="utf-8",
            )
            errors = gate.check_scope_registry(root)
            record(
                "T36 directory symlink is rejected as a governed root",
                any("symbolic link" in e or "symlink" in e for e in errors),
                f"  got {errors}",
            )

        if not directory_symlink_created:
            skip(
                "T37 governed_files does not descend into a symlinked root",
                "symlink creation unavailable on this platform",
            )
        else:
            scanned = {p.name for p in gate.governed_files(root)}
            record(
                "T37 governed_files does not descend into a symlinked root",
                "leaked.md" not in scanned,
                f"  scanned {sorted(scanned)}",
            )

    # R1-01: a governed FILE that is a symlink.
    # Every declared target must be linked before the assertion is meaningful.
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as outside:
        root = _repo(tmp)
        victim = Path(outside) / "gaps.md"
        victim.write_text(doc(BASE), encoding="utf-8")

        file_symlinks_created = True
        for rel in gate.GOVERNED_FILES:
            target = root / rel
            target.unlink()
            try:
                target.symlink_to(victim)
            except NotImplementedError:
                file_symlinks_created = False
                break
            except OSError as exc:
                if not _is_symlink_unavailable_error(exc):
                    raise
                file_symlinks_created = False
                break

        if not file_symlinks_created:
            skip(
                "T41 symlinked governed file is rejected",
                "symlink creation unavailable on this platform",
            )
        else:
            errors = gate.check_scope_registry(root)
            record(
                "T41 symlinked governed file is rejected",
                any(
                    "not a regular file inside the repository" in e
                    for e in errors
                ),
                f"  got {errors}",
            )

    # R1-01b: the file is regular, but its PARENT is a link out of the repo.
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as outside:
        root = _repo(tmp)
        victim_dir = Path(outside) / "governance"
        victim_dir.mkdir()
        (victim_dir / "documentation-gaps.md").write_text(
            doc(BASE), encoding="utf-8"
        )
        parent = root / "docs" / "governance"
        import shutil
        shutil.rmtree(parent)

        parent_symlink_created = True
        try:
            parent.symlink_to(victim_dir, target_is_directory=True)
        except NotImplementedError:
            parent_symlink_created = False
        except OSError as exc:
            if not _is_symlink_unavailable_error(exc):
                raise
            parent_symlink_created = False

        if not parent_symlink_created:
            skip(
                "T42 governed file reached through a symlinked parent is rejected",
                "symlink creation unavailable on this platform",
            )
        else:
            errors = gate.check_scope_registry(root)
            record(
                "T42 governed file reached through a symlinked parent is rejected",
                any(
                    "not a regular file inside the repository" in e
                    for e in errors
                ),
                f"  got {errors}",
            )

    # R1-02: a hidden top-level directory.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        hidden = root / ".new-architecture"
        hidden.mkdir()
        (hidden / "design.md").write_text(doc(BASE), encoding="utf-8")
        errors = gate.check_scope_registry(root)
        record(
            "T43 hidden top-level directory must be accounted for",
            any(".new-architecture" in e for e in errors),
            f"  got {errors}",
        )

    # .git is the one structural exception.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / ".git").mkdir()
        errors = gate.check_scope_registry(root)
        record(
            "T44 .git is structurally exempt from the registry",
            not any(".git" in e for e in errors),
            f"  got {errors}",
        )

    # Backlog must be a number, not a sentence.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "00-governance" / "document-scope-registry.yaml").write_text(
            registry_text(ENFORCED_ROOTS, backlog={"docs": 99}),
            encoding="utf-8",
        )
        errors = gate.check_scope_registry(root)
        record(
            "T45 backlog count disagreeing with the disk is an error",
            any("declares 99 documents" in e for e in errors),
            f"  got {errors}",
        )

    # And it must be a count, not free text.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "00-governance" / "document-scope-registry.yaml").write_text(
            registry_text(ENFORCED_ROOTS, backlog={"docs": "many"}),
            encoding="utf-8",
        )
        errors = gate.check_scope_registry(root)
        record(
            "T46 backlog count that is not an integer is an error",
            any("non-negative integer" in e for e in errors),
            f"  got {errors}",
        )

    # A backlog directory is scanned.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        scanned = {p.name for p in gate.governed_files(root)}
        record(
            "T47 backlog documents are actually scanned",
            "backlog.md" in scanned,
            f"  scanned {sorted(scanned)}",
        )


def run_scan_boundary() -> None:
    """T49-T53: the scan and the count must be one walk with one rule.

    The tenth review found that they were two walks. A symlinked backlog root
    was skipped by the counter, so the declared count was compared to nothing,
    and skipped by the scanner too, so the run reported zero governed documents
    and exit 0. Both symptoms came from one cause: two traversals that were
    allowed to disagree. These cases pin the single-walk contract.

    Each asserts the *diagnostic*, not merely the exit code. A gate that fails
    for an unrelated reason satisfies "exit 1" while proving nothing.
    """
    print("scan boundary")
    import check_document_management as gate

    def run(root):
        proc = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR
                                 / "check_document_management.py"),
             "--root", str(root)],
            capture_output=True, text=True,
        )
        return proc.returncode, proc.stdout + proc.stderr

    # T49: a backlog root that is itself a symlink is refused by name.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        outside = Path(tmp) / "outside-docs-t49"
        outside.mkdir(exist_ok=True)
        for i in range(3):
            (outside / f"f{i}.md").write_text("# x\n", encoding="utf-8")
        shutil.rmtree(root / "docs")
        if _create_symlink_or_skip(
            "T49 symlinked backlog root is named in the diagnostic",
            root / "docs",
            outside,
            target_is_directory=True,
        ):
            code, out = run(root)
            record("T49 symlinked backlog root is named in the diagnostic",
                   code != 0 and "docs is a symbolic link" in out,
                   f"  exit {code}, output {out[:200]}")

    # T50: a symlinked directory inside a backlog root is reported by path.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        outside = Path(tmp) / "outside-sub-t50"
        outside.mkdir(exist_ok=True)
        (outside / "external.md").write_text("# ext\n", encoding="utf-8")
        if _create_symlink_or_skip(
            "T50 symlinked directory inside a backlog root is reported",
            root / "docs" / "linked",
            outside,
            target_is_directory=True,
        ):
            code, out = run(root)
            record("T50 symlinked directory inside a backlog root is reported",
                   code != 0 and "docs/linked is a symbolic link" in out,
                   f"  exit {code}, output {out[:200]}")

    # T51: a symlinked .md inside a backlog root is reported by path.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        outside = Path(tmp) / "outside-file-t51.md"
        outside.write_text("# ext\n", encoding="utf-8")
        if _create_symlink_or_skip(
            "T51 symlinked markdown file inside a backlog root is reported",
            root / "docs" / "linked.md",
            outside,
        ):
            code, out = run(root)
            record("T51 symlinked markdown file inside a backlog root is reported",
                   code != 0 and "docs/linked.md is a symbolic link" in out,
                   f"  exit {code}, output {out[:200]}")

    # T51b: a bilingual mirror directory that is a symlink is refused by name.
    #
    # `is_dir()` follows links, so a symlinked mirror looked present while the
    # scanner refused to descend into it: the registry asserted the mirror
    # existed and the run classified nothing from it. Both halves are asserted
    # -- `docs/en` is the link, `docs/zh-CN` is a real directory -- because if
    # the second mirror were also absent the "is missing" diagnostic would fire
    # in the same message and this case would pass for the wrong reason.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        outside = Path(tmp) / "outside-mirror-t51b"
        outside.mkdir()
        (outside / "leaked.md").write_text(doc(BASE), encoding="utf-8")
        shutil.rmtree(root / "docs" / "en")
        if _create_symlink_or_skip(
            "T51b symlinked bilingual mirror directory is refused by name",
            root / "docs" / "en",
            outside,
            target_is_directory=True,
        ):
            (root / "docs" / "zh-CN").mkdir(parents=True, exist_ok=True)
            code, out = run(root)
            record("T51b symlinked bilingual mirror directory is refused by name",
                   code != 0
                   and "bilingual mirror directory docs/en is a symbolic link" in out
                   and "a mirror must be real content of this repository" in out
                   and "bilingual mirror directory docs/en is missing" not in out,
                   f"  exit {code}, output {out[:240]}")

    # T52: the counter and the scanner see the same files.
    #
    # This is the property the two-walk version violated, stated as an equality
    # so a future split fails here rather than in production.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        for i in range(4):
            (root / "docs" / f"extra{i}.md").write_text("# x\n", encoding="utf-8")
        counts, problems = gate.backlog_counts(root)
        skip = gate.governed_prefixes()
        scanned, _ = gate.scan_root(root, "docs", skip)
        record("T52 backlog count equals the number of files the scan returns",
               counts.get("docs") == len(scanned) and not problems,
               f"  count {counts.get('docs')} vs scanned {len(scanned)}, "
               f"problems {problems}")

    # T53: a stale count is an error, not a sentence.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        reg = root / "00-governance" / "document-scope-registry.yaml"
        text = reg.read_text(encoding="utf-8")
        reg.write_text(text.replace("    documents: 1", "    documents: 9"), encoding="utf-8")
        code, out = run(root)
        record("T53 a declared backlog count that disagrees with disk fails",
               code != 0 and "declares 9 documents" in out,
               f"  exit {code}, output {out[:200]}")
