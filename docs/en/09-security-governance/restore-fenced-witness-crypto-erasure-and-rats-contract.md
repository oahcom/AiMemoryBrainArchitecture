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
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror of canonical contract resolving Issue #3271 (SEC9-06); runtime verification remains OPEN/Unverified."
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
    canonical_status: "Non-Canonical"
    canonical_scope: "RESTORE_FENCED witness alignment, 4-layer DEK cryptographic erasure, RFC 9334 RATS attestation, and D3 encrypted vector retrieval tiers"
    canonical_scope_id: "security-governance/restore-fenced-witness-crypto-erasure-rats"
    canonical_scope_keywords:
      - "security-governance"
      - "restore-fenced"
      - "crypto-erasure"
      - "rats-attestation"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "09-security-governance/restore-fenced-witness-crypto-erasure-and-rats-contract.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/restore-fenced-witness-crypto-erasure-and-rats-contract.md"
  steward: "Owner I (anti-rollback Witness, KMS/RATS & Forget governance), Owner D (canonical Fence/Cursor), & Owner F (D3 encrypted vector retrieval); no tenth Owner outside Owners A–I"
---
# Restore-Fenced Witness Alignment, 4-Layer DEK Crypto-Erasure, and TEE RATS Contract

- Source: [Canonical root-level source document](../../../09-security-governance/restore-fenced-witness-crypto-erasure-and-rats-contract.md)
- Source revision: bf35770ecee91798ab820d978933f58a72b359ce
- Chinese counterpart: [RESTORE_FENCED 见证对齐、四层 DEK 密码学擦除与 TEE RATS 契约](../../zh-CN/09-security-governance/restore-fenced-witness-crypto-erasure-and-rats-contract.md)
- Status: Under-Review (Pure-Arch normative contract for Issue `#3271` / `SEC9-06`; runtime verification remains `OPEN/Unverified`)
- Invariants: `I-01`, `I-13`, `I-16`, `I-20`, `I-22` (no new canonical invariants; bilingual & metadata parity governed by `GOV-DOC-001` / `GOV-DOC-002`).

## 1. Alignment to `#3188` Five-Stage `RESTORE_FENCED` Witness & Stage Order

This standalone contract bridges `09-security-governance/` with `10-storage-consistency/unified-forget-restore-fenced-witness-contract.md` (`#3188`) without modifying in-flight hot files:
1. **Five Domains & Five-Stage `RESTORE_FENCED`**: All Layer-09 anti-rollback policies adopt domains `D1` (including `D1.b`) through `D5`, five-stage `RESTORE_FENCED`, and explicit terminal split between `DEGRADED_FENCED` (witness temporarily unavailable, read/write fenced fail-closed) and `ABORTED_ROLLBACK_DETECTED` (rollback proven, permanent quarantine). Binary `QUARANTINED`/`Active` transitions are superseded.
2. **Dual Monotonic Namespaces**: Never compare global witness state against per-scope fence counters. Every witness check binds `(witness_epoch, fence_scope_key, fence_generation)` separately so concurrent multi-partition forgets cannot trigger false rollback aborts (`I-16`).
3. **Unified Forget Stage Order**: Canonical stage progression is frozen as `Requested -> Authorized -> BarrierDenied & InventorySealed -> SuppressionEstablished -> TargetErasureCompleted -> GlobalEvidenceSealed`. Earlier contradictory orderings (`SuppressionCommitted -> InventorySealed`) are superseded.
4. **NV Counter Reconciliation with `ADR-TEC-010`**: Desktop/Local-First deployments MUST NOT assume OS-generic TPM 2.0 NV monotonic counters (`ADR-TEC-010`); they use authenticated external witness checkpoints or append-only transparency logs. Cloud TEE/CVM deployments use externalized monotonic witness counters (CVM-STORE model) bound to RATS attestation.

## 2. Unified Witness & Completion Evidence Envelope (`aimba.sec9-06.forget-witness-evidence/1.0.0`)

Every compliant Forget/Restore adjudication emits a single RFC 8785 JCS-canonicalized envelope signed under `AIMBA-TRUST-CHAIN` (`Ed25519 | EcdsaP256Fixed`):
- `operation_identity`: `forget_operation_id`, `tenant_id`, `scope_ref`, `initiated_at_utc`.
- `authority_and_witness_tuple`: `witness_epoch`, `fence_scope_key`, `fence_generation`, `permission_epoch`, `state_digest`.
- `five_domain_receipts`: Mandatory structured receipts for `D1` (incl. `D1.b`), `D2`, `D3`, `D4`, and `D5`; missing any domain receipt fails closed.
- `rats_attestation` (IETF RFC 9334 Attester / Verifier / Relying Party split): `attester_tee_type` (`AMD_SEV_SNP | INTEL_TDX | AWS_NITRO | NONE_LOCAL`), `hypervisor_in_tcb` (MUST be `true` when `AWS_NITRO`), `freshness_nonce = sha256(witness_epoch || state_digest)`, and `attestation_result_signature` from an independent Verifier.
- `crypto_erasure_certificate` (NIST SP 800-88 Rev. 2): `standard: "NIST-SP-800-88r2"`, `method: "PURGE_CRYPTO_ERASE"`, `key_scope_id`, `destroyed_key_epoch`, plus **separate** `verification` (execution proof) and `validation` (independent confidentiality acceptance) signatures.

## 3. Four-Layer Key Hierarchy, D3 Encrypted Retrieval Tiers & Target Classes 10–12

1. **Four-Layer Key Hierarchy**: `L0 Root KEK (HSM/KMS) -> L1 Tenant KEK -> L2 Scope/Partition KEK -> L3 Per-Scope/Per-Memory DEK` (derived via HKDF; AEAD AAD MUST bind `tenant_id || partition_id || target_digest || version` to block cross-scope ciphertext transplant, `I-13`/`I-20`).
2. **D3 `vector_index` Three-Tier Encrypted Retrieval Profiles (`I-22`)**:

| Tier | Deployment Profile | Protection Mechanism | Expected Overhead / Latency | Erasure Path |
|---|---|---|---|---|
| `Tier-0` | Local-First | Envelope encryption at rest (L3 DEK + AAD) | Baseline local I/O | L3 DEK zeroization + index compaction |
| `Tier-1` | Cloud Confidential | TEE/CVM Sealed Segment HNSW (SEV-SNP/TDX, MemTrust-class) | `< 20%` throughput overhead | L2/L3 KEK/DEK purge + RATS-attested segment drop |
| `Tier-2` | Zero-Trust Cloud | Oblivious HNSW + Ring ORAM (Compass-class) | `~0.6–1.3 s` query latency | L3 DEK purge + client ORAM stash zeroization |

3. **Target Inventory Blind-Spot Closure (Classes 10–12)**: Global target inventories MUST include **Class 10** (`KMS/DEK key custody & wrapped-key caches`), **Class 11** (`TEE/CVM sealed memory segments & RATS attestation caches`), and **Class 12** (`encrypted/ORAM client stash & local query buffers`).

## 4. Falsifiable CI & Compliance Gates (`CI-SEC9-06-01..04`)

- **`CI-SEC9-06-01` (Cross-Spec `#3188` Parity)**: Verify Layer-09 and Layer-05 (`phase-3.8.1`) explicitly reference `unified-forget-restore-fenced-witness-contract.md` with zero contradictory stage ordering.
- **`CI-SEC9-06-02` (Envelope Negative Gate)**: Reject 100% of envelopes missing any `D1`–`D5` receipt, declaring `AWS_NITRO` with `hypervisor_in_tcb != true`, lacking independent `validation` signature, or omitting `witness_epoch` from `freshness_nonce`.
- **`CI-SEC9-06-03` (Key Hierarchy & `ADR-TEC-010` Parity)**: Assert zero contradiction with `ADR-TEC-010` on desktop NV counters and require AEAD AAD + key-destruction bindings across all D3 tiers.
- **`CI-SEC9-06-04` (Bilingual Parity)**: Verify 100% EN/zh-CN semantic & metadata parity (`GOV-DOC-001` / `GOV-DOC-002`).
