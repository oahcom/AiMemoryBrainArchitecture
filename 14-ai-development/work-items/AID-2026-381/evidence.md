---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-381/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "Figures were produced by operator-run commands on 2026-11-29; no independent reproduction is claimed."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Record for AID-2026-381; it establishes no normative requirement and no acceptance."
    canonical_scope_id: "ai-development/aid-2026-381-record"
    canonical_scope_keywords:
      - "AID-2026-381"
      - "markdown"
      - "relative links"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-381 — Evidence

## E1 — the measurement

```
md files            1549
path-shaped links    792
dangling              18
  wrong root          15   <- repaired here
  prompt snapshots     3   <- not editable
```

Extraction: fenced blocks and inline code spans are blanked first; then `](target)` and
`[label]: target`; `scheme:` / `#anchor` / `<template>` / `{placeholder}` targets are
skipped; relative targets resolve against the referencing file's directory.

## E2 — the 15 are one mistake, not fifteen

Every repaired link was written as if it were resolved from the repository root. The
target file exists; the path was simply built from the wrong base.

| referencing file | written | real location |
|---|---|---|
| `01-system-architecture/forget-fence-and-completion-contract.md` (2) | `forget-fence-operation-and-publication-gate.md` | `03-memory-brain/` |
| `01-system-architecture/system-architecture-specification.md` (2) | `../../docs/en\|zh-CN/...` | `../docs/...` |
| `03-memory-brain/memory-brain-guide.md` (2) | `../../docs/en\|zh-CN/...` | `../docs/...` |
| `03-memory-brain/memory-brain-overview.md` | `forget-fence-and-completion-contract.md` | `01-system-architecture/` |
| `03-memory-brain/memory-lifecycle-manager.md` | same | same |
| `docs/en\|zh-CN/03-memory-brain/README.md` | same | `../01-system-architecture/` |
| `docs/en\|zh-CN/03-memory-brain/memory-brain-overview.md` | same | same |
| `docs/en\|zh-CN/09-security-governance/security-and-identity-overview.md` | `../../14-ai-development/...` | `../../../14-ai-development/...` |

## E3 — what was deliberately not touched

`14-ai-development/work-items/AID-2026-040/prompt-v1.md` (2 references) and
`AID-2026-330/prompt-v1.md` (1) are prompt snapshots. Rewriting a link inside a
snapshot would break the property that makes it evidence. They stay, and they are the
three entries the baseline still carries.

## E4 — the ratchet forced the baseline shrink

```
$ python scripts/ci/check_markdown_link_integrity.py --tree HEAD
::error::baseline entry is no longer dangling; remove it from the baseline: ...
   (15 lines, one per repaired reference)
$ # baseline rewritten to the 3 remaining entries
$ python scripts/ci/check_markdown_link_integrity.py --tree HEAD
Markdown link integrity: PASS (3 pre-existing dangling references)
```

No `new dangling Markdown reference` line appeared at any point, which is the check
that this change only removed dangling references.

## E5 — the steward declaration

`check_document_management.py --require-changed` reported DM-15 on seven governed files
whose frontmatter had no `steward`. They now carry the same value as their siblings:

```yaml
steward: "user-authorized operator (delegated by account owner)"
```

## E6 — pairing

`check_bilingual_docs.py` reports `bilingual baseline: 76 frozen, 0 new gaps` for the
13 changed files, i.e. every canonical document was changed together with both
mirrors.

## E7 — what is not claimed

No CI run, review verdict or acceptance decision is claimed.
