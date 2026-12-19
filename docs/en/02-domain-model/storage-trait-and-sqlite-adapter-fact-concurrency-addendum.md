---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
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
      evidence_reference:
        - "Issue #4245 (SSOT-4): Bug-03 mutable Fact aggregate persistence port and Phase 1 SQLite adapter addendum"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "English mirror of pure-architecture normative addendum under Issue #4245; crates/memory-storage/** implementation and conformance suite are NOT RUN."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/storage-trait-and-sqlite-adapter-fact-concurrency-addendum.md"
    en: null
    zh-CN: "docs/zh-CN/02-domain-model/storage-trait-and-sqlite-adapter-fact-concurrency-addendum.md"
---

- Source: [Normative source specification](../../../02-domain-model/storage-trait-and-sqlite-adapter-fact-concurrency-addendum.md)
- Source revision: fc6c250f3b5859099b429dc78677a28a9e5bc39e

# Phase 1 Storage Trait & SQLite Adapter Bug-03 Fact Aggregate Addendum (`#4245`)

- **Status & Scoped Ratification Boundary**: `Draft Proposed Pure-Architecture Addendum` (Issue `#4245` AC-3). Aligned strictly with `02-domain-model/core-entities.md` (§Cross-Owner Authority Boundary, L451–459) and `10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md` (L55–56, `Draft Proposed Contract / Informative`, pending Owner D/E/G ratification): within **Owner B's domain-model scope**, B-side persistence-port input obligations (record ownership, write-set atomicity, `aggregate_revision` CAS, durable idempotency, and commit/acknowledgment state distinctions) inherit Owner B's established domain-level obligations from `core-entities.md` §Bug-03; **strictly all cross-owner execution, fencing, visibility-publication, authorization, and SQLite-profile mapping components**—including D-owned Forget/withdrawal propagation and logical `fencing_generation`/visibility gates, I-owned `AuthorizationDecisionRef`/revocation/retention gates, and §2 `SQLiteDurabilityProfile-V1` mapping—are **`PROPOSED / PENDING OWNER B/D/I (AND D/E/G FOR SQLITE PROFILE) RATIFICATION`**. RFC 2119 keywords (`MUST`, `MUST NOT`) in those cross-owner clauses express **proposed target requirements** that become binding on implementations only upon formal bilateral Owner ratification and do NOT unilaterally establish, freeze, or supersede Owner D, Owner I, or Owner E/G normative contracts.
- **Scope & Relation**: Proposed addendum to [`phase-1-storage-trait-contract.md`](./phase-1-storage-trait-contract.md) and [`phase-1-sqlite-adapter-contract.md`](./phase-1-sqlite-adapter-contract.md). Although those two baseline files carry legacy `#1993` frontmatter (`decision_status: Approved`, `usage_status: Active`, `archival.archived_date: null`), both paths match the executable `DM-14` `historical-archive` v1 predicate `02-domain-model/phase-*.md` in `scripts/document_management/constants.py` (`HISTORICAL_ARCHIVE_INCLUDE`) and are **content-frozen by `check_document_management.py`** (cannot be edited in-place). Consistent with [`sqlite-adapter-cve-hardening-addendum.md`](./sqlite-adapter-cve-hardening-addendum.md), this addendum bridges the contract disconnect between those two content-frozen baseline specs (which cover only the original 6 `Memory` / `MemoryVersion` operations) and `02-domain-model/core-entities.md` (§Bug-03), subject to the scoped ratification boundary above.

## 1. Bug-03 Fact Aggregate & Two-Stage Retraction Propagation Storage Trait Ports

Per `02-domain-model/core-entities.md` (§Bug-03 and §Cross-Owner Authority Boundary; Owner B domain-level input obligations binding within Owner B scope, with D-owned fencing/withdrawal-propagation and I-owned authorization gates `PROPOSED / PENDING D/I RATIFICATION`), the Phase 1 backend-neutral storage trait extends beyond the baseline 6 `Memory` / `MemoryVersion` operations to expose the following Fact persistence and retraction-propagation ports:

- **`admit_fact_atomic`**: Serializes first-create (`expected_revision = 0 -> aggregate_revision = 1`) and mutable `Fact` aggregate updates via CAS against `aggregate_revision` (NEVER `FactRevisionRef`). Enlists and commits all-or-nothing: `Resolution`, resolved `AuthorizationDecisionRef`, V3 `Attestation`, mutable `Fact` aggregate (`lifecycle_state in {ACTIVE, UNSUPPORTED, REASSESSMENT_REQUIRED, INVALIDATED}`, `aggregate_revision`, `current_fact_revision_ref`, monotonic `fencing_generation`), new immutable `FactRevision`, and durable idempotency record. MUST enforce **joint serializable read-set validation** pinning exact `ClaimRevisionRef`, every supporting `EvidenceLink` lifecycle (`ACTIVE`), and every supporting source `Evidence.availability_state == ACTIVE` through the commit point.
- **`read_fact_aggregate` / `read_fact_revision`**: Validates current `aggregate_revision`, monotonic `fencing_generation`, and authoritative source `Evidence.availability_state == ACTIVE` for all supporting evidence; fails closed on `REASSESSMENT_REQUIRED`, `UNSUPPORTED`, `INVALIDATED`, or any non-`ACTIVE`/`UNKNOWN` supporting `Evidence`.
- **`transition_evidence_availability_atomic` (Stage 1 — Source-First Withdrawal)**: Independently atomic transaction whose exact write set consists ONLY of (1) source `Evidence.availability_state` transition (`ACTIVE -> RESTRICTED | EXPIRED | FORGOTTEN | EXTERNAL_UNAVAILABLE | RETRACTED`) and metadata, (2) source-side fail-closed protection marker, (3) durable propagation intent/work records identifying all affected `FactRef`s, and (4) durable source idempotency record. MUST NOT enlist downstream `EvidenceLink`, `Fact`, or `Claim` aggregate rows.
- **`propagate_fact_withdrawal_unit` (Stage 2 — Per-Fact Downstream Propagation)**: Executes one independent atomic transaction per affected `FactRef` covering (1) the complete affected `EvidenceLink` set (`ACTIVE -> INVALIDATED`), (2) that `Fact` aggregate's `lifecycle_state` (`UNSUPPORTED` or `REASSESSMENT_REQUIRED`) and `aggregate_revision` CAS, (3) its visibility/fencing update (`fencing_generation`), and (4) its per-aggregate audit/idempotency record. Distinct `Fact` aggregates MUST NOT share one cross-aggregate propagation transaction.
- **`reassess_and_restore_fact_atomic`**: Transitions `REASSESSMENT_REQUIRED` / `UNSUPPORTED` aggregates only after completed reassessment, independent authorization, valid V3 `Attestation`, CAS against `aggregate_revision`, monotonic `fencing_generation` update, and durable idempotency (`UNSUPPORTED` MUST NOT auto-revert to `ACTIVE`).

### 1.1 Commit / Acknowledgment States & Durable Fencing

The storage trait MUST durably distinguish three externally meaningful states:

1. **`NOT_COMMITTED`**: Zero committed effect.
2. **`COMMITTED_UNPUBLISHED`**: Atomic write set durable, reconciliation/fencing incomplete; reads MUST remain fail-closed.
3. **`FULLY_RECONCILED`**: Fencing generation published and read-path protections active.

`fencing_generation` MUST be durable, strictly monotonic, and non-decreasing across restarts and recovery.

## 2. Phase 1 SQLite Adapter Mapping (`SQLiteDurabilityProfile-V1`)

The Phase 1 SQLite adapter MUST map all Section 1 ports onto **`SQLiteDurabilityProfile-V1`** (`10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md`, Mode A single-file `brain.sqlite`) under strict **Rank 0 (zero external I/O or outbound RPC inside `BEGIN IMMEDIATE`)** and short-transaction discipline (`max_write_txn_ms = 50 ms`, `journal_mode=WAL`, `synchronous=FULL`, `foreign_keys=ON`, `busy_timeout=5000`):

1. **Joint Serializable Read-Set for `admit_fact_atomic`**: Executes inside one short `BEGIN IMMEDIATE` transaction (single-writer serialization), atomically validating `expected_revision == current.aggregate_revision` (or absence for `expected_revision = 0`), verifying every enlisted `ClaimRevisionRef`, `EvidenceLink.lifecycle_state == ACTIVE`, and source `Evidence.availability_state == ACTIVE`, persisting the complete all-or-nothing Fact admission write set, advancing monotonic `fencing_generation`, and committing the idempotency record. Any concurrent `transition_evidence_availability_atomic` serializes strictly before or after this transaction, eliminating stale-support admission races.
2. **Stage 1 Source-First Withdrawal (`transition_evidence_availability_atomic`)**: Executes in one dedicated short `BEGIN IMMEDIATE` transaction writing ONLY source `Evidence.availability_state`, the source-side fail-closed protection marker, durable pending propagation intent rows for all affected `FactRef`s, and the source idempotency record (zero downstream `EvidenceLink` or `Fact` row writes).
3. **Stage 2 Independent Per-Fact Propagation (`propagate_fact_withdrawal_unit`)**: Processes each affected `FactRef` in its own separate short `BEGIN IMMEDIATE` transaction (one `Fact` aggregate per transaction; never a cross-aggregate global transaction), atomically updating that Fact's `EvidenceLink` rows (`ACTIVE -> INVALIDATED`), `Fact` aggregate `lifecycle_state` & `aggregate_revision` CAS, `fencing_generation`, and per-aggregate audit/idempotency record, driven by durable pending propagation intents and idempotent crash recovery.

## 3. Implementation Debt & Verification Boundary (`NOT RUN`)

Existing PR #242/#243 SQLite adapter code and tests in `crates/memory-storage/**` cover ONLY the original 6 `Memory` / `MemoryVersion` operations. Bug-03 Fact aggregate tables, `aggregate_revision`, `fencing_generation`, joint serializable read-set validation, and two-stage withdrawal propagation are **frozen pure-architecture obligations** (`NOT RUN` in `crates/**`) until separately authorized, implemented, and proven by the `core-entities.md` §Bug-03 item 10 conformance suite.
