---
document_metadata:
  domain: "memory-brain"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: "USER-PRINCIPAL-DELEGATED"
      decision_date: "2026-12-02"
      approved_version:
        scheme: "content-hash"
        value: "72d1a9f695494b6f86e78f3331a2e537fbc0e73785bfa7f4ce58e3eeb063cc71"
      approval_scope:
        type: "Full-document"
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Delegated direction decision, 2026-11-26"
        - "Work Item AID-2026-089"
        - "Issues #1125 and #1211"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "设计阶段架构契约与 Storage & Persistence Owner 指派已于 2026-12-02 批准；CR-P1-01 与实现验证仍为 OPEN/Unverified。"
    usage_status: "Active"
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
    canonical_status: "Non-Canonical"
    canonical_scope: "D canonical ForgetFence authority and Storage projection boundary"
    canonical_scope_id: "memory-brain/forget-fence-authority"
    canonical_scope_keywords:
      - "forget-fence"
      - "canonical-suppression"
      - "storage-projection"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Informative"
  bilingual_counterpart:
    source: "01-system-architecture/forget-fence-and-completion-contract.md"
  steward: "Storage & Persistence Owner (USER-PRINCIPAL-DELEGATED)"
---
# Canonical Forget Fence 与完成契约

- 文档 ID：D-FORGET-CONTRACT-001
- 版本：1.0
- 源分支：main
- 源文件版本：1c9614fdc7999e5aa6c355b6e09b8dd2a894ec76
- 历史源分支 HEAD：6b654d5cffaeb71b01f2b0750daa0abc14eb64b3（仅作来源证据）
- 源规范：[01-system-architecture/forget-fence-and-completion-contract.md](../../../01-system-architecture/forget-fence-and-completion-contract.md)；本文件和英文文件均为镜像。
- 对应英文：[Canonical Forget Fence and Completion Contract](../../en/01-system-architecture/forget-fence-and-completion-contract.md)
- Owner：Session D — Memory Brain Principal Architect
- 状态：D Canonical Domain 语义为 DECIDED；跨模块执行和全局完成策略为 OPEN / 由 I 拥有
- 相关问题：D-REV-P1-001、D-REV-P1-003、INT-P0-02、INT-P0-03、INT-P1-03、INT-P1-06

## 1. 目的与权威

本契约定义 Forget 的 Canonical Authority 边界：持久化操作身份、单调抑制 Fence、依赖清单、Producer Admission/Registration、Barrier 语义、目标确认以及 Canonical Domain 证明。这是领域契约，不是 Wire/API Schema。

- **D 拥有：** Canonical ForgetOperation ID/状态；受影响的 Canonical Target 引用；持久化 ForgetFenceCursor/Generation；依赖清单权威；Producer Registration/Barrier Ledger；Canonical Target 进度；Canonical Domain 抑制证明；在 I 提供治理标准后，将 Lifecycle 转换为 Forgotten。
- **I 拥有：** Principal/授权与撤销策略、Permission Epoch、Retention、Backup/外部副本规则、残余例外批准、全局完成策略和物理擦除要求。D 不得自行授权，也不得宣布全局/物理完成。
- **E 拥有：** Compiler Work Queue/Lease/Retry/DLQ/Replay，以及派生物发布执行。
- **F 拥有：** 在途 Retrieval 取消/最终处理、候选抑制、Cache/Working Set、Index 重建和每个 Index 的 Watermark。
- **G 拥有：** Context Snapshot/Delta/ChangeSet/Delivery Intent 和 Context 协调。
- **H 拥有：** BMCP Wire、Adapter 本地状态、离线重连，以及可信的应用/清除确认。

D 对其他模块动作的引用是强制边界要求，不是在定义这些模块的内部状态机、Wire 字段或实现。

## 2. 术语：三种不同结果

1. **Logical Suppression（逻辑抑制）：** 被覆盖的 Canonical Target 不再可供普通读取、候选生成、引用解析和新发布。它由持久化 Fence 强制执行，并在 Canonical Authority 边界立即生效。抑制不等于删除。
2. **Asynchronous Cleanup（异步清理）：** 每个派生物 Owner 使自己的物化结果失效、移除、重建或隔离，并记录针对具体目标的确认。清理可以重试，也可能保持部分完成。
3. **Physical Erasure（物理擦除）：** 根据 I 的策略和证据规则，从存储、备份、外部接收方或供应商控制系统中不可逆地移除。D 不执行，也不证明物理擦除。

D 的 CanonicalSuppressionComplete 仅表示：D 定义的封闭世界 Producer Barrier 已排空，所有必需的 Canonical Domain Target 均已抑制，或带有 I 明确批准的残余例外。它不表示每个模块都已物理删除字节，也不代表全局 Forget 完成。

## 3. 持久化身份与 Fence

每个被接受的 Forget Request 都获得唯一、不透明、持久化的 ForgetOperationId。客户端重试使用有 Scope 的 Idempotency Key 和规范化 Request Digest：相同 Key/相同 Digest 返回同一 Operation；相同 Key/不同 Digest 属于幂等冲突。Operation 记录准确的 Target TypedObjectRefs、Target Set Digest、ScopeRefs、请求方 ActorRef、I 的授权决策引用/Policy Version、Reason、时间戳、Dependency Inventory ID、Producer Barrier 元数据、逐目标状态和证明引用。不得存储已遗忘的明文内容。

Fence 安装是 Canonical Transaction。D 从 Canonical Forget Authority 分配严格递增的 fence_generation，并持久化：
- ForgetFenceCursor = (fence_scope_key, forget_operation_id, fence_generation, target_set_digest)，其中 `fence_scope_key` 为绑定游标单调 `fence_generation` 序列与目标范围的规范 Scope 分区键；
- 准确覆盖的 Target Identity 和 Version Family，包括之后发现的 Canonical Descendant；
- 生效抑制时间戳和 Fence 安装时的 Canonical Commit Cursor；
- Idempotency Receipt 和可恢复 Outbox Intent。

Generation 永不递减、永不复用，并且在重启/恢复后保留。重叠的 Forget Operation 产生更晚的 Generation；某个 Target 的有效 Fence 是所有适用 Generation 中最大的一个。Fence 作用于 Target Identity/Version Family 及已登记后代，而不只是请求时观察到的精确 Payload Revision。不得通过新建 Memory ID 重新导入相同的已遗忘来源或派生血缘。

每个读取/写入/发布边界都必须根据 Target 和来源血缘检查最新适用 Fence。陈旧缓存 Fence 不够：如果无法确定最新 Fence，受影响 Target 必须 Fail-closed。Worker 的 Admission Generation 只能证明它观察到了什么，不能永久授权其发布。

## 4. 依赖清单与 Producer Registration

### 4.1 封闭世界 Producer Registry

D 为所有获准创建、转换、重放或发布 Canonical Target 派生物的组件维护规范 Producer Class/Registration Ledger。每个模块 Owner 必须在某个 Producer Class 开始处理数据前，注册该类别及其 Work Admission 边界。每个 Work Item 在执行前必须持久化登记，并包含：
- 稳定 Producer/Work ID 和 Producer Class；
- 来源 Canonical 引用及准确 Revision/Lineage；
- Target ScopeRefs 和 Operation/Correlation ID；
- Admission CanonicalCommitCursor 和已观察的 ForgetFenceCursor/Generation；
- Lease/Attempt 身份和 Registration 状态。

当前架构要求登记的 Producer Class 包括：E Compilation/Replay；F Retrieval/Materialization/Index Rebuild；G Context Reconciliation/Snapshot/Delta/Delivery；H Adapter Delivery/Reconnect。这是 Producer 边界清单，不代表 D 实现了这些 Worker。

在 Registration 持久化之前，Producer 不得启动 Work、获取 Lease、排入 Retry/DLQ Replay 或发布派生物。仅插入 Queue 不足以构成 Registration。Work Registration 必须幂等。Ledger 有缺口或 Producer Class 未知时，Barrier 不得关闭。

### 4.2 Fence Snapshot 与 Barrier

Fence 安装必须原子捕获当前 Producer Registration High-water Mark（producer_registration_barrier），并同时捕获 Target Inventory Snapshot/Watermark。该 Barrier 包含 Fence Transaction 之前所有已持久化接纳的 Work Item。Canonical Suppression Proof 形成之前，每项工作都必须获得持久化的终态处置：
- 在 Fence 之前提交/发布，并且所有派生物均已登记且纳入 Dependency Inventory；
- 取消/过期且未发布；
- 被 Fence 抑制/隔离；
- 失败并持久化停放，禁止发布，等待明确恢复。

Lease Timeout 不是 ACK。过期 Lease 必须由 Owner 恢复/协调；在记录终态证据前，Work Item 仍未解决。Producer 不得通过删除 Queue Message 或丢弃 Lease 让自己从 Barrier 中消失。

Fence 安装后，引用已被 Fence 覆盖的 Target/Lineage 的新 Work Registration 必须被拒绝、隔离，或仅作为抑制/清理任务接纳。新任务不能仅因为携带当前 Generation，就发布来自已遗忘来源的派生物。其 Source Lineage 必须重新检查活动和终态 Fence。Producer Class 不得存在未登记的旁路；如果无法证明 Registry 完整，Barrier 必须保持打开。

### 4.3 Register-before-visible 规则

每个派生物在对任何消费者可见之前，都必须登记到 D 的 Dependency Inventory。派生物记录和 Dependency Edge 必须原子提交，或采用等价的持久化 Prepare/Commit 协议，确保失败时派生物不可见。最终 Publish/Commit Gate 必须在昂贵处理完成后、可见性发生前立即重新检查最新适用 Fence。如果 Fence 已推进或覆盖任一祖先，输出必须被抑制/隔离，不能进入 Canonical Read、Index、Cache、Context、Delivery 或 Inference Input。

该规则关闭“扫描已经完成，但迟到输出又出现”的竞争窗口：Fence 前接纳的 Producer Work 会被纳入 Barrier；其输出若没有最终 Fence 检查和预先完成的 Dependency Registration，就不能变为可见。Fence 后接纳的工作不能绕过活动 Fence。Fence 后发现未登记派生物属于 Barrier Integrity Violation：立即抑制它，重新打开/使先前证明失效，记录 Producer Class 缺陷并通知 I/A；绝不能静默把它计为已经覆盖。

## 5. Target ACK 与完成证明

每个 Target ACK 的键为 (forget_operation_id, target_ref, target_owner, target_attempt)，并记录：
- state：discovered | suppression_requested | suppression_confirmed | cleanup_confirmed | failed | unknown | excepted；
- Target Owner 的稳定 ACK ID 和 Contract/Capability Version；
- 已观察的 ForgetFenceCursor/Generation 及准确 Target/Ref Digest；
- 时间戳、Retry/Attempt、Correlation/Causation ID 和结构化错误；
- 该 ACK 覆盖的是 Active Read、Queued Work、In-flight Work、Cache、Index、Snapshot/Delta、Delivery，还是 Adapter 本地受管区域。

ACK 语义不可互换。suppression_confirmed 证明该 Owner 会在其声明边界内阻止暴露或新发布该 Target。cleanup_confirmed 证明该 Owner 声明的清理动作已经完成。两者都不能证明该 Owner 控制域之外的物理擦除。Unknown 和 Timeout 不是成功。对同一 Attempt，ACK 必须单调；重试不得降低已确认的抑制状态。但如果后来发现新的派生物，必须创建新的 Target Entry，并使之前的封闭世界证明失效，直到重新协调。

D 的 Canonical Domain Proof 必须绑定：
1. ForgetOperationId、规范化 Request Digest、Target Set Digest 和最终 Fence Generation；
2. Fence 安装的 CanonicalCommitCursor 和准确受影响 Canonical Ref；
3. Producer Registry Version 和 Producer Registration Barrier High-water Mark；
4. 证明每个 Fence 前已登记 Work Item 均已终结，且每个派生物在可见前均已登记的证据；
5. Dependency Inventory Snapshot 和最终 Reconciliation Watermark/Cursor；
6. 逐目标抑制 ACK，或精确的 I 批准残余例外引用；
7. 不存在未解决的 Producer Registry 缺口、Lease、Retry、DLQ/Replay Item、发布缺口或未知必需 Target；
8. 如果/当 Memory 转为 Forgotten 时，对应的 Canonical Lifecycle Event/Ref；
9. Proof Schema Version、创建时间和审计关联信息。

Proof 不可变且不能反向重建内容：只包含标识符、Digest、状态和引用，不包含已遗忘内容。它只能证明 D 的 Canonical Domain 抑制边界，以及其中列举的已登记 Target ACK。

I 的策略决定全局完成是否要求 Cleanup ACK、离线 Adapter ACK、Backup、外部接收方或物理擦除。例外只有在 I 提供持久化、策略批准的引用时才有效，其中必须包含 Target、Scope、理由、过期/复核条件和残余风险。D 不得自行发明或批准例外。

### 5.1 离线适配器活性逃生与重连 Fence-out

在活跃遗忘操作期间，当已登记交付适配器持续离线或不可达且超过策略超时窗口时，D 严禁静默丢弃目标、伪造 `suppression_confirmed` 或 `cleanup_confirmed`，亦严禁自行审批例外。活性逃生与重连闭环必须遵循严格的 H/I/D 职责切分：

1. **D 侧上报升级**：D 保留该适配器当前的非终态未完成状态（`discovered`、`suppression_requested`、`suppression_confirmed`、`failed` 或 `unknown`），并将阻塞目标上报至 I。
2. **`PermissionEpoch` 严格单调递增（I 权威）**：I 吊销离线适配器的活跃凭据与租约集合，并严格单调推进 `PermissionEpoch`，满足 `revocation_permission_epoch > prior_i_permission_epoch`，确保全部旧凭据与离线缓存严格满足 `epoch < revocation_permission_epoch`。上述数值比较仅在两个 epoch 由同一 `issuer` 签发、属于同一 `policy domain` 且绑定相同授权范围（authorization scope）时有效；严禁跨 issuer、policy domain 或授权范围直接比较 epoch 数值。撤销完成必须由该精确 issuer/domain/scope 绑定下的权威撤销事件序列（authoritative revocation event sequence）及其连续应用高水位（contiguous applied high-water mark）确立；纯数值 epoch 比较本身绝不得作为撤销完成证据。任何身份不匹配、事件缺失/不完整、序列缺口或高水位不足/不连续均必须 fail-closed，且不得恢复交付。（依据 §10，`PermissionEpoch` 与 `ForgetFenceGeneration` 属于不同类型命名空间。）
3. **残余例外记录（I 权威，线协议无关）**：I 签发经审批的残余例外记录并引用已吊销凭据/租约集合。具体线协议字段名由下游接口契约定义，本领域契约仅规定必选语义要素：
   - 目标适配器标识；
   - 已吊销凭据/租约集合；
   - 吊销后 `PermissionEpoch`；
   - 遗忘操作标识与 `ForgetFenceGeneration`（围栏代次）；
   - 残余风险说明及复审与重连条件。
4. **D 闭世界解死锁转移**：D 校验 I 审批的残余例外引用后，允许目标从任意非终态未完成状态（`discovered`、`suppression_requested`、`suppression_confirmed`、`failed` 或 `unknown`）单调转为 `excepted`。同一 `fence_generation` 下的后续失败重试绝不得将 `excepted` 回退为 `discovered`、`suppression_requested`、`suppression_confirmed`、`failed` 或 `unknown`，亦不得清空残余例外引用。
5. **重连 Fence-out 与 TOCTOU 闭合（H/I/D 切分）**：
   - **H 入口边界强制执行**：H 的 BMCP 入口边界拒绝旧凭据、旧 `PermissionEpoch` 请求（`epoch < revocation_permission_epoch`）与迟到 `Applied` ACK。迟到 `Applied` ACK 仅归档为历史证据，严禁恢复目标状态或回滚围栏。
   - **重认证后保持入口隔离**：即使设备使用新 I 凭据完成重认证，H 仍须保持入口隔离，阻止其经由正常同步或上下文通道复用陈旧本地受管区缓存、Snapshot 或 Delta。
   - **对账与 I/D 权威校验**：设备必须拉取最新 D `ForgetFenceCursor`、彻底清除本地陈旧受管区，并提交绑定完整权威 `ForgetFenceCursor` 的 Reconciliation Attestation，其中必须包含精确的 `fence_scope_key` 与目标集合摘要（target-set digest）。`fence_generation` 仅允许在完全相同的 `fence_scope_key` 与目标范围内比较；严禁将跨 scope 的 generation 比较用作对账完成证据。**由 I 与 D 权威校验**完整游标身份，并确认所证明代次在同一 scope 内不落后于当前权威游标。任何 scope/目标不匹配、游标字段缺失或绑定无法验证均必须 fail-closed；若期间同 scope 内推进了新围栏代次，H 必须保持隔离并要求重新对账，闭合 TOCTOU 竞态。
   - **解除隔离与审计闭环**：仅当 I/D 权威校验通过后，H 方可解除入口隔离，并向 D 与 I 追加重连闭环审计记录。

### 5.2 多存储清理 Barrier 与 RESTORE_FENCED 跨库重放边界

#### 闭世界多存储清理 Barrier

D 侧多存储清理 Barrier 严格采用 `10-storage-consistency` §1.2 定义的五个逻辑域：**D1** = `primary_canonical`（主规范存储），包含内部子表面 **D1.b** `context_version_store`；**D2** = `fts5`（全文投影）；**D3** = `vector_index`（向量投影）；**D4** = `event_store`（事件/审计存储）；**D5** = `external_carrier`，并纳入本次操作全部已登记的交付适配器。D1.b 是 D1 的内部子表面，绝非独立 `DomainId`，不产生独立域回执，也不引入独立锁级别（lock rank）。

每次 Forget/Restore 操作必须在操作准入时固定其精确参与者集合。该集合必须包含必需的 D1–D5 参与者，以及本次操作登记到 D5 的全部交付适配器；在重试或恢复期间不得缩减或静默变更。每个必需参与者均必须提供身份与操作绑定有效完成证据。任一必需参与者或证据缺失、无效、未决或不属于冻结的参与者集合时，整体操作不得报告完成（fail-closed）。

- 仅完成主规范存储清理绝不得宣告多存储清理 Barrier 完成。
- 给定 `fence_generation` 下，仅当每个已登记必需存储域均持久化记录以下二选一结果时，D 侧多存储清理 Barrier 方可达成：
  - `cleanup_confirmed`：由所属存储域依据 `10-storage-consistency` 证明针对目标遗忘项的域级清理义务已满足，且其规范状态与派生投影中无已遗忘数据残留或可见；或
  - 合法的 I 审批 `excepted` 引用（含 §5.1 离线适配器活性逃生，且不剥夺 I 对其他场景审批例外的策略权）。
- 全局遗忘完成（Global Forget Completion）与例外适用范围仍由 I 策略最终裁定。
- 未登记存储域的上报必须拒绝。
- 同一 `fence_generation` 下，`cleanup_confirmed` 与 `excepted` 不得在重试中回退。

`fence_generation` 比较与清理证据均严格限定于操作绑定的精确 `fence_scope_key` 和目标集合摘要；其他 scope 的 generation 不得满足本 Barrier。

#### `RESTORE_FENCED` 五阶段跨库恢复边界

跨库备份恢复与灾备遵循四方架构职责边界：**Storage 与恢复运行时**依据 `10-storage-consistency` 执行存储层恢复、对账与域级清理并上交域级证明；**H** 强制入口 fail-closed 隔离；**D** 提供权威遗忘围栏与游标断言；**I** 提供权威 `PermissionEpoch` 与防回滚锚点校验。严禁未经完整跨存储域对账的单库替换或部分域提前激活。

恢复严格按以下五个有序阶段推进：

1. **`RestoreFenced`**：在任何目标存储域发生变更或激活前，恢复流程依据 `10-storage-consistency` 进入持久化隔离态，H 对所有正常业务读、写与发布 fail closed，防止崩溃后发生误激活或脑裂。
2. **`ParticipantsReconciled`**：要求全部已登记必需存储域参与者到齐，若任一必需参与者依据 `10-storage-consistency` 存在未达终态的跨存储域恢复结果，则 fail closed。
3. **`ForgetReplayed`**：激活前向主规范存储、派生全文与向量检索投影及全部已登记必需存储参与者幂等重放全部权威 `Memory` 与 `Version` 遗忘围栏，并满足 `10-storage-consistency` 定义的域级清理义务。
4. **`AuthorityVerified`**：复核经认证的防回滚锚点绑定（锚点标识、权威 D 围栏代次与规范提交游标、权威 I `PermissionEpoch`），并核验全部已登记存储域均无已遗忘残留条目。**失败迁移**：若权威复核失败（例如恢复期间 D 或 I 推进了新的围栏代次或 `PermissionEpoch`，或检测到残留已遗忘条目），恢复必须 fail closed 保持隔离状态，并回环至 `ForgetReplayed`（阻断激活直至重新对账通过）。
5. **`Active`（受控激活）**：仅当第 1–4 阶段全部成功并依据 `10-storage-consistency` 持久化后，方可解除入口隔离并恢复正常服务。

**崩溃续跑不变量**：任意非 `Active` 阶段的崩溃续跑都必须幂等，且推进前必须重新校验全部已登记必需存储域参与者到齐，防止空或残缺参与者集合绕过对账与遗忘重放。

**与存储恢复门禁的显式映射**：上述五个领域阶段构成架构生命周期；其存储层完成门禁映射至 `10-storage-consistency` 如下：第 4 阶段记录持久化 `COMMIT` 决策及其 Witness seal；第 5 阶段仅在全部激活回执与最终 Witness 校验通过后持久化并回读 durable `READY`；参与者 gate release 期间全局准入 Barrier 始终保持 `DENY`；仅在五个 release 回执均持久化回读后，才可通过最终 Barrier CAS 开启可见性。任何回执、seal、`READY` 记录缺失，或 CAS 失败/过期，均必须保持恢复围栏。

**分层边界声明**：具体存储引擎与恢复执行机制（包括备份与恢复流程、恢复/引导状态持久化机制、跨库事务对账实现、物理清理与空间回收、物理验证证明以及跨库见证模式）均归属存储一致性规范（`10-storage-consistency`），本文仅定义 D 侧实现无关的领域与恢复不变量。

## 6. 必需竞争矩阵与边界要求

| 竞争场景/子系统 | D Canonical 要求 | Owner 模块执行义务 | 失败结果 |
|---|---|---|---|
| E 排队中的 Compiler Work | Queue Admission 和 Work Registration 必须先于执行；Fence Inventory 包含排队任务 | E 在 Dequeue/Lease 前，以及 Canonical Proposal/Commit 前检查 Fence | 取消/隔离；直到终态前 Barrier 保持打开 |
| E 已租用/在途 Work | Lease/Work ID 必须在 Fence 前 Barrier 中；最终 Publish Gate 重新检查 Fence | E 在 Extraction/Consolidation 后、派生物登记/提交前立即检查 | 抑制输出；将发现的 Target 登记为 Blocked；不得 Canonical 可见 |
| E Retry/Scheduler/DLQ/Replay | 每次 Retry/Replay 都是链接原始来源血缘的已登记 Work Item | E 携带原 Source Ref/Fence Context；每次 Retry/Replay 都重新授权并检查 Fence | 拒绝/隔离陈旧 Replay；Retry 不能续期发布权 |
| F 在途 Retrieval | Request/Source Ref 和活动执行都由 Producer Registration 覆盖 | F 在最终候选/结果输出前重新检查 Fence，而不是只在 Query 开始时检查 | 丢弃受影响候选；按 F 定义将响应标记为 Incomplete/Blocked |
| F Cache / Working Set | Cache/Materialization Target 纳入 Dependency Inventory | F 在 Cache Read/Write 检查 Fence；Key/Invalidation 包含 Fence Generation 和 Scope/Policy Context | Cache Miss/Deny；不得返回陈旧条目 |
| F Index Rebuild | Rebuild Job/Output Generation 已登记；IndexWatermark 不是 Forget Proof | F 在 Segment Publish/Swap 和 Candidate Generation 前检查 Fence；从 Canonical Snapshot + Replay 重建 | 不发布陈旧 Segment；隔离/重建；Watermark 不得越过未解决 Commit 缺口 |
| G Context Snapshot/Delta/ChangeSet | Context Ref 和待处理变更必须可发现 | G 对受影响引用写 Tombstone、使 Snapshot/Delta 失效并提交新的安全 ContextVersion | 旧不可变 Snapshot 仅供审计；绝不作为当前版本提供 |
| G Prepared/Delivered Work | Pending Delivery 已登记并绑定准确 ContextVersion | G 尽可能取消/Supersede，并在 Delivery 前立即检查 Tombstone/Fence | Delivery 保持 Pending/Unknown/Superseded；不得迟到提升 Applied |
| H Adapter 在线 Delivery | Adapter/Session 是已登记派生目标；D 不定义 Wire 字段 | H 消费 Fence/Revocation 并返回其拥有的 ACK | 抑制受管区域；缺失 ACK 保持 Unknown |
| H Adapter 离线重连 | 离线 Adapter 仍是未解决目标；Offline 不等于成功 | H 认证并协调最新 Fence，丢弃陈旧 Snapshot/Delta，应用安全状态并在复用前证明 | 不得复用缓存 Context；在 H 的标准满足前保持 Unknown/Blocked |
| 离线适配器重试 / 迟到 `Applied` ACK vs. I 审批 `excepted` 转移及纪元范围/撤销高水位绑定（BMCP / I / D） | 校验 I 审批的残余例外引用后，允许目标从 `discovered`、`suppression_requested`、`suppression_confirmed`、`failed` 或 `unknown` 单调转为 `excepted`；同一 `fence_generation` 下后续重试绝不得回退 `excepted` 或清空残余例外引用。 | I 在完全相同的 `(issuer, policy domain, authorization scope)` 绑定内吊销活跃凭据/租约集合并严格推进 `revocation_permission_epoch > prior_i_permission_epoch`，通过权威撤销事件序列及其连续应用高水位确立撤销完成（绝不以纯数值比较替代），并签发线协议无关的残余例外记录；H 拒绝 `epoch < revocation_permission_epoch` 请求，并将迟到 `Applied` ACK 仅归档为历史证据，严禁恢复状态或回滚围栏。 | 缺失或无效 I 例外将阻断 `excepted` 转移；跨 issuer/domain/scope 纪元比较、撤销事件缺失/不完整、序列缺口或非连续/不足高水位均 fail-closed 并阻断交付恢复；旧纪元请求在 H 入口 fail-closed 拒绝；迟到 `Applied` ACK 仅归档，不改变目标状态亦不回滚围栏。 |
| 重连 Reconciliation Attestation vs. 并发 `ForgetFenceCursor` 推进或游标 Scope/摘要失配（H / I / D） | 暴露完整权威 `ForgetFenceCursor = (fence_scope_key, forget_operation_id, fence_generation, target_set_digest)`，并与 I 共同权威校验适配器证明与精确 `fence_scope_key` 及 `target_set_digest` 匹配且同 scope 内 `fence_generation` 不落后于当前权威游标；禁止跨 scope 比较代次；校验通过后记录重连闭环审计。 | H 在设备使用新 I 凭据重认证后保持入口隔离（阻止复用陈旧本地受管区缓存、Snapshot 与 Delta），要求设备清除陈旧受管区并提交绑定完整权威 `ForgetFenceCursor` 的 Reconciliation Attestation，仅在 I/D 权威校验通过后解除隔离并向 D 与 I 追加审计记录。 | 同 scope 证明代次落后、`fence_scope_key` 或 `target_set_digest` 失配、跨 scope 代次比较、游标字段缺失或绑定无法验证均 fail-closed，H 保持入口隔离并强制基于最新权威 `ForgetFenceCursor` 重新对账。 |
| 主存储 `cleanup_confirmed` vs. 滞后派生投影、未登记存储域上报或跨 Scope 清理 Barrier（Storage / D / I） | 在操作准入时冻结精确的 D1–D5 及已登记 D5 交付适配器参与者集合且重试/恢复期间不得缩减；严禁仅凭主规范存储 `cleanup_confirmed` 宣告多存储清理 Barrier 完成；要求每个已登记必需存储域均持久化绑定精确 `fence_scope_key`、`target_set_digest` 与 `fence_generation` 的 `cleanup_confirmed` 或合法 I 审批 `excepted` 引用；拒绝未登记存储域与跨 scope 代次上报；禁止重试回退。 | 各已登记存储域依据 `10-storage-consistency` 完成其域级清理与证明义务后上报绑定身份与操作的 `cleanup_confirmed`；I 最终裁定全局遗忘完成与例外适用范围。 | 在全量冻结已登记必需存储域持久化合法同 scope `cleanup_confirmed` 或 `excepted` 前，多存储清理 Barrier 保持未达成；未登记存储域上报、缩减参与者集合以及跨 scope 或摘要失配的 `fence_generation` 证明均被拒绝（fail-closed）；全局遗忘完成受 I 策略阻断。 |
| `RESTORE_FENCED` 激活 vs. 恢复中途崩溃、参与者缺失、D/I 权威推进或存储 `COMMIT`/seal/`READY`/release 回执/CAS 故障（Storage / H / D / I） | 为 `ForgetReplayed` 与 `AuthorityVerified` 提供权威 `Memory`/`Version` 遗忘围栏及规范提交游标断言；要求任意非 `Active` 阶段崩溃续跑均重验全量已登记必需存储域参与者到齐，且禁止未协调的单库或部分域激活。 | Storage/恢复运行时依据 `10-storage-consistency` 强制持久化 `RestoreFenced` 隔离、在 `ParticipantsReconciled` 完成参与者对账、在 `ForgetReplayed` 幂等重放围栏、第 4 阶段持久化 `COMMIT` 决策与 Witness seal、第 5 阶段在全部激活回执与最终 Witness 校验通过后持久化并回读 durable `READY`、在全局准入 Barrier 保持 `DENY` 下释放参与者门禁、且仅在五个 release 回执均持久化回读后通过最终 Barrier CAS 开启可见性；H 在第 1–4 阶段强制入口 fail-closed 隔离。 | `ParticipantsReconciled` 遇未决参与者恢复结果或缺失已登记参与者即 fail closed；`AuthorityVerified` 失败（D 围栏/I `PermissionEpoch` 推进或检出残留已遗忘条目）则 fail closed 保持隔离并回环至 `ForgetReplayed`；任何缺失或损坏的 `COMMIT` 决策、Witness seal、`READY` 记录、五个域中任一缺失或失配的 release 回执，或失败/过期的最终 Barrier CAS，均使全局准入 Barrier 保持 `DENY` 并阻断进入 `Active`。 |
| 迟到 Applied ACK | 迟到 ACK 不得覆盖更新的 Fence 或恢复陈旧 Target | G/H 拒绝对当前状态应用陈旧 Target Version；只保留为历史证据 | 记录迟到证据；不得复活或回滚 Head |
| Backup / 外部副本 | 清单/ACK 要求由 I 定义；D 记录发现的 Target/Ref | I 和指定 Owner 执行 Retention、Backup 和外部接收方策略 | D 不得声称物理删除；全局完成仍由 I 拥有 |
| 并发 Canonical Write | Fence 与写入 Gate 必须针对相同 Target Lineage 串行化 | D 在 Canonical Transaction Commit 时检查最新 Fence | 拒绝/隔离写入；不得出现 Fence 后可见派生物 |

## 7. Operation 状态与 Lifecycle 分离

ForgetOperation 状态不是 Memory Lifecycle。D 的 Operation 阶段包括 Requested、FenceEstablished、InventoryOpen、BarrierDraining、TargetReconciliation、CanonicalSuppressionComplete、Blocked 和 Failed。Memory Lifecycle 仍然是 Candidate、Consolidated、Active、Superseded、Archived 或 Forgotten。“Forgetting”不是 Memory 状态。只有当 I 的适用策略标准满足时，才追加独立的 Canonical Lifecycle Event，将 Memory 转为 Forgotten；该事件本身不是物理擦除证据。

### 7.1 ForgetOperation D/I 双层权威映射与非法状态迁移拒绝矩阵

D 域操作阶段（`Requested → FenceEstablished → InventoryOpen → BarrierDraining → TargetReconciliation → CanonicalSuppressionComplete`，以及运行态 `Blocked` 与 `Failed`）与 I 域全局状态（`09-security-governance/forget-retention-backup-and-erasure-policy.md` §3 与 §21）遵循下表所示双层权威映射，明确体现细粒度 I 域全局状态向 D 域操作阶段的多对一投影关系，并严格区分 D 域局部规范抑制完成与 I 域全局完成边界。D 域顺序（`Requested → FenceEstablished → InventoryOpen`）MUST NOT 被颠倒，且 D 域 `Blocked` MUST NOT 被视为 I 域全局终态。

| 顺序 | D 域操作阶段（`01` §7） | I 域高层摘要（`09` §3） | I 域 §21 全局状态枚举（`09` §21） | 跨层顺序与枚举归属消歧说明 |
|---|---|---|---|---|
| 1 | `Requested` | `Requested` → `Authorized` | `Requested` | `Authorized` 属于 §21 `Requested` 退出条件中的鉴权准入里程碑（尚未建立 D 域围栏），非独立 §21 枚举态。 |
| 2 | `FenceEstablished` | `SuppressionCommitted`（与 I 面 `InventorySealed` 并发推进） | `InventorySealed` → `SuppressionEstablished`（非 §21 枚举成员的 `09` §3.1 等待子状态：`SuppressionPending`） | 遵循 D 域先围栏后盘点顺序（`Requested → FenceEstablished → InventoryOpen` MUST NOT 被颠倒）。在 I 面（`09` §21）中，I 域须先签署全局目标清单封存（`InventorySealed`）（未签署 `InventorySealed` 前绝不得进入 `SuppressionPending`），随后进入中间态 `SuppressionPending`（`09` §3.1），直至 D 域提交 `FenceEstablished` 且全部强制读/派生/投递边界确认围栏可见后，方进入 `SuppressionEstablished`。 |
| 3 | `InventoryOpen` | `InventorySealed`（I 域全局目标清单封存；区别于 D 域围栏后依赖盘点） | `InventorySealed` → `SuppressionEstablished`（围栏确认未就绪前处于非 §21 枚举的 `09` §3.1 等待子状态 `SuppressionPending`） | D 域严格在 `FenceEstablished` 之后进入 `InventoryOpen`，在围栏保护下盘点规范后代与围栏前生产者依赖。`InventoryOpen` 区别于 I 域全局目标清单封存 `InventorySealed`（后者在 `09` §21 中先于 `SuppressionEstablished`）；两平面各自局部顺序均不得颠倒，且须在 D 域 `InventoryOpen` 与 I 域 `SuppressionEstablished` 均满足后方可进入 `BarrierDraining` / `BarrierPending`。 |
| 4 | `BarrierDraining` | `CleanupInProgress` | `BarrierPending` | 等待在途读写与围栏前派生任务（lease、retry、DLQ）排空。 |
| 5 | `TargetReconciliation` | `CleanupInProgress` | `TargetCleanupPending`、`ExternalCopyPending`、`BackupPending` | 多对一（I→D）映射：D 域单一 `TargetReconciliation` 阶段涵盖 I 域 `TargetCleanupPending`（本地衍生目标）、`ExternalCopyPending`（外部副本）与 `BackupPending`（备份载体）三类对账状态。 |
| 6 | `CanonicalSuppressionComplete` | `CompletionEvaluated` → `Completed` / `CompletedWithPolicyException` | `CompletionEvaluated`、`Completed`、`CompletedWithPolicyException` | 多对一（I→D）映射：`CanonicalSuppressionComplete` 仅代表 D 域局部规范抑制完成，不等于 I 域全局完成；I 域须在 `CompletionEvaluated` 独立聚合跨域衍生目标、外部副本与备份证据，并通过 `09` §22 全局完成硬阻断检查后，方可收敛至全局 `Completed` 或 `CompletedWithPolicyException`。 |
| 7 | `Blocked`（D 域运行态阻断阶段） | 非 I 域全局终态（仅作为 D 域受阻信号关联 `CleanupInProgress` / `Reopened` 挂起） | 关联非终态挂起：`ExternalCopyPending`、`BackupPending`、`Reopened` | `Blocked` 是 D 域运行态阻断阶段，不直接等价或映射为 I 域全局终态；其退出路径须按 `01` 解除阻断或显式升级为 `Failed`。`Reinstatement — DECIDED` 维持 Phase 1 禁止静默恢复。 |
| 8 | `Failed` | `Failed` / `Cancelled` | `Failed`（含准入前 `Rejected`） | `Cancelled` 为 `09` §3 行政中止/撤回别名，在 §21 中统一收敛为 `Failed` 或准入前 `Rejected` 并记录不可擦除审计。 |

**中间态 `SuppressionPending` 与跨层偏序同步不变量：**
- **非 §21 枚举中间子状态 `SuppressionPending`（`09` §3.1，非独立 §21 枚举成员）：** 位于 §21 `InventorySealed` 与 `SuppressionEstablished` 之间的非终态等待窗口，严格在 I 域签署并持久化确立有效 `InventorySealed` 之后进入，表示 D 域 `FenceEstablished` 提交或任一强制读/派生/投递边界的围栏可见性确认尚未就绪。缺失、无效、无法验证或未签署的清单封存证据 MUST 阻断进入 `SuppressionPending`（fail-closed）；在 `SuppressionPending` 期间，I 域 MUST NOT 进入 `SuppressionEstablished`。
- **清单语义区分：** I 域 `InventorySealed`（`09` §21）用于在全局抑制确认前封存全局目标域清单；D 域 `InventoryOpen`（`01` §7）用于在 `FenceEstablished` 之后开启规范围栏后依赖盘点。二者属于不同跨层里程碑，MUST NOT 一一等同。
- **跨层偏序同步不变量：** D 平面严格维持 `Requested → FenceEstablished → InventoryOpen → BarrierDraining`（`FG-MAP-NEG-01`），I 平面严格维持 §21 枚举序列 `Requested → InventorySealed → SuppressionEstablished → BarrierPending`（`09` §21；在围栏与强制边界确认就绪前，于 `InventorySealed` 与 `SuppressionEstablished` 之间保持非 §21 枚举的 §3.1 等待子状态 `SuppressionPending`）。鉴权通过（`Requested` 退出）后，D 域 `FenceEstablished` 与 I 域 `InventorySealed` 构成跨层偏序关系（互不颠倒各自平面局部顺序），并由两道强制同步栅栏汇聚：（1）I 域仅在签署并持久化确立有效 `InventorySealed` 后方可进入 `SuppressionPending`（对缺失、无效、无法验证或未签署的封存证据一律 fail-closed 拒绝），且仅在有效 `InventorySealed` 已签署、D 域 `FenceEstablished` 已提交并收齐全部强制边界抑制确认后方可进入 `SuppressionEstablished`；（2）仅当 D 域 `InventoryOpen` 与 I 域 `SuppressionEstablished` 均达成后，方可进入 `BarrierDraining` / `BarrierPending`。

**机检非法状态迁移拒绝矩阵：**

| 用例 ID | 输入状态 / 前置条件 | 非法迁移 / 违规条件 | 预期 Fail-Closed 结果 |
|---|---|---|---|
| `FG-MAP-NEG-01` | D 阶段 `Requested`（尚未提交围栏） | 跳过 `FenceEstablished` 直入 `InventoryOpen` 或颠倒二者顺序 | 拒绝迁移；保持 `Requested` 并审计记录围栏顺序违规。 |
| `FG-MAP-NEG-02` | D 阶段 `Blocked` | 将 `Blocked` 直接映射为 I 域全局终态 `Completed` 或 `CompletedWithPolicyException` | 拒绝完成；保持非终态挂起（`ExternalCopyPending` / `BackupPending` / `Reopened`）直至解除阻断或升级为 `Failed`。 |
| `FG-MAP-NEG-03` | `MemoryLifecycle = Active` 且存在在途 `ForgetOperation` | 将“Forgetting”写入 `MemoryLifecycle` 或将 D 操作阶段混入 `MemoryLifecycle` | 拒绝变更；维持 `MemoryLifecycle` 与 `ForgetOperation` 严格正交。 |
| `FG-MAP-NEG-04` | `MemoryLifecycle = Forgotten` 或 I 域 `Completed` | 未追加新 Revision 与新 provenance 即静默改回 `Active` | Fail-Closed 拒绝恢复；强制遵循 append-only 恢复策略（`09` §21 `Reinstatement — DECIDED`）。 |

## 8. 接口、故障、幂等与可观测性

- **Producer Registration Contract：** D 拥有领域契约；E/F/G/H 是 Producer；D Dependency/Barrier Ledger 和 I Completion Evaluator 消费该契约。必须提供稳定 Work ID、Source Ref/Revision、ScopeRefs 和已观察 Fence。Retry 保留 Work Identity/Lineage，或创建关联 Attempt；不得无登记 Replay。
- **Target ACK Contract：** D 定义领域含义；E/F/G/H 产生 Owner 专属证据；I 决定必需 Target Class 和例外策略。相同 ACK ID/Digest 必须幂等；冲突证据应拒绝并审计。
- **故障行为：** 无法获取最新 Fence 时，对受影响 Target Fail-closed；未知 Target/Producer/Lease/Gap 阻止 Barrier 关闭。部分工作可恢复。绝不把 Timeout 转成成功。
- **可观测性：** Operation ID、Fence Generation、Target Set Digest、Producer Registration High-water、开放 Work 数量、Dependency Inventory Cursor、Target 状态数量、迟到派生物数量、Barrier 年龄、阻塞原因和 Correlation/Causation。不得记录已遗忘 Payload。

## 9. 一致性测试（设计验收；尚未执行）

1. Forget 与 Canonical Write 竞争：只有一个串行化顺序获胜；Fence 获胜则拒绝写入；Write 获胜则派生物已登记并纳入 Barrier。
2. 排队、已租用、Retry、DLQ 和 Replay 的 Compiler Work 在 Fence 后都不能发布；全部能在 Registration Ledger 中找到。
3. Fence 后才完成 Extraction 的迟到 Compiler Output，必须在登记/可见前隔离，不能创建可读取 Canonical Asset。
4. 在 Query 开始后、Response 最终确定前安装 Fence，必须抑制 Runtime 在途结果和 Cache Hit。
5. Index Rebuild 在 Fence 后不能交换陈旧 Segment；Watermark 不代表抑制或清理。
6. G Snapshot/Delta 和 Prepared/Delivered Context 在 Fence 后不得重新应用；迟到 Applied Evidence 不得重新激活。
7. 离线 Adapter 重连后，必须先协调最新 Fence 再使用缓存 Context；无 ACK 意味着 Unknown。
8. Producer Registration 缺口、过期且未恢复的 Lease、未知 Target 或缺失 ACK 都会阻止 Barrier 关闭。
9. Fence 后尝试从已遗忘祖先登记派生物，即使提交最新 Generation 也必须拒绝/隔离。
10. 重复 Forget Request 返回相同 Operation；相同 Idempotency Key 配不同 Target Digest 时冲突。
11. 迟到的未登记派生物使既有 Proof 失效并重新打开协调；不得静默成功。
12. Proof 不包含已遗忘明文，也不声称 Backup/Provider 已物理擦除。
13. **离线适配器活性逃生、`PermissionEpoch` 严格推进与 `excepted` 单调保持**：
    - 构造已登记适配器持续不可达超过策略超时的场景，验证 I 吊销其活跃凭据/租约集合并严格推进 `revocation_permission_epoch > prior_i_permission_epoch`，且签发的例外记录包含全部必选语义要素（目标适配器标识、已吊销凭据/租约集合、吊销后 `PermissionEpoch`、遗忘操作标识与 `ForgetFenceGeneration`、残余风险及复审/重连条件）。
    - 验证 D 从 `discovered`、`suppression_requested`、`suppression_confirmed`、`failed` 或 `unknown` 单调转为 `excepted`，同一 `fence_generation` 下后续失败重试既不回退 `excepted` 也不清空残余例外引用，且 H 拒绝 `epoch < revocation_permission_epoch` 请求并将迟到 `Applied` ACK 仅归档为历史证据。
14. **重连 Fence-out 与 `ForgetFenceCursor` 推进下的 TOCTOU 闭合**：
    - 构造曾转为 `excepted` 的适配器使用新 I 凭据重认证的场景，验证 H 保持入口隔离并阻止复用陈旧本地受管区缓存、Snapshot 或 Delta。
    - 在其 Reconciliation Attestation 完成校验前推进 D 的 `ForgetFenceCursor`，验证 I/D 权威校验拒绝落后代次、保持隔离并强制重新对账；仅当提交不落后于当前权威 `ForgetFenceCursor` 的证明并通过 I/D 校验后，H 方可解除隔离并向 D 与 I 追加重连闭环审计记录。
15. **闭世界多存储清理 Barrier 与未登记存储域拒绝**：
    - 验证仅主规范存储记录 `cleanup_confirmed`、而任一其他已登记必需存储域（派生全文/向量检索投影、事件/审计历史存储、上下文版本与交付状态存储或已登记交付适配器）尚未具备 `cleanup_confirmed` 或合法 I 审批 `excepted` 引用时，D 侧多存储清理 Barrier 不得达成。
    - 验证未登记存储域上报被拒绝、同一 `fence_generation` 下重试不回退 `cleanup_confirmed` 与 `excepted`，且全局遗忘完成仍由 I 策略最终裁定。
16. **`RESTORE_FENCED` 五阶段恢复、`AuthorityVerified` 回环与崩溃续跑参与者重验**：
    - 验证恢复流程依据 `10-storage-consistency` 在任何目标存储域变更或激活前进入持久化 `RestoreFenced` 隔离（由 H 对所有正常读、写与发布 fail closed），拒绝未协调的单库或部分域激活，在 `ParticipantsReconciled` 阶段遇未决参与者恢复结果或缺失已登记参与者时 fail closed，并在 `ForgetReplayed` 阶段幂等重放全部权威 `Memory` 与 `Version` 遗忘围栏。
    - 在 `AuthorityVerified` 阶段注入并发 D 围栏代次或 I `PermissionEpoch` 推进（或残留已遗忘条目），验证恢复 fail closed 并回环至 `ForgetReplayed` 而不进入 `Active`（受控激活）；在每个非 `Active` 阶段注入崩溃，验证续跑幂等且推进至 `Active`（受控激活）前重新校验全部已登记必需存储域参与者到齐。
17. **负向 `PermissionEpoch` 绑定与撤销高水位连续性校验**：
    - 注入不同 `issuer`、不同 `policy domain` 或不同授权范围（authorization scope）间的 `PermissionEpoch` 数值比较，验证该比较被 fail-closed 拒绝，不得确立撤销完成或授权恢复交付。
    - 注入仅有数值推进而无权威撤销事件序列证据的场景，以及在绑定 `(issuer, policy domain, authorization scope)` 下注入撤销事件缺失/不完整、序列缺口或非连续/不足应用高水位，验证每种场景均 fail-closed 并阻断交付恢复。
18. **负向 `ForgetFenceCursor` 身份失配与跨 Scope 比较拒绝**：
    - 提交包含失配 `fence_scope_key`、失配 `target_set_digest`、缺失游标字段、无法验证绑定，或来自不同 `fence_scope_key` 的相等/更高 `fence_generation` 的重连 Reconciliation Attestation，验证 I/D 权威校验 fail-closed 拒绝，H 保持入口隔离且不产生重连闭环审计记录。
19. **负向跨 Scope 多存储清理 Barrier 与参与者集合变更拒绝**：
    - 提交来自其他 `fence_scope_key` 或绑定不同 `target_set_digest` 的相等/更高 `fence_generation` `cleanup_confirmed` 证明，验证 D 拒绝该上报且目标 scope 的多存储清理 Barrier 保持未达成。
    - 在重试或恢复期间尝试从准入冻结的参与者集合中剔除或篡改任一已登记 D1–D5 参与者或已登记 D5 交付适配器，或提交缺失有效身份/操作绑定的完成证据，验证 Barrier fail-closed 阻断完成上报。
20. **负向 `RESTORE_FENCED` 存储门禁故障保持 `DENY` 校验**：
    - 在恢复流程中分别注入五类存储层门禁故障：(a) 第 4 阶段 `COMMIT` 决策缺失或未持久化，(b) Witness seal 缺失或无效，(c) 第 5 阶段 durable `READY` 缺失或回读校验失败，(d) 五个域的 gate release 回执缺失任一或操作绑定失配，以及 (e) 最终全局准入 Barrier CAS 失败或过期。验证在每类故障下全局准入 Barrier 均严格保持 `DENY`、可见性不得开启，且恢复保持围栏隔离（fail-closed）。

**验收状态：** 语义已定义；实现一致性、I 策略批准和 E/F/G/H 执行证据仍为 OPEN。本文不代表 INT-P0-03 已在全局关闭。

## 10. Phase 3.5 操作级原子性契约

[forget-fence-operation-and-publication-gate.md](../03-memory-brain/forget-fence-operation-and-publication-gate.md) 对 CR-P1-01 / D-REV-P1-003 的 D 语义具有规范效力。它细化但不削弱上文 §§3–9。

规范操作包括 RegisterProducerClass、RegisterProducerWork、InstallForgetFence、CaptureProducerRegistrationHighWater、RegisterDerivedDependency、PublishDerivedIfFenceCurrent、CompleteProducerWork、ResolveProducerWork 和 ReconcileForgetBarrier。其输入、输出、幂等键、错误结果和线性化点均在 Operation Contract 中定义。

### 10.1 强制串行化规则

RegisterProducerWork 和 InstallForgetFence 必须共享一个可线性化排序域。如果 Registration 先提交，其 ProducerRegistrationSequence 必须小于或等于 Fence 捕获的不可变 High-water，并纳入 Barrier。如果 Fence 安装先提交，则针对被覆盖来源的普通派生物 Admission 必须被拒绝/隔离，或明确限制为 Cleanup-only。禁止存在“已 Accepted 但未被 Barrier 捕获，却仍可能发布”的 Work Item。

### 10.2 强制可见性规则

Dependency Registration 必须先于可见性持久化。PublishDerivedIfFenceCurrent 必须在同一个外部可观察的原子/线性化边界上，校验完整 Dependency Set、Work/Attempt Identity、最新适用 ForgetFence，以及 I 当前的 PermissionEpoch；该边界同时将 Artifact 从 Private 改为 Visible。独立的 Check-then-write 或未协调的 Gate Token 不够。结果不明确时，Artifact 必须保持 Private，直到 ResolveProducerWork 确认已提交结果。

### 10.3 证据与类型分离

Publication Evidence 必须绑定 WorkItemId/AttemptId、ProducerClass、来源 MemoryVersion/Revision、ScopeRefs、RegistrationReceipt、已观察及权威 ForgetFenceCursor、PermissionEpoch 和 I Decision Reference、DerivedArtifact 身份，以及每个 DependencyRegistrationReceipt。ForgetFenceGeneration 和 PermissionEpoch 是不同的类型化命名空间，绝不能进行数值比较或混用。

### 10.4 状态

D 的 Operation 语义和必需竞争结果已作为领域契约 DECIDED。E 映射、I 授权决策语义、全局 Producer Inventory 完整性，以及 Storage/Consistency 实现仍为 OPEN。责任角色已在本文档的 `document_metadata.steward` 中指定为 Storage & Persistence Owner (USER-PRINCIPAL-DELEGATED)，指派批准记录于 `last_verification_note`（2026-12-02）。设计一致性测试用例已定义，但 NOT RUN，不宣称任何 conformance 执行结果。本节不关闭 INT-P0-03，也不声称端到端 Forget 已完成。

## Phase 3.6 规范性补充 — 原子性边界

D 拥有的 Phase 3.6 操作级线性化、Producer Work 状态机、Fence/Permission 双重校验规则、与实现无关的 Storage 语义要求、12 项 Fault/Race Proof Matrix 和 D/E/Storage OPEN Decision Register，均在 [forget-fence-operation-and-publication-gate.md](../03-memory-brain/forget-fence-operation-and-publication-gate.md) 的 “Phase 3.6 — Forget Fence Linearization & Atomicity Semantics” 中规范性定义。

唯一安全不变量是：只有在逻辑 Producer Work 已持久化登记并被每个适用 Forget Barrier 核算、完整依赖血缘已持久化，并且最终可见性提交校验了最新适用 D ForgetFence 以及针对已认证 Principal 和准确 Scope 的 I 当前授权/PermissionEpoch 后，派生物才可以被检索、投递、索引、推理或以其他方式暴露。Unknown 或陈旧证据意味着不可见。

Work Registration、Barrier Capture、Dependency Registration、Staging、Publish Authorization、Durable Commit、Artifact Visibility 和 Terminal Disposition 是分别带证据的阶段。Barrier Capture 负责核算 Fence 前工作，不等于发布许可。Lease 过期、Queue 删除、Retry 延迟和 DLQ 停放都不构成 Work 终结。

D 只定义领域语义和可观察顺序。Storage 可以选择任何能够证明相同线性化和崩溃恢复行为的实现；本补充不批准任何数据库，也不声称已经实现。**CR-P1-01 仍为 OPEN，等待 E + Storage 联合确认和可执行证据。**

## 10. 单一权威裁决——委托方向决策，2026-11-26

授权人：user-authorized operator (delegated by account owner)  
决策日期：2026-11-26  
状态：方向已记录；D、Storage/Consistency 与 A 的精确版本验收待完成。本裁决不构成实现授权。

D — Memory Brain — 是 ForgetOperation 身份/状态、Canonical Target 与传递派生血缘覆盖范围、单调 ForgetFence Generation/Cursor、Canonical Suppression 和 D 域证明的唯一逻辑权威。即使 Storage 物理持久化这些字节，Forget 也只有一个决策空间。

Namespace 是已解析 Scope/分区属性，可以约束匹配，但不是独立 Fence 身份，不能替代 Typed Canonical Target Identity、精确 Memory/Version 引用、来源身份或派生血缘。Target Set 必须明确精确 Scope 覆盖范围及来源到派生物的血缘。

任何 Storage 本地 Memory/Version Fence 行都只是 D 所有权威 Snapshot 的派生、可重建投影。它 MUST NOT 创建独立 Generation/Cursor、决定覆盖范围，或在没有当前 D 权威状态时授权读取/发布。Storage 仍拥有物理存储的事务持久性、原子可见性、备份/恢复、复制和防回滚机制权威；物理保管不转移逻辑权威。投影不一致时必须 Fail-closed，并从 D 协调重建。

每个读取/写入/发布、Compiler、Retrieval/Index、Context、Delivery/Reconnect 和最终请求 Gate，都必须针对精确 Target/Lineage 建立当前 D Snapshot/Cursor。D 状态缺失、陈旧、损坏、回滚或 Scope 覆盖不足时必须 Fail-closed。本地 Target Suppression 不等于 Global Forget Completion；I 保留全局策略、Retention、Legal Hold、外部副本和物理擦除权威。

Reviewer 判据：
- FF-A1 PASS 当且仅当 D 是 ForgetFence Generation/Cursor 的唯一逻辑签发者/权威；否则 FAIL。
- FF-A2 PASS 当且仅当 Storage 本地 Fence 是可重建的 D 派生投影且没有独立 Sequence/Cursor；否则 FAIL。
- FF-A3 PASS 当且仅当 Namespace 未替代 Typed Target、Scope 和传递血缘覆盖；否则 FAIL。
- FF-A4 PASS 当且仅当 D 状态缺失/陈旧/损坏会阻止受影响读取/发布；否则 FAIL。
- FF-A5 PASS 当且仅当本地抑制与 I 治理的 Global Forget Completion 明确区分；否则 FAIL。

仍未闭合：D 公共 Snapshot/Read API、精确 Target/Lineage Schema 验收、跨 Owner 执行顺序、Storage 物理防回滚证明及实现/一致性验证。

> **Design-Stage Approval Boundary (2026-12-02):** This approval establishes the architecture contract and ownership boundaries only. It does not assert implementation conformance, runtime verification, storage transaction/CAS proof, authorization freshness, or global erasure completion. CR-P1-01 and JF-10 remain implementation-level OPEN until independently evidenced and accepted by the responsible owners.
