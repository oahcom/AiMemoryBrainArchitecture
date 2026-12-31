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
  steward: "Architecture Governance"
---

# 索引水位线连续性（无空洞推进）、消费者合规矩阵与 RYW 围栏契约（`SR18-02`）

- 源规范：[根级完整规范文档](../../../03-memory-brain/index-watermark-contiguity-and-consumer-conformance-contract.md)
- 源版本：02d7d1a1eb9671ff900c2388fe02cc5cf2aa014b
- 英文对应：[Index Watermark Contiguity, Consumer Conformance Matrix, and RYW ForgetFence Contract](../../en/03-memory-brain/index-watermark-contiguity-and-consumer-conformance-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3440` / `SR18-02` 的 Stage-1 Pure-Arch 规范契约；从属于 `10-storage-consistency/authoritative-four-axis-watermark-and-version-fence-contract.md`（`#3222`）及 `05-memory-runtime/` 现行契约（`05-memory-runtime/retrieval-engine.md`、`05-memory-runtime/fence-aware-retrieval-and-cache-convergence-contract.md`、`05-memory-runtime/phase-3.5-forget-suppression-and-cursor-consumption.md`）定义的唯一权威四轴 `IndexWatermark` 与验证状态机 SSOT；补充 `03-memory-brain/commit-cursor-semantics.md` 并严格保留其 §2/§3/§4/§6/§7/§8 归属与类型化游标不变量，直接对齐 `03-memory-brain/canonical-delta-api-and-snapshot-replay-contract.md`（`#3411` / `SR17-02`）、`03-memory-brain/commit-cursor-contiguity-and-consumer-conformance-contract.md`（`#3737` / `SR24-01`）及 `01-system-architecture/forget-fence-and-completion-contract.md` 的作用域 `ForgetFenceCursor` 谱系语义，与 `#3374`、`#3254` 零重叠；严格绑定 `I-01`、`I-13`、`I-16`、`I-20`、`I-23`/`I-24` 与 `GOV-DOC-001`/`GOV-DOC-002`，**严禁**新增 `traceability-invariant`）。

## 1. 分区水位状态机（`IndexWatermark`）与归属模型

与 `10-storage-consistency/authoritative-four-axis-watermark-and-version-fence-contract.md`（`#3222`，四轴 `IndexWatermark` `(applied_through, applied_fence_cursor, permission_epoch, applied_lifecycle_cursor)` + 本地派生元数据 `index_generation`、`schema_version`、`has_gap` 及验证状态机 `UnverifiedReported -> AuthorityVerified | GapBlocked | FenceRejected | FailClosedUnavailable` 的唯一 SSOT）、`05-memory-runtime/` 现行契约及 `03-memory-brain/commit-cursor-semantics.md` §2、§6、§8 保持一致：**`Owner F`（Memory Runtime）维护本地分分区 `IndexWatermark` 投影状态**并消费 Owner D/I 权威轴（`Owner E` 独立提供源/发件箱进度但不拥有 `IndexWatermark`；`Owner G` 消费 `Owner F` 经验证的 `IndexWatermark`，同时维护 `ContextVersion` 与持久化投影检查点）。本文档**不定义**分叉的 `IndexWatermark` 结构或验证状态机。

以 `(scope_key, index_channel_id, partition_id)` 为唯一作用域主键（其中 `index_channel_id` 与 `index_id` 一一映射，`highest_contiguous_cursor` 即同一 `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` 分区内的 SSOT 四轴 `IndexWatermark.applied_through: CanonicalCommitCursor`），`Owner F` 必须（MUST）保留全部四条 SSOT 权威轴（`#3222` §1）以及以下空洞追踪运维字段：
- **`highest_contiguous_cursor`**（`applied_through: CanonicalCommitCursor`）：连续无空洞最高已应用提交游标，是对外可见水位的**唯一权威依据**（`I-01`）。严禁以 `max(applied_cursor)` 推进，严禁跨分区比较游标。
- **`highest_observed_applied_cursor`**：同一分区内已观测最高乱序应用 `CanonicalCommitCursor`，仅用于诊断与空洞追踪，绝不得（NEVER）作为安全可读水位对外暴露。
- **`coverage_version` 与 `schema_version`**：既有 `IndexWatermark` 元数据，标识 `highest_contiguous_cursor` 所对应的索引覆盖代次与 schema 版本。
- **`in_flight_gaps`**：有序列表 `[{ gap_start_seq, gap_end_seq, opened_at_ms, gap_state }]`，其中 `gap_state` 取值为 `OPEN | RESOLVED_APPLIED | RESOLVED_COMMITTED_NO_OP | TIMED_OUT`。
- **`max_gap_wait_ms`**：有限正数等待预算，未闭环 `OPEN` 空洞超时后分区状态转入 `STALLED_GAP`。
- **`acknowledged_forget_fences`**：该分区已物理应用并持久化确认的类型化 `ForgetFenceCursor` 映射表，严格以围栏谱系键 `(fence_scope_key, forget_operation_id, target_set_digest)` 为索引，条目值为 `{ fence_scope_key, forget_operation_id, fence_generation, target_set_digest, acknowledged_at_ms }`（依据 `03-memory-brain/commit-cursor-semantics.md` §2/§7 与 `01-system-architecture/forget-fence-and-completion-contract.md`；`I-20`）。当多条活动围栏可同时作用于同一分区时，绝不得（MUST NOT）使用单一标量 `forget_fence_cursor` 字段。每条谱系在完全相同的 `fence_scope_key` 内独立推进且 `fence_generation` 严格单调不回退；确认某一条谱系绝不得（MUST NEVER）覆盖、驱逐或回退任何同级活动谱系，且 `ForgetFenceCursor` 绝不得（MUST NEVER）由 `CanonicalCommitCursor`、`IndexWatermark` 或 `PermissionEpoch` 派生或与之数值等同。
- **`watermark_health`**（与 `SR17-02` §4 及 `SR24-01` §4 对齐的从属消费者本地运维空洞自愈子状态，绝不替代 `#3222` §5.1 验证状态机）：`HEALTHY | LAGGING | GAP_HEALING | STALLED_GAP | REBUILDING`（`GAP_HEALING`/`STALLED_GAP`/`REBUILDING` 映射至 `#3222` §5.1 的 `has_gap == true` / `GapBlocked` 且严禁放行 `AuthorityVerified` 生产读；`DEGRADED_STALE` 严格保留为正交读响应 `freshness_status`）。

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

任何用于关闭空洞的已提交 `NO_OP` 覆盖凭证必须（MUST）满足以下规范模式、字节级帧编码、`TrustedKey` 生命周期与 Fail-Closed 验签规则：
- **规范签名载荷（Canonical Signed Payload）**：`{ schema_version: "sr18-02.committed_noop_credential.v1", issuer_id, key_id, consumer_id, authority_identity, epoch_or_incarnation, tenant_id, shard_id, gap_start_seq, gap_end_seq, issued_at_ms, signature_alg: "Ed25519", signature }`，其中 `gap_start_seq <= gap_end_seq`，`gap_start_seq` / `gap_end_seq` / `issued_at_ms` 为无符号 64 位整数（`0 <= v <= 2^64 - 1`，`issued_at_ms > 0`），`issuer_id` 必须（MUST）匹配 `partition.authority_identity` 对应的权威 `Owner D` 身份，且 `signature` 为 64 字节原始 `Ed25519` 签名，在线路/JSON 传输中编码为 **128 字符小写十六进制字符串**（`^[0-9a-f]{128}$`，严格解码为 64 字节；大写、`0x` 前缀、base64 或非 64 字节长度必须（MUST）拒收）。
- **规范签名原文字节表示**：域分离前缀 `b"AMBA-SR18-02-COMMITTED-NOOP-V1\x00"`（31 字节）紧接全部 12 个非签名字段的有序拼接：
  1. 每个字符串字段（`schema_version`、`issuer_id`、`key_id`、`consumer_id`、`authority_identity`、`epoch_or_incarnation`、`tenant_id`、`shard_id`、`signature_alg`）必须（MUST）为非空、不含 ASCII 控制字符、经 Unicode **NFC 规范化**的 UTF-8，编码为 **大端 `uint32` 字节长度前缀**（`>I`，4 字节）后接精确 UTF-8 字节序列。
  2. 每个整数字段（`gap_start_seq`、`gap_end_seq`、`issued_at_ms`）必须（MUST）无长度前缀地编码为 **8 字节大端无符号 `uint64`**（`>Q`）。
  3. **黄金正向互操作测试向量（`Ed25519`）**：对于 `(schema_version="sr18-02.committed_noop_credential.v1", issuer_id="owner-d-authority-01", key_id="key-2026-12-11-active", consumer_id="owner-f-index-main", authority_identity="auth-01", epoch_or_incarnation="epoch-07", tenant_id="tenant-alpha", shard_id="shard-00", gap_start_seq=101, gap_end_seq=101, issued_at_ms=1796970000000, signature_alg="Ed25519")` 与原始 Ed25519 公钥 `be7bd6d4018af91c23ddac699312b91c50b603232034b0efcf11e64e709c1472`，规范原文字节长度为 `228` 字节，`SHA-256 = 365245b274627bfe110a1dee18b3d75afe2211a80a13ae4aa9154a4cad5f53f8`，合法签名 `signature = f95d3b92a4c8a1b54413f4cfefb3d0b1c7880f7367e6c71ba02fd86863e13db4b3fd3d823b466f5c524d5838a1cf42bc9040633c0a6e2ed5283676690628940f`（必须（MUST）验签 `PASS`）。
- **受信任验签密钥权威与 `TrustedKey` 生命周期**：`Owner F` 及任何验签消费者必须（MUST）仅从权威 `Owner I` / `Owner D` 密钥信任注册表解析 `(issuer_id, key_id)`（`09-security-governance/threat-model-and-adversarial-test-plan.md` §3、`09-security-governance/audit-and-exception-governance.md` §2；绝不得信任凭证内嵌的未鉴权公钥）。接受判定严格绑定于 `TrustedKey.state`：
  - **接受状态**：`ACTIVE` 或 `GRACE`（处于有限轮换宽限窗口内）**仅当**满足 `not_before <= verify_now_ms <= not_after` 且 `not_before <= issued_at_ms <= not_after`。
  - **拒收状态**：`REVOKED`（无论时间戳如何均立即拒收）、`RETIRED`（对所有实时/未应用凭证均拒收）、`UNKNOWN`、错误 `issuer_id`，或处于 `[not_before, not_after]` 之外的任意密钥（尚未生效 `verify_now_ms < not_before` 或已过期 `verify_now_ms > not_after`）。
- **Fail-Closed 验签失败处置**：缺失字段、`ABORTED` 标记、格式错误/非 NFC/非 128 位小写十六进制 `signature`、错误 `issuer_id`、`UNKNOWN` / `REVOKED` / `RETIRED` / 尚未生效 / 已过期 `key_id`、`Ed25519` 签名不匹配、载荷字段被篡改、跨分区元组失配或 `consumer_id` 不匹配均必须（MUST）以 `REJECTED_INVALID_NOOP_CREDENTIAL` Fail-Closed 拒收，保持 `highest_contiguous_cursor` 不变并维持空洞 `OPEN`（或超时转入 `STALLED_GAP`）。

## 3. E / F / G 下游消费者合规矩阵

| 合规义务 | 面向 `Owner E`（生产/发件箱）、`Owner F`（`IndexWatermark` 权威）与 `Owner G`（投影/上下文消费）的规范要求 |
|---|---|
| 持久化检查点 | 将本地状态/索引/投影增量与其持久化游标检查点原子提交（`Owner F` 提交 `IndexWatermark` 与 `acknowledged_forget_fences`；`Owner E`/`Owner G` 提交各自发件箱/投影检查点） |
| 单调性（`I-01`） | `highest_contiguous_cursor`（及各消费者持久化连续游标）在重启前后于同一分区内必须（MUST）严格单调不回退 |
| 幂等重放（`I-16`） | 重复投递或崩溃恢复后重放同一批次事件，索引/投影状态、`acknowledged_forget_fences` 与连续游标逐字节等价 |
| 遗忘优先（`I-20`） | 遗忘事件必须（MUST）在每条适用的 `(fence_scope_key, forget_operation_id, target_set_digest)` 谱系上优先应用且互不覆盖同级谱系，`acknowledged_forget_fences` 中任意活动谱系均不得滞后于对外可见读取或下游暴露 |
| Scope 隔离（`I-13`） | 消费者绝不得（MUST NEVER）跨不同 `scope_key` 或分区共享 `in_flight_gaps`、合并水位、跨作用域比较 `fence_generation` 或复用游标 |

## 4. Read-Your-Writes（RYW）与多谱系类型化 ForgetFence Fail-Closed 裁决

读请求可携带 `min_required_commit_cursor`（分区级 `CanonicalCommitCursor`）与 `ryw_mode`（`STRICT_RYW`〔与 `SR17-02` `STRICT_CONSISTENT` 统一〕`| BOUNDED_WAIT_OR_STALE_FLAG`〔与 `SR17-02` `BOUNDED_STALE_ALLOWED` 统一〕）：
- **无条件多谱系类型化 ForgetFence 硬拒收红线（`I-20`）**：依据 `03-memory-brain/commit-cursor-semantics.md` §2/§7 与 `01-system-architecture/forget-fence-and-completion-contract.md`，`ForgetFenceCursor` 仅允许在完全相同的 `(fence_scope_key, forget_operation_id, target_set_digest)` 谱系内比较。令 `active_forget_fences` 为 `Owner D` 下发、适用于目标分区/Scope 的全部活动 `ForgetFenceCursor` 谱系权威集合。类型化 ForgetFence 对齐成立**当且仅当** `active_forget_fences` 可权威验证，且**对于** `active_forget_fences` 中的**每一条** `active_fence`，`partition.acknowledged_forget_fences` 均包含以精确键 `(active_fence.fence_scope_key, active_fence.forget_operation_id, active_fence.target_set_digest)` 索引的条目 `ack`，同时满足 `ack.fence_scope_key == active_fence.fence_scope_key`、`ack.forget_operation_id == active_fence.forget_operation_id`、`ack.target_set_digest == active_fence.target_set_digest` 且 `ack.fence_generation >= active_fence.fence_generation`。无论 `ryw_mode` 为何，只要 `active_forget_fences` 无法验证，或**任意**一条活动谱系缺失、`(fence_scope_key, forget_operation_id, target_set_digest)` 不匹配或不可比、或满足 `ack.fence_generation < active_fence.fence_generation`，该分区读请求必须（MUST）立即 Fail-Closed 返回 `REJECTED_FORGET_FENCE`。确认某一条活动谱系绝不得（MUST NEVER）替代、覆盖或掩盖缺失或滞后的同级谱系，且严禁降级为 `freshness_status = DEGRADED_STALE`（或非正式 `STALE_FLAG`）返回旧结果。
- **RYW 等待与降级语义（仅当全量多谱系类型化 ForgetFence 对齐成立时生效；与 `SR17-02` §4 统一）**：
  - `STRICT_RYW`（`STRICT_CONSISTENT`）：在请求截止时间（deadline）内等待（或执行带 `DELETE`/`TOMBSTONE`/`POLICY_REVOKE` 遮蔽的有界 `RETRIEVAL_READ_THROUGH`）同一分区满足 `highest_contiguous_cursor >= min_required_commit_cursor`；到期仍未满足时必须（MUST）Fail-Closed 返回 `INDEX_STALE_RETRYABLE`，绝不返回陈旧数据。
  - `BOUNDED_WAIT_OR_STALE_FLAG`（`BOUNDED_STALE_ALLOWED`）：在有界等待预算内等待；超时未满足且全量多谱系类型化 ForgetFence 对齐成立时，方可返回显式标记 `freshness_status = DEGRADED_STALE`（规范标记，取代非正式 `STALE_FLAG`）、`served_cursor = highest_contiguous_cursor`（`applied_through`）与 `lag_commits` 的结果；滞后索引绝不得（MUST NOT）伪装为 `FRESH`。

## 5. 可证伪验收门禁（`GATE-SR-WMK-01`..`06`）

1. **`GATE-SR-WMK-01`**：乱序注入 `seq=102, 103` 并延迟 `seq=101` 时，`highest_contiguous_cursor` 严格停留在 `100`，且 `in_flight_gaps` 记录 `[{ gap_start_seq: 101, gap_end_seq: 101, gap_state: OPEN }]`。
2. **`GATE-SR-WMK-02`**：`seq=101` 超过 `max_gap_wait_ms` 未达时转入 `STALLED_GAP` 且水位绝不越过 `100`；§2.1 黄金 `Ed25519` 测试向量在 `ACTIVE`（或窗口内 `GRACE`）密钥下验签 `PASS`，而针对 `seq=101` 注入 `ABORTED` 墓碑、未签名凭证、非规范编码/十六进制、伪造 `Ed25519` 签名、载荷篡改凭证、错误 `issuer_id`、`UNKNOWN`/`REVOKED`/`RETIRED`/已过期/尚未生效（`< not_before`）`key_id`、跨分区元组失配或 `consumer_id` 不匹配凭证时 100% Fail-Closed 拒收（`REJECTED_INVALID_NOOP_CREDENTIAL`）并保持 `highest_contiguous_cursor == 100`，仅在经验证的绑定到精确 `consumer_id` 与分区的 `Owner D` 已提交 `NO_OP` 覆盖凭证（`RESOLVED_COMMITTED_NO_OP`）或快照+重放 `REBUILDING` 完成后才允许推进。
3. **`GATE-SR-WMK-03`**：跨崩溃重启重放同一批次 `3x` 后，索引/投影状态、`acknowledged_forget_fences` 与 `highest_contiguous_cursor` 逐字节一致（`I-16`）。
4. **`GATE-SR-WMK-04`**：同一分区存在两条并发活动围栏谱系 `L1 = (scope_A, op_1, gen=2, digest_1)` 与 `L2 = (scope_A, op_2, gen=1, digest_2)` 时，仅确认 `L2`（或 `L1` 滞后于 `gen=1`）会导致 `STRICT_RYW` 与 `BOUNDED_WAIT_OR_STALE_FLAG` 100% 返回 `REJECTED_FORGET_FENCE`；确认 `L1` 达到 `gen=2` 时保留 `L2` 不被覆盖，仅当全部活动谱系均满足精确 `(fence_scope_key, forget_operation_id, target_set_digest)` 对齐时方可放行读取；尝试在 `L1` 上回退 `fence_generation` 或在已存储 `ack` 中提供不匹配的 `fence_scope_key`、`forget_operation_id` 或 `target_set_digest` 时 100% Fail-Closed 拒收。
5. **`GATE-SR-WMK-05`**：单个 `scope_key` 进入 `STALLED_GAP` 时，其他 `scope_key` 分区水位零停滞（`I-13`）。
6. **`GATE-SR-WMK-06`**：`docs/en/` 与 `docs/zh-CN/` 镜像与根级规范在语义、RFC2119 强度、字段及门禁 ID 上 100% 对齐（`I-23`/`I-24`、`GOV-DOC-001`/`GOV-DOC-002`）。
