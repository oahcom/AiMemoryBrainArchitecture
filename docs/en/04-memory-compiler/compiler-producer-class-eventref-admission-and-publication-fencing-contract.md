# Compiler ProducerClass Registration (OPEN-D-CLASS-01), EventRef-Only Admission, and Publication Fencing Contract (CM19-03)

- Source: [`04-memory-compiler/compiler-producer-class-eventref-admission-and-publication-fencing-contract.md`](../../../04-memory-compiler/compiler-producer-class-eventref-admission-and-publication-fencing-contract.md)
- Source revision: be6462f011279a759f908959b548ec30dd21dabb

## 1. Scope, Non-Overlap, and Invariants
- **Issue / Track**: `#3763` (`CM19-03`, Owner E; co-sign Owners D/G/H/I).
- **Stage 1 Scope**: Closes Owner E consumption of `OPEN-D-CLASS-01` closed-world `ProducerClass` registration, `EventRef`-only pre-canonical admission & lineage promotion, final publication gate atomic visibility (Mode A / Mode B), and sole Owner D `PublicationReceipt` authority.
- **Explicit Non-Overlap**: Does not duplicate `CM16-03` (`#3492`), `CM18-03` (`#3658`), `CM18-04` (`#3659`), or `SR20-01` (`#3468`). Stage 2 back-links update `04-memory-compiler/compiler-state-and-producer-admission.md` and `04-memory-compiler/accepted-receipt-and-idempotency-contract.md`.
- **Governing Invariants**: `I-05`, `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`.
- **Calibration Rule**: Fencing token TTL and Storage CAS retry ceilings are tagged `[TO_VALIDATE]` (`I-22`).

## 2. `ProducerClassRegistrationContract` (Closing `OPEN-D-CLASS-01`)
1. **Closed-World Binding**:
   - Binds `producer_class_id`, `class_version`, `owning_module`, `authenticated_producer_identity_class` (derived from H/I auth context, never self-asserted), `allowed_source_kinds`, `scope_coverage`, and `d_registry_binding` (`d_registration_receipt_id`, `producer_registry_version`).
2. **Tri-State Lifecycle**:
   - `ACTIVE` (D `ENABLED`): normal admission; `DRAINING`: rejects new admissions while allowing in-flight items to reach terminal states; `DISABLED`: fail-closed rejection of all new admissions/leases without silently deleting existing barrier-tracked items (`I-13`/`I-20`).

## 3. `EventRefPreCanonicalAdmissionEnvelope`
1. **Pre-Canonical Admission**:
   - `admission_mode: EVENT_REF_ONLY_PRE_CANONICAL` permits `canonical_memory_refs: []`, but requires non-empty `source_event_refs[]`, `source_lineage_digest`, `admission_canonical_commit_cursor` (explicit `D_GENESIS_ZERO` when no prior commit exists; substituting `SourceEventCursor` is forbidden), and the 7-tuple `authenticated_idempotency_binding`.
2. **Mandatory Promotion Before Publication**:
   - Before dependency registration or publication, every derived artifact MUST backfill `lineage_promotion_links[]` with exact `canonical_memory_ref`, `canonical_memory_version_ref`, and `canonical_commit_cursor` (or explicitly declare `EVENT_ONLY_NO_CANONICAL_MEMORY`).

## 4. `FinalPublicationGateAndReceiptContract`
1. **Atomic Visibility Modes**:
   - **Mode A (`DIRECT_GATE_TX`)**: preferred when gate and storage share a single transactional domain.
   - **Mode B (`SINGLE_USE_FENCING_TOKEN_CAS`)**: sole legal cross-store equivalent (`PREPARE_HIDDEN` + single-use non-replayable token with `fencing_token_ttl [TO_VALIDATE]` + Storage atomic CAS with `cas_retry_limit [TO_VALIDATE]` verifying hidden state, `active_forget_fence_generation == verified_forget_fence_generation`, and unconsumed `token_nonce`).
   - Uncoordinated token-then-write is strictly forbidden (`ERR_CM19_UNCOORDINATED_VISIBILITY_WRITE`).
2. **`PublicationReceipt` Ownership & Namespace Isolation**:
   - **Owner D** solely owns the `PublicationReceipt` schema and issuance (`issuer_authority: OWNER_D`); Storage produces only an unforgeable `visibility_commit_proof`; Owner E consumes read-only and reconciles lost ACKs via read-only `ResolveProducerWork`.
   - `verified_forget_fence_generation`, `verified_permission_epoch`, `canonical_commit_cursor`, and `producer_registration_sequence` are strictly disjoint namespaces and MUST NEVER be compared across namespaces.

## 5. Fail-Closed Error Codes and Falsifiable Gates
- **Error Codes**: `ERR_CM19_PRODUCER_CLASS_UNREGISTERED`, `ERR_CM19_PRODUCER_CLASS_DRAINING_OR_DISABLED`, `ERR_CM19_EVENTREF_EMPTY_LINEAGE`, `ERR_CM19_PROMOTION_LINKAGE_MISSING`, `ERR_CM19_UNCOORDINATED_VISIBILITY_WRITE`, `ERR_CM19_FENCING_TOKEN_REPLAY_OR_STALE_FENCE`, `ERR_CM19_FORGED_PUBLICATION_RECEIPT`.
- **Gates**:
  - `GATE-CM19-03-01`: Unregistered/`DRAINING`/`DISABLED` `ProducerClass` new admissions 100% rejected; `DISABLED` never silently purges active barrier members.
  - `GATE-CM19-03-02`: `EventRef`-only admission with empty `source_event_refs` or `SourceEventCursor` instead of `D_GENESIS_ZERO` 100% rejected; 7-tuple idempotent retry reuses the same `producer_work_item_id`.
  - `GATE-CM19-03-03`: Unpromoted derivations lacking `EVENT_ONLY_NO_CANONICAL_MEMORY` 100% blocked at publication gate.
  - `GATE-CM19-03-04`: Chaos injection (`InstallForgetFence` between token issuance and Storage CAS) causes 100% CAS failure with item kept `PREPARE_HIDDEN` (zero ghost visibility).
  - `GATE-CM19-03-05`: Replayed `PublicationFencingToken` or E-forged `PublicationReceipt` without `OWNER_D` proof 100% rejected; lost-ACK read-only reconciliation converges cleanly.
  - `GATE-CM19-03-06`: Bilingual `docs/{en,zh-CN}/` mirror parity (`I-23`/`I-24`) and `[TO_VALIDATE]` TTL/retry bounds (`I-22`).
