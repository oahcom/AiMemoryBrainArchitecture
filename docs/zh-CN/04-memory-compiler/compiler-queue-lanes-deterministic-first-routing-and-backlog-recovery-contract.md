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
    source: "04-memory-compiler/compiler-queue-lanes-deterministic-first-routing-and-backlog-recovery-contract.md"
    en: "docs/en/04-memory-compiler/compiler-queue-lanes-deterministic-first-routing-and-backlog-recovery-contract.md"
    zh-CN: null
---

- 源规范：[04-memory-compiler/compiler-queue-lanes-deterministic-first-routing-and-backlog-recovery-contract.md](../../../04-memory-compiler/compiler-queue-lanes-deterministic-first-routing-and-backlog-recovery-contract.md)
- 源版本：4c746b194f3bc77406471042cb535953aabf8cee

# 记忆编译器队列车道、确定性优先分级路由（12–16 GB VRAM）与阶段日志积压恢复契约（CM15-03）

## 1. 范围、责任方、不变量与无重叠边界
- **范围**：收口 `#3419`（`CM15-03`），补齐 `04-memory-compiler/compiler-overview.md` 三项运行态契约：4 车道优先级调度与背压、12–16 GB VRAM 下的 Tier 0 确定性优先 -> Tier 1a/1b 路由，以及具备双点合规复检的幂等阶段日志（Stage Journal）恢复；与 `CM13`（`#3342`）、`SR17`（`#3414`）零重叠。
- **责任方**：主责 `Owner E`（Memory Compiler）；协同会签 `Owner D`（Governance，`ForgetFence` 复检）及 `Owner A`（Runtime Architecture，12–16 GB 资源基线）。
- **不变量**：强制满足 `I-05`、`I-12`、`I-13`、`I-16`、`I-20`、`I-22` 及 `I-23`/`I-24`。向 `04-memory-compiler/compiler-overview.md` 补充反链指针延后至重叠 Open PR 合入后的阶段二执行。

## 2. `CompilerQueueLaneContract`（4 车道配额、背压与安全合并）
- **4 条隔离车道与配额**：
  - `CRITICAL_OUTCOME`：保底 `>= 40%`（合并与静默丢弃均严禁（FORBIDDEN））。
  - `INTERACTIVE_EVENT`：保底 `>= 35%`（严禁（FORBIDDEN）合并）。
  - `BULK_IMPORT`：上限 `<= 30%`（过载优先退避）。
  - `REPLACEABLE_TELEMETRY`：上限 `<= 15%`（唯一允许合并车道）。
- **`Accepted` 前后持久性分界**：
  - `Accepted` 之前：队列满载必须（MUST）返回可重试拒绝（`RETRYABLE_DEPENDENCY_UNAVAILABLE` + `retry_after_ms`），严禁（FORBIDDEN）静默吞没。
  - `Accepted` 之后：进入持久非丢弃承诺（durable non-drop），过载仅允许降级为 `DEFERRED` 并落盘至 Stage Journal。
- **统一分母、空闲借用与饱和规则**：配额在滑动 `scheduling_window_ms [TO_VALIDATE]` 内共享 `effective_worker_slot_capacity`（`CRITICAL_OUTCOME` `40%` + `INTERACTIVE_EVENT` `35%` = `75%` 保底，留 `25%` 弹性余量；`BULK_IMPORT <= 30%` 与 `REPLACEABLE_TELEMETRY <= 15%` 为硬上限）。空闲保底槽位仅可通过可抢占槽位借予低优先级车道；四车道全饱和时，`Accepted` 前新入队必须（MUST）返回 `RETRYABLE_DEPENDENCY_UNAVAILABLE` + `retry_after_ms`，`Accepted` 后低优先级任务必须（MUST）转入 `DEFERRED`。
- **唯一合法合并条件（`I-05`）**：仅当 `lane == REPLACEABLE_TELEMETRY && coalesceable == true && coalesce_key != null` 时允许同键合并，且合并产物必须（MUST）保留全部 `superseded_event_ids[]`。

## 3. `DeterministicFirstModelRoutingContract`（Tier 0 -> Tier 1a/1b 与 12–16 GB VRAM 红线）
- **Tier 0（强制零 LLM 前置门，`I-12`）**：执行 `DATA_ONLY` 内容消毒与确定性规则/Schema 提取并输出 `det_confidence in [0.0, 1.0]`；仅当 `det_confidence < tau_det [TO_VALIDATE]` 时才允许升级至 Tier 1。
- **Tier 1 分级路由与本地显存红线（`I-22`）**：
  - Tier 1a（轻量 3B 量化模型，如 Q4_K_M 约 2.60 GiB / Q6_K 约 3.47 GiB）承担常规提取；Tier 1b（8B Q4_K_M 约 4.92 GiB）仅在 `tier1a_confidence < tau_1a [TO_VALIDATE]`、`schema_validation_failed` 或 `ambiguous_entity_conflict` 时触发。
  - **显存硬红线**：始终保留 `>= 2.0–2.5 GiB` 安全余量（headroom），满足 `vram_free_after_weights_and_headroom >= max_parallel_slots * per_slot_kv_cache_budget`，且 `max_parallel_slots <= 2`（12 GB VRAM）或 `<= 4`（16 GB VRAM 配合 KV cache 量化）；过载时严禁强杀或静默丢弃，统一转入 `DEFERRED` 并落盘 Stage Journal。

## 4. `StageJournalBacklogRecoveryContract`（幂等恢复与双点合规复检）
- **原子 Stage Journal 与代际防线（`I-16`）**：持久化 `{ work_item_id, stage_name, journal_state, attempt_no, lease_generation, input_digest, stage_output_ref, next_stage_intent, idempotency_key, forget_fence_generation, permission_epoch, deferred_reason }`，其中 `durable stage result + next_stage_intent` 必须（MUST）原子提交。Journal 状态机：`QUEUED -> IN_PROGRESS -> STAGE_COMMITTED / DEFERRED -> COMPLETED | DLQ | FORGET_FENCE_BLOCKED | STALE_PERMISSION_EPOCH`。过期 `lease_generation` 写入必须（MUST）被拒绝；同 `idempotency_key` 不同 `input_digest` 必须（MUST）以 `IDEMPOTENCY_CONFLICT` 失败封闭；Commit 成功响应丢失时必须（MUST）幂等重放已提交 `stage_output_ref`；超过 `max_retry_attempts [TO_VALIDATE]` 必须（MUST）隔离至 `DLQ`。
- **强制同步双点复检与错误优先级**：在 **进入 Tier 1 推理前** 与 **写入最终 Commit 前**，必须（MUST）同步绑定并复检 `forget_fence_generation`（Owner D，`I-20`）与 `permission_epoch`（Owner I，`I-13`）。最终 Commit 必须（MUST）原子校验两代际均未漂移；权威服务超时或 `UNKNOWN` 必须（MUST）失败封闭（`AUTHORITY_UNAVAILABLE_FAIL_CLOSED`，零写入），双失败优先级为 `FORGET_FENCE_BLOCKED` > `STALE_PERMISSION_EPOCH` > `AUTHORITY_UNAVAILABLE_FAIL_CLOSED`。

## 5. 可证伪验收门禁（`GATE-CM-CMP-01..06`）
| 门禁编号 | 验证目标 | 通过判据 |
| --- | --- | --- |
| `GATE-CM-CMP-01` | 4 车道配额与 `Accepted` 分界 | `CRITICAL_OUTCOME >= 40%`、`INTERACTIVE_EVENT >= 35%`、`BULK_IMPORT <= 30%`、`REPLACEABLE_TELEMETRY <= 15%` 且前后背压语义完备。 |
| `GATE-CM-CMP-02` | 合并护栏（`I-05`） | 严格限定于 `REPLACEABLE_TELEMETRY` 且 `coalesceable == true && coalesce_key != null`，完整保留 `superseded_event_ids[]`。 |
| `GATE-CM-CMP-03` | Tier 0 强制前置门（`I-12`） | `DATA_ONLY` 消毒先于任何 LLM 调用，`det_confidence < tau_det` 为升级 Tier 1 唯一触发条件。 |
| `GATE-CM-CMP-04` | 12–16 GB VRAM 包络（`I-22`） | 声明 `>= 2.0–2.5 GiB` headroom、`max_parallel_slots <= 2/4`、过载转 `DEFERRED` 及硬件/量化基线。 |
| `GATE-CM-CMP-05` | 双点恢复复检（`I-13`/`I-20`） | Tier 1 推理前与 Commit 前均强制同步复检 `ForgetFence` 与 `PermissionEpoch`。 |
| `GATE-CM-CMP-06` | 双语一致性（`I-23`/`I-24`） | `docs/en/` 与 `docs/zh-CN/` 语义与标识符 `100%` 对齐。 |
