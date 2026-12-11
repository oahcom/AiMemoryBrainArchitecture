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
    en: "docs/en/09-security-governance/cedar-policy-bundle-signing-evaluation-bounds-and-schema-drift-contract.md"
---

# Cedar 策略包签名、求值资源边界与 Schema/实体漂移守卫契约
- 源文件：[规范源文档](../../../09-security-governance/cedar-policy-bundle-signing-evaluation-bounds-and-schema-drift-contract.md) | Source revision: 9c34f47778eec01ad0b2df89b67d52a0c1529694

## 1. 范围与非重叠权威

本规范契约解决 `SEC19-04`（`I-13`、`I-22`、`I-23`、`I-24`；锚定至 `ADR-TEC-010` 与 `JCS-UTF16-01`），定义防回滚的已签名 Cedar 策略包、严格 Schema/实体漂移与保留键类型混淆守卫（`CVE-2026-55772`）、`forbid` 异常覆盖语义，以及 PDP 硬性求值资源边界。委托格由 `SEC15-02 (#3447)` 拥有，Phase-2 决策缓存失效由 `SEC16-01 (#3484)` 拥有，外部 IdP 联邦由 `SEC18-02 (#3555)` 拥有。计划中的 Stage-2 锚点：`13-engineering-decisions/adr/ADR-TEC-010.md` 与 `09-security-governance/phase1-stateless-authorization-ruling-and-adr.md`。

## 2. `SignedPolicyBundleEnvelopeV1` 与 `CedarSchemaAndEntityDriftGuardV1`

1. 每个策略包必须（MUST）携带严格单调的 `bundle_version > local_persisted_rollback_floor`、`prev_bundle_sha256`、`issued_at_utc`/`expires_at_utc`（`max_bundle_ttl_sec <= 86400 [TO_VALIDATE]`）、`policy_set_sha256`、`schema_sha256`、`entity_catalog_sha256`、`canonicalization_profile: "JCS-UTF16-01"`，以及 Ed25519 `signatures`（标准 `>= 1`，高敏 `>= 2` `[TO_VALIDATE]`）。紧急回退需要携带更高单调 `bundle_version` 的双签 `emergency_rollback_token`。
2. 校验强制执行 `static_validation_mode: STRICT` 与 `request_and_entity_validation: ENFORCE_FULL_SCHEMA`。
3. 深路径扫描必须（MUST）在全部外部 JSON 边界拒绝 `reserved_key_denylist: ["__entity", "__extn"]`，以防止 Record 到 Entity 的类型混淆（`CVE-2026-55772`）。
4. 缺失实体强制执行 `missing_entity_policy: FAIL_CLOSED_DENY`；任一 `forbid` 策略内的运行时错误强制执行 `forbid_eval_error_policy: OVERRIDE_TO_DENY`（覆盖 Cedar 默认错误跳过行为）。
5. 策略热重载必须（MUST）通过 `hot_reload_swap_mode: ATOMIC_IMMUTABLE_SNAPSHOT` 执行，确保 Schema/策略状态零撕裂。

## 3. `PolicyEvaluationResourceBudgetV1` 与错误码

1. 有界 PDP 预算（均标 `[TO_VALIDATE]`）：`max_bundle_bytes <= 4 MiB`、`max_policies_per_bundle <= 2000`、`max_entity_deref_level <= 3`、`max_entity_hierarchy_depth <= 8`（严格 DAG）、`max_entities_per_request <= 512`、`max_ancestor_fanout <= 128`、`max_like_wildcards_per_pattern <= 4`、`max_like_input_bytes <= 1024`、`max_eval_wall_time_ms <= 25`、`max_eval_memory_bytes <= 8 MiB`。
2. 规范错误码：`ERR_PDP_BUNDLE_SIG_INVALID`、`ERR_PDP_BUNDLE_ROLLBACK_DETECTED`、`ERR_PDP_BUNDLE_EXPIRED_FREEZE`、`ERR_PDP_SCHEMA_VERSION_MISMATCH`、`ERR_PDP_ENTITY_DRIFT_OR_RESERVED_KEY`、`ERR_PDP_FORBID_EVAL_ERROR`、`ERR_PDP_EVAL_BUDGET_EXCEEDED`、`ERR_PDP_HOT_RELOAD_TORN_STATE`。

## 4. 一致性验证门禁

| 门禁 ID | 验证准则 |
| :--- | :--- |
| `GATE-SEC19-04-01` | 重放 `bundle_version <= floor` 或 TTL 已过期的签名策略包时返回 `ERR_PDP_BUNDLE_ROLLBACK_DETECTED` / `ERR_PDP_BUNDLE_EXPIRED_FREEZE`。 |
| `GATE-SEC19-04-02` | 请求上下文或实体属性中出现嵌套 `__entity` 或 `__extn` 键（`CVE-2026-55772`）时触发 `ERR_PDP_ENTITY_DRIFT_OR_RESERVED_KEY`。 |
| `GATE-SEC19-04-03` | `forbid` 策略发生运行时错误且存在匹配的 `permit` 时 fail-closed 返回 `DENY`（`ERR_PDP_FORBID_EVAL_ERROR`）。 |
| `GATE-SEC19-04-04` | 存在环状/过深实体层级或超限 `like` 通配符时在预算内中止并返回 `ERR_PDP_EVAL_BUDGET_EXCEEDED`。 |
| `GATE-SEC19-04-05` | 并发热重载压测呈现 `0` 次 Schema/策略撕裂求值（`ERR_PDP_HOT_RELOAD_TORN_STATE`）。 |
| `GATE-SEC19-04-06` | 双语镜像与 `ADR-TEC-010` 对齐通过（`I-23`、`I-24`）。 |
