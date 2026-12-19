---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Verified 1:1 parity against 13-engineering-decisions/adr-tec-001-010-and-adr-run-001-004-adjudication-contract.md@8f8c6dbf6ae3a078ea595944e9bcb2b2f05a9c1c."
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
    canonical_status: Candidate
    canonical_scope: "ADR-TEC-001..010 2026 production baseline consolidation and ADR-RUN-001..004 adjudication closure contract (Issue #3142)"
    canonical_scope_id: "architecture/adr-tec-001-010-and-adr-run-001-004-adjudication"
    canonical_scope_keywords:
      - adr-tec-001-010
      - adr-run-001-004
      - 2026-production-baseline
      - adjudication-closure
      - hexagonal-ports
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "13-engineering-decisions/adr-tec-001-010-and-adr-run-001-004-adjudication-contract.md"
    en: null
    zh-CN: "docs/zh-CN/13-engineering-decisions/adr-tec-001-010-and-adr-run-001-004-adjudication-contract.md"
---

# `ADR-TEC-001..010` 2026 Production Baseline & `ADR-RUN-001..004` Adjudication Closure Contract

- Version: 1.0.0-draft
- Status: **Draft / Normative architecture target**
- Source: [Normative source specification](../../../13-engineering-decisions/adr-tec-001-010-and-adr-run-001-004-adjudication-contract.md)
- Source revision: 199e349931a689cb4d0e4f4ddb505c30223b4b70
- Scope: pure architecture specification closing Issue `#3142` on top of merged PR `#3179` (`defe85172e`); zero edits to `crates/**`, `decision-register.md`, or `INDEX.md`.

## 1. Baseline Anchor and Residual Closure Scope

1. Merged PR `#3179` (`defe85172ef9e95e6fb525b3d023ea0a6f6c3924`) created bilingual `13-engineering-decisions/adr/ADR-TEC-001..010.{md,en.md}` and removed all `NOT_CREATED` entries from `13-engineering-decisions/decision-register.md` §6.
2. This contract closes the remaining Issue `#3142` acceptance gap: freezing the 2026 production technology guardrails across `ADR-TEC-001..010` and establishing explicit adjudication states and fail-closed promotion criteria for `ADR-RUN-001..004`.
3. Downstream implementation tracks MUST NOT treat `CANDIDATE` ADR text as Owner-ratified production freeze until the gate conditions in §3 are satisfied.

## 2. `ADR-TEC-001..010` 2026 Production Selection Guardrails

| ADR | Domain | Phase 1 (Local-First) | Phase 2 (Cloud-Native) | Normative Guardrail |
|---|---|---|---|---|
| `ADR-TEC-001` | Primary DB | Embedded Transactional Store + same-DB Transactional Outbox | PostgreSQL | MUST NOT adopt Turso/libSQL as core dependency (beta Rust engine / Oct 2026 acquisition risk). |
| `ADR-TEC-002` | Persistence & DR | Single-TX atomic write + lease-claimed Outbox + Litestream v0.5 | Postgres CDC + durable queue | MUST classify Litestream v0.5 as async PITR DR, MUST NOT claim zero-loss HA. |
| `ADR-TEC-003` | Lexical Search | Embedded Full-Text Index (same-DB transactional consistency) | Tantivy (Rust) | MUST preserve transactional parity with canonical commit. |
| `ADR-TEC-004` | Vector & Graph | Embedded Full-Text Index + Embedded Vector Index (tiered by cardinality) + Embedded Bitemporal CTE | pgvectorscale or Qdrant 1.20+ + Graphiti + HippoRAG 2 PPR | MUST NOT depend on upstream KuzuDB (archived read-only on 2025-10-10). |
| `ADR-TEC-005` | Embed & Rerank | ONNX Runtime (`Qwen3-Embedding-0.6B/4B`, `Qwen3-Reranker-0.6B` / `BGE-Reranker-v2-M3`) | Same + ColBERTv2 on hot slices only | SHOULD bound ColBERTv2 strictly to high-frequency slices. |
| `ADR-TEC-006` | Local GenAI | `llama.cpp` (GBNF) running `Qwen3-14B / 30B-A3B / 8B (Q4)` in 12–16GB VRAM | `vLLM` (XGrammar / llguidance) | MUST enforce grammar-constrained structured extraction. |
| `ADR-TEC-007` | BMCP & A2A | MCP 2026-07-28 stateless Streamable HTTP + `server/discover` + `io.modelcontextprotocol/tasks` | A2A v1.0.0 cross-agent boundary | MUST use explicit handles; MUST NOT rely on implicit session stickiness. |
| `ADR-TEC-008` | Telemetry | OpenTelemetry `traceparent`/`tracestate`/`baggage` (MCP SEP-414) + Rust `tracing`/`metrics` | Unified OTel collector pipeline | MUST propagate trace context without leaking protected payloads. |
| `ADR-TEC-009` | Topology & Ports | Local modular monolith + 7 Hexagonal Ports | Cloud-native independent services | MUST preserve all 7 port boundaries (`ActorContext/PolicyGate`, `AdmissionJournal`, `CanonicalStore+ProjectionOwner`, `MemoryCompiler/ModelProvider`, `RetrievalChannel/ContextAssembler`, `AuditAndErasureLedger`, `StatelessProtocolAdapter`). |
| `ADR-TEC-010` | Security & Keys | Cedar (CNCF/Rust) + RFC 8785 JCS/Ed25519 + NIST SP 800-88 Rev.2 DEK crypto-shredding | Hardware-backed KMS + dual-layer anti-rollback | MUST NOT assume generic OS-portable application-level TPM NV Counter APIs on Windows/Apple; MUST use dual-layer anti-rollback aligned with `10-storage-consistency/unified-forget-restore-fenced-witness-contract.md` §7.2 `LOCAL_OFFLINE_WORKING_DEGRADED` (Tier 2/3 offline live-DB working mode with `0` ms restore-activation lease and mandatory online `CloudExternalWitness` reconciliation, Issue `#4247` / `SSOT-6`). |

## 3. `ADR-RUN-001..004` Explicit Adjudication Baseline

| ADR | Current Source Status | Adjudicated Target State | Mandatory Promotion Preconditions |
|---|---|---|---|
| `ADR-RUN-001` | `PROPOSED` | `ADJUDICATED_CONDITIONAL_PHASE1` | Single-DB durable store & lease-fenced transaction boundary verified against `ADR-TEC-001/002` with crash-recovery conformance tests. |
| `ADR-RUN-002` | `PROPOSED` | `ADJUDICATED_CONDITIONAL_PHASE1` | Webhook HMAC/signature verification, replay-nonce window, and secret rotation verified against `ADR-TEC-010` with fail-closed negative vectors. |
| `ADR-RUN-003` | `PROPOSED` | `ADJUDICATED_CONDITIONAL_PHASE1` | Per-Owner worker process/worktree isolation, least-privilege token scope, and kill-switch verified by Testing/Quality. |
| `ADR-RUN-004` | `Approved` (2026-12-02) | `DESIGN_APPROVED_UNVERIFIED` | Preserve Owner B/D/H 2026-12-02 design-stage approval; runtime implementation MUST remain gated until independent verification passes. |

1. Any attempt to promote `ADR-RUN-001..003` to `FROZEN` without Owner A, Owner I, and independent test evidence MUST fail closed with `ADR_PROMOTION_GATE_UNMET`.
2. Any attempt to introduce an archived or prohibited dependency (`KuzuDB`, unverified OS NV Counter assumption, or non-transactional outbox) MUST fail architecture review with `ADR_PROHIBITED_DEPENDENCY`.

## 4. Falsifiable Verification Vectors

| Vector ID | Trigger | Expected Outcome |
|---|---|---|
| `ADR-NEG-01` | Proposal adds upstream `KuzuDB` as graph backend | `REJECTED` (`ADR_PROHIBITED_DEPENDENCY`) |
| `ADR-NEG-02` | Proposal claims Litestream v0.5 provides zero-RPO synchronous HA | `REJECTED` (`ADR_DR_HA_CONFLATION`) |
| `ADR-NEG-03` | Proposal requires portable Windows/Apple app-level TPM NV Counter API | `REJECTED` (`ADR_NONPORTABLE_NV_COUNTER`) |
| `ADR-NEG-04` | Promotion of `ADR-RUN-001..003` without Owner A/I + verification evidence | `REJECTED` (`ADR_PROMOTION_GATE_UNMET`) |
