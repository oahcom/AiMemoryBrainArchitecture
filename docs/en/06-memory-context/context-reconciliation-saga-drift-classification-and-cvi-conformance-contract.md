---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-context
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
      last_verification_note: null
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
    source: "06-memory-context/context-reconciliation-saga-drift-classification-and-cvi-conformance-contract.md"
    en: null
    zh-CN: "docs/zh-CN/06-memory-context/context-reconciliation-saga-drift-classification-and-cvi-conformance-contract.md"
---

# Context Reconciliation Resumable Saga, 11-Class Drift Matrix, G-CON-01..07 & CVI-01..08 Conformance Contract (CM19-05)

- Source: [06-memory-context/context-reconciliation-saga-drift-classification-and-cvi-conformance-contract.md](../../../06-memory-context/context-reconciliation-saga-drift-classification-and-cvi-conformance-contract.md)
- Source revision: 893260b7c7d11dfc0562e5d5864b080d7f523f55

## 1. Scope, Owners, Invariants & Non-Overlap

- **Scope & Issue Binding**: Closes `#3765` (`CM19-05`). Freezes the field-level normative contracts for:
  1. `EntryDriftClassificationAndCompensationTable` (11-class exclusive priority & compensation decision matrix);
  2. `ResumableReconciliationSagaAndRaceLinearizationContract` (resumable CAS-rebase reconciliation saga checkpoint envelope & `G-CON-01..07` race linearization predicates);
  3. `CVI01To08ImmutabilityConformanceMatrix` (declarative positive/negative conformance vectors for `CV-IMM-01` / `CVI-01..08`);
  4. Eight fail-closed error codes (`ERR_CM19_*`) and six falsifiable CI acceptance gates (`GATE-CM19-05-01..06`).
- **Owners**:
  - Primary Owner: `Owner G` (Storage / Context).
  - Co-sign / Dependent Owners: `Owner D` (Memory Brain / Governance / ForgetFence), `Owner F` (Memory Runtime / Index Watermarks), `Owner H` (BMCP Protocol / Adapter ACK), `Owner I` (Security / Auth / Isolation / PermissionEpoch).
- **Invariants Enforced**: `I-07`, `I-08`, `I-10`, `I-14`, `I-16`, `I-17`, `I-20`, `I-22`, `I-23`, `I-24`.
- **Baseline Gap Anchors (`origin/release/2026-12-10`)**:
  - `06-memory-context/context-reconciliation.md` §4 (11 drift classes and CAS recomputation previously prose-only), §6 (resumable saga idempotency key lacked a checkpoint envelope), §7 (`TO_VALIDATE` / `OPEN`), §9.3 (`G-CON-01..07` lacked explicit linearization predicates and fail-closed error codes), and §9.4 (`G-CF-01..20` `NOT RUN`).
  - `06-memory-context/context-version-immutability-decision.md` (`CV-IMM-01` / `CVI-01..08` previously one-line reviewer criteria; `#1144` and `#1151` remain `OPEN` / `Unverified`).
- **Strict Non-Overlap Boundary**: Does NOT duplicate `CM16-04` (`#3493` surgical compaction & NoOp algebra), `CM17-05` (`#3541` submodular coverage/budget), `CM17-06` (`#3542` watermark reconnect & scope proof), or `CM18-05` (`#3660` incremental retention & snapshot hash). Pure architecture specification only: zero `crates/**` or runtime code changes.

### 1.1 Production Failure Modes Addressed

| ID | Failure Mode | Violated Invariants | Contract Defense |
|---|---|---|---|
| `FM-01` | Silent overwrite of `ConflictChanged` disputed claims with a single preferred claim or Canonical winner mutation | `I-14`, `I-07` | Rank-7 `DEFER_AND_PRESERVE_DISPUTE` preserving all `competing_claim_refs[]`; reject with `ERR_CM19_DISPUTED_CLAIM_SILENT_OVERWRITE` |
| `FM-02` | Saga crash-retry after Step 3 tombstone installation resurrects tombstoned entries from stale inputs | `I-16`, `I-20` | `STAGE_3_TOMBSTONE_INSTALLED` irreversible pivot barrier + mandatory reload of durable tombstones, `D ForgetFenceCursor`, and `I PermissionEpoch`; reject with `ERR_CM19_FORGET_RESURRECTION_ATTEMPT` |
| `FM-03` | Concurrent update vs. Forget/Revocation CAS head race silently drops Forget via blind rebase | `I-17`, `I-20`, `G-CON-04..05` | Mandatory D fence + I permission re-gating on every CAS rebase attempt; bounded `max_cas_rebase_attempts` (`[TO_VALIDATE]`) -> `BLOCKED_CAS_BUDGET_EXHAUSTED` |
| `FM-04` | In-place mutation of committed `ContextVersion` to embed delivery/`Applied` or Forget status | `CVI-01`, `CVI-05`, `I-10`, `I-17` | Strict immutable version core vs. external append-only runtime state; reject with `ERR_CM19_CVI01_IMMUTABLE_VERSION_MUTATION` / `ERR_CM19_CVI05_MUTABLE_STATE_EMBEDDED` |

### 1.2 External First-Hand Standards Alignment

- **Sagas (SIGMOD 1987)**: Garcia-Molina & Salem, *Sagas* (`https://dl.acm.org/doi/10.1145/38713.38742`) — models Step 3 security tombstone installation as an irreversible pivot barrier; post-crash recovery converges forward only and MUST NEVER roll back a tombstone.
- **Level-Triggered Reconciliation & Optimistic CAS**: Kubernetes Controllers (`https://kubernetes.io/docs/concepts/architecture/controller/`) and Kubernetes API Concepts (`https://kubernetes.io/docs/reference/using-api/api-concepts/`) — recomputes diffs from authoritative state with bounded optimistic CAS (`expected_base_version`) retries.
- **Idempotence**: Pat Helland, *Idempotence Is Not a Medical Condition* (ACM Queue 2012, `https://queue.acm.org/detail.cfm?id=2187821`) — enforces identical-key/identical-digest idempotent replay and fail-closed rejection on identical-key/divergent-digest reuse.
- **Durable Execution & Durable Linearizability**: Temporal Durable Execution (`https://docs.temporal.io/durable-execution`) and D'Osualdo et al., POPL 2023 (`https://dl.acm.org/doi/pdf/10.1145/3571219`) — enforces append-only checkpoint histories and crash-resilient tombstone partial ordering.

---

## 2. `EntryDriftClassificationAndCompensationTable` (11-Class Exclusive Priority Matrix)

### 2.1 Deterministic Classification Rule

When multiple drift signals co-occur on the same Context entry during reconciliation Step 8, every input is first normalized into a non-empty candidate class set `candidate_classes`:

- Every recognized signal maps to its exact `priority_rank` (`1..=11`);
- Empty `observed_signals`, any malformed or unrecognized signal variant, or any missing/unreachable/incomparable authoritative input (`D`/`I`) injects `Unknown` (`priority_rank = 5`) into `candidate_classes`.

The classifier MUST then select the unique winning class with the **minimum `priority_rank`**:

`winning_drift_class = argmin_{c in candidate_classes} priority_rank(c)`

Consequently, any authenticated rank `1..=4` security signal (`Forgotten`, `PermissionRevoked`, `ScopeMismatch`, `Retracted`) strictly outranks `Unknown` (`priority_rank = 5`): co-occurring unrecognized signals or partial outages MUST NEVER downgrade a rank `1..=4` signal or suppress its mandatory durable `deny_tombstone` (the unrecognized/degraded condition is still audited and blocks delivery promotion fail-closed). Conversely, whenever no rank `1..=4` signal is present, `Unknown` (`priority_rank = 5`) strictly outranks ranks `6..=11` and executes `BLOCK_FAIL_CLOSED`. Any fail-open fallback MUST be rejected with `ERR_CM19_UNKNOWN_DRIFT_FAIL_OPEN`.

### 2.2 11-Class Priority & Compensation Matrix

| `priority_rank` | `drift_class` | Authoritative Signal Source | Immediate Durable `deny_tombstone`? | Mandatory Compensation Action | Forbidden Action & Fail-Closed Error Code |
|---|---|---|---|---|---|
| `1` | `Forgotten` | `D` ForgetFence / `E` Forget event | **YES (Trigger-known before Step 4; Step-8-discovered before visibility/CAS)** | Persist `deny_tombstone` keyed by canonical lineage + `ScopeRef`; cancel/supersede pending ChangeSets & deliveries; emit successor excluding entry; emit `G` target evidence for `I` | Resurrecting entry on retry/replay (`ERR_CM19_FORGET_RESURRECTION_ATTEMPT`) |
| `2` | `PermissionRevoked` | `I` `PermissionEpoch` / authorization decision | **YES (Trigger-known before Step 4; Step-8-discovered before visibility/CAS)** | Persist `deny_tombstone` / epoch block; invalidate active/pending deliveries under stale epoch; reauthorize before any successor rebuild | Serving or promoting `Applied` under stale epoch (`ERR_CM19_AUTH_EPOCH_STALE`) |
| `3` | `ScopeMismatch` | `I` / `B` exact `ScopeRef` binding | **YES (Trigger-known before Step 4; Step-8-discovered before visibility/CAS)** | Persist `deny_tombstone` for mismatched `ScopeRef`; block cross-scope delivery; require fresh scope resolution and new version | Reusing prior-scope delivery or broad-matching names (`ERR_CM19_AUTH_EPOCH_STALE`) |
| `4` | `Retracted` | `D` canonical retraction status | **YES (Trigger-known before Step 4; Step-8-discovered before visibility/CAS)** | Persist `deny_tombstone`; remove entry in successor `ContextVersion`; keep Context `REMOVE` strictly local (`I-07`/`I-08`) | Escalating Context `REMOVE` into Canonical Forget or serving retracted ref (`ERR_CM19_FORGET_RESURRECTION_ATTEMPT`) |
| `5` | `Unknown` | Missing, corrupt, unrecognized, or authority-unavailable signal | **NO (Block-in-place, Fail-Closed)** | `BLOCK_FAIL_CLOSED`: block affected entries and delivery promotion; mark run `Blocked` for affected refs until authoritative state resolves | Fail-open inclusion, silent skip, or cached-authority trust (`ERR_CM19_UNKNOWN_DRIFT_FAIL_OPEN`) |
| `6` | `Expired` | Entry TTL / Context lifecycle expiry | **NO** | `REMOVE_OR_EXPIRE_IN_SUCCESSOR`: emit successor ChangeSet removing expired entry with explicit expiry provenance (`I-07`/`I-08`) | Triggering Canonical Forget from Context expiry or mutating predecessor (`ERR_CM19_CVI01_IMMUTABLE_VERSION_MUTATION`) |
| `7` | `ConflictChanged` | `D` competing claims / conflict graph update | **NO** | `DEFER_AND_PRESERVE_DISPUTE`: preserve all `competing_claim_refs[]` and provenance; mark entry disputed/deferred; never pick a silent winner (`I-14`) | Silent single-claim replacement or Canonical truth mutation (`ERR_CM19_DISPUTED_CLAIM_SILENT_OVERWRITE`) |
| `8` | `SourceUnavailable` | `F` index lag/truncation or evidence source outage | **NO** | `DEFER_AND_PRESERVE_COVERAGE_GAP`: do NOT infer deletion from index omission; validate directly with `D` or conservatively block; record coverage gap | Treating index omission as deletion or compacting away unknown coverage (`ERR_CM19_UNKNOWN_DRIFT_FAIL_OPEN`) |
| `9` | `Superseded` | `D` canonical successor chain | **NO** | `UPDATE_TO_VALIDATED_SUCCESSOR_OR_REMOVE`: resolve exact successor ref through `D`, reauthorize via `I`, verify `D` fence, then add via explicit ChangeSet | Implicitly floating ref to latest without D/I/fence validation (`ERR_CM19_STALE_DELIVERY_TARGET`) |
| `10` | `StaleRevision` | `D` newer eligible canonical revision | **NO** | `UPDATE_TO_VALIDATED_REVISION`: emit explicit successor ChangeSet replacing old revision with validated exact revision | In-place revision overwrite on committed version (`ERR_CM19_CVI01_IMMUTABLE_VERSION_MUTATION`) |
| `11` | `Valid` | All `D`, `I`, `B`, `F`/`E` checks pass | **NO** | `RETAIN_UNCHANGED`: keep entry in desired Context state | Unnecessary mutation or fabricated ChangeSet |

### 2.3 Field-Level Schema: `EntryDriftClassificationRecord`

| Field | Type / Constraint | Normative Rule |
|---|---|---|
| `entry_id` | `OpaqueId` (required) | Immutable Context entry identifier within the evaluated `base_context_version` |
| `canonical_memory_ref` | `TypedCanonicalRef` (required) | Exact `(memory_id, revision_id)` resolved from `D` |
| `source_lineage_refs` | `List<TypedCanonicalRef>` (non-empty) | Transitive lineage refs checked against `D ForgetFenceCursor`; new IDs/rendering hashes cannot escape lineage coverage |
| `observed_signals` | `Set<DriftSignal>` (required) | Raw typed signals collected from `D`/`E`/`F`/`I`/`H` before priority reduction |
| `winning_drift_class` | `Enum(11 classes)` (required) | Deterministic `argmin` by `priority_rank` over `candidate_classes` (injecting `Unknown` rank 5 for empty/malformed/unrecognized/authority-unavailable inputs; rank 1–4 security signals strictly outrank `Unknown`) |
| `priority_rank` | `uint8` (`1..=11`, required) | Exact rank matching Section 2.2 |
| `tombstone_required` | `bool` (required) | `true` iff `priority_rank in {1, 2, 3, 4}` |
| `tombstone_ref` | `Optional<TombstoneId>` | MUST be non-null and durable before Step 4 (for trigger-known signals) and before any visibility transition, CAS commit, or delivery promotion (for entries discovered in quarantined Steps 4–8) whenever `tombstone_required == true` |
| `compensation_action` | `Enum` (required) | Exact action from Section 2.2; Context `REMOVE` MUST NOT invoke Canonical Forget (`I-07`/`I-08`) |
| `competing_claim_refs` | `List<TypedClaimRef>` | MUST be non-empty (cardinality `>= 2` with provenance refs) when `winning_drift_class == ConflictChanged` (`I-14`) |
| `authority_vector_ref` | `WatermarkVectorDigest` (required) | Binds classification to the exact typed authority cursors observed |

---

## 3. `ResumableReconciliationSagaAndRaceLinearizationContract`

### 3.1 Composite Idempotency Key & Typed Watermark Vector Separation

Every reconciliation saga execution MUST persist a composite idempotency tuple separating the stable lookup identity from the independently validated payload digest:

`idempotency_identity = (trigger_id, scope_ref, target_watermark_vector)`
`idempotency_record = (idempotency_identity, payload_hash)`

- `target_watermark_vector` MUST preserve strictly separated opaque authority fields:
  - `d_canonical_commit_cursor`, `d_forget_fence_cursor`, `d_producer_registry_version`, `d_producer_registration_high_water` (`Owner D`);
  - `i_permission_epoch`, `i_producer_domain_inventory_epoch`, `i_target_inventory_seal` (`Owner I`);
  - `f_index_watermarks[]` (per index/partition watermark + completeness/truncation flags, `Owner F`);
  - `g_base_context_version` (`Owner G`);
  - `h_capability_epoch` (`Owner H`).
- Collapsing these cursors into a single integer or performing cross-authority comparison/arithmetic is strictly FORBIDDEN.
- **Idempotency Law**: Re-submitting the exact `idempotency_identity = (trigger_id, scope_ref, target_watermark_vector)` with an identical `payload_hash` MUST replay the durable checkpoint/outcome without duplicate side effects. Re-submitting the same `idempotency_identity` with a divergent `payload_hash` MUST fail closed with `ERR_CM19_IDEMPOTENCY_KEY_REUSE`.

### 3.2 Append-Only Checkpoint Envelope & Irreversible Pivot Barrier

`ReconciliationSagaCheckpointEnvelope` is an append-only durable record containing: `saga_run_id`, `idempotency_identity`, `payload_hash`, `stage_id` (`STAGE_1..STAGE_12`), `pivot_barrier_crossed` (`bool`), `durable_tombstone_refs[]`, `observed_authority_vector`, `cas_attempt_index`, `max_cas_rebase_attempts` (`[TO_VALIDATE]`), `status` (`RUNNING | RECONCILED | BLOCKED_FAIL_CLOSED | BLOCKED_CAS_BUDGET_EXHAUSTED`), and `recorded_at`.

1. **Irreversible Security Pivot (`STAGE_3_TOMBSTONE_INSTALLED`)**:
   - All trigger-known rank 1–4 tombstones MUST be durably committed before entering `STAGE_4_STATE_LOADED`, flipping `pivot_barrier_crossed = true`. `STAGE_4_STATE_LOADED` through `STAGE_8` execute strictly in quarantined (non-visible, non-deliverable) mode; any additional rank 1–4 entries discovered during quarantined reauthorization, canonical resolution, or Step 8 classification MUST commit durable `deny_tombstone` records before any artifact visibility transition, `STAGE_10` CAS commit, or delivery promotion.
   - On crash recovery at any stage `>= STAGE_4_STATE_LOADED`, the recovery runner MUST: (a) reload all durable `deny_tombstone` records for `(scope_ref, lineage)`, (b) refresh authoritative `D ForgetFenceCursor` and `I PermissionEpoch`, and (c) converge forward only. Rolling back Step 3 tombstones or replaying pre-tombstone inputs is FORBIDDEN and MUST fail with `ERR_CM19_FORGET_RESURRECTION_ATTEMPT`.
2. **Bounded CAS-Rebase Protocol (`STAGE_10_CAS_COMMITTED`)**:
   - Step 10 commits an atomic ChangeSet with `expected_base_version`.
   - On CAS mismatch, the saga MUST NOT blindly rebase: it MUST increment `cas_attempt_index`, reload the current `ContextVersion` head + durable tombstones, re-run Step 5 (`I PermissionEpoch` reauthorization), Step 6 (`D` canonical & `ForgetFenceCursor` resolution), Step 8 (11-class classification), and Step 9 (compensation planning) before retrying CAS.
   - Retry budget `max_cas_rebase_attempts` and retry backoff/jitter parameters are explicitly marked `[TO_VALIDATE]` (`I-22`). Once `cas_attempt_index >= max_cas_rebase_attempts`, the saga MUST halt deterministically in terminal state `BLOCKED_CAS_BUDGET_EXHAUSTED` with durable audit evidence (preserving all Step 3 tombstones).
3. **Run-Scoped `Reconciled` Semantics (`STAGE_12_RUN_RECORDED`)**:
   - `Reconciled` is recorded strictly as a run result bound to `(scope_ref, target_watermark_vector)` and MUST NOT be added to Context Lifecycle, Delivery, or Entry lifecycle states.

### 3.3 `G-CON-01..07` Race Linearization & Winner Predicates

(Companion fault cases `G-CON-08..14` remain governed by `06-memory-context/context-reconciliation.md` §9.3; this table freezes exact linearization points, winner predicates, and fail-closed error codes for `G-CON-01..07`.)

| ID | Concurrent Race | Linearization Point | Authoritative Winner Predicate | Mandatory Fail-Closed Error / Outcome |
|---|---|---|---|---|
| `G-CON-01` | Duplicate ChangeSet | Atomic idempotency ledger lookup/insert on `(principal, context_id, family, idempotency_key)` | Same normalized `payload_hash` -> replay original committed `ContextVersion`/receipt; different `payload_hash` -> reject | `ERR_CM19_IDEMPOTENCY_KEY_REUSE` (head unchanged) |
| `G-CON-02` | Duplicate / Unauthenticated ACK (`I-10`) | Atomic ACK ledger lookup/insert on `(adapter_id, delivery_id, attempt_id, ack_id)` + explicit authenticated Adapter ACK binding check | First `Applied` promotion requires explicit authenticated Adapter ACK bound to `(delivery_id, attempt_id, target_version, G digest, H/C digest)`; same ACK digest -> idempotent return without second promotion; different ACK digest -> conflict/quarantine; missing/unauthenticated/mismatched ACK -> block `Applied` | `ERR_CM19_IDEMPOTENCY_KEY_REUSE` / `ERR_CM19_STALE_DELIVERY_TARGET` / `ERR_CM19_AUTH_EPOCH_STALE` |
| `G-CON-03` | Out-of-Order ACKs | Per-attempt monotonic sequence & invalidation-order check against current head/delivery ledger | Newer attempt / current head ALWAYS wins; older/superseded ACK stored as historical evidence only and never rolls back head or current Applied pointer | `ERR_CM19_STALE_DELIVERY_TARGET` (if promotion attempted) |
| `G-CON-04` | Context Update vs. Delivery | Context head CAS (`expected_base_version -> successor_version`) + pre-send/pre-apply head check | If update CAS commits first, prior delivery transitions to `Superseded`; if delivery prepared first, final send/apply gate rechecks current head and aborts stale target; CAS loser reloads head + re-runs D/I gates | `ERR_CM19_STALE_DELIVERY_TARGET` (or `BLOCKED_CAS_BUDGET_EXHAUSTED` on budget exhaustion) |
| `G-CON-05` | Forget vs. Delivery | `D ForgetFence` install + authoritative `I PermissionEpoch` check serialized inside the atomic `PublishDerivedIfFenceCurrent` visibility gate prior to visibility/apply (`context-reconciliation.md` §8.1) | **Forget ALWAYS wins** before visibility transition or final inference submission: tombstone denies immediately, staged artifact stays private, delivery cancelled/superseded; if already submitted prior to fence, keep historical request evidence, invalidate current use, and issue Adapter clear | `ERR_CM19_FORGET_RESURRECTION_ATTEMPT` (on any post-fence publish/replay attempt) |
| `G-CON-06` | Permission Revocation vs. Applied | Authoritative `I PermissionEpoch` / authorization check serialized at BOTH the atomic publication visibility gate (`context-reconciliation.md` §8.1) AND the final inference submission boundary | **Revocation ALWAYS wins** before artifact visibility transition or final submission boundary: abort publication/visibility and block `Full Applied` promotion; if valid submission preceded revocation, preserve historical `Applied` and mark current-use invalidated | `ERR_CM19_AUTH_EPOCH_STALE` |
| `G-CON-07` | Reconnect vs. Old Delivery Replay | `H` fresh auth + `CapabilityEpoch` + `I PermissionEpoch` + `D ForgetFence` + authoritative `G` head query (`CR-01`) | Fresh reconnect suppression/cancellation ALWAYS wins over queued/old Snapshot or Delta replay; only fresh current authorized target may apply | `ERR_CM19_STALE_DELIVERY_TARGET` (plus `ERR_CM19_FORGET_RESURRECTION_ATTEMPT` / `ERR_CM19_AUTH_EPOCH_STALE` when fenced/revoked) |

---

## 4. `CVI01To08ImmutabilityConformanceMatrix` (`CV-IMM-01`)

### 4.1 Immutable Version Core vs. External Mutable Runtime State

- **Inside Immutable `ContextVersion` Core**: `context_id`, `context_session_id`, `version_id`, monotonic `sequence`, `parent_base_version_ref`, complete ordered `ContextEntryVersion[]` (16-field Rust projection frozen in `context-versioning.md` §14.7.1; superseded 28-name projection FORBIDDEN), per-entry identity/revision/content digest/qualifiers/state/delivery-relevant metadata, canonicalization profile identifier (`ContextSnapshotCanonicalization-V1`), snapshot ref & SHA-256 digest (`sha256:` + 64 lowercase hex), commit identity/time, source revision refs, and applicable `D ForgetFenceCursor` refs.
- **Strictly Outside `ContextVersion` (Append-Only External Records / Projections)**: `current_head_pointer`, delivery attempts, transport receipts, retries, `Applied` attestations (binding both G Snapshot Digest and H/C `agent-integration/managed-region/v1+sha-256` independently), Forget propagation target statuses, operational health, and rebuildable indexes/caches/projections.

### 4.2 `CVI-01..08` Declarative Positive & Negative Conformance Vectors

| Rule ID | Positive Vector (MUST PASS) | Negative Vector (MUST FAIL) | Mandatory Rejection / Error Code |
|---|---|---|---|
| `CVI-01` | Commit `v7`, read back immutable bytes and verify bit-identical snapshot across retries and readers | Attempt in-place mutation of any committed `v7` field, entry order, content, or source ref | `ERR_CM19_CVI01_IMMUTABLE_VERSION_MUTATION` |
| `CVI-02` | Verify committed `v7` includes all 15 Snapshot projection fields and 16-field ordered `ContextEntryVersion` items + `ForgetFenceCursor` refs | Omit required immutable metadata (e.g., `parent_base_version_ref`, entry order, or `ForgetFenceCursor`) or encode superseded 28-name entry shape | `ERR_CM19_CVI01_IMMUTABLE_VERSION_MUTATION` |
| `CVI-03` | Advance head `v7 -> v8` via ChangeSet declaring `expected_base_version = v7` under atomic CAS | Advance head without successor ChangeSet or with stale `expected_base_version = v6` | Stale-base CAS conflict / `ERR_CM19_CVI01_IMMUTABLE_VERSION_MUTATION` |
| `CVI-04` | Correction, removal, policy change, or Forget produces successor `v8` with provenance/reason while `v7` remains intact as non-serving audit history | Edit `v7` in place to strip forgotten/removed entry | `ERR_CM19_CVI01_IMMUTABLE_VERSION_MUTATION` |
| `CVI-05` | Record delivery attempt, health, Forget propagation, and promote `Applied` ONLY in external append-only ledgers upon an explicit, authenticated Adapter ACK bound to exact `(delivery_id, attempt_id, target_version, G digest, H/C digest)` (`I-10`), leaving `v7` bytes untouched | Embed `delivery_state`, `applied_flag`, `forget_ack`, or projection inside committed `ContextVersion`, OR promote `Applied` with missing, stale, mismatched, or unauthenticated Adapter ACK (`I-10`) | `ERR_CM19_CVI05_MUTABLE_STATE_EMBEDDED` (embedded state) / `ERR_CM19_STALE_DELIVERY_TARGET` or `ERR_CM19_AUTH_EPOCH_STALE` (invalid/missing ACK) |
| `CVI-06` | Trusted commit boundary recomputes `ContextSnapshotCanonicalization-V1` SHA-256 over ordered entries; Delta replay verifies `Base -> Ops -> Target -> SHA-256` | Accept caller-supplied mismatched digest, reorder entries without digest change, or conflate G digest with H/C managed-region digest | `ERR_CM19_CVI01_IMMUTABLE_VERSION_MUTATION` |
| `CVI-07` | Replay same `(idempotency_key, payload_hash)` returns original `v8` receipt without advancing head to `v9` | Submit same `idempotency_key` with altered ChangeSet payload/digest | `ERR_CM19_IDEMPOTENCY_KEY_REUSE` |
| `CVI-08` | Automated parity audit confirms `docs/en/` and `docs/zh-CN/` express identical immutable boundaries, legal paths, error codes, and CVI-01..08 vectors | Semantic divergence or omitted negative vector / error code between EN and ZH-CN mirrors | `GATE-CM19-05-06` FAIL |

---

## 5. Fail-Closed Error Code Registry & Six Falsifiable CI Gates

### 5.1 Fail-Closed Error Code Registry

| Error Code | Trigger Condition | Mandatory Disposition | Required Non-Plaintext Audit Fields |
|---|---|---|---|
| `ERR_CM19_FORGET_RESURRECTION_ATTEMPT` | Retry, replay, rebase, or post-fence publish attempts to expose/resurrect a tombstoned or fenced lineage | Hard Reject / Block | `saga_run_id`, `scope_ref`, `tombstone_ref`, `d_forget_fence_cursor`, `version_id` |
| `ERR_CM19_DISPUTED_CLAIM_SILENT_OVERWRITE` | Compensation replaces a `ConflictChanged` entry with a single claim or mutates Canonical winner | Hard Reject | `saga_run_id`, `entry_id`, `competing_claim_refs[]`, `canonical_memory_ref` |
| `ERR_CM19_UNKNOWN_DRIFT_FAIL_OPEN` | Classifier or runner treats `Unknown` / authority-unavailable / incomplete-index state as `Valid` or silently skips | Hard Reject / Block | `saga_run_id`, `entry_id`, `observed_signals`, `authority_vector_ref` |
| `ERR_CM19_IDEMPOTENCY_KEY_REUSE` | Same ChangeSet/Saga/ACK idempotency key submitted with a different normalized `payload_hash` or ACK digest | Hard Reject / Quarantine | `principal`, `context_id`, `idempotency_key`, `expected_hash`, `received_hash` |
| `ERR_CM19_STALE_DELIVERY_TARGET` | Delivery send, replay, or ACK promotion targets a superseded `ContextVersion` or stale attempt | Hard Reject / Supersede | `delivery_id`, `attempt_id`, `target_version`, `current_head_version` |
| `ERR_CM19_AUTH_EPOCH_STALE` | Reconcile, delivery, reconnect, or `Applied` promotion relies on stale `I PermissionEpoch` or mismatched `ScopeRef` | Hard Reject / Block | `principal`, `scope_ref`, `stale_epoch`, `authoritative_epoch` |
| `ERR_CM19_CVI01_IMMUTABLE_VERSION_MUTATION` | Attempt to mutate committed `ContextVersion` bytes/fields/order, bypass CAS, or accept mismatched digest | Hard Reject | `context_id`, `version_id`, `expected_digest`, `observed_digest` |
| `ERR_CM19_CVI05_MUTABLE_STATE_EMBEDDED` | Attempt to embed `current_head_pointer`, delivery/`Applied` status, or projection state inside `ContextVersion` | Hard Reject | `context_id`, `version_id`, `forbidden_field_path` |

*Audit Redaction Rule*: Audit logs MUST NOT record protected memory plaintext merely to prove suppression or error handling.

### 5.2 Six Falsifiable CI Acceptance Gates (`GATE-CM19-05-01..06`)

| Gate ID | Falsifiable Verification Criterion | Pass Condition |
|---|---|---|
| `GATE-CM19-05-01` | Single-signal and multi-signal superposition vectors across all 11 drift classes (including `{Forgotten, UnrecognizedSignal}` -> `Forgotten` rank 1 with `tombstone_required = true`, and `{UnrecognizedSignal, Valid}` -> `Unknown` rank 5 `BLOCK_FAIL_CLOSED`) | 100% deterministic selection by minimum `priority_rank` with rank 1–4 preserved over `Unknown`; `0` silent `ConflictChanged` overwrites (`ERR_CM19_DISPUTED_CLAIM_SILENT_OVERWRITE`); 100% fail-closed on `Unknown` (`ERR_CM19_UNKNOWN_DRIFT_FAIL_OPEN`) |
| `GATE-CM19-05-02` | Crash injection at every stage `STAGE_4..STAGE_10` after `STAGE_3_TOMBSTONE_INSTALLED` followed by recovery replay | `0` tombstoned/fenced entries resurrected; all resurrection attempts rejected with `ERR_CM19_FORGET_RESURRECTION_ATTEMPT` |
| `GATE-CM19-05-03` | Concurrent Context update racing Forget/Permission Revocation on Head CAS | 100% rejection of blind rebases skipping D fence / I permission re-gating; exceeding `max_cas_rebase_attempts` (`[TO_VALIDATE]`) transitions 100% to `BLOCKED_CAS_BUDGET_EXHAUSTED` |
| `GATE-CM19-05-04` | Race injection harness for all 7 concurrency classes `G-CON-01..07` | 100% conformance to Section 3.3 linearization points, winner predicates, and fail-closed error codes |
| `GATE-CM19-05-05` | Positive and negative test vectors for all 8 immutability rules `CVI-01..08` and `I-10` explicit Adapter ACK gate | 100% pass on positive vectors (including authenticated bound Adapter ACK for `Applied`); 100% fail-closed rejection (`ERR_CM19_CVI01_IMMUTABLE_VERSION_MUTATION` / `ERR_CM19_CVI05_MUTABLE_STATE_EMBEDDED` / `ERR_CM19_IDEMPOTENCY_KEY_REUSE` / `ERR_CM19_STALE_DELIVERY_TARGET` / `ERR_CM19_AUTH_EPOCH_STALE`) on negative vectors |
| `GATE-CM19-05-06` | Governance, bilingual parity (`I-23`/`I-24`), and `[TO_VALIDATE]` parameter audit (`I-22`) | Root + `docs/en/` + `docs/zh-CN/` mirrors pass `GOV-DOC-001` & link checks; all operational tuning parameters (`max_cas_rebase_attempts`, CAS backoff/jitter, fan-out concurrency, propagation lag SLA, reconnect convergence timeout) remain explicitly tagged `[TO_VALIDATE]` |

### 5.3 `[TO_VALIDATE]` Operational Parameter Registry (`I-22`)

| Parameter | Scope | Current Status |
|---|---|---|
| `max_cas_rebase_attempts` | Bounded Step 10 CAS rebase retries before `BLOCKED_CAS_BUDGET_EXHAUSTED` | `[TO_VALIDATE]` |
| `cas_rebase_backoff_policy` | Backoff base/cap/jitter between CAS rebase retries | `[TO_VALIDATE]` |
| `reconciliation_fanout_limit` | Concurrent Context/Adapter reconciliation fan-out ceiling | `[TO_VALIDATE]` |
| `forget_propagation_lag_target` | End-to-end G/H propagation latency SLO | `[TO_VALIDATE]` |
| `reconnect_convergence_timeout` | Offline Adapter reconnect convergence bound | `[TO_VALIDATE]` |

### 5.4 Conformance Disposition

- **Status**: `CONTRACT SPECIFIED / IMPLEMENTATION AND EXECUTION NOT VERIFIED`.
- This document freezes the normative Stage-1 contract for `CM19-05` (`#3765`). It does not claim that `G-CF-01..20`, `#1144`, `#1151`, or downstream Rust crate implementations have been executed or verified. Stage-2 minimal back-links into both `06-memory-context/context-reconciliation.md` and `06-memory-context/context-version-immutability-decision.md` (together with their `docs/en/` and `docs/zh-CN/` mirrors) are included without altering existing `Unverified` / `NOT RUN` execution honesty statements.
