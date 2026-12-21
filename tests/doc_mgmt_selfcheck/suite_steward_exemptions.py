"""Steward assignment/ratchet, normative census, security README, symlink self-check, and evidence exemptions."""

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
from .suite_fault_emissions import _gate_lines, run_unbound_emissions
from .suite_golden_boundaries import run_scan_boundary, run_symlink_boundary
from .suite_scan_schema_meta import run_unified_scan


def run_steward_baseline_ratchet() -> None:
    """DM-15b: a changed census cannot leave the committed missing list stale."""
    committed_baseline = (
        REPO_ROOT
        / "14-ai-development/reports/steward-adoption-baseline.json"
    )
    committed_payload = json.loads(
        committed_baseline.read_text(encoding="utf-8")
    )
    record(
        "DM-15b committed baseline contains only pin and missing",
        set(committed_payload) == {"pin", "missing"},
        f"  keys: {sorted(committed_payload)!r}",
    )

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        record("DM-15b absent baseline is bootstrap-safe",
               steward_baseline_errors(root, ["a.md"]) == [])
        baseline = root / "14-ai-development/reports/steward-adoption-baseline.json"
        baseline.parent.mkdir(parents=True)
        baseline.write_text(
            '{"pin":"base","governed":9999,"classified":9999,'
            '"present":9999,"normative_status":{"Informative":9999,'
            '"Normative":9999},"missing":["a.md"]}',
            encoding="utf-8",
        )
        record("DM-15b matching baseline passes",
               steward_baseline_errors(root, ["a.md"]) == [])
        record(
            "DM-15b arbitrary derived census counts are not gate inputs",
            steward_baseline_errors(root, ["a.md"]) == [],
        )
        record("DM-15b baseline not synchronized after reduction fails",
               bool(steward_baseline_errors(root, [])))
        record("DM-15b new missing path fails",
               bool(steward_baseline_errors(root, ["a.md", "b.md"])))

    # A census written at an older commit must still be compared. The pin
    # equality test this replaces returned no error whenever `pin != HEAD^1`,
    # so a drifted census was accepted at every commit except the one that
    # wrote it (issue #266 AC3: recorded 566, measured 529, no error).
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "pinned"
        root.mkdir()
        _git(root, "init", "-q")
        _git(root, "config", "user.email", "gate@example.invalid")
        _git(root, "config", "user.name", "gate")
        (root / "seed.txt").write_text("one\n", encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "one")
        first = _git(root, "rev-parse", "HEAD")
        (root / "seed.txt").write_text("two\n", encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "two")
        # A third commit so the recorded pin is not HEAD^1: with two commits
        # the pin would equal HEAD^1 and the removed escape hatch would have
        # fired anyway, making this case unable to detect the defect.
        (root / "seed.txt").write_text("three\n", encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "three")
        baseline = root / "14-ai-development/reports/steward-adoption-baseline.json"
        baseline.parent.mkdir(parents=True)
        baseline.write_text(
            '{"pin":"%s","governed":1,"classified":1,"present":0,"missing":["a.md"]}'
            % first,
            encoding="utf-8",
        )
        record("DM-15b a census pinned to an older commit is still compared",
               bool(steward_baseline_errors(root, [])))
        record("DM-15b an older-pin census that matches still passes",
               steward_baseline_errors(root, ["a.md"]) == [])


def run_normative_status_census() -> None:
    """`--list-missing --json` emits the AC2 coverage split (issue #266)."""
    print("normative status census")
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        lines = _gate_lines(root, "--list-missing", "--json")
        payload = next(
            (json.loads(line) for line in lines if line.startswith("{")), None
        )
        record("census is valid JSON", payload is not None, f"  output: {lines!r}")
        if payload is None:
            return
        counts = payload.get("normative_status")
        record(
            "census reports the normative/informative split",
            isinstance(counts, dict) and set(counts) == {"Normative", "Informative"},
            f"  normative_status: {counts!r}",
        )
        record(
            "census split sums to the classified count",
            isinstance(counts, dict) and sum(counts.values()) == payload["classified"],
            f"  split={counts!r} classified={payload.get('classified')!r}",
        )
        record(
            "census keeps the steward keys the workflow consumes",
            {"pin", "governed", "classified", "present", "missing"} <= set(payload),
            f"  keys: {sorted(payload)!r}",
        )


def run_steward_assignment() -> None:
    """DM-15: newly added governed documents need a steward; legacy files remain
    an adoption baseline and are not retroactively blocked.
    """
    print("steward assignment")
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        _git(root, "init", "-q")
        _git(root, "config", "user.email", "gate@example.invalid")
        _git(root, "config", "user.name", "gate")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "seed")
        base = _git(root, "rev-parse", "HEAD")
        missing = root / "00-governance" / "new-without-steward.md"
        missing.write_text(doc(BASE), encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "add document without steward")
        expect_gate(
            "DM-15 new document without steward fails",
            root, 1, "--require-changed", base,
            msg="00-governance/new-without-steward.md: DM-15",
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        _git(root, "init", "-q")
        _git(root, "config", "user.email", "gate@example.invalid")
        _git(root, "config", "user.name", "gate")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "seed")
        base = _git(root, "rev-parse", "HEAD")
        valid = root / "00-governance" / "new-with-steward.md"
        valid.write_text(
            doc('  steward: "Architecture Governance"\n' + BASE.strip("\n")),
            encoding="utf-8",
        )
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "add document with steward")
        expect_gate(
            "DM-15 new document with steward passes",
            root, 0, "--require-changed", base,
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        _git(root, "init", "-q")
        _git(root, "config", "user.email", "gate@example.invalid")
        _git(root, "config", "user.name", "gate")
        legacy = root / "00-governance" / "legacy.md"
        legacy.write_text(doc(BASE), encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "seed legacy")
        base = _git(root, "rev-parse", "HEAD")
        legacy.write_text(doc(BASE + "\n# revised prose"), encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "modify legacy")
        expect_gate(
            "DM-15 modified legacy document without steward fails",
            root, 1, "--require-changed", base,
            msg="00-governance/legacy.md: DM-15",
        )



def run_m02_optional_approval_identity_fields() -> None:
    """M-02: The gate validates `decision_status`; for `Approved` it requires
    `approved_version`, `approval_scope` and `approval_applicability`, and DM-10
    binds the body hash to `approved_version`. It does not require `approver` or
    `decision_date` to be present, and does not verify that any approval exists.

    This feature test pins the negative boundary: optional identity/date fields
    may be absent without turning a structurally valid Draft document into an
    error. It does not assert that a policy-required approval has occurred.
    """
    with_fields = BASE.replace(
        "decision_status: Draft",
        'decision_status: Draft\n      approver: "reviewer@example.invalid"\n'
        '      decision_date: "2026-11-27"',
    )
    without_fields = with_fields.replace(
        '      approver: "reviewer@example.invalid"\n', ""
    ).replace('      decision_date: "2026-11-27"\n', "")
    errors, _ = check_document(FILE, doc(without_fields))
    record(
        "M-02 does not require approver or decision_date",
        not errors,
        f"  unexpected: {errors}",
    )


_C22_DOWNGRADED_SECURITY_DOCS: frozenset[str] = frozenset({
    "global-forget-target-inventory-and-completion-evidence.md",
    "forget-retention-backup-and-erasure-policy.md",
    "principal-actor-and-authorization-contract.md",
    "scope-and-revocation-policy.md",
    "security-and-identity-overview.md",
})


def _security_readme_decision_status_allowed(name: str, decision_status: object) -> bool:
    if decision_status == "Approved":
        return True
    return decision_status == "Under-Review" and name in _C22_DOWNGRADED_SECURITY_DOCS


def run_security_readme_canonical_status() -> None:
    """The security-governance guide must describe the five files by their
    authoritative `canonical_status: Canonical` frontmatter, not Candidate.

    The README is navigation, not the normative source; Informative/Draft and
    the non-approval/non-conformance disclaimer remain explicit.
    """
    root = REPO_ROOT
    names = (
        "global-forget-target-inventory-and-completion-evidence.md",
        "forget-retention-backup-and-erasure-policy.md",
        "principal-actor-and-authorization-contract.md",
        "scope-and-revocation-policy.md",
        "security-and-identity-overview.md",
    )
    readme_paths = (
        root / "09-security-governance" / "README.md",
        root / "docs/en/09-security-governance/README.md",
        root / "docs/zh-CN/09-security-governance/README.md",
    )
    readmes = [path.read_text(encoding="utf-8") for path in readme_paths]
    readme = readmes[0]
    obsolete = ("remain **Candidate / Informative**", "remain Candidate / Informative",
                "五份文档均保持 Candidate / Informative")
    declaration = (
        "Each of the five documents declares `canonical_status: Canonical` in its own frontmatter. "
        "That field is authoritative; this README is a guide, not a normative source."
    )
    disclaimers = (
        "does not ratify Phase 3.x decisions",
        "establish implementation/conformance evidence",
    )
    statuses_ok = True
    details: list[str] = []
    for name in names:
        path = root / "09-security-governance" / name
        metadata = read_metadata(path.read_text(encoding="utf-8"))
        authority = (metadata or {}).get("authority", {})
        approval = (metadata or {}).get("lifecycle", {}).get("approval", {})
        if (authority.get("canonical_status") != "Canonical"
                or authority.get("normative_status") != "Normative"
                or not _security_readme_decision_status_allowed(name, approval.get("decision_status"))
                or approval.get("approved_version") is None):
            statuses_ok = False
            details.append(name)
    ok = (
        all(not phrase in text for text in readmes for phrase in obsolete)
        and declaration in readme
        and all(item in readme for item in disclaimers)
        and statuses_ok
    )
    record(
        "09-security-governance README matches five Canonical frontmatters",
        ok,
        f"  stale wording/status mismatch: {details}; declaration/disclaimer missing",
    )
    allowlist_ok = (
        not _security_readme_decision_status_allowed("non-allowlisted-security-doc.md", "Under-Review")
        and _security_readme_decision_status_allowed("non-allowlisted-security-doc.md", "Approved")
        and _security_readme_decision_status_allowed("scope-and-revocation-policy.md", "Under-Review")
        and not _security_readme_decision_status_allowed("scope-and-revocation-policy.md", "Draft")
    )
    record(
        "09-security-governance Under-Review allowlist is scoped strictly to C22-downgraded docs",
        allowlist_ok,
        "  Under-Review allowlist must reject non-allowlisted docs and non-Approved/Under-Review statuses",
    )


def run_symlink_unavailable_self_check() -> None:
    """T129: unavailable symlink creation skips only dependent cases.

    The sixteen cases that need a symlink are expected to land in SKIPPED and
    in no other record. The cases that share those functions but do not need a
    symlink must still execute: a skip that aborts its function erases them,
    and that erasure is what an exit code cannot show.
    """
    from unittest.mock import patch

    print("symlink-unavailable self-check")

    expected_skips = [
        "T36 directory symlink is rejected as a governed root",
        "T37 governed_files does not descend into a symlinked root",
        "T41 symlinked governed file is rejected",
        "T42 governed file reached through a symlinked parent is rejected",
        "T49 symlinked backlog root is named in the diagnostic",
        "T50 symlinked directory inside a backlog root is reported",
        "T51 symlinked markdown file inside a backlog root is reported",
        "T51b symlinked bilingual mirror directory is refused by name",
        "T58 symlinked subdirectory in a normative root is reported",
        "T59 top-level symlink is reported and does not satisfy the registry",
        "T60 declared directory that is only a symlink is reported",
        "T128 DM-14 a symlinked mirror directory is named",
    ]
    independent = [
        "T43 hidden top-level directory must be accounted for",
        "T44 .git is structurally exempt from the registry",
        "T45 backlog count disagreeing with the disk is an error",
        "T46 backlog count that is not an integer is an error",
        "T47 backlog documents are actually scanned",
        "T52 backlog count equals the number of files the scan returns",
        "T61 a same-named key elsewhere is not reported as the forbidden path",
    ]

    result_start = len(RESULTS)
    skipped_start = len(SKIPPED)
    unexpected_start = len(UNEXPECTED_SKIPS)
    names_before = dict(RESULTS_BY_NAME)

    ok = False
    try:
        with redirect_stdout(io.StringIO()):
            with patch.object(
                Path, "symlink_to",
                side_effect=OSError(1314, "symlink creation unavailable"),
            ):
                run_symlink_boundary()
                run_scan_boundary()
                run_unified_scan()
                run_unbound_emissions()

        new_results = RESULTS[result_start:]
        new_skips = SKIPPED[skipped_start:]
        new_unexpected = UNEXPECTED_SKIPS[unexpected_start:]
        result_names = set(RESULTS_BY_NAME) - set(names_before)
        ok = (
            new_skips == expected_skips
            and len(new_results) > 0
            and not new_unexpected
            and not (set(expected_skips) & result_names)
            and all(RESULTS_BY_NAME.get(name) is True for name in independent)
        )
        detail = (
            f"  skips={new_skips}; unexpected={new_unexpected}; "
            f"dependent_results={sorted(set(expected_skips) & result_names)}; "
            f"missing_dependent={sorted(set(expected_skips) - set(new_skips))}; "
            f"independent={[RESULTS_BY_NAME.get(name) for name in independent]}"
        )
    except Exception as exc:  # noqa: BLE001 - a raised check is a failed check
        detail = f"  self-check raised {type(exc).__name__}: {exc}"
    finally:
        del RESULTS[result_start:]
        del SKIPPED[skipped_start:]
        del UNEXPECTED_SKIPS[unexpected_start:]
        RESULTS_BY_NAME.clear()
        RESULTS_BY_NAME.update(names_before)

    record(
        "T129 symlink-unavailable cases skip without erasing independent cases",
        ok,
        detail,
    )


def run_evidence_exemptions() -> None:
    """Immutable prompt snapshots: DM-01/DM-02/DM-15 waived, nothing else.

    Owner adjudication recorded in GAP-27 sections 5-6. Every case here is one
    way the mechanism would be wrong if it were built carelessly:

      * E1 the registered case works on the bytes that were actually executed;
      * E2 it does not leak to ordinary documents (the GAP-24 failure);
      * E3-E5 an entry that cannot be honoured is an error, not a no-op;
      * E6 the waiver is a rule *code* set, so DM-03 still fires;
      * E7 an unknown key is refused rather than ignored.
    """
    print("immutable prompt evidence exemptions")
    governed = ENFORCED_ROOTS
    prompt_rel = "14-ai-development/work-items/AID-2026-707/prompt-v1.md"
    snapshot = "# TASK 707\n\nsecond repair: the module duplicates a type main already has\n"

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        prompt_snapshot(root, prompt_rel, snapshot)
        (root / "00-governance" / "document-scope-registry.yaml").write_text(
            registry_text(governed, evidence=evidence_yaml(prompt_rel)),
            encoding="utf-8",
        )
        lines = _gate_lines(root, "--strict")
        code = run_gate(root, "--strict")
        record(
            "E1 a registered snapshot with its original bytes passes --strict",
            code == 0,
            f"  gate returned {code}; {[l for l in lines if prompt_rel in l][:3]}",
        )
        record(
            "E1 the exemption is reported by path, not silently skipped",
            any("EVIDENCE-METADATA-EXEMPTIONS: active=1" in line for line in lines)
            and any(line.strip() == f"evidence-exempt: {prompt_rel}" for line in lines),
            f"  got {[l for l in lines if 'EVIDENCE-METADATA' in l]}",
        )
        record(
            "E1 the snapshot stays inside the governed set and the accounting identity",
            any(line.startswith("GOV-DOC-002:") and "3 governed documents" in line
                for line in lines),
            f"  got {[l for l in lines if l.startswith('GOV-DOC-002')]}",
        )

    # The exemption must not become a directory rule. An ordinary work-item
    # document that lost its metadata is still a DM-01.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        prompt_snapshot(root, prompt_rel, snapshot)
        ordinary = "14-ai-development/work-items/AID-2026-999/design.md"
        (root / ordinary).parent.mkdir(parents=True, exist_ok=True)
        (root / ordinary).write_text("# Design\n", encoding="utf-8")
        (root / "00-governance" / "document-scope-registry.yaml").write_text(
            registry_text(governed, evidence=evidence_yaml(prompt_rel)),
            encoding="utf-8",
        )
        lines = _gate_lines(root, "--strict")
        record(
            "E2 an ordinary document beside an exempt snapshot still owes DM-01",
            any("DM-01 missing document_metadata block: " + ordinary in line
                for line in lines),
            f"  got {[l for l in lines if 'DM-01 missing' in l][:3]}",
        )
        record(
            "E2 the exempt snapshot itself raises no DM-01",
            not any("DM-01 missing document_metadata block: " + prompt_rel in line
                    for line in lines),
            f"  got {[l for l in lines if prompt_rel in l][:3]}",
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        ghost = "14-ai-development/work-items/AID-2026-000/prompt-v1.md"
        (root / "00-governance" / "document-scope-registry.yaml").write_text(
            registry_text(governed, evidence=evidence_yaml(ghost)), encoding="utf-8"
        )
        errors = _gate_lines(root)
        record(
            "E3 an entry for a file that does not exist is an error",
            any("is not a regular file inside the repository" in line for line in errors),
            f"  got {[l for l in errors if 'evidence_exemptions' in l][:2]}",
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        prompt_snapshot(root, prompt_rel, snapshot, prompt_sha256='""')
        (root / "00-governance" / "document-scope-registry.yaml").write_text(
            registry_text(governed, evidence=evidence_yaml(prompt_rel)),
            encoding="utf-8",
        )
        errors = _gate_lines(root)
        record(
            "E4 a snapshot whose manifest declares no digest is not exempt",
            any("has no valid prompt_sha256" in line for line in errors),
            f"  got {[l for l in errors if 'evidence_exemptions' in l][:2]}",
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        prompt_snapshot(root, prompt_rel, snapshot)
        broad = "14-ai-development/work-items/*/prompt-v*.md"
        (root / "00-governance" / "document-scope-registry.yaml").write_text(
            registry_text(governed, evidence=evidence_yaml(broad)), encoding="utf-8"
        )
        errors = _gate_lines(root)
        record(
            "E5 a glob or prefix entry is refused: one entry, one exact file",
            any("must name a prompt-v<N>.md snapshot" in line for line in errors),
            f"  got {[l for l in errors if 'evidence_exemptions' in l][:2]}",
        )

    # A snapshot may carry a metadata block (822's does: it was executed that
    # way). The waiver is a rule-code set, so a rule the registry did not name
    # must still fail -- otherwise "exempt" would mean "unchecked".
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        stamped = doc(BASE.replace("role: design-specification", "role: prompt-snapshot")
                      .replace("decision_status: Draft", "decision_status: Approved"))
        prompt_snapshot(root, prompt_rel, stamped)
        (root / "00-governance" / "document-scope-registry.yaml").write_text(
            registry_text(governed, evidence=evidence_yaml(prompt_rel)),
            encoding="utf-8",
        )
        lines = _gate_lines(root)
        record(
            "E6 a snapshot carrying metadata raises no DM-02 role error",
            not any("DM-02 role" in line for line in lines),
            f"  got {[l for l in lines if 'DM-02' in l][:3]}",
        )
        record(
            "E6 a rule the registry did not name still fires (DM-03)",
            any("DM-03" in line for line in lines),
            f"  got {[l for l in lines if 'DM-03' in l][:2]}",
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        prompt_snapshot(root, prompt_rel, snapshot)
        (root / "00-governance" / "document-scope-registry.yaml").write_text(
            registry_text(
                governed,
                evidence=evidence_yaml(prompt_rel, extra_key="all_rules"),
            ),
            encoding="utf-8",
        )
        errors = _gate_lines(root)
        record(
            "E7 an unknown entry key is refused, not ignored",
            any("declares unknown key(s) ['all_rules']" in line for line in errors),
            f"  got {[l for l in errors if 'evidence_exemptions' in l][:2]}",
        )
