---
document_metadata:
  steward: "F — Memory Runtime"
  domain: memory-runtime
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: NOT_RECORDED
      decision_date: NOT_RECORDED
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/architecture-document-management-policy.md"
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Memory Runtime normative contract: deterministic-query-routing-and-untrusted-rewrite-isolation-contract"
    canonical_scope_id: "memory-runtime/deterministic-query-routing-and-untrusted-rewrite-isolation-contract"
    canonical_scope_keywords:
      - "memory-runtime"
      - "deterministic-query-routing-and-untrusted-rewrite-isolation-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/deterministic-query-routing-and-untrusted-rewrite-isolation-contract.md"
---

# 确定性查询路由矩阵与非信任本地改写沙箱隔离契约

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/deterministic-query-routing-and-untrusted-rewrite-isolation-contract.md](../../../05-memory-runtime/deterministic-query-routing-and-untrusted-rewrite-isolation-contract.md)
- Source revision: 4273ec8e78a8f566e39b9e6e29cdf809ed2ee28e

## 1. 范围与规范性权威

本规范契约用于闭环 `SR22-03`（`I-12`、`I-13`、`I-14`、`I-20`、`I-22`、`I-23`、`I-24`），定义零 LLM 确定性查询路由矩阵、带 HMAC 封存鉴权上下文的非信任本地查询改写沙箱，以及路由质量校准门禁。计划在 Stage-2 回链的锚点：`05-memory-runtime/retrieval-engine.md`（L106、L147）与 `05-memory-runtime/runtime-overview.md`（L86、L146）。

## 2. `DeterministicQueryRoutingMatrixContract`（`I-14`）

1. 查询路由 MUST 以零 LLM 依赖确定性映射至封闭 8 类 `QueryRouteClass` 枚举：
   `STRUCTURED_LOOKUP`、`ENTITY_CENTRIC`、`LEXICAL`、`SEMANTIC`、`TEMPORAL`、`RELATION_TRAVERSAL`、`PROVENANCE_EXPANSION`、`HYBRID`。
2. 相同输入 MUST 产出相同路由计划；任意路由计划 MUST 强制携带不可关闭的 `conflict_marker_channel`（`conflict_channel_enforced: true`，守护 `I-14`）与 `explicit_filters_digest`。

## 3. `UntrustedLocalQueryRewriteSandboxContract`（`I-13`、`I-20`、`I-22`）

1. 本地查询改写 MUST 默认关闭（`enabled_by_default: false`）。
2. 调用改写器前，运行时 MUST 封存不可变鉴权上下文 `ImmutableAuthContext`（`scope_binding`、`permission_epoch`、`forget_fence_generation`、`hard_filters`、`auth_context_hmac`）。
3. 改写沙箱输出 MUST 严格限定为 `INERT_TEXT_LIST_ONLY`（纯文本候选列表）；严禁修改任何结构化过滤器、权限声明或 `QueryRouteClass`。
4. 对 `STRUCTURED_LOOKUP` 与 `PROVENANCE_EXPANSION` 路径永久禁用改写；所有允许改写的路径 MUST 强制 `preserve_original_query: true`。
5. 资源上限（`max_rewritten_queries`、`max_rewrite_tokens`、`max_rewrite_latency_ms`）一律标注 `TO_VALIDATE`（`I-22`）；任何超限、HMAC/白名单校验失败或异常 MUST Fail-Closed 回退至 `DETERMINISTIC_ORIGINAL_ONLY`。

## 4. `RoutingQualityCalibrationContract`

- 校准指标（`route_precision`、`channel_recall_at_k`、`p95_routing_overhead_ms`）一律标注 `TO_VALIDATE`。
- 硬不变量门禁：`conflict_channel_preservation_rate == 100.0%` 与 `auth_context_immutability_rate == 100.0%`。

## 5. 一致性验证门禁

| 门禁 ID | 验证准则 |
| :--- | :--- |
| `GATE-SR22-03-01` | 8 类 `QueryRouteClass` 路由判定 100% 确定性且零 LLM 依赖。 |
| `GATE-SR22-03-02` | 任意路由下 `conflict_channel_enforced` 恒为 `true`（`I-14`）。 |
| `GATE-SR22-03-03` | 改写沙箱企图篡改 `ImmutableAuthContext` 或注入过滤谓词时必被 HMAC/白名单拦截并回退 `DETERMINISTIC_ORIGINAL_ONLY`。 |
| `GATE-SR22-03-04` | `STRUCTURED_LOOKUP` 与 `PROVENANCE_EXPANSION` 路径永久禁止激活改写器。 |
| `GATE-SR22-03-05` | 所有未校准质量、延迟与 Token 阈值均显式标注 `TO_VALIDATE`（`I-22`）。 |
| `GATE-SR22-03-06` | 英文/中文双语镜像与 Stage-1 零写冲突检查 100% 通过（`I-23`、`I-24`）。 |
