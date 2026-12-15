---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: decision-record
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
      last_verification_note: "Candidate Layer-11 contract; Owner A-I ratification is not recorded."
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
    canonical_scope: "English content authority for the candidate Layer-11 observability, SLO, and migration contract; governance status remains Draft."
    canonical_scope_id: null
    canonical_scope_keywords:
      - layer-11
      - observability
      - slo-degradation
      - phase-2-migration
      - rollback-boundary
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: "docs/en/13-engineering-decisions/layer-11-observability-slo-and-migration-contract.md"
    zh-CN: "docs/zh-CN/13-engineering-decisions/layer-11-observability-slo-and-migration-contract.md"
---

# Layer-11 Candidate Contract: Observability, SLO, Degradation, and Migration

- **Issue**: #3111 · **Status**: Draft / Non-Canonical / Informative.
- **Content authority**: This English file is the sole content authority for this candidate contract. The Chinese file is its structurally equivalent translation, not a second specification.
- **Governance boundary**: Owner A coordinates readiness; domain decisions remain with Owners B–I under `01-system-architecture/system-boundaries.md` §§16.3–16.4. No ratification or runtime implementation is claimed.

## 1. Scope and governing sources

This contract closes the Layer-11 observability and evolution gap across `04 → 03/10 → 05 → 06 → 07/08` and the Phase-2 model in `02-domain-model/phase-2-domain-extension.md`. Existing budgets `B1–B5` and failure conditions `FC-01..FC-07` remain owned by `01-system-architecture/system-boundaries.md` §16; this file defines their telemetry, alert, and migration consequences. The contract remains hosted in `13-engineering-decisions/`; promoting it to a dedicated Layer-11 root requires a separate authorized governance change.

## 2. Observability and security invariants

### 2.1 Correlation and cursor stages

Every event, span, and audit record MUST carry `trace_id`, `operation_id`, `layer_id`, `tenant_id`, `scope_id`, `permission_epoch`, `schema_user_version`, and `cursor_stage`. `layer_id` is one of `04|03|10|05|06|07|08|09`.

- Before Owner D's canonical commit, records MUST use `PRE_CANONICAL` and a null `canonical_commit_cursor`; correlate by `trace_id` and `operation_id`. Fabricated cursors are forbidden, and compliant pre-canonical events MUST NOT be marked `UNCORRELATED_VIOLATION`.
- At and after canonical commit, records MUST use `POST_CANONICAL`, the exact non-null Owner D-issued `canonical_commit_cursor`, and `forget_fence_epoch`. A stage mismatch MUST be marked `UNCORRELATED_VIOLATION` and excluded from conformance evidence.

### 2.2 Audit durability and redaction

Security audit entries for `ForgetFence`, `PermissionEpoch`, `RESTORE_FENCED`, and authorization denials MUST be tamper-evidently persisted with monotonic sequence before external success. If the sink is unavailable, storage is read-only, or hash-chain verification fails, affected writes, forget, restore, and permission changes MUST fail closed; audit loss MUST NOT be silently tolerated.

Logs, metrics, traces, and errors MUST NOT expose forgotten plaintext, content excerpts, vector/token features, credentials, capability tokens, signing keys, unauthorized partial-scope data, or cross-tenant payloads. Metric labels MUST have bounded cardinality and MUST NOT contain free-form text or user content; only salted one-way hashes or opaque tombstone IDs may represent protected subjects.

## 3. SLO budgets and fail-closed degradation

### 3.1 Threshold classes

B1 durable acknowledgement (`100%`, zero unconfirmed writes) and B4 Forget exposure (`0`) are zero-tolerance invariants; timeouts and error budgets MUST NOT relax them. B4 requires the Forget control-plane validation to be reachable and pass; if it is unreachable, fails, is incomplete, or any target has non-zero exposure, affected reads, publication, context assembly, and restore MUST fail closed. Every configured timeout/lag bound elsewhere MUST be explicit, finite, parseable, and strictly positive.

### 3.2 B1–B5 operational mapping

| Budget | Signal and breach | Required fail-closed action |
|---|---|---|
| B1 / FC-01 · Owner D | Missing durable receipt or any unconfirmed write. | Reject the write; MUST NOT acknowledge cache-only or unconfirmed state. |
| B2 / FC-02–03 · Owner D | Missing/invalid/non-finite/non-positive/unbounded `max_snapshot_assembly_wait` (starts immediately upon request receipt, before queueing/acceptance, governed exclusively by `01-system-architecture/system-boundaries.md` §15.7), deadline expiry, or missing/invalid participant set, participant identity, cursor comparability, or common-cut proof under §§15.6–15.8. | Reject invalid bounds before assembly begins; on expiry or missing/invalid participant or cut proof, MUST fail closed and MUST NOT return a partial or stitched view. |
| B3 / FC-04 · Owner F | Missing/invalid/non-finite/non-positive/unbounded `max_watermark_lag`, measured same-partition and same-authority-lineage lag (integer count of Owner D-issued canonical commit-cursor advancement ordinals between the visible canonical watermark and `IndexWatermark`; pre-canonical Owner E acceptance progress has no Owner D cursor, MUST be excluded, and MUST NOT be fabricated; canonicalized Owner E derivative-production progress enters B3 only after Owner D commits and assigns its partition/authority-local cursor) exceeding `max_watermark_lag`, or broken one-way watermark dependency (§16.5). | Mark the index `STALE`; deny freshness-sensitive reads or return an explicit restricted/degraded result, and MUST NOT present stale index data as canonical fact. Owner F remains a read-only consumer and MUST NOT call back into, mutate, or gate upstream publication. |
| B4 / FC-05 · Owner I | Exposure window is not zero, or Forget control-plane validation is unreachable, fails, or is incomplete. | Fail closed for affected reads, publication, context assembly, and restore; MUST NOT bypass `VerifiedReadAuthority`. |
| B5 / FC-06–07 · Owner A | Missing/invalid/non-finite/non-positive/unbounded `max_recovery_convergence_duration` (in milliseconds, measured from the start of the node recovery procedure with storage contract §3.3 (A9-4) as the sole timer-start authority), less than 100% evidence completeness, any missing participating-partition cursor, Forget catch-up proof, or pending-commit tri-state evidence, unresolved `UNKNOWN` / `UNKNOWN_RECONCILIATION`, or deadline expiry. | Keep scope `NON-READY`; UNKNOWN states MUST NOT count as recovery success. Admission exclusion is sufficient only while durably isolated and every read, write, index, cache, snapshot, delivery, and other visibility path is blocked; otherwise remain NON-READY until determinate terminal outcomes and complete evidence. |

### 3.3 End-to-end SLO and error budget

Use a versioned `slo_config_version` and one 30d rolling window; Owners D/F/G/I set all concrete finite positive threshold values in that versioned configuration, not in this document. Measure `e2e_write_commit_latency_ms` [ms] at p99 against `max_e2e_write_commit_p99_ms`, `e2e_read_retrieval_latency_ms` [ms] against `max_e2e_read_retrieval_p99_ms`, and `e2e_forget_propagation_latency_ms` [ms] against `max_e2e_forget_propagation_p99_ms`; measure server-side `server_error_ratio` [ratio] against `max_e2e_error_ratio` and `error_budget_burn_rate` [x] against `max_error_budget_burn_rate`. Track `error_budget_burn_ratio`; exhaustion is exactly `error_budget_burn_ratio >= 1.0`. Missing/invalid configuration or any latency, server-error, burn-rate, or exhaustion breach MUST alert and freeze non-security releases. Recovery is permitted only after two consecutive 30d windows are within every configured threshold. Error budgets MUST NOT weaken B1 or B4; B4 exposure remains zero-tolerance.

## 4. Phase-2 migration and safe rollback

### 4.1 Schema gate

Migration MUST use a monotonic schema-version contract and verify the versioned migration-manifest digest. A schema above binary support, below the supported floor, or with a checksum mismatch MUST fail closed without self-healing or schema recreation. Fact/FactRevision production cutover MAY occur only after both `B-P2-XO-01` (Owner I security/Attestor authorization reference, Owner B domain binding, and Owner D canonical persistence confirmation) and `B-P2-XO-02` (Owner D with Owner B canonical commit, immutable revision, dependency registration, and Forget semantics) in `02-domain-model/phase-2-domain-extension.md` §8 have completed all stated pre-dependencies, satisfied their unblock/exit conditions, demonstrably closed the §9 `pending_i()`/`pending_d()` placeholder windows by producing and verifying non-forgeable validated references against the exact agreed contract version/SHA, and received explicit Owner B/D/I sign-off against that version/SHA.

### 4.2 Backfill and single-path cutover

Backfill MUST be deterministic and replay-idempotent, preserve `ForgetFence` and `PermissionEpoch`, and MUST NOT resurrect forgotten data. Start the bounded Dual-Read window only after schema compatibility is verified and Owners B/D/G/H jointly enable it; its jointly defined upper bounds are `dual_read_cutoff_schema_version` and finite positive `max_dual_read_window_duration_ms`, with `max_dual_read_parity_drift` as the versioned parity-drift threshold key. At all times exactly one authoritative read path and one authoritative write path are selected; the secondary path is read-only shadow comparison and MUST NOT serve user traffic or acknowledge writes. Reconciliation is complete only when all backfill records and participating cursors are reconciled, the agreed parity digest is verified, and no unresolved reconciliation work remains. Exit on reconciliation completion with all B1–B5 gates green, `dual_read_cutoff_schema_version` reach, parity drift above `max_dual_read_parity_drift`, timeout, or any B1–B5 failure. Successful cutover occurs only when reconciliation is complete and all B1–B5 gates are green; on `dual_read_cutoff_schema_version` reach with incomplete reconciliation or any failed gate, or on timeout, parity drift, or any B1–B5 failure before cutover completes, terminate the Dual-Read window fail closed, stop Phase-2 writes, deny affected reads until the §4.3 Phase-1 compatibility safety checks pass without lowering irreversible watermarks, and do not extend or silently restart the window. After a successful cutover, disable the compatibility route permanently; the old path MUST NOT receive requests, and any stale-route request MUST be rejected with no fallback. The route switch is atomic and rejects requests when any gate is absent.

### 4.3 Irreversible state and rollback

`ForgetFence` tombstones, `PermissionEpoch` revocations, and committed audit anchors are irreversible. Rollback MUST NOT lower these watermarks or re-expose forgotten data or revoked permissions. On a failed gate before cutover completes, stop Phase-2 writes and return to the compatible Phase-1 path only after its safety checks pass without lowering irreversible watermarks; after a successful cutover, a failed gate freezes affected Phase-2 operations fail-closed without falling back to the retired Phase-1 path. Snapshot restoration MUST remain `RESTORE_FENCED` until independent anti-rollback verification and Forget replay prove zero exposure; otherwise the scope remains `NON-READY`.

## 5. Fail-closed boundary and non-claims

Unknown, incomplete, unverifiable, or contradictory evidence is not success: the affected operation or scope MUST remain denied / `NON-READY`. This contract is a Draft candidate, does not claim Owner A–I ratification, and specifies no Rust, persistent storage migration, or benchmark implementation. The Chinese counterpart translates this same source and MUST NOT be treated as an independent authority.
