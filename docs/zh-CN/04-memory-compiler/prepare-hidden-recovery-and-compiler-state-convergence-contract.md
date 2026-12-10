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
      last_verified_date: "2026-12-10"
      last_verification_note: "简体中文镜像与根目录规范正本 Blob 97366b55b188bba2abae0907f45bc5036f89dd2b 保持 1:1 对齐（Issue #2914 / Bug-08）。"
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
    canonical_scope: "Prepare-Hidden Cross-Authority Recovery and Compiler State Machine Convergence Contract"
    canonical_scope_id: "memory-compiler/prepare-hidden-recovery-and-compiler-state-convergence-contract"
    canonical_scope_keywords:
      - "prepare-hidden"
      - "crash-recovery"
      - "compiler-state-machine"
      - "recovery-convergence-budget"
      - "bug-08"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/prepare-hidden-recovery-and-compiler-state-convergence-contract.md"
    en: "docs/en/04-memory-compiler/prepare-hidden-recovery-and-compiler-state-convergence-contract.md"
    zh-CN: null
---
# Prepare-Hidden 跨权威恢复与编译器状态机收敛契约

- Source: [`04-memory-compiler/prepare-hidden-recovery-and-compiler-state-convergence-contract.md`](../../../04-memory-compiler/prepare-hidden-recovery-and-compiler-state-convergence-contract.md)
- Source revision: 97366b55b188bba2abae0907f45bc5036f89dd2b
- 对应英文：[Prepare-Hidden Cross-Authority Recovery and Compiler State Machine Convergence Contract](../../en/04-memory-compiler/prepare-hidden-recovery-and-compiler-state-convergence-contract.md)
- **状态：** Issue `#2914`（`Bug-08`，执行层 `L2`，父级 Umbrella `#1868`，关联 Umbrella `#1867`、`#1869`）的 CANDIDATE 架构收敛规范。
- **Owner：** Owner E（Memory Compiler）主导编译器状态收敛；Owner D 持有唯一规范提交、游标与 `ForgetFence` 逻辑权威。

## 1. 架构目标、Phase 1 范围与权威边界（A9-1）

### 1.1 架构目标与 Phase 1 域边界

1. `Prepare-Hidden` 明确定义为跨权威**架构目标**，当前未在 `crates/**` 中实现。
2. Phase 1 范围 必须 (MUST) 严格限定在**单策略域（single-policy-domain）**执行边界内；多策略域与跨租户原子事务推迟至 **Phase 2**。
3. 实现 严禁 (MUST NOT) 在到达 `PUBLISHED` 之前向检索或外部读路径暴露 `STAGED_PRIVATE`、`PREPARE_HIDDEN`、`DECISION_PENDING` 或 `COMMIT_DECIDED` 产物。

### 1.2 Owner 权威矩阵与互斥边界

| 权威方 | 规范职责 | 显式边界 |
|---|---|---|
| Owner E（Memory Compiler） | 主导编译器状态机收敛与 `04-memory-compiler/` 生命周期追踪 | 严禁 (MUST NOT) 单方面推进 D 提交或游标状态 |
| Owner D（Ledger / Commit Authority） | 提交决策、分区游标与 `ForgetFence` 逻辑状态的唯一规范权威 | 必须 (MUST) 在发布前签发持久化提交决策 |
| Owner F（Retrieval） | 执行读路径可见性过滤（`PUBLISHED` 门禁） | 严禁 (MUST NOT) 暴露未发布或状态不明的产物 |
| Owner I（Control-Plane Governance） | 独立的防回滚控制面治理与审计 | 严禁 (MUST NOT) 联合签署或推进 Owner D 的逻辑 `ForgetFence` |
| Storage / Consistency | 仅提供物理执行与持久化物理回执 | 零规范权威；不是第 10 个 Owner |
| Owner C（Agent / Context） | 仅在影响 Agent 侧上下文或推理边界证明时参与 | 可以 (MAY) 提供边界证明；无单方面提交权 |

互斥边界：
- Bug-08 跨权威提交成功严格区别于 Bug-05 Agent Applied 事实。
- 分区游标排序不变量归属 Bug-04。
- 遗忘防回滚单调性强制归属 Bug-07。

## 2. 四场景崩溃恢复决策表（A9-2）

在节点或跨权威崩溃恢复期间，每个在途工作项 必须 (MUST) 按以下四个场景确定性收敛，严禁暴露部分或未确认状态：

| 场景 | 观测到的持久化状态 | 可见性不变量 | 确定性恢复动作 |
|---|---|---|---|
| 1. 已准备未提交（Prepared, Not Committed） | 存在 `PREPARE_HIDDEN` 但无持久化 Owner D 提交决策 | 严格隐藏（严禁 (MUST NOT) 可见） | 超时或缺失提交决策时执行确定性清理/中止 |
| 2. 已隐藏未发布（Hidden, Not Yet Published） | 处于 `PUBLISHED` 之前的 `DECISION_PENDING` 或 `COMMIT_DECIDED` | 严格隐藏（严禁 (MUST NOT) 可见） | 若存在有效持久化 Owner D 提交决策则幂等推进至 `PUBLISHED`；否则中止并清理 |
| 3. 单边成功、另一边未确认（Single-Side Succeeded, Other Unconfirmed） | 一方持久化回执存在而对端确认缺失 | 在双向确认与一致性决策完成前，成功侧保持严格隐藏 | 严格依据唯一持久化提交决策记录执行统一 Roll-forward 或 Rollback；禁止长期半可见状态 |
| 4. 双方未知（Both Sides Unknown） | 双方均无已确认的持久化回执或提交决策 | 强制 Fail-closed 隔离且零可见性 | 对权威账本执行确定性决策查询；严禁 (MUST NOT) 猜测放行 |

## 3. 编译器状态机收敛（A9-3）

1. `04-memory-compiler/` 中分裂的编译器生命周期状态机 必须 (MUST) 统一收敛至 `04-memory-compiler/compiler-state-and-producer-admission.md` §2 定义的唯一规范状态序列：
   `RECEIVED -> VALIDATING -> ACCEPTED -> D_REGISTRATION_PENDING -> REGISTERED -> QUEUED -> LEASED -> RUNNING -> STAGED_PRIVATE -> DEPENDENCY_REGISTRATION_PENDING -> DEPENDENCIES_COMPLETE -> PREPARE_HIDDEN -> DECISION_PENDING -> COMMIT_DECIDED -> OWNER_COMMIT_PENDING -> PUBLISHED -> TERMINAL`
   （以及失败终态转换 `REJECTED -> TERMINAL` 与 `ABORTED -> TERMINAL`）。
2. `phase-3.6-joint-producer-publication-decision.md` §2 与 `phase-3.6.2-jf10-cross-authority-recovery-protocol.md`（Phase A / Phase B / Phase C）中的遗留状态标签 应当 (SHOULD) 仅作为映射到规范 §2 状态的兼容标签使用：

| 规范 §2 状态 | `phase-3.6` §2 兼容标签 | `phase-3.6.2` 兼容标签 |
|---|---|---|
| `STAGED_PRIVATE`、`DEPENDENCY_REGISTRATION_PENDING`、`DEPENDENCIES_COMPLETE` | 准入前 / 依赖暂存 | Phase A（私有暂存） |
| `PREPARE_HIDDEN`、`DECISION_PENDING` | 联合准备与决策待定 | Phase B（Prepare-Hidden 与双边挂起） |
| `COMMIT_DECIDED`、`OWNER_COMMIT_PENDING`、`PUBLISHED` | 发布决策与 Owner 提交 | Phase C（提交与发布） |
| `REJECTED`、`ABORTED`、`TERMINAL` | 拒绝 / 中止终态 | 终态清理 / 中止 |

## 4. 恢复收敛预算与非法配置拒绝（A9-4）

1. 节点恢复 必须 (MUST) 从节点恢复启动时刻起强制执行显式、有限且严格为正的 `max_recovery_convergence_duration`（毫秒）。
2. 若 `max_recovery_convergence_duration` 超时且以下任一证明完整度低于 100%，节点 必须 (MUST) 保持 Fail-closed 未就绪状态、输出结构化超时诊断信息，并拒绝一切正常读写流量：
   - 分区游标对齐证明；
   - 防回滚追赶证明；
   - 待定提交三态证据完整度。
3. 缺失、零（`0`）、负数（`< 0`）或不可解析的 `max_recovery_convergence_duration` 配置 必须 (MUST) 在启动/配置校验阶段立即 Fail-closed 拒绝；实现 严禁 (MUST NOT) 回退到无限等待。
