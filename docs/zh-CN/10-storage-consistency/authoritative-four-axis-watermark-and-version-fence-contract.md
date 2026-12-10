---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-09"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3222"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-09"
      last_verification_note: "权威四维单调水位线与 Version 级围栏对齐契约中文镜像（#3222）。"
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
    source: "10-storage-consistency/authoritative-four-axis-watermark-and-version-fence-contract.md"
    en: "docs/en/10-storage-consistency/authoritative-four-axis-watermark-and-version-fence-contract.md"
    zh-CN: null
---
# 权威四维单调水位线与 Version 级围栏对齐契约

- 源规范：[规范性原文](../../../10-storage-consistency/authoritative-four-axis-watermark-and-version-fence-contract.md)
- 源版本：cf993cc7baa9135d84b48600692fd1a499119089
- 英文镜像：[Authoritative Four-Axis Monotonic Watermark and Version-Level Fence Alignment Contract](../../en/10-storage-consistency/authoritative-four-axis-watermark-and-version-fence-contract.md)

**权威与范围：** 本规范位于 `10-storage-consistency/`，追踪 Issue #3222（`#3130` 的纯架构合规替代单），严格锚定基线 `origin/release/2026-12-09`（`9d81638ecac5920e8da727368d603fe0273b8f14`）。遵循冻结的核心架构顺序 **A1 -> A2 -> A4 -> A3 -> A5**（上游依赖：A1 #3220、A2 #3221），在本仓仅冻结跨仓规范契约，不修改 `crates/**`。

## 1. 四维权威单调水位线与适配器局部字段隔离

1. **唯一权威定义（`IndexWatermark`）：** 工作区唯一权威水位线契约位于 `crates/memory-storage/src/watermark.rs:40-58`。它 MUST 携带四个独立的权威单调轴——`applied_through: CanonicalCommitCursor`、`applied_fence_cursor: Option<ForgetFenceCursor>`、`permission_epoch: Option<PermissionEpoch>`、`applied_lifecycle_cursor: Option<LifecycleEventCursor>`——以及局部派生元数据（`index_generation: u64`、`schema_version: Option<String>`、`has_gap: bool`）。
2. **未上报维度严格保留：** 生产者未上报的任一权威轴 MUST 保持为 `None`。调用方与适配器 MUST NOT 用 `0` 或人工默认值替代未上报维度。
3. **`index_generation` 与 `IndexAuthoritySnapshot` 严格隔离：** `IndexWatermark::index_generation` 仅属分片本地单调计数器。生产者与校验者 MUST NOT 将 `index_generation` 与 `CanonicalCommitCursor`、`ForgetFenceCursor`、`PermissionEpoch`、`LifecycleEventCursor` 或 `IndexAuthoritySnapshot::verified_generation`（`crates/memory-storage/src/watermark.rs:32-38`）互换。`IndexAuthoritySnapshot` MUST 仅由可信双分区发布者构造，且自身不单独确立权威。
4. **适配器局部 `VectorWatermark` 严格分离：** 位于 `crates/memory-storage-sqlite/src/vector_index.rs:69-77` 的 `VectorWatermark`（`partition_id`、`applied_through`、`applied_fence_cursor`、`permission_epoch`、`verified_generation`、`has_gap`）仅属 SQLite 适配器局部持久化投影。实现 MUST NOT 将 `VectorWatermark` 与工作区唯一 `IndexWatermark` 混为一谈，也不得绕过已校验读权威边界将适配器局部字段提升为域权威。
5. **生产已校验读权威闭环（`verified_read_authority.rs:6-8`）：** `crates/brain-cli/src/verified_read_authority.rs:6-8` 仅实现持久化身份、授权、全局遗忘围栏与规范提交端口，刻意未实现 `VerifiedIndexAuthority` 与 `TrustedPartitionRegistry`。生产组合根在缺少真实 `VerifiedIndexAuthority` 或 `TrustedPartitionRegistry` 适配器时 MUST Fail-Closed 拒绝签发，且 MUST NOT 使用原始 `IndexWatermark`、`VectorWatermark` 或 `index_generation` 伪造生产读权威。
6. **第四轴生命周期游标权威绑定（`verified_read.rs` 目标闭环）：** 基线 `crates/memory-runtime/src/verified_read.rs`（`:125` 的 `DerivedIndexWatermark`、`:353` 的 `VerifiedAuthorityStamp` 与 `:416` 的 `VerifiedReadAuthority`）尚未携带 `applied_lifecycle_cursor: Option<LifecycleEventCursor>`。依据本目标纯架构契约（本 PR 不修改任何 Rust 源码），生产读路径进入 `AuthorityVerified` 必须通过以下两条显式规范边界之一闭合该缺口，严禁静默省略第四轴：（a）**统一传播路径：** 经 `VerifiedIndexAuthority` 将 Owner D 规范生命周期台账签发的单调 `LifecycleEventCursor` 传播至 `DerivedIndexWatermark`、`VerifiedAuthorityStamp` 与 `VerifiedReadAuthority`，并在读准入时强制校验 `applied_lifecycle_cursor >= required_lifecycle_cursor`；或（b）**独立生命周期验证门控：** 在读准入签发前，将配套的 Owner D 生命周期台账验证端口绑定至同一 `(TenantId, PartitionId, verified_generation)` 快照。任一路径下，若 `applied_lifecycle_cursor` 未上报（`None`）、回退或落后于 Owner D 要求的生命周期游标，均 MUST Fail-Closed 拒绝。

| 结构体 / 源码锚点 | 角色与范围 | 权威轴字段 | 局部 / 非权威字段 | 禁止替代规则 |
|---|---|---|---|---|
| `IndexWatermark`（`crates/memory-storage/src/watermark.rs:40-58`） | 工作区规范上报水位线 | `applied_through`、`applied_fence_cursor`、`permission_epoch`、`applied_lifecycle_cursor` | `index_generation`、`schema_version`、`has_gap` | MUST NOT 用 `0` 替代 `None` 或将 `index_generation` 当作游标 |
| `IndexAuthoritySnapshot`（`crates/memory-storage/src/watermark.rs:32-38`） | 可信发布者输入契约 | `applied_fence_cursor`、`permission_epoch` | `verified_generation`、`has_gap` | MUST NOT 用 `IndexWatermark::index_generation` 替代 `verified_generation` |
| `VectorWatermark`（`crates/memory-storage-sqlite/src/vector_index.rs:69-77`） | SQLite 向量适配器局部记录 | 投影的 `applied_through`、`applied_fence_cursor`、`permission_epoch` | `verified_generation`、`has_gap` | MUST NOT 替代 `IndexWatermark` 或绕过 `VerifiedIndexAuthority` |

## 2. 保留水位线非证明不变量（`IndexWatermark is not Forget proof`）

1. **规范继承：** 本契约原样保留 `01-system-architecture/forget-fence-and-completion-contract.md:222` 既定原则——**`IndexWatermark is not Forget proof`**。
2. **进度边界与完成证明分离：** 已推进的 `IndexWatermark`（含 `applied_fence_cursor`）仅表征分片宣称已应用的消费进度边界。消费者与评估器 MUST NOT 将水位线推进等同于遗忘完成证明、屏障关闭证明或物理擦除凭据。
3. **强制围栏复验与缺口纪律：** 派生索引重建、段发布/切换与检索候选生成在可见前 MUST 复验适用的 D-issued ForgetFence。当 `has_gap == true` 时，分片 MUST NOT 跨越未解提交缺口推进已校验水位线，且在提供生产读服务前 MUST 隔离或重建。

## 3. 按 D / I / F 归属域拆解与 Version 级围栏对齐

1. **禁止跨上帝结构体耦合：** 水位线签发、校验与生命周期治理 MUST 按归属域（D / I / F）拆解。规范与实现 MUST NOT 使用单一上帝结构体耦合多域签发与校验职责。

| 水位线轴 / 围栏维度 | 权威签发者 | 校验者 / 消费者 | 单调性与对齐规则 |
|---|---|---|---|
| `applied_through`（`CanonicalCommitCursor`） | **Owner D**（规范记忆与提交权威） | Owner F（派生索引）、读权威门控 | 按分片严格单调；MUST NOT 回退或跨越未解缺口 |
| `applied_fence_cursor`（`ForgetFenceCursor`）及 Memory/Version 级围栏 | **Owner D**（唯一 ForgetFence 签发者） | Owner F、SQLite/向量适配器、读门控 | 在 D 定义命名空间内严格单调；D1/F/适配器 MUST NOT 签发或重编号 |
| `permission_epoch`（`PermissionEpoch`） | **Owner I**（身份与授权权威） | Owner F、读权威门控 | 严格单调；陈旧或已撤销纪元 MUST Fail-Closed 拒绝 |
| `applied_lifecycle_cursor`（`LifecycleEventCursor`） | **Owner D**（规范生命周期台账） | Owner F、上下文/检索门控 | 严格单调；MUST NOT 用 `CanonicalCommitCursor` 或 `index_generation` 替代 |
| `index_generation` / `has_gap` | **Owner F**（派生索引分片） | Owner F / `VerifiedIndexAuthority` | 仅属分片局部运行态；零域权威签发权 |

2. **Version 级围栏对齐（闭合 `vector_index.rs:639-648` 缺口）：** 基线 `crates/memory-storage-sqlite/src/vector_index.rs:639-648` 写入前仅核验 `CanonicalFenceTargetKind::Memory`。依据本契约，全部派生索引写入、段发布与查询过滤 MUST 同时评估绑定 `(TenantId, PartitionId, ForgetTargetScopeDigest)` 的 `Memory` 级与 `Version` 级适用 D-issued ForgetFence。任一级命中围栏、缺失或不可验证时，操作 MUST Fail-Closed 且 MUST NOT 暴露或保留受影响版本。

## 4. 跨单 SSOT 边界对齐

1. **与 `#3120`（PR `#3183` —— Phase 1 事件存储契约）的边界：** `#3120` 归口源事件入口托管、幂等与 outbox 持久性（D4）。`#3222` 归口四维派生索引水位线契约、适配器隔离与 Version 级围栏对齐；`#3222` MUST NOT 重定义 D4 入口表或事件存储线协议。
2. **与 `#2914`（PR `#3189` —— 存储可见性与派生投影门控）的边界：** `#2914` 归口高层存储可见性不变量与跨域读门控语义。`#3222` 是四维 `IndexWatermark` 字段拆解、`VectorWatermark` 隔离与 `VerifiedIndexAuthority` 生产装配要求的唯一事实来源；重叠文档 MUST 引用 `#3222` 而非重复定义水位线字段。
3. **与 `#3228`（B4 —— 向量扫描上限与二进制编码）的正交性：** `#3228` 冻结的向量二进制布局与 `max_scan_docs` 容量边界与本单正交，MUST NOT 替代 `IndexAuthoritySnapshot`、`IndexWatermark` 或 Version 级围栏执行。

## 5. 机检状态转换表与负向验证矩阵

### 5.1 校验状态机

| 当前状态 | 事件 / 条件 | 目标状态 | 规范处置结果 |
|---|---|---|---|
| `UnverifiedReported` | 四轴单调且未过期（含经 `VerifiedIndexAuthority` 统一传播或独立 Owner D 生命周期门控校验的 `applied_lifecycle_cursor`）、`has_gap == false`、绑定真实 `VerifiedIndexAuthority` 与 `TrustedPartitionRegistry`、Memory+Version 围栏校验通过 | `AuthorityVerified` | 分片具备已校验读门控资格（仍非遗忘完成证明） |
| `UnverifiedReported` | 生产读路径上 `has_gap == true` 或必需权威轴未上报（`None`） | `GapBlocked` | Fail-Closed 阻断；MUST NOT 跨缺口推进已校验水位线 |
| `UnverifiedReported` / `AuthorityVerified` | 任一轴回退、跨轴混用、`index_generation` 冒充，或命中 `Memory`/`Version` 围栏 | `FenceRejected` | Fail-Closed 拒绝；隔离陈旧段并写入结构化审计 |
| 任意状态 | 缺失真实 `VerifiedIndexAuthority` 或 `TrustedPartitionRegistry`（如仅用 `verified_read_authority.rs:6-8` 裸工厂） | `FailClosedUnavailable` | 阻断生产读权威签发；零降级兜底 |

### 5.2 负向验证矩阵

| 用例 ID | 输入前提 | 违规 / 故障条件 | 预期 Fail-Closed 错误语义 |
|---|---|---|---|
| `WM-NEG-01` | 分片先前已于 `(C=10, F=5, E=3, L=8)` 通过校验 | 任一轴发生单轴回退（如 `applied_fence_cursor = 4` 或 `permission_epoch = 2`） | 拒绝状态转换（`WatermarkAxisRegression`）；MUST NOT 接受或放行回退分片 |
| `WM-NEG-02` | 生产者未上报 `applied_fence_cursor`（`None`） | 调用方以 `0` 替代而非保留 `None` | 拒绝（`UnreportedAxisSubstituted`）；在权威轴上报前保持 Fail-Closed |
| `WM-NEG-03` | `Memory` 目标未受围栏拦截，但特定 `Version` 目标已命中 D-issued Version 围栏 | 向量/FTS5 写入或查询仅校验 `CanonicalFenceTargetKind::Memory`（`vector_index.rs:639-648`） | 拒绝（`VersionFenceViolation`）；MUST 阻断写入/可见性并防止版本复活 |
| `WM-NEG-04` | 分片上报局部 `index_generation = 99` | 调用方将 `index_generation` 冒充为 `verified_generation`、`CanonicalCommitCursor` 或 `LifecycleEventCursor` | 拒绝（`LocalGenerationSpoofing`）；Fail-Closed 并触发审计 |
| `WM-NEG-05` | 分片上报 `applied_through = 20` 与 `applied_fence_cursor = 12` | 调用方用 `applied_through` 对比 ForgetFence 代际，或将 `LifecycleEventCursor` 与 `CanonicalCommitCursor` 互换 | 拒绝（`CrossAxisConfusion`）；Fail-Closed 阻断 |
| `WM-NEG-06` | 分片上报 `has_gap == true` 且 `applied_through` 更高 | 试图跨缺口推进已校验水位线或直接放行已校验读 | 阻断（`GapBlocked`）；提供服务前 MUST 隔离/重建 |
| `WM-NEG-07` | `IndexWatermark::applied_fence_cursor >= target_fence` | 评估器仅凭水位线推进判定遗忘已完成 | 拒绝（`WatermarkNotForgetProof`）；MUST 要求 D/I 遗忘完成证明 |
| `WM-NEG-08` | 生产读工厂仅装配 `SqliteAuthorityAdapters`（`verified_read_authority.rs:6-8`） | 在缺少真实 `VerifiedIndexAuthority` 与 `TrustedPartitionRegistry` 时请求生产读权威 | Fail-Closed（`FailClosedUnavailable`）；MUST NOT 回退至原始 `VectorWatermark` |
| `WM-NEG-09` | 生产读路径评估时 `applied_lifecycle_cursor` 为 `None` 或未传播（`verified_read.rs:125,353,416`） | 已校验读权威在缺少 Owner D 生命周期游标绑定时尝试放行分片 | 拒绝（`LifecycleCursorUnreported`）；在第四轴生命周期游标完成校验前 MUST Fail-Closed |
| `WM-NEG-10` | 分片先前已校验至 `applied_lifecycle_cursor = L` 或 Owner D 要求 `required_lifecycle_cursor > L` | 分片上报回退（`< L`）或过期（`< required_lifecycle_cursor`）的生命周期游标 | 拒绝（`LifecycleCursorRegressedOrStale`）；MUST Fail-Closed 并阻断生产读准入 |
