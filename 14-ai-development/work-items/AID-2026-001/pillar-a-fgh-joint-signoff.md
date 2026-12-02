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
- Scope limit (FTS5): the FTS5 lexical index is **not** covered by this sign-off. The index implementation exists in `crates/memory-storage-sqlite/src/fts5.rs`, but its status remains **`TO_VALIDATE`**: it is not bound to a public memory-storage Port and no lexical fallback is running. Promotion requires the public Port binding plus `SC-04..18` / `TAB-G1..G5` / Forget-erasure consistency (WAL, backup copies and connection PRAGMAs included) verified all-green.

## 1. Joint decision

**PASS — Pillar A F/G/H integration contract.**
**DECIDED — The runtime, context, and protocol contracts in this sign-off are the normative architectural baseline.**
**NORMATIVE — Implementations and conformance specifications MUST follow these contracts.**

## 2. Owner F — Memory Runtime

**Decision: PASS / DECIDED / NORMATIVE (runtime contract scope)** — `AuthoritativeCanonicalFence`, `IndexWatermark` consistency, and `F-TC-01` through `F-TC-09` are **ACCEPTED** as contract requirements.

**FTS5 exception:** FTS5 retrieval is *not* accepted by this record. The index implementation exists, but its status is **`TO_VALIDATE`**: it is not bound to a public memory-storage Port and no lexical fallback is running. This historical sign-off is not storage-admission evidence and does not assert that Forget physical erasure passed.

## 3. Owner G — Memory Context

**Decision: PASS / DECIDED / NORMATIVE** — `RuntimeContextProposal` validation, immutable `ContextVersion` creation, and independent `DeliveryLedger` accounting at the commit boundary are **DECIDED**.

## 4. Owner H — BMCP 1.2.17 Protocol

**Decision: PASS / DECIDED / NORMATIVE** — `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` and its protocol indexes (`08-bmcp-protocol/protocol-index.md`, `08-bmcp-protocol/protocol-index.zh-CN.md`) are promoted to **NORMATIVE**.

## 5. Final joint disposition

| Owner | Responsibility | Decision | Status |
|---|---|---|---|
| F | Memory Runtime (`IndexWatermark`, `F-TC-01..09`) | PASS | DECIDED / NORMATIVE |
| F | Memory Runtime — FTS5 lexical index (implementation present in `crates/memory-storage-sqlite/src/fts5.rs`) | NOT PROMOTED | `TO_VALIDATE` — no public memory-storage Port binding, no running lexical fallback; the row above does not apply to FTS5 |
| G | Memory Context (`ContextVersion`, `DeliveryLedger`) | PASS | DECIDED / NORMATIVE |
| H | BMCP 1.2.17 (`bmcp.coc-jf10-unified-1.2.17.schema.json`) | PASS | DECIDED / NORMATIVE |
