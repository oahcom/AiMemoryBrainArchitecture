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

- 版本：1.0.0-draft
- 状态：**Draft / Candidate**（拟议规范性架构契约；合入并通过 Owner D、F、E 验收前非最终 SSOT）
- 源规范：[规范性原文](../../../03-memory-brain/canonical-delta-api-and-snapshot-replay-contract.md)
- 源版本：d7734af0bd9f714f15ccbe2e6703bd6f6380dc20
- 追踪 Issue：`#3411`（`SR17-02`）
- 阶段 1 零碰撞边界：仅新增本独立契约及其 EN/ZH-CN 双语镜像；阶段 2 对 `03-memory-brain/commit-cursor-semantics.md`（L54, L65–72, L83–95）与 `05-memory-runtime/retrieval-engine.md`（§11, L125–132, L166）的最小交叉引用指针更新将滞后于在途 PR 合入后另开小 PR 完成。与 `SR15-01`（`#3335`，仅只读消费 `min_retained_cursor`）及 `CM14-05`（`#3394`）正交无重叠。严禁修改 `crates/**`、`14-ai-development/work-items/INDEX.md` 或 CI 工作流。

## 1. 目标、不变量与所有权边界

本规范收口 Memory Brain（Owner D）、派生索引（Owner E）与 Memory Runtime（Owner F）之间遗留的 `OPEN: canonical delta API, watermark granularity` 契约空白，冻结以下三大机制：（a）完整保留 5 元组 `CanonicalCommitCursor` 的有界完整性校验 `CanonicalDeltaRead` API；（b）带有限期 GC 保护租约的四阶段 `SnapshotBootstrapHandshake` 协议；（c）带确定性滞后读穿与空洞自愈状态机的 6 元组 `IndexWatermark`。

- **强制执行的不变量：**
  - `I-16`：状态变更重试与快照-增量重放 MUST 保持幂等，严格强制独占重放（`sequence > base_cursor.sequence`）与 `commit_digest` 完整性校验。
  - `I-20`：遗忘（Forget）与保留治理 MUST 覆盖所有派生记录与二次表示；永久禁用 `reset to latest` 跳日志，且读穿 overlay 与快照重建 MUST 应用 `DELETE`、`TOMBSTONE` 与 `POLICY_REVOKE` 遮蔽以防复活。
  - `I-22`：性能、读穿配额与空洞自愈延迟阈值 MUST 在声明的硬件与负载下通过可复现度量加以验证。
  - `I-23` / `I-24`：根文档、EN 与 ZH-CN 规范 MUST 保持语义对等、稳定标识符对等、决策状态一致与可追溯源 Blob 版本；不引入 `I-25`。
- **所有权边界：** Owner D 是 `CanonicalCommitCursor`、`CanonicalDeltaRead` 与快照保护租约的唯一权威；Owner F 负责 `IndexWatermark`、滞后/空洞自愈状态机与检索读穿降级策略；Owner E 消费 `CanonicalDeltaRead` 与 `SnapshotBootstrapHandshake` 构建派生索引投影，且不得重定义规范顺序。

## 2. CanonicalCommitCursor 保留与 CanonicalDeltaRead API

### 2.1 五元组游标保留与完整性摘要

`CanonicalCommitCursor` MUST 严格保留 `03-memory-brain/commit-cursor-semantics.md:65` 定义的规范 5 元组：

```text
CanonicalCommitCursor = (
  authority_identity,
  epoch_or_incarnation,
  tenant_id,
  shard_id,
  sequence
)
```

任何实现 MUST NOT 更改 `CanonicalCommitCursor` 的元数，且 MUST NOT 对 `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` 前缀不同的游标执行标量比较或构造伪全局序。完整性校验通过 `CanonicalCommitRecord` 与响应头独立携带的 `commit_digest: bytes32` 完成。

### 2.2 `CanonicalDeltaReadRequest` 与 `CanonicalDeltaReadResponse`

| 字段 | 方向 | 类型 / 上下界 | 规范语义 |
|---|---|---|---|
| `after_cursor` | Request | `CanonicalCommitCursor` | 严格独占下界；服务端 MUST 仅返回精确匹配分区前缀下 `sequence > after_cursor.sequence` 的提交。 |
| `up_to_sequence` | Request | `Optional<u64>` | 可选闭合上界；若提供且 `< after_cursor.sequence`，服务端 MUST 按非法区间拒绝。 |
| `max_commits` | Request | `u32`（默认 `512`，硬上限 `2048`） | 单次调用返回提交条数上限；超过 `2048` 的请求 MUST 截断或 Fail-Closed 拒绝。 |
| `max_bytes` | Request | `u64`（默认 `4 MiB`，硬上限 `16 MiB`） | 载荷字节预算。若位于 `after_cursor.sequence + 1` 的首条合法提交单条即超过 `max_bytes`，服务端 MUST 仍放行返回该单条提交并在响应标志中设置 `SINGLE_COMMIT_EXCEEDS_MAX_BYTES`，以确保前向推进、杜绝队头死锁。 |
| `caller_role` | Request | `INDEX_CONSUMER \| RETRIEVAL_READ_THROUGH \| GAP_HEALER` | 控制优先级排队、配额记账与可观测性归因；MUST NOT 削弱分区或摘要校验。 |
| `deadline_ms` | Request | `u32`（有限正整数，`> 0`） | 显式有限毫秒预算；零值或非有限值 MUST 在读取执行前直接拒绝。 |
| `records[]` | Response | `List<CanonicalCommitRecord>` | 按 `sequence` 严格升序排列；每条记录 MUST 携带 5 元组 `cursor`、`commit_digest: bytes32`、变更载荷及 `DELETE`/`TOMBSTONE`/`POLICY_REVOKE` 标记。 |
| `next_cursor` | Response | `CanonicalCommitCursor` | `records[]` 末条记录的游标（空批时回传 `after_cursor`）。 |
| `min_retained_cursor` | Response | `CanonicalCommitCursor` | 来自 `SR15-01` 冷压缩元数据的只读保留下界水位。 |
| `has_more` / `flags` | Response | `bool` / `Set<Flag>` | 标识 `next_cursor` 之后是否仍有未读提交；触发超大单提交豁免时包含 `SINGLE_COMMIT_EXCEEDS_MAX_BYTES`。 |

### 2.3 强类型错误契约

`CanonicalDeltaRead` 的所有失败 MUST 返回以下强类型错误之一（禁止静默截断或隐式重置游标）：

| 错误码 | 触发条件 | 强制消费端动作 |
|---|---|---|
| `HISTORY_COMPACTED` | `after_cursor.sequence + 1 < min_retained_cursor.sequence`（冷压缩已回收所需历史）。响应 MUST 附带 `min_retained_cursor`。 | MUST 切换至 `BOOTSTRAPPING` 并执行 `SnapshotBootstrapHandshake`。MUST NOT 执行 `reset to latest`。 |
| `GAP_DETECTED` | 消费端或服务端在同一分区内检测到缺失的已提交区间 `[expected, observed - 1]`。 | MUST 进入 `GAP_HEALING` 并通过 `GAP_HEALER` 发起精确区间补拉。 |
| `EPOCH_MISMATCH` | `after_cursor.epoch_or_incarnation` 与当前分区权威纪元不匹配。 | MUST 立即停止增量重放、重新锚定权威元数据，无法证明连续性时强制重新快照自举。 |
| `CURSOR_DIGEST_MISMATCH` | 调用方预期 `commit_digest` 与匹配游标处的规范记录摘要不一致。 | MUST Fail-Closed 拒绝、隔离分叉消费态并发出完整性告警。 |
| `PARTITION_MISMATCH` | 请求试图跨租户、跨分片或跨权威执行比较或范围读取。 | MUST 立即拒绝且不得暴露外部区游标或计数。 |
| `FUTURE_CURSOR` | `after_cursor.sequence` 超出该分区当前已持久提交的头序号。 | MUST Fail-Closed 拒绝；消费端 MUST NOT 伪造提交或推进水位。 |

## 3. 四阶段 `SnapshotBootstrapHandshake` 协议

当消费端初始化新索引分区、收到 `HISTORY_COMPACTED` 或空洞自愈重试耗尽时，MUST 严格按序执行四阶段 `SnapshotBootstrapHandshake`：

1. **`BeginSnapshotBootstrap`**：Owner D 在目标分区原子冻结一致时间点快照，返回 `(snapshot_id, base_cursor, coverage_version, snapshot_pin_expires_at)`。其中 `base_cursor` 为合法 5 元组 `CanonicalCommitCursor`，`coverage_version` 按 `(index_id, partition_id)` 严格单调递增，`snapshot_pin_expires_at` 由有限 `snapshot_pin_ttl_ms` 租约派生（类比 CockroachDB `gc_protect_expires_after`），在保护快照历史不被冷压缩的同时防止慢消费者无限期拖死 GC。
2. **`ReadSnapshotChunk`**：消费端按确定性键序分块流式拉取快照，逐块校验加密摘要并保留有效 `TOMBSTONE`/`POLICY_REVOKE` 抑制标记。若完成前 `snapshot_pin_expires_at` 到期，服务端 MUST 返回 `SNAPSHOT_PIN_EXPIRED` 并立即释放 GC 保护租约。
3. **`CommitSnapshotBaseline`**：消费端校验全部分块清单摘要后，原子发布新 `coverage_version`、推进 `IndexWatermark.applied_through = base_cursor` 并显式释放快照保护租约。原子提交前部分快照状态 MUST NOT 对查询可见。
4. **`ExclusiveDeltaReplay`**：消费端以 `after_cursor = base_cursor` 恢复 `CanonicalDeltaRead`，严格按 `sequence > base_cursor.sequence` 独占重放（绝非 `>=`）。任何握手阶段均 MUST NOT 允许 `reset to latest` 捷径。

## 4. 六元组 `IndexWatermark` 与滞后 / 空洞自愈状态机

### 4.1 六元组结构

Owner F MUST 按 `(index_id, partition_id)` 维护 6 元组 `IndexWatermark`：

```text
IndexWatermark = (
  index_id,
  partition_id,
  applied_through: CanonicalCommitCursor,
  coverage_version: u64,
  schema_version: u32,
  gap_state: HEALTHY | LAGGING | GAP_HEALING | BOOTSTRAPPING | DEGRADED_STALE
)
```

`IndexWatermark` 仅作为单分区新鲜度与连续前缀信号；MUST NOT 跨分区比较，也不得视为 Forget 完成的证明。

### 4.2 状态迁移与队头空洞自愈规则

- **`HEALTHY`**：`applied_through` 连续且处于配置的新鲜度滞后阈值内。
- **`LAGGING`**：`applied_through` 连续但落后于分区提交头；按有界 `max_commits` / `max_bytes` 执行常规 `INDEX_CONSUMER` 增量追赶。
- **`GAP_HEALING`**：在缺失提交 `k` 时观测到乱序提交 `k + 1` 即刻进入。消费端 MUST 将 `applied_through` 钉死于 `k - 1`，将 `k + 1..` 暂存于有界重排缓冲区，并针对缺失区间发起精确 `GAP_HEALER` 补拉。若缺失区间在配置的重试与缓冲窗口内补齐，则按严格序号折叠缓冲提交并推进 `applied_through`；若补拉失败、超时、命中 `HISTORY_COMPACTED` 或超出重排缓冲上限，消费端 MUST 自动升级至 `BOOTSTRAPPING` 且 MUST NOT 跳过空洞或绕过墓碑。
- **`BOOTSTRAPPING`**：正在执行 `SnapshotBootstrapHandshake`；在 `CommitSnapshotBaseline` 成功前暂停增量水位推进。
- **`DEGRADED_STALE`**：滞后或自愈已超出检索新鲜度 SLO；该状态显式传播至检索调用方。

### 4.3 检索读穿 Overlay 与诚实降级策略

- **`STRICT_CONSISTENT` 模式**：当 `applied_through` 落后于所需读游标时，Runtime MAY 在 `max_commits`、`max_bytes` 与 `deadline_ms` 预算内执行有界规范增量读穿（`caller_role = RETRIEVAL_READ_THROUGH`）。读穿 overlay MUST 应用 `DELETE`、`TOMBSTONE` 与 `POLICY_REVOKE` 记录，在候选输出前遮蔽过期索引命中（`I-20`）。若超出读穿预算或截止时间，Runtime MUST Fail-Closed 返回 `INDEX_STALE_RETRYABLE`。
- **`BOUNDED_STALE_ALLOWED` 模式**：Runtime MAY 仅在显式填充 `freshness_status = DEGRADED_STALE`、`served_cursor = applied_through` 与 `lag_commits` 的前提下返回滞后索引候选。滞后或自愈中的索引 MUST NEVER 伪装为 `FRESH`。

## 5. 可证伪压测与混沌验收门禁（`GATE-SR-DELTA-01`..`06`）

以下全部 6 项门禁在本阶段 1 纯架构契约中状态均为 **`SPECIFIED / NOT RUN`**，不宣称任何实现或基准测试已通过。

| 门禁编号 | 验证场景 | 可证伪通过准则 |
|---|---|---|
| `GATE-SR-DELTA-01` | 有界限流与超大提交防死锁：注入 100,000 条积压提交并混入 1 条 6 MiB 单提交，64 路并发拉取（`max_bytes = 4 MiB`，`max_commits = 512`）。 | 100% 常规批次严格满足 `max_commits` 与 `max_bytes` 双上限；6 MiB 超大提交通过 `SINGLE_COMMIT_EXCEEDS_MAX_BYTES` 放行，零队头死锁、零 OOM。 |
| `GATE-SR-DELTA-02` | 快照-增量切换零丢/零复活：在 2,000 TPS 并发 `UPSERT` 与 `DELETE`/`TOMBSTONE` 负载下执行 `SnapshotBootstrapHandshake`。 | 独占重放严格始于 `base_cursor.sequence + 1`；收敛后索引与规范状态 bit-exact 一致，零丢事件、零时间倒流覆盖、零墓碑复活（`I-16`、`I-20`）。 |
| `GATE-SR-DELTA-03` | 冷压缩截断与禁 `reset to latest`：推进 `min_retained_cursor` 超越消费位点；另将慢快照消费端阻塞至超出 `snapshot_pin_expires_at`。 | 100% 截断读取返回附带 `min_retained_cursor` 的 `HISTORY_COMPACTED`；100% `reset to latest` 尝试被拒绝；超期快照消费端 100% 收到 `SNAPSHOT_PIN_EXPIRED` 且 GC 立即恢复。 |
| `GATE-SR-DELTA-04` | Epoch 切换、跨分区与摘要篡改拦截：注入 `epoch_or_incarnation` 变更、跨 `tenant_id`/`shard_id` 游标、未来序号及篡改 `commit_digest`。 | 100% 注入故障分别 Fail-Closed 触发 `EPOCH_MISMATCH`、`PARTITION_MISMATCH`、`FUTURE_CURSOR` 或 `CURSOR_DIGEST_MISMATCH`。 |
| `GATE-SR-DELTA-05` | 空洞 HoL 自愈与有界升级：丢弃提交 `k` 并放行 `k+1..k+50`，分别验证窗内补拉自愈与窗外耗尽升级。 | 全程 `applied_through` 钉死于 `k - 1`；窗内补拉连续自愈；窗外耗尽自动升级 `BOOTSTRAPPING` 且零跳洞。 |
| `GATE-SR-DELTA-06` | 读穿遮蔽、诚实降级与双语对等：验证 `TOMBSTONE`/`POLICY_REVOKE` overlay 遮蔽、`STRICT_CONSISTENT` Fail-Closed `INDEX_STALE_RETRYABLE`、`BOUNDED_STALE_ALLOWED` 显式 `DEGRADED_STALE` 及 EN/ZH-CN 对等。 | 100% 墓碑/撤销遮蔽、0% 静默伪装 `FRESH`、严格模式超预算 100% Fail-Closed，且 `docs/{en,zh-CN}/` 100% 结构与语义对齐（`I-20`、`I-23`、`I-24`）。 |

## 6. 权威一手参考证据

- [PostgreSQL Streaming Replication Protocol (`SNAPSHOT 'export'`)](https://www.postgresql.org/docs/current/protocol-replication.html) 与 [System Administration Functions](https://www.postgresql.org/docs/current/functions-admin.html)
- [CockroachDB `CREATE CHANGEFEED`](https://docs.cockroachlabs.com/docs/stable/create-changefeed) 与 [Technical Advisory a104309](https://docs.cockroachlabs.com/docs/advisories/a104309)
- [Debezium DDD-3 — Incremental Snapshots (DBLog)](https://github.com/debezium/debezium-design-documents/blob/main/DDD-3.md)
- [FoundationDB Read/Write Path & MVCC Window](https://apple.github.io/foundationdb/read-write-path.html)
- [Apache Kafka Consumer Configurations 4.1](https://kafka.apache.org/41/configuration/consumer-configs/)
- [etcd v3.6 Watch & Compaction API](https://etcd.io/docs/v3.6/learning/api/)
- [SQLite WAL Mode](https://www.sqlite.org/wal.html) 与 [SQLite Session Extension](https://www.sqlite.org/sessionintro.html)
