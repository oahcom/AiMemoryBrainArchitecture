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
        - "14-ai-development/work-items/AID-2027-1055/session-evidence.md"
        - "14-ai-development/work-items/AID-2027-994/session-evidence.md"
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
  steward: "Architecture Governance"
---
# 生产者屏障注册表、DLQ 治理与迟到派生对账契约（`SR20-01`）
- 源规范：[根级完整规范文档](../../../03-memory-brain/producer-barrier-registry-dlq-and-late-derivative-contract.md)
- 源版本：2234c624b9967cc44997f74f65f29cda4f4f5e51
- 英文对应：[Producer Barrier Registry, DLQ Governance, and Late-Derivative Reconciliation Contract](../../en/03-memory-brain/producer-barrier-registry-dlq-and-late-derivative-contract.md)
- 状态：`Under-Review` / `Non-Canonical 镜像` / `Unverified`（面向 Issue `#3468` / `SR20-01` 的 Stage-1 Pure-Arch 规范契约；待 Owner 批准；不宣称运行时实现或 CI 已执行；零文件冲突补齐 `03-memory-brain/forget-fence-operation-and-publication-gate.md` 的生产者屏障、DLQ 与迟到派生缺口，绝不触碰 `#3254`，消费 `SR19-02` `#3456` 的 `authoritative_forget_fence_generation`，严格绑定规范不变量 `I-16`、`I-20`、`I-22`、`I-23`/`I-24` 与 `GOV-DOC-001`/`GOV-DOC-002`，明确**不新增规范不变量**且 **0** 物理 Rust/crate 行号绑定；Owners A–I 之外不存在第十个 Owner）。
- 跨层纪元隔离：`attempt_id` 严格限定为单条 `ProducerWork` 的执行栅栏令牌，严禁与 `barrier_epoch`、`fencing_epoch`、`authoritative_forget_fence_generation`、`PermissionEpoch` 或 `CanonicalCommitCursor` 混用、转换或数值比较。

## 1. 权威 `ProducerClass` 注册表完备性与失败封闭准入
所有能够产生规范或派生记忆写入的生产者，在准入前必须注册由 Owner I 签章的持久化 `ProducerClassRegistryEntry`。
- **注册表条目字段（8 项规范字段）**：`producer_class_id`（不透明稳定 ID，每个生产者类全局唯一；Owner D）；`owner_lane`（枚举 `Owner A`..`Owner I`，绑定至经认证的模块责任人；Owner D / I）；`registry_epoch`（单调递增 uint64，每次注册表变更递增；Owner D）；`status`（`{ACTIVE, DRAINING, RETIRED}`，生命周期状态并映射至下文 §3.1/§4；Owner D）；`max_lease_duration_ms`（正 uint64，单次租约授予或续租的硬上限；Owner E / D）；`heartbeat_timeout_ms`（正 uint64，必须满足 `heartbeat_timeout_ms <= max_lease_duration_ms / 3`；Owner E / D）；`dlq_channel_id`（不透明通道 ID，用于屏障核算的强制持久化 DLQ 绑定；Owner E）；`attestation_signature`（密码学签名，Owner I 对规范条目摘要的认证签章；Owner I）。
- **兼容性映射（`forget-fence-operation-and-publication-gate.md` §3.1/§4）**：`ACTIVE` 与 `ENABLED` 1:1 映射（允许接纳新工作并参与屏障清点）；`DRAINING` 在仍有在途或 DLQ 工作时映射至 `DISABLED` 或 `QUARANTINED`（阻断新准入；存量工作继续留在屏障核算中直至 `Terminal`）；`RETIRED` 在全部在途与 DLQ 条目均进入 `Terminal` 后映射至终态 `DISABLED`（零剩余工作；永久拒绝准入与发布）。
- **失败封闭准入（`Owner G` / 存储边界）**：来自未注册、`RETIRED` 或未签章生产者类的任何写入或发布尝试，必须失败封闭拒绝（`ERR_UNREGISTERED_OR_RETIRED_PRODUCER`），零可见变更。
- **注册表完备性门禁（`I-20`）**：在 ForgetFence 屏障排空期间，若任意 `ACTIVE` 或 `DRAINING` 生产者类未能回报在途清点、失联或与屏障快照发生 `registry_epoch` 漂移，屏障必须保持 `BLOCKED_REGISTRY_INCOMPLETE` 且严禁关闭。

## 2. 规范 10 态 `ProducerWork` 生命周期与执行尝试租约围栏
与 `03-memory-brain/forget-fence-operation-and-publication-gate.md` §4 与 Phase 3.6 §3 对齐，每条 `ProducerWork` 严格保持单一规范 10 态屏障生命周期：`Registered`、`CapturedByBarrier`、`Staged`、`DependencyRegistered`、`PublishEligible`、`Published`、`Suppressed`、`Rejected`、`RetryPending` 与 `Terminal`。执行调度状态（`attempt_execution_status ∈ {QUEUED, LEASED, RUNNING}`）严格作为 `Registered` 或 `RetryPending` 内由 `AttemptId`/`LeaseId` 持有的单次尝试子状态（与 `forget-fence-operation-and-publication-gate.md` §4 L189 对齐），严禁替代或折叠顶层规范 `ProducerWork` 屏障状态；被捕获进入 `CapturedByBarrier` 的围栏前已在途执行仅沿用其既有围栏前 `AttemptId`/`LeaseId` 完成 `CapturedByBarrier -> Staged` 且不得获取新租约/尝试（与 §3.2 L406 对齐）；进入 `Staged`、`DependencyRegistered` 或 `PublishEligible` 后，工作条目仅保留绑定的 `AttemptId`/`LeaseId`（其租约活性在发布门禁处校验），不再持有执行调度子状态。
- **准入、屏障捕获与尝试调度**：`ABSENT -> Registered`（有效 `ACTIVE` 注册表条目 + 持久化 `RegistrationReceipt` 并落盘不可变 `work_created_at_utc`，初始 `attempt_execution_status = QUEUED`）；`Registered -> CapturedByBarrier`（当已提交围栏快照捕获该注册序号时）；`RetryPending -> Registered`（解析同一逻辑 `ProducerWorkItemId` 与血缘，非新准入，且必须先通过当前 ForgetFence 与 Owner I `PermissionEpoch` 执行前授权校验）；`Registered | RetryPending` 通过 `attempt_execution_status: QUEUED -> LEASED -> RUNNING` 获取新的执行租约（必须先通过当前 ForgetFence 与 Owner I `PermissionEpoch` 执行前授权校验，覆盖首次执行、非重放重试与 Redrive 路径——对越过遗忘围栏或未授权/过期 `PermissionEpoch` 的任务失败封闭拒绝执行/重放——同时满足 `now_utc < work_created_at_utc + max_total_work_ttl_ms`、严格递增 `attempt_id = current_attempt_id + 1`，并持久化满足 `now_utc < lease_expires_at_utc <= work_created_at_utc + max_total_work_ttl_ms` 且 `(lease_expires_at_utc - now_utc) <= max_lease_duration_ms` 的有效租约）。`CapturedByBarrier` 严禁获取新的执行租约（`QUEUED -> LEASED -> RUNNING`）或分配新的 `attempt_id`。
- **执行、暂存与依赖迁移**：`Registered -> Staged`（依据 `forget-fence-operation-and-publication-gate.md` §3.2 L405，仅在有效 `RegistrationReceipt`、当前 Owner I `PermissionEpoch` 执行前授权守卫及当前 ForgetFence 校验均失败封闭通过后——覆盖首次执行、重试与 Redrive 路径——方可在有效租约 `attempt_execution_status = RUNNING`、`lease_expires_at_utc > now_utc` 及外层 TTL 上限内暂存私有产物，同时保留下文原子发布门禁语义）；`CapturedByBarrier -> Staged`（依据 `forget-fence-operation-and-publication-gate.md` §3.2，仅允许已运行中的围栏前在途执行在既有活跃租约下完成暂存，严禁签发新租约或分配新 `attempt_id`；该迁移不授予发布权限，且仍严格受下文最终原子发布门禁约束；凡非完成围栏前在途执行或需签发新租约/尝试的 `CapturedByBarrier` 条目，必须沿规范 `CapturedByBarrier -> RetryPending` 边迁移〔使既有尝试/租约失效并重置 `attempt_execution_status = QUEUED`〕，经 `RetryPending -> Registered` 重新执行 ForgetFence 校验后方可签发新尝试/租约，或在命中围栏时凭持久化未发布证明走 `CapturedByBarrier -> Suppressed -> Terminal`）；`Staged -> DependencyRegistered`（发布门禁前持久化完整依赖血缘）；任意非终态失败或租约过期迁移至 `RetryPending`（使过期尝试/租约失效、重置 `attempt_execution_status = QUEUED`，或原子停泊 DLQ 为 `(state = RetryPending, attempt_execution_status = QUEUED, dlq_status = ENQUEUED_DLQ)` 维持 `BARRIER_OPEN`）；依据 `forget-fence-operation-and-publication-gate.md` §3.2（L411–412），任意非终态 `{Registered, CapturedByBarrier, Staged, DependencyRegistered, PublishEligible, RetryPending}` 均可凭持久化抑制/隔离证据与未发布证明直接迁移至 `Suppressed`，任意准入/门禁态均可凭持久化类型化拒绝回执直接迁移至 `Rejected`。
- **发布、撤销与终态迁移**：`DependencyRegistered -> PublishEligible`（依据 `forget-fence-operation-and-publication-gate.md` §3.2 L408，仅在当前工作/尝试/租约、源版本、Scope、Fence 与 Owner I `PermissionEpoch` 权限校验通过后方可评估，且仅为可撤销评估，非持久许可）；`PublishEligible -> Published`（当且仅当 §3.6 前置条件与全部 3 项尝试围栏谓词原子成立时提交 `Published`）；`PublishEligible -> Suppressed | Rejected | RetryPending`（依据 §3.2 L410，在可见性提交前凡发生 `ForgetFenceCursor` 推进、`PermissionEpoch` 撤销/过期、租约过期或血缘 / §3.6 发布门禁前置条件校验失败时必须强制撤销）；`Published | Suppressed | Rejected -> Terminal`（持久化 `ProducerWorkTerminalReceipt`，其中 `Published` 须附 `PublicationReceipt`，`Suppressed`/`Rejected` 须附持久化未发布证明）；`Terminal -> （无）`（严格吸收态；严禁任何再激活尝试）。
- **统一终态证据规则（与 §3.7 及 §4 对齐）**：任何非发布路径进入 `Terminal`（经 `Suppressed` 或 `Rejected`，含围栏后抑制、隔离或自动围栏清除）都必须持久化 `ProducerWorkTerminalReceipt` 及持久化未发布证明（证明无暂存产物对外可见且后续任何尝试均无法发布）。`Published -> Terminal` 路径必须同时持久化 `PublicationReceipt` 与 `ProducerWorkTerminalReceipt`。
- **单调 `attempt_id`、不可变 `work_created_at_utc` 与外层 TTL 硬上限**：`work_created_at_utc`（毫秒精度 UTC 时间戳）由 Owner D 在首次 `ABSENT -> Registered` 准入时一次性生成，持久化写入 `ProducerWork` 账本记录与 `RegistrationReceipt`，并跨全部重试、续租、DLQ 停泊与重放不可变绑定至逻辑 `ProducerWorkItemId`（严禁被后续尝试重置）。每次租约获取（`attempt_execution_status: QUEUED -> LEASED`，含首次获取、非重放重试与重放）及每次续租都必须满足 `now_utc < work_created_at_utc + max_total_work_ttl_ms`（若 `now_utc >= work_created_at_utc + max_total_work_ttl_ms` 导致剩余外层 TTL 为零或负则必须失败封闭拒绝），并持久化满足 `lease_expires_at_utc > now_utc`、`(lease_expires_at_utc - now_utc) <= max_lease_duration_ms` 且 `lease_expires_at_utc <= work_created_at_utc + max_total_work_ttl_ms` 的有效租约。每次进入 `attempt_execution_status = LEASED` 必须为该 `ProducerWork` 单调递增 `attempt_id`；续租绝不得重置 `work_created_at_utc` 或突破外层 TTL 硬上限。（依据 `I-22`，上述边界均为安全不变量，而非未经实测的性能声明。）
- **非法迁移拒绝**：任何未列出的跨态跳跃、显式重试路径之外的逆向回退或从 `Terminal` 再激活，必须失败封闭拒绝（`ERR_ILLEGAL_WORK_TRANSITION` / `ERR_TERMINAL_REACTIVATION_FORBIDDEN`）。
- **三因子原子发布门禁（`PublishEligible -> Published`，增量叠加于 §3.6）**：在不替代 `03-memory-brain/forget-fence-operation-and-publication-gate.md` §3.6 既有全部前置条件（有效 `RegistrationReceipt`、完整持久化 `DependencyRegistrationReceipt`、当前 Owner I `PermissionEpoch` 与授权裁决、以及单一线性化围栏加可见性提交）的前提下，发布提交当且仅当以下三项尝试围栏谓词在同一线性化边界上同时原子成立：(1) `attempt_id == current_attempt_id`，(2) `now_utc < lease_expires_at_utc`，且 (3) `fence_generation_seen >= authoritative_forget_fence_generation`。任意一项违背必须失败封闭中止并返回 `ERR_STALE_ATTEMPT_FENCED`，保证零字节可见污染与过期重试的幂等拒绝（`I-16`、`I-20`）。

## 3. DLQ `BARRIER_OPEN` 保持与双路径排空
进入死信队列的工作携带与 10 态生命周期正交的显式字段 `dlq_status ∈ {NONE, ENQUEUED_DLQ, REDRIVING, PURGED_WITH_PROOF}`，并受**DLQ 停泊生命周期不变量**约束：任何非终态工作条目从 `{Registered, CapturedByBarrier, Staged, DependencyRegistered, PublishEligible}` 停泊入 DLQ 时（依据 §1 L70 与 §3.2 L413 保留 `ProducerWorkItemId` 与血缘并使任何活跃 `AttemptId`/`LeaseId` 或围栏前执行租约失效），必须原子将其 10 态生命周期迁移至 `RetryPending`、重置 `attempt_execution_status = QUEUED` 并同时置 `dlq_status = ENQUEUED_DLQ`，从而使所有已停泊 DLQ 条目规范驻留于 `(state = RetryPending, attempt_execution_status = QUEUED, dlq_status = ENQUEUED_DLQ)`。
- **强制 `BARRIER_OPEN` 不变量（`I-20`）**：任何处于 `dlq_status ∈ {ENQUEUED_DLQ, REDRIVING}` 的 `ProducerWork` 严禁进入 `Terminal`，且必须保持 ForgetFence 屏障为 `BARRIER_OPEN`，防止幽灵发布（Ghost Publication）。
- **退出路径 1 — 自动围栏清除（Auto-Fence Purge，`I-16`、`I-20`）**：当 `fence_generation_seen < authoritative_forget_fence_generation` 或工作血缘命中激活遗忘范围时，自动清道夫幂等清除载荷，持久化可校验摘要证明与未发布证明，将 `dlq_status` 置为 `PURGED_WITH_PROOF`，释放 DLQ 屏障占用并沿 §2 合法路径 `RetryPending -> Suppressed -> Terminal` 完成终态迁移。
- **退出路径 2 — 限速重放准入与幂等性（Rate-Limited Redrive，`I-16`、`I-20`）**：受控运维/调度器重放请求必须携带稳定的 `RedriveOperationId`（绑定至 `ProducerWorkItemId` 的幂等键）与 `canonical_request_digest`（覆盖 `ProducerWorkItemId`、`dlq_channel_id`、重放参数及操作者/策略范围）。在将 `dlq_status` 迁移为 `REDRIVING` 或持久化写入活跃重放操作账本**之前**，Owner D 必须按失败封闭顺序原子完成全部准入前守卫校验：(1) 校验状态守卫 `(state == RetryPending && attempt_execution_status == QUEUED && dlq_status == ENQUEUED_DLQ)`（任意其他状态组合失败封闭拒绝且零状态变更）；(2) 校验当前 Owner I `PermissionEpoch` 执行前授权（若未授权或 `PermissionEpoch` 过期，立即失败封闭拒绝，零状态变更、不分配新 `attempt_id` 且不执行载荷——使条目完好保持于 `(state = RetryPending, attempt_execution_status = QUEUED, dlq_status = ENQUEUED_DLQ)`，绝不滞留于 `REDRIVING` 或持有孤立 `REDRIVING` 占用）；(3) 校验当前 ForgetFence 与外层 TTL（`now_utc < work_created_at_utc + max_total_work_ttl_ms`）（若命中围栏或剩余外层 TTL 为零/负，不进入 `REDRIVING`，直接失败封闭并附持久化未发布证明走自动围栏清除至 `dlq_status = PURGED_WITH_PROOF`）。仅当上述三项准入前守卫全部通过后，Owner D 方可原子持久化写入活跃重放操作账本、迁移 `(state = RetryPending, attempt_execution_status = QUEUED, dlq_status = ENQUEUED_DLQ) -> (state = RetryPending, attempt_execution_status = QUEUED, dlq_status = REDRIVING)`，并执行 §2 合法路径 `RetryPending -> Registered` 与 `attempt_execution_status: QUEUED -> LEASED`：在 `attempt_execution_status: QUEUED -> LEASED` 时，Owner D 原子为该 `RedriveOperationId` 1:1 分配**且仅分配一个**严格更新的单调 `attempt_id`（严禁在重放准入与租约获取间重复递增），持久化授予新的有效执行租约 `lease_expires_at_utc = min(now_utc + granted_lease_duration_ms, work_created_at_utc + max_total_work_ttl_ms)`（其中 `0 < granted_lease_duration_ms <= max_lease_duration_ms` 且必须满足 `lease_expires_at_utc > now_utc`），刷新 `fence_generation_seen`，并完整重跑 §2 原子发布门禁（含 §3.6 前置条件）。若在进入 `REDRIVING` **之后**、`Published` 提交之前发生 Owner I `PermissionEpoch` 撤销/过期或执行失败/超时，Owner D 必须记为 `FAILED_REENQUEUED`（或命中围栏时记为 `FENCED_PURGED`）并原子回滚至 `(state = RetryPending, attempt_execution_status = QUEUED, dlq_status = ENQUEUED_DLQ)`（或完成自动围栏清除至 `PURGED_WITH_PROOF` / `Terminal`），绝不使任何条目滞留于 `REDRIVING`。重复提交相同的 `(RedriveOperationId, canonical_request_digest)` 严禁再分配新的 `attempt_id` 或发起第二次执行，必须直接返回原始持久化结果（`IN_PROGRESS`、`SUCCEEDED` 及对应 `RedriveCompletionReceipt`、`FENCED_PURGED` 及对应 `ProducerWorkTerminalReceipt` 与未发布证明，或 `FAILED_REENQUEUED`）；而准入前未授权/过期 `PermissionEpoch` 拒绝不写入活跃 `REDRIVING` 状态，后续携带新 `RedriveOperationId` 的合法授权重放可正常推进。使用相同 `RedriveOperationId` 但不同 `canonical_request_digest` 重试必须失败封闭拒绝（`ERR_IDEMPOTENCY_CONFLICT`），零状态变更。
- **重放不确定 ACK 恢复与终态处理（`I-16`）**：与 `03-memory-brain/forget-fence-operation-and-publication-gate.md` §5 对齐，若重放请求遭遇 ACK 丢失或提交结果不确定，调用方必须按原 `RedriveOperationId` 查询重放操作账本（或携带完全相同的 `RedriveOperationId` 与 `canonical_request_digest` 重试）以恢复权威结果；在结果仍未决（`UNKNOWN`）期间，任何暂存产物必须保持隐藏（`BARRIER_OPEN`），绝不得假定成功。仅在确认 `FAILED_REENQUEUED` 后发起新的重放尝试时，必须使用全新的 `RedriveOperationId` 方可分配新的 `attempt_id`。终态处理：**重放发布成功**时，与 `Published` 提交原子将 `RedriveOperationId` 记为 `SUCCEEDED`，持久化绑定至 `RedriveOperationId` 的 `RedriveCompletionReceipt`，将 `dlq_status: REDRIVING -> NONE`，释放 DLQ 屏障占用并允许 `Published -> Terminal`；**重放被围栏拦截/抑制**时，将 `RedriveOperationId` 记为 `FENCED_PURGED` 并走自动围栏清除（`dlq_status: REDRIVING -> PURGED_WITH_PROOF`，沿 §2 合法非终态抑制路径 `{Registered, CapturedByBarrier, Staged, DependencyRegistered, PublishEligible, RetryPending} -> Suppressed -> Terminal`）且附持久化未发布证明；**重放失败/超时**时，将 `RedriveOperationId` 记为 `FAILED_REENQUEUED` 并沿 §2 合法 `-> RetryPending` 边（同时重置 `attempt_execution_status = QUEUED`）原子退回至 `(state = RetryPending, attempt_execution_status = QUEUED, dlq_status = ENQUEUED_DLQ)` 且继续维持 `BARRIER_OPEN`。
- **Owner D / Owner I 权责边界（保留强制执行前与发布门禁授权边界）**：`forget-fence-operation-and-publication-gate.md` §3.2（L405 覆盖首次执行/重试/Redrive 的执行前授权校验、L408 `PublishEligible` 校验、L410 `PermissionEpoch` 撤销/过期强制回滚）及 §3.6 既有的 Owner I `PermissionEpoch` 强制授权守卫边界均严格保留、失败封闭执行且保持原样不变；仅将超出上述强制边界的扩展授权策略与细化未授权重放处置细节（例如在失败封闭拒绝/抑制之外的定制两阶段清除流程）留待具备 Owner I 明确会签的独立 D/I 联合契约另行细化。

## 4. 不可变 6 态 `BarrierReconciliationReceipt` 哈希链与 `LATE_DERIVATIVE` 重开
与 `03-memory-brain/forget-fence-operation-and-publication-gate.md` §3.9 对齐，`BarrierReconciliationReceipt` 暴露 6 个规范 `reconciliation_status` 值（`DRAINED`、`OPEN_WORK`、`OPEN_DEPENDENCY`、`REGISTRY_GAP`、`LATE_DERIVATIVE`、`UNKNOWN`），并与 `barrier_effective_state ∈ {BARRIER_OPEN, BLOCKED_REGISTRY_INCOMPLETE, BARRIER_DRAINED, BARRIER_REOPENED, BARRIER_CLOSED_REVERIFIED}` 配对。
- **只追加不可变性与幂等对账（`I-16`、`I-20`）**：`receipt_version = k` 的历史收据（含 `reconciliation_status = DRAINED`）严禁原地覆盖、修改或降级。在同一检查点重复执行对账必须幂等返回同一收据（`I-16`）。
- **单调重开哈希链（`k -> k + 1 -> k + 2`）**：(1) **检出重开（`k + 1`）**：若在 `receipt_version = k` 屏障关闭后检出 `LATE_DERIVATIVE` 产物，Owner D 必须通过 `prev_receipt_hash = hash(receipt_k)` 原子追加 `receipt_version = k + 1`（`reconciliation_status = LATE_DERIVATIVE`、`barrier_effective_state = BARRIER_REOPENED`），单调推进 `authoritative_forget_fence_generation` 并触发补偿隔离/清除（`I-20`）；(2) **重验闭环（`k + 2`）**：仅在补偿清理完成且全部 `ACTIVE`/`DRAINING` 生产者类及 DLQ 通道复验通过后，Owner D 方可追加 `receipt_version = k + 2`（`prev_receipt_hash = hash(receipt_{k+1})`、`reconciliation_status = DRAINED`、`barrier_effective_state = BARRIER_CLOSED_REVERIFIED`）。

## 5. 可证伪验收门禁（`GATE-SR20-01-01`..`06`）
- **`GATE-SR20-01-01`**：任意 `ACTIVE`/`DRAINING` 生产者类失联或发生 `registry_epoch` 漂移，或未注册/`RETIRED` 影子生产者尝试写入/发布时，屏障 100% 保持 `BLOCKED_REGISTRY_INCOMPLETE` 且 Owner G 失败封闭拒绝。
- **`GATE-SR20-01-02`**：来自过期租约（含精确到期边界 `now_utc >= lease_expires_at_utc`）、过期 `attempt_id = N < current_attempt_id` 或 `fence_generation_seen < authoritative_forget_fence_generation` 的延迟提交 100% 返回 `ERR_STALE_ATTEMPT_FENCED` 且零字节污染，同时保留全部 §3.6 依赖、注册与 Owner I `PermissionEpoch` 校验。
- **`GATE-SR20-01-03`**：10 态 `ProducerWork` 状态机的非法跨态/逆向跳跃、缺少持久化未发布/可见性证明进入 `Terminal` 及 `Terminal` 再激活 100% 拒绝；通用租约获取（首次获取与非重放重试）及续租在 `now_utc >= work_created_at_utc + max_total_work_ttl_ms` 时 100% 失败封闭拒绝，严格强制 `now_utc < lease_expires_at_utc <= work_created_at_utc + max_total_work_ttl_ms` 且 `(lease_expires_at_utc - now_utc) <= max_lease_duration_ms`，并绝不重置 `work_created_at_utc`；任何携带未授权或过期 `PermissionEpoch` 的首次执行、非重放重试或 Redrive 均在暂存/执行前 100% 失败封闭拒绝，且可见性提交前发生 `PermissionEpoch` 撤销/过期时 100% 强制撤销 `PublishEligible` 并保证零可见污染；`heartbeat_timeout_ms > max_lease_duration_ms / 3` 校验失败。
- **`GATE-SR20-01-04`**：任意未清除的 `ENQUEUED_DLQ` 或 `REDRIVING` 条目 100% 阻断 `DRAINED`（`BARRIER_OPEN`）；停泊入 DLQ 的条目规范驻留于 `(state = RetryPending, attempt_execution_status = QUEUED, dlq_status = ENQUEUED_DLQ)`；自动围栏清除（`dlq_status = PURGED_WITH_PROOF`，沿 `RetryPending -> Suppressed -> Terminal`）幂等排空至零；成功重放（含此前因租约过期入 DLQ 且满足 `now_utc < work_created_at_utc + max_total_work_ttl_ms` 的条目）经 `(RetryPending, QUEUED, ENQUEUED_DLQ) -> (RetryPending, QUEUED, REDRIVING) -> (Registered, LEASED, REDRIVING)` 重新进入，原子将单一递增 `attempt_id` 与新持久化 `lease_expires_at_utc`（满足 `now_utc < lease_expires_at_utc <= work_created_at_utc + max_total_work_ttl_ms` 且 `(lease_expires_at_utc - now_utc) <= max_lease_duration_ms`）绑定至新 `RedriveOperationId`，持久化 `RedriveCompletionReceipt` 并将 `REDRIVING -> NONE` 以释放屏障（剩余外层 TTL 为零或负时失败封闭走自动围栏清除；失败重放记为 `FAILED_REENQUEUED` 并退回 `(state = RetryPending, attempt_execution_status = QUEUED, dlq_status = ENQUEUED_DLQ)` 且维持 `BARRIER_OPEN`）；重复提交相同 `(RedriveOperationId, canonical_request_digest)` 100% 返回原始持久化结果且不分配新 `attempt_id`，相同 `RedriveOperationId` 搭配不同摘要 100% 失败封闭返回 `ERR_IDEMPOTENCY_CONFLICT`，携带未授权或过期 `PermissionEpoch` 的 Redrive 请求在迁移至 `REDRIVING` 或写入活跃重放账本前即 100% 失败封闭拒绝——保持 `(state = RetryPending, attempt_execution_status = QUEUED, dlq_status = ENQUEUED_DLQ)` 不变且不分配新 `attempt_id` 或执行载荷（进入 `REDRIVING` 后发生的 `PermissionEpoch` 撤销亦 100% 原子回滚至 `ENQUEUED_DLQ` 并记为 `FAILED_REENQUEUED`，或完成自动围栏清除），丢失/不确定 ACK 100% 可按原 `RedriveOperationId` 确定性查询恢复且未决产物保持隐藏（`BARRIER_OPEN`）。
- **`GATE-SR20-01-05`**：闭环后注入 `LATE_DERIVATIVE` 100% 原样保留 `receipt_version = k`，追加 `k + 1`（`LATE_DERIVATIVE` / `BARRIER_REOPENED`）并递增 `authoritative_forget_fence_generation`，复验后追加 `k + 2`。
- **`GATE-SR20-01-06`**：纯架构合规（0 `crates/**`/代码/CI 脚本改动、0 项未批准的新增不变量、准确绑定 `I-16`/`I-20`/`I-22`）及 1:1 `docs/{en,zh-CN}/` 双语一致性（`I-23`/`I-24`、`GOV-DOC-001`/`GOV-DOC-002`）100% 通过。
