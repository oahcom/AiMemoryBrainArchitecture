---
document_metadata:
  domain: consistency-recovery
  role: design-specification
  steward: "Architecture Governance (Owner G primary; Owner D, Owner I, Owner A co-sign; candidate contract pending Owner ratification)"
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
        - "AID-2027-418; Issue #3459 (SR19-05); candidate only; no normative approval asserted"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate architecture contract only; Owner approval and implementation verification are pending."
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
    canonical_scope: "split-commit-fencing-epoch-and-compensation-recovery-contract"
    canonical_scope_id: "consistency-recovery/split-commit-fencing-epoch-and-compensation-recovery-contract"
    canonical_scope_keywords:
      - "fencing-epoch"
      - "split-commit"
      - "zero-rollback"
      - "compensation-recovery"
      - "SC-5D-04"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "10-storage-consistency/split-commit-fencing-epoch-and-compensation-recovery-contract.md"
---

# Phase 2+ Split-DB Fencing Epoch Lease Authority, Asymmetric PENDING_D1/D4 Recovery, and Zero-Rollback Compensation Contract (SR19-05 / SC-5D-04)

> **Contract status:** Candidate / pending Owner ratification (`Draft`, `Unverified`, `Non-Canonical`, `Informative`). This specification defines the Phase 2+ split-store recovery architecture for Issue #3459 (`SR19-05`) under the Pure-Arch boundary. It asserts zero runtime implementation and introduces zero new invariants beyond the canonical set `I-01`–`I-24`.

- Source: [Normative source specification](../../../10-storage-consistency/split-commit-fencing-epoch-and-compensation-recovery-contract.md)
- Source revision: 48c8057b6e88fef4ae5db64a481fe005b7cafeb7

## 1. Scope, Anchor Alignment, and Two-Stage Delivery Boundary

This contract closes the Phase 2+ cross-store split-commit gap (`SC-5D-04`) identified in:

- `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md` (§2.5 and §4 `SC-5D-04`)
- `10-storage-consistency/storage-physical-consistency-contract.md` (Phase 2+ split D1/D4 consistency boundaries)

**Stage 1 (this PR, zero-collision additive-only):** Introduces this standalone specification and its 1:1 `docs/en/` and `docs/zh-CN/` mirrors without editing existing contested files.

**Stage 2 (deferred follow-up after open overlapping PRs merge):** Minimal pointer back-links from `five-domain-physical-consistency-and-lock-order.md` and `storage-physical-consistency-contract.md` to this contract.

**Bound canonical invariants:** `I-13` (explicit scope & security-binding isolation), `I-16` (retry idempotency & non-duplication), `I-20` (forget/tombstone monotonicity without resurrection), `I-23` / `I-24` (bilingual parity and structural alignment). Phase 1 single-file `brain.sqlite` (`SqliteUnitOfWork`, V3 OD-01) remains unaffected.

## 2. Cross-Layer Epoch Orthogonality

To prevent cross-domain conflation, `fencing_epoch` is strictly isolated from data-plane forget and authorization epochs:

| Epoch Identifier | Issuing Authority | Scope & Semantics | Forbidden Conflation |
|---|---|---|---|
| `fencing_epoch` (u64) | $2F+1$ Consensus Lease Authority (Owner G boundary) | Phase 2+ D1/D4 split-commit coordinator write tenure | MUST NOT be substituted for `authoritative_forget_fence_generation` or `PermissionEpoch` |
| `authoritative_forget_fence_generation` | Owner D (sole ForgetFence issuer, `SR19-02`) | Data-plane logical forget / non-resurrection fence | MUST NOT gate coordinator lease election or be minted by D1/D4 |
| `PermissionEpoch` / `i_permission_epoch` | Owner I (authorization authority) | Security principal/scope revocation freshness | MUST NOT be conflated with storage write tenure |

## 3. $2F+1$ Lease Authority and Dual-Store Pre-Activation Handshake

1. **Monotonic Epoch Allocation:** A durable, linearizable $2F+1$ consensus lease authority allocates strictly monotonic 64-bit `fencing_epoch` values ($E_{k+1} > E_k$). No coordinator process may mint, increment, or locally infer its own `fencing_epoch`.
2. **Mandatory Dual-Store Pre-Activation (`adopt_epoch`):** Before a newly elected coordinator acquires active write tenure for epoch $E$, it MUST complete durable adoption on both D1 and D4:
   $$\text{adopt\_epoch}(D1, E) \land \text{adopt\_epoch}(D4, E) \implies \text{activate\_tenure}(E)$$
3. **Fail-Closed Pre-Activation Gate:**
   - Each store accepts `adopt_epoch(store, E)` if and only if $E > \text{store\_accepted\_epoch}$ and durably persists $\text{store\_accepted\_epoch} \leftarrow E$ before acknowledging.
   - If either D1 or D4 is unreachable, returns a persistence failure, or already holds a higher epoch, `activate_tenure(E)` MUST fail closed with `ERR_TENURE_ACTIVATION_REJECTED`.
   - A coordinator MUST NEVER execute any `commit`, `visibility_transition`, `compensation`, or `abort` mutation prior to confirmed `activate_tenure(E)`.

## 4. In-Transaction Strict Equality Guard and Idempotency Conflict Matrix

1. **Strict Equality Guard (No `>=`, No Application-Layer TOCTOU):**
   - Every D1 and D4 write transaction (`commit`, `visibility_transition`, `compensation`, `abort`) MUST atomically evaluate:
     $$\text{presented\_fencing\_epoch} == \text{store\_accepted\_epoch}$$
     inside the same ACID transaction that mutates state.
   - Using `>=` is strictly prohibited (a higher epoch MUST be formally adopted through the pre-activation handshake before mutation).
   - Application-layer check-then-write (TOCTOU) is strictly prohibited.
   - Any mismatch, missing epoch, or unverifiable epoch MUST abort the transaction fail-closed with `ERR_STALE_FENCING_EPOCH`.
2. **Stable Logical Operation Identity & Conflict Matrix:**
   - Logical operation identity is bound to the immutable tuple `(PublicationOperationId, RequestDigest, security_binding_tuple)` and is orthogonal to coordinator tenure `fencing_epoch`.
   - Unknown-outcome recovery under a successor epoch $E' > E$ MUST reuse the exact original `(PublicationOperationId, RequestDigest, security_binding_tuple)`.

| Condition on Same `PublicationOperationId` | Required Store / Coordinator Behavior | Error Code / Outcome |
|---|---|---|
| Identical `RequestDigest` and identical `security_binding_tuple` | Idempotent replay / recovery continuation (`I-16`) | Return existing durable outcome or continue recovery under active `fencing_epoch` |
| Different `RequestDigest` | Hard fail-closed rejection; zero state mutation | `ERR_DIGEST_CONFLICT` |
| Different `security_binding_tuple` (principal, tenant, audience, scope, or policy binding drift) | Hard fail-closed rejection (`I-13`); zero state mutation | `ERR_SECURITY_BINDING_MISMATCH` |
| `presented_fencing_epoch != store_accepted_epoch` | Atomic transaction abort; zero state mutation | `ERR_STALE_FENCING_EPOCH` |

## 5. Asymmetric `PENDING_D4` / `PENDING_D1` Recovery FSM and Zero-Rollback Compensation

### 5.1 Visibility Isolation and Zero-Rollback Invariant

- Neither D1, D4, nor D5 external artifacts may become externally visible/published until both D1 and D4 hold matching durable outcomes for the same `(PublicationOperationId, RequestDigest, security_binding_tuple)`.
- **Zero Physical Rollback (`I-16`, `I-20`):** Once either D1 or D4 has durably committed a record, recovery MUST NEVER physically delete or roll back that committed record. Terminal abort is represented exclusively via forward-only, epoch-fenced, idempotent tombstones.

### 5.2 Asymmetric Recovery Paths and Strict Ordering

1. **`PENDING_D4` (D1 committed, D4 unknown or failed):**
   - Keep the D1 record in an unreadable/unpublished state (`UNPUBLISHED_PENDING_D4`) and keep D5 pinned.
   - Retry D4 write with the exact original `(PublicationOperationId, RequestDigest, security_binding_tuple)` under the active `fencing_epoch`.
   - If D4 succeeds, promote both sides to `BOTH_COMMITTED` and release the D5 Recovery Pin.
   - On terminal abort (permanent non-retryable error or retry-budget exhaustion):
     1. First verify D4 outcome or durably write `TERMINAL_ABORT_FENCE(PublicationOperationId, fencing_epoch)` into **D4** (the failed store) to permanently block any late or zombie replay.
     2. Only **after** `TERMINAL_ABORT_FENCE` is durable in D4, append an idempotent forward tombstone `COMPENSATED_ABORT` into **D1** (the succeeded store).
     3. Transition to `FENCED_ABORT_AND_COMPENSATED`, then unlock the D5 Recovery Pin so unreferenced D5 artifacts become GC-eligible.
2. **`PENDING_D1` (D4 committed, D1 unknown or failed):**
   - Durably retain the D4 source Event and idempotency ledger entry without publishing D1 or D5 (`UNPUBLISHED_PENDING_D1`).
   - Retry D1 write with the exact original `(PublicationOperationId, RequestDigest, security_binding_tuple)` under the active `fencing_epoch`.
   - If D1 succeeds, promote to `BOTH_COMMITTED` and release the D5 Recovery Pin.
   - On terminal abort:
     1. First verify D1 outcome or durably write `TERMINAL_ABORT_FENCE(PublicationOperationId, fencing_epoch)` into **D1** (the failed store).
     2. Only **after** `TERMINAL_ABORT_FENCE` is durable in D1, append an idempotent `COMPENSATED_ABORT` forward record into **D4** (preserving the original immutable source Event).
     3. Transition to `FENCED_ABORT_AND_COMPENSATED`, then unlock the D5 Recovery Pin for D5 GC.

### 5.3 D5 Recovery Pin Lifecycle

The D5 Recovery Pin MUST remain locked across `INIT`, `PENDING_D4`, `PENDING_D1`, and `ABORT_FENCING_IN_PROGRESS`. Unlocking D5 Recovery Pin is permitted **exclusively** after durable entry into `BOTH_COMMITTED` or `FENCED_ABORT_AND_COMPENSATED`. Any premature unlock attempt MUST fail closed (`ERR_PREMATURE_D5_PIN_RELEASE`).

## 6. Chaos Verification Vectors (`SC-5D-04-A`..`H`)

| Vector ID | Fault / Adversarial Scenario | Expected Contract Outcome | Status |
|---|---|---|---|
| `SC-5D-04-A` | Old coordinator suffers GC pause, resumes with stale `fencing_epoch` $E$ after successor adopted $E+1$ | D1 and D4 reject stale write atomically inside transaction with `ERR_STALE_FENCING_EPOCH`; zero torn commit | `NOT RUN` |
| `SC-5D-04-B` | Successor completes `adopt_epoch(D1, E+1)` but `adopt_epoch(D4, E+1)` fails due to partition | `activate_tenure(E+1)` rejected (`ERR_TENURE_ACTIVATION_REJECTED`); successor performs zero writes | `NOT RUN` |
| `SC-5D-04-C` | `PENDING_D4`: D1 commits, D4 fails permanently | D4 receives `TERMINAL_ABORT_FENCE` first, then D1 receives idempotent `COMPENSATED_ABORT`; zero physical rollback; D5 unlocked only at `FENCED_ABORT_AND_COMPENSATED` | `NOT RUN` |
| `SC-5D-04-D` | `PENDING_D1`: D4 commits, D1 fails permanently | D1 receives `TERMINAL_ABORT_FENCE` first, then D4 receives idempotent `COMPENSATED_ABORT` preserving original Event; zero physical rollback | `NOT RUN` |
| `SC-5D-04-E` | Replay of existing `PublicationOperationId` with mutated `RequestDigest` | Fail-closed `ERR_DIGEST_CONFLICT`; zero mutation | `NOT RUN` |
| `SC-5D-04-F` | Replay of existing `PublicationOperationId` with drifted `security_binding_tuple` | Fail-closed `ERR_SECURITY_BINDING_MISMATCH` (`I-13`); zero mutation | `NOT RUN` |
| `SC-5D-04-G` | Secondary coordinator crash after writing `TERMINAL_ABORT_FENCE` on failed store but before `COMPENSATED_ABORT` on succeeded store | Higher-epoch successor observes durable `TERMINAL_ABORT_FENCE`, idempotently appends `COMPENSATED_ABORT`, reaches `FENCED_ABORT_AND_COMPENSATED` | `NOT RUN` |
| `SC-5D-04-H` | Background sweeper or buggy caller attempts to release D5 Recovery Pin while operation is in `PENDING_D4`/`PENDING_D1`/`ABORT_FENCING_IN_PROGRESS` | Rejected fail-closed (`ERR_PREMATURE_D5_PIN_RELEASE`); D5 artifact remains pinned until terminal state | `NOT RUN` |

## 7. Falsifiable Acceptance Gates (Pure-Arch Specification Level)

- **`GATE-SR19-05-01`:** Zombie writes carrying a stale `fencing_epoch` are rejected 100% inside D1/D4 transactions by the strict equality guard (`==`), with zero `>=` or application-layer TOCTOU bypass.
- **`GATE-SR19-05-02`:** A successor coordinator cannot activate tenure (`activate_tenure`) until both `adopt_epoch(D1, E)` and `adopt_epoch(D4, E)` are durably persisted.
- **`GATE-SR19-05-03`:** Reusing a `PublicationOperationId` with a modified `RequestDigest` or `security_binding_tuple` returns `ERR_DIGEST_CONFLICT` / `ERR_SECURITY_BINDING_MISMATCH` 100% of the time.
- **`GATE-SR19-05-04`:** Both `PENDING_D4` and `PENDING_D1` abort paths strictly enforce `TERMINAL_ABORT_FENCE` on the failed store before `COMPENSATED_ABORT` on the succeeded store, with zero physical rollback.
- **`GATE-SR19-05-05`:** All 8 chaos vectors (`SC-5D-04-A`..`H`) are reproducibly specified with zero premature D5 Recovery Pin release.
- **`GATE-SR19-05-06`:** 1:1 EN/ZH bilingual mirror parity, metadata integrity, and zero-collision anchor traceability pass (`I-23`/`I-24`).

## 8. Primary References

- Martin Kleppmann (2016), *How to do distributed locking — Fencing Tokens* (`https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html`)
- Mike Burrows (OSDI '06), *The Chubby Lock Service for Loosely-Coupled Distributed Systems* (`https://research.google/pubs/the-chubby-lock-service-for-loosely-coupled-distributed-systems/`)
- etcd v3.5 Architecture & Raft Leases (`https://etcd.io/docs/v3.5/learning/why/`)
- Jim Gray & Leslie Lamport (ACM TODS '06), *Consensus on Transaction Commit* (`https://lamport.azurewebsites.net/video/consensus-on-transaction-commit.pdf`)
- Hector Garcia-Molina & Kenneth Salem (1987), *Sagas* (`https://www.cs.princeton.edu/techreports/1987/070.pdf`)
- CockroachDB *Parallel Commits* (`https://www.cockroachlabs.com/blog/parallel-commits/`)
