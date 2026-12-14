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
      evidence_reference: []
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "解决 Issue #3094 的规范附录中文镜像；运行时一致性验证仍为 OPEN/Unverified。"
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "活跃 ForgetFence 下 DLQ_PARKED 自动收敛、D/E ProducerWork 统一状态表与 Layer-04 过期 OPEN 项替代登记"
    canonical_scope_id: "memory-brain/forget-barrier-dlq-state-unification"
    canonical_scope_keywords:
      - "memory-brain"
      - "forget-fence"
      - "dlq-convergence"
      - "state-machine-unification"
    canonical_conflict_status: "None"
    normative_status: "Normative"
  bilingual_counterpart:
    source: "03-memory-brain/forget-barrier-dlq-convergence-and-state-machine-unification-addendum.md"
    en: "docs/en/03-memory-brain/forget-barrier-dlq-convergence-and-state-machine-unification-addendum.md"
    zh-CN: null
  steward: "Owner D（规范 ForgetFence 与栅栏账本）与 Owner E（编译器工作项/DLQ 生命周期）；Owner A–I 之外无第十 Owner"
---
# Forget Barrier DLQ 收敛与 D/E 状态机统一附录
- 源规范：[根级完整规范文档](../../../03-memory-brain/forget-barrier-dlq-convergence-and-state-machine-unification-addendum.md)
- 源文件版本：fb99208d88b8d71246bcb7f4f39f037df283de15
- 英文对应：[Forget Barrier DLQ Convergence and D/E State Machine Unification Addendum](../../en/03-memory-brain/forget-barrier-dlq-convergence-and-state-machine-unification-addendum.md)
- 状态：Under-Review（面向 Issue `#3094` 的 Pure-Arch 规范附录；运行时一致性验证仍为 `OPEN/Unverified`）；不变量：严格绑定既有 `I-01`、`I-11`、`I-13`、`I-16`、`I-20`（严格限定于 `I-01..I-24`；双语与元信息对等遵循 `GOV-DOC-001` / `GOV-DOC-002`）。
## 1. 范围与零碰撞附录边界
- 本独立规范附录在不触碰在途热点文件（`03-memory-brain/forget-fence-operation-and-publication-gate.md`、`04-memory-compiler/compiler-state-and-producer-admission.md`）的前提下，解决 Issue `#3094` 记录的三项架构缺陷：；1. 消除 `DLQ_PARKED` 工作项被活跃 `ForgetFence` 覆盖时导致的 `BARRIER_OPEN` 永久死锁窗口。；2. 将 Layer-03/Layer-04 的 `ProducerWork` 状态命名收敛为单一权威多对一投影映射表（由细粒度权威 Owner E 状态确定性投影至 `forget-fence-operation-and-publication-gate.md` §4 与 Phase 3.6 §3 定义的 Owner D 单一规范 10 态 `ProducerWork` 枚举，且将 `QUEUED`/`LEASED`/`RUNNING` 严格限定为单次尝试子状态 `attempt_execution_status`）。；3. 显式登记 `04-memory-compiler/forget-fence-and-derived-registration.md` §7 与 §5 中过期 D 语义 `OPEN` 描述的 `SUPERSEDED` 状态，与 `04-memory-compiler/compiler-state-and-producer-admission.md` Phase 3.5 Addendum 保持一致。
## 2. 活跃 `ForgetFence` 下 `DLQ_PARKED` 自动收敛路径
### 2.1 未受栅栏覆盖时的 Fail-Closed 基线保持
- 当不存在匹配的活跃 `ForgetFence` 时，`DLQ_PARKED` 保持**非终态且 barrier-open**。重试预算耗尽（`accepted-receipt-and-idempotency-contract.md`）MUST NOT 将工作项转为 `TERMINAL`。
### 2.2 活跃栅栏自动抑制收敛路径（无需人工重放）
- 当已安装于 `ProducerRegistrationHighWater` 的 `ForgetFence` 覆盖某 `DLQ_PARKED` 工作项的已注册源血缘（`EventRef`、`MemoryRef`、`MemoryVersionRef` 或传递依赖祖先）时：；1. **触发机制**：Owner E 的 `ForgetFenceDlqSweeper` 检测活跃 `ForgetFence` 血缘与 `BarrierSnapshot` 中捕获的 `DLQ_PARKED` 工作项交集，无需等待人工 DLQ 重放即启动收敛。；2. **受权抑制守卫（4 项全部满足）**：；Owner D 权威 `ForgetFence` 回执与 Owner I 活跃抑制授权（`PermissionEpoch`）匹配该工作项的 `WorkItemId` 与已注册血缘（`I-13`、`I-20`）。；所有历史 `AttemptId` / `LeaseId` 均已持久撤销或过期，且无在途发布尝试。；在回滚任何预提交（`PREPARE_HIDDEN` / `DECISION_PENDING`）产物前，清扫器 MUST 首先依据 JF-10 v2 串行化契约（`phase-3.6.2-jf10-cross-authority-recovery-protocol.md` §C3/§C5/§C6、`compiler-state-and-producer-admission.md` §2）解析归属协调器的持久决议（或证明未发生预提交/准入）：（a）若 `ForgetFence` 先于参与者预提交提交（栅栏优先拒绝），或协调器已持久记录 `ABORT`（`ABORT_DECIDED` / `REVOCATION_WON` / `INDETERMINATE_ABORTED`），或未发生准入/预提交，Storage MUST 将绑定至该 `WorkItemId` 的全部私有暂存或预提交产物持久回滚/隔离并确保零读者可见性（`I-16`），此后 Owner E 方可经 Owner D 的 `CompleteProducerWork` 闭环（`DLQ_PARKED -> SUPPRESSED_QUARANTINED -> TERMINAL`，`terminal_disposition = SUPPRESSED_BY_ACTIVE_FORGET_FENCE`）；（b）若参与者预提交先胜出且协调器已持久记录 `COMMIT`（`COMMIT_DECIDED` / `OWNER_COMMIT_PENDING` / `COMMIT_WON`），`InstallForgetFence` 串行化排在预提交参与者持有的锁之后且 MUST NOT 回滚或撤销已持久 `COMMIT` 的 XID——Storage MUST 对该精确预提交 XID 执行前向提交至 `PUBLISHED`（以持久 `PublicationReceipt` 与可见性指针回读为证），随后 Owner E 仅在获得 Owner D 的 `CompleteProducerWork` 终局验收后迁移至 `PUBLISHED -> TERMINAL`，并由后续 `ForgetFence` 按前栅栏发布治理发布后读者可见性；（c）若协调器、参与者或锁状态未决或异常（`UNKNOWN_RECONCILIATION`），工作项 MUST 保持隐藏且 `barrier-open`，且 MUST NOT 由 Owner E 单方面终态闭环，直至权威跨权威恢复给出终局裁决。；DLQ/outbox 条目被持久标记为不可再派发，防止后续重放使已遗忘血缘复活（`I-20`）。
- 3. **状态迁移与回执**：对于分支（a）（栅栏先胜出、持久 `ABORT` 或已证明未准入/未预提交），经 Owner D 的 `CompleteProducerWork` 执行 `DLQ_PARKED -> SUPPRESSED_QUARANTINED -> TERMINAL`，持久化 `ProducerWorkTerminalReceipt`，携带 `terminal_disposition = SUPPRESSED_BY_ACTIVE_FORGET_FENCE`、`WorkItemId`、`ForgetFenceGeneration`、`PermissionEpoch` 与 `request_digest`（而分支（b）须经 Storage 对同一预提交 XID 前向提交至 `PUBLISHED` 并完成 `PublicationReceipt` 与可见性指针回读后，再由 Owner D 的 `CompleteProducerWork` 验收完成 `PUBLISHED -> TERMINAL`）。；4. **Fail-Closed 降级**：若栅栏核验、血缘匹配、授权新鲜度或暂存产物回滚不可用或存在歧义，工作项 MUST 停留在 `UNKNOWN_RECONCILIATION` / `DLQ_PARKED`（barrier-open）并 fail closed，MUST NOT 伪造 `TERMINAL`。
## 3. 统一权威 D/E 状态投影表（多对一）
- 下表作为唯一权威多对一投影映射，统一 `forget-fence-operation-and-publication-gate.md` §4 / Phase 3.6 §3 与 `compiler-state-and-producer-admission.md` §2。权威 Owner E 状态为细粒度真值源，Owner D 单一规范 10 态 `ProducerWork` 枚举（`Registered`、`CapturedByBarrier`、`Staged`、`DependencyRegistered`、`PublishEligible`、`Published`、`Suppressed`、`Rejected`、`RetryPending`、`Terminal`，自持久化 `RegisterProducerWork` 前的逻辑态 `ABSENT` 起始）为唯一权威 Owner D 投影。依据 `forget-fence-operation-and-publication-gate.md` §4，`QUEUED`、`LEASED`、`RUNNING` 严格限定为 `Registered` 或 `RetryPending` 下隶属 `AttemptId`/`LeaseId` 的单次尝试子状态 `attempt_execution_status`，MUST NOT 建模为顶层 Owner D 栅栏状态；`dlq_status ∈ {NONE, ENQUEUED_DLQ, REDRIVING, PURGED_WITH_PROOF}` 与 10 态枚举正交。

| 权威 Owner E 状态 | 规范 Owner D 10 态投影（`forget-fence...md` §4 / Phase 3.6 §3） | 单次尝试 / DLQ 子状态 | 栅栏成员状态 | 可见性与终态约束 |
|---|---|---|---|---|
| `RECEIVED` / `VALIDATING` / `ACCEPTED` | 逻辑 `ABSENT`（准入前） | `NONE` | 准入前 | 尚未进入 D 栅栏账本；非终态 |
| `D_REGISTRATION_PENDING` | 逻辑 `ABSENT`（注册在途） | `NONE` | 注册在途 | 按稳定 `WorkItemId` + 摘要对账丢失 ACK；非终态 |
| `REGISTERED` / `QUEUED` / `LEASED` / `RUNNING`（未被捕获） | `Registered` | `attempt_execution_status ∈ {QUEUED, LEASED, RUNNING}` | `barrier-open` | 仅在当前栅栏与 I 授权有效时执行；非终态 |
| 被 `BarrierSnapshot` 捕获的栅栏前 `REGISTERED` / 在途 `RUNNING` | `CapturedByBarrier` | 仅保留既有栅栏前 `AttemptId`/`LeaseId`（严禁新租约/新尝试） | `barrier-open`（已捕获） | 规范顶层状态（`Registered -> CapturedByBarrier`）；`CapturedByBarrier -> Staged` 仅限已在运行的栅栏前工作完成暂存且不授予发布许可；其余走 `-> RetryPending \| Suppressed \| Rejected`；非终态 |
| `STAGED_PRIVATE` | `Staged` | 绑定既有 `AttemptId`/`LeaseId` | `barrier-open` | 仅私有不可变字节；零读者可见性；非终态 |
| `DEPENDENCY_REGISTRATION_PENDING` | `Staged`（依赖待定） | 绑定既有 `AttemptId`/`LeaseId` | `barrier-open` | 部分/未知依赖保持私有并 fail closed；非终态 |
| `DEPENDENCIES_COMPLETE` | `DependencyRegistered` | 绑定既有 `AttemptId`/`LeaseId` | `barrier-open` | 完整血缘已持久化；等待终局发布门；非终态 |
| `PREPARE_HIDDEN` / `DECISION_PENDING` | `PublishEligible`（可撤销评估） | 绑定既有 `AttemptId`/`LeaseId` | `barrier-open` | 保持隐藏；`PublishEligible` 绝非持久持有凭证，围栏/纪元推进时须撤销至 `Suppressed \| Rejected \| RetryPending`；非终态 |
| `COMMIT_DECIDED` / `OWNER_COMMIT_PENDING` | `PublishEligible`（提交中） | 绑定既有 `AttemptId`/`LeaseId` | `barrier-open` | 协调器决议本身不等于已发布；须回读确认；非终态 |
| `ABORT_DECIDED` | `Suppressed`（回滚中） | 已失效 | `barrier-open` | 回滚全部预提交参与者后再进入 `SUPPRESSED_QUARANTINED`；非终态 |
| `UNKNOWN_RECONCILIATION` | Fail-closed 对账挂起（保持原 `PublishEligible` / `RetryPending` / `CapturedByBarrier`） | 冻结（禁止新尝试） | `barrier-open` | 向归属权威（D / I / Coordinator）对账；保持隐藏；非终态 |
| `PUBLISHED` | `Published` | 已完成 | D 验收前非终态 | 持久 `PublicationReceipt` + 可见性指针回读确认 |
| `SUPPRESSED_QUARANTINED` | `Suppressed` | 已失效 | D 验收前 `barrier-open` | 直至持久无发布证明并获 D 验收前均为非终态 |
| `REJECTED` | `Rejected` | 已失效 | D 验收前非终态 | 无发布路径；D 记录处置后进入 `Terminal` |
| `RETRY_QUEUED` | `RetryPending` | `attempt_execution_status = QUEUED`，`dlq_status = NONE` | `barrier-open` | 保持 `WorkItemId`，经 `RetryPending -> Registered` 分配新 `AttemptId`/`LeaseId` 并重验；非终态 |
| `DLQ_PARKED` | `RetryPending`（挂起） | `attempt_execution_status = QUEUED`，`dlq_status = ENQUEUED_DLQ` | `barrier-open` | 默认 barrier-open，仅在活跃 `ForgetFence` 下按 §2.2 自动收敛；非终态 |
| `TERMINAL` | `Terminal` | 已终结 | `barrier-closed` | D 验收的不可变终局处置 |

- **规范 `CapturedByBarrier` 状态对齐**：与 `forget-fence-operation-and-publication-gate.md` §4 及 Phase 3.6 §3 对齐，`CapturedByBarrier` 是经 `Registered -> CapturedByBarrier` 进入的**规范顶层 `ProducerWork` 状态**（当已安装栅栏的不可变 `BarrierSnapshot` 捕获注册序列时进入；`CapturedByBarrier -> Staged` 仅允许已在运行的栅栏前工作完成暂存，且不签发新租约亦不授予发布许可，其余须经 `CapturedByBarrier -> RetryPending | Suppressed | Rejected` 完成重验、抑制或拒绝）。已被 `BarrierSnapshot` 捕获的后续非终态（`Staged`、`DependencyRegistered`、`PublishEligible`、`RetryPending`）继续作为该快照的 `barrier-open` 成员追踪，不引入竞争枚举。
## 4. `forget-fence-and-derived-registration.md` §7 与 §5 过期 `OPEN` 项替代登记
- 与 `compiler-state-and-producer-admission.md` Phase 3.5 Addendum 对齐，`04-memory-compiler/forget-fence-and-derived-registration.md` 中暗示 D 操作级语义缺失的早期表述已 **`SUPERSEDED`**：

| 目标章节 / 编号 | 已替代的 D 语义表述 | 保留的有效 `OPEN` 范围 |
|---|---|---|
| §7 表第 1–5 行与 §7.1 Q1–Q10 | 声称 D 缺少注册、依赖清单、栅栏安装、终局门与终局 ACK 操作语义 -> **`SUPERSEDED`（D 语义已 `DECIDED`）** | 可调用 API/传输 schema、B/I/H 认证身份序列化、Storage 可见性事务/CAS 实现、可执行一致性测试 |
| §5 `OPEN-E/D-01` .. `OPEN-E/D-05` | `RegisterProducerWork`、`InstallForgetFence`、`RegisterDerivedDependency`、`PublishDerivedIfFenceCurrent`、`CompleteProducerWork` 语义定义缺口 -> **`SUPERSEDED`** | D/I/A 全局注册表完备性对账、E 重编译子项/重准入身份规则、线级错误码 |
| §5 `OPEN-E/ST-06`、`OPEN-E/I/B/H-07`、`OPEN-E/I-08` | 未替代（保持不变） | Storage 原子性（`OPEN-E/ST-06`）、Actor/Scope/Producer 身份绑定（`OPEN-E/I/B/H-07`）、I 侧保留期（`OPEN-E/I-08`） |

## 5. 可证伪验证门禁（`GATE-FB-DLQ-01..04`）
- **`GATE-FB-DLQ-01`（活跃栅栏 DLQ 自动收敛与 JF-10 分支保全）**：（a）在栅栏先胜出、协调器持久 `ABORT` 或已证明未准入/未预提交夹具下，对含 `DLQ_PARKED` 工作项的血缘安装 `ForgetFence` 且零人工重放，验证自动完成 `DLQ_PARKED -> SUPPRESSED_QUARANTINED -> TERMINAL`、落盘 `SUPPRESSED_BY_ACTIVE_FORGET_FENCE` 回执并推动栅栏收敛至 `BARRIER_DRAINED`；（b）在参与者先预提交先于 `InstallForgetFence` 且协调器持久 `COMMIT` 夹具下，验证绝不回滚已提交 XID，而是前向提交至 `PUBLISHED`（以持久 `PublicationReceipt` 与可见性指针回读为证），再经 Owner D 的 `CompleteProducerWork` 验收完成 `PUBLISHED -> TERMINAL`，并由后续 `ForgetFence` 治理发布后可见性。
- **`GATE-FB-DLQ-02`（无栅栏 DLQ、JF-10 v2 协调器串行化与歧义 Fail-Closed）**：无活跃 `ForgetFence` 时耗尽重试、注入栅栏/回滚/协调器不可用故障，或测试 `PREPARE_HIDDEN` / `COMMIT_DECIDED` / `ABORT_DECIDED` 与 `InstallForgetFence` 的串行化（JF-10 v2 §C3/§C5/§C6）；验证无栅栏或歧义项保持 `DLQ_PARKED`/`UNKNOWN_RECONCILIATION`（barrier-open，绝不伪造 `TERMINAL`），栅栏先胜出或持久 `ABORT` 时零读者可见性回滚闭环（`SUPPRESSED_BY_ACTIVE_FORGET_FENCE`），参与者先预提交且持久 `COMMIT` 时对同一 XID 前向提交至 `PUBLISHED`（以持久 `PublicationReceipt` 与可见性指针回读为证），经 Owner D 的 `CompleteProducerWork` 验收后再完成 `PUBLISHED -> TERMINAL`，并由后续 `ForgetFence` 治理发布后可见性。
- **`GATE-FB-DLQ-03`（D/E 状态投影与规范 10 态对等）**：验证 §3 全部权威 Owner E 状态确定性投影至 Owner D 单一规范 10 态 `ProducerWork` 枚举（`forget-fence-operation-and-publication-gate.md` §4 / Phase 3.6 §3，多对一，无 E 侧证据时不可逆），`CapturedByBarrier` 保持为规范顶层 Owner D 状态，`QUEUED`/`LEASED`/`RUNNING` 严格限定为单次尝试子状态 `attempt_execution_status`，且 `PublishEligible` 无提交期重验时不得授权发布。
- **`GATE-FB-DLQ-04`（替代登记与双语对等）**：验证 `compiler-state-and-producer-admission.md` Phase 3.5 Addendum 与 `forget-fence-and-derived-registration.md` §7/§5 零规范冲突，且 EN/zh-CN 镜像 100% 对等（`GOV-DOC-001`/`GOV-DOC-002`）。
