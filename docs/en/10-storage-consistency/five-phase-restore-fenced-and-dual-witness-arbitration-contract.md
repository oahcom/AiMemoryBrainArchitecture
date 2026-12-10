---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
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
      last_verification_note: "Normative architecture contract for Issue #3221; runtime implementation and crash-injection tests are tracked in external implementation repos."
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
    canonical_scope: "Five-phase RESTORE_FENCED persistent state machine, dual-witness fault-domain arbitration, required=1 blocking semantics, and crash-injection verification matrix (#3221)"
    canonical_scope_id: "consistency-recovery/five-phase-restore-fenced-dual-witness"
    canonical_scope_keywords:
      - restore-fenced
      - dual-witness
      - anti-rollback
      - five-domain-lock-order
      - crash-injection-matrix
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "10-storage-consistency/five-phase-restore-fenced-and-dual-witness-arbitration-contract.md"
    en: null
    zh-CN: "docs/zh-CN/10-storage-consistency/five-phase-restore-fenced-and-dual-witness-arbitration-contract.md"
---

# Five-Phase `RESTORE_FENCED` Coordination and Dual-Witness Anti-Rollback Arbitration Contract (`#3221`)

- Version: 1.0.0-draft
- Status: **Draft / Normative architecture target**
- Source: [Normative source specification](../../../10-storage-consistency/five-phase-restore-fenced-and-dual-witness-arbitration-contract.md)
- Source revision: b59b95db15379618eb4b31f7aaa617c22cec89c3
- Scope: pure architecture contract for Issue `#3221` (compliant replacement for `#3128`, continuing PR `#3188` and `10-storage-consistency/unified-forget-restore-fenced-witness-contract.md`); no `crates/**` edits or `cargo test` deliverables are claimed.
- Baseline Anchors: `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md` (`D4 -> D1 -> D2 -> D3 -> D5`), `docs/en/09-security-governance/forget-anti-rollback-recovery-addendum.md`, `docs/zh-CN/09-security-governance/forget-anti-rollback-recovery-addendum.md`.

## 1. Single Source of Truth (SSOT) and Five-Domain Lock Order

1. **SSOT Ownership**: `10-storage-consistency` is the sole normative authority for the five-phase `RESTORE_FENCED` persistent state machine; other domain specifications MUST reference it read-only and MUST NOT redefine its states or transitions.
2. **Global Lock Order**: Every multi-domain Forget and restore reconciliation step MUST acquire locks strictly in `D4 -> D1 -> D2 -> D3 -> D5` order; reverse acquisition is forbidden.

## 2. Five-Phase `RESTORE_FENCED` Persistent State Machine and Non-Self-Healing Invariants

| Phase | Sole Legal Forward Transition (No Skip/Reversal) | Entry Preconditions | Crash-Restart Fail-Closed Outcome |
| --- | --- | --- | --- |
| 1. `RestoreFenced` | `RestoreFenced -> AnchorAndWitnessVerified` (fail -> `Quarantined`) | Restore/PITR/abnormal restart detected; block all regular reads, writes, publication, index rebuilds, and delivery | Remains `RestoreFenced`; MUST NOT auto-activate |
| 2. `AnchorAndWitnessVerified` | `AnchorAndWitnessVerified -> DomainWatermarksReconciled` (fail -> `Quarantined`) | `AntiRollbackAnchor` signature and profile-required Witness freshness verified; **`tombstone_retention_ttl > max_backup_retention_ttl`** remains **`Pending Joint D/I Ratification`** (per `forget-anti-rollback-recovery-addendum.md`) and MUST default to Fail-Closed until jointly ratified by Owner D and Owner I | Rolls back to `RestoreFenced` to re-verify Anchor and Witness; MUST NOT skip verification |
| 3. `DomainWatermarksReconciled` | `DomainWatermarksReconciled -> ProjectionsPurgedOrRebuilt` (fail -> `Quarantined`) | Reconciled in `D4 -> D1 -> D2 -> D3 -> D5` order; all `required = 1` domains hold current `ForgetFence` and `PermissionEpoch` proofs with participant idempotency keys | Remains `RestoreFenced`; replays unconfirmed domain reconciliation by idempotency key |
| 4. `ProjectionsPurgedOrRebuilt` | `ProjectionsPurgedOrRebuilt -> RestoreActivated` (fail -> `Quarantined`) | Derived projections FTS5 (`D2`) and vector index (`D3`) purged or rebuilt under current `ForgetFence` | Remains `RestoreFenced` and re-verifies projection watermarks; MUST NOT expose unpurged projections |
| 5. `RestoreActivated` | Terminal for cycle (next restore/crash re-enters `RestoreFenced`) | Phases 1-4 durably committed and dual-verified; releases regular traffic gates | Starts normally if activation proof matches; any domain/fence mismatch MUST re-enter `RestoreFenced` |
| `Quarantined` | Explicit `Quarantined -> RestoreFenced` (admin-authorized audit command only) | Triggered by verification failure, witness split-brain/unreachability, `required = 1` outage, or rollback risk; recovery MUST record immutable audit evidence, reset all phase progress to `RestoreFenced`, and MUST NOT reuse invalidated or cross-restart witness proofs | Permanent Fail-Closed isolation; MUST NOT auto-heal |

## 3. Dual-Witness Independent Fault-Domain Arbitration

1. **Fault-Domain Independence**: `LocalHardwareWitness` (Phase 1 Local-first offline profile anchored in TPM/Secure Enclave/hardware anti-rollback keychain) and `CloudExternalWitness` (online/multi-device profile independent of host and backup domain) MUST maintain independent roots of trust and MUST NOT impersonate each other.
2. **Offline Lease & Split-Brain Fail-Closed**: Offline cloud-sync profiles MUST enforce `max_offline_witness_sync_lease_ms > 0` bound to a non-rollback monotonic clock. Any unreachable required witness, expired lease, unverifiable monotonic clock, or local-vs-cloud epoch/watermark split-brain MUST transition Fail-Closed to `Quarantined`.

## 4. `required = 1` Single-Domain Outage Blocking Semantics

When any subset of domains has committed while any `required = 1` critical storage domain is unavailable or timed out, the coordinator MUST block advancement to `DomainWatermarksReconciled` or `RestoreActivated`, remain in `RestoreFenced` (or enter `Quarantined`), persist lagged-domain compensation state, and MUST NOT silently degrade, skip missing domains, or report false success.

## 5. Crash-Injection and Negative-Boundary Verification Matrix

| Case ID | Injected Fault / Negative Precondition | Expected State / Error Semantics |
| --- | --- | --- |
| `CIX-01` | Crash during Phase 1-4 before commit | Restart remains/reverts to `RestoreFenced`; zero auto-activation or unpurged projection exposure |
| `CIX-02` | Witness unreachable, lease expired, or local/cloud split-brain | Immediate Fail-Closed transition to `Quarantined`; `ABORTED_ROLLBACK_DETECTED` |
| `CIX-03` | `Quarantined` restart reusing prior witness proof | Rejected; MUST require admin audit re-trigger and fresh witness verification from `RestoreFenced` |
| `CIX-04` | One `required = 1` domain unavailable after partial commit | Blocked in `RestoreFenced`/`Quarantined` with persisted lag state; zero silent skip or false success |
| `CIX-05` | Reverse lock acquisition (e.g., `D1 -> D4`) or unratified `tombstone_retention_ttl` bypass | Rejected Fail-Closed; `Pending Joint D/I Ratification` boundary preserved |
