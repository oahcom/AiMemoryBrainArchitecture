---
document_metadata:
  domain: "architecture"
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
        - "Issue #3455 (SR19-01): Per-source event ordering, out-of-order observations, and delta/snapshot retention contract (DF-01/DF-03)"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3455 (SR19-01); runtime conformance remains OPEN/Unverified."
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
    canonical_scope: "Per-source event total ordering, three-zone out-of-order observation handling, dual-bound delta retention, and deterministic FALLBACK_FULL_SNAPSHOT priority matrix (DF-01/DF-03)"
    canonical_scope_id: "architecture/event-ordering-out-of-order-delta-retention"
    canonical_scope_keywords:
      - "architecture"
      - "event-ordering"
      - "delta-retention"
      - "fallback-full-snapshot"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "01-system-architecture/event-ordering-out-of-order-and-delta-retention-contract.md"
    en: "docs/en/01-system-architecture/event-ordering-out-of-order-and-delta-retention-contract.md"
    zh-CN: null
  steward: "Architecture Governance"
---
- 源规范：[`01-system-architecture/event-ordering-out-of-order-and-delta-retention-contract.md`](../../../01-system-architecture/event-ordering-out-of-order-and-delta-retention-contract.md)
- 源版本：db1768cf607a5c0237362aef3b7b37af1bfb0510

# 按源事件全序、乱序观测与增量/快照保留契约（`SR19-01` / `DF-01`、`DF-03`）

> **状态**：`Under-Review` / `Unverified`（Issue `#3455` / `SR19-01` 的 `Non-Canonical` 纯架构第一阶段规范契约）
> **权威与边界**：收口 `01-system-architecture/data-flows.md` 中的 `DF-01`、`DF-03` 及增量保留 `OPEN` 项（第二阶段回链延后以保持零文件碰撞），对齐 `SR19-02`（`authoritative_forget_fence_generation`）与 `SR18-01`（`DF-02`）。严格绑定规范不变量 `I-09`、`I-15`、`I-16`、`I-17`、`I-20`、`I-23` 与 `I-24`，以及 `GOV-DOC-001`/`GOV-DOC-002`；**不**引入超越 `I-24` 的顶层不变量。

## 1. 按源全序与三时间戳分离（`I-15`）

- **按源全序键与上下文版本权威序列（`I-15`、`I-17`）**：在每个 `source_stream_key` 内，`(source_stream_key, source_seq)` 唯一，事件仅按 `(source_stream_key, source_seq, idempotency_key)` 决定全序；每个源流独立推进自己的 `committed_source_seq` 水位，且与上下文版本权威序列及 `Applied` 游标严格区分。不推导跨源全局序列或基于时间戳的排序。该键与 `event_time`、`observed_time` 及 `valid_time` 严格解耦，从而使跨源时钟偏移无法扰动提交顺序或时间有效性语义（`I-15`）。每个上下文版本具有唯一的权威序列，面向同一上下文版本的并发更新、补偿编译或旁路重算 MUST 通过显式并发控制串行化或裁决（`I-17`）。
- **乱序与序列缺口恢复状态机**：
  - **先校验重放身份与序列唯一性，再执行排序（`I-16`）**：相同 `(source_stream_key, source_seq, idempotency_key)` 且 `payload_digest` 相同的精确重放作为幂等空操作；若使用不同的 `idempotency_key` 或不同的 `payload_digest` 复用已提交的 `(source_stream_key, source_seq)`，MUST 在任何游标或编译副作用发生前失败封闭并返回 `ERR_IDEMPOTENCY_PAYLOAD_CONFLICT`（`I-16`）。
  - **`IN_ORDER`**：当 `source_seq == committed_source_seq + 1` 时，立即单调推进 `committed_source_seq` 水位。
  - **`GAP_WAIT` / `BOUNDED_LATE_REORDER`**：当 `source_seq > committed_source_seq + 1` 时，进入 `GAP_WAIT` 缓冲该事件且不得推进 `committed_source_seq`；若缺失的前驱事件在 `allowed_lateness_ms`（规范默认值 `5000 ms`；允许覆写区间 `1000..60000 ms`，缺失或非法配置以 `ERR_INVALID_LATENESS_CONFIG` 失败封闭）窗口内到达，则按全序键重排缓冲事件，`committed_source_seq` 仅沿新形成的连续前缀单调推进（绝不越过仍开放的缺口），随后发出确定性补偿编译事件。上述路径均不得静默丢弃已接受事件。
  - **`EXCESSIVELY_LATE_SIDE_PATH`**：若开放缺口超过 `allowed_lateness_ms` 仍未补齐，则每个未补齐的 `source_seq` 槽位 MUST 在隔离旁路审计流中显式记录为 `GAP_EXPIRED`（既防止无界阻塞又保持零静默丢弃），随后允许 `committed_source_seq` 在不回退的前提下越过该过期槽位并沿下一段连续缓冲前缀单调推进。此前未见且 `source_seq <= committed_source_seq` 的元组**仅**在其 `(source_stream_key, source_seq)` 槽位处于 `GAP_EXPIRED` 状态时有效（绝不适用于已提交槽位，后者以 `ERR_IDEMPOTENCY_PAYLOAD_CONFLICT` 失败封闭）；当此类迟到事件补齐 `GAP_EXPIRED` 槽位时，MUST 持久化写入隔离旁路审计流、在旁路日志中将该槽位标记为已解决，并触发受上下文版本显式并发控制串行化的异步重算（`I-17`）。MUST NOT 静默丢弃，且 MUST NOT 回退 `committed_source_seq`、上下文版本权威序列或 `Applied` 游标（`I-16`）。
- **原子提交与持久 Outbox 崩溃恢复协议（`I-16`）**：事件落盘、`(source_stream_key, source_seq, idempotency_key)` 与 `payload_digest` 持久化、推进 `committed_source_seq`、发出补偿编译事件与更新 `Applied` 游标，MUST 在同一原子事务内完成，或采用持久 Outbox 两阶段协议（事件、幂等键/摘要、`committed_source_seq` 与 Outbox 意图原子提交；崩溃恢复按幂等元组重放待处理 Outbox 条目后再推进 `Applied`，绝不回退 `committed_source_seq`）。

## 2. 双下界 + 硬上界增量保留

- **强制全量快照前置条件**：除非已存在覆盖被淘汰范围的已验证可读全量快照，否则 FORBIDDEN 淘汰或压缩任何增量范围（`ERR_DELTA_EVICTION_NO_VERIFIED_SNAPSHOT` 失败封闭）。
- **SSOT 仲裁与模式优先级（`DF-03` 默认上限 vs HA 压缩下界配置，Issue `#4246`）**：默认 Context-Sync `DF-03` 增量保留窗（**100 条**、**24 小时**、**`max(4 * full_snapshot_bytes, 16 MiB)`**，先到者生效）唯一服从 `01-system-architecture/data-flows.md` §4.3 与 `06-memory-context/context-versioning.md` §7.1（`#3200`）。在 **默认 `DF-03` 模式**下，上述三维上限作为生效上界（优先于任何 `24h` 时间下界）：只要已存在覆盖范围的已验证全量快照，即使在突发写入下 `age < 24h`，条目数超过 `100` 条、或超出 `24h` / 字节上限时均 MUST 裁剪至上限内；若尚未完成覆盖全量快照验证，则 MUST 以 `ERR_DELTA_EVICTION_NO_VERIFIED_SNAPSHOT` 失败封闭并实施有界生产端准入/背压。**HA 扩展压缩下界配置（`AND` 逻辑）**仅在生产 HA 上下文编译器显式覆盖默认 `DF-03` 上限时生效：常规裁剪仅当已验证快照前置条件成立 **且** 同时满足 `age >= min_delta_retention_hours`（HA 下界 `72h`）**且** `retained_versions_after_prune >= min_delta_versions`（HA 下界 `>= 128`）时方允许执行，并受下方 HA 硬上界约束。保留配置缺失或非法（`<= 0` 小时、默认上限 `< 100` 条，或 HA 模式下 `< 128` 版本 / `< 72h`）时 MUST 以 `ERR_INVALID_RETENTION_CONFIG` 失败封闭并禁止裁剪。
- **保留硬上界（`OR` 逻辑）**：为防止无界磁盘耗尽，每当**任一**条件成立时 MUST 触发强制裁剪：`age >= max_delta_retention_hours`（`168h`）**或** `delta_chain_bytes >= max_delta_chain_bytes`（规范默认 `64 MiB` / `67108864` 字节）；上界配置缺失或非法时 MUST 以 `ERR_INVALID_RETENTION_CONFIG` 失败封闭。
- **上界优先级与缺失快照处理**：硬上界覆盖下界的 age/version 条件，但绝不覆盖强制已验证快照前置条件。触发硬上界时 MUST 启动强制快照/淘汰流程；若不存在已验证且可读的覆盖快照，则 MUST 以 `ERR_DELTA_EVICTION_NO_VERIFIED_SNAPSHOT` 失败封闭、保留现有增量，并实施有界生产者准入/背压，防止增量链继续无界增长。覆盖快照验证通过后，即使尚未满足下界 age/version 条件，也可执行硬上界强制裁剪。

## 3. 确定性 `FALLBACK_FULL_SNAPSHOT` 优先级矩阵

| 优先级 | 触发码 | 规范规则 |
|---|---|---|
| 1（最高） | `FORGET_FENCE_CROSSED` / `FORGET_FENCE_AUTHORITY_UNKNOWN` | **通用快照释放屏障（`I-20`）**：快照选择/准备与快照内容释放严格分离；对**两种**状态均适用——在当前适用的 `authoritative_forget_fence_generation` 确立并对快照内容强制执行前，MUST NOT 释放任何快照内容（凡无法确立强制执行时均失败封闭）。当 `client_forget_fence_generation < authoritative_forget_fence_generation`（`FORGET_FENCE_CROSSED`）时，MUST 无条件选择全量快照（覆盖增量保留窗口），并在释放前按该已确立代次对快照内容执行过滤与强制约束。当 `authoritative_forget_fence_generation` 为 `UNKNOWN`/`UNAVAILABLE`（`FORGET_FENCE_AUTHORITY_UNKNOWN`）时，MUST 失败封闭并拒绝或延迟交付，在当前适用代次确立并强制执行前不得释放快照内容。 |
| 2 | `DELTA_HISTORY_EVICTED` | 请求的客户端游标早于最旧保留增量版本 |
| 3 | `DELTA_BYTE_RATIO_EXCEEDED` | 累计增量链大小 / 全量快照大小 `>= 0.70`（与 `data-flows.md` §4.3 及 `context-versioning.md` §7.1 的 `DF-03` SSOT `C_bytes(>=0.70)` 对齐，并纳入六条件或谓词 `C_fence | C_integrity | C_schema | C_span(>50) | C_bytes(>=0.70) | C_replay(>50ms)`；比值配置缺失或非法时以强制全量快照失败封闭） |
| 4 | `DELTA_CHAIN_INTEGRITY_GAP` | 沿增量链检测到序列缺口或校验和不匹配 |

## 4. 可证伪验收门禁（`GATE-SR19-01-01`..`06`）

1. **`GATE-SR19-01-01`**：在缺口开启的乱序事件、`GAP_EXPIRED` 超时、补齐已提交水位及以下 `GAP_EXPIRED` 槽位的迟到事件、重复重放以及同序号冲突 `idempotency_key` 或冲突摘要注入（`ERR_IDEMPOTENCY_PAYLOAD_CONFLICT`）下，`committed_source_seq`、上下文版本权威序列与 `Applied` 在并发更新下均不得回退（`I-16`、`I-17`）；每个已接受事件均须重排/补偿或持久化旁路，零静默丢弃。
2. **`GATE-SR19-01-02`**：跨源时钟漂移（`±5 min`）对按源全序或 `valid_time` 语义零影响（`I-15`）。
3. **`GATE-SR19-01-03`**：边界裁剪回归同时验证（a）**默认 `DF-03` 模式**（`99`/`100` 条不触发裁剪对比 `101` 条触发裁剪至 `100` 条上限，含覆盖快照已验证时 `< 24h` 突发写入上限裁剪，以及缺失快照时的失败封闭背压）与（b）**HA 扩展下界模式**（`AND` 下界裁剪后保留 `127` 对比 `128` 版本、`OR` 硬上界 `168h` / `64 MiB` 上限，以及缺失快照时失败封闭、保留增量并实施有界准入/背压）。
4. **`GATE-SR19-01-04`**：在 `ForgetFence` 推进后，过期客户端游标 100% 选择 `FALLBACK_FULL_SNAPSHOT(FORGET_FENCE_CROSSED)`，且仅在当前适用 `ForgetFence` 代次确立并对快照内容强制执行后方释放快照内容；当 `authoritative_forget_fence_generation` 为 `UNKNOWN`/`UNAVAILABLE` 时，请求 100% 以 `FORGET_FENCE_AUTHORITY_UNKNOWN` 失败封闭（在当前适用栅栏确立并强制执行前拒绝/延迟释放快照内容）（`I-20`）。
5. **`GATE-SR19-01-05`**：增量字节比 `>= 0.70`（对齐 `DF-03` SSOT `C_bytes(>=0.70)`）与完整性缺口注入确定性地回退至全量快照。
6. **`GATE-SR19-01-06`**：`docs/en/` 与 `docs/zh-CN/` 镜像满足 `I-23` 同一变更集双语覆盖及 `I-24` 语义/稳定标识符/决策状态/源版本一致性，并通过锚点完整性校验（`GOV-DOC-001`/`GOV-DOC-002`）。
