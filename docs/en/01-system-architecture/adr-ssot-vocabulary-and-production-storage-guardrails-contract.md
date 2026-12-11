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
      last_verification_note: "English mirror for #3277 (PR #3590); verified against root blob dc33582bad31aacb9f230c90ae2a3fc25f652368."
    usage_status: Active
    modification_status: Pending-Reapproval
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "01-system-architecture/adr-ssot-vocabulary-and-production-storage-guardrails-contract.md"
    en: null
    zh-CN: "docs/zh-CN/01-system-architecture/adr-ssot-vocabulary-and-production-storage-guardrails-contract.md"
---

- Source: [01-system-architecture/adr-ssot-vocabulary-and-production-storage-guardrails-contract.md](../../../01-system-architecture/adr-ssot-vocabulary-and-production-storage-guardrails-contract.md)
- Source revision: dc33582bad31aacb9f230c90ae2a3fc25f652368

# ADR SSOT Vocabulary Convergence, Cross-ADR Conflict Resolution & Four Production Storage Guardrails Contract (SR11-06)

## 1. Scope & Stage-2 Deferral
- **Scope**: Establishes the normative SSOT rules resolving `#3277` (`SR11-06`): unifying `ADR-TEC-001..010` and `decision-register` status vocabulary and bilingual metadata, eliminating cross-ADR conflicts, and codifying four production storage incident guardrails for `SQLiteDurabilityProfile-V1`.
- **Invariants**: Enforces `I-01`..`I-24` explicit ADR traceability (specifically `I-01`, `I-13`, `I-16`, `I-20`, `I-22`, `I-23`/`I-24`).
- **Stage-2 Deferral & Transitional Applicability**: Direct back-edits to existing `13-engineering-decisions/adr/ADR-TEC-001..010.{md,en.md}`, `decision-register.{md,en.md}`, and `10-storage-consistency/storage-physical-consistency-contract.md` are deferred to Stage 2 to maintain zero file collision with in-flight PRs. Newly authored ADR and register entries MUST comply with this contract immediately upon merge; pre-existing legacy violations in deferred `ADR-TEC-001..010` and `decision-register` files (specifically `PROPOSED` status entries, `bilingual_counterpart: null` fields, missing `I-01..I-24` invariant mappings, and lowercase RFC 2119 `must` occurrences) remain temporarily grandfathered during Stage 1 until the Stage-2 back-edit PR completes, at which point `CI-SR11-06-ADR-VOCAB-BILINGUAL` enforces full compliance across all records.

## 2. ADR SSOT Vocabulary & Bilingual Metadata Rules
- **Canonical Status Vocabulary**: `PROPOSED` is retired and FORBIDDEN for all new ADR/register entries immediately and across existing `ADR-TEC-001..010` and `decision-register` upon completion of the Stage-2 back-edit PR (per §1 Transitional Applicability); unratified entries MUST use the official `CANDIDATE` status matching `decision-register`.
- **Reciprocal Bilingual Parity (`I-23`/`I-24`)**: Every newly authored ADR and register file immediately — and all existing `ADR-TEC-001..010` and `decision-register` files upon completion of the Stage-2 back-edit PR (per §1 Transitional Applicability) — MUST declare non-null reciprocal `bilingual_counterpart` paths, explicit mappings to `00-governance/architecture-invariants.md` (`I-01..I-24`), and uppercase RFC 2119 normative keywords (`MUST`, `MUST NOT`, `SHOULD`; zero lowercase `must` violations such as `ADR-TEC-003`).

## 3. Cross-ADR Conflict Resolution
- **Phase 2 Vector/Graph Backend (`ADR-TEC-004` vs `ADR-TEC-001`/`002`)**: Restores Phase 2 backend selection to `CANDIDATE` (forbidding premature lock-in to `pgvectorscale`/`Qdrant 1.20+`/`Graphiti`/`HippoRAG 2`) and mandates a symmetric comparison matrix across `usearch`, embedded local vector index, and `LanceDB` before promotion.
- **PITR Forget Safety (`ADR-TEC-002` vs `ADR-TEC-010`)**: Litestream v0.5 asynchronous log-based PITR MUST bind to `ADR-TEC-010` per-scope DEK crypto-shredding and monotonic anti-rollback Witness verification so historical write-ahead log snapshots CANNOT resurrect forgotten data (`I-20`).
- **Joint 12–16 GB Edge VRAM Budget (`ADR-TEC-005` + `ADR-TEC-006`)**: Replaces independent exclusive-VRAM assumptions with a joint allocation envelope: Embedding/Reranker `<= 2.5 GB`, generation model + KV cache `<= 9.5 GB`; exceeding either ceiling MUST deterministically trigger CPU offload.

## 4. Four Production Storage Incident Guardrails (`SQLiteDurabilityProfile-V1`)
1. **Log-Truncation Checkpoint Starvation & WAL Growth Guard**: Enforce `Read-Tx TTL <= 2000 ms`, single-checkpointer arbitration (Litestream exclusive checkpointer when PITR is enabled), and two distinct WAL ceilings: post-checkpoint retained WAL truncation (`journal_size_limit = 64 MiB`) plus a hard active transient WAL ceiling (`<= 128 MiB`) enforced via writer admission control, per-transaction write payload budget (`<= 16 MiB`), and deterministic write backpressure/rejection before exceeding the hard transient budget.
2. **Durable-Flush `EIO` (`flushgate`) Fail-Closed Guard**: On any durable storage flush `EIO` failure, the storage engine MUST immediately transition to `QUARANTINED`/`PANIC` and reject all subsequent writes; silent retry is strictly FORBIDDEN.
3. **HNSW/ANN Memory Isolation Guard**: Vector index builders and query buffers MUST run under an isolated cgroup hard memory ceiling to prevent host OOM Kill propagation.
4. **Write-Path Lock & DDL Guard**: All write transactions MUST use `BEGIN IMMEDIATE` (forbidding `BEGIN DEFERRED` write upgrades) and enforce a bounded `ddl_lock_timeout_ms` ceiling.

## 5. Falsifiable CI Verification Gates
| Gate ID | Scenario | Pass Criterion |
| --- | --- | --- |
| `CI-SR11-06-ADR-VOCAB-BILINGUAL` | Static lint across `ADR-TEC-001..010` & register (immediate on new files; full set post-Stage-2) | `0` occurrences of `PROPOSED`, `0` `bilingual_counterpart: null`, `0` missing `I-01..I-24` mappings, and `0` lowercase RFC 2119 `must` violations. |
| `CI-SR11-06-FLUSH-QUARANTINE` | Fault injection (`dm-flakey` / simulated `EIO`) | Storage engine enters `QUARANTINED` immediately on durable storage flush `EIO`, rejecting writes with `0` silent retries. |
| `CI-SR11-06-LOG-STARVATION` | Long-running read transaction & oversized write transaction stress test | Read transactions exceeding `2000 ms` TTL auto-abort with post-checkpoint WAL truncated to `<= 64 MiB`; oversized or burst writes trigger deterministic writer admission rejection/backpressure so transient WAL never exceeds `128 MiB`. |
| `CI-SR11-06-HNSW-CGROUP-ISOLATION` | Memory-pressure test on vector index build/query under isolated cgroup hard limit | OOM containment remains strictly within the vector worker cgroup with `0` host or storage-engine OOM kills. |
| `CI-SR11-06-WRITE-LOCK-DDL` | Static and runtime write-path transaction & DDL lock contention test | `0` `BEGIN DEFERRED` write-upgrade paths (`100%` `BEGIN IMMEDIATE`) and DDL lock waits deterministically abort within `<= ddl_lock_timeout_ms`. |
