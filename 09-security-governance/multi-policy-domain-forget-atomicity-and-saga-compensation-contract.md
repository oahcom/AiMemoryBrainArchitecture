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
        - "Issue #3581 (SEC19-01): MultiDomainForgetBarrierEnvelope, CrossDomainPrepareAndQuarantineState, and MultiDomainSagaCompensationReceipt"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3581 (SEC19-01); runtime conformance remains OPEN/Unverified."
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
    canonical_status: "Candidate"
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
    source: null
    en: "docs/en/09-security-governance/multi-policy-domain-forget-atomicity-and-saga-compensation-contract.md"
    zh-CN: "docs/zh-CN/09-security-governance/multi-policy-domain-forget-atomicity-and-saga-compensation-contract.md"
  steward: "Owner I (Primary: Security/Auth), Owner D, Owner E, Owner F, Owner G, Owner H, Owner A"
---

# Multi-PolicyDomain Forget Trust-Root Signatures and Forward-Only Saga Compensation Contract (`SEC19-01`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3581` / `SEC19-01`)
> **Authority & Boundaries**: Complements `03-memory-brain/forget-fence-operation-and-publication-gate.md` (§Phase 3.6.2 — D exact-version acceptance of JF-10 prepared participant ↔ COC bridge, §D-owned accepted semantics) and `09-security-governance/README.md` via deferred Stage-2 back-links for zero file collision. Zero-overlap delegation: `SR22-02` (`#3525`, Owner D) owns logical coordinator & `D36`/`JF10-01..13`; `SEC17-01` (`#3496`) owns single-domain `PublishDerivedIfFenceCurrent`; `SEC16-05` (`#3488`) owns Phase-2 partitioned `PermissionEpoch`. Strictly binds to `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`; does **not** introduce `I-25`.

## 1. `MultiDomainForgetBarrierEnvelope` (`I-13`, `I-20`, `I-22`)

- **Normative Fields**: `barrier_id`, `initiator_domain_id`, `participant_domains[]` (`domain_id`, `role ∈ {SOURCE, DERIVED_SINK, SHARED_INDEX}`, `required_min_fence_epoch`, `required_min_perm_epoch`), `target_lineage_root_ids[]`, `cross_domain_edge_digests[]` (atomic purge of shared descriptors & cross-edges defending `CVE-2026-35172` resurrection), `fence_epoch_vector`, strictly monotonic `barrier_fencing_token`, `coordinator_epoch`, `[TO_VALIDATE]` timing/fanout caps (`prepare_deadline_ms`, `quarantine_hold_lease_ms`, `max_participant_fanout`), and Owner I trust-root `signature_bundle`.

## 2. `CrossDomainPrepareAndQuarantineState` (8-State Forward-Only Machine)

- **State Transitions**: `INIT -> PREPARING -> QUARANTINED_PREPARED -> {QUARANTINE_HOLD_FAIL_CLOSED | COMMITTING | COMPENSATING_FORWARD} -> SEALED_FORGOTTEN` (`ABORTED_PRE_QUARANTINE` permitted ONLY prior to `QUARANTINED_PREPARED`).
- **Irreversibility & Observer Roll-Forward**: Rolling back from `QUARANTINED_PREPARED` to a readable state is strictly forbidden (`I-20`). On coordinator crash, any observer holding the signed envelope MAY drive observer-verifiable roll-forward quarantine.
- **Vector Dominance Check**: Cross-domain derived publication MUST satisfy `V_pub[d] >= V_barrier[d] && token_pub > barrier_fencing_token_sealed`.

## 3. `MultiDomainSagaCompensationReceipt` & 8 Fail-Closed Error Codes

- **Receipt Fields**: `final_outcome ∈ {ATOMIC_SEALED_ALL_DOMAINS, FORWARD_COMPENSATED_TOMBSTONE, DEGRADED_PERMANENT_QUARANTINE}`, `domain_proofs[]`, `resurrection_detected: false`, `audit_hash_chain_prev`.
- **Error Codes**: `ERR_MPD_ENVELOPE_SIG_INVALID`, `ERR_MPD_PARTICIPANT_SET_INCOMPLETE`, `ERR_MPD_QUORUM_PREPARE_TIMEOUT`, `ERR_MPD_COORDINATOR_EPOCH_STALE`, `ERR_MPD_PARTITION_FAIL_CLOSED`, `ERR_MPD_STALE_LINEAGE_VECTOR`, `ERR_MPD_RESURRECTION_ATTEMPT_BLOCKED`, `ERR_MPD_RECEIPT_PROOF_MISMATCH`.

## 4. Falsifiable Acceptance Gates (`GATE-SEC19-01-01`..`06`)

- `GATE-SEC19-01-01`: Unsigned envelope or omitted `SHARED_INDEX` participant returns `ERR_MPD_ENVELOPE_SIG_INVALID` / `ERR_MPD_PARTICIPANT_SET_INCOMPLETE`.
- `GATE-SEC19-01-02`: Coordinator crash + partition at `QUARANTINED_PREPARED` yields 0 readable rollbacks and rolls forward to `QUARANTINE_HOLD_FAIL_CLOSED` / `SEALED_FORGOTTEN`.
- `GATE-SEC19-01-03`: `CVE-2026-35172` cross-domain shared-digest read after Domain A forget confirms atomic `cross_domain_edge_digests` purge and 0 resurrection (`ERR_MPD_RESURRECTION_ATTEMPT_BLOCKED`).
- `GATE-SEC19-01-04`: Stale `fence_epoch_vector` or old `barrier_fencing_token` in late cross-domain publish triggers `ERR_MPD_STALE_LINEAGE_VECTOR`.
- `GATE-SEC19-01-05`: Split-brain replay with stale `coordinator_epoch` returns `ERR_MPD_COORDINATOR_EPOCH_STALE`.
- `GATE-SEC19-01-06`: Bilingual `docs/en/` & `docs/zh-CN/` parity and back-link consistency pass (`I-23`/`I-24`).
