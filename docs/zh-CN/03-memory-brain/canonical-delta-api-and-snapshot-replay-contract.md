---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-brain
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
      last_verification_note: "Issue #3411 (SR17-02) 的 Draft/Candidate 阶段 1 规范性设计契约与可证伪验收门禁；Owner D/F/E 评审与可执行压测验证仍待完成。"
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
    canonical_scope: "Normative design contract for Canonical Delta API, four-phase SnapshotBootstrapHandshake, and six-tuple IndexWatermark gap-healing state machine (Issue #3411 / SR17-02)"
    canonical_scope_id: "memory-brain/canonical-delta-api-and-snapshot-replay"
    canonical_scope_keywords:
      - canonical-delta-api
      - snapshot-bootstrap-handshake
      - index-watermark
      - gap-healing
      - commit-cursor
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "03-memory-brain/canonical-delta-api-and-snapshot-replay-contract.md"
    en: "docs/en/03-memory-brain/canonical-delta-api-and-snapshot-replay-contract.md"
    zh-CN: null
---

# Canonical Delta API、一致快照基线握手与 IndexWatermark 空洞自愈契约

- 版本：1.0.0-draft | 状态：**Draft / Candidate**（Owner D、F、E 验收前非最终 SSOT）| Issue：`#3411`（`SR17-02`）
- 源规范：[规范性原文](../../../03-memory-brain/canonical-delta-api-and-snapshot-replay-contract.md) | 源版本：b3fe00f62c25737f46638c6c12414872bcc55b8c
- 阶段 1 边界：仅新增本独立契约及 EN/ZH-CN 镜像；阶段 2 交叉引用更新（`commit-cursor-semantics.md` L54, L65–72, L83–95；`retrieval-engine.md` §11, L125–132, L166）延后。与 `SR15-01`（`#3335`）及 `CM14-05`（`#3394`）正交。零修改 `crates/**` 或 `INDEX.md`。

## 1. 目标、不变量与所有权边界
收口 Memory Brain（Owner D：规范 `CanonicalCommitCursor`、`CanonicalDeltaRead` 与快照保护租约）、派生索引（Owner E：消费投影且不重定义顺序）与 Memory Runtime（Owner F：`IndexWatermark`、空洞自愈与读穿策略）间的 `OPEN: canonical delta API, watermark granularity` 契约空白。
- `I-16`：重试与快照-增量重放 MUST 保持幂等（`sequence > base_cursor.sequence`）并校验 `commit_digest`。
- `I-20`：保留/遗忘 MUST 覆盖派生记录；禁用 `reset to latest`；overlay 与重建 MUST 应用 `DELETE`/`TOMBSTONE`/`POLICY_REVOKE` 遮蔽。
- `I-22`：阈值 MUST 可复现验证；`I-23`/`I-24`：Root/EN/ZH-CN MUST 保持语义、标识符、状态与源 Blob 版本对等（严格限定于既有 `I-01`–`I-24`）。

## 2. CanonicalCommitCursor 保留与 CanonicalDeltaRead API
`CanonicalCommitCursor = (authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)`（`commit-cursor-semantics.md:65`）。实现 MUST NOT 更改元数或跨不同 `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` 前缀比较游标；完整性通过 `commit_digest: bytes32` 校验。

| 字段 | 方向 | 类型 / 上下界 | 规范语义 |
|---|---|---|---|
| `after_cursor` | Req | `CanonicalCommitCursor` | 独占下界；服务端 MUST 仅返回匹配前缀下 `sequence > after_cursor.sequence` 的提交。 |
| `up_to_sequence` | Req | `Optional<u64>` | 闭合上界；若 `< after_cursor.sequence`，服务端 MUST 拒绝。 |
| `max_commits` / `max_bytes` | Req | `u32`（`512`，上限 `2048`）/ `u64`（`4 MiB`，上限 `16 MiB`） | 超 `2048` MUST 截断或闭环拒绝。若 `after_cursor.sequence + 1` 单条即超 `max_bytes`，服务端 MUST 仍返回该单条并置 `SINGLE_COMMIT_EXCEEDS_MAX_BYTES` 防队头死锁。 |
| `caller_role` / `deadline_ms` | Req | `INDEX_CONSUMER \| RETRIEVAL_READ_THROUGH \| GAP_HEALER` / `u32 > 0` | 控制排队/配额；MUST NOT 削弱分区或摘要校验。非正 `deadline_ms` MUST 被拒绝。 |
| `records[]` / `next_cursor` | Resp | `List<CanonicalCommitRecord>` / `CanonicalCommitCursor` | 升序 `sequence`；每条记录 MUST 携带 `cursor`、`commit_digest`、载荷与 `DELETE`/`TOMBSTONE`/`POLICY_REVOKE` 标记。 |
| `min_retained_cursor` / `has_more` / `flags` | Resp | `CanonicalCommitCursor` / `bool` / `Set<Flag>` | 只读 `SR15-01` 下界；剩余提交指示与 `SINGLE_COMMIT_EXCEEDS_MAX_BYTES`。 |

`CanonicalDeltaRead` 的所有失败 MUST 返回以下强类型错误（禁止静默截断或隐式重置）：
- `HISTORY_COMPACTED`（`after_cursor.sequence + 1 < min_retained_cursor.sequence`，含 `min_retained_cursor`）：消费端 MUST 进入 `watermark_health = REBUILDING`（`BOOTSTRAPPING` 阶段）执行 `SnapshotBootstrapHandshake`；MUST NOT 执行 `reset to latest`。
- `GAP_DETECTED`（缺失 `[expected, observed - 1]`）：MUST 进入 `GAP_HEALING` 并通过 `GAP_HEALER` 补拉。
- `EPOCH_MISMATCH`：MUST 停止重放、重锚定权威元数据，连续性未证明时重新自举。
- `CURSOR_DIGEST_MISMATCH` / `PARTITION_MISMATCH` / `FUTURE_CURSOR`：MUST 失效闭环（隔离分叉态 / 拒绝跨分区且不泄漏计数 / 禁止伪造提交）。

## 3. 四阶段 `SnapshotBootstrapHandshake` 协议
1. **`BeginSnapshotBootstrap`**：Owner D 冻结分区快照并返回 `(snapshot_id, base_cursor, coverage_version, snapshot_pin_expires_at)`，含单调 `coverage_version` 与有限 `snapshot_pin_ttl_ms` 租约。
2. **`ReadSnapshotChunk`**：消费端按确定性顺序流式拉取、校验摘要并保留 `TOMBSTONE`/`POLICY_REVOKE` 标记；超期返回 `SNAPSHOT_PIN_EXPIRED` 并释放租约。
3. **`CommitSnapshotBaseline`**：清单摘要校验后原子发布 `coverage_version`，置 `IndexWatermark.applied_through = base_cursor` 并释放租约；部分状态 MUST NOT 提前可见。
4. **`ExclusiveDeltaReplay`**：消费端以 `after_cursor = base_cursor` 恢复 `CanonicalDeltaRead`（`sequence > base_cursor.sequence`）；任何阶段 MUST NOT 允许 `reset to latest`。

## 4. 权威四轴 `IndexWatermark` 唯一 SSOT 绑定、空洞自愈与读穿策略
**`IndexWatermark` 唯一权威 SSOT**：`IndexWatermark` 的唯一权威定义（四条独立单调轴 `applied_through: CanonicalCommitCursor`、`applied_fence_cursor: Option<ForgetFenceCursor>`、`permission_epoch: Option<PermissionEpoch>`、`applied_lifecycle_cursor: Option<LifecycleEventCursor>` 及本地派生元数据 `index_generation`、`schema_version`、`has_gap`）及其验证状态机（`UnverifiedReported -> AuthorityVerified | GapBlocked | FenceRejected | FailClosedUnavailable`）由 `10-storage-consistency/authoritative-four-axis-watermark-and-version-fence-contract.md`（`#3222`）及 `05-memory-runtime/` 现行契约（`05-memory-runtime/retrieval-engine.md`、`05-memory-runtime/fence-aware-retrieval-and-cache-convergence-contract.md`、`05-memory-runtime/phase-3.5-forget-suppression-and-cursor-consumption.md`）统一管辖。本文档**不定义**竞争性或分叉的 `IndexWatermark` 结构或验证状态机。按 `(index_id, partition_id)`，Owner F 将该 SSOT `IndexWatermark`（`applied_through`、`coverage_version: u64`、`schema_version`）与从属的消费者本地运维空洞自愈子状态 `watermark_health ∈ {HEALTHY, LAGGING, GAP_HEALING, STALLED_GAP, REBUILDING}` 配对（与 `SR18-02`、`SR24-01` 对齐；`GAP_HEALING`/`STALLED_GAP`/`REBUILDING` 映射至 `#3222` §5.1 的 `has_gap == true` / `GapBlocked` 且严禁放行 `AuthorityVerified` 生产读；`DEGRADED_STALE` 严格为正交读响应 `freshness_status`）。`IndexWatermark` MUST NOT 跨分区比较或视为 Forget 完成证明。
- **`HEALTHY` / `LAGGING` / `STALLED_GAP` / `REBUILDING`**：SLO 内连续 / 连续追赶 / 空洞等待预算耗尽且冻结 `applied_through` / 快照自举全量或区间重建（`SnapshotBootstrapHandshake` 的 `BOOTSTRAPPING` 阶段直接映射至 `REBUILDING`）。
- **`GAP_HEALING`**：缺 `k` 见 `k + 1` 时，消费端 MUST 将 `applied_through` 钉在 `k - 1` 并在有界重排缓冲暂存 `k + 1..`；空洞仅允许通过两条合法路径闭合：(1) 经 `GAP_HEALER` 补拉并应用缺失的已提交事件（`RESOLVED_APPLIED`），或 (2) 校验绑定至精确 `consumer_id`、分区与序号区间的 `Owner D` 签发 `CommittedNoOpCoverageCredential`（依据 `SR18-02` §2.1 记为 `RESOLVED_COMMITTED_NO_OP`；MUST NOT 签发或接受 `ABORTED` 墓碑）。失败、超时、命中 `HISTORY_COMPACTED` 或缓冲溢出时，消费端 MUST 转入 `STALLED_GAP` 并升级至 `REBUILDING`（`SnapshotBootstrapHandshake`），且 MUST NOT 跳过空洞或墓碑。
- **读穿与统一读模式（与 `SR18-02` §4 对齐）**：在所有读模式下，只要权威多谱系 `active_forget_fences` 无法验证或分区上任意活动谱系缺失/滞后，Runtime MUST 立即 Fail-Closed 返回 `REJECTED_FORGET_FENCE`（`I-20`，严禁降级返回陈旧数据）。仅当全量多谱系类型化 `ForgetFence` 对齐成立时：在 `STRICT_CONSISTENT`（与 `SR18-02` `STRICT_RYW` 统一）下，Runtime MAY 执行有界 `RETRIEVAL_READ_THROUGH` 且 MUST 应用 `DELETE`/`TOMBSTONE`/`POLICY_REVOKE` 遮蔽（`I-20`），超截止时间/预算则闭环返回 `INDEX_STALE_RETRYABLE`；在 `BOUNDED_STALE_ALLOWED`（与 `SR18-02` `BOUNDED_WAIT_OR_STALE_FLAG` 统一）下，Runtime MAY 仅在填充 `freshness_status = DEGRADED_STALE`（规范标记，取代非正式 `STALE_FLAG`）、`served_cursor = applied_through` 与 `lag_commits` 时返回有界滞后结果——滞后索引 MUST NOT 伪装为 `FRESH`。

## 5. 可证伪验收门禁（`GATE-SR-DELTA-01`..`06`，`SPECIFIED / NOT RUN`）
| 门禁 | 验证场景 | 可证伪通过准则 |
|---|---|---|
| `GATE-SR-DELTA-01` | 10 万积压 + 6 MiB 单提交（`max_bytes=4 MiB`，`max_commits=512`，64 并发） | 100% 常规批守上限；6 MiB 提交经 `SINGLE_COMMIT_EXCEEDS_MAX_BYTES` 交付，零死锁/OOM。 |
| `GATE-SR-DELTA-02` | 2,000 TPS `UPSERT` 与 `DELETE`/`TOMBSTONE` 下执行 `SnapshotBootstrapHandshake` | 重放始于 `base_cursor.sequence + 1`；bit-exact 收敛，零丢事件、零墓碑复活。 |
| `GATE-SR-DELTA-03` | `min_retained_cursor` 截断 + 快照消费端超 `snapshot_pin_expires_at` | 100% 返回 `HISTORY_COMPACTED`；100% 拒绝 `reset to latest`；100% `SNAPSHOT_PIN_EXPIRED` 且恢复 GC。 |
| `GATE-SR-DELTA-04` | 注入 epoch 变更、跨分区游标、未来序号、篡改 `commit_digest` | 100% 闭环触发 `EPOCH_MISMATCH`、`PARTITION_MISMATCH`、`FUTURE_CURSOR`、`CURSOR_DIGEST_MISMATCH`。 |
| `GATE-SR-DELTA-05` | 丢弃 `k` 并放行 `k+1..k+50`（窗内恢复 vs 窗外耗尽） | `applied_through` 钉在 `k - 1`；窗内经 `RESOLVED_APPLIED` 或 `SR18-02` `CommittedNoOpCoverageCredential`（`RESOLVED_COMMITTED_NO_OP`）连续自愈；耗尽经 `STALLED_GAP` 升级至 `REBUILDING`（`SnapshotBootstrapHandshake`）。 |
| `GATE-SR-DELTA-06` | 读穿遮蔽、诚实降级、双语对等 | 100% 墓碑/撤销遮蔽、0% 静默 `FRESH`、严格模式 100% `INDEX_STALE_RETRYABLE`、100% 对等。 |

## 6. 权威一手参考证据
- [PostgreSQL Streaming Replication](https://www.postgresql.org/docs/current/protocol-replication.html) | [Admin Functions](https://www.postgresql.org/docs/current/functions-admin.html) | [CockroachDB `CREATE CHANGEFEED`](https://docs.cockroachlabs.com/docs/stable/create-changefeed) & [a104309](https://docs.cockroachlabs.com/docs/advisories/a104309)
- [Debezium DDD-3](https://github.com/debezium/debezium-design-documents/blob/main/DDD-3.md) | [FoundationDB Read/Write](https://apple.github.io/foundationdb/read-write-path.html) | [Kafka 4.1 Consumer](https://kafka.apache.org/41/configuration/consumer-configs/) | [etcd v3.6 API](https://etcd.io/docs/v3.6/learning/api/) | [SQLite WAL](https://www.sqlite.org/wal.html) & [Session](https://www.sqlite.org/sessionintro.html)
