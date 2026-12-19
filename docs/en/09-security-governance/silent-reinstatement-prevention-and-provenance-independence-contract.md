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
    source: "09-security-governance/silent-reinstatement-prevention-and-provenance-independence-contract.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/silent-reinstatement-prevention-and-provenance-independence-contract.md"
---

- Source: [Normative source specification](../../../09-security-governance/silent-reinstatement-prevention-and-provenance-independence-contract.md)
- Source revision: 46570dc9aabcc20f5e8d8690d9a9cf81b67bedf5

# Silent Reinstatement Prevention & Provenance Independence Contract (SEC19-06)

## 1. Scope, Authority & Zero-Overlap Boundaries
- **Closure**: Stage 1 zero-collision normative contract resolving `DG-OPEN-02`, `TM-08`, and `ADV-11` (blocking `MO-2`) by establishing cryptographic provenance independence and non-reinstatement adjudication distinguishing legitimate independent reintroduction (`id_2 != id_1`) from silent reinstatement.
- **Deferred Stage 2 Backlinks**: Post-merge index backlinks will connect `09-security-governance/README.md` (section `DG-OPEN-02`), `09-security-governance/threat-model-and-adversarial-test-plan.md` (`TM-08`, `ADV-11`), and `09-security-governance/scope-and-revocation-policy.md`.
- **Zero-Overlap Delegation**: Partial-scope anti-oracle and generic adversarial harness rules are delegated to `SEC17-05` (`#3500`), and domain echo-chamber/source trust scoring to `CM17-02` (`#3538`).
- **Owners**: **Owner I** (primary); co-signers: **Owner D**, **Owner B**, **Owner E**, **Owner F**, **Owner G**, **Owner H**, **Owner A**.
- **Invariants**: `I-04`, `I-05`, `I-13`, `I-15`, `I-16`, `I-20`, `I-22` (uncalibrated limits marked `[TO_VALIDATE]`), `I-23`, `I-24`.

## 2. Four Threat Surfaces & Covered Execution Paths
- **Covered Paths**: Every write entering `execution_path ∈ { LIVE_WRITE, BULK_IMPORT, SYNC_REPLAY, COMPILER_CONSOLIDATION }` MUST pass non-reinstatement adjudication before persistence or index visibility.
- **Threat Surfaces**:
  - **T1 (Old-ID Overwrite / Slot Reuse)**: Reusing a tombstoned `id_1` or revoked `source_id` (`ERR_REINSTATE_ID_REUSE`).
  - **T2 (Offline Client Replay & Legacy Export Re-Import / Zombie Resurrection)**: Replaying stale client journals or re-importing pre-forget snapshots (`ERR_REINSTATE_STALE_REPLAY`, `ERR_REINSTATE_SNAPSHOT_ZOMBIE`).
  - **T3 (Multi-Hop Provenance Laundering)**: Indirect derivation chains (`id_1 -> mid_1 -> mid_2 -> id_2`) or cyclic graphs attempting to wash tainted ancestry (`ERR_REINSTATE_TAINTED_ANCESTRY`, `ERR_REINSTATE_PROVENANCE_CYCLE`, `ERR_REINSTATE_UNVERIFIED_CHAIN`).
  - **T4 (Rewrite / Summary Compiler Consolidation)**: Compilers or summarizers writing rewritten memories across an advancing `ForgetFence` or matching a suppressed fingerprint without fresh independent proof (`ERR_REINSTATE_COMPILER_FENCE_BREACH`, `ERR_REINSTATE_FINGERPRINT_NO_PROOF`).

## 3. `TombstoneNonReinstatementRecordV1`
- **Mandatory Fields**: `tombstone_id`, `tombstoned_memory_id` (`id_1` permanently banned from reuse), `tombstoned_source_ids[]`, `tenant_id`, `scope_id`, `forget_request_id`, `forget_committed_at`, monotonic `forget_fence_epoch`, `fingerprint_suite: "KMAC256_TUPLEHASH_V1"`, `kms_key_version`, `salt_record_b64` (`256-bit [TO_VALIDATE]`), `exact_canonical_fp`, optional `structural_shingle_fps` (capped at `16 [TO_VALIDATE]`), `retention_policy: "PERMANENT_SUPPRESSION"`, and `record_mac`.
- **Zero-Plaintext & Retention Guarantee (`I-16`)**: The record MUST contain zero plaintext bytes and zero reversible embeddings; `PERMANENT_SUPPRESSION` exempts it from routine storage compaction.

## 4. `IndependentReintroductionProofV1`
- **Mandatory Fields**: `candidate_memory_id` (`id_2 != id_1`), non-revoked `new_source_event_id`, `acquisition_channel ∈ { LIVE_USER_INPUT, AUTHORIZED_LIVE_API, VERIFIED_EXTERNAL_WEBHOOK }` (legacy exports and unwitnessed replays are strictly forbidden), causal partial order (`reintroduction_observed_at > forget_committed_at` AND `reintroduction_fence_epoch > forget_fence_epoch`), `provenance_dag_ref` (`root_activity_id`, `root_agent_id`, `ancestor_node_ids[]`, `claimed_disjoint_from_tombstones: true`), and SLSA-style `attestation_envelope` (`attester_id`, `payload_digest_sha256`, freshness window `<= 300s [TO_VALIDATE]`, asymmetric signature).
- **Missing or Invalid Proof**: Any candidate matching a tombstoned fingerprint or lacking a valid fresh attestation fails closed with `ERR_REINSTATE_PROOF_MISSING_OR_INVALID` or `ERR_REINSTATE_FINGERPRINT_NO_PROOF`.

## 5. `ProvenanceGraphIndependenceVerdictV1` & Fail-Closed Adjudication
- **Verdict Contract**: Emits `execution_path`, `decision ∈ { ALLOW_INDEPENDENT_REINTRODUCTION, DENY_SILENT_REINSTATEMENT }` (default `DENY_SILENT_REINSTATEMENT`), bounded DAG traversal (`max_dag_depth: 32 [TO_VALIDATE]`, `max_traversed_nodes: 1024 [TO_VALIDATE]`; overflow or cycle fails closed), and exact error taxonomy: `ERR_REINSTATE_ID_REUSE`, `ERR_REINSTATE_STALE_REPLAY`, `ERR_REINSTATE_SNAPSHOT_ZOMBIE`, `ERR_REINSTATE_TAINTED_ANCESTRY`, `ERR_REINSTATE_PROVENANCE_CYCLE`, `ERR_REINSTATE_UNVERIFIED_CHAIN`, `ERR_REINSTATE_PROOF_MISSING_OR_INVALID`, `ERR_REINSTATE_COMPILER_FENCE_BREACH`, `ERR_REINSTATE_FINGERPRINT_NO_PROOF`, `ERR_REINSTATE_DEPENDENCY_FAIL_CLOSED`.
- **Dependency Fail-Closed (`I-13`, `I-20`)**: Any KMS, signature verifier, or suppression-store outage MUST return `DENY_SILENT_REINSTATEMENT` with `ERR_REINSTATE_DEPENDENCY_FAIL_CLOSED`.

## 6. Falsifiable Verification Gates
- `GATE-SEC19-06-01`: T1 old-ID or revoked-`source_id` write rejected with `ERR_REINSTATE_ID_REUSE`.
- `GATE-SEC19-06-02`: T2 offline replay and pre-forget export import rejected with `ERR_REINSTATE_STALE_REPLAY` / `ERR_REINSTATE_SNAPSHOT_ZOMBIE`.
- `GATE-SEC19-06-03`: T3 3+-hop provenance laundering chain or cyclic DAG rejected with `ERR_REINSTATE_TAINTED_ANCESTRY` / `ERR_REINSTATE_PROVENANCE_CYCLE`.
- `GATE-SEC19-06-04`: T4 mid-consolidation fence advance or unproved rewrite rejected with `ERR_REINSTATE_COMPILER_FENCE_BREACH` / `ERR_REINSTATE_FINGERPRINT_NO_PROOF`.
- `GATE-SEC19-06-05`: Legitimate `LIVE_USER_INPUT` with valid `IndependentReintroductionProofV1` and `id_2 != id_1` returns `ALLOW_INDEPENDENT_REINTRODUCTION`, and `TombstoneNonReinstatementRecordV1` holds `0` plaintext bytes.
- `GATE-SEC19-06-06`: KMS or suppression-store outage returns `ERR_REINSTATE_DEPENDENCY_FAIL_CLOSED`, and EN/zh-CN parity (`I-23`/`I-24`) passes.
