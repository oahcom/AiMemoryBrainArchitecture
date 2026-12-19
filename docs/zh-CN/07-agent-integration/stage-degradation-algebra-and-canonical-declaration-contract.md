---
document_metadata:
  steward: "Architecture Governance"
  domain: agent-integration
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-10"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3400"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Issue #3400 PG3-05 Stage 0-3 渐进降级代数、CanonicalDeclarationDigest 与四字段 ForgetFence 载体契约中文镜像。"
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
    source: "07-agent-integration/stage-degradation-algebra-and-canonical-declaration-contract.md"
    en: "docs/en/07-agent-integration/stage-degradation-algebra-and-canonical-declaration-contract.md"
    zh-CN: null
---
# Stage 0-3 渐进降级代数、CanonicalDeclarationDigest 与四字段 ForgetFence 载体契约

- 源规范：[规范性原文](../../../07-agent-integration/stage-degradation-algebra-and-canonical-declaration-contract.md)
- 源版本：1ad4375f9b43d6755f46b4063e91622c3718e3ad
- 英文镜像：[Stage 0-3 Degradation Algebra, CanonicalDeclarationDigest, and ForgetFence Carrier Contract](../../en/07-agent-integration/stage-degradation-algebra-and-canonical-declaration-contract.md)

**权威与范围：** 本契约位于 `07-agent-integration/`，追踪 Issue #3400（关联 #1871）。**Owner C（Agent Integration）** 主责集成交付、缓存分层与 `CanonicalDeclarationDigest`；**Owner G（Memory Context）** 承接 `WorkingContextView` Stage 0–3 投影降级（`I-07`/`I-08`/`I-19`）；**Owner H（BMCP Protocol）** 承接幂等线协议状态码（`I-16`）；**Owner D（Canonical Memory / Forget Fence Authority）** 与 **Owner I（Security Governance）** 负责原子推进与发布 `ForgetFenceCurrentnessCarrier`（`I-20`）。本文件独立新增，与 `context-staging-and-cache-policy.md` 及 `delivery-replay-and-currentness.md` 零碰撞。

## 1. Stage 0–3 渐进降级状态机与缓存策略

1. **确定性阈值与迟滞回升：** 给定上下文预算利用率 $U \in [0, 1]$，投影 MUST 在 `S0_FULL_FIDELITY`（$U < 0.65$）、`S1_COMPACT_TAIL`（$0.65 \le U < 0.80$）、`S2_ANCHORED_SUMMARY`（$0.80 \le U < 0.92$）与 `S3_SKELETON_GUARD`（$U \ge 0.92$）间确定性转移。单轮降级 MAY 跨级，而向上回升 MUST 严格限单步且 MUST 满足 `>= 0.10` 迟滞带与连续 2 轮稳定。
2. **P0 豁免与不变量绑定（`I-07`/`I-08`/`I-19`）：** 四类 P0 项（`SAFETY_INVARIANT_ANCHOR`、`ACTIVE_FORGET_FENCE`、`UNRESOLVED_CONFLICT_NODE`、`P0_TASK_CONTRACT`）MUST NOT 被丢弃；若 P0 项超预算 85%，投影 MUST 触发 `CONTEXT_BUDGET_EXHAUSTED_P0_OVERFLOW` fail-closed。每条折叠项 MUST 保留 `expansion_anchor_ref`，并在展开时 MUST 重检实时 `ForgetFence`（`I-19`/`I-20`）。分级转移 MUST 保持 `canonical_mutation_attempted == false`（`I-07`）且 MUST NOT 触发 Forget 操作（`I-08`）。
3. **三档缓存策略权衡：** 给定观测前缀缓存命中率 $H \in [0\%, 100\%]$，实现 MUST 按 Issue #3400 阈值声明选用一档策略：`High-Cache`（$H \in [80\%, 100\%]$，`tools -> system -> messages` 顺序）、`Balanced`（$H \in [55\%, 80\%)$）或 `Low-Cache`（$H < 40\%$，含 `0%` 确定性审计模式；处于过渡迟滞带 $H \in [40\%, 55\%)$ 的观测默认归入 `Low-Cache`，除非由迟滞保持在 `Balanced`）。易变元数据（时间戳、`correlation_id`、nonce）MUST NOT 注入在缓存断点之前。每次状态转移 MUST 输出 `context.stage_transition.v1`。

## 2. `CanonicalDeclarationDigest` 确定性六步流水线

为收口 `delivery-replay-and-currentness.md`（L60）的 `OPEN / UNVERIFIED` 规范，实现 MUST 按以下六步（对齐 RFC 8785 JCS 与 IETF `Idempotency-Key`）计算 `CanonicalDeclarationDigest`：
1. **白名单投影：** 仅纳入 `schema_version`、`operation_type`、`tenant_id`、`namespace_id`、`target_entity_ref`、`mutation_payload`、`policy_constraints`、`expected_precondition_version` 与 `forget_fence_carrier`。
2. **黑名单剥离与校验：** 剔除传输与缓存提示字段（`idempotency_key`、`correlation_id`、`trace_id`、`retry_attempt`、`sent_at_utc`），且 MUST 拒绝 `NaN`、`Infinity` 或重复键。
3. **值规范化：** 时间戳统一为 UTC 毫秒，并对 `SET` 类型集合按字典序排序。
4. **RFC 8785 JCS 序列化：** 采用 IEEE 754 最短往返表示与 UTF-16 码元键序。
5. **域分离前缀：** 前置精确 ASCII 前缀 `aimba:canonical-decl:v1\n`。
6. **SHA-256 摘要：** 输出 `sha256:<64-hex>`。

基于规范 6 元组幂等身份 `HIdempotencyIdentity = (tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)`（`#3324` / `#4244` SSOT；`principal_id` 由 Owner I 鉴权校验，不得折叠省略 `owner_id`/`namespace`/`schema_major`），处理器 MUST 确定性判定为 `NEW_EXECUTION`、`409 IN_FLIGHT_CONFLICT`、`422 IDENTITY_CONFLICT`（摘要不匹配）或 `DUPLICATE`（`I-16`）。

## 3. 四字段 `ForgetFenceCurrentnessCarrier` 与重放不复活铁律

1. **精确四字段 Schema：** `ForgetFenceCurrentnessCarrier` MUST 精确包含四个必填字段：`fence_epoch`（`uint64`）、`fence_watermark_seq`（`uint64`）、`tombstone_set_digest`（`sha256:<64-hex>`）与 `fence_issued_at_utc`（RFC 3339 毫秒）。缺字段或摘要冲突 MUST 触发 `FORGET_FENCE_CARRIER_INVALID` fail-closed（`I-20`）。
2. **`DUPLICATE` 重放不复活：** 当缓存 `DUPLICATE` 回执携带的载体满足 $C_{\text{receipt}} \prec C_{\text{live}}$ 时，处理器 MUST NOT 盲目重放已遗忘实体；处理器 MUST 基于 $C_{\text{live}}$ 重过滤并重盖 $C_{\text{live}}$，或 MUST 触发 `RECEIPT_SUPERSEDED_BY_FORGET_FENCE` fail-closed。

## 4. 可证伪验收门禁（`GATE-INT-STG-01..06`）

| 门禁编号 | 验证目标 | 通过条件 |
|---|---|---|
| `GATE-INT-STG-01` | Stage 0–3 转移与迟滞 | 确定性阈值；单步回升且满足 `>= 0.10` 迟滞与连续 2 轮稳定 |
| `GATE-INT-STG-02` | `I-07`/`I-08`/`I-19` 与 P0 溢出 | `canonical_mutation_attempted == false`；零 Forget 触发；100% `expansion_anchor_ref`；P0 `> 85%` fail-closed |
| `GATE-INT-STG-03` | 前缀缓存稳定性 | 缓存断点前零易变元数据；输出 `context.stage_transition.v1` |
| `GATE-INT-STG-04` | `CanonicalDeclarationDigest` 一致性 | 跨语言比特级一致 RFC 8785 JCS + `sha256:<64-hex>`；拒收 `NaN`/重键 |
| `GATE-INT-STG-05` | 复合幂等分类 | 租户隔离下正确判定 `NEW_EXECUTION`、`409`、`422`、`DUPLICATE` |
| `GATE-INT-STG-06` | 四字段载体与重放不复活 | 缺字段触发 `FORGET_FENCE_CARRIER_INVALID`；过期回执重过滤或 `RECEIPT_SUPERSEDED_BY_FORGET_FENCE` |
