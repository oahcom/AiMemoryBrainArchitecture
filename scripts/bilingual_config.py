#!/usr/bin/env python3
"""Normative roots, exclusions, and baseline path configuration."""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path


_FACADE = None


def _set_facade(mod) -> None:
    global _FACADE
    _FACADE = mod


def _g(name: str, default):
    return getattr(_FACADE, name, default) if _FACADE is not None else default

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
    "benchmarks/brain-bench/README.md": (
        "Benchmark package usage and harness notes describe offline experiment "
        "mechanics, not architecture contracts or decisions; the benchmarks "
        "root is explicitly excluded as not-documentation in the GOV-DOC-002 "
        "scope registry.",
        "基准测试包的使用说明与框架注记描述离线实验机制，而非架构契约或决策；"
        "GOV-DOC-002 范围登记表已将 benchmarks 根目录明确排除为非架构文档。",
    ),
    "benchmarks/brain-bench/CALIBRATION.md": (
        "This file documents the reproducible measurement procedure for the "
        "brain-bench benchmark only. Its thresholds remain provisional and "
        "explicitly require human review; it does not establish architecture "
        "contracts, production defaults, or approved SLAs. The benchmarks root "
        "is excluded as not-documentation in the GOV-DOC-002 scope registry.",
        "本文件仅记录 brain-bench 的可复现实测流程；其中阈值仍为暂定值，明确要求人工审查，"
        "不建立架构契约、生产默认值或获批 SLA。GOV-DOC-002 范围登记表将 benchmarks "
        "根目录排除为非架构文档。",
    ),
}


def _has_registered_outside_root_exclusion(path: str) -> bool:
    reasons = _g("OUTSIDE_ROOT_EXCLUSIONS", OUTSIDE_ROOT_EXCLUSIONS).get(path)
    parts = Path(path).parts
    if (
        reasons is None
        or not parts
        or not all(isinstance(reason, str) and reason.strip() for reason in reasons)
    ):
        return False

    # The exact-path bilingual exception is valid only while GOV-DOC-002
    # independently declares its top-level root excluded as not-documentation.
    try:
        registry = (
            _g("ROOT", ROOT) / "00-governance" / "document-scope-registry.yaml"
        ).read_text(encoding="utf-8")
    except OSError:
        return False
    excluded = registry.partition("\nexcluded:\n")[2]
    if not excluded:
        return False
    escaped_root = re.escape(parts[0])
    key_pat = rf"(?:{escaped_root}|\"{escaped_root}\"|'{escaped_root}')"
    root_entry = re.search(
        rf"(?m)^  {key_pat}:\n    kind: not-documentation\s*$",
        excluded,
    )
    return root_entry is not None



def outside_root_markdown_paths(
    changed_status: dict[str, str],
    normative_roots: set[str],
) -> list[str]:
    """Return changed Markdown paths outside the normative roots."""
    return [
        path
        for path in changed_status
        if Path(path).parts
        and Path(path).parts[0] not in normative_roots
        and Path(path).suffix.lower() == ".md"
    ]


def _is_existing_normative_mirror(
    path: str,
    changed_status: dict[str, str],
    normative_roots: set[str],
) -> bool:
    """Allow a mirror only when its exact normative source exists.

    A mirror is a reader-facing rendering of a governed source, not an
    independent document outside the repository's normative structure.
    Requiring the corresponding source prevents this exception from
    becoming a general exemption for arbitrary files under docs/.
    """
    parts = Path(path).parts

    if (
        len(parts) < 4
        or parts[0] != "docs"
        or parts[1] not in {"en", "zh-CN"}
        or parts[2] not in normative_roots
    ):
        return False

    source = Path(*parts[2:]).as_posix()

    # A source added or modified in this change is present in the resulting
    # tree even when a fixture has not materialized it on disk.
    if changed_status.get(source) in {"A", "M"}:
        return True

    # Existing sources must be verified against the actual checkout rather
    # than inferred from the mirror's directory or filename.
    return (_g("ROOT", ROOT) / source).is_file()


def outside_root_additions(
    changed_status: dict[str, str],
    normative_roots: set[str],
) -> list[str]:
    """Return newly added Markdown paths outside the normative roots."""
    return [
        path
        for path in outside_root_markdown_paths(changed_status, normative_roots)
        if changed_status[path] == "A"
        and not _is_existing_normative_mirror(
            path,
            changed_status,
            normative_roots,
        )
        and not _has_registered_outside_root_exclusion(path)
    ]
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


def side_by_side_partner(source: str) -> str | None:
    """Conventional side-by-side counterpart, accepted in every normative root."""
    if source.endswith(".en.md"):
        stem = source[: -len(".en.md")]
        for cand in (stem + ".zh-CN.md", stem + ".md"):
            if cand != source and (_g("ROOT", ROOT) / cand).is_file():
                return cand
    elif source.endswith(".zh-CN.md"):
        stem = source[: -len(".zh-CN.md")]
        for cand in (stem + ".en.md", stem + ".md"):
            if cand != source and (_g("ROOT", ROOT) / cand).is_file():
                return cand
    elif source.endswith(".md"):
        stem = source[: -len(".md")]
        for cand in (stem + ".en.md", stem + ".zh-CN.md"):
            if cand != source and (_g("ROOT", ROOT) / cand).is_file():
                return cand
    return None


def mirror_partner(source: str) -> str | None:
    """docs/en or root mirror counterpart for a 14-ai-development path."""
    if source.startswith("14-ai-development/"):
        en = "docs/en/" + source
        if (_g("ROOT", ROOT) / en).is_file():
            return en
    if source.startswith("docs/en/14-ai-development/"):
        rest = source[len("docs/en/") :]
        if (_g("ROOT", ROOT) / rest).is_file():
            return rest
        zh = "docs/zh-CN/" + rest
        if (_g("ROOT", ROOT) / zh).is_file():
            return zh
    if source.startswith("docs/zh-CN/14-ai-development/"):
        rest = source[len("docs/zh-CN/") :]
        if (_g("ROOT", ROOT) / rest).is_file():
            return rest
        en = "docs/en/" + rest
        if (_g("ROOT", ROOT) / en).is_file():
            return en
    return None


def counterpart_14(source: str) -> str | None:
    """The single counterpart path for a 14-ai-development source, or None."""
    return side_by_side_partner(source) or mirror_partner(source)
