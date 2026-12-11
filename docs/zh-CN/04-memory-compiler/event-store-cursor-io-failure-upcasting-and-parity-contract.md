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
    source: "04-memory-compiler/event-store-cursor-io-failure-upcasting-and-parity-contract.md"
    en: "docs/en/04-memory-compiler/event-store-cursor-io-failure-upcasting-and-parity-contract.md"
    zh-CN: null
---

- 源规范：[04-memory-compiler/event-store-cursor-io-failure-upcasting-and-parity-contract.md](../../../04-memory-compiler/event-store-cursor-io-failure-upcasting-and-parity-contract.md)
- 源版本：4723bfca95e4248d8ac460059c313b056535b244

# Event Store 五元组 `CanonicalCommitCursor`、`STORAGE_IO_FAILURE`、Schema Upcasting 与双语一致性契约（SR11-03）

## 1. 范围、权威边界与阶段二跟进
- **范围**：作为 `Draft` / `Non-Canonical` 增量补充契约（`supersedes: []`）收口 `#3274`（`SR11-03`），在不原地篡改或取代 `04-memory-compiler/phase-1-event-store-contract.md`（§2.2、§5、§6）的前提下补齐五项契约缺口：五元组提交游标移交、增量 `STORAGE_IO_FAILURE` 状态机转换、具备失败封闭不兼容处理的版本化只读 Schema Upcasting、Outbox 遗忘防复活护栏、晚到环境事件区分，以及双语镜像一致性规则。
- **不变量与阶段二边界**：强制满足 `I-01`、`I-05`、`I-15`、`I-16`、`I-20` 及 `I-23`/`I-24`。本契约基于当前 `release/2026-12-10` 基线（`04-memory-compiler/phase-1-event-store-contract.md`）交付；对 `phase-1-event-store-contract.md` 的直接回写、对 `docs/{en,zh-CN}/04-memory-compiler/phase-1-event-store-contract.md` 的全量 151 行同步（超出单 PR `+460` 净行红线）及冗余 `*-zh-CN.md` 清理明确划归阶段二跟进 PR 执行。

## 2. 五元组 `CanonicalCommitCursor` 移交
- Event Store 向 `05-memory-runtime` 移交的水位 MUST 采用完整五元组 `CanonicalCommitCursor = (authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)`，与 `03-memory-brain/commit-cursor-semantics.md` 严格对齐。
- **与 `phase-1-event-store-contract.md` §5 兼容扩展**：保留 Phase-1 单分区单调 `commit_watermark` 并严格映射为 `CanonicalCommitCursor` 内的 `sequence` 分量（属于增量兼容补充而非取代）；在运行时移交边界发送不含五元组封装的裸标量 `commit_watermark` 属于严禁（FORBIDDEN）行为；跨分区游标比较 MUST 确定性返回 `CROSS_PARTITION_CURSOR_NOT_COMPARABLE`。

## 3. `STORAGE_IO_FAILURE` 转换、失败封闭 Upcasting 与 Outbox/晚到事件护栏
- **增量追加失败状态机（与 `phase-1-event-store-contract.md` §2.2 兼容扩展）**：在不改动既有 §2.2 转换的前提下，增量登记持久化存储 I/O 错误转换 `DEDUP_CHECKED -> APPEND_FAILED`（`STORAGE_IO_FAILURE`），与既有 `RECEIVED -> APPEND_FAILED`（`STORAGE_BUSY_RETRYABLE`）并列；两条路径均 MUST 原子回滚且 `0` 回执、`0` 游标推进。
- **模式版本签名与纯函数失败封闭 Upcasting**：在 §1 不可变提交证明元组中追加 `schema_version`（不改变幂等键派生）；模式演进 MUST 在读取/重放期通过纯函数只读 **Upcaster 链** 完成，严禁（FORBIDDEN）原地篡改已持久化历史事件。Upcasting 不兼容边界 MUST 失败封闭且零部分投影写入、零游标推进：
  - 未知或不支持的 `schema_version` MUST 失败封闭并返回 `ERR_UPCAST_UNSUPPORTED_SCHEMA_VERSION`。
  - 缺失 Upcaster 步骤或连续版本链断裂/不完整 MUST 失败封闭并返回 `ERR_UPCAST_CHAIN_INCOMPLETE`。
  - Upcaster 执行异常、非确定性输出或升版后 Schema 校验失败 MUST 失败封闭并返回 `ERR_UPCAST_EXECUTION_FAILED`。
- **启动期 Outbox 遗忘护栏（`I-20`）**：对齐 `FORGOTTEN_TOMBSTONE` 最高优先级，启动期 Outbox 回填 MUST 强制施加 `NOT forgotten AND state == Pending` 过滤，杜绝已遗忘历史事件复活。
- **已剪枝幂等重放 vs 全新晚到环境事件（`I-15`）**：
  - 命中已剪枝 `(producer_actor_ref, idempotency_key)` 幂等键的重放 MUST 拒绝并返回 `IDEMPOTENCY_WINDOW_EXPIRED`。
  - 全新晚到环境事件（无历史幂等键且具备有效新鲜证明） MUST 接收，并依据 `event_time` 与 `recorded_time` 显式标记陈旧度（对齐 `01-system-architecture/data-flows.md`）。

## 4. 双语镜像一致性闭环（`I-23`/`I-24`）
- 在基于 `release/2026-12-10` 的阶段二中，MUST 清理冗余副本 `docs/en/04-memory-compiler/phase-1-event-store-contract-zh-CN.md` 与 `docs/zh-CN/04-memory-compiler/phase-1-event-store-contract-zh-CN.md`。
- `docs/{en,zh-CN}/04-memory-compiler/phase-1-event-store-contract.md` MUST 与根目录（`151+` 行）保持行数比 `>= 0.85`，并统一状态为 `Draft`（消除错误标注的 `Status: DECIDED semantics`）。

## 5. 可证伪 CI 验证门禁
| 门禁编号 | 验证场景 | 通过判据 |
| --- | --- | --- |
| `CI-SR11-03-CURSOR-5TUPLE` | Event Store -> Runtime 游标移交与跨分区比较 | 强制携带完整五元组 `CanonicalCommitCursor` 并将 `commit_watermark` 映射至 `sequence`，跨分区比较返回 `CROSS_PARTITION_CURSOR_NOT_COMPARABLE`。 |
| `CI-SR11-03-UPCAST-FAIL-CLOSED` | 未知 `schema_version`、链条缺失或 Upcaster 执行失败 | 确定性失败封闭并返回 `ERR_UPCAST_UNSUPPORTED_SCHEMA_VERSION`、`ERR_UPCAST_CHAIN_INCOMPLETE` 或 `ERR_UPCAST_EXECUTION_FAILED`；`0` 篡改且 `0` 游标推进。 |
| `CI-SR11-03-OUTBOX-FORGET-GUARD` | 启动恢复注入 `forgotten=true` 历史事件 | Outbox 回填复活记录数为 `0`（严格执行 `NOT forgotten AND state == Pending`）。 |
| `CI-SR11-03-BILINGUAL-PARITY` | `phase-1-event-store-contract` 双语镜像检查 | 中英镜像行数比 `>= 0.85`、状态一致为 `Draft` 且 `0` 处冗余 `*-zh-CN.md` 残留。 |
