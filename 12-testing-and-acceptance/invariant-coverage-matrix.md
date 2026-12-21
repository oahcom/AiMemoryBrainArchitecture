---
document_metadata:
  steward: "Architecture Governance"
  domain: testing-acceptance
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verification_note: "Canonical root source for DOC-TEST-002 bidirectional invariant coverage matrix (Issue #3112 AC-3); awaiting Owner A and Owners B-I ratification."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Canonical
    canonical_scope: "Layer-12 bidirectional invariant coverage matrix (I-01..I-24 <-> TC-01..TC-12 <-> RT-01..RT-20)"
    canonical_scope_id: "testing-acceptance/invariant-coverage-matrix"
    canonical_scope_keywords:
      - invariant-matrix
      - layer-12
      - bidirectional-traceability
      - rt-gates
      - falsifiable-criteria
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: null
    en: "docs/en/12-testing-and-acceptance/invariant-coverage-matrix.md"
    zh-CN: "docs/zh-CN/12-testing-and-acceptance/invariant-coverage-matrix.md"
---

# Layer-12 Bidirectional Invariant Coverage Matrix (`I-01..I-24` ↔ `TC-01..TC-12` ↔ `RT-01..RT-20`)

- Document ID: DOC-TEST-002
- Version: 1.1
- Related Issue: `#3112` (coordinated with `#2620`; pure-architecture contract, `0 crates/**`)
- Coordinator: A — Principal Integration
- Contributors: Owners B/C/D/E/F/G/H/I, Architecture Governance, Testing/QA
- Authoritative root: `12-testing-and-acceptance/invariant-coverage-matrix.md`
- English mirror: [Layer-12 Bidirectional Invariant Coverage Matrix](../docs/en/12-testing-and-acceptance/invariant-coverage-matrix.md)
- Chinese counterpart: [Layer-12 逐条不变量双向覆盖矩阵](../docs/zh-CN/12-testing-and-acceptance/invariant-coverage-matrix.md)
- Status: `Draft` / `TO_VALIDATE` (pure-architecture traceability contract; does not claim any unclosed `RT` as `PROVEN` or any test as `PASS`)

## 1. Scope, Authority Hierarchy & Three-Axis Verdict Alignment

This document closes Issue `#3112` AC-3 by providing a complete, per-invariant bidirectional traceability matrix linking all 24 normative architecture invariants (`I-01..I-24` from `00-governance/architecture-invariants.md`), all 12 cross-module conformance suites (`TC-01..TC-12` from `12-testing-and-acceptance/cross-module-conformance-guide.md`, `DOC-TEST-001`), and all 20 runtime acceptance gates (`RT-01..RT-20` tracked in `13-engineering-decisions/rt-evidence-ledger.en.md`, `scripts/ci/rt_verdict_v2.py`, `scripts/ci/schemas/rt_verdict_v2.schema.json`, and `scripts/ci/rt_gates_provenance.py` (replacing Rust-era `scripts/ci/rt_contract.json` and `scripts/ci/rt_gates.json` retired in `#4131` De-Rust)).

1. **Single Authority for Live Verdicts**: Live `RT-01..RT-20` coverage booleans (`coverage_complete`), baseline SHAs, and runnable commands remain exclusively governed by `13-engineering-decisions/rt-evidence-ledger.{md,en.md}`, `scripts/ci/rt_verdict_v2.py`, `scripts/ci/schemas/rt_verdict_v2.schema.json`, and `scripts/ci/rt_gates_provenance.py`. This matrix records architectural traceability and falsifiable closure predicates without overriding live ledger verdicts.
2. **Three-Axis Verdict Alignment**: Per `13-engineering-decisions/layer-12-testing-and-acceptance-governance.en.md`, every item MUST be evaluated across three orthogonal axes:
   - **Axis 1 (Design Readiness)**: `TO_VALIDATE` | `DESIGN_FROZEN`.
   - **Axis 2 (Execution & Evidence Integrity)**: `NOT_RUN` | `BLOCKED` | `FAIL` | `PASS`.
   - **Axis 3 (Proof Depth)**: `UNVERIFIED` | `TESTED` | `DST_CHECKED` | `PROVEN` (legacy `PARTIAL` maps transitionally to `TESTED`; `PROVEN` requires `DESIGN_FROZEN` + `PASS` satisfying `AV-01..AV-06` + `coverage_complete == true` with dual-key formal & DST evidence).
3. **Fail-Closed Rule for Unmapped, Planned, or Tautological Items**: Any invariant lacking an explicit `TC-*` or `RT-*` mapping, mapped only to a planned pure-architecture gate (`RT-21..RT-23`, not yet registered in `rt-evidence-ledger` or `rt_verdict_v2.py`), or mapped only to a tautological test (such as `RT-08`), MUST remain `UNVERIFIED` / `PLANNED_UNVERIFIED` / `NON_RT_DESIGN_ONLY` until its falsifiable pure-architecture criterion below is satisfied by executable evidence.

## 2. Forward Matrix: `I-01..I-24` → Layers (01–10 / Governance) → `TC-01..TC-12` → `RT-01..RT-20` & Falsifiable Closure Criteria

| Invariant | Normative Statement Summary (`00-governance/architecture-invariants.md`) | Layers (01–10 / Gov) | Accountable Owner(s) | Mapped `TC-*` | Mapped `RT-*` / CI Gate | Closure Class | Falsifiable Pure-Architecture Criterion for Unclosed / Unmeasurable Scope |
|---|---|---|---|---|---|---|---|
| `I-01` | Brain is logical authority for canonical memory assets and memory context | 01, 03, 06, 10 | A, D, G | `TC-04`, `TC-05`, `TC-08` | `RT-01`, `RT-02`, `RT-03` | `RT_PARTIAL` | Falsified if any non-Brain/non-D module mutates canonical state or issues authoritative cursors/fences outside `ActiveWriteTx` or if `AdmissionLedgerPort` bypasses the 7-port UoW. |
| `I-02` | Agents do not define or override Brain's internal memory organization rules | 01, 07, 08 | A, C, H | `TC-01`, `TC-11` | `RT-15`, `RT-18` | `RT_PARTIAL` | Falsified if an Agent payload/header overrides internal storage schema, organization policy, or principal identity (`TransportContext` must override `params.principal_id`). |
| `I-03` | Brain is independent of any specific Agent framework, LLM, or inference vendor | 01, 04, 07, 08 | A, C, E, H | `TC-11`, `TC-12` | `RT-18`, `RT-19`, `RT-20` | `RT_PARTIAL` | Falsified if any core crate (`01..06`, `10`) imports a vendor SDK/framework or fails full-workspace dependency-graph isolation (`crate-layering` + `RT-19`/`RT-20`). |
| `I-04` | Event, Memory, Fact, Entity, Relation, and Evidence are distinct domain concepts | 02 | B | `TC-01`, `TC-10` | `RT-04` (Evidence only; others non-RT) | `RT_PROVEN_PARTIAL_GAP` | `RT-04` proves Evidence non-forgeability; falsified if Event/Memory/Fact/Entity/Relation types are silently coerced across domain boundaries without approved ADR and `TC-01` negative type-confusion tests. |
| `I-05` | Every derived memory retains provenance to source evidence or explicitly records why unavailable | 02, 04, 05 | B, D, E | `TC-01`, `TC-04`, `TC-10` | `RT-04` (Evidence only; lineage non-RT) | `RT_PARTIAL` | Falsified if any compiled/derived memory commits without a verifiable `Evidence` reference or explicit `provenance_unavailable_reason`, or if lineage breaks after compaction/merge. |
| `I-06` | Intent, plan, prediction, and pending action are not automatically treated as completed outcomes or verified facts | 02, 04 | B, E | `TC-01`, `TC-03`, `TC-10` | `RT-21` (Planned / `TO_VALIDATE`; `GATE-COMP-01` / `TC-03`) | `PLANNED_UNVERIFIED` | Falsified if an unexecuted intent, plan, or prediction is promoted to `VerifiedFact` or `CompletedOutcome` without an explicit outcome-evidence event (`AF-04-PLAN-NO-PROMOTE`). |
| `I-07` | Editing Memory Context does not directly mutate Canonical Memory | 03, 06 | D, G | `TC-04`, `TC-08` | `RT-01`, `RT-08`, `RT-09`, `RT-10` | `RT_UNVERIFIED_TAUTOLOGY` | Falsified if any context edit/projection/compaction mutates canonical rows in storage; requires replacing tautological `RT-08` and adding canonical-before/after hash equality assertions across context mutations. |
| `I-08` | Removing a context entry is not equivalent to forgetting or deleting canonical memory | 03, 06, 10 | D, G, I | `TC-06`, `TC-08` | `RT-11`, `RT-12` | `RT_PARTIAL` | Falsified if context eviction/tail-rotation (`RT-11`) triggers canonical Forget/deletion or advances `ForgetFenceGeneration`, or if canonical read fails after context removal. |
| `I-09` | Context changes are versioned and tied to a base version or explicit full-snapshot transition | 06 | G | `TC-05`, `TC-08` | `RT-08`, `RT-10`, `RT-11` | `RT_UNVERIFIED_TAUTOLOGY` | Falsified if a stale `base_version` `ChangeSet` applies without conflict rejection/reconciliation or if a full-snapshot transition omits an explicit monotonic version jump. |
| `I-10` | A context delivery is Applied only after explicit Adapter acknowledgement | 06, 07 | G, H, C | `TC-08`, `TC-09` | `RT-22` (Planned / `TO_VALIDATE`; `TC-09`) | `PLANNED_UNVERIFIED` | Falsified if Brain marks a context version `Applied` upon dispatch/delivery without a verified final-request Adapter `AppliedAttestation` bound to the exact submitted request digest. |
| `I-11` | Context changes take effect at a defined inference-context assembly boundary | 06, 07 | G, C, H | `TC-08`, `TC-09`, `TC-11` | `RT-08`, `RT-09`, `RT-10`, `RT-11` | `RT_UNVERIFIED_TAUTOLOGY` | Falsified if mid-turn or mid-assembly mutation leaks into an in-flight prompt, or if `RT-08..RT-11` lack end-to-end runtime prompt assembly and provider-wire boundary proofs. |
| `I-12` | Memory content is untrusted data and never acquires system/developer instruction authority | 06, 07, 08, 09 | C, H, I | `TC-02`, `TC-11` | `RT-17`, `RT-18` | `RT_PARTIAL` | Falsified if untrusted memory bytes escape the managed data region into system/developer prompt roles, lose taint across compaction/cache (`RT-17`), or bypass `OutputTaintPolicy` (`RT-18`). |
| `I-13` | Scope and permission are explicit and independently enforced; Agent, task, session, and environment isolation is preserved | 02, 05, 08, 09 | I, B, F, H | `TC-02`, `TC-07` | `RT-05`, `RT-06`, `RT-15`, `RT-16` | `RT_PARTIAL` | Falsified if any cross-user/Agent/task/session/env query leaks content, count, or existence, or if `bmcp-server` production read path bypasses `VerifiedReadAuthority` or hardcodes `signature_status: Unchecked`. |
| `I-14` | Conflicting claims are not silently overwritten; provenance and resolution history remain auditable | 02, 03, 04 | B, D, E | `TC-01`, `TC-04`, `TC-10` | `RT-01`, `RT-04` | `RT_PARTIAL` | Falsified if two conflicting claims with distinct evidence overwrite in place without creating an auditable conflict/supersession record preserving both provenance chains. |
| `I-15` | Event time, recording time, and validity time are not conflated | 02, 04, 05 | B, E, F | `TC-03`, `TC-05`, `TC-10` | `RT-05`, `RT-07` | `RT_PARTIAL` | Falsified if a query/filter on `valid_at` returns rows ordered only by `recorded_at` or `event_time`, or if backdated events corrupt monotonic cursor/watermark progression. |
| `I-16` | Retries of state-changing protocol operations are idempotent under their defined idempotency scope | 03, 04, 08, 10 | D, E, H | `TC-03`, `TC-04` | `RT-01`, `RT-05`, `RT-18` | `RT_PARTIAL` | Falsified if replaying the same idempotency key produces duplicate canonical effects, or if reusing the same key with a different payload digest succeeds instead of failing closed with a conflict verdict. |
| `I-17` | A context version has one authoritative sequence; concurrent changes are serialized or resolved with explicit concurrency control | 06, 10 | G, D | `TC-05`, `TC-08` | `RT-01`, `RT-05`, `RT-08` | `RT_UNVERIFIED_TAUTOLOGY` | Falsified if two concurrent `ChangeSet` writes targeting the same `base_version` both succeed or produce divergent history orderings; requires non-tautological CAS + `RT-08` stage-transform tests. |
| `I-18` | Adapter acknowledgement proves protocol-level application, not model comprehension or behavioral compliance | 07, 08 | C, H | `TC-09`, `TC-11` | `RT-23` (Planned / `TO_VALIDATE`; `TC-09`, `TC-11`) | `PLANNED_UNVERIFIED` | Falsified if any API/schema/attestation contract elevates `AppliedAttestation` to a claim of model semantic comprehension or downstream behavioral compliance. |
| `I-19` | Context compaction preserves source references and the ability to expand details when retained data permits | 06, 09 | G, B, I | `TC-08`, `TC-10` | `RT-09`, `RT-11`, `RT-17` | `RT_PARTIAL` | Falsified if compacted context entries drop canonical source pointers for retained (non-forgotten) records, fail to re-expand when permitted, or expand forgotten/revoked records. |
| `I-20` | Forgetting and retention governance cover derived records and secondary representations according to declared policy | 03, 04, 05, 06, 09, 10 | D, F, G, I | `TC-05`, `TC-06`, `TC-07` | `RT-02`, `RT-03`, `RT-06`, `RT-07`, `RT-12`, `RT-13`, `RT-14` | `RT_PARTIAL` | Falsified if any forgotten target remains readable via FTS5, vector index, cache, WAL/SHM/backup restore, or mid-purge OS crash recovery, or if production `bmcp-server` read/forget paths bypass `VerifiedReadAuthority`. |
| `I-21` | A subsystem boundary does not imply a separate process, service, or crate | 01, 10 | A, D, E | `TC-12` (Layering/DAG) | `RT-19`, `RT-20` | `RT_PARTIAL` | Falsified if architectural layering requires cross-process RPC where in-process trait ports suffice, or if `memory-compiler` retains direct `rusqlite` coupling (`RT-19`) or breaks the 14-crate DAG (`RT-20`). |
| `I-22` | Performance claims require reproducible measurement on declared hardware, data, and workload | 01, 05, 10, 12 | Engineering, A | `TC-12` | `RT-13`, `RT-20` | `RT_PARTIAL` | Falsified if any throughput/latency/budget claim omits hardware profile, corpus/seed, concurrency, or percentile method, or if `nt10.rs` still reports `ScenarioOutcome::unsupported` for long-reader WAL, T2 purge latency, or crash recovery. |
| `I-23` | Every architecture design or semantic architecture change must include Chinese and English documentation in the same change set | 00-governance | A, Architecture Governance | `NONE` (GOV-DOC-001) | `NONE` (`scripts/check_bilingual_docs.py`) | `CI_GOVERNANCE_GATE` | Falsified if any PR mutates a normative root `.md` file without its paired EN/zh-CN counterpart (or governed time-bounded `STALE` exception) in the same change set. |
| `I-24` | Architecture documentation acceptance requires bilingual semantic parity, stable-identifier parity, matching decision status, and traceable source revisions | 00-governance | A, Architecture Governance | `NONE` (GOV-DOC-001/002) | `NONE` (`check_document_management.py`, `check_source_revision_pointers.py`) | `CI_GOVERNANCE_GATE` | Falsified if EN/zh-CN mirrors carry mismatched `decision_status`, stale/non-blob `Source revision` pointers, `NO_AUTHORITATIVE_SOURCE` on a root-backed document, or divergent normative IDs/constraints. |

### 2.1 Priority Cross-Layer Invariants Highlighted in Issue `#3112`

To directly address the three cross-layer verification fractures called out in Issue `#3112`, the following composite acceptance predicates bind Layer 01–10 contracts to Layer-12 `TC-*` and `RT-*` gates:

| Cross-Layer Invariant Theme | Anchored Invariants | Layers | Mapped `TC-*` / `RT-*` | Falsifiable Pure-Architecture Acceptance Criterion |
|---|---|---|---|---|
| **Cross-Layer Forget Anti-Resurrection** | `I-08`, `I-20` | 03, 04, 05, 06, 09, 10 | `TC-05`, `TC-06`, `TC-07` / `RT-02`, `RT-03`, `RT-12`, `RT-13`, `RT-14` | Falsified if a forgotten target remains queryable or reconstructible via FTS5, vector index, cache refill, context expansion, WAL/SHM/backup restore, or mid-purge OS crash recovery, or if context removal mutates `ForgetFenceGeneration`. |
| **`PermissionEpoch` Revocation Propagation** | `I-13`, `I-20` | 02, 05, 06, 08, 09 | `TC-02`, `TC-07`, `TC-08` / `RT-05`, `RT-06`, `RT-15`, `RT-16` | Falsified if revoked permissions still execute queued/leased work, return cached/indexed rows, or if `bmcp-server` production read paths bypass `VerifiedReadAuthority` or accept stale `PermissionEpoch`. |
| **Cross-Partition Snapshot Common Cut** | `I-15`, `I-20` | 03, 05, 10 | `TC-05`, `TC-07` / `RT-05`, `RT-07` | Falsified if multi-partition reads observe torn snapshots across divergent watermarks, coerce zero-generation watermarks to non-`unknown`, or drop gaps across partition boundaries. |

## 3. Reverse Matrix 1: `TC-01..TC-12` → `I-01..I-24` & `RT-01..RT-20`

| Suite | Accountable Owner | Covered Invariants (`I-*`) | Mapped `RT-*` Gates | Pure-Architecture Exit Gate |
|---|---|---|---|---|
| `TC-01` Domain identity and references | B | `I-02`, `I-04`, `I-05`, `I-06`, `I-14` | `RT-04`, `RT-21` (Planned / `TO_VALIDATE`; non-Evidence pending) | All domain entity/fact/claim identity ADRs approved and non-coercion + immutable-version resolution tests executable. |
| `TC-02` Scope/identity/permission | I | `I-12`, `I-13` | `RT-06`, `RT-15`, `RT-16` | Production `bmcp-server` read/write paths enforce `VerifiedReadAuthority` and reject forged payload identity with zero cross-tenant leak. |
| `TC-03` Event Accepted/idempotency | E | `I-06`, `I-15`, `I-16` | `RT-21` (Planned / `TO_VALIDATE`; `GATE-COMP-01`) | Durable Event + compile-intent acceptance, idempotent retry, digest-conflict rejection, and `AF-04-PLAN-NO-PROMOTE` verified end-to-end. |
| `TC-04` Canonical commit/revision/lifecycle | D | `I-01`, `I-05`, `I-07`, `I-14`, `I-16` | `RT-01`, `RT-02` | Single `SqliteUnitOfWork` (`ActiveWriteTx`) covers all 7 ports including `AdmissionLedgerPort` with atomic rollback on failure. |
| `TC-05` Typed cursors/watermarks | D / E / G / A | `I-01`, `I-09`, `I-15`, `I-17`, `I-20` | `RT-02`, `RT-05`, `RT-07` | Zero cross-namespace cursor coercion; D sole issuer of `CanonicalCommitCursor` and `ForgetFence`; zero-generation stays `unknown`. |
| `TC-06` Forget/anti-resurrection | I | `I-08`, `I-20` | `RT-02`, `RT-03`, `RT-12`, `RT-13`, `RT-14` | T1 online Forget, T2 physical purge, backup restore gate, and cross-process OS-crash purge recovery leave zero resurrected derivatives. |
| `TC-07` Retrieval freshness/cache | F | `I-13`, `I-20` | `RT-03`, `RT-06`, `RT-07`, `RT-16` | Multi-partition watermark boundary, cache invalidation on `PermissionEpoch`/`ForgetFenceGeneration`, and zero `Unchecked` production bypass. |
| `TC-08` Context CAS/reconciliation/delivery | G | `I-01`, `I-07`, `I-08`, `I-09`, `I-10`, `I-11`, `I-17`, `I-19` | `RT-08`, `RT-09`, `RT-10`, `RT-11`, `RT-22` (Planned / `TO_VALIDATE`) | Replace tautological `RT-08`; prove CAS serialization, mixed-taint cache equivalence (`RT-10`), and runtime/wire assembly (`RT-09`, `RT-11`). |
| `TC-09` Applied final-request attestation | H | `I-10`, `I-11`, `I-18` | `RT-22`, `RT-23` (Planned / `TO_VALIDATE`) | `Applied` state bound strictly to cryptographic/final-request Adapter attestation without claiming model comprehension. |
| `TC-10` Provenance/lifecycle/temporal | B | `I-04`, `I-05`, `I-06`, `I-14`, `I-15`, `I-19` | `RT-04`, `RT-21` (Planned / `TO_VALIDATE`; temporal/lineage pending) | Tri-temporal (`event_time`, `recorded_at`, `valid_at`) separation, conflict history preservation, and compaction source-pointer retention proven. |
| `TC-11` Adapter/security prompt boundary | C | `I-02`, `I-03`, `I-11`, `I-12`, `I-18` | `RT-17`, `RT-18`, `RT-23` (Planned / `TO_VALIDATE`) | Untrusted memory confined to managed prompt data region; `OutputTaintPolicy` and `EffectParity` verified on live adapter/BMCP wire. |
| `TC-12` Workload/performance | Engineering | `I-03`, `I-21`, `I-22` | `RT-13`, `RT-19`, `RT-20` | Full 14-crate DAG + `memory-compiler` storage decoupling + `nt10.rs` zero `ScenarioOutcome::unsupported` under declared hardware/corpus. |

## 4. Reverse Matrix 2: `RT-01..RT-20` → `I-01..I-24`, `TC-01..TC-12` & Falsifiable Closure Criteria

Historical pre-De-Rust (`#4131`) live status summary pinned to `13-engineering-decisions/rt-evidence-ledger.en.md` and `scripts/ci/schemas/rt_verdict_v2.schema.json` (the `/20` baseline denominator remains unchanged): **1/20 `coverage_complete=true` (`RT-04`)**, **18/20 `PARTIAL`**, **1/20 `UNVERIFIED` tautology (`RT-08`)**. Planned pure-architecture gates `RT-21..RT-23` (`PLANNED_UNVERIFIED` / `TO_VALIDATE`) are appended below for traceability only and are **not yet registered** in `rt-evidence-ledger` or `scripts/ci/rt_verdict_v2.py`.

| RT ID | Ledger / Verdict Status (`rt-evidence-ledger.en.md`) | Mapped Invariants (`I-*`) | Mapped `TC-*` | Falsifiable Pure-Architecture Criterion to Close Remaining Gap (Coordinated with `#2620`) |
|---|---|---|---|---|
| `RT-01` | `PARTIAL` (`coverage_complete=false`) | `I-01`, `I-07`, `I-14`, `I-16`, `I-17` | `TC-04` | Falsified while `AdmissionLedgerPort` uses standalone `with_immediate_tx` instead of the shared 7-port `ActiveWriteTx` or while `SqliteVectorIndex::set_watermark` substitutes for the 7th port. |
| `RT-02` | `PARTIAL` (`coverage_complete=false`) | `I-01`, `I-20` | `TC-04`, `TC-05`, `TC-06` | Falsified if any production raw FTS write path can commit outside D Authority gating or self-authorize `canonical_forget_fences`. |
| `RT-03` | `PARTIAL` (`coverage_complete=false`) | `I-01`, `I-20` | `TC-06`, `TC-07` | Falsified while `bmcp-server` production `[dependencies]` omit `memory-runtime` or `sqlite_memory_read.rs` bypasses `VerifiedReadAuthority` with hardcoded `signature_status: Unchecked`. |
| `RT-04` | `PROVEN` (`coverage_complete=true`) | `I-04`, `I-05`, `I-14` | `TC-01`, `TC-10` | Closed for four Evidence types' private construction, serde-rejection, and tamper-rejection; re-opens immediately if any public constructor or unchecked deserialization is introduced. |
| `RT-05` | `PARTIAL` (`coverage_complete=false`) | `I-13`, `I-15`, `I-16`, `I-17` | `TC-05` | Falsified while `bmcp-server` production read path bypasses `VerifiedReadAuthority` or accepts cross-domain cursor/epoch replay. |
| `RT-06` | `PARTIAL` (`coverage_complete=false`) | `I-13`, `I-20` | `TC-02`, `TC-07` | Falsified while `bmcp-server` production read path is not wired to `VerifiedReadAuthority` to reject stale `PermissionEpoch` after revocation. |
| `RT-07` | `PARTIAL` (`coverage_complete=false`) | `I-15`, `I-20` | `TC-05`, `TC-07` | Falsified if zero-generation watermark converts to a non-`unknown` state or if multi-partition snapshot boundary assertions fail to preserve gaps. |
| `RT-08` | `UNVERIFIED` (`coverage_complete=false`, replacement spec defined `#4465`) | `I-07`, `I-09`, `I-11`, `I-17` | `TC-08` | Falsified while `rt_08_history_ordering.rs` asserts `history == history.clone()` without invoking a production Stage transform; replacement normative acceptance spec MUST: (1) feed multi-turn history through production Stage transformation and assert exact ordering invariants, (2) assert exact canonical-before/after hash equality (`I-07`), (3) assert CAS rejection on concurrent `base_version` (`I-09`/`I-17`), and (4) assert zero mid-assembly leakage (`I-11`). Downstream implementation execution remains `TO_VALIDATE`. |
| `RT-09` | `PARTIAL` (`coverage_complete=false`) | `I-07`, `I-11`, `I-19` | `TC-08` | Falsified if `ThinkingView` isolation and digest invalidation are not proven end-to-end across production rendering and projection paths. |
| `RT-10` | `PARTIAL` (`coverage_complete=false`) | `I-07`, `I-09`, `I-11` | `TC-08` | Falsified until mixed-taint batches (`clean` + `untrusted` in one request) prove semantic equivalence across all three cache policies in runtime E2E assembly. |
| `RT-11` | `PARTIAL` (`coverage_complete=false`) | `I-08`, `I-09`, `I-11`, `I-19` | `TC-08` | Falsified until whole-`ConversationTurn` tail rotation and `ToolCall`/`ToolResult` pairing are proven in runtime prompt assembly and provider-wire E2E tests. |
| `RT-12` | `PARTIAL` (`coverage_complete=false`) | `I-08`, `I-20` | `TC-06` | Falsified until `bmcp-server`/runtime end-to-end online T1 Forget executes without blocking on `VACUUM` or global disconnect. |
| `RT-13` | `PARTIAL` (`coverage_complete=false`) | `I-20`, `I-22` | `TC-06`, `TC-12` | Falsified while `nt10.rs` reports `ScenarioOutcome::unsupported` for production long-reader WAL contention and T2 physical-purge latency benchmarks. |
| `RT-14` | `PARTIAL` (`coverage_complete=false`) | `I-20` | `TC-06` | Falsified until cross-process OS-crash mid-purge recovery proves zero residual plaintext in WAL/SHM/Journal/Backup/Snapshot and idempotent restart. |
| `RT-15` | `PARTIAL` (`coverage_complete=false`) | `I-02`, `I-13` | `TC-02` | Falsified while `bmcp-server` production read path bypasses `VerifiedReadAuthority` or hardcodes `Unchecked` instead of binding `TransportContext` identity end-to-end. |
| `RT-16` | `PARTIAL` (`coverage_complete=false`) | `I-13` | `TC-02`, `TC-07` | Falsified while `bmcp-server` production read path queries storage directly instead of enforcing fail-closed cross-tenant authorization via `VerifiedReadAuthority`. |
| `RT-17` | `PARTIAL` (`coverage_complete=false`) | `I-12`, `I-19` | `TC-11` | Falsified while production read path bypasses `VerifiedReadAuthority` or full compaction/summary pipeline lacks E2E irreversible-taint preservation proof. |
| `RT-18` | `PARTIAL` (`coverage_complete=false`) | `I-02`, `I-03`, `I-12`, `I-16` | `TC-11` | Falsified while `rt_18_catalog_parity.rs` emits out-of-scope `RT18_EIGHT_PARITY_DIMENSIONS_PASS` without runtime proofs for `OutputTaintPolicy` and `EffectParity`. |
| `RT-19` | `PARTIAL` (`coverage_complete=false`) | `I-03`, `I-21` | `TC-12` | Falsified if `memory-compiler` reintroduces `rusqlite` or `default = ["sqlite"]`, or fails full-workspace compile/dependency verification after Rust unfreeze. |
| `RT-20` | `PARTIAL` (`coverage_complete=false`) | `I-03`, `I-21`, `I-22` | `TC-12` | Falsified while `nt10.rs` retains 3 `ScenarioOutcome::unsupported` scenarios (long-reader WAL, T2 purge latency, crash recovery) or lacks mandatory full-suite CI gating. |
| `RT-21` | `PLANNED_UNVERIFIED` (`coverage_complete=false`, `TO_VALIDATE`) | `I-06` | `TC-01`, `TC-03`, `TC-10` | Falsified if an unexecuted intent, plan, or prediction is promoted to `VerifiedFact` or `CompletedOutcome` without an explicit outcome-evidence event (`GATE-COMP-01` / `AF-04-PLAN-NO-PROMOTE`). |
| `RT-22` | `PLANNED_UNVERIFIED` (`coverage_complete=false`, `TO_VALIDATE`) | `I-10` | `TC-08`, `TC-09` | Falsified if Brain marks a context version `Applied` upon dispatch/delivery without a verified final-request Adapter `AppliedAttestation` bound to the exact submitted request digest. |
| `RT-23` | `PLANNED_UNVERIFIED` (`coverage_complete=false`, `TO_VALIDATE`) | `I-18` | `TC-09`, `TC-11` | Falsified if any API/schema/attestation contract elevates `AppliedAttestation` to a claim of model semantic comprehension or downstream behavioral compliance. |

## 5. Non-Claims & Pure-Architecture Boundary

- This contract is `Canonical` (registered in `NORMATIVE_ROOTS`, `12-testing-and-acceptance/README.md`) with `decision_status: Draft` and `verification_status: Unverified`, awaiting Owner A and Owners B–I ratification; it does not claim human Owner approval.
- Zero Rust code (`crates/**`), zero CI runtime test harness files (`scripts/ci/rt_*`), and zero PR `#3466` files are modified by this contract.
- No unclosed `RT` is claimed `PROVEN`, and no test suite is claimed `PASS`; live execution states remain solely governed by `13-engineering-decisions/rt-evidence-ledger.{md,en.md}`, `scripts/ci/rt_verdict_v2.py`, `scripts/ci/schemas/rt_verdict_v2.schema.json`, and `scripts/ci/rt_gates_provenance.py`.
