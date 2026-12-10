---
document_metadata:
  domain: agent-integration
  role: design-specification
  steward: "Owner C (Primary); Owner G/H/D/I (Cross-Domain Co-Review)"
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
        - "14-ai-development/work-items/AID-2027-408/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Stage 1 candidate contract for Issue #3723 (PG7-01); Owner adjudication and runtime verification pending."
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
    canonical_status: Candidate
    canonical_scope: "adapter-reconnect-fence-first-and-retry-provenance-contract"
    canonical_scope_id: "agent-integration/adapter-reconnect-fence-first-and-retry-provenance-contract"
    canonical_scope_keywords:
      - "adapter-reconnect"
      - "fence-first"
      - "retry-provenance"
      - "pg7-01"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "07-agent-integration/adapter-reconnect-fence-first-and-retry-provenance-contract.md"
    zh-CN: "docs/zh-CN/07-agent-integration/adapter-reconnect-fence-first-and-retry-provenance-contract.md"
---

# Adapter Reconnect Fence-First Reconciliation, Restart Integrity Bootstrap, Inference-Boundary Retry Provenance, and Partial-Application Rejection Contract

- Source: [Normative source specification](../../../07-agent-integration/adapter-reconnect-fence-first-and-retry-provenance-contract.md)
- Source revision: 40bc035032650fd4a36eca9b9cd4c2c9311ba17d
- Owner: Owner C (Primary, Agent Integration); Owner G / H / D / I (Cross-Domain Co-Review)
- Status: **CANDIDATE (Stage 1 Architecture Contract)** — Tracks Issue `#3723` (`Wave PG7-01`); umbrella `#1873`; invariants `I-09`, `I-10`, `I-11`, `I-13`, `I-17`, `I-18`, `I-20`, `I-22`, `I-23`, `I-24`.
- Baseline anchors: `07-agent-integration/inference-boundary-model.md` (L152, L209, L211–240), `07-agent-integration/applied-evidence-contract.md` (L55–125), `07-agent-integration/agent-integration-overview.md` (L291–292, L408, L530–533), `07-agent-integration/delivery-replay-and-currentness.md`.

## 1. Scope, Delegation Boundaries, and Deferred Upstream Consolidation

This companion contract closes the `Wave PG7-01` normative gaps for Issue `#3723` (pre-policy parent umbrella `#1873`, invariants `I-09`, `I-10`, `I-11`, `I-13`, `I-17`, `I-18`, `I-20`, `I-22`, `I-23`, `I-24`). It defines `adapter-reconnect-bootstrap/v1`, `inference-boundary-correlation/v1`, `partial-application-outcome/v1`, eleven fail-closed error codes, and the falsifiable gates `GATE-PG7-01-01` through `GATE-PG7-01-06`. It strictly preserves the 24 canonical invariants (`I-01`–`I-24`) and does not modify runtime code (`rust-impl-out-of-scope`).

Zero-overlap delegation boundaries:
- Delegates end-to-end session isolation and base adapter capability tiers to `PG2` (`#3365`).
- Delegates managed context region `v1+sha-256` byte streams and boundary leases to `PG4` (`#3425`).
- Delegates region registry proofs and middleware final-request visibility tiers to `PG5` (`#3477`).

To preserve zero file collision with concurrent open PRs, minimal back-link edits to `07-agent-integration/inference-boundary-model.md`, `07-agent-integration/applied-evidence-contract.md`, and `07-agent-integration/agent-integration-overview.md` are explicitly deferred to Stage 2 mechanical folding.

## 2. `adapter-reconnect-bootstrap/v1` (Fence-First Reconnect and Restart Integrity Bootstrap)

1. **Mandatory One-Way Bootstrap FSM**: Every reconnecting or restarting adapter MUST progress strictly through `AUTHENTICATED -> FENCE_ENFORCED -> STATE_VERIFIED | UNTRUSTED -> DELTA_RECONCILE | FORCED_FULL_SNAPSHOT`. Serving any read, context assembly, or commit request before entering `FENCE_ENFORCED` is strictly forbidden and MUST fail closed with `ERR_RECONNECT_FENCE_NOT_ENFORCED`.
2. **Aligned `ForgetFence` Currentness Fields**: Adapters MUST validate the exact four-field `ForgetFence` currentness bundle aligned with `delivery-replay-and-currentness.md`—`forget_fence_currentness_proof_ref`, `forget_fence_currentness_proof_digest`, `forget_fence_namespace_ref`, `target_set_digest`, and `forget_fence_generation_high_water`—together with `permission_epoch`. Any missing proof or stale generation MUST fail closed with `ERR_RECONNECT_FORGET_FENCE_UNMET` or `ERR_RECONNECT_PERMISSION_EPOCH_STALE`.
3. **Restart Local-State Integrity Verification**: Persisted local adapter state MUST pass keyed MAC verification (`state_integrity_mac`) during restart bootstrap. Any MAC failure or digest tampering MUST mark local state `UNTRUSTED`, purge the local cache, return `ERR_RESTART_STATE_INTEGRITY_FAILED`, and force `FORCED_FULL_SNAPSHOT`.
4. **Offline Retention Window Ceiling (`I-22` `[TO_VALIDATE]`)**: `max_offline_retention_seconds` `[TO_VALIDATE]` and `max_stale_use_window_seconds` `[TO_VALIDATE]` MUST bound offline cache reuse; exceeding either window MUST revoke offline reuse eligibility and return `ERR_OFFLINE_CACHE_RETENTION_EXPIRED`.

## 3. `inference-boundary-correlation/v1` (Invocation Correlation and Retry Provenance)

1. **Boundary Invocation Identity**: Every inference-boundary assembly MUST generate a fresh UUIDv7 `boundary_invocation_id`. `inference_request_id` MUST explicitly distinguish `EXPOSED` vs `RUNTIME_UNEXPOSED`; fabricating an external provider request ID is strictly forbidden and MUST fail closed with `ERR_INFERENCE_CORRELATION_MISSING`.
2. **In-Flight Immutability**: Every active inference context snapshot MUST enforce `in_flight_immutable: true`. Any attempt to relabel or silently swap an in-flight context snapshot MUST be rejected immediately with `ERR_INFLIGHT_RELABEL_VIOLATION` and recorded in the security audit trail.
3. **Binary Retry Provenance Enumeration**: Every retry MUST declare either `SAME_VERSION_REUSE` (exact reuse of the same `context_version` and digest) or `REASSEMBLED_NEWER_VERSION` (pointing to a newer `context_version` with explicit predecessor `prior_boundary_invocation_id`). Any digest mismatch or broken predecessor chain MUST be rejected with `ERR_RETRY_PROVENANCE_MISMATCH`.

## 4. `partial-application-outcome/v1` (Fail-Closed Partial-Application Rejection)

1. **Default Atomic Rollback (`REJECT_DEFAULT`)**: Under default mode `REJECT_DEFAULT`, any managed-region application failure MUST atomically roll back the entire batch and MUST NOT report `Applied` (`I-10`, `I-11`), returning `ERR_PARTIAL_APPLY_REJECTED_DEFAULT`.
2. **Explicit Per-Entry Opt-In Quarantine (`EXPLICIT_PER_ENTRY_OPT_IN`)**: When `EXPLICIT_PER_ENTRY_OPT_IN` is explicitly authorized per entry, partial success MAY emit only the terminal state `PARTIAL_APPLIED_UNVERIFIED` with hard-coded `g_applied_projection_eligible: false`. Upgrading `PARTIAL_APPLIED_UNVERIFIED` to `g_applied_projection_eligible: true` via retry or aggregation is permanently forbidden (`I-18`) and MUST return `ERR_PARTIAL_APPLY_UPGRADE_FORBIDDEN`.

## 5. Fail-Closed Error Code Table

| Error Code | Trigger Condition | Mandatory Disposition |
|---|---|---|
| `ERR_RECONNECT_FENCE_NOT_ENFORCED` | Reconciliation or inference assembly attempted before `FENCE_ENFORCED` | Reject and abort session bootstrap. |
| `ERR_RECONNECT_PERMISSION_EPOCH_STALE` | Local `permission_epoch` lags behind authoritative watermark | Block reuse; force re-authorization and snapshot sync. |
| `ERR_RECONNECT_FORGET_FENCE_UNMET` | Missing or stale four-field `ForgetFence` currentness proof | Isolate fail-closed and discard tainted local cache. |
| `ERR_RESTART_STATE_INTEGRITY_FAILED` | Restart local-state `state_integrity_mac` failure or tampering | Mark `UNTRUSTED`, purge cache, execute `FORCED_FULL_SNAPSHOT`. |
| `ERR_CAPABILITY_EPOCH_SUPERSEDED` | Adapter capability epoch superseded by newer generation | Reject stale capability claim and trigger renegotiation. |
| `ERR_INFERENCE_CORRELATION_MISSING` | Missing UUIDv7 `boundary_invocation_id` or exposure state | Reject `Applied` receipt. |
| `ERR_INFLIGHT_RELABEL_VIOLATION` | Attempt to mutate `in_flight` inference-boundary context labels | Reject immediately and emit security audit event. |
| `ERR_RETRY_PROVENANCE_MISMATCH` | `SAME_VERSION_REUSE` digest drift or missing predecessor link | Reject retry receipt. |
| `ERR_PARTIAL_APPLY_REJECTED_DEFAULT` | Partial region application failure under `REJECT_DEFAULT` | Atomically roll back and refuse `Applied` attestation. |
| `ERR_PARTIAL_APPLY_UPGRADE_FORBIDDEN` | Attempt to promote `PARTIAL_APPLIED_UNVERIFIED` to `g_applied_projection_eligible: true` | Permanently block and raise compliance alert. |
| `ERR_OFFLINE_CACHE_RETENTION_EXPIRED` | Elapsed offline duration exceeds `max_offline_retention_seconds` `[TO_VALIDATE]` | Invalidate local cache and force full snapshot pull. |

## 6. Falsifiable CI and Conformance Acceptance Gates

1. **`GATE-PG7-01-01` (Bootstrap FSM bypass rejection)**: Requesting `DELTA_RECONCILE` before `FENCE_ENFORCED` MUST return `ERR_RECONNECT_FENCE_NOT_ENFORCED`.
2. **`GATE-PG7-01-02` (Restart state tamper injection)**: Flipping any byte of persisted local state MUST trigger `ERR_RESTART_STATE_INTEGRITY_FAILED` and force `FORCED_FULL_SNAPSHOT`.
3. **`GATE-PG7-01-03` (Offline window and stale `ForgetFence` rejection)**: Exceeding `max_offline_retention_seconds` `[TO_VALIDATE]` or lagging on any `ForgetFence` field MUST return the corresponding fail-closed error code with zero stale data reaching the inference boundary.
4. **`GATE-PG7-01-04` (`in_flight_immutable` and retry provenance)**: Relabeling an in-flight context MUST return `ERR_INFLIGHT_RELABEL_VIOLATION`; `SAME_VERSION_REUSE` digest drift MUST return `ERR_RETRY_PROVENANCE_MISMATCH`.
5. **`GATE-PG7-01-05` (Partial-application rejection and upgrade ban)**: `REJECT_DEFAULT` MUST atomically roll back; `EXPLICIT_PER_ENTRY_OPT_IN` MUST lock `g_applied_projection_eligible: false` and reject promotion with `ERR_PARTIAL_APPLY_UPGRADE_FORBIDDEN`.
6. **`GATE-PG7-01-06` (Bilingual parity and field alignment)**: EN and ZH-CN mirrors MUST maintain 1:1 heading, error-code, and `ForgetFence` field-name parity (`I-23`, `I-24`).

## 7. Normative External Standards and References

- IETF RFC 9110: HTTP Semantics (idempotent vs non-idempotent retry boundaries)
- IETF Draft: The `Idempotency-Key` HTTP Header Field
- Google AIP-155: Request Identification
- gRPC Proposal A6: Client Retries (transparent retry and post-commit prohibition)
- Martin Kleppmann: Fencing Tokens for Distributed Locking
- Chubby Lock Service (OSDI '06): lease expiry and sequencer validation
- Kubernetes KEP-5647: Stale Controller Handling
- OpenTelemetry Semantic Conventions: cross-boundary invocation correlation
