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
  steward: "Owner A (Primary: System Architecture / Release Governance), Owner D, Owner E, Owner G"
---
- 源规范：[`01-system-architecture/event-ordering-out-of-order-and-delta-retention-contract.md`](../../../01-system-architecture/event-ordering-out-of-order-and-delta-retention-contract.md)
- 源版本：01ec0bb90591590bca12d68d357d1cbab4d27786

# 按源事件全序、乱序观测与增量/快照保留契约（`SR19-01` / `DF-01`、`DF-03`）

> **状态**：`Under-Review` / `Unverified`（Issue `#3455` / `SR19-01` 的 `Non-Canonical` 纯架构第一阶段规范契约）
> **权威与边界**：收口 `01-system-architecture/data-flows.md` 中的 `DF-01`、`DF-03` 及增量保留 `OPEN` 项（第二阶段回链延后以保持零文件碰撞），对齐 `SR19-02`（`authoritative_forget_fence_generation`）与 `SR18-01`（`DF-02`）。严格绑定规范不变量 `I-09`、`I-15`、`I-16`、`I-20`、`I-22` 与 `GOV-DOC-001`/`GOV-DOC-002`；**不**引入 `I-25`。

## 1. 按源全序与三时间戳分离（`I-15`）

- **全序键**：每个权威源流仅由 `(source_stream_key, source_seq, idempotency_key)` 决定全序，与 `event_time`、`observed_time` 及 `valid_time` 严格解耦，从而使跨源时钟偏移无法扰动提交顺序或时间有效性语义。
- **乱序与序列缺口恢复状态机**：
  - **`IN_ORDER`**：当 `source_seq == committed_source_seq + 1` 时，立即单调推进 `committed_source_seq` 水位。
  - **`GAP_WAIT` / `BOUNDED_LATE_REORDER`**：当 `source_seq > committed_source_seq + 1` 时，进入 `GAP_WAIT` 在 `allowed_lateness_ms [TO_VALIDATE]` 窗口内缓冲乱序事件而不越过缺口推进 `committed_source_seq`，待缺口闭合后重排序并发出确定性补偿编译事件。
  - **`EXCESSIVELY_LATE_SIDE_PATH` 与幂等重放**：超过 `allowed_lateness_ms [TO_VALIDATE]` 的事件 MUST 持久化至隔离旁路审计流以触发异步重算；MUST NEVER 静默丢弃，且 MUST NEVER 回退 `committed_source_seq` 或 `Applied` 游标（`I-16`）。具有相同 `payload_digest` 的重复 `(source_stream_key, source_seq, idempotency_key)` 重放 MUST 作为幂等空操作执行，而 `payload_digest` 不同时 MUST 失败封闭并返回 `ERR_IDEMPOTENCY_PAYLOAD_CONFLICT`。

## 2. 双下界 + 硬上界增量保留

- **强制全量快照前置条件**：除非已存在覆盖被淘汰范围的已验证可读全量快照，否则 FORBIDDEN 淘汰或压缩任何增量范围（`ERR_DELTA_EVICTION_NO_VERIFIED_SNAPSHOT` 失败封闭）。
- **保留下界（`AND` 逻辑）**：仅当已验证快照前置条件成立 **且** **同时**满足以下两个条件时，方允许压缩/裁剪上下文编译器增量历史：`age >= min_delta_retention_hours`（默认 `24h [TO_VALIDATE]`；生产 HA `72h [TO_VALIDATE]`）**且** `retained_versions >= min_delta_versions`（`min_delta_versions >= 128 [TO_VALIDATE]`）。
- **保留硬上界（`OR` 逻辑）**：为防止无界磁盘耗尽，每当**任一**条件成立时 MUST 触发强制裁剪：`age >= max_delta_retention_hours`（`168h [TO_VALIDATE]`）**或** `delta_chain_bytes >= max_delta_chain_bytes [TO_VALIDATE]`。

## 3. 确定性 `FALLBACK_FULL_SNAPSHOT` 优先级矩阵

| 优先级 | 触发码 | 规范规则 |
|---|---|---|
| 1（最高） | `FORGET_FENCE_CROSSED` | 每当 `client_forget_fence_generation < authoritative_forget_fence_generation`（或 `authoritative_forget_fence_generation` 为 `UNKNOWN`/`UNAVAILABLE` -> `FORGET_FENCE_AUTHORITY_UNKNOWN`）时，MUST 无条件强制全量快照，覆盖增量保留窗口（`I-20`） |
| 2 | `DELTA_HISTORY_EVICTED` | 请求的客户端游标早于最旧保留增量版本 |
| 3 | `DELTA_BYTE_RATIO_EXCEEDED` | 累计增量链大小 / 全量快照大小超过 `0.75 [TO_VALIDATE]` |
| 4 | `DELTA_CHAIN_INTEGRITY_GAP` | 沿增量链检测到序列缺口或校验和不匹配 |

## 4. 可证伪验收门禁（`GATE-SR19-01-01`..`06`）

1. **`GATE-SR19-01-01`**：在乱序、重复与冲突摘要事件注入（`ERR_IDEMPOTENCY_PAYLOAD_CONFLICT`）下，`committed_source_seq` 保持严格单调且零静默丢弃。
2. **`GATE-SR19-01-02`**：跨源时钟漂移（`±5 min`）对按源全序或 `valid_time` 语义零影响（`I-15`）。
3. **`GATE-SR19-01-03`**：边界裁剪回归验证 `AND` 下界（`127` 对比 `128 [TO_VALIDATE]` 版本）与 `OR` 硬上界（`168h [TO_VALIDATE]` 上限）。
4. **`GATE-SR19-01-04`**：在 `ForgetFence` 推进（或 `UNKNOWN`/`UNAVAILABLE` 栅栏权威）后，过期客户端游标 100% 返回 `FALLBACK_FULL_SNAPSHOT(FORGET_FENCE_CROSSED)` / `FORGET_FENCE_AUTHORITY_UNKNOWN`。
5. **`GATE-SR19-01-05`**：增量字节比 `> 0.75 [TO_VALIDATE]` 与完整性缺口注入确定性地回退至全量快照。
6. **`GATE-SR19-01-06`**：`docs/en/` 与 `docs/zh-CN/` 镜像通过双语一致性、`[TO_VALIDATE]`（`I-22`）及锚点完整性校验（`GOV-DOC-001`/`GOV-DOC-002`）。
