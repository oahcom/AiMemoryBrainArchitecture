#!/usr/bin/env python3
"""Focused tests for DM14-P2c historical-archive DM-02/DM-12 metadata remediation."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parent))


def run_historical_archive_dm14_remediation(
    record: Callable[[str, bool, str], None],
    git_fn: Callable[..., str],
) -> None:
    """DM14-P2c: surgical fail-closed historical-archive DM-02/DM-12 remediation."""
    print("historical-archive DM-14 metadata remediation")
    import check_document_management as gate

    def _make_doc(
        *,
        archived_keys: str = "archival_reason: null\n      archival_reference: null",
        en_ref: str = "docs/en/04-memory-compiler/phase-1-sample.md",
        zh_ref: str = "docs/zh-CN/04-memory-compiler/phase-1-sample.md",
        source_ref: str = "null",
        mirrors_yaml: str = "[]",
        steward: str = "Architecture Governance",
        decision_status: str = "Draft",
        normative_status: str = "Normative",
        body: str = "\n# Phase 1 Sample\n\nNormative body.\n",
    ) -> str:
        return (
            "---\n"
            "document_metadata:\n"
            f'  steward: "{steward}"\n'
            '  domain: "memory-compiler"\n'
            '  role: "normative-standard"\n'
            "  lifecycle:\n"
            "    approval:\n"
            f'      decision_status: "{decision_status}"\n'
            "      approver: null\n"
            "      decision_date: null\n"
            "      approved_version: null\n"
            "      approval_scope:\n"
            '        type: "Full-document"\n'
            '      approval_applicability: "Not-Applicable-To-Current-Version"\n'
            "      evidence_reference:\n"
            '        - "Issue #3120"\n'
            "      revocation: null\n"
            "    evidence_verification:\n"
            '      verification_status: "Unverified"\n'
            "      last_verified_date: null\n"
            '      last_verification_note: "Pending review."\n'
            '    usage_status: "Active"\n'
            '    modification_status: "Modified"\n'
            "    supersession:\n"
            "      supersedes: []\n"
            "      supersession_reason: null\n"
            "      effective_date: null\n"
            "    archival:\n"
            "      archived_date: null\n"
            f"      {archived_keys}\n"
            "  authority:\n"
            '    canonical_status: "Non-Canonical"\n'
            "    canonical_scope: null\n"
            "    canonical_scope_id: null\n"
            "    canonical_scope_keywords:\n"
            '      - "phase-1-sample"\n'
            '    canonical_conflict_status: "None"\n'
            "    canonical_conflict_resolution: null\n"
            f'    normative_status: "{normative_status}"\n'
            "  bilingual_counterpart:\n"
            f"    source: {source_ref}\n"
            f'    en: "{en_ref}"\n'
            f'    zh-CN: "{zh_ref}"\n'
            f"    mirrors: {mirrors_yaml}\n"
            "---\n"
            f"{body}"
        )

    def _run_case(
        initial_content: str,
        updated_content: str,
        *,
        include_schema: bool = True,
        chmod_head: bool = False,
    ) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            if include_schema:
                schema_dst = root / gate.SCHEMA_FILE
                schema_dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(
                    Path(__file__).resolve().parent.parent / gate.SCHEMA_FILE,
                    schema_dst,
                )
            target = root / "04-memory-compiler" / "phase-1-sample.md"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(initial_content, encoding="utf-8")
            git_fn(root, "init", "-q")
            git_fn(root, "config", "user.email", "test@example.com")
            git_fn(root, "config", "user.name", "Test")
            git_fn(root, "add", "-A")
            git_fn(root, "commit", "-q", "-m", "base")
            base = git_fn(root, "rev-parse", "HEAD")
            target.write_text(updated_content, encoding="utf-8")
            git_fn(root, "add", "-A")
            if chmod_head:
                git_fn(root, "update-index", "--chmod=+x", "04-memory-compiler/phase-1-sample.md")
            git_fn(root, "commit", "-q", "-m", "update")
            return gate.historical_archive_change_errors(root, base)

    pos_errors = _run_case(
        _make_doc(
            archived_keys="archived_reason: null\n      archived_reference: null",
            source_ref='"04-memory-compiler/phase-1-sample.md"',
            en_ref="04-memory-compiler/phase-1-sample.md",
            zh_ref="04-memory-compiler/phase-1-sample-zh-CN.md",
        ),
        _make_doc(),
    )
    record(
        "DM14-P2c byte-identical body clearing legacy archival keys and DM-12 passes",
        pos_errors == [],
        f"  errors: {pos_errors}",
    )

    body_errors = _run_case(
        _make_doc(archived_keys="archived_reason: null\n      archived_reference: null"),
        _make_doc(body="\n# Phase 1 Sample\n\nNormative body!\n"),
    )
    record(
        "DM14-P2c 1-byte body edit during remediation fails closed",
        any("DM-14 historical-archive content is frozen" in e for e in body_errors),
        f"  errors: {body_errors}",
    )

    clean_errors = _run_case(
        _make_doc(),
        _make_doc(steward="Other Steward"),
    )
    record(
        "DM14-P2c already-clean historical doc metadata edit fails closed",
        any("DM-14 historical-archive content is frozen" in e for e in clean_errors),
        f"  errors: {clean_errors}",
    )

    residual_errors = _run_case(
        _make_doc(
            archived_keys="archived_reason: null\n      archived_reference: null",
            en_ref="04-memory-compiler/phase-1-sample.md",
        ),
        _make_doc(en_ref="04-memory-compiler/phase-1-sample.md"),
    )
    record(
        "DM14-P2c residual DM-12 violation after partial remediation fails closed",
        any("DM-14 historical-archive content is frozen" in e for e in residual_errors),
        f"  errors: {residual_errors}",
    )

    auth_tamper_errors = _run_case(
        _make_doc(archived_keys="archived_reason: null\n      archived_reference: null"),
        _make_doc(normative_status="Informative"),
    )
    record(
        "DM14-P2c fixing DM-02 while tampering authority fails closed",
        any("DM-14 historical-archive content is frozen" in e for e in auth_tamper_errors),
        f"  errors: {auth_tamper_errors}",
    )

    approval_tamper_errors = _run_case(
        _make_doc(archived_keys="archived_reason: null\n      archived_reference: null"),
        _make_doc(decision_status="Under-Review"),
    )
    record(
        "DM14-P2c fixing DM-02 while tampering lifecycle.approval fails closed",
        any("DM-14 historical-archive content is frozen" in e for e in approval_tamper_errors),
        f"  errors: {approval_tamper_errors}",
    )

    missing_schema_errors = _run_case(
        _make_doc(archived_keys="archived_reason: null\n      archived_reference: null"),
        _make_doc(),
        include_schema=False,
    )
    record(
        "DM14-P2c missing schema file fails closed",
        any("DM-14 historical-archive content is frozen" in e for e in missing_schema_errors),
        f"  errors: {missing_schema_errors}",
    )

    mode_tamper_errors = _run_case(
        _make_doc(
            archived_keys="archived_reason: null\n      archived_reference: null",
            source_ref='"04-memory-compiler/phase-1-sample.md"',
            en_ref="04-memory-compiler/phase-1-sample.md",
            zh_ref="04-memory-compiler/phase-1-sample-zh-CN.md",
        ),
        _make_doc(),
        chmod_head=True,
    )
    record(
        "DM14-P2c file-mode change during metadata remediation fails closed",
        any("DM-14 historical-archive content is frozen" in e for e in mode_tamper_errors),
        f"  errors: {mode_tamper_errors}",
    )

    valid_zh_tamper_errors = _run_case(
        _make_doc(en_ref="04-memory-compiler/phase-1-sample.md"),
        _make_doc(zh_ref="docs/zh-CN/04-memory-compiler/phase-1-tampered.md"),
    )
    record(
        "DM14-P2c repairing invalid en while tampering valid zh-CN fails closed",
        any("DM-14 historical-archive content is frozen" in e for e in valid_zh_tamper_errors),
        f"  errors: {valid_zh_tamper_errors}",
    )

    valid_en_tamper_errors = _run_case(
        _make_doc(zh_ref="04-memory-compiler/phase-1-sample-zh-CN.md"),
        _make_doc(en_ref="docs/en/04-memory-compiler/phase-1-tampered.md"),
    )
    record(
        "DM14-P2c repairing invalid zh-CN while tampering valid en fails closed",
        any("DM-14 historical-archive content is frozen" in e for e in valid_en_tamper_errors),
        f"  errors: {valid_en_tamper_errors}",
    )

    valid_mirrors_tamper_errors = _run_case(
        _make_doc(en_ref="04-memory-compiler/phase-1-sample.md"),
        _make_doc(mirrors_yaml='["docs/en/04-memory-compiler/phase-1-extra.md"]'),
    )
    record(
        "DM14-P2c repairing invalid en while tampering valid mirrors fails closed",
        any("DM-14 historical-archive content is frozen" in e for e in valid_mirrors_tamper_errors),
        f"  errors: {valid_mirrors_tamper_errors}",
    )

    valid_source_tamper_errors = _run_case(
        _make_doc(en_ref="04-memory-compiler/phase-1-sample.md", source_ref="null"),
        _make_doc(source_ref='"NO_AUTHORITATIVE_SOURCE"'),
    )
    record(
        "DM14-P2c repairing invalid en while tampering valid source fails closed",
        any("DM-14 historical-archive content is frozen" in e for e in valid_source_tamper_errors),
        f"  errors: {valid_source_tamper_errors}",
    )


def make_runner(
    record: Callable[[str, bool, str], None],
    git_fn: Callable[..., str],
) -> Callable[[], None]:
    def _runner() -> None:
        run_historical_archive_dm14_remediation(record, git_fn)

    _runner.__name__ = "run_historical_archive_dm14_remediation"
    return _runner


def _standalone_git(root: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(root), *args],
        check=True,
        capture_output=True,
        text=True,
    )
    return proc.stdout.strip()


def main() -> int:
    results: list[bool] = []

    def _record(name: str, ok: bool, detail: str = "") -> None:
        results.append(ok)
        tag = "ok  " if ok else "FAIL"
        print(f"  [{tag}] {name}")
        if not ok and detail:
            print(detail)

    run_historical_archive_dm14_remediation(_record, _standalone_git)
    passed = sum(results)
    print(f"{passed}/{len(results)}")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
