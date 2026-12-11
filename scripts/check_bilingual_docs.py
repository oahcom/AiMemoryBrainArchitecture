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
    reasons = OUTSIDE_ROOT_EXCLUSIONS.get(path)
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
            ROOT / "00-governance" / "document-scope-registry.yaml"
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
    return (ROOT / source).is_file()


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


GIT_TEXT_ENCODING = "utf-8"


class GitOutputDecodeError(RuntimeError):
    """Git output that is not valid UTF-8, so no verdict can be read from it.

    `subprocess(text=True)` decodes with the *locale* codec: UTF-8 on CI, GBK on
    a default Windows console. The same bytes that decode on CI raised
    UnicodeDecodeError on GBK, the reader thread died, `stdout` arrived as None,
    and the caller read "I could not decode this" as "this file does not exist"
    (DM-10 asserted a file absent from an approved version it had never read;
    AID-173 crashed outright on `git show`). Decoding is therefore always
    explicit UTF-8, and a failure raises this exception, whose message says
    "decode" and nothing that sounds like a content finding.
    """


def decode_git_output(raw: bytes, what: str) -> str:
    """Decode Git's stdout as UTF-8, never through the console's locale codec."""
    try:
        return raw.decode(GIT_TEXT_ENCODING)
    except UnicodeDecodeError as exc:
        raise GitOutputDecodeError(
            f"git output decode failed ({GIT_TEXT_ENCODING}) while reading "
            f"{what}: {exc}"
        ) from None


def _git_log_output(*args: str) -> str:
    """Read repository history for registration provenance checks.

    The bytes are decoded by decode_git_output(), so a non-UTF-8 object raises
    GitOutputDecodeError instead of arriving as None or as a crash.
    """
    result = subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True
    )
    return decode_git_output(result.stdout, "git " + " ".join(args)).strip()


SHALLOW_HISTORY_ERROR = (
    "cannot verify registration provenance on a shallow clone; "
    "run git fetch --unshallow"
)


class ShallowRepositoryError(RuntimeError):
    """Raised when provenance cannot be established from incomplete history."""


def _require_full_git_history() -> None:
    """Fail closed before deriving provenance from a potentially shallow log."""
    result = subprocess.run(
        ["git", "rev-parse", "--is-shallow-repository"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        encoding=GIT_TEXT_ENCODING,
        errors="replace",
    )
    shallow = result.stdout.strip().lower()
    if shallow == "true":
        raise ShallowRepositoryError(SHALLOW_HISTORY_ERROR)
    if shallow != "false":
        raise RuntimeError(
            "Unable to determine whether the Git repository has complete history: "
            f"unexpected rev-parse output {result.stdout!r}"
        )


def _file_add_commit(source: str) -> str | None:
    """Return the newest commit that added this path (full history required)."""
    _require_full_git_history()
    commits = _git_log_output(
        "log", "--diff-filter=A", "--format=%H", "-1", "HEAD", "--", source
    )
    return commits or None


def _embedded_sources_in_revision(revision: str, gate_path: str) -> set[str]:
    """Return keys in EMBEDDED_BILINGUAL_SOURCES at one Git revision."""
    content = _git_log_output("show", f"{revision}:{gate_path}")
    tree = ast.parse(content)
    for node in tree.body:
        target = None
        value = None
        if isinstance(node, ast.AnnAssign):
            target, value = node.target, node.value
        elif isinstance(node, ast.Assign) and len(node.targets) == 1:
            target, value = node.targets[0], node.value
        if isinstance(target, ast.Name) and target.id == "EMBEDDED_BILINGUAL_SOURCES":
            literal = ast.literal_eval(value)
            return set(literal)
    return set()


def _registration_add_commit(source: str) -> str | None:
    """Return the registration commit; full Git history is required."""
    _require_full_git_history()
    gate_path = "scripts/check_bilingual_docs.py"
    commits = _git_log_output(
        "log", "--format=%H", "-S", f'"{source}"', "HEAD", "--", gate_path
    )
    for commit in commits.splitlines():
        try:
            current_sources = _embedded_sources_in_revision(commit, gate_path)
            parent = _git_log_output("rev-parse", f"{commit}^")
            previous_sources = _embedded_sources_in_revision(parent, gate_path)
        except subprocess.CalledProcessError:
            previous_sources = set()
            current_sources = _embedded_sources_in_revision(commit, gate_path)
        if source in current_sources and source not in previous_sources:
            return commit
    return None


def check_embedded_registration_history() -> list[str]:
    """Require exemption registration to post-date file creation.

    The only same-commit cases accepted are the three explicitly identified
    legacy self-registrations above, pinned to their measured creation SHAs.
    """
    try:
        _require_full_git_history()
    except ShallowRepositoryError as exc:
        return [str(exc)]
    except (OSError, subprocess.CalledProcessError, RuntimeError) as exc:
        return [f"Unable to determine Git history completeness: {exc}"]

    errors: list[str] = []
    for source in sorted(EMBEDDED_BILINGUAL_SOURCES):
        try:
            file_commit = _file_add_commit(source)
            registration_commit = _registration_add_commit(source)
        except (OSError, subprocess.CalledProcessError) as exc:
            errors.append(
                f"Unable to verify embedded bilingual registration history for "
                f"{source}: {exc}"
            )
            continue
        if not file_commit or not registration_commit:
            errors.append(
                f"Unable to identify both file-creation and exemption-registration "
                f"commits for {source}; full Git history is required."
            )
            continue
        if file_commit == registration_commit:
            if SELF_REGISTERED_AT_CREATION.get(source) != file_commit:
                errors.append(
                    f"Embedded bilingual source {source} was registered in the "
                    f"same commit that added the file ({file_commit[:8]}). "
                    "Register it in a later commit with independent review."
                )
        elif source in SELF_REGISTERED_AT_CREATION:
            errors.append(
                f"SELF_REGISTERED_AT_CREATION record for {source} does not match "
                f"its actual same-commit creation/registration SHA ({file_commit}, "
                f"{registration_commit})."
            )
    return errors


def _carries_chinese(source: str) -> bool:
    """Return True when a source contains at least 100 CJK Unified Ideographs."""
    path = ROOT / source
    if not path.is_file():
        return False
    text = path.read_text(encoding="utf-8", errors="replace")
    return sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff") >= 100


def _has_any_chinese(source: str) -> bool:
    """Return True when a source contains at least one CJK Unified Ideograph."""
    path = ROOT / source
    if not path.is_file():
        return False
    text = path.read_text(encoding="utf-8", errors="replace")
    return any(1 for ch in text if "\u4e00" <= ch <= "\u9fff")


def _chinese_side(source: str, partner: str) -> str | None:
    """Return the member of a pair that is designated to hold the Chinese text.

    A `.zh-CN.md` member is the Chinese side wherever it appears. When neither
    member carries a language suffix, the plain `.md` root file is the Chinese
    side: that is the Shape 3 arrangement, where the root document holds the
    Chinese original and the `.en.md` sibling holds the English rendering.
    """
    for candidate in (source, partner):
        if candidate.endswith(".zh-CN.md"):
            return candidate
    for candidate in (source, partner):
        if candidate.endswith(".md") and not candidate.endswith(".en.md"):
            return candidate
    return None


def _side_by_side_bilingual(source: str) -> bool:
    """True when the pair's Chinese-designated file actually carries Chinese.

    One CJK character in that file is enough: a short but genuine translation
    must not be rejected for being brief. The >=100 threshold in
    _carries_chinese() stays for the embedded-bilingual shape only.

    Only the designated side is read. Checking "either file" let an English
    source with a stray CJK character vouch for a partner that was never
    translated, so a copy of the English text under a `.zh-CN.md` name passed
    the gate. The English side is expected to hold no CJK; it never counts.
    """
    partner = side_by_side_partner(source)
    if partner is None:
        return False
    chinese_side = _chinese_side(source, partner)
    if chinese_side is None:
        return False
    return _has_any_chinese(chinese_side)


def current_bilingual_gaps() -> set[str]:
    """Return non-exempt normative Markdown sources missing either language mirror.

    Git's index is the sole enumeration authority. Files merely present on disk,
    including ignored caches and untracked Markdown files, are not candidates.
    """
    result = subprocess.run(
        ["git", "ls-files", "-z", "--", "*.md"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )
    tracked_paths = {
        os.fsdecode(raw_path)
        for raw_path in result.stdout.split(b"\0")
        if raw_path
    }

    normative_paths = sorted(
        source
        for source in tracked_paths
        if source.endswith(".md")
        and any(source.startswith(root_name + "/") for root_name in NORMATIVE_ROOTS)
    )

    gaps: set[str] = set()
    for source in normative_paths:
        if source in EMBEDDED_BILINGUAL_SOURCES:
            continue
        # Inventory and changed-path gates must share prefixes or pair-exempt paths become permanent gaps.
        if source.startswith(PAIR_EXEMPT_PREFIXES):
            continue
        english = ROOT / "docs" / "en" / source
        chinese = ROOT / "docs" / "zh-CN" / source
        mirrored = english.is_file() and chinese.is_file()
        side_by_side = side_by_side_partner(source)
        partial_side_by_side = (
            side_by_side is not None
            and frozenset((source, side_by_side)) in PARTIAL_SIDE_BY_SIDE_PAIRS
        )
        # Structural pairing is not enough: a side-by-side pair must carry Chinese text.
        # A pair registered as partially translated is not a pairing at all.
        paired = mirrored or (_side_by_side_bilingual(source) and not partial_side_by_side)
        if not paired and source.startswith("14-ai-development/"):
            # Shape 3: the root file IS the Chinese source and docs/en holds
            # the English side. It must be earned by actually carrying Chinese.
            paired = english.is_file() and _carries_chinese(source)
        if not paired:
            gaps.add(source)
    return gaps


def write_baseline() -> int:
    """Write the frozen inventory only from a clean working tree."""
    temporary_path: str | None = None
    try:
        status_result = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=all"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            encoding=GIT_TEXT_ENCODING,
            errors="replace",
        )
        dirty_status = status_result.stdout
        if dirty_status:
            print(
                "baseline write refused: working tree is not clean; "
                "git status --porcelain --untracked-files=all:\n"
                + dirty_status.rstrip("\n"),
                file=sys.stderr,
            )
            return 2

        gaps = sorted(current_bilingual_gaps())
        # "This baseline may only shrink; entries must never be added." used to
        # be a header comment with nothing behind it, so regenerating after a
        # regression raised the baseline and the gate went green over new gaps.
        # The assertion is the reason the write exists; without the old set it
        # cannot be evaluated, so a missing baseline refuses the write.
        previous = read_baseline_entries(BASELINE_PATH)
        if previous is None:
            print(
                "baseline write refused: cannot prove the new baseline only "
                "shrinks because the current baseline is missing: "
                f"{BASELINE_PATH.relative_to(ROOT)}",
                file=sys.stderr,
            )
            return 2
        added = sorted(set(gaps) - previous)
        if added:
            print(
                "baseline write refused: the regenerated baseline would add "
                f"{len(added)} entr{'y' if len(added) == 1 else 'ies'}; "
                "this baseline may only shrink:",
                file=sys.stderr,
            )
            for path in added:
                print(f"  + {path}", file=sys.stderr)
            return 2
        header = (
            "# Frozen inventory of pre-existing bilingual documentation gaps.\n"
            "# This baseline may only shrink; entries must never be added.\n"
            "# Regenerate only when explicitly adopting a new baseline.\n"
        )
        content = header + "\n".join(gaps) + "\n"

        BASELINE_PATH.parent.mkdir(parents=True, exist_ok=True)

        # The temporary file MUST be in the baseline directory: os.replace()
        # must stay on the same filesystem/volume, including on Windows, where
        # a temporary file in a system-wide tmp directory may be cross-volume.
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=BASELINE_PATH.parent,
            prefix=f".{BASELINE_PATH.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            temporary_path = temporary_file.name
            temporary_file.write(content)
            temporary_file.flush()
            os.fsync(temporary_file.fileno())

        os.replace(temporary_path, BASELINE_PATH)
        temporary_path = None
        print(f"baseline written: {len(gaps)} entries")
        return 0

    except (OSError, subprocess.CalledProcessError, RuntimeError) as exc:
        detail = str(exc)
        if isinstance(exc, subprocess.CalledProcessError):
            stdout = exc.stdout or ""
            stderr = exc.stderr or ""
            detail = (
                f"{exc}; stdout={stdout!r}; stderr={stderr!r}"
            )
        print(f"baseline write refused: {detail}", file=sys.stderr)
        return 2
    finally:
        if temporary_path is not None:
            try:
                os.unlink(temporary_path)
            except FileNotFoundError:
                pass
            except OSError as cleanup_error:
                print(
                    f"baseline write refused: unable to remove temporary file "
                    f"{temporary_path}: {cleanup_error}",
                    file=sys.stderr,
                )


def read_baseline_entries(path: Path) -> set[str] | None:
    """Read one frozen-entry file; comments and blanks are not entries."""
    if not path.is_file():
        return None
    return {
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    }


def read_baseline() -> set[str] | None:
    entries = read_baseline_entries(BASELINE_PATH)
    if entries is None:
        print(f"::error::Required bilingual baseline is missing: {BASELINE_PATH.relative_to(ROOT)}")
    return entries


# --- Copies of the frozen inventory -------------------------------------------
#
# The frozen inventory has exactly one authority: `scripts/ci/baselines/
# bilingual-docs.txt`, the file the `bilingual` ratchet in
# .github/workflows/gates.yml feeds to scripts/ci/gate_ratchet.py. Every other
# file in the tree that carries the same list is a copy. A copy nobody compares
# silently becomes a second pass condition -- AID-2026-172 gated only two of the
# files that carried the list, and by the time this check was widened one review
# snapshot had already drifted to 81 entries (8 absent from the authority, 4
# authority entries absent from it) with nothing red anywhere.
#
# So every copy is declared here with the rule it must satisfy:
#
#   authority   the single gate input
#   live        must hold exactly the authority's entries
#   superset    a register that must contain every authority entry
#   snapshot    a dated record of one revision; must declare that revision
#   historical  must carry BASELINE_COPY_MARKER -- it is not a gate input
#
# A file that carries the inventory and is not declared fails closed unless it
# carries the marker, so a new copy cannot appear without a decision about what
# it is. A declared copy that is not present in the tree is skipped: a file that
# does not exist cannot disagree with anything, and this keeps the check usable
# on fixture trees that carry only the two baselines.
BASELINE_COPY_MARKER = "HISTORICAL — not a gate input"

# The shapes a copy takes in this repository: one path per line, a numbered
# table row, a quoted JSON-string line, or a bulleted item.
BASELINE_COPY_ENTRY_SHAPES = (
    re.compile(r"^(?P<entry>[0-9]{2}-[A-Za-z0-9._/-]+\.[A-Za-z0-9]+)$"),
    re.compile(r"^\|\s*[0-9]{1,3}\s*\|\s*`(?P<entry>[^`]+)`\s*\|"),
    re.compile(r'^"(?P<entry>[^"]+)",?$'),
    re.compile(r"^[-*]\s+`(?P<entry>[^`]+)`$"),
    re.compile(r"^[-*]\s+(?P<entry>[0-9]{2}-[A-Za-z0-9._/-]+\.[A-Za-z0-9]+)$"),
    re.compile(r"^[0-9]{1,3}[.)]\s+`?(?P<entry>[0-9]{2}-[A-Za-z0-9._/-]+\.[A-Za-z0-9]+)`?$"),
)

# A dated scan record declares the revision it was taken at; that declaration is
# what makes it a snapshot rather than a list that someone will later trust.
BASELINE_COPY_SNAPSHOT_DECLARATION = re.compile(
    r"^-\s*(Source revision[\s\S]{0,40}?|扫描源 Commit[\s\S]{0,20}?:)\s*`[0-9a-f]{40}`",
    re.MULTILINE,
)

BASELINE_COPIES: tuple[tuple[str, str, str], ...] = (
    (
        "scripts/ci/baselines/bilingual-docs.txt",
        "authority",
        "the only gate input; read by the `bilingual` ratchet in gates.yml",
    ),
    (
        "scripts/bilingual-baseline.txt",
        "live",
        "read by this gate's frozen-baseline comparison",
    ),
    (
        "14-ai-development/governance-register/evidence/main-paths.json",
        "superset",
        "the governance register of main-branch paths: all 803 of them, of which "
        "the 77 frozen entries are a subset; it is a register, not a list copy",
    ),
    (
        "00-governance/reports/gov-doc-001-full-scan-2026-11-20.md",
        "snapshot",
        "83 findings at source revision 568b847c, dated 2026-11-20; a scan "
        "record, not a gate input",
    ),
    (
        "reviews/bmcp-architecture-followup/BMCP-ARCH-001.en.md",
        "historical",
        "81 findings at frozen base c58878f, measured 2026-11-22; marked, not a "
        "gate input",
    ),
    (
        "reviews/bmcp-architecture-followup/BMCP-ARCH-001.zh-CN.md",
        "historical",
        "the zh-CN side of the same 81-finding snapshot at c58878f; marked, not "
        "a gate input",
    ),
)

# Files larger than this are not inventory copies worth reading on every run.
BASELINE_COPY_MAX_BYTES = 1_500_000


def _display_path(path: Path) -> str:
    """Repository-relative name for a message; the path itself when it is outside ROOT.

    Fixture tests replace ROOT with a temporary directory while the module
    constants keep pointing at this checkout, so a message must never raise
    merely because the two disagree.
    """
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _copy_location(relative: str) -> Path:
    """Resolve one declared copy, honouring the module constants under test.

    A fixture may replace ROOT with a temporary directory and leave the two
    baseline constants pointing at this checkout; the constants still name the
    declared copies, so they are matched by suffix before the ROOT-relative
    fallback is tried.
    """
    candidates = (CI_BASELINE_PATH, BASELINE_PATH)
    for candidate in candidates:
        try:
            if candidate.relative_to(ROOT).as_posix() == relative:
                return candidate
        except ValueError:
            continue
    for candidate in candidates:
        if "/" + relative in candidate.as_posix():
            return candidate
    return ROOT / relative


def _copy_text(relative: str) -> str | None:
    """Read one copy; None when the file is not present in this tree."""
    path = _copy_location(relative)
    if not path.is_file():
        return None
    return path.read_text(encoding="utf-8")


def inventory_entries_in(text: str) -> set[str]:
    """Read the entries a copy lists: bare lines, table rows, JSON strings, bullets."""
    entries: set[str] = set()
    for line in text.splitlines():
        stripped = line.strip()
        for shape in BASELINE_COPY_ENTRY_SHAPES:
            match = shape.match(stripped)
            if match:
                entries.add(match.group("entry"))
                break
    return entries


def _tracked_paths() -> list[str]:
    """Tracked paths, or none when this tree is not a Git checkout (fixtures)."""
    try:
        completed = subprocess.run(
            ["git", "ls-files", "-z"], cwd=ROOT, check=True, capture_output=True
        )
    except (OSError, subprocess.CalledProcessError):
        return []
    return [
        chunk.decode("utf-8", "surrogateescape")
        for chunk in completed.stdout.split(b"\0")
        if chunk
    ]


def _undeclared_copies(authority: set[str], declared: set[str]) -> list[tuple[str, int]]:
    """Every other tracked file that carries most of the frozen inventory."""
    threshold = max(1, (len(authority) + 1) // 2)
    found: list[tuple[str, int]] = []
    for relative in sorted(_tracked_paths()):
        if relative in declared:
            continue
        path = ROOT / relative
        try:
            if not path.is_file() or path.stat().st_size > BASELINE_COPY_MAX_BYTES:
                continue
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        matched = len(inventory_entries_in(text) & authority)
        if matched >= threshold:
            found.append((relative, matched))
    return found


def check_baseline_copies_agree() -> list[str]:
    """Fail when any copy of the frozen inventory diverges from the authority.

    `scripts/ci/baselines/bilingual-docs.txt` is the single authority. Every
    other file that carries the same list is compared against it by the role
    declared in BASELINE_COPIES:

    * `live` copies must hold exactly the authority's entries. Each entry that
      is on one side and not the other is reported on its own.
    * `superset` registers must contain every authority entry.
    * `snapshot` records must still declare the revision they were taken at.
    * `historical` snapshots must carry BASELINE_COPY_MARKER; their measured
      drift against the authority is printed as a notice, not as an error,
      because they are not gate inputs.
    * any undeclared file that carries the inventory fails closed unless it
      carries the marker, so a new copy cannot appear without a decision.

    This adds no new pass condition to any existing gate: the authority and the
    live copy are equal on main, so the outcome is exactly what it was before.
    It refuses to let a copy disagree, and refuses to let a copy exist that the
    tree has not declared.
    """
    authority = read_baseline_entries(CI_BASELINE_PATH)
    if authority is None:
        return [
            "Required bilingual ratchet baseline is missing: "
            f"{_display_path(CI_BASELINE_PATH)}"
        ]
    authority_label = _display_path(CI_BASELINE_PATH)

    errors: list[str] = []
    declared = {relative for relative, _role, _reason in BASELINE_COPIES}
    for relative, role, _reason in BASELINE_COPIES:
        if role == "authority":
            continue
        if role == "live":
            entries = read_baseline_entries(_copy_location(relative))
            if entries is None:
                errors.append(f"Required bilingual baseline is missing: {relative}")
                continue
            for path in sorted(entries - authority):
                errors.append(
                    "Bilingual baseline copies disagree; present only in "
                    f"{relative}: {path}"
                )
            for path in sorted(authority - entries):
                errors.append(
                    "Bilingual baseline copies disagree; present only in "
                    f"{authority_label}: {path}"
                )
            continue

        text = _copy_text(relative)
        if text is None:
            continue
        entries = inventory_entries_in(text)
        if role == "superset":
            for path in sorted(authority - entries):
                errors.append(
                    f"Frozen inventory entry absent from this register: "
                    f"{relative}: {path}"
                )
        elif role == "snapshot":
            if not BASELINE_COPY_SNAPSHOT_DECLARATION.search(text):
                errors.append(
                    f"{relative} carries the frozen inventory but no longer "
                    "declares the source revision it was taken at; a scan "
                    "record without its revision is a list someone will trust"
                )
        elif role == "historical":
            if BASELINE_COPY_MARKER not in text:
                errors.append(
                    f"{relative} carries the frozen inventory but is not marked "
                    f"'{BASELINE_COPY_MARKER}'"
                )
                continue
            print(
                f"::notice::{relative}: '{BASELINE_COPY_MARKER}'; lists "
                f"{len(entries)} inventory-shaped entries file-wide, "
                f"{len(entries - authority)} of them absent from "
                f"{authority_label}, and "
                f"{len(authority - entries)} authority entries absent here -- "
                "informational only, never a pass condition"
            )

    for relative, matched in _undeclared_copies(authority, declared):
        text = (ROOT / relative).read_text(encoding="utf-8")
        if BASELINE_COPY_MARKER in text:
            print(
                f"::notice::{relative}: undeclared snapshot marked "
                f"'{BASELINE_COPY_MARKER}'; {matched} entries -- informational only"
            )
            continue
        errors.append(
            f"{relative} carries {matched} of the {len(authority)} frozen "
            f"inventory entries but is not a declared copy; make it match "
            f"{authority_label} or mark it '{BASELINE_COPY_MARKER}'"
        )
    return errors


def changed_status() -> dict[str, str]:
    """Return changed paths and their A/M/D status without rename collapsing."""
    base = os.environ.get("BASE_SHA", "")
    head = os.environ.get("HEAD_SHA", "")
    if not base or not head:
        raise RuntimeError("BASE_SHA and HEAD_SHA are required")
    raw = subprocess.check_output(
        ["git", "diff", "--name-status", "--no-renames", f"{base}...{head}"],
        cwd=ROOT,
        encoding=GIT_TEXT_ENCODING,
        errors="replace",
    )
    result: dict[str, str] = {}
    for line in raw.splitlines():
        fields = line.split("\t", 1)
        if len(fields) != 2 or fields[0] not in {"A", "M", "D"}:
            raise RuntimeError(f"Unexpected name-status record: {line!r}")
        result[fields[1]] = fields[0]
    return result


def changed_paths() -> set[str]:
    """Compatibility set view for existing callers."""
    return set(changed_status())


CATCH_UP_DECLARATION_RE = re.compile(
    r"^BILINGUAL-CATCH-UP:\s+"
    r"source=(\S+)\s+"
    r"counterpart=(\S+)\s*$"
)


LINK_REPAIR_DECLARATION_RE = re.compile(
    r"^BILINGUAL-LINK-REPAIR:\s+"
    r"source=(\S+)\s+"
    r"counterparts=(\S+)\s*$"
)


def parse_link_repair_declarations(
    body: str,
) -> tuple[dict[str, list[str]], list[str]]:
    """Parse explicit canonical-document link-only repair declarations."""
    declarations: dict[str, list[str]] = {}
    errors: list[str] = []

    for line_number, line in enumerate(body.splitlines(), start=1):
        if not line.startswith("BILINGUAL-LINK-REPAIR:"):
            continue

        match = LINK_REPAIR_DECLARATION_RE.fullmatch(line)
        if match is None:
            errors.append(
                f"Malformed BILINGUAL-LINK-REPAIR declaration at PR-body "
                f"line {line_number}"
            )
            continue

        source, counterparts_field = match.groups()

        if source in declarations:
            errors.append(
                f"Duplicate BILINGUAL-LINK-REPAIR declaration for {source}"
            )
            continue

        counterparts = counterparts_field.split(",")

        if (
            not counterparts
            or any(not path for path in counterparts)
            or len(counterparts) != len(set(counterparts))
        ):
            errors.append(
                f"Malformed BILINGUAL-LINK-REPAIR counterpart list for "
                f"{source}"
            )
            continue

        declarations[source] = counterparts

    return declarations, errors


def parse_catch_up_declarations(
    body: str,
) -> tuple[dict[str, str], list[str]]:
    """Parse explicit one-sided translation catch-up declarations."""
    declarations: dict[str, str] = {}
    errors: list[str] = []

    for line_number, line in enumerate(body.splitlines(), start=1):
        if not line.startswith("BILINGUAL-CATCH-UP:"):
            continue

        match = CATCH_UP_DECLARATION_RE.fullmatch(line)
        if match is None:
            errors.append(
                f"Malformed BILINGUAL-CATCH-UP declaration at PR-body "
                f"line {line_number}"
            )
            continue

        source, counterpart = match.groups()
        if source in declarations:
            errors.append(
                f"Duplicate BILINGUAL-CATCH-UP declaration for {source}"
            )
            continue

        declarations[source] = counterpart

    return declarations, errors


def _blob_at(revision: str, path: str) -> str | None:
    """Return the git blob id of path at revision, or None when absent."""
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--verify", f"{revision}:{path}"],
            cwd=ROOT,
            encoding=GIT_TEXT_ENCODING,
            errors="replace",
            stderr=subprocess.DEVNULL,
        ).strip() or None
    except subprocess.CalledProcessError:
        return None


def check_side_by_side_catch_up(
    source: str,
    counterpart: str,
    changed: set[str],
    statuses: dict[str, str],
) -> str | None:
    """Return None when the catch-up is verifiable, else the failure reason.

    The declared version is not trusted and is not supplied by the author:
    both blobs are read from the object database, so a rebase cannot leave a
    stale declaration behind and a PR cannot edit both sides and call it a
    catch-up.
    """
    if not (source.endswith(".zh-CN.md") or source.endswith(".en.md")):
        return "source is not a translation file (.zh-CN.md or .en.md)"

    if source not in changed:
        return "source is not changed in this PR"

    if statuses.get(source) == "D":
        return "source is deleted in this PR"

    if counterpart in changed:
        return "counterpart is also changed in this PR"

    if side_by_side_partner(source) != counterpart:
        return "declared counterpart does not match side-by-side partner"

    base = os.environ.get("BASE_SHA", "")
    head = os.environ.get("HEAD_SHA", "")
    if not base or not head:
        return "BASE_SHA and HEAD_SHA must both be set"

    base_blob = _blob_at(base, counterpart)
    if base_blob is None:
        return "counterpart does not exist at PR base"

    head_blob = _blob_at(head, counterpart)
    if head_blob is None:
        return "counterpart does not exist at PR HEAD"

    if base_blob != head_blob:
        return "counterpart blob changed between PR base and HEAD"

    return None


def valid_side_by_side_catch_up(
    source: str,
    counterpart: str,
    changed: set[str],
    statuses: dict[str, str],
) -> bool:
    """Boolean view of check_side_by_side_catch_up for callers and tests."""
    return check_side_by_side_catch_up(source, counterpart, changed, statuses) is None


MARKDOWN_LINK_TARGET_RE = re.compile(
    r"(\]\()(<[^>\r\n]*>|[^\s)]+)"
)


def _text_at(revision: str, path: str) -> str | None:
    """Return file contents from a Git revision, or None when absent."""
    try:
        return subprocess.check_output(
            ["git", "show", f"{revision}:{path}"],
            cwd=ROOT,
            encoding=GIT_TEXT_ENCODING,
            errors="replace",
            stderr=subprocess.DEVNULL,
        )
    except subprocess.CalledProcessError:
        return None


def _normalised_link_repair_lines(body: str) -> list[str]:
    """Remove only inline Markdown link targets, preserving all other text."""
    return [
        MARKDOWN_LINK_TARGET_RE.sub(r"\1<LINK-TARGET>", line)
        for line in body.splitlines()
    ]


def check_link_only_repair(
    source: str,
    counterparts: list[str],
    changed: set[str],
    statuses: dict[str, str],
) -> str | None:
    """Verify a canonical-document link-only repair using Git objects.

    The declaration is untrusted. Both the source content and every
    counterpart are independently verified against BASE_SHA and HEAD_SHA.
    """
    # This exception is exclusively for root canonical Markdown documents.
    if (
        source.startswith(("docs/", "14-ai-development/"))
        or not source.endswith(".md")
    ):
        return "source is not a root canonical Markdown document"

    if source not in changed:
        return "source is not changed in this PR"

    if statuses.get(source) == "D":
        return "source is deleted in this PR"

    expected = [
        f"docs/en/{source}",
        f"docs/zh-CN/{source}",
    ]

    if len(counterparts) != len(expected) or set(counterparts) != set(expected):
        return (
            "declared counterparts do not exactly match the required "
            "English and Chinese mirrors"
        )

    if not expected:
        return "source has no required bilingual counterparts"

    for counterpart in expected:
        if counterpart in changed:
            return f"counterpart is changed in this PR: {counterpart}"

        base_blob = _blob_at(
            os.environ.get("BASE_SHA", ""),
            counterpart,
        )
        head_blob = _blob_at(
            os.environ.get("HEAD_SHA", ""),
            counterpart,
        )

        if base_blob is None:
            return f"counterpart does not exist at PR base: {counterpart}"

        if head_blob is None:
            return f"counterpart does not exist at PR HEAD: {counterpart}"

        if base_blob != head_blob:
            return (
                f"counterpart blob changed between PR base and HEAD: "
                f"{counterpart}"
            )

    base = os.environ.get("BASE_SHA", "")
    head = os.environ.get("HEAD_SHA", "")

    if not base or not head:
        return "BASE_SHA and HEAD_SHA must both be set"

    base_blob = _blob_at(base, source)
    head_blob = _blob_at(head, source)

    if base_blob is None:
        return "source does not exist at PR base"

    if head_blob is None:
        return "source does not exist at PR HEAD"

    base_text = _text_at(base, source)
    head_text = _text_at(head, source)

    if base_text is None or head_text is None:
        return "source contents cannot be read from Git object database"

    base_lines = _normalised_link_repair_lines(base_text)
    head_lines = _normalised_link_repair_lines(head_text)

    if len(base_lines) != len(head_lines):
        return "source line count changed outside a link-only repair"

    if base_lines != head_lines:
        return (
            "source contains changes outside Markdown link targets; "
            "normalised line sequences differ"
        )

    return None


def valid_link_only_repair(
    source: str,
    counterparts: list[str],
    changed: set[str],
    statuses: dict[str, str],
) -> bool:
    """Boolean view of check_link_only_repair for callers and tests."""
    return (
        check_link_only_repair(
            source,
            counterparts,
            changed,
            statuses,
        )
        is None
    )


def check_counterpart_requirement(
    source: str,
    counterparts: list[str],
    changed: set[str],
    statuses: dict[str, str],
    exception: bool,
    catch_up_declaration: str | None = None,
) -> list[str]:
    """Require paired edits, with a verified side-by-side translation catch-up."""
    if exception:
        return []

    required = [source, *counterparts]

    if any(path not in changed for path in required):
        catch_up_failure = "no catch-up declaration"

        if len(counterparts) == 1 and catch_up_declaration is not None:
            if catch_up_declaration != counterparts[0]:
                catch_up_failure = (
                    "declared counterpart does not match side-by-side partner"
                )
            else:
                reason = check_side_by_side_catch_up(
                    source,
                    counterparts[0],
                    changed,
                    statuses,
                )
                if reason is None:
                    # The changed translation side is required; the verified
                    # counterpart is unchanged and identical at base and HEAD.
                    required = [source]
                    catch_up_failure = None
                else:
                    catch_up_failure = reason

        if catch_up_failure is not None:
            if catch_up_declaration is None:
                return [
                    f"{source} requires all counterparts changed in this PR: "
                    + ", ".join(required)
                ]
            return [
                f"{source} has an invalid BILINGUAL-CATCH-UP declaration: "
                + catch_up_failure
            ]
    deleted = [path for path in required if statuses.get(path) == "D"]
    if deleted and len(deleted) != len(required):
        return [
            f"{source} has an unpaired deletion; all related paths must move together or remain present"
        ]
    # Complete removals are not balanced by counting unrelated additions.
    # The independent root-departure check rejects normative-source deletion
    # and renames leaving NORMATIVE_ROOTS; mirror-only pairs remain unaffected.
    if len(deleted) == len(required):
        return []
    return [
        f"Counterpart file must exist for {source}: {path}"
        for path in required if not (ROOT / path).is_file()
    ]


def _is_normative_root_path(path: str) -> bool:
    parts = Path(path).parts
    return len(parts) >= 2 and parts[0] in NORMATIVE_ROOTS


PUSH_DECLARATION_NOT_APPLICABLE = (
    "NOT_APPLICABLE (push event): BILINGUAL-MANIFEST and BILINGUAL-EXCEPTION are "
    "pull-request body declarations and a push payload carries no body to read. "
    "The required pull_request run judges them; the structural checks below still "
    "run, so an unpaired or unregistered change still fails."
)

PUSH_DECLARATION_NOTICE = (
    "::notice::push event: PR body manifest requirement is not applicable; pairing checks still enforced"
)


def declaration_applicable() -> bool:
    """False only for a push, the one event that cannot carry a PR body.

    Every other event, and every unset or unknown event name, keeps the
    fail-closed path: an absent declaration is an error, not a skip.
    """
    return os.environ.get("GITHUB_EVENT_NAME", "").strip() != "push"


_COMPLETE_MANIFEST_LINES = frozenset({
    "BILINGUAL-MANIFEST: COMPLETE",
    "- Manifest: BILINGUAL-MANIFEST: COMPLETE",
})
_APPROVED_EXCEPTION_LINES = frozenset({
    "BILINGUAL-EXCEPTION: APPROVED",
    "- Manifest: BILINGUAL-EXCEPTION: APPROVED",
})
_REQUIRED_MANIFEST_ATTRIBUTION_LABELS = (
    "Semantic parity reviewed by:",
    "Pairs covered:",
)
_MANIFEST_PLACEHOLDER_TOKEN_RE = re.compile(
    r"(?:^|[\s:/,;()\[\]\-_])"
    r"(?:TBD|TODO|PENDING|N/A|NONE|PLACEHOLDER|UNVERIFIED|WIP|FIXME)"
    r"(?:$|[\s:/,;()\[\]\-_])",
    re.IGNORECASE,
)
_MANIFEST_PLACEHOLDER_ZH_TOKENS = ("待定", "待审", "未审", "占位")
_MANIFEST_ANGLE_TEMPLATE_RE = re.compile(r"<[A-Za-z0-9_\u4e00-\u9fff][^>]*>")
_FENCE_OPEN_RE = re.compile(r"^(`{3,}|~{3,})")
_PAIRS_COVERED_ALL_RE = re.compile(r"^all pairs(?: in this pr)?$", re.IGNORECASE)
_PAIRS_COVERED_SPLIT_RE = re.compile(r"\s*(?:<->|↔|;|,)\s*")
_PAIRS_COVERED_ITEM_RE = re.compile(
    r"^[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)+\.[A-Za-z0-9]+(?:\s*\([^)]+\))?$"
)


def _iter_non_fenced_lines(body: str) -> list[str]:
    """Return visible lines outside Markdown code blocks and HTML comments."""
    non_fenced: list[str] = []
    fence_char: str | None = None
    fence_len = 0
    for line in body.splitlines():
        stripped = line.strip()
        if fence_char is None:
            match = _FENCE_OPEN_RE.match(stripped)
            if match:
                marker = match.group(1)
                fence_char = marker[0]
                fence_len = len(marker)
                continue
            if line.startswith("    ") or line.startswith("\t"):
                continue
            non_fenced.append(line)
        else:
            if (
                stripped
                and all(ch == fence_char for ch in stripped)
                and len(stripped) >= fence_len
            ):
                fence_char = None
                fence_len = 0
    cleaned = re.sub(r"<!--.*?-->", "", "\n".join(non_fenced), flags=re.DOTALL)
    return cleaned.splitlines()


def _is_placeholder_value(value: str) -> bool:
    stripped = value.strip()
    if not stripped:
        return True
    if _MANIFEST_ANGLE_TEMPLATE_RE.search(stripped):
        return True
    if _MANIFEST_PLACEHOLDER_TOKEN_RE.search(stripped):
        return True
    if any(token in stripped for token in _MANIFEST_PLACEHOLDER_ZH_TOKENS):
        return True
    return False


def _is_valid_pairs_covered_value(value: str) -> bool:
    stripped = value.strip()
    if _PAIRS_COVERED_ALL_RE.fullmatch(stripped):
        return True
    if ".." in stripped:
        return False
    items = [item.strip() for item in _PAIRS_COVERED_SPLIT_RE.split(stripped) if item.strip()]
    if not items:
        return False
    return all(_PAIRS_COVERED_ITEM_RE.fullmatch(item) is not None for item in items)


def parse_complete_manifest(body: str) -> tuple[bool, list[str]]:
    """Parse line-anchored BILINGUAL-MANIFEST: COMPLETE declarations.

    Rejects substring/prose mentions (e.g. negations or unfilled PR templates)
    and duplicate declarations, and ignores Markdown fenced code blocks.
    Attribution lines are validated only when BILINGUAL-MANIFEST: COMPLETE is
    declared, so non-COMPLETE PRs using the default PR template are not
    blocked; when COMPLETE is declared, requires exactly one non-placeholder
    '- Semantic parity reviewed by:' line and one structurally valid
    '- Pairs covered:' line (fail-closed).
    """
    errors: list[str] = []
    lines = _iter_non_fenced_lines(body)
    matches = [line.strip() for line in lines if line.strip() in _COMPLETE_MANIFEST_LINES]

    if not matches:
        return False, errors

    if len(matches) > 1:
        errors.append(
            "Duplicate 'BILINGUAL-MANIFEST: COMPLETE' declaration in PR body; "
            "at most one line-anchored declaration is allowed."
        )
        return False, errors

    attr_counts: dict[str, int] = {}
    for label in _REQUIRED_MANIFEST_ATTRIBUTION_LABELS:
        prefix = f"- {label}"
        found = 0
        for line in lines:
            stripped = line.strip()
            if stripped.startswith(prefix):
                found += 1
                value = stripped.split(":", 1)[1].strip()
                if _is_placeholder_value(value):
                    errors.append(
                        f"Invalid '{label}' attribution in PR body: "
                        "must provide a concrete non-placeholder value."
                    )
                elif (
                    label == "Pairs covered:"
                    and not _is_valid_pairs_covered_value(value)
                ):
                    errors.append(
                        "Invalid 'Pairs covered:' attribution in PR body: "
                        "must specify concrete repository file path(s) or "
                        "'all pairs in this PR'."
                    )
        attr_counts[label] = found
        if found > 1:
            errors.append(
                f"Duplicate '- {label}' attribution in PR body; "
                "at most one value per attribution field is allowed."
            )

    for label in _REQUIRED_MANIFEST_ATTRIBUTION_LABELS:
        if attr_counts[label] == 0:
            errors.append(
                f"Missing required '- {label}' attribution in PR body for "
                "'BILINGUAL-MANIFEST: COMPLETE' declaration."
            )
    if not errors:
        return True, errors

    return False, errors


def manifest_status(body: str) -> tuple[bool, bool]:
    """Return (COMPLETE manifest declared, fully documented exception approved).

    A push event has no PR body, so a push caller passes "": both values are
    false, and main() reports the declaration check as NOT_APPLICABLE for that
    event instead of reading that absence as an error.
    """
    complete, _ = parse_complete_manifest(body)
    return complete, approved_exception(body)


def declaration_errors(
    changed: set[str],
    complete: bool,
    exception: bool,
) -> list[str]:
    """Report changes whose required PR-body declaration is absent.

    Strict by construction: with no COMPLETE manifest and no approved exception,
    a documentation or normative source change fails. main() decides whether the
    event can carry a body at all; a push cannot, so that event reports
    NOT_APPLICABLE instead of calling this.
    """
    errors: list[str] = []

    bilingual_doc_changes = any(
        path.startswith("docs/en/") or path.startswith("docs/zh-CN/")
        or path in {"docs/README.md", "docs/translation-status.md"}
        for path in changed
    )
    if bilingual_doc_changes and not complete and not exception:
        errors.append(
            "Bilingual guide/spec files changed but PR body lacks the explicit "
            "COMPLETE manifest status or a fully documented approved exception."
        )

    normative_changes = normative_markdown_changes(changed)
    if normative_changes and not complete and not exception:
        errors.append(
            "Normative source files changed but PR body lacks "
            "'BILINGUAL-MANIFEST: COMPLETE' or a fully documented "
            "'BILINGUAL-EXCEPTION: APPROVED': "
            + ", ".join(normative_changes)
        )

    return errors


def normative_markdown_changes(changed: set[str]) -> list[str]:
    """Normative Markdown sources in this change whose pairing is enforced."""
    normative_changes: list[str] = []
    for path in sorted(changed):
        parts = Path(path).parts
        if len(parts) >= 2 and parts[0] in NORMATIVE_ROOTS:
            if Path(path).suffix.lower() in EXEMPT_SUFFIXES:
                continue
            if path.startswith(PAIR_EXEMPT_PREFIXES):
                continue
            if Path(path).suffix.lower() == ".md":
                normative_changes.append(path)
    return normative_changes


def check_normative_root_departures(exception: bool) -> list[str]:
    """Reject normative-source deletions and renames leaving NORMATIVE_ROOTS."""
    if exception:
        return []
    base = os.environ.get("BASE_SHA", "")
    head = os.environ.get("HEAD_SHA", "")
    if not base or not head:
        raise RuntimeError("BASE_SHA and HEAD_SHA are required")
    raw = subprocess.check_output(
        ["git", "diff", "--name-status", "-M", f"{base}...{head}"],
        cwd=ROOT,
        encoding=GIT_TEXT_ENCODING,
        errors="replace",
    )
    errors: list[str] = []
    for line in raw.splitlines():
        fields = line.split("\t")
        if len(fields) == 2 and fields[0] == "D":
            old_path = fields[1]
            if _is_normative_root_path(old_path):
                errors.append(
                    f"Normative source left NORMATIVE_ROOTS by deletion: {old_path}; "
                    "use BILINGUAL-EXCEPTION: APPROVED"
                )
        elif len(fields) == 3 and fields[0].startswith("R"):
            old_path, new_path = fields[1], fields[2]
            if _is_normative_root_path(old_path) and not _is_normative_root_path(new_path):
                errors.append(
                    f"Normative source moved outside NORMATIVE_ROOTS: "
                    f"{old_path} -> {new_path}; use BILINGUAL-EXCEPTION: APPROVED"
                )
        elif len(fields) != 2 or fields[0] not in {"A", "M"}:
            if not (len(fields) == 3 and fields[0].startswith("R")):
                raise RuntimeError(f"Unexpected name-status record: {line!r}")
    return errors


def approved_exception(body: str) -> bool:
    lines = _iter_non_fenced_lines(body)
    matches = [line.strip() for line in lines if line.strip() in _APPROVED_EXCEPTION_LINES]
    if len(matches) != 1:
        return False
    labels = (
        "Exception Owner:", "Authoritative language/version:",
        "Missing counterpart path:", "Exact source revision:",
        "Due date (YYYY-MM-DD", "Tracking Issue/PR:",
        "Approval evidence",
    )
    values: dict[str, str] = {}
    for label in labels:
        value = ""
        for line in lines:
            if line.strip().startswith("- " + label):
                value = line.split(":", 1)[1].strip() if ":" in line else ""
                break
        values[label] = value
    if not all(values.values()):
        return False
    if any(value.upper() in {"TBD", "TODO", "N/A", "PENDING"} for value in values.values()):
        return False
    due = values["Due date (YYYY-MM-DD"][:10]
    try:
        date.fromisoformat(due)
    except ValueError:
        return False
    return True


def check_policy_inheritance(body: str, changed: set[str]) -> list[str]:
    """Validate declaration syntax and consistency, not remote authority."""
    errors: list[str] = []
    marker = "POLICY-INHERITANCE-DECLARATION"
    fields = (
        "Policy ID",
        "Inherited Version",
        "Authoritative Repository",
        "Approved Source Commit",
        "Policy Blob SHA",
        "Inheritance State",
    )
    lines = body.splitlines()
    starts = [i for i, line in enumerate(lines) if line.strip() == marker]

    # This checks parseability and internal consistency only. It does not
    # resolve the authoritative repository remotely. Reviewers or a later CI
    # step must independently recompute the actual policy blob SHA.
    if not starts:
        if any(p.startswith("00-governance/") for p in changed):
            errors.append(
                "POLICY-INHERITANCE-DECLARATION missing for 00-governance changes."
            )
        return errors

    if len(starts) != 1:
        errors.append(
            "PR body must contain exactly one POLICY-INHERITANCE-DECLARATION block."
        )
        return errors

    values: dict[str, str] = {}
    for line in lines[starts[0] + 1:]:
        stripped = line.strip()
        if stripped == "===END":
            break
        if stripped.startswith("- ") and ":" in stripped:
            label, value = stripped[2:].split(":", 1)
            label, value = label.strip(), value.strip()
            if label in fields:
                if label in values:
                    errors.append(
                        f"POLICY-INHERITANCE-DECLARATION duplicate field: {label}."
                    )
                values[label] = value

    for field in fields:
        if field not in values:
            errors.append(
                f"POLICY-INHERITANCE-DECLARATION missing required field: {field}."
            )

    state = values.get("Inheritance State", "")
    if state not in {"PENDING", "INHERITED", "NOT_APPLICABLE"}:
        errors.append(
            "Inheritance State must be PENDING, INHERITED, or NOT_APPLICABLE."
        )

    if values.get("Policy ID") != "GOV-DOC-001":
        errors.append("Policy ID must equal GOV-DOC-001.")

    evidence_fields = (
        "Inherited Version",
        "Authoritative Repository",
        "Approved Source Commit",
        "Policy Blob SHA",
    )
    placeholders = {"TBD", "TODO", "N/A", "PENDING"}

    if state == "PENDING":
        for field in evidence_fields:
            if values.get(field) != "NOT_RECORDED":
                errors.append(
                    f"{field} must be explicitly NOT_RECORDED when Inheritance State is PENDING."
                )

    elif state == "NOT_APPLICABLE":
        for field in evidence_fields:
            if values.get(field, "").upper() in {"TBD", "TODO", "N/A"}:
                errors.append(
                    f"{field} must not be TBD, TODO, or N/A when Inheritance State is NOT_APPLICABLE."
                )
        if not values.get("Authoritative Repository", "").strip():
            errors.append(
                "Authoritative Repository must be non-empty when Inheritance State is NOT_APPLICABLE."
            )

    elif state == "INHERITED":
        for field in evidence_fields:
            value = values.get(field, "")
            if not value or value.upper() in placeholders:
                errors.append(
                    f"{field} must not be empty or a placeholder when Inheritance State is INHERITED."
                )

        for field in ("Approved Source Commit", "Policy Blob SHA"):
            if not re.fullmatch(r"[0-9a-fA-F]{40}", values.get(field, "")):
                errors.append(
                    f"{field} must be a 40-character hexadecimal SHA when Inheritance State is INHERITED."
                )

        commit = values.get("Approved Source Commit", "").lower()
        blob = values.get("Policy Blob SHA", "").lower()
        if re.fullmatch(r"[0-9a-f]{40}", commit) and blob == commit:
            errors.append(
                "Policy Blob SHA must differ from Approved Source Commit."
            )

    return errors


def check_prompt_library() -> list[str]:
    """Validate the canonical global/Owner prompt library structure and metadata."""
    errors: list[str] = []
    prompt_root = ROOT / "prompts"
    required = [
        prompt_root / "README.md",
        prompt_root / "global-project-developer.md",
        prompt_root / "global-architecture-reviewer.md",
        prompt_root / "global-bilingual-documentation.md",
    ]
    for owner in "ABCDEFGHI":
        owner_dir = prompt_root / owner
        required.extend(
            owner_dir / name
            for name in (
                "owner-charter.md",
                "phase-3-remediation.md",
                "technology-review.md",
            )
        )

    seen_ids: dict[str, str] = {}
    for path in required:
        rel = path.relative_to(ROOT).as_posix()
        if not path.is_file():
            errors.append(f"Required prompt library file is missing: {rel}")
            continue
        content = path.read_text(encoding="utf-8").strip()
        if len(content) < 250:
            errors.append(f"Required prompt library file is empty or incomplete: {rel}")
            continue

        prompt_id_match = re.search(
            r"^(?:- )?(?:Prompt ID|Library ID):\s*([A-Za-z0-9._-]+)\s*$",
            content,
            re.MULTILINE,
        )
        version_match = re.search(
            r"^(?:- )?Version:\s*([^\r\n]+)$", content, re.MULTILINE
        )
        status_match = re.search(
            r"^(?:- )?Status:\s*(.+)$", content, re.MULTILINE
        )
        if not prompt_id_match:
            errors.append(f"Prompt ID / Library ID metadata missing: {rel}")
        else:
            prompt_id = prompt_id_match.group(1)
            if prompt_id in seen_ids:
                errors.append(
                    f"Duplicate prompt identifier {prompt_id}: "
                    f"{seen_ids[prompt_id]} and {rel}"
                )
            seen_ids[prompt_id] = rel
        if not version_match:
            errors.append(f"Version metadata missing: {rel}")
        if not status_match:
            errors.append(f"Status metadata missing: {rel}")

    # Owner-specific prompts must remain inside their matching Owner directory.
    for owner in "ABCDEFGHI":
        charter = prompt_root / owner / "owner-charter.md"
        if charter.is_file():
            content = charter.read_text(encoding="utf-8")
            if not re.search(rf"Owner:\s*{owner}\b", content):
                errors.append(
                    f"Owner charter does not declare its directory Owner {owner}: "
                    f"prompts/{owner}/owner-charter.md"
                )

    return errors


def side_by_side_partner(source: str) -> str | None:
    """Conventional side-by-side counterpart, accepted in every normative root."""
    if source.endswith(".en.md"):
        stem = source[: -len(".en.md")]
        for cand in (stem + ".zh-CN.md", stem + ".md"):
            if cand != source and (ROOT / cand).is_file():
                return cand
    elif source.endswith(".zh-CN.md"):
        stem = source[: -len(".zh-CN.md")]
        for cand in (stem + ".en.md", stem + ".md"):
            if cand != source and (ROOT / cand).is_file():
                return cand
    elif source.endswith(".md"):
        stem = source[: -len(".md")]
        for cand in (stem + ".en.md", stem + ".zh-CN.md"):
            if cand != source and (ROOT / cand).is_file():
                return cand
    return None


def mirror_partner(source: str) -> str | None:
    """docs/en or root mirror counterpart for a 14-ai-development path."""
    if source.startswith("14-ai-development/"):
        en = "docs/en/" + source
        if (ROOT / en).is_file():
            return en
    if source.startswith("docs/en/14-ai-development/"):
        rest = source[len("docs/en/") :]
        if (ROOT / rest).is_file():
            return rest
        zh = "docs/zh-CN/" + rest
        if (ROOT / zh).is_file():
            return zh
    if source.startswith("docs/zh-CN/14-ai-development/"):
        rest = source[len("docs/zh-CN/") :]
        if (ROOT / rest).is_file():
            return rest
        en = "docs/en/" + rest
        if (ROOT / en).is_file():
            return en
    return None


def counterpart_14(source: str) -> str | None:
    """The single counterpart path for a 14-ai-development source, or None."""
    return side_by_side_partner(source) or mirror_partner(source)


def check_mirror_pairing(changed, statuses, exception):
    # type: (set[str], dict[str, str], bool) -> list[str]
    """A docs/en or docs/zh-CN change must update both sides in the same PR."""
    errors = []
    for path in sorted(changed):
        if path.startswith("docs/en/14-ai-development/"):
            counterpart = counterpart_14(path)
            if counterpart is None:
                if not exception:
                    errors.append(
                        f"{path} changed but no counterpart is resolvable "
                        "(root source or docs/zh-CN mirror); pair it or use "
                        "a documented BILINGUAL-EXCEPTION"
                    )
                continue
            errors.extend(check_counterpart_requirement(path, [counterpart], changed, statuses, exception))
        elif path.startswith("docs/zh-CN/14-ai-development/"):
            counterpart = counterpart_14(path)
            if counterpart is None:
                if not exception:
                    errors.append(
                        f"{path} changed but no counterpart is resolvable "
                        "(root source or docs/en mirror); pair it or use "
                        "a documented BILINGUAL-EXCEPTION"
                    )
                continue
            if counterpart not in changed and not exception:
                errors.append(f"{path} changed without paired change {counterpart}")
        elif path.startswith("docs/en/"):
            counterpart = "docs/zh-CN/" + path[len("docs/en/"):]
            errors.extend(check_counterpart_requirement(
                path, [counterpart], changed, statuses, exception
            ))
        elif path.startswith("docs/zh-CN/"):
            counterpart = "docs/en/" + path[len("docs/zh-CN/"):]
            errors.extend(check_counterpart_requirement(
                path, [counterpart], changed, statuses, exception
            ))
    return errors


def check_normative_pairing(
    normative_changes,
    changed,
    statuses,
    complete,
    exception,
    catch_up_declarations=None,
    link_repair_declarations=None,
):
    # type: (
    #     list[str], set[str], dict[str, str], bool, bool,
    #     dict[str, str] | None, dict[str, list[str]] | None
    # ) -> list[str]
    """Normative changes need paired counterparts (or an explicit exemption)."""
    errors = []

    link_repair_declarations = link_repair_declarations or {}

    valid_link_repairs = set()

    # Validate every declaration, including declarations for sources
    # that are not normative changes in this PR.
    for source, counterparts in link_repair_declarations.items():
        reason = check_link_only_repair(
            source,
            counterparts,
            changed,
            statuses,
        )

        if reason is None:
            valid_link_repairs.add(source)
        else:
            errors.append(
                f"{source} has an invalid BILINGUAL-LINK-REPAIR "
                f"declaration: {reason}"
            )

    if not (normative_changes and complete):
        return errors
    for source in normative_changes:
        # A verified link-only repair does not change bilingual content.
        # It therefore needs no paired mirror edits.
        if source in valid_link_repairs:
            continue
        if source in EMBEDDED_BILINGUAL_SOURCES:
            continue
        if source.startswith(PAIR_EXEMPT_PREFIXES):
            continue
        if source.startswith("14-ai-development/"):
            if Path(source).suffix.lower() not in PAIR_ENFORCED_SUFFIXES:
                continue
            partner = counterpart_14(source)
            if partner is None:
                errors.append(
                    f"{source} has no resolvable bilingual counterpart "
                    "(side-by-side .en.md/.zh-CN.md or docs/en mirror); "
                    "pair it, register it in EMBEDDED_BILINGUAL_SOURCES, "
                    "or use a documented BILINGUAL-EXCEPTION"
                )
                continue
            errors.extend(
                check_counterpart_requirement(
                    source, [partner], changed, statuses, exception,
                    catch_up_declaration=(catch_up_declarations or {}).get(source),
                )
            )
            continue
        partner = side_by_side_partner(source)
        if partner is not None:
            errors.extend(
                check_counterpart_requirement(
                    source, [partner], changed, statuses, exception,
                    catch_up_declaration=(catch_up_declarations or {}).get(source),
                )
            )
            continue

        en = f"docs/en/{source}"
        zh = f"docs/zh-CN/{source}"
        errors.extend(check_counterpart_requirement(source, [en, zh], changed, statuses, exception))
    return errors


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
    complete, manifest_errors = parse_complete_manifest(body)

    push_event = not declaration_applicable()
    if not push_event and complete and exception:
        errors.append(
            "PR body cannot declare both 'BILINGUAL-MANIFEST: COMPLETE' and "
            "'BILINGUAL-EXCEPTION: APPROVED'; choose one status."
        )
        exception = False

    # A language-pair change must update both sides in the same PR.
    errors.extend(check_mirror_pairing(changed, statuses, exception))

    if push_event:
        # A push has no PR body; report the declaration as not applicable.
        # Structural pairing checks remain enforced.
        print(PUSH_DECLARATION_NOTICE)
        print(PUSH_DECLARATION_NOT_APPLICABLE)
    else:
        errors.extend(manifest_errors)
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
