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
- 源版本：eaad85e03130ad05938cb7014fb3c25572127427

# `EventRef` 预登记账本、单次有效栅栏令牌与私有暂存隔离契约（CM15-05）

## 1. 范围、责任方、不变量与无重叠边界
- **范围**：收口 `#3421`（`CM15-05`），封堵 `04-memory-compiler/compiler-state-and-producer-admission.md` 三处高危竞态与隔离缺口：面向遗忘逃逸的 pre-`MemoryRef` `EventRef` 预登记、两层重编译身份与单次有效 `VisibilityFenceToken`，以及物理隔离加密私有暂存区；与 `CM14`（`#3391`）、`#3376` 零重叠。
- **责任方**：主责 `Owner E`（Memory Compiler）；协同会签 `Owner D`（Governance，Forget Fence 与 `VisibilityFenceToken`）及 `Owner I`（Auth & Isolation，暂存区零读者权限与密钥隔离）。
- **不变量**：强制满足 `I-13`、`I-16`、`I-20` 及 `I-23`/`I-24`。向 `04-memory-compiler/compiler-state-and-producer-admission.md` 补充反链指针延后至重叠 Open PR 合入后的阶段二执行。

## 2. `EventRefPreRegistrationLedger`（两层身份与计算前预登记）
- **两层身份模型（`I-16`）**：
  - `LogicalWorkItemId`：跨重试与重编译保持稳定的逻辑作业标识。
  - `AttemptChildId(parent_work_item_id, recompile_generation, attempt_seq)`：唯一标识单次执行尝试或重编译代次。
- **计算前强制预登记（`I-20`）**：启动 Tier 0/Tier 1 计算前必须先写入 `{ attempt_child_id, parent_work_item_id, scope_id, source_event_refs[], state: PREREGISTERED }` 并维护二级索引 `idx_by_event_ref`；Owner D 触发 Forget 时经由 `idx_by_event_ref` 即时拦截全部尚未生成 `MemoryRef` 的在途尝试。

## 3. `SingleUseFencingVisibilityTransition`（五合一单事务原子可见性提升）
- 暂存产物提升为正式可见前，Owner D 签发短时有效（`TTL <= 5000 ms`）、绑定 `attempt_child_id`、`staged_payload_digest` 与单调 `fence_seq` 的签名 `VisibilityFenceToken`。
- 存储层必须在**单一原子 CAS/ACID 事务**内同时完成以下 5 项校验与状态切换：
  1. `token_id` 不在 `consumed_fence_tokens` 中（单次消费防重放）；
  2. `now <= token.expires_at`（`TTL <= 5000 ms`）；
  3. `fence_seq` 严格大于目标逻辑项当前已提交序号（防僵尸写入）；
  4. `local_forget_watermark` 未命中 `scope_id` 或任一 `source_event_refs[]`；
  5. 实际待提交内容摘要等于 `staged_payload_digest`。
  任一失败则整个事务原子回滚并返回 `FORGET_FENCE_BLOCKED` 或 `CANONICAL_VERSION_CONFLICT`。

## 4. `PrivateStagingIsolationContract`（物理命名空间、临时 DEK 与运维排除）
- **独立物理键空间（`I-13`）**：暂存产物严格落于 `private_staging/{scope_id}/{attempt_child_id}`（严禁与已提交记忆共用表/前缀）；全部常规检索/上下文读者角色对该键空间拥有**零读取权限**。
- **每尝试独立临时 DEK（`I-20`）**：每次 `AttemptChildId` 使用独立 ephemeral AEAD DEK 加密落盘；收到 Forget 或尝试终止时立即归零销毁 DEK 实现即时加密粉碎，再异步回收物理块。
- **运维副产物排除红线**：`private_staging/**` 必须显式排除在常规备份快照、PITR 归档与外部 CDC 流之外。

## 5. 可证伪验收门禁（`GATE-CM-STG-01..06`）
| 门禁编号 | 验证目标 | 通过判据 |
| --- | --- | --- |
| `GATE-CM-STG-01` | 两层身份与预登记索引 | 完整声明 `LogicalWorkItemId`、`AttemptChildId(parent_work_item_id, recompile_generation, attempt_seq)` 与 `idx_by_event_ref`。 |
| `GATE-CM-STG-02` | Pre-`MemoryRef` 遗忘拦截（`I-20`） | Forget Fence 通过 `idx_by_event_ref` `100%` 阻断在途 pre-`MemoryRef` 编译尝试。 |
| `GATE-CM-STG-03` | 五合一原子 `VisibilityFenceToken`（`I-16`） | 单事务校验 `consumed_fence_tokens`、`TTL <= 5000 ms`、单调 `fence_seq`、`local_forget_watermark` 与 `staged_payload_digest`。 |
| `GATE-CM-STG-04` | 私有暂存与临时 DEK（`I-13`/`I-20`） | `private_staging/{scope_id}/{attempt_child_id}` 强制读者零权限及每尝试临时 DEK 即时加密销毁。 |
| `GATE-CM-STG-05` | 备份/PITR/CDC 排除 | `private_staging/**` 显式排除出常规备份、PITR 归档与外部 CDC 流。 |
| `GATE-CM-STG-06` | 双语一致性（`I-23`/`I-24`） | `docs/en/` 与 `docs/zh-CN/` 语义与标识符 `100%` 对齐。 |
