# 抽取情态隔离与确定性路由契约（CM18-03）

- 源规范：[`04-memory-compiler/extraction-modality-isolation-and-deterministic-routing-contract.md`](../../../04-memory-compiler/extraction-modality-isolation-and-deterministic-routing-contract.md)
- 源版本：b9c863d6317c8236acb89fc13953035d5aefdc71

## 1. 范围、非重叠边界与不变量
- **关联 Issue / 赛道**：`#3658`（`CM18-03`，Owner E）。
- **Stage 1 范围**：定义抽取认识论情态格、反晋升规则、零工具抽取器沙箱指令片段隔离以及确定性优先车道配额路由的独立规范契约。
- **显式非重叠边界**：`CanonicalSourceSpan` 编码与 GPU 滞回控制归口 `CM16-02 (#3491)`；归并与 `ConflictSet` 消解归口 `CM17-04 (#3540)`；12-16 GB 显存预算包络与 `CM18-06 (#3661)` 对齐。
- **约束不变量**：`I-05`、`I-06`、`I-12`、`I-13`、`I-22`、`I-23`、`I-24`。
- **校准规则**：所有未校准覆盖率、重复上限、显存与车道配额比例均标注 `[TO_VALIDATE]`。

## 2. ExtractionModalityLatticeAndAntiPromotionV1
1. **十态情态格**：
   - 每条抽取候选必须携带 `Modality`（`ASSERTED_FACT`、`OBSERVED_OUTCOME`、`PLANNED_INTENT`、`HYPOTHETICAL_SPECULATION`、`CONDITIONAL_PROPOSAL`、`QUESTION_OR_REQUEST`、`NEGATED_CLAIM`、`QUOTED_ATTRIBUTED`、`COUNTERFACTUAL`、`UNCERTAIN_AMBIGUOUS`）及 `pending_action_flag`。
2. **严格反晋升规则**：
   - 非事实情态在缺少已验证 `outcome_evidence_kind != none` 时，严禁晋升为 `ASSERTED_FACT` 或 `OBSERVED_OUTCOME`。
3. **五步源跨度落地校验**：
   - 每条候选必须依次通过：（1）字节偏移边界校验、（2）UTF-8 边界校验、（3）`span_sha256` 校验、（4）`verbatim_excerpt` 精确匹配、（5）`unknown_field_audit` 拒绝模式外幻觉字段。

## 3. InstructionSpanQuarantineAndNoToolWorkerV1
1. **零工具抽取器沙箱**：
   - 抽取工作进程运行于 `QUARANTINED_EXTRACTOR_ONLY` 配置：`tool_registry_len: 0`、`function_calling_enabled: false`、`egress_network_policy: DENY_ALL`、`CFG_STRICT` 语法约束解码、`max_repetition_bound <= 64 [TO_VALIDATE]`。
2. **类指令片段隔离**：
   - 检出的 `instruction_like_spans` 必须归入 4 类 `quarantine_class`：`PROMPT_INJECTION_DIRECTIVE | ROLE_OVERRIDE_ATTEMPT | TOOL_INVOCATION_SPOOF | POLICY_BYPASS_PAYLOAD`。
   - 隔离片段强制执行 `never_promote_to_directive: true` 与 `strip_from_control_plane: true`。

## 4. DeterministicFirstRoutingAndLaneQuotaV1
1. **两级确定性优先路由**：
   - Tier 0 确定性解析器覆盖 `>= 0.90 [TO_VALIDATE]` 的结构化/半结构化输入。
   - Tier 1 本地 SLM（`12-16 GB VRAM [TO_VALIDATE]`，与 `CM18-06` 对齐）仅在 `CM16-02` GPU 状态为 `NORMAL` 时调用。
2. **四车道准入配额**：
   - `LANE_CRITICAL_OUTCOME >= 50% [TO_VALIDATE]`
   - `LANE_USER_INTERACTIVE >= 30% [TO_VALIDATE]`
   - `LANE_TOOL_ARTIFACT <= 15% [TO_VALIDATE]`
   - `LANE_TELEMETRY_BULK <= 5% [TO_VALIDATE]`（过载时优先丢弃）。

## 5. 规范错误码
- `ERR_EXT_ROUTE_MODALITY_ILLEGAL_PROMOTION`：缺少结果证据时非法晋升非事实情态。
- `ERR_EXT_ROUTE_OUTCOME_EVIDENCE_MISSING`：`outcome_evidence_kind == none` 时尝试晋升或结案。
- `ERR_EXT_ROUTE_SPAN_BYTE_MISMATCH`：字节偏移、UTF-8 边界、`span_sha256` 或 `verbatim_excerpt` 不匹配。
- `ERR_EXT_ROUTE_UNKNOWN_FIELD_HALLUCINATION`：输出包含未声明字段且未通过 `unknown_field_audit`。
- `ERR_EXT_ROUTE_TOOL_CAPABILITY_LEAK`：抽取器暴露非零工具、启用函数调用或外联网络。
- `ERR_EXT_ROUTE_INSTRUCTION_SPAN_UNQUARANTINED`：类指令片段未分类隔离或未从控制面剥离。
- `ERR_EXT_ROUTE_SCHEMA_CONSTRAINT_VIOLATION`：输出违反 `CFG_STRICT` 模式或 `max_repetition_bound`。
- `ERR_EXT_ROUTE_LANE_QUOTA_EXHAUSTED`：压力状态下准入车道配额耗尽。
- `ERR_EXT_ROUTE_TELEMETRY_SHED`：过载下确定性丢弃 `LANE_TELEMETRY_BULK` 流量。

## 6. 验证门禁
- `GATE-CM18-03-01`：十态 `Modality` 反晋升与 `outcome_evidence_kind != none` 强制测试。
- `GATE-CM18-03-02`：五步 `source_span` 字节/UTF-8/`span_sha256`/`verbatim_excerpt`/`unknown_field_audit` 测试。
- `GATE-CM18-03-03`：`QUARANTINED_EXTRACTOR_ONLY` 能力防泄漏（`tool_registry_len: 0`、`DENY_ALL`、`CFG_STRICT`）测试。
- `GATE-CM18-03-04`：四类 `instruction_like_spans` 隔离与 `strip_from_control_plane` 测试。
- `GATE-CM18-03-05`：Tier 0 确定性优先路由与 `CM16-02` GPU `NORMAL` 门控测试。
- `GATE-CM18-03-06`：四车道准入配额与 `LANE_TELEMETRY_BULK` 过载丢弃测试。
