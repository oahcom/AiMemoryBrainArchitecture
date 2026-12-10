#!/usr/bin/env python3
"""GOV-DOC-002 document management gate.

Validates the four-dimension metadata block declared at the top of governed
Markdown files. Rules are listed in
00-governance/architecture-document-management-policy.md 9 (DM-01 .. DM-15).

Trust boundary: the metadata parser is fail-closed. Any input that is not in
the documented YAML subset is an error, never a silently skipped line. If the
parse result cannot be trusted, no downstream rule result can be either.

Checked mechanically (DM-01 .. DM-15). NOT checked mechanically, and printed on
every run as `manual controls (policy 9.2)`: the ten items M-01 .. M-10, from
whether a scope is genuinely non-overlapping to whether an exclusion reason is
honest. `MANUAL_CONTROLS` below is the single authority: policy section 9.2 is
rendered from it, and the run prints each entry's id and control. T69 does not
compare two lists -- it re-renders the table from the constant and compares
bytes, because two independently maintained lists with a synchronisation test
is the defect this file keeps finding.

No third-party dependency: PyYAML is unavailable in this environment, so the
supported subset is declared in _SUBSET below and everything else is rejected.

    python3 scripts/check_document_management.py
    python3 scripts/check_document_management.py --require-changed origin/main
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from fnmatch import fnmatchcase
from pathlib import Path

try:
    from governance_registry import ParseError, parse_yaml_subset
except ImportError:
    try:
        from .governance_registry import ParseError, parse_yaml_subset
    except ImportError:
        import sys
        from pathlib import Path

        _scripts_dir = str(Path(__file__).resolve().parent)
        if _scripts_dir not in sys.path:
            sys.path.insert(0, _scripts_dir)
        from governance_registry import ParseError, parse_yaml_subset
# Normative roots come from the bilingual gate, so the two gates can never
# disagree about which directories are governed. Duplicating the list is
# how 08-protocols silently stopped existing.
sys.path.insert(0, str(Path(__file__).resolve().parent))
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
SCHEMA_VERSION = "3"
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
SCOPE_TYPES = {"Full-document"}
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
def _required_in(spec: dict) -> tuple[str, ...]:
    out: list[str] = []
    def walk(node: dict, prefix: str) -> None:
        for name, sub in (node.get("fields") or {}).items():
            if not isinstance(sub, dict):
                continue
            path = f"{prefix}{name}"
            if sub.get("required") is True:
                out.append(path)
            if isinstance(sub.get("fields"), dict):
                walk(sub, path + ".")
    walk(spec, "")
    return tuple(out)

def required_fields(root: Path | None = None) -> tuple[str, ...]:
    """Every leaf path the schema marks required, in document order."""
    return _required_in(schema(root))



# --------------------------------------------------------------------------
# Strict YAML-subset reader
# --------------------------------------------------------------------------

def _strip_comment(line: str, lineno: int = 0) -> str:
    """Remove a trailing ' # comment', honouring quotes and backslash escapes."""
    out: list[str] = []
    quote = None
    i = 0
    while i < len(line):
        ch = line[i]
        if quote == '"':
            out.append(ch)
            if ch == "\\" and i + 1 < len(line):
                out.append(line[i + 1])
                i += 2
                continue
            if ch == '"':
                quote = None
            i += 1
            continue
        if quote == "'":
            out.append(ch)
            if ch == "'":
                if i + 1 < len(line) and line[i + 1] == "'":
                    out.append("'")
                    i += 2
                    continue
                quote = None
            i += 1
            continue
        if ch in "\"'":
            quote = ch
            out.append(ch)
            i += 1
            continue
        if ch == "#" and (not out or out[-1] in " \t"):
            break
        out.append(ch)
        i += 1
    if quote:
        raise ParseError(f"line {lineno}: unterminated {quote} quote")
    return "".join(out).rstrip()


def _scalar(text: str, lineno: int):
    text = text.strip()
    if text in ("", "null", "NaN"):
        return None
    if text == "[]":
        return []
    if text == "{}":
        return {}
    if text in ("true", "True"):
        return True
    if text in ("false", "False"):
        return False
    first = text[0]
    if first in "[{&*!|>%@`,?":
        raise ParseError(
            f"line {lineno}: unsupported YAML construct starting with {first!r} "
            f"in {text!r} (see module docstring for the accepted subset)"
        )
    if first == '"':
        if len(text) < 2 or text[-1] != '"':
            raise ParseError(f"line {lineno}: unterminated double-quoted scalar")
        try:
            return json.loads(text)
        except ValueError:
            raise ParseError(f"line {lineno}: invalid escape in {text!r}")
    if first == "'":
        if len(text) < 2 or text[-1] != "'":
            raise ParseError(f"line {lineno}: unterminated single-quoted scalar")
        inner = text[1:-1]
        i = 0
        while i < len(inner):
            if inner[i] == "'":
                if i + 1 < len(inner) and inner[i + 1] == "'":
                    i += 2
                    continue
                raise ParseError(
                    f"line {lineno}: unescaped ' inside single-quoted scalar; "
                    f"write '' for a literal quote: {text!r}"
                )
            i += 1
        return inner.replace("''", "'")
    return text


def _tokens(lines: list[str], offset: int) -> list[tuple[int, int, str]]:
    """(lineno, indent, content) for every non-blank, non-comment line."""
    out: list[tuple[int, int, str]] = []
    for index, raw in enumerate(lines):
        lineno = offset + index
        if "\t" in raw:
            raise ParseError(f"line {lineno}: tab character (use spaces)")
        text = _strip_comment(raw, lineno)
        if not text.strip():
            continue
        indent = len(text) - len(text.lstrip(" "))
        out.append((lineno, indent, text[indent:]))
    return out


def _parse_map(tokens, pos: int, indent: int):
    mapping: dict = {}
    while pos < len(tokens):
        lineno, ind, text = tokens[pos]
        if ind < indent:
            break
        if ind > indent:
            raise ParseError(
                f"line {lineno}: unexpected indentation {ind}, expected {indent}"
            )
        if text.startswith("- ") or text == "-":
            raise ParseError(
                f"line {lineno}: sequence item inside a mapping block"
            )
        if ":" not in text:
            raise ParseError(
                f"line {lineno}: neither 'key: value' nor '- item': {text!r}"
            )
        key, _, rest = text.partition(":")
        if rest and not rest.startswith(" "):
            raise ParseError(
                f"line {lineno}: mapping ':' must be followed by a space: {text!r}"
            )
        key, rest = key.strip(), rest.strip()
        if key[:1] in ('"', "'"):
            # A quoted key, so a real name the bare form cannot spell -- a
            # top-level directory like `.github` -- is still expressible. The
            # registry has to name what is on disk; renaming the directory to
            # fit the parser would be the tail wagging the dog.
            key = _scalar(key, lineno)
            if not isinstance(key, str) or not key:
                raise ParseError(f"line {lineno}: quoted key is not a string")
        elif not KEY_RE.match(key):
            raise ParseError(f"line {lineno}: invalid key {key!r}")
        if key in mapping:
            raise ParseError(f"line {lineno}: duplicate key {key!r}")
        pos += 1
        if rest:
            mapping[key] = _scalar(rest, lineno)
        elif pos < len(tokens) and tokens[pos][1] > indent:
            mapping[key], pos = _parse_block(tokens, pos, tokens[pos][1])
        else:
            mapping[key] = None
    return mapping, pos


def _parse_seq(tokens, pos: int, indent: int):
    items: list = []
    while pos < len(tokens):
        lineno, ind, text = tokens[pos]
        if ind < indent:
            break
        if ind > indent:
            raise ParseError(
                f"line {lineno}: unexpected indentation inside a sequence"
            )
        if not (text.startswith("- ") or text == "-"):
            raise ParseError(
                f"line {lineno}: mapping entry inside a sequence block"
            )
        body = text[1:].strip()
        if not body:
            raise ParseError(f"line {lineno}: empty sequence item")
        if body.startswith("- "):
            raise ParseError(f"line {lineno}: nested sequences are not supported")
        if not body.startswith(("'", '"')) and SEQ_MAPPING_RE.match(body):
            # Support one flat mapping per sequence item. Nested mappings and
            # nested sequences remain deliberately outside this YAML subset.
            item = {}
            key, _, raw_rest = body.partition(":")
            key, rest = key.strip(), raw_rest.strip()
            if not KEY_RE.match(key):
                raise ParseError(f"line {lineno}: invalid sequence mapping key {key!r}")
            if rest and not raw_rest.startswith(" "):
                raise ParseError(f"line {lineno}: mapping ':' must be followed by a space: {body!r}")
            item[key] = _scalar(rest, lineno) if rest else None
            pos += 1
            child_indent = indent + 2
            while pos < len(tokens) and tokens[pos][1] == child_indent:
                child_line, _, child_text = tokens[pos]
                if child_text.startswith("- ") or child_text == "-" or ":" not in child_text:
                    raise ParseError(
                        f"line {child_line}: sequence mapping entries must be flat 'key: value' pairs"
                    )
                child_key, _, child_raw_rest = child_text.partition(":")
                child_key, child_rest = child_key.strip(), child_raw_rest.strip()
                if not KEY_RE.match(child_key):
                    raise ParseError(f"line {child_line}: invalid sequence mapping key {child_key!r}")
                if child_key in item:
                    raise ParseError(f"line {child_line}: duplicate key {child_key!r}")
                if child_rest and not child_raw_rest.startswith(" "):
                    raise ParseError(
                        f"line {child_line}: mapping ':' must be followed by a space: {child_text!r}"
                    )
                item[child_key] = _scalar(child_rest, child_line) if child_rest else None
                pos += 1
            if pos < len(tokens) and tokens[pos][1] > indent and tokens[pos][1] != child_indent:
                raise ParseError(
                    f"line {tokens[pos][0]}: nested mappings inside sequence items are not supported"
                )
            items.append(item)
            continue
        items.append(_scalar(body, lineno))
        pos += 1
    return items, pos


def _parse_block(tokens, pos: int, indent: int):
    if pos >= len(tokens):
        raise ParseError("unexpected end of block")
    text = tokens[pos][2]
    if text.startswith("- ") or text == "-":
        return _parse_seq(tokens, pos, indent)
    return _parse_map(tokens, pos, indent)



def read_metadata(text: str) -> dict | None:
    """Return the parsed document_metadata mapping, or None when absent.

    Raises ParseError for anything that is not in the declared subset.
    """
    lines = _lf(text).split("\n")
    if not lines or lines[0].strip() != "---":
        return None
    closing = next(
        (i for i in range(1, len(lines)) if lines[i].strip() in ("---", "...")),
        None,
    )
    if closing is None:
        raise ParseError("frontmatter opened with '---' but never closed")
    block = lines[1:closing]

    starts = [
        i for i, line in enumerate(block)
        if line.lstrip().startswith(GOVERNED_ENTRY + ":")
    ]
    if not starts:
        return None
    if len(starts) > 1:
        raise ParseError(f"duplicate {GOVERNED_ENTRY} block")
    start = starts[0]
    if block[start] != block[start].lstrip():
        raise ParseError(f"{GOVERNED_ENTRY} must start at column 0")
    if block[start].split(":", 1)[1].strip():
        raise ParseError(f"{GOVERNED_ENTRY} must be a mapping block, not a scalar")

    tokens = _tokens(block[start + 1:], offset=start + 2)
    if not tokens:
        raise ParseError(f"{GOVERNED_ENTRY} block is empty")
    if tokens[0][1] == 0:
        raise ParseError(f"first key of {GOVERNED_ENTRY} must be indented")
    meta, pos = _parse_block(tokens, 0, tokens[0][1])
    if pos != len(tokens):
        lineno = tokens[pos][0]
        raise ParseError(f"line {lineno}: unparsed input remains after the block")
    if not isinstance(meta, dict):
        raise ParseError(f"{GOVERNED_ENTRY} must be a mapping")
    return meta


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def dig(data, *path, default=None):
    cur = data
    for key in path:
        if not isinstance(cur, dict) or key not in cur:
            return default
        cur = cur[key]
    return cur


def unknown_keys(node, allowed: set[str], where: str) -> list[str]:
    if not isinstance(node, dict):
        return [f"DM-01 {where} must be a mapping, got {type(node).__name__}"]
    return [
        f"DM-02 {where}.{key}: unknown key (allowed: {', '.join(sorted(allowed))})"
        for key in node
        if key not in allowed
    ]


def walk_paths(node, segments: list[str], path: str = ""):
    """Yield the dotted path of every occurrence of a full key path.

    `walk_keys()` matches one segment anywhere in the tree, which is right for
    "this key must not appear at all" and wrong for "this *path* must not
    appear". DM-08 states paths, so it needs this.
    """
    if not segments:
        return
    head, rest = segments[0], segments[1:]
    if isinstance(node, dict):
        for key, value in node.items():
            here = f"{path}.{key}" if path else key
            if key == head:
                if not rest:
                    yield here
                else:
                    yield from walk_paths(value, rest, here)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from walk_paths(value, segments, f"{path}[{index}]")


def walk_keys(node, name: str, path: str = ""):
    if isinstance(node, dict):
        for key, value in node.items():
            here = f"{path}.{key}" if path else key
            if key == name:
                yield here
            yield from walk_keys(value, name, here)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from walk_keys(value, name, f"{path}[{index}]")


def rel_path(value, where: str, errors: list[str]) -> str | None:
    """Normalise a repository-relative path, or reject it.

    `str(value).lstrip("./")` is not "strip a leading ./": lstrip takes a
    character set, so "../../00-governance/a.md" collapses to
    "00-governance/a.md" and an illegal reference becomes a legal-looking one.
    Anything that leaves the repository, is absolute, or carries a traversal
    segment is a DM-01 error rather than a silently rewritten string.
    """
    if not isinstance(value, str):
        errors.append(
            f"DM-01 {where} must be a string path, got {type(value).__name__}"
        )
        return None
    raw = value
    if "\x00" in raw:
        errors.append(f"DM-01 {where} contains a NUL byte")
        return None
    if "\\" in raw:
        errors.append(f"DM-01 {where} uses a backslash separator: {raw!r}")
        return None
    if raw.startswith("/") or (len(raw) > 1 and raw[1] == ":"):
        errors.append(f"DM-01 {where} must be repository-relative, got absolute {raw!r}")
        return None
    cleaned = raw.removeprefix("./") if raw.startswith("./") else raw
    if cleaned != raw and cleaned.startswith("./"):
        # "././x" and "./././x" are not paths this repository writes.
        errors.append(f"DM-01 {where} has a repeated ./ prefix: {raw!r}")
        return None
    parts = cleaned.split("/")
    if any(part in ("", ".", "..") for part in parts):
        errors.append(f"DM-01 {where} is not a normalised relative path: {raw!r}")
        return None
    return cleaned

def _lf(text: str) -> str:
    """CRLF and CR become LF; nothing else is a line break.

    `str.splitlines()` also breaks on U+2028, U+2029, U+000B, U+000C, U+001C..
    U+001E and U+0085. Using it for the body hash would mean
    "alpha\u2028beta" and "alpha\nbeta" hash identically — two different
    documents carrying one approval. The policy authorises exactly one
    equivalence (CRLF/CR -> LF), so exactly one is applied.
    """
    return text.replace("\r\n", "\n").replace("\r", "\n")

def body_text(text: str) -> str:
    """Document body without its own frontmatter.

    An approval binds to document content, not to the governance metadata.
    """
    lines = _lf(text).split("\n")
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() in ("---", "..."):
                return "\n".join(lines[i + 1:])
    return text


def body_hash(text: str) -> str:
    """Hash of the document body under the declared equivalence.

    Declared, not incidental: line endings are normalised to LF because
    checkouts differ (core.autocrlf) and would otherwise break every approval;
    trailing spaces/tabs per line are ignored; leading and trailing blank lines
    are ignored. Everything else is compared byte-for-byte, including leading
    spaces on a non-blank line.
    """
    unified = _lf(body_text(text))
    lines = [line.rstrip(" \t") for line in unified.split("\n")]
    while lines and not lines[0]:
        lines.pop(0)
    while lines and not lines[-1]:
        lines.pop()
    return hashlib.sha256(("\n".join(lines) + "\n").encode()).hexdigest()


def _enum(errors, value, allowed, label, rule="DM-02"):
    if value is None:
        return
    if not isinstance(value, str):
        # A list or mapping here would raise TypeError on set membership.
        errors.append(
            f"DM-01 {label} must be a scalar, got {type(value).__name__}"
        )
        return
    if value not in allowed:
        errors.append(f"{rule} {label} not in enumeration: {value!r}")


KINDS = {
    "string", "nullable-string", "mapping", "nullable-mapping",
    "sequence", "boolean",
}

def _kind_ok(value, kind: str) -> bool:
    if kind == "string":
        # bool is not a string here: YAML `true` parses to bool, and accepting
        # it as a string is how `evidence_reference: [true]` slipped through.
        return isinstance(value, str)
    if kind == "nullable-string":
        return value is None or isinstance(value, str)
    if kind == "mapping":
        return isinstance(value, dict)
    if kind == "nullable-mapping":
        return value is None or isinstance(value, dict)
    if kind == "sequence":
        return isinstance(value, list)
    if kind == "boolean":
        return isinstance(value, bool)
    raise AssertionError(f"unreachable kind {kind!r}")

_SCHEMA: dict[str, dict] = {}

def schema(root: Path | None = None) -> dict:
    """The published metadata contract, parsed by this gate's own reader.

    Loaded from `root`, not from the script's own directory: the contract
    belongs to the repository being checked. Reading it from the script's
    location meant `--root elsewhere` silently validated against this
    repository's schema, so a repository could not ship its own contract and a
    test could not substitute a broken one.

    Fail-closed at three levels, because each one alone is a silent no-op:
      * a missing or unparseable file stops the run;
      * a `fields` node that is not a mapping stops the run;
      * a `fields` node that has lost the four dimensions, or marks fewer than
        five leaves required, stops the run.

    The third check exists because `fields: {}` parses, is a dict, and leaves
    check_kinds() with nothing to check -- every type and required rule would
    quietly pass. A schema that declares nothing must not read as "no rules".
    """
    global _SCHEMA
    base = root if root is not None else Path(__file__).resolve().parents[1]
    path = base / SCHEMA_FILE
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise SystemExit(f"cannot load {SCHEMA_FILE}: {exc}")
    # Keyed on content, not on path. A path key meant the first parse of a root
    # won for the whole process: rewrite that root's schema and every later call
    # still validated against the old contract, so a run could report PASS while
    # proving the previous schema. Content keying also makes the cache correct
    # rather than merely harmless -- the same bytes reuse one parse, changed
    # bytes always reparse.
    key = hashlib.sha256(text.encode("utf-8")).hexdigest()
    if key not in _SCHEMA:
        try:
            loaded = parse_yaml_subset(text)
        except ParseError as exc:
            raise SystemExit(f"cannot load {SCHEMA_FILE}: {exc}")
        # The version is the only statement that gate and contract are the same
        # generation. It was published and never compared, so a schema written
        # for a different rule set loaded silently.
        declared_version = loaded.get("schema_version")
        if str(declared_version) != SCHEMA_VERSION:
            raise SystemExit(
                f"{SCHEMA_FILE} declares schema_version {declared_version!r} "
                f"but this gate implements {SCHEMA_VERSION!r}"
            )
        fields = loaded.get("fields")
        if not isinstance(fields, dict) or not fields:
            raise SystemExit(f"{SCHEMA_FILE} declares no fields mapping")
        missing = DIMENSIONS - set(fields)
        if missing:
            raise SystemExit(
                f"{SCHEMA_FILE} no longer declares {sorted(missing)}; a schema "
                f"without the four dimensions cannot describe a classification"
            )
        unread = check_schema_keys(loaded)
        if unread:
            raise SystemExit(f"{SCHEMA_FILE}: " + "; ".join(unread))
        if len(_required_in(loaded)) < 5:
            raise SystemExit(
                f"{SCHEMA_FILE} marks fewer than 5 leaves required; "
                f"a classification needs at least the four dimensions' states"
            )
        _SCHEMA[key] = loaded
    return _SCHEMA[key]

def check_schema_keys(loaded: dict) -> list[str]:
    """Validate the schema against itself: keys, types, and combinations.

    The eleventh review was right that rejecting unknown key *names* is not the
    same as enforcing the contract. `required: "false"` is a string, and
    `is True` is False for it, so the field was silently optional; `enum:
    architecture` is a string, and iterating it yields characters, so the
    enumeration check compared against letters; `items` on a non-sequence
    describes a constraint nothing applies. All of these use only known keys.

    So every key is typed here, and combinations that cannot mean anything are
    refused. This is the schema-of-schema: the contract has to satisfy its own
    kind of rigour before it can impose any.
    """
    allowed = {"kind", "required", "enum", "items", "fields"}
    problems: list[str] = []

    def walk(node, prefix: str) -> None:
        if not isinstance(node, dict):
            problems.append(f"schema node {prefix or '<root>'} is not a mapping")
            return
        for name, sub in node.items():
            here = f"{prefix}{name}"
            if not isinstance(sub, dict):
                problems.append(f"schema field {here} is not a mapping")
                continue
            unknown = set(sub) - allowed
            if unknown:
                problems.append(
                    f"schema field {here} declares key(s) the gate does not "
                    f"read: {sorted(unknown)}; remove them or implement them"
                )
                continue
            nested = sub.get("fields")
            kind = sub.get("kind")

            # A node with children is a mapping, and saying so is consistent:
            # `kind: mapping` + `fields:` states the same thing twice, which is
            # harmless. `kind: string` + `fields:` is a contradiction -- the
            # node claims to be a scalar while the walk descends into its
            # children -- and the twelfth review's counterexample passed the
            # previous version unchanged because only key names were checked.
            if nested is not None and kind is not None and kind not in (
                "mapping", "nullable-mapping",
            ):
                problems.append(
                    f"schema field {here} declares fields but kind {kind!r}; a "
                    f"node with children can only be a mapping"
                )
                continue

            if nested is not None:
                if not isinstance(nested, dict) or not nested:
                    problems.append(
                        f"schema field {here} declares an empty or non-mapping "
                        f"fields node; a structure must declare its children"
                    )
                else:
                    walk(nested, f"{here}.")

            if kind is not None and kind not in KINDS:
                problems.append(
                    f"schema field {here} declares unknown kind {kind!r}; "
                    f"legal kinds are {sorted(KINDS)}"
                )
                continue

            # `required` must be a real boolean. `required: "false"` is a string,
            # `is True` is False, and the field silently became optional -- the
            # exact class of defect this function exists to stop.
            if "required" in sub and not isinstance(sub["required"], bool):
                problems.append(
                    f"schema field {here} declares required: {sub['required']!r}, "
                    f"which is {type(sub['required']).__name__}, not a boolean"
                )

            # `enum` must be a list of scalars. A bare string iterates as
            # characters, so every value would fail -- loudly but for the wrong
            # reason -- and a mapping is not an enumeration at all.
            if "enum" in sub:
                values = sub["enum"]
                if not isinstance(values, list) or not values:
                    problems.append(
                        f"schema field {here} declares enum as "
                        f"{type(values).__name__}; it must be a non-empty sequence"
                    )
                elif any(isinstance(v, (dict, list)) for v in values):
                    problems.append(
                        f"schema field {here} declares a non-scalar enum value"
                    )
                if kind not in ("string", "nullable-string", "sequence"):
                    problems.append(
                        f"schema field {here} declares enum on kind {kind!r}, "
                        f"which cannot hold an enumerated value"
                    )

            # `items` only means something for a sequence.
            if "items" in sub:
                if kind != "sequence":
                    problems.append(
                        f"schema field {here} declares items on kind {kind!r}; "
                        f"only a sequence has items"
                    )
                elif not isinstance(sub["items"], str):
                    problems.append(
                        f"schema field {here} declares items as "
                        f"{type(sub['items']).__name__}, not a kind name"
                    )
                elif sub["items"] not in KINDS:
                    problems.append(
                        f"schema field {here} declares items: {sub['items']!r}, "
                        f"which is not a kind"
                    )

            # A leaf must say what it is. A node with `fields` is structural and
            # needs no kind; a node without one must have a kind, or the gate
            # has nothing to type-check it against.
            if nested is None and kind is None:
                problems.append(
                    f"schema field {here} declares no kind and no fields; the "
                    f"gate cannot type-check it"
                )

    walk(loaded.get("fields"), "")
    return problems

def check_kinds(
    node, spec: dict, errors: list[str], where: str = "",
    deferred_required: frozenset[str] = frozenset(),
) -> None:
    """Enforce the schema's declared kind for every present field.

    Without this, the schema is a description of the gate rather than a
    constraint on it: two files can agree with each other while the gate
    accepts a type the schema forbids (a null where `mapping` is declared, a
    bool inside a `sequence` of strings). Presence is DM-01's job and enum
    membership is DM-02's; this function only checks types.
    """
    if not isinstance(node, dict):
        return
    for name, sub in (spec.get("fields") or {}).items():
        if not isinstance(sub, dict):
            errors.append(f"DM-01 schema field {where}{name} is not a mapping")
            continue
        kind = sub.get("kind")
        if kind not in KINDS:
            errors.append(f"DM-01 schema field {where}{name} declares unknown kind {kind!r}")
            continue
        if name not in node:
            # `required` is a constraint, not a comment. Skipping absent fields
            # made `approval_scope: required true` unenforceable while
            # REQUIRED_FIELDS never listed it -- the schema and the gate
            # disagreed and neither noticed.
            if sub.get("required") is True and f"{where}{name}" not in deferred_required:
                errors.append(f"DM-01 missing required field: {where}{name}")
            continue
        path = f"{where}{name}"
        value = node[name]
        if not _kind_ok(value, kind):
            errors.append(
                f"DM-01 {path} must be {kind}, got {type(value).__name__}"
            )
            continue
        if isinstance(value, dict):
            check_kinds(value, sub, errors, path + ".", deferred_required)
        elif isinstance(value, list):
            item_kind = sub.get("items")
            if item_kind is not None:
                if item_kind not in KINDS:
                    errors.append(
                        f"DM-01 schema field {path} declares unknown items kind {item_kind!r}"
                    )
                    continue
                for index, item in enumerate(value):
                    if not _kind_ok(item, item_kind):
                        errors.append(
                            f"DM-01 {path}[{index}] must be {item_kind}, "
                            f"got {type(item).__name__}"
                        )

def as_map(node, where: str, errors: list[str]) -> dict:
    """Return node as a mapping, or record a DM-01 type error and return {}.

    Every nested read goes through here so a wrong node type is a diagnosable
    gate error rather than an AttributeError traceback.
    """
    if node is None:
        return {}
    if not isinstance(node, dict):
        errors.append(
            f"DM-01 {where} must be a mapping, got {type(node).__name__}"
        )
        return {}
    return node


def check_document(path: Path, text: str, root: Path | None = None) -> tuple[list[str], dict | None]:
    """Return (errors, metadata). Empty errors means the file conforms.

    `root` selects which repository's schema applies. Callers that pass a
    document from a temp repo must pass that repo's root, otherwise the
    contract checked is this repository's, not the one under test.
    """
    try:
        meta = read_metadata(text)
    except ParseError as exc:
        return [f"DM-01 frontmatter unparseable: {exc}"], None

    if meta is None:
        # Not yet classified. The caller decides whether that is an error
        # (changed file or --strict) or an adoption gap (policy 8).
        return [], None

    errors: list[str] = []

    # DM-01 structure. Presence is checked leaf by leaf: `lifecycle: {approval:
    # {}}` would otherwise satisfy "the dimension exists" while declaring no
    # lifecycle state at all.
    errors += unknown_keys(meta, TOP_KEYS, GOVERNED_ENTRY)
    # Type and presence contract, both from the schema. A null where the schema
    # declares `mapping` is a type error, not merely a missing leaf that DM-03
    # happens to tolerate; an absent field the schema marks required is equally
    # an error, not an optional omission.
    # Steward is schema-required for new/changed documents, while DM-15b tracks
    # the grandfathered classified corpus against its committed census.
    check_kinds(meta, schema(root), errors, deferred_required=frozenset({"steward"}))
    lifecycle = as_map(meta.get("lifecycle"), "lifecycle", errors)
    authority = as_map(meta.get("authority"), "authority", errors)
    errors += unknown_keys(lifecycle, LIFECYCLE_KEYS, "lifecycle")
    errors += unknown_keys(authority, AUTHORITY_KEYS, "authority")
    if "bilingual_counterpart" in meta and meta["bilingual_counterpart"] is not None:
        counterpart_node = as_map(
            meta["bilingual_counterpart"], "bilingual_counterpart", errors
        )
        errors += unknown_keys(counterpart_node, BILINGUAL_KEYS, "bilingual_counterpart")

    # DM-02 closed enumerations.
    domain, role = meta.get("domain"), meta.get("role")
    _enum(errors, domain, DOMAINS, "domain")
    _enum(errors, role, ROLES, "role")
    approval = as_map(lifecycle.get("approval"), "lifecycle.approval", errors)
    errors += unknown_keys(approval, APPROVAL_KEYS, "lifecycle.approval")
    decision = approval.get("decision_status")
    _enum(errors, decision, DECISION_STATUSES, "decision_status")
    usage = lifecycle.get("usage_status")
    _enum(errors, usage, USAGE_STATUSES, "usage_status")
    modification = lifecycle.get("modification_status")
    _enum(errors, modification, MODIFICATION_STATUSES, "modification_status")
    applicability = approval.get("approval_applicability")
    _enum(errors, applicability, APPLICABILITY, "approval_applicability")
    verification_block = as_map(
        lifecycle.get("evidence_verification"), "lifecycle.evidence_verification", errors
    )
    errors += unknown_keys(
        verification_block, EVIDENCE_KEYS, "lifecycle.evidence_verification"
    )
    verification = verification_block.get("verification_status")
    _enum(errors, verification, VERIFICATION_STATUSES, "verification_status")
    canonical = authority.get("canonical_status")
    _enum(errors, canonical, CANONICAL_STATUSES, "canonical_status")
    normative = authority.get("normative_status")
    _enum(errors, normative, NORMATIVE_STATUSES, "normative_status")
    conflict = authority.get("canonical_conflict_status")
    _enum(errors, conflict, CONFLICT_STATUSES, "canonical_conflict_status")
    supersession_block = as_map(
        lifecycle.get("supersession"), "lifecycle.supersession", errors
    )
    errors += unknown_keys(supersession_block, SUPERSESSION_KEYS, "lifecycle.supersession")

    # DM-03 Approved must bind a version and a scope.
    version = as_map(approval.get("approved_version"), "approved_version", errors)
    scope = as_map(approval.get("approval_scope"), "approval_scope", errors)
    errors += unknown_keys(version, VERSION_KEYS, "approved_version")
    _enum(errors, version.get("scheme"), VERSION_SCHEMES, "approved_version.scheme")
    errors += unknown_keys(scope, SCOPE_KEYS, "approval_scope")
    scope_type = scope.get("type")
    if scope_type in {"Selected-sections", "Selected-assets"}:
        # Both were declarable until #833 and neither was ever read: DM-10
        # compares the whole body, so an edit outside the "selected" part still
        # failed (no wider than declared) and a selectable scope was silently a
        # whole-document one (narrower than declared). A value that cannot be
        # honoured is refused by name instead of being reinterpreted.
        errors.append(
            f"DM-03 approval_scope.type {scope_type!r} is not implemented: "
            "DM-10 compares the whole body, so this approval would be silently "
            "narrower than the gate checks. Only 'Full-document' is honoured"
        )
    else:
        _enum(errors, scope_type, SCOPE_TYPES, "approval_scope.type")
    if decision == "Approved":
        if not version.get("value"):
            errors.append("DM-03 Approved requires approval.approved_version.value")
        if not scope_type:
            errors.append("DM-03 Approved requires approval.approval_scope.type")
        if not applicability:
            errors.append("DM-03 Approved requires approval.approval_applicability")

    # DM-04 Revoked must carry a unique revocation decision id.
    revocation = approval.get("revocation")
    if revocation is not None:
        revocation = as_map(revocation, "revocation", errors)
        errors += unknown_keys(revocation, REVOCATION_KEYS, "revocation")
    if decision == "Revoked":
        if not revocation:
            errors.append("DM-04 Revoked requires a revocation block")
        else:
            if not revocation.get("revocation_decision_id"):
                errors.append(
                    "DM-04 Revoked requires revocation.revocation_decision_id"
                )
            if not revocation.get("revoked_date"):
                errors.append("DM-04 Revoked requires revocation.revoked_date")
            if not revocation.get("revocation_reason"):
                errors.append("DM-04 Revoked requires revocation.revocation_reason")

    # DM-05 Archived must record when and why.
    archival = as_map(lifecycle.get("archival"), "archival", errors)
    errors += unknown_keys(archival, ARCHIVAL_KEYS, "archival")
    if usage == "Archived":
        if not archival.get("archived_date"):
            errors.append("DM-05 Archived requires archival.archived_date")
        if not archival.get("archival_reason"):
            errors.append("DM-05 Archived requires archival.archival_reason")

    # DM-06 Canonical must declare a normalised scope consistent with domain.
    if canonical in ("Canonical", "Candidate"):
        scope_id = authority.get("canonical_scope_id")
        if not scope_id:
            errors.append("DM-06 Canonical requires authority.canonical_scope_id")
        elif not SCOPE_ID_RE.match(str(scope_id)):
            errors.append(
                f"DM-06 canonical_scope_id not normalized "
                f"(expect '<domain>/<kebab-case>'): {scope_id!r}"
            )
        elif domain is not None and str(scope_id).split("/")[0] != domain:
            errors.append(
                f"DM-06 canonical_scope_id prefix {str(scope_id).split('/')[0]!r} "
                f"must equal the declared domain {domain!r}"
            )
    if canonical == "Canonical":
        if not authority.get("canonical_scope"):
            errors.append("DM-06 Canonical requires authority.canonical_scope")
        keywords = authority.get("canonical_scope_keywords")
        if not keywords or not isinstance(keywords, list):
            errors.append("DM-06 Canonical requires non-empty canonical_scope_keywords")
        elif any(not isinstance(k, str) or not k.strip() for k in keywords):
            errors.append("DM-06 canonical_scope_keywords entries must be non-empty strings")

    # DM-08 Reverse relation is CI-derived, never hand-written (anywhere).
    # The list comes from the schema's `forbidden:`, which the gate reads. A
    # second hard-coded key here would be a rule declared twice and enforced
    # once: the schema would name one forbidden path and DM-08 would check a
    # different one, and neither would notice.
    for forbidden_path in schema(root).get("forbidden") or []:
        if not isinstance(forbidden_path, str):
            continue
        # The whole path, not its last segment. Matching on the leaf name was a
        # real misreport: `authority.superseded_by` was flagged as
        # `lifecycle.supersession.superseded_by`, so the gate named a location
        # the author had not written. It also merged two declarations that
        # happened to share a leaf, turning a path rule into a global name rule
        # -- a different contract from the one the schema states.
        for where in walk_paths(meta, forbidden_path.split(".")):
            errors.append(
                f"DM-08 {where} is {forbidden_path}: CI-derived, MUST NOT be "
                f"hand-written"
            )

    # DM-11 Conflict state must not double as authority.
    if canonical == "Canonical" and conflict in ("Under-Review",):
        errors.append(
            "DM-11 a document under canonical conflict MUST NOT be Canonical; "
            "set canonical_status: Candidate until the conflict is resolved"
        )
    resolution = authority.get("canonical_conflict_resolution")
    if resolution is not None:
        errors += unknown_keys(resolution, RESOLUTION_KEYS, "canonical_conflict_resolution")
        if not dig(resolution, "resolution_decision_id"):
            errors.append("DM-11 resolution requires resolution_decision_id")
        if not dig(resolution, "selected_document"):
            errors.append("DM-11 resolution requires selected_document")
        if not dig(resolution, "resolved_date"):
            errors.append("DM-11 resolution requires resolved_date")
    if conflict == "Resolved" and not isinstance(resolution, dict):
        errors.append("DM-11 canonical_conflict_status: Resolved requires a resolution block")

    # DM-09 Generated artifacts must not claim authority. Scan the whole body:
    # a marker on line 9 is still a marker.
    if GENERATED_MARKER.search(body_text(text)):
        if normative == "Normative" or canonical == "Canonical":
            errors.append(
                "DM-09 a generated artifact MUST NOT be Normative or Canonical; "
                "the Markdown source is the authority (policy 7)"
            )

    return errors, meta


# A generated artifact MUST carry this HTML comment anywhere in its body. The
# comment form is the protocol: prose that merely says "generated artifacts"
# does not mark a file, so a policy document can discuss the rule without
# tripping it. See policy 9 (DM-09).
GENERATED_MARKER = re.compile(
    r"<!--[^>]*\b(GENERATED[ -](FILE|ARTIFACT)|DO NOT EDIT)\b[^>]*-->", re.I
)


# --------------------------------------------------------------------------
# Repository-wide checks
# --------------------------------------------------------------------------

NO_AUTHORITATIVE_SOURCE = "NO_AUTHORITATIVE_SOURCE"


def resolve_canonical(docs: dict[str, dict], scope_id: str) -> str:
    """Resolve one authoritative document for a canonical scope.

    A Resolved conflict is historical evidence, not an active veto: it resolves
    to the sole Canonical member. Completeness of a resolution record is DM-11's
    rule, not this one -- policy section 5 says this function resolves authority
    without certifying that the set is complete or valid. Naming a document
    other than the sole Canonical is the only way a resolution can contradict
    the metadata.
    """
    scope = [
        rel for rel, meta in docs.items()
        if dig(meta, "authority", "canonical_scope_id") == scope_id
    ]
    canonical = [
        rel for rel in scope
        if dig(docs[rel], "authority", "canonical_status") == "Canonical"
    ]
    # An empty scope produces zero Canonical members and is rejected below.
    if len(canonical) != 1:
        return NO_AUTHORITATIVE_SOURCE
    selected_canonical = canonical[0]

    for rel in scope:
        authority = docs[rel].get("authority") or {}
        status = authority.get("canonical_conflict_status")
        if status in (None, "None"):
            continue
        if status != "Resolved":
            return NO_AUTHORITATIVE_SOURCE
        resolution = authority.get("canonical_conflict_resolution")
        if not isinstance(resolution, dict):
            return NO_AUTHORITATIVE_SOURCE
        if resolution.get("selected_document") != selected_canonical:
            return NO_AUTHORITATIVE_SOURCE

    return selected_canonical

def git(root: Path, *args: str, nul: bool = False, raw: bool = False) -> str | None:
    """Run git, returning stdout or None when unavailable/failing.

    nul=True reads a NUL-separated path list, so filenames containing spaces
    are not split into fragments. raw=True returns stdout untouched: stripping
    a `git show` result would be a second, undeclared normalisation applied
    before the body hash ever sees the text.

    stdout is captured as bytes and decoded as UTF-8 by decode_git_output().
    `subprocess(text=True)` decoded with the console's *locale* codec instead:
    on a GBK console a UTF-8 document raised UnicodeDecodeError, `stdout`
    arrived as None, and DM-10 asserted the file "did not exist at
    approved_version" -- a claim about history that was never read. An
    undecodable read raises GitOutputDecodeError, which says "decode" and is
    reported as INCOMPLETE (exit 2), never as a content verdict.
    """
    try:
        out = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True, check=False,
        )
    except OSError:
        return None
    if out.returncode != 0:
        return None
    text = decode_git_output(out.stdout, "git " + " ".join(args))
    return text if (nul or raw) else text.strip()


SHALLOW_HISTORY_ERROR = (
    "cannot verify approval binding on a shallow clone; "
    "run git fetch --unshallow"
)


def _git_history_is_shallow(root: Path) -> bool:
    """Whether this clone holds truncated history. Fails closed if unknowable.

    Shallow history is not itself a defect: a clone deep enough to contain
    every approval pin answers DM-10 correctly. It only matters once a pin
    fails to resolve, because then "absent here" and "never existed" become
    indistinguishable. This is probed once at startup; the per-pin decision
    in check_approval_binding needs no further git call.
    """
    if git(root, "rev-parse", "--git-dir") is None:
        # No work tree at all: DM-10 already reports binding NOT VERIFIED.
        return False
    answer = git(root, "rev-parse", "--is-shallow-repository", raw=True)
    shallow = (answer or "").strip().lower()
    if shallow == "true":
        return True
    if shallow == "false":
        return False
    raise RuntimeError(
        "Unable to determine whether the Git repository has complete history: "
        f"unexpected rev-parse output {answer!r}"
    )


def check_approval_binding(root: Path, rel: str, text: str, meta: dict,
                           is_git: bool,
                           shallow: bool = False) -> tuple[list[str], list[str], list[str]]:
    """DM-10: an Approved decision binds to a version, and must go stale.

    `unanswerable` is a third outcome beside errors and notes: a pin that does
    not resolve on truncated history. It is not a violation and not a pass, so
    the caller turns it into exit 2 (INCOMPLETE), never exit 1.
    """
    errors: list[str] = []
    notes: list[str] = []
    unanswerable: list[str] = []
    approval = dig(meta, "lifecycle", "approval") or {}
    if approval.get("decision_status") != "Approved":
        return errors, notes, unanswerable
    scheme = dig(approval, "approved_version", "scheme")
    value = dig(approval, "approved_version", "value")
    if not scheme or not value:
        return errors, notes, unanswerable  # DM-03 already reported it.
    current = body_hash(text)

    if scheme == "content-hash":
        recorded = str(value).strip().lower()
        stale = recorded != current
    else:
        if not is_git:
            notes.append(
                f"DM-10 {rel}: approval binding NOT VERIFIED (no git work tree); "
                "run the gate inside the repository"
            )
            return errors, notes, unanswerable
        # Pin to an immutable commit id. A branch or tag name can move, which
        # would silently re-point the approval at different content.
        if not COMMIT_RE.match(str(value).strip()):
            errors.append(
                f"DM-10 approved_version {value!r} must be a full 40-hex commit id, "
                "not a branch, tag or abbreviated reference"
            )
            return errors, notes, unanswerable
        commit = None
        try:
            commit = git(
                root, "rev-parse", "--verify", "--quiet", f"{value}^{{commit}}"
            )
        except GitOutputDecodeError as exc:
            unanswerable.append(f"DM-10 {rel}: {exc}")
            return errors, notes, unanswerable
        if not commit:
            # "Absent from this clone" and "never existed" are indistinguishable
            # on truncated history. Only the second is a policy violation, so
            # the first must never wear the second's message.
            if shallow:
                unanswerable.append(f"DM-10 {rel}: {SHALLOW_HISTORY_ERROR}")
            else:
                errors.append(
                    f"DM-10 approved_version {value!r} is not a commit in this repository"
                )
            return errors, notes, unanswerable
        historical = None
        try:
            historical = git(root, "show", f"{commit}:{rel}", raw=True)
        except GitOutputDecodeError as exc:
            unanswerable.append(f"DM-10 {rel}: {exc}")
            return errors, notes, unanswerable
        if historical is None or historical == "":
            # A read that produced nothing is not evidence that the file was
            # never there: "absent" is assertable only when the object is
            # genuinely absent from that commit. An object that exists but
            # yields no readable text is a decode/read failure, and it must
            # not wear the message a real absence wears.
            try:
                size = git(root, "cat-file", "-s", f"{commit}:{rel}")
            except GitOutputDecodeError as exc:
                unanswerable.append(f"DM-10 {rel}: {exc}")
                return errors, notes, unanswerable
            if size is None:
                if historical is None:
                    errors.append(
                        f"DM-10 {rel} did not exist at approved_version {value[:12]}; "
                        "the approval cannot be bound to that version"
                    )
                    return errors, notes, unanswerable
                unanswerable.append(
                    f"DM-10 {rel}: git show returned empty output for "
                    f"{value[:12]}:{rel} and git cat-file cannot size it; the "
                    "approved version could not be read"
                )
                return errors, notes, unanswerable
            if historical is None or size != "0":
                unanswerable.append(
                    f"DM-10 {rel}: git show produced "
                    f"{'no' if historical is None else 'empty'} output for "
                    f"{value[:12]}:{rel} although the blob exists ({size} bytes); "
                    "a decode or read failure is not evidence that the file was absent"
                )
                return errors, notes, unanswerable
            # An empty file is a real, readable version: hash its empty text.
            historical = ""
        stale = body_hash(historical) != current

    if not stale:
        if approval.get("approval_applicability") == "Not-Applicable-To-Current-Version":
            notes.append(
                f"DM-10 {rel}: text is unchanged since approved_version, but "
                "approval_applicability says otherwise (conservative, allowed)"
            )
        return errors, notes, unanswerable

    if dig(meta, "lifecycle", "modification_status") != "Pending-Reapproval":        errors.append(
            "DM-10 content changed after approved_version: "
            "modification_status MUST be Pending-Reapproval"
        )
    if approval.get("approval_applicability") != "Not-Applicable-To-Current-Version":
        errors.append(
            "DM-10 content changed after approved_version: approval_applicability "
            "MUST be Not-Applicable-To-Current-Version (a stale approval MUST NOT "
            "be presented as current)"
        )
    return errors, notes, unanswerable


def check_scope_and_relations(root: Path, docs: dict[str, dict]) -> list[str]:
    """DM-07 uniqueness, DM-11 resolution integrity, DM-12 mirror, DM-13 graph."""
    errors: list[str] = []
    scopes: dict[str, list[str]] = {}
    for rel, meta in docs.items():
        scope_id = dig(meta, "authority", "canonical_scope_id")
        if scope_id:
            scopes.setdefault(str(scope_id), []).append(rel)

    for scope_id, owners in sorted(scopes.items()):
        canonical = [
            rel for rel in owners
            if dig(docs[rel], "authority", "canonical_status") == "Canonical"
        ]
        if len(canonical) > 1:
            errors.append(
                f"DM-07 scope {scope_id!r} has {len(canonical)} Canonical documents: "
                + ", ".join(sorted(canonical))
            )
        resolutions = [
            (rel, dig(docs[rel], "authority", "canonical_conflict_resolution"))
            for rel in owners
            if isinstance(dig(docs[rel], "authority", "canonical_conflict_resolution"), dict)
        ]
        if resolutions:
            if len(resolutions) > 1:
                errors.append(
                    f"DM-11 scope {scope_id!r} has {len(resolutions)} resolution "
                    "records: " + ", ".join(sorted(rel for rel, _ in resolutions))
                )
            selected = dig(resolutions[0][1], "selected_document")
            if selected:
                selected = rel_path(
                    selected, f"scope {scope_id!r} resolution selected_document", errors
                )
                if selected is None:
                    pass
                elif selected not in owners:
                    errors.append(
                        f"DM-11 scope {scope_id!r} resolution selects {selected!r}, "
                        "which does not declare this scope"
                    )
                elif canonical != [selected]:
                    errors.append(
                        f"DM-11 scope {scope_id!r} resolution selects {selected!r}, "
                        f"which is not the unique Canonical document "
                        f"({canonical or 'none holds Canonical'})"
                    )

        # Canonical authority visibility (non-fatal diagnostic).
        # A scope without an authoritative source is reported for visibility.
        # This is intentionally not added to `errors`: incomplete canonical
        # adoption is tracked by the adoption backlog and does not, by itself,
        # fail this document-management gate.
        if resolve_canonical(docs, scope_id) == NO_AUTHORITATIVE_SOURCE:
            conflicted = [
                rel for rel in owners
                if dig(docs[rel], "authority", "canonical_conflict_status")
                in ("Under-Review", "Resolved")
            ]
            if conflicted:
                print(f"  conflict: scope {scope_id!r} has no authoritative source")

    # DM-12 bilingual counterpart: existence, classification, language,
    # same-source membership, metadata parity, and complete group closure.
    #
    # A normal group has one authoritative source. Its en / zh-CN fields
    # name the primary language mirrors; `mirrors` names additional mirrors.
    # Every mirror names the same source, and the source must list every
    # mirror that names it.
    #
    # A source-less group is explicit, not implicit: every member declares
    # NO_AUTHORITATIVE_SOURCE, supplies the same non-empty reason, and links
    # to every other member. A singleton or incomplete group is an error.
    lang_prefix = {
        "en": "docs/en/",
        "zh-CN": "docs/zh-CN/",
    }
    mirror_prefixes = tuple(lang_prefix.values())

    def source_of(meta: dict, rel: str) -> str | None:
        node = meta.get("bilingual_counterpart")
        if not isinstance(node, dict):
            return None
        source = node.get("source")
        if source == NO_AUTHORITATIVE_SOURCE:
            return NO_AUTHORITATIVE_SOURCE
        if source is None:
            return None
        return rel_path(
            source,
            f"{rel}: bilingual_counterpart.source",
            errors,
        )

    def absence_reason_of(meta: dict):
        node = meta.get("bilingual_counterpart")
        if not isinstance(node, dict):
            return None
        return node.get("source_absence_reason")

    def counterpart_targets(meta: dict, rel: str) -> list[str]:
        """Resolve all declared mirror targets, failing closed on bad shape."""
        node = meta.get("bilingual_counterpart")
        if not isinstance(node, dict):
            return []

        targets: list[str] = []
        seen: set[str] = set()

        def add_target(field: str, value, expected_prefix: str | None) -> None:
            if value is None:
                return

            target_rel = rel_path(
                value,
                f"{rel}: bilingual_counterpart.{field}",
                errors,
            )
            if target_rel is None:
                return

            if target_rel == rel:
                errors.append(
                    f"DM-12 {rel}: bilingual_counterpart.{field} points to itself"
                )
                return

            if target_rel in seen:
                errors.append(
                    f"DM-12 {rel}: counterpart {target_rel} is declared more "
                    "than once"
                )
                return
            seen.add(target_rel)

            if expected_prefix is not None:
                if not target_rel.startswith(expected_prefix):
                    errors.append(
                        f"DM-12 {rel}: bilingual_counterpart.{field} must point "
                        f"under {expected_prefix}, got {target_rel}"
                    )
            elif not target_rel.startswith(mirror_prefixes):
                errors.append(
                    f"DM-12 {rel}: bilingual_counterpart.mirrors entry must "
                    f"point under docs/en/ or docs/zh-CN/, got {target_rel}"
                )

            target_path = root / target_rel
            if target_path.is_symlink() or not target_path.is_file():
                errors.append(
                    f"DM-12 {rel}: counterpart {target_rel} is not a regular "
                    "repository file"
                )
                return

            # Do not let a file reached through a symlinked parent become a
            # classified mirror by following the link.
            parent = target_path.parent
            unsafe_parent = False
            while parent != root and root in parent.parents:
                if parent.is_symlink():
                    unsafe_parent = True
                    break
                parent = parent.parent
            if unsafe_parent:
                errors.append(
                    f"DM-12 {rel}: counterpart {target_rel} is reached through "
                    "a symlinked parent"
                )
                return

            other = docs.get(target_rel)
            if other is None:
                errors.append(
                    f"DM-12 {rel}: counterpart {target_rel} exists but carries "
                    "no document_metadata, so parity cannot be verified"
                )
                return

            targets.append(target_rel)

        for lang, expected_prefix in lang_prefix.items():
            add_target(lang, node.get(lang), expected_prefix)

        mirrors = node.get("mirrors", [])
        if not isinstance(mirrors, list):
            errors.append(
                f"DM-12 {rel}: bilingual_counterpart.mirrors must be a list"
            )
        else:
            for index, value in enumerate(mirrors):
                add_target(f"mirrors[{index}]", value, None)

        return targets

    # Resolve every outgoing counterpart declaration once. The same resolved
    # set is used for pairwise validation, reverse closure, and source-less
    # group closure; no second interpretation of the fields is permitted.
    targets_by_document: dict[str, set[str]] = {}
    listed_by_source: dict[str, set[str]] = defaultdict(set)

    for rel, meta in docs.items():
        counterpart = meta.get("bilingual_counterpart")
        if not isinstance(counterpart, dict):
            targets_by_document[rel] = set()
            continue

        own_source = source_of(meta, rel)
        absence_reason = absence_reason_of(meta)

        if own_source == NO_AUTHORITATIVE_SOURCE:
            if not isinstance(absence_reason, str) or not absence_reason.strip():
                errors.append(
                    f"DM-12 {rel}: source is NO_AUTHORITATIVE_SOURCE but "
                    "source_absence_reason is missing or empty"
                )
            if not rel.startswith(mirror_prefixes):
                errors.append(
                    f"DM-12 {rel}: NO_AUTHORITATIVE_SOURCE is valid only for "
                    "a document under docs/en/ or docs/zh-CN/"
                )
        elif absence_reason is not None:
            errors.append(
                f"DM-12 {rel}: source_absence_reason is only valid when "
                "source is NO_AUTHORITATIVE_SOURCE"
            )

        if (
            own_source
            and own_source != NO_AUTHORITATIVE_SOURCE
            and own_source.startswith(mirror_prefixes)
        ):
            errors.append(
                f"DM-12 {rel}: source must be the authoritative file, not a "
                f"mirror ({own_source})"
            )

        targets = counterpart_targets(meta, rel)
        targets_by_document[rel] = set(targets)
        listed_by_source[rel].update(targets)

        for target_rel in targets:
            other = docs[target_rel]
            others_source = source_of(other, target_rel)
            other_reason = absence_reason_of(other)

            # Every member of a source-less group must declare the same
            # explicit absence state. It cannot point into a normal group.
            if own_source == NO_AUTHORITATIVE_SOURCE:
                if others_source != NO_AUTHORITATIVE_SOURCE:
                    errors.append(
                        f"DM-12 {rel} -> {target_rel}: source-less group member "
                        "does not declare NO_AUTHORITATIVE_SOURCE"
                    )
                if other_reason != absence_reason:
                    errors.append(
                        f"DM-12 {rel} -> {target_rel}: "
                        "source_absence_reason disagrees"
                    )

            # A normal mirror may link to its source or to a sibling mirror
            # that declares that same source. A source document has no source
            # of its own; its mirrors must name it.
            elif own_source:
                if (
                    target_rel != own_source
                    and others_source != own_source
                ):
                    errors.append(
                        f"DM-12 {rel} -> {target_rel}: neither its source "
                        f"({own_source}) nor a sibling mirror of it "
                        f"({others_source!r})"
                    )
            elif others_source != rel:
                errors.append(
                    f"DM-12 {rel} <-> {target_rel}: the counterpart does not "
                    f"name {rel} as its source"
                )

            for field in (
                ("domain",),
                ("role",),
                ("authority", "normative_status"),
            ):
                mine = dig(meta, *field)
                theirs = dig(other, *field)
                if mine != theirs:
                    errors.append(
                        f"DM-12 {rel}: {'.'.join(field)} {mine!r} disagrees "
                        f"with {target_rel} ({theirs!r})"
                    )

            # Only one carrier of canonical authority; a mirror is a copy.
            if (
                dig(other, "authority", "canonical_status") == "Canonical"
                and dig(meta, "authority", "canonical_status") == "Canonical"
            ):
                errors.append(
                    f"DM-12 {rel}: both a document and its mirror claim "
                    f"Canonical ({target_rel})"
                )

    # Every normal mirror must appear in its source's list. The source's
    # reverse-closure set includes en, zh-CN, and every additional mirror.
    for rel, meta in docs.items():
        in_mirror_root = rel.startswith(mirror_prefixes)
        source_rel = source_of(meta, rel)

        if in_mirror_root and not source_rel:
            errors.append(
                f"DM-12 {rel}: lives under a language mirror root but declares "
                "no bilingual_counterpart.source, so it belongs to no group"
            )

        if not source_rel or source_rel == NO_AUTHORITATIVE_SOURCE:
            continue

        if source_rel not in docs:
            errors.append(
                f"DM-12 {rel}: names {source_rel} as its source, but that file "
                "is not a classified governed document"
            )
            continue

        if rel not in listed_by_source[source_rel]:
            errors.append(
                f"DM-12 {rel}: names {source_rel} as its source, but "
                f"{source_rel} does not list this mirror"
            )

    # A source-less group is a closed, fully connected group, not a collection
    # of documents that happen to use the sentinel. Every member must name
    # every other member, and no member may point outside the group.
    source_less_members = {
        rel
        for rel, meta in docs.items()
        if source_of(meta, rel) == NO_AUTHORITATIVE_SOURCE
    }

    unseen = set(source_less_members)
    while unseen:
        seed = unseen.pop()
        group = {seed}
        pending = [seed]

        while pending:
            current = pending.pop()
            for target_rel in targets_by_document.get(current, set()):
                if target_rel in source_less_members and target_rel not in group:
                    group.add(target_rel)
                    unseen.discard(target_rel)
                    pending.append(target_rel)

        if len(group) < 2:
            errors.append(
                f"DM-12 {seed}: isolated NO_AUTHORITATIVE_SOURCE member; "
                "a source-less group must contain at least two linked members"
            )
            continue

        for rel in sorted(group):
            declared = targets_by_document.get(rel, set())
            expected = group - {rel}
            if declared != expected:
                missing = sorted(expected - declared)
                extra = sorted(declared - expected)
                errors.append(
                    f"DM-12 {rel}: source-less group must list every other "
                    f"member; missing={missing}, outside_group={extra}"
                )


    # DM-13 supersession graph.
    graph: dict[str, list[str]] = {}
    for rel, meta in docs.items():
        targets = dig(meta, "lifecycle", "supersession", "supersedes")
        if not targets:
            continue
        if not isinstance(targets, list):
            errors.append(f"DM-13 {rel}: supersedes must be a list")
            continue
        resolved: list[str] = []
        for target in targets:
            target_rel = rel_path(
                target, f"DM-13 {rel}: supersedes", errors
            )
            if target_rel is None:
                continue
            if target_rel == rel:
                errors.append(f"DM-13 {rel}: a document cannot supersede itself")
                continue
            if not (root / target_rel).is_file():
                errors.append(
                    f"DM-13 {rel}: supersedes target does not exist: {target_rel}"
                )
                continue
            resolved.append(target_rel)
        graph[rel] = resolved

    def visit(node: str, path: list[str]) -> None:
        for target in graph.get(node, []):
            if target in path:
                errors.append(
                    "DM-13 supersession cycle: " + " -> ".join(path + [target])
                )
                return
            visit(target, path + [target])

    for node in graph:
        visit(node, [node])

    return errors


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------

def inside_repo(root: Path, rel: str) -> bool:
    """True when rel resolves to a regular file that is physically in root.

    `Path.is_symlink()` only inspects the final component: a file at
    `docs/governance/x.md` whose *parent* is a link to /outside still reads
    /outside/x.md, and nothing about `x.md` says so. Proving containment means
    resolving the whole path and comparing it to the resolved root, which also
    catches `..` and link chains in any component.
    """
    try:
        real = (root / rel).resolve(strict=True)
        real_root = root.resolve(strict=True)
    except (OSError, RuntimeError):
        return False
    if real_root not in real.parents:
        return False
    return real.is_file()


_REGISTRY: dict[str, dict] = {}

def registry(root: Path) -> dict:
    """The scope registry, parsed once per content. Fail-closed on absence.

    Governed roots come from NORMATIVE_ROOTS; *backlog* roots come from here.
    A backlog directory is scanned and counted as unclassified, so "27 documents
    are not yet migrated" is a number the gate produces rather than a claim the
    registry makes. It is keyed on content for the same reason schema() is.
    """
    path = root / SCOPE_REGISTRY
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise SystemExit(f"cannot read scope registry {SCOPE_REGISTRY}: {exc}")
    key = hashlib.sha256(text.encode("utf-8")).hexdigest()
    if key not in _REGISTRY:
        try:
            loaded = parse_yaml_subset(text)
        except ParseError as exc:
            raise SystemExit(f"cannot read scope registry {SCOPE_REGISTRY}: {exc}")
        _REGISTRY[key] = loaded
    return _REGISTRY[key]

def backlog_roots(root: Path) -> tuple[str, ...]:
    """Directories declared as backlog: scanned, counted, expected to shrink.

    A malformed registry yields no backlog roots instead of stopping the run.
    `governed_files()` is called before `check_scope_registry()` and has no
    error channel; raising here would replace DM-14's diagnostic with a
    traceback-free exit that names no rule. The registry check runs next and
    reports the parse failure properly, so nothing is silently tolerated.
    """
    try:
        node = registry(root).get("backlog")
    except SystemExit:
        return ()
    if not isinstance(node, dict):
        return ()
    return tuple(sorted(str(name).strip("/") for name in node))

# A number immediately followed by a document noun is a claim about how many
# documents there are. Only `documents:` is allowed to make that claim: prose
# that repeats the number is a second copy of a fact, and a second copy is a
# copy that can disagree. The twelfth review found `documents: 27` beside
# "26 architecture documents" in the English reason -- a number stated twice
# and true once. Checking that two statements agree is weaker than not having
# two statements, so the registry prose is now forbidden from stating a count.
#
# Coverage: digits, optional `architecture`, then a document noun -- English
# `documents`, `docs`, `files`, `Markdown`, Chinese `份`, `个`, `篇`, `文档`,
# `文件`. Spelled-out numbers are also caught (`twenty-seven documents`), because
# a spelled-out count is still a second statement of the count: the fact that a
# regex cannot parse English is not a licence to restate the number in prose.
# Numbers written as words are matched by a small explicit list of English and
# Chinese numerals.
#
# Still not caught: a noun outside the list (`27 artefacts`), and a number
# separated from its noun by something other than whitespace. Neither is
# declared acceptable -- they are simply not detected, and the guarantee that
# matters is elsewhere: the count is *checked against the disk*. This rule only
# reduces the number of places a wrong count can be written, and no test asserts
# that a gap stays a gap, because a test that protects a shortfall also blocks
# fixing it.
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


def _count(value) -> int | None:
    """A non-negative integer declared as a YAML scalar.

    The subset reader has no numeric type: `documents: 27` arrives as "27".
    Accepting a digit string keeps the reader honest about what it can prove --
    it does not pretend to parse numbers -- while still rejecting `documents:
    many` or `documents: -1` as the registry errors they are.
    """
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value >= 0 else None
    if isinstance(value, str) and value.isdigit():
        return int(value)
    return None


def governed_prefixes() -> tuple[str, ...]:
    """Paths that are governed regardless of which root they sit under.

    docs/ is backlog, but docs/en, docs/zh-CN and the gap record inside it are
    governed. The same list has to be used by the counter and the scanner, or
    they disagree about what they are counting -- which is exactly the defect
    the tenth review found.
    """
    return tuple(NORMATIVE_ROOTS) + GOVERNED_FILES

def scan_root(root: Path, name: str, skip: tuple[str, ...] = ()) -> tuple[list[Path], list[str]]:
    """Walk one root, returning (markdown files, problems).

    There is deliberately one walk, not two. `backlog_counts()` and
    `governed_files()` used to traverse the tree separately with different skip
    rules, and the tenth review showed what that costs: a symlinked `docs/` was
    skipped by the counter (so the declared count was compared to nothing) and
    skipped by the scanner (so the run reported `0 governed documents` and exit
    0). Two traversals can disagree; one cannot.

    `skip` holds prefixes this root must not descend into, because they are
    governed by another root.

    A symlink is *reported*, never silently dropped. Dropping it is what made
    the failure silent: a link is either a mistake or content the gate cannot
    verify, and both deserve a diagnostic rather than a shorter file list.
    """
    files: list[Path] = []
    problems: list[str] = []
    _seen_casefold: dict[str, str] = {}
    base = root / name
    if base.is_symlink():
        problems.append(
            f"DM-14 {name} is a symbolic link; a governed or backlog root must be "
            f"a real directory inside the repository, not a pointer to one"
        )
        return files, problems
    if not base.is_dir():
        return files, problems

    # `os.walk` swallows errors by default: an unreadable directory is skipped
    # and the walk continues, so a permission problem would shrink the scanned
    # set with no diagnostic -- the same silent-shortening failure the tenth
    # review found in the two-walk version, arriving by a different route.
    def on_error(exc: OSError) -> None:
        where = getattr(exc, "filename", None) or name
        problems.append(f"DM-14 cannot read {where}: {exc.strerror or exc}")

    for dirpath, dirnames, filenames in os.walk(
        base, followlinks=False, onerror=on_error,
    ):
        here = Path(dirpath)
        rel_dir = here.relative_to(root).as_posix()
        # Prune symlinked directories and governed subtrees before descending,
        # so a link cannot pull files from outside into the count.
        kept = []
        for d in sorted(dirnames):
            child = here / d
            rel_child = (rel_dir + "/" + d) if rel_dir != "." else d
            if child.is_symlink():
                problems.append(
                    f"DM-14 {rel_child} is a symbolic link; the gate does not "
                    f"follow links, and a linked directory would make the scanned "
                    f"set depend on a target outside the repository"
                )
                continue
            if any(rel_child == s or rel_child.startswith(s + "/") for s in skip):
                continue
            kept.append(d)
        dirnames[:] = kept
        for f in sorted(filenames):
            if not f.lower().endswith(".md"):
                continue
            path = here / f
            rel = path.relative_to(root).as_posix()
            if any(rel == s or rel.startswith(s + "/") for s in skip):
                continue
            _rel_posix = rel
            _folded = _rel_posix.casefold()
            if _folded in _seen_casefold:
                problems.append(f"DM-14: case-insensitive duplicate relative path {_rel_posix!r} collides with {_seen_casefold[_folded]!r}")
            else:
                _seen_casefold[_folded] = _rel_posix
            if path.is_symlink():
                problems.append(
                    f"DM-14 {rel} is a symbolic link; a governed document must be "
                    f"a regular file inside the repository"
                )
                continue
            files.append(path)
    return files, problems

def backlog_counts(root: Path) -> tuple[dict[str, int], list[str]]:
    """Actual Markdown count per backlog root, and anything the walk refused.

    Returns problems as well as counts: a root that could not be walked has no
    trustworthy count, and reporting zero for it would be a lie the registry
    comparison would then accept.
    """
    skip = governed_prefixes()
    counts: dict[str, int] = {}
    problems: list[str] = []
    for name in backlog_roots(root):
        found, issues = scan_root(root, name, skip)
        problems += issues
        if not issues:
            counts[name] = len(found)
    return counts, problems

def collect_governed(root: Path) -> tuple[list[Path], list[str]]:
    """The governed set, built once, with every problem the walk found.

    Three sources feed this set -- normative roots, backlog roots, and
    individually governed files -- and the eleventh review was right that
    concatenating them at the call site was not a unified scan. Two defects
    followed from that shape and both are fixed here:

      * the problems from `scan_root()` were discarded (`found, _ = ...`), so a
        symlinked subdirectory inside a *normative* root produced no diagnostic
        at all -- only backlog problems reached DM-14 (R11-05);
      * nothing enforced uniqueness, so a path reachable both as a governed
        file and through a root could be classified twice, inflating the counts
        that DM-14's accounting identity is supposed to make trustworthy
        (R11-01).

    The set is therefore returned as a set-like list: one entry per resolved
    path, and the problems travel with it instead of being dropped.
    """
    problems: list[str] = []
    backlog = set(backlog_roots(root))
    skip = governed_prefixes()
    seen: dict[str, Path] = {}

    def add(path: Path) -> None:
        # Keyed on the resolved path: two spellings of one file are one file.
        # A symlink never reaches here -- scan_root() reports it instead -- so
        # this cannot silently collapse a link into its target.
        try:
            key = path.resolve(strict=True).as_posix()
        except (OSError, RuntimeError) as exc:
            # Falling back to the unresolved spelling would let one file enter
            # the set twice under two names -- the duplication this function
            # exists to prevent. An unresolvable path is a problem, not a key.
            problems.append(f"DM-01 cannot resolve {path}: {exc}")
            return
        seen.setdefault(key, path)

    for name in NORMATIVE_ROOTS + tuple(sorted(backlog)):
        # A backlog root must not re-scan a governed subtree inside it.
        found, issues = scan_root(root, name, skip if name in backlog else ())
        problems += issues
        for path in found:
            add(path)

    # Individually governed files. They are checked with inside_repo() -- the
    # same containment proof the registry uses -- and then enter the same set,
    # so the declared set and the scanned set cannot diverge.
    for rel in GOVERNED_FILES:
        if inside_repo(root, rel):
            add(root / rel)
        else:
            problems.append(
                f"DM-14 collect_governed: governed file {rel} is not a "
                f"regular file inside the repository "
                f"(missing, a symlink, or reached through one)"
            )

    return list(seen.values()), problems

def governed_files(root: Path) -> list[Path]:
    """The governed set alone. **Diagnostics only -- never a verdict.**

    This function discards the walk's problems, so a caller that decides
    pass/fail from it is deciding on a possibly-truncated list. That is not a
    style preference: the tenth review's blocker was exactly this shape, a scan
    that reported `0 governed documents` and exit 0.

    `main()` therefore uses `collect_governed()`, and T67 asserts that
    `governed_files()` has no other production caller -- a grep over the
    scripts, not a comment promising good behaviour.
    """
    files, _ = collect_governed(root)
    return files

def prose_only_status(paths: list[Path]) -> tuple[int, dict[str, int]]:
    """Documents whose status is prose-only (issue #481).

    "Prose-only" is precise: the file has at least one body `- Status:` line
    and no metadata block at all, so DM-02 has nothing to read. A file that
    carries both is no longer prose-only -- its status is machine-readable, and
    the body line is then a human record, which the policy does not forbid.

    The population is the gate's own governed set (`collect_governed`), not a
    second hard-coded root. The defect is "DM-02 cannot see this file", and the
    files DM-02 is applied to are exactly the governed set; a narrower root
    under-reported the class by six files, three of them with no metadata block
    at all (adr/ and the 14-ai-development top level).

    Returns (file count, value -> occurrence count). Never a verdict.
    """
    files = 0
    values: dict[str, int] = {}
    for path in paths:
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            # Unreadable is the walk's problem, reported there. A census that
            # guessed would be worse than one that undercounts.
            continue
        found = PROSE_STATUS_LINE.findall(text)
        if not found:
            continue
        try:
            metadata = read_metadata(text)
        except ParseError:
            # The authoritative document scan reports malformed front matter
            # as DM-01. This advisory census must not replace that diagnostic
            # with an uncaught traceback.
            continue
        if metadata is not None:
            continue
        files += 1
        for value in found:
            values[value] = values.get(value, 0) + 1
    return files, values

def _hex(value, length: int) -> bool:
    """A lowercase hex digest of exactly `length` characters."""
    return isinstance(value, str) and re.fullmatch(rf"[0-9a-f]{{{length}}}", value) is not None

def _rule_code(error: str) -> str:
    """The rule id an error message is tagged with, or ''.

    Anchored and two digits wide, so a rule id *mentioned* inside a message
    ("DM-15b ... DM-01") is never mistaken for the message's own rule.
    """
    match = re.match(r"^(DM-\d{2})\b", error)
    return match.group(1) if match else ""

def _manifest_pin(text: str, field: str, *, any_indent: bool = False) -> str | None:
    """One `field: value` line from a work-item manifest.

    Deliberately not a YAML parse. Manifests use block scalars, which the
    registry's subset parser refuses, and this gate is not the manifest's
    reader: `scripts/ci/check_manifest_blob_pins.py` parses them, compares the
    bytes, and is where a malformed manifest is already a failure. Here the only
    question is whether the pin this exemption leans on is *declared*, so a
    scalar on its own line is the whole contract. `any_indent` exists for the
    byte count, which some work items declare only inside the `session_evidence`
    record (`executed_prompt_bytes`) and never at the top level.
    """
    prefix = r"^[ \t]*" if any_indent else r"^"
    match = re.search(
        rf"{prefix}{re.escape(field)}:[ \t]*(\S.*?)[ \t]*$", text, re.MULTILINE
    )
    if not match:
        return None
    value = match.group(1).strip()
    if len(value) > 1 and value[0] == value[-1] and value[0] in ("'", '"'):
        value = value[1:-1]
    return value

def evidence_exemptions(root: Path) -> tuple[dict[str, dict], list[str]]:
    """Registered immutable-prompt-evidence exemptions, and every problem.

    Fail-closed in four directions, because each one is a way an exemption list
    turns into a hiding place: an entry the gate cannot validate is an error; an
    entry that names no file is an error; an entry whose sibling manifest does
    not pin that exact path is an error; an unreadable registry is an error, not
    an empty exemption list.

    Returns the granted set only. Nothing is granted by a prefix, a glob or a
    directory -- GAP-27 section 3 measured what a prefix exemption costs.
    """
    path = root / SCOPE_REGISTRY
    try:
        registry = parse_yaml_subset(path.read_text(encoding="utf-8"))
    except (OSError, ParseError) as exc:
        return {}, [f"DM-14 cannot read scope registry {SCOPE_REGISTRY}: {exc}"]

    declared = registry.get("evidence_exemptions")
    if declared is None:
        return {}, []
    if not isinstance(declared, dict):
        return {}, ["DM-14 evidence_exemptions must be a mapping keyed by exact path"]

    granted: dict[str, dict] = {}
    errors: list[str] = []
    for rel, entry in declared.items():
        where = f"evidence_exemptions {rel!r}"
        if not isinstance(entry, dict):
            errors.append(f"DM-14 {where} must be a mapping")
            continue
        unknown = sorted(set(entry) - EVIDENCE_ENTRY_KEYS)
        if unknown:
            # Not ignored: an unknown key is a claim this gate cannot read, and
            # `all_rules: true` must not pass because nobody implemented it.
            errors.append(f"DM-14 {where} declares unknown key(s) {unknown}")
            continue

        rel = str(rel).strip()
        if "\\" in rel or rel.startswith("/") or ".." in rel.split("/"):
            errors.append(
                f"DM-14 {where} must be a normalised repository-relative path"
            )
            continue
        if not rel.startswith(EVIDENCE_PREFIX):
            errors.append(f"DM-14 {where} must sit under {EVIDENCE_PREFIX}")
            continue
        if not EVIDENCE_FILE_RE.match(rel.rsplit("/", 1)[-1]):
            errors.append(
                f"DM-14 {where} must name a prompt-v<N>.md snapshot, not a prefix "
                f"or a glob: one entry, one exact file"
            )
            continue

        kind = entry.get("exemption_kind")
        if kind not in EVIDENCE_EXEMPTION_KINDS:
            errors.append(
                f"DM-14 {where}.exemption_kind must be one of "
                f"{sorted(EVIDENCE_EXEMPTION_KINDS)}, got {kind!r}"
            )
            continue
        codes = entry.get("exempt_rule_codes")
        if not isinstance(codes, list) or set(map(str, codes)) != EVIDENCE_EXEMPT_RULES:
            errors.append(
                f"DM-14 {where}.exempt_rule_codes must be exactly "
                f"{sorted(EVIDENCE_EXEMPT_RULES)}, got {codes!r}"
            )
            continue
        pinned = entry.get("pinned_by")
        if not isinstance(pinned, list) or set(map(str, pinned)) != set(EVIDENCE_PIN_FIELDS):
            errors.append(
                f"DM-14 {where}.pinned_by must be exactly "
                f"{list(EVIDENCE_PIN_FIELDS)}, got {pinned!r}"
            )
            continue
        missing_reason = [
            field for field in ("reason", "reason_zh")
            if not str(entry.get(field) or "").strip()
        ]
        if missing_reason:
            errors.append(
                f"DM-14 {where} has no {missing_reason[0]} (GOV-DOC-001)"
            )
            continue

        target = root / rel
        if not inside_repo(root, rel) or not target.is_file():
            errors.append(
                f"DM-14 {where}.path {rel!r} is not a regular file inside the "
                f"repository (missing, a symlink, or reached through one)"
            )
            continue

        manifest = target.parent / "manifest.yaml"
        try:
            pin_text = manifest.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            errors.append(
                f"DM-14 {where} has no readable sibling manifest.yaml: {exc}"
            )
            continue
        if _manifest_pin(pin_text, "prompt_file") != rel:
            errors.append(
                f"DM-14 {where} sibling manifest does not declare "
                f"prompt_file: {rel!r}; an unpinned snapshot is not evidence"
            )
            continue
        if not _hex(_manifest_pin(pin_text, "prompt_sha256"), 64):
            errors.append(
                f"DM-14 {where} sibling manifest has no valid prompt_sha256"
            )
            continue
        size = _manifest_pin(pin_text, "prompt_bytes")
        if size is None:
            size = _manifest_pin(pin_text, "executed_prompt_bytes", any_indent=True)
        if size is None or not size.isdigit():
            errors.append(
                f"DM-14 {where} sibling manifest has no integer prompt byte count"
            )
            continue
        if not _hex(_manifest_pin(pin_text, "prompt_file_blob_sha"), 40):
            errors.append(
                f"DM-14 {where} sibling manifest has no valid prompt_file_blob_sha"
            )
            continue

        granted[rel] = entry

    return granted, errors

def check_scope_registry(root: Path) -> list[str]:
    """Prove the scan set is the declared set, and that nothing was left out.

    The accounting identity in main() only proves no file was dropped *inside*
    the scan. It is silent about a top-level directory the scan never entered:
    add `15-new-architecture/` with a policy document in it, and
    classified + unclassified == governed still holds while the gate reports a
    clean tree. This function closes that hole by requiring every top-level
    directory to be either governed or excluded with a reason, and by requiring
    the declared governed list to equal the enforced one.

    Three independent comparisons, so no single edit can satisfy it by accident:
      registry.governed  ==  NORMATIVE_ROOTS   (declared == enforced)
      on-disk dirs       ==  governed + excluded (nothing unaccounted for)
      docs/en, docs/zh-CN  governed            (mirrors are always in scope)
    """
    errors: list[str] = []
    path = root / SCOPE_REGISTRY
    try:
        registry = parse_yaml_subset(path.read_text(encoding="utf-8"))
    except (OSError, ParseError) as exc:
        return [f"DM-14 cannot read scope registry {SCOPE_REGISTRY}: {exc}"]

    # A published version that nothing compares is decoration. If the registry
    # is written for another generation, its `backlog:`/`excluded:` semantics
    # may differ, and reading it as current would be a silent misreading.
    declared_registry_version = registry.get("registry_version")
    if str(declared_registry_version) != REGISTRY_VERSION:
        errors.append(
            f"DM-14 {SCOPE_REGISTRY} declares registry_version "
            f"{declared_registry_version!r} but this gate implements "
            f"{REGISTRY_VERSION!r}"
        )

    declared = registry.get("governed")
    if not isinstance(declared, list) or not declared:
        errors.append(f"DM-14 {SCOPE_REGISTRY} must declare a non-empty governed list")
        declared = []
    declared = [str(x).strip("/") for x in declared]

    excluded = registry.get("excluded")
    if excluded is None:
        excluded = {}
    if not isinstance(excluded, dict):
        errors.append(f"DM-14 {SCOPE_REGISTRY} excluded must be a mapping")
        excluded = {}

    backlog = registry.get("backlog")
    if backlog is None:
        backlog = {}
    if not isinstance(backlog, dict):
        errors.append(f"DM-14 {SCOPE_REGISTRY} backlog must be a mapping")
        backlog = {}

    for name, node in backlog.items():
        if not isinstance(node, dict):
            errors.append(f"DM-14 backlog {name!r} must be a mapping with a count")
            continue
        declared_count = _count(node.get("documents"))
        if declared_count is None:
            errors.append(
                f"DM-14 backlog {name!r} must declare `documents` as a "
                f"non-negative integer, got {node.get('documents')!r}"
            )
        if not str(node.get("reason") or "").strip():
            errors.append(f"DM-14 backlog {name!r} has no reason")
        if not str(node.get("reason_zh") or "").strip():
            errors.append(f"DM-14 backlog {name!r} has no reason_zh (GOV-DOC-001)")
        # The count is a machine field; the prose explains, it does not count.
        # Requiring the two to agree would still leave two numbers to keep in
        # step, so the prose is simply not allowed to state one.
        for field in ("reason", "reason_zh"):
            said = COUNT_CLAIM_RE.findall(str(node.get(field) or ""))
            if said:
                errors.append(
                    f"DM-14 backlog {name!r} {field} restates a document count "
                    f"{said}; `documents:` is the only place a count may be "
                    f"stated, so the prose cannot drift from it"
                )

    for name, node in excluded.items():
        if not isinstance(node, dict):
            errors.append(f"DM-14 excluded {name!r} must be a mapping with a reason")
            continue
        kind = node.get("kind")
        if kind not in EXCLUSION_KINDS:
            errors.append(
                f"DM-14 excluded {name!r} must declare kind one of "
                f"{sorted(EXCLUSION_KINDS)}, got {kind!r}"
            )
        if not str(node.get("reason") or "").strip():
            errors.append(f"DM-14 excluded {name!r} has no reason")
        if not str(node.get("reason_zh") or "").strip():
            errors.append(f"DM-14 excluded {name!r} has no reason_zh (GOV-DOC-001)")

    overlap = sorted((set(declared) | set(backlog)) & set(excluded))
    if overlap:
        errors.append(f"DM-14 {overlap} are both governed-or-backlog and excluded")
    both = sorted(set(declared) & set(backlog))
    if both:
        errors.append(f"DM-14 {both} are both governed and backlog; pick one")

    # (1) declared == enforced
    enforced = set(NORMATIVE_ROOTS) - {"docs/en", "docs/zh-CN"}
    if set(declared) != enforced:
        only_declared = sorted(set(declared) - enforced)
        only_enforced = sorted(enforced - set(declared))
        errors.append(
            f"DM-14 scope registry and NORMATIVE_ROOTS disagree; "
            f"declared-only {only_declared}, enforced-only {only_enforced}"
        )

    # (2) every top-level directory is accounted for
    #
    # Hidden directories are included. Excluding them meant `.new-architecture/`
    # was not on disk as far as this check was concerned: not governed, not
    # excluded, not reported, not scanned. A dot is not an exemption.
    #
    # Two structural exceptions, and they are structural rather than declared:
    # `.git` is the version-control store and `target/` is Rust build output.
    # Both exist in some working copies and not others, so a registry entry
    # would assert something about a machine instead of about the repository --
    # a fresh clone would then fail for naming a directory it does not have.
    accounted = set(declared) | set(backlog) | set(excluded) | {"docs/en", "docs/zh-CN"}
    # `Path.is_dir()` follows links, so a symlink to a directory satisfied both
    # "is a directory" and "is a symlink" and was subtracted from the unknown
    # list twice: once as accounted, once as a link. It then also satisfied the
    # `missing` check below, which asks whether every *declared* directory
    # exists -- so pointing `docs` at /tmp/elsewhere made a registry entry true
    # that was false. Enumeration is by `is_dir() and not is_symlink()`: a link
    # is never a directory, for either purpose.
    links = sorted(p.name for p in root.iterdir() if p.is_symlink())
    if links:
        errors.append(
            f"DM-14 symbolic links at the repository root are not governed roots: {links}. "
            f"A symlink makes the governed set depend on a target outside the repository"
        )
    on_disk = {
        p.name for p in root.iterdir()
        if p.is_dir() and not p.is_symlink()
    } - STRUCTURAL_EXCEPTIONS
    unknown = sorted(on_disk - accounted)
    if unknown:
        errors.append(
            f"DM-14 top-level directories not accounted for: {unknown}. "
            f"Add each to {SCOPE_REGISTRY} as governed or excluded-with-reason"
        )
    missing = sorted((set(declared) | set(backlog) | set(excluded)) - on_disk)
    if missing:
        errors.append(
            f"DM-14 {SCOPE_REGISTRY} names directories that do not exist: {missing}"
        )

    # (3) the bilingual mirrors are always governed
    for mirror in ("docs/en", "docs/zh-CN"):
        # `is_dir()` follows links, so a symlinked mirror looked present while
        # the scanner refused to descend into it: the registry would assert the
        # mirror exists and the run would classify nothing from it.
        target = root / mirror
        if target.is_symlink():
            errors.append(
                f"DM-14 bilingual mirror directory {mirror} is a symbolic link; "
                f"a mirror must be real content of this repository"
            )
        elif not target.is_dir():
            errors.append(f"DM-14 bilingual mirror directory {mirror} is missing")

    # (4) individually governed files must exist and sit in an excluded dir:
    # otherwise GOVERNED_FILES is dead weight or a hidden scope expansion.
    registry_files = registry.get("governed_files")
    if registry_files is None:
        registry_files = []
    if not isinstance(registry_files, list):
        errors.append(f"DM-14 {SCOPE_REGISTRY} governed_files must be a sequence")
        registry_files = []
    registry_files = [str(x).lstrip("/") for x in registry_files]
    if set(registry_files) != set(GOVERNED_FILES):
        errors.append(
            f"DM-14 governed_files disagrees with the gate; "
            f"registry-only {sorted(set(registry_files) - set(GOVERNED_FILES))}, "
            f"gate-only {sorted(set(GOVERNED_FILES) - set(registry_files))}"
        )

    # (5) a declared backlog count must equal the count on disk. Without this,
    # `documents: 27` is a sentence rather than a claim: the number could drift
    # as files are added or migrated and nobody would notice. With it, the
    # registry either states the truth or the gate fails.
    actual, walk_problems = backlog_counts(root)
    errors += walk_problems
    for name, node in backlog.items():
        if not isinstance(node, dict):
            continue
        declared_count = _count(node.get("documents"))
        if declared_count is None or name not in actual:
            continue
        if declared_count != actual[name]:
            errors.append(
                f"DM-14 backlog {name!r} declares {declared_count} documents "
                f"but {actual[name]} are on disk; update the registry"
            )

    for rel in GOVERNED_FILES:
        # The same containment test the scanner uses. `is_file()` follows
        # symlinks, so a symlinked entry passed the registry while the scanner
        # skipped it: the declared set and the scanned set disagreed, which is
        # exactly what this function exists to prevent. A parent-directory link
        # is caught too, because containment is proven on the resolved path.
        if not inside_repo(root, rel):
            errors.append(
                f"DM-14 governed file {rel} is not a regular file inside the "
                f"repository (missing, a symlink, or reached through one)"
            )
            continue
        top = rel.split("/")[0]
        if top in declared:
            errors.append(
                f"DM-14 governed file {rel} is already covered by root {top}; "
                f"drop the individual entry"
            )
        elif top not in excluded and top not in backlog:
            errors.append(
                f"DM-14 governed file {rel} sits in {top}, which is neither "
                f"governed, backlog nor excluded: declare the directory's status first"
            )

    return errors


def categorized_scopes(root: Path) -> dict[str, dict]:
    """The registered classification scopes, or {} when none are declared.

    A malformed registry yields {} instead of stopping the run, for the reason
    `backlog_roots()` gives: this is called before the registry's own check has
    reported the parse failure, and raising here would replace that diagnostic
    with an exit that names no rule.
    """
    try:
        node = registry(root).get(CATEGORIZED_KEY)
    except SystemExit:
        return {}
    return node if isinstance(node, dict) else {}


def scope_baseline(node: dict):
    """Return a legacy path list or a versioned predicate mapping."""
    value = node.get("baseline")

    if isinstance(value, list) and all(
        isinstance(item, str) for item in value
    ):
        return ("paths", value)

    if isinstance(value, dict):
        predicate = value.get("predicate")
        version = value.get("version")
        if (
            isinstance(predicate, str)
            and isinstance(version, str)
        ):
            return ("predicate", {
                "predicate": predicate,
                "version": version,
            })

    return None


def check_categorized_scopes(
    root: Path,
    unclassified: list[str],
    archive_validation: tuple[set[str], list[str]] | None = None,
) -> tuple[dict[str, list[str]], list[str]]:
    """Attribute unclassified documents to registered scopes, and verify it.

    Returns (scope -> matched paths, errors). Matching is restricted to files
    that are already governed and lack metadata, so a scope can never shrink the
    governed set, never claim a classified document, and never claim a bilingual
    mirror: mirrors stay governed (DM-14) and stay uncategorized, which is what
    keeps 89 mirror documents visible as debt rather than filed away.

    Legacy scopes are compared set-for-set against the `baseline` list, never as
    a count. `historical-archive` instead declares a versioned predicate: the
    registry names the rule, the gate implements it, and the declared
    include/exclude must agree with that implementation. Membership is then the
    result of applying the predicate to the current tree, so a new work-item
    directory neither stales the baseline nor needs a re-pin. The predicate does
    not relax the content freeze -- that is checked against the Git diff.
    When main() supplies archive_validation, the historical-archive predicate
    has already been fully validated before the DM-01 pass. This function then
    reuses its member set and does not repeat predicate validation errors.
    """
    errors: list[str] = []
    scopes = categorized_scopes(root)
    if not scopes:
        return {}, errors
    matched: dict[str, list[str]] = {}
    owner: dict[str, str] = {}
    for name, node in sorted(scopes.items()):
        where = f"{CATEGORIZED_KEY} {name!r}"
        if (
            name == HISTORICAL_ARCHIVE_SCOPE
            and archive_validation is not None
        ):
            # main() already validated the complete predicate declaration
            # before DM-01. Reuse that exact membership result here, while
            # preserving the cross-scope ownership check.
            archive_members, _archive_errors = archive_validation
            hits = sorted(
                rel for rel in unclassified if rel in archive_members
            )
            for rel in hits:
                if rel.startswith(("docs/en/", "docs/zh-CN/")):
                    errors.append(
                        f"DM-14 {where} matched the bilingual mirror {rel}; "
                        f"mirrors are never categorized"
                    )
                elif rel in owner:
                    errors.append(
                        f"DM-14 {rel} is claimed by both "
                        f"{owner[rel]!r} and {name!r}"
                    )
                else:
                    owner[rel] = name
            matched[name] = hits
            continue
        if not isinstance(node, dict):
            errors.append(f"DM-14 {where} must be a mapping with a count")
            continue
        for key in sorted(node):
            if key not in SCOPE_FIELDS:
                errors.append(
                    f"DM-14 {where}: unknown key {key!r} (allowed: "
                    f"{', '.join(sorted(SCOPE_FIELDS))})"
                )
        recorded = scope_baseline(node)
        if recorded is None:
            errors.append(
                f"DM-14 {where} must declare a valid `baseline` (a path list "
                f"or a predicate/version mapping), got {node.get('baseline')!r}"
            )
        include = node.get("include")
        exclude = node.get("exclude")
        if exclude is None:
            exclude = []
        if not isinstance(include, list) or not include:
            errors.append(f"DM-14 {where} must declare a non-empty `include` sequence")
            continue
        if not isinstance(exclude, list):
            errors.append(f"DM-14 {where} `exclude` must be a sequence")
            continue
        patterns = [str(p) for p in list(include) + list(exclude)]
        if any(p.startswith("/") or ".." in p.split("/") for p in patterns):
            errors.append(
                f"DM-14 {where} patterns must be repository-relative POSIX "
                f"globs: {patterns}"
            )
            continue
        if any(str(p).startswith(("docs/en/", "docs/zh-CN/")) for p in include):
            errors.append(
                f"DM-14 {where} include must not name a bilingual mirror; "
                f"mirrors stay governed and uncategorized"
            )
            continue
        for field in ("reason", "reason_zh"):
            if not str(node.get(field) or "").strip():
                errors.append(f"DM-14 {where} has no {field}")
            said = COUNT_CLAIM_RE.findall(str(node.get(field) or ""))
            if said:
                errors.append(
                    f"DM-14 {where} {field} restates a document count {said}; "
                    f"a scope declares no count, so the prose cannot disagree "
                    f"with one"
                )
        hits = sorted(
            rel for rel in unclassified
            if any(fnmatchcase(rel, str(p)) for p in include)
            and not any(fnmatchcase(rel, str(p)) for p in exclude)
        )
        for rel in hits:
            if rel.startswith(("docs/en/", "docs/zh-CN/")):
                errors.append(
                    f"DM-14 {where} matched the bilingual mirror {rel}; "
                    f"mirrors are never categorized"
                )
            elif rel in owner:
                errors.append(
                    f"DM-14 {rel} is claimed by both {owner[rel]!r} and {name!r}"
                )
            else:
                owner[rel] = name
        matched[name] = hits
        if recorded is None:
            continue
        baseline_kind, baseline_value = recorded
        if name == HISTORICAL_ARCHIVE_SCOPE:
            if baseline_kind != "predicate":
                errors.append(
                    f"DM-14 {where} baseline must be a predicate mapping, "
                    f"not an enumerated path list"
                )
                continue
            predicate = baseline_value["predicate"]
            version = baseline_value["version"]
            definition = SCOPE_PREDICATES.get(predicate)
            if definition is None:
                errors.append(
                    f"DM-14 {where} declares unknown predicate {predicate!r}"
                )
                continue
            implementation = definition.get(version)
            if implementation is None:
                errors.append(
                    f"DM-14 {where} declares unsupported predicate version "
                    f"{predicate!r}@{version}; update the gate implementation "
                    f"before adopting this version"
                )
                continue
            if predicate != HISTORICAL_ARCHIVE_SCOPE:
                errors.append(
                    f"DM-14 {where} predicate identifier is not the registered "
                    f"historical-archive predicate"
                )
                continue
            if list(include) != list(implementation["include"]):
                errors.append(
                    f"DM-14 {where} include differs from predicate "
                    f"{predicate}@{version}"
                )
            if list(exclude) != list(implementation["exclude"]):
                errors.append(
                    f"DM-14 {where} exclude differs from predicate "
                    f"{predicate}@{version}"
                )
            # No member-list comparison here: membership is the result of
            # applying the verified predicate to the current tree, so a new
            # record enters the scope without editing this registry.
            continue
        # All other scopes preserve the v5 path-list contract.
        if baseline_kind != "paths":
            errors.append(f"DM-14 {where} must use a path-list baseline")
            continue
        paths = baseline_value
        if len(paths) != len(set(paths)):
            errors.append(f"DM-14 {where} baseline pins the same path twice")
        added = sorted(set(hits) - set(paths))
        gone = sorted(set(paths) - set(hits))
        if added or gone:
            # Both halves are spelled out. "4 documents appeared" is not a
            # finding anyone can act on; the names are the finding.
            errors.append(
                f"DM-14 {where} baseline is stale: {len(added)} document(s) "
                f"now match ({', '.join(added) or 'none'}); {len(gone)} pinned "
                f"path(s) no longer match ({', '.join(gone) or 'none'}). "
                f"Re-pin the membership in this change with `--pin`."
            )
    return matched, errors


_BASELINE_HEAD = re.compile(r"^    baseline:\s*(?:\[\])?\s*$")
_BASELINE_ITEM = re.compile(r"^      - ")


def pin_categorized_scopes(root: Path, matched: dict[str, list[str]]) -> int:
    """Rewrite each measured scope's pinned membership (DM-14).

    Surgical and line based: the registry is a commented document, so the
    `baseline:` block of a measured scope is replaced where it lives and every
    other byte -- comments, reasons, the other scopes -- is left alone. Returns
    how many scopes were rewritten.
    """
    path = root / SCOPE_REGISTRY
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    try:
        head = next(
            index for index, line in enumerate(lines)
            if line.rstrip() == f"{CATEGORIZED_KEY}:"
        )
    except StopIteration:
        return 0
    end = next(
        (
            index for index in range(head + 1, len(lines))
            if lines[index] and not lines[index].startswith((" ", "#"))
        ),
        len(lines),
    )
    headers = [
        (index, lines[index].strip()[:-1])
        for index in range(head + 1, end)
        if re.fullmatch(r"  [A-Za-z0-9_-]+:\s*", lines[index])
    ]
    rewritten = 0
    for index, name in reversed(headers):
        if name not in matched:
            continue
        stop = next(
            (other for other, _ in headers if other > index), end
        )
        # A predicate baseline names a rule, not a measured set. There is no
        # disk measurement that can produce it, so --pin leaves it untouched
        # instead of overwriting the declaration with a path list.
        predicate_baseline = next(
            (
                candidate.strip()
                for candidate in lines[index + 2:stop]
                if candidate.strip()
            ),
            "",
        )
        if (
            any(line.rstrip() == "    baseline:" for line in lines[index + 1:stop])
            and predicate_baseline.startswith("predicate:")
        ):
            continue
        kept: list[str] = []
        skipping = False
        for line in lines[index + 1:stop]:
            if _BASELINE_HEAD.match(line):
                skipping = True
                continue
            if skipping and _BASELINE_ITEM.match(line):
                continue
            skipping = False
            kept.append(line)
        block = ["    baseline:"] + [
            f'      - "{rel}"' for rel in sorted(matched[name])
        ]
        if kept and kept[0].strip():
            block.append("")
        lines[index + 1:stop] = block + kept
        rewritten += 1
    if rewritten:
        path.write_text(
            "\n".join(lines) + ("\n" if text.endswith("\n") else ""),
            encoding="utf-8",
            newline="",
        )
    return rewritten


def historical_archive_path(rel: str) -> bool:
    """Whether a repository-relative path belongs to historical-archive v1.

    Membership is a path predicate, not a snapshot of the current directory.
    New work-item directories and their evidence therefore enter the scope
    without requiring a registry rewrite.
    """
    return (
        rel.endswith(".md")
        and not rel.startswith(("docs/en/", "docs/zh-CN/"))
        and any(
            fnmatchcase(rel, pattern)
            for pattern in HISTORICAL_ARCHIVE_INCLUDE
        )
    )


def historical_archive_members(
    root: Path, targets: list[Path] | None = None,
) -> tuple[set[str], list[str]]:
    """Return validated historical-archive members for the DM-01 decision.

    The returned set is empty unless the complete historical-archive registry
    declaration is valid. Passing the already collected targets avoids a
    second governed-tree walk in main().
    """
    errors: list[str] = []
    where = f"{CATEGORIZED_KEY} {HISTORICAL_ARCHIVE_SCOPE!r}"

    try:
        loaded = registry(root)
    except SystemExit as exc:
        return set(), [f"DM-14 cannot validate {where}: {exc}"]

    if not isinstance(loaded, dict):
        return set(), [
            f"DM-14 scope registry must be a mapping to validate {where}"
        ]

    scopes = loaded.get(CATEGORIZED_KEY)
    if scopes is None:
        return set(), []
    if not isinstance(scopes, dict):
        return set(), [
            f"DM-14 {CATEGORIZED_KEY} must be a mapping to validate {where}"
        ]

    node = scopes.get(HISTORICAL_ARCHIVE_SCOPE)
    if node is None:
        return set(), []
    if not isinstance(node, dict):
        return set(), [f"DM-14 {where} must be a mapping"]

    for key in sorted(node):
        if key not in SCOPE_FIELDS:
            errors.append(
                f"DM-14 {where}: unknown key {key!r} (allowed: "
                f"{', '.join(sorted(SCOPE_FIELDS))})"
            )

    recorded = scope_baseline(node)
    if recorded is None:
        errors.append(
            f"DM-14 {where} must declare a valid predicate/version "
            f"`baseline`, got {node.get('baseline')!r}"
        )
        baseline_kind = None
        baseline_value = None
    else:
        baseline_kind, baseline_value = recorded
        if baseline_kind != "predicate":
            errors.append(
                f"DM-14 {where} baseline must be a predicate mapping, "
                f"not an enumerated path list"
            )

    include = node.get("include")
    exclude = node.get("exclude")
    if exclude is None:
        exclude = []

    if not isinstance(include, list) or not include:
        errors.append(
            f"DM-14 {where} must declare a non-empty `include` sequence"
        )
        include = []
    if not isinstance(exclude, list):
        errors.append(f"DM-14 {where} `exclude` must be a sequence")
        exclude = []

    patterns = [str(p) for p in list(include) + list(exclude)]
    if any(p.startswith("/") or ".." in p.split("/") for p in patterns):
        errors.append(
            f"DM-14 {where} patterns must be repository-relative POSIX "
            f"globs: {patterns}"
        )

    if any(
        str(p).startswith(("docs/en/", "docs/zh-CN/"))
        for p in include
    ):
        errors.append(
            f"DM-14 {where} include must not name a bilingual mirror; "
            f"mirrors stay governed and uncategorized"
        )

    for field in ("reason", "reason_zh"):
        prose = str(node.get(field) or "").strip()
        if not prose:
            errors.append(f"DM-14 {where} has no {field}")
        said = COUNT_CLAIM_RE.findall(prose)
        if said:
            errors.append(
                f"DM-14 {where} {field} restates a document count {said}; "
                f"a scope declares no count, so the prose cannot disagree "
                f"with one"
            )

    implementation = None
    predicate = None
    version = None
    if baseline_kind == "predicate":
        predicate = baseline_value.get("predicate")
        version = baseline_value.get("version")
        definition = SCOPE_PREDICATES.get(predicate)
        if definition is None:
            errors.append(
                f"DM-14 {where} declares unknown predicate {predicate!r}"
            )
        else:
            implementation = definition.get(version)
            if implementation is None:
                errors.append(
                    f"DM-14 {where} declares unsupported predicate version "
                    f"{predicate!r}@{version}; update the gate implementation "
                    f"before adopting this version"
                )

        if predicate != HISTORICAL_ARCHIVE_SCOPE:
            errors.append(
                f"DM-14 {where} predicate identifier is not the registered "
                f"historical-archive predicate"
            )

    if implementation is not None:
        if list(include) != list(implementation["include"]):
            errors.append(
                f"DM-14 {where} include differs from predicate "
                f"{predicate}@{version}"
            )
        if list(exclude) != list(implementation["exclude"]):
            errors.append(
                f"DM-14 {where} exclude differs from predicate "
                f"{predicate}@{version}"
            )

    # Fail closed: no partially validated declaration may exempt DM-01.
    if errors:
        return set(), errors

    if targets is None:
        targets, _ = collect_governed(root)

    members: set[str] = set()
    for path in targets:
        try:
            rel = path.relative_to(root).as_posix()
        except ValueError:
            continue
        if (
            path.is_file()
            and historical_archive_path(rel)
            and not any(fnmatchcase(rel, str(p)) for p in exclude)
            and not rel.startswith(("docs/en/", "docs/zh-CN/"))
        ):
            members.add(rel)

    return members, []


_MACHINE_APPROVERS = frozenset({
    "architecture governance",
    "user-principal-delegated",
    "user-authorized operator (delegated by account owner)",
})

_DECISION_STATUS_BASE_RE = re.compile(r"^(?P<indent>[ \t]*)decision_status: Approved\Z")
_DECISION_STATUS_HEAD_RE = re.compile(r"^(?P<indent>[ \t]*)decision_status: (?:Under-Review|Draft)\Z")


def _is_machine_approval_retirement(root: Path, merge_base: str, rel: str) -> bool:
    """Allow retiring a machine-stamped Approved status on an already-classified
    historical-archive document when every other line in the file is identical."""
    base_text = git(root, "show", f"{merge_base}:{rel}", raw=True)
    head_text = git(root, "show", f"HEAD:{rel}", raw=True)
    if base_text is None or head_text is None:
        return False
    schema_root = root if (root / SCHEMA_FILE).is_file() else None
    base_errors, base_meta = check_document(root / rel, base_text, schema_root)
    head_errors, head_meta = check_document(root / rel, head_text, schema_root)
    if base_meta is None or head_meta is None or base_errors or head_errors:
        return False
    base_app = base_meta.get("lifecycle", {}).get("approval", {})
    head_app = head_meta.get("lifecycle", {}).get("approval", {})
    if (
        base_app.get("decision_status") != "Approved"
        or str(base_app.get("approver") or "").strip().lower() not in _MACHINE_APPROVERS
        or head_app.get("decision_status") not in ("Under-Review", "Draft")
    ):
        return False
    base_lines = _lf(base_text).split("\n")
    head_lines = _lf(head_text).split("\n")
    if len(base_lines) != len(head_lines):
        return False
    diffs = [(b, h) for b, h in zip(base_lines, head_lines) if b != h]
    if len(diffs) != 1:
        return False
    base_match = _DECISION_STATUS_BASE_RE.fullmatch(diffs[0][0])
    head_match = _DECISION_STATUS_HEAD_RE.fullmatch(diffs[0][1])
    return (
        base_match is not None
        and head_match is not None
        and base_match.group("indent") == head_match.group("indent")
    )



def _has_frontmatter(text: str) -> bool:
    """Return True only when text begins with a closed YAML frontmatter block."""
    lines = _lf(text).split("\n")
    if not lines or lines[0].strip() != "---":
        return False
    return any(lines[i].strip() in ("---", "...") for i in range(1, len(lines)))


def _frontmatter_envelope(text: str) -> tuple[list[str], list[str]] | None:
    """Return LF-normalized `(preamble, postamble)` lines surrounding the
    top-level `document_metadata:` block inside the YAML frontmatter, or None
    if no valid single-block top-level `document_metadata:` frontmatter exists.

    Checking both preamble (opening delimiter through `document_metadata:`) and
    postamble (any top-level sibling keys/lines after `document_metadata:`
    through the closing delimiter) prevents tampering with frontmatter fields
    outside `document_metadata:` that `read_metadata()` ignores."""
    lines = _lf(text).split("\n")
    if not lines or lines[0].strip() != "---":
        return None
    closing = next(
        (i for i in range(1, len(lines)) if lines[i].strip() in ("---", "...")),
        None,
    )
    if closing is None:
        return None
    block = lines[1:closing]
    starts = [
        i for i, line in enumerate(block)
        if line.lstrip().startswith(GOVERNED_ENTRY + ":")
    ]
    if len(starts) != 1:
        return None
    start = starts[0]
    base_indent = len(block[start]) - len(block[start].lstrip(" "))
    if base_indent != 0:
        return None
    end = len(block)
    for j in range(start + 1, len(block)):
        if block[j].strip() and (len(block[j]) - len(block[j].lstrip(" "))) <= base_indent:
            end = j
            break
    preamble = [lines[0], *block[:start + 1]]
    postamble = [*block[end:], lines[closing]]
    return preamble, postamble


def _merge_base_regular_file(root: Path, merge_base: str, rel: str) -> bool | None:
    """Return True if `rel` is a regular file blob at `merge_base`, False if
    absent or non-regular (e.g. symlink/tree), or None if git fails."""
    out = git(root, "ls-tree", "-z", merge_base, "--", f":(literal){rel}", nul=True)
    if out is None:
        return None
    entries = [e for e in out.split("\0") if e]
    if len(entries) != 1:
        return False
    header, _, path = entries[0].partition("\t")
    parts = header.split()
    if len(parts) < 2 or path != rel:
        return False
    mode, obj_type = parts[0], parts[1]
    return obj_type == "blob" and mode in ("100644", "100755")


def _is_invalid_bilingual_counterpart(
    root: Path, merge_base: str, rel: str, meta: dict
) -> bool:
    """Return True only when `meta['bilingual_counterpart']` is a falsifiably
    invalid DM-12 declaration on `rel` at `merge_base`.

    Phase 1 (fail-closed): any DM-01 or DM-02 structural, unknown-key, type, or
    path-syntax error returns False so structural errors can never authorize
    deleting a `bilingual_counterpart` block (even if a DM-12 error coexists).
    Phase 2: only pure, locally falsifiable DM-12 relationship violations
    return True.
    """
    if "bilingual_counterpart" not in meta:
        return False
    node = meta["bilingual_counterpart"]
    if node is None:
        return False
    if not isinstance(node, dict):
        return False
    if unknown_keys(node, BILINGUAL_KEYS, "bilingual_counterpart"):
        return False

    lang_prefix = {
        "en": "docs/en/",
        "zh-CN": "docs/zh-CN/",
    }
    mirror_prefixes = tuple(lang_prefix.values())
    path_errors: list[str] = []

    raw_source = node.get("source")
    absence_reason = node.get("source_absence_reason")
    if absence_reason is not None and not isinstance(absence_reason, str):
        return False
    mirrors = node.get("mirrors", [])
    if not isinstance(mirrors, list):
        return False

    # Phase 1: parse and validate all path fields up front (fail-closed on DM-01).
    source_rel: str | None = None
    if raw_source is not None and raw_source != NO_AUTHORITATIVE_SOURCE:
        source_rel = rel_path(
            raw_source, f"{rel}: bilingual_counterpart.source", path_errors
        )
        if source_rel is None or path_errors:
            return False

    parsed_candidates: list[tuple[str, str, str | None]] = []
    raw_candidates: list[tuple[str, object, str | None]] = [
        (lang, node.get(lang), expected_prefix)
        for lang, expected_prefix in lang_prefix.items()
    ]
    for index, value in enumerate(mirrors):
        raw_candidates.append((f"mirrors[{index}]", value, None))
    for field, value, expected_prefix in raw_candidates:
        if value is None:
            continue
        target_rel = rel_path(
            value, f"{rel}: bilingual_counterpart.{field}", path_errors
        )
        if target_rel is None or path_errors:
            return False
        parsed_candidates.append((field, target_rel, expected_prefix))

    # Phase 2: pure locally falsifiable DM-12 relationship checks.
    paths_to_verify: list[str] = []
    if raw_source == NO_AUTHORITATIVE_SOURCE:
        if absence_reason is None or not absence_reason.strip():
            return True
        if not rel.startswith(mirror_prefixes):
            return True
    else:
        if absence_reason is not None:
            return True
        if source_rel is not None:
            if source_rel == rel:
                return True
            if source_rel.startswith(mirror_prefixes):
                return True
            if not rel.startswith(mirror_prefixes):
                return True
            paths_to_verify.append(source_rel)

    seen: set[str] = set()
    for _field, target_rel, expected_prefix in parsed_candidates:
        if target_rel == rel:
            return True
        if target_rel in seen:
            return True
        seen.add(target_rel)
        if expected_prefix is not None:
            if not target_rel.startswith(expected_prefix):
                return True
        elif not target_rel.startswith(mirror_prefixes):
            return True
        paths_to_verify.append(target_rel)

    for target_rel in paths_to_verify:
        exists = _merge_base_regular_file(root, merge_base, target_rel)
        if exists is False:
            return True
        if exists is None:
            return False

    return False


def _is_frontmatter_metadata_repair(root: Path, merge_base: str, rel: str) -> bool:
    """Allow repairing invalid frontmatter metadata on an existing historical-archive
    document only when its body is byte-identical after LF normalization, base
    actually fails document validation, HEAD passes with zero errors, and ONLY
    explicitly allowlisted repair diffs occur (archival.archived_reason ->
    archival_reason, archival.archived_reference -> archival_reference, or
    removing an invalid bilingual_counterpart block); all other metadata fields
    must remain identical."""
    base_text = git(root, "show", f"{merge_base}:{rel}", raw=True)
    head_text = git(root, "show", f"HEAD:{rel}", raw=True)
    if base_text is None or head_text is None:
        return False
    if not _has_frontmatter(base_text) or not _has_frontmatter(head_text):
        return False
    base_envelope = _frontmatter_envelope(base_text)
    head_envelope = _frontmatter_envelope(head_text)
    if base_envelope is None or base_envelope != head_envelope:
        return False
    if _lf(body_text(base_text)) != _lf(body_text(head_text)):
        return False
    schema_root = root if (root / SCHEMA_FILE).is_file() else None
    base_errors, base_meta = check_document(root / rel, base_text, schema_root)
    head_errors, head_meta = check_document(root / rel, head_text, schema_root)
    if base_meta is None or head_meta is None:
        return False
    invalid_bilingual = _is_invalid_bilingual_counterpart(
        root, merge_base, rel, base_meta
    )
    if (not base_errors and not invalid_bilingual) or head_errors:
        return False
    normalized = dict(base_meta)
    if (
        invalid_bilingual
        and "bilingual_counterpart" in normalized
        and "bilingual_counterpart" not in head_meta
    ):
        normalized.pop("bilingual_counterpart")
    base_lc = normalized.get("lifecycle")
    if isinstance(base_lc, dict):
        lc_copy = dict(base_lc)
        arch = lc_copy.get("archival")
        if isinstance(arch, dict):
            arch_copy = dict(arch)
            if "archived_reason" in arch_copy and "archival_reason" not in arch_copy:
                arch_copy["archival_reason"] = arch_copy.pop("archived_reason")
            if "archived_reference" in arch_copy and "archival_reference" not in arch_copy:
                arch_copy["archival_reference"] = arch_copy.pop("archived_reference")
            lc_copy["archival"] = arch_copy
        normalized["lifecycle"] = lc_copy
    return normalized == head_meta


def historical_archive_change_errors(root: Path, base_ref: str) -> list[str]:
    """DM-14 content integrity for historical-archive.

    Existing archive records cannot be edited, removed, renamed or have their
    file type changed in an increment. New records are allowed.

    The three-dot diff compares the PR's merge-base tree with its final HEAD
    tree, so merge commits do not hide changes made on either side. A rename is
    judged by its *old* path: moving a frozen record out of the archive would
    otherwise be an edit that never names the file it edited.
    """
    base = git(
        root,
        "rev-parse", "--verify", "--end-of-options",
        f"{base_ref}^{{commit}}",
    )
    if base is None:
        raise ValueError(
            f"cannot resolve historical-archive base {base_ref!r}"
        )
    merge_base = git(root, "merge-base", base, "HEAD")
    if merge_base is None:
        raise ValueError(
            f"cannot compute merge-base for historical-archive: {base_ref}"
        )
    raw = git(
        root,
        "diff", "--name-status", "-z", "-M",
        f"{merge_base}...HEAD",
        nul=True,
    )
    if raw is None:
        raise ValueError(
            "cannot compute historical-archive content diff; "
            "refusing an unverifiable freeze check"
        )
    fields = raw.split("\0")
    if fields and fields[-1] == "":
        fields.pop()
    errors = []
    index = 0
    while index < len(fields):
        status = fields[index]
        index += 1
        if status.startswith(("R", "C")):
            if index + 1 >= len(fields):
                raise ValueError(
                    "malformed NUL-delimited historical-archive rename diff"
                )
            old_path, new_path = fields[index:index + 2]
            index += 2
            # A copy does not modify the source. A rename does.
            if status.startswith("R") and historical_archive_path(old_path):
                errors.append(
                    "DM-14 historical-archive content is frozen: "
                    f"{old_path} was renamed to {new_path}"
                )
            continue
        if index >= len(fields):
            raise ValueError(
                "malformed NUL-delimited historical-archive diff"
            )
        rel = fields[index]
        index += 1
        if status.startswith(("M", "D", "T")):
            if rel == GENERATED_WORK_ITEM_INDEX and status.startswith("M"):
                # Rendered content; its consistency is the required
                # `render_work_item_index.py --check` step above, and the
                # membership relation is enforced by repository hygiene.
                continue
            if historical_archive_path(rel):
                if status.startswith("M") and _is_machine_approval_retirement(root, merge_base, rel):
                    continue
                if status.startswith("M") and _is_frontmatter_metadata_repair(
                    root, merge_base, rel
                ):
                    continue
                errors.append(
                    "DM-14 historical-archive content is frozen: "
                    f"{rel} has Git status {status}"
                )
    return errors


def changed_paths(root: Path, ref: str) -> tuple[set[str], set[str]]:
    """Two changed-path sets, answering two different questions.

    Returns `(all_changed, requirable)`. They are deliberately not one set:
    collapsing them conflated "the diff was empty" with "nothing in the diff
    needed classifying", so a deletion-only pull request -- a real increment --
    was reported NOT_APPLICABLE and failed CI on every such PR forever.

    `all_changed` is every path any diff status touched, plus untracked paths.
    It answers the emptiness test. If it is empty the increment genuinely did
    not happen (a same-HEAD ref) and no verdict is possible.

    `requirable` is the subset this gate can require metadata on: added,
    modified, renamed, type-changed and copied. Deletions are excluded from it
    because a removed file has nothing to classify -- but they stay in
    `all_changed`, so their presence still proves the increment ran.

    NUL-separated, so a filename containing spaces stays one path. Splitting on
    whitespace would let `00-governance/new policy.md` dodge the requirement.

    T (type change) is included: replacing a regular file with a symlink, or a
    symlink with a regular file, changes what the gate reads without changing
    the path. `--diff-filter=AMR` skipped exactly that, so the increment could
    report PASS while a governed path had become a link to somewhere else.
    Copies are included: with `diff.renames=copies` a new path can arrive as C,
    and a copied governed document is still a governed document.
    """
    # A ref must identify a commit, not a pathspec. Without this check,
    # `git diff <ref>` can interpret a directory such as "docs" as a path
    # filter after the three-dot diff fails, producing a false empty result.
    resolved = git(
        root, "rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}"
    )
    if resolved is None:
        raise ValueError(f"{ref!r} does not resolve to a commit")
    def names(*extra: str) -> set[str]:
        diff = git(
            root, "diff", "--name-only", "-z", *extra,
            f"{resolved}...HEAD", nul=True,
        )
        if diff is None:
            # Do not fall back to a two-dot diff: it answers a different
            # question, and a wrong answer about the changed set is worse
            # than no answer.
            raise ValueError(
                f"cannot compute {resolved}...HEAD; refusing a semantically different diff"
            )
        return {p for p in diff.split("\0") if p}

    # Every status, including D: this is the emptiness test.
    all_changed = names()
    # Only the statuses that leave a file in place to classify.
    requirable = names("--diff-filter=AMRTC")
    untracked = git(
        root, "ls-files", "-z", "--others", "--exclude-standard", nul=True
    )
    if untracked is None:
        raise ValueError("cannot enumerate untracked paths")
    new_untracked = {p for p in untracked.split("\0") if p}
    # An untracked path is an addition: it counts in both sets.
    all_changed.update(new_untracked)
    requirable.update(new_untracked)
    return all_changed, requirable


def added_paths(root: Path, ref: str) -> set[str]:
    """Paths introduced by this increment (including copies and untracked files)."""
    resolved = git(
        root, "rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}"
    )
    if resolved is None:
        raise ValueError(f"{ref!r} does not resolve to a commit")
    diff = git(
        root, "diff", "--name-only", "-z", "--diff-filter=AC",
        f"{resolved}...HEAD", nul=True,
    )
    if diff is None:
        raise ValueError(f"cannot compute added paths for {resolved}...HEAD")
    added = {p for p in diff.split("\0") if p}
    untracked = git(
        root, "ls-files", "-z", "--others", "--exclude-standard", nul=True
    )
    if untracked is None:
        raise ValueError("cannot enumerate untracked paths")
    added.update(p for p in untracked.split("\0") if p)
    return added

STEWARD_BASELINE = "14-ai-development/reports/steward-adoption-baseline.json"


def steward_baseline_errors(root: Path, missing: list[str]) -> list[str]:
    """DM-15b: the committed census must match the measured missing set.

    Compared on every run. The earlier revision compared only when the recorded
    `pin` equalled `HEAD^1`, which is true for the refresh commit and for
    nothing else: at any later commit a drifted census was accepted without a
    word. It had drifted -- the committed file recorded 566 steward-less
    classified documents while the tree held 529, a 37-path divergence that no
    run reported (issue #266 AC3). A census that is verified only at the moment
    it is written records what the writer saw; it does not gate anything.

    `pin` stays in the file as provenance and is not a comparison key.
    """
    path = root / STEWARD_BASELINE
    if not path.is_file():
        return []  # Bootstrap commit: the first Actions census creates this file.
    try:
        baseline = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return [f"DM-15b cannot read steward adoption baseline: {exc}"]
    recorded = baseline.get("missing") if isinstance(baseline, dict) else None
    if not isinstance(recorded, list) or any(not isinstance(item, str) for item in recorded):
        return ["DM-15b baseline missing must be a string array"]
    if sorted(recorded) != sorted(missing):
        added = sorted(set(missing) - set(recorded))
        fixed = sorted(set(recorded) - set(missing))
        drift = []
        if added:
            drift.append(
                f"{len(added)} path(s) newly missing a steward, e.g. "
                + ", ".join(added[:3])
            )
        if fixed:
            drift.append(
                f"{len(fixed)} recorded path(s) now carry one, e.g. "
                + ", ".join(fixed[:3])
            )
        return [
            "DM-15b steward adoption baseline is stale: "
            f"recorded {len(recorded)} missing path(s), measured {len(missing)}; "
            + "; ".join(drift)
            + ". Refresh it in this change with "
            "`python scripts/check_document_management.py --list-missing --json`."
        ]
    return []


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="repository root")
    parser.add_argument(
        "--strict", action="store_true",
        help="fail if any governed document is unclassified (whole-tree verdict)",
    )
    parser.add_argument(
        "--require-changed", metavar="REF", default=None,
        help="require metadata on every governed file changed since REF "
             "(incremental: does NOT claim the whole tree is classified)",
    )
    parser.add_argument("--list-missing", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument(
        "--pin", nargs="?", const="HEAD", default=None,
        help="without --list-missing: re-pin the DM-14 path-list scope "
             "membership from the measured set; predicate baselines are never "
             "generated or rewritten; with --list-missing --json: the "
             "provenance ref",
    )
    args = parser.parse_args()
    if args.json and not args.list_missing:
        parser.error("--json requires --list-missing")

    # Two different verdicts, and they must not be confused:
    #   --require-changed REF  incremental. The backlog may stay, it may not
    #                          grow. Says nothing about the rest of the tree.
    #   --strict               whole-tree. Any unclassified governed document
    #                          is a failure.
    # Neither flag = backlog allowed, tree-wide completeness NOT claimed. The
    # PASS line says which of the three happened, so a first push (no base
    # commit, no --strict) can never read as "the repository is classified".
    #
    # There is deliberately no --only: cross-document rules (DM-07, DM-11,
    # DM-12, DM-13) are only sound over the whole tree. A partial set would let
    # one file hide another's duplicate Canonical claim and still print PASS.
    root = Path(args.root).resolve()
    # Checked before any work: with an unusable REF the diff would fail first
    # and mask the real problem (two contradictory verdicts were requested).
    incremental = args.require_changed is not None
    if incremental and args.strict:
        parser.error("--require-changed and --strict are different verdicts; pick one")

    # Ask once whether history is truncated. A shallow clone is refused only
    # where it actually makes the question unanswerable (an unresolvable pin,
    # an unresolvable --require-changed REF). Refusing every shallow checkout
    # would turn currently-correct verdicts at 500+ commits into a refusal.
    try:
        shallow = _git_history_is_shallow(root)
    except (OSError, subprocess.CalledProcessError, RuntimeError) as exc:
        print(
            f"::error::Unable to determine Git history completeness: {exc}",
            file=sys.stderr,
        )
        return 2

    targets, walk_problems = collect_governed(root)
    try:
        all_changed, required = (
            changed_paths(root, args.require_changed) if incremental else (set(), set())
        )
        newly_added = added_paths(root, args.require_changed) if incremental else set()
    except GitOutputDecodeError as exc:
        # Paths we cannot read are not paths that did not change: incomplete, 2.
        print(f"::error::{exc}", file=sys.stderr)
        return 2
    except ValueError as exc:
        if shallow:
            # The REF may exist upstream and simply lie below this clone's
            # horizon; calling it "does not resolve to a commit" would be a
            # fabrication, so this is INCOMPLETE (2), not a selection error (1).
            print(f"::error::{SHALLOW_HISTORY_ERROR}", file=sys.stderr)
            return 2
        print(f"ERROR: incremental changed-path selection failed: {exc}", file=sys.stderr)
        return 1
    # The emptiness test uses every diff status, including deletions. A PR that
    # only deletes files did change something, so the increment ran and gets a
    # verdict; only a genuinely empty diff (same-HEAD ref) is NOT_APPLICABLE.
    if incremental and not all_changed:
        print(
            "NOT_APPLICABLE: --require-changed resolved to zero changed or untracked paths; "
            "no incremental verification was performed",
            file=sys.stderr,
        )
        # Exit 3 is reserved for a genuinely empty increment. Exit 2 remains
        # the whole-tree INCOMPLETE verdict; selection failures return 1 above.
        return 3
    # A non-empty diff whose paths all fall outside `requirable` (deletions, or
    # renames out of the governed set) is a real, passed increment. It must not
    # borrow the ordinary PASS wording, or the vacuous case would be invisible.
    deletions_only = incremental and bool(all_changed) and not required

    # The predicate makes membership cheap to state, so the content freeze must
    # be enforced somewhere else: a new record is allowed in, an existing one
    # cannot be rewritten. Both live in DM-14 and share this verdict.
    historical_errors: list[str] = []
    if incremental:
        try:
            historical_errors = historical_archive_change_errors(
                root, args.require_changed
            )
        except GitOutputDecodeError as exc:
            print(
                "historical-archive content freeze: "
                "NOT VERIFIED (Git output could not be decoded)",
                file=sys.stderr,
            )
            print(f"::error::{exc}", file=sys.stderr)
            return 2
        except ValueError as exc:
            if shallow:
                print(
                    "historical-archive content freeze: "
                    "NOT VERIFIED (incomplete Git history)",
                    file=sys.stderr,
                )
                print(f"::error::{SHALLOW_HISTORY_ERROR}", file=sys.stderr)
                return 2
            print(
                "historical-archive content freeze: "
                "NOT VERIFIED (integrity check incomplete)",
                file=sys.stderr,
            )
            print(
                f"ERROR: historical-archive integrity check failed: {exc}",
                file=sys.stderr,
            )
            return 2
        print(
            "historical-archive content freeze: "
            "CHECKED (incremental Git diff against merge-base)"
        )
    else:
        print(
            "historical-archive content freeze: "
            "NOT VERIFIED (full-tree run; no incremental Git diff base)"
        )

    try:
        is_git = git(root, "rev-parse", "--git-dir") is not None
    except GitOutputDecodeError as exc:
        print(f"::error::{exc}", file=sys.stderr)
        return 2

    # Registered immutable-prompt-evidence exemptions. Computed once, so the
    # scan and the report cannot disagree about which files are exempt.
    evidence_paths, evidence_errors = evidence_exemptions(root)
    evidence_unclassified = 0

    # Problems the walk itself found -- symlinks, unreadable roots -- are
    # errors of the run, not warnings. They arrive with the file list so that
    # no path can produce a shorter list without a diagnostic.
    errors: list[str] = list(walk_problems) + evidence_errors
    errors.extend(historical_errors)

    # Validate the historical-archive predicate before DM-01 is evaluated.
    # An invalid declaration returns no members and therefore grants no
    # metadata exemption. The same result is passed to the later DM-14
    # categorization pass so the predicate errors are not emitted twice.
    historical_members, historical_scope_errors = historical_archive_members(
        root, targets
    )
    errors.extend(historical_scope_errors)

    notes: list[str] = []
    unanswerable: list[str] = []
    docs: dict[str, dict] = {}
    unclassified: list[str] = []
    out_of_scope_dm10: list[str] = []
    per_root: dict[str, list[int]] = {}

    for path in targets:
        if not path.is_file():
            errors.append(f"DM-01 not a file: {path}")
            continue
        try:
            rel = path.relative_to(root).as_posix()
        except ValueError:
            errors.append(f"DM-01 outside the repository root: {path}")
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            errors.append(f"DM-01 not valid UTF-8: {rel}")
            continue
        file_errors, meta = check_document(path, text, root)
        # An exempt snapshot keeps every rule except the three the registry
        # names. Filtering by parsed rule code, not by skipping the file: the
        # file is still read, still UTF-8 checked, still in the scan set.
        exempt = rel in evidence_paths
        if exempt:
            file_errors = [
                err for err in file_errors if _rule_code(err) not in EVIDENCE_EXEMPT_RULES
            ]
        errors.extend(f"{rel}: {err}" for err in file_errors)
        if (rel in required and meta is not None and not exempt
                and not str(meta.get("steward") or "").strip()):
            errors.append(
                f"{rel}: DM-15 changed or new governed document must declare a non-empty steward"
            )

        bucket = per_root.setdefault(rel.split("/")[0] if "/" in rel else rel, [0, 0])
        bucket[1] += 1
        if meta is None:
            if exempt:
                # Not backlog: this file is not "not yet classified", it is
                # evidence that will never carry metadata. It keeps its own
                # count so the identity below still balances, and so --strict is
                # not held red by a file the registry deliberately exempted.
                evidence_unclassified += 1
                continue
            unclassified.append(rel)
            archive_dm01_exempt = (
                incremental
                and not args.strict
                and rel in historical_members
            )
            if not archive_dm01_exempt and (rel in required or args.strict):
                errors.append(f"DM-01 missing {GOVERNED_ENTRY} block: {rel}")
            continue
        bucket[0] += 1
        docs[rel] = meta
        bound_errors, bound_notes, bound_unanswerable = check_approval_binding(
            root, rel, text, meta, is_git, shallow
        )
        # DM-10 binds an approval to the bytes of ONE document. In an incremental
        # run a stale pin on a document this increment did not touch is out of
        # scope: reporting it here charged one file's debt to every unrelated
        # pull request (issue #808), which trains reviewers to ignore the gate.
        # Count it instead, so the debt stays visible without being blamed on a
        # change that did not cause it. A whole-tree run (no --require-changed)
        # still reports every DM-10 error, because there the whole tree IS the
        # subject of the verdict.
        if incremental and rel not in all_changed:
            # A note, not an error: the document is not what this increment
            # changed, so its debt is not this change's to pay (issue #808).
            # The note keeps WHICH document visible; the count line below keeps
            # HOW MANY visible. A bare number is not actionable on its own.
            out_of_scope_dm10.extend(bound_errors)
            notes.extend(f"DM-10 out-of-scope {rel}: {err}" for err in bound_errors)
        else:
            errors.extend(f"{rel}: {err}" for err in bound_errors)
        notes.extend(bound_notes)
        unanswerable.extend(bound_unanswerable)

    errors.extend(check_scope_and_relations(root, docs))
    errors.extend(check_scope_registry(root))
    # Classification scopes (path C): a named, count-checked ownership for
    # documents that will never carry metadata. They are subtracted from
    # `unclassified` for the whole-tree verdict -- they are NOT subtracted from
    # `governed`, and `--strict` still demands real metadata for every one of
    # them, so the scope cannot be used to claim a document is done.
    categorized, categorized_errors = check_categorized_scopes(
        root,
        unclassified,
        archive_validation=(historical_members, historical_scope_errors),
    )
    if args.pin and not args.list_missing:
        # The stale baseline is what `--pin` is here to repair, so its own two
        # findings cannot block the repair. Every other DM-14 finding stands:
        # pinning must never launder a mirror claim or a double claim.
        categorized_errors = [
            error for error in categorized_errors
            if "baseline is stale" not in error
            and "must declare `baseline`" not in error
        ]
        pinned = pin_categorized_scopes(root, categorized)
        print(
            f"DM-14 re-pinned {pinned} scope(s) from "
            f"{sum(len(hits) for hits in categorized.values())} "
            f"categorized document(s)"
        )
    errors.extend(categorized_errors)
    categorized_paths = {rel for hits in categorized.values() for rel in hits}
    unclassified = [rel for rel in unclassified if rel not in categorized_paths]

    # DM-04 uniqueness of revocation decision ids across the repository.
    revocations: dict[str, str] = {}
    for rel, meta in docs.items():
        rev_id = dig(meta, "lifecycle", "approval", "revocation", "revocation_decision_id")
        if rev_id:
            if rev_id in revocations:
                errors.append(
                    f"DM-04 revocation_decision_id {rev_id!r} reused by "
                    f"{revocations[rev_id]} and {rel}"
                )
            revocations[rev_id] = rel

    total = len(targets)
    steward_missing = sorted(
        rel for rel, meta in docs.items()
        # DM-15b is a census of *documents*. An exempt snapshot that happens to
        # carry a metadata block must not enter the document census, or the
        # committed baseline (which is refreshed from this list) would have to
        # lie about a file the gate does not require to be a document at all.
        if not str(meta.get("steward") or "").strip() and rel not in evidence_paths
    )
    errors.extend(steward_baseline_errors(root, steward_missing))
    present = len(docs) - len(steward_missing)
    if args.list_missing:
        if args.json:
            pin = args.pin or git(root, "rev-parse", "HEAD") or "UNRESOLVED"
            print(json.dumps({
                "pin": pin, "governed": total, "classified": len(docs),
                "present": present, "missing": steward_missing,
                # Issue #266 AC2: the normative/informative split is the
                # coverage number that acceptance criterion is measured by.
                # It used to require a private script over the same parse, so
                # the number could not be reproduced from the shipped tool.
                "normative_status": {
                    value: sum(
                        1 for meta in docs.values()
                        if dig(meta, "authority", "normative_status") == value
                    )
                    for value in sorted(NORMATIVE_STATUSES)
                },
            }, ensure_ascii=False, sort_keys=True))
        else:
            for rel in steward_missing:
                print(rel)
    print(
        f"DM-15 steward adoption baseline: {len(steward_missing)} classified "
        f"document(s) missing steward"
    )
    # Printed unconditionally, with paths. A count alone would be the GAP-24
    # failure in a new costume: the reviewer must be able to see which files
    # stopped owing metadata without reading the registry by hand. `active`
    # counts validated entries only -- an entry that fails validation is a
    # DM-14 error above, so it can never silently shrink this number.
    print(
        f"EVIDENCE-METADATA-EXEMPTIONS: active={len(evidence_paths)} "
        f"unclassified={evidence_unclassified} "
        f"(DM-01/DM-02/DM-15 waived; manifest blob pins still enforced)"
    )
    for rel in sorted(evidence_paths):
        print(f"  evidence-exempt: {rel}")
    print(
        f"GOV-DOC-002: {total} governed documents, {len(docs)} classified, "
        f"{len(categorized_paths)} categorized, {len(unclassified)} unclassified"
    )
    # Printed per scope and unconditionally, so "categorized" is an inventory
    # someone can check rather than a number the registry asserts about itself.
    for name in sorted(categorized):
        print(f"  categorized {name}: {len(categorized[name])} document(s)")
    # Printed whether or not it is zero: an absent line cannot be told apart from
    # a build that never looked (issue #808).
    print(f"DM-10 out-of-scope stale bindings: {len(out_of_scope_dm10)}")
    # Issue #481, advisory only. Printed even at zero: an absent line cannot be
    # told apart from a run that never looked (the same reason the DM-10 count
    # above is unconditional). The population is the governed set the gate
    # already walked, because "DM-02 cannot see this file" is a statement about
    # exactly that set; the total is never truncated, only the value breakdown.
    prose_files, prose_values = prose_only_status(targets)
    print(
        f"::notice::advisory (non-blocking): {prose_files} governed document(s) "
        f"carry a body '- Status:' line and no front-matter equivalent; "
        f"DM-02 cannot see them (issue #481)"
    )
    if prose_values:
        print(
            f"::notice::advisory (non-blocking):   "
            f"{len(prose_values)} distinct prose status value(s), "
            f"{sum(prose_values.values())} occurrence(s):"
        )
        for value, count in sorted(
            prose_values.items(), key=lambda item: (-item[1], item[0])
        )[:PROSE_VALUES_SHOWN]:
            print(f"::notice::advisory (non-blocking):   x{count} {value}")
        hidden = len(prose_values) - PROSE_VALUES_SHOWN
        if hidden > 0:
            print(
                f"::notice::advisory (non-blocking):   "
                f"(+{hidden} more distinct value(s) not shown)"
            )
    # Accounting identity: every governed file is classified, backlog, or
    # registered evidence. Printed so "403 unclassified" is a number you can
    # check against the file system, not a claim. If this ever fails to balance,
    # the classification loop dropped a file silently.
    if len(docs) + len(categorized_paths) + len(unclassified) + evidence_unclassified != total:
        errors.append(
            f"DM-01 accounting: {len(docs)} classified + {len(categorized_paths)} categorized + "
            f"{len(unclassified)} unclassified + {evidence_unclassified} evidence-exempt != "
            f"{total} governed files"
        )
    for name in sorted(per_root):
        done, seen = per_root[name]
        print(f"  {name}: {done}/{seen} classified")
    if unclassified:
        preview = ", ".join(unclassified[:5])
        suffix = "" if len(unclassified) <= 5 else f", ... (+{len(unclassified) - 5})"
        print(f"  adoption backlog: {preview}{suffix}")

    # Executable evidence that authority is resolved, not guessed.
    scopes = sorted({
        str(dig(meta, "authority", "canonical_scope_id"))
        for meta in docs.values()
        if dig(meta, "authority", "canonical_scope_id")
    })
    for scope_id in scopes:
        print(f"  authority: {scope_id} -> {resolve_canonical(docs, scope_id)}")

    print(
        "  manual controls (not machine-verified, policy 9.2): "
        + "; ".join(f"{cid} {control}" for cid, control, _, _ in MANUAL_CONTROLS)
    )
    for note in notes:
        print(f"  note: {note}")

    if not is_git:
        print("  note: no git work tree here, approval binding NOT VERIFIED")

    if unanswerable:
        # Exit 2 even when real errors also exist: the run is incomplete, and
        # an incomplete run must never read as a definitive FAIL either.
        print(f"INCOMPLETE: {len(unanswerable)} approval pin(s) unverifiable",
              file=sys.stderr)
        for line in unanswerable:
            print(f"  {line}", file=sys.stderr)
        if errors:
            print(f"FAIL: {len(errors)} error(s)", file=sys.stderr)
            for err in errors:
                print(f"  {err}", file=sys.stderr)
        return 2

    if errors:
        print(f"FAIL: {len(errors)} error(s)", file=sys.stderr)
        for err in errors:
            print(f"  {err}", file=sys.stderr)
        return 1

    if unclassified and not incremental:
        # Backlog is allowed to exist; it is not allowed to be called done.
        print(
            f"INCOMPLETE: no rule violations in {len(docs)} classified documents, "
            f"but {len(unclassified)} governed documents are still unclassified",
            file=sys.stderr,
        )
        print(
            "  This is not a whole-tree pass. Run with --strict for that verdict, "
            "or --require-changed REF for an incremental one.",
            file=sys.stderr,
        )
        return 2

    scope = "incremental" if incremental else "whole tree"
    print(
        f"PASS ({scope}): no GOV-DOC-002 violations; "
        f"{len(docs)} classified, {len(unclassified)} unclassified"
    )
    if deletions_only:
        print(
            "  the increment contained only deletions or renames-out; "
            "no path required classification."
        )
    if incremental:
        print(
            "  Incremental verdict only: files outside the changed set were not "
            "required to be classified."
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
