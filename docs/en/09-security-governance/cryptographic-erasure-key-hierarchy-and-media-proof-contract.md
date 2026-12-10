---
document_metadata:
  domain: "security-governance"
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
        - "Issue #3446 (SEC15-01 / ADR-TEC-010): English mirror of cryptographic erasure 3-tier key hierarchy and media proof contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3446 (SEC15-01); runtime verification remains OPEN/Unverified."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "Cryptographic erasure 3-tier key hierarchy, non-derived subject DEK, envelope pre-checks, and media-grade attestation contract"
    canonical_conflict_status: "None"
    normative_status: "Normative"
  bilingual_counterpart:
    source: "09-security-governance/cryptographic-erasure-key-hierarchy-and-media-proof-contract.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/cryptographic-erasure-key-hierarchy-and-media-proof-contract.md"
  steward: "Owner I (Primary: Security/Auth), Owner D, Owner G, Owner F, Owner A"
---

- Source: [Normative source specification](../../../09-security-governance/cryptographic-erasure-key-hierarchy-and-media-proof-contract.md)
- Source revision: 01529cf7a20d97ad4c7d284c4f2e876592cd7c24

# Cryptographic Erasure 3-Tier Key Hierarchy, Non-Derived Subject DEK & Media Proof Contract (SEC15-01)

## 1. Scope, Authority & Zero-Overlap Boundaries
- **Closure**: Stage 1 zero-collision normative contract closing `ADR-TEC-010` (`SEC15-01`) with a 3-tier cryptographic erasure key hierarchy, non-derived subject-level DEK mandate, envelope encryption pre-checks, and media-grade `CryptoErasureAttestation`.
- **Deferred Stage 2 Backlinks**: Post-merge index backlinks will connect `09-security-governance/forget-retention-backup-and-erasure-policy.md` (retention and cryptographic-erasure sections), `09-security-governance/forget-anti-rollback-recovery-addendum.md` (anti-rollback recovery section), and `13-engineering-decisions/decision-register.md` (`ADR-TEC-010`).
- **Zero-Overlap Boundaries**: Does not overlap with `#3382` (Phase 2 KMS rotation/federation), `#3404` (Phase 1 signing key versions/grace), `#3405` (backup erasure scheduling), or `#3444` (vector/lexical index compaction).
- **Legal Hold Decoupling (`SEC15-06`)**: Online records use this 3-tier key tree; records entering `SEC15-06` Track 2 `HOLD_QUARANTINED` MUST re-encrypt only the minimal compliance slice into a physically/logically isolated `kms-legal-hold-isolated` domain and destroy it independently upon release.
- **Owners**: **Owner I** (primary); co-owners: **Owner D**, **Owner G**, **Owner F**, **Owner A**.
- **Invariants**: `I-01`, `I-13`, `I-16`, `I-20`, `I-23`, `I-24`.

## 2. Three-Tier Key Hierarchy & Non-Derivation Mandate
- **Key Tree**:
  - `Tier 1 Root/Master KEK`: HSM / FIPS 140-3 L3+ non-exportable; MUST NOT directly encrypt business payloads.
  - `Tier 2 Tenant/Scope KEK`: 1:1 isolated per `(tenant_id, scope_id)`.
  - `Tier 3 Subject/Epoch/Retention-Class DEK`: isolated per 5-tuple `(tenant_id, scope_id, subject_id, forget_epoch_id, retention_class)`.
- **Non-Derivation Red Line**: Every Tier-3 DEK supporting selective erasure MUST be an independent 256-bit CSPRNG key stored solely in wrapped form (`dek_origin = CSPRNG_WRAPPED`). Deterministic KDF derivation (SP 800-108) from any surviving parent KEK, cross-subject DEK sharing, and substituting whole-database SQLCipher/LUKS keys for selective erasure boundaries are strictly forbidden.

## 3. `CipherEnvelopeV1` & Five Mandatory Destruction Pre-Checks
- **AEAD Envelope**: Algorithms are restricted to `AES_256_GCM` (capped at `<= 2^30` encryptions per DEK, leaving 2-bit margin below NIST SP 800-38D `2^32`) or `XCHACHA20_POLY1305`. Non-authenticated modes (CBC/ECB/OFB) are forbidden. AAD MUST bind `(tenant_id, scope_id, subject_id, record_id, retention_class, forget_epoch_id)`.
- **Five Pre-Checks (5/5 Required for `CRYPTO_PURGED_ATTESTED`)**: (1) zero plaintext copy scan; (2) write-ahead journal ciphertext-only envelope verification plus full journal-truncation checkpoint; (3) runtime plaintext DEK protected via `mlock` + `MADV_DONTDUMP` + `zeroize_on_drop` with swap disabled or ephemeral-key encrypted; (4) zero external escrow/BYOK re-import and zero surviving multi-region replicas; (5) `dek_origin == CSPRNG_WRAPPED` verification.

## 4. `CryptoErasureAttestation` & Fail-Closed State Machine
- **State Machine**: `LOGICAL_FORGET_ACTIVE -> SHRED_PENDING_KMS_WINDOW -> CRYPTO_PURGED_ATTESTED | ERASURE_FAILED_CLOSED`. Transition to `CRYPTO_PURGED_ATTESTED` is allowed ONLY when `provider_state_observed == DESTROYED_CONFIRMED`, `irrevocable_destroyed_at_utc != null`, and all 5 pre-checks are `PASS`.
- **Non-Equivalence Rule**: `LOGICAL_FORGET_ACTIVE` and `SHRED_PENDING_KMS_WINDOW` (e.g., AWS KMS 7–30 day `PendingDeletion` or GCP KMS `DESTROY_SCHEDULED`) MUST NEVER be reported as `NIST_800_88_R2_PURGE_CE` or `PhysicalErasureComplete`.

## 5. Falsifiable Red-Team Verification Gates
- `GATE-SEC15-CE-01`: 5-tuple Tier-3 DEK and `dek_origin == CSPRNG_WRAPPED` enforced; shared DB DEK or KDF-derived DEK fails closed.
- `GATE-SEC15-CE-02`: Non-authenticated modes (CBC/ECB/OFB), unbounded GCM counts, or missing subject AAD bindings rejected.
- `GATE-SEC15-CE-03`: Any missing or `FAIL` result among the 5 pre-checks blocks issuance of `NIST_800_88_R2_PURGE_CE`.
- `GATE-SEC15-CE-04`: `PendingDeletion` / `DESTROY_SCHEDULED` or `irrevocable_destroyed_at_utc == null` stays in `SHRED_PENDING_KMS_WINDOW` and never returns `CRYPTO_PURGED_ATTESTED`.
- `GATE-SEC15-CE-05`: Zero overlap with `#3382`/`#3404`/`#3405`/`#3444`, strictly `I-01..I-24`, zero code/script changes.
- `GATE-SEC15-CE-06`: 100% EN/zh-CN mirror parity (`I-23`/`I-24`).
