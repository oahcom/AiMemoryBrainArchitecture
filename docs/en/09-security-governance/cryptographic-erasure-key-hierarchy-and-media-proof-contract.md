---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance (candidate Pure-Arch companion contract; Owner adjudication pending; no runtime implementation asserted)"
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
        - "AID-2027-204; candidate Pure-Arch companion contract; no normative Owner approval asserted"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate Pure-Arch companion contract for Issue #3446 (SEC15-01); Owner approval and implementation verification are pending."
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
    canonical_scope: "SEC15-01 cryptographic erasure three-tier key hierarchy, non-derivable subject-level DEK rule, CipherEnvelopeV1 pre-destruction gates, and CryptoErasureAttestation fail-closed media-proof contract (ADR-TEC-010 closure)"
    canonical_scope_id: "security-governance/cryptographic-erasure-key-hierarchy-and-media-proof-contract"
    canonical_scope_keywords:
      - "cryptographic-erasure"
      - "three-tier-key-hierarchy"
      - "non-derivable-dek"
      - "adr-tec-010"
      - "sec15-01"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/cryptographic-erasure-key-hierarchy-and-media-proof-contract.md"
---

# Cryptographic Erasure Three-Tier Key Hierarchy, Subject-Level Non-Derivable DEK, and Media-Proof Contract (SEC15-01 / ADR-TEC-010)

- Source: [Normative source specification](../../../09-security-governance/cryptographic-erasure-key-hierarchy-and-media-proof-contract.md)
- Source revision: 5afac4722060215010f671aeb6422ed00fcd6fb1

> **Candidate Pure-Arch Companion Contract**: Pending Owner adjudication. Strictly preserves frozen invariants `I-01`–`I-24`; modifies zero `crates/**` or CI scripts.

## 1. Scope, Baseline Anchors, and Zero-Collision Boundary

This Pure-Arch companion contract closes Issue `#3446` (`SEC15-01`, Parent Umbrella `#1872`, closing candidate decision `ADR-TEC-010`) by defining the normative cryptographic erasure three-tier key hierarchy, subject-level non-derivable DEK invariant, `CipherEnvelopeV1` authenticated encryption and five pre-destruction residual checks, and the fail-closed `CryptoErasureAttestation` state machine.

- **Anchored upstream baselines (Stage 2 back-link targets, untouched in Stage 1)**:
  - `09-security-governance/forget-retention-backup-and-erasure-policy.md` (L182–183, L202–214)
  - `09-security-governance/forget-anti-rollback-recovery-addendum.md` (L116)
  - `13-engineering-decisions/decision-register.md` (L229, `ADR-TEC-010`)
- **Zero-overlap boundary**: Does not duplicate `#3382` (Phase 2 KMS rotation/federation), `#3404` (Phase 1 signing key versioning and grace periods), `#3405` (backup erasure scheduling), or `#3444` (HNSW/FTS5 index vacuum).
- **Mapped invariants (`I-01`–`I-24`)**: `I-01` (logical authority), `I-13` (tenant/scope/subject cryptographic boundary isolation), `I-16` (idempotent erasure and re-verification), `I-20` (forgetting covers all derived and physical copies), `I-23`/`I-24` (bilingual semantic and structural parity).
- **Owners**: Primary Owner `Owner I` (Security / Auth / Isolation); Co-Owners `Owner D` (Memory Brain / ForgetFence), `Owner G` (Storage / Context), `Owner F` (Memory Runtime), `Owner A` (System Architecture).

## 2. Attack Surface Closure and Legal-Hold Decoupling

1. **Shared database/tenant DEK selective-forget deadlock**: A single database-wide key (e.g., default SQLCipher/SQLite SEE or LUKS volume key) MUST NOT be claimed as a selective cryptographic erasure boundary for an individual subject, because destroying it would destroy unrelated subjects while retaining it degrades erasure to logical deletion.
2. **Flash FTL wear-leveling, COW snapshots, SQLite WAL, and OS Swap escape**: Application-level overwrites constitute at most NIST SP 800-88 Rev. 2 Clear and MUST NOT be reported as Purge on SSD/NVMe or copy-on-write storage. Unencrypted SQLite WAL frames, unlocked RAM pages, swapfiles, KDF-derived DEKs, and externally escrowed BYOK copies invalidate cryptographic erasure claims.
3. **Cloud KMS asynchronous deletion cooling window**: AWS KMS `ScheduleKeyDeletion` (7–30 day pending window) and Google Cloud KMS `DESTROY_SCHEDULED` (default 30 days, minimum 24h) remain recoverable during the waiting period and MUST NOT be equated with `PhysicalErasureComplete` or `NIST_800_88_R2_PURGE_CE`.
4. **Decoupling from `SEC15-06` Legal Hold**: Online records use this contract's three-tier key tree and destroy their subject-level Tier-3 DEK upon Forget. When a record is subject to `SEC15-06` Legal Hold (Track 2 `HOLD_QUARANTINED`), only the minimal compliance evidence slice MUST be re-encrypted into a physically and logically isolated `kms-legal-hold-isolated` key domain separate from online KMS, and destroyed independently once the hold lifts.

## 3. Three-Tier Key Hierarchy and Non-Derivable Tier-3 DEK Rule

| Tier | Key Role | Isolation Granularity | Storage & Export Boundary | Selective Forget Action |
|---|---|---|---|---|
| `Tier 1` | Root / Master KEK | Deployment / Security Domain | HSM / FIPS 140-3 Level 3+ non-exportable; MUST NOT encrypt business records directly | Never destroyed for subject Forget |
| `Tier 2` | Tenant / Scope KEK | 1:1 `(tenant_id, scope_id)` | Wrapped by Tier 1 KEK inside KMS/HSM boundary | Destroyed only on full tenant/scope decommission |
| `Tier 3` | Subject / Epoch / Retention-Class DEK | 5-tuple `(tenant_id, scope_id, subject_id, forget_epoch_id, retention_class)` | Independent 256-bit CSPRNG key stored solely in wrapped form (`dek_origin = CSPRNG_WRAPPED`) | Irrevocably destroyed on subject Forget |

- **Non-derivation iron rule**: Every Tier-3 DEK eligible for selective cryptographic erasure MUST be generated by an approved 256-bit CSPRNG and stored exclusively in wrapped form (`dek_origin == CSPRNG_WRAPPED`). Deterministic derivation from a surviving parent KEK via NIST SP 800-108 KDF is STRICTLY FORBIDDEN, sharing a Tier-3 DEK across distinct subjects is STRICTLY FORBIDDEN, and claiming whole-database SQLCipher/LUKS keys as selective erasure boundaries MUST fail closed.

## 4. `CipherEnvelopeV1` and Five Pre-Destruction Residual Checks

Every persisted memory payload, derived summary, and encrypted index entry covered by cryptographic erasure MUST be wrapped in `CipherEnvelopeV1`:

- **Approved AEAD algorithms**: `AES_256_GCM` (strict per-DEK invocation ceiling `<= 2^30` encryptions, preserving a 2-bit safety margin below NIST SP 800-38D's `2^32` bound) or `XCHACHA20_POLY1305`. Unauthenticated modes (`CBC`, `ECB`, `OFB`, `CTR` without AEAD) MUST be rejected fail-closed.
- **Mandatory AAD binding**: Every encryption and decryption call MUST bind Additional Authenticated Data (AAD) canonically encoding `(tenant_id, scope_id, subject_id, record_id, retention_class, forget_epoch_id)` to prevent cross-subject or cross-epoch ciphertext transplantation.
- **Five mandatory pre-destruction residual checks (`5/5 PASS` required before `CRYPTO_PURGED_ATTESTED`)**:
  1. `chk_no_plaintext_replicas`: Verified scan confirming zero unencrypted plaintext copies across primary stores, derived caches, search indices, and export staging.
  2. `chk_sqlite_wal_envelope_only`: Verified that SQLite WAL historical frames contain only `CipherEnvelopeV1` ciphertexts and `PRAGMA wal_checkpoint(TRUNCATE)` has completed.
  3. `chk_runtime_mem_mlock_and_swap`: Verified that runtime plaintext DEKs reside strictly in `mlock` + `MADV_DONTDUMP` memory with `zeroize_on_drop` semantics and that OS swap is disabled or encrypted with an ephemeral boot-scoped key.
  4. `chk_zero_external_escrow_or_replica`: Verified zero external BYOK escrow copies and zero surviving multi-region KMS replicas capable of re-importing or unwrapping the target Tier-3 DEK.
  5. `chk_dek_origin_csprng_wrapped`: Verified `dek_origin == CSPRNG_WRAPPED` (non-derived from any surviving KEK).

## 5. `CryptoErasureAttestation` Schema and Fail-Closed State Machine

```text
LOGICAL_FORGET_ACTIVE
   |--[KMS key destruction scheduled / cooling window active]--> SHRED_PENDING_KMS_WINDOW
   |--[Pre-check failure or KMS error]--------------------------> ERASURE_FAILED_CLOSED

SHRED_PENDING_KMS_WINDOW
   |--[provider_state_observed == DESTROYED_CONFIRMED
   |   AND irrevocable_destroyed_at_utc != null
   |   AND 5/5 pre-checks == PASS]------------------------------> CRYPTO_PURGED_ATTESTED
   |--[Cooling window cancelled / key restored / check FAIL]----> ERASURE_FAILED_CLOSED
```

- **Required attestation fields**: `attestation_id`, `tenant_id`, `scope_id`, `subject_id`, `forget_epoch_id`, `retention_class`, `dek_id`, `dek_origin`, `erasure_state`, `provider_state_observed`, `kms_cooling_window_ends_utc`, `irrevocable_destroyed_at_utc`, `pre_checks_bitmap` (all 5 checks individually recorded as `PASS`/`FAIL`), `media_proof_claim` (`NONE` | `NIST_800_88_R2_CLEAR` | `NIST_800_88_R2_PURGE_CE`), and `attested_at_utc`.
- **Non-equivalence iron rule**: `LOGICAL_FORGET_ACTIVE` and `SHRED_PENDING_KMS_WINDOW` MUST NEVER emit `media_proof_claim = NIST_800_88_R2_PURGE_CE` or `PhysicalErasureComplete`. Any missing, stale, or `FAIL` pre-check, or `irrevocable_destroyed_at_utc == null`, MUST fail closed into `ERASURE_FAILED_CLOSED` or remain in `SHRED_PENDING_KMS_WINDOW`.

## 6. Falsifiable Red-Team Acceptance Gates (`GATE-SEC15-CE-01..06`)

| Gate ID | Verification Target | Fail-Closed Rejection Condition |
|---|---|---|
| `GATE-SEC15-CE-01` | Blast radius & non-derivation | Reject any schema or config using shared cross-subject DEK, whole-DB SQLCipher/LUKS key as selective boundary, or KDF-derived DEK (`dek_origin != CSPRNG_WRAPPED`). |
| `GATE-SEC15-CE-02` | AEAD & AAD binding | Reject any non-AEAD cipher (`CBC`/`ECB`/`OFB`), unbounded `AES_256_GCM` counter (`> 2^30`), or missing 6-field AAD binding. |
| `GATE-SEC15-CE-03` | Five pre-destruction residual checks | Block `NIST_800_88_R2_PURGE_CE` if any of the 5 checks (plaintext scan, WAL envelope + checkpoint, `mlock`/swap, zero escrow/multi-region replica, `CSPRNG_WRAPPED`) is absent or `FAIL`. |
| `GATE-SEC15-CE-04` | KMS cooling-window non-equivalence | Keep state at `SHRED_PENDING_KMS_WINDOW` whenever provider reports `PendingDeletion`/`DESTROY_SCHEDULED` or `irrevocable_destroyed_at_utc == null`; never emit `CRYPTO_PURGED_ATTESTED`. |
| `GATE-SEC15-CE-05` | Zero-overlap & invariant boundary | Confirm zero overlap with `#3382`/`#3404`/`#3405`/`#3444`, invariant references strictly within `I-01`–`I-24`, and zero runtime code or CI script edits. |
| `GATE-SEC15-CE-06` | Bilingual parity (`I-23`/`I-24`) | Verify 100% field, state-machine, and gate-ID parity across root, `docs/en/`, and `docs/zh-CN/` mirrors with exact `Source revision` blob SHA. |

## 7. Primary Normative References

- NIST SP 800-88 Rev. 2: *Guidelines for Media Sanitization* (2025)
- IEEE Std 2883-2022: *Standard for Sanitizing Storage*
- Wei et al. (USENIX FAST '11): *Reliably Erasing Data From Flash-Based Solid State Drives*
- Reardon, Basin, Čapkun (IEEE S&P '13): *SoK: Secure Data Deletion*
- AWS KMS `ScheduleKeyDeletion` API (7–30 day pending window) & Cryptographic Details
- Google Cloud KMS: *Destroy and Restore Key Versions*
- NIST SP 800-38D (*GCM IV Ceiling*) & NIST SP 800-108 Rev. 1 (*KDF*)
- SQLite `PRAGMA` (`secure_delete`, `wal_checkpoint`) & SQLCipher Design
