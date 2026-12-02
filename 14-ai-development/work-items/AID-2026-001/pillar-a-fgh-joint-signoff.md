---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Verified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Pillar A — Joint Owner Sign-off: F / G / H

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Baseline: `origin/main` @ `32525ce6a`
- Decision scope: Pillar A Memory Runtime, Memory Context, Agent Integration, and BMCP 1.2.17
- Owners:
  - F — Memory Runtime
  - G — Memory Context
  - H — BMCP Protocol
- Record type: Joint architectural decision and normative acceptance
- Decision status: DECIDED
- Normative status: NORMATIVE

## 1. Joint decision

**PASS — Pillar A F/G/H integration contract.**
**DECIDED — The runtime, context, and protocol contracts in this sign-off are the normative architectural baseline.**
**NORMATIVE — Implementations and conformance specifications MUST follow these contracts.**

## 2. Owner F — Memory Runtime

**Decision: PASS / DECIDED / NORMATIVE (historical, baseline `32525ce6a` only)** — `AuthoritativeCanonicalFence`, `IndexWatermark` consistency, and `F-TC-01` through `F-TC-09` are **ACCEPTED** as contract-level integration terms.

**Scope correction (2026-12-02) — this historical sign-off does not decide storage admission and does not decide Forget physical erasure.**

- **What exists:** an external-content FTS5 index implementation in `crates/memory-storage-sqlite/src/fts5.rs`.
- **Current status: `TO_VALIDATE`.** The index is **not** wired to a public memory-storage Port, and there is **no running lexical fallback**. Documentation MUST NOT describe FTS5 as available, admitted, accepted-for-use or production-ready.
- **Promotion requires all of:** the public Port wired, plus `SC-04..18` / `TAB-G1..G5` / Forget physical erasure verified green and mutually consistent. Forget physical erasure here means coverage that explicitly includes WAL, backup copies (`Connection.backup()`, `VACUUM INTO`, pre-delete copies) and connection-level PRAGMA state — not only the main database file.
- **Evidence boundary:** the measured result so far is narrower than "erasure disproved" and narrower than "erasure proved". After `rebuild` + `VACUUM` + `wal_checkpoint(TRUNCATE)` the main database contains no probe token; that measurement does **not** cover backups (`VACUUM INTO` copy retained 38 recoverable tokens, `backup()` retained 6195/10000, pre-delete copy 10000/10000), connection-level PRAGMA state, or the crash window between commit and checkpoint/VACUUM.

## 3. Owner G — Memory Context

**Decision: PASS / DECIDED / NORMATIVE** — `RuntimeContextProposal` validation, immutable `ContextVersion` creation, and independent `DeliveryLedger` accounting at the commit boundary are **DECIDED**.

## 4. Owner H — BMCP 1.2.17 Protocol

**Decision: PASS / DECIDED / NORMATIVE** — `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` and its protocol indexes (`08-bmcp-protocol/protocol-index.md`, `08-bmcp-protocol/protocol-index.zh-CN.md`) are promoted to **NORMATIVE**.

## 5. Final joint disposition

| Owner | Responsibility | Decision | Status |
|---|---|---|---|
| F | Memory Runtime (`FTS5`, `IndexWatermark`, `F-TC-01..09`) | PASS (contract terms only) | `IndexWatermark` / `F-TC-01..09`: DECIDED / NORMATIVE. `FTS5` index: **`TO_VALIDATE`** — implementation exists, not wired to a public memory-storage Port, no running lexical fallback, not an admission or erasure decision |
| G | Memory Context (`ContextVersion`, `DeliveryLedger`) | PASS | DECIDED / NORMATIVE |
| H | BMCP 1.2.17 (`bmcp.coc-jf10-unified-1.2.17.schema.json`) | PASS | DECIDED / NORMATIVE |
