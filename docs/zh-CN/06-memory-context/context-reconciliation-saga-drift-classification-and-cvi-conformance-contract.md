---
document_metadata:
  domain: memory-context
  role: design-specification
  steward: "Owner G（主责，Storage/Context）；Owner D/F/H/I（跨域联审）"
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
        - "14-ai-development/work-items/AID-2027-460/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Issue #3765（CM19-05）的 Stage 1 候选架构契约；待 Owner 裁决与运行时核验（已锁定 Root blob 3db5dc71453e2105a164729282e9f71806325f80）。"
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
    canonical_scope: "context-reconciliation-saga-drift-classification-and-cvi-conformance-contract"
    canonical_scope_id: "memory-context/context-reconciliation-saga-drift-classification-and-cvi-conformance-contract"
    canonical_scope_keywords:
      - "cm19-05"
      - "context-reconciliation"
      - "drift-matrix"
      - "cvi-01-08"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "06-memory-context/context-reconciliation-saga-drift-classification-and-cvi-conformance-contract.md"
    en: "docs/en/06-memory-context/context-reconciliation-saga-drift-classification-and-cvi-conformance-contract.md"
---

# 上下文对账可恢复 Saga、11 类漂移矩阵、G-CON-01..07 与 CVI-01..08 契约

- 源规范：[规范性原文](../../../06-memory-context/context-reconciliation-saga-drift-classification-and-cvi-conformance-contract.md)
- 源版本：3db5dc71453e2105a164729282e9f71806325f80
- 责任人：Owner G（主责，Storage/Context）；Owner D/F/H/I（跨域联审）
- 状态：**CANDIDATE（Stage 1 架构契约）** — 追踪 Issue `#3765`（`CM19-05`）；关联不变量 `I-07`、`I-08`、`I-10`、`I-14`、`I-16`、`I-17`、`I-20`、`I-22`、`I-23`、`I-24`。
- 基线锚点：`06-memory-context/context-reconciliation.md`、`06-memory-context/context-version-immutability-decision.md`。

## 1. 范围、非重叠边界与基线锚点

本 Stage 1 纯架构契约在基线 `origin/release/2026-12-10 @ acf223d17` 上收口 Issue `#3765`（`CM19-05`，关联不变量 `I-07`、`I-08`、`I-10`、`I-14`、`I-16`、`I-17`、`I-20`、`I-22`、`I-23`、`I-24`）的全部规范层缺口。本契约严格保留 24 条核心架构不变量（`I-01`–`I-24`），不修改任何运行时代码（`rust-impl-out-of-scope`）或被在途 PR 占用的上游基线文件。

- **严格非重叠边界**：不重复 CM16-04（#3493 外科式压缩与 NoOp 代数）、CM17-05（#3541 子模覆盖率/预算）、CM17-06（#3542 水位线重连与作用域证明）或 CM18-05（#3660 增量保留与快照哈希），专攻 11 类条目漂移补偿决策矩阵、可恢复 CAS-Rebase 协调 Saga + G-CON-01..07 竞态线性化，以及 CVI-01..08 声明式一致性测试向量。

### 1.1 精确基线缺口锚点

- `06-memory-context/context-reconciliation.md` §4 L50–L52（11 类漂移与 CAS 重算仅散文）、§6 L86（可恢复 Saga 幂等键缺检查点信封）、§7 L96–L97（`TO_VALIDATE` / `OPEN`）、§9.3 L190–L209（`G-CON-01..07` 缺少线性化点谓词与错误码）、§9.4 L211–L236（`G-CF-01..20` `NOT RUN`）。
- `06-memory-context/context-version-immutability-decision.md` L51–L94（`CV-IMM-01` / `CVI-01..08` 仅单行评审判据，`#1144` 与 `#1151` 仍 `OPEN`/`Unverified`）。

## 2. 防范的生产故障模式

1. **FM-01（静默覆盖 `ConflictChanged` 争议声明）**：协调器用单一首选声明替换冲突条目，消除争议方及溯源，或反向篡改 Canonical 胜出方（违背 `I-14`/`I-07`）。
2. **FM-02（Saga 崩溃重试复活已墓碑化条目）**：Step 3 写墓碑后崩溃，恢复器未重载持久化墓碑与最新 `D ForgetFenceCursor`/`I PermissionEpoch` 即重放旧输入，导致墓碑复活（违背 `I-16`/`I-20`）。
3. **FM-03（CAS Head 竞争静默丢弃并发 Forget）**：普通更新与 Forget 并发竞争 `v7 -> v8`，CAS 失败后盲目 rebase 未重过 `D` 围栏与 `I` 权限门禁（违背 `I-17`/`I-20`/`G-CON-04..05`）。
4. **FM-04（原地修改已提交 `ContextVersion` 回写投递/`Applied` 态）**：破坏快照摘要一致性并混淆 G 版本与 H/C 投递证明（违背 `CVI-01`/`CVI-05`/`I-10`/`I-17`）。

## 3. 字段级规范契约

### 3.1 `EntryDriftClassificationAndCompensationTable`

严格排他优先级表（最小 `priority_rank` 胜出）：`Forgotten`(1) > `PermissionRevoked`(2) > `ScopeMismatch`(3) > `Retracted`(4) > `Unknown`(5) > `Expired`(6) > `ConflictChanged`(7) > `SourceUnavailable`(8) > `Superseded`(9) > `StaleRevision`(10) > `Valid`(11)。

`Forgotten`/`PermissionRevoked`/`ScopeMismatch`/`Retracted` 必须 (MUST) 立即写持久化 `deny_tombstone`；`ConflictChanged` 必须 (MUST) 执行 `DEFER_AND_PRESERVE_DISPUTE` 保留全部 `competing_claim_refs[]` 与溯源（严禁 (MUST NOT) 单方替换，`I-14`）；`Unknown` 必须 (MUST) 执行 `BLOCK_FAIL_CLOSED`；Context `REMOVE` 严禁 (MUST NOT) 触发 Canonical Forget（`I-07`/`I-08`）。

### 3.2 `ResumableReconciliationSagaAndRaceLinearizationContract`

检查点信封必须 (MUST) 绑定复合幂等键 `(trigger_id, scope_ref, target_watermark_vector, payload_hash)`（各权威游标类型分离，严禁 (MUST NOT) 折叠为单一整数）；`STAGE_3_TOMBSTONE_INSTALLED` 必须 (MUST) 为不可逆安全枢轴；`max_cas_rebase_attempts` 与退避策略标 `[TO_VALIDATE]`（`I-22`），耗尽后转 `BLOCKED_CAS_BUDGET_EXHAUSTED`。

必须 (MUST) 为 `G-CON-01..07` 全部 7 类竞态绑定精确线性化点与胜出谓词，确保 Forget（`G-CON-05`）与 Permission Revocation（`G-CON-06`）在可见性跃迁或最终推理提交前恒胜。

### 3.3 `CVI01To08ImmutabilityConformanceMatrix`

必须 (MUST) 为 `CV-IMM-01`（`CVI-01..08`）提供声明式正/负向向量，彻底将不可变版本内核与外部可变运行态（`current_head_pointer`、投递尝试、`Applied` 证明、健康态、索引/缓存）隔离。

任何原地修改已提交 `ContextVersion` 的尝试必须 (MUST) 100% 触发 `ERR_CM19_CVI01_IMMUTABLE_VERSION_MUTATION` 或 `ERR_CM19_CVI05_MUTABLE_STATE_EMBEDDED`。

## 4. Fail-Closed 错误码与可证伪验收门禁

- **规范错误码**：`ERR_CM19_FORGET_RESURRECTION_ATTEMPT`、`ERR_CM19_DISPUTED_CLAIM_SILENT_OVERWRITE`、`ERR_CM19_UNKNOWN_DRIFT_FAIL_OPEN`、`ERR_CM19_IDEMPOTENCY_KEY_REUSE`、`ERR_CM19_STALE_DELIVERY_TARGET`、`ERR_CM19_AUTH_EPOCH_STALE`、`ERR_CM19_CVI01_IMMUTABLE_VERSION_MUTATION`、`ERR_CM19_CVI05_MUTABLE_STATE_EMBEDDED`

1. **`GATE-CM19-05-01`**：11 类漂移单信号与多信号叠加测试 100% 按优先级表确定性分类，ConflictChanged 零静默单方替换，Unknown 100% Fail-Closed。
2. **`GATE-CM19-05-02`**：Step 3 写墓碑后在 Step 4..10 任意点注入崩溃重试，零已墓碑化条目复活。
3. **`GATE-CM19-05-03`**：并发更新与 Forget/Revocation 竞争 Head CAS 时，未重过 D 围栏/I 权限的 rebase 100% 拒绝；超 max_cas_rebase_attempts 转 BLOCKED_CAS_BUDGET_EXHAUSTED。
4. **`GATE-CM19-05-04`**：G-CON-01..07 全部 7 类竞态注入向量 100% 满足规定线性化胜出谓词与拒绝错误码。
5. **`GATE-CM19-05-05`**：CVI-01..08 正/负向向量 100% 通过，任何原地修改已提交版本或内嵌投递/Applied 状态 100% 失败。
6. **`GATE-CM19-05-06`**：Stage 1 独立规范及 docs/{en,zh-CN}/ 双语镜像满足 I-23/I-24，扇出/重试/重连收敛参数均标 [TO_VALIDATE]（I-22）。

## 5. 外部权威参考

- [Garcia-Molina & Salem, Sagas (SIGMOD 1987)](https://dl.acm.org/doi/10.1145/38713.38742)
- [Kubernetes Controllers](https://kubernetes.io/docs/concepts/architecture/controller/)
- [Kubernetes API Concepts](https://kubernetes.io/docs/reference/using-api/api-concepts/)
- [Pat Helland, Idempotence Is Not a Medical Condition (ACM Queue 2012)](https://queue.acm.org/detail.cfm?id=2187821)
- [Temporal Durable Execution](https://docs.temporal.io/durable-execution)
- [D'Osualdo et al., POPL 2023](https://dl.acm.org/doi/pdf/10.1145/3571219)
