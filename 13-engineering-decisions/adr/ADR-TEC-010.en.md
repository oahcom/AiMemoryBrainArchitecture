---
document_metadata:
  domain: architecture
  role: decision-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# ADR-TEC-010: Policy Engine, Backup Encryption, Anti-Rollback, and Key Management

- **Status**: `PROPOSED` (candidate only; pending independent Owner review and freeze sign-off; authoring implies neither approval nor implementation)
- **Related Issue**: `#3142`, `#1865`; register §6

## Context

Security governance requires unified fine-grained authorization, deterministic signature canonicalization, auditable cryptographic erasure, and whole-host snapshot rollback defense.

## Decision

Adopts Cedar (CNCF/Rust), RFC 8785 JCS/Ed25519, NIST SP 800-88 Rev.2 DEK crypto-shredding, and two-tier anti-rollback (local validation plus an independent-fault-domain external Witness); it does not assume universal app-level NV Counter APIs on Windows/Apple.

Phase 1 defines two non-substitutable, Owner I-governed deployment profiles: `LocalHardwareWitness` is a device-local hardware root of trust outside `brain.sqlite` and its backup/restore domain for Local-first offline mode; `CloudExternalWitness` is an independently operated service outside the local host and its backup/restore domain for online/multi-device mode. Cloud-synced offline operation MUST enforce the four-tier `max_offline_witness_sync_lease_ms` ceilings aligned with `#3970` / `#3582` (`I-22`) and Layer 09 (`TIER_1_HW_MONOTONIC_NV = [TO_VALIDATE]` [tentative ceiling pending Owner I calibration and ratification under `#3582`], `TIER_2_HW_KEY_ATTESTED_NO_NV = [TO_VALIDATE]` [strictly shorter than Tier 1 once calibrated and ratified by Owner I under `#3582`], `TIER_3_OS_KEYCHAIN_ONLY = 0` ms, `TIER_4_UNTRUSTED_SOFTWARE = 0` ms; no uncalibrated Tier 1–2 numeric ceiling is normative prior to versioned Owner I ratification under `#3582`; once calibrated, Tiers 1–2 require `0 < lease <= policy_upper_bound_ms(tier)` measured by a non-rollbackable monotonic clock bound to the hardware root of trust, while Tiers 3–4 prohibit offline leases (`== 0`), failing closed on missing/uncalibrated `[TO_VALIDATE]`/out-of-range/unbounded values); only authenticated `CloudExternalWitness` reconciliation may issue, renew, or revoke it. If the active Witness is unavailable, corrupt, rolled back, incomplete, or unverifiable, or the lease expires or is unverifiable, restore activation and affected reads, writes, publication, index rebuild, and delivery MUST be quarantined and fail closed. Global Forget Completion waits for lease holders to reconcile, or for their bounded leases to expire/be revoked.

## Considered Options

- **Rejected:** Assuming universal app-level TPM NV Counter APIs on Windows/macOS (non-viable in practice); claiming physical erasure via logical delete or app-level file overwrite alone.

## Consequences

D/I authority separation, the dual Witness profiles, offline-lease issuance/timing/renewal/revocation, and fail-closed quarantine boundaries are governed solely by `10-storage-consistency/storage-physical-consistency-contract.md` §6.3 and its Bug-07 closure; this ADR does not duplicate protocol details. Crypto-shredding takes effect only after independent proof of key custody/destruction, and local HMAC never substitutes for the external Witness.

## Assumptions

Key custody uses vetted OS Key Stores or external KMS where available; policy evaluation and revocation checks remain strictly fail-closed. Detailed backup/restore procedures and recovery acceptance criteria remain an Owner-owned open item and MUST be resolved before freeze.
