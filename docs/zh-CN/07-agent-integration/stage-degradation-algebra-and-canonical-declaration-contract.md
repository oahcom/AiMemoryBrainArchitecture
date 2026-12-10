---
document_metadata:
  domain: agent-integration
  role: design-specification
  steward: "Owner C (Agent Integration) / Owner G (Memory Context) / Owner H (BMCP Protocol) / Owner D (Canonical Memory) / Owner I (Security Governance)"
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
        - "Issue #3400 (PG3-05): Stage 0-3 渐进降级代数、CanonicalDeclarationDigest (JCS+SHA-256) 与四字段 ForgetFence 交付载体契约"
        - "07-agent-integration/stage-degradation-algebra-and-canonical-declaration-contract.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "纯架构设计规范（PG3-05）中文镜像；运行时一致性测试尚未执行。"
    usage_status: Active
    modification_status: Unchanged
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

- Source: [规范源文档](../../../07-agent-integration/stage-degradation-algebra-and-canonical-declaration-contract.md)
- Source revision: 320eb04438c4b5ccd5354da93ee3404070c526e1

# Stage 0–3 渐进降级代数、`CanonicalDeclarationDigest`（JCS+SHA-256）与四字段 `ForgetFence` 交付载体契约

## 1. 范围、归属与权威对标

本规范（Issue `#3400` / `PG3-05`）收口 `07-agent-integration/delivery-replay-and-currentness.md` L60 `OPEN / UNVERIFIED` 缺口并形式化 `07-agent-integration/context-staging-and-cache-policy.md` 的 Stage 0–3 渐进降级，严守 24 条不变量上限（`I-01..I-24`）。归属：**Owner C**（交付、缓存分层、摘要）、**Owner G**（`WorkingContextView`、`I-07`/`I-08`/`I-19`）、**Owner H**（幂等状态码、`I-16`）、**Owner D** 与 **Owner I**（`ForgetFenceCurrentnessCarrier`、`I-20`）。对标 **RFC 8785（JCS）**、**IETF `draft-ietf-httpapi-idempotency-key-header-09`**、Anthropic/OpenAI/vLLM 前缀缓存实证、`arXiv:2510.15152` 与 `arXiv:2609.04748`。

## 2. Stage 0–3 渐进降级状态机与三档缓存策略

- **阈值与迟滞回升**：`S0_FULL_FIDELITY`（`U < 0.65`）、`S1_COMPACT_TAIL`（`0.65 <= U < 0.80`）、`S2_ANCHORED_SUMMARY`（`0.80 <= U < 0.92`）、`S3_SKELETON_GUARD`（`U >= 0.92`）。允许单轮跨级降级；回升严格限单步且须满足 `>= 0.10` 迟滞带与连续 2 轮稳定。
- **P0 豁免与不变量绑定**：4 类豁免（`SAFETY_INVARIANT_ANCHOR`、`ACTIVE_FORGET_FENCE`、`UNRESOLVED_CONFLICT_NODE`、`P0_TASK_CONTRACT`），超 `85%` 预算触发 `CONTEXT_BUDGET_EXHAUSTED_P0_OVERFLOW` Fail-Closed；每条折叠项必带 `expansion_anchor_ref` 且展开重检实时 `ForgetFence`（`I-19`/`I-20`）；`canonical_mutation_attempted == false`（`I-07`）且永不触发 Forget（`I-08`）。
- **三档缓存**：`High-Cache`（`>= 80%`）、`Balanced`（`55%–80%`）、`Low-Cache`（`< 40%` 或 `0%` 确定性审计模式）；严禁在缓存断点前注入易变元数据，并输出 `context.stage_transition.v1` 审计事件。

## 3. `CanonicalDeclarationDigest` 与四字段 `ForgetFenceCurrentnessCarrier`

- **六步摘要流水线**：白名单投影 9 字段 -> 黑名单剥离传输/缓存提示字段（`idempotency_key`/`correlation_id`/`trace_id`/`retry_attempt`/`sent_at_utc`）并拒收 `NaN`/重键 -> UTC ms + `SET` 排序 -> RFC 8785 JCS -> 域分离前缀 `aimba:canonical-decl:v1\n` -> `sha256:<64-hex>`。复合键 `(tenant_id, principal_id, operation_type, idempotency_key)` 判定 `NEW_EXECUTION` / `409 IN_FLIGHT_CONFLICT` / `422 IDENTITY_CONFLICT` / `DUPLICATE`。
- **四字段载体与重放不复活铁律**：`fence_epoch`（`uint64`）、`fence_watermark_seq`（`uint64`）、`tombstone_set_digest`（`sha256:<64-hex>`）、`fence_issued_at_utc`（RFC 3339 ms）。`DUPLICATE` 命中时若 `C_receipt < C_live`，严禁盲目重放已遗忘实体，须重过滤并重盖 `C_live` 或 Fail-Closed 返回 `RECEIPT_SUPERSEDED_BY_FORGET_FENCE`；缺字段或摘要冲突一律 `FORGET_FENCE_CARRIER_INVALID`。

## 4. 可证伪验收门禁（`GATE-INT-STG-01..06`）

- `GATE-INT-STG-01`：Stage 0–3 确定性转移、`>= 0.10` 迟滞防抖与单步回升校验。
- `GATE-INT-STG-02`：`I-07`/`I-08`/`I-19` 绑定、4 类 P0 豁免与 100% `expansion_anchor_ref` 校验。
- `GATE-INT-STG-03`：`High-Cache` 跨轮前缀哈希稳定性校验（易变元数据禁入前缀区）。
- `GATE-INT-STG-04`：跨语言比特级一致 JCS+SHA-256 摘要与异常输入拒收校验。
- `GATE-INT-STG-05`：`DUPLICATE` / `422` / `409` 与跨租户复合键隔离校验。
- `GATE-INT-STG-06`：四字段载体防复活重放、缺字段 Fail-Closed、Owner C/G/H/D/I 边界清晰、双语同步且严守 24 条不变量上限。
