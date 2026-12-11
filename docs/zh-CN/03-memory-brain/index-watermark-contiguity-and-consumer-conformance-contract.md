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
- 源版本：f5dfe0d1f184e2f93bdf7a6fc25df47e1fddb027
- 英文对应：[Index Watermark Contiguity, Consumer Conformance Matrix, and RYW ForgetFence Contract](../../en/03-memory-brain/index-watermark-contiguity-and-consumer-conformance-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3440` / `SR18-02` 的 Stage-1 Pure-Arch 规范契约；补充 `03-memory-brain/commit-cursor-semantics.md` 并严格保留其 §2/§3/§4/§6/§7/§8 归属与类型化游标不变量，并与 `01-system-architecture/forget-fence-and-completion-contract.md` 的作用域 `ForgetFenceCursor` 谱系语义对齐，与 `#3411`、`#3374`、`#3254` 零重叠；严格绑定 `I-01`、`I-13`、`I-16`、`I-20`、`I-23`/`I-24` 与 `GOV-DOC-001`/`GOV-DOC-002`，**严禁**新增 `traceability-invariant`）。

## 1. 分区水位状态机（`IndexWatermark`）与归属模型

与 `03-memory-brain/commit-cursor-semantics.md` §2、§6、§8 保持一致：**`Owner F`（Memory Runtime）是 `IndexWatermark` 的唯一权威归属方**。`Owner E`（Memory Compiler）独立提供源/发件箱进度但不拥有 `IndexWatermark`；`Owner G`（Storage / Context）消费 `Owner F` 的权威 `IndexWatermark`，同时维护自身的 `ContextVersion` 与持久化投影检查点。

`Owner F` 维护的每一份权威 `IndexWatermark` 必须（MUST）携带既有规范元组 `(index_id, partition_id, applied_through: CanonicalCommitCursor, coverage_version, schema_version)`，并以 `(scope_key, index_channel_id, partition_id)` 为唯一作用域主键（其中 `index_channel_id` 与 `index_id` 一一映射，`highest_contiguous_cursor` 即同一 `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` 分区内的 `applied_through: CanonicalCommitCursor`）：
- **`highest_contiguous_cursor`**（`applied_through: CanonicalCommitCursor`）：连续无空洞最高已应用提交游标，是对外可见水位的**唯一权威依据**（`I-01`）。严禁以 `max(applied_cursor)` 推进，严禁跨分区比较游标。
- **`highest_observed_applied_cursor`**：同一分区内已观测最高乱序应用 `CanonicalCommitCursor`，仅用于诊断与空洞追踪，绝不得（NEVER）作为安全可读水位对外暴露。
- **`coverage_version` 与 `schema_version`**：既有 `IndexWatermark` 元数据，标识 `highest_contiguous_cursor` 所对应的索引覆盖代次与 schema 版本。
- **`in_flight_gaps`**：有序列表 `[{ gap_start_seq, gap_end_seq, opened_at_ms, gap_state }]`，其中 `gap_state` 取值为 `OPEN | RESOLVED_APPLIED | RESOLVED_COMMITTED_NO_OP | TIMED_OUT`。
- **`max_gap_wait_ms`**：有限正数等待预算，未闭环 `OPEN` 空洞超时后分区状态转入 `STALLED_GAP`。
- **`acknowledged_forget_fences`**：该分区已物理应用并持久化确认的类型化 `ForgetFenceCursor` 映射表，严格以带作用域围栏谱系键 `(fence_scope_key, forget_operation_id, target_set_digest)` 为索引，条目值为 `{ fence_scope_key, forget_operation_id, fence_generation, target_set_digest, acknowledged_at_ms }`（依据 `03-memory-brain/commit-cursor-semantics.md` §2/§7 与 `01-system-architecture/forget-fence-and-completion-contract.md`；`I-20`）。当多条活动围栏可同时作用于同一分区时，绝不得（MUST NOT）使用单一标量 `forget_fence_cursor` 字段。每条谱系在完全相同的 `fence_scope_key` 内独立推进且 `fence_generation` 严格单调不回退；确认某一条谱系绝不得（MUST NEVER）覆盖、驱逐或回退任何同级活动谱系，且 `ForgetFenceCursor` 绝不得（MUST NEVER）由 `CanonicalCommitCursor`、`IndexWatermark` 或 `PermissionEpoch` 派生或与之数值等同。
- **`watermark_health`**：`HEALTHY | GAP_WAITING | STALLED_GAP | REBUILDING`。

## 2. 严禁空洞跳过铁律与已提交 `NO_OP` 覆盖语义

消费者绝不得（MUST NEVER）因超时越过未闭环空洞推进 `highest_contiguous_cursor`。与 `03-memory-brain/commit-cursor-semantics.md` §3、§4、§6 保持一致：
- **被拒绝、中止（aborted）或回滚的权威事务绝不（NEVER）分配已提交的 `CanonicalCommitCursor`，也绝不（NEVER）产生序号空洞。**
- 在精确的 `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` 分区内观测到的空洞 `[gap_start_seq, gap_end_seq]` 始终代表尚未计入的**已提交**权威事务，绝非被跳过的中止事务。
- **绝不得（MUST NOT）签发或接受 `ABORTED` 墓碑来填补或关闭 `IndexWatermark` 空洞。** 任何 `ABORTED` 类型墓碑或声称跳过中止事务的凭证均必须（MUST）按 Fail-Closed 拒收。

`(scope_key, index_channel_id, partition_id)` 内的空洞 `[gap_start_seq, gap_end_seq]` 仅允许通过两条合法路径关闭：
1. 收到并幂等应用缺失的已提交事件（`RESOLVED_APPLIED`），或
2. 收到 `Owner D` 显式签发的**已提交 `NO_OP` 覆盖凭证（`committed NO_OP` coverage credential）**（`RESOLVED_COMMITTED_NO_OP`），并严格绑定到精确的 `consumer_id`、`(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` 分区与已提交序号区间 `[gap_start_seq, gap_end_seq]`。该凭证仅严格证明所覆盖的**已提交**权威事务对该精确 `consumer_id` 与分区不产生相关索引变更（`commit-cursor-semantics.md` §6）。未签名、跨分区、跨消费者（`consumer_id` 不匹配）、`ABORTED` 类型或不可验证的凭证必须（MUST）按 Fail-Closed 拒收。

若 `opened_at_ms + max_gap_wait_ms` 到期仍未通过上述任一合法路径闭环，`watermark_health` 必须（MUST）转入 `STALLED_GAP`（冻结 `highest_contiguous_cursor`），并从一致的权威快照游标叠加独占重放触发全量或区间 `REBUILDING`。

### 2.1 `Owner D` 签发 `CommittedNoOpCoverageCredential` 验签契约

任何用于关闭空洞的已提交 `NO_OP` 覆盖凭证必须（MUST）满足以下规范模式与 Fail-Closed 验签规则：
- **规范签名载荷（Canonical Signed Payload）**：`{ schema_version: "sr18-02.committed_noop_credential.v1", issuer_id, key_id, consumer_id, authority_identity, epoch_or_incarnation, tenant_id, shard_id, gap_start_seq, gap_end_seq, issued_at_ms, signature_alg: "Ed25519", signature }`，其中 `gap_start_seq <= gap_end_seq` 且 `issuer_id` 必须（MUST）匹配 `partition.authority_identity` 对应的权威 `Owner D` 身份。
- **规范签名原文字节表示**：域分离前缀 `b"AMBA-SR18-02-COMMITTED-NOOP-V1\x00"` 后接 `(schema_version, issuer_id, key_id, consumer_id, authority_identity, epoch_or_incarnation, tenant_id, shard_id, gap_start_seq, gap_end_seq, issued_at_ms, signature_alg)` 的确定性长度前缀 UTF-8 / 大端 `uint64` 编码（不含 `signature`）。
- **受信任验签密钥权威与密钥生命周期**：`Owner F` 及任何验签消费者必须（MUST）仅从权威 `Owner I` / `Owner D` 密钥信任注册表解析 `(issuer_id, key_id)`（绝不得信任凭证内嵌的未鉴权公钥）。在计划密钥轮换期间，`Owner D` 可发布重叠生效的多个 `key_id`；任何已撤销、已过期、未知或签发方错误的 `key_id` 必须（MUST）立即对未应用凭证 Fail-Closed 验签失败。
- **Fail-Closed 验签失败处置**：缺失字段、`ABORTED` 标记、错误 `issuer_id`、未知/已撤销/已过期 `key_id`、`Ed25519` 签名不匹配、载荷字段被篡改、跨分区元组失配或 `consumer_id` 不匹配均必须（MUST）以 `REJECTED_INVALID_NOOP_CREDENTIAL` Fail-Closed 拒收，保持 `highest_contiguous_cursor` 不变并维持空洞 `OPEN`（或超时转入 `STALLED_GAP`）。

## 3. E / F / G 下游消费者合规矩阵

| 合规义务 | 面向 `Owner E`（生产/发件箱）、`Owner F`（`IndexWatermark` 权威）与 `Owner G`（投影/上下文消费）的规范要求 |
|---|---|
| 持久化检查点 | 将本地状态/索引/投影增量与其持久化游标检查点原子提交（`Owner F` 提交 `IndexWatermark` 与 `acknowledged_forget_fences`；`Owner E`/`Owner G` 提交各自发件箱/投影检查点） |
| 单调性（`I-01`） | `highest_contiguous_cursor`（及各消费者持久化连续游标）在重启前后于同一分区内必须（MUST）严格单调不回退 |
| 幂等重放（`I-16`） | 重复投递或崩溃恢复后重放同一批次事件，索引/投影状态、`acknowledged_forget_fences` 与连续游标逐字节等价 |
| 遗忘优先（`I-20`） | 遗忘事件必须（MUST）在每条适用的 `(fence_scope_key, forget_operation_id, target_set_digest)` 谱系上优先应用且互不覆盖同级谱系，`acknowledged_forget_fences` 中任意活动谱系均不得滞后于对外可见读取或下游暴露 |
| Scope 隔离（`I-13`） | 消费者绝不得（MUST NEVER）跨不同 `scope_key` 或分区共享 `in_flight_gaps`、合并水位、跨作用域比较 `fence_generation` 或复用游标 |

## 4. Read-Your-Writes（RYW）与多谱系类型化 ForgetFence Fail-Closed 裁决

读请求可携带 `min_required_commit_cursor`（分区级 `CanonicalCommitCursor`）与 `ryw_mode`（`STRICT_RYW | BOUNDED_WAIT_OR_STALE_FLAG`）：
- **无条件多谱系类型化 ForgetFence 硬拒收红线（`I-20`）**：依据 `03-memory-brain/commit-cursor-semantics.md` §2/§7 与 `01-system-architecture/forget-fence-and-completion-contract.md`，`ForgetFenceCursor` 仅允许在完全相同的 `(fence_scope_key, forget_operation_id, target_set_digest)` 谱系内比较。令 `active_forget_fences` 为 `Owner D` 下发、适用于目标分区/Scope 的全部活动 `ForgetFenceCursor` 谱系权威集合。类型化 ForgetFence 对齐成立**当且仅当** `active_forget_fences` 可权威验证，且**对于** `active_forget_fences` 中的**每一条** `active_fence`，`partition.acknowledged_forget_fences` 均包含以精确键 `(active_fence.fence_scope_key, active_fence.forget_operation_id, active_fence.target_set_digest)` 索引的条目 `ack`，同时满足 `ack.fence_scope_key == active_fence.fence_scope_key` 且 `ack.fence_generation >= active_fence.fence_generation`。无论 `ryw_mode` 为何，只要 `active_forget_fences` 无法验证，或**任意**一条活动谱系缺失、`(fence_scope_key, forget_operation_id, target_set_digest)` 不匹配或不可比、或满足 `ack.fence_generation < active_fence.fence_generation`，该分区读请求必须（MUST）立即 Fail-Closed 返回 `REJECTED_FORGET_FENCE`。确认某一条活动谱系绝不得（MUST NEVER）替代、覆盖或掩盖缺失或滞后的同级谱系，且严禁降级为 `STALE_FLAG` 返回旧结果。
- **RYW 等待与降级语义（仅当全量多谱系类型化 ForgetFence 对齐成立时生效）**：
  - `STRICT_RYW`：在请求截止时间（deadline）内等待同一分区满足 `highest_contiguous_cursor >= min_required_commit_cursor`；到期仍未满足时必须（MUST）返回可重试滞后错误，绝不返回陈旧数据。
  - `BOUNDED_WAIT_OR_STALE_FLAG`：在有界等待预算内等待；超时未满足且全量多谱系类型化 ForgetFence 对齐成立时，方可返回显式标记 `STALE_FLAG` 的结果。

## 5. 可证伪验收门禁（`GATE-SR-WMK-01`..`06`）

1. **`GATE-SR-WMK-01`**：乱序注入 `seq=102, 103` 并延迟 `seq=101` 时，`highest_contiguous_cursor` 严格停留在 `100`，且 `in_flight_gaps` 记录 `[{ gap_start_seq: 101, gap_end_seq: 101, gap_state: OPEN }]`。
2. **`GATE-SR-WMK-02`**：`seq=101` 超过 `max_gap_wait_ms` 未达时转入 `STALLED_GAP` 且水位绝不越过 `100`；针对 `seq=101` 注入 `ABORTED` 墓碑、未签名凭证、伪造 `Ed25519` 签名、载荷篡改凭证、错误 `issuer_id`、已撤销/未知 `key_id`、跨分区元组失配或 `consumer_id` 不匹配凭证时 100% Fail-Closed 拒收（`REJECTED_INVALID_NOOP_CREDENTIAL`）并保持 `highest_contiguous_cursor == 100`，仅在经验证的绑定到精确 `consumer_id` 与分区的 `Owner D` 已提交 `NO_OP` 覆盖凭证（`RESOLVED_COMMITTED_NO_OP`）或快照+重放 `REBUILDING` 完成后才允许推进。
3. **`GATE-SR-WMK-03`**：跨崩溃重启重放同一批次 `3x` 后，索引/投影状态、`acknowledged_forget_fences` 与 `highest_contiguous_cursor` 逐字节一致（`I-16`）。
4. **`GATE-SR-WMK-04`**：同一分区存在两条并发活动围栏谱系 `L1 = (scope_A, op_1, gen=2, digest_1)` 与 `L2 = (scope_A, op_2, gen=1, digest_2)` 时，仅确认 `L2`（或 `L1` 滞后于 `gen=1`）会导致 `STRICT_RYW` 与 `BOUNDED_WAIT_OR_STALE_FLAG` 100% 返回 `REJECTED_FORGET_FENCE`；确认 `L1` 达到 `gen=2` 时保留 `L2` 不被覆盖，仅当全部活动谱系均满足精确 `(fence_scope_key, forget_operation_id, target_set_digest)` 对齐时方可放行读取；尝试在 `L1` 上回退 `fence_generation` 或提供不匹配的 `fence_scope_key` 时 100% Fail-Closed 拒收。
5. **`GATE-SR-WMK-05`**：单个 `scope_key` 进入 `STALLED_GAP` 时，其他 `scope_key` 分区水位零停滞（`I-13`）。
6. **`GATE-SR-WMK-06`**：`docs/en/` 与 `docs/zh-CN/` 镜像与根级规范在语义、RFC2119 强度、字段及门禁 ID 上 100% 对齐（`I-23`/`I-24`、`GOV-DOC-001`/`GOV-DOC-002`）。
