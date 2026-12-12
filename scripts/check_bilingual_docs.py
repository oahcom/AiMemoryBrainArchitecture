#!/usr/bin/env python3
"""Conservative bilingual documentation gate for pull requests.

This checks changed-file pairing and explicit PR declarations. It does not
claim semantic translation parity; that remains a reviewer responsibility.
"""
from __future__ import annotations

import ast
import os
import tempfile
from datetime import date
import subprocess
import sys
import re
from collections import Counter
from pathlib import Path

NORMATIVE_ROOTS = {
    "00-governance", "01-system-architecture", "02-domain-model", "03-memory-brain",
    "04-memory-compiler", "05-memory-runtime", "06-memory-context", "07-agent-integration",
    "08-bmcp-protocol", "09-security-governance", "10-storage-consistency",
    "12-testing-and-acceptance", "13-engineering-decisions", "14-ai-development",
}
# Exact-path Markdown exclusions for roots explicitly excluded by GOV-DOC-002.
# These entries do not create governed architecture documents or waive checks
# for other files in the same directory. Keep both rationales non-empty and
# aligned with 00-governance/document-scope-registry.yaml.
OUTSIDE_ROOT_EXCLUSIONS: dict[str, tuple[str, str]] = {
    ".ai/BASELINE_PROMPT.md": (
        "Repository-level AI coding-agent bootstrap prompt summarizing existing "
        "governance pointers and release-train rules; it is runtime agent "
        "tooling rather than a normative architecture contract, and the .ai "
        "root is explicitly excluded as not-documentation in the GOV-DOC-002 "
        "scope registry.",
        "面向 AI 编码代理的仓库级基线引导提示词，仅汇总既有治理指针与发布列车规则，"
        "属于运行时代理工具而非规范性架构契约；GOV-DOC-002 范围登记表已将 .ai "
        "根目录明确排除为非架构文档。",
    ),
}


ROOT = Path(__file__).resolve().parents[1]
_missing_roots = sorted(r for r in NORMATIVE_ROOTS if not (ROOT / r).is_dir())
if _missing_roots:
    sys.stderr.write(
        "NORMATIVE_ROOTS references non-existent directories: "
        + ", ".join(_missing_roots) + "\n"
    )
    sys.exit(2)
# 14-ai-development subtrees holding operational records or prompt templates,
# not bilingual specifications. The PR-body declaration requirement still
# applies; counterpart pairing does not.
PAIR_EXEMPT_PREFIXES = (
    "14-ai-development/work-items/",
    "14-ai-development/prompts/",
    "14-ai-development/adr/",
)
# For 14-ai-development, counterpart pairing applies to prose documents only.
PAIR_ENFORCED_SUFFIXES = {".md"}
# Exact side-by-side pairs temporarily known to be incomplete translations.
# Each key is an unordered pair of repository-relative paths.
# Keep empty when no reviewed partial pair remains unresolved.
PARTIAL_SIDE_BY_SIDE_PAIRS: set[frozenset[str]] = set()
EXEMPT_SUFFIXES = {".png", ".jpg", ".jpeg", ".svg", ".drawio"}
# Each entry is a reviewed single-file bilingual source. The reason must add
# information about the file's external contract, consumer, or governance role
# that the file does not already state about itself. This is a reviewer
# obligation, not a regex/checker rule: reviewers must reject self-describing
# reasons that merely repeat the document's own subject or contents.
#
# Three legacy registrations were made by the same author in the commit that
# created each file. They remain exempt only as explicitly named findings, not
# as precedent for future registrations. IMPORTANT: every SHA in this mapping
# MUST come from _file_add_commit() with complete Git history. A shallow clone
# can report its shallow-boundary commit instead of the true creation commit.
# Example measured on full history: bilingual-documentation-policy.md was
# created at cd1ab0fb346c770d779b1d8d24297f6811a1a74f and registered at
# 32a35f422ba6442d1f700cfb327f348c0740a7f2; these are distinct commits.
# Never calculate or refresh this mapping from a shallow clone.
# Owner measurement found bilingual
# headings and both scripts interleaved across 15–19% of lines (above the 9%
# control-template density), confirming that their content is genuinely
# embedded-bilingual; the defect was the missing second-party registration.
SELF_REGISTERED_AT_CREATION: dict[str, str] = {
    "00-governance/architecture-document-management-policy.md": "0c73f639bf7392a5381d0cc0d9cafd53017bfe05",
    "00-governance/drafts/GOV-DOC-001-v1.2-DRAFT.md": "04d35f90d6f1389ee17dc8fba1a32600bd7ac8ec",
    "00-governance/reports/f06-object-reconciliation.md": "9990b645555aef83714ff92c97255110b1fa0960",
}
EMBEDDED_BILINGUAL_SOURCES: dict[str, str] = {
    "00-governance/bilingual-documentation-policy.md": (
        "Defines one repository-wide bilingual obligation, parity rules, "
        "exception fields, and authority boundaries that must remain identical."
    ),
    "14-ai-development/ai-development-standard.md": (
        "Defines shared AI roles, risk classes, task gates, and evidence duties; "
        "splitting it could make one language authorize different workflows."
    ),
    "00-governance/architecture-document-management-policy.md": (
        "Defines document metadata, lifecycle, approval, and validation rules "
        "whose field meanings and governance states must stay in one contract."
    ),
    "00-governance/architecture-document-metadata.schema.yaml": (
        "Is the machine-consumed GOV-DOC-002 metadata schema; one YAML source "
        "keeps parser keys and validation structure canonical across languages."
    ),
    "00-governance/drafts/GOV-DOC-001-v1.2-DRAFT.md": (
        "Records a non-normative policy proposal and its explicit adoption "
        "limits, so both language renderings preserve the same draft authority."
    ),
    "00-governance/bilingual-governance-migration-register.md": (
        "Tracks bilingual migration classifications, source versions, and "
        "pending governance decisions as one auditable register."
    ),
    "00-governance/templates/bilingual-issue-template.md": (
        "Provides one shared Issue field layout and bilingual prompts so copied "
        "records retain identical identifiers and acceptance fields."
    ),
    "00-governance/templates/bilingual-umbrella-requirement-template.md": (
        "Defines the common umbrella-requirement metadata and status fields; "
        "separate templates could create incompatible requirement records."
    ),
    "00-governance/templates/bilingual-commit-message.md": (
        "Specifies one commit subject syntax with paired language summaries, "
        "types, and examples that must be copied consistently."
    ),
    "00-governance/templates/repository-policy-inheritance.md": (
        "Defines exact inheritance declaration labels and values consumed by "
        "governance checks, which must not diverge between language templates."
    ),
    "00-governance/templates/document-metadata-template.md": (
        "Provides one copy-paste metadata block whose field names, closed enums, "
        "and REQUIRED markers are consumed verbatim by check_document_management.py; "
        "split mirrors would let the two languages document different enum values."
    ),
    "00-governance/reports/bilingual-baseline-remediation-report.md": (
        "Combines remediation scope, status, and evidence in a single report "
        "so readers cannot mistake divergent language copies for separate facts."
    ),
    "00-governance/reports/f06-object-reconciliation.md": (
        "Presents one object-level reconciliation with computed counts, SHAs, "
        "and verdicts that must describe the same audit evidence in both languages."
    ),
    "14-ai-development/AI-EXEC-UNIFICATION-RULING-001.md": (
        "Publishes binding Owner rulings resolving cross-standard conflicts; "
        "one source prevents the operative decision text from splitting by language."
    ),
    "14-ai-development/AI-EXEC-INDEPENDENCE-RULING-001.md": (
        "States one proposed ruling on session independence and R3 review limits, "
        "requiring identical proposal status and caveats in both languages."
    ),
    "14-ai-development/PR-GOVERNANCE-001.md": (
        "Defines shared PR lifecycle, review, and integration controls; divergent "
        "copies could assign different authority to the same repository actions."
    ),
    "14-ai-development/prompt-and-evidence-template.md": (
        "Supplies one Work Item and prompt evidence record structure with stable "
        "IDs, SHA fields, and acceptance evidence slots."
    ),
    "14-ai-development/prompt-authoring-standard.md": (
        "Defines controlled prompt scope, prohibitions, and evidence requirements "
        "whose normative force must be equivalent in both languages."
    ),
    "14-ai-development/iteration-lifecycle.md": (
        "Defines the ordered implementation, verification, review, and acceptance "
        "stages as one shared lifecycle rather than independent language workflows."
    ),
    "14-ai-development/owner-automation-operating-model.md": (
        "Defines the common Issue, PR, and scheduled-task operating model, "
        "including authority and safety boundaries that cannot vary by language."
    ),
    "14-ai-development/README.md": (
        "Acts as the bilingual governance portal and canonical navigation index; "
        "a single file keeps entry points and normative-document links synchronized."
    ),
    "14-ai-development/design/protection-fingerprint-ratchet.md": (
        "Defines a machine-consumed protection-fingerprint ratchet contract; "
        "one source prevents English and Chinese versions from producing "
        "different configuration or enforcement decisions."
    ),
}
for _source, _reason in EMBEDDED_BILINGUAL_SOURCES.items():
    if not (ROOT / _source).is_file():
        sys.stderr.write(
            f"EMBEDDED_BILINGUAL_SOURCES references missing file: {_source}\n"
        )
        sys.exit(2)
    if not _reason.strip() or len(_reason.strip()) <= 10:
        sys.stderr.write(
            f"EMBEDDED_BILINGUAL_SOURCES has missing or placeholder reason: {_source}\n"
        )
        sys.exit(2)

BASELINE_PATH = ROOT / "scripts" / "bilingual-baseline.txt"
# The single authority for the frozen inventory. The `bilingual` ratchet job in
# .github/workflows/gates.yml feeds this file to scripts/ci/gate_ratchet.py,
# while this gate reads BASELINE_PATH above. The two files are independent:
# regenerating one alone silently changed the pass condition of whichever gate
# read it, and six further files in the tree carried the same list. Every copy
# is now declared and compared in check_baseline_copies_agree().
CI_BASELINE_PATH = ROOT / "scripts" / "ci" / "baselines" / "bilingual-docs.txt"



_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from bilingual_docs._facade import set_facade as _set_facade  # noqa: E402
from bilingual_docs.baseline import (  # noqa: E402, F401
    BASELINE_COPIES,
    BASELINE_COPY_ENTRY_SHAPES,
    BASELINE_COPY_MARKER,
    BASELINE_COPY_MAX_BYTES,
    BASELINE_COPY_SNAPSHOT_DECLARATION,
    _carries_chinese,
    _chinese_side,
    _copy_location,
    _copy_text,
    _display_path,
    _has_any_chinese,
    _has_registered_outside_root_exclusion,
    _is_existing_normative_mirror,
    _side_by_side_bilingual,
    _tracked_paths,
    _undeclared_copies,
    check_baseline_copies_agree,
    current_bilingual_gaps,
    inventory_entries_in,
    outside_root_additions,
    outside_root_markdown_paths,
    read_baseline,
    read_baseline_entries,
    write_baseline,
)
from bilingual_docs.declarations import (  # noqa: E402, F401
    CATCH_UP_DECLARATION_RE,
    LINK_REPAIR_DECLARATION_RE,
    MARKDOWN_LINK_TARGET_RE,
    PUSH_DECLARATION_NOT_APPLICABLE,
    PUSH_DECLARATION_NOTICE,
    _is_normative_root_path,
    _normalised_link_repair_lines,
    approved_exception,
    check_counterpart_requirement,
    check_link_only_repair,
    check_normative_root_departures,
    check_policy_inheritance,
    check_side_by_side_catch_up,
    declaration_applicable,
    declaration_errors,
    manifest_status,
    normative_markdown_changes,
    parse_catch_up_declarations,
    parse_link_repair_declarations,
    valid_link_only_repair,
    valid_side_by_side_catch_up,
)
from bilingual_docs.git_history import (  # noqa: E402, F401
    GIT_TEXT_ENCODING,
    SHALLOW_HISTORY_ERROR,
    GitOutputDecodeError,
    ShallowRepositoryError,
    _blob_at,
    _embedded_sources_in_revision,
    _file_add_commit,
    _git_log_output,
    _registration_add_commit,
    _require_full_git_history,
    _text_at,
    changed_paths,
    changed_status,
    check_embedded_registration_history,
    decode_git_output,
)
from bilingual_docs.pairing import (  # noqa: E402, F401
    check_mirror_pairing,
    check_normative_pairing,
    check_prompt_library,
    counterpart_14,
    mirror_partner,
    side_by_side_partner,
)

_set_facade(globals())

def _is_verified_empty_push_range() -> bool:
    """Return True only for a push event whose BASE_SHA and HEAD_SHA are distinct valid commits."""
    if os.environ.get("GITHUB_EVENT_NAME", "").strip() != "push":
        return False
    base = os.environ.get("BASE_SHA", "").strip()
    head = os.environ.get("HEAD_SHA", "").strip()
    if not base or not head:
        return False
    try:
        base_commit = subprocess.check_output(
            ["git", "rev-parse", "--verify", f"{base}^{{commit}}"],
            cwd=ROOT,
            encoding=GIT_TEXT_ENCODING,
            errors="replace",
            stderr=subprocess.DEVNULL,
        ).strip()
        head_commit = subprocess.check_output(
            ["git", "rev-parse", "--verify", f"{head}^{{commit}}"],
            cwd=ROOT,
            encoding=GIT_TEXT_ENCODING,
            errors="replace",
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return False
    return bool(base_commit and head_commit and base_commit != head_commit)


def main() -> int:
    if len(sys.argv) == 2 and sys.argv[1] == "--write-baseline":
        try:
            return write_baseline()
        except Exception as exc:
            print(f"::error::Unable to write bilingual baseline: {exc}")
            return 2
    if len(sys.argv) > 1:
        print("::error::Unknown argument. Supported option: --write-baseline")
        return 2

    # Refuse to make any gate judgment from a shallow checkout. This must run
    # before baseline/path checks so their unrelated diagnostics cannot mask
    # the fact that provenance is unverifiable.
    try:
        _require_full_git_history()
    except ShallowRepositoryError as exc:
        print(f"::error::{exc}")
        return 2
    except (OSError, subprocess.CalledProcessError, RuntimeError) as exc:
        print(f"::error::Unable to determine Git history completeness: {exc}")
        return 2

    try:
        statuses = changed_status()
        changed = set(statuses)
    except Exception as exc:
        print(f"::error::Unable to determine changed paths: {exc}")
        return 2

    if not changed:
        if _is_verified_empty_push_range():
            print(
                "::notice::Push event range BASE_SHA...HEAD_SHA resolved cleanly "
                "between distinct commits with zero changed paths "
                "(e.g., empty-diff merge commit); continuing repository-wide "
                "bilingual baseline and prompt-library checks."
            )
        else:
            print(
                "::error::NOT_APPLICABLE: BASE_SHA...HEAD_SHA contains zero changed paths; "
                "no bilingual incremental verification was performed."
            )
            return 2

    baseline = read_baseline()
    if baseline is None:
        return 2
    copy_errors = check_baseline_copies_agree()
    if copy_errors:
        for message in copy_errors:
            print(f"::error::{message}")
        print(
            "::error::Every copy of the frozen inventory must hold the entries of "
            "scripts/ci/baselines/bilingual-docs.txt; shrink the copies in the "
            "same change, and mark a snapshot that is not a gate input."
        )
        return 2
    gap_now = current_bilingual_gaps()
    new_gaps = sorted(gap_now - baseline)
    resolved = sorted(baseline - gap_now)
    if new_gaps:
        for path in new_gaps:
            print(f"::error::New bilingual gap outside frozen baseline: {path}")
        return 2
    if resolved:
        for path in resolved:
            print(
                f"::error::Resolved bilingual gap must be removed from "
                f"scripts/bilingual-baseline.txt: {path}"
            )
        return 2
    print(f"bilingual baseline: {len(baseline)} frozen, 0 new gaps")

    body = os.environ.get("PR_BODY", "")
    errors: list[str] = check_prompt_library()
    try:
        history_errors = check_embedded_registration_history()
    except GitOutputDecodeError as exc:
        # A blob that cannot be decoded is not a clean history: the run is
        # incomplete, so it must not be reported as a content verdict (1).
        print(f"::error::{exc}")
        return 2
    if SHALLOW_HISTORY_ERROR in history_errors:
        print(f"::error::{SHALLOW_HISTORY_ERROR}")
        return 2
    if any(error.startswith("Unable to determine Git history completeness:") for error in history_errors):
        for error in history_errors:
            print(f"::error::{error}")
        return 2
    errors.extend(history_errors)
    catch_up_declarations, catch_up_errors = parse_catch_up_declarations(body)
    errors.extend(catch_up_errors)
    link_repair_declarations, link_repair_errors = (
        parse_link_repair_declarations(body)
    )
    errors.extend(link_repair_errors)
    # ADVISORY ONLY: the inheritance requirement originates from the unadopted
    # GOV-DOC-001 v1.2 draft. Reporting it as a blocking error would impose an
    # unapproved normative obligation through tooling, so it is emitted as a
    # notice until the requirement is formally adopted.
    for notice in check_policy_inheritance(body, changed):
        print(f"::notice::advisory (non-blocking): {notice}")
    exception = approved_exception(body)
    complete = "BILINGUAL-MANIFEST: COMPLETE" in body

    # A language-pair change must update both sides in the same PR.
    errors.extend(check_mirror_pairing(changed, statuses, exception))

    push_event = not declaration_applicable()
    if push_event:
        # A push has no PR body; report the declaration as not applicable.
        # Structural pairing checks remain enforced.
        print(PUSH_DECLARATION_NOTICE)
        print(PUSH_DECLARATION_NOT_APPLICABLE)
    else:
        errors.extend(declaration_errors(changed, complete, exception))

    # A normative source-spec change requires paired reader/spec documents
    # or a formally approved, time-bounded exception.
    normative_changes = normative_markdown_changes(changed)

    errors.extend(
        check_normative_pairing(
            normative_changes,
            changed,
            statuses,
            complete,
            exception,
            catch_up_declarations,
            link_repair_declarations,
        )
    )
    errors.extend(check_normative_root_departures(exception))

    additions_outside_roots = outside_root_additions(statuses, NORMATIVE_ROOTS)
    for path in additions_outside_roots:
        errors.append(
            f"{path}: new Markdown file is outside NORMATIVE_ROOTS; "
            "move it into a governed root, or register it as governed/excluded "
            "with a justification."
        )

    skipped = outside_root_markdown_paths(statuses, NORMATIVE_ROOTS)
    if skipped:
        sys.stderr.write(
            f"NOTE: {len(skipped)} changed .md path(s) outside NORMATIVE_ROOTS "
            "were not pairing-checked\n"
        )

    if exception:
        print("Approved bilingual exception declaration detected; human governance approval remains mandatory.")
    if errors:
        for error in errors:
            print(f"::error::{error}")
        print("Bilingual documentation gate: FAIL")
        return 1

    print(f"exemptions: {len(EMBEDDED_BILINGUAL_SOURCES)}")
    scope = (
        " PR-body declarations NOT_APPLICABLE (push event)."
        if push_event
        else ""
    )
    print(
        f"Bilingual documentation and prompt-library gate: PASS "
        f"({len(changed)} changed paths inspected).{scope}"
    )
    print("This is a structural gate only; semantic parity requires independent review.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
