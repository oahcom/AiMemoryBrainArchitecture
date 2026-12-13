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
        - "Issue #3581 (SEC19-01): English mirror of multi-PolicyDomain forget trust-root signatures and forward-only saga compensation contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3581 (SEC19-01); runtime verification remains OPEN/Unverified."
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
    canonical_scope: "Cross-domain trust-root barrier envelope, Zanzibar fence_epoch_vector dominance, shared descriptor purge (CVE-2026-35172), and 8-state forward-only saga compensation"
    canonical_scope_id: "security-governance/multi-policy-domain-forget-atomicity-saga"
    canonical_scope_keywords:
      - "multi-domain-forget"
      - "trust-root-signature"
      - "forward-only-saga"
      - "cve-2026-35172"
      - "sec19-01"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "09-security-governance/multi-policy-domain-forget-atomicity-and-saga-compensation-contract.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/multi-policy-domain-forget-atomicity-and-saga-compensation-contract.md"
  steward: "Owner I (Primary: Security/Auth), Owner D, Owner E, Owner F, Owner G, Owner H, Owner A"
---

# Multi-PolicyDomain Forget Trust-Root Signatures and Forward-Only Saga Compensation Contract (`SEC19-01`)

- Source: [09-security-governance/multi-policy-domain-forget-atomicity-and-saga-compensation-contract.md](../../../09-security-governance/multi-policy-domain-forget-atomicity-and-saga-compensation-contract.md)
- Source revision: cf5927896e573721ed9ebeb9d45a59705c22d9a7
- Chinese counterpart: [多 PolicyDomain 遗忘信任根签名与前滚无复活 Saga 补偿安全契约](../../zh-CN/09-security-governance/multi-policy-domain-forget-atomicity-and-saga-compensation-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3581` / `SEC19-01`; binds to `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`).

## 1. Barrier Envelope & 8-State Forward-Only Machine

- `MultiDomainForgetBarrierEnvelope` binds `participant_domains[]` (`SOURCE | DERIVED_SINK | SHARED_INDEX`), `cross_domain_edge_digests[]` (defending `CVE-2026-35172`), `fence_epoch_vector`, `barrier_fencing_token`, `coordinator_epoch`, `[TO_VALIDATE]` caps, and Owner I `signature_bundle`.
- `CrossDomainPrepareAndQuarantineState` enforces irreversible forward-only transitions from `QUARANTINED_PREPARED` (`ABORTED_PRE_QUARANTINE` permitted ONLY earlier); rolling back to a readable state is strictly forbidden (`I-20`). On coordinator crash, any observer holding the signed envelope MAY drive observer-verifiable roll-forward quarantine.
- Cross-domain derived publication MUST satisfy `V_pub[d] >= V_barrier[d] && token_pub > barrier_fencing_token_sealed`.

## 2. Saga Receipt, 8 Error Codes & Gates (`GATE-SEC19-01-01`..`06`)

- `MultiDomainSagaCompensationReceipt` (`resurrection_detected: false`, `audit_hash_chain_prev`) + 8 `ERR_MPD_*` codes (`ENVELOPE_SIG_INVALID`, `PARTICIPANT_SET_INCOMPLETE`, `QUORUM_PREPARE_TIMEOUT`, `COORDINATOR_EPOCH_STALE`, `PARTITION_FAIL_CLOSED`, `STALE_LINEAGE_VECTOR`, `RESURRECTION_ATTEMPT_BLOCKED`, `RECEIPT_PROOF_MISMATCH`).
- `GATE-SEC19-01-01..06` verify signature/participant checks, crash roll-forward, `CVE-2026-35172` zero resurrection, vector dominance, stale coordinator rejection, and `I-23`/`I-24`.
