"""DM-14 historical-archive predicates P1-P9 and schema kind contract self-checks."""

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

def _historical_archive_fixture(gate) -> dict:
    return {
        "baseline": {
            "predicate": "historical-archive",
            "version": "1",
        },
        "include": list(gate.HISTORICAL_ARCHIVE_INCLUDE),
        "exclude": [],
        "reason": "Immutable historical records; their body records events.",
        "reason_zh": "不可变历史记录；正文记录发生过的事实。",
    }


def _seed_archive_git(root: Path) -> str:
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "gate@example.invalid")
    _git(root, "config", "user.name", "gate")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "seed historical archive fixture")
    return _git(root, "rev-parse", "HEAD")


def run_historical_archive_p1() -> None:
    """DM14-P1: a new work-item is admitted by the validated predicate."""
    print("historical-archive predicate P1")
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        import check_document_management as gate

        scopes = {
            "historical-archive": _historical_archive_fixture(gate),
        }
        (root / "00-governance" / "document-scope-registry.yaml").write_text(
            registry_text(ENFORCED_ROOTS, scopes=scopes),
            encoding="utf-8",
        )
        base = _seed_archive_git(root)

        new_dir = root / "14-ai-development/work-items/AID-NEW"
        new_dir.mkdir(parents=True)
        new_file = new_dir / "evidence.md"
        new_file.write_text("# Historical evidence\n", encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "add historical work-item evidence")

        code, output = capture_gate(
            root, "--require-changed", base
        )
        ok = (
            code == 0
            and "DM-01 missing" not in output
            and "DM-14" not in output
        )
        record(
            "DM14-P1 new work-item passes the complete incremental gate",
            ok,
            f"  exit: {code}\n  output:\n{output}",
        )


def run_historical_archive_p2() -> None:
    """DM14-P2: archive content stays frozen; full-tree runs say unverified."""
    print("historical-archive predicate P2")
    import check_document_management as gate

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        scopes = {
            "historical-archive": _historical_archive_fixture(gate),
        }
        (root / "00-governance" / "document-scope-registry.yaml").write_text(
            registry_text(ENFORCED_ROOTS, scopes=scopes),
            encoding="utf-8",
        )

        target = root / "14-ai-development/work-items/AID-FROZEN/evidence.md"
        target.parent.mkdir(parents=True)
        target.write_text("# Original evidence\n", encoding="utf-8")
        base = _seed_archive_git(root)

        target.write_text(
            "# Original evidence\nModified historical content\n",
            encoding="utf-8",
        )
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "modify frozen evidence")

        frozen_errors = gate.historical_archive_change_errors(root, base)
        frozen_ok = any(
            "DM-14 historical-archive content is frozen" in error
            and "AID-FROZEN/evidence.md" in error
            for error in frozen_errors
        )
        record(
            "DM14-P2 modifying frozen historical evidence remains rejected",
            frozen_ok,
            f"  errors: {frozen_errors}",
        )

        _code, full_tree_output = capture_gate(root)
        state_ok = (
            "historical-archive content freeze: "
            "NOT VERIFIED (full-tree run; no incremental Git diff base)"
            in full_tree_output
        )
        record(
            "DM14-P2 full-tree run explicitly does not claim freeze verification",
            state_ok,
            f"  output:\n{full_tree_output}",
        )

        # Adversarial status-retirement cases keep the historical-archive
        # metadata parser fail-closed. The metadata-only success case is covered
        # by run_dm14_metadata_only_repair; the baseline body-freeze case is above.
        classified = root / "04-memory-compiler/phase-3.6-test.md"
        classified.parent.mkdir(parents=True, exist_ok=True)
        classified_text = (
            "---\ndocument_metadata:\n  steward: \"Architecture Governance\"\n  domain: memory-compiler\n"
            "  role: design-specification\n  lifecycle:\n    approval:\n      decision_status: Approved\n"
            "      approver: \"Architecture Governance\"\n      decision_date: \"2026-12-01\"\n"
            "      approved_version:\n        scheme: content-hash\n        value: \"sha256:0000000000000000000000000000000000000000000000000000000000000000\"\n"
            "      approval_scope:\n        type: Full-document\n      approval_applicability: Not-Applicable-To-Current-Version\n"
            "    evidence_verification:\n      verification_status: Unverified\n    usage_status: Active\n"
            "    modification_status: Pending-Reapproval\n  authority:\n    canonical_status: Non-Canonical\n"
            "    canonical_conflict_status: None\n    normative_status: Informative\n---\n# Frozen body\n"
        )
        classified.write_text(classified_text, encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "add classified phase doc")
        base_classified = _git(root, "rev-parse", "HEAD")

        def _commit_and_errors(base: str, msg: str) -> list[str]:
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", msg)
            return gate.historical_archive_change_errors(root, base)

        def _assert_frozen(label: str, filename: str, errors: list[str]) -> None:
            record(
                label,
                any(filename in e and "DM-14 historical-archive content is frozen" in e for e in errors),
                f"  errors: {errors}",
            )

        def _check_classified_mutation(label: str, new_text: str, msg: str) -> None:
            _git(root, "reset", "--hard", base_classified)
            classified.write_text(new_text, encoding="utf-8")
            _assert_frozen(label, "phase-3.6-test.md", _commit_and_errors(base_classified, msg))

        for label, mutated_text, msg in (
            (
                "DM14-P2b status retirement with trailing frontmatter key is rejected",
                classified_text.replace("decision_status: Approved\n", "decision_status: Under-Review\n      forged_trailing_key: true\n", 1),
                "retire status and append frontmatter key",
            ),
            (
                "DM14-P2b decision_status inline comment injection is rejected",
                classified_text.replace("decision_status: Approved", "decision_status: Under-Review  # forged inline comment", 1),
                "retire status with inline comment",
            ),
            (
                "DM14-P2b inconsistent indentation on decision_status retirement is rejected",
                classified_text.replace("      decision_status: Approved", "       decision_status: Under-Review", 1),
                "retire status with inconsistent indentation",
            ),
            (
                "DM14-P2b uncontrolled frontmatter prefix injection is rejected",
                classified_text.replace("---\ndocument_metadata:", "---\ninjected_note: forged\ndocument_metadata:", 1),
                "inject uncontrolled frontmatter prefix",
            ),
            (
                "DM14-P2b malformed frontmatter on classified archive fails closed",
                "---\ndocument_metadata:\n  broken line without colon\n---\n# Frozen body\n",
                "corrupt frontmatter",
            ),
            (
                "DM14-P2b partial/incomplete metadata on classified archive fails closed",
                "---\ndocument_metadata:\n  domain: memory-compiler\n  role: design-specification\n---\n# Frozen body\n",
                "partial metadata on archive",
            ),
            (
                "DM14-P2b comment injection inside metadata block is rejected",
                classified_text.replace("decision_status: Approved", "decision_status: Under-Review\n      # forged comment"),
                "inject comment during retirement",
            ),
            (
                "DM14-P2b non-decision_status metadata mutation is rejected",
                classified_text.replace("normative_status: Informative", "normative_status: Normative"),
                "mutate normative_status",
            ),
        ):
            _check_classified_mutation(label, mutated_text, msg)

        # Working-tree clean retirement must not mask a committed HEAD body mutation.
        _git(root, "reset", "--hard", base_classified)
        valid_retirement = classified_text.replace(
            "decision_status: Approved", "decision_status: Under-Review", 1
        )
        classified.write_text(
            valid_retirement.replace("# Frozen body", "# Tampered body", 1),
            encoding="utf-8",
        )
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "retire status with HEAD body tamper")
        classified.write_text(valid_retirement, encoding="utf-8")
        _assert_frozen(
            "DM14-P2b HEAD body edit cannot be masked by clean working tree",
            "phase-3.6-test.md",
            gate.historical_archive_change_errors(root, base_classified),
        )

        # Inserting metadata into an unclassified historical archive remains rejected.
        _git(root, "reset", "--hard", base_classified)
        unclassified = root / "04-memory-compiler/phase-1-unclassified.md"
        unclassified.write_text("# Raw historical evidence\n", encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "add unclassified archive")
        base_unclassified = _git(root, "rev-parse", "HEAD")
        unclassified.write_text(
            classified_text.replace("decision_status: Approved", "decision_status: Draft"),
            encoding="utf-8",
        )
        _assert_frozen(
            "DM14-P2b inserting metadata into unclassified archive remains rejected",
            "phase-1-unclassified.md",
            _commit_and_errors(base_unclassified, "insert metadata into unclassified archive"),
        )

        # Deleting a classified historical archive must fail closed.
        _git(root, "reset", "--hard", base_classified)
        classified.unlink()
        _assert_frozen(
            "DM14-P2b deleting classified archive remains rejected by freeze",
            "phase-3.6-test.md",
            _commit_and_errors(base_classified, "delete classified archive"),
        )

        # Renaming a classified historical archive must fail closed.
        _git(root, "reset", "--hard", base_classified)
        classified.rename(root / "04-memory-compiler/phase-3.6-test-renamed.md")
        _assert_frozen(
            "DM14-P2b renaming classified archive remains rejected by freeze",
            "phase-3.6-test.md",
            _commit_and_errors(base_classified, "rename classified archive"),
        )

        for label, fname, base_text, head_text in (
            (
                "DM14-P2b invalid enum in merge-base metadata fails closed",
                "phase-3.6-bad-enum.md",
                classified_text.replace("usage_status: Active", "usage_status: InvalidEnum", 1),
                classified_text.replace("decision_status: Approved", "decision_status: Under-Review", 1),
            ),
            (
                "DM14-P2b unknown key in merge-base metadata fails closed",
                "phase-3.6-bad-key.md",
                classified_text.replace("domain: memory-compiler", "domain: memory-compiler\n  forged_key: true", 1),
                classified_text.replace("decision_status: Approved", "decision_status: Under-Review", 1),
            ),
            (
                "DM14-P2b natural-person approval retirement is rejected",
                "phase-3.6-human.md",
                classified_text.replace('approver: "Architecture Governance"', 'approver: "Alice Reviewer"'),
                classified_text.replace('approver: "Architecture Governance"', 'approver: "Alice Reviewer"').replace("decision_status: Approved", "decision_status: Under-Review"),
            ),
        ):
            _git(root, "reset", "--hard", base_classified)
            doc_path = root / f"04-memory-compiler/{fname}"
            doc_path.write_text(base_text, encoding="utf-8")
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", f"add {fname}")
            base_doc = _git(root, "rev-parse", "HEAD")
            doc_path.write_text(head_text, encoding="utf-8")
            _assert_frozen(label, fname, _commit_and_errors(base_doc, f"retire {fname}"))


def run_historical_archive_p3() -> None:
    """DM14-P3: an unsupported predicate version fails closed."""
    print("historical-archive predicate P3")
    import check_document_management as gate

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        scopes = {
            "historical-archive": _historical_archive_fixture(gate),
        }
        scopes["historical-archive"]["baseline"]["version"] = "99"
        (root / "00-governance" / "document-scope-registry.yaml").write_text(
            registry_text(ENFORCED_ROOTS, scopes=scopes),
            encoding="utf-8",
        )

        members, errors = gate.historical_archive_members(root)
        ok = (
            not members
            and any("unsupported predicate version" in error for error in errors)
        )
        record(
            "DM14-P3 unsupported predicate version fails closed",
            ok,
            f"  members: {sorted(members)}\n  errors: {errors}",
        )


def run_historical_archive_p4() -> None:
    """DM14-P4: a version change is a rule change, even with identical members."""
    print("historical-archive predicate P4")
    import check_document_management as gate

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        target = root / "14-ai-development/work-items/AID-VERSION/evidence.md"
        target.parent.mkdir(parents=True)
        target.write_text("# Historical evidence\n", encoding="utf-8")

        targets, _problems = gate.collect_governed(root)
        before_members = {
            path.relative_to(root).as_posix()
            for path in targets
            if path.is_file()
            and gate.historical_archive_path(
                path.relative_to(root).as_posix()
            )
        }

        scopes = {
            "historical-archive": _historical_archive_fixture(gate),
        }
        scopes["historical-archive"]["baseline"]["version"] = "2"
        (root / "00-governance" / "document-scope-registry.yaml").write_text(
            registry_text(ENFORCED_ROOTS, scopes=scopes),
            encoding="utf-8",
        )

        targets_after, _problems_after = gate.collect_governed(root)
        after_members = {
            path.relative_to(root).as_posix()
            for path in targets_after
            if path.is_file()
            and gate.historical_archive_path(
                path.relative_to(root).as_posix()
            )
        }
        members, errors = gate.historical_archive_members(root, targets_after)

        ok = (
            before_members == after_members
            and not members
            and any("unsupported predicate version" in error for error in errors)
        )
        record(
            "DM14-P4 changed version fails even when predicate membership is unchanged",
            ok,
            (
                f"  before: {sorted(before_members)}\n"
                f"  after: {sorted(after_members)}\n"
                f"  returned members: {sorted(members)}\n"
                f"  errors: {errors}"
            ),
        )


def run_historical_archive_p5() -> None:
    """DM14-P5: mismatched include fails and grants no DM-01 exemption."""
    print("historical-archive predicate P5")
    import check_document_management as gate

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        scope = _historical_archive_fixture(gate)
        scope["include"] = list(gate.HISTORICAL_ARCHIVE_INCLUDE) + [
            "not-a-real-scope/**"
        ]
        scopes = {"historical-archive": scope}
        (root / "00-governance" / "document-scope-registry.yaml").write_text(
            registry_text(ENFORCED_ROOTS, scopes=scopes),
            encoding="utf-8",
        )
        base = _seed_archive_git(root)

        new_dir = root / "14-ai-development/work-items/AID-BAD-INCLUDE"
        new_dir.mkdir(parents=True)
        (new_dir / "evidence.md").write_text(
            "# Historical evidence\n", encoding="utf-8"
        )
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "add work-item under invalid archive scope")

        code, output = capture_gate(
            root, "--require-changed", base
        )
        ok = (
            code != 0
            and "DM-14" in output
            and "include differs from predicate" in output
            and "DM-01 missing" in output
            and "AID-BAD-INCLUDE/evidence.md" in output
        )
        record(
            "DM14-P5 invalid include fails and does not exempt DM-01",
            ok,
            f"  exit: {code}\n  output:\n{output}",
        )

# --------------------------------------------------------------------------
# DM-14 and the rendered work-item index (#2681)
# --------------------------------------------------------------------------
#
# The membership relation in scripts/ci/check_repository_hygiene.py requires one
# INDEX.md row per work-item directory; DM-14 used to reject the commit that
# added that row, because `14-ai-development/work-items/**` is historical
# archive and the index lives inside it. The exception is the single rendered
# path, and these are its four boundaries: the rendered edit passes, a manual
# edit is still caught (by the required renderer check), a sibling human
# document is still frozen, and the membership relation is still enforced.

INDEX_REL = "14-ai-development/work-items/INDEX.md"
WORK_ITEMS_REL = "14-ai-development/work-items"

def _work_item_index_fixture(root: Path, aids: list[str]) -> None:
    """A work-items tree whose INDEX.md is the renderer's own output."""
    import render_work_item_index as renderer

    work_items = root / WORK_ITEMS_REL
    work_items.mkdir(parents=True, exist_ok=True)
    for aid in aids:
        aid_dir = work_items / aid
        aid_dir.mkdir(parents=True, exist_ok=True)
        (aid_dir / "manifest.yaml").write_text(
            f'work_item_id: "{aid}"\n'
            f'title: "{aid}"\n'
            'date: "2026-12-01"\n'
            'sponsor: "Architecture Governance"\n'
            'class: "governance"\n'
            'risk: "low"\n'
            'status: "IN_PROGRESS"\n',
            encoding="utf-8",
        )
    first = aids[0]
    (work_items / "INDEX.md").write_text(
        "| Work item | Title |\n| --- | --- |\n"
        f"| [{first}]({first}/manifest.yaml) | {first} |\n",
        encoding="utf-8",
    )
    (work_items / "INDEX.md").write_text(
        renderer.render(root), encoding="utf-8"
    )

def _historical_archive_repo(tmp: str, aids: list[str]) -> Path:
    import check_document_management as gate

    root = _repo(tmp)
    scopes = {"historical-archive": _historical_archive_fixture(gate)}
    (root / "00-governance" / "document-scope-registry.yaml").write_text(
        registry_text(ENFORCED_ROOTS, scopes=scopes),
        encoding="utf-8",
    )
    _work_item_index_fixture(root, aids)
    return root

def _check_index(root: Path) -> tuple[int, str]:
    """Run `render_work_item_index.py --check` with root as the cwd."""
    import render_work_item_index as renderer

    previous = Path.cwd()
    out, err = io.StringIO(), io.StringIO()
    os.chdir(root)
    try:
        with redirect_stdout(out), redirect_stderr(err):
            code = renderer.main(["--check"])
    finally:
        os.chdir(previous)
    return code, out.getvalue() + err.getvalue()

def run_historical_archive_p6() -> None:
    """DM14-P6: a renderer-generated INDEX.md edit is not a DM-14 violation."""
    print("historical-archive predicate P6")
    import check_document_management as gate

    with tempfile.TemporaryDirectory() as tmp:
        root = _historical_archive_repo(tmp, ["AID-2026-001"])
        base = _seed_archive_git(root)

        # The new work-item directory, and exactly the row the renderer derives.
        _work_item_index_fixture(root, ["AID-2026-001", "AID-2026-002"])
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "render one row for a new work item")

        errors = gate.historical_archive_change_errors(root, base)
        index_errors = [error for error in errors if "INDEX.md" in error]
        code, output = capture_gate(root, "--require-changed", base)
        check_code, check_output = _check_index(root)
        ok = (
            not index_errors
            and code == 0
            and "DM-14" not in output
            and check_code == 0
        )
        record(
            "DM14-P6 renderer-generated INDEX.md change passes without DM-14",
            ok,
            (
                f"  dm14 errors: {errors}\n"
                f"  exit: {code}\n  output:\n{output}\n"
                f"  render check exit: {check_code}\n{check_output}"
            ),
        )

def run_historical_archive_p7() -> None:
    """DM14-P7: a hand-edited index row is still refused, by the renderer."""
    print("historical-archive predicate P7")

    with tempfile.TemporaryDirectory() as tmp:
        root = _historical_archive_repo(
            tmp, ["AID-2026-001", "AID-2026-002"]
        )
        index = root / INDEX_REL
        legacy_dir = root / "14-ai-development/work-items/AID-2026-002"
        (legacy_dir / "manifest.yaml").unlink()
        (legacy_dir / "prompt-v1.md").write_text("legacy carrier\n", encoding="utf-8")
        text = index.read_text(encoding="utf-8").replace(
            "AID-2026-002/manifest.yaml", "AID-2026-002/prompt-v1.md"
        )
        index.write_text(text, encoding="utf-8")
        text = index.read_text(encoding="utf-8")
        tampered = text.replace("[AID-2026-002]", "[AID-2026-002-EDITED]")
        edited = tampered != text
        index.write_text(tampered, encoding="utf-8")

        check_code, check_output = _check_index(root)
        import render_work_item_index as renderer

        ok = edited and check_code == 1
        record(
            "DM14-P7 editing a legacy INDEX identity is rejected",
            ok,
            (
                f"  edit applied: {edited}\n"
                f"  render check exit: {check_code}\n{check_output}"
            ),
        )

def run_historical_archive_p8() -> None:
    """DM14-P8: the exception does not spread to the rest of work-items/."""
    print("historical-archive predicate P8")
    import check_document_management as gate

    with tempfile.TemporaryDirectory() as tmp:
        root = _historical_archive_repo(tmp, ["AID-2026-001"])
        human = root / WORK_ITEMS_REL / "GAP-BASELINE-005.md"
        human.write_text("# Gap\n", encoding="utf-8")
        base = _seed_archive_git(root)

        human.write_text("# Gap\nChanged governance prose\n", encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "edit a human work-items document")

        errors = gate.historical_archive_change_errors(root, base)
        ok = any(
            "GAP-BASELINE-005.md" in error
            and "DM-14 historical-archive content is frozen" in error
            for error in errors
        ) and not any("INDEX.md" in error for error in errors)
        record(
            "DM14-P8 sibling human work-items document stays frozen",
            ok,
            f"  errors: {errors}",
        )

def run_historical_archive_p9() -> None:
    """DM14-P9: the index is still the membership side of the relation."""
    print("historical-archive predicate P9")
    sys.path.insert(0, str(SCRIPTS_DIR / "ci"))
    import check_repository_hygiene as hygiene

    with tempfile.TemporaryDirectory() as tmp:
        root = _historical_archive_repo(
            tmp, ["AID-2026-001", "AID-2026-002"]
        )
        _seed_archive_git(root)
        commit = _git(root, "rev-parse", "HEAD")
        paths = set(
            _git(root, "ls-tree", "-r", "--name-only", commit).splitlines()
        )

        out = io.StringIO()
        with redirect_stdout(out):
            intact = hygiene.check_index_membership(root, commit, paths)
        summary = out.getvalue()
        counts_ok = (
            "directories=2 manifest_backed=2 indexed=2 rows_required=0"
            in summary
        )

        # A removed row is a membership violation and renderer drift.
        index = root / INDEX_REL
        text = index.read_text(encoding="utf-8")
        row = "| [AID-2026-002]"
        index.write_text(
            "\n".join(
                line for line in text.splitlines()
                if not line.startswith(row)
            ) + "\n",
            encoding="utf-8",
        )
        # Once the manifest is removed, this historical AID needs its INDEX
        # row to remain registered in the logical union.
        legacy_dir = root / "14-ai-development/work-items/AID-2026-002"
        (legacy_dir / "manifest.yaml").unlink()
        (legacy_dir / "prompt-v1.md").write_text("legacy carrier\n", encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "drop a rendered row")
        broken_commit = _git(root, "rev-parse", "HEAD")
        broken_paths = set(
            _git(root, "ls-tree", "-r", "--name-only", broken_commit)
            .splitlines()
        )
        out = io.StringIO()
        with redirect_stdout(out):
            broken = hygiene.check_index_membership(
                root, broken_commit, broken_paths
            )
        check_code, check_output = _check_index(root)
        ok = (
            not intact
            and counts_ok
            and any("AID-2026-002" in violation for violation in broken)
            and check_code == 1
        )
        record(
            "DM14-P9 index membership and renderer drift both still enforced",
            ok,
            (
                f"  intact violations: {intact}\n  summary: {summary.strip()}\n"
                f"  broken violations: {broken}\n"
                f"  render check exit: {check_code}\n{check_output}"
            ),
        )

def run_kind_contract() -> None:
    """P0-01: the schema's declared kind must be enforced, not merely published.

    Each case below was a reviewer counterexample: the document parsed, no rule
    fired, and the gate reported success while the value's type contradicted
    the schema.
    """
    print("schema kind enforcement")
    import check_document_management as gate

    # null where `mapping` is declared
    null_mapping = doc(
        "  domain: architecture\n"
        "  role: reference\n"
        "  lifecycle:\n"
        "    approval:\n"
        "      decision_status: Draft\n"
        "      approval_scope: null\n"
        "    evidence_verification:\n"
        "      verification_status: Unverified\n"
        "    usage_status: Active\n"
        "    modification_status: Unchanged\n"
        "  authority:\n"
        "    canonical_status: Non-Canonical\n"
        "    canonical_conflict_status: None\n"
        "    normative_status: Informative\n"
    )
    errs, _ = check_document(FILE, null_mapping)
    expect(
        "T27 null where the schema declares mapping is a type error",
        null_mapping,
        msg="DM-01 lifecycle.approval.approval_scope must be mapping, got NoneType",
    )

    # bool inside a sequence of strings
    bool_in_seq = doc(
        "  domain: architecture\n"
        "  role: reference\n"
        "  lifecycle:\n"
        "    approval:\n"
        "      decision_status: Draft\n"
        "      evidence_reference:\n"
        "        - true\n"
        "    evidence_verification:\n"
        "      verification_status: Unverified\n"
        "    usage_status: Active\n"
        "    modification_status: Unchanged\n"
        "  authority:\n"
        "    canonical_status: Non-Canonical\n"
        "    canonical_conflict_status: None\n"
        "    normative_status: Informative\n"
    )
    errs, _ = check_document(FILE, bool_in_seq)
    record(
        "T28 non-string element in a sequence of strings is a type error",
        any("evidence_reference[0] must be string" in e for e in errs),
        f"  got {errs}",
    )

    # null where `string` is declared, on an optional block
    null_string = doc(
        "  domain: architecture\n"
        "  role: reference\n"
        "  lifecycle:\n"
        "    approval:\n"
        "      decision_status: Draft\n"
        "      revocation:\n"
        "        revocation_decision_id: null\n"
        "    evidence_verification:\n"
        "      verification_status: Unverified\n"
        "    usage_status: Active\n"
        "    modification_status: Unchanged\n"
        "  authority:\n"
        "    canonical_status: Non-Canonical\n"
        "    canonical_conflict_status: None\n"
        "    normative_status: Informative\n"
    )
    errs, _ = check_document(FILE, null_string)
    record(
        "T29 null where the schema declares string is a type error",
        any("revocation_decision_id must be string" in e for e in errs),
        f"  got {errs}",
    )

    # The nullable variants must still accept null: closing the hole must not
    # break the documents that legitimately omit an approval version.
    nullable_ok = doc(
        "  domain: architecture\n"
        "  role: reference\n"
        "  lifecycle:\n"
        "    approval:\n"
        "      decision_status: Draft\n"
        "      approved_version: null\n"
        "      revocation: null\n"
        "    evidence_verification:\n"
        "      verification_status: Unverified\n"
        "    usage_status: Active\n"
        "    modification_status: Unchanged\n"
        "  authority:\n"
        "    canonical_status: Non-Canonical\n"
        "    canonical_conflict_status: None\n"
        "    normative_status: Informative\n"
    )
    errs, _ = check_document(FILE, nullable_ok)
    record(
        "T30 nullable kinds still accept null",
        not errs,
        f"  got {errs}",
    )

    # A broken schema must stop the gate, not silently disable type checks.
    record(
        "T31 schema is loaded from the published file",
        gate.schema().get("fields", {}).get("domain", {}).get("kind") == "string",
    )


def run_dm14_metadata_only_repair() -> None:
    """DM14-MR: _is_metadata_only_repair enforces strict whitelist & authoritative immutability."""
    print("DM-14 metadata-only repair whitelist")
    import check_document_management as gate

    rel = f"{WORK_ITEMS_REL}/AID-2026-001/archive-record.md"
    base_body = "\n# Frozen Archive Record\n\nOriginal frozen body line.\n"

    def _render_doc(
        *,
        title: str = "Frozen Archive Record",
        document_id: str = "AID-2026-001-REC",
        decision_status: str = "Under-Review",
        approver: str = "null",
        decision_date: str = "null",
        canonical_status: str = "Non-Canonical",
        steward: str = "Architecture Governance",
        archival_key: str = "archived_reason",
        body: str = base_body,
    ) -> str:
        return (
            "---\n"
            f"title: {title}\n"
            f"document_id: {document_id}\n"
            "document_metadata:\n"
            "  domain: ai-development\n"
            "  role: work-record\n"
            "  lifecycle:\n"
            "    approval:\n"
            f"      decision_status: {decision_status}\n"
            f"      approver: {approver}\n"
            f"      decision_date: {decision_date}\n"
            "    evidence_verification:\n"
            "      verification_status: Unverified\n"
            "      last_verified_date: null\n"
            "      last_verification_note: null\n"
            "    usage_status: Active\n"
            "    modification_status: Unchanged\n"
            "    archival:\n"
            "      archived_date: \"2026-12-01\"\n"
            f"      {archival_key}: \"historical snapshot\"\n"
            "  authority:\n"
            f"    canonical_status: {canonical_status}\n"
            "    canonical_scope: null\n"
            "    canonical_conflict_status: None\n"
            "    normative_status: Informative\n"
            f"  steward: {steward}\n"
            "---\n"
            f"{body}"
        )

    def _eval_case(head_content: str) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            root = _historical_archive_repo(tmp, ["AID-2026-001"])
            target = root / rel
            target.write_text(_render_doc(), encoding="utf-8")
            base = _seed_archive_git(root)
            target.write_text(head_content, encoding="utf-8")
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", "metadata repair candidate")
            return gate.historical_archive_change_errors(root, base)

    # 1. Valid archival key rename repair passes.
    valid_errors = _eval_case(_render_doc(archival_key="archival_reason"))
    record(
        "DM14-MR1 valid archival metadata repair passes",
        valid_errors == [],
        f"  dm14 errors: {valid_errors}",
    )

    # 2. Tampering canonical_status alongside repair is rejected.
    cs_errors = _eval_case(
        _render_doc(archival_key="archival_reason", canonical_status="Candidate")
    )
    record(
        "DM14-MR2 tampering canonical_status alongside repair is rejected",
        any("DM-14 historical-archive content is frozen" in e for e in cs_errors),
        f"  dm14 errors: {cs_errors}",
    )

    # 3. Tampering decision_status alongside repair is rejected.
    ds_errors = _eval_case(
        _render_doc(archival_key="archival_reason", decision_status="Draft")
    )
    record(
        "DM14-MR3 tampering decision_status alongside repair is rejected",
        any("DM-14 historical-archive content is frozen" in e for e in ds_errors),
        f"  dm14 errors: {ds_errors}",
    )

    # 4. Tampering approver alongside repair is rejected.
    ap_errors = _eval_case(
        _render_doc(archival_key="archival_reason", approver="\"Fake Approver\"")
    )
    record(
        "DM14-MR4 tampering approver alongside repair is rejected",
        any("DM-14 historical-archive content is frozen" in e for e in ap_errors),
        f"  dm14 errors: {ap_errors}",
    )

    # 5. Tampering decision_date alongside repair is rejected.
    dd_errors = _eval_case(
        _render_doc(archival_key="archival_reason", decision_date="\"2026-12-13\"")
    )
    record(
        "DM14-MR5 tampering decision_date alongside repair is rejected",
        any("DM-14 historical-archive content is frozen" in e for e in dd_errors),
        f"  dm14 errors: {dd_errors}",
    )

    # 6. Tampering non-document_metadata frontmatter (title/document_id) is rejected.
    fm_errors = _eval_case(
        _render_doc(archival_key="archival_reason", document_id="AID-2026-001-TAMPERED")
    )
    record(
        "DM14-MR6 tampering top-level frontmatter document_id alongside repair is rejected",
        any("DM-14 historical-archive content is frozen" in e for e in fm_errors),
        f"  dm14 errors: {fm_errors}",
    )

    # 7. Modifying body bytes alongside repair is rejected.
    body_errors = _eval_case(
        _render_doc(
            archival_key="archival_reason",
            body="\n# Frozen Archive Record\n\nTampered body line.\n",
        )
    )
    record(
        "DM14-MR7 modifying body bytes alongside repair is rejected",
        any("DM-14 historical-archive content is frozen" in e for e in body_errors),
        f"  dm14 errors: {body_errors}",
    )
