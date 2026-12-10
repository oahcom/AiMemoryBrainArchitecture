---
document_metadata:
  domain: memory-compiler
  role: design-specification
  steward: "Architecture Governance（Issue #3199 纯架构伴生契约；受影响领域 Owner 保留实现责任）"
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
        - "AID-2027-277；Issue #3199 纯架构伴生契约；不声明已获 Owner 批准"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "Issue #3199 纯架构伴生契约；实现与运行时测试符合性另行跟踪。"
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
    canonical_scope: "Issue #3199 纯架构伴生契约，覆盖 §7 确定性优先路由、冻结 GPU 降级状态、CanonicalSourceSpan 与计划不晋升结果规则"
    canonical_scope_id: "memory-compiler/canonical-source-span-routing-and-no-plan-promotion-contract"
    canonical_scope_keywords:
      - memory-compiler
      - routing
      - canonical-source-span
      - plan-no-promote
      - gpu-degradation
      - qa-05
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "04-memory-compiler/canonical-source-span-routing-and-no-plan-promotion-contract.md"
---

- 源规范：[规范性原文](../../../04-memory-compiler/canonical-source-span-routing-and-no-plan-promotion-contract.md)
- 源版本：d058a820cc568dd4b54808659b0a2eda662094e2

# Memory Compiler §7 路由、CanonicalSourceSpan 与计划不晋升结果契约

本伴生规范用于收口 Issue `#3199`（`COG-20261209-03`，父议题 `#1865`）在 Layer-04（`04-memory-compiler`）的纯架构契约要求。本文严格保持 24 条已冻结架构不变量（`I-01` 至 `I-24`，不引入 `I-25`），并直接锚定 [Extraction and Normalization](../../../04-memory-compiler/extraction-and-normalization.md)（§6.2、§6.4、§7、§16.1）与 [System Quality Attributes](../../../01-system-architecture/system-quality-attributes.md)（§8、§12）。

## 1. 范围与不变量可追溯性

- **关联不变量：** `I-01`、`I-03`、`I-05`、`I-15`、`I-20`、`I-22`、`I-23`、`I-24`（严格属于 24 条不变量基线 `I-01`..`I-24`）。
- **质量约束：** `QA-05`（`QA-05a`、`QA-05b`、`QA-05c`）。
- **契约边界：** 纯架构规范性伴生契约（状态为 `CONTRACT_FROZEN / IMPLEMENTATION_PENDING`）。可执行 Rust 代码（`crates/**`）与 CI 测试夹具接入不在本规范里程碑范围内。

## 2. §7 确定性优先抽取路由与有序层级

全部抽取候选 **MUST** 遵循确定性优先且统一收敛至 Stage `I` 的路由不变量：

1. **Tier 0 — 确定性规则（常驻 CPU）：** 结构化信封解析、语法/模式抽取、模态与信任分类以及确定性校验。Tier 0 判定为 `sufficient` 的候选 **MUST** 直接路由至 **Stage `I` 确定性校验**，不得触发模型推理。
2. **门控 `G1` — Tier 1 降级态准入：** Tier 0 覆盖为 `insufficient` 或 `ambiguous` 时评估 `G1`：
   - 在 `S3_DETERMINISTIC_SAFE` 下，**Tier 1 与 Tier 2 MUST 同时旁路**（零模型推理），将带有显式 `unresolved_fields` 的 Partial IR（`H`）直接送入 Stage `I`。
   - 在 `S0_NORMAL`、`S1_BATCH_THROTTLED` 或 `S2_CPU_TIER1_ONLY` 下，候选进入 **Tier 1（本地 CPU 编码器，`<= 205M` 参数）**。若 Tier 1 解决覆盖或歧义，则直接路由至 Stage `I` 并 **跳过 Tier 2**。
3. **门控 `G2` — Tier 2 GPU 降级态准入：** 仅当 Tier 1 仍为 `insufficient` 或 `ambiguous` 且 GPU 降级态允许 Tier 2（`S0_NORMAL` 或优先级受控的 `S1_BATCH_THROTTLED`；`S2_CPU_TIER1_ONLY` 禁止 Tier 2 并路由至 `H`）时，候选方可升级至 **Tier 2（批处理 GPU 受限解码）**，且严格脱离持久化摄取受理关键路径。
4. **统一收敛 Stage `I`：** 每一条 Tier 0、Tier 1、Tier 2 以及 Partial IR（`H`）输出 **MUST** 收敛至 Stage `I` 确定性模式、Span、Scope 与非晋升校验。**任何路径均不得旁路 Stage `I`。**

## 3. 四种已冻结本地 GPU 降级状态与 QA-05a/b/c 硬件画像

### 3.1 已冻结降级状态机

降级状态名称已冻结（无通配符）；状态迁移 **MUST** 应用冷却滞回并输出结构化遥测：

| 状态 | 准入与安全回退行为 | 关键滞回条件与遥测 |
| --- | --- | --- |
| `S0_NORMAL` | 在画像预算内运行完整有序路径 `Tier 0 -> Tier 1 -> Tier 2`。 | 当 VRAM `>= 80%` 上限或 Tier 2 队列年龄 `>= 70%` 预算时升级至 `S1_BATCH_THROTTLED`；冷却窗口内 VRAM `< 75%` 且队列年龄 `< 50%` 时自 `S1` 恢复。 |
| `S1_BATCH_THROTTLED` | 将 Tier 2 微批上限压至 `1`；仅准入显式用户记忆请求与已验证结果/关键事件；低价值遥测下沉至 Tier 0/1。 | 当 VRAM `>= 90%`、OOM 重试或队列年龄 `>= 100%` 预算时升级至 `S2_CPU_TIER1_ONLY`；输出 `throttled_batch_cap` 与 `deferred_low_priority_count`。 |
| `S2_CPU_TIER1_ONLY` | 完全暂停 Tier 2；仅运行 `Tier 0 -> Tier 1 (CPU <= 205M)`；输出带显式 `unresolved_fields` 的受检 Partial IR（`H`）。 | GPU 健康探针通过、VRAM `< 75%` 且冷却结束后恢复至 `S1_BATCH_THROTTLED`；CPU/RAM 超限或 Tier 1 故障达阈值时升级至 `S3_DETERMINISTIC_SAFE`。 |
| `S3_DETERMINISTIC_SAFE` | 仅运行 Tier 0 确定性流水线与 Stage `I` 校验；零模型推理、零臆造补全；不影响持久化摄取受理。 | 资源余量恢复且熔断冷却结束后仅允许逐级回退至 `S2_CPU_TIER1_ONLY`（严禁直接跳回 `S0_NORMAL`）。 |

### 3.2 映射到 QA-05a/b/c 的硬件画像

| 硬件画像 | QA-05 子预算 | 编译器资源上限 | 降级预期 |
| --- | --- | --- | --- |
| `HW-LOCAL-12G` | `QA-05a` | 编译器 VRAM `<= 6.0 GiB`，Tier 2 最大批次 `<= 2`，Tier 1 CPU `<= 1.0 GiB` RAM | 稳态运行于 `S0_NORMAL` / `S1_BATCH_THROTTLED`；突发或前台 GPU 争用时主动切换至 `S2_CPU_TIER1_ONLY`。 |
| `HW-LOCAL-16G` | `QA-05b` | 编译器 VRAM `<= 10.0 GiB`，Tier 2 最大批次 `<= 4`，Tier 1 CPU `<= 1.5 GiB` RAM | 标准与突发批次维持 `S0_NORMAL`；重度积压时切换至 `S1_BATCH_THROTTLED`，硬压力下切换至 `S2_CPU_TIER1_ONLY` / `S3_DETERMINISTIC_SAFE`。 |
| `HW-LOCAL-UMA-24G` | `QA-05c` | CPU+GPU 联合工作集 `<= 8.0 GiB`（GPU/UMA `<= 6.0 GiB`，Tier 1 CPU `<= 1.0 GiB`），Tier 2 最大批次 `<= 2` | `S1_BATCH_THROTTLED` 与 `S2_CPU_TIER1_ONLY` **MUST** 监控主机与 GPU 联合内存压力以防统一内存换页抖动，越界时直接升级至 `S3_DETERMINISTIC_SAFE`。 |

## 4. §6.4 CanonicalSourceSpan 与封闭四变体 SourceLocator

1. **规范化与确定性 `span_digest`：** `CanonicalSourceSpan` 基于 UTF-8 采用 **RFC 8785（JCS）** 规范化，包含 `"schema_version":"canonical_source_span/v1"`、64 位小写十六进制 SHA-256 摘要、IEEE-754 安全整数边界 `0 <= v <= 2^53 - 1`（`9007199254740991`）及缺省可选字段省略编码。`span_digest` 由 `{schema_version, root_source_digest, derived_artifact_refs, forget_cascade_key, locator}` 确定性派生（排除 `span_id`）。
2. **根与派生摘要绑定：** `root_source_digest`（64 位小写十六进制 SHA-256）**MUST** 匹配不可变入口 Event/ContentRef 摘要；每个 `derived_artifact_refs[i]` **MUST** 携带有效 SHA-256 `artifact_digest` 并将 `parent_digest` 链式回溯至 `root_source_digest`。
3. **遗忘联动：** 每个派生物继承非空 `forget_cascade_key` 作为不透明的编译器层谱系句柄（处于 `CANDIDATE` 态，待 D/I Forget Fence 权威确立；仅存在该键不替代 D 依赖注册或 `ForgetFenceCursor`）。
4. **封闭四变体 `SourceLocator`：**
   - `Text`：`byte_start < byte_end <= source_byte_len` 且落于有效 UTF-8 标量边界；可选 `(char_start, char_end)` 与 `(line_start, line_end)` 严格遵循成对出现或同时省略约束。
   - `Image`：有限正值 `width_px > 0`、`height_px > 0`、`w > 0`、`h > 0`，满足 `pixel`（`x + w <= width_px`、`y + h <= height_px`）或 `normalized_0_1`（`x + w <= 1.0`、`y + h <= 1.0`）边界。
   - `Media`：`start_ms < end_ms <= duration_ms`，非空 `track_id`，可选 `(frame_start, frame_end)` 成对约束且 `frame_start < frame_end`。
   - `Stream`：非空 `stream_id` 与 `partition_key`，闭区间 `seq_start <= seq_end`，可选 `(event_time_start_utc, event_time_end_utc)` 成对约束，以及有效 SHA-256 `chunk_digest`。
5. **Stage `I` Fail-Closed 错误码：** 不可解析根源、摘要不匹配、派生链断裂、缺失 `forget_cascade_key`、未知变体或越界/畸形定位器 **MUST** fail-closed 并返回 `SPAN_SOURCE_UNRESOLVABLE`、`SPAN_DIGEST_MISMATCH`、`SPAN_DERIVATIVE_CHAIN_BROKEN`、`SPAN_FORGET_KEY_MISSING`、`SPAN_LOCATOR_INVALID` 或 `SPAN_LOCATOR_OUT_OF_BOUNDS`。

## 5. §6.2 CandidateProposition 五字段与计划不晋升结果规则

每个 `CandidateProposition` 携带五个规范模态/证据字段：`memory_class_hint`、`discourse_owner`、`factuality_tag`、`execution_evidence_ref` 与 `meta_event_wrapper`。

任何前瞻性命题（计划、意图、预测、待执行/尝试动作、假设或转述言语行为）在 Stage `I` 中除非**全部六条谓词**确定性成立，否则 **MUST NEVER** 晋升为 `actual_outcome`；任一谓词不满足 **MUST** fail-closed 并返回 **`PLAN_TO_OUTCOME_PROMOTION_REJECTED`**：

1. `execution_evidence_ref` 存在、非 `null`，且解析为受信任的结果分类记录。
2. 所引用执行记录匹配候选命题的目标动作与目标对象。
3. 所引用执行记录匹配候选命题受信任的 `Scope` 与 `environment_scope`。
4. 所引用执行记录匹配候选命题的已授权执行主体/身份绑定。
5. 因果时序成立（执行晚于计划锚点时间戳，或携带可验证的 `causal_plan_binding_id`）。
6. 执行记录终态明确为 `succeeded`。

无论模型置信度高低，未经上述六条谓词验证而由不可信模型直接自标为 `actual_outcome` 的候选 **MUST** 以 `PLAN_TO_OUTCOME_PROMOTION_REJECTED` 拒绝。

## 6. 可证伪验收门禁（`CONTRACT_FROZEN / IMPLEMENTATION_PENDING`）

- **`GATE-COMP-01`（`AF-04-PLAN-NO-PROMOTE`）：** 证明计划、意图、预测、尝试、转述言语行为、不匹配/早于计划/非 `succeeded` 回执以及对抗性高置信度模型自分类均不会晋升为 `actual_outcome`（`I-01, I-03, I-20, I-22`）。
- **`GATE-COMP-02`（`QA-05a/b/c`）：** 证明 §7 确定性优先路由、零 Stage `I` 旁路、有序 `Tier 0 -> Tier 1 (CPU <= 205M) -> Tier 2 (批处理 GPU)` 升级、四种冻结降级状态（`S0_NORMAL`、`S1_BATCH_THROTTLED`、`S2_CPU_TIER1_ONLY`、`S3_DETERMINISTIC_SAFE`）以及 `HW-LOCAL-12G` / `HW-LOCAL-16G` / `HW-LOCAL-UMA-24G` 资源上限（`I-15, I-23, I-24, QA-05`）。
- **`GATE-COMP-03`（`CanonicalSourceSpan` 完整性）：** 证明 `{Text, Image, Media, Stream}` 四变体往返一致性、RFC 8785 JCS `span_digest` 确定性、SHA-256 根/派生链绑定、`forget_cascade_key` 非空性，以及摘要不匹配或无效/越界定位器的 fail-closed 拒绝（`I-05, I-15, I-22`）。
