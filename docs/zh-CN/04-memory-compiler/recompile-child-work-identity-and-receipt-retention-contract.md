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
    source: "04-memory-compiler/recompile-child-work-identity-and-receipt-retention-contract.md"
    en: "docs/en/04-memory-compiler/recompile-child-work-identity-and-receipt-retention-contract.md"
    zh-CN: null
---
- 源规范：[`04-memory-compiler/recompile-child-work-identity-and-receipt-retention-contract.md`](../../../04-memory-compiler/recompile-child-work-identity-and-receipt-retention-contract.md)
- 源版本：3560b7ef6cc07719c40858e1abd8a58a1e0e991c

# 重编译子工作项身份、联合 E/I 入口回执保留与编译器结果处置契约（`CM16-03`）

- **跟踪 Issue**：`#3492`（`CM16-03`，收口 `OPEN-D-RECOMPILE-01`）
- **阶段 1 零冲突交付（待 Owner D 权威对齐的拟议 Draft）**：独立的 `Draft`（`Non-Canonical`）记忆编译器契约，提出 `OPEN-D-RECOMPILE-01`、联合 E/I 入口回执保留及编译器结果处置缺口的拟议解决方案，对应 `04-memory-compiler/compiler-state-and-producer-admission.md` 与 `04-memory-compiler/compiler-overview.md`。在阶段 2 规范回链与 `Owner D` 显式批准落地前，`04-memory-compiler/compiler-state-and-producer-admission.md` 仍对 `OPEN-D-RECOMPILE-01` 保持权威性。
- **不变量**：`I-05`、`I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`。
- **Owner 归属**：主责 `Owner E`；协审 `Owner D`、`Owner I`。

## 1. `RecompileChildWorkIdentityContract`（`OPEN-D-RECOMPILE-01`）

- **不可变子项分配（`#4244` 仲裁，对齐 `CM15-05` §2 与 `SR20-01` §2）**：重编译已达 `Terminal` 的父项必须分配独立且不可变的子 `ProducerWorkItemId`（`work_item_id != parent_work_item_id`）；严禁重新打开或修改终态父工作项（而非终态重试/DLQ 重放按 `CM15-05` §2 复用活跃 `ProducerWorkItemId` 并轮换 `AttemptId`/`LeaseId`）。
- **必填字段**：`work_item_id`、`parent_work_item_id`（同 `tenant_id`/`scope_id` 内的终态父项）、`root_event_ref`（与父项精确一致，`I-05`）、`derivation_run_id`（`UUIDv7`）、`recompile_depth = parent.recompile_depth + 1`（`<= max_recompile_depth [TO_VALIDATE]`）、`min_inherited_forget_fence_generation = max(parent.effective_forget_fence_generation, current_active_forget_fence(scope_id, root_event_ref))`、`recompile_reason_code`（封闭 7 值枚举：`SCHEMA_UPGRADE | MODEL_UPGRADE | POLICY_REVALUATION | REPAIR_PARTIAL | OPERATOR_REPLAY | PROVENANCE_BACKFILL | SAFETY_RECHECK`）、`acl_ceiling_digest`（`child <= parent`，`I-13`）、`compiler_config_digest`。
- **双墓碑屏障（`I-20`）**：准入与 `Owner D` 提交屏障均须校验 `ForgetFence`；任一命中即 fail-closed 返回 `REJECTED (FORGET_FENCE_TOMBSTONED)` 且零 `Owner D` 写入。

## 2. `IngressReceiptRetentionAndErasureContract`

- **零明文 `IngressIdempotencyReceipt`**：包含 `tenant_scope_hash`、`idempotency_key_hash`（基于 `Owner I` `K_receipt_tenant` 的密钥 HMAC）、`request_digest_sha256`、`work_item_id`、`outcome_class`、`forget_fence_generation`、`created_at_utc`、`expires_at_utc`、`erasure_state`（`ACTIVE | TOMBSTONED_ERASED | CRYPTO_SHREDDED`），严禁任何明文或 PII 字段。
- **有界保留窗口与停滞工作项看门狗（`I-16`、`I-22`）**：强制 `min_replay_window <= receipt_ttl <= max_compliance_retention`（候选初值 `24h / 7d / 30d [TO_VALIDATE]`）以及严格看门狗上限 `max_in_flight_work_duration < max_compliance_retention`（候选初值 `<= 24h [TO_VALIDATE]`）。`IN_FLIGHT` 回执在绑定 `ProducerWorkItemId` 到达终态前严禁过期回收；任何在 `max_in_flight_work_duration` 到期时仍处于 `IN_FLIGHT` 的工作项，MUST 由准入看门狗强制转入终态 `REJECTED (IN_FLIGHT_TIMEOUT)` 并递增单调租约栅栏世代（对迟到 worker 提交一律 fail-closed 拒绝），从而在不引入重复执行风险的前提下保证回执严格在 `max_compliance_retention` 内到期。
- **负载不匹配与擦除**：活跃 `idempotency_key_hash` 携带不同 `request_digest_sha256` 重放时必须 fail-closed 返回 `IDEMPOTENCY_KEY_PAYLOAD_MISMATCH`。`ForgetFence` 将匹配回执置为 `TOMBSTONED_ERASED`；作用域/租户擦除销毁 `K_receipt_tenant`（`CRYPTO_SHREDDED`）。

## 3. `CompilerOutcomeDispositionMatrix`

- **严格不混同**：6 类编译器结果（`NO_CANDIDATE`、`PARTIAL`、`REVIEW_REQUIRED`、`DEFERRED`、`REJECTED`、`QUARANTINED`）均严禁进入 `Owner D` 的 `MemoryLifecycleState`。
- **副作用与再准入规则**：仅 `PARTIAL` 中通过校验的子集经 `CM15-05` 屏障提交 `Owner D`；其余 5 类结果对 `Owner D` 零写入。`REVIEW_REQUIRED` 与 `QUARANTINED` 仅持有 `Owner I` 加密暂存引用，具受限 TTL（`[TO_VALIDATE]`）并响应 `ForgetFence` 立即粉碎。所有基于 `Terminal` 父工作项的再准入均须铸造独立不可变的新子 `ProducerWorkItemId`（而非终态重试与 DLQ 重放按 §1 与 `CM15-05` §2 复用活跃 `ProducerWorkItemId` 并轮换 `AttemptId`/`LeaseId`），但 `FORGET_FENCE_TOMBSTONED` 永久不可再准入。

## 4. 可证伪符合性门禁（`GATE-CM16-03-01`..`06`）

1. **`GATE-CM16-03-01`**：对终态 `P_1` 重编译必须铸造 `P_2 != P_1`、保持 `P_1` 字节不可变并保留 `root_event_ref`（`I-05`、`I-16`）。
2. **`GATE-CM16-03-02`**：针对已被 `ForgetFence` 覆盖的 `root_event_ref` 发起重编译（即使伪造陈旧 fence 纪元），必须 fail-closed 返回 `REJECTED (FORGET_FENCE_TOMBSTONED)` 且零 `Owner D` 写入（`I-20`）。
3. **`GATE-CM16-03-03`**：`IngressIdempotencyReceipt` Schema 检查器拒绝任何明文/PII 字段并校验 `min_replay_window <= receipt_ttl <= max_compliance_retention`（`I-20`、`I-22`）。
4. **`GATE-CM16-03-04`**：活跃 `idempotency_key_hash` 配合篡改的 `request_digest_sha256` 重放必报 `IDEMPOTENCY_KEY_PAYLOAD_MISMATCH`；`IN_FLIGHT` 回执执行中严禁被清理（`I-16`）。
5. **`GATE-CM16-03-05`**：任何将 6 类编译器结果写入 `Owner D` `MemoryLifecycleState` 或再准入 `FORGET_FENCE_TOMBSTONED` 的尝试均在 CI 失败（`I-05`、`I-13`、`I-20`）。
6. **`GATE-CM16-03-06`**：根规范 + `docs/en/` + `docs/zh-CN/` 镜像同步交付且枚举与门禁 ID 1:1 对等（`I-23`/`I-24`）。
