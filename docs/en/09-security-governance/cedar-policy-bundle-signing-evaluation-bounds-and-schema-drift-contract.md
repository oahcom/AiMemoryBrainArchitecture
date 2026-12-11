---
document_metadata:
  steward: "I — Security / Auth / Isolation"
  domain: security-governance
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/architecture-document-management-policy.md"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "security-governance normative contract: cedar-policy-bundle-signing-evaluation-bounds-and-schema-drift-contract"
    canonical_scope_id: "security-governance/cedar-policy-bundle-signing-evaluation-bounds-and-schema-drift-contract"
    canonical_scope_keywords:
      - "security-governance"
      - "cedar-policy-bundle-signing-evaluation-bounds-and-schema-drift-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/cedar-policy-bundle-signing-evaluation-bounds-and-schema-drift-contract.md"
    zh-CN: "docs/zh-CN/09-security-governance/cedar-policy-bundle-signing-evaluation-bounds-and-schema-drift-contract.md"
---

# Cedar Policy Bundle Signing, Evaluation Resource Bounds, and Schema/Entity Drift Guard Contract
- Source: [Normative source specification](../../../09-security-governance/cedar-policy-bundle-signing-evaluation-bounds-and-schema-drift-contract.md) | Source revision: 9c34f47778eec01ad0b2df89b67d52a0c1529694

## 1. Scope and Non-Overlap Authority

This normative contract resolves `SEC19-04` (`I-13`, `I-22`, `I-23`, `I-24`; anchored to `ADR-TEC-010` and `JCS-UTF16-01`) by defining anti-rollback signed Cedar policy bundles, strict schema/entity drift and reserved-key type-confusion guards (`CVE-2026-55772`), `forbid` error-override semantics, and hard PDP evaluation resource bounds. Delegation lattices are owned by `SEC15-02 (#3447)`, Phase-2 decision-cache invalidation by `SEC16-01 (#3484)`, and external IdP federation by `SEC18-02 (#3555)`. Planned Stage-2 anchors: `13-engineering-decisions/adr/ADR-TEC-010.md` and `09-security-governance/phase1-stateless-authorization-ruling-and-adr.md`.

## 2. `SignedPolicyBundleEnvelopeV1` and `CedarSchemaAndEntityDriftGuardV1`

1. Every policy bundle MUST carry strictly monotonic `bundle_version > local_persisted_rollback_floor`, `prev_bundle_sha256`, `issued_at_utc`/`expires_at_utc` (`max_bundle_ttl_sec <= 86400 [TO_VALIDATE]`), `policy_set_sha256`, `schema_sha256`, `entity_catalog_sha256`, `canonicalization_profile: "JCS-UTF16-01"`, and Ed25519 `signatures` (`>= 1` standard, `>= 2` high-sensitivity `[TO_VALIDATE]`). Emergency fallback requires a dual-signed `emergency_rollback_token` with a higher monotonic `bundle_version`.
2. Validation enforces `static_validation_mode: STRICT` and `request_and_entity_validation: ENFORCE_FULL_SCHEMA`.
3. Deep path scanning MUST reject `reserved_key_denylist: ["__entity", "__extn"]` across all external JSON boundaries to prevent Record-to-Entity type confusion (`CVE-2026-55772`).
4. Missing entities enforce `missing_entity_policy: FAIL_CLOSED_DENY`; runtime errors inside any `forbid` policy enforce `forbid_eval_error_policy: OVERRIDE_TO_DENY` (overriding Cedar default skip-on-error).
5. Policy hot reload MUST execute via `hot_reload_swap_mode: ATOMIC_IMMUTABLE_SNAPSHOT` with zero torn Schema/Policy state.

## 3. `PolicyEvaluationResourceBudgetV1` and Error Codes

1. Bounded PDP budgets (all `[TO_VALIDATE]`): `max_bundle_bytes <= 4 MiB`, `max_policies_per_bundle <= 2000`, `max_entity_deref_level <= 3`, `max_entity_hierarchy_depth <= 8` (strict DAG), `max_entities_per_request <= 512`, `max_ancestor_fanout <= 128`, `max_like_wildcards_per_pattern <= 4`, `max_like_input_bytes <= 1024`, `max_eval_wall_time_ms <= 25`, `max_eval_memory_bytes <= 8 MiB`.
2. Normative error codes: `ERR_PDP_BUNDLE_SIG_INVALID`, `ERR_PDP_BUNDLE_ROLLBACK_DETECTED`, `ERR_PDP_BUNDLE_EXPIRED_FREEZE`, `ERR_PDP_SCHEMA_VERSION_MISMATCH`, `ERR_PDP_ENTITY_DRIFT_OR_RESERVED_KEY`, `ERR_PDP_FORBID_EVAL_ERROR`, `ERR_PDP_EVAL_BUDGET_EXCEEDED`, `ERR_PDP_HOT_RELOAD_TORN_STATE`.

## 4. Conformance Verification Gates

| Gate ID | Verification Criterion |
| :--- | :--- |
| `GATE-SEC19-04-01` | Replaying a signed bundle with `bundle_version <= floor` or expired TTL returns `ERR_PDP_BUNDLE_ROLLBACK_DETECTED` / `ERR_PDP_BUNDLE_EXPIRED_FREEZE`. |
| `GATE-SEC19-04-02` | Nested `__entity` or `__extn` keys in request context or entity attributes (`CVE-2026-55772`) trigger `ERR_PDP_ENTITY_DRIFT_OR_RESERVED_KEY`. |
| `GATE-SEC19-04-03` | A runtime error in a `forbid` policy alongside a matching `permit` fails closed to `DENY` (`ERR_PDP_FORBID_EVAL_ERROR`). |
| `GATE-SEC19-04-04` | Cyclic/deep entity hierarchies or excessive `like` wildcards abort within budget returning `ERR_PDP_EVAL_BUDGET_EXCEEDED`. |
| `GATE-SEC19-04-05` | Concurrent hot-reload stress shows `0` torn Schema/Policy evaluations (`ERR_PDP_HOT_RELOAD_TORN_STATE`). |
| `GATE-SEC19-04-06` | Bilingual mirrors and `ADR-TEC-010` alignment pass (`I-23`, `I-24`). |
