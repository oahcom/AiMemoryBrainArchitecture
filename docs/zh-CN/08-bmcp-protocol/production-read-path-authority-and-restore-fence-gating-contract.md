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
        - "Issue #3129: production BMCP read-path authority and restore-fence gating"
        - "Issue #3101: PermissionEpoch revocation stream"
        - "Issue #3114: concurrent Forget/Read/Replay master issue"
        - "Issue #3129 comment IC_kwDOVwHcdc8AAAABwLWAxA: pure-architecture freeze boundary"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Architecture contract only. No Rust implementation, runtime conformance, or production behavior is claimed. Rust changes remain frozen implementation debt under Issue #3129 comment IC_kwDOVwHcdc8AAAABwLWAxA."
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
- Source revision: 42cd0edf4a39afb424f6366c228913024d7f8d60

# 生产读取路径权威与恢复围栏门控契约

## 1. 目的、范围与非声明

本契约收口 BMCP 生产读取链路：传输认证 H → memory-runtime 权威校验 F → canonical storage D。任何生产 BMCP 读取，在通过 runtime 的 VerifiedReadAuthority 校验和 storage 事务内的恢复围栏门控之前，MUST NOT 进入 SQLite 变更枚举。

本契约涵盖：
- 传输身份与授权证据绑定；
- PermissionEpoch 不可变透传及撤销当前性；
- VerifiedReadAuthority 跨证据验证；
- list_changes 同一事务边界内的 RESTORE_FENCED 准入；
- 确定性 fail-closed 决策、错误分类、审计证据与无侧信道响应；
- 待解冻实施债务登记及解冻后的验收。

本任务属于纯架构/文档阶段。Issue #3129 评论 IC_kwDOVwHcdc8AAAABwLWAxA 记录的冻结边界继续有效。本次不修改 crates/**、scripts/ci/**、生成代码或任何既有契约。下文列出的 Rust 改动全部属于**待解冻实施债务**，必须另行授权后方可实施。本契约不表示当前 Rust 代码已经满足目标要求。

## 2. 已核实源码基线与当前缺口

以下是目标分支源码的实证事实，不是目标行为：

| 源文件 | 当前已核实结构 | 本契约收口的缺口 |
|---|---|---|
| crates/bmcp-server/src/transport_auth.rs:13-19, 21-57 | AuthenticatedTransportIdentity 包含 principal_id、tenant_id、principal_class、scopes、capabilities；from_verified_claims 校验非空。 | 当前没有 permission_epoch 和 AuthorizationEvidence 字段。 |
| crates/bmcp-server/src/composition.rs:12-24, 27-39 | ProductionMemoryReadComposition::open 直接打开 SqliteMemoryStorage 并构造 SqliteMemoryReadPort。 | 生产组合路径绕过 memory-runtime 权威编排。 |
| crates/bmcp-server/src/sqlite_memory_read.rs:156-176 | SqliteMemoryReadPort::search_candidates 仅校验 principal 非空、派生 tenant scope，随后直接调用 store.list_changes。 | H 在没有 VerifiedReadAuthority::verify 的情况下直达 D。 |
| crates/memory-runtime/src/evidence_verify.rs:14-30, 59-83, 99-171 | VerifiedReadAuthority::verify 接受 AuthorizationEvidence、ForgetFenceEvidence、CommitEvidence，并校验 principal、tenant、scope、operation、epoch、fence、commit。 | 当前生产 BMCP 组合路径没有经过该 verifier。 |
| crates/memory-authorization/src/evidence.rs:81-87, 89-146, 148-171 | AuthorizationEvidence 的 principal、tenant、scopes、operation、PermissionEpoch 均为私有字段，由可信 mint 路径签发。 | 传输身份当前没有端到端携带该证据。 |
| crates/memory-runtime/src/evidence.rs:39-45, 68-117 | ForgetFenceEvidence 仅能在实际 fence 为 Inactive 时签发；Unknown 和阻塞状态均拒绝。 | 当前生产读取路径没有使用该证据门控。 |
| crates/memory-storage-sqlite/src/lib.rs:1412-1488 | SqliteMemoryStorage::list_changes 校验 scope、对 limit=0 提前返回，并查询 commit_log、过滤 canonical 和 authoritative Forget fence。 | 没有 RESTORE_FENCED 检查，也没有包围读取的恢复准入事务。 |
| crates/memory-storage-sqlite/src/lib.rs:4663-4667；crates/memory-storage-sqlite/src/restore_gate.rs:265-475, 684-855 | 模块导出认证防回滚锚点、binding、候选验证和认证恢复。bind_restore_anchor 使用 BEGIN IMMEDIATE 和单调性比较；认证恢复在激活前复核 live authority。 | 检查到的源码没有 ensure_restore_activated()，list_changes 也没有恢复门控。 |
| crates/memory-storage/src/lib.rs:10-38 | StorageError 包含 PermissionDenied、InvalidSchema、TransactionUnavailable、StaleVersion 等。 | 当前基线没有专用 RESTORE_FENCED 错误变体。 |
| crates/bmcp-server/src/memory_read.rs:179-207 | MemoryReadPortError 暴露稳定的 Unknown、Unavailable、InvalidRequest、Unauthorized、NotFound、IntegrityFailure 分类。 | 不得增加泄露资源是否存在或内部恢复进度的公开错误。 |

还必须保留以下源码已有不变量：
- AuthorizationEvidence 没有公开 unchecked 构造器，也不能从不可信传输输入反序列化。
- ForgetFenceState::is_blocking 将所有非 Inactive 状态视为阻塞；ForgetFenceEvidence::issue 只接受 Inactive。
- VerifiedReadAuthority::verify 先比较 epoch，再检查 Forget fence 状态；当授权 epoch 同时低于另外两个 epoch 时分类为 EpochExpired，否则为 PermissionEpochMismatch。
- 当前认证恢复逻辑检查 D fence generation、I permission epoch、D commit cursor 不回退。这些防回滚能力不能替代生产读取时的实时恢复准入围栏。

## 3. H → F → D 生产调用拓扑

唯一允许的生产读取拓扑：

    H：bmcp-server 传输认证与请求绑定
       ↓ 已认证身份 + 不可变授权证据
    F：memory-runtime 已验证读取编排
       ↓ VerifiedReadAuthority::verify(auth, forget_fence, commit)
       ↓ 不可变已验证读取快照 / storage-port 调用
    D：memory-storage port → memory-storage-sqlite
       ↓ 同一事务内 RESTORE_FENCED 准入
       ↓ 完整 ChangePage 或 fail-closed 错误
    H：协议结果映射（拒绝时无部分页、游标或元数据）

### H — 传输与 dispatch

1. 凭据字节 MUST 来自 JSON-RPC 参数和工具参数之外。AuthenticatedTransportIdentity MUST 只能由可信 TransportAuthenticator 在凭据验证成功后生成。
2. H MUST 将 principal、tenant、principal class、scopes、capabilities、permission_epoch、AuthorizationEvidence 绑定到同一已认证请求和同一授权决策。
3. H MUST NOT 从客户端参数、缓存 DTO 默认值、数据库行或未经权威 PermissionEpoch 源核验的传输声明推断 permission_epoch。
4. H MUST NOT 根据请求字符串自行 mint AuthorizationEvidence。它 MUST 接收可信授权解析器已签发的类型化证据。
5. 身份、证据、epoch 缺失，principal/tenant/scope 为空，或认证失败时，MUST 在任何 memory-storage 调用之前终止 dispatch。

### F — runtime 权威验证

1. memory-runtime 是 BMCP 与 storage port 之间唯一的生产读取编排边界。
2. F MUST 使用同一 principal、tenant、operation、scope、PermissionEpoch 对应的 AuthorizationEvidence、ForgetFenceEvidence、CommitEvidence 调用 VerifiedReadAuthority::verify。
3. 变更枚举 operation MUST 为 MemoryListChanges，并且 MUST 映射为 FenceOperation::Read。
4. runtime MUST 将 canonical scope set、tenant、principal、permission epoch、observed Forget fence、canonical commit 作为一组绑定证据校验。MUST NOT 混用分别有效但属于不同请求上下文的证据。
5. authority Unknown/unavailable、证据字段缺失、epoch 过期、Forget fence 非 Inactive、commit cursor 落后于 observed fence，均 MUST NOT 被视为成功读取。
6. storage 调用 MUST 仅在 F 验证成功后可达。BMCP 生产代码 MUST NOT 直接构造或调用 SqliteMemoryStorage::list_changes。
7. storage adapter MUST 保持在 backend-neutral storage port 之后。memory-storage-sqlite MUST NOT 反向依赖 memory-runtime 形成 crate 循环；verified orchestration 负责向下调用并传递 storage race check 所需的已验证快照维度。

### 内容/版本读取——同等的 F → D 门控

`SqliteMemoryReadPort::read_verified` 是受保护的生产内容读取路径，并非通过门控后的便利步骤。实读 `crates/bmcp-server/src/sqlite_memory_read.rs:232-272` 可见其直接调用 `read_memory`、`read_revision` 和 `read_content_trust`；因此，这三项调用都 MUST 只能在与变更枚举相同的 runtime-owned `VerifiedReadAuthority` 准入成功后执行。请求 MUST 携带与实际语义相符的授权 operation：真实枚举包含 `AuthorizationOperation::MemoryReadVersion` 和 `AuthorizationOperation::MemoryReadAggregate`，且 `crates/memory-runtime/src/evidence_verify.rs:33-49` 将二者以及 `MemoryListChanges` 都映射为 `FenceOperation::Read`。禁止为了复用证据而将内容读取错误标记为 `MemoryListChanges`。

对 `read_verified`，D MUST 在 `read_memory`、`read_revision` 或 `read_content_trust` 之前执行 `ensure_restore_activated()` / 权威 `RESTORE_FENCED` 准入，并 MUST 将门控观察、全部三项内容/信任读取、ownership/scope 检查和响应构造保持在同一个 SQLite 事务或等价的串行化读取快照中。任何 fenced、unknown、损坏、不可用或并发激活的恢复状态都 MUST 中止整个响应：不得泄漏 content、provenance、trust/taint、candidate metadata 或部分结果。`search_candidates` 在 `list_changes` 后逐条读取 memory/revision/trust 时也适用相同快照规则。

### D — canonical storage 与恢复门控

1. D MUST 仅允许 runtime 所拥有的已验证读取路径执行受保护的生产变更枚举。禁止 BMCP 直接、未经验证地访问 SQLite。
2. SqliteMemoryStorage::list_changes MUST 在任何产生结果的工作之前调用 ensure_restore_activated()，包括 limit=0 快速路径、游标处理、语句准备、行迭代和页元数据构造。
3. ensure_restore_activated() MUST 与 list_changes 查询处于同一个 SQLite 事务或等价的串行化准入边界。事务外、另一连接或过期缓存中的检查均不充分。
4. 门控 MUST 读取权威恢复状态。RESTORE_FENCED、状态未知、状态缺失/损坏、状态不可读、激活证据过期、事务/锁失败均 MUST 拒绝读取。
5. storage 事务 MUST 将恢复状态观察与查询快照绑定。围栏检查成功与 commit-log 读取之间 MUST NOT 出现恢复围栏激活竞态。实现 MUST 使用可提供该保证的事务/锁协议串行化围栏激活和读取准入；BEGIN IMMEDIATE 等 SQLite 事务模式是可能机制之一，不代表当前 list_changes 已使用该机制。
6. 若已验证快照携带 permission-epoch、Forget-fence、canonical-commit 观察值，D MUST 在同一事务中与权威 storage high-water 比较。F 验证之后出现更新的撤销或 Forget fence 时，MUST 使读取失效，不能留下 TOCTOU 窗口。
7. D MUST 缓冲完整页，仅在每行、scope 检查及门控全部成功后派生 next_cursor。任何失败 MUST 丢弃整页并回滚/关闭事务。

## 4. AuthenticatedTransportIdentity 扩展与证据绑定

未来 AuthenticatedTransportIdentity MUST 包含以下必选、不可选字段：

| 字段 | 必选语义 |
|---|---|
| permission_epoch | 来自权威授权/撤销解析器的类型化 PermissionEpoch；不是客户端选择的整数或可选默认值。 |
| authorization_evidence | 由可信授权签发器 mint 的类型化 AuthorizationEvidence；不是原始 JSON、序列化断言或从私有字段重建的副本。 |
| principal_id / tenant_id | 与 AuthorizationEvidence 绑定的精确身份对；禁止跨 tenant 替换。 |
| scopes / capabilities | 规范化请求授权维度；投影时禁止扩大、回退或默认授权。 |

绑定不变量：

- identity.permission_epoch MUST 等于 identity.authorization_evidence.permission_epoch()。
- 证据 principal 和 tenant MUST 分别等于已认证身份 principal_id、tenant_id。
- 证据 scopes MUST 与该操作下已认证身份的 canonical scopes 精确绑定；禁止子集扩权、scope 合并、隐式通配符或有损规范化。
- 变更枚举的证据 operation MUST 为 `MemoryListChanges`；内容读取 MUST 使用请求语义实际选择的 `MemoryReadVersion` 或 `MemoryReadAggregate`。verifier 会将这些读取 operation 分别映射为 `FenceOperation::Read`。
- 请求生命周期内证据不可变。middleware、retry、replay handler、adapter、storage 在 F 验证后均不得替换 epoch 或 authorization evidence。
- 原始 AuthorizationEvidence 对象 MUST 沿可信调用链透传。禁止从 principal/tenant/scope/epoch 字符串重建。
- 边界缺失或不匹配必须 fail-closed。MUST NOT 引入静默填充 epoch/evidence、将缺失视为零或接受旧式未认证读取的兼容构造器。
- 凭据、token、cookie、原始授权载荷和密钥材料 MUST NOT 写入审计或协议错误。

### 持久化 PermissionEpoch high-water——强制第一阶段

权威 source MUST 持久化，且 MUST 独立于进程内 `PermissionEpochRegistry`。其查询与连续性接口 MUST 以经过认证的 policy partition 和 issuer 为键（仓库中的 `PolicyDomain` 本身包含 tenant、grant_domain 和 issuer；issuer 仍须作为显式认证的分区维度），并返回持久化 high-water `PermissionEpoch` 以及证明连续性所需的持久化 invalidation sequence/watermark。接口 MUST 原子证明：(a) policy-domain/issuer 精确绑定；(b) 不存在 sequence gap、replay gap、partition gap 或权威不可用；(c) epoch 与 sequence 单调不回退；(d) 证据 epoch 在准入切面仍然 current。进程内缓存或 `PermissionEpochRegistry` 结果可以辅助序列处理，但 MUST NOT 替代持久化权威。

端到端阶段顺序属于规范性要求，并适用于任何 ForgetFence 评估之前：**首先解析并校验持久化 PermissionEpoch high-water；只有成功后才允许调用 `ForgetFenceEvidence::issue`；只有签发成功后才允许调用 `VerifiedReadAuthority::verify`；只有 F 成功后 D 才能评估恢复准入并读取数据**。过期、超前于权威、不匹配、存在 gap 或无法证明 current 的 epoch MUST 在流水线中止，且不得先让 `ForgetFenceEvidence::issue` 检查/短路 Active 或 Unknown fence。当前 `ForgetFenceEvidence::issue` API 本身会在 mint evidence 前评估 effective fence，因此调用方 MUST NOT 在第一阶段前调用它；解冻后的 API/编排 MUST 从结构上强制该顺序，而不是依赖调用点约定。

### 与 Issue #3101 — PermissionEpoch 撤销流的关系

自包含的有界撤销流同步契约

本契约不依赖 Issue #3101 已合并、已批准或已完成。Issue #3101 仅作为问题跟踪引用。以下数值是本契约的规范性默认值，MUST NOT 被视为等待上游确定的参数。

每个经过认证的 (policy_domain, issuer) 分区 MUST 独立维护持久化 PermissionEpoch high-water 和连续 invalidation sequence。

单次同步尝试的最长执行时间 MUST 为 100 ms。

一次同步操作最多 MUST 执行三次尝试，重试间隔分别为 25 ms 和 50 ms。包含连接建立和响应处理在内的总同步时间 MUST NOT 超过 250 ms。

任何重试、退避或队列等待 MUST NOT 延长 250 ms 总期限。

每个 policy-domain/issuer 分区 MUST 拥有独立的 circuit breaker。连续五次同步失败 MUST 使该分区的 breaker 开启 30 秒。其他分区 MUST 不受影响。

breaker 已开启、high-water 缺失、签名无效、sequence gap、replay gap、epoch 回退、partition 不匹配、issuer 不匹配或同步超时 MUST 产生 PERMISSION_EPOCH_UNAVAILABLE。

PERMISSION_EPOCH_UNAVAILABLE MUST 在 ForgetFenceEvidence::issue、VerifiedReadAuthority::verify 或任何 storage 访问之前终止请求。请求 MUST NOT 回退到 PermissionEpochRegistry、过期缓存、其他 issuer 或其他 policy domain。

epoch mismatch MUST 按第 6 节既有确定性分类产生 EPOCH_EXPIRED 或 PERMISSION_EPOCH_MISMATCH。

每次失败 MUST 丢弃所有缓冲结果。公开响应 MUST NOT 包含 records、content、cursor、page count、provenance、trust metadata、资源存在性信息或部分响应。

内部审计 MUST 记录分区级失败分类和同步结果，但 MUST NOT 记录凭据、原始授权证据、记忆内容或未脱敏资源标识符。

250 ms 同步期限、30 秒分区独立 breaker 开启时间以及最多三次重试是固定契约参数。实现 MUST NOT 静默提高这些参数，也 MUST NOT 替换为无界重试。

Issue #3101（`PermissionEpoch` 撤销/失效流）保留为序列、重放、high-water 与 policy-domain 隔离事项的上游追踪引用。本契约独立固定本读取路径所需的准入与重同步参数：最多进行 3 次同步尝试，每次尝试最长 100 ms；第二、第三次尝试前分别等待 25 ms 和 50 ms；同步总窗口最长为 250 ms。按 policy-domain 隔离的 circuit breaker 在连续 5 次同步失败后打开，并保持打开 30 秒。这些数值及 fail-closed 结果类别由本契约规范性固定，不等待 #3101 定稿。Issue #3101 仅作为追踪与兼容性示例，不构成本契约的规范前提；此处不声称 #3101 已获批准或已实现。

- 读取 MUST 使用适用 policy domain 在准入边界处仍然当前的 epoch。
- 撤销事件、epoch high-water 前进、stream gap、replay gap 或权威 registry 不可用时，受影响 policy domain 的旧缓存证据立即失效。
- 当 stream 已知不完整，或无法在固定的 250 ms 同步窗口内确定持久化 high-water 时，受保护读取 MUST 以 `PERMISSION_EPOCH_UNAVAILABLE` fail-closed。按 policy-domain 隔离的 circuit breaker MUST 在连续 5 次同步失败后打开，并保持打开 30 秒；打开期间受保护读取 MUST 以相同结果 fail-closed。同步 MUST NOT 超过 3 次尝试，每次尝试最长 100 ms，第二、第三次尝试前分别等待 25 ms 和 50 ms。失败 MUST 发生在 `ForgetFenceEvidence::issue`、`VerifiedReadAuthority::verify` 或 storage 访问之前。禁止无限等待、回退旧缓存、跨 domain 替换 epoch，也禁止泄露 epoch、tenant 或 policy domain 是否存在。本契约固定上述参数；Issue #3101 仅作为追踪与兼容性引用。
- 任何绑定证据中的较新 epoch 都不得通过覆盖某个字段来静默协调；这属于 mismatch，必须拒绝请求。
- 恢复时 MUST 重新解析并重新 mint 完整证据集；MUST NOT 原地修改已绑定请求的 epoch。

### 与 Issue #3114 — 并发 Forget/Read/Replay 主单的关系

PermissionEpoch 撤销与最终披露线性化

本契约自行定义最终披露规则，不依赖 Issue #3114 或任何其他上游工作项尚未合并的实现或批准状态。

PermissionEpoch 权威提供方 MUST 暴露持久化、线性化、按分区隔离的 PermissionEpochAdmissionGate，支持共享读取准入和独占撤销操作。

受保护读取 MUST 在验证持久化 high-water 后、F 到 D 交接之前获取共享准入租约。租约 MUST 绑定精确的经过认证的 (policy_domain, issuer)、PermissionEpoch、invalidation sequence 和 gate epoch。

读取 MUST 持续持有租约，直至完成 storage 准入、完整结果缓冲、最终授权当前性校验以及最终响应发布线性化点。

撤销操作 MUST 为受影响分区获取独占准入。独占准入 MUST 阻止新的读取租约，并 MUST 等待现有读取租约完成响应发布或中止，然后才可提交新的 PermissionEpoch high-water。

如果撤销先获得独占准入，后续读取 MUST 观察到新的 high-water 并拒绝过期证据。如果读取先获得共享准入，该读取 MUST 在撤销提交之前完成响应发布，或者中止且不产生任何外部可见结果。持久化准入门 MUST 确立且仅确立一种顺序。

租约获取 MUST 在 250 ms 内完成。最终受保护响应发布 MUST 在租约获取后 2 秒内完成。无法获取、维持、验证或释放租约时 MUST 中止整个读取，并 MUST NOT 发布缓冲结果。

storage 事务 MUST 在持有适用准入租约期间，针对权威 high-water 重新检查精确绑定的 epoch 和 invalidation sequence。进程内 PermissionEpochRegistry 或缓存 epoch MUST NOT 满足此检查。

租约过期、撤销或无法验证后，读取 MUST NOT 发布响应。若最终校验失败，已经缓冲在内存中的响应 MUST 被丢弃。

EPOCH_EXPIRED、PERMISSION_EPOCH_MISMATCH、PERMISSION_EPOCH_UNAVAILABLE 和 STORAGE_TRANSACTION_UNAVAILABLE MUST 保持为不同的内部失败分类。所有分类均 MUST 映射为不泄漏信息的受保护读取拒绝或 unavailable 结果。

任何失败 MUST 保证外部可见的 records、content、cursor、page count、provenance、trust/taint metadata、candidate identifiers 和部分响应均为零。公开错误结构 MUST NOT 暴露撤销状态、资源存在性、policy-domain 状态或内部准入门状态。

此准入协议 MUST 同时用于 list_changes 和 read_verified。Replay MUST 使用相同的分区级排序，且 MUST NOT 通过底层 storage 调用绕过该协议。

共享读取/独占撤销准入门是规范性的同步边界。仅在 F 验证阶段或仅在 storage 事务开始时执行检查，不足以证明最终披露时的授权当前性。

Issue #3114 仅作为追踪与兼容性示例保留，不拥有本契约的规范权威，也不以其批准或完成作为规范前提。本契约是 BMCP H → F → D 生产读取子契约。

- 读取绑定到同一个因果一致切面，包含 PermissionEpoch、Forget-fence generation/cursor、canonical commit cursor 和适用的 typed watermark。
- 读取 MUST NOT 混合较新 epoch 与较旧 fence、较新 commit cursor 与较旧 watermark，或不同 tenant/policy domain 的观察值。
- F 到 D 的交接 MUST 携带足够的不可变观察维度，使 D 能拒绝 F 验证后、storage 准入前发生 high-water 前进的读取。
- D 准入前激活的 Forget fence MUST 阻止读取。若 fence 在读取事务快照之后激活，则 MUST 排在读取之后串行化，或使读取失效；MUST NOT 对声称属于较新因果切面的读取不可见。
- Replay MUST 使用相同当前性规则，MUST NOT 通过调用底层 storage 枚举路径绕过读取门控。
- 本契约不重新定义 #3114 的全局线性化点、replay 状态机或跨域协调器。

### ForgetFence 并发读取线性化

ForgetFenceAdmissionGate 是并发受保护读取与 ForgetFence 激活之间的规范性同步边界。它 MUST 由按照经过认证的 (policy_domain, issuer) 分区的持久化、线性化权威提供支持。进程内 registry、缓存的 fence 观察结果、证据快照或存储事务快照 MUST NOT 替代该权威。

以下协议为强制要求：

1. 读取准入。每次受保护读取 MUST 在 ForgetFence 证据验证（F）之前，从 ForgetFenceAdmissionGate 获取 shared read lease。该 lease MUST 绑定经过认证的 policy_domain、issuer 以及获取时观察到的权威 ForgetFence generation。身份绑定缺失、generation 未知、权威不可用或 generation 无法证明时，MUST 拒绝读取。

2. Fence 验证。F MUST 根据 shared lease 绑定的精确 generation 验证 ForgetFence evidence。引用其他 generation、较旧 generation 或无法证明的 generation 的证据 MUST 被拒绝。F 验证成功 MUST NOT 独立授予绕过或释放 admission lease 的权限。

3. 排他性激活。任何 ForgetFence 激活或 generation 变更 MUST 从同一权威分区获取 exclusive admission lease。Exclusive 获取 MUST 阻止新的 shared read lease 准入，并 MUST 等待此前已准入的所有 shared lease 完成最终响应发布，或者中止并丢弃全部缓冲内容。该 drain 完成之前，激活 MUST NOT 提交新的 generation，也 MUST NOT 使其对外成为权威状态。

4. 线性化。受保护读取 MUST 在授权、存储准入、数据读取、响应构建以及最终响应发布线性化点的整个期间持有 shared lease。Gate MUST 提供原子的 publication-and-release 操作，或提供等价的线性化协议，在同一线性化边界验证 lease 仍然有效、提交最终响应发布并释放 shared lease。原子操作失败时，MUST NOT 将 release 确认视为成功发布。Exclusive 激活 MUST 仅在线性化地确认此前所有已准入读取均已成功发布或已无发布地中止之后提交。

5. 全局获取顺序与死锁预防。任何需要获取多个准入权威的操作，无论是受保护读取，还是协调撤销、激活或恢复转换，均 MUST 按照相同的全局顺序获取这些权威：

强制全局获取顺序为：

PermissionEpochAdmissionGate

ForgetFenceAdmissionGate

RestoreAdmissionGate

对于需要全部三个权威的受保护生产读取，操作 MUST 首先从 PermissionEpochAdmissionGate 获取 shared lease，其次从 ForgetFenceAdmissionGate 获取 shared lease，最后从 RestoreAdmissionGate 获取 shared lease。

对于需要同时排他访问多个权威的协调撤销或激活操作，包括恢复围栏的安装、激活、替换或移除，操作 MUST 严格按照相同的全局顺序获取所需的 exclusive lease：首先获取 PermissionEpochAdmissionGate，其次获取 ForgetFenceAdmissionGate，最后获取 RestoreAdmissionGate。Shared 与 exclusive 获取 MUST 保持相同的相对顺序。仅需要其中部分权威的操作 MUST 保持其所获取权威之间的相对顺序。

任何操作 MUST NOT 以相反顺序获取准入权威。任何操作 MUST NOT 在尝试获取较早顺序的权威时继续持有较晚获取的 lease。任何操作 MUST NOT 通过嵌套调用、回调、重试、Replay、Restore 编排、协调撤销或激活，或错误处理引入交叉顺序获取、嵌套重入或锁顺序反转。任何操作 MUST NOT 通过嵌套或可重入执行重新获取已经持有的准入权威。

所有生产读取路径、权威状态转换、恢复转换及其相关代码路径 MUST 强制执行这一统一全局获取顺序。有界获取期限 MUST NOT 替代、削弱或豁免这一顺序不变量。

所有已获取的 lease MUST 在成功、失败、超时、取消及错误退出路径中释放或中止。重试、Replay、Restore 编排、恢复围栏安装或激活，以及协调撤销或激活 MUST 无例外地保持相同的全局获取顺序。

实现 MUST 证明不存在任何可能在 PermissionEpochAdmissionGate、ForgetFenceAdmissionGate 与 RestoreAdmissionGate 之间形成循环等待或死锁的执行交错，包括涉及 shared reader、exclusive 转换、嵌套操作、重试及恢复编排的交错。该证明 MUST 覆盖全部三个权威，不得仅依赖成对顺序检查。

6. 固定期限。Shared lease 获取 MUST 在 250 ms 内完成。完整受保护读取操作，包括所需的 lease 续租、存储工作、响应构建和最终响应发布，MUST 在 2 秒内完成。Exclusive admission 获取 MUST 在 2 秒内完成。实现 MUST NOT 通过无界重试延长这些期限。

7. Lease 有效性与失败处理。Lease 续租 MUST 保持原始权威分区和 generation 绑定。获取失败、续租失败、lease 过期、权威连续性中断、lease 所有权无效，或原子 publication-and-release 操作失败，均 MUST fail-closed。实现 MUST 中止读取，丢弃所有已缓冲行和已构建响应，并且 MUST NOT 返回任何内容、部分页面、cursor、candidate identifier、provenance、trust metadata 或其他受保护读取元数据。过期或失败的 lease MUST NEVER 根据缓存观察结果被视为仍然有效。

8. 激活失败。Exclusive 获取超时、既有读取 drain 失败、权威不可用或激活提交失败，均 MUST NOT 被解释为激活成功或读取准入成功。权威 MUST 保留最后一个可证明的 generation，并 MUST 拒绝任何无法确认当前 fence 状态的操作。不允许部分激活或部分可见的读取结果。

9. 保证范围。本协议是规范性同步要求，不代表任何实现状态声明。仅进行 F 阶段证据验证是不充分的，因为 fence 可能在验证之后激活。仅依赖存储事务开始时的快照同样不充分，因为它不能串行化从读取开始直至最终响应发布的完整时间区间。两者均不能替代本节定义的 shared/exclusive admission 协议。

实现 MUST 证明每个受保护的生产读取入口，包括 MemoryReadVersion、MemoryReadAggregate、MemoryListChanges、zero-limit enumeration 和 replay enumeration，均参与同一 admission 协议。任何生产读取入口 MUST NOT 绕过该 gate。

本节定义的是未来实现必须满足的行为，不声明 ForgetFenceAdmissionGate、原子 publication-and-release 或相关同步保证已经实现或通过运行时验证。

## 5. Storage RESTORE_FENCED 契约

### 状态模型

storage adapter MUST 提供权威恢复准入状态，至少包含：
- RESTORE_FENCED：恢复进行中、激活未完成，或恢复后的 authority 尚未证明当前；
- READ_ACTIVE：恢复激活及全部必要权威检查已经完成，允许受保护读取；
- UNKNOWN：无法确定状态、记录缺失/损坏或权威源不可用。

只有 READ_ACTIVE 允许 list_changes。RESTORE_FENCED 和 UNKNOWN 均拒绝。

### 与 #3188 十态恢复协调器的只读投影

规范性独立性与本契约内恢复准入接口

本契约完全自洽，不依赖 PR #3188 已合并、已批准或已完成。下文对 #3188 及其十态映射的引用仅作为兼容性示例，不构成实现前提、权威性声明，也不意味着目标分支中已经存在被引用的规范文件。

规范性接口完全由本契约定义：

D MUST 提供后端中立的 RestoreAdmissionGate，包含 acquire_shared(authority_partition, deadline)、acquire_exclusive(authority_partition, deadline) 和 release(lease_id) 操作。

准入门 MUST 持久化维护单调递增的 gate_epoch，并具有三个状态之一：READ_ACTIVE、RESTORE_FENCED 或 UNKNOWN。

READ_ACTIVE 允许共享读取准入；RESTORE_FENCED 拒绝共享准入；UNKNOWN、状态缺失、状态损坏、权威不可用或 epoch 无法验证时 MUST 拒绝准入。

共享租约 MUST 绑定到精确的 authority partition 和 gate epoch，并 MUST 持续有效直至最终响应发布线性化点。

安装或变更恢复围栏 MUST 获取独占准入。独占操作 MUST 阻止新的共享租约，等待现有共享租约完成或中止，并在释放独占权前持久化提交新 gate 状态。

共享租约获取的最长等待时间 MUST 为 250 ms。受保护读取 MUST 在租约获取后 2 秒内完成受保护工作和响应发布。无法在该期限内维持或续租的租约 MUST 失效，整个缓冲响应 MUST 被丢弃。

独占准入获取的最长等待时间 MUST 为 2 秒。超时 MUST NOT 允许将围栏转换报告为完成，也 MUST NOT 允许受保护读取绕过准入门。

gate 状态、epoch、租约所有权和转换顺序 MUST 由每个适用 authority partition 对应的单一持久化线性化权威维护。进程内 mutex、缺少跨域协调的 SQLite 本地观察、缓存状态和墙上时钟排序 MUST NOT 替代该权威。

acquire、renew、release 或状态转换失败或结果不明确时 MUST fail-closed。不得发布任何缓冲内容、provenance、trust 信息、candidate metadata 或 cursor。

现有三态映射仍作为抽象投影有效：READ_ACTIVE 允许；RESTORE_FENCED 拒绝；UNKNOWN 拒绝。

十态协调器表格及后续 #3188 引用均为非规范性的映射示例。如果任何示例性表述与本地定义的接口冲突，以本接口为准。

本契约规范性定义自身的**只读三态读取门控接口**（`READ_ACTIVE`、`RESTORE_FENCED`、`UNKNOWN`）以及由 `ensure_restore_activated()` 消费的映射规则。PR #3188（`10-storage-consistency/unified-forget-restore-fenced-witness-contract.md`）仅作为拟议中的十态五域恢复协调器的追踪与兼容性示例保留；它不拥有本契约的读取门控接口，不构成本契约的规范前提，其状态模型也不是本契约规则生效的必要条件。下方映射由本契约自行定义；此处不声称 PR #3188 已获批准或已实现：

| #3188 协调器状态 | 投影后的 §5 读取门控状态 | 读取准入 | 必需的持久化前提与边界 |
|---|---|---|---|
| `READY` | `READ_ACTIVE` | 允许 | 持久化 `READY` 转换记录、独立 Witness seal 及匹配的已提交 `RestoreId` / `CoordinatorEpoch` / `state_digest` 均已回读验证；全局准入屏障已释放。 |
| `IDLE` | `READ_ACTIVE` | 允许 | 不存在已准入恢复、不存在活跃的 #3188 全局 Forget/恢复准入屏障，且持久化稳态权威/锚点验证成功；若缺失或未验证则投影为 `UNKNOWN`。 |
| `RESTORE_FENCED` | `RESTORE_FENCED` | 拒绝 | 总闭门状态；所有受保护读取 fail-closed。 |
| `PHASE_1_FENCE_SNAPSHOT` | `RESTORE_FENCED` | 拒绝 | 正在捕获快照清单与阶段一 Witness seal，门控保持关闭。 |
| `PHASE_2_STAGE_VALIDATE` | `RESTORE_FENCED` | 拒绝 | 正在私有暂存与校验，任何暂存状态均不可见。 |
| `PHASE_3_RECONCILE` | `RESTORE_FENCED` | 拒绝 | 正在跨存储域权威对账，门控保持关闭。 |
| `PHASE_4_COMMIT_PREPARED` | `RESTORE_FENCED` | 拒绝 | 已持久化 `COMMIT` 决策与 commit-prepared 回执，门控在阶段五完成前保持关闭。 |
| `PHASE_5_ACTIVATE` | `RESTORE_FENCED` | 拒绝 | 正在执行参与方激活，门控在持久化 `READY` 记录与 Witness seal 回读验证前保持关闭。 |
| `DEGRADED_FENCED` | `RESTORE_FENCED` | 拒绝 | 全局准入屏障关闭的可用性围栏状态；超时或部分确认均不会弱化门控。 |
| `ABORTED_ROLLBACK_DETECTED` | `RESTORE_FENCED` | 拒绝 | 该 `RestoreId` 的终态回滚/分叉/完整性隔离；需要新的运维授权恢复谱系与更新的 Witness tuple。 |
| 缺失 / 损坏 / 不可读 / 过期 `CoordinatorEpoch` 或 `state_digest` 不匹配 | `UNKNOWN` | 拒绝 | 当协调器状态、全局屏障或 Witness 绑定摘要无法确定时 fail-closed。 |

- **持久化边界**：生产读取路径 MUST 将协调器状态视为只读的持久化投影，且 MUST NOT 写入、推进、清除或在本地合成协调器转换状态。本契约自身定义持久化边界：持久化协调器日志写入、Witness seals、全局准入屏障更新以及 `release_restore_gate` 转换均不属于生产读取路径；这些操作只能由本契约定义的权威边界执行，不得由本地读取路径组件执行。#3188 仅作为追踪与兼容性示例保留；它不拥有本契约的规范权威，也不是本契约的规范前提。
- **读取路径消费与原子屏障串行化规则**：由于本契约自身定义权威准入门及其线性化规则，生产读取路径 MUST 仅将持久化协调器状态作为只读投影消费，且 MUST NOT 写入、推进、清除或在本地合成协调器转换状态。读取 MUST 在执行受保护操作前获取本契约定义的、绑定 epoch 的共享读取准入租约，并且 MUST 将该租约持有至最终响应发布完成。该租约 MUST 与本契约定义的独占准入屏障转换串行化：独占转换 MUST 阻止新的共享准入，并且 MUST 等待此前已准入的所有共享租约释放或中止后才能继续。读取路径 MUST 只接受经过验证、持久化且当前有效的状态；其 `gate_epoch`、`CoordinatorEpoch` 和 `state_digest` MUST 满足本契约的验证规则；`READ_ACTIVE` 允许准入，`RESTORE_FENCED` 拒绝准入，`UNKNOWN` MUST fail closed。若共享租约无法在 250 ms 内获取，或最终响应无法在 2 s 内发布完成，读取 MUST fail closed。发生任何租约、epoch、屏障或验证失败时，读取路径 MUST 丢弃所有已缓冲的响应内容，且 MUST NOT 发布受保护数据。MUST NOT 将缓存的、`READY` 之前的、未持有租约的或未经验证的观察结果视为准入权威。#3188 仅作为追踪与兼容性示例保留；它不拥有本契约的规范权威，也不是本契约的规范前提。

### ensure_restore_activated() 事务契约

未来 helper ensure_restore_activated() MUST：

1. 在取得事务/串行化边界后、读取 commit_log、memory 行、scope 元数据或 cursor 状态前运行。
2. 在与 list_changes 相同事务内读取权威恢复状态及其 activation generation/anchor。
3. 验证恢复激活记录完整、可信且当前；针对权威 high-water 校验 D fence generation、I permission epoch、D commit cursor 的单调防回滚。
4. 验证不存在待激活恢复，且没有任何恢复参与方仍处于 fenced 状态。仅恢复本地 SQLite 文件 MUST NOT 清除跨存储恢复围栏。
5. 仅当 READ_ACTIVE 且 activation witness 完整、不回退时返回成功；fenced 状态返回专用内部 RESTORE_FENCED 拒绝；UNKNOWN 或不可读状态返回不可用/权威无效拒绝。
6. 通过保持同一事务或等价准入锁，确保门控观察在完整 ChangePage 形成和事务关闭期间持续有效。
7. 读取不得推进、清除或重写恢复围栏。读取只是观察者，不是恢复协调器。

恢复状态转换 MUST 单调：只有认证恢复验证、live-authority 再验证、必要参与方激活、activation witness 持久提交全部完成后，RESTORE_FENCED 才可转为 READ_ACTIVE。恢复失败或中断必须保持 fenced。部分激活后禁止自动回退为 READ_ACTIVE。

当前 restore_gate.rs 已有认证防回滚锚点，以及 write_authenticated_anti_rollback_anchor、bind_restore_anchor、validate_restore_candidate_details_with_key、validate_live_authority_for_restore、restore_backup_with_authenticated_gate 中的单调性检查。这些设施是未来门控的输入，不证明当前已经存在实时 RESTORE_FENCED 读取准入状态。实读源码中没有 ensure_restore_activated()，list_changes 中也没有此检查。

### 事务与页面原子性

- 门控检查、当前性比较、commit-log 枚举、scope 过滤、cursor 派生 MUST 共享同一串行化读取准入边界。
- limit=0 路径仍 MUST 执行权威和恢复准入；门控通过前 MUST NOT 回显调用方提供的 cursor。
- 门控拒绝或任何行、schema、scope 完整性错误 MUST 返回无 records、无 next_cursor。
- 迭代器部分结果 MUST NOT 逃逸。adapter MUST 在发布 ChangePage 前完成全部检查。
- 事务无法启动、门控状态无法读取或并发状态转换无法串行化时，读取 fail-closed。
- Storage 错误转换 MUST 在可信审计边界保留内部原因，同时保持公开协议响应不泄漏。

## 6. 确定性 fail-closed 决策矩阵

这三类条件的内部评估顺序固定为：

1. **PermissionEpoch 当前性**：比较所有绑定证据 epoch 与权威 policy-domain high-water。过期、不匹配或无法证明当前的 epoch 最先拒绝。
2. **ForgetFence 当前性**：只有已知 Inactive 才允许。Active、Completed、Unknown、不可用，或准入边界前已激活的 fence 均拒绝。
3. **恢复准入**：只有 READ_ACTIVE 允许。RESTORE_FENCED、UNKNOWN、激活不完整或 activation witness 无法证明均拒绝。

该端到端顺序是未来编排必须满足的不变量，并非当前 `VerifiedReadAuthority::verify` 已保证的属性。实读 `crates/memory-runtime/src/evidence_verify.rs:117-140` 仅比较三类证据彼此的 epoch，然后评估 ForgetFence state；它没有读取或比较持久化 policy-domain high-water。`crates/memory-authorization/src/epoch_registry.rs:89-94` 明确声明 `PermissionEpochRegistry` 仅为进程内模型，不是持久化授权权威。此外，`crates/memory-runtime/src/evidence.rs:69-93` 表明 `ForgetFenceEvidence::issue` 会先评估 effective fence，可能在 `verify` 被调用前就因 Active/Unknown 而拒绝。因此 epoch-first MUST 在整个流水线强制执行：持久化 high-water/连续性校验 → `ForgetFenceEvidence::issue` → `VerifiedReadAuthority::verify`（包括其证据相等性与 fence 检查）→ D 恢复门控。当前 verifier 内部先比较证据 epoch 再检查 fence，并不能单独闭合此缺口。该确定性顺序 MUST NOT 对外暴露为资源存在性或 cursor 侧信道。

| 场景 | 内部决策 | 必须分类 | 公开结果 |
|---|---|---|---|
| PermissionEpoch 低于绑定 fence/commit epoch | 在 fence 或 storage 枚举前拒绝 | EPOCH_EXPIRED | 通用受保护读取拒绝 |
| PermissionEpoch 不相等，但请求并非严格低于另外两个证据 epoch | 在 fence 或 storage 枚举前拒绝 | PERMISSION_EPOCH_MISMATCH | 通用受保护读取拒绝 |
| 权威 PermissionEpoch high-water 不可用、有 gap，或无法在本契约规定的固定 PermissionEpoch 同步限制内完成重放 | 拒绝；不回退缓存 | PERMISSION_EPOCH_UNAVAILABLE | 通用 unavailable/denied；无数据 |
| ForgetFence 为 Active | 证据签发或 F 验证时拒绝 | FORGET_FENCE_ACTIVE / FenceBlocked | 通用受保护读取拒绝 |
| ForgetFence 为 Completed、Unknown 或不可用 | 拒绝；仅 Inactive 可准入 | FORGET_FENCE_UNKNOWN 或 FENCE_AUTHORITY_UNAVAILABLE | 通用受保护读取拒绝 |
| 恢复状态为 RESTORE_FENCED | D 在 commit-log 访问前拒绝 | RESTORE_FENCED | 通用 unavailable/denied；无数据 |
| 恢复状态 UNKNOWN、缺失、损坏、过期或不可读 | D 在 commit-log 访问前拒绝 | RESTORE_GATE_UNAVAILABLE | 通用 unavailable/denied；无数据 |
| 三类条件同时存在 | epoch 拒绝优先；F 停止，D 不会进入 | EPOCH_EXPIRED 或 PERMISSION_EPOCH_MISMATCH | 相同通用受保护读取拒绝 |
| epoch 当前有效，ForgetFence 阻塞，且恢复也 fenced | ForgetFence 拒绝优先；D 不会进入 | FORGET_FENCE_ACTIVE / FenceBlocked | 相同通用受保护读取拒绝 |
| epoch 当前、ForgetFence Inactive，但恢复 fenced | D 在枚举前拒绝 | RESTORE_FENCED | 相同通用 unavailable/denied |

任何拒绝响应均 MUST NOT 包含：
- 任何 ChangeRecord 或部分累积列表；
- next_cursor、previous cursor、commit sequence、页计数或 cursor 派生布尔值；
- resource ID、tenant 是否存在、memory/version 是否存在、scope 元数据、restore generation 或 fence 元数据；
- 能揭示受保护资源或 fence 是否存在的不同响应结构。

公开映射 MUST 保留 mcp-transport-and-memory-read-contract.md 中既有 JSON-RPC/tool 错误层级区分：受保护读取拒绝属于 tool execution result，而不是 JSON-RPC Invalid Params。公开响应 MUST NOT 把 Unauthorized 转成 NotFound，或暗示已权威确认资源不存在。

## 7. 错误、审计与可观测性契约

### 内部错误分类

实现 MUST 在可信边界保留类型化内部分类：
- EPOCH_EXPIRED、PERMISSION_EPOCH_MISMATCH、PERMISSION_EPOCH_UNAVAILABLE；
- FORGET_FENCE_ACTIVE、FORGET_FENCE_UNKNOWN、FENCE_AUTHORITY_UNAVAILABLE；
- RESTORE_FENCED、RESTORE_GATE_UNAVAILABLE；
- VERIFIED_READ_EVIDENCE_MISSING、VERIFIED_READ_BINDING_MISMATCH；
- CANONICAL_COMMIT_BEHIND_FENCE、STORAGE_TRANSACTION_UNAVAILABLE。

前两类 epoch/fence 错误在适用时映射到现有 EvidenceVerificationError 分类（EpochExpired、PermissionEpochMismatch、FenceBlocked、UnknownField）。RESTORE_FENCED 和 RESTORE_GATE_UNAVAILABLE 是拟议的 storage 分类，当前 StorageError enum 中并不存在。实现 MUST NOT 声称这些新 storage variant 已经存在。

### 可信审计字段

拒绝审计事件 SHOULD 包含：
- request/trace correlation ID；
- decision code 与确定性决策阶段；
- component 与 contract version；
- tenant/policy-domain 假名化引用；
- principal 假名化引用（绝不包含凭据材料）；
- observed 和 required PermissionEpoch；
- observed Forget-fence generation/cursor 及规范化 fence state；
- restore state 与 activation generation（若可知）；
- 内部决策使用的 canonical commit cursor；
- transaction/admission-boundary ID；
- timestamp 与 outcome。

审计记录 MUST 按仓库审计策略追加写入或具有等价防篡改能力。MUST NOT 包含凭据、bearer token、cookie、原始 AuthorizationEvidence 载荷、记忆内容或未脱敏资源 ID。审计数据 MUST 保持内部属性，MUST NOT 复制到工具错误文本。

### 对外错误映射

- 传输认证失败保持为认证/dispatch 拒绝，不暴露身份细节。
- 证据不匹配和 ForgetFence 激活映射为现有非泄漏受保护读取拒绝类别（通常为 Unauthorized）。
- RESTORE_FENCED 和恢复权威不可用映射为通用、非泄漏 unavailable/denied 结果；MUST NOT 暴露恢复阶段、参与方数量、anchor 或 cursor。
- 所有内部分类均通过上述可信审计字段记录；不向调用方返回详细错误字符串。
- JSON-RPC envelope 错误、工具参数错误、传输认证失败、授权拒绝、storage/runtime 失败必须保持为不同层级。错误层级 MUST NOT 仅因为读取被拒绝而被改写成 Invalid Params。

## 8. 实施债务登记 — 解冻前保持冻结

以下为必需的实施登记，不是已完成改动报告。本任务不修改任何 Rust 文件。每一项均保持 OPEN，待纯架构冻结解除后另行授权。

| 债务 ID | 目标 crate/文件与已核实符号 | 解冻后所需改动 |
|---|---|---|
| D-3129-01 | crates/bmcp-server/src/transport_auth.rs — AuthenticatedTransportIdentity、from_verified_claims、TransportAuthenticator | 增加必选类型化 PermissionEpoch 和 AuthorizationEvidence 透传；拒绝缺失/不匹配；不得从原始 claims mint 证据。 |
| D-3129-02 | crates/bmcp-server/src/composition.rs — ProductionMemoryReadComposition::open、handle_request | 将直接 SQLite read-port 生产组合替换为 runtime 所有的 verified-read 编排；注入 backend-neutral storage port。 |
| D-3129-03 | crates/bmcp-server/src/sqlite_memory_read.rs — SqliteMemoryReadPort::search_candidates | 删除直接生产 list_changes 调用；改由 memory-runtime 路由。所有读取入口，包括 replay 和 limit=0 枚举，使用相同门控。 |
| D-3129-04 | crates/memory-runtime/src/evidence_verify.rs — VerifiedReadAuthority::verify | 保留精确证据绑定；只暴露 storage-port handoff 所需的不可变已验证快照维度；保留 fail-closed 错误优先级。 |
| D-3129-05 | crates/memory-runtime/src/evidence.rs、verified_read.rs — ForgetFenceEvidence、CommitEvidence、VerifiedReadAuthority | 将读取快照绑定到请求 principal/tenant/scope/operation/epoch/fence/commit 切面；防止旧证据复用和跨请求替换。 |
| D-3129-06 | crates/memory-storage/src/lib.rs — StorageError 与 storage read port 契约 | 定义 backend-neutral verified-read handoff 形状和类型化恢复围栏拒绝；不得依赖 memory-runtime 或形成 crate 循环。 |
| D-3129-07 | crates/memory-storage-sqlite/src/lib.rs — SqliteMemoryStorage::list_changes | 增加同事务恢复准入、high-water 复核、页面原子缓冲，以及每条快速/查询路径之前的 ensure_restore_activated()。 |
| D-3129-08 | crates/memory-storage-sqlite/src/restore_gate.rs — bind_restore_anchor、validate_live_authority_for_restore、restore_backup_with_authenticated_gate | 增加持久化权威 RESTORE_FENCED/READ_ACTIVE 状态与 activation witness，集成现有防回滚 anchor 检查；恢复失败时保持 fenced。 |
| D-3129-09 | crates/bmcp-server/src/memory_read.rs — MemoryReadPortError、tool_error_text | 将内部拒绝映射为不泄漏的稳定工具结果，同时保留错误层级区分。 |
| D-3129-10 | crates/memory-authorization/src/epoch_registry.rs 与 crates/memory-authorization/src/forget_fence.rs — PermissionEpochRegistry、ForgetFenceState | PermissionEpoch 持久化 high-water、连续性与 ForgetFence 当前性均由本契约定义；不得将 #3101 作为权威来源，也不得将 #3114 作为 fence-currentness 的规范所有者。 |

| D-3129-11 | 持久化授权权威边界；`crates/memory-authorization/src/epoch_registry.rs:14-30` 的 `PolicyDomain` 与 :89-94 的进程内 `PermissionEpochRegistry` | 定义/集成以认证 `(policy_domain, issuer)` 为键的持久化 high-water 与连续性接口；验证精确域绑定、连续 invalidation sequence、epoch/high-water 单调性，并在 gap/不可用时 fail-closed。该持久化检查是读取准入第一阶段，MUST 先于 fence evidence 签发。 |
| D-3129-12 | `crates/memory-runtime/src/evidence.rs:69-93` — `ForgetFenceEvidence::issue` | 重排完整流水线，确保调用本方法前已证明持久化 PermissionEpoch high-water；防止 Active/Unknown fence 短路优先于过期 epoch。通过结构强制前置条件，或显式传入不可变的 epoch-currentness proof。 |
| D-3129-13 | `crates/bmcp-server/src/sqlite_memory_read.rs:232-272` — `SqliteMemoryReadPort::read_verified` | 将内容读取路由到与 `list_changes` 相同的 H → F → D 门控；将 `MemoryReadVersion` / `MemoryReadAggregate` 绑定到 `FenceOperation::Read`；在 `read_memory`、`read_revision`、`read_content_trust` 前门控，并在同一事务快照中完成全部读取。 |

本 PR 不得将任何一项标记为 implemented、verified 或 closed。

## 9. 解冻后验证矩阵

实现 PR MUST 为下列每一项增加测试。仅有单元测试不足以证明事务竞态；所需集成测试必须使用独立 SQLite 连接或等价并发 actor。

| 测试 ID | 必需设置 | 必需断言 |
|---|---|---|
| V-01 | 传输身份缺少 PermissionEpoch | 在任何 storage 调用前拒绝请求。 |
| V-02 | 缺少 AuthorizationEvidence | 拒绝请求；不得合成/默认证据。 |
| V-03 | identity principal 或 tenant 与 AuthorizationEvidence 不同 | binding mismatch；不调用 storage。 |
| V-04 | identity epoch 与 AuthorizationEvidence epoch 不同 | binding mismatch；不调用 storage。 |
| V-05 | authorization、fence、commit evidence epoch 过期/不匹配 | 按确定性规则返回 EpochExpired 或 PermissionEpochMismatch；epoch 拒绝后不继续 fence/storage 查询。 |
| V-06 | #3101 撤销流存在 gap 或 authority provider 不可用 | 受保护读取 fail-closed；不使用旧缓存；保持 policy-domain 隔离。 |
| V-07 | ForgetFence Active | FenceBlocked；不执行 list_changes 查询，无 page/cursor。 |
| V-08 | ForgetFence Completed、Unknown 或不可用 | 拒绝；仅 Inactive 接受。 |
| V-09 | commit cursor 为零或落后于 observed fence | 拒绝；无数据或 cursor。 |
| V-10 | 恢复状态 RESTORE_FENCED | storage 返回内部 RESTORE_FENCED；不访问 commit_log 语句/行；无 checkpoint/cursor。 |
| V-11 | 恢复状态缺失、损坏、UNKNOWN 或不可读 | 以 RESTORE_GATE_UNAVAILABLE fail-closed。 |
| V-12 | limit=0，且 epoch 过期、fence 激活或 RESTORE_FENCED | 仍执行门控；拒绝时不回显调用方 cursor。 |
| V-13 | F 验证与 D 准入之间并发激活恢复围栏 | D 检测/串行化转换；无旧读取越过围栏。 |
| V-14 | list_changes 期间激活恢复围栏 | 激活与读取串行化；读取要么完整发生在围栏前，要么整体拒绝，绝不部分可见。 |
| V-15 | 已缓冲部分行后出现行解码/scope/schema 错误 | 丢弃整页；next_cursor 不存在。 |
| V-16 | PermissionEpoch、ForgetFence、RESTORE_FENCED 同时失败 | 内部按 epoch-first 分类；公开响应通用；无数据/cursor/元数据。 |
| V-17 | 两个 tenant 并发执行 Read/Forget/Replay | 不混用跨 tenant 证据、epoch、fence 或 cursor；符合 #3114。 |
| V-18 | Replay 调用所有生产枚举入口 | 没有 replay 路径绕过 F 或 D 门控。 |
| V-19 | 认证恢复在 activation witness 提交前中断 | 重启后状态仍为 RESTORE_FENCED。 |
| V-20 | restore anchor 或 live high-water 回退 | 拒绝激活；读取保持 fenced。 |
| V-21 | 每条负向路径发出审计事件 | 内部必需字段完整；无凭据/内容/原始资源 ID；公开响应不泄漏。 |
| V-22 | transport、JSON-RPC、tool、runtime、storage 边界错误映射 | 错误层级保持区分；受保护拒绝不变成 Invalid Params 或泄漏存在性的 NotFound。 |

| V-23 | AuthorizationEvidence、ForgetFenceEvidence、CommitEvidence 的 epoch 彼此相等，但低于持久化 high-water；ForgetFence 为 Active 和/或恢复为 RESTORE_FENCED | 持久化 epoch-first 检查必须在 `ForgetFenceEvidence::issue`、`VerifiedReadAuthority::verify` 的 fence-state 评估及 D 恢复准入前以过期拒绝；不得观察到 fence/restore/data 结果。 |
| V-24 | 三类证据 epoch 彼此相等但相对持久化 high-water 已过期；ForgetFence 为 Unknown 或其 authority 不可用 | 首先由持久化 PermissionEpoch 阶段拒绝；不得让 `ForgetFenceEvidence::issue` 的 FenceUnknown/FenceUnavailable 抢先于 epoch 结果。 |
| V-25 | `read_verified` 请求的 permission_epoch 过期或不匹配，包括三类证据彼此相等但相对持久化 high-water 已过期 | 在任何内容读取前拒绝；不得调用 `read_memory`、`read_revision` 或 `read_content_trust`，也不得返回响应 metadata。 |
| V-26 | `read_verified` 遇到 ForgetFence Active、Unknown、Completed 或不可用 | 经 verified authority fail-closed；不得泄漏 content/trust/provenance 或部分响应。 |
| V-27 | `read_verified` 遇到 RESTORE_FENCED、恢复状态缺失/损坏/UNKNOWN 或 activation witness 无效 | 同一事务恢复门控必须在首次内容读取前拒绝；content/trust/provenance/metadata 零泄漏。 |
| V-28 | F 验证与 `read_verified` 内容读取之间或读取期间并发激活恢复围栏 | 事务/串行化边界确保读取完整排在激活前，或整体拒绝；拒绝时不得泄漏 content、trust、taint、provenance、candidate ID 或部分响应。 |
| V-29 | 将 PermissionEpochAdmissionGate shared lease 获取延迟至超过 250 ms，或使经过认证的 policy-domain/issuer high-water 无法证明。要求在 ForgetFenceAdmissionGate shared admission、F 验证或任何 storage 访问之前拒绝。 | 获取操作 MUST 在 250 ms 内终止。不得获取 ForgetFence lease，不得执行 storage 操作或 F 验证。所有缓冲响应状态必须不存在。不得对外暴露任何内容、部分响应、cursor、provenance、trust metadata 或其他受保护元数据。 |
| V-30 | 保持既有 shared reader 处于活动状态，同时由协调撤销或激活操作请求所需权威的 exclusive admission，并阻止 exclusive 获取在 2 秒内完成。 | Exclusive 获取 MUST 在 2 秒内终止并被拒绝。新 generation 不得成为权威状态，不得报告激活成功。既有 reader 必须完成有效发布，或中止并丢弃响应。不得暴露部分激活、部分响应、cursor 或受保护元数据。 |
| V-31 | 分别注入以下任一场景：PermissionEpochAdmissionGate、ForgetFenceAdmissionGate 或 RestoreAdmissionGate 的 shared lease 续租失败，或三个 shared lease 中任意一个在最终响应发布前过期。每个权威均须作为独立故障场景进行测试。 | 每种场景下，受保护读取 MUST 整体中止。所有已缓冲行和已构建响应 MUST 被丢弃。原子 publication-and-release MUST NOT 提交。不得发布或对外暴露任何响应或部分响应、内容、cursor、candidate identifier、provenance、trust metadata 或其他受保护元数据。 |
| V-32 | 使 shared lease 释放或原子 publication-and-release 操作失败，包括 lease 所有权无效，或者释放确认缺失、无效或失败。 | 最终发布 MUST 被拒绝。不得记录成功发布。所有缓冲数据和响应元数据 MUST 被丢弃。任何内容、部分页面、cursor、provenance、trust metadata 或其他受保护元数据均不得对外可见。释放失败 MUST NOT 被视为发布成功。 |
| V-33 | 使受保护读取超过 2 秒端到端期限，覆盖 storage 工作、lease 续租、响应构建和最终响应发布。 | 操作 MUST 在 2 秒期限内终止并中止发布。不得发布任何响应，包括部分缓冲内容、cursor、candidate identifier、provenance、trust metadata 或其他受保护元数据。任何超时或取消路径 MUST NOT 绕过任一准入门。 |
| V-34 | 对成功的 lease 生命周期转换和拒绝路径生成可信审计记录。分别尝试未经授权地修改、删除、截断及重新排序持久化审计记录。 | 追加式或等效防篡改验证 MUST 检测每一次未经授权的修改尝试。必需审计事件保持可验证且顺序正确。审计记录不得包含凭据、bearer token、cookie、原始 AuthorizationEvidence、memory content 或未脱敏资源标识符。审计失败 MUST NOT 导致受保护内容或 cursor 泄漏。 |
| V-35 | 将 ForgetFenceAdmissionGate shared lease 获取延迟至超过 250 ms，或使其经过认证的 policy-domain/issuer generation 无法证明。此外，执行并发交错：受保护读取依次获取 PermissionEpochAdmissionGate → ForgetFenceAdmissionGate → RestoreAdmissionGate 的 shared lease，同时协调撤销、激活或恢复围栏安装操作请求所需权威的 exclusive lease。 | ForgetFence shared 获取 MUST 在 250 ms 内终止。获取失败时，必须在 F 验证或任何 storage 访问之前拒绝，且不得发布任何内容、部分页面、cursor、candidate identifier、provenance、trust metadata 或其他受保护元数据。并发执行 MUST 证明 shared 与 exclusive 操作均遵循相同的全局获取顺序 PermissionEpochAdmissionGate → ForgetFenceAdmissionGate → RestoreAdmissionGate；任何操作均不得逆序获取或持有权威，不得发生嵌套重入或交叉顺序获取。不得发生循环等待或死锁。所有已获取 lease 均 MUST 在每条退出路径中释放或中止。 |

## 10. 验收标准与变更边界

仅当以下条件全部成立时，本契约才算闭环：

1. 每个生产 BMCP 变更读取遵循 H → F → D；没有生产 BMCP composition 或 adapter 在 runtime 验证成功前调用 SqliteMemoryStorage::list_changes。
2. AuthenticatedTransportIdentity 携带必选 PermissionEpoch 和原始类型化 AuthorizationEvidence，并与同一请求不可变绑定。
3. F 通过 VerifiedReadAuthority::verify 验证 AuthorizationEvidence、ForgetFenceEvidence、CommitEvidence 后才准入 storage。
4. D 在 list_changes 事务/准入边界内通过 ensure_restore_activated() 检查 RESTORE_FENCED，复核当前 high-water，并在失败时不产生部分页或 cursor。
5. 三类负向条件及叠加状态遵循第 6 节确定性优先级，不泄漏资源/cursor/元数据侧信道。
6. 本契约自身定义 PermissionEpoch 撤销流的持久化边界、同步与准入语义；#3101 仅作为追踪与兼容性示例保留，不拥有本契约的规范权威，也不是本契约的规范前提。#3114 仅作为并发 Forget/Read/Replay 语义的追踪与兼容性示例保留；本契约不取代该主单，也不以其批准或完成作为规范前提。
7. 第 8 节实施债务必须另行授权、实现，并由第 9 节测试验证后，才允许升级实现状态。
8. 本纯架构 PR 仅新增双语 counterpart 元数据声明的三个文档文件，不修改源码、CI、workflow、Issue 或任何既有契约。
9. 按认证 policy-domain/issuer 分区键查询的持久化 PermissionEpoch high-water 与连续性检查是端到端准入第一阶段。它 MUST 在 `ForgetFenceEvidence::issue` 或任何 ForgetFence 评估之前完成；进程内 `PermissionEpochRegistry` 不具备权威性。
10. `read_verified` 内容访问 MUST 使用实际的 `MemoryReadVersion` / `MemoryReadAggregate` 授权 operation 映射到 `FenceOperation::Read`，并遵循 H → F → D；`ensure_restore_activated()` / `RESTORE_FENCED` 门控 MUST 在同一事务快照中先于 `read_memory`、`read_revision`、`read_content_trust`，任何失败均零泄漏。
