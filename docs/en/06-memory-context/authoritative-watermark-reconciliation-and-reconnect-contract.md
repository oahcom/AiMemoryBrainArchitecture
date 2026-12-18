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
    source: "06-memory-context/authoritative-watermark-reconciliation-and-reconnect-contract.md"
    en: null
    zh-CN: "docs/zh-CN/06-memory-context/authoritative-watermark-reconciliation-and-reconnect-contract.md"
---
- Source: [`06-memory-context/authoritative-watermark-reconciliation-and-reconnect-contract.md`](../../../06-memory-context/authoritative-watermark-reconciliation-and-reconnect-contract.md)
- Source revision: 11419bd4c63f8906046ec4cfb12a6afd91a3030a

# Authoritative Watermark Reconciliation, Offline Reconnect State Machine & Scoped Attestation Contract (`CM17-06`)

- **Tracking Issue**: `#3542` (`CM17-06`, resolves `MG-OPEN-02`)
- **Stage 1 Zero-Collision Delivery**: Standalone memory-context contract resolving `MG-OPEN-02` in `06-memory-context/README.md`, `06-memory-context/context-reconciliation.md`, and `06-memory-context/context-versioning.md` (Stage 2 back-links deferred until overlapping open PRs land).
- **Explicit Zero-Overlap Boundary**: `DF-03` delta retention window sizing and full-snapshot fallback transport thresholds are strictly delegated to `SR21-02 (#3515)` via `transport_recovery_delegation_ref: "SR21-02/#3515"`.
- **Invariants**: `I-13`, `I-20`, `I-22`, `I-23`, `I-24`.
- **Owners**: Primary `Owner G`; Co-signers `Owner A`, `Owner D`, `Owner E`, `Owner F`, `Owner H`, `Owner I`.

## 1. `HybridEventAndPeriodicWatermarkSweepContract`

- **Hybrid Triggering**: Pairs event-driven invalidation fast-path with a bounded periodic watermark sweep.
- **3 Orthogonal Typed Cursors & Strict D/I/G Ownership**: `(d_canonical_commit_cursor, d_forget_fence_cursor, i_permission_epoch)` MUST NOT collapse into a scalar. Ownership is strictly separated:
  - `d_canonical_commit_cursor` and `d_forget_fence_cursor` MUST be owned and advanced exclusively by `Owner D`;
  - `i_permission_epoch` MUST be owned and advanced exclusively by `Owner I`;
  - `OWNER_G_AUTHORITATIVE_HEAD` reflects only Owner G's locally reconciled read-view (`ContextVersion`) and MUST NOT unilaterally mint, advance, or override Owner D cursors or Owner I's permission epoch; Owner G MUST obtain them from Owner D and Owner I (or signed D/I-attested snapshots).
- **Fence + Producer Registration Atomicity & Cross-Owner Linearization (`G-CON-14`)**: Aligned with `06-memory-context/context-reconciliation.md` §9.3 (`G-CON-14`), Owner D's registration barrier / dependency ledger and final publication gate MUST linearize `InstallForgetFence` with `ProducerWorkItemId`, `registration_sequence`, `dependency_receipt`, and `terminal_disposition`. Any unknown registration, unverified atomicity, or unclosed barrier reconciliation MUST remain `OPEN` / `UNKNOWN_REGISTRATION_BLOCKED`, MUST fail closed, and MUST block visibility (`LATE_DERIVED_POST_FENCE_REJECTED` / `PRODUCER_BARRIER_OPEN_BLOCKED`).
- **Canonical Digest**: Every watermark envelope is canonicalized via `RFC8785-JCS + SHA256`.

## 2. `OfflineReconnectAndSplitBrainConvergenceStateMachine`

- **Closed State & Timeout Terminal Enum**: `{DISCONNECTED_OR_STALE, PROBE_AUTHORITATIVE_HEAD, CLEAR_AND_CATCHUP_STAGING, CONVERGED_ACTIVE, RECONCILE_TIMEOUT_BLOCKED}`.
- **Executable Transitions & Guards (Anchored to `context-reconciliation.md` §9.1–§9.3)**:
  1. `DISCONNECTED_OR_STALE` -> `PROBE_AUTHORITATIVE_HEAD`: Entry guard MUST establish fresh transport authentication, `CapabilityEpoch`, `PermissionEpoch`, and `ForgetFence` binding per `context-reconciliation.md` §9.1 (`CR-01`).
  2. `PROBE_AUTHORITATIVE_HEAD` -> `CLEAR_AND_CATCHUP_STAGING`: Entry guard MUST fetch Owner D-authoritative `(d_canonical_commit_cursor, d_forget_fence_cursor)`, Owner I-authoritative `i_permission_epoch`, and Owner G's desired `ContextVersion`; if any authority is stale, gapped, or unavailable, the adapter MUST remain blocked (`UNKNOWN/PENDING`) and re-probe.
  3. `CLEAR_AND_CATCHUP_STAGING` -> `CONVERGED_ACTIVE`: Entry guard MUST emit local suppression/clear ACKs, reject stale attempt replays (`G-CON-07`), reconcile crash-before-ACK unknown attempts (`G-CON-08`), re-verify current `PermissionEpoch`/`ForgetFence`/`CapabilityEpoch` immediately before apply and inference submission, and verify a signed `RECONCILED_FOR_DECLARED_WATERMARK` attestation.
  4. **Re-Probe, Timeout Terminal & Recovery Rules**: Any cursor, fence, or epoch drift observed during States 2–3 MUST force an immediate transition back to `PROBE_AUTHORITATIVE_HEAD`. Exceeding `convergence_timeout_ms [TO_VALIDATE]` MUST terminate the attempt fail-closed in `RECONCILE_TIMEOUT_BLOCKED`, retaining `PROTECTED_INFERENCE_BLOCKED_RECONCILING` without advancing `local_cache_applied`. Recovery from `RECONCILE_TIMEOUT_BLOCKED` MUST start a fresh attempt (`new attempt_id` and `new challenge_nonce`) from `DISCONNECTED_OR_STALE -> PROBE_AUTHORITATIVE_HEAD` and MUST NEVER resume directly into `CLEAR_AND_CATCHUP_STAGING` or `CONVERGED_ACTIVE`.
- **Split-Brain Prevention**: `local_cache_applied_advance_allowed: false`; States 1–3 and `RECONCILE_TIMEOUT_BLOCKED` enforce fail-closed `PROTECTED_INFERENCE_BLOCKED_RECONCILING` until authoritative head parity is verified.
- **Transport Recovery Delegation**: Declares `transport_recovery_delegation_ref: "SR21-02/#3515"` for delta retention window and full-snapshot fallback sizing.

## 3. `ReconciledWatermarkAttestationAndFanoutBoundsContract`

- **Signing Authority & Key Ownership**: `RECONCILED_FOR_DECLARED_WATERMARK` MUST be signed by an `Owner H` Adapter/Runtime attested key whose key lifecycle, binding, and revocation status are anchored in `Owner I`'s trust root, and verified by `Owner G` / `Owner I` before convergence acceptance.
- **Canonical Payload Binding (`RFC8785-JCS + SHA256`)**: The signature MUST cover the canonical digest binding all three orthogonal cursors `(d_canonical_commit_cursor, d_forget_fence_cursor, i_permission_epoch)` together with `adapter_instance_id`, `runtime_session_id`, `scope_ref`, `capability_epoch`, `attestation_scope: LOCAL_ADAPTER_DECLARED_WATERMARK_ONLY`, `global_forget_completion_claim: false` (`I-20` honesty: local adapter clear never equates to global forget proof), `canonical_forget_proof_ref` (`Owner I`), `adapter_clear_attestation` (`Owner H`), and `challenge_nonce`.
- **Single-Use `challenge_nonce`, Replay Persistence & Rejection Semantics**: `challenge_nonce` MUST be verifier-issued (`Owner G`/`Owner I`), atomically consumed once-only, and durably persisted in replay-deny state surviving adapter and verifier restarts across the retention horizon. Any signature verification failure, revoked or expired key, replayed or mismatched `challenge_nonce`, or cursor/adapter/session/scope mismatch MUST fail closed with `ATTESTATION_VERIFICATION_REJECTED` and keep protected inference blocked.
- **Fanout & Convergence Bounds (`I-22`)**: `max_fanout_concurrency [TO_VALIDATE]`, `reconcile_lag_sla_ms [TO_VALIDATE]`, `periodic_sweep_interval_ms [TO_VALIDATE]`, and `convergence_timeout_ms [TO_VALIDATE]`.

## 4. Falsifiable Acceptance Gates (`GATE-CM17-06-01`..`06`)

1. **`GATE-CM17-06-01`**: Watermark tuples preserve 3 orthogonal typed cursors with strict D/I/G ownership boundaries, `RFC8785-JCS+SHA256` digests, and zero scalar collapse.
2. **`GATE-CM17-06-02`**: Fence + Producer Registration atomicity and cross-Owner linearization (`G-CON-14`) block unknown registrations, unclosed barriers, and late post-fence derived artifacts (`LATE_DERIVED_POST_FENCE_REJECTED` / `PRODUCER_BARRIER_OPEN_BLOCKED`).
3. **`GATE-CM17-06-03`**: Reconnect state machine enforces the closed 5-value enum, executable transitions/guards/re-probe/`RECONCILE_TIMEOUT_BLOCKED` terminal + fresh-attempt recovery anchored to `context-reconciliation.md` §9.1–§9.3 (`CR-01`/`G-CON-07`/`G-CON-08`), `local_cache_applied_advance_allowed: false`, and `PROTECTED_INFERENCE_BLOCKED_RECONCILING` throughout States 1–3 and timeout.
4. **`GATE-CM17-06-04`**: Signed attestations enforce `Owner H`/`Owner I` key authority, canonical 3-cursor + adapter/session/scope payload binding, `attestation_scope: LOCAL_ADAPTER_DECLARED_WATERMARK_ONLY`, `global_forget_completion_claim: false`, single-use durable `challenge_nonce`, and fail-closed `ATTESTATION_VERIFICATION_REJECTED` on revocation or verification failure.
5. **`GATE-CM17-06-05`**: Explicit `transport_recovery_delegation_ref: "SR21-02/#3515"` with zero overlap against `SR21-02 (#3515)`; all numeric bounds tagged `[TO_VALIDATE]` (`I-22`).
6. **`GATE-CM17-06-06`**: Bilingual `docs/en/` & `docs/zh-CN/` parity (`I-23`/`I-24`) and Stage 1 zero-collision standalone creation pass 100%.
