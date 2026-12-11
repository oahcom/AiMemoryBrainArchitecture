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
- 源文件版本：dfc5e0728d1111b7ae7d2e7dc5677f0efd01e128
- 英文对应：[Forget Barrier DLQ Convergence and D/E State Machine Unification Addendum](../../en/03-memory-brain/forget-barrier-dlq-convergence-and-state-machine-unification-addendum.md)
- 状态：Under-Review（面向 Issue `#3094` 的 Pure-Arch 规范附录；运行时一致性验证仍为 `OPEN/Unverified`）；不变量：严格绑定既有 `I-01`、`I-11`、`I-13`、`I-16`、`I-20`（严格限定于 `I-01..I-24`；双语与元信息对等遵循 `GOV-DOC-001` / `GOV-DOC-002`）。
## 1. 范围与零碰撞附录边界
- 本独立规范附录在不触碰在途热点文件（`03-memory-brain/forget-fence-operation-and-publication-gate.md`、`04-memory-compiler/compiler-state-and-producer-admission.md`）的前提下，解决 Issue `#3094` 记录的三项架构缺陷：；1. 消除 `DLQ_PARKED` 工作项被活跃 `ForgetFence` 覆盖时导致的 `BARRIER_OPEN` 永久死锁窗口。；2. 将 Layer-03/Layer-04 三套分裂的 `ProducerWork` 状态命名收敛为单一权威多对一投影映射表（由细粒度权威 Owner E 状态确定性投影至更粗粒度的 Owner D §4 与 §3.1 视图）。；3. 显式登记 `04-memory-compiler/forget-fence-and-derived-registration.md` §7 与 §5 中过期 D 语义 `OPEN` 描述的 `SUPERSEDED` 状态，与 `04-memory-compiler/compiler-state-and-producer-admission.md` Phase 3.5 Addendum 保持一致。
## 2. 活跃 `ForgetFence` 下 `DLQ_PARKED` 自动收敛路径
### 2.1 未受栅栏覆盖时的 Fail-Closed 基线保持
- 当不存在匹配的活跃 `ForgetFence` 时，`DLQ_PARKED` 保持**非终态且 barrier-open**。重试预算耗尽（`accepted-receipt-and-idempotency-contract.md`）MUST NOT 将工作项转为 `TERMINAL`。
### 2.2 活跃栅栏自动抑制收敛路径（无需人工重放）
- 当已安装于 `ProducerRegistrationHighWater` 的 `ForgetFence` 覆盖某 `DLQ_PARKED` 工作项的已注册源血缘（`EventRef`、`MemoryRef`、`MemoryVersionRef` 或传递依赖祖先）时：；1. **触发机制**：Owner E 的 `ForgetFenceDlqSweeper` 检测活跃 `ForgetFence` 血缘与 `BarrierSnapshot` 中捕获的 `DLQ_PARKED` 工作项交集，无需等待人工 DLQ 重放即启动收敛。；2. **受权抑制守卫（4 项全部满足）**：；Owner D 权威 `ForgetFence` 回执与 Owner I 活跃抑制授权（`PermissionEpoch`）匹配该工作项的 `WorkItemId` 与已注册血缘（`I-13`、`I-20`）。；所有历史 `AttemptId` / `LeaseId` 均已持久撤销或过期，且无在途发布尝试。；在回滚任何预提交（`PREPARE_HIDDEN` / `DECISION_PENDING`）产物前，清扫器 MUST 首先解析归属协调器的持久决议（或证明未发生预提交/准入）；仅在获得权威协调器 `ABORT` 决议或证明无准入/无预提交状态后，方可将绑定至该 `WorkItemId` 的私有暂存或预提交产物持久回滚/隔离并确保零读者可见性（`I-16`）；若已存在权威持久 `COMMIT` 决议（`COMMIT_DECIDED` / `OWNER_COMMIT_PENDING`），MUST NOT 静默回滚，MUST 按 Owner D 最终可见性线性化点（`PublishDerivedIfFenceCurrent`，`forget-fence-operation-and-publication-gate.md` §3.6）序列化裁决：（a）若可见性提交先于 `ForgetFence` 安装胜出（以持久 `PublicationReceipt` 与可见性指针回读为证），前向对账 MUST 完成至 `PUBLISHED -> TERMINAL`，其后续可见性由活跃 `ForgetFence` 管控；（b）若 `ForgetFence` 先于可见性提交胜出，隐藏预提交产物 MUST NOT 对读者可见；在以下四项跨权威证明全部持久齐备前——① Owner D 持久栅栏拒绝回执（`PublishDerivedIfFenceCurrent` 拒绝）、② Owner I 权威协调器终态记录（将精确预提交参与者身份绑定至栅栏先胜出的非发布裁决，防止恢复流程继续驱动前向提交）、③ Storage 对全部预提交参与者的同 XID 持久隔离/回滚证明、④ 持久无可见发布证明（`I-16`）——该工作项 MUST 保持 `UNKNOWN_RECONCILIATION` 且 `barrier-open`，MUST NOT 由 Owner E 单方面终态闭环；仅当四项证明全部持久满足后，Owner E 方可经 Owner D 的 `CompleteProducerWork` 闭环（`SUPPRESSED_QUARANTINED -> TERMINAL`，`terminal_disposition = SUPPRESSED_AFTER_COMMIT_BY_FORGET_FENCE_RACE`，携带 `WorkItemId`、`ForgetFenceGeneration`、`PermissionEpoch`、Owner I 协调器终态记录引用、Storage 同 XID 回滚证明引用与 Owner D 栅栏拒绝回执）；（c）若协调器或可见性结果未决（`UNKNOWN_RECONCILIATION`），MUST 保持 barrier-open 直至获得权威裁决。；DLQ/outbox 条目被持久标记为不可再派发，防止后续重放使已遗忘血缘复活（`I-20`）。
- 3. **状态迁移与回执**：经 Owner D 的 `CompleteProducerWork` 执行 `DLQ_PARKED -> SUPPRESSED_QUARANTINED -> TERMINAL`，持久化 `ProducerWorkTerminalReceipt`，携带 `terminal_disposition = SUPPRESSED_BY_ACTIVE_FORGET_FENCE`、`WorkItemId`、`ForgetFenceGeneration`、`PermissionEpoch` 与 `request_digest`。；4. **Fail-Closed 降级**：若栅栏核验、血缘匹配、授权新鲜度或暂存产物回滚不可用或存在歧义，工作项 MUST 停留在 `UNKNOWN_RECONCILIATION` / `DLQ_PARKED`（barrier-open）并 fail closed，MUST NOT 伪造 `TERMINAL`。
## 3. 统一权威 D/E 状态投影表（多对一）
- 下表作为唯一权威多对一投影映射，统一 `forget-fence-operation-and-publication-gate.md` §4 / §3.1 与 `compiler-state-and-producer-admission.md` §2。权威 Owner E 状态为细粒度真值源，D §4 与 §3.1 标签为其确定性有损（不可逆）投影，不存在独立第三套状态机。
- `RECEIVED` / `VALIDATING` / `ACCEPTED` | D §4 投影（`forget-fence...md` §4）=`ABSENT` | D §3.1 投影（`forget-fence...md` §3.1）=（准入前） | 栅栏与可见性规则=尚未进入 D 栅栏账本；`D_REGISTRATION_PENDING` | D §4 投影（`forget-fence...md` §4）=`ABSENT`（在途） | D §3.1 投影（`forget-fence...md` §3.1）=（在途） | 栅栏与可见性规则=按稳定 `WorkItemId` + 摘要对账丢失 ACK；`REGISTERED` / `QUEUED` / `LEASED` / `RUNNING` | D §4 投影（`forget-fence...md` §4）=`REGISTERED` / `QUEUED` / `LEASED` / `RUNNING` | D §3.1 投影（`forget-fence...md` §3.1）=`Registered` | 栅栏与可见性规则=barrier-open；仅在当前栅栏与 I 授权有效时执行；`STAGED_PRIVATE` | D §4 投影（`forget-fence...md` §4）=`STAGED`（`PRIVATE_STAGED`） | D §3.1 投影（`forget-fence...md` §3.1）=`Staged` | 栅栏与可见性规则=仅私有不可变字节；零读者可见性；`DEPENDENCY_REGISTRATION_PENDING` | D §4 投影（`forget-fence...md` §4）=`STAGED`（依赖待定） | D §3.1 投影（`forget-fence...md` §3.1）=`Staged` | 栅栏与可见性规则=部分/未知依赖保持私有并 fail closed；`DEPENDENCIES_COMPLETE` | D §4 投影（`forget-fence...md` §4）=`DEPENDENCY_REGISTERED` | D §3.1 投影（`forget-fence...md` §3.1）=`DependencyRegistered` | 栅栏与可见性规则=完整血缘已持久化；等待终局发布门；`PREPARE_HIDDEN` / `DECISION_PENDING` | D §4 投影（`forget-fence...md` §4）=`PUBLISH_PENDING`（`FINAL_GATE_PENDING`） | D §3.1 投影（`forget-fence...md` §3.1）=`PublishEligible`（可撤销评估） | 栅栏与可见性规则=保持隐藏；`PublishEligible` 绝非持久持有凭证
- `COMMIT_DECIDED` / `OWNER_COMMIT_PENDING` | D §4 投影（`forget-fence...md` §4）=`PUBLISH_PENDING` | D §3.1 投影（`forget-fence...md` §3.1）=`PublishEligible`（提交中） | 栅栏与可见性规则=协调器决议本身不等于已发布；须回读确认；`ABORT_DECIDED` | D §4 投影（`forget-fence...md` §4）=`PUBLISH_PENDING`（中止中） | D §3.1 投影（`forget-fence...md` §3.1）=`Suppressed`（回滚中） | 栅栏与可见性规则=回滚全部预提交参与者后再进入 `SUPPRESSED_QUARANTINED`；`UNKNOWN_RECONCILIATION` | D §4 投影（`forget-fence...md` §4）=`OUTCOME_UNKNOWN` | D §3.1 投影（`forget-fence...md` §3.1）=（fail-closed 挂起） | 栅栏与可见性规则=向归属权威（D / I / Coordinator）对账；保持隐藏；`PUBLISHED` | D §4 投影（`forget-fence...md` §4）=`PUBLISHED`（`VISIBLE`） | D §3.1 投影（`forget-fence...md` §3.1）=`Published` | 栅栏与可见性规则=持久 `PublicationReceipt` + 可见性指针回读确认；`SUPPRESSED_QUARANTINED` | D §4 投影（`forget-fence...md` §4）=抑制/隔离 | D §3.1 投影（`forget-fence...md` §3.1）=`Suppressed` | 栅栏与可见性规则=直至持久无发布证明并获 D 验收前均为非终态；`REJECTED` | D §4 投影（`forget-fence...md` §4）=准入/门控拒绝 | D §3.1 投影（`forget-fence...md` §3.1）=`Rejected` | 栅栏与可见性规则=无发布路径；D 记录处置后进入 `TERMINAL`；`RETRY_QUEUED` | D §4 投影（`forget-fence...md` §4）=重试 -> `QUEUED` | D §3.1 投影（`forget-fence...md` §3.1）=`RetryPending` | 栅栏与可见性规则=保持 `WorkItemId`，分配新 `AttemptId`/`LeaseId` 并重验
- `DLQ_PARKED` | D §4 投影（`forget-fence...md` §4）=`DLQ`（barrier-open） | D §3.1 投影（`forget-fence...md` §3.1）=`RetryPending`（挂起） | 栅栏与可见性规则=默认 barrier-open，仅在活跃 `ForgetFence` 下按 §2.2 自动收敛；`TERMINAL` | D §4 投影（`forget-fence...md` §4）=`TERMINAL` | D §3.1 投影（`forget-fence...md` §3.1）=`Terminal` | 栅栏与可见性规则=D 验收的不可变终局处置；barrier-closed
- **正交谓词澄清**：`CapturedByBarrier`（§3.1）是附加于被 `BarrierSnapshot` 捕获的栅栏前非终态工作项上的**栅栏成员谓词**，而非互斥的生命周期状态（显式替代 `forget-fence-operation-and-publication-gate.md` §3.1 中的旧状态行与状态迁移表述）。
## 4. `forget-fence-and-derived-registration.md` §7 与 §5 过期 `OPEN` 项替代登记
- 与 `compiler-state-and-producer-admission.md` Phase 3.5 Addendum 对齐，`04-memory-compiler/forget-fence-and-derived-registration.md` 中暗示 D 操作级语义缺失的早期表述已 **`SUPERSEDED`**：
- §7 表第 1–5 行与 §7.1 Q1–Q10 | 已替代的 D 语义表述=声称 D 缺少注册、依赖清单、栅栏安装、终局门与终局 ACK 操作语义 -> **`SUPERSEDED`（D 语义已 `DECIDED`）** | 保留的有效 `OPEN` 范围=可调用 API/传输 schema、B/I/H 认证身份序列化、Storage 可见性事务/CAS 实现、可执行一致性测试；§5 `OPEN-E/D-01` .. `OPEN-E/D-05` | 已替代的 D 语义表述=`RegisterProducerWork`、`InstallForgetFence`、`RegisterDerivedDependency`、`PublishDerivedIfFenceCurrent`、`CompleteProducerWork` 语义定义缺口 -> **`SUPERSEDED`** | 保留的有效 `OPEN` 范围=D/I/A 全局注册表完备性对账、E 重编译子项/重准入身份规则、线级错误码；§5 `OPEN-E/ST-06`、`OPEN-E/I/B/H-07`、`OPEN-E/I-08` | 已替代的 D 语义表述=未替代（保持不变） | 保留的有效 `OPEN` 范围=Storage 原子性（`OPEN-E/ST-06`）、Actor/Scope/Producer 身份绑定（`OPEN-E/I/B/H-07`）、I 侧保留期（`OPEN-E/I-08`）；`compiler-state-and-producer-admission.md` §2（L87–90、L106–120） | 已替代的 D 语义表述=仅限窄分支细化约束（非通用替代）：§2.2(b) 严格针对 `COMMIT_DECIDED`/`OWNER_COMMIT_PENDING` 且栅栏先于可见性提交胜出的竞态分支，细化 Owner E 侧同身份预提交参与者前向提交规则，要求上述四项跨权威同 XID 证明齐备后方可调用 `CompleteProducerWork`，常规无栅栏竞争的前向提交路径保持不变 | 保留的有效 `OPEN` 范围=可执行跨权威同 XID 一致性测试与线级/传输层回执
## 5. 可证伪验证门禁（`GATE-FB-DLQ-01..04`）
- **`GATE-FB-DLQ-01`（活跃栅栏 DLQ 自动收敛）**：对含 `DLQ_PARKED` 工作项的血缘安装 `ForgetFence` 且零人工重放，验证自动完成 `DLQ_PARKED -> SUPPRESSED_QUARANTINED -> TERMINAL`、落盘 `SUPPRESSED_BY_ACTIVE_FORGET_FENCE` 回执并推动栅栏收敛至 `BARRIER_DRAINED`。；**`GATE-FB-DLQ-02`（无栅栏 DLQ、协调器竞态与歧义 Fail-Closed）**：无活跃 `ForgetFence` 时耗尽重试、注入栅栏/回滚/协调器不可用故障，或在 `PublishDerivedIfFenceCurrent` 处令 `COMMIT_DECIDED`/`OWNER_COMMIT_PENDING` 与 `ForgetFence` 竞态；验证无栅栏或歧义项保持 `DLQ_PARKED`/`UNKNOWN_RECONCILIATION`（barrier-open，绝不伪造 `TERMINAL`），且被栅栏先胜出的隐藏提交保持零读者可见性并以 `SUPPRESSED_AFTER_COMMIT_BY_FORGET_FENCE_RACE` 隔离闭环。；**`GATE-FB-DLQ-03`（D/E 状态投影与谓词对等）**：验证 §3 全部权威 Owner E 状态确定性投影至其 D §4 / §3.1 视图（多对一，无 E 侧证据时不可逆），`CapturedByBarrier` 建模为成员谓词，且 `PublishEligible` 无提交期重验时不得授权发布。；**`GATE-FB-DLQ-04`（替代登记与双语对等）**：验证 `compiler-state-and-producer-admission.md` Phase 3.5 Addendum 与 `forget-fence-and-derived-registration.md` §7/§5 零规范冲突，且 EN/zh-CN 镜像 100% 对等（`GOV-DOC-001`/`GOV-DOC-002`）。
