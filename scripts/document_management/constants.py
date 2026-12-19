"""Constants, schemas, and field definitions for GOV-DOC-002."""

from __future__ import annotations

import re
import sys
from pathlib import Path

_SCRIPTS_DIR = str(Path(__file__).resolve().parent.parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from check_bilingual_docs import NORMATIVE_ROOTS as _BILINGUAL_ROOTS  # noqa: E402
from doc_mgmt_archive import _MACHINE_APPROVERS  # noqa: E402

from check_bilingual_docs import (  # noqa: E402
    GitOutputDecodeError,
    NORMATIVE_ROOTS as _BILINGUAL_ROOTS,
    decode_git_output,
)

NORMATIVE_ROOTS = tuple(sorted(_BILINGUAL_ROOTS)) + (
    # Bilingual mirrors. Counted so mirror drift is visible instead of falling
    # outside the audit entirely.
    "docs/en", "docs/zh-CN",
)
# Individual files that are governed although their directory is not. The gap
# register is the case that forced this: the policy cites it in three places as
# the record of what is unclosed, so a change to it that escapes GOV-DOC-002
# would let the governance record drift outside governance. A directory would
# pull in unrelated pages; one path keeps the exception as small as the reason.
GOVERNED_FILES = ("docs/governance/documentation-gaps.md",)
# Two exclusion kinds, never blurred (policy section 2). "not documentation"
# makes no architecture claim; "not yet migrated" IS documentation and is
# backlog, so it is a gap the policy names rather than an exclusion it grants.
# There is exactly one kind of exclusion. `not-yet-migrated` used to be a second
# one, which contradicted the policy: section 2 calls it backlog that "is a gap
# the policy must name rather than an exclusion it may grant itself". Allowing it
# here let 27 architecture documents under docs/ be excluded from the gate while
# still being described as governed-in-spirit -- the exact blur the registry
# exists to prevent. Such directories now go in `backlog:`, are scanned, and
# count as unclassified, so the number is real and can go down.
EXCLUSION_KINDS = {"not-documentation"}
# Immutable execution-prompt evidence (Owner adjudication, GAP-27 section 5-6).
#
# A `work-items/*/prompt-v*.md` snapshot IS the bytes that were executed; its
# manifest pins those bytes (`prompt_sha256`, `prompt_bytes`,
# `prompt_file_blob_sha`) in a separate gate. Demanding `document_metadata` of it
# asks the evidence to be rewritten into a document, which is the one thing a
# snapshot may not be. The exemption is therefore metadata-shaped and narrow:
#
#   * it is a *registry* entry, not a path test in this file -- the data says
#     which files, the gate only honours what the registry names;
#   * it waives exactly DM-01, DM-02 and DM-15 and nothing else;
#   * it is not a scope exclusion. The file stays in the governed scan set, in
#     `total`, and in the accounting identity; it is counted and printed as
#     exempt rather than dropped, because a silently smaller scan set is the
#     GAP-24 failure this gate exists to prevent;
#   * it requires a sibling manifest that pins this exact path. No pin, no
#     exemption -- otherwise a prompt file nobody vouched for would escape.
#
# Byte integrity is NOT waived: `scripts/ci/check_manifest_blob_pins.py` reads
# manifests, never `document_metadata`, and does not import this module.
EVIDENCE_PREFIX = "14-ai-development/work-items/"
EVIDENCE_FILE_RE = re.compile(r"^prompt-v[0-9][^/]*\.md$")
EVIDENCE_EXEMPTION_KINDS = {"immutable-prompt-evidence"}
EVIDENCE_EXEMPT_RULES = frozenset({"DM-01", "DM-02", "DM-15"})
EVIDENCE_PIN_FIELDS = ("prompt_sha256", "prompt_bytes", "prompt_file_blob_sha")
EVIDENCE_ENTRY_KEYS = {
    "exemption_kind", "exempt_rule_codes", "pinned_by",
    "reason", "reason_zh",
}
# No path exemptions. A bilingual *pairing* exemption is not a *governance*
# exemption: `PAIR_EXEMPT_PREFIXES` in check_bilingual_docs.py means "this file
# need not have a translated twin", which says nothing about whether it is a
# governed document. Importing it here used to shrink the governed set silently
# by 89 files (work-items, prompts, adr). If a path must be out of scope, say so
# in policy section 2 with a reason, not by borrowing another gate's constant.
GOVERNED_ENTRY = "document_metadata"
SCHEMA_FILE = "00-governance/architecture-document-metadata.schema.yaml"
SCHEMA_VERSION = "4"
# The scope registry publishes a version; publishing one and never reading
# it is the defect this gate keeps finding. A registry written for a
# different shape must not be interpreted as if it were current.
#
# 3 adds `evidence_exemptions:` (see EVIDENCE_* below). Bumping the version is
# deliberate: a reader that does not know the category must refuse the registry
# rather than read a v3 file as if it were v2 and keep demanding metadata.
#
# 4 made a scope's `documents:` count directional, and 5 removes the count from
# `categorized_scopes:` entirely: a scope now pins the exact member paths in
# `baseline:`. Reusing 4 would let a v4 reader (which expects `documents` and a
# `direction`) interpret a v5 file as if it still carried a bound it could check.
# 6 allows a categorized scope to declare a versioned predicate baseline instead
# of an enumerated path list. A v5 reader cannot interpret the v6 predicate
# mapping as a path list, so it must refuse the registry rather than read it.
REGISTRY_VERSION = "6"
# Build and VCS state: present in some working copies, absent in others.
# Declaring them would make the registry describe a machine, not the repo.
STRUCTURAL_EXCEPTIONS = {".git", "target", ".pytest_cache", "__pycache__"}
SCOPE_REGISTRY = "00-governance/document-scope-registry.yaml"
# Classification scopes (path C, step 1). A scope is a named document-management
# register -- immutable archive, captured prompt, declared backlog -- for
# documents that will never carry a metadata block. It is NOT an exemption and
# NOT a second kind of metadata: `classified` still means "has a parseable
# document_metadata block", and scope membership never moves a file into it.
# What a scope pins is its *membership*, not a count (DM-14). A count is a fact
# about a set that only grows: every new document under `include` invalidates
# it, so the number is stale the moment it is written and the only repair is a
# human retyping it. `documents: 259` was 261 one commit later and 264 the next
# day. The pinned path list fails the same way once and then names which paths
# moved, which is the difference between a red light and a diagnosable one.
# `--pin` re-generates the lists from the measured set, in the same spirit as
# the DM-15b steward census.
CATEGORIZED_KEY = "categorized_scopes"
SCOPE_FIELDS = {"baseline", "include", "exclude", "reason", "reason_zh"}

# DM-14 predicate scopes. A predicate baseline records the *rule* that decides
# membership, not the membership itself: every new work-item directory used to
# stale an enumerated pin, and the repair was a human re-pinning 230 paths.
# The predicate is executable code; the registry only names the identifier and
# version, so an unimplemented version cannot be adopted by editing YAML.
HISTORICAL_ARCHIVE_SCOPE = "historical-archive"
PROMPT_SNAPSHOT_SCOPE = "prompt-snapshot"
HISTORICAL_ARCHIVE_VERSION = "1"

HISTORICAL_ARCHIVE_INCLUDE = (
    "14-ai-development/work-items/**",
    "13-engineering-decisions/technology-research/**",
    "13-engineering-decisions/domain-model-research/**",
    "14-ai-development/governance-register/**",
    "14-ai-development/research/**",
    "00-governance/reports/**",
    "00-governance/drafts/**",
    "02-domain-model/phase-*.md",
    "04-memory-compiler/phase-*.md",
    "06-memory-context/phase-*.md",
    "08-bmcp-protocol/phase-*.md",
)

HISTORICAL_ARCHIVE_EXCLUDE = ()

# DM-14 protects the human-governed body of a historical record. The work-item
# index is not one: every row is derived from `AID-*/manifest.yaml` by
# scripts/render_work_item_index.py, and the row set is already enforced as a
# required check -- `.github/workflows/document-management.yml`, step
# "Verify the generated work-item index is current"
# (`python3 scripts/render_work_item_index.py --check`, currently line 247).
# Freezing the file made every new work item unsatisfiable in one tree: the
# membership relation in scripts/ci/check_repository_hygiene.py requires the
# row for a new directory, and this rule rejected the commit that added it
# (the contradiction was introduced by #2681). The exception is this one path
# and only a modification: the rest of `work-items/**` stays frozen, and a
# deletion, a type change or a rename of the index still fails here.
GENERATED_WORK_ITEM_INDEX = "14-ai-development/work-items/INDEX.md"

# The predicate is executable code, not a registry-authored glob expression.
# Its declared include/exclude configuration must agree with this definition.
SCOPE_PREDICATES = {
    HISTORICAL_ARCHIVE_SCOPE: {
        HISTORICAL_ARCHIVE_VERSION: {
            "include": HISTORICAL_ARCHIVE_INCLUDE,
            "exclude": HISTORICAL_ARCHIVE_EXCLUDE,
        },
    },
}

# Issue #481. Governed documents may record their status as a body list item
# (`- Status:`) instead of front-matter, and DM-02's closed enumeration then
# never sees it: the rule is structurally inapplicable to them, not satisfied.
# Converting the whole backlog in one change is unreviewable and would collide
# with every open PR, so the remaining gap is reported as a count instead of
# being invisible. It is ADVISORY: a gate that turns red over ~90 untouched
# files is a blockade, and a blocker nobody can clear in one change gets
# disabled, not obeyed.
PROSE_STATUS_LINE = re.compile(r"^- Status:[ \t]*(.+?)[ \t]*$", re.MULTILINE)
# The total is the number that matters and is never truncated; this caps only
# the per-value listing so the notice stays readable in a PR log.
PROSE_VALUES_SHOWN = 10

# The controls a machine cannot perform. **This tuple is the authority**: policy
# section 9.2 is generated from it and T69 fails when the table and the
# derivation differ, so the table is a rendering, not a second opinion.
#
# The distinction matters. An earlier version kept the list here and a hand-kept
# table in the policy, then checked that the two agreed -- which is two
# authorities and a synchronisation test. Two representations derived from one
# authority is fine; two independently maintained authorities is the defect.
#
# Fields: id, control, why a machine cannot do it, who is accountable.
MANUAL_CONTROLS = (
    ("M-01", "Whether two `Canonical` scopes genuinely overlap",
     "Overlap is a claim about meaning. The gate proves the ids are unique and only one document per group is `Canonical`; whether two *different* ids cover the same subject is not derivable from metadata",
     "Reviewer"),
    ("M-02", "Whether an `Approved` decision is real",
     "The gate validates the `decision_status` enumeration; for `Approved` it requires `approved_version`, `approval_scope` and `approval_applicability`, and DM-10 binds the body hash to `approved_version`. It does not require `approver` or `decision_date` to be present, and does not verify that any approval exists",
     "Approver, then reviewer"),
    ("M-03", "Whether `evidence_verification` evidence supports the decision",
     "The gate proves a verification status and a reference exist. Whether the reference supports the claim is an argument, not a field",
     "Reviewer"),
    ("M-04", "Whether a whole-document approval is the scope the approver intended",
     "DM-10 hashes the whole body, so the gate proves that nothing changed after `approved_version`, not that the approver meant all of it. No narrower scope is declarable: a partial approval and a whole-document one are the same record",
     "Approver"),
    ("M-05", "Semantic parity of a bilingual mirror",
     "GOV-DOC-001 requires that the two versions say the same thing. The gate proves both exist, point at each other, and agree on metadata — not that the prose agrees",
     "Reviewer"),
    ("M-06", "Whether an exclusion reason is honest",
     "DM-14 proves a reason exists and is bilingual. `kind: not-documentation` is an assertion by the author; no file content can refute it",
     "Reviewer"),
    ("M-07", "Whether a declared backlog is acceptable to ship",
     "The count is checked against the disk, which proves the number is true, not that the remainder is tolerable",
     "Governance authority"),
    ("M-08", "Whether external consumers obey `resolve_canonical()`",
     "The gate can see this repository. Readers outside it (agents, tools, downstream systems) are not observable here, so their discipline is a contract, not a check",
     "Consumer owners"),
    ("M-09", "Whether the normalisation equivalence is appropriate for a document's semantics",
     "§9.1 fixes three equivalences (CRLF/CR → LF, trailing whitespace, blank-line edges) and the gate applies them exactly. Whether that equivalence is right for one document's meaning is not a property of the bytes",
     "Reviewer"),
    ("M-10", "Whether the `_unclassified` citation ban is respected",
     "The ban is on how a document is *used*. Nothing in the repository records who cited what",
     "Reader / agent operators"),
)

DOMAINS = {
    "architecture", "domain-model", "memory-brain", "memory-compiler",
    "memory-runtime", "memory-context", "agent-integration", "protocol",
    "security-governance", "storage-index", "consistency-recovery",
    "testing-acceptance", "ai-development",
}
ROLES = {
    "design-specification", "decision-record", "normative-standard",
    "research", "review-report", "work-record", "guide", "reference", "index",
}
DECISION_STATUSES = {
    "Draft", "Under-Review", "Approved", "Rejected", "Withdrawn", "Revoked",
}
USAGE_STATUSES = {"Active", "Deprecated", "Archived", "Superseded"}
VERIFICATION_STATUSES = {"Unverified", "Verified", "Invalidated"}
CANONICAL_STATUSES = {"Canonical", "Non-Canonical", "Candidate"}
NORMATIVE_STATUSES = {"Normative", "Informative"}
CONFLICT_STATUSES = {"None", "Under-Review", "Resolved"}
MODIFICATION_STATUSES = {
    "Unchanged", "Modified", "Active-Modified", "Pending-Reapproval",
}
APPLICABILITY = {
    "Applicable-To-Current-Version", "Not-Applicable-To-Current-Version",
}
# Only the scopes DM-10 can honour. `Selected-sections` and `Selected-assets`
# were listed here until #833 and never honoured: the gate hashed the whole body
# either way, so declaring a narrower scope produced the same verdict as
# `Full-document` and the narrowing existed only in the reader's assumption.
from doc_mgmt_bilingual_v4 import PAIRING_MODES as _PAIRING_MODES  # noqa: E402

SCOPE_TYPES = {"Full-document"}
PAIRING_MODES = set(_PAIRING_MODES)
VERSION_SCHEMES = {"git", "content-hash"}

# Unknown keys are errors. A misspelled governance field is otherwise invisible.
TOP_KEYS = {"domain", "role", "lifecycle", "authority", "bilingual_counterpart", "steward"}
LIFECYCLE_KEYS = {
    "approval", "evidence_verification", "usage_status",
    "modification_status", "supersession", "archival",
}
APPROVAL_KEYS = {
    "decision_status", "approver", "decision_date", "approved_version",
    "approval_scope", "approval_applicability", "evidence_reference",
    "revocation",
}
VERSION_KEYS = {"scheme", "value"}
# `included_sections` and `included_assets` were removed from the corpus in the
# same change that removed them here (#904, ruling 76 in #833 comment
# 7120131295). They existed only to describe `Selected-sections` and
# `Selected-assets`, which DM-10 never honoured; #888 removed the values and
# left the keys, so every approved document carried two empty lists that
# declared nothing. A document that still carries one is now an unknown-key
# error, which is the point: the gate refuses the shape the corpus no longer
# uses.
SCOPE_KEYS = {"type"}
REVOCATION_KEYS = {
    "revocation_decision_id", "revoked_date", "revoker", "revocation_reason",
    "revocation_evidence", "superseding_document",
}
EVIDENCE_KEYS = {
    "verification_status", "last_verified_date", "last_verification_note",
}
SUPERSESSION_KEYS = {"supersedes", "supersession_reason", "effective_date"}
ARCHIVAL_KEYS = {"archived_date", "archival_reason", "archival_reference"}
AUTHORITY_KEYS = {
    "canonical_status", "canonical_scope", "canonical_scope_id",
    "canonical_scope_keywords", "canonical_conflict_status",
    "canonical_conflict_resolution", "normative_status",
}
RESOLUTION_KEYS = {
    "resolution_decision_id", "resolved_date", "selected_document",
    "resolution_evidence",
}
BILINGUAL_KEYS = {
    "pairing_mode",
    "exempt_reason",
    "source",
    "source_absence_reason",
    "en",
    "zh-CN",
    "mirrors",
}

# The four dimensions. A schema missing any of them cannot describe a
# classification, so schema() refuses to load rather than checking nothing.
DIMENSIONS = {"domain", "role", "lifecycle", "authority"}

SCOPE_ID_RE = re.compile(r"^[a-z][a-z0-9-]*/[a-z0-9]+(-[a-z0-9]+)*$")
KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]*$")
SEQ_MAPPING_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]*:(\s|$)")
COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")

# Always required, checked leaf by leaf. A dimension that exists but declares
# no state is not a classification.
# Required leaves are NOT restated here. They live in the schema's `required:
# true` and are enforced by check_kinds(). A second hand-maintained list is how
# `approval_scope: required true` stayed unenforceable: the list omitted it, the
# schema declared it, and nothing compared the two.
GENERATED_MARKER = re.compile(
    r"<!--[^>]*\b(GENERATED[ -](FILE|ARTIFACT)|DO NOT EDIT)\b[^>]*-->", re.I
)


# --------------------------------------------------------------------------
# Repository-wide checks
# --------------------------------------------------------------------------

NO_AUTHORITATIVE_SOURCE = "NO_AUTHORITATIVE_SOURCE"


SHALLOW_HISTORY_ERROR = (
    "cannot verify approval binding on a shallow clone; "
    "run git fetch --unshallow"
)


_WORDS = (
    r"one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen"
    r"|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty"
    r"|forty|fifty|sixty|seventy|eighty|ninety|hundred"
)
# `\b` is a word boundary between a word character and a non-word character.
# CJK characters are not word characters to `re`, so `\b二十七` never matches
# inside Chinese prose -- the Chinese numerals need their own branch with no
# boundary assertion at all.
COUNT_CLAIM_RE = re.compile(
    r"(?:\d+"
    r"|(?:\b(?:" + _WORDS + r")(?:[-\s](?:" + _WORDS + r"))*\b)"
    r"|(?:[一二两三四五六七八九十百]+)"
    r")\s*(?:architecture\s+)?(?:documents?|docs?|files?|Markdown"
    r"|份|个|篇|文档|文件)",
    re.I,
)


_BASELINE_HEAD = re.compile(r"^    baseline:\s*(?:\[\])?\s*$")
_BASELINE_ITEM = re.compile(r"^      - ")


STEWARD_BASELINE = "14-ai-development/reports/steward-adoption-baseline.json"
