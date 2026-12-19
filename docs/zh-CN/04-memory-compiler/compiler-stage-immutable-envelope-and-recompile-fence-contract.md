---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Issue #3391（CM14-03）的 Draft/Candidate 规范性契约：五阶段不可变 StageEnvelope、只提案巩固与 RecompileWorkItemRegistration 遗忘围栏继承。"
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
    canonical_status: Candidate
    canonical_scope: "Normative design contract and falsifiable acceptance gates for 5-stage immutable StageEnvelope, Proposal-Only consolidation, and RecompileWorkItemRegistration forget-fence inheritance (Issue #3391 / CM14-03)"
    canonical_scope_id: "memory-compiler/stage-immutable-envelope-proposal-only-recompile-fence"
    canonical_scope_keywords:
      - compiler-stage-envelope
      - proposal-only-consolidation
      - recompile-lineage
      - forget-barrier-inheritance
      - provenance-span
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/compiler-stage-immutable-envelope-and-recompile-fence-contract.md"
    en: "docs/en/04-memory-compiler/compiler-stage-immutable-envelope-and-recompile-fence-contract.md"
    zh-CN: null
---

# Memory Compiler 五阶段不可变信封、只提案巩固与重编译遗忘围栏契约

- 版本：1.0.0-draft
- 状态：**Draft / Candidate**（拟议规范性架构目标；合入并通过 Owner 批准前非最终 SSOT）
- 源规范：[规范性原文](../../../04-memory-compiler/compiler-stage-immutable-envelope-and-recompile-fence-contract.md)
- 源版本：cc04d1150ea3977beb86ffd765febb5799739b07
- 范围：Issue #3391（`CM14-03`，收口 `E-OPEN-01`、`E-OPEN-07` 与 `OPEN-D-RECOMPILE-03`）的独立零碰撞规范性契约与可证伪验收门禁（`GATE-MC-STAGE-01..06`）；零 `crates/**` 改动且严格遵循 `I-01..I-24`。

## 1. 权威边界与规范基线

1. **Owner 权责划分**：**Owner E（Memory Compiler）** 主责 5 阶段不可变信封生成、只读巩固提案产出与确定性重编译工作项注册。**Owner D（Canonical Memory）** 独享权威记忆写入、生命周期状态迁移与 `ConflictSet` 裁决权（`in_place_overwrite_forbidden = true`）。**Owner B（Domain Model）** 负责领域 Schema 与语义定义，不承担运行态真值裁决。
2. **与既有契约的关系**：本独立零碰撞规范收口 [04-memory-compiler README](README.md) 中的 `E-OPEN-01` 与 `E-OPEN-07`、收口 [模块基线与红线](../../../04-memory-compiler/module-baseline-and-redlines.zh-CN.md) 中的 `OPEN-D-RECOMPILE-03`，并在不修改原文件及 `crates/**` 的前提下规范性增补 [编译器阶段契约](compiler-stage-contract.md) 与 [巩固与冲突解决](consolidation-and-conflict-resolution.md)。全部规则严格遵循既有 24 条封闭不变量集合（`I-01..I-24`），不引入新不变量。
3. **单一签发方围栏消费**：Owner E 消费 Owner D 的 `ForgetFence` 与 `global_tombstone_watermark`，严禁（MUST NOT）自行铸造、签发、降低或绕过任何遗忘围栏或墓碑水位线。
4. **外部权威标准与工程对标**：内容寻址确定性哈希链对标 [Bazel Remote Execution API v2 (`remote_execution.proto`)](https://github.com/bazelbuild/remote-apis/blob/main/build/bazel/remote/execution/v2/remote_execution.proto)、[Nix RFC 0062 Content-Addressed Paths](https://github.com/NixOS/rfcs/blob/master/rfcs/0062-content-addressed-paths.md) 与 [BuildStream 2.3 Strict Mode](https://docs.buildstream.build/2.3/developing/strict-mode.html)；血缘追踪与增量重算对标 [OpenLineage ParentRun Facet Spec](https://openlineage.io/docs/spec/facets/run-facets/parent_run/)、[dbt State Overview](https://docs.getdbt.com/docs/deploy/dbt-state-about) 与 [dbt Incremental Models FAQ](https://docs.getdbt.com/faqs/State/incremental-models)；记忆编译与增量巩固对标 [Mem0 (arXiv:2504.19413)](https://arxiv.org/abs/2504.19413) 与 [Zep / Graphiti (arXiv:2501.13956)](https://arxiv.org/abs/2501.13956)。

## 2. 五阶段不可变 `StageEnvelope` 契约（`E-OPEN-07`）

### 2.1 有序五阶段哈希链

Memory Compiler 流水线按严格顺序执行五个阶段：`(1) Ingestion`、`(2) Extraction`、`(3) Normalization`、`(4) Staging`（`STAGED_PRIVATE` 派生产物 + `PREPARED_HIDDEN` 发布元组）与 `(5) Publication Gate`。每次阶段执行必须（MUST）产出串联完整哈希链的不可变 `StageEnvelope`：

| 字段 | 类型 | 规范性约束 |
|---|---|---|
| `stage_envelope_id` | `sha256` | 确定性摘要 `SHA-256(JCS({stage_order, prev_stage_digest, input_digest, stage_param_digest, compiler_version}))` |
| `stage_name` | `enum` | 封闭集合 `INGESTION \| EXTRACTION \| NORMALIZATION \| STAGING \| PUBLICATION_GATE` |
| `stage_order` | `u8` | 与 `stage_name` 严格对应的单调序号 `1..5` |
| `prev_stage_digest` | `sha256` | 仅 Stage 1 使用创世哨兵 `sha256:0000000000000000000000000000000000000000000000000000000000000000`；Stage 2..5 必须（MUST）等于上游阶段 `output_digest` |
| `input_digest` | `sha256` | 阶段输入载荷的精确规范摘要 |
| `stage_param_digest` | `sha256` | 确定性逻辑阶段参数的 RFC 8785 JCS 规范 SHA-256 摘要 |
| `output_digest` | `sha256` | 阶段输出制品的精确规范摘要 |
| `compiler_version` | `string` | 锁定的不可变编译器发布版本标识 |
| `provenance_span` | `ProvenanceSpan` | 强制结构化上游事件与字节/Token 偏移锚点（`I-05`） |
| `failure_code` | `MC_STAGE_* \| null` | 成功时为 `null`；失败时为封闭结构化失败码 |

### 2.2 去噪规范化 `stage_param_digest` 计算

1. `stage_param_digest` 必须（MUST）仅针对确定性逻辑阶段参数采用 RFC 8785 JCS（JSON Canonicalization Scheme）计算。
2. 规范化过程必须（MUST）在哈希前显式剥离非确定性运行噪声字段，包括 `wall_clock_ts`、`worker_host`、`worker_pid`、`trace_span_id`、`request_id` 与 `attempt_generation`。
3. 变更任意被剥离的运行噪声字段严禁（MUST NOT）改变 `stage_param_digest` 或 `stage_envelope_id`。

### 2.3 强制 `ProvenanceSpan` 与封闭 `MC_STAGE_*` 失败码分类

1. 每条阶段制品必须（MUST）携带非空 `ProvenanceSpan`，包含 `source_event_id`、`source_payload_digest`、`byte_offset_start`、`byte_offset_end`、`token_offset_start`、`token_offset_end` 与 `upstream_stage_envelope_ids[]`（`I-05`）。
2. 若 `ProvenanceSpan` 缺失、边界倒置（`byte_offset_start > byte_offset_end` 或 `token_offset_start > token_offset_end`）或遗漏上游信封锚点，下游阶段必须（MUST）Fail-Closed 拒收。
3. 所有阶段失败必须（MUST）使用封闭结构化 `MC_STAGE_*` 枚举：
   - `MC_STAGE_INPUT_DIGEST_MISMATCH`：输入载荷摘要与上游 `output_digest` 或已接收回执摘要不匹配。
   - `MC_STAGE_PREV_CHAIN_BROKEN`：`prev_stage_digest` 破坏五阶段哈希链连续性。
   - `MC_STAGE_PARAM_CANONICALIZATION_ERROR`：阶段参数无法通过 RFC 8785 JCS 规范化或泄漏非确定性字段。
   - `MC_STAGE_PROVENANCE_SPAN_MISSING`：强制 `ProvenanceSpan` 缺失或格式非法（`I-05`）。
   - `MC_STAGE_SCHEMA_VALIDATION_FAILED`：阶段中间表示未通过 Owner B 领域 Schema 校验。
   - `MC_STAGE_PROPOSAL_BOUNDARY_VIOLATION`：输出企图直接修改权威态或遗漏 `in_place_overwrite_forbidden = true`（`I-14`）。
   - `MC_STAGE_RECOMPILE_BARRIER_REGRESSION`：重编译子项遗忘围栏低于继承水位线（`I-20`）。
   - `MC_STAGE_INTERNAL_NON_DETERMINISTIC`：重放检测到相同逻辑输入产生不同 `output_digest`。
4. 任意未知或未注册的 `MC_STAGE_*` 失败码必须（MUST）Fail-Closed 拒收，严禁（MUST NOT）降级为可重试告警。

## 3. 只提案不覆写巩固与冲突消解契约（`E-OPEN-01`）

1. **五类封闭只读提案对象**：Owner E 产出的全部巩固与冲突分析结果必须（MUST）归属以下五类只读提案对象之一：
   - `ConsolidationProposal`
   - `DuplicateAssessment`
   - `ClaimRevisionProposal`
   - `ConflictSetProposal`
   - `EvidenceComparison`
2. **字段级不可覆写机械守卫**：五类提案对象的每个实例必须（MUST）携带字面布尔字段 `in_place_overwrite_forbidden = true`，并同步携带 `proposal_id`、`target_authority = "OWNER_D_CANONICAL_MEMORY"`、`scope_refs[]`、`provenance_span`、`expected_canonical_version` 与 `policy_version`。任何缺失 `in_place_overwrite_forbidden` 或将其设为 `false` 的提案必须（MUST）以 `MC_STAGE_PROPOSAL_BOUNDARY_VIOLATION` Fail-Closed 拒收。
3. **Owner D 独享权威裁决权（`I-14`）**：提案仅作为不可信候选排他提交至 **Owner D（Canonical Memory）** 执行权威裁决、`ConflictSet` 登记与规范落盘。Owner E 严禁（MUST NOT）原地覆写权威 Claim 或 Fact、严禁（MUST NOT）宣称 Canonical Truth、且严禁（MUST NOT）直接推进生命周期状态。Owner B 仅拥有领域类型定义权，不承担运行态真值裁决。

## 4. 重编译血缘与遗忘围栏水位继承契约（`OPEN-D-RECOMPILE-03`）

每次重编译派生在进入 Stage 1 前必须（MUST）登记 `RecompileWorkItemRegistration` 记录：

| 字段 | 类型 | 规范性约束 |
|---|---|---|
| `producer_work_item_id` | `sha256` | 确定性子工作项 ID `SHA-256(JCS({root_work_item_id, parent_work_item_id, recompile_reason_code, target_compiler_version, stage_param_digest, effective_forget_barrier_epoch}))`（`I-16`） |
| `parent_work_item_id` | `OpaqueId` | 触发本次重编译的直接父工作项 ID（`I-05`） |
| `root_work_item_id` | `OpaqueId` | 不可变源头根工作项 ID，保证完整血缘链路（`I-05`） |
| `parent_forget_barrier_epoch` | `u64` | 父工作项记录的遗忘围栏纪元 |
| `global_tombstone_watermark` | `u64` | 注册时观测到的 Owner D 权威全局墓碑水位线 |
| `effective_forget_barrier_epoch` | `u64` | 强制继承围栏 `max(parent.forget_barrier_epoch, global_tombstone_watermark)`（`I-20`） |
| `recompile_reason_code` | `string` | 封闭原因码（`SCHEMA_UPGRADE \| COMPILER_UPGRADE \| POLICY_RECOMPUTE \| REPAIR`） |

1. **确定性幂等子项派生（`I-16`）**：重复提交相同重编译请求必须（MUST）派生完全相同的 `ProducerWorkItemId`，确保幂等重试且不产生重复派生扇出。
2. **血缘完整性（`I-05`）**：每条重编译派生项必须（MUST）显式绑定 `parent_work_item_id` 与 `root_work_item_id`；孤立无父/无根重编译项必须（MUST）Fail-Closed 拒收。
3. **单调不减遗忘围栏继承（`I-20`）**：每个重编译子项必须（MUST）满足 `effective_forget_barrier_epoch >= max(parent.forget_barrier_epoch, global_tombstone_watermark)`。任何企图以更低围栏纪元注册或执行重编译子项的行为必须（MUST）以 `MC_STAGE_RECOMPILE_BARRIER_REGRESSION` Fail-Closed 拒收，确保已被遗忘的数据永不在重编译中复活。

## 5. 可证伪验收门禁（`GATE-MC-STAGE-01..06`）

以下六项验收门禁必须（MUST）在蓄意反例上失败、在合规输入上通过：

| 门禁编号 | 目标要求 | 关联不变量 | 证伪 / 通过条件 |
|---|---|---|---|
| `GATE-MC-STAGE-01` | 五阶段 `StageEnvelope` 哈希链与去噪 `stage_param_digest` | `I-05`, `I-16` | 完整五阶段链端到端校验通过；变更 `wall_clock_ts`、`worker_host` 或 `trace_span_id` 不改变 `stage_param_digest`；破坏 `prev_stage_digest` 以 `MC_STAGE_PREV_CHAIN_BROKEN` Fail-Closed 拒收。 |
| `GATE-MC-STAGE-02` | 只提案巩固边界 | `I-14` | 五类提案全部携带 `in_place_overwrite_forbidden = true` 与 `target_authority = "OWNER_D_CANONICAL_MEMORY"`；遗漏守卫或指向非 Owner D 存储以 `MC_STAGE_PROPOSAL_BOUNDARY_VIOLATION` Fail-Closed 拒收。 |
| `GATE-MC-STAGE-03` | 确定性重编译子项 ID | `I-16` | 重复提交相同重编译输入生成逐位一致的 `ProducerWorkItemId`；变更逻辑参数生成不同 ID。 |
| `GATE-MC-STAGE-04` | 单调遗忘围栏继承 | `I-20` | 重编译子项满足 `effective_forget_barrier_epoch = max(parent.forget_barrier_epoch, global_tombstone_watermark)`；任意严格更低纪元以 `MC_STAGE_RECOMPILE_BARRIER_REGRESSION` Fail-Closed 拒收。 |
| `GATE-MC-STAGE-05` | `ProvenanceSpan` 与封闭 `MC_STAGE_*` 枚举 | `I-05` | 缺失或非法 `ProvenanceSpan` 或未知 `MC_STAGE_*` 失败码 Fail-Closed 拒收；合法跨度精确锚定源事件与字节/Token 偏移。 |
| `GATE-MC-STAGE-06` | 双语对齐与纯架构边界 | `I-23`, `I-24` | 根规范与 `docs/{en,zh-CN}/` 镜像在标题树、RFC 2119 动词与 `源版本` blob SHA 上 1:1:1 一致；零 `crates/**` 改动且严守 `I-01..I-24`。 |
