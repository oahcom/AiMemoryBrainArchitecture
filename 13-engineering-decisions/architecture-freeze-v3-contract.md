---
document_metadata:
  domain: architecture
  role: decision-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "oahcom"
      decision_date: "2026-12-04"
      approved_version:
        scheme: content-hash
        value: "28b99c391d7e3f636ed6b3e99aacd91cb8bdf59cc12551baed0145aca6ea7199"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "09-security-governance/approval-records/APR-2026-0007.yaml"
      revocation: null
    evidence_verification:
      verification_status: "Verified"
      last_verified_date: "2026-12-09"
    usage_status: Active
    modification_status: Pending-Reapproval
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# 来源与状态

## 来源文件与支撑记录

- **来源文件（只读、不入库）**：`D:\code\opencode-supervisor\research_reports\ARCH_FREEZE_2180_2186_V3.md`（169 行）。
- **支撑记录**：
  - `OWNER_RULING_20261201.md`
  - `FREEZE_ARCH_REVIEW_20261202.md`（已标记 `LIFTED`）。

## Owner 批准与当前状态
- **历史 Owner 批准时间**：`2026-12-02 18:10`（Issue #2180 的 Owner 评论 `7342121372`）。
- **历史版本级批准记录**：`APR-2026-0007`（本中文对照本 `.md` 独立记录；对应英文规范源 `.en.md` 记录为 `APR-2026-0008`），Owner `oahcom` 于 `2026-12-04 14:00 +08:00` 批准该记录所 pin 的正文版本；外部锚点为 Issue #2686 评论 `7402952042`。
- **当前文档版本状态**：`Under-Review` / `Not-Applicable-To-Current-Version` / `Pending-Reapproval`（已于 `2026-12-09` 在 Issue #3116 SSOT 收敛中完成核验，覆盖 PR #2746 新增的 Known Debt 内容、PR #2832 完成的附录 D 依赖矩阵对账与 BR-06 来源核验结论，以及 #3116 双语治理对齐；待 Owner 重新批准以替代历史批准记录 `APR-2026-0007`；本文件为对应英文规范本的中文信息性对照本）。
- **架构评审冻结令状态**：`LIFTED`。

## 文件定位与权威边界
本文件是仓库内唯一可核验载体。外部来源文件及支撑记录均为只读材料，不随仓库分发。

本文件承载 V3 架构决策中文对照内容，作为 `#2180`–`#2186` 后续执行及 `RT-01`–`RT-20` 验收的信息性参考（规范性裁决以 `architecture-freeze-v3-contract.en.md` 为准）。当前正文已纳入 PR #2746 的 Known Debt 内容、PR #2832 的附录 D 依赖矩阵对账与 BR-06 来源核验结论以及 #3116 的 SSOT 收敛更新，并与 frontmatter 的 `Under-Review` / `Not-Applicable-To-Current-Version` / `Pending-Reapproval` 状态保持一致（待 Owner 重新批准以替代历史记录 `APR-2026-0007`）。

架构文档历史批准或待重审状态均不代表验收门禁已经通过。当前 `Under-Review` / `Not-Applicable-To-Current-Version` / `Pending-Reapproval` 状态表示本修订正待 Owner 重新批准，且不代表任何验收门禁已通过。所有验收门禁仍须依据实际实现和测试证据逐项验证。

---

# §1 范围、权威与适用对象

## 1.1 架构治理范围
本架构契约适用于 `oahcom/AiMemoryBrainArchitecture`，覆盖全部 14 个 workspace crates，以及 `benchmarks/brain-bench`。

治理范围不局限于存储和运行时相关 crates，还包括协议、服务端、CLI、集成层及基准测试工作区成员。

本契约覆盖以下架构决策：

1. Workspace 依赖 DAG、crate 所有权与单一 SQLite 写事务协调。
2. D Fence 权威归属、原子投影、证据防伪及 Watermark 收敛。
3. Forget 的 T1/T2 两阶段生命周期及 L1–L4 物理保证等级。
4. 上下文对象、Projection Stage、Prompt/Wire 双层模型及 Cache Policy。
5. 离线校准治理及所有待实测运行时参数。
6. 时间语义、Fact/Claim 版本关系及 CAS/Lease 线性化。
7. BMCP 1.2.17 调用方认证、连续 Taint 传播及声明式一致性校验。

## 1.2 权威与依赖原则
- `memory-domain` 是纯领域值对象的唯一归属层。
- D Fence 持久化权威唯一归属于 `memory-event-store-sqlite`。
- `memory-runtime` 是 `VerifiedReadAuthority` 的唯一验证边界。
- SQLite 写入必须遵循单一 `SqliteUnitOfWork` 协调机制。
- 各层通过明确的 Ports、Evidence 和受约束的 Application Facade 进行协作。
- 只读投影不得成为独立权威，也不得覆盖权威状态。
- 未经验证的 Evidence、调用方身份及内容信任状态不得通过默认值、反序列化或客户端声明建立信任。

## 1.3 适用阶段
本契约明确区分 Phase 1 与 Phase 2：

- Phase 1 执行本契约已经批准的最小架构范围，包括单文件 SQLite、双阶段 Forget、上下文与缓存语义、最小时间语义及只读 BMCP。
- Phase 2 保留完整 `valid-time`/`system-time` 双时态查询、BMCP 写操作、多 Agent Principal Registry 及相关编译和编排能力。
- 除非 Owner 明确重新批准，不得将 Phase 2 能力提前作为 Phase 1 的隐含实现要求。

## 1.4 冻结与验收的区别
V3 架构决策已获得历史 Owner 批准（`.en.md`：`APR-2026-0008`；`.md`：`APR-2026-0007`），`ARCHITECTURE_REVIEW_FREEZE` 已解除，允许推进 `#2180`–`#2186` 的执行。当前版本已纳入 PR #2746 的 Known Debt 内容、PR #2832 的附录 D 依赖矩阵对账与 BR-06 来源核验结论以及 #3116 的 SSOT 收敛更新，当前状态为 `Under-Review` / `Not-Applicable-To-Current-Version` / `Pending-Reapproval`（待 Owner 重新批准；中文信息性对照本）。

架构决策批准不等于实现完成，也不等于任何 `RT` 门禁已通过。所有尚未获得实测证据的数值、性能指标和安全保证必须继续标记为待验证或待实测校准。

---

# §2 Owner 签核决定（OD-01–OD-04）

## 2.1 Owner 决策登记表
| 编号 | 决策点 | V3 建议及批准方向 | 治理边界 |
|---|---|---|---|
| OD-01 | SQLite 物理文件布局（`#2180`、`#2181`） | Single `brain.sqlite` | 批准在同一个物理 SQLite 文件 `brain.sqlite` 中共同存放 canonical data、D Fence、accepted events、`compile_outbox` 和 admission ledger，并由一个 `SqliteUnitOfWork` 协调。Phase 1 明确拒绝多文件布局，因为 SQLite WAL 不提供跨文件原子提交保证。同时确认将 `memory-event-store-sqlite -> memory-storage-sqlite` 固定为普通依赖，仅用于共享 `SqliteUnitOfWork`，并最终确定 `benchmarks/brain-bench` 治理。 |
| OD-02 | Forget 物理保证级别及 T1/T2 SLA（`#2182`） | Dual SLA（T1 ms + T2 async）/ 加密前最高声明 L3 | T1（在线原子抑制/失效）与 T2（`VACUUM` / WAL checkpoint `TRUNCATE` / backup purge / Canary zero-hit）分离。Owner 必须决定：(a) 是否将 **L4 Media-Level Irrecoverability**（加密 + 密钥销毁）设为长期强制目标（当前明文 SQLite 最多只能声明 **L3 SQLite Artifact Purge**）；(b) T2 backup/snapshot 的清理范围。T1/T2 SLA 的毫秒及时间窗口数值仍为 `[待实测校准]`。 |
| OD-03 | 上下文策略与可调参数（`#2183`、`#2184`） | 确认 `Balanced` 为默认值；`Ephemeral vs K-turn` 延后至 Calibration Suite | 确认 `CachePolicy::Balanced` 为默认策略。`Ephemeral` 与 `K-turn`、`ThinkingWindow.k`、`ProjectionThresholds`、`ModelProfile` / Provider cache thresholds、statistical significance bounds，以及 concurrency/P95 caps 均保持为 **`[待实测校准]`**，直至在 `brain-bench` / `#2184` Calibration Suite 中执行校准。 |
| OD-04 | Phase 2 Bitemporal 与 BMCP Transport（`#2185`、`#2186`） | Phase 1 minimal time + Phase 1 read-only BMCP | 确认完整双时态（`valid-time`/`system-time`）保留在 Phase 2，明确 `Event Time` 时区/不确定性规则，确认受信任 BMCP transport 列表（HTTP / mTLS / controlled stdio）及凭证生命周期，并将 BMCP 写操作/多 Agent Registry 保留在 Phase 2 门禁之后。 |

## 2.2 OD-01：单一 SQLite 物理文件
- Owner 状态：Approved

Phase 1 采用单一物理文件 `brain.sqlite`，由一个 `SqliteUnitOfWork` 统一协调 canonical data、D Fence、accepted events、`compile_outbox` 和 admission ledger。

`memory-event-store-sqlite` 对 `memory-storage-sqlite` 的普通依赖仅用于共享 `SqliteUnitOfWork`，不得借此转移或分散 D Fence 持久化权威。

多文件方案在 Phase 1 明确拒绝。原因是 SQLite WAL 不提供跨文件原子提交保证。

`benchmarks/brain-bench` 纳入架构治理范围，作为 workspace 测试与基准测试成员，不得绕过 `memory-runtime` 来证明生产安全性。

## 2.3 OD-02：Forget 双阶段 SLA 与保证等级
- Owner 状态：Approved

Forget 采用 T1/T2 双阶段模型：

- T1：在线原子抑制与失效，目标为毫秒级完成。
- T2：异步物理清理，在独立维护窗口内执行。

T1 不等待物理清理。T2 不得成为 T1 提交及其安全语义的前置条件。

明文 SQLite 的物理保证声明最高为 L3。只有在经过验证的加密与密钥销毁机制存在时，才具备声明 L4 的条件。

T1/T2 SLA 的具体毫秒数和时间窗口仍为 `[待实测校准]`。T2 backup/snapshot 清理范围必须遵循 Owner 已批准的治理边界，不得将尚未确认或未纳入清理的备份范围描述为已完成擦除。

## 2.4 OD-03：Balanced 默认策略与离线校准
- Owner 状态：Approved

`CachePolicy::Balanced` 是默认策略。

`Ephemeral` 与 `K-turn` 的最终选择，以及所有运行时数值参数，必须交由 `#2184` Calibration Suite 进行实测校准。

不得将未经实测的阈值、P95 上限、并发上限、统计显著性边界或缓存阈值表述为已经验证的生产参数。

## 2.5 OD-04：Phase 1 最小时间语义与只读 BMCP
- Owner 状态：Approved

Phase 1 使用最小时间语义，完整 `valid-time`/`system-time` 双时态查询保留至 Phase 2。

Phase 1 BMCP 仅开放只读能力。BMCP 写入、多 Agent Principal Registry 及相关编排能力均保留在 Phase 2。

受信任传输方式及凭证生命周期必须遵循 Owner 批准的边界，不得通过客户端参数建立调用方身份。

---

# §3 逐 Issue 冻结决策

## 3.1 `#2180` — 14-Crate（+ `brain-bench`）Workspace DAG、所有权与单一 SQLite UoW
### 冻结决策一：架构治理范围
架构治理覆盖 **全部 14 个 workspace crates + `benchmarks/brain-bench`**，而不是仅覆盖 9 个 storage/runtime crates。

### 冻结决策二：领域纯值对象的唯一归属
以下领域纯值对象唯一归属于 `memory-domain`（`L0`）：

- `PermissionEpoch`
- `ForgetFenceCursor`
- `CanonicalCommitCursor`
- `LifecycleEventCursor`
- `CanonicalFenceTargetKind`

此安排消除目前在 `memory-authorization`、`memory-runtime`、`memory-event-store-sqlite` 和 `memory-storage-sqlite` 中存在的重复定义。

依据 `NT-01`，四种 cursor/epoch domain 严格不可互换、不可比较，也不得通过 max/default/alias 合成。Index `generation` 不得替代 `CanonicalCommitCursor`。

### 冻结决策三：完整 14-Crate（+ `brain-bench`）依赖矩阵
`A -> B` 表示 A 依赖 B。

| Crate / Workspace Member | Layer | Dependencies / Ownership |
|---|---|---|
| `memory-domain` | L0 | none |
| `memory-storage` | L1 | `memory-domain`（`IndexWatermark` 的唯一所有者） |
| `memory-event-store` | L1 | `memory-domain`；依据 `BR-07` 拆分为 7 个正交能力 Ports |
| `memory-authorization` | L1 | `memory-domain`（签发 `AuthorizationEvidence`；不持有任何 D Fence 持久化权威） |
| `memory-context` | — | `memory-domain` |
| `memory-storage-sqlite` | L2 | `memory-storage`、`memory-domain`（拥有 `SqliteUnitOfWork` 基础设施、canonical tables、FTS5 tables、只读 Fence projections） |
| `memory-event-store-sqlite` | L3 | `memory-event-store`、`memory-storage-sqlite`、`memory-domain`（7 个 Ports 的唯一物理适配器，包括 `AuthoritativeForgetFence` 和迁移后的 `AdmissionStore` tables；使用 `memory-storage-sqlite` **严格仅为**共享 `SqliteUnitOfWork` handle） |
| `memory-store` | L3 | `memory-storage`、`memory-event-store`、`memory-domain`（Port composition facade；签发 `ForgetFenceEvidence` / `CommitEvidence`；不得暴露绕过 D Fence 的无保护原始存储写入） |
| `memory-runtime` | L4 | `memory-domain`、`memory-authorization`、`memory-store`（`VerifiedReadAuthority` 的唯一验证边界；拥有 `DerivedIndexWatermark`） |
| `memory-compiler` | L4 | `memory-domain`、`memory-context`、`memory-authorization`、`memory-store`、`memory-event-store`（**移除 `rusqlite`、`memory-event-store-sqlite` 和 `default = ["sqlite"]`**；将 `AdmissionStore` 的 8 张 SQLite 表的 DDL 转移至 `memory-event-store-sqlite`，通过 Ports 保留业务门禁 `final_publication_gate`） |
| `agent-integration` | — | `memory-domain`、`memory-runtime`（和/或来自 `memory-context` 的已验证上下文边界；不得直接访问 SQLite） |
| `bmcp-protocol` | — | 纯协议/schema crate（仅 `serde`、`serde_json`、`sha2`；不得依赖 Memory/Authz/Storage） |
| `bmcp-server` | — | MCP Server composition root（`bmcp-protocol`、`memory-domain`、`memory-authorization`、`memory-storage`、`memory-event-store`、`memory-storage-sqlite`、`memory-event-store-sqlite`、`memory-store`、`memory-runtime`；Phase 2 增加 `memory-compiler`） |
| `brain-cli` | — | composition root，调用 `memory-runtime` Application Facade 并装配 adapters（不得将 SQLite adapters 直接作为业务 API 调用，也不得重新实现 Forget/VerifiedRead） |
| `benchmarks/brain-bench` | Test / Benchmark | 无普通依赖；仅有 6 项 dev-dependencies：`bmcp-server`、`memory-compiler`、`memory-domain`、`memory-storage`、`memory-storage-sqlite`、`memory-store`。校准代码位于 `benches/`；不依赖 `memory-runtime`，因为基准直接测量存储、store、compiler 和 server 组件，不据此宣称生产运行时安全。 |

### 冻结决策四：7 个正交能力 Ports
依据 `BR-07`，`memory-event-store` 拆分为以下 7 个正交能力 Ports：

1. `EventAcceptancePort`
2. `DAuthorityPort`
3. `CanonicalCommitPort`
4. `CompileOutboxPort`
5. `AdmissionLedgerPort`
6. `PublicationDecisionPort`
7. `GidDecisionPort`

7 个 Ports 必须保持独立能力边界，不得通过单一宽泛接口重新合并其职责。

### 冻结决策五：单一 SQLite 写事务协调器
依据 `BR-01` 和 `NT-06`，必须区分以下四种概念：

1. `Same physical file`
2. `Same Connection`
3. `Same Transaction`
4. `Same logical authority`

一个协调器负责创建 `SqliteUnitOfWork` 并开启单一 `BEGIN IMMEDIATE`，生成 `&mut ActiveWriteTx`。

所有 adapters 必须在该活动写事务内执行写操作，并遵守以下约束：

- 不得开启嵌套事务。
- 不得隐式创建第二个连接。
- 不得分别提交。
- 不得通过独立事务绕过统一写入协调器。

Lock timeout、busy retry limits、WAL init、migration write locks 和 full-table rollback verification 均为强制要求，其具体参数仍为 `[待实测校准]`。

### 验收门禁
`RT-01`、`RT-19`、`RT-20`，以及 `NT-01`、`NT-06`、`NT-10`。

---

## 3.2 `#2181` — 单一 D Authority、原子投影、防伪 Evidence 与 Watermark
### 冻结决策一：D Authority 的唯一事实来源
`memory-event-store-sqlite` 通过 `DAuthorityPort` 和 `AuthoritativeForgetFence` 持有 D Fence/Cursor 的**唯一持久化权威**；架构约束规定 D 是唯一 Fence/Cursor 签发者，但当前生产实现仍存在本节登记的 S1、S2 两处本地铸造债务。

以下 `memory-storage-sqlite` 对象严格属于只读/派生投影：

- `authoritative_canonical_fences`
- `canonical_forget_fences`
- `canonical_authority_watermarks`

这些投影必须满足：

`StorageFenceProjection <= AuthorityFence`

`memory-authorization::ForgetFence` 只负责纯策略评估，不持有 D Fence 持久化权威。

### 冻结决策二：消除 Split-Brain（`BR-01`）
每一次 Forget/Canonical/Index 写操作必须在同一个 `&mut ActiveWriteTx` 内执行，并严格遵守以下固定顺序：

1. Validate caller/Scope/Epoch/D Authority
2. Write/Advance D Fence
3. Sync Storage Fence Projection
4. Apply fenced Canonical mutation
5. Record Index invalidation/rebuild-required
6. COMMIT

**明确禁止：**

- 在写事务内重新查询可能过期的本地 Storage Fence projection，以覆盖或决定 D Authority。
- 在 `fts5.rs` 中通过 `Self::is_fenced()` 与自行启动的 `transaction_with_behavior` 组合来执行写入，因为这会丢失独立 D Authority，并产生嵌套事务。

### 冻结决策三：防伪 Evidence（`BR-02`）
1. 删除外部 `AuthorityProvider: Sealed` trait trap。
2. `AuthorizationEvidence`（`memory-authorization`）、`ForgetFenceEvidence` 和 `CommitEvidence`（`memory-store`）必须使用私有字段。
3. **禁止**对上述 Evidence 使用 `#[derive(Deserialize)]`；默认禁止 `Serialize`。
4. 禁止 `new_unchecked()` 和 `From<u64>`。
5. `VerifiedReadAuthority::verify(&AuthorizationEvidence, &ForgetFenceEvidence, &CommitEvidence)`（`memory-runtime`）必须验证跨 Evidence 绑定关系，覆盖全部 7 个维度：
   - `Principal`
   - `Tenant`
   - `Scope`
   - `Operation`
   - `PermissionEpoch`
   - `ForgetFence`
   - `CanonicalCommit`

任何不匹配、过期或未知字段均必须 fail closed。

### 冻结决策四：Watermark 收敛（`BR-02b`）
必须保持以下两者相互独立：

- `memory-storage::IndexWatermark`：持久化状态。
- `memory-runtime::DerivedIndexWatermark`：经过验证的运行时状态。

两者之间只能通过一个明确、可审计的纯转换函数关联。

该转换函数绝不能伪造 `verified_generation`，也不得将 `has_gap` 默认设为 `false`。

### 验收门禁
`RT-01`、`RT-02`、`RT-03`、`RT-04`、`RT-05`、`RT-06`、`RT-07`，以及 `NT-01`、`NT-05`、`NT-06`。

## 已知债务：D Fence/Cursor 本地铸造（KNOWN DEBT）
### 1. 债务定义与违反的架构约束
V3 架构契约规定：**D 是唯一 Fence/Cursor 签发者**。D Fence 和 D Commit Cursor 必须由 D Authority 签发，Storage 层只能消费、验证和投影 D 签发的权威值，不得自行生成 D 值。

当前实现仍存在两处生产路径上的本地铸造行为，与上述约束不一致。本节将其正式登记为已知架构债务，不代表该债务已经修复，也不构成对当前实现的合规豁免。

### 2. 两处具名债务
**S1 — 本地铸造 D Commit Cursor**

位置：`crates/memory-storage-sqlite/src/authority.rs:220-246`。

核心 SQL 位于 `:223-224`：

```sql
UPDATE canonical_commit_authority
SET max_d_commit_cursor = max_d_commit_cursor + 1
WHERE singleton = 1
```

`advance_commit_cursor()` 通过本地 `max_d_commit_cursor` 自增生成新的 D Commit Cursor，而不是接收 D Authority 签发的 Cursor。

生产调用方：

- `crates/memory-storage-sqlite/src/lib.rs:601`
- `crates/memory-storage-sqlite/src/lib.rs:1042`
- 经 `uow_ports.rs:38-40` 的 `advance_commit_cursor(tx)` 调用。

**S2 — 本地铸造 D Fence Generation**

位置：`crates/memory-storage-sqlite/src/authority.rs:307-315`。

核心逻辑：

```rust
let current = crate::SqliteMemoryStorage::read_watermarks(connection)?;
let generation = current
    .max_d_fence_generation
    .checked_add(1)
    .ok_or(StorageError::InvalidSchema)?;
```

`advance_fence_for_target()` 从本地 watermark 读取 `max_d_fence_generation`，再通过 `checked_add(1)` 生成新的 D Fence Generation。

生产调用方：

- `crates/memory-storage-sqlite/src/forget.rs:289`
- `crates/memory-storage-sqlite/src/lib.rs:1206`

两处均属于生产路径，而非仅存在于测试代码中的遗留实现。

### 3. 当前不能删除的原因
目前真正由 D 签发、不在 Storage 层本地铸造 D 值的通路尚未接入生产调用链：

1. `DAuthorityPort::advance_fence(tx, &AuthoritativeCanonicalFence)`（`authority.rs:52`、`:132` 所涉及的接口与实现边界）目前只有测试调用，没有生产调用方。
2. `AuthoritativeForgetFence::apply_projection(...)`（`crates/memory-event-store-sqlite/src/authoritative_fence.rs:330`）目前只有测试调用，没有生产调用方。
3. CLI 不提供操作员输入 D 权威值的替代通道。`crates/brain-cli/src/main.rs:1615-1622` 对 `--d-fence-generation`、`--d-commit-cursor` 和 `--i-permission-epoch` 一律拒绝，并明确要求 D signing channel。
4. 当前生产 Forget 路径仍依赖本地生成的 Fence。`crates/memory-storage-sqlite/src/forget.rs:344` 在找不到对应 fence sequence 时返回 `StorageError::InvalidReference`，实施 fail-closed，而不是允许绕过 Fence 继续执行。

因此，现在直接删除 S1、S2 会破坏现有生产调用链，而不能自动形成完整的 D 权威签发与消费流程。

这两处必须继续作为显式债务存在，不能将其描述为已经符合唯一 D 签发者约束。

### 4. 债务删除条件
只有以下七项条件全部满足，才允许删除 S1、S2 的本地铸造实现：

1. **D 签发通道上线**：建立 `DAuthorityPort::advance_fence` 的 D 签名生产者，生产路径实际接收 D 签发的 Fence/Cursor，不再依赖 Storage 本地生成。
2. **签名验证**：D 签发的 Fence/Cursor 必须能够被验证，并具有不可伪造性；未经验证的值必须 fail closed。
3. **幂等与重放防护**：重复投递和重放不得产生新的 D 值，也不得造成权威状态重复推进或回退。
4. **跨进程一致性**：多进程、多连接并发场景下，D 值必须保持单调且唯一，不得出现重复签发或 split-brain。
5. **Restore 防回滚**：备份恢复不得使 D Fence Generation 或 D Commit Cursor 倒退，不得使已生效的 D 权威失效。
6. **Watermark 迁移**：将现存 `max_d_*` 本地值迁移到 D 权威账本，保证迁移前后权威连续性，不能因迁移产生重复或倒退的 D 值。
7. **SC-11 证据**：上述迁移、签发、验证、幂等、并发和恢复防回滚要求必须具有完整、可审计的 SC-11 验收证据。

不得以单独上线签名通道、修改接口定义、增加测试或改变本地 SQL 实现等单项工作代替全部删除条件。

### 5. CI 门禁与债务可见性
`scripts/ci/check_fence_issuer.py` 必须继续使用具名 `KNOWN_DEBT` 管理上述两处债务。

当前登记必须保持以下精确匹配条件：

| 项目 | Path | 行区间 | Shape | Anchor |
|---|---|---|---|---|
| S1 | `crates/memory-storage-sqlite/src/authority.rs` | 224-224 | `max_d_commit_cursor_mint` | `SET max_d_commit_cursor = max_d_commit_cursor + 1` |
| S2 | `crates/memory-storage-sqlite/src/authority.rs` | 313-313 | `max_d_fence_generation_mint` | `.max_d_fence_generation` |

匹配必须同时满足 path、行区间、shape 和 anchor 精确一致。普通 `ALLOWLIST` 必须继续为空，不得通过扩大通用白名单掩盖新的本地铸造行为。

门禁必须保持以下行为：

- 两处已登记债务仍存在且精确匹配时，输出对应的 `KNOWN_DEBT`，允许检查通过（`exit 0`）。
- 任意其他位置出现同形状的本地铸造行为，必须作为未授权 violation 报告并失败。
- 已登记债务消失，但对应 `KNOWN_DEBT` 条目仍存在时，必须输出 `STALE KNOWN_DEBT` 并返回 `exit 1`，要求同步清理债务登记。

本门禁的通过只表示已知债务受到精确、可见的约束，不表示债务已经解决。

### 6. 状态声明

**S1 和 S2 均为尚未解决的生产架构债务。**

本节的目的，是使 V3 规范根准确记录当前实现与目标架构之间的差距，并明确后续删除债务所需的完整条件。

在七项删除条件全部得到实现和 SC-11 证据验证之前，不得删除这两项 `KNOWN_DEBT`，不得宣称 D 已经成为生产路径中实际唯一的 Fence/Cursor 签发者，也不得将当前本地铸造实现描述为已修复。

## 3.3 `#2182` — Two-Stage Forget（`T1`/`T2`）、`L1`–`L4` Assurance 与强制 Lexical Fallback

### 冻结决策一：严格区分 T1 / T2 生命周期（`BR-04`）

**T1（Online Forget Completion — ms target）**

T1 是在线 Forget 完成阶段，必须在单一写事务中原子执行以下操作：

1. 更新 D Fence。
2. 将 Memory 生命周期状态更新为 Forgotten。
3. 更新 Storage Fence Projection。
4. 执行向量索引失效。
5. 对 external-content FTS5 使用准确的 original rowid 和 indexed column values 执行逐文档 `'delete'`。
6. 持久化 payload tombstone。
7. 持久化 enqueue cleanup task。
8. 执行 `COMMIT`。

`COMMIT` 之后，所有后续读取和写入必须立即 fail-closed。

T1 **MUST NOT** 等待以下物理维护操作完成：

- `VACUUM`
- WAL checkpoint `TRUNCATE`
- global connection close

T1 中的 FTS5 逐文档 `'delete'` 属于同一写事务中的索引失效操作，不代表 T1 执行了物理文件压实或完整物理回收。

**T2（Offline Maintenance-Window Purge — async SLA）**

T2 是独立于 T1 的离线物理清理入口。它要求相应的 T1 Forget Fence 已经提交；没有该 Fence 时必须 fail-closed。

当前实现按以下顺序执行：

1. 执行 `PRAGMA secure_delete=ON`，使 SQLite 普通表（包括 FTS5 shadow tables）的删除和释放空间操作使用 secure-delete 机制。
2. 调用 `erase_and_reindex()`，在独立写事务中对已 Forgotten 或 fenced memory 的 external-content FTS5 文档执行逐文档 `'delete'`，使用准确的 original rowid 和 indexed column values，然后提交该事务。
3. 持久化 payload tombstone。
4. 执行 WAL checkpoint `TRUNCATE`。
5. 执行 `VACUUM`。`VACUUM` 只能在活动事务之外执行。
6. 再次执行 WAL checkpoint `TRUNCATE`。
7. 将对应 cleanup task 标记为 `done`。
8. 执行 Canary byte-scan zero-hit proof。

当前 SQLite 构建不支持 FTS5 表级 `'secure-delete=1'` 选项，因此不得将 `PRAGMA secure_delete=ON` 描述为该 FTS5 表级选项的替代配置，也不得声称已经设置或验证 FTS5 `'secure-delete'=1`。

当前 `erase_and_reindex()` 的实现执行逐文档 `'delete'`、事务提交、WAL checkpoint 和 `VACUUM`，不执行 FTS5 `'rebuild'`。不得将 `'rebuild'` 描述为当前 T2 的实际执行步骤。

长时间运行的 reader 阻塞 T2 时，不得因此回滚已经提交的 T1。物理维护的重试和告警应由相应的维护调度机制负责。

T1 与 T2 必须保持独立的完成条件、执行窗口和 SLA，不得将 T2 物理清理完成作为 T1 Forget 生效的前置条件。

### 冻结决策二：`L1`–`L4` 物理保证等级

必须区分以下四个保证等级：

| 等级 | 名称 | 保证范围 |
|---|---|---|
| `L1` | Logical Suppression | 逻辑抑制 |
| `L2` | Index Erasure | 索引擦除 |
| `L3` | SQLite Artifact Purge | 受控 SQLite DB + WAL/SHM/Journal artifacts 的清理；不包括 OS snapshots、SSD wear-leveling 和 unmanaged backups，除非明确纳入清理范围 |
| `L4` | Media-Level Irrecoverability | 必须具备经过验证的 encryption + key destruction |

**强制约束：**

明文 SQLite **MUST NEVER claim L4**。

L4 必须建立在经过验证的加密机制及密钥销毁能力之上。仅执行 SQLite 数据库、WAL、SHM、Journal 或备份文件清理，不足以证明 Media-Level Irrecoverability。

### 冻结决策三：生产检索统一默认使用 Lexical Fallback

在 FTS5 清除以下问题和验收要求之前：

- `SC-04..18`
- `TAB-G1..G5`
- erasure gates

**ALL production search paths MUST use `Lexical Fallback`**。

FTS5 只允许用于 offline/shadow eval，**NEVER returning results or participating in admission via feature/flag/env**。

不得通过 feature、flag 或环境变量重新开放 FTS5 生产检索或 admission 参与能力。

### 冻结决策四：有界 Lexical Fallback（`NT-05`）

Lexical Fallback 必须限制以下资源：

1. max scan bytes
2. max versions
3. max tokens
4. max candidates
5. timeout

上述具体限制参数仍为 `[待实测校准]`。

此外，必须执行：

- Scope filtering。
- Lifecycle filtering。
- D Fence filtering。
- Epoch filtering。
- Deterministic ordering。
- Deterministic tie-breaker。
- 在返回结果之前重新验证 authority snapshot。

如果扫描过程中 Epoch/Fence 发生变化，必须 abort/fail-closed，不得返回基于过期 authority snapshot 得到的结果。

### 验收门禁

`RT-01`、`RT-02`、`RT-03`、`RT-12`、`RT-13`、`RT-14`，以及 `NT-04`、`NT-05`、`NT-06`、`NT-10`。

---

## 3.4 `#2183` — 正交 4-Object Context、`S0`/`S3` 修复与双层 Prompt/Wire 契约

### 冻结决策一：修复 `memory_projection.rs` Stage 反转（`NT-02`）

Canonical ordering 固定为：

`Stage0Full`（Full）→ `Stage1Compressed` → `Stage2Pointer` → `Stage3Offloaded`（Offloaded）。

状态转换方向：

- `promote`：`Stage3 -> Stage0`。
- `demote`：`Stage0 -> Stage3`。

必须同步修复以下全部内容：

1. enum docs。
2. `promote()`。
3. `demote()`。
4. `classify()`。
5. Region-granular state。
6. `RegionDigest`。
7. tests。
8. 显式 legacy serde decode mapping。

Legacy serde decode mapping 必须严格为（按历史枚举方向：`S0` 为最完整投影，`S3` 为最离载）：

| 旧版本状态 | 新版本状态 |
|---|---|
| `old S0` | `Stage0Full` |
| `old S1` | `Stage1Compressed` |
| `old S2` | `Stage2Pointer` |
| `old S3` | `Stage3Offloaded` |

不得颠倒上述映射，也不得以当前 enum 顺序代替历史数据兼容映射。

> **更正（2026-12-03）**：本表早期版本把 `old S0` 映射到 `Stage3Offloaded`，与历史枚举
> （`07-agent-integration/context-staging-and-cache-policy.md` §2：`S0 = Full content`，100% tokens；
> `S3 = Absent from active context`，0%）方向相反。现按历史语义更正，属历史规范错误更正，
> 不是新增决策，也不改变 `Stage0Full..Stage3Offloaded` 的 canonical 顺序。
> 仓库内数据审计见 LANE-AUDIT-S0（`REPO_SCOPE_ZERO_HIT`：3298 跟踪文件 / 583 结构化数据 /
> 0 个真实数据库文件 / 正向控制 72 命中）。生产库、Event Store payload、Snapshot、备份与离线
> 导入包不可达、未审计，不能据此断言生产侧零命中。若存在按反向解码写入的数据，需单独的
> 迁移方案处理，本更正不含数据迁移。

### 冻结决策二：局部化 `new_entity_or_symbol_jump`

`new_entity_or_symbol_jump` 只升级受影响的 Region，使其向 `Stage0Full` 迁移。

**MUST NOT** 全局重置不相关的 Regions。

该约束用于防止无关 Region 的 KV-cache busting。

### 冻结决策三：最小化 `ThinkingView` 扩展（`NT-04`）

保留现有：

- `RecoverableRef`
- `ThinkingWindow`
- `RetentionPolicy`

增加：

**标识与引用：**

- `ViewId`
- `ViewRef`

**生命周期状态：**

- `ViewLifecycle (Active/Expired/Archived)`

**正交的可解析性与权威状态：**

- `ReferenceResolvable`
- `BodyRecoverable`
- `BodyAuthoritative`
- `BodyForgotten`

必须严格区分引用可解析性、正文可恢复性、正文权威性及正文 Forget 状态，不得将它们合并为单一生命周期状态。

**HostMessageAnchor 与 BodyAlias 的职责边界：**

- `HostMessageAnchor` 仅用于 locator/audit，**NEVER authoritative body**。
- `BodyAlias` 是 authoritative recovery path。
- 每次通过 `BodyAlias` 读取正文时，必须（MUST）重新验证 D Fence + Permission Epoch。

此外，必须分离：

- `ThinkingWindow.k`：prompt window。
- `RetentionPolicy`：storage TTL。

不得将 prompt window 参数解释为存储 TTL，也不得将存储保留策略用作 prompt window 的替代。

### 冻结决策四：双层 Prompt / Wire Model（`BR-03`）

#### Layer 1：Brain Semantic Regions

Brain Semantic Regions 的顺序固定为：

1. `00 SYSTEM_DEVELOPER`
2. `01 STABLE_MEMORY_ANCHORS`
3. `02 CACHE_BREAKPOINT`
4. `03 MEMORY_PROJECTION`
5. `04 ZONE_B_RECALL`
6. `05 THINKING_WINDOW`
7. `06 HOST_STATE_READBACK`（turn-bound）
8. `07 CONVERSATION_HISTORY`
9. `08 CURRENT_USER_REQUEST`
10. `09 FINAL_RESPONSE_CONSTRAINTS`

以上顺序属于冻结的语义层契约，不得任意调整或将不同 Region 合并为不具备独立语义的内容块。

#### Layer 2：Provider Wire Adapter

Provider Wire Adapter 负责将 semantic regions 映射为合法的 Provider messages，并必须保持以下结构约束：

1. 保留交替的 `User/Assistant` roles。
2. 保持完整的 `ToolCall`/`ToolResult` pairing。
3. 保持 turn-bound `Host State Read-Back` 的独立性。
4. `Host State Read-Back` 必须区分 `Visible`、`Redacted`、`Hidden`，不得伪装成历史 `Assistant` output。
5. 必须保留结构化的 `CacheBreakpoint` metadata。

`CacheBreakpoint` metadata 必须包含以下字段：

- `provider`
- `model`
- `prefix_digest`
- `schema_digest`
- `cache_policy`

依据 `NT-03`，`CacheBreakpoint` metadata **never emitted as a fake chat message**。

#### Cache Policy Semantic Equivalence（`NT-09`）

以下三种 Cache Policy：

- `High-Cache`
- `Balanced`
- `Low-Cache`

必须满足完全相同的语义结果，覆盖以下五项：

1. Authorization。
2. Forget Visibility。
3. Canonical Data。
4. Conversation Ordering。
5. Trust/Taint。

`High-Cache` tail rotation 只能以完整的 `ConversationTurn` 为单位执行，绝不得拆分 `ToolCall`/`ToolResult`。

Provider cache thresholds 必须存放于 Adapter Capability tables，不得定义为全局常量。具体阈值仍为 `[待实测校准]`。

#### No Silent Truncation

发生 over-budget 时，必须触发以下其中一种处理：

- Brain replanning。
- Fail-Closed rejection。

Host Adapters **NEVER silently drop protected entries**。

Forget/Epoch invalidation 必须先执行完整的 10-step cleanup，然后才能重新生成 `RegionDigest`。

### 验收门禁

`RT-08`、`RT-09`、`RT-10`、`RT-11`，以及 `NT-02`、`NT-03`、`NT-04`、`NT-09`。

---

## 3.5 `#2184` — Offline Calibration Suite（`[待实测校准]` 治理）

### 冻结决策一：结构、指标与安全不变量冻结，运行时数值待校准

以下内容已经冻结：

- Calibration Suite 的结构。
- Calibration Suite 的 metrics。
- Hard safety invariants。

以下运行时数值参数仍为 **`[待实测校准]`**：

1. `Ephemeral vs K-turn` default。
2. `ThinkingWindow.k`。
3. `ProjectionThresholds`。
4. Search/context/token budgets。
5. Candidate caps。
6. Timeouts。
7. P95 latency。
8. T1/T2 SLAs。
9. Provider cache thresholds。
10. Significance/sample bounds。

不得将上述待校准参数写成已完成校准、已通过 benchmark 或已满足生产 SLA 的确定值。

### 冻结决策二：通过 Calibration Suite 选择 `Ephemeral vs K-turn`

`Ephemeral vs K-turn` 必须通过 Calibration Suite 的权衡结果进行选择。

校准维度包括：

1. Recovery fidelity。
2. Forget latency/completeness。
3. Token/storage cost。
4. P95 latency。

**Security gates NEVER trade off for recall or cache hit rate.**

不得（MUST NEVER）以提高 recall 或 cache hit rate 为理由降低安全门禁要求。

### 冻结决策三：强制并发压力测试输入（`NT-10`）

`brain-bench` 中的 concurrent stress scenarios（`NT-10`）是强制校准输入。

必须将并发压力测试纳入 Calibration Suite，不得仅通过单线程测试或理想化工作负载完成校准。

### 验收门禁

`RT-08`、`RT-10`、`RT-11`、`RT-12`、`RT-17`、`RT-20`，以及 `NT-03`、`NT-04`、`NT-05`、`NT-09`、`NT-10`。

## 3.6 `#2185` — Temporal Semantics、`Fact -> Claim` 与 CAS/Lease Linearizability

### 冻结决策一：Phase 1 三种时间/顺序字段严格分离

Phase 1 必须严格区分以下三个不可互换的时间/顺序字段：

1. **`Event Time`**：world event。
2. **`Recorded Time`**：system ingestion。
3. **`Logical Commit Order`**：canonical `CanonicalCommitCursor`。

三者具有不同的语义和职责，不得互相替代。

Client timestamps **NEVER dictate commit order**。

Canonical commit order 必须由 `CanonicalCommitCursor` 决定，不得（MUST NEVER）根据客户端提供的时间戳推导、覆盖或重建提交顺序。

### 冻结决策二：保持 `FactRevision -> ClaimRevision` 的 1:N 关系

必须保持：

`FactRevision -> ClaimRevision` 1:N multiplicity。

该关系必须受到以下边界约束：

- Canonical Commit boundary。
- Authz boundary。

跨版本关系必须持续保留：

- Provenance。
- Trust。
- Taint。

不得因 ClaimRevision 的新增、更新或重新生成而丢失原始 Provenance、Trust 或 Taint 信息。

### 冻结决策三：CAS/Lease 写入线性化

CAS/Lease writes 必须在 commit boundary（`ActiveWriteTx`）内部重新验证以下全部字段：

1. `PermissionEpoch`
2. `ForgetFenceCursor`
3. `ExpectedAggregateRevision`

不得仅在 prepare/read time 验证上述条件。

所有相关写操作必须在实际提交边界重新确认当前状态，以避免准备阶段与提交阶段之间发生权限、Forget Fence 或 Aggregate Revision 变化后仍然提交。

### 冻结决策四：完整双时态查询保留至 Phase 2

完整的：

- `valid-time`
- `system-time`

bitemporal queries 保留在 Phase 2，除非 Owner 明确将其提升为优先事项。

Phase 1 不得隐式扩展为完整双时态查询实现。

### 验收门禁

`RT-03`、`RT-05`、`RT-06`、`RT-07`，以及 `NT-01`、`NT-10`。

---

## 3.7 `#2186` — BMCP `1.2.17` Caller Auth、Continuous Taint 与 Declarative Parity

### 冻结决策一：Phase 1 Read-Only Surface

`bmcp-protocol`（`1.2.17`）的 branch count 不等于 Server Tool Catalog。

Phase 1 **ONLY** 暴露以下能力：

1. `ProtocolDiagnostics`
2. 经授权的 `MemoryRead`：
   - `memory.search_candidates`
   - `memory.read_verified`

Phase 1 禁止以下操作：

- All writes。
- Publish。
- Principal switching。
- Admin operations。

Phase 2 才增加以下能力：

- Compiler writes。
- Agent Principal Registry。
- Provenance Admission。
- Outbox/ACK。
- Recompile Orchestration。

上述 Phase 2 能力必须位于 Port boundaries 之后。

不得将协议定义中的 branch 数量直接解释为 Phase 1 Server Tool Catalog 的可用工具数量。

### 冻结决策二：Zero-Trust Caller Auth（`BR-05`）

`CallerAuthenticator` 必须从可信 `TransportContext` 派生 `AuthenticatedCaller`。

`AuthenticatedCaller` 必须使用 private fields。

可信身份来源包括：

- HTTP。
- mTLS。
- controlled stdio process identity。

以下客户端输入均属于不可信输入：

- `JSON-RPC params.principal_id`
- client namespace fields

这些输入 **MUST NEVER**：

1. 建立调用方身份。
2. 覆盖 `AuthenticatedCaller`。
3. 作为授权决策的独立身份依据。

调用方身份必须由可信传输上下文建立，而不是由客户端自行声明。

### 冻结决策三：Verified Read != Trusted Content（`BR-05b`）

`memory.search_candidates` 和 `memory.read_verified` 均必须附带：

1. `ProvenanceRecord`
2. `ContentTrust`
3. `TaintSet`：
   - `untrusted_source`
   - `derived_from_untrusted`

必须保证 Taint 在以下整个链路中不可逆传播：

1. Search。
2. Read。
3. Compression。
4. Summary。
5. Projection。
6. Caching。
7. Agent hops。

Verified Read 只证明读取过程经过授权验证，不代表读取到的内容自动成为 Trusted Content。

不得因内容经过 verified read、compression、summary、projection 或 caching 而清除原有 Taint。

### 冻结决策四：Single-Source Tool Catalog 与 8+ Parity CI（`NT-07`、`NT-08`）

必须采用单一 `tool_catalog.rs` 作为工具定义来源。

`ToolDescriptor` 必须区分以下字段：

1. `ToolIdentity`
2. `InputSchema`
3. `OutputSchema`
4. `RequiredCapability`
5. `RequiredPrincipalClass`
6. `RequiredScope`
7. `AllowedPhase`
8. `ExecutionHandler`
9. `OutputTaintPolicy`

该 Catalog 必须统一生成：

- `tools/list`
- `tools/call` dispatch
- Authz rules

`tools/list` visibility **never substitutes for `tools/call` runtime re-authorization**。

每次 `tools/call` 必须在运行时重新执行授权检查，不得仅依据工具列表可见性判定调用合法。

Parity CI 必须检查以下一致性：

| 检查项 | 一致性要求 |
|---|---|
| `Schema<->Dispatch` | Schema 与 Dispatch 一致 |
| `Catalog<->Authz` | Catalog 与 Authz 一致 |
| `OutputSchema<->ActualReturn` | Output Schema 与实际返回值一致 |
| `InputParity` | 输入定义一致 |
| `PhaseParity` | Phase 限制一致 |
| `IdentityParity` | 身份要求一致 |
| `EffectParity` | 操作效果定义一致 |
| Unknown/Unauthorized Tool | 对未知或未授权工具采用 fail-closed defaults |

### 验收门禁

`RT-15`、`RT-16`、`RT-17`、`RT-18`、`RT-20`，以及 `NT-07`、`NT-08`。

---

# §4 红队验收门禁（`RT-01`–`RT-20`）

以下 20 项为独立验收门禁。每项均须以实际实现及可核验证据验证。

**当前所有门禁状态均为 `Pending`。**

| Gate | Requirement Summary | Primary Issues | Status |
|---|---|---|---|
| `RT-01` | D Fence + Storage Projection + 7 Ports in single UoW; no 2nd conn / nested tx / full rollback proof | `#2180`, `#2181`, `#2182` | Pending |
| `RT-02` | FTS writes gated by current D Authority; no local projection self-decision | `#2181`, `#2182` | Pending |
| `RT-03` | Concurrent Forget/Read/Index fails closed with zero split-brain | `#2181`, `#2182`, `#2185` | Pending |
| `RT-04` | Evidence structs reject `serde` deserialization & unchecked construction | `#2181` | Pending |
| `RT-05` | Four cursor/epoch domains isolated; cross-principal/tenant/scope replay rejected | `#2181`, `#2185` | Pending |
| `RT-06` | PermissionEpoch advance invalidates stale Evidence | `#2181`, `#2185` | Pending |
| `RT-07` | `IndexWatermark -> DerivedIndexWatermark` single auditable conversion preserving gaps/unknowns | `#2181` | Pending |
| `RT-08` | Multi-turn User/Assistant history ordering intact across Region Stage changes | `#2183`, `#2184` | Pending |
| `RT-09` | Host Thinking Read-Back isolated from historical Assistant text; digest invalidation sound | `#2183` | Pending |
| `RT-10` | `High-Cache` / `Balanced` / `Low-Cache` satisfy 5 semantic-equivalence invariants | `#2183`, `#2184` | Pending |
| `RT-11` | `High-Cache` tail rotation rotates whole `ConversationTurn`s preserving `ToolCall`/`ToolResult` | `#2183`, `#2184` | Pending |
| `RT-12` | T1 online Forget completes without waiting for `VACUUM` or global connection close | `#2182`, `#2184` | Pending |
| `RT-13` | T2 maintenance retries cleanly when blocked by long-running readers | `#2182` | Pending |
| `RT-14` | WAL / SHM / Journal / Backup purge state independently auditable | `#2182` | Pending |
| `RT-15` | BMCP rejects/ignores untrusted `params.principal_id`; uses `TransportContext` identity | `#2186` | Pending |
| `RT-16` | Unauthorized principal blocked from cross-tenant search/read (fail-closed) | `#2186` | Pending |
| `RT-17` | `Untrusted` Taint persists across Search, Read, Compression, Projection | `#2184`, `#2186` | Pending |
| `RT-18` | BMCP `Schema<->Dispatch<->Authz`, `OutputSchema<->Return`, and unknown-tool deny CI parity | `#2186` | Pending |
| `RT-19` | `memory-compiler` removes `rusqlite` & `default = ["sqlite"]` | `#2180` | Pending |
| `RT-20` | Full 14-crate (+ `brain-bench`) dependency graph & concurrent stress checks pass CI | `#2180`, `#2184`, `#2186` | Pending |

---

# §5 解冻后仍生效的硬约束

`ARCHITECTURE_REVIEW_FREEZE` 已标记为 `LIFTED`，但解冻仅意味着允许推进 `#2180`–`#2186` 的执行工作。

以下架构约束持续有效，不因解冻而失效。

## 5.1 单一权威与单一事务

1. D Fence/Cursor 的目标唯一持久化权威是 `memory-event-store-sqlite`；D 是唯一 Fence/Cursor 签发者的约束持续有效，但 S1、S2 两处生产本地铸造仍作为已登记债务存在，必须满足 §3.2 的全部删除条件后才能移除。
2. `StorageFenceProjection <= AuthorityFence` 必须持续成立。
3. Forget/Canonical/Index 写入必须共享同一个 `SqliteUnitOfWork` 和 `&mut ActiveWriteTx`。
4. 禁止第二连接、嵌套事务及独立提交。
5. 只读 Storage Fence Projection 不得成为独立决策权威。
6. `memory-runtime` 是 `VerifiedReadAuthority` 的唯一验证边界。

## 5.2 Evidence 与身份安全

1. Evidence 必须使用 private fields。
2. 禁止通过反序列化或 unchecked construction 伪造 Evidence。
3. 禁止通过 `From<u64>` 构造 Evidence。
4. 七个 Evidence 绑定维度必须全部验证。
5. 任何不匹配、过期或未知字段均必须 fail-closed。
6. BMCP Caller 身份必须来源于可信 `TransportContext`。
7. 客户端提供的 `principal_id` 和 namespace 不得建立或覆盖可信身份。

## 5.3 Forget 与数据清理

1. T1 必须先于 T2 独立完成在线抑制与失效。
2. T1 不得等待 `VACUUM`、WAL checkpoint `TRUNCATE` 或 global connection close。
3. T2 必须采用可重试、可审计的独立维护机制。
4. 明文 SQLite 最高只能声明 L3。
5. 未完成相关安全门禁前，生产检索必须使用 Lexical Fallback。
6. 不得以未验证的文件删除或索引清理结果宣称已经达到 L4。

## 5.4 上下文与缓存

1. Projection Stage 顺序固定为 `Stage0Full` → `Stage1Compressed` → `Stage2Pointer` → `Stage3Offloaded`。
2. Region 更新必须保持局部性，不得无故重置不相关 Regions。
3. `HostMessageAnchor` 不得作为 authoritative body。
4. `BodyAlias` 读取必须重新验证 D Fence 和 Permission Epoch。
5. Cache Policy 不得改变 Authorization、Forget Visibility、Canonical Data、Conversation Ordering 或 Trust/Taint。
6. `ToolCall`/`ToolResult` 不得在 Cache rotation 中被拆分。
7. 禁止静默丢弃受保护条目。
8. Forget/Epoch invalidation 必须先完成 10-step cleanup，再重新生成 `RegionDigest`。

## 5.5 时间语义与版本线性化

1. `Event Time`、`Recorded Time`、`Logical Commit Order` 不可互换。
2. Client timestamps 不得决定 Canonical Commit Order。
3. `FactRevision -> ClaimRevision` 保持 1:N。
4. CAS/Lease 必须在 `ActiveWriteTx` 内重新验证 `PermissionEpoch`、`ForgetFenceCursor` 和 `ExpectedAggregateRevision`。
5. 完整双时态查询仍属于 Phase 2。

## 5.6 BMCP Phase 边界与 Taint

1. Phase 1 BMCP 仅提供只读能力。
2. BMCP writes、publish、principal switching 和 admin operations 不得提前进入 Phase 1。
3. 所有 Verified Read 必须携带 Provenance、ContentTrust 和 Taint。
4. Taint 必须在 Search、Read、Compression、Summary、Projection、Caching 和 Agent hops 中持续传播。
5. `tools/list` 不得替代 `tools/call` 的运行时授权。
6. Tool Catalog、Dispatch、Schema 和 Authz 必须保持声明式一致。

## 5.7 校准与验收

1. 所有 `[待实测校准]` 参数必须经 `#2184` Calibration Suite 校准。
2. 安全门禁不得为 recall 或 cache hit rate 让步。
3. `benchmarks/brain-bench` 必须纳入 14-Crate Workspace 治理。
4. 不得绕过 `memory-runtime` 证明生产安全性。
5. `RT-01`–`RT-20` 必须分别取得可核验证据，不得将架构批准视为验收通过。

---

# §6 未验证声明（Verification Status）

## 6.1 当前验证状态

本文件记录的是 Owner 已批准的架构契约，而不是已经完成全部实现和验证的交付证明。

截至本契约形成时，以下验证均未被宣称通过：

- 零 repo integration tests 被宣称通过。
- 零 crash-recovery fault injections 被宣称通过。
- 零 SQLite artifact purges 被宣称通过。
- 零 KV-cache benchmarks 被宣称通过。

即：**迄今零集成测试、零崩溃恢复注入、零制品擦除、零缓存 benchmark 被宣称通过。**

## 6.2 不得推导的结论

不得从以下事实推导出尚不存在的验证结论：

1. Owner 已批准 `OD-01`–`OD-04`。
2. `ARCHITECTURE_REVIEW_FREEZE` 已解除。
3. 架构设计已收敛。
4. 依赖矩阵及 Ports 已被定义。
5. 验收门禁已经建立。
6. 运行时参数已经指定目标值。

上述事实均不构成实现正确性、事务原子性、物理擦除完整性、崩溃恢复能力或缓存性能的实测证明。

## 6.3 Verification Status 的维持规则

- 所有 `RT-01`–`RT-20` 初始状态均为 `Pending`。
- 每项门禁必须具有独立、可核验的实现与测试证据。
- 未执行的测试不得标记为 Passed。
- 未完成的物理擦除不得宣称达到相应保证等级。
- 未经过校准的参数必须继续标记为 `[待实测校准]`。
- 任何验证状态变更必须具有对应证据，不得仅根据 Owner 批准或架构解冻进行推定。

---

# 附录 A：阻塞性发现（Blocking Findings）

本附录记录 V3 对红队提出的 7 项阻塞性发现（`BR-01`–`BR-07`）的收敛处理。

以下内容依据 V3 冻结决策中的明确描述整理。原始独立红队发现报告不属于本文件的入库来源，不在此虚构未提供的原始诊断措辞。

## A.1 `BR-01` — Single SQLite Unit of Work / Split-Brain Authority

**问题范围：**

SQLite 写入协调及 D Fence 权威必须避免物理文件、连接、事务和逻辑权威之间的分裂。

**冻结约束：**

- 区分 `Same physical file`、`Same Connection`、`Same Transaction` 和 `Same logical authority`。
- 使用单一 `SqliteUnitOfWork`。
- 单一协调器开启 `BEGIN IMMEDIATE`，产生 `&mut ActiveWriteTx`。
- D Fence 更新、Storage Fence Projection 同步、Canonical mutation 和 Index invalidation 必须在同一事务中完成。
- 禁止第二连接、嵌套事务、独立提交。
- 禁止本地 Storage Fence projection 自行决定 D Authority。

**关联门禁：** `RT-01`、`RT-02`、`RT-03`。

## A.2 `BR-02` — Anti-Forgery Evidence

**问题范围：**

跨模块 Evidence 必须防止通过反序列化、unchecked construction 或不受约束的转换伪造可信授权状态。

**冻结约束：**

- `AuthorizationEvidence`、`ForgetFenceEvidence`、`CommitEvidence` 使用 private fields。
- 禁止 `#[derive(Deserialize)]`。
- 默认禁止 `Serialize`。
- 禁止 `new_unchecked()`。
- 禁止 `From<u64>`。
- 删除外部 `AuthorityProvider: Sealed` trait trap。
- `VerifiedReadAuthority::verify(...)` 必须验证全部七个绑定维度。

七个绑定维度：

1. `Principal`
2. `Tenant`
3. `Scope`
4. `Operation`
5. `PermissionEpoch`
6. `ForgetFence`
7. `CanonicalCommit`

任何不匹配、过期或未知字段必须 fail-closed。

**关联门禁：** `RT-04`、`RT-05`、`RT-06`。

### A.2.1 `BR-02b` — Watermark Convergence

**问题范围：**

持久化 Index Watermark 与经过验证的运行时 Derived Index Watermark 必须保持不同语义，不得通过默认值或隐式转换制造验证状态。

**冻结约束：**

- `memory-storage::IndexWatermark` 表示 persisted state。
- `memory-runtime::DerivedIndexWatermark` 表示 verified runtime state。
- 两者通过一个明确、可审计的纯转换函数关联。
- 不得伪造 `verified_generation`。
- 不得默认 `has_gap = false`。

Index `generation` 不得替代 `CanonicalCommitCursor`。

**关联门禁：** `RT-07`。

## A.3 `BR-03` — Two-Layer Prompt / Wire Contract

**问题范围：**

Brain Semantic Regions 与 Provider Wire Adapter 必须分层，避免语义结构、消息角色、Tool pairing 和缓存元数据在映射过程中丢失或混淆。

**冻结约束：**

- 固定十个 Brain Semantic Regions。
- Provider Wire Adapter 必须保留合法的 User/Assistant 角色交替。
- 保持完整 `ToolCall`/`ToolResult` pairing。
- Host State Read-Back 必须保持 turn-bound，并区分 `Visible`、`Redacted`、`Hidden`。
- CacheBreakpoint 必须作为结构化 metadata，而不是伪造的 chat message。
- 禁止静默截断受保护条目。

**关联门禁：** `RT-08`、`RT-09`、`RT-10`、`RT-11`。

## A.4 `BR-04` — Two-Stage Forget

**问题范围：**

在线 Forget 生效与 SQLite 物理清理必须分离，避免慢速维护操作阻塞在线安全保证。

**冻结约束：**

- T1 在线原子抑制和失效。
- T2 独立异步物理清理。
- T1 不等待 `VACUUM`、WAL checkpoint `TRUNCATE` 或 global connection close。
- T2 采用 durable worker。
- 长 reader 阻塞必须触发 retry/alert。
- T2 不得回滚 T1。
- 明文 SQLite 不得声明 L4。

**关联门禁：** `RT-12`、`RT-13`、`RT-14`。

## A.5 `BR-05` — Zero-Trust Caller Authentication

**问题范围：**

BMCP 调用方身份必须来自可信传输上下文，而不是客户端可控的 JSON-RPC 参数。

**冻结约束：**

- `CallerAuthenticator` 从可信 `TransportContext` 派生 `AuthenticatedCaller`。
- `AuthenticatedCaller` 使用 private fields。
- 可信身份来源为 HTTP、mTLS 或 controlled stdio process identity。
- `params.principal_id` 和 client namespace fields 均为不可信输入。
- 不得由客户端输入建立或覆盖可信身份。

**关联门禁：** `RT-15`、`RT-16`。

### A.5.1 `BR-05b` — Verified Read Does Not Establish Content Trust

**问题范围：**

授权读取成功不代表内容本身可信。Provenance、ContentTrust 和 Taint 必须持续保留。

**冻结约束：**

`memory.search_candidates` 和 `memory.read_verified` 必须附带：

- `ProvenanceRecord`
- `ContentTrust`
- `TaintSet`

Taint 包含：

- `untrusted_source`
- `derived_from_untrusted`

Taint 必须不可逆地传播经过：

- Search
- Read
- Compression
- Summary
- Projection
- Caching
- Agent hops

**关联门禁：** `RT-17`。

## A.6 `BR-06` — 原始诊断内容待原文核验

V3 来源明确记录独立红队提出了 `BR-01`–`BR-07` 共七项 Blocking Findings，并记录最终收敛已采用全部七项。

但本次提供的 V3 来源正文没有独立列出 `BR-06` 的原始诊断标题、问题描述及对应冻结条款。

因此：

- 保留 `BR-06` 编号。
- 不虚构原始发现内容。
- 不将其他 BR 的内容重新分配给 `BR-06`。
- `BR-06` 的独立原文及具体映射须以原始红队报告核验。

**状态：`NOT-IN-REPO`——原始诊断文本待核验，仓库内不存在该原文。**

## A.7 `BR-07` — Seven Orthogonal Capability Ports

**问题范围：**

`memory-event-store` 的职责必须拆分为七个正交能力 Ports，避免宽泛接口将不同权威和决策职责混合。

**冻结约束：**

以下七个 Ports 必须独立存在：

1. `EventAcceptancePort`
2. `DAuthorityPort`
3. `CanonicalCommitPort`
4. `CompileOutboxPort`
5. `AdmissionLedgerPort`
6. `PublicationDecisionPort`
7. `GidDecisionPort`

`memory-event-store-sqlite` 是这七个 Ports 的唯一物理适配器。

其中包括：

- `AuthoritativeForgetFence`
- 迁移后的 `AdmissionStore` tables

`memory-event-store-sqlite` 对 `memory-storage-sqlite` 的依赖严格用于共享 `SqliteUnitOfWork` handle。

**关联门禁：** `RT-01`、`RT-20`。

---

# 附录 B：非阻塞收紧项（Non-Blocking Tightenings）

本附录记录 V3 明确采纳的 `NT-01`–`NT-10` 收紧要求。

## B.1 `NT-01` — Cursor/Epoch Domain Non-Interchangeability

以下 cursor/epoch domains 必须严格不可互换、不可比较：

- `PermissionEpoch`
- `ForgetFenceCursor`
- `CanonicalCommitCursor`
- `LifecycleEventCursor`

不得使用 max/default/alias 合成不同 domain。

Index `generation` 不得替代 `CanonicalCommitCursor`。

**关联 Issue：** `#2180`、`#2181`、`#2185`。

**关联门禁：** `RT-05`、`RT-07`。

## B.2 `NT-02` — Projection Stage Inversion Correction

Canonical Stage 顺序固定为：

`Stage0Full` → `Stage1Compressed` → `Stage2Pointer` → `Stage3Offloaded`。

要求：

- 修复 enum docs。
- 修复 `promote()`。
- 修复 `demote()`。
- 修复 `classify()`。
- 保持 Region-granular state。
- 修复 `RegionDigest`。
- 修复 tests。
- 提供明确的 legacy serde decode mapping。

Legacy mapping：

| Legacy Value | New Value |
|---|---|
| `old S0` | `Stage0Full` |
| `old S1` | `Stage1Compressed` |
| `old S2` | `Stage2Pointer` |
| `old S3` | `Stage3Offloaded` |

> **更正（2026-12-03）**：早期版本此处为反向映射（`old S0 -> Stage3Offloaded`），与历史枚举
> `S0 = Full content` 相反。已按历史语义更正；理由、数据审计范围与未覆盖项见 §3.4 的更正说明。

`new_entity_or_symbol_jump` 只能升级受影响的 Region，不得全局重置其他 Regions。

**关联 Issue：** `#2183`。

## B.3 `NT-03` — CacheBreakpoint Structural Metadata

`CacheBreakpoint` 必须作为结构化 metadata 存在。

必须包含：

- `provider`
- `model`
- `prefix_digest`
- `schema_digest`
- `cache_policy`

不得将 `CacheBreakpoint` 输出为伪造的 chat message。

Provider cache thresholds 必须位于 Adapter Capability tables，而不是全局常量。

具体阈值为 `[待实测校准]`。

**关联 Issue：** `#2183`、`#2184`。

## B.4 `NT-04` — Minimal ThinkingView Extension

保留：

- `RecoverableRef`
- `ThinkingWindow`
- `RetentionPolicy`

增加：

- `ViewId`
- `ViewRef`
- `ViewLifecycle (Active/Expired/Archived)`
- `ReferenceResolvable`
- `BodyRecoverable`
- `BodyAuthoritative`
- `BodyForgotten`

`HostMessageAnchor` 仅用于 locator/audit，不能成为 authoritative body。

`BodyAlias` 是 authoritative recovery path，读取时必须重新验证 D Fence 和 Permission Epoch。

`ThinkingWindow.k` 必须与 `RetentionPolicy` 的 storage TTL 分离。

**关联 Issue：** `#2182`、`#2183`、`#2184`。

## B.5 `NT-05` — Bounded Lexical Fallback

Lexical Fallback 必须限制：

- max scan bytes
- max versions
- max tokens
- max candidates
- timeout

所有具体限制为 `[待实测校准]`。

必须实施：

- Scope filtering。
- Lifecycle filtering。
- D Fence filtering。
- Epoch filtering。
- Deterministic ordering。
- Deterministic tie-breaker。
- 返回结果前重新验证 authority snapshot。

如果扫描过程中 Epoch/Fence 发生变化，必须 abort/fail-closed。

**关联 Issue：** `#2181`、`#2182`。

## B.6 `NT-06` — Single SQLite Write Coordinator

必须采用统一的 SQLite 写事务协调机制：

- 一个 coordinator 创建 `SqliteUnitOfWork`。
- 开启单一 `BEGIN IMMEDIATE`。
- 生成 `&mut ActiveWriteTx`。
- 所有相关 adapters 在同一事务中完成写操作。

禁止：

- Nested transactions。
- Implicit second connections。
- Independent commits。

必须纳入治理的参数及验证项目：

- Lock timeout。
- Busy retry limits。
- WAL init。
- Migration write locks。
- Full-table rollback verification。

具体参数为 `[待实测校准]`。

**关联 Issue：** `#2180`、`#2181`、`#2182`。

## B.7 `NT-07` — Single-Source Tool Catalog

使用单一 `tool_catalog.rs`。

`ToolDescriptor` 必须包含：

- `ToolIdentity`
- `InputSchema`
- `OutputSchema`
- `RequiredCapability`
- `RequiredPrincipalClass`
- `RequiredScope`
- `AllowedPhase`
- `ExecutionHandler`
- `OutputTaintPolicy`

该 Catalog 统一生成：

- `tools/list`
- `tools/call` dispatch
- Authz rules

`tools/list` visibility 不得替代 `tools/call` runtime re-authorization。

**关联 Issue：** `#2186`。

## B.8 `NT-08` — Declarative Tool Parity CI

Parity CI 必须检查：

1. `Schema<->Dispatch`
2. `Catalog<->Authz`
3. `OutputSchema<->ActualReturn`
4. `InputParity`
5. `PhaseParity`
6. `IdentityParity`
7. `EffectParity`
8. Unknown/Unauthorized Tool 的 fail-closed defaults

未知工具及未经授权的工具不得因默认行为而获得执行权限。

**关联 Issue：** `#2186`。

## B.9 `NT-09` — Cache Policy Semantic Equivalence

以下 Cache Policies 必须满足五项语义等价：

- `High-Cache`
- `Balanced`
- `Low-Cache`

五项不变量：

1. Authorization。
2. Forget Visibility。
3. Canonical Data。
4. Conversation Ordering。
5. Trust/Taint。

`High-Cache` tail rotation 只能以完整 `ConversationTurn` 为单位，不得拆分 `ToolCall`/`ToolResult`。

Provider cache thresholds 必须位于 Adapter Capability tables，具体数值为 `[待实测校准]`。

**关联 Issue：** `#2183`、`#2184`。

## B.10 `NT-10` — Mandatory Concurrent Stress Calibration

`benchmarks/brain-bench` 必须纳入以下并发及压力场景：

1. Concurrent Forget+Read/Index。
2. Multi-tenant scan。
3. Oversized scope。
4. Long-reader WAL growth。
5. T1/T2 latency。
6. Crash recovery。
7. Idempotent retry。

上述场景是 Calibration Suite 的强制输入。

`brain-bench` 只能作为测试/基准测试 workspace member，不得绕过 `memory-runtime` 来证明生产安全性。

**关联 Issue：** `#2180`、`#2184`。

---

# 附录 C：向量索引补充治理（`#2206` `SqliteVectorIndex`）

## C.1 来源与验证基线

本附录记录 `#2206` 对 V3 架构契约的补充治理要求。

来源：

- 文件：`crates/memory-storage-sqlite/src/vector_index.rs`
- 验证基线：`origin/main @ 44b05c15dc`

该补充将 `SqliteVectorIndex` 纳入 `#2180`、`#2181`、`#2182` 已冻结的单一权威、事务协调及 Forget 生命周期约束。

## C.2 当前能力边界

`SqliteVectorIndex` 将调用方提供的 `embedding_json` 存储于 SQLite 以下表：

- `vector_documents`
- `vector_watermarks`
- `vector_forget_fences`

当前使用 brute-force cosine similarity。

必须明确：

1. 它不是 external ANN/vector database。
2. 它不是 local embedding model。
3. embedding 由调用方提供。
4. 不得将当前能力描述为外部向量数据库或本地 embedding runtime。

依据 `R13`，以下能力仍保留在 Phase 2：

- External vector DB。
- ANN。
- Embedding runtime。

## C.3 单一 D Authority 约束

`SqliteVectorIndex` 必须（MUST）遵循与 `fts5.rs` 完全相同的 single-authority discipline。

必须消除：

1. 独立 `vector_forget_fences` 所造成的 authority divergence。
2. 自行启动事务的写入路径。
3. 与统一 `SqliteUnitOfWork` 不一致的 Forget/Index 写入流程。

不得将 `vector_forget_fences` 作为独立 D Fence 权威。

Vector Index 的 Forget 决策必须由统一 D Authority 提供，不得根据自身本地 Fence 状态建立另一套权威判断。

## C.4 事务与 Port 绑定

所有 Vector Index 写入及 Forget 操作必须绑定：

- Shared `SqliteUnitOfWork`。
- `DAuthorityPort`。
- 同一活动写事务 `&mut ActiveWriteTx`。

必须保持：

`StorageFenceProjection <= AuthorityFence`

不得在 Vector Index 内部自行开启以下事务：

`self.connection.transaction_with_behavior(...)`

Vector Index 不得绕过统一写事务协调器，也不得通过独立连接或独立提交形成第二套写入路径。

## C.5 与现有验收门禁的关系

`#2206` 补充治理属于既有 V3 架构约束的扩展，不改变 `RT-01`–`RT-20` 的原始 Requirement Summary、Primary Issues 或 Status。

特别是：

- `RT-01`：统一 UoW、7 Ports、单事务及无第二连接约束。
- `RT-02`：写入必须由当前 D Authority 控制。
- `RT-03`：并发 Forget/Read/Index 必须 fail-closed，消除 split-brain。
- `RT-14`：物理清理状态必须独立可审计。
- `RT-20`：完整 Workspace 依赖图及并发压力测试必须纳入 CI。

`#2206` 不构成新增的已通过验收项。

`SqliteVectorIndex` 的具体实现仍必须通过相应门禁的实际验证，方可声明符合本架构契约。

---

# 附录 D：依赖矩阵对账

## D.1 权威判定与当前实测基线

`#2180` V3 依赖矩阵是本仓库生产依赖边集合的唯一规范权威。依据：Owner 批准的冻结决策三。

本附录区分三个不同事实：

1. V3 冻结决策规定的目标依赖。
2. `scripts/ci/crate_layers.json` 登记的 normal、optional、dev 边。
3. 指定 commit 中各 crate 的 `Cargo.toml` 实际声明。

三者不得相互替代。尤其是：

- dev-dependency 不等于生产依赖。
- 规则 exception 不等于 Cargo 依赖已经实现。
- baseline 未登记不等于代码不存在依赖。
- 历史 baseline 不等于当前 baseline。

当前可复现 `release/2026-12-09` 审查实测基准：

`e79da3c732b4161564c0b482b62dc3da96e72ef7`

历史 `origin/main` 对照基准：`40afc35eb83761aa0f64dac893198bb064542a49`（保留作历史对照，不再标为当前审查基准）。

指定 commit（`e79da3c732b4161564c0b482b62dc3da96e72ef7`）的 `scripts/ci/crate_layers.json` 只读实测（复现命令：`git show e79da3c732b4161564c0b482b62dc3da96e72ef7:scripts/ci/crate_layers.json`，读取 `rules_version` 与 `baseline.declared_normal_edges` / `declared_optional_edges` / `dev_edges` / `known_violations`）：

| 项目 | 数量 |
|---|---:|
| `rules_version` | 4 |
| `declared_normal_edges` | 38 |
| `declared_optional_edges` | 0 |
| `dev_edges` | 19 |
| `known_violations` | 0 |

历史对账基线 `origin/main @ c70edbf8e6`（2026-12-02）仍作为历史证据保留，不得再作为当前状态引用。

本次仅修正文档对当前状态的描述，不修改任何 crate、Cargo manifest、layering rule 或 baseline。

## D.2 处置词汇

| 处置 | 含义 |
|---|---|
| `保留 V3` | V3 依赖要求仍然有效，当前代码尚未实现生产依赖，或仅存在开发依赖 |
| `废弃 legacy` | 旧规则或旧依赖许可已经不应继续适用；不得据此引入 V3 未允许的依赖 |
| `SUPERSEDED` | 原附录的待执行、待登记或冲突描述已经被后续实现或当前事实取代；不表示删除 V3 规范要求 |

每条边必须同时记录 baseline 状态和 Cargo 声明状态。不能仅凭其中一项宣布生产依赖已经实现。

## D.3 A 组：规则级冲突（1 条）

| 边 | 原 legacy 判定 | V3 判定 | 当前事实 | 裁决 |
|---|---|---|---|---|
| `agent-integration -> memory-runtime` | `DEP-UP-04` 禁止 | 冻结决策三要求 | `rules_version: 4` 已为该边设置唯一 exception；当前 Cargo 未声明该生产依赖 | `SUPERSEDED`（仅规则冲突已解决） |

规则收窄已经落地：

- `crate_layers.json` 的 `DEP-UP-04` 存在且仅存在一个 exception。
- exception 精确指向 `agent-integration -> memory-runtime`。
- exception 的理由明确引用 V3 `#2180` 冻结决策三。
- 其他 L3 -> L4 组合继续受 `DEP-UP-04` 约束。

重要区别：

**规则例外已经落地，不代表 `agent-integration` 已经在 Cargo 中声明 `memory-runtime` 生产依赖。**

因此：

1. 保留冻结决策三对该依赖的规范要求。
2. 保留现有 `DEP-UP-04` exception。
3. 不再将规则收窄写成待执行工作。
4. 不得将该边描述为已经实现。
5. 不修改 `crate_layers.json`。

## D.4 B 组：V3 要求、当前实现状态需要重新对账（12 条）

下表记录指定 commit 的实际情况。

| # | 边 | baseline | Cargo 声明 | 裁决 |
|---|---|---|---|---|
| 1 | `bmcp-server -> memory-authorization` | dev | dev-dependency | 保留 V3 |
| 2 | `bmcp-server -> memory-domain` | normal | normal dependency | SUPERSEDED |
| 3 | `bmcp-server -> memory-event-store` | 未登记 | 未声明 | 保留 V3 |
| 4 | `bmcp-server -> memory-event-store-sqlite` | 未登记 | 未声明 | 保留 V3 |
| 5 | `bmcp-server -> memory-runtime` | dev | dev-dependency | 保留 V3 |
| 6 | `bmcp-server -> memory-storage` | dev | dev-dependency | 保留 V3 |
| 7 | `bmcp-server -> memory-storage-sqlite` | normal | normal dependency | SUPERSEDED |
| 8 | `bmcp-server -> memory-store` | normal | normal dependency | SUPERSEDED |
| 9 | `memory-compiler -> memory-authorization` | 未登记 | 未声明 | 保留 V3 |
| 10 | `memory-compiler -> memory-store` | normal | normal dependency | SUPERSEDED |
| 11 | `memory-event-store-sqlite -> memory-storage-sqlite` | normal | normal dependency | SUPERSEDED |
| 12 | `memory-runtime -> memory-store` | normal | normal dependency | SUPERSEDED |

裁决说明：

- `保留 V3`：目标生产依赖尚未实现，或者目前只有 dev-dependency。
- `SUPERSEDED`：原来的待登记状态已经被当前 normal dependency 取代。
- 不得将 dev-dependency 提升解释为已完成生产依赖。
- 不得为了清除历史差异而提前修改 baseline。

其中：

`memory-event-store-sqlite -> memory-storage-sqlite` 必须继续限定为共享 `SqliteUnitOfWork` handle 所需的依赖，不构成对任意 Storage 职责的授权。

补充：

`memory-compiler -> memory-event-store` 已同时登记在 `declared_normal_edges` 和 `dev_edges`，未登记在 `declared_optional_edges`（该 baseline 的 `declared_optional_edges` 为空）。`crates/memory-compiler/Cargo.toml` 同时在 `[dependencies]` 中声明该普通依赖，并在 `[dev-dependencies]` 中再次声明该依赖、启用 `testing` feature。因此，该边并非尚未登记，也不是 optional-only：普通依赖已存在，开发依赖声明用于启用测试面；本附录不需要对该边作 baseline 登记变更。

## D.5 C 组：legacy 接受、V3 未列的历史冲突（3 条）

| 边 | 原附录描述 | 当前 commit 实测 | 裁决 |
|---|---|---|---|
| `agent-integration -> memory-context` | V3 未明确列出 | normal baseline，Cargo normal dependency | SUPERSEDED |
| `memory-compiler -> memory-storage` | legacy normal edge | baseline 未登记，Cargo 未声明 | SUPERSEDED |
| `memory-runtime -> memory-storage` | legacy normal edge | baseline 未登记，Cargo 未声明 | SUPERSEDED |

### D.5.1 `agent-integration -> memory-context`

冻结决策三允许使用来自 `memory-context` 的已验证上下文边界。

当前已经存在正常依赖。

本附录不再将该边列为待 Owner 裁决的冲突。

该依赖不允许绕过 `memory-runtime` 的权威边界，也不允许直接访问 SQLite。

### D.5.2 `memory-compiler -> memory-storage`

当前 commit 中不存在该依赖。

冻结决策三第 197 行的 Compiler 依赖清单不包括 `memory-storage`。

不得恢复该依赖，也不得将旧附录中的历史登记描述为当前事实。

### D.5.3 `memory-runtime -> memory-storage`

该迁移已经通过以下 commit 落地：

`9f3f3e8ae7`

提交标题：

`refactor(memory-runtime): depend on memory-store instead of memory-storage (#2621) (#2643)`

当前 commit 中：

- `memory-runtime -> memory-store` 为 normal。
- `memory-runtime -> memory-storage` 不再登记。
- `memory-runtime/Cargo.toml` 不再声明 `memory-storage`。

因此原来的 legacy 盲区已经消失，不再需要等待 Owner 裁决。

### D.5.4 非冲突项：`memory-compiler -> memory-event-store-sqlite`

该边不计入 16 条冲突。

冻结决策三明确要求移除该依赖，现有 `DEP-ADAPTER-02` ratchet 继续保留。

不得：

- 删除该 ratchet；
- 将该依赖重新登记为正常生产依赖；
- 将开发测试所需的其他依赖解释为该边的生产许可。

## D.6 基线与镜像差异

当前可复现实测基线：

`release/2026-12-09 @ e79da3c732b4161564c0b482b62dc3da96e72ef7`（历史对照：`origin/main @ 40afc35eb83761aa0f64dac893198bb064542a49`）

实测为（`rules_version=4`，`known_violations=0`）：

- 38 normal
- 0 optional
- 19 dev

本附录不修改上述数字，也不修改 `crate_layers.json`。

中文与英文冻结矩阵的历史层标注差异仍应以冻结决策三的完整依赖清单为权威，不得通过本附录单方面改写矩阵层级。

本次修改仅收敛附录 D 的历史描述与当前事实，不改变冻结决策三的依赖规范。

## D.7 `check_crate_dag.py`（PR #2303，已关闭）：不落地

- 来源：`origin/feat/m20-crate-dag-check @ 3b01660fa7`，`scripts/check_crate_dag.py`，1527 行。
- 实测（`origin/main @ c70edbf8e6`）：`actual=32 expected=32 unexpected=4 missing=13 layer_violations=0`，exit 1。13 条 `MISSING_EDGE` 即 A 组 1 条 + B 组 12 条；4 条 `UNEXPECTED_EDGE` 即 C 组 3 条冲突 + optional 的 `memory-compiler -> memory-event-store-sqlite`。
- 决策：**不落地**。理由：该脚本以第二套实现重新遍历 `cargo metadata` 并硬编码 V3 矩阵，没有 ratchet / baseline 概念；即使改成 print-only、exit 0，它给出的仍是"V3 是否已实现"的判定，与 `check_crate_layering.py` 的 B 组登记职责重复，会在每个 PR 上产生一份长期为红的噪声报告。本附录已完整记录其分析结论；需要该实现时从上述分支取回，不与 `check_crate_layering.py` 并行成为门禁。

<!-- BEGIN #3116-V3-CLAUSE-DISPOSITION-LEDGER-ZH -->
## #3116 双语对齐与条款处置台账（`V3-CL-01` .. `V3-CL-13`）

### 双语权威与 Fail-Closed 冲突仲裁规则
- **唯一规范源（Normative SSOT）**：[`architecture-freeze-v3-contract.en.md`](./architecture-freeze-v3-contract.en.md)（`canonical_status: Canonical`、`normative_status: Normative`、`decision_status: Under-Review`、`modification_status: Pending-Reapproval`、`approval_applicability: Not-Applicable-To-Current-Version`、`usage_status: Active`）。
- **中文对照本（Informative Mirror）**：本文件 `architecture-freeze-v3-contract.md`（`canonical_status: Non-Canonical`、`normative_status: Informative`、`decision_status: Under-Review`、`modification_status: Pending-Reapproval`、`approval_applicability: Not-Applicable-To-Current-Version`、`usage_status: Active`）。
- **Fail-Closed 仲裁规则**：在 `origin/release/2026-12-20`（`cd84910d7818f7a6f4a1b071615864a873e807ad`）上实测修订前基线为 `.md` **1,792 行**（1,200 非空行、592 空行）vs `.en.md` **1,146 行**（771 非空行、375 空行），精确结构差异为 **+646 行**（**+429** 非空行 + **+217** 空行），且 `OD-*`/`BR-*`/`NT-*`/`RT-*`/`V3-CL-*` ID 差异为 **0**。任何翻译歧义或未覆盖条款一律必须（MUST）以 `.en.md` Normative SSOT 为准，不得（MUST NOT）将 `.en.md` 降级为 `Informative`；未进入 `.en.md` 的旧中文草稿措辞统一标记为 `RETIRE_AS_SUPERSEDED`。
- **本次修订（`#3116`）已关闭的对等性缺口**：(1) 修正 `.en.md` `§6` 与 frontmatter `verification_status: "Verified"` 的矛盾（文档/元数据核验已于 `2026-12-09` 完成，运行时测试与 `RT-01`–`RT-20` 门禁仍为 `Pending`）；(2) 在 `.en.md` `§5` 补齐精确标识符 `ARCHITECTURE_REVIEW_FREEZE`（`LIFTED`）；(3) 在 `.en.md` `§3 #2181`（`BR-02b`）与附录 A `BR-02b` 补齐 `verified_generation`；(4) 在 `.en.md` `§3 #2186`（`NT-07/NT-08`）与附录 B `NT-08` 补齐 `InputParity`、`PhaseParity`、`IdentityParity`、`EffectParity`。

### 1-to-1 条款处置台账

| 条款 ID | 主题 | EN 行号区间 | ZH 行号区间 | 差异（总行 / 非空行） | 处置标签 | 仲裁说明 |
| --- | --- | --- | --- | --- | --- | --- |
| `V3-CL-01` | Sources & Approval Provenance | `1–61` (61L) | `1–58` (58L) | `-3L` / `-5 nb` | `INFORMATIVE_ONLY` | 来源与审批背景仅作参考；权威状态以 `document_metadata` 为准。 |
| `V3-CL-02` | Scope, Authority & Phase 1/2 Applicability | `62–91` (30L) | `59–98` (40L) | `+10L` / `+7 nb` | `PROMOTE_TO_EN_SSOT` | 强制 Phase 1/2 适用边界；中文 `§1.4` 展开表述为 `INFORMATIVE_ONLY`。 |
| `V3-CL-03` | Owner Sign-Off Decisions `OD-01..OD-04` | `92–147` (56L) | `99–153` (55L) | `-1L` / `0 nb` | `PROMOTE_TO_EN_SSOT` | `OD-01..OD-04` 非空行精确对等（各 `33 nb`）。 |
| `V3-CL-04` | `#2180` Workspace DAG & Single `SqliteUnitOfWork` | `148–219` (72L) | `154–230` (77L) | `+5L` / `+3 nb` | `PROMOTE_TO_EN_SSOT` | 绑定 `.en.md` `§3 #2180`；中文 `验收门禁` 汇总为 `INFORMATIVE_ONLY`。 |
| `V3-CL-05` | `#2181` D Fence Authority & `BR-02`/`BR-02b` + Known Debt | `220–382` (163L) | `231–393` (163L) | `0L` / `+2 nb` | `PROMOTE_TO_EN_SSOT` | 已将 `verified_generation` 晋升至 `.en.md` `BR-02b`；已知债务 1-to-1 对齐。 |
| `V3-CL-06` | `#2182` Two-Stage Forget (`T1/T2`), `L1-L4` & Lexical Fallback | `383–456` (74L) | `394–504` (111L) | `+37L` / `+20 nb` | `PROMOTE_TO_EN_SSOT` | 中文详尽步骤排版（`+17` 空行、`+20 nb`）为 `INFORMATIVE_ONLY`。 |
| `V3-CL-07` | `#2183` Projection Stages, `ThinkingView` & Two-Layer Prompt/Wire | `457–565` (109L) | `505–673` (169L) | `+60L` / `+40 nb` | `PROMOTE_TO_EN_SSOT` | 中文子表与展开列表（`+20` 空行、`+40 nb`）为 `INFORMATIVE_ONLY`。 |
| `V3-CL-08` | `#2184` Calibration Suite & `[pending empirical calibration]` | `566–610` (45L) | `674–723` (50L) | `+5L` / `+3 nb` | `PROMOTE_TO_EN_SSOT` | `[pending empirical calibration]` 标记以 `.en.md` `§3 #2184` 为准。 |
| `V3-CL-09` | `#2185` Temporal Semantics, `FactRevision -> ClaimRevision` & CAS/Lease | `611–648` (38L) | `724–787` (64L) | `+26L` / `+15 nb` | `PROMOTE_TO_EN_SSOT` | 中文展开措辞（`+11` 空行、`+15 nb`）为 `INFORMATIVE_ONLY`。 |
| `V3-CL-10` | `#2186` BMCP Phase 1 Read-Only, `BR-05`/`BR-05b` & `NT-07`/`NT-08` | `649–747` (99L) | `788–913` (126L) | `+27L` / `+20 nb` | `PROMOTE_TO_EN_SSOT` | 已将 `InputParity`/`PhaseParity`/`IdentityParity`/`EffectParity` 晋升至 `.en.md` `NT-08`。 |
| `V3-CL-11` | `RT-01..RT-20`, Post-Unfreeze Hard Constraints & Verification Status | `748–808` (61L) | `914–1055` (142L) | `+81L` / `+57 nb` | `PROMOTE_TO_EN_SSOT` | 已将 `ARCHITECTURE_REVIEW_FREEZE` 晋升至 `.en.md` `§5` 并修正 `§6` 元数据矛盾。 |
| `V3-CL-12` | Appendices A/B/C (`BR-01..07`, `NT-01..10`, `#2206`) | `809–932` (124L) | `1056–1578` (523L) | `+399L` / `+267 nb` | `PROMOTE_TO_EN_SSOT` | 占总差异 `61.8%`：对相同 ID（`BR-01..07`、`NT-01..10`、`#2206`）的中文扩写为 `INFORMATIVE_ONLY`；`verified_generation` 与 4 项 `NT-08` 标识符已晋升至 `.en.md`。 |
| `V3-CL-13` | Appendix D Dependency Matrix Reconciliation & Retired `check_crate_dag.py` | `933–1146` (214L) | `1579–1792` (214L) | `0L` / `0 nb` | `INFORMATIVE_ONLY` / `RETIRE_AS_SUPERSEDED` | 行数与非空行数精确对等（各 `214L`、`143 nb`）；未进入 `.en.md` 的旧草稿措辞统一按 `RETIRE_AS_SUPERSEDED` 退役。 |
| **合计** | **全部 13 项条款（修订前基线）** | **`1–1146` (1,146L)** | **`1–1792` (1,792L)** | **`+646L` / `+429 nb`（`+217` 空行）** | **100% 已核销** | **646 行差异 100% 归档；规范 ID 零缺失。** |
<!-- END #3116-V3-CLAUSE-DISPOSITION-LEDGER-ZH -->
