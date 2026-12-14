---
document_metadata:
  steward: "Architecture Governance"
  domain: security-governance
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
    source: "09-security-governance/local-hardware-witness-keychain-attestation-and-offline-lease-contract.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/local-hardware-witness-keychain-attestation-and-offline-lease-contract.md"
---
- Source: [`09-security-governance/local-hardware-witness-keychain-attestation-and-offline-lease-contract.md`](../../../09-security-governance/local-hardware-witness-keychain-attestation-and-offline-lease-contract.md)
- Source revision: 5dc0df9f4c958f29cc398fc046de2848cd0f8f8d

# Local-First Hardware Anti-Rollback Witness, OS Keychain Tiering & Offline Sync Lease Contract (`SEC19-02`)

- **Tracking Issue**: `#3582` (`SEC19-02`)
- **Stage 1 Zero-Collision Delivery**: Standalone security contract defining edge hardware root-of-trust capability tiers, cross-reboot monotonic time attestation, and offline sync lease issuance/renewal/quarantine (Stage 2 back-links to `09-security-governance/forget-anti-rollback-recovery-addendum.md`, `13-engineering-decisions/adr/ADR-TEC-010.md`, and `09-security-governance/threat-model-and-adversarial-test-plan.md` deferred until overlapping open PRs land).
- **Non-Overlap Boundary**: Delegates cloud TEE remote attestation to `SEC15-04 (#3449)`, server-side backup/WORM/PITR/DR to `SEC18-03 (#3556)`, and 3-tier DEK crypto-erasure to `SEC15-01 (#3446)`.
- **Invariants & ADR**: `I-13`, `I-20`, `I-22`, `I-23`, `I-24`; `ADR-TEC-010`, `TM-06`.
- **Owners**: Primary `Owner I`; Co-signers `Owner A`, `Owner D`, `Owner F`, `Owner G`, `Owner H`.

## 1. `LocalHardwareWitnessProfileV1`

- **4-Tier Capability Classification**:
  1. `TIER_1_HW_MONOTONIC_NV` (TPM 2.0 NV / dedicated hardware monotonic counter)
  2. `TIER_2_HW_KEY_ATTESTED_NO_NV` (Apple Secure Enclave / Android StrongBox without app-level NV counter)
  3. `TIER_3_OS_KEYCHAIN_ONLY` (DPAPI / OS Keychain, lacking a hardware-verifiable non-rollback monotonic clock; offline lease hard ceiling = `0` ms — offline leases prohibited, requiring online `CloudExternalWitness` verification or fail-closed `DEGRADED_FENCED` / `RESTORE_FENCED`)
  4. `TIER_4_UNTRUSTED_SOFTWARE` (strictly forbidden from holding high-sensitivity forget witnesses; offline lease hard ceiling = `0` ms)
- **`attestation_evidence`**: `firmware_version_hash`, `pcr_or_boot_state_digest` (prevents `CVE-2025-59321`-class unbound PCR unsealing).
- **`monotonic_anchor`**: `nv_counter_index_handle`, `tpm_clock_info: {hw_clock_ms, reset_count, restart_count, clock_safe_flag}`.
- **`nv_wear_protection_policy`**: `min_increment_interval_ms: 60000 [TO_VALIDATE]`, `max_increments_per_24h: 256 [TO_VALIDATE]`, triggered strictly on ForgetFence or Lease epoch transitions; four-tier offline lease ceilings aligned with `#3970` / `#3582` (`I-22`): `TIER_1_HW_MONOTONIC_NV = [TO_VALIDATE]` (tentative ceiling pending Owner I calibration under `#3582`), `TIER_2_HW_KEY_ATTESTED_NO_NV = [TO_VALIDATE]` (strictly shorter than Tier 1 once calibrated and ratified by Owner I under `#3582`), `TIER_3_OS_KEYCHAIN_ONLY = 0` ms, `TIER_4_UNTRUSTED_SOFTWARE = 0` ms (no uncalibrated Tier 1–2 numeric ceiling is normative prior to versioned Owner I ratification under `#3582`; once calibrated, Tiers 1–2 enforce `0 < max_offline_witness_sync_lease_ms <= policy_upper_bound_ms(tier)` and Tiers 3–4 enforce `max_offline_witness_sync_lease_ms == 0`, failing closed on missing/uncalibrated `[TO_VALIDATE]`/out-of-range bounds).

## 2. `OfflineWitnessSyncLeaseV1`

- **Required Fields**: `bound_capability_tier`, `bound_forget_fence_epoch`, `bound_witness_nv_floor`, `max_offline_witness_sync_lease_ms [TO_VALIDATE]`, `soft_renew_threshold_ratio: 0.70 [TO_VALIDATE]`, `cloud_witness_signature`.
- **`monotonic_lease_binding`**: `anchor_hw_clock_ms`, `anchor_reset_count`, `max_allowed_reset_delta: 16 [TO_VALIDATE]`, `max_wall_clock_skew_ms: 300000 [TO_VALIDATE]` (blocks wall-clock rollback lease extension).

## 3. `HardwareRollbackQuarantineAdjudicationV1` & Explicit Error Codes

- **Adjudication Fields**: `target_isolation_state` (`QUARANTINED_LOCKED | QUARANTINED_READONLY_REDACTED | PERMANENT_WIPE_REQUIRED`), `allow_local_self_heal: false`, `post_reconcile_forget_fence_sync: true`.
- **Fail-Closed Error Codes**: `ERR_LHW_NV_COUNTER_REGRESSION`, `ERR_LHW_NV_INDEX_MISSING_OR_CLEARED`, `ERR_LHW_TPM_DA_LOCKOUT`, `ERR_LHW_CLOCK_ROLLBACK_OR_UNSAFE`, `ERR_LHW_OFFLINE_LEASE_EXPIRED`, `ERR_LHW_ATTESTATION_REVOKED_OR_INVALID`, `ERR_LHW_KEYCHAIN_CAPABILITY_DOWNGRADE`.

## 4. Falsifiable Red-Team Acceptance Gates (`GATE-SEC19-02-01`..`06`)

1. **`GATE-SEC19-02-01`**: Rolling back local canonical store/snapshot files while TPM NV counter remains higher triggers `ERR_LHW_NV_COUNTER_REGRESSION` and `QUARANTINED_LOCKED`.
2. **`GATE-SEC19-02-02`**: Rolling back OS wall-clock beyond `max_wall_clock_skew_ms` or setting `clock_safe_flag=false` rejects offline renewal with `ERR_LHW_CLOCK_ROLLBACK_OR_UNSAFE`.
3. **`GATE-SEC19-02-03`**: Forging long-horizon offline leases or skipping cloud reconciliation under `TIER_3_OS_KEYCHAIN_ONLY` / `TIER_4_UNTRUSTED_SOFTWARE` returns `ERR_LHW_KEYCHAIN_CAPABILITY_DOWNGRADE` / `ERR_LHW_OFFLINE_LEASE_EXPIRED`.
4. **`GATE-SEC19-02-04`**: Attestations missing `pcr_or_boot_state_digest` or carrying a revoked firmware hash fail closed with `ERR_LHW_ATTESTATION_REVOKED_OR_INVALID`.
5. **`GATE-SEC19-02-05`**: High-frequency write stress verifies `nv_wear_protection_policy` rate-limiting and fail-closed `ERR_LHW_TPM_DA_LOCKOUT` on Dictionary Attack lockout.
6. **`GATE-SEC19-02-06`**: Bilingual mirrors (`I-23`/`I-24`), Stage 2 back-link manifest, and `[TO_VALIDATE]` tagging (`I-22`) pass 100%.
