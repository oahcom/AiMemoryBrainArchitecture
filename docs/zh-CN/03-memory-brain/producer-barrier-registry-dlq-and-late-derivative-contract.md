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
        - "Issue #3468 (SR20-01)：生产者屏障注册表、10 态 ProducerWork 尝试围栏、DLQ BARRIER_OPEN 治理与不可变 BarrierReconciliationReceipt 迟到派生对账链中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3468（SR20-01）的规范契约中文镜像；运行时符合性验证仍为 OPEN/Unverified。"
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
    canonical_scope: "权威 ProducerClassRegistryEntry 完备性、10 态 ProducerWork 合法迁移矩阵与尝试围栏、DLQ BARRIER_OPEN 排空与不可变 BarrierReconciliationReceipt 迟到派生链"
    canonical_scope_id: "memory-brain/producer-barrier-registry-dlq-late-derivative"
    canonical_scope_keywords:
      - "producer-barrier"
      - "attempt-fencing"
      - "dlq-purge"
      - "late-derivative"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "03-memory-brain/producer-barrier-registry-dlq-and-late-derivative-contract.md"
    en: "docs/en/03-memory-brain/producer-barrier-registry-dlq-and-late-derivative-contract.md"
    zh-CN: null
  steward: "Owner D（主责：记忆脑与遗忘围栏）、Owner E（记忆编译器）、Owner G（上下文与准入边界）、Owner I（安全与证明）"
---

# 生产者屏障注册表、DLQ 治理与迟到派生对账契约（`SR20-01`）

- 源规范：[根级完整规范文档](../../../03-memory-brain/producer-barrier-registry-dlq-and-late-derivative-contract.md)
- 源文件版本：9f8f689ebcbb1928b0207b80e4976fb03d3a167e
- 英文对应：[Producer Barrier Registry, DLQ Governance, and Late-Derivative Reconciliation Contract](../../en/03-memory-brain/producer-barrier-registry-dlq-and-late-derivative-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3468` / `SR20-01` 的 Stage-1 Pure-Arch 规范契约；零文件冲突补齐 `03-memory-brain/forget-fence-operation-and-publication-gate.md` L54/L71/L105/L125/L159–189 缺口，绝不触碰 `#3254`，消费 `SR19-02` `#3456` 的 `authoritative_forget_fence_generation`，严格绑定既有 `I-16`、`I-20`、`I-22`、`I-23`、`I-24` 与 `GOV-DOC-001`/`GOV-DOC-002`，明确严禁新增 `I-25` 且 0 物理 crate 绑定；Owners A–I 之外不存在第十个 Owner）。
- 跨层纪元隔离：`attempt_id` 严格限定为单条 `ProducerWork` 的执行栅栏令牌，严禁与 `barrier_epoch`、`fencing_epoch`、`authoritative_forget_fence_generation`、`PermissionEpoch` 或 `CanonicalCommitCursor` 混用、转换或数值比较。

## 1. 权威 `ProducerClass` 注册表完备性与失败封闭准入

所有能够产生规范或派生记忆写入的生产者，在准入前必须注册由 Owner I 签章的持久化 `ProducerClassRegistryEntry`：

| 字段 | 类型 / 值域 | 规范约束 | 责任人 |
|---|---|---|---|
| `producer_class_id` | 不透明稳定标识 | 每个生产者类别全局唯一 | Owner D |
| `owner_lane` | 枚举（`Owner A`..`Owner I`） | 绑定经认证的模块责任人 | Owner D / I |
| `registry_epoch` | 单调递增 uint64 | 每次注册表变更递增 | Owner D |
| `status` | `{ACTIVE, DRAINING, RETIRED}` | 仅 `ACTIVE` 准入新任务；`DRAINING` 仅排空在途任务 | Owner D |
| `max_lease_duration_ms` | 正整数 uint64 | 单次租约授予或续租的硬上限 | Owner E / D |
| `heartbeat_timeout_ms` | 正整数 uint64 | 必须满足 `heartbeat_timeout_ms <= max_lease_duration_ms / 3` | Owner E / D |
| `dlq_channel_id` | 不透明通道标识 | 强制持久化 DLQ 绑定，纳入屏障核算 | Owner E |
| `attestation_signature` | 密码学签名 | Owner I 对规范条目摘要的权威签章 | Owner I |

- **失败封闭准入（`Owner G` / 存储边界）**：任何来自未注册、`RETIRED` 或无有效签章生产者类别的写入或发布尝试必须失败封闭拒收（`ERR_UNREGISTERED_OR_RETIRED_PRODUCER`），零可见变更。
- **注册表完备性门禁（`I-20`）**：在 ForgetFence 屏障排空期间，若任一 `ACTIVE` 或 `DRAINING` 生产者类别失联、未返回在途清单或相对屏障快照出现 `registry_epoch` 漂移，屏障必须强制停留在 `BLOCKED_REGISTRY_INCOMPLETE`，严禁闭合。

## 2. 10 态 `ProducerWork` 合法迁移矩阵与租约 Fencing 回收

与 `03-memory-brain/forget-fence-operation-and-publication-gate.md` §4 对齐，每条 `ProducerWork` 遵循确定性 10 态生命周期：`ABSENT`、`REGISTERED`、`QUEUED`、`LEASED`、`RUNNING`、`STAGED`、`DEPENDENCY_REGISTERED`、`PUBLISH_PENDING`、`PUBLISHED`、`TERMINAL`：

| 当前状态 | 允许迁移目标状态 | 守卫与 Fencing 语义 |
|---|---|---|
| `ABSENT` | `REGISTERED` | 有效 `ACTIVE` 注册条目 + 持久化 `RegistrationReceipt`（记录不可变 `work_created_at_utc`） |
| `REGISTERED` | `QUEUED`、`TERMINAL` | 入队等待执行，或围栏后立即抑制并留存未发布证明 |
| `QUEUED` | `LEASED`、`TERMINAL` | 获取租约时严格单调递增 `attempt_id`；或走自动围栏清理（`PURGED_WITH_PROOF`） |
| `LEASED` | `RUNNING`、`QUEUED`、`TERMINAL` | 有效租约且 `now_utc <= work_created_at_utc + max_total_work_ttl_ms`；过期/失败退回 `QUEUED` 或转入 DLQ（保持 `BARRIER_OPEN`） |
| `RUNNING` | `STAGED`、`QUEUED`、`TERMINAL` | 私有产物暂存，或超时/失败重试及 DLQ 托管，或围栏清理 |
| `STAGED` | `DEPENDENCY_REGISTERED`、`QUEUED`、`TERMINAL` | 发布门禁前完成全部依赖谱系持久化登记 |
| `DEPENDENCY_REGISTERED` | `PUBLISH_PENDING`、`QUEUED`、`TERMINAL` | 就绪进入三要素原子发布门禁，或围栏隔离/清理 |
| `PUBLISH_PENDING` | `PUBLISHED`、`QUEUED`、`TERMINAL` | 仅当全部 3 项原子 Fencing 谓词成立时提交 `PUBLISHED`，否则失败封闭 |
| `PUBLISHED` | `TERMINAL` | 持久化可见性回执落盘并完成屏障核算 |
| `TERMINAL` | *（无）* | 严格吸收态，禁止任何形式再激活 |

- **单调 `attempt_id`、不可变 `work_created_at_utc` 与总存活封顶（`I-22`）**：`work_created_at_utc`（毫秒精度 UTC 时间戳）由 Owner D 在首次 `ABSENT -> REGISTERED` 准入时生成一次，持久化落盘于 `ProducerWork` 台账记录与 `RegistrationReceipt`，并不可变地绑定至逻辑 `ProducerWorkItemId`，跨所有重试、续租、DLQ 托管与 Redrive 保持不变（严禁由后续 attempt 重新赋值）。每次进入 `LEASED` 必须单调递增该 `ProducerWork` 的 `attempt_id`；续租单次最多延长 `max_lease_duration_ms`，且绝不得重置 `work_created_at_utc` 或总存活硬上限 `now_utc <= work_created_at_utc + max_total_work_ttl_ms`。
- **非法迁移拒收**：任何未列明的跨态跳变、非法逆向回退或 `TERMINAL` 再激活一律 100% 失败封闭拒绝（`ERR_ILLEGAL_WORK_TRANSITION` / `ERR_TERMINAL_REACTIVATION_FORBIDDEN`）。
- **三要素原子发布门禁（`PUBLISH_PENDING -> PUBLISHED`）**：仅当 `attempt_id == current_attempt_id` ∧ `now_utc <= lease_expires_at_utc` ∧ `fence_generation_seen >= authoritative_forget_fence_generation` 在同一线性化边界原子成立时方可提交；违例一律中止并返回 `ERR_STALE_ATTEMPT_FENCED`，零字节可见污染（`I-16`、`I-20`）。

## 3. DLQ 强制保持 `BARRIER_OPEN` 与双路径排空

进入死信队列的任务携带正交于 10 态主生命周期的 `dlq_status ∈ {NONE, ENQUEUED_DLQ, REDRIVING, PURGED_WITH_PROOF}`：
- **强制 `BARRIER_OPEN` 不变量**：任何 `dlq_status ∈ {ENQUEUED_DLQ, REDRIVING}` 严禁迁入 `TERMINAL`，必须强制维持 `BARRIER_OPEN`，杜绝幽灵发布（Ghost Publication）。
- **仅两条合法退出路径**：
  1. **Auto-Fence Purge（`I-20`）**：当 `fence_generation_seen < authoritative_forget_fence_generation` 或命中遗忘范围时，自动清理器销毁载荷并留存可验证摘要证明（`PURGED_WITH_PROOF`），幂等归零后允许 `ProducerWork -> TERMINAL`。
  2. **受控限速 Redrive**：受控重驱（`REDRIVING`）将任务重新入队至 `QUEUED -> LEASED`，强制分配严格递增的新 `attempt_id`、刷新 `fence_generation_seen` 并完整重过 §2 三要素原子发布门禁。

## 4. 不可变 6 态 `BarrierReconciliationReceipt` 哈希链与 `LATE_DERIVATIVE` 单调重开

与 `03-memory-brain/forget-fence-operation-and-publication-gate.md` §3.9 对齐，`BarrierReconciliationReceipt` 定义 6 态 `reconciliation_status`（`DRAINED`、`OPEN_WORK`、`OPEN_DEPENDENCY`、`REGISTRY_GAP`、`LATE_DERIVATIVE`、`UNKNOWN`），并绑定 `barrier_effective_state ∈ {BARRIER_OPEN, BLOCKED_REGISTRY_INCOMPLETE, BARRIER_DRAINED, BARRIER_REOPENED, BARRIER_CLOSED_REVERIFIED}`：
- **仅追加不可变性（`I-16`）**：历史 `receipt_version = k`（含 `DRAINED`）严禁原地覆写、篡改或降级。
- **单调重开哈希链（`k -> k + 1 -> k + 2`）**：屏障闭合后若发现 `LATE_DERIVATIVE` 迟到派生，Owner D 必须原子追加 `receipt_version = k + 1`（`prev_receipt_hash = hash(receipt_k)`，`reconciliation_status = LATE_DERIVATIVE`，`barrier_effective_state = BARRIER_REOPENED`），单调推进 `authoritative_forget_fence_generation` 并触发补偿清理；仅当全部 `ACTIVE`/`DRAINING` 生产者类与 DLQ 通道复验归零后，方可追加 `k + 2`（`DRAINED` / `BARRIER_CLOSED_REVERIFIED`）重新闭合。

## 5. 可证伪验收门禁（`GATE-SR20-01-01`..`06`）

- **`GATE-SR20-01-01`**：任一 `ACTIVE`/`DRAINING` 类失联或注册表世代漂移，或未注册/`RETIRED` 影子生产者写入时，100% 停留在 `BLOCKED_REGISTRY_INCOMPLETE` 且 Owner G 存储门禁硬拒绝。
- **`GATE-SR20-01-02`**：租约过期、旧 Worker 携 `attempt_id = N < current_attempt_id` 或 `fence_generation_seen < authoritative_forget_fence_generation` 迟到提交时，100% 返回 `ERR_STALE_ATTEMPT_FENCED`，零字节污染。
- **`GATE-SR20-01-03`**：10 态 `ProducerWork` 非法跨态/逆向跳变及 `TERMINAL` 再激活 100% 拒绝；续租不得突破 `max_total_work_ttl_ms`（`I-22`），且 `heartbeat_timeout_ms > max_lease_duration_ms / 3` 注册校验 100% 失败。
- **`GATE-SR20-01-04`**：DLQ 存在未清理的 `ENQUEUED_DLQ`/`REDRIVING` 条目时 100% 阻断 `DRAINED`（维持 `BARRIER_OPEN`）；命中遗忘后 Auto-Fence Purge（`PURGED_WITH_PROOF -> TERMINAL`）幂等归零，Redrive 强制新 `attempt_id` 重过三要素门禁。
- **`GATE-SR20-01-05`**：闭合后注入 `LATE_DERIVATIVE` 100% 保留历史 `receipt_version = k` 原文不变，追加 `k + 1`（`LATE_DERIVATIVE` / `BARRIER_REOPENED`）并推进 `authoritative_forget_fence_generation`，复验后追加 `k + 2` 重新闭合。
- **`GATE-SR20-01-06`**：纯架构红线（零 `crates/**`/代码/CI 脚本改动、零 `I-25` 引用）与 `docs/{en,zh-CN}/` 双语 1:1 对齐（`I-23`/`I-24`、`GOV-DOC-001`/`GOV-DOC-002`）100% 通过。
