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

**Decision: PASS / DECIDED / NORMATIVE** — FTS5 retrieval with `AuthoritativeCanonicalFence`, `IndexWatermark` consistency, and `F-TC-01` through `F-TC-09` are **ACCEPTED**.

## 3. Owner G — Memory Context

**Decision: PASS / DECIDED / NORMATIVE** — `RuntimeContextProposal` validation, immutable `ContextVersion` creation, and independent `DeliveryLedger` accounting at the commit boundary are **DECIDED**.

## 4. Owner H — BMCP 1.2.17 Protocol

**Decision: PASS / DECIDED / NORMATIVE** — `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` and its protocol indexes (`08-bmcp-protocol/protocol-index.md`, `08-bmcp-protocol/protocol-index.zh-CN.md`) are promoted to **NORMATIVE**.

## 5. Final joint disposition

| Owner | Responsibility | Decision | Status |
|---|---|---|---|
| F | Memory Runtime (`FTS5`, `IndexWatermark`, `F-TC-01..09`) | PASS | DECIDED / NORMATIVE |
| G | Memory Context (`ContextVersion`, `DeliveryLedger`) | PASS | DECIDED / NORMATIVE |
| H | BMCP 1.2.17 (`bmcp.coc-jf10-unified-1.2.17.schema.json`) | PASS | DECIDED / NORMATIVE |
