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
      last_verification_note: null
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
    source: "04-memory-compiler/eventref-preregistration-private-staging-and-recompile-identity-contract.md"
    en: "docs/en/04-memory-compiler/eventref-preregistration-private-staging-and-recompile-identity-contract.md"
    zh-CN: null
---

- 源规范：[04-memory-compiler/eventref-preregistration-private-staging-and-recompile-identity-contract.md](../../../04-memory-compiler/eventref-preregistration-private-staging-and-recompile-identity-contract.md)
- 源版本：e4c91f6399a5b73128ad5f6799d819c433d91f85

# `EventRef` 预登记账本、单次有效栅栏令牌与私有暂存隔离契约（CM15-05）

## 1. 范围、责任方、不变量与无重叠边界
- **范围**：收口 `#3421`（`CM15-05`），封堵 `04-memory-compiler/compiler-state-and-producer-admission.md` 三处高危竞态与隔离缺口：面向遗忘逃逸的 pre-`MemoryRef` `EventRef` 预登记、复合重编译/尝试身份与单次有效 `VisibilityFenceToken`，以及物理隔离加密私有暂存区；与 `CM14`（`#3391`）、`#3376` 零重叠。
- **责任方**：主责 `Owner E`（Memory Compiler）；协同会签 `Owner D`（Governance，Forget Fence 与 `VisibilityFenceToken`）及 `Owner I`（Auth & Isolation，暂存区零读者权限与密钥隔离）。
- **不变量**：强制满足 `I-13`、`I-16`、`I-20` 及 `I-23`/`I-24`。向 `04-memory-compiler/compiler-state-and-producer-admission.md` 补充反链指针延后至重叠 Open PR 合入后的阶段二执行。

## 2. `EventRefPreRegistrationLedger`（身份映射、重编译分离与原子屏障序列化）
- **规范身份映射与重编译/尝试分离（`I-16`）**：
  - `LogicalWorkItemId` MUST 与 `04-memory-compiler/compiler-state-and-producer-admission.md` 中定义的规范 `ProducerWorkItemId` 建立 1:1 映射，在全部重试、DLQ 重放与重编译中保持不可变的根屏障身份，且不得在重试时铸造重复的 D 侧登记记录。
  - 执行尝试与重编译 MUST 通过 `AttemptChildId(producer_work_item_id, derivation_run_id, attempt_id)` 严格分离：每次重编译分配新的 `DerivationRunId`，每次重试或恢复执行分配新的 `AttemptId`，同时保持同一 `ProducerWorkItemId` 根屏障。
- **Owner D 子项/重准入决策与共享原子序列化（`I-20`）**：
  - 重编译准入 MUST 在任何受保护解引用或暂存之前获得 Owner D 的显式子项/重准入决策，将新 `DerivationRunId` 绑定至根 `ProducerWorkItemId` 屏障（或显式 D 关联子登记）。
  - 启动 Tier 0/Tier 1 计算前，每个编译器 MUST 先登记 `{ attempt_child_id, producer_work_item_id, derivation_run_id, attempt_id, scope_id, source_event_refs[], state: PREREGISTERED }` 并维护二级索引 `idx_by_event_ref`。
  - `EventRef` 预登记（`RegisterProducerWork` / `idx_by_event_ref` 写入）与 Owner D `InstallForgetFence` MUST 共享同一持久化原子序列化/线性化点，捕获 `ProducerRegistryVersion` 与 `ProducerRegistrationHighWater`，确保 Owner D Forget 查询 `idx_by_event_ref` 并以零竞态窗口拦截 100% 尚未生成 `MemoryRef` 的在途尝试。

## 3. `SingleUseFencingVisibilityTransition`（原子 5 检查 CAS/ACID 提升）
- 在将暂存制品提升为可见存储之前，Owner D 签发短寿命签名 `VisibilityFenceToken`（`TTL <= 5000 ms`），绑定 `attempt_child_id`、`producer_work_item_id`、`staged_payload_digest` 与单调 `fence_seq`。
- 存储层 MUST 在**单个原子 CAS/ACID 事务**内同时完成全部 5 项检查、令牌消费与可见性切换：
  1. 校验 `token_id` 不存在于 `consumed_fence_tokens` 并在同一事务内原子插入/消费 `token_id` 至 `consumed_fence_tokens`（单次有效防重放）；
  2. `now <= token.expires_at`（`TTL <= 5000 ms`）；
  3. `fence_seq` 严格大于该逻辑作业当前已提交序号（防僵尸写入）；
  4. `local_forget_watermark` 不命中 `scope_id` 或任何 `source_event_refs[]`；
  5. 实际暂存内容摘要等于 `staged_payload_digest`。
  任一检查失败均原子回滚（不提升 `token_id` 对应制品）并返回 `FORGET_FENCE_BLOCKED` 或 `CANONICAL_VERSION_CONFLICT`。

## 4. `PrivateStagingIsolationContract`（命名空间、临时 DEK 与运维旁路排除）
- **物理命名空间隔离（`I-13`）**：暂存制品仅存于 `private_staging/{scope_id}/{attempt_child_id}`（严禁与已提交记忆共享表/前缀）；所有常规检索与上下文读取角色对暂存区拥有**零读权限**。
- **按尝试隔离的临时 DEK（`I-20`）**：每个 `AttemptChildId` 使用独立临时 AEAD DEK 加密暂存载荷；触发 Forget 或尝试终止时立即零化 DEK 实现瞬时加密粉碎，随后异步回收底层块。
- **运维旁路排除**：`private_staging/**` MUST 显式排除在常规备份、PITR 归档与外部 CDC 流之外。

## 5. 可证伪验证门禁（`GATE-CM-STG-01..06`）
| 门禁编号 | 验证目标 | 通过判据 |
| --- | --- | --- |
| `GATE-CM-STG-01` | 身份映射与重编译分离 | 将 `LogicalWorkItemId` 1:1 映射至 `ProducerWorkItemId`，分离 `AttemptId` 与 `DerivationRunId`，保留根屏障身份并声明 `idx_by_event_ref`。 |
| `GATE-CM-STG-02` | pre-`MemoryRef` 遗忘原子序列化（`I-20`） | Owner D 子项/重准入决策与 `EventRef` 预登记/`InstallForgetFence` 共享原子线性化点拦截 `100%` 在途 pre-`MemoryRef` 尝试。 |
| `GATE-CM-STG-03` | 原子 5 检查 `VisibilityFenceToken`（`I-16`） | 单事务完成 `consumed_fence_tokens` 缺席检查与原子插入/消费、`TTL <= 5000 ms`、单调 `fence_seq`、`local_forget_watermark` 与 `staged_payload_digest` 校验。 |
| `GATE-CM-STG-04` | 私有暂存与临时 DEK（`I-13`/`I-20`） | `private_staging/{scope_id}/{attempt_child_id}` 强制零读者权限与按尝试临时 DEK 加密粉碎。 |
| `GATE-CM-STG-05` | 备份/PITR/CDC 排除 | `private_staging/**` 显式排除在备份、PITR 归档与外部 CDC 流之外。 |
| `GATE-CM-STG-06` | 双语一致性（`I-23`/`I-24`） | `docs/en/` 与 `docs/zh-CN/` 语义与标识符保持 `100%` 对齐。 |
