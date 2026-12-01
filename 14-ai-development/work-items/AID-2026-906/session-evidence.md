---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Session role / use case

Role: DOCUMENTATION_AUTHOR (delegated execution session).

Work item: AID-2026-906 — apply OWNER rulings 1 and 4 of 2026-12-01 as documentation
only: the four-logical-pillar to thirteen-physical-crate map in
`ARCHITECTURE_ROADMAP.md`, and the storage single-authority / FTS5 admission section
in `10-storage-consistency/`.

Authorization: `OWNER_RULING_20261201.md` (OWNER DECIDED, effective immediately),
rulings 1 and 4, reproduced verbatim in `prompt-v1.md` §1.

# Actual AI input

Channel: `chatgpt-session-ops` P0 API, account `acct2`, new conversation
`6b0edaf3-9f00-83ec-953b-bdf4934ded5d`.

Turn 1 (`prompts/r-a-01-crate-map-storage-authority.md`, snapshotted as
`prompt-v1.md` with front matter prepended after delivery, hence
`executed_prompt_provenance: NOT_VERIFIED`) carried the ruling text verbatim, the
current roadmap body, the shape of the three storage copies, the constraints and the
output markers. Turn 2 (`prompts/r-a-02-frontmatter-fix.md`) returned the
schema-exact `document_metadata` block plus the two roadmap body hunks.

Registration: the id in this directory is `AID-2026-906`. The dispatched prompt named
the then-free provisional id `AID-2026-905`, which another pull request claimed first
(#2077, `m13/d-lane-contract-clarify`). The prompt snapshot is kept byte-identical
and still names `AID-2026-905`; the reassignment is recorded here rather than
rewritten into the snapshot.

Every word of the roadmap front matter and Pillar B text, the storage section 10 in
both languages, and the pull-request body was authored by that conversation and
applied byte for byte. The delegated session only delivered prompts, parsed fenced
blocks, wrote files, ran gates, opened the PR and merged it.

# AI-visible output

| File | Change |
|---|---|
| `ARCHITECTURE_ROADMAP.md` | front matter; Pillar B replaced by the 4-to-13 table, the `crates/brain-cli` assembly row and "Ruling date 2026-12-01, OWNER DECIDED, zero code rework."; FTS5 sentence in section 4 |
| `10-storage-consistency/storage-physical-consistency-contract.md` | section 10 appended (English) |
| `docs/en/10-storage-consistency/storage-physical-consistency-contract.md` | identical section 10 appended |
| `docs/zh-CN/10-storage-consistency/storage-physical-consistency-contract.md` | Chinese section 10 appended |

Invariants: D is the sole logical Fence/Cursor issuer, `DECIDED`, and local SQLite
auto-increment sequence divergence is prohibited; FTS5 stays `TO_VALIDATE`, mergeable
only as an external-content index with concurrent tests, promoted to `DECIDED` only
after `SC-04..18`, `TAB-G1..G5` and Forget-erasure consistency all pass.

Limits: `implementing_ai_session` is a conversation id, not a signed identity.
`ARCHITECTURE_ROADMAP.md` has no `docs/en` or `docs/zh-CN` mirror in this repository,
so only the storage contract carries three-copy pairing. This file and `prompt-v1.md`
are execution logs written by the delegated session, not architecture prose. No gate
result, review or Owner acceptance is claimed here.
