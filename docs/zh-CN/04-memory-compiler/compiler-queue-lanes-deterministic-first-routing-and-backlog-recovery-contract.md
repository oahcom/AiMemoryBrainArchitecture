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
- 源版本：5bcd055319c13bc961ebd0ef937cecf435ed6f56

# 记忆编译器队列车道、确定性优先分级路由（12–16 GB VRAM）与阶段日志积压恢复契约（CM15-03）

## 1. 范围、责任方、不变量与无重叠边界
- **范围**：收口 `#3419`（`CM15-03`），补齐 `04-memory-compiler/compiler-overview.md` 三项运行态契约：4 车道优先级调度与背压、12–16 GB VRAM 下的 Tier 0 确定性优先 -> Tier 1a/1b 路由，以及具备双点合规复检的幂等阶段日志（Stage Journal）恢复；与 `CM13`（`#3342`）、`SR17`（`#3414`）零重叠。
- **责任方**：主责 `Owner E`（Memory Compiler）；协同会签 `Owner D`（Governance，`ForgetFence` 复检）及 `Owner A`（Runtime Architecture，12–16 GB 资源基线）。
- **不变量**：强制满足 `I-05`、`I-12`、`I-13`、`I-16`、`I-20`、`I-22` 及 `I-23`/`I-24`。向 `04-memory-compiler/compiler-overview.md` 补充反链指针延后至重叠 Open PR 合入后的阶段二执行。

## 2. `CompilerQueueLaneContract`（4 车道配额、背压与安全合并）
- **4 条隔离车道与无矛盾配额**：
  - `CRITICAL_OUTCOME`：保底 `>= 40%`（合并与静默丢弃均严禁（FORBIDDEN））。
  - `INTERACTIVE_EVENT`：保底 `>= 35%`（严禁（FORBIDDEN）合并）。
  - `BULK_IMPORT`：饱和不可抢占上限 `<= 15%`（空闲借用突发上限 `<= 30%`，过载优先退避）。
  - `REPLACEABLE_TELEMETRY`：饱和不可抢占上限 `<= 10%`（空闲借用突发上限 `<= 15%`，唯一允许合并车道）。
- **`Accepted` 前后持久性分界**：
  - `Accepted` 之前：队列满载必须（MUST）返回可重试拒绝（`RETRYABLE_DEPENDENCY_UNAVAILABLE` + `retry_after_ms`），严禁（FORBIDDEN）静默吞没。
  - `Accepted` 之后：进入持久非丢弃承诺（durable non-drop），过载 MAY 仅降级为 `DEFERRED` 并落盘至 Stage Journal。
- **统一分母、空闲借用与饱和规则**：配额在滑动 `scheduling_window_ms = 5000`（合法范围 `[1000, 30000]`）内共享 `effective_worker_slot_capacity`；`CRITICAL_OUTCOME`（`40%`）+ `INTERACTIVE_EVENT`（`35%`）= `75%` 保底，留 `25%` 非保留基础容量（高优先级饱和时 `15% + 10% = 25%`），并满足联合硬不变量 `sum(active_lane_allocations) <= 100%`。空闲保底槽位 MAY 仅通过可抢占槽位借予低优先级车道（最高至其 `30%`/`15%` 突发上限）；四车道全饱和时，`Accepted` 前新入队必须（MUST）返回 `RETRYABLE_DEPENDENCY_UNAVAILABLE` + `retry_after_ms`，`Accepted` 后低优先级任务必须（MUST）转入 `DEFERRED`。
- **唯一合法合并条件（`I-05`）**：仅当 `lane == REPLACEABLE_TELEMETRY && coalesceable == true && coalesce_key != null` 时允许同键合并，且合并产物必须（MUST）保留全部 `superseded_event_ids[]`。

## 3. `DeterministicFirstModelRoutingContract`（Tier 0 -> Tier 1a/1b 与 12–16 GB VRAM 红线）
- **Tier 0（强制零 LLM 前置门，`I-12`）**：执行 `DATA_ONLY` 内容消毒与确定性规则/Schema 提取并输出 `det_confidence in [0.0, 1.0]`；仅当 `det_confidence < tau_det`（`tau_det = 0.85`，合法范围 `[0.70, 0.95]`）时才允许升级至 Tier 1。
- **Tier 1 分级路由、KV-Cache 基线与缺失配置失败封闭（`I-22`）**：
  - Tier 1a（`3B` `Q4_K_M` 约 `2.60 GiB` 权重，`4096` 上下文下 `per_slot_kv_cache_budget = 0.50 GiB`）承担常规提取；Tier 1b（`8B` `Q4_K_M` 约 `4.92 GiB` 权重，`4096` 上下文下 `per_slot_kv_cache_budget = 0.80 GiB`）仅在 `tier1a_confidence < tau_1a`（`tau_1a = 0.78`，合法范围 `[0.65, 0.90]`）、`schema_validation_failed` 或 `ambiguous_entity_conflict` 时触发。
  - **显存硬红线与配置失败封闭护栏**：始终保留 `reserved_headroom >= 2.0 GiB`（12 GB VRAM）或 `>= 2.5 GiB`（16 GB VRAM 配合 `Q8_0` KV-cache 量化），满足 `vram_free_after_weights_and_headroom >= max_parallel_slots * per_slot_kv_cache_budget` 且 `max_parallel_slots <= 2`（12 GB VRAM）或 `<= 4`（16 GB VRAM）；过载时严禁强杀或静默丢弃，统一转入 `DEFERRED` 并落盘 Stage Journal。若 `scheduling_window_ms`、`tau_det`、`tau_1a`、`max_retry_attempts` 或 `per_slot_kv_cache_budget` 任一项缺失、`null`、`NaN` 或越界，编译器必须（MUST）以 `ERR_COMPILER_CONFIG_INVALID_FAIL_CLOSED` 失败封闭，拒绝 Tier 1 派发与新 `Accepted` 入队且 `0` 静默回退。

## 4. `StageJournalBacklogRecoveryContract`（幂等恢复与双点合规复检）
- **原子 Stage Journal、完整七态状态机与代际防线（`I-16`）**：持久化 `{ work_item_id, stage_name, journal_state, attempt_no, lease_generation, input_digest, stage_output_ref, next_stage_intent, idempotency_key, forget_fence_generation, permission_epoch, deferred_reason }`，其中 `durable stage result + next_stage_intent` MUST 原子提交。与 `04-memory-compiler/compiler-state-and-producer-admission.md`（§2/§3 及 Phase 3.5 §B–§C）严格对齐，完整状态机包含 5 个非终态（`QUEUED`、`IN_PROGRESS`、`DEFERRED`、`RETRY_QUEUED`、`DLQ_PARKED`）与 2 个终态（`STAGE_COMMITTED`、`SUPPRESSED_QUARANTINED`），合法迁移为 `QUEUED -> IN_PROGRESS`、`IN_PROGRESS -> STAGE_COMMITTED | DEFERRED | RETRY_QUEUED | DLQ_PARKED | SUPPRESSED_QUARANTINED`、`DEFERRED -> QUEUED`、`DLQ_PARKED -> RETRY_QUEUED` 与 `RETRY_QUEUED -> IN_PROGRESS`：
  - **`DEFERRED` 与 `RETRY_QUEUED` 恢复路径**：`DEFERRED -> QUEUED -> IN_PROGRESS` 与 `IN_PROGRESS -> RETRY_QUEUED -> IN_PROGRESS`（当 `attempt_no < max_retry_attempts = 3`，合法范围 `[1, 5]`；非终态，Owner D 生产者登记保持开放）MUST 保留原 `work_item_id`，重新分配新 `AttemptId`（递增 `attempt_no`）与 `LeaseId`（递增 `lease_generation`），原子回滚部分产物，并在进入 `IN_PROGRESS` 前同步复检 `ForgetFence` 与 `PermissionEpoch`。
  - **`DLQ_PARKED` 与授权重放**：达到 `attempt_no >= max_retry_attempts`（`3`）或不可重试执行失败 MUST 转入非终态 `DLQ_PARKED`（映射至 `DeadLettered` / `FAILED_PARKED`；D 栅栏保持开放）。授权重放执行 `DLQ_PARKED -> RETRY_QUEUED`（映射至 `Retry -> Queued`），保留 `work_item_id`，按 `(ProducerWorkItemId, digest)` 解析既有 D 登记回执，分配新 `AttemptId` + `LeaseId`，并在派发前复检 `ForgetFence` 与 `PermissionEpoch`。
  - **`SUPPRESSED_QUARANTINED` 与 Owner D 终态接受**：`FORGET_FENCE_BLOCKED` 与 `STALE_PERMISSION_EPOCH` 均将记录转入终态 `SUPPRESSED_QUARANTINED`（映射至 `Suppressed` / `SUPPRESSED_NO_PUBLICATION`），将暂存产物隔离为不可见并禁用后续发布。关闭 D 栅栏（`Terminal`）MUST 提交持久化不可再发布证明（含 `work_item_id`、登记回执、`SUPPRESSED_NO_PUBLICATION`、全部 `AttemptId`、产物清单摘要、观测到的栅栏/权限引用及证据摘要）并获得 Owner D 终态接受；E MUST NOT 仅凭本地日志状态关闭 D 栅栏条目。
  - **终态不可变、回滚与幂等**：任何从 `STAGE_COMMITTED` 或 `SUPPRESSED_QUARANTINED` 迁出（或绕过 `ForgetFence`/`PermissionEpoch` 复检）的迁移均属严禁（FORBIDDEN，`ERR_STAGE_JOURNAL_ILLEGAL_TRANSITION`）。所有失败/延后/抑制迁移均 MUST 原子回滚部分写入（`0` 未提交 `stage_output_ref`、`0` `next_stage_intent` 推进）；过期 `lease_generation` 写入 MUST 被拒绝；同 `idempotency_key` 不同 `input_digest` MUST 以 `IDEMPOTENCY_CONFLICT` 失败封闭；已处于 `STAGE_COMMITTED` 且 `input_digest` 一致的重复 `(work_item_id, stage_name, idempotency_key)` 请求 MUST 幂等重放已提交 `stage_output_ref`。
- **强制同步双点复检与错误优先级**：在 **进入 Tier 1 推理前** 与 **写入最终 Commit 前**，必须（MUST）同步绑定并复检 `forget_fence_generation`（Owner D，`I-20`）与 `permission_epoch`（Owner I，`I-13`）。最终 Commit 必须（MUST）原子校验两代际均未漂移；权威服务超时或 `UNKNOWN` 必须（MUST）失败封闭（`AUTHORITY_UNAVAILABLE_FAIL_CLOSED`，零写入），双失败优先级为 `FORGET_FENCE_BLOCKED` > `STALE_PERMISSION_EPOCH` > `AUTHORITY_UNAVAILABLE_FAIL_CLOSED`。

## 5. 可证伪验收门禁（`GATE-CM-CMP-01..06`）
| 门禁编号 | 验证目标 | 通过判据 |
| --- | --- | --- |
| `GATE-CM-CMP-01` | 4 车道配额与 `Accepted` 分界 | `CRITICAL_OUTCOME >= 40%`、`INTERACTIVE_EVENT >= 35%`、`BULK_IMPORT <= 15%`（突发 `30%`）、`REPLACEABLE_TELEMETRY <= 10%`（突发 `15%`），`scheduling_window_ms = 5000` 内 `sum(allocations) <= 100%` 且前后背压语义完备。 |
| `GATE-CM-CMP-02` | 合并护栏（`I-05`） | 严格限定于 `REPLACEABLE_TELEMETRY` 且 `coalesceable == true && coalesce_key != null`，完整保留 `superseded_event_ids[]`。 |
| `GATE-CM-CMP-03` | Tier 0 前置门与配置护栏（`I-12`） | `DATA_ONLY` 消毒先于任何 LLM 调用，`tau_det = 0.85` / `tau_1a = 0.78`，配置缺失或非法触发 `ERR_COMPILER_CONFIG_INVALID_FAIL_CLOSED`。 |
| `GATE-CM-CMP-04` | 12–16 GB VRAM 包络（`I-22`） | 声明 `>= 2.0/2.5 GiB` headroom、`per_slot_kv_cache_budget`（`0.50`/`0.80 GiB`）、`max_parallel_slots <= 2/4` 及过载转 `DEFERRED`。 |
| `GATE-CM-CMP-05` | 完整七态状态机与双点恢复（`I-13`/`I-20`） | 强制七态状态机、`max_retry_attempts = 3`、`ERR_STAGE_JOURNAL_ILLEGAL_TRANSITION`、原子回滚、新 Attempt/Lease 及同步 `ForgetFence`/`PermissionEpoch` 复检。 |
| `GATE-CM-CMP-06` | 双语一致性（`I-23`/`I-24`） | `docs/en/` 与 `docs/zh-CN/` 语义与标识符 `100%` 对齐。 |
