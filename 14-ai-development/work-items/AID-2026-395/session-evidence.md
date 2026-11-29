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
        - "14-ai-development/work-items/AID-2026-395/manifest.yaml"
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
    canonical_scope: "Record for AID-2026-395; it establishes no normative requirement and no acceptance."
    canonical_scope_id: "ai-development/AID-2026-395-record"
    canonical_scope_keywords:
      - "AID-2026-395"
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

# AID-2026-395 — Session evidence

## Session role / use case

**Session role:** IMPLEMENTER.

**Use case:** repair the 15 Markdown references that resolve to a path which does not
exist, without changing any sentence's meaning and without creating a file.

## Session identification

- Work item: `AID-2026-395`.
- Tracking issue: `#1600`.
- Repository: `oahcom/AiMemoryBrainArchitecture`.
- Branch: `fix/2026-11-29-aid381-dangling-markdown-refs`.
- Implementing AI session identifier: `6b0b9da8-24a0-83ec-97f6-13b793e113db`.

```
implementing_ai_session: 6b0b9da8-24a0-83ec-97f6-13b793e113db
```
- Session role: `IMPLEMENTER`.

## Executed prompt snapshot

- Recorded snapshot destination: `prompt-v1.md`.
- Recorded byte count and SHA-256 are pinned in `manifest.yaml`.
- Executed prompt provenance: `NOT_VERIFIED`.
- Session reference status: `RECORDED`.

## Execution scope

13 Markdown files: the five canonical documents, their `docs/en/` and `docs/zh-CN/`
mirrors, and the ratchet baseline.

## Execution constraints

- No file may be created to satisfy a link.
- No sentence's normative meaning may change; only the target inside the link.
- A canonical document and both mirrors must change in the same pull request.
- Prompt snapshots are verbatim records and are out of scope.
- The baseline may only shrink.

## Actual AI input

The requester supplied, for each of the 20 baseline entries:

- the verbatim line that contains the link, with its line number;
- whether a file with that basename exists anywhere in the tree, and where;
- the classification rule: wrong root / already fixed on main / record snapshot.

It also supplied the output contract (`===FILE: ...|REPLACE===` with `---OLD---` /
`---NEW---` / `===END===`), the no-new-file rule, the mirror-pairing rule, and the
instruction to answer `|SKIP===` with a one-line reason instead of editing a snapshot.

## AI-visible output

The authoring session returned a classification table of all 20 entries followed by
18 `|REPLACE===` blocks (three files needed two edits each) and 5 `|SKIP===` blocks.
All 18 applied with exactly one match; the operator then re-ran the ratchet and
rewrote the baseline from 18 to 3 entries rather than hand-editing it.

## Verification and status

- `check_markdown_link_integrity.py --tree HEAD`: PASS (3 pre-existing).
- `check_bilingual_docs.py`: 0 new gaps.
- `check_document_management.py --require-changed origin/main`: PASS (incremental).

Recorded status: pull request PENDING, CI NOT_CLAIMED, review PENDING, acceptance
NOT_ASSIGNED, prompt provenance NOT_VERIFIED.
