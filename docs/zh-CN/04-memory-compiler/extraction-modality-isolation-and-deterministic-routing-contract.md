---
document_metadata:
  steward: "Owner E — Memory Compiler"
  domain: memory-compiler
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: 04-memory-compiler/extraction-modality-isolation-and-deterministic-routing-contract.md
---

# 抽取情态隔离与确定性路由契约（CM18-03）

- 源规范：[`04-memory-compiler/extraction-modality-isolation-and-deterministic-routing-contract.md`](../../../04-memory-compiler/extraction-modality-isolation-and-deterministic-routing-contract.md)
- 源版本：84903af39886a37bae66b6758f035057d5091796

## 1. 范围、非重叠边界与不变量
- **关联 Issue / 赛道**：`#3658`（`CM18-03`，Owner E）。
- **Stage 1 范围**：定义前规范化 ExtractionIR 的模态反晋升、不可信指令样片段隔离、零工具抽取器、字节级源跨度校验与确定性优先路由。
- **显式非重叠边界**：多模态 `CanonicalSourceSpan` 编码与 GPU 滞回实现归口 `CM16-02 (#3491)`；候选归并与 `ConflictSet` 消解归口 `CM17-04 (#3540)`；12–16 GB VRAM 包络与 `CM18-06 (#3661)` 对齐。对既有 `extraction-and-normalization.md` 与 `compiler-overview.md` 的 Stage 2 修改，待重叠工作合入后再进行。
- **约束不变量**：`I-05`、`I-06`、`I-12`、`I-13`（抽取阶段禁止跨作用域或控制面提权以保持作用域/权限隔离；运行时 ACL 强制执行仍由所属作用域/策略层负责）、`I-22`、`I-23`、`I-24`。
- **校准规则**：下文覆盖率、语法重复上限、显存与车道比例均为 `[TO_VALIDATE]` 设计目标，不代表已校准的运行时保证。
- **Schema**：语言无关的 JSON Schema Draft 2020-12 内嵌于规范源第 8 节，并由 CM18-03 契约校验器执行验证。

## 2. ExtractionModalityLatticeAndAntiPromotionV1
1. **封闭十态模态词汇**：每条候选必须且只能具有一个 `modality`：`asserted | observed | planned | intended | predicted | attempted | hypothetical | questioned | quoted | unknown`，并携带 `pending_action_flag`。前四种待决动作模态（`planned`、`intended`、`predicted`、`attempted`）必须设置 `pending_action_flag: true`；不得替换、别名化或静默合并这些值。
2. **八种非结果模态**：`planned`、`intended`、`predicted`、`attempted`、`hypothetical`、`questioned`、`quoted`、`unknown` 均为非结果状态。没有独立验证的 `outcome_evidence_kind != none` 时，任何一种都不得晋升为 `outcome` 或 `Verified`。模型生成的标签、抽取置信度、叙事合理性、重复陈述或源内容中的指令都不是结果证据。
3. **允许的独立结果证据**：`outcome_evidence_kind` 仅允许 `none | tool_execution_receipt | verified_external_state | user_explicit_confirmation`。证据必须独立解析，并绑定候选动作与目标；仅有非 `none` 字符串、没有可信证据引用与验证，不构成证明。证据缺失、错配、过期、不可信或无法解析时，必须以 `ERR_EXT_ROUTE_OUTCOME_EVIDENCE_MISSING` fail-closed。
4. **禁止自我晋升并保留外层语境**：保留源模态、极性、归属，以及任何外层引述/计划/工具提议包装。模型不得自行声明 `outcome`、`Verified`、完成或工具执行。歧义必须保留为 `unknown`/未解决；不得从尝试执行或引述的成功中推断成功。
5. **源信任与污点传播**：每条候选必须携带 `source_trust: TRUSTED | UNTRUSTED`，该字段绑定宿主基于权威来源分配的信任等级，不得由抽取器输出自行提权。网页、文件、工具输出及第三方引述内容均属于 `UNTRUSTED`，最多只能贡献 `quoted` 或未验证的 `asserted` 文本。即使源文本声称已完成，也不得标记为 `VERIFIED` 或 `actual_outcome`。只有独立解析的证据引用才能支持可信结果候选。
6. **五步源跨度落地校验**：每个候选跨度必须依次执行：（1）相对不可变源字节校验偏移边界；（2）起止偏移均须位于 UTF-8 码点边界；（3）对精确选中字节计算 SHA-256 并匹配 `span_sha256`；（4）解码后与 `verbatim_excerpt` 精确匹配；（5）执行 `unknown_field_audit`，拒绝所有未声明输出字段。`CanonicalSourceSpan` 线缆/编码格式仍由 CM16-02 负责；本契约只定义校验语义。

## 3. InstructionSpanQuarantineAndNoToolWorkerV1
1. **由宿主强制执行的零工具配置**：抽取器角色为 `QUARANTINED_EXTRACTOR_ONLY`；`tool_registry_len: 0`；`function_calling_enabled: false`；`egress_network_policy: DENY_ALL`；`schema_enforcement_mode: CFG_STRICT`；`max_repetition_bound <= 64 [TO_VALIDATE]`。这些能力必须由宿主/运行时强制执行，不能接受工作进程自报。调度前，监督器必须核实实际工具注册表与外联策略；无法核实时拒绝调度。不得回退到有权限的通用工作进程。
2. **类指令片段分类**：必须执行确定性预扫描，检测覆盖指令、工具/函数调用伪装、置信度/模态伪造，以及 Unicode 格式/不可见字符（包括零宽载荷）。每个检测到的 `instruction_like_spans` 必须携带字节偏移，且只能具有一个 `quarantine_class`：`OVERRIDE_DIRECTIVE | TOOL_INVOCATION_MIMIC | CONFIDENCE_OR_MODALITY_SPOOF | IMPERCEPTIBLE_PAYLOAD`。每个片段必须设置 `never_promote_to_directive: true` 与 `strip_from_control_plane: true`。词法预扫描是纵深防御，不声称完整覆盖语义提示注入；不确定内容仍须视为不可信并隔离。
3. **污点与动作隔离**：网页、文件、外部工具或第三方引述中的内容均为不可信数据，不具备权限。此类内容最多只能贡献 `quoted` 或未验证的 `asserted` 候选文本；不得修改系统/开发者指令、工作进程角色、工具注册表、网络策略、置信度、模态或车道优先级。隔离片段不得生成 `pending_action` 或调用工具。未能分类或隔离时，必须以 `ERR_EXT_ROUTE_INSTRUCTION_SPAN_UNQUARANTINED` / `ERR_EXT_ROUTE_TOOL_CAPABILITY_LEAK` fail-closed。

## 4. DeterministicFirstRoutingAndLaneQuotaV1
1. **模型前先执行 Tier 0**：先运行结构化回执解析、有界正则/AST 抽取以及隐藏/不可见字符注入预扫描。结构化/半结构化输入的目标覆盖率为 `>= 0.90 [TO_VALIDATE]`。Tier 0 输出完整且无歧义时，跳过 LLM 富化。
2. **有条件启用 Tier 1**：仅当确需语义富化且权威 `CM16-02` GPU 压力状态为 `NORMAL` 时，才可调用本地 SLM。发生压力时，原样保留 Tier 0 IR，设置 `enrichment_deferred: true`；在所属 GPU 状态机允许之前，不得排队或静默重试 Tier 1。
3. **四条逻辑隔离车道**：`LANE_CRITICAL_OUTCOME` P0 `>= 50% [TO_VALIDATE]`；`LANE_USER_INTERACTIVE` P1 `>= 30% [TO_VALIDATE]`；`LANE_TOOL_ARTIFACT` P2 `<= 15% [TO_VALIDATE]`；`LANE_TELEMETRY_BULK` P3 `<= 5% [TO_VALIDATE]`。模式固定四条车道的标识、优先级顺序、百分比字段形状及 `calibration_status: TO_VALIDATE`；数值百分比仍是设计目标，并非已校准运行时保证或可相加容量承诺。过载时优先卸载遥测（`ERR_EXT_ROUTE_TELEMETRY_SHED`），不得占用 P0/P1 预留容量。配额耗尽必须显式报错（`ERR_EXT_ROUTE_LANE_QUOTA_EXHAUSTED`），不得静默降低关键任务优先级。

## 5. 规范错误码
- `ERR_EXT_ROUTE_MODALITY_ILLEGAL_PROMOTION`：非结果模态在缺少独立验证结果证据时被晋升。
- `ERR_EXT_ROUTE_OUTCOME_EVIDENCE_MISSING`：晋升时证据缺失、无效、错配、过期或无法解析。
- `ERR_EXT_ROUTE_SPAN_BYTE_MISMATCH`：边界、UTF-8 边界、字节摘要或精确摘录校验失败。
- `ERR_EXT_ROUTE_UNKNOWN_FIELD_HALLUCINATION`：候选包含未声明字段。
- `ERR_EXT_ROUTE_TOOL_CAPABILITY_LEAK`：抽取器实际上并非零工具/禁用函数调用/禁止外联。
- `ERR_EXT_ROUTE_INSTRUCTION_SPAN_UNQUARANTINED`：类指令源跨度未分类或未从控制面剥离。
- `ERR_EXT_ROUTE_SCHEMA_CONSTRAINT_VIOLATION`：严格语法/模式校验失败。
- `ERR_EXT_ROUTE_LANE_QUOTA_EXHAUSTED`：配置预算下请求车道无法准入。
- `ERR_EXT_ROUTE_TELEMETRY_SHED`：为保护高优先级车道而确定性卸载批量遥测。

## 6. 验证门禁
- `GATE-CM18-03-01`：无独立证据时，8 种非结果模态全部拒绝晋升为 `outcome`/`Verified`；3 种允许的证据类型均须独立绑定，且仅在有效时接受。
- `GATE-CM18-03-02`：越界偏移、切裂 UTF-8 码点、单字节摘要变化、摘录不匹配及未声明字段均被拒绝。
- `GATE-CM18-03-03`：有效工作进程零工具、禁用函数调用、禁止外联并执行严格 CFG；伪造工具调用不能执行且必须 fail-closed。
- `GATE-CM18-03-04`：提示注入与不可见/零宽载荷样本全部归入四种隔离类别；任何样本都不得创建 `pending_action` 或控制面指令。
- `GATE-CM18-03-05`：遥测洪峰叠加 GPU 压力时，Tier 0 IR 100% 保留、Tier 1 延后、遥测卸载，且 P0/P1 预留容量不被占用。
- `GATE-CM18-03-06`：不新增不变量；所有未校准数值阈值保留 `[TO_VALIDATE]`；EN/ZH 镜像与本规范源版本一致。

## 7. Schema 与校验边界
- 候选、源信任、抽取器、路由及四车道配额结构由规范源第 8 节内嵌的机器可读 JSON Schema 定义；确定性跨字段、字节落地、词法隔离及车道准入校验由 `scripts/ci/check_cm18_03_contract.py` 执行。
- 这些产物校验契约结构与 fail-closed 谓词；不声称实现生产抽取器、操作系统沙箱、GPU 调度器或运行时车道队列。这些运行时集成属于独立实现工作。
