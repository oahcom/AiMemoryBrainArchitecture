---
document_metadata:
  domain: protocol
  role: normative-standard
  steward: "Architecture Governance (draft; no Owner approval asserted)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #3223: pure-architecture correction for the BMCP production read path"
        - "Issue #3129: historical origin and freeze-boundary record"
        - "Issue #3101: PermissionEpoch revocation stream"
        - "Issue #3114: concurrent Forget/Read/Replay admission"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Architecture contract only. No implementation, runtime conformance, or production behavior is claimed."
    usage_status: Active
    modification_status: Modified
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
    source: "08-bmcp-protocol/production-read-path-authority-and-restore-fence-gating-contract.md"
    en: "docs/en/08-bmcp-protocol/production-read-path-authority-and-restore-fence-gating-contract.md"
    zh-CN: null
---

- Source: [规范源文档](../../../08-bmcp-protocol/production-read-path-authority-and-restore-fence-gating-contract.md)
- Source revision: 68fb4aef5852cd948f5a98472ce282309d607dbb

# 生产读取路径权威与恢复围栏门控契约

- 契约版本：**1.0.1（草案）**
- 状态：**草案 / 未验证 / 纯架构契约**
- 范围：Issue #3223；受保护的 BMCP Canonical Memory 读取链路 H → I → D，随后执行存储准入及 F 运行时读取。
- 权威边界：仅定义规范性架构与验收标准，不声称已实现或已通过运行时验证。

## 1. 目的与边界

在本契约中，H、I、D 和 F 分别是 Owner H、Owner I、Owner D 和 Owner F 的简称，且本契约中的所有责任归属均指向这些 Owner。

受保护读取必须满足第 2 节定义的准入顺序，随后才能进行存储准入。只有这些权威检查通过且存储准入成功后，F 才能以运行时/检索执行层的身份执行读取；F 不是权威准入门。本文消费 H（BMCP 传输身份认证与绑定）、I（PermissionEpoch 及授权/全局 Forget Completion 策略）和 D（规范 ForgetFence 与规范提交状态）的权威，并依据各自契约消费恢复状态权威。F 仅提供运行时/检索执行能力，绝不得签发、拥有或裁决围栏、提交或恢复状态。本文不得重定义这些权威的状态机或签发规则。恢复阶段及全局锁顺序由 `10-storage-consistency/storage-physical-consistency-contract.md` 与 `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md`（§3）定义；上述文档是子系统契约，而不是 Owner。D 拥有规范 ForgetFence 和提交状态及其派生存储投影；I 拥有授权及全局 Forget Completion 策略。

本阶段仅冻结文档架构。实现债务在另行授权、实现并验证前始终开放。Context 投递及应用决策仍由 G 负责，不属于本 Canonical Memory 读取契约。

## 2. H → I → D 准入

- **H — 身份绑定：**可信传输认证将主体、租户、主体类别、规范化 scopes、capabilities、PermissionEpoch 和原始类型化授权证据绑定到同一请求。H 提供 BMCP 传输身份认证与绑定，不拥有 ForgetFence 或 PermissionEpoch。客户端提供或重建的证据、字段缺失及身份/证据不匹配，必须在访问存储前拒绝。
- **I — PermissionEpoch 当前性：**针对已认证的 policy-domain/issuer 分区，消费 I 的权威持久化高水位及连续性证明。PermissionEpoch 的签发、撤销、分区、签发者语义、授权及全局 Forget Completion 策略仅归 I 所有。PermissionEpoch 检查必须先于任何 ForgetFence 评估。
- **D — 规范状态权威：**H 和 I 成功后，获取由 D 唯一拥有的当前 ForgetFence 证据，并将规范 ForgetOperation 身份/状态、受影响的规范目标引用、围栏代际/游标、规范抑制证明、规范提交状态、操作、主体、租户、scopes 和纪元作为同一绑定证据集验证。D 独占规范 ForgetFence 权威及规范提交状态。权威恢复投影还必须依据 D 与 I 各自的契约消费。只能声明真实操作（`MemoryListChanges`、`MemoryReadVersion` 或 `MemoryReadAggregate`）；所有受保护读取操作均映射为 D 所拥有的 read fence。
- **存储准入与 F 执行：**存储准入必须在上述 H、I 和 D 权威检查成功完成后进行。任何直接路径或 replay 路径均不得绕过上述检查。F 是 Memory Runtime Architect 的运行时/检索/索引/缓存执行边界。F 消费已经通过的权威证据并执行获准读取；F 绝不得充当准入权威、拥有或签发 ForgetFence 状态，或裁决提交及恢复状态。

受保护读取按 H 身份绑定 → I PermissionEpoch 当前性 → D ForgetFence → D 规范提交状态 → D 与 I 共同依据各自契约提供的权威恢复投影 → 存储准入的顺序执行短时共享准入检查。每次检查绑定已认证分区及当前代际，并在耗时私有暂存前释放读准入原语。最终首字节及每个流式分块发布时，均须通过第 3 节跨进程原子披露提交边界并校验最新 `fencing_token`；若令牌或预期元组已变化，则必须零字节中止。只有这些权威检查和存储准入全部成功后，F 才能执行读取。该顺序仅约束读侧；各权威仍独立拥有自身状态转换。读取不得逆序获取、持有后续租约时重新获取前序权威，或通过嵌套调用、回调、重试引入锁序反转。共享准入不是排他的存储写锁。

## 3. 快照、暂存与发布——修正后的两步契约

**步骤 1 — 一致性读取快照与私有暂存。**每次受保护读取使用只读一致性快照，并绑定不可变的 `SnapshotId`、恢复状态投影、PermissionEpoch、FenceGeneration 和 Canonical Commit。同一结果所需的全部读取必须使用同一快照。候选页或负载先在私有内存中组装，随后关闭快照并释放共享准入，再执行耗时传输、分块校验或其他暂存工作。暂存内容始终私有且不可见；最终准入成功前不得对外暴露任何字节、游标、来源、信任信息或部分元数据。普通读取者必须保持并发可读。不得仅为防止并发写入而将读路径升级为排他/写事务。

**步骤 2 — 跨进程原子披露提交协议（消除 TOCTOU，I/O 期间不持锁）。**耗时传输、分块接收、解码、哈希、校验和响应构建必须在私有暂存区内完成，不得持有准入锁或处于提交事务中。暂存分块不可变且不可见。为在不跨网络 I/O 持锁的前提下消除读检与字节发射之间的 TOCTOU 竞态，权威撤销/状态转换（D 域 `FenceGeneration`、I 域 `PermissionEpoch`、恢复阶段切换）与每次受保护读取的披露提交（首字节 Sink Emission 提交及每个分块边界提交）必须纳入同一个跨进程原子串行域，构成单一线性化全序；仅靠单进程内互斥锁不合规。该跨进程串行化权威必须签发持久化、严格单调递增的 `fencing_token`，协调者或进程重启后须从 `persisted_max + 1` 续接，严禁归零、复用或回退。在首字节提交及每个分块提交边界，披露提交门控必须在同一串行域内原子校验调用方持有的 `fencing_token` 等于当前持久化权威最新代际（在 Mode A 中直接对照新鲜只读已提交 `brain.sqlite` `storage_fencing_clock.highest_fencing_token` 快照校验，彻底消除纯推送式 SQLite 到协调器崩溃窗口且读路径零 `BEGIN IMMEDIATE` 写锁）且 `(SnapshotId, RestoreGatePhase, PermissionEpoch, FenceGeneration, Canonical Commit)` 严格一致；任何挂起后恢复的旧进程若携带旧 `fencing_token` 尝试发射，必须在提交前原子拒绝（零字节发射并记录防篡改审计）。若撤销线性化早于某响应单元的披露提交，则该单元必须零字节发射；若披露提交早于撤销，则仅允许该已提交单元完成，并阻断全部后续分块。协调者不可用、超时或状态不确定时，必须零字节 fail-closed。对于改变持久状态的操作，另行在暂存成功后执行短时有界原子版本/元数据切换以记录提交决策。任何情况下，均不得在网络 I/O 或流式传输期间持有准入锁、排他锁或存储事务。

**权威 `brain.sqlite` `fencing_token` 串行边界与全局 `D4 -> D1 -> D2 -> D3 -> D5` 锁序集成。**
- **Phase 1 Mode A（单库 `brain.sqlite` 原子事务）vs. Phase 2+ Mode B（跨库协议）隔离边界与流式读 Chunk 校验锁粒度（Issue `#4245`）：**
  - **Mode A（Phase 1 本地优先单库 `brain.sqlite`，V3 OD-01——严格职责分工）：** `D4`、`D1` 与 `D2` 共享同一同库 `brain.sqlite` WAL 数据库（`SQLiteDurabilityProfile-V1`，统一 Phase 1 Intent/Lease SSOT `10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md`）。仅权威状态变更撤销、`ForgetFence` 推进、恢复阶段切换与 `storage_fencing_clock` 递增获取短单写者 `BEGIN IMMEDIATE` 写事务（`max_write_txn_ms = 50 ms`，I/O 期间零持锁）。读路径 MUST 严格分离预检快照读取与最终披露线性化，同时保持**读路径零 `BEGIN IMMEDIATE` 争抢**与 **Rank 0 锁外 I/O**：(a) **只读 WAL 快照（仅负责取得一致的预检与暂存数据）：** 受保护读准入、暂存与分块预检使用**只读 WAL 快照（`BEGIN DEFERRED` / 只读快照查询）**，严格用于获取一致的已提交预检元组 `(storage_fencing_clock.highest_fencing_token, RestoreGatePhase, 本地持久化 PermissionEpoch 连续性/高水位, FenceGeneration, canonical_commit)` 与候选载荷，不获取 `BEGIN IMMEDIATE` 写锁；只读 WAL 快照本身不构成最终披露提交线性化门禁。(b) **首字节及每个 Chunk 披露前的独立跨进程原子 `fencing_token` 校验：** 在首字节 Sink 发射前及每个 Chunk（或按 Owner I 策略配置的有界批 `<= max_unvalidated_chunk_batch` / `<= max_unvalidated_bytes` / `<= max_unvalidated_ms`，安全敏感流默认逐 Chunk）披露前，读路径 MUST 在跨进程串行域内通过独立的跨进程原子 `fencing_token` 披露提交校验（严格处于 SQLite `BEGIN IMMEDIATE` 写锁之外并遵守 Rank 0 锁外 I/O）。(c) **写者提交与读者披露提交的共同原子线性化边界及零崩溃窗口（`storage_fencing_clock.highest_fencing_token` <-> 最终披露 `fencing_token`）：** 为同时彻底消除“提交后崩溃窗口”与“读者取完只读 WAL 快照 `N` 后、首字节发出前并发写者提交 `N -> N+1`”的并发竞态窗口，每次 Mode A 权威状态变更写者（`ForgetFence` 推进、`PermissionEpoch` 撤销/推进或恢复阶段切换）与每次读者披露提交临界区 MUST 通过**同一个跨进程披露提交线性化门控**互斥串行（严格有界、零网络 I/O、严守 Rank 0 及全局锁序：跨进程披露提交门控 -> SQLite `BEGIN IMMEDIATE` 提交，严禁逆序）。具体协议为：(i) 写者先获取跨进程披露提交门控，在其内执行短单写者 `BEGIN IMMEDIATE` 事务（`max_write_txn_ms = 50 ms`）原子递增 `storage_fencing_clock.highest_fencing_token`（`N -> N+1`，持久化单调 `persisted_max + 1`），同步推进 `coordinator_max` 至 `N+1`，仅在 SQLite 提交与 `coordinator_max` 更新均可见后才释放门控；(ii) 读者获取同一个跨进程披露提交门控（严格不获取 SQLite `BEGIN IMMEDIATE` 写锁且严格处于网络 I/O 之前），通过新鲜**只读 WAL 快照**读取持久化 `brain.sqlite` 的 `storage_fencing_clock.highest_fencing_token` 得到 `sqlite_ro_committed_max`（协调器启动/恢复放行任何披露前亦同步执行，彻底消除写者提交后更新前崩溃窗口，严禁依赖纯推送内存计数；若 `brain.sqlite` 不可读则立即 fail-closed 返回 `WATERMARK_UNAVAILABLE`，`-32033`），计算 `persisted_max = max(coordinator_max, sqlite_ro_committed_max)`，当且仅当严格满足 `fencing_token == sqlite_ro_committed_max == persisted_max` 且绑定元组 `(SnapshotId, RestoreGatePhase, PermissionEpoch, FenceGeneration, canonical_commit)` 未变时，在该共同门控内原子提交本单元的披露决策。在此共同原子线性化边界下，要么读者的单元披露决策严格线性化早于写者的 `BEGIN IMMEDIATE` 提交（仅允许该已提交单元发射，后续所有分块均观测到 `N+1` 并中止），要么写者的 `N -> N+1` 提交严格线性化早于读者的披露提交临界区（读者必然观测到 `N+1` 并执行零字节 fail-closed 拒绝）。(d) **最终校验失败或协调器不可用时零字节披露：** 一旦最终跨进程原子 `fencing_token` 校验失败（`fencing_token < highest_fencing_token` 或元组失配），或跨进程串行协调器不可用、超时或状态不确定，披露 MUST fail-closed 执行**零字节发射**（`STALE_FENCE_ABORT` / `WATERMARK_UNAVAILABLE`，`-32033`）并丢弃未发布暂存内容，绝不将读者升级为 `BEGIN IMMEDIATE` 写锁或跨 I/O 持锁。
  - **Mode B（Phase 2+ 跨库 D1/D4 分离协议）：** 当 `D1` 与 `D4` 分离部署时，披露提交线性化严格绑定至复制 $2F+1$ 共识租约权威（`10-storage-consistency/five-domain-physical-consistency-and-lock-order.md` §2.5 与 `split-commit-fencing-epoch-and-compensation-recovery-contract.md` 的 `fencing_epoch` / `CoordinatorEpoch`）；严禁将 Mode A 单库 WAL 快照假设带入 Mode B。
- **全局五域锁序集成（`10-storage-consistency/five-domain-physical-consistency-and-lock-order.md` §3）：** 所有读路径准入、披露提交校验及交互的围栏/撤销转换必须严格遵守 **Rank 0（无锁 I/O 铁律）**——在持有任何 `D1`–`D5` 存储锁或活跃存储事务期间严禁发起网络 I/O、流式分块传输、Witness RPC 或远程权威调用——并遵守全局升序存储锁序 `Rank 1: D4 (Event Store) -> Rank 2: D1 (Primary Canonical: D1.a -> D1.b) -> Rank 3: D2 (Lexical Index) -> Rank 4: D3 (Vector Shard) -> Rank 5: D5 (External Carrier)`。跨越 `D1.a`（规范主表、`commit_watermark`、ForgetFence/屏障元数据）与 `D1.b`（`context_version_store`）的受保护读取必须在单一一致性快照内执行（严禁分裂快照读取及逆序获取 `D1.b -> D1.a` 或 `D2/D3 -> D1`）；锁获取超时（基准 5s）必须干净中止并 fail-closed 返回 `STORAGE_BUSY_RETRYABLE` 且零部分可见性。

**冲突与重试语义。**对于改变持久状态的操作，稳定的事务/幂等键与负载摘要共同标识暂存操作。相同键和摘要的重复请求返回原提交结果；相同键搭配不同摘要属于冲突。这些返回原提交结果的幂等规则不适用于读取。读取 replay 必须视为一次新的受保护读取：必须依据当前权威重新执行完整的第 2 节准入顺序，绑定新的预期元组，并在发布前及后续每个流式分块前重新验证该元组。若预期版本、纪元、围栏代际、恢复投影或参与方集合已变化，则拒绝旧尝试、丢弃尚未发布的暂存内容，并要求基于新的权威快照重新尝试。权威未知、超时、租约丢失或状态不确定时必须 fail-closed。重试不得复用陈旧证据，也不得静默覆盖并发提交。

## 4. 恢复投影与读取原子性

`10-storage-consistency` 模块定义恢复阶段及转换规则；它是子系统路径，而不是 Owner。Storage/Consistency 子系统保留物理存储持久性、备份/恢复、恢复执行、复制及物理执行权威。D 拥有规范提交/ForgetFence 状态及其派生、可重建的存储投影；I 拥有授权及全局 Forget Completion 策略。BMCP 只消费只读投影：仅当权威状态已完整激活且具备所需见证和参与方收据时，才允许受保护读取；其他情况均投影为 `RESTORE_FENCED` 或 `UNKNOWN` 并拒绝。仅恢复本地资源或使用缓存状态，均不能清除跨权威恢复围栏。

原子性仅适用于尚未发布的暂存内容及每个获准响应单元，不适用于外部观察到的整个流。证据陈旧或不匹配、ForgetFence 活跃/未知、恢复状态非激活或无法证明、权威不可用、scope 失败或快照不一致，都必须丢弃全部尚未发布的暂存内容并拒绝受影响的响应单元。如果较早分块完成披露提交并交付后才有新的撤销或围栏转换线性化生效，则必须原子拒绝全部后续分块提交；已经交付的字节无法撤回。拒绝时不得泄漏尚未发布的内容、候选标识、游标、来源、信任/污染信息或部分页面。只读快照及共享准入允许并发读取；写入和围栏转换由各自权威串行化，不得通过把读取者改成写入者来实现。

## 5. 失败、审计与时限

内部决策必须区分纪元陈旧/过期、纪元权威不可用、ForgetFence 阻断/未知、恢复围栏/未知、证据缺失/不匹配、Canonical Commit 陈旧、快照冲突、准入租约失败及审计失败。对外响应必须通用，不得泄漏资源是否存在、受保护元数据、游标位置、凭据、令牌、Cookie 或原始证据。

### 5.1 已注册线级错误与客户端响应映射表

每类受保护读取失败都必须确定性地映射至 `08-bmcp-protocol/bmcp-operation-registry-and-error-crosswalk-contract.md`（§4.1–§4.3）中已注册的 RFC 9457 `bmcp_error` 对象及 JSON-RPC 2.0 应用错误码区间（`-32030`..`-32036`）。严禁复用或重载错误码 `-32020`（保留用于 `#3184` 历史 Schema 退役治理）。客户端与适配器必须仅基于 `bmcp_error.retry_disposition` 与 `bmcp_error.outcome_certainty` 进行程序化分支（严禁启发式自由文本解析；依注册表 §4.3，`bmcp_error.bmcp_category` 仅作遥测/诊断分类），且所有行的 `sanitized_detail` 必须保持通用且不披露敏感信息：

| 内部受保护读取失败类别 | JSON-RPC 错误码 | `bmcp_category` | `error_type`（RFC 9457 URN） | MCP 错误通道 | `retry_disposition` | `outcome_certainty` | 客户端响应与非披露规则 |
|---|---|---|---|---|---|---|---|
| 证据缺失 / 格式错误 / 身份绑定不匹配（H） | `-32030` | `BMCP_IDENTITY_INVALID` | `urn:aimba:bmcp:error:identity-invalid` | 协议错误（JSON-RPC `error`） | `DO_NOT_RETRY` | `PROVEN_NONE` | 在访问存储前零字节拒绝；通用 `sanitized_detail`，不暴露原始证据或凭据 |
| 未注册操作名、不支持的主版本或未协商的协议能力（H） | `-32032` | `BMCP_CAPABILITY_UNSUPPORTED` | `urn:aimba:bmcp:error:capability-unsupported` | 协议错误（JSON-RPC `error`） | `DO_NOT_RETRY` | `PROVEN_NONE` | 依注册表 §4.2–§4.3 在协议/分发边界零字节拒绝；通用 `sanitized_detail`，不暴露内部能力表或受保护元数据；不得回退至缓存 |
| 协议/分发边界拒绝：`PermissionEpoch` 陈旧/过期（I）、活跃 `ForgetFence` 抑制（D）、授权范围（Scope）拒绝，或披露前协议层权威/恢复不可用（纪元权威不可用、`ForgetFence` 未知/不可用、`RESTORE_FENCED` / `UNKNOWN`） | `-32033` | `BMCP_AUTHORITY_OR_SCOPE_DENIED` | `urn:aimba:bmcp:error:authority-denied` | 协议错误（JSON-RPC `error`） | `DO_NOT_RETRY` *（依第 3 节：受保护读取无已提交结果幂等语义；后续尝试必须作为全新受保护读取重新执行完整第 2 节准入）* | `PROVEN_NONE` *（披露前零字节中止）* | 对外折叠为单一非披露拒绝（`sanitized_detail` 严禁区分 ForgetFence、Scope/纪元拒绝、恢复/权威不可用或资源不存在）；零字节发射；不得回退至缓存 |
| 工具内披露前执行拒绝（`STALE_FENCE_ABORT`）：披露提交前 Canonical Commit 陈旧、快照冲突、`fencing_token` 陈旧、串行化协调者不可用/超时，或首字节发射前强制审计落盘失败 | `-32033` | `BMCP_AUTHORITY_OR_SCOPE_DENIED` | `urn:aimba:bmcp:error:authority-denied` | 工具执行错误（`result.isError: true`，`structuredContent.bmcp_error`） | `DO_NOT_RETRY` *（依第 3 节：受保护读取无已提交结果幂等语义；后续尝试必须作为全新受保护读取重新执行完整第 2 节准入并绑定新快照与新 `fencing_token`）* | `PROVEN_NONE` *（披露前零字节中止）* | 严格遵循注册表 §4.3 工具内执行错误通道分离；对外折叠为通用非披露 `sanitized_detail`；丢弃未发布暂存内容并零字节发射；不得回退至缓存 |
| 披露前的准入层限流、队列饱和、瞬时准入租约过载，或第 3 节 D1–D5 存储锁获取超时（`STORAGE_BUSY_RETRYABLE`，基准 5s） | `-32035` | `BMCP_TRANSIENT_BACKPRESSURE` | `urn:aimba:bmcp:error:transient-backpressure` | 工具执行错误（`result.isError: true`，`structuredContent.bmcp_error`） | `RETRY_SAME_KEY` *（遵循注册表 §4.2 线级枚举；依第 3 节受保护读取严禁复用已提交结果幂等键或陈旧证据，任何重试必须作为全新受保护读取重新执行完整第 2 节准入）* | `PROVEN_NONE` *（披露前零字节中止）* | 严格限定于 `bmcp-operation-registry-and-error-crosswalk-contract.md` §4.2 规定的瞬时准入/存储锁过载；丢弃未发布暂存内容并零字节中止；不得泄漏游标位置、提交版本或围栏代际 |
| 下游超时、Streamable HTTP 流中断，或首字节发射后/流式传输中途无法排除部分披露或副作用的歧义交接 | `-32036` | `BMCP_OUTCOME_INDETERMINATE` | `urn:aimba:bmcp:error:outcome-indeterminate` | 工具执行错误（`result.isError: true`，`structuredContent.bmcp_error`） | `RECONCILE_FIRST` *（调用方依 `PG2-04` 对账不确定流状态，并对后续请求重新执行完整第 2 节全新受保护读取）* | `SIDE_EFFECT_UNKNOWN` | 严格保留用于 `bmcp-operation-registry-and-error-crosswalk-contract.md` §4.2 的不确定下游/流式结果（与上方披露前 `PROVEN_NONE` 拒绝严格区分）；对全部未发布后续分块 fail-closed 中止；不得回退至缓存或披露恢复/围栏内部细节 |

每次拒绝及租约生命周期转换都必须生成有序、防篡改的审计证据，且不含秘密或内容。共享准入获取/维持失败、最终发布栅栏验证失败或必要审计失败时，必须中止发布并丢弃暂存输出。消费侧 `PermissionEpoch` 重同步必须（MUST）严格遵循 Owner I 在 `09-security-governance/scope-and-revocation-policy.md`（§4.1、§6.2）中的权威边界：按 `(policy_domain, issuer)` 独立启动单一 **5 秒**单调重同步截止时间，该截止时间内最多执行 **3** 次权威重同步尝试且指数退避上限为 **1 秒**；超时或不可用时仅针对受损 `(policy_domain, issuer)` 返回确定性 fail-closed 拒绝（`PERMISSION_EPOCH_RESYNC_FAILED`），不得开启 30 秒断路器或全局断路器，且仅在该域自身经认证的新鲜权威纪元、`(policy_domain, issuer)` 绑定、连续高水位、当前策略及受影响围栏状态完成核验与对账，并且绑定于旧纪元的本地决策、缓存与租约全部失效后，才允许该域独立恢复。准入/转换等待必须有界；超时必须 fail-closed，不得回退到缓存或无限重试。

### 5.2 零字节 Fail-Closed 确定性错误码一一映射表（SSOT）

H -> I -> D -> 存储受保护读取路径上的每类内部阻断条件，都必须一一映射至一个已注册 `#3116` 线缆码、一个 `09-security-governance/principal-actor-and-authorization-contract.md` 逻辑错误、一个固定 `structured_reason` 与一个 §5.1 JSON-RPC 错误码（无多选歧义）：

| 触发阻断条件 | `#3116` Wire Code | `09` 逻辑错误 | 固定 `structured_reason` | §5.1 JSON-RPC 错误码 |
|---|---|---|---|---|
| 围栏代际陈旧或发射前 `FenceGeneration` 推进 | `STALE_FENCE_ABORT` | `FORGET_FENCE_ACTIVE` | `FENCE_GENERATION_ADVANCED` | `-32033` |
| `PermissionEpoch` 已撤销或陈旧（废止未注册名 `PERMISSION_EPOCH_REVOKED`） | `GRANT_INVALID` | `PERMISSION_EPOCH_STALE` | `PERMISSION_EPOCH_STALE` | `-32033` |
| 撤销权威不可用或进入 `09-security-governance/scope-and-revocation-policy.md` `uncertain` 态 | `GRANT_REVOCATION_UNAVAILABLE` | `AUTHORIZATION_INDETERMINATE` | `REVOCATION_AUTHORITY_UNCERTAIN` | `-32033` |
| 系统处于 `RESTORE_FENCED` 恢复隔离态（状态标识，非顶层线缆码） | `WATERMARK_UNAVAILABLE` | `AUTHORIZATION_INDETERMINATE` | `RESTORE_FENCED` | `-32033` |
| 快照一致性失配（`SnapshotId` 绑定元组校验失败） | `STALE_FENCE_ABORT` | `AUTHORIZATION_INDETERMINATE` | `SNAPSHOT_INCONSISTENT` | `-32033` |
| 跨进程串行协调者不可用或锁超时 | `WATERMARK_UNAVAILABLE` | `AUTHORIZATION_INDETERMINATE` | `COORDINATOR_UNAVAILABLE` | `-32033` |
| 披露提交边界旧 `fencing_token` 被拒（`fencing_token < persisted_max`） | `STALE_FENCE_ABORT` | `AUTHORIZATION_INDETERMINATE` | `STALE_FENCING_TOKEN` | `-32033` |

## 6. 冻结的实现债务与验收

本文不代表任何实现已完成。另行授权的实现必须证明：(1) 认证证据绑定及纪元优先顺序；(2) 读取路径无绕过；(3) 并发只读快照；(4) 私有分块暂存且 I/O 期间不持锁（Rank 0）；(5) Phase 1 由权威 `brain.sqlite` `fencing_token` 边界（Phase 2+ 由共识租约权威）支撑的跨进程原子披露提交线性化、持久化单调 `fencing_token`（重启 `persisted_max + 1` 续接）、旧持有者零字节拒绝及协调者不可用零字节 fail-closed；(6) 全局 `D4 -> D1 (D1.a -> D1.b) -> D2 -> D3 -> D5` 锁序合规、`D1.a`/`D1.b` 单快照一致读及 `STORAGE_BUSY_RETRYABLE` 争用超时处理；(7) 正确的重试/冲突语义及恢复与 ForgetFence 竞态；(8) 尚未发布的暂存内容及获准响应单元的原子性，并确定性映射至已注册的 `-32030`/`-32032`/`-32033`/`-32035`/`-32036` `bmcp_error` 响应且 `sanitized_detail` 不披露敏感信息；(9) 租约清理、无死锁及防篡改审计。

本契约不修改任何可执行实现，也不规定物理存储引擎细节或源码行号。双语镜像必须保持相同的规范要求与元数据。

### 6.1 可机检状态转换表与负向边界矩阵

#### 状态转换表（`T-RP-01`..`T-RP-06`）

| 转换 ID | 初始状态 | 触发 / 输入 | 守卫条件与线性化规则 | 目标状态 | 可观测结果 |
|---|---|---|---|---|---|
| `T-RP-01` | `UNADMITTED` | 受保护读取（`MemoryListChanges` / `MemoryReadVersion` / `MemoryReadAggregate`） | 严格按第 2 节顺序执行 `H -> I -> D`；绑定 `(SnapshotId, RestoreGatePhase == RestoreActivated, PermissionEpoch, FenceGeneration)` | `ADMITTED_STAGING` | 开启单一只读 SQLite 快照；零明文字节发射 |
| `T-RP-02` | `ADMITTED_STAGING` | 私有暂存组装完成 | 在 I/O 前关闭快照并释放共享准入（Rank 0）；获取 `brain.sqlite` `fencing_token` | `READY_FOR_DISCLOSURE` | 候选载荷暂存于私有内存；对外零可见性 |
| `T-RP-03` | `READY_FOR_DISCLOSURE` | 首字节 Sink 发射提交 | 在跨进程串行域内原子校验 `fencing_token == persisted_max == 新鲜只读 brain.sqlite storage_fencing_clock.highest_fencing_token`（封闭 SQLite 到协调器崩溃窗口；读路径零 `BEGIN IMMEDIATE`）且绑定四元组一致 | `STREAMING_COMMITTED` | 仅在原子提交成功后发射首单元 |
| `T-RP-04` | `STREAMING_COMMITTED` | 下一分块 / 有界批边界提交 | 发射前在 Mode A 先经只读 WAL 快照取得一致预检态（读路径零 `BEGIN IMMEDIATE` 写锁）并通过独立跨进程原子披露提交校验 `fencing_token == persisted_max == 新鲜只读 brain.sqlite storage_fencing_clock.highest_fencing_token`（封闭 SQLite 到协调器崩溃窗口；或 Mode B 共识围栏） | `STREAMING_COMMITTED` | 仅当原子披露校验通过时发射该分块/批次；失配或协调器不可用时零字节 fail-closed |
| `T-RP-05` | `ADMITTED_STAGING` / `READY_FOR_DISCLOSURE` | 撤销或 `FenceGeneration` 推进先于首字节提交线性化 | 在串行域内执行 `abort-before-first-byte` | `ABORTED_ZERO_BYTE` | 零明文字节发射；记录防篡改审计 |
| `T-RP-06` | `STREAMING_COMMITTED` | 分块 `k` 提交后发生撤销、`FenceGeneration` 推进或 `RESTORE_FENCED` | 在分块 `k+1` 前触发 `terminate-stream`；不宣称撤回已交付分块 `<= k` | `TERMINATED_FAIL_CLOSED` | 分块 `k+1..` 零字节发射；记录防篡改审计 |

#### 负向边界矩阵（`N-RP-01`..`N-RP-08`）

| 用例 ID | 输入前提 | 违规 / 并发交错条件 | 预期 Fail-Closed 处置 | Wire Code / JSON-RPC | `structured_reason` |
|---|---|---|---|---|---|
| `N-RP-01` | 受保护读取进入 `H -> I -> D` | H 身份或证据信封缺失、格式错误或不匹配 | 存储前零字节拒绝 | `BMCP_IDENTITY_INVALID` / `-32030` | `IDENTITY_EVIDENCE_INVALID` |
| `N-RP-02` | 并发 `FenceGeneration` 推进 | 快照读取后、首字节提交前 `FenceGeneration` 推进 | `abort-before-first-byte` 零字节中止 + 审计 | `STALE_FENCE_ABORT` / `-32033` | `FENCE_GENERATION_ADVANCED` |
| `N-RP-03` | 并发 `PermissionEpoch` 撤销 | 撤销先于首字节提交线性化 | `abort-before-first-byte` 零字节中止 + 审计 | `GRANT_INVALID` / `-32033` | `PERMISSION_EPOCH_STALE` |
| `N-RP-04` | 双进程竞态：发射先于撤销线性化 | 分块 `k` 先提交；分块 `k+1` 在撤销后进入串行域 | 分块 `k` 完成；分块 `k+1` 立即 `terminate-stream` + 审计 | `BMCP_OUTCOME_INDETERMINATE` / `-32036` | `PERMISSION_EPOCH_STALE` |
| `N-RP-05` | 协调者重启后旧进程恢复运行 | 旧进程携带陈旧 `fencing_token`（`< persisted_max`）尝试发射流式分块 | 提交前原子拒绝；零字节发射 + 审计 | `STALE_FENCE_ABORT` / `-32033` | `STALE_FENCING_TOKEN` |
| `N-RP-06` | 跨进程串行协调者不可用或锁超时 | 锁获取失败或进入 `uncertain` 态（Rank 0 / 5s 上限） | Fail-Closed 零字节中止；禁止回退本地缓存 | `WATERMARK_UNAVAILABLE` / `-32033` | `COORDINATOR_UNAVAILABLE` |
| `N-RP-07` | 并发恢复状态转换 | 发射前存储投影进入 `RESTORE_FENCED` 或 `UNKNOWN` | Fail-Closed 零字节中止（`RESTORE_FENCED`） | `WATERMARK_UNAVAILABLE` / `-32033` | `RESTORE_FENCED` |
| `N-RP-08` | 快照或锁序违规 | `SnapshotId` 四元组失配，或拆分 `D1.a`/`D1.b` 快照与逆序加锁 | 丢弃私有暂存；零字节中止 | `STALE_FENCE_ABORT` / `-32033` | `SNAPSHOT_INCONSISTENT` |
<!-- Aimba-Supersedes-Reconciliation: #3971 (57752862f0ec8f6a526a3575615e8c2d487c012e) -->
