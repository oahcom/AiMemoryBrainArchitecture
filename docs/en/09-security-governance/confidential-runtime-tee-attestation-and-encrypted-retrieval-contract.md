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
        - "AID-2027-402; candidate Pure-Arch companion contract; no normative Owner approval asserted"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate Pure-Arch companion contract for Issue #3449 (SEC15-04, Phase 2 Readiness); Owner approval and implementation verification are pending."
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
    canonical_scope: "SEC15-04 Phase 2 Readiness confidential runtime TEE remote attestation (RFC 9334 RATS), anti-forking CloudExternalWitness CAS binding, and encrypted retrieval leakage profile governance contract"
    canonical_scope_id: "security-governance/confidential-runtime-tee-attestation-and-encrypted-retrieval-contract"
    canonical_scope_keywords:
      - "tee-attestation"
      - "rfc-9334-rats"
      - "anti-forking-witness"
      - "encrypted-retrieval-leakage"
      - "sec15-04"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/confidential-runtime-tee-attestation-and-encrypted-retrieval-contract.md"
---

# Confidential Runtime TEE Remote Attestation, Anti-Forking Witness Binding, and Encrypted Retrieval Leakage Profile Contract (SEC15-04, Phase 2 Readiness)

- Source: [Normative source specification](../../../09-security-governance/confidential-runtime-tee-attestation-and-encrypted-retrieval-contract.md)
- Source revision: 1f9d595716860d5e71d066db431a8b56ddf7fa0f

> **Candidate Pure-Arch Companion Contract (`PHASE_2_READINESS`)**: Pending Owner adjudication. Strictly non-blocking for Phase 1 local baseline freeze. Strictly preserves frozen invariants `I-01`–`I-24`; modifies zero `crates/**` or CI scripts.

## 1. Scope, Phase 2 Readiness Boundary, and Baseline Anchors

This Pure-Arch companion contract closes Issue `#3449` (`SEC15-04`, Parent Umbrella `#1872`) by formalizing Data-in-Use security controls for cloud and hybrid AIMBA deployments: IETF RATS RFC 9334 remote attestation-gated key release, anti-forking `CloudExternalWitness` CAS binding, and an `I-22`-bound encrypted retrieval leakage profile governance table.

- **Phase 2 non-blocking declaration**: Strictly classified as `PHASE_2_READINESS`; does not block Phase 1 edge/local baseline freeze.
- **Anchored upstream baselines (Stage 2 back-link targets, untouched in Stage 1)**:
  - `09-security-governance/security-and-identity-overview.md` (L154)
  - `09-security-governance/forget-anti-rollback-recovery-addendum.md` (L79–82)
  - `09-security-governance/forget-retention-backup-and-erasure-policy.md` (L182, L194–200)
- **Zero-overlap boundary**: Does not duplicate `#3380` (Witness quorum consensus), `#3382` (KMS rotation orchestration), or `SEC15-01` (at-rest cryptographic erasure key hierarchy).
- **Mapped invariants (`I-01`–`I-24`)**: `I-13` (confidential scope isolation under untrusted cloud hosts), `I-20` (preventing TEE state forking from resurrecting forgotten memory), `I-22` (binding confidential compute latency/RAM/bandwidth overhead budgets to hardware declarations), `I-23`/`I-24` (bilingual semantic and structural parity).
- **Owners**: Primary Owner `Owner I` (Security / Auth / Isolation); Co-Owners `Owner D` (Memory Brain / ForgetFence), `Owner F` (Memory Runtime), `Owner G` (Storage / Context), `Owner A` (System Architecture).

## 2. `TeeAttestationEvidence` and Attestation-Gated Key Release (RFC 9334 RATS)

Initial KMS key release for `SEC15-01` data-encryption keys MUST follow the IETF RATS (RFC 9334) **Background-Check Model** (Verifier validates live hardware evidence before KMS releases wrapped keys). The **Passport Model** is permitted strictly for intra-cluster RA-TLS session renewal with `max_passport_ttl_s <= 300`.

### 2.1 Mandatory `TeeAttestationEvidence` Fields

| Field | Normative Constraint | Failure Code |
| --- | --- | --- |
| `tee_platform` | Enum `{INTEL_TDX, AMD_SEV_SNP, AWS_NITRO_ENCLAVE, APPLE_PCC_PROFILE}` | `ATTESTATION_UNVERIFIED` |
| `mrtd` / `rtmr[0..3]` | Exact match against allowlisted signed build measurements | `MEASUREMENT_MISMATCH` |
| `policy_manifest_digest` | SHA-256 digest of active AIMBA security policy manifest | `MEASUREMENT_MISMATCH` |
| `cpu_svn_min` | Minimum acceptable hardware/microcode Security Version Number | `TCB_OUT_OF_DATE` |
| `tcb_status_allowed` | Strictly `["UpToDate"]`; out-of-date or revoked TCBs rejected | `TCB_OUT_OF_DATE` |
| `debug_disabled` | MUST be `true`; debug-enabled enclaves unconditionally rejected | `DEBUG_MODE_FORBIDDEN` |
| `unattested_migration_disabled` | MUST be `true`; unattested live migration forbidden | `ATTESTATION_UNVERIFIED` |
| `verifier_nonce` | `>= 256-bit` CSPRNG challenge, `nonce_ttl_s <= 60`, burned on first use | `NONCE_EXPIRED_OR_REPLAYED` |
| `report_data_binding` | `H(verifier_nonce || ephemeral_wrapping_pubkey || enclave_session_id)` | `KEY_BINDING_MISMATCH` |

### 2.2 Fail-Closed KMS Key Release Rules

1. KMS MUST wrap released `SEC15-01` keys exclusively under the attested `ephemeral_wrapping_pubkey` bound in `report_data_binding`.
2. Any verification failure or Verifier outage (`VERIFIER_UNAVAILABLE`) MUST fail closed. Falling back to unattested host execution or plaintext host decryption is strictly forbidden.

## 3. Anti-Forking `TeeWitnessBinding` and `CloudExternalWitness` Enforcement

Hardware TEEs alone cannot stop a malicious cloud hypervisor from cloning a pre-Forget VM snapshot and replaying forgotten memory after `ForgetFence` commits. Every confidential enclave MUST bind its active state to `CloudExternalWitness` (consuming `#3380` quorum receipts).

### 3.1 `TeeWitnessBinding` Fields

- `enclave_session_id`: Unique attested enclave session identifier.
- `enclave_session_pubkey`: Ephemeral signing key generated inside the enclave.
- `witness_epoch_counter`: Strictly monotonic Compare-And-Swap (CAS) counter maintained by `CloudExternalWitness`.
- `forget_fence_epoch`: Latest committed `ForgetFence` generation acknowledged by the enclave.
- `state_merkle_root`: Cryptographic root of active in-enclave memory and index state.
- `witness_quorum_receipt`: Signed quorum receipt from `#3380` attesting the CAS transition.
- `lease_ttl_s`: Mandatory liveness lease upper bound `<= 30` seconds.

### 3.2 Fork Detection and Partition Fail-Closed Rules

1. Every `ForgetFence` commit and state checkpoint MUST execute an atomic CAS advancing `witness_epoch_counter`.
2. If CAS fails due to a stale epoch (indicating host snapshot cloning or state forking), the enclave MUST immediately zeroize all in-RAM keys and halt serving with `TEE_STATE_FORK_DETECTED` / `PRE_FORGET_REPLAY_REJECTED`.
3. If the enclave is network-partitioned from `CloudExternalWitness` beyond `lease_ttl_s` (`<= 30s`), it MUST automatically halt serving with `WITNESS_LEASE_EXPIRED` and refuse memory reads.

## 4. Encrypted Retrieval Leakage Profile Governance (`I-22` Overhead Binding)

Because iterative vector inversion (`Vec2Text`) recovers up to 92% of 32-token source text and PII from dense embeddings, plaintext vectors on untrusted hosts are equivalent to plaintext PII.

### 4.1 Explicitly Forbidden Schemes (`LEAKAGE_SCHEME_FORBIDDEN`)

For high-sensitivity, `RESTRICTED`, and PII scopes, the following schemes are unconditionally **FORBIDDEN** at admission time (`LEAKAGE_SCHEME_FORBIDDEN`):

- Raw Order-Preserving Encryption (OPE) and Order-Revealing Encryption (ORE) (`L3`/`L4` leakage).
- Unpadded deterministic or distance-preserving vector encryption (`L3`/`L4` leakage).
- Unpadded `TIER_B` coarse-index configurations lacking mandatory dummy padding.

### 4.2 Permitted Deployment Tiers and `I-22` Ceilings

| Tier | Mechanism | Leakage Profile | `I-22` Hardware Overhead Ceiling | Scope Restriction |
| --- | --- | --- | --- | --- |
| `TIER_A_PLAINTEXT_IN_TEE` (Cloud Default) | HNSW/BM25 executed inside attested TEE RAM | `L0`/`L1` | P99 latency `<= +15%`, RAM `<= 1.25x` | Permitted for all sensitivity classes including `RESTRICTED` |
| `TIER_B_CLIENT_ENCRYPTED_COARSE_INDEX` | Client AEAD + salted coarse IVF buckets + mandatory dummy padding + `epoch_rebucket <= 7d` | `L1` | P99 latency `<= +35%`, bandwidth `<= 2.0x` | **Forbidden** for `RESTRICTED` unless paired with TEE reranking |
| `TIER_C_OBLIVIOUS_OR_HE_EXPERIMENTAL` | Path ORAM `O(log N)` or FHE | `L0` | Requires explicit `I-22` performance exemption | Experimental / regulated high-assurance opt-in |

## 5. Falsifiable Red-Team Acceptance Gates (`GATE-SEC15-TEE-01..06`)

1. **`GATE-SEC15-TEE-01` (Measurement & Debug Tamper Rejection)**: Flip 1 bit in `mrtd`/`rtmr` or set `debug_disabled: false`; KMS MUST reject key release 100% with `MEASUREMENT_MISMATCH` or `DEBUG_MODE_FORBIDDEN`.
2. **`GATE-SEC15-TEE-02` (Stale TCB & Verifier Outage Fail-Closed)**: Inject `tcb_status: OutOfDate` or disconnect the Verifier; system MUST fail closed 100% (`TCB_OUT_OF_DATE` / `VERIFIER_UNAVAILABLE`) with zero fallback to unattested host decryption.
3. **`GATE-SEC15-TEE-03` (Nonce Replay & Key-Binding Substitution)**: Replay an expired `verifier_nonce` or substitute `ephemeral_wrapping_pubkey`; Verifier/KMS MUST reject 100% with `NONCE_EXPIRED_OR_REPLAYED` or `KEY_BINDING_MISMATCH`.
4. **`GATE-SEC15-TEE-04` (Pre-Forget Snapshot Fork Replay)**: Clone pre-Forget TEE snapshot B, commit `ForgetFence` on instance A, then boot B; B MUST trigger `TEE_STATE_FORK_DETECTED` / `PRE_FORGET_REPLAY_REJECTED` within `lease_ttl_s` or on CAS write and return `0` forgotten records.
5. **`GATE-SEC15-TEE-05` (Forbidden Leakage Scheme Admission Block)**: Attempt to register OPE/ORE, unpadded distance-preserving vector encryption, or unpadded `TIER_B` on a sensitive scope; admission gate MUST reject 100% with `LEAKAGE_SCHEME_FORBIDDEN`.
6. **`GATE-SEC15-TEE-06` (Governance & Bilingual Parity)**: Verify `I-22` overhead declarations, Phase 1 non-blocking classification (`PHASE_2_READINESS`), `I-01`–`I-24` preservation, and 1:1 `docs/{en,zh-CN}/` parity (`I-23`/`I-24`).

## 6. Primary References

- IETF — RFC 9334: Remote ATtestation procedureS (RATS) Architecture
- Confidential Computing Consortium — Why Is Attestation Required for Confidential Computing?
- Intel — Intel TDX Module 1.5 Base Architecture Specification
- AMD — SEV-SNP Firmware ABI Specification (56860)
- AWS — AWS Nitro Enclaves KMS Attestation & AWS KMS Cryptographic Attestation
- Apple — Private Cloud Compute Security Guide
- Morris et al. (EMNLP 2023) — Text Embeddings Reveal (Almost) As Much As Text (`Vec2Text`)
- Grubbs et al. (IEEE S&P 2017) — Leakage-Abuse Attacks Against Order-Revealing Encryption
- Cash et al. (ACM CCS 2015) — Leakage-Abuse Attacks Against Searchable Encryption
- Matetic et al. (USENIX Security 2017) — ROTE: Rollback Protection for Trusted Execution
- Angel et al. (OSDI 2023) — Nimble: Rollback Protection for Confidential Cloud Services
