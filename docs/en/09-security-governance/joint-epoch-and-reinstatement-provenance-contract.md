---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance (Owner I, joint review with Owner D/G; Draft / Candidate proposal, not final SSOT until merged and Owner-approved)"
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
        - "Issue #3381; Draft / Candidate proposal closing DG-OPEN-01 and DG-OPEN-02; no normative approval asserted"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Draft / Candidate specification target only; runtime implementation and conformance testing are not established."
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
    canonical_scope: "Draft / Candidate zero-collision addendum closing DG-OPEN-01 (JointEpochVector under CA-01) and DG-OPEN-02 (mandatory new immutable provenance on reinstatement)"
    canonical_scope_id: "security-governance/joint-epoch-and-reinstatement-provenance-contract"
    canonical_scope_keywords:
      - joint-epoch-vector
      - ca-01
      - toctou
      - reinstatement-provenance
      - revocation-tombstone
      - dg-open-01
      - dg-open-02
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/joint-epoch-and-reinstatement-provenance-contract.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/joint-epoch-and-reinstatement-provenance-contract.md"
---

# Joint Monotonic Epoch Vector and Reinstatement Provenance Contract

- **Status**: `Draft / Candidate` (proposed specification target for Issue #3381; not final SSOT until merged and approved by Owner I with Owner D/G joint review).
- Source: [Normative source specification](../../../09-security-governance/joint-epoch-and-reinstatement-provenance-contract.md)
- Source revision: 4fc345cc184e510a4c5478556bd96c79240f5fa0
- **Gap Closure & Orthogonality**: Closes `DG-OPEN-01` and `DG-OPEN-02` tracked in `09-security-governance/README.md` and `09-security-governance/security-and-identity-overview.md` while upholding `CA-01` from `06-memory-context/context-architecture.md`. Strictly orthogonal to `#3332` (partial-scope projection / tenant derivation) and `#3259` (PermissionEpoch resync timeout); introduces no new invariants beyond `I-01` through `I-24` and zero `crates/**` or `INDEX.md` edits.
- **External Normative Benchmarks**: Google Zanzibar (USENIX ATC '19, zookie freshness / anti-new-enemy), IETF RFC 9700, RFC 7009, `draft-watts-oauth-agent-revocation-closure-01`, NIST SP 800-207 ZTA, OpenID CAEP 1.0, Eclipse Biscuit, and Google Macaroons (NDSS '14).

## 1. Joint Monotonic Epoch Verification Vector (`DG-OPEN-01`, Upholding `CA-01`)

1. **Named Vector Structure**: Every authorization evaluation and enforcement boundary MUST carry an explicit `JointEpochVector` containing at minimum four strongly typed, opaque namespace fields: `permission_epoch`, `forget_fence_generation`, `scope_projection_epoch`, and `grant_lineage_generation`.
2. **Strict `CA-01` Namespace Isolation**: Evaluators, caches, and downstream consumers MUST NOT numerically compare, cast, sum, take `max`, increment, or fold/flatten any two components across distinct epoch namespaces into a scalar watermark.
3. **Component-Wise Partial-Order Verification**:
   - Freshness-floor components (`permission_epoch`, `forget_fence_generation`, `scope_projection_epoch`) MUST satisfy `req >= local_floor`. Whenever `req > local_floor`, the evaluator MUST refresh its local authoritative view before admitting the request; if refresh cannot complete, the evaluator MUST fail closed.
   - Lineage component (`grant_lineage_generation`) MUST satisfy exact equality `req == authoritative_grant_lineage_generation`.
   - If any component is missing, malformed, or sourced from a view in `UNKNOWN`, `PARTIAL`, or `UNSYNCED` state, the evaluator MUST fail closed immediately with `DENY_EPOCH_VECTOR_INCOMPLETE_OR_UNSYNCED`.
4. **Check → Use/Commit Two-Phase Fence (Anti-TOCTOU)**:
   - The Check phase MUST emit an `AuthorizedFenceToken` binding the authenticated `ActorRef`, `ScopeRef`, `grant_id`, explicit `OperationRef` (operation/action and `target_resource` binding), `token_id`, `issued_at`, `expires_at`, and complete `JointEpochVector`.
   - At the atomic Use/Commit boundary, the enforcer MUST re-verify that the executing `OperationRef` and `target_resource` match the token binding (any mismatch MUST abort with `DENY_FENCE_TOKEN_OPERATION_MISMATCH`), that the token is unexpired and unconsumed, and that the authoritative vector has not drifted beyond the token fence (any drift MUST abort execution immediately and return `DENY_EPOCH_FENCE_DRIFT_TOCTOU`).

## 2. Mandatory New Immutable Provenance on Reinstatement (`DG-OPEN-02`)

1. **Irreversible Lifecycle DAG**: Every authorization grant MUST follow the strictly one-way DAG `ISSUED -> ACTIVE -> REVOKING_PROPAGATING -> REVOKED_TERMINAL`. Implementations MUST NOT permit `REVOKED_TERMINAL -> ACTIVE` transitions or silent reinstatement of any revoked grant.
2. **Fresh Grant Identity & Append-Only Provenance**: Every reinstatement MUST issue a brand-new `new_grant_id` (`new_grant_id != superseded_revoked_grant_id`) and atomically append an immutable `ReinstatementProvenanceRecord` containing: `record_id`, `new_grant_id`, strictly incremented `new_grant_lineage_generation`, read-only audit pointer `superseded_revoked_grant_id`, `revocation_id` (tombstone pointer), `subject_actor_id`, `scope_ref`, `issued_epoch_vector`, `reinstatement_actor_id`, `reinstated_at`, `explicit_approval_proof`, `previous_provenance_digest`, and `provenance_digest`.
3. **Permanent Tombstone & Anti-Replay**: Upon revocation, canonical byte `revocation_id` entries for the revoked `grant_id` and all derived sub-credentials MUST be committed to a permanent tombstone set. Any post-reinstatement replay of a revoked credential, derived sub-credential, or pre-revocation enqueued asynchronous job MUST fail with `DENY_REVOKED_CREDENTIAL_REPLAY`, MUST emit a high-severity security audit event, and MUST NOT be automatically remapped to `new_grant_id`.

## 3. Falsifiable Red-Team Acceptance Gates (`RT-JE-01..08`)

Implementation PRs closing `DG-OPEN-01/02` MUST pass all eight red-team gates before conformance is claimed:

| Gate ID | Adversarial Scenario | Required Fail-Closed Outcome |
|---|---|---|
| `RT-JE-01` | Cross-namespace sum, `max`, cast, or scalar fold bypass (`CA-01`) | Reject at type/validator boundary (`DENY`) |
| `RT-JE-02` | Omitted or null component in `JointEpochVector` downgrade attempt | `DENY_EPOCH_VECTOR_INCOMPLETE_OR_UNSYNCED` |
| `RT-JE-03` | Epoch advance or `OperationRef`/`target_resource` mismatch between Check and Use/Commit | Abort commit (`DENY_EPOCH_FENCE_DRIFT_TOCTOU` or `DENY_FENCE_TOKEN_OPERATION_MISMATCH`) |
| `RT-JE-04` | Authority view in `UNSYNCED`, `PARTIAL`, or `UNKNOWN` state | `DENY_EPOCH_VECTOR_INCOMPLETE_OR_UNSYNCED` |
| `RT-JE-05` | Direct `REVOKED_TERMINAL -> ACTIVE` state mutation / silent reinstatement | Reject transition (`DENY`) |
| `RT-JE-06` | Post-reinstatement replay of revoked `grant_id` or derived sub-credential | `DENY_REVOKED_CREDENTIAL_REPLAY` + high-severity audit |
| `RT-JE-07` | Delayed execution of async job enqueued prior to revocation | `DENY_REVOKED_CREDENTIAL_REPLAY` (no remap to `new_grant_id`) |
| `RT-JE-08` | Reinstatement reusing `grant_id` or omitting any `ReinstatementProvenanceRecord` field | Reject reinstatement atomically (`DENY`) |
