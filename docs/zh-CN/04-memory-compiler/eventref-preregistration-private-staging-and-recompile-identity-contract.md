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
- 源版本：555e27918bf9e2fd94a3148f7bffab4d62158b43

# `EventRef` 预登记账本、单次有效栅栏令牌与私有暂存隔离契约（CM15-05）

## 1. 范围、责任人、不变量与零重叠边界
- **范围**：收口 `#3421`（`CM15-05`），封堵 `04-memory-compiler/compiler-state-and-producer-admission.md` 中的三处高风险竞态与隔离缺口：先于 `MemoryRef` 的 `EventRef` 预登记防遗忘逃逸、复合重编译/尝试标识 + 单次有效 `VisibilityFenceToken`，以及物理隔离的加密私有暂存。与 `CM14`（`#3391`）及 `#3376` 零重叠。
- **责任人**：主责 `Owner E`（Memory Compiler）；会签 `Owner D`（治理、Forget Fence 与 `VisibilityFenceToken`）及 `Owner I`（鉴权与隔离、零读取暂存与密钥生命周期）。
- **不变量**：强制执行 `I-13`、`I-16`、`I-20` 及 `I-23`/`I-24`。向 `04-memory-compiler/compiler-state-and-producer-admission.md` 回写第二阶段指针的工作延后至重叠开放 PR 合入后执行。

## 2. `EventRefPreRegistrationLedger`（标识映射、重编译分离与原子屏障序列化）
- **规范字段映射与重编译/尝试分离（`I-16`，对齐 `compiler-state-and-producer-admission.md` Phase 3.6 §2–3）**：
  - **非终态重试/DLQ 重放 vs 终态重编译（`#4244` 仲裁，对齐 `CM16-03` §1 与 `SR20-01` §2）**：针对活跃（非终态）逻辑工作项，`LogicalWorkItemId` 与 `ProducerWorkItemId` 1:1 映射，在重试与 DLQ 重放期间复用同一屏障标识（每次重试分配新 `AttemptId`/`LeaseId`）而不铸造重复 D 侧登记。因 `Terminal` 态严格不可逆（`SR20-01` §2 与 `forget-fence-operation-and-publication-gate.md` §4），重编译已达 `Terminal` 的父项 MUST NEVER 重开或复用父 `ProducerWorkItemId`，而 MUST 分配独立且不可变的子 `ProducerWorkItemId`（`work_item_id != parent_work_item_id`）并携带 `parent_work_item_id`、精确 `root_event_ref` 与全新 `DerivationRunId`（见 `04-memory-compiler/recompile-child-work-identity-and-receipt-retention-contract.md` `CM16-03` §1）。
  - 每条登记记录 MUST 绑定 `{ producer_work_item_id, parent_work_item_id（根项可空）, root_event_ref, registration_id, canonical_request_digest, source_lineage, derivation_run_id, attempt_id, lease_id, scope_id, source_event_refs[], state }`，其中 `canonical_request_digest` 为对编译意图与 `source_lineage` 执行 `RFC8785-JCS+SHA256` 的摘要。
  - 执行尝试通过 `AttemptChildId(producer_work_item_id, derivation_run_id, attempt_id)` 隔离：非终态重试在同一 `ProducerWorkItemId` 下分配新 `AttemptId`，终态重编译则铸造独立子 `ProducerWorkItemId` 与新 `DerivationRunId`。
- **准入、幂等、丢失 ACK 恢复与 `idx_by_event_ref` 所有权（`I-20`）**：
  - 在分配 `LeaseId`/`AttemptId` 或启动 Tier 0/Tier 1 计算前，`RegisterProducerWork(producer_work_item_id, canonical_request_digest, source_lineage)` MUST 获取 `ACCEPTED` `RegistrationReceipt`（`registration_id`）及 Owner D 子项/重准入裁决。
  - 具有相同 `(producer_work_item_id, canonical_request_digest)` 的重复 `RegisterProducerWork` MUST 返回既有 `RegistrationReceipt`；`canonical_request_digest` 不同时 MUST 失败封闭并返回 `REGISTRATION_DIGEST_CONFLICT`。
  - 在回执持久化前发生 ACK 丢失或崩溃时，编译器 MUST 进入 `D_REGISTRATION_PENDING` / `UNKNOWN_RECONCILIATION`，并在任何重试或清理前按 `(producer_work_item_id, canonical_request_digest)` 向 Owner D 查询。
  - Owner D MUST 拥有权威 `idx_by_event_ref` 屏障索引，并在 `RegisterProducerWork` 内与 `InstallForgetFence` 在同一持久线性化点原子更新（捕获 `ProducerRegistryVersion` 与 `ProducerRegistrationHighWater`），从而使 Owner D 遗忘流程直接查询 `idx_by_event_ref` 并在零竞态窗口下拦截 100% 的 `MemoryRef` 前在途尝试。

## 3. `SingleUseFencingVisibilityTransition`（基于 `PublishDerivedIfFenceCurrent` 的原子 7 项校验 CAS/ACID 晋升）
- 在将暂存工件晋升至可见存储前，Owner D 签发短期签名 `VisibilityFenceToken`（`TTL <= 5000 ms`），绑定至 `attempt_child_id`、`producer_work_item_id`、`permission_epoch`、`lease_id`、`staged_payload_digest` 及单调 `fence_seq`。
- 对齐 `PublishDerivedIfFenceCurrent`，存储层 MUST 在**单个原子 CAS/ACID 事务**内执行全部 7 项校验、令牌消费与可见性转换：
  1. 校验 `token_id` 不在 `consumed_fence_tokens` 中，并在同一事务内将 `token_id` 原子插入/消费至 `consumed_fence_tokens`（单次防重放）；
  2. `now <= token.expires_at`（`TTL <= 5000 ms`）且 `AttemptId`/`LeaseId` 仍处于激活、未被栅栏阻断且未被取代状态；
  3. Owner I 授权裁决允许目标 `scope_id` 且 `token.permission_epoch` 等于当前 `i_permission_epoch`；
  4. 针对全部 `source_event_refs[]` 与衍生依赖，在 Owner D 依赖账本中已校验完整 `DependencyReceipt`；
  5. `fence_seq` 严格大于该逻辑项当前已提交序列号（防僵尸写入）；
  6. `local_forget_watermark` 与 Owner D `ForgetFence` 均未命中任何 `source_ancestor`、`source_event_refs[]` 或目标 `scope_id`；
  7. 实际暂存内容摘要等于 `staged_payload_digest`。
- 任何校验失败 MUST 原子回滚（保持 `token_id` 未晋升）并返回 `FORGET_FENCE_BLOCKED`、`PERMISSION_EPOCH_STALE` 或 `CANONICAL_VERSION_CONFLICT`。任何 `UNKNOWN` 或 `UNAVAILABLE` 权威/提交 ACK 状态 MUST NOT 晋升，MUST 保持在 `UNKNOWN_RECONCILIATION` / `D_REGISTRATION_PENDING`，且 MUST 在重试或清理前按 `(producer_work_item_id, canonical_request_digest)` 幂等查询对账。

## 4. `PrivateStagingIsolationContract`（命名空间、临时 DEK 与运维排除）
- **物理命名空间隔离（`I-13`）**：暂存工件仅驻留于 `private_staging/{scope_id}/{attempt_child_id}`（绝不与已提交记忆共享表/前缀）；所有常规检索/上下文读取角色拥有**零读取权限**。
- **按尝试隔离的临时 DEK（`I-20`）**：每个 `AttemptChildId` 使用唯一临时 AEAD DEK 加密暂存载荷；在发生 Forget 或尝试终止时，立即对 DEK 清零以执行即时加密粉碎，随后异步回收数据块。
- **运维副产物排除**：`private_staging/**` MUST 显式排除于常规备份、PITR 归档与外部 CDC 流之外。

## 5. 可证伪校验门禁（`GATE-CM-STG-01`..`06`）
| 门禁 ID | 校验目标 | 通过判据 |
| --- | --- | --- |
| `GATE-CM-STG-01` | 标识映射、`RegisterProducerWork` 与 `idx_by_event_ref` | 非终态重试/DLQ 重放复用 `ProducerWorkItemId`，终态重编译铸造独立子 `ProducerWorkItemId`（`work_item_id != parent_work_item_id`，对齐 `CM16-03` §1）；强制 `RegistrationId` + `canonical_request_digest` 幂等/`REGISTRATION_DIGEST_CONFLICT`、`UNKNOWN_RECONCILIATION` 丢 ACK 查询及 Owner D 对 `idx_by_event_ref` 的所有权。 |
| `GATE-CM-STG-02` | 原子 `MemoryRef` 前遗忘序列化（`I-20`） | Owner D 子项/重准入裁决与 `RegisterProducerWork`（`idx_by_event_ref`）及 `InstallForgetFence` 共享原子线性化，阻断 `100%` 的 `MemoryRef` 前在途尝试。 |
| `GATE-CM-STG-03` | 原子 7 项校验 `VisibilityFenceToken`（`I-16`） | 单事务 `PublishDerivedIfFenceCurrent` 校验：单次 `consumed_fence_tokens`、`TTL <= 5000 ms` + 激活 `AttemptId`/`LeaseId`、Owner I 授权 + `PermissionEpoch`、完整 `DependencyReceipt`、单调 `fence_seq`、祖先/作用域 `ForgetFence`、`staged_payload_digest` 及 `UNKNOWN` 失败封闭恢复。 |
| `GATE-CM-STG-04` | 私有暂存与临时 DEK（`I-13`/`I-20`） | `private_staging/{scope_id}/{attempt_child_id}` 强制零读取权限与按尝试隔离的临时 DEK 加密粉碎。 |
| `GATE-CM-STG-05` | 备份/PITR/CDC 排除 | `private_staging/**` 显式排除于备份、PITR 归档与外部 CDC 流之外。 |
| `GATE-CM-STG-06` | 双语一致性（`I-23`/`I-24`） | `docs/en/` 与 `docs/zh-CN/` 之间 `100%` 语义与标识符对齐。 |
