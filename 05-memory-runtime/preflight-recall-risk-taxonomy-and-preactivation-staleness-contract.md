---
document_metadata:
  domain: "memory-runtime"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3603 (SR23-04 / DF-06): PreflightRecallRiskTaxonomyV1, AsyncPreactivationStalenessAndFenceContractV1, and PreflightTimeoutAndFailClosedDispositionV1"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3603 (SR23-04); runtime conformance remains OPEN/Unverified."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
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
    canonical_scope: "Preflight recall risk taxonomy (L0-L3), async preactivation fence/epoch staleness bounds, and L1/L2/L3 fail-closed disposition closing DF-06"
    canonical_scope_id: "memory-runtime/preflight-recall-risk-staleness"
    canonical_scope_keywords:
      - "preflight-recall"
      - "risk-taxonomy"
      - "preactivation-staleness"
      - "df-06"
      - "sr23-04"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/05-memory-runtime/preflight-recall-risk-taxonomy-and-preactivation-staleness-contract.md"
    zh-CN: "docs/zh-CN/05-memory-runtime/preflight-recall-risk-taxonomy-and-preactivation-staleness-contract.md"
  steward: "Owner F (Primary: Memory Runtime), Owner A, Owner C, Owner D, Owner G, Owner H, Owner I"
---

# Preflight Recall Risk Taxonomy and Async Preactivation Staleness Contract (`SR23-04` / `DF-06`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3603` / `SR23-04`, closing `DF-06` in `01-system-architecture/data-flows.md`)
> **Authority & Boundaries**: Resolves `DF-06` in `01-system-architecture/data-flows.md` (updated in sync with this contract), binds `CanonicalCommitCursor` identity and cross-partition comparison semantics strictly to `03-memory-brain/commit-cursor-semantics.md` (carrying forward §15 of `01-system-architecture/system-boundaries.md`), and complements `05-memory-runtime/activation-policy-engine.md`. Zero-overlap delegation: `SR21-04` (`#3517`) owns activation feature calibration and conflict co-activation; `SR17-04` (`#3413`) owns lexicographical decision algebra. Strictly binds to `I-06`, `I-13`, `I-20`, `I-22`, `I-23`, `I-24` without introducing any new invariant beyond `I-24`.

## 1. `PreflightRecallRiskTaxonomyV1` (`I-06`)

- **Four Risk Tiers**:
  - `RISK_L0_READONLY_LOW`: Read-only low-sensitivity operations; may consume fresh L0 async preactivation within staleness bounds.
  - `RISK_L1_MUTATION_REVERSIBLE`: Reversible mutations; bounded L1 staleness and strict sync budget; fail-closed on preflight failure.
  - `RISK_L2_CONFLICT_OR_SENSITIVE`: Conflict-bearing or sensitive operations; forbids async preactivation reuse and mandates synchronous preflight.
  - `RISK_L3_IRREVERSIBLE_EXTERNAL`: Irreversible or external side-effect actions; forbids async preactivation reuse and enforces strictest synchronous preflight and fail-closed block.
- **Capability Floor & No-Downgrade Rule**: An action's actual capability, sensitivity, and external side-effect scope determine its minimum risk tier (capability floor: irreversible/external side-effect -> `L3`; sensitive or conflict-bearing -> `L2`; reversible write-capable -> `L1`; strictly read-only low-sensitivity -> `L0`). Declared risk metadata MAY match or escalate above this floor, and MUST NOT downgrade an action below its capability floor; any downgrade attempt MUST be clamped upward or rejected fail-closed (`ERR_PREFLIGHT_UNDECLARED_RISK_CLASS`).
- **Undeclared Action Default & No-Skip Rule**: Undeclared actions MUST default to `RISK_L2_CONFLICT_OR_SENSITIVE`, and any undeclared write-capable action MUST escalate to `RISK_L3_IRREVERSIBLE_EXTERNAL`; any attempt to skip synchronous preflight for an undeclared or `L2`/`L3` action MUST be rejected fail-closed (`ERR_PREFLIGHT_UNDECLARED_RISK_CLASS`).
- **Mandatory `L2`/`L3` Explicit Recall & `I-06` Separation**: `RISK_L2` and `RISK_L3` mandate `require_explicit_recall: true` and `require_commit_cursor_proof: true`. Pending preflight verification MUST remain strictly separated from confirmed external execution (`I-06`): a passing preflight decision or `audit_receipt` MUST NOT assert or imply that the external action has executed or succeeded.

## 2. `AsyncPreactivationStalenessAndFenceContractV1` (`I-13`, `I-20`, `I-22`)

- **Composite Fence Tuple**: Every async preactivation package MUST bind `(forget_fence_gen, permission_epoch, commit_cursor, lease_token)` together with the package's `snapshot_ts` timestamp recorded when `commit_cursor` was observed, where `commit_cursor` MUST carry the complete authoritative `CanonicalCommitCursor` 5-tuple `(authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)` defined in `03-memory-brain/commit-cursor-semantics.md`.
- **Staleness & Propagation Bounds (`[TO_VALIDATE]`, `I-22`)**:
  - `l0_max_staleness_ms: 15000` `[TO_VALIDATE]` (elapsed age since `snapshot_ts`)
  - `l1_max_staleness_ms: 3000` `[TO_VALIDATE]` (elapsed age since `snapshot_ts`)
  - `invalidation_propagation_slo_ms <= 50` `[TO_VALIDATE]`
- **Fence & Epoch Override (Absolute Priority over TTL)**: `L2`/`L3` strictly forbid reusing async preactivation packages. Advancing `forget_fence_gen` (`I-20`) or `permission_epoch` (`I-13`) strictly overrides any remaining TTL, triggering immediate invalidation and `stale_set_rejection: true` to discard in-flight stale prefetch results:
  - `forget_fence_gen` advance -> immediate invalidation, `stale_set_rejection: true`, deterministic `ERR_PREFLIGHT_FENCE_STALE`.
  - `permission_epoch` advance -> immediate invalidation, `stale_set_rejection: true`, deterministic `ERR_PREFLIGHT_PERMISSION_EPOCH_MISMATCH`.
- **Atomic Linearization Point, Partition-Scoped `CanonicalCommitCursor` Domain & Full 4-Tuple Lease Verification**:
  - **Unit separation, partition-scoped monotonicity & cross-partition incomparability**: `commit_cursor` is a `CanonicalCommitCursor` 5-tuple `(authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)` (not a bare scalar and not a wall-clock duration), whereas `l0_max_staleness_ms` / `l1_max_staleness_ms` bound elapsed time since `snapshot_ts`. Per `03-memory-brain/commit-cursor-semantics.md` §1 and §10, `sequence` monotonicity and regression checks are defined strictly within the exact same `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` partition domain:
    - **Cross-partition / cross-authority / cross-epoch rejection**: Cursors with any differing `authority_identity`, `epoch_or_incarnation`, `tenant_id`, or `shard_id` are incomparable and MUST NOT be compared, sorted into a synthetic total order, or coerced to a scalar; any such comparison MUST fail closed with `CROSS_PARTITION_CURSOR_NOT_COMPARABLE` (zero allow-through and zero external side effects). Multi-partition preflight cuts MUST instead carry an immutable `snapshot_id`, complete participant partition/cursor set, and verifiable common-cut proof per `03-memory-brain/commit-cursor-semantics.md` §10, rejecting independently sampled or incomplete cursor sets fail-closed.
    - **Intra-partition regression & staleness**: Within the identical `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` domain, if the verified runtime `sequence` regresses below a package or caller proof cursor, emit `ERR_PREFLIGHT_CURSOR_REGRESSION` and block fail-closed; if elapsed age since `snapshot_ts` exceeds the tier staleness bound, the package is stale and MUST NOT be consumed.
  - **Full 4-tuple atomic check-and-consume (TOCTOU elimination)**: Pre-consumption re-validation and consumption authorization MUST execute at a single atomic linearization point (or equivalent versioned read-guard / fenced compare-and-consume protocol) validating the complete 4-tuple `(forget_fence_gen, permission_epoch, commit_cursor, lease_token)`—including all 5 identity components of `commit_cursor`—against current authoritative state. No concurrent `forget_fence_gen` advance, `permission_epoch` advance, or `lease_token` revocation may interleave between validation and consumption; racing in-flight prefetch responses MUST be discarded via `stale_set_rejection: true`.
  - **`lease_token` lifecycle**: Expired, revoked, or superseded `lease_token` packages MUST be rejected fail-closed at the atomic consumption guard; lease re-issuance MUST invalidate prior tokens and bind the latest `(forget_fence_gen, permission_epoch, commit_cursor)`.

## 3. `PreflightTimeoutAndFailClosedDispositionV1` & Error Codes

- **Sync Preflight Budgets (`[TO_VALIDATE]`, `I-22`)**: `L1=150ms`, `L2=300ms`, `L3=500ms`.
- **`L1` Fail-Closed Mutation Guard (Zero Implicit Fail-Open)**: `RISK_L1_MUTATION_REVERSIBLE` MUST NOT fail-open on sync preflight timeout, backend disconnect/unavailability, or fence/epoch/cursor validation failure; it MUST block the mutation fail-closed (emitting `ERR_PREFLIGHT_TIMEOUT_FAIL_CLOSED` or `ERR_PREFLIGHT_BACKEND_UNAVAILABLE` as applicable) with zero unverified mutation, allowing only explicit caller-initiated retry after recovery.
- **`L2`/`L3` Fail-Closed Disposition & Zero Side-Effect Guarantee**: Timeout, backend unavailability/disconnect, intra-partition cursor regression, cross-partition cursor incomparability (`CROSS_PARTITION_CURSOR_NOT_COMPARABLE`), fence/epoch mismatch, or unresolved conflict on `L2`/`L3` MUST enforce `HARD_FAIL_CLOSED_BLOCK` with zero allow-through and zero external side effects, and MUST emit an immutable `audit_receipt` containing `{decision, risk_class, verified_commit_cursor, forget_fence_gen, permission_epoch}` (where `verified_commit_cursor` preserves the full `CanonicalCommitCursor` 5-tuple or multi-partition snapshot handle). An `audit_receipt` records preflight disposition only and MUST NOT represent external execution success (`I-06`).
- **7 Explicit Error Codes (Deterministic Trigger Binding)**:
  - `ERR_PREFLIGHT_TIMEOUT_FAIL_CLOSED`: synchronous preflight exceeds tier budget (`L1` fail-closed block; `L2`/`L3` -> `HARD_FAIL_CLOSED_BLOCK`).
  - `ERR_PREFLIGHT_BACKEND_UNAVAILABLE`: memory/storage backend unreachable or disconnected during preflight (`L1` fail-closed block; `L2`/`L3` -> `HARD_FAIL_CLOSED_BLOCK`).
  - `ERR_PREFLIGHT_FENCE_STALE`: `forget_fence_gen` advanced relative to package/context (`I-20`).
  - `ERR_PREFLIGHT_PERMISSION_EPOCH_MISMATCH`: `permission_epoch` advanced or mismatched relative to package/context (`I-13`).
  - `ERR_PREFLIGHT_UNDECLARED_RISK_CLASS`: action lacks declared risk class, attempts a capability-floor downgrade, or attempts to skip mandatory preflight.
  - `ERR_PREFLIGHT_CONFLICT_UNRESOLVED`: unresolved memory conflict detected during `L2`/`L3` preflight (`HARD_FAIL_CLOSED_BLOCK`).
  - `ERR_PREFLIGHT_CURSOR_REGRESSION`: observed `commit_cursor.sequence` regressed relative to required cursor proof within the exact same `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` partition domain (`HARD_FAIL_CLOSED_BLOCK`; cross-partition/authority/epoch comparison MUST instead reject fail-closed with `CROSS_PARTITION_CURSOR_NOT_COMPARABLE` per `03-memory-brain/commit-cursor-semantics.md` §10).

## 4. Falsifiable Acceptance Gates (`GATE-SR23-04-01`..`06`)

- `GATE-SR23-04-01` (**Undeclared Action Escalation, No-Downgrade & No-Skip**): Undeclared action classification test verifies automatic escalation to `RISK_L2_CONFLICT_OR_SENSITIVE` (write-capable -> `RISK_L3_IRREVERSIBLE_EXTERNAL`), enforces capability-floor no-downgrade, enforces `require_explicit_recall: true` and `require_commit_cursor_proof: true` for `L2`/`L3`, and rejects any attempt to skip synchronous preflight.
- `GATE-SR23-04-02` (**`L1`/`L2`/`L3` Timeout & Disconnect Fail-Closed**): Inject storage timeout or backend disconnect on `L2`/`L3` (and `L1` mutation) actions; verify deterministic return of `ERR_PREFLIGHT_TIMEOUT_FAIL_CLOSED` or `ERR_PREFLIGHT_BACKEND_UNAVAILABLE`, `HARD_FAIL_CLOSED_BLOCK` for `L2`/`L3` (and zero fail-open for `L1`), zero allow-through, zero external side effects, and immutable `audit_receipt` emission.
- `GATE-SR23-04-03` (**`forget_fence_gen` TTL Override — `I-20`**): Advance `forget_fence_gen` while async preactivation TTL has not expired; verify immediate invalidation (within `invalidation_propagation_slo_ms <= 50 [TO_VALIDATE]`), atomic 4-tuple check-and-consume rejection with `stale_set_rejection: true` discarding in-flight stale prefetch results, and `ERR_PREFLIGHT_FENCE_STALE`.
- `GATE-SR23-04-04` (**`permission_epoch` TTL Override — `I-13`**): Advance `permission_epoch` while async preactivation TTL has not expired; verify immediate TTL override at the atomic consumption guard and deterministic return of `ERR_PREFLIGHT_PERMISSION_EPOCH_MISMATCH`.
- `GATE-SR23-04-05` (**`CanonicalCommitCursor` Domain & `audit_receipt` Separation — `I-06`**): Verify that `commit_cursor` validation enforces the full 5-tuple `(authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)` domain (rejecting cross-partition/authority/epoch comparison with `CROSS_PARTITION_CURSOR_NOT_COMPARABLE` and intra-partition regression with `ERR_PREFLIGHT_CURSOR_REGRESSION`), and verify that `audit_receipt` contains `{decision, risk_class, verified_commit_cursor, forget_fence_gen, permission_epoch}` and NEVER marks a passing preflight decision as external action execution success.
- `GATE-SR23-04-06` (**Bilingual Mirror Parity & `[TO_VALIDATE]` Compliance — `I-22`/`I-23`/`I-24`**): Verify 1:1 semantic parity and accurate `Source revision` blob pointers across `docs/en/` and `docs/zh-CN/` mirrors, and verify all unmeasured numeric thresholds carry `[TO_VALIDATE]`.
