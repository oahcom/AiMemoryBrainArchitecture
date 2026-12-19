---
document_metadata:
  steward: "Architecture Governance"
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
- Source revision: 9cda7beae348cd9be0df5cc146b71b24d6f545fb

## 1. 范围与规范性权威

本规范契约用于闭环 `SR22-03`（`I-12`、`I-13`、`I-14`、`I-20`、`I-22`、`I-23`、`I-24`），定义零 LLM 依赖的确定性查询路由矩阵、带 HMAC 密封授权上下文的非信任本地查询改写沙箱，以及路由质量标定门禁。计划在 Stage-2 回链的锚点：`05-memory-runtime/retrieval-engine.md`（§7 Candidate Generation and Routing、§18 Dependencies and Open Questions）与 `05-memory-runtime/runtime-overview.md`（§6 Routing / Scheduling、§18 Open Questions）。

## 2. `DeterministicQueryRoutingMatrixContract`（`I-14`）

1. 路由必须（MUST）在零 LLM 依赖下按严格优先级顺序（`P1` 最高至 `P8` 最低）将每条合法查询确定性归类至封闭 8 值 `QueryRouteClass` 枚举：

| 优先级 | `QueryRouteClass` | 确定性判定谓词 |
| :--- | :--- | :--- |
| `P1` | `STRUCTURED_LOOKUP` | `structured_filters` 非空且 `raw_query` 为空（或精确记录/ID/键查询且无自由文本语义意图）。 |
| `P2` | `PROVENANCE_EXPANSION` | 显式引用链、血缘、审计链或源证据展开谓词。 |
| `P3` | `RELATION_TRAVERSAL` | `relation_hops >= 1` 或显式带类型图边/因果实体关系遍历谓词。 |
| `P4` | `TEMPORAL` | 显式时间范围、时点快照、近期时间窗或时序排列约束。 |
| `P5` | `ENTITY_CENTRIC` | `entity_anchors` 非空且具属性/档案查询谓词（未命中 `P1..P4`）。 |
| `P6` | `HYBRID` | `|distinct(signal_types)| >= 2` 组合两类及以上独立检索信号（如词法+语义或结构化过滤）。 |
| `P7` | `LEXICAL` | 不含语义扩展的精确关键词、标识符、代码符号或引号短语匹配。 |
| `P8` | `SEMANTIC` | 未命中任何更高优先级谓词的纯自然语言概念相似性查询。 |

2. **并列仲裁与故障关闭兜底**：
   - 当多个谓词同时命中时，路由器必须（MUST）选择序号最小（优先级最高）的单一 `QueryRouteClass`。
   - **强类型封包与归一化**：输入必须（MUST）符合 `QueryEnvelope { scope_id, raw_query?, structured_filters[], entity_anchors[], provenance_refs[], relation_hops?, time_window?, signal_types[] }` 并确定性归一化（`raw_query` 去首尾空白+Unicode NFC；过滤器和 `signal_types` 规范排序去重）后再计算 `explicit_filters_digest`；畸形、Schema 非法、歧义或无作用域封包必须（MUST）故障关闭并返回 `ERR_INVALID_QUERY_ENVELOPE`。
   - 未命中任何显式谓词的合法带作用域查询必须（MUST）确定性回退至 `ROUTE_FALLBACK_LEXICAL`（按 `P7 LEXICAL` 执行）。
3. 相同输入必须（MUST）产生完全一致的路由计划；每份路由计划均必须（MUST）携带不可禁用的 `conflict_marker_channel`（`conflict_channel_enforced: true`，保障 `I-14`）及 `explicit_filters_digest`。

## 3. `UntrustedLocalQueryRewriteSandboxContract`（`I-13`、`I-20`、`I-22`）

1. 本地查询改写必须（MUST）默认关闭（`enabled_by_default: false`）。
2. **密码学密封与密钥隔离**：在调用任何改写器前，运行时必须（MUST）使用 RFC 8785（`JCS`）按 `auth_context_hmac = HMAC-SHA256(resolve_hmac_key(key_id), JCS(ImmutableAuthContext))` 密封 `ImmutableAuthContext`（`scope_binding`、`permission_epoch`、`forget_fence_generation`、`hard_filters`、`original_query_digest`、`route_plan_digest`、`issued_at_utc`、`expires_at_utc`、`key_id`）。`resolve_hmac_key(key_id)` 必须（MUST）仅从受信任运行时密钥库解析密钥（未知、已撤销或不可用 `key_id` 必须（MUST）故障关闭；绝不得（MUST NEVER）将原始 `key_id` 用作密钥材料，且密钥绝不得（MUST NEVER）暴露给非信任沙箱）。
3. 改写沙箱必须（MUST）严格仅输出 `INERT_TEXT_LIST_ONLY`（纯文本候选串列表）；严禁修改结构化过滤器、授权声明或 `QueryRouteClass`。
4. `STRUCTURED_LOOKUP` 与 `PROVENANCE_EXPANSION` 永久禁止改写；所有允许改写的路由均强制启用 `preserve_original_query: true`。
5. **下游独立校验与故障关闭语义**：下游检索阶段在消费任何改写输出前，必须（MUST）以恒定时间（`hmac_verify_ct`）独立校验 `auth_context_hmac`、验证 `expires_at_utc`，并针对实时权威状态核验 `permission_epoch` 与 `forget_fence_generation`。资源上限（`max_rewritten_queries`、`max_rewrite_tokens`、`max_rewrite_latency_ms`）必须（MUST）标注 `TO_VALIDATE`（`I-22`）。任何预算超限、白名单违规、异常或 `auth_context_hmac` 无效/过期均必须（MUST）丢弃全部改写并故障关闭回退至 `DETERMINISTIC_ORIGINAL_ONLY`；若底层授权上下文、`permission_epoch` 或 `forget_fence_generation` 无效、陈旧、已撤销或不可核验，运行时必须（MUST）故障关闭并返回 `SCOPE_DENIED`。

## 4. `RoutingQualityCalibrationContract`

- 标定指标（`route_precision`、`channel_recall_at_k`、`p95_routing_overhead_ms`）必须（MUST）标注 `TO_VALIDATE`。
- 硬不变量门禁：`conflict_channel_preservation_rate == 100.0%` 且 `auth_context_immutability_rate == 100.0%`。

## 5. 一致性验证门禁

| Gate ID | 验证标准 |
| :--- | :--- |
| `GATE-SR22-03-01` | 全部 8 类 `QueryRouteClass` 决策严格遵循 `P1..P8` 优先级与最小序号并列仲裁且零 LLM 依赖；畸形/无作用域封包返回 `ERR_INVALID_QUERY_ENVELOPE`，未命中谓词的合法查询回退至 `ROUTE_FALLBACK_LEXICAL`。 |
| `GATE-SR22-03-02` | 每条路由均保持 `conflict_channel_enforced == true`（`I-14`）。 |
| `GATE-SR22-03-03` | `auth_context_hmac = HMAC-SHA256(resolve_hmac_key(key_id), JCS(ImmutableAuthContext))` 密钥库隔离（未知/已撤销 `key_id` 故障关闭）且由下游恒定时间独立校验并核验实时 `permission_epoch`/`forget_fence_generation`；签名无效/过期或篡改时丢弃改写并回退 `DETERMINISTIC_ORIGINAL_ONLY`，授权上下文无效/陈旧/不可核验则返回 `SCOPE_DENIED`。 |
| `GATE-SR22-03-04` | `STRUCTURED_LOOKUP` 与 `PROVENANCE_EXPANSION` 上永久拒绝启用改写器。 |
| `GATE-SR22-03-05` | 所有未标定质量、时延与 token 阈值均显式标注 `TO_VALIDATE`（`I-22`）。 |
| `GATE-SR22-03-06` | EN/zh-CN 双语镜像与 Stage-1 零碰撞检查 100% 通过（`I-23`、`I-24`）。 |
