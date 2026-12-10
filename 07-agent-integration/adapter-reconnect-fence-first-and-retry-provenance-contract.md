---
document_metadata:
  domain: "agent-integration"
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
        - "Issue #3723 (PG7-01): adapter-reconnect-bootstrap/v1, inference-boundary-correlation/v1, and partial-application-outcome/v1"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3723 (PG7-01); runtime conformance remains OPEN/Unverified."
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
    canonical_status: "Canonical"
    canonical_scope: "Fence-first adapter reconnect state machine, MAC-verified restart bootstrap, inference-boundary UUIDv7 retry provenance, and fail-closed partial-application rejection"
    canonical_scope_id: "agent-integration/adapter-reconnect-fence-first-retry-provenance"
    canonical_scope_keywords:
      - "adapter-reconnect"
      - "fence-first"
      - "retry-provenance"
      - "partial-application"
      - "pg7-01"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/07-agent-integration/adapter-reconnect-fence-first-and-retry-provenance-contract.md"
    zh-CN: "docs/zh-CN/07-agent-integration/adapter-reconnect-fence-first-and-retry-provenance-contract.md"
  steward: "Owner C (Primary: Agent Integration), Owner G, Owner H, Owner D, Owner I"
---

# Adapter Reconnect Fence-First Reconciliation, Restart Integrity Bootstrap, Inference-Boundary Retry Provenance, and Partial-Application Rejection Contract (`PG7-01`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3723` / `PG7-01`)
> **Authority & Boundaries**: Complements `07-agent-integration/inference-boundary-model.md` (L152, L209, L211–240), `07-agent-integration/applied-evidence-contract.md` (L55–125), `07-agent-integration/agent-integration-overview.md` (L291–292, L408, L530–533), and `07-agent-integration/delivery-replay-and-currentness.md` via deferred Stage-2 back-links. Zero-overlap delegation: `PG2 #3365` (session isolation & capability tiers), `PG4 #3425` (managed context region byte streams & boundary leases), `PG5 #3477` (region registry proofs & middleware visibility). Strictly binds to `I-09`, `I-10`, `I-11`, `I-13`, `I-17`, `I-18`, `I-20`, `I-22`, `I-23`, `I-24`; does **not** introduce `I-25`.

## 1. `adapter-reconnect-bootstrap/v1` (Fence-First Reconnect & Restart Integrity)

- **Unidirectional Bootstrap State Machine**: `AUTHENTICATED -> FENCE_ENFORCED -> STATE_VERIFIED | UNTRUSTED -> DELTA_RECONCILE | FORCED_FULL_SNAPSHOT`. Serving any read, assembly, or submit request prior to `FENCE_ENFORCED` is strictly forbidden.
- **Unified `ForgetFence` Freshness Fields** (verbatim parity with `delivery-replay-and-currentness.md` and `PG7-02`): `forget_fence_currentness_proof_ref`, `forget_fence_currentness_proof_digest`, `forget_fence_namespace_ref`, `target_set_digest`, `forget_fence_generation_high_water`, combined with `permission_epoch` validation.
- **Restart MAC Integrity & Offline Caps**: Persisted local restart state MUST pass keyed MAC verification (`state_integrity_mac`); any failure marks `UNTRUSTED`, purges local cache, and forces `FORCED_FULL_SNAPSHOT`. Offline caps `max_offline_retention_seconds` and `max_stale_use_window_seconds` are `[TO_VALIDATE]` (`I-22`); expiry revokes offline reuse.

## 2. `inference-boundary-correlation/v1` & `partial-application-outcome/v1`

- **Inference Boundary Correlation**: Every assembly mints a UUIDv7 `boundary_invocation_id`; `inference_request_id` distinguishes `EXPOSED` vs `RUNTIME_UNEXPOSED` (forbids fabricating provider IDs); `in_flight_immutable: true` forbids relabeling or silently replacing in-flight snapshots. Retry provenance is strictly binary: `SAME_VERSION_REUSE` (exact `context_version` & digest) or `REASSEMBLED_NEWER_VERSION` (new `context_version` + `prior_boundary_invocation_id`).
- **Partial-Application Fail-Closed**: Default `REJECT_DEFAULT` atomically rolls back on any region failure and forbids reporting `Applied` (`I-10`/`I-11`). `EXPLICIT_PER_ENTRY_OPT_IN` emits only `PARTIAL_APPLIED_UNVERIFIED` with hard-coded `g_applied_projection_eligible: false`, forbidding upgrade to verified `Applied` (`I-18`).
- **11 Fail-Closed Error Codes**: `ERR_RECONNECT_FENCE_NOT_ENFORCED`, `ERR_RECONNECT_PERMISSION_EPOCH_STALE`, `ERR_RECONNECT_FORGET_FENCE_UNMET`, `ERR_RESTART_STATE_INTEGRITY_FAILED`, `ERR_CAPABILITY_EPOCH_SUPERSEDED`, `ERR_INFERENCE_CORRELATION_MISSING`, `ERR_INFLIGHT_RELABEL_VIOLATION`, `ERR_RETRY_PROVENANCE_MISMATCH`, `ERR_PARTIAL_APPLY_REJECTED_DEFAULT`, `ERR_PARTIAL_APPLY_UPGRADE_FORBIDDEN`, `ERR_OFFLINE_CACHE_RETENTION_EXPIRED`.

## 3. Falsifiable Acceptance Gates (`GATE-PG7-01-01`..`06`)

- `GATE-PG7-01-01`: Skipping `FENCE_ENFORCED` to call `DELTA_RECONCILE` returns `ERR_RECONNECT_FENCE_NOT_ENFORCED`.
- `GATE-PG7-01-02`: Flipping any byte of persisted restart state triggers `ERR_RESTART_STATE_INTEGRITY_FAILED` + `FORCED_FULL_SNAPSHOT`.
- `GATE-PG7-01-03`: Offline window expiry or lagged `ForgetFence` fields fail closed with zero stale data reaching inference.
- `GATE-PG7-01-04`: In-flight relabeling returns `ERR_INFLIGHT_RELABEL_VIOLATION`; `SAME_VERSION_REUSE` digest drift returns `ERR_RETRY_PROVENANCE_MISMATCH`.
- `GATE-PG7-01-05`: `REJECT_DEFAULT` atomically rolls back; `EXPLICIT_PER_ENTRY_OPT_IN` locks `g_applied_projection_eligible: false`.
- `GATE-PG7-01-06`: Bilingual `docs/en/` & `docs/zh-CN/` parity (`I-23`/`I-24`) and verbatim `ForgetFence` field parity with `PG7-02`.
