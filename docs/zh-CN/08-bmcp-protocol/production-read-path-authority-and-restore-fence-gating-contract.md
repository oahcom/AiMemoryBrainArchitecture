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
        - "Issue #3223: pure-architecture compliance replacement for #3129 (production BMCP read-path H -> F -> D linearized authority snapshot and RESTORE_FENCED gating)"
        - "Issue #3129 (closed/not_planned, superseded by #3223): historical origin and freeze-boundary record"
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
- Source revision: 32562d3ef8366923294c8bb4945e55d7ebc036c6

三份语言文件的 frontmatter 均声明 `canonical_status: Non-Canonical`，这与 `bilingual_counterpart` 所列的 `08-bmcp-protocol` 同级契约遵循同一约定：该字段仅表示本文档未登记入仓库的 canonical 文档注册表，并不撤销其规范效力。根目录 `.md` 是 EN 与 zh-CN 镜像的双语源文件，下文契约的效力来源为 `normative_status: Normative`。

# 生产读取路径权威与恢复围栏门控契约

- 契约版本：**1.0.0（草案）**
- 状态：**草案 / 未验证 / 纯架构契约**
- 范围：Issue #3223（正式纯架构合规替代单，替代已关闭的 Issue #3129）；BMCP 生产读取路径 H → F → D。
- 权威边界：本文定义所需架构与验收标准，不批准、不实现、也不背书任何 Rust 改动。

## 1. 目的、范围与非主张

本契约闭合从 BMCP 传输认证（H），经 memory-runtime 权威校验（F），到 canonical storage（D）的生产读取路径。生产 BMCP 读取在请求通过 runtime 的已验证权威门控、且 storage 事务独立通过恢复围栏门控之前，MUST NOT 进入 SQLite 变更枚举。

覆盖内容：传输身份与授权证据绑定；PermissionEpoch 的不可变透传与撤销当前性；`VerifiedReadAuthority` 的跨证据校验；与 `list_changes` 同一事务边界内的 storage 侧 `RESTORE_FENCED` 准入；确定性 fail-closed 决策、错误分类、审计证据与无侧信道响应；实现债务登记与解冻后验证。

本阶段为纯架构/文档阶段。Issue #3129 评论 IC_kwDOVwHcdc8AAAABwLWAxA 记录的冻结边界仍然有效。本文不修改任何 `crates/**`、`scripts/ci/**`、生成代码或既有契约。下文列出的每一项 Rust 改动在被单独授权并实现之前，均为**未完成的实现债务**；本文任何陈述都不意味着 Rust 代码已满足该要求。

## 2. 已验证源码基线与当前缺口

以下为目标分支源码的观察结果，不是拟议行为。来源以文件与符号引用而非行号引用，因为行位置易变，符号才是稳定锚点。

| 来源 | 已验证的当前结构 | 本契约闭合的缺口 |
|---|---|---|
| `transport_auth.rs` — `AuthenticatedTransportIdentity`、`from_verified_claims` | 携带 `principal_id`、`tenant_id`、`principal_class`、`scopes`、`capabilities`；`from_verified_claims` 校验非空值。 | 没有 `permission_epoch`，也没有 `AuthorizationEvidence` 字段。 |
| `composition.rs` — `ProductionMemoryReadComposition::open` | 打开 `SqliteMemoryStorage` 并直接构造 `SqliteMemoryReadPort`。 | 生产组装绕过了 memory-runtime 的权威编排。 |
| `sqlite_memory_read.rs` — `SqliteMemoryReadPort::search_candidates`、`read_verified` | `search_candidates` 只校验 principal 非空、推导 tenant scope，随后直接调用 `store.list_changes`；`read_verified` 直接调用 `read_memory`、`read_revision`、`read_content_trust`。 | 两个生产读取端口方法都未经 `VerifiedReadAuthority::verify` 即触达 storage。 |
| `evidence_verify.rs` — `VerifiedReadAuthority::verify` | 接受 `AuthorizationEvidence`、`ForgetFenceEvidence`、`CommitEvidence`，校验 principal、tenant、scope、operation、epoch、fence、commit。 | 生产 BMCP 组装未把读取路由到该校验器。 |
| `memory-authorization` 的 `evidence.rs` — `AuthorizationEvidence` | principal、tenant、scopes、operation 与 `PermissionEpoch` 字段均为私有，受信铸造时校验。 | 传输身份目前未端到端携带该证据。 |
| `memory-runtime` 的 `evidence.rs` — `ForgetFenceEvidence` | 私有铸造，仅在生效围栏为 `Inactive` 时签发；`Unknown` 与阻塞态失败。 | 生产读取路径未使用该证据门控。 |
| `memory-storage-sqlite` 的 `lib.rs` — `SqliteMemoryStorage::list_changes` | 校验 scopes，limit 为零时提前返回，查询 `commit_log` 并过滤 canonical 与权威 Forget 围栏。 | 没有 `RESTORE_FENCED` 检查，也没有包围它的恢复准入事务。 |
| `restore_gate.rs` 与适配器重导出 — `write_authenticated_anti_rollback_anchor`、`bind_restore_anchor`、候选校验、活权威校验、认证恢复 | 实现锚点与当前性校验；`bind_restore_anchor` 与激活使用 `BEGIN IMMEDIATE`。 | `list_changes` 中没有存储恢复准入门控（历史占位名 `ensure_restore_activated()` 在基线中不存在，已按 Issue #3223 废止）。 |
| `memory-storage` 的 `lib.rs` — `StorageError` | 含 `PermissionDenied`、`InvalidSchema`、`TransactionUnavailable`、`StaleVersion` 等相关类别。 | 本基线没有专用 `RESTORE_FENCED` 变体。 |
| `bmcp-server` 的 `memory_read.rs` — `MemoryReadPortError` | 稳定的 `Unknown`、`Unavailable`、`InvalidRequest`、`Unauthorized`、`NotFound`、`IntegrityFailure`。 | 若公开恢复状态细节会泄露资源存在性或恢复进度，则不得新增该类细节。 |

已检源码还确立了需要保留的不变量：

- `AuthorizationEvidence` 没有公开的未校验构造器，且不可从不可信传输输入反序列化。
- `ForgetFenceState::is_blocking` 将所有非 `Inactive` 状态视为阻塞，`ForgetFenceEvidence::issue` 拒绝 `Unknown` 与一切阻塞态。
- `VerifiedReadAuthority::verify` 在评估围栏之前先校验 epoch 相等；当授权 epoch 低于另外两者时为 `EpochExpired`，否则为 `PermissionEpochMismatch`。
- 既有认证恢复逻辑校验非回退的围栏代次、permission epoch 与 commit 游标。该防回滚行为不能替代实时读取准入门控。

## 3. H → F → D 生产拓扑

唯一允许的生产读取拓扑为：

    H: bmcp-server 传输认证与请求绑定
       → 已认证身份 + 不可变授权证据
    F: memory-runtime 已验证读取编排
       → VerifiedReadAuthority::verify(auth, forget_fence, commit)
       → 不可变已验证读取快照 / storage 端口调用
    D: memory-storage 端口 → memory-storage-sqlite
       → 同事务 RESTORE_FENCED 准入
       → 完整 ChangePage 或 fail-closed 错误
    H: 协议结果映射（拒绝时不返回部分页、游标或元数据）

### H — 传输与分发

1. 凭据字节 MUST 源自 JSON-RPC 参数与工具实参之外；`AuthenticatedTransportIdentity` 只能由受信 `TransportAuthenticator` 在凭据校验成功后产生。
2. H MUST 把 principal、tenant、principal class、scopes、capabilities、`permission_epoch` 与 `AuthorizationEvidence` 绑定到同一个已认证请求和同一个授权决策上，该绑定为强制要求。
3. H MUST NOT 从客户端实参、缓存 DTO 默认值、数据库行或未经权威 PermissionEpoch 源核验的传输声明推断 `permission_epoch`。
4. H MUST NOT 用请求提供的字符串铸造 `AuthorizationEvidence`；它 MUST 从受信授权解析器接收已签发的类型化证据。
5. 身份、证据或 epoch 缺失，principal/tenant/scope 为空，或认证结果为失败时，MUST 在任何 memory-storage 调用之前终止分发。

### F — runtime 权威校验

1. 对受保护读取，memory-runtime 是 BMCP 与 storage 端口之间唯一的编排边界。
2. F MUST 针对同一 principal、tenant、operation、scopes 与 `PermissionEpoch`，以 `AuthorizationEvidence`、`ForgetFenceEvidence`、`CommitEvidence` 调用 `VerifiedReadAuthority::verify`。
3. 变更枚举的操作 MUST 为 `MemoryListChanges`，并映射到 `FenceOperation::Read`。
4. runtime MUST 把 canonical scope 集合、tenant、principal、epoch、观测到的 Forget 围栏与 canonical commit 作为同一个绑定证据集校验；它 MUST NOT 组合为不同请求上下文分别铸造的、各自有效的证据。
5. F MUST NOT 将 Unknown 或不可用的权威源、缺失的证据字段、过期 epoch、非 `Inactive` 围栏，或滞后于观测围栏的 commit 游标视为成功读取。
6. storage 调用只能在 F 校验成功之后可达；生产 BMCP 代码 MUST NOT 直接构造或调用 `SqliteMemoryStorage::list_changes`。
7. 适配器 MUST 始终位于后端中立的 storage 端口之后；`memory-storage-sqlite` MUST NOT 通过导入 memory-runtime 造成依赖环；已验证编排负责向下调用，并提供 storage 竞态检查所需的已验证快照维度。

### 内容/版本读取 — 同一 F → D 门控

`SqliteMemoryReadPort::read_verified` 是受保护的生产内容读取路径，而非门控之后的便利操作。它直接调用 `read_memory`、`read_revision` 与 `read_content_trust`，因此这些调用中的每一个都 MUST 在与变更枚举相同的、由 runtime 拥有的 `VerifiedReadAuthority` 准入之后才可达。请求 MUST 携带与其语义实际相符的操作：`AuthorizationOperation::MemoryReadVersion` 与 `AuthorizationOperation::MemoryReadAggregate` 是真实的枚举变体，校验器将二者以及 `MemoryListChanges` 都映射到 `FenceOperation::Read`。内容读取 MUST NOT 仅为了复用证据而被改标为 `MemoryListChanges`。

对 `read_verified`，D MUST 在 `read_memory`、`read_revision` 或 `read_content_trust` 之前执行存储恢复准入检查（`RestoreGatePhase` 只读投影校验），并且 MUST 把门控观测、三项内容与信任读取、归属与 scope 校验以及响应构造保持在同一个 SQLite 事务或等价的串行化读取快照内。任何围栏、Unknown、损坏、不可用或并发激活的恢复状态都 MUST 使整个响应中止：不得逸出任何内容、来源、信任/污染标记、候选元数据或部分结果。当 `search_candidates` 在 `list_changes` 之后进行逐记录读取时，同一条快照规则同样适用。

### D — canonical storage 与恢复门控

1. D 只接受来自 runtime 拥有的已验证读取路径的受保护变更枚举；禁止 BMCP 绕过校验直接访问 SQLite。
2. `list_changes` MUST 在任何会产生结果的工作之前执行存储恢复准入检查（`RestoreGatePhase` 只读投影校验），包括 limit 为零的快速路径、游标处理、语句准备、行迭代与页元数据构造。
3. 该存储恢复准入检查 MUST 在与 `list_changes` 查询相同的 SQLite 事务或等价串行准入边界内执行；在事务之前、在另一连接上或依据过期缓存执行的检查不充分。
4. 门控 MUST 读取权威恢复状态；`RESTORE_FENCED`、Unknown、缺失或损坏、不可读、过期的激活证据，或事务/锁失败，都 MUST 拒绝该读取。
5. storage 事务 MUST 把恢复状态观测绑定到查询快照；围栏激活 MUST NOT 在门控检查成功与 commit-log 读取之间发生竞态。串行化 MUST 由某种事务或锁协议提供；诸如 `BEGIN IMMEDIATE` 只是可能机制之一，不是对当前 `list_changes` 实现的断言。
6. 若已验证快照携带 epoch、围栏与 canonical commit 观测，D MUST 在同一事务下将其与权威高水位标记比对；F 校验之后观测到的更新撤销或围栏 MUST 使该读取失效，而不留下检查时/使用时的时间差缺口。
7. D MUST 缓冲完整页面，并且只有在每一行、scope 校验与门控都成功之后才推导 `next_cursor`；任何失败都 MUST 丢弃整页并回滚或关闭事务。

## 4. AuthenticatedTransportIdentity 扩展与证据绑定

未来的 `AuthenticatedTransportIdentity` 契约 MUST 包含以下必需、不可省略的字段：

| 字段 | 必需语义 |
|---|---|
| `permission_epoch` | 来自权威授权/撤销解析器的类型化 `PermissionEpoch`；不是调用方选择的整数或可选默认值。 |
| `authorization_evidence` | 由受信签发方铸造的类型化 `AuthorizationEvidence`；不是原始 JSON、序列化断言，也不是其私有字段的重建副本。 |
| `principal_id` / `tenant_id` | 由证据绑定的精确身份对；禁止跨租户替换。 |
| `scopes` / `capabilities` | 规范请求维度；投影期间不得扩宽、回退或默认授予。 |

绑定不变量（均为强制要求）：

- `identity.permission_epoch` MUST 等于 `identity.authorization_evidence.permission_epoch()`。
- 证据的 principal 与 tenant MUST 等于已认证身份的 `principal_id` 与 `tenant_id`。
- 证据 scopes MUST 精确绑定该操作下已认证身份所携带的 canonical scopes；禁止子集放宽、scope 并集、隐式通配与有损归一化。
- 变更枚举时证据操作 MUST 为 `MemoryListChanges`；内容读取时 MUST 为实际选定的 `MemoryReadVersion` 或 `MemoryReadAggregate`。这些读取操作都映射到 `FenceOperation::Read`。
- 证据在请求生命周期内不可变；任何中间件、重试、回放处理器、适配器或 storage 层，都 MUST NOT 在 F 校验之后替换其 epoch 或证据。
- 原始证据对象 MUST 沿受信调用链传递；禁止由 principal、tenant、scope 或 epoch 字符串重建它。
- 字段缺失或不匹配时 MUST 在边界 fail closed，且 MUST NOT 引入会静默填充 epoch/证据、把缺失值视为零或接受历史未认证读取的兼容构造器。
- 凭据、令牌、cookie、原始授权载荷与机密材料 MUST NOT 出现在审计记录或协议错误中。

### I 所有的 PermissionEpoch 权威与 BMCP 读取路径消费

I（`09-security-governance/principal-actor-and-authorization-contract.md` 与 `09-security-governance/scope-and-revocation-policy.md`）仍是 `PermissionEpoch` 签发、撤销策略以及策略域/签发方授权语义的**唯一规范所有者**。本 `08-bmcp-protocol` 契约 MUST NOT 定义、重复或改变这些语义。BMCP 读取路径 MUST 消费 I 为已认证请求提供的权威持久化高水位与撤销/连续性接口；进程内 `PermissionEpochRegistry` 或缓存值 MUST NOT 替代 I 的权威。

BMCP 消费者阶段顺序是规范性的，且先于任何围栏评估：**先解析并校验 I 的权威持久化高水位；只有它成功之后，编排器才可以调用 `ForgetFenceEvidence::issue`；只有签发之后，才可以调用 `VerifiedReadAuthority::verify`；只有 F 成功之后，D 才可以评估恢复准入并读取数据。** 过期、超前于权威、不匹配、存在缺口或不可证明的 epoch，MUST 在签发环节检查或短路于 `Active`/`Unknown` 围栏状态之前就终止流水线。由于 `ForgetFenceEvidence::issue` 自身在铸造证据前评估生效围栏，调用方 MUST NOT 在该阶段之前调用它；解冻后的 API MUST 使该顺序在结构上可强制，而不是依赖调用点约定。

### 与 Issue #3101 的关系 — 有界撤销同步

Issue #3101 仅作为跟踪与兼容参考；其批准或完成状态不是规范性前提。下文数值仅定义 **BMCP 消费者侧同步边界、熔断器默认值与 fail-closed 读取准入行为**；它们不定义 `PermissionEpoch` 签发、撤销策略、分区、签发方授权或权威提供方语义，这些均由 I 独占所有。

- BMCP 消费者 MUST 在证据签发前，针对已认证请求解析 I 的权威持久化 `PermissionEpoch` 高水位及连续性/失效证明。它 MUST NOT 创建、签发、推进或重新解释 epoch、失效序列、策略域分区或签发方绑定。
- 高水位校验与共享租约获取 MUST 构成一个线性化准入步骤，或者获取 MUST 在准入前重新校验预期 epoch、失效序列与门控 epoch；撤销已提交的 epoch MUST NOT 取得有效共享租约。
- 单次同步尝试最长 100 ms；一次同步操作最多三次尝试，重试延迟为 25 ms 与 50 ms；包含连接建立与响应处理在内的总同步时间 MUST NOT 超过 250 ms。
- 任何重试、退避或队列等待都不得延长 250 ms 总期限，且实现 MUST NOT 静默放大这些参数或改为无界重试。
- 每个分区 MUST 有独立熔断器：连续五次同步失败使其打开 30 秒，其他分区不受影响。
- 熔断打开、高水位缺失、签名无效、序列缺口、回放缺口、epoch 回退、分区不匹配、签发方不匹配或同步期限耗尽，都 MUST 产生 `PERMISSION_EPOCH_UNAVAILABLE`，并 MUST 在证据签发、F 校验或任何 storage 访问之前终止请求。
- 请求 MUST NOT 回退到 `PermissionEpochRegistry`、过期缓存、其他签发方或其他策略域。
- epoch 不匹配 MUST 按第 6 节的确定性分类产生 `EPOCH_EXPIRED` 或 `PERMISSION_EPOCH_MISMATCH`。
- 每次失败都 MUST 丢弃已缓冲结果，且公开响应不得包含任何记录、内容、游标、页数、来源、信任元数据、资源存在性信息或部分响应。
- 内部审计 MUST 记录分区范围内的失败分类与同步结果，且不得记录凭据、原始授权证据、记忆内容或未脱敏的资源标识符。
- 任何绑定证据中比传输 epoch 更新的 epoch 都属不匹配，而不是可覆盖的字段；恢复 MUST 重新解析并重新铸造完整证据集，且 MUST NOT 就地修改已绑定请求的 epoch。

### 与 Issue #3114 的关系 — 并发 Forget/Read/Replay 准入

Issue #3114 仅作为跟踪与兼容示例保留；它在本契约下不拥有规范权威，其批准或完成不是规范性前提。

BMCP 读取路径 MUST 消费 I 的权威读取准入/撤销接口。本契约 MUST NOT 定义提供方的 epoch 签发、撤销转换、分区或签发方授权语义。

- 受保护读取 MUST 在校验持久化高水位之后、在 F 到 D 交接之前获取共享准入租约；该租约 MUST 绑定精确的已认证 `(policy_domain, issuer)`、`PermissionEpoch`、失效序列与门控 epoch。
- BMCP 消费者 MUST 在 storage 准入、完整结果缓冲、最终授权当前性校验与最终响应发布线性化点期间持续持有读取侧租约。若 I 的权威报告撤销、租约失效或 epoch 变化，BMCP 消费者 MUST 中止并丢弃完整缓冲响应。
- 撤销提交与读取侧准入的排序仅由 I 的权威接口决定。只有该接口确认读取在发布截断点仍获准入时，BMCP 才 MUST 发布；否则 MUST fail closed，且不得产生任何外部可见结果。
- 租约获取 MUST 在 250 ms 内完成，最终发布 MUST 在获取后 2 秒内完成；获取、维持、校验或释放失败都 MUST 中止整个读取，且 MUST NOT 发布已缓冲结果。
- storage 事务 MUST 在持有租约期间，将绑定的 epoch 与失效序列与权威高水位重新比对；进程内注册表或缓存 epoch MUST NOT 满足该校验。
- 读取 MUST NOT 在其租约过期、被撤销或无法验证之后发布；若最终校验失败，已缓冲在内存中的响应 MUST 被丢弃。
- `EPOCH_EXPIRED`、`PERMISSION_EPOCH_MISMATCH`、`PERMISSION_EPOCH_UNAVAILABLE` 与 `STORAGE_TRANSACTION_UNAVAILABLE` MUST 保持为彼此不同的内部失败分类，且都 MUST 映射为非披露的拒绝或不可用结果，外部可见记录、内容、游标、页数、来源、信任/污染元数据、候选标识符或部分响应均为零。
- 公开错误形态 MUST NOT 泄露撤销状态、资源存在性、策略域状态或内部门控状态。
- 该协议 MUST 同时用于 `list_changes` 与 `read_verified`；Replay MUST 使用同一顺序，且 MUST NOT 通过更低层的 storage 调用绕过它。
- 读取绑定到唯一因果一致截断，其中包含 epoch、围栏代次与游标、canonical commit 游标以及适用的类型化水印；它 MUST NOT 把更新的 epoch 与更旧的围栏、更新的 commit 游标与更旧的水印，或来自不同 tenant/策略域的观测组合在一起。
- F 到 D 的交接 MUST 携带足够的不可变观测维度，使 D 在权威高水位于 storage 准入前推进时能够拒绝该读取。在 D 准入之前激活的围栏 MUST 阻塞该读取；在读取事务快照之后激活的围栏 MUST 串行化于读取之后或使其失效，且 MUST NOT 对声称更晚因果截断的读取不可见。
- 仅在 F 校验处或仅在事务开始时执行的检查，不足以证明最终披露的当前性。

### ForgetFence 并发读取线性化

`ForgetFenceAdmissionGate` 是并发受保护读取与 ForgetFence 激活之间的规范同步边界。它 MUST 由按已认证 `(policy_domain, issuer)` 分区的持久化、可线性化权威支撑；进程内注册表、缓存围栏观测、证据快照或 storage 事务快照 MUST NOT 替代该权威。以下协议为强制要求：

1. **读取准入。** 在 F 证据校验之前，每次受保护读取都 MUST 从该门控获取共享读取租约，并绑定已认证策略域、签发方与该次获取时观测到的权威围栏代次。身份绑定缺失、代次未知、权威不可用或代次不可证明，都 MUST 拒绝该读取。
2. **围栏校验。** F MUST 针对绑定到该共享租约的精确代次校验 ForgetFence 证据；指向另一代次、更旧代次或不可证明代次的证据 MUST 被拒绝。F 校验成功本身 MUST NOT 独立授予绕过或释放该准入租约的权限。
3. **独占激活。** 任何 ForgetFence 激活或改变代次的转换都 MUST 从同一权威分区获取独占准入租约。独占获取 MUST 阻止新的共享读取租约被准入，并 MUST 等到此前所有已准入共享租约完成最终响应发布或已中止并丢弃；在排空完成之前，该激活 MUST NOT 提交新代次或成为外部权威。
4. **线性化。** 受保护读取 MUST 在授权、storage 准入、数据取回、响应构造与最终响应发布线性化点之间持续持有其共享租约。门控 MUST 提供原子的发布并释放操作或等价的线性化协议，在释放共享租约的同一边界上校验租约仍有效并提交最终响应发布。若该原子操作失败，释放确认 MUST NOT 被视为发布成功。独占激活只有在所有此前已准入的读取成功发布或未发布即中止之后，才可线性化。当一次读取同时持有多个准入权威的共享租约时，发布 MUST 在它所持有的全部租约上全有或全无：该原子操作 MUST 一并释放它们或整体失败，任一租约失败都 MUST 中止发布并丢弃响应，且 MUST NOT 把部分释放报告为发布成功。
5. **BMCP 读取侧获取顺序与死锁预防。** 受保护 BMCP 读取 MUST 先从 I 的权威 `PermissionEpoch` 读取准入接口获取共享准入，再获取 `ForgetFenceAdmissionGate`，最后获取 `RestoreAdmissionGate`；仅读取子集时也 MUST 保持该相对顺序。本条仅约束 BMCP 消费者侧共享读取获取。I、F 与 D 分别独占其撤销、激活、替换、移除与恢复围栏转换语义；本契约不规定提供方侧独占转换。BMCP 读取 MUST NOT 逆序获取，不得持有后获取的租约去获取更早的权威，也不得通过嵌套调用、回调、重试、回放或错误处理引入跨序获取、嵌套重入或锁序反转。
**跨权威提交协议。** 跨多个准入权威持有的租约释放，MUST 由单一提交协调器驱动，并由它为整个集合持有唯一的发布线性化点。协调器 MUST 分配稳定的事务 ID、绑定不可变的参与者集合摘要与提交记录版本、持久化每个参与者的预备状态，并承担恢复责任。持久提交记录是唯一的发布线性化点：参与者的逻辑释放在该记录存在之后才持久生效，物理释放 MAY 在其后完成，但 MUST 幂等且本身永不可外部观测，任何参与者不得在该点之前完成不可逆释放。提交记录之前崩溃解析为中止；之后崩溃在恢复时解析为提交；恢复后的重放 MUST 幂等，重复提交请求 MUST 收敛到同一已记录结果；外部发布 MUST 仅在提交记录存在之后、且仅通过幂等的发布并释放操作发生。对外部发布端的投递 MUST 以稳定事务 ID 作为幂等键，重复的发布请求 MUST NOT 产生第二份可见结果，且已发布结果在恢复后 MUST 能与提交记录核对。
6. **固定期限。** 共享租约获取 MUST 在 250 ms 内完成；完整受保护读取（含续租、storage 工作、响应构造与发布）MUST 在 2 秒内完成；独占获取 MUST 在 2 秒内完成。有界期限 MUST NOT 替代、削弱或豁免该顺序不变量，也 MUST NOT 通过无界重试被延长。
7. **租约有效性与失败。** 续租 MUST 保持原权威分区与代次绑定。获取失败、续租失败、租约过期、权威不连续、租约归属无效，或原子发布并释放操作失败，都 MUST fail closed：中止读取，丢弃所有已缓冲行与已构造响应，不返回任何内容、部分页、游标、候选标识符、来源、信任元数据或其他受保护读取元数据。失败或过期的租约 MUST NEVER 依据缓存观测被判定为有效。
8. **激活失败。** 独占获取超时、排空既有读取失败、权威不可用或提交激活失败，都 MUST 未被解释为激活成功或读取准入成功；权威 MUST 保留其最后可证明的代次，并拒绝任何无法确立当前围栏状态的操作。不允许部分激活或部分可见的读取。
9. **保证范围。** 本协议是规范性同步要求，不是实现状态断言。仅 F 阶段证据校验不足，因为围栏可在校验之后激活；仅 storage 事务起始快照同样不足，因为它未把完整区间串行化到最终响应发布为止。

每个已获取租约都 MUST 在成功、失败、超时、取消与错误退出路径上被释放或中止。实现 MUST 证明：三权威之间的任何执行交错都不会产生循环等待或死锁，覆盖共享读者、独占转换、嵌套操作、重试与恢复编排，且 MUST 覆盖全部三个权威而非仅成对顺序检查；并证明每一次受保护生产读取——`MemoryReadVersion`、`MemoryReadAggregate`、`MemoryListChanges`、零 limit 枚举与回放枚举——都参与同一准入协议，没有任何入口可绕过该门控。本节定义未来必需行为，并不声称 `ForgetFenceAdmissionGate`、原子发布并释放或相关同步保证当前已实现或已运行时验证。

## 5. Storage RESTORE_FENCED 契约

### SSOT 边界与只读协议投影（Issue #3223）

`10-storage-consistency`（Issue `#3221` 及 `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md`）是存储恢复状态机（`RestoreGatePhase`）与全局五域锁序（`D4 → D1 → D2 → D3 → D5`）的**唯一 SSOT**。本 `08-bmcp-protocol` 规范 MUST NOT 复制或重新定义存储恢复状态机，仅定义供 BMCP 受保护读取消费的**只读协议准入投影**：

- `READ_ACTIVE` — 仅当 Issue `#3221` 规范 SSOT 状态为 `RestoreActivated`，且五个参与方释放回执均已持久记录、全局 `DENY → OPEN` 准入屏障 CAS 已提交，并具有有效且非回退的激活见证时，才投影为此态（PR `#3188` 仅保留信息性的激活后别名：`IDLE`）；可准入受保护读取；
- `RESTORE_FENCED` — 由 Issue `#3221` 全部未激活规范 SSOT 状态（`RestoreFenced`、`AnchorAndWitnessVerified`、`DomainWatermarksReconciled`、`ProjectionsPurgedOrRebuilt` 及异常隔离态 `Quarantined`——在管理员显式审计重触发前永久 fail-closed——以及 PR `#3188` 信息性围栏别名 `READY`（绝不作为激活别名；除非且直到 SSOT 报告 `RestoreActivated`，否则始终保持围栏态；尤其在参与方释放或全局 `DENY → OPEN` 准入屏障 CAS 未完成时）、`RESTORE_FENCED`、`PHASE_1_FENCE_SNAPSHOT`..`PHASE_5_ACTIVATE`、`DEGRADED_FENCED`、`ABORTED_ROLLBACK_DETECTED`）投影而来，MUST 拒绝受保护读取；
- `UNKNOWN` — 当 SSOT 恢复状态缺失、损坏、不可读、过期或 `state_digest` 校验失败时投影为此态，MUST fail closed。

只有 `READ_ACTIVE` 准入 `list_changes` 与 `read_verified`；`RESTORE_FENCED` 与 `UNKNOWN` 均拒绝。

### 两步原子序列化与跨进程唯一线性化契约（Issue #3223）

依据 Issue #3223（锚定 `09-security-governance/scope-and-revocation-policy.md`），每次受保护 BMCP 读取 MUST 在两个严格有序的步骤内绑定跨域四元组 `(SnapshotId, RestoreGatePhase, PermissionEpoch, FenceGeneration)`：

1. **第一步·短时读取事务快照（仅内存组装、零线缆字节）：** 在绑定 `SnapshotId`（不可变持久化快照锚点／规范提交游标）的短时 SQLite 只读事务快照内，捕获并校验 `(RestoreGatePhase == RestoreActivated, PermissionEpoch, FenceGeneration)` 以及当前持有的 `fencing_token: u64`，随后严格在内存中组装完整候选响应缓冲区。第一步期间 MUST NOT 向传输 sink 发出任何明文。内存组装完成后必须立即关闭第一步 SQLite 读取事务；不得在第二步、协调等待或传输 I/O 期间固定 WAL 读取标记。不可变的内存响应缓冲区继续绑定其第一步 `(SnapshotId, RestoreGatePhase, PermissionEpoch, FenceGeneration)` 元组及已持有的 `fencing_token`；第二步 MUST NOT 重新读取或替换新快照。
2. **第二步·Phase 1 跨进程唯一串行化权威、锁层级与完整 `fencing_token: u64` 生命周期：** 鉴于基线 `sqlite_memory_read.rs` 仅含进程内 `Mutex`，Phase 1 明确以权威物理 SQLite 库（`brain.sqlite` 单写者 `BEGIN IMMEDIATE` 提交序配合有界主机／守护进程跨进程门闩）作为唯一跨进程线性化权威，MUST NOT 仅凭进程内 `Mutex` 宣称跨进程串行化。本步骤 MUST 与 `10-storage-consistency/storage-physical-consistency-contract.md` §2.3 `SQLiteDurabilityProfile-V1` 对齐：Phase 1 MUST 在 `brain.sqlite` 上使用短时、有界、仅本地执行的物理 SQLite 事务；任何打开的 SQLite 事务内均 MUST NOT 存在网络往返、传输 I/O 或远程协调者等待。Phase 1 PROHIBITS 在网络／传输 I/O 或协调者等待期间持有任何物理 SQLite 读锁或写锁，以防写者与 WAL checkpoint 饥饿。第二步 MUST 使用连接到同一权威 `brain.sqlite` 数据库的独立写连接，并执行与有界主机／守护进程跨进程门闩配对的短时、仅本地 `BEGIN IMMEDIATE` 事务。在该事务内，必须原子地将第一步捕获的 `(SnapshotId, RestoreGatePhase, PermissionEpoch, FenceGeneration)` 元组及已持有的 `fencing_token: u64` 与权威持久化本地元数据／围栏行进行比较，其中包括 I 提供的最新本地同步 `PermissionEpoch`、来自 F/D 的 `FenceGeneration` 以及来自 D 的 `RestoreGatePhase`。**统一的单一发布线性化点（第 4 节与第 5 节）。** 在 `SQLiteDurabilityProfile-V1` 下的 Phase 1 Local-first 单节点实现中，第二步对 `brain.sqlite` 执行的短时、仅本地 `BEGIN IMMEDIATE` 提交即为第 4 节提交协调器的持久提交记录，也是第 4 节与第 5 节之间唯一的持久发布线性化点。在该单一原子短事务内，MUST 绑定稳定的跨权威事务 ID、不可变参与者集合摘要、提交记录版本、所有参与准入权威的持久化预备状态确认，以及第一步 `(SnapshotId, RestoreGatePhase, PermissionEpoch, FenceGeneration)` 元组和已持有的 `fencing_token: u64`；持久发布线性化点 MUST 严格唯一。写事务及写连接 MUST 在提交后立即关闭，且严格早于有界主机／守护进程跨进程门闩下幂等的发布并释放首字节交接；协调者或传输 I/O 期间 MUST NOT 持有任何 SQLite 事务或锁。若跨权威协调器提交记录维护在 `brain.sqlite` 之外，则该协调器的持久提交记录仍是第 4 节规定的唯一发布线性化点；首字节／chunk 发布 MUST 仅在该持久提交记录存在之后、且仅通过幂等的发布并释放操作发生，同时仍须保持 SQLite 事务短时化，并确保协调者或传输 I/O 期间不持有 SQLite 锁。主机／守护进程跨进程门闩（传输 I/O 期间不得持有任何打开的 SQLite 事务或连接）负责门控有界本地首字节交接，并 MUST 保持至该交接完成。第二步开始前，第一步读取事务 MUST 已关闭；第二步 MUST NOT 重新读取或替换新快照。若任一捕获值不一致、任何权威高水位不可用或处于 `uncertain`，或短时 `BEGIN IMMEDIATE` 事务无法提交，必须丢弃整个缓冲响应并以零字节中止。在发布决策时，BMCP 读取 MUST 将捕获元组与权威当前值重新校验，其中包括 I 提供的 `PermissionEpoch`；若无法证明当前元组，读取 MUST 在发出任何字节前 fail closed。本契约仅规定消费者侧重新校验与中止行为，不规定 I 何时或如何签发、推进 `PermissionEpoch`。I 的 epoch 变更、F 的围栏代次变更与 D 的恢复状态转换仍分别由其规范 SSOT 治理，并 MUST 通过这些权威进行观测。BMCP 读取侧跨进程门闩与 `brain.sqlite` `BEGIN IMMEDIATE` 发布校验 MUST 遵循适用的全局五域锁序 `D4 → D1 → D2 → D3 → D5`，且不得在持有 `D1`–`D5` 时反向争抢上游锁。`fencing_token: u64` 完整生命周期规则：（a）`brain.sqlite` 单写者 `BEGIN IMMEDIATE` 是持久化元数据/围栏表中严格单调 `fencing_token: u64` 的唯一签发者；（b）每次递增 MUST 在持久化 `BEGIN IMMEDIATE` 事务中原子执行；（c）任何协调者或进程重启后 MUST 从持久化高水位 `persisted_max + 1` 续接；（d）严禁 `fencing_token` 归零、复用或回退（including fail-closed exhaustion at u64::MAX with zero wrap-around or reuse）；（e）权威写侧与披露提交侧（首字节 Sink Emission 与每个流式 chunk 边界提交）MUST 加入同一个双向跨进程原子串行域，在首字节及每个流式 chunk 发射前原子比对当前持有 `fencing_token` 是否等于权威最新代际且 `(RestoreGatePhase, PermissionEpoch, FenceGeneration)` 严格一致；（f）任何挂起后恢复运行的旧进程若携带旧 `fencing_token` 尝试发射，MUST 在提交前原子拒绝（零字节发射并记录不可擦除防篡改审计；仅读侧持闩、读原快照自证或先发字节后校验均属不合规）。若权威写先于披露提交线性化，读取 MUST 执行零字节 `abort-before-first-byte`（或在下一 chunk 前执行 `terminate-stream` 并记录不可擦除审计事件）；若披露提交先于权威写线性化，已发射字节遵循 `09-security-governance/scope-and-revocation-policy.md` §11 “Revocation handle and linearization”，紧随其后的新请求或下一 chunk 必然观测到新代际（含 `uncertain` 态）并立即 fail closed 终止。协调不可用、锁超时或 `uncertain` 态 MUST 零字节 fail closed。
3. **零字节 Fail-Closed 确定性错误分类表（SSOT；所有 Wire Code 严格选自 `#3116` 已注册 27 码，所有逻辑错误严格选自 `09-security-governance/principal-actor-and-authorization-contract.md:258`；每个阻断条件对应唯一固定 Structured Reason；Wire Code 与逻辑错误均为确定性多对一投影，并非唯一标识）：**

| 触发阻断条件 | `#3116` Wire Code（投影） | `09:258` 逻辑错误（投影） | 唯一固定 Structured Reason |
|---|---|---|---|
| 围栏代际陈旧或发射前 `FenceGeneration` 推进 | `STALE_FENCE_ABORT` | `FORGET_FENCE_ACTIVE` | `FENCE_GENERATION_ADVANCED` |
| 权限纪元已撤销或陈旧（废止未注册名 `PERMISSION_EPOCH_REVOKED`） | `GRANT_INVALID` | `PERMISSION_EPOCH_STALE` | `PERMISSION_EPOCH_STALE` |
| 撤销权威不可用或进入 `09-security-governance/scope-and-revocation-policy.md` §12 “Epoch high-water mark and mandatory recheck points” `uncertain` 态 | `GRANT_REVOCATION_UNAVAILABLE` | `AUTHORIZATION_INDETERMINATE` | `REVOCATION_AUTHORITY_UNCERTAIN` |
| 系统处于 `RESTORE_FENCED` 恢复隔离态（状态标识非顶层 wire 码） | `WATERMARK_UNAVAILABLE` | `AUTHORIZATION_INDETERMINATE` | `RESTORE_FENCED` |
| 快照一致性失配（`SnapshotId` 绑定元组校验失败） | `STALE_FENCE_ABORT` | `AUTHORIZATION_INDETERMINATE` | `SNAPSHOT_INCONSISTENT` |
| 跨进程串行协调者不可用、锁超时或旧 `fencing_token` 被拒 | `WATERMARK_UNAVAILABLE` | `AUTHORIZATION_INDETERMINATE` | `COORDINATOR_UNAVAILABLE` |

**对 Issue #3223 线码唯一性主张的取代声明。** Issue #3223 内联表声称每行携带唯一 `#3116` 线码与唯一 `09-security-governance/principal-actor-and-authorization-contract.md:258` 逻辑错误，但其自身六行在封闭的 27 码注册表内，对「围栏代际推进」与「快照一致性失配」复用了 `STALE_FENCE_ABORT`，对「`RESTORE_FENCED` 隔离」与「跨进程协调者不可用」复用了 `WATERMARK_UNAVAILABLE`，而该注册表对这四类条件再无其它可适用码。因此本节仅在 BMCP 受保护读取范围内取代该唯一性主张：阻断条件的必需分类是由线码、逻辑错误与固定 Structured Reason 组成的唯一三元组，而线码列与逻辑错误列是对各自封闭集合的确定性多对一投影。Issue #3223 的其它条款不受影响，本节不发明任何未注册线码，且该 Issue 的内联表 MUST 由其所有者先行修订，之后方可被引为「每条件唯一线码」的来源。

### 恢复准入门控 — 只读协议消费接口

五阶段持久化 `RestoreGatePhase` 状态机 SSOT 独占归属 `10-storage-consistency`（按 Issue `#3223` 的 `#3229 → A1 → A2 → A4 → A3 → A5` 架构顺序显式前置依赖 Issue `#3221` / PR `#3188`）。本 `08-bmcp-protocol` 契约仅定义只读协议准入投影而不复制存储状态机；在 `#3221` SSOT 落地前 MUST NOT 启用运行时激活，任何缺失或不可读的 `RestoreGatePhase` 均以 `UNKNOWN`（`WATERMARK_UNAVAILABLE` / `AUTHORIZATION_INDETERMINATE`）执行 fail closed。

D MUST 暴露后端中立的 `RestoreAdmissionGate`，具备 `acquire_shared(authority_partition, deadline)`、`acquire_exclusive(authority_partition, deadline)` 与 `release(lease_id)` 操作。门控 MUST 维护持久、单调递增的 `gate_epoch` 以及上述三态之一（强制要求）。共享租约 MUST 绑定精确分区与门控 epoch，并 MUST 在最终响应发布线性化点之前保持有效。安装或变更恢复围栏 MUST 获取独占准入，阻止新的共享租约，等待既有共享租约完成或中止，并在释放独占之前持久提交新状态。共享获取最长等待 250 ms，读取 MUST 在 2 秒内完成受保护工作与发布，否则租约 MUST 失效且整个缓冲响应 MUST 丢弃。独占获取最长等待 2 秒，超时不得使转换被报告为完成，也不得使受保护读取绕过门控。状态、epoch、租约归属与转换顺序 MUST 由每个适用分区的单一持久、可线性化权威维护，进程内互斥锁、无跨域协调的 SQLite 本地观测、缓存状态与墙钟顺序 MUST NOT 替代该权威。失败或歧义的获取、续租、释放或转换都 MUST fail closed，不得发布任何缓冲内容、来源、信任信息、候选元数据或游标。

PR #3188 的十状态协调器模型仅作为信息性投影保留：Issue `#3221` 状态 `RestoreActivated`、五个参与方释放回执均已持久记录且全局 `DENY → OPEN` 准入屏障 CAS 已提交时，`IDLE` 投影为 `READ_ACTIVE`；`READY` 投影为 `RESTORE_FENCED`（且 MUST NOT 别名为 `READ_ACTIVE`），包括参与方释放或全局 `DENY → OPEN` 准入屏障 CAS 未完成的所有情况；`RESTORE_FENCED`、`PHASE_1_FENCE_SNAPSHOT`、`PHASE_2_STAGE_VALIDATE`、`PHASE_3_RECONCILE`、`PHASE_4_COMMIT_PREPARED`、`PHASE_5_ACTIVATE`、`DEGRADED_FENCED`、`ABORTED_ROLLBACK_DETECTED` 与 Issue `#3221` `Quarantined` 投影为 `RESTORE_FENCED`；状态缺失、损坏、不可读或过期，或 `state_digest` 不匹配，投影为 `UNKNOWN`。若任何示例性陈述与上文本地定义的接口冲突，以上述接口为准。

生产读取路径 MUST 把协调器状态视为只读持久投影，且 MUST NOT 写入、推进、清除或在本地合成转换；持久日志写入、Witness 封印、全局准入屏障更新与释放转换属于本契约定义的权威，而不属于读取路径组件。读取只接受满足本契约 `gate_epoch`、`CoordinatorEpoch` 与 `state_digest` 校验的已验证、持久、当前状态，且 MUST NOT 把缓存、未达到 `RestoreActivated`、未持租约或未验证的观测当作准入权威。

### 存储恢复准入事务契约

存储读取准入检查（按 Issue #3223 替代已废止的基线不存在占位名 `ensure_restore_activated()`）MUST：

1. 在获取事务/串行化边界之后、读取 `commit_log`、记忆行、scope 元数据或游标状态之前运行；
2. 在与 `list_changes` 相同的事务中读取权威恢复状态及其激活动代次/锚点；
3. 校验激活记录完整、真实且当前，并针对权威高水位标记校验 D 围栏代次、I permission epoch 与 D commit 游标三个单调防回滚维度；
4. 校验没有待处理激活、没有恢复参与者仍处于围栏态；仅本地恢复的 SQLite 文件本身 MUST NOT 清除跨存储恢复围栏；
5. 仅对 `READ_ACTIVE` 且激活见证完整、非回退的情况返回成功；对围栏态返回专用内部 `RESTORE_FENCED` 拒绝；对 `UNKNOWN` 或不可读状态返回不可用/无效权威拒绝；
6. 通过持有同一事务或等价准入锁直到完整页形成且事务关闭，使门控观测在查询期间保持有效；
7. 绝不在读取副作用中推进、清除或重写恢复围栏——读取是观察者，不是恢复协调者。

恢复转换 MUST 单调：`RESTORE_FENCED` 只有在认证恢复校验、活权威重校、必需参与者激活与激活见证的持久提交均成功之后，才可转为 `READ_ACTIVE`。失败或中断的恢复保持围栏态，部分激活之后不允许自动回滚到 `READ_ACTIVE`。

当前恢复适配器已通过 `write_authenticated_anti_rollback_anchor`、`bind_restore_anchor`、候选校验、活权威校验与认证恢复提供了认证防回滚锚点与非回退检查。这些设施是未来门控的输入，而不是实时 `RESTORE_FENCED` 读取准入状态已存在的证明：已检源码中 `list_changes` 没有恢复准入检查（且 `ensure_restore_activated()` 在基线中不存在，已按 Issue #3223 废止）。

### 事务与页面原子性

- 门控检查、当前性比对、commit-log 枚举、scope 过滤与游标推导 MUST 共享同一串行读取准入边界，此为强制要求。
- 零 limit 路径仍 MUST 执行权威与恢复准入，且 MUST NOT 在门控通过之前返回调用方提供的游标。
- 门控拒绝或任何行/模式/scope 完整性错误都 MUST 返回零记录与零 `next_cursor`。
- 部分迭代器结果 MUST NOT 逸出；适配器 MUST 在发布 `ChangePage` 之前完成所有检查。
- 若事务无法启动、门控状态无法读取，或并发状态转换无法串行化，读取 MUST fail closed。
- storage 错误翻译 MUST 在保留受信审计所需内部原因的同时，保持公开协议响应非披露。

## 6. 确定性 fail-closed 决策矩阵

这三类条件的内部评估顺序固定：

1. **PermissionEpoch 当前性** — 将所有绑定证据 epoch 与权威策略域高水位比对；过期、不匹配或不可证明的 epoch 最先拒绝。
2. **ForgetFence 当前性** — 只有已知 `Inactive` 状态准入；`Active`、`Completed`、`Unknown`、不可用，或在准入边界之前已激活的围栏，都 MUST 拒绝。
3. **恢复准入** — 只有 `READ_ACTIVE` 准入；`RESTORE_FENCED`、`UNKNOWN`、激活未完成或激活见证不可证明，都 MUST 拒绝。

该端到端顺序是未来必需的编排不变量，不是当前校验器已保证的属性。`VerifiedReadAuthority::verify` 只把三个证据 epoch 互相比较，然后评估围栏状态，并不读取或比对持久化策略域高水位；`PermissionEpochRegistry` 被明确定义为进程内、且不是持久授权权威；并且 `ForgetFenceEvidence::issue` 会评估生效围栏，可能在 `verify` 被调用之前就拒绝 `Active`/`Unknown`。因此 epoch 优先 MUST 在整条流水线上强制：持久高水位与连续性检查 → 证据签发 → F 校验（含其证据相等性与围栏检查）→ D 恢复门控。该顺序 MUST NOT 作为资源存在性或游标侧信道被暴露。

| 场景 | 内部决策 | 必需分类 | 公开结果 |
|---|---|---|---|
| PermissionEpoch 严格低于绑定的围栏 epoch 与 commit epoch 两者 | 在围栏评估或 storage 枚举之前拒绝 | `EPOCH_EXPIRED` | 通用受保护读取拒绝 |
| 各 epoch 不同，但 PermissionEpoch 并非严格低于另外两个证据 epoch 两者（上一行的互补情形） | 在围栏评估或 storage 枚举之前拒绝 | `PERMISSION_EPOCH_MISMATCH` | 通用受保护读取拒绝 |
| 权威高水位不可用、存在缺口，或在固定同步限值内无法重放 | 拒绝；无缓存回退 | `PERMISSION_EPOCH_UNAVAILABLE` | 通用不可用/拒绝结果；无数据 |
| ForgetFence 为 `Active` | 在证据签发或 F 校验处拒绝 | `FORGET_FENCE_ACTIVE` / `FenceBlocked` | 通用受保护读取拒绝 |
| ForgetFence 为 `Completed`、`Unknown` 或不可用 | 拒绝；只有 `Inactive` 可准入 | `FORGET_FENCE_UNKNOWN` 或 `FENCE_AUTHORITY_UNAVAILABLE` | 通用受保护读取拒绝 |
| 恢复状态为 `RESTORE_FENCED` | 在 D 中、commit-log 访问之前拒绝 | `RESTORE_FENCED` | 通用不可用/拒绝结果；无数据 |
| 恢复状态为 `UNKNOWN`、缺失、损坏、过期或不可读 | 在 D 中、commit-log 访问之前拒绝 | `RESTORE_GATE_UNAVAILABLE` | 通用不可用/拒绝结果；无数据 |
| PermissionEpoch 超前于权威高水位 | 拒绝；权威无法证明该 epoch | `PERMISSION_EPOCH_MISMATCH` | 通用受保护读取拒绝 |
| 绑定证据缺少必需字段 | 在受信边界拒绝 | `VERIFIED_READ_EVIDENCE_MISSING` | 通用受保护读取拒绝 |
| 证据的 principal、tenant、scope 或 operation 与请求绑定不一致 | 在受信边界拒绝 | `VERIFIED_READ_BINDING_MISMATCH` | 通用受保护读取拒绝 |
| canonical commit 游标滞后于观测围栏 | 在枚举之前拒绝 | `CANONICAL_COMMIT_BEHIND_FENCE` | 通用受保护读取拒绝 |
| 事务无法启动、门控状态无法读取，或并发转换无法串行化 | 在 D 中、commit-log 访问之前拒绝 | `STORAGE_TRANSACTION_UNAVAILABLE` | 通用不可用/拒绝结果；无数据 |
| 三类条件同时存在 | epoch 拒绝优先；F 在围栏评估前停止，D 不被进入 | `EPOCH_EXPIRED` 或 `PERMISSION_EPOCH_MISMATCH` | 同一通用受保护读取拒绝 |
| epoch 当前、ForgetFence 阻塞且恢复处于围栏态 | ForgetFence 拒绝优先；D 不被进入 | `FORGET_FENCE_ACTIVE` / `FenceBlocked` | 同一通用受保护读取拒绝 |
| 三个权威中任一权威的准入租约生命周期失败——获取、续租、过期、归属失效、释放，或原子发布并释放 | 中止该读取并丢弃所有已缓冲行与响应 | `ADMISSION_LEASE_FAILURE`（附内部子原因） | 通用受保护读取拒绝；无部分输出 |
| 受信审计接收端不可用或拒绝必需事件 | 在发布受保护响应之前 fail closed | `AUDIT_SINK_UNAVAILABLE` | 通用不可用/拒绝结果；无数据 |
| 传输凭据缺失或无效、已认证身份不完整，或 principal、tenant、scope 为空 | 在任何 memory-storage 调用之前终止分发 | `TRANSPORT_AUTHENTICATION_FAILED` 或 `TRANSPORT_IDENTITY_INCOMPLETE` | 不含身份细节的认证或分发拒绝 |
| epoch 当前且 ForgetFence 为 `Inactive`，但恢复处于围栏态 | D 在枚举之前拒绝 | `RESTORE_FENCED` | 同一通用不可用/拒绝结果 |

任何拒绝响应 MUST NOT 包含：任何 `ChangeRecord` 或已部分累积的列表；`next_cursor`、先前游标、commit 序列、页数或由游标推导的布尔值；资源标识符、tenant 存在性、记忆/版本存在性、scope 元数据、恢复代次或围栏元数据；也不得包含会泄露哪个受保护资源或围栏存在的、彼此不同的响应形态。

公开映射 MUST 保持 `mcp-transport-and-memory-read-contract.md` 中的 JSON-RPC/工具错误分层：受保护读取拒绝是工具执行结果，而不是 JSON-RPC Invalid Params，且响应 MUST NOT 把 Unauthorized 变成 NotFound 或暗示缺席资源已被权威确立。

## 7. 错误、审计与可观测性契约

### 内部错误分类

实现 MUST 在受信边界保留类型化内部类别：`EPOCH_EXPIRED`、`PERMISSION_EPOCH_MISMATCH`、`PERMISSION_EPOCH_UNAVAILABLE`；`FORGET_FENCE_ACTIVE`、`FORGET_FENCE_UNKNOWN`、`FENCE_AUTHORITY_UNAVAILABLE`；`RESTORE_FENCED`、`RESTORE_GATE_UNAVAILABLE`；`VERIFIED_READ_EVIDENCE_MISSING`、`VERIFIED_READ_BINDING_MISMATCH`；`CANONICAL_COMMIT_BEHIND_FENCE`、`STORAGE_TRANSACTION_UNAVAILABLE`；`ADMISSION_LEASE_FAILURE`（附内部子原因）；`AUDIT_SINK_UNAVAILABLE`；`TRANSPORT_AUTHENTICATION_FAILED`、`TRANSPORT_IDENTITY_INCOMPLETE`。

epoch 与围栏类别在适用处映射到既有 `EvidenceVerificationError` 类别（`EpochExpired`、`PermissionEpochMismatch`、`FenceBlocked`、`UnknownField`）。`RESTORE_FENCED` 与 `RESTORE_GATE_UNAVAILABLE` 是拟议的 storage 分类，当前 `StorageError` 枚举中并不存在，实现 MUST NOT 声称这些新 storage 变体已存在。

### 受信审计字段

拒绝审计事件 SHOULD 包含：请求/追踪关联 ID；决策码与确定性决策阶段；组件与契约版本；tenant/策略域与 principal 的假名引用；观测到与要求的 `PermissionEpoch`；观测到的围栏代次/游标与归一化围栏状态；恢复状态与激活代次（若已知）；用于内部决策的 canonical commit 游标；事务/准入边界标识符；以及时间戳与结果。

审计记录 MUST 依据仓库审计策略为追加写或等价的防篡改形式，且 MUST NOT 包含凭据、bearer 令牌、cookie、原始 `AuthorizationEvidence` 载荷、记忆内容或未脱敏的资源标识符；审计数据 MUST 保持内部，MUST NOT 被复制进工具错误文本。

### 外部错误映射

- 传输认证失败仍是认证/分发拒绝，且不含身份细节。
- 证据不匹配与活动的 ForgetFence 映射到既有非披露受保护读取拒绝类别（通常为 Unauthorized）。
- `RESTORE_FENCED` 与恢复权威不可用映射为通用非披露不可用/拒绝结果，且 MUST NOT 暴露恢复阶段、参与者数量、锚点或游标。
- 所有内部类别按上述受信审计字段记录，不向调用方返回任何详细错误字符串。
- JSON-RPC 封装错误、工具参数错误、传输认证失败、授权拒绝与 storage/runtime 失败 MUST 保持为彼此独立的层；仅因读取被拒绝，错误层就 MUST NOT 被改写为 Invalid Params。

## 8. 实现债务 — 冻结至单独解冻

以下为实现登记册，而非已完成改动报告。当前任务不修改任何 Rust 文件。每一行均为 OPEN，且在纯架构冻结解除后需要单独授权。

| 债务 ID | 目标文件与已验证符号 | 解冻后所需改动 |
|---|---|---|
| D-3129-01 | `bmcp-server/transport_auth.rs` — `AuthenticatedTransportIdentity`、`from_verified_claims`、`TransportAuthenticator` | 增加必需的、类型化的 PermissionEpoch 与 AuthorizationEvidence 透传；拒绝缺失或不匹配值；绝不由原始声明铸造证据。 |
| D-3129-02 | `bmcp-server/composition.rs` — `ProductionMemoryReadComposition::open`、`handle_request` | 用 runtime 拥有的已验证读取编排与注入的后端中立 storage 端口，替换直接的 SQLite 读取端口生产组装。 |
| D-3129-03 | `bmcp-server/sqlite_memory_read.rs` — `SqliteMemoryReadPort::search_candidates`、`read_verified` | 从 BMCP 读取处理器中移除直接的生产 `list_changes`、`read_memory`、`read_revision`、`read_content_trust` 调用；把所有读取路由到 memory-runtime，并让回放与零 limit 枚举走同一门控。 |
| D-3129-04 | `memory-runtime/evidence_verify.rs` — `VerifiedReadAuthority::verify` | 保持精确证据绑定；只暴露 storage 端口交接所需的不可变已验证快照维度；保留 fail-closed 错误优先级。 |
| D-3129-05 | `memory-runtime/evidence.rs`、`verified_read.rs` — `ForgetFenceEvidence`、`CommitEvidence`、`VerifiedReadAuthority` | 把读取快照绑定到请求的 principal/tenant/scope/operation/epoch/fence/commit 截断；防止陈旧证据复用与跨请求替换。 |
| D-3129-06 | `memory-storage/lib.rs` — `StorageError` 与 storage 读取端口契约 | 定义后端中立的已验证读取交接形态与类型化恢复围栏拒绝，且不导入 memory-runtime、不造成 crate 环。 |
| D-3129-07 | `memory-storage-sqlite/lib.rs` — `SqliteMemoryStorage::list_changes` | 增加同事务恢复准入、高水位重检、原子页缓冲，并在每条快速或查询路径之前执行 `RestoreGatePhase` 读取准入检查。 |
| D-3129-08 | `memory-storage-sqlite/restore_gate.rs` — `bind_restore_anchor`、`validate_live_authority_for_restore`、`restore_backup_with_authenticated_gate` | 增加持久权威的 `RESTORE_FENCED`/`READ_ACTIVE` 状态与激活见证，并与既有防回滚锚点检查集成；失败的恢复保持围栏态。 |
| D-3129-09 | `bmcp-server/memory_read.rs` — `MemoryReadPortError`、`tool_error_text` | 把内部拒绝映射为非披露的稳定工具结果，同时保持错误分层。 |
| D-3129-10 | `memory-authorization/epoch_registry.rs`、`memory-authorization/forget_fence.rs` — `PermissionEpochRegistry`、`ForgetFenceState` | 在读取准入截断点集成 BMCP 消费者对 I 权威高水位与 F 围栏当前性的检查；无陈旧缓存回退，不实现或重新定义 I 的权威。 |
| D-3129-11 | I 所有的持久化授权权威；BMCP 消费者集成 | 将 I 的持久化高水位与连续性接口作为 BMCP 读取准入的第一阶段，在围栏证据签发前消费；遇到缺口或不可用时 fail closed。epoch 签发、分区、签发方绑定以及权威序列/高水位语义均由 I 所有，本契约不定义或实现这些内容。 |
| D-3129-12 | `memory-runtime/evidence.rs` — `ForgetFenceEvidence::issue` | 重排流水线，使持久高水位在调用该方法之前得到证明；防止 `Active`/`Unknown` 围栏短路优先于过期 epoch；使前提在结构上强制，或显式传入不可变的 epoch 当前性证明。 |
| D-3129-13 | `bmcp-server/sqlite_memory_read.rs` — `SqliteMemoryReadPort::read_verified` | 让内容读取走与 `list_changes` 相同的 H → F → D 门控；把 `MemoryReadVersion`/`MemoryReadAggregate` 绑定到 `FenceOperation::Read`；在 `read_memory`、`read_revision`、`read_content_trust` 之前门控，并把所有读取保持在单一事务快照内。 |
| D-3129-14 | BMCP 读取准入集成 — I 所有的 PermissionEpoch 接口、`ForgetFenceAdmissionGate`、`RestoreAdmissionGate` | 消费 I 的权威 PermissionEpoch 读取准入接口，并实现 BMCP 消费者侧共享租约处理、有界获取、续租、过期及每条退出路径上的释放、跨读取租约的全有或全无响应发布，以及所需的跨权威发布协调；不得实现或重新定义 I 的 epoch 签发、撤销或提供方门控语义。交付无死锁证明与 V-29 至 V-38 的并发集成测试。 |
| D-3129-15 | 受信审计接收端 — 追加写或防篡改审计存储 | 提供追加写或防篡改机制、顺序校验，以及 V-34 所需的篡改检测测试。 |
| D-3129-16 | `memory-runtime` 准入编排 — 高水位到租约的原子性 | 把高水位校验与共享租约获取做成一个线性化步骤，或在获取后重新校验 epoch、序列与门控 epoch，并补充暂停读者的竞态测试 V-36。 |
| D-3129-17 | BMCP 消费者侧撤销同步适配器 — 签名/连续性校验、重试调度与熔断器 | 消费 I 的权威撤销接口并实现单次 100 ms、最多三次、总计 250 ms、连续五次失败后 30 秒的消费者侧分区熔断默认值；覆盖 V-06、V-07 与 V-39，不定义 I 的撤销流或分区语义。 |

本文档 PR 不得把任何一行标记为已实现、已验证或已关闭。

## 9. 解冻后验证矩阵

实现 PR MUST 为下表每一行增加测试。仅单元测试不足以覆盖事务竞态；所需集成测试 MUST 使用独立 SQLite 连接或等价的并发参与者。

| 测试 ID | 必需环境 | 必需断言 |
|---|---|---|
| V-01 | 传输身份缺少 PermissionEpoch | 在任何 storage 调用之前拒绝该请求。 |
| V-02 | 缺少 AuthorizationEvidence | 拒绝该请求；不得合成或使用默认证据。 |
| V-03 | 身份 principal 或 tenant 与证据不一致 | 绑定不匹配；无 storage 调用。 |
| V-04 | 身份 epoch 与证据 epoch 不一致 | 绑定不匹配；无 storage 调用。 |
| V-05 | 授权、围栏与 commit 证据携带过期或不匹配的 epoch | 按确定性规则得到 `EpochExpired` 或 `PermissionEpochMismatch`；epoch 拒绝之后无围栏或 storage 查询。 |
| V-06 | 撤销流存在缺口，或权威提供方不可用 | 受保护读取 fail closed；不使用陈旧缓存；保持策略域隔离。 |
| V-07 | ForgetFence 为 `Active` | `FenceBlocked`；无 `list_changes` 查询，无页或游标。 |
| V-08 | ForgetFence 为 `Completed`、`Unknown` 或不可用 | 拒绝；只接受 `Inactive`。 |
| V-09 | commit 游标为零或滞后于观测围栏 | 拒绝；无数据或游标。 |
| V-10 | 恢复状态为 `RESTORE_FENCED` | 返回内部 `RESTORE_FENCED`；无 `commit_log` 语句或行访问；无检查点或游标。 |
| V-11 | 恢复状态缺失、损坏、为 `UNKNOWN` 或不可读 | 以 `RESTORE_GATE_UNAVAILABLE` fail closed。 |
| V-12 | `limit = 0` 且 epoch 过期、围栏激活或 `RESTORE_FENCED` | 门控仍执行；拒绝时不回显调用方提供的游标。 |
| V-13 | 恢复围栏在 F 校验与 D 准入之间并发激活 | D 检测或串行化该转换；无陈旧读取跨越围栏。 |
| V-14 | 恢复围栏在 `list_changes` 期间激活 | 激活与读取串行化；读取要么完全在围栏之前，要么完全被拒绝，绝不部分可见。 |
| V-15 | 部分行已缓冲后发生行解码/scope/模式错误 | 整页丢弃；`next_cursor` 缺失。 |
| V-16 | PermissionEpoch、ForgetFence 与 `RESTORE_FENCED` 同时失败 | 确定性 epoch 优先分类；通用公开响应；无数据、游标或元数据。 |
| V-17 | 两个 tenant 并发发起 Read/Forget/Replay | 不混合跨 tenant 的证据、epoch、围栏或游标。 |
| V-18 | Replay 调用每个生产枚举入口 | 任何回放路径都不得绕过 F 或 D 门控。 |
| V-19 | 认证恢复在激活见证提交之前中断 | 重启后状态仍为 `RESTORE_FENCED`。 |
| V-20 | 恢复锚点或活高水位回退 | 激活被拒绝；读取保持围栏态。 |
| V-21 | 每条负向路径都产生审计事件 | 必需内部字段齐备；无凭据、内容或原始资源标识符；公开响应非披露。 |
| V-22 | 跨传输、JSON-RPC、工具、runtime 与 storage 边界的错误映射 | 错误分层保持独立；任何拒绝都不得变成 Invalid Params 或泄露存在性的 NotFound。 |
| V-23 | 证据 epoch 彼此相等但低于持久高水位，且 ForgetFence 为 `Active` 或处于 `RESTORE_FENCED` | 持久 epoch 优先检查在证据签发、F 围栏评估或 D 恢复准入之前以过期拒绝；无可观测的围栏、恢复或数据结果。 |
| V-24 | 彼此相等的证据 epoch 相对持久高水位已过期，且围栏为 `Unknown` 或围栏权威不可用 | 先在持久 epoch 阶段拒绝；围栏分类不得优先于 epoch 结果。 |
| V-25 | `read_verified` 的 permission epoch 过期或不匹配，包括相等但已过期的证据 epoch | 在任何内容读取之前拒绝；无 `read_memory`、`read_revision`、`read_content_trust` 调用，无响应元数据。 |
| V-26 | `read_verified` 且 ForgetFence 为 `Active`、`Unknown`、`Completed` 或不可用 | 经已验证权威 fail closed；无内容、信任、来源或部分响应。 |
| V-27 | `read_verified` 且为 `RESTORE_FENCED`、恢复状态缺失/损坏/`UNKNOWN`，或激活见证无效 | 同事务恢复门控在首次内容读取之前拒绝；内容、信任、来源与元数据零泄露。 |
| V-28 | 恢复围栏在 F 校验与 `read_verified` 内容读取之间或期间并发激活 | 事务/串行化边界将该读取整体排序于激活之前或拒绝它；拒绝时无内容、信任、污染、来源、候选 ID 或部分响应逸出。 |
| V-29 | BMCP 消费者从 I 的权威 PermissionEpoch 读取准入接口获取共享租约延迟或失效超过 250 ms，或 I 的权威高水位不可证明 | BMCP 获取在 250 ms 内终止；不发生 ForgetFence 租约、F 校验或 storage 操作；无可观测的缓冲状态或受保护元数据。 |
| V-30 | 在既有共享读者活跃时请求协同独占撤销或激活准入，并使独占获取无法在 2 秒内完成 | 独占获取在 2 秒内终止并被拒绝；新代次不得成为权威，激活不得被报告为成功；既有读者要么有效发布，要么中止并丢弃；不暴露部分激活或受保护元数据。 |
| V-31 | 分别令三个权威之一的共享租约续租失败，或令任一共享租约在最终发布前过期 | 每种场景下读取都 MUST 中止；所有缓冲行与已构造响应都被丢弃；原子发布并释放不得提交；不得发布或可观测任何内容。 |
| V-32 | 令共享租约释放或原子发布并释放失败，包括租约归属无效或释放确认缺失/失败 | 最终发布 MUST 被拒绝，不记录成功；所有缓冲数据与响应元数据都被丢弃；不得把释放失败当作有效发布。 |
| V-33 | 使受保护读取超过 2 秒端到端期限，包括 storage 工作、续租、响应构造与最终发布 | 操作 MUST 在 2 秒内终止并中止发布；任何超时或取消路径都不得绕过任何准入门控。 |
| V-34 | 为租约生命周期转换与负向路径产生受信审计记录，并尝试未授权修改、删除、截断与重排 | 追加写或等价防篡改校验 MUST 检测每一次未授权变动；必需事件保持可验证且有序；无凭据、令牌、cookie、原始证据、内容或未脱敏标识符；审计失败不得泄露内容或游标。 |
| V-35 | BMCP 消费者从 I 的权威 PermissionEpoch 读取准入接口获取共享租约延迟或失效超过 250 ms，或 ForgetFence 代次不可证明；同时受保护读取按规定顺序获取共享租约，I/F/D 所有的独占转换按各自 SSOT 执行 | BMCP 获取 MUST 在 250 ms 内终止；失败时在 F 校验或 storage 访问之前拒绝且零受保护输出；并发执行 MUST 证明 BMCP 读取侧顺序 I → `ForgetFenceAdmissionGate` → `RestoreAdmissionGate` 无逆序、嵌套重入、跨序获取、循环等待或死锁，且每条读取退出路径上的租约都被释放或中止。 |
| V-36 | 使受保护读取在持久高水位读取与其共享租约获取之间暂停，在该窗口内提交撤销，然后恢复该读取 | 该读取 MUST NOT 获得有效共享租约，MUST 以 `EPOCH_EXPIRED` 或 `PERMISSION_EPOCH_MISMATCH` 拒绝，且不得发布任何受保护输出。 |
| V-37 | 令读取同时持有三个权威的共享租约，随后只让其中一个释放失败、其余成功；另行在部分释放之后令合并的发布并释放失败 | 发布 MUST 整体被拒绝且不记录成功，所有缓冲数据与元数据都被丢弃，且不得有任何部分释放被观测为发布成功。 |
| V-38 | 分别注入每个崩溃窗口：提交记录持久化之前、提交记录持久化之后但某参与者尚未应用、部分应用集合的恢复期间、以及重复提交请求之后的最终响应发布期间 | 记录之前的崩溃一律解析为中止；记录之后的崩溃收敛到已记录的提交；重放与重复请求幂等，并产生恰好一次外部可见发布或不产生。 |
| V-39 | 用坏签名、序列缺口、分区不匹配、期限耗尽，以及单个分区连续五次失败驱动撤销同步执行器 | 每种情形都在证据签发之前以 `PERMISSION_EPOCH_UNAVAILABLE` fail closed；只有受影响分区的熔断打开，其他分区保持可用，且不发生缓存回退或跨分区替换。 |
| V-40 | 协调器处于 `READY` 且参与方释放回执为零 | MUST 投影为 `RESTORE_FENCED`，并拒绝读取，受保护输出为零。 |
| V-41 | 协调器处于 `READY` 且参与方释放回执不完整（少于五份） | MUST 投影为 `RESTORE_FENCED`，并拒绝读取，受保护输出为零。 |
| V-42 | 五份参与方释放回执均已记录，但全局 `DENY → OPEN` 准入屏障 CAS 尚未提交 | MUST 保持 `RESTORE_FENCED`，并拒绝读取，受保护输出为零。 |
| V-43 | 激活转换失败或未完成后仍观察到陈旧缓存 `OPEN` / `READ_ACTIVE` | 权威重新校验 MUST fail closed 为 `RESTORE_FENCED` 或 `UNKNOWN`，受保护输出为零。 |

## 10. 验收标准与变更边界

只有在以下各项全部保持成立时，本契约才算完整：

1. 每一次生产 BMCP 变更列表读取都遵循 H → F → D；没有任何生产组装或适配器在未经成功 runtime 校验的情况下调用 `SqliteMemoryStorage::list_changes`。
2. `AuthenticatedTransportIdentity` 携带必需的 `PermissionEpoch` 与原始类型化 `AuthorizationEvidence`，并不可变地绑定到同一请求。
3. F 在 storage 准入之前经 `VerifiedReadAuthority::verify` 校验 `AuthorizationEvidence`、`ForgetFenceEvidence` 与 `CommitEvidence`。
4. D 在 `list_changes` 事务/准入边界内强制执行 `10-storage-consistency` `RestoreGatePhase` 只读投影与 `(SnapshotId, RestoreGatePhase, PermissionEpoch, FenceGeneration)` 两步原子序列化，重检当前高水位维度，并在失败时不产生部分页或游标。
5. 三类负向条件及其叠加状态遵循第 6 节的确定性优先级，且不泄露任何资源、游标或元数据侧信道。
6. I（`09-security-governance/principal-actor-and-authorization-contract.md` 与 `09-security-governance/scope-and-revocation-policy.md`）仍是 `PermissionEpoch` 签发、撤销策略以及策略域/签发方授权语义的唯一规范所有者。本契约消费 I 的权威持久化高水位与撤销接口，仅定义 BMCP 消费者侧读取路径同步边界、熔断器默认值与 fail-closed 读取准入要求；Issue #3101 与 #3114 仅作为跟踪与兼容参考保留。
7. 第 8 节的实现债务经单独授权、实现，并通过第 9 节测试验证之后，任何实现状态才可升级。
8. 本纯架构 PR 改动三份双语契约文档及 `AID-2027-106` WorkItem 证据文件，不改动任何源码、CI、工作流、Issue 或既有契约文件。
9. 以已认证策略域/签发方分区为键的持久高水位与连续性检查是第一端到端准入阶段，MUST 在 `ForgetFenceEvidence::issue` 或任何 ForgetFence 评估之前完成；进程内 `PermissionEpochRegistry` 不是权威。
10. `read_verified` 内容访问 MUST 使用映射到 `FenceOperation::Read` 的实际 `MemoryReadVersion`/`MemoryReadAggregate` 操作，遵循 H → F → D；`RestoreGatePhase` / `RESTORE_FENCED` 读取准入检查 MUST 在同一事务快照内先于 `read_memory`、`read_revision` 与 `read_content_trust`，任何失败都零泄露。
11. 本契约仅治理 canonical-memory BMCP 读取（`list_changes` / `read_verified`）。由 G 控制的 Context 投递（`ContextVersion`、投递意图、投递状态投影与 `Applied` 决策）仍完全且专属地由 G（`06-memory-context` / `07-agent-integration`）治理，MUST NOT 被 F 或本 BMCP 读取路径取代。
