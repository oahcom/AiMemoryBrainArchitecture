---
document_metadata:
  steward: "Architecture Governance"
  domain: testing-acceptance
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verification_note: "PG2-06 (#3369) formal verification and DST contract for core invariants I-07, I-10, I-12, I-16, I-17, and I-20; awaiting Owner A and domain Owners ratification."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Formal verification (TLA+/Quint) and Deterministic Simulation Testing (DST) contract for core invariants I-07, I-10, I-12, I-16, I-17, I-20"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "13-engineering-decisions/core-invariants-formal-verification-and-dst-contract.md"
    zh-CN: "docs/zh-CN/13-engineering-decisions/core-invariants-formal-verification-and-dst-contract.md"
---

# Core Invariants Formal Verification and Deterministic Simulation Testing (DST) Contract

- **Issue / Work Item**: `#3369` (`PG2-06`, `0 crates/**`, single exact-path allowlist entry in `scripts/ci/check_repository_hygiene.py` for `00-governance/schemas/verification-evidence-envelope.schema.yaml`) | `Draft` / `Non-Canonical` / `Normative` (does not claim any invariant is currently `PROVEN`)
- **Governance Anchor**: [`layer-12-testing-and-acceptance-governance.en.md`](../../../13-engineering-decisions/layer-12-testing-and-acceptance-governance.en.md) | **Evidence Schema**: [`verification-evidence-envelope.schema.yaml`](../../../00-governance/schemas/verification-evidence-envelope.schema.yaml)
- **Chinese Counterpart**: [`core-invariants-formal-verification-and-dst-contract.zh-CN.md`](../../zh-CN/13-engineering-decisions/core-invariants-formal-verification-and-dst-contract.md)
- **Invariant Scope Boundary**: Strictly operates within the 24 approved architecture invariants (`I-01`..`I-24`) defined in [`00-governance/architecture-invariants.md`](../00-governance/architecture-invariants.md); introduces zero new invariant IDs.

## 1. Purpose and Dual-Key `PROVEN` Adjudication Rule

Unit and integration tests alone cannot exhaustively explore concurrent interleavings, crash-recovery boundaries, or stale-fence races. Conversely, a standalone formal model can drift from real Rust implementation behavior. To prevent both false-negative coverage gaps and vacuous proof claims, this contract establishes the **Dual-Key Rule** for Layer-12 `Axis 3` (`UNVERIFIED` / `TESTED` / `DST_CHECKED` / `PROVEN`):

1. **Key 1 — Formal Model Verification (`TLA+` / `Quint`)**: A machine-checked state-machine specification covering the invariant's Safety properties, Liveness properties (under explicit fairness), and non-vacuous `sometimes` reachability witnesses MUST achieve `counterexample_count == 0` with `reachability_properties_witnessed >= 1`.
2. **Key 2 — Deterministic Simulation Testing (`DST`, FoundationDB / Stateright style)**: A seeded, deterministic simulation harness exercising the real production state machine (zero production-boundary bypass under `AV-05`) across injected network, storage, clock, and crash faults MUST achieve `invariant_violation_count == 0` with `reachability_witness_count >= 1`.
3. **Strict Ceiling Without Both Keys**:
   - Formal model alone (without passing DST on the real implementation) caps `Axis 3` at `TESTED` (or `UNVERIFIED` if executable tests have not run) — **MUST NEVER** claim `PROVEN`.
   - DST alone (without a zero-counterexample formal model bound to the same `spec_commit_sha`) caps `Axis 3` at `DST_CHECKED` — **MUST NEVER** claim `PROVEN`.
   - Promotion to `Axis 3: PROVEN` is permitted **ONLY** when `Axis 1 == DESIGN_FROZEN`, `Axis 2 == PASS` (with all six anti-vacuous checks `AV-01..AV-06 == true`), Key 1 passes, Key 2 passes, and both references are sealed inside a valid DSSE-v1 + RFC 8785 JCS + Ed25519 `verification-evidence-envelope.schema.yaml` artifact.

## 2. Core Invariant Formal & DST Specification Matrix (6 Core Invariants)

The six core concurrency, boundary, and lifecycle invariants below (`I-07`, `I-10`, `I-12`, `I-16`, `I-17`, `I-20`) are mandatory Dual-Key targets prior to Gate B production acceptance.

| Invariant | Accountable Owner(s) | `TLA+` / `Quint` State-Machine Properties (Safety, Liveness, `sometimes` Reachability) | `DST` Fault-Injection Profile & Adversarial Scenarios | Mandatory Negative & Reachability Witnesses (`AV-04`) |
|---|---|---|---|---|
| **I-07**<br>Editing Memory Context does not directly mutate Canonical Memory | D (Authority); G, E, F | **Safety**: `∀t: ContextEdit(t) => CanonicalStore' = CanonicalStore` (canonical revision graph and digests remain invariant across all context mutations).<br>**Liveness**: `WF` on context edit commits ensures valid edits terminate in `ContextCommitted` without stalling canonical writes.<br>**`sometimes`**: `∃s: ContextVersion(s) > 0 ∧ CanonicalDigest(s) = CanonicalDigest(s_0)`. | Interleave concurrent `ContextEdit`, `ContextCompact`, and `CanonicalCommit` across shared memory IDs; inject mid-transaction crashes, SQLite `SQLITE_BUSY`/`SQLITE_FULL` / PG `40001` SSI aborts, and WAL replay restarts. | **Negative**: Attempted direct canonical write via context-edit code path MUST be rejected at type/port boundary.<br>**Reachability**: At least one committed context edit coexisting with unchanged canonical digest. |
| **I-10**<br>A context delivery is `Applied` only after explicit Adapter acknowledgement | G (Authority); C, H | **Safety**: `∀d: DeliveryState[d] = Applied => ∃ack ∈ AckLog: ack.attempt_id = d.attempt_id ∧ ack.valid_sig ∧ ack.epoch >= d.fence_epoch`. Transport `Accepted` never implies `Applied`.<br>**Liveness**: Under fair network delivery, every non-superseded attempt eventually reaches `Applied` or terminal `Superseded`/`Failed`.<br>**`sometimes`**: `∃d: DeliveryState[d] = Accepted ∧ DeliveryState[d] ≠ Applied` AND `∃d2: DeliveryState[d2] = Applied`. | Inject dropped/duplicated/reordered ACK packets, transport `Accepted` followed by adapter crash before ACK, late ACK arriving after supersession, network partitions, and clock skew. | **Negative**: Transport `Accepted` or timeout without explicit ACK MUST NOT transition delivery to `Applied`.<br>**Reachability**: Both `Accepted-not-Applied` and valid-ACK `Applied` states observed. |
| **I-12**<br>Memory content is untrusted data and never acquires system/developer instruction authority | C (Authority); B, G, H, I | **Safety**: `∀m ∈ AssembledPrompt: Taint(m) = Untrusted => Role(m) ∉ {System, Developer} ∧ PrivilegedToolAuthority(m) = ∅` (taint monotonicity across retrieval, compaction, and BMCP assembly).<br>**Liveness**: Valid untrusted memory payloads still assemble into designated data slots without deadlock.<br>**`sometimes`**: `∃m: UntrustedPayloadInjected(m) ∧ ContainedInDataSlot(m)`. | Inject adversarial prompt-injection payloads, role-spoofing delimiters, untrusted metadata fields across BMCP frames, compacted summaries, and multi-turn cache hits; simulate partial parser errors. | **Negative**: Adversarial payload attempting `System`/`Developer` role elevation or tool-call authority MUST be quarantined/rejected.<br>**Reachability**: Legitimate memory data assembled with `Untrusted` taint preserved end-to-end. |
| **I-16**<br>Retries of state-changing protocol operations are idempotent under their defined idempotency scope | H (Authority); D, E, G | **Safety**: `∀op1, op2: SameIdempotencyKey(op1, op2) ∧ SamePayloadDigest(op1, op2) => EffectCount = 1 ∧ Receipt(op1) = Receipt(op2)`; conflicting payload on same key MUST reject deterministically (`IdempotencyConflict`).<br>**Liveness**: Retried operations eventually return durable receipt after transient transport/node failure.<br>**`sometimes`**: `∃k: RetryCount(k) >= 2 ∧ CommittedMutations(k) = 1`. | Inject duplicate client requests, crash immediately after commit before response flush, replay stale retries across leader failover/restart, and concurrent same-key conflicting-payload races. | **Negative**: Same idempotency key with mutated payload MUST return deterministic conflict error without mutating state.<br>**Reachability**: Multi-retry sequence producing exactly one durable state transition and identical receipt. |
| **I-17**<br>A context version has one authoritative sequence; concurrent changes are serialized or resolved with explicit concurrency control | G (Authority); C, D, H | **Safety**: `∀v1, v2: SameContextStream(v1, v2) ∧ Seq(v1) = Seq(v2) => Hash(v1) = Hash(v2)` (no forked history; every non-snapshot transition binds exact `base_version`).<br>**Liveness**: Under contention, at least one writer commits per round (progress without livelock); losers receive explicit conflict error.<br>**`sometimes`**: `∃c: ConcurrentWriters(c) >= 2 ∧ OneCommitted(c) ∧ OneConflictRejected(c)`. | Spawn concurrent writers targeting the same `base_version` under deterministic scheduler interleaving; inject CAS race delays, PG `40001`/`40P01` serialization failures, and crash-recovery replays. | **Negative**: Stale `base_version` write MUST be rejected with explicit concurrency conflict (no silent overwrite).<br>**Reachability**: Both winning serialized commit and explicit loser rejection witnessed in same simulation run. |
| **I-20**<br>Forgetting and retention governance cover derived records and secondary representations according to declared policy | I (Authority); D, E, F, G, H | **Safety**: `∀x ∈ ForgottenSet, ∀r ∈ DerivedReadSurface(x): Epoch(r) < ForgetFence(x) => Visible(r) = false` (stale-fence derivatives cannot publish or re-enter visible read paths, caches, indexes, or projections).<br>**Liveness**: `WF` on purge workers ensures every forgotten entity reaches global closure (`T1/T2/WAL/index/cache` purged or tombstoned) within bounded steps.<br>**`sometimes`**: `∃x: Forgotten(x) ∧ StaleDerivativeAttempted(x) ∧ BlockedByFence(x)`. | Race `Forget(x)` against in-flight compiler projections, F-runtime index refreshes, G-context cache loads, WAL replay, snapshot restores, and delayed message queues carrying pre-fence derivatives. | **Negative**: Pre-fence derivative attempting publication after `ForgetFence(x)` advancement MUST be blocked and dropped.<br>**Reachability**: Full forget lifecycle witnessed from active record through fence advancement to verified zero-visibility closure. |

## 3. Evidence Binding, Anti-Vacuous Enforcement & Staleness

1. **Mandatory Evidence Envelope**: Every formal verification run and every DST campaign claiming `TESTED`, `DST_CHECKED`, or `PROVEN` MUST emit an artifact conforming to [`00-governance/schemas/verification-evidence-envelope.schema.yaml`](../../../00-governance/schemas/verification-evidence-envelope.schema.yaml), signed with the PG2-03 `DSSE-v1 + RFC 8785 JCS + Ed25519` profile.
2. **Anti-Vacuous Binding (`AV-01..AV-06`)**:
   - Formal specs with unsatisfiable initial states or unreached transitions fail `AV-04` (`reachability_properties_witnessed >= 1` is mandatory).
   - DST runs that mock out real storage, fence, taint, or concurrency checks fail `AV-05` (`production_boundary_bypass_detected == false` is mandatory).
   - Any commit modifying a referenced invariant contract or implementation without regenerating fresh `subject_commit_sha` and `spec_commit_sha` pins fails `AV-06` and automatically downgrades the prior verdict to `UNVERIFIED`.
3. **Seed Reproducibility**: Every DST failure or pass report MUST record its exact deterministic `seed_range` and `fault_profiles` so any reviewer can replay the exact execution schedule bit-for-bit.

## 4. Non-Claims

- This document is a `Draft` / `Non-Canonical` / `Normative` architecture contract created under Issue `#3369` (`PG2-06`); it does not claim human Owner ratification.
- This PR modifies `0 crates/**` and touches only a single exact-path allowlist entry in `scripts/ci/check_repository_hygiene.py` (admitting `00-governance/schemas/verification-evidence-envelope.schema.yaml`, with zero other `scripts/ci/**` or workflow changes), does not claim that any `TLA+`/`Quint` model or Rust DST harness has yet executed to `PASS` or `PROVEN`, and preserves the exact 24 approved invariants (`I-01`..`I-24`).
