---
document_metadata:
  domain: "memory-brain"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3440 (SR18-02)：索引水位线连续性（无空洞推进）、消费者合规矩阵与 RYW 围栏契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3440（SR18-02）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "下游索引水位线连续性（无空洞推进）、E/F/G 消费者合规矩阵与 RYW/ForgetFence 硬门禁裁决"
    canonical_scope_id: "memory-brain/index-watermark-contiguity-consumer-conformance"
    canonical_scope_keywords:
      - "memory-brain"
      - "index-watermark"
      - "no-gap-skipping"
      - "ryw-forget-fence"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "03-memory-brain/index-watermark-contiguity-and-consumer-conformance-contract.md"
    en: "docs/en/03-memory-brain/index-watermark-contiguity-and-consumer-conformance-contract.md"
    zh-CN: null
  steward: "Owner D（主责：Memory Brain / Governance / ForgetFence）、Owner F（Memory Runtime）、Owner E（Memory Compiler）、Owner G（Storage / Context）"
---

# 索引水位线连续性（无空洞推进）、消费者合规矩阵与 RYW 围栏契约（`SR18-02`）

- 源规范：[根级完整规范文档](../../../03-memory-brain/index-watermark-contiguity-and-consumer-conformance-contract.md)
- 源文件版本：0a1715cb9b2e5e8ac245445eef563a6ecffa975b
- 英文对应：[Index Watermark Contiguity, Consumer Conformance Matrix, and RYW ForgetFence Contract](../../en/03-memory-brain/index-watermark-contiguity-and-consumer-conformance-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3440` / `SR18-02` 的 Stage-1 Pure-Arch 规范契约；补充 `03-memory-brain/commit-cursor-semantics.md` 并严格保留其 §2/§3/§6/§7/§8 归属与类型化游标不变量，与 `#3411`、`#3374`、`#3254` 零重叠；严格绑定 `I-01`、`I-13`、`I-16`、`I-20`、`I-23`/`I-24` 与 `GOV-DOC-001`/`GOV-DOC-002`，**严禁**新增 `traceability-invariant`）。

## 1. 分区水位状态机（`IndexWatermark`）与归属模型

与 `03-memory-brain/commit-cursor-semantics.md` §2、§6、§8 保持一致：**`Owner F`（Memory Runtime）是 `IndexWatermark` 的唯一权威归属方**。`Owner E`（Memory Compiler）独立提供源/发件箱进度但不拥有 `IndexWatermark`；`Owner G`（Storage / Context）消费 `Owner F` 的权威 `IndexWatermark`，同时维护自身的 `ContextVersion` 与持久化投影检查点。

`Owner F` 维护的每一份权威 `IndexWatermark` 必须（MUST）携带既有规范元组 `(index_id, partition_id, applied_through: CanonicalCommitCursor, coverage_version, schema_version)`，并以 `(scope_key, index_channel_id, partition_id)` 为唯一作用域主键（其中 `index_channel_id` 与 `index_id` 一一映射，`highest_contiguous_cursor` 即同一 `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` 分区内的 `applied_through: CanonicalCommitCursor`）：
- **`highest_contiguous_cursor`**（`applied_through: CanonicalCommitCursor`）：连续无空洞最高已应用提交游标，是对外可见水位的**唯一权威依据**（`I-01`）。严禁以 `max(applied_cursor)` 推进，严禁跨分区比较游标。
- **`highest_observed_applied_cursor`**：同一分区内已观测最高乱序应用 `CanonicalCommitCursor`，仅用于诊断与空洞追踪，绝不得（NEVER）作为安全可读水位对外暴露。
- **`coverage_version` 与 `schema_version`**：既有 `IndexWatermark` 元数据，标识 `highest_contiguous_cursor` 所对应的索引覆盖代次与 schema 版本。
- **`in_flight_gaps`**：有序列表 `[{ gap_start_seq, gap_end_seq, opened_at_ms, gap_state }]`，其中 `gap_state` 取值为 `OPEN | RESOLVED_APPLIED | RESOLVED_TOMBSTONE | TIMED_OUT`。
- **`max_gap_wait_ms`**：有限正数等待预算，未闭环 `OPEN` 空洞超时后分区状态转入 `STALLED_GAP`。
- **`forget_fence_cursor`**：该分区已物理应用并持久化确认的最高类型化 `ForgetFenceCursor` `(forget_operation_id, fence_generation, target_set_digest)`（`I-20`；绝不得由 `CanonicalCommitCursor` 派生或与之数值等同）。
- **`watermark_health`**：`HEALTHY | GAP_WAITING | STALLED_GAP | REBUILDING`。

## 2. 严禁空洞跳过铁律与墓碑语义

消费者绝不得（MUST NEVER）因超时越过未闭环空洞推进 `highest_contiguous_cursor`。与 `03-memory-brain/commit-cursor-semantics.md` §3 保持一致：**被拒绝、中止（aborted）或回滚的权威事务不分配已提交的 `CanonicalCommitCursor`**。`(scope_key, index_channel_id, partition_id)` 内的空洞 `[gap_start_seq, gap_end_seq]` 仅允许通过两条合法路径关闭：
1. 收到并幂等应用缺失的已提交事件（`RESOLVED_APPLIED`），或
2. 收到 `Owner D` 显式签发的 `ABORTED / NO_OP` 墓碑覆盖凭证（`RESOLVED_TOMBSTONE`），并严格绑定到精确的 `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` 分区与序号区间 `[gap_start_seq, gap_end_seq]`。该凭证绝不得（MUST NOT）为中止事务分配已提交游标，而仅严格证明所覆盖的已提交/未下发序号区间对该消费者分区不产生相关索引变更。未签名、跨分区或不可验证的墓碑必须（MUST）按 Fail-Closed 拒收。

若 `opened_at_ms + max_gap_wait_ms` 到期仍未通过上述任一合法路径闭环，`watermark_health` 必须（MUST）转入 `STALLED_GAP`（冻结 `highest_contiguous_cursor`），并从一致的权威快照游标叠加独占重放触发全量或区间 `REBUILDING`。

## 3. E / F / G 下游消费者合规矩阵

| 合规义务 | 面向 `Owner E`（生产/发件箱）、`Owner F`（`IndexWatermark` 权威）与 `Owner G`（投影/上下文消费）的规范要求 |
|---|---|
| 持久化检查点 | 将本地状态/索引/投影增量与其持久化游标检查点原子提交（`Owner F` 提交 `IndexWatermark`；`Owner E`/`Owner G` 提交各自发件箱/投影检查点） |
| 单调性（`I-01`） | `highest_contiguous_cursor`（及各消费者持久化连续游标）在重启前后于同一分区内必须（MUST）严格单调不回退 |
| 幂等重放（`I-16`） | 重复投递或崩溃恢复后重放同一批次事件，索引/投影状态与连续游标逐字节等价 |
| 遗忘优先（`I-20`） | 遗忘事件必须（MUST）优先应用，且 `forget_fence_cursor` 绝不得（MUST NEVER）滞后于对外可见读取或下游暴露 |
| Scope 隔离（`I-13`） | 消费者绝不得（MUST NEVER）跨不同 `scope_key` 或分区共享 `in_flight_gaps`、合并水位或复用游标 |

## 4. Read-Your-Writes（RYW）与类型化 ForgetFence Fail-Closed 裁决

读请求可携带 `min_required_commit_cursor`（分区级 `CanonicalCommitCursor`）与 `ryw_mode`（`STRICT_RYW | BOUNDED_WAIT_OR_STALE_FLAG`）：
- **无条件类型化 ForgetFence 硬拒收红线（`I-20`）**：依据 `03-memory-brain/commit-cursor-semantics.md` §2/§7，`ForgetFenceCursor` 必须按类型化标识 `(forget_operation_id, fence_generation, target_set_digest)` 比较。无论 `ryw_mode` 为何，只要适用于目标分区/Scope 的任意活动围栏出现 `partition.forget_fence_cursor` 缺失、`(forget_operation_id, target_set_digest)` 谱系不可比或不匹配、无法验证，或满足 `partition.forget_fence_cursor.fence_generation < active_forget_fence.fence_generation`，该分区读请求必须（MUST）立即 Fail-Closed 返回 `REJECTED_FORGET_FENCE`，严禁降级为 `STALE_FLAG` 返回旧结果。
- **RYW 等待与降级语义（仅当类型化 ForgetFence 对齐成立时生效）**：
  - `STRICT_RYW`：在请求截止时间（deadline）内等待同一分区满足 `highest_contiguous_cursor >= min_required_commit_cursor`；到期仍未满足时必须（MUST）返回可重试滞后错误，绝不返回陈旧数据。
  - `BOUNDED_WAIT_OR_STALE_FLAG`：在有界等待预算内等待；超时未满足且类型化 ForgetFence 对齐成立时，方可返回显式标记 `STALE_FLAG` 的结果。

## 5. 可证伪验收门禁（`GATE-SR-WMK-01`..`06`）

1. **`GATE-SR-WMK-01`**：乱序注入 `seq=102, 103` 并延迟 `seq=101` 时，`highest_contiguous_cursor` 严格停留在 `100`，且 `in_flight_gaps` 记录 `[{ gap_start_seq: 101, gap_end_seq: 101, gap_state: OPEN }]`。
2. **`GATE-SR-WMK-02`**：`seq=101` 超过 `max_gap_wait_ms` 未达时转入 `STALLED_GAP` 且水位绝不越过 `100`，仅在经验证的 `Owner D` `NO_OP` 墓碑覆盖凭证或快照+重放 `REBUILDING` 完成后才允许推进。
3. **`GATE-SR-WMK-03`**：跨崩溃重启重放同一批次 `3x` 后，索引/投影状态与 `highest_contiguous_cursor` 逐字节一致（`I-16`）。
4. **`GATE-SR-WMK-04`**：当 `partition.forget_fence_cursor` 滞后于 `active_forget_fence.fence_generation`、缺失或 `(forget_operation_id, target_set_digest)` 不匹配/不可比时，`STRICT_RYW` 与 `BOUNDED_WAIT_OR_STALE_FLAG` 均 100% 返回 `REJECTED_FORGET_FENCE`。
5. **`GATE-SR-WMK-05`**：单个 `scope_key` 进入 `STALLED_GAP` 时，其他 `scope_key` 分区水位零停滞（`I-13`）。
6. **`GATE-SR-WMK-06`**：`docs/en/` 与 `docs/zh-CN/` 镜像与根级规范在语义、RFC2119 强度、字段及门禁 ID 上 100% 对齐（`I-23`/`I-24`、`GOV-DOC-001`/`GOV-DOC-002`）。
