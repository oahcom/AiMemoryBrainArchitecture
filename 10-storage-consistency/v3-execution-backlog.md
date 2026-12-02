---
document_metadata:
  steward: "user-authorized operator (delegated by account owner)"
  domain: consistency-recovery
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Pending Owner review"
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "research_reports/ARCH_FREEZE_2180_2186_V3.md"
        - "OWNER_RULING_20261201.md"
        - "OWNER_SESSION_RULING_20261202_B.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Plan only. Repository state facts were measured at origin/main 97f68978b7 in this session; no RT gate is claimed passed and no implementation or conformance evidence is claimed."
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: "M20 V3 execution backlog: RT-01..RT-20 dependency DAG, work items, acceptance commands, milestones and calibration placeholders"
    canonical_scope_id: null
    canonical_scope_keywords:
      - m20-v3
      - execution-backlog
      - rt-gates
      - dependency-dag
      - calibration-placeholders
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# M20-V3-BACKLOG：V3 冻结契约的可施工执行清单

Status: CANDIDATE

**基线**：`origin/main @ 97f68978b7`（本文件落盘时的实测头）。**环境**：Windows PowerShell，禁用 WSL / `bash.exe`。**性质**：规划文档。本文件**不包含可粘贴的 Rust 实现**，只包含符号名、契约判据、验收命令；**不宣称任何 `RT` 已通过**。

**权威输入**：`research_reports/ARCH_FREEZE_2180_2186_V3.md`（`OD-01..04`、`BR-01..07`、`NT-01..10`、`RT-01..RT-20`）、`OWNER_RULING_20261201.md`、`OWNER_SESSION_RULING_20261202_B.md`（含 18:10 修订）。

---

## 0. 执行规则与裁决边界 / Execution rules

### 0.1 冻结原则

1. 不重新讨论 `OD-01..OD-04`，不改变 `#2180..#2186` 的职责边界。
2. 不以本地投影替代 D Authority；不合并/比较/取最大值/默认合成四类 cursor/epoch。
3. 不以外置索引、向量库或缓存绕过单一物理 `brain.sqlite` 与 `SqliteUnitOfWork`。
4. FTS5 在 `SC-04..18` 与 `TAB-G1..G5` 全部清零前保持**非生产默认**：只允许离线影子评估，不得返回结果、不得参与准入。
5. 所有数值型参数保持 `[待实测校准]`，不得写成"已测量默认值"。
6. 现有集成测试文件的存在**不构成**任何 `RT` 已通过的证据。

### 0.2 状态定义

| 状态 | 含义 |
|---|---|
| `Pending` | 尚无经审查的实现 |
| `可运行验证` | 代码、测试入口与夹具齐备，验收命令可执行 |
| `Blocked` | 明确前置工作项未完成 |
| `NOT_AVAILABLE` | 缺少证明所需基础设施或证据 |

本清单不预先赋予任何 `RT` `Passed`。

### 0.3 单步变更约束

1. 一个工作项 = 一个独立可评审 PR；不把多个 `RT` 混进一个无法独立回滚的 PR。
2. 单步 diff 上限按新增/修改/删除行的绝对值合计；超限必须拆分，不得用生成文件或压缩格式规避。
3. 统一回滚：**revert 单个 PR + 保留前一工作项产物**。
4. 不改 `crates/`、`.github/`、`scripts/`、`baseline`（本文件所在车道为纯文档车道）。

---

## 1. 依赖 DAG 与施工波次 / Dependency DAG

### 1.1 波次图

```text
W0  基础隔离        RT-19 · RT-20a(依赖矩阵基线)        无前置
W1  领域与证据权威   RT-05 · RT-04 · RT-06               W0
W2  事务与索引安全   RT-01 · RT-02 · RT-03 · RT-07       W1
W3  Forget 与上下文  RT-08 · RT-12 · RT-13 · RT-14       W1,W2
W4  缓存与 BMCP     RT-09 · RT-10 · RT-11 · RT-15 · RT-16 · RT-17 · RT-18   W2,W3
W5  系统级验收      RT-20b(压力/DAG/崩溃恢复)           W1..W4 全部可运行验证
```

`RT-20` 拆成两个不同性质的工作：依赖矩阵治理（W0 即可开工）与系统级压力验收（W5）。把两者混作一项，会让"依赖图可机检"被压力测试的缺失长期拖住。

### 1.2 波次分配

| 波次 | RT | 主要交付 |
|---|---|---|
| W0 | `RT-19`、`RT-20a` | compiler 去 SQLite 化；14 crate 依赖矩阵基线 |
| W1 | `RT-05`、`RT-04`、`RT-06` | 领域类型独占；证据封装；Epoch 前推失效 |
| W2 | `RT-01`、`RT-02`、`RT-03`、`RT-07` | 单 UoW 七 Port；FTS 受 D 权威；并发失败关闭；水位单一转换 |
| W3 | `RT-08`、`RT-12`、`RT-13`、`RT-14` | Region 四阶段；T1/T2 分离；物理清除审计 |
| W4 | `RT-09`、`RT-10`、`RT-11`、`RT-15`、`RT-16`、`RT-17`、`RT-18` | ThinkingView；CachePolicy；BMCP 身份/授权/Taint/parity |
| W5 | `RT-20b` | 全 14 crate + `brain-bench` 依赖与并发压力验收 |

### 1.3 关键阻塞边

| 前置 | 后续 | 理由 |
|---|---|---|
| `RT-19` | `RT-20b` | compiler 必须先脱离冻结 DAG 中不存在的 SQLite 依赖 |
| `RT-05` | `RT-04` | 证据字段的领域类型归属先定，才能封装 |
| `RT-05` | `RT-01` | 事务内 Fence 必须使用唯一领域类型 |
| `RT-05` | `RT-07` | 消除重复定义是水位转换的前提 |
| `RT-04` | `RT-01` | 无受检证据构造，单事务内的权威校验没有输入 |
| `RT-01` | `RT-02` | FTS 写入必须能加入统一 `ActiveWriteTx` |
| `RT-01` | `RT-03` | 并发失败关闭依赖统一提交边界 |
| `RT-07` | `RT-03` | 索引一致性判定必须保留 gap/unknown |
| `RT-06` | `RT-03` | 并发旧证据失效依赖统一 Epoch 语义 |
| `RT-01` | `RT-12` | T1 必须落在正确事务边界内 |
| `RT-03` | `RT-12` | T1 的"提交后立即 fail-closed"依赖并发语义 |
| `RT-12` | `RT-13` | T2 worker 的重试建立在 T1 完成语义之上 |
| `RT-13` | `RT-14` | 物理清除证据必须区分逻辑完成与物理完成 |
| `RT-08` | `RT-09`、`RT-10`、`RT-11` | 阶段语义错则缓存/回读语义全错 |
| `RT-09` | `RT-17` | 内容信任模型先统一，Taint 才有载体 |
| `RT-15` | `RT-16`、`RT-18` | 身份派生是授权与目录 Authz 的唯一输入 |
| `RT-16` | `RT-17` | 可信读取边界须同时约束授权与污染 |
| `RT-17` | `RT-18` | 工具输出契约必须能承载 Provenance/Taint |

### 1.4 可并行工作

允许并行设计/施工但不得越过阻塞边：`RT-19` 与 `RT-20a`；`RT-04` 与 `RT-05` 的评审；`RT-08` 与 `RT-12`；`RT-14` 审计格式与 `RT-13` 重试策略；`RT-15` 身份派生与 `RT-08` 阶段结构；`RT-18` parity 设计与 `RT-17` Taint 追踪设计。

并行只表示可分别评审，**不表示可提前宣布后续 `RT` 可运行验证**。

---

## 2. 工作项展开 / Work items

字段固定为：目标 / crate 与符号 / 验收命令 / diff 上限 / 前置 / 回滚。验收命令中标注 `[待创建]` 的测试文件在当前基线尚不存在，属于该工作项的交付物之一。

### 2.1 W0 基础隔离

| 字段 | W-RT-19a |
|---|---|
| 目标 | 移除 `memory-compiler` 的 `rusqlite`、SQLite adapter 可选依赖与 `default = ["sqlite"]` |
| crate / 符号 | `memory-compiler`：`Cargo.toml` 的 `default`、`sqlite` feature、`rusqlite`、`memory-event-store-sqlite`、`memory-storage-sqlite`；`final_publication_gate` 改为经 Port 调用 |
| 验收命令 | `cargo clippy -p memory-compiler --all-targets -- -D warnings`；`cargo test -p memory-compiler --lib`；`powershell -NoProfile -Command "Select-String -Path crates/memory-compiler/Cargo.toml -Pattern 'rusqlite|memory-event-store-sqlite|memory-storage-sqlite|default *= *\[.sqlite.\]'"` 期望零命中 |
| diff 上限 | 120 行 |
| 前置 | 无 |
| 回滚 | revert 单 PR + 保留前一工作项产物 |

判据：`memory-compiler` 无直接 SQLite 依赖；不存在默认 `sqlite` feature；`AdmissionStore` 的 8 张表 DDL 移交 `memory-event-store-sqlite`；业务门禁 `final_publication_gate` 保留但只经 Port；不得因删依赖而静默移除编译器既有行为（`feature_matrix` 测试须给出去留判据）。

| 字段 | W-RT-20a |
|---|---|
| 目标 | 把 14 crate（+`brain-bench`）冻结 DAG 变成可机器检查的依赖矩阵与循环依赖检查 |
| crate / 符号 | workspace `Cargo.toml`；`crates/*/Cargo.toml`；`benchmarks/brain-bench`；`memory-context`、`memory-runtime`、`agent-integration`、`bmcp-server`、`brain-cli` 的依赖方向 |
| 验收命令 | `cargo metadata --format-version 1 --no-deps > "%TEMP%\opencode\meta.json"` 后由 PowerShell 比对期望边集 `[待创建] scripts/ci/check_dependency_dag.ps1`；`cargo clippy --workspace --all-targets -- -D warnings` |
| diff 上限 | 180 行（本项只出矩阵与检查脚本，不搬代码） |
| 前置 | 无（`RT-19` 是 `RT-20b` 的前置，不是本项的前置） |
| 回滚 | revert 单 PR + 保留前一工作项产物 |

判据：矩阵逐边显式（`A -> B`），不靠 workspace-wide optional feature 隐式恢复违规依赖；`brain-bench` 入 workspace 成员；`memory-context` 不得反向依赖 SQLite adapter；偏差项在矩阵里标 `expected` / `current` 两列，先把偏差公开，再分派迁移。

### 2.2 W1 领域类型与证据权威

| 字段 | W-RT-05a |
|---|---|
| 目标 | 把 `PermissionEpoch`、`ForgetFenceCursor`、`CanonicalCommitCursor`、`LifecycleEventCursor`、`CanonicalFenceTargetKind` 收归 `memory-domain` 唯一 |
| crate / 符号 | `memory-domain`（唯一归属）；`memory-runtime`、`memory-authorization`、`memory-event-store-sqlite`、`memory-storage-sqlite`（改为引用）；现有重复定义位置见 §8 |
| 验收命令 | `cargo test -p memory-domain --lib`；`cargo clippy -p memory-runtime -p memory-authorization -p memory-event-store-sqlite -p memory-storage-sqlite -- -D warnings`；PowerShell 重复定义扫描：`Get-ChildItem crates -Recurse -Filter *.rs \| Select-String -Pattern "pub struct (PermissionEpoch\|ForgetFenceCursor\|CanonicalCommitCursor\|LifecycleEventCursor)\b\|pub enum CanonicalFenceTargetKind"` 期望每类型仅 1 处 |
| diff 上限 | 220 行 |
| 前置 | 无 |
| 回滚 | revert 单 PR + 保留前一工作项产物 |

判据：五类型各自唯一；不提供跨域比较、`max`/`default` 合成或隐式 `From<u64>`；索引 `generation` 不得充当 `CanonicalCommitCursor`；跨 principal/tenant/scope 重放使用各自独立域标识。

| 字段 | W-RT-04a |
|---|---|
| 目标 | 安全证据结构只能经受检权威路径构造与验证 |
| crate / 符号 | `AuthorizationEvidence`（`memory-authorization`）、`ForgetFenceEvidence`/`CommitEvidence`（`memory-store`）、`VerifiedReadAuthority::verify`（`memory-runtime`）、`DAuthorityPort`（`memory-event-store`） |
| 验收命令 | `cargo test -p memory-authorization --lib`；`cargo test -p memory-runtime --lib`；`cargo test -p memory-store --test facade_contract`；PowerShell：`Select-String -Path crates/*/src/*.rs -Pattern "AuthorityProvider\|new_unchecked\|impl From<u64>"` 期望零命中（`AuthorityProvider: Sealed` 陷阱须删除） |
| diff 上限 | 200 行 |
| 前置 | `W-RT-05a` |
| 回滚 | revert 单 PR + 保留前一工作项产物 |

判据：证据字段私有；**禁** `#[derive(Deserialize)]`，默认禁 `Serialize`；`verify` 校验 `Principal`/`Tenant`/`Scope`/`Operation`/`PermissionEpoch`/`ForgetFence`/`CanonicalCommit` 七维交叉绑定；任一不匹配、过期或未知字段 fail-closed；证据不得仅凭 generation/digest/裸 `u64` 重建。

| 字段 | W-RT-06a |
|---|---|
| 目标 | `PermissionEpoch` 前推成为旧权限证据失效的唯一明确边界 |
| crate / 符号 | `PermissionEpoch`（`memory-domain`）、`VerifiedReadAuthority`（`memory-runtime`）、`epoch_registry`/`delegation_validity`（`memory-authorization`） |
| 验收命令 | `cargo test -p memory-authorization --test epoch_monotonic_authorization`；`cargo test -p memory-runtime --lib`；新增负向用例 `[待创建] memory-runtime/tests/epoch_advance_invalidates_evidence.rs` |
| diff 上限 | 160 行 |
| 前置 | `W-RT-05a`、`W-RT-04a` |
| 回滚 | revert 单 PR + 保留前一工作项产物 |

判据：Epoch 前推后旧证据不得再获授权；不得用缓存旧 generation 代替当前 Epoch；取不到当前权威 Epoch 时 fail-closed；不得把 Epoch 与任一 cursor 做大小比较。

### 2.3 W2 单一 UoW 与索引安全

| 字段 | W-RT-01a |
|---|---|
| 目标 | D Fence + storage 投影 + canonical + 索引失效收敛到一个 `&mut ActiveWriteTx`；`memory-event-store` 落 7 个 Port |
| crate / 符号 | `memory-event-store`：`EventAcceptancePort`、`DAuthorityPort`、`CanonicalCommitPort`、`CompileOutboxPort`、`AdmissionLedgerPort`、`PublicationDecisionPort`、`GidDecisionPort`；`memory-event-store-sqlite`：`AuthoritativeForgetFence`、`SqliteUnitOfWork`、`ActiveWriteTx`；`memory-storage-sqlite`：`StorageFenceProjection` |
| 验收命令 | `cargo test -p memory-event-store --test trait_guarantees`；`cargo test -p memory-event-store-sqlite --test forget_fence_real_schema`；`cargo test -p memory-storage-sqlite --test sc_physical_evidence`；PowerShell 事务入口扫描：`Select-String -Path crates/memory-event-store-sqlite/src/*.rs,crates/memory-storage-sqlite/src/*.rs -Pattern "transaction_with_behavior\|Connection::open"` 只允许出现在 `SqliteUnitOfWork` 实现文件 |
| diff 上限 | 300 行 |
| 前置 | `W-RT-05a`、`W-RT-04a` |
| 回滚 | revert 单 PR + 保留前一工作项产物 |

判据：固定顺序 校验 → 写 D Fence → 同步投影 → 改 canonical → 记索引失效 → COMMIT；单一物理 `brain.sqlite`；`memory-event-store-sqlite -> memory-storage-sqlite` 仅共享 `SqliteUnitOfWork`；无第二连接、无嵌套事务、无独立 COMMIT；`StorageFenceProjection <= AuthorityFence`；任一步失败回滚全部参与表。

| 字段 | W-RT-02a |
|---|---|
| 目标 | 消除 FTS5 依据本地投影自行判定写入许可的路径 |
| crate / 符号 | `memory-storage-sqlite`：`upsert_fts5_entry`、`advance_fts5_watermark`、`rebuild_fts5_index`、`erase_and_reindex`、`is_fenced`；`memory-event-store-sqlite`：`DAuthorityPort` |
| 验收命令 | `cargo test -p memory-storage-sqlite --test sc_fts5_erasure`；`cargo test -p memory-storage-sqlite --test fts5_erasure_consistency`；PowerShell 扫描上述四个函数体内不得再出现 `transaction_with_behavior`，且 `is_fenced` 只能读权威快照 |
| diff 上限 | 200 行 |
| 前置 | `W-RT-01a`、`W-RT-04a` |
| 回滚 | revert 单 PR + 保留前一工作项产物 |

判据：FTS 写入取当前 D 权威；本地投影仅只读观察，不得单独放行写入；无绕过 `ActiveWriteTx` 的独立写事务；FTS5 仍为非生产默认。

| 字段 | W-RT-03a |
|---|---|
| 目标 | Forget / Read / Index 并发下的失败关闭与零 split-brain 边界 |
| crate / 符号 | `VerifiedReadAuthority`、`ActiveWriteTx`、`StorageFenceProjection`、`IndexWatermark`；`memory-event-store-sqlite` 的 fence 读路径 |
| 验收命令 | `cargo test -p memory-event-store-sqlite --test resilience`；`cargo test -p bmcp-server --test rt_scenarios`；新增并发夹具 `[待创建] memory-storage-sqlite/tests/concurrent_forget_read_index.rs` |
| diff 上限 | 240 行 |
| 前置 | `W-RT-01a`、`W-RT-06a`、`W-RT-07a` |
| 回滚 | revert 单 PR + 保留前一工作项产物 |

判据：并发下不得返回已撤销内容的成功结果；不得让旧内容重新发布；权威状态不确定即 fail-closed；冲突须留可审计证据。

| 字段 | W-RT-07a |
|---|---|
| 目标 | 持久水位与运行期水位分成两型，并建立唯一保真转换 |
| crate / 符号 | `memory-storage::IndexWatermark`（持久，唯一）；`memory-runtime::DerivedIndexWatermark`（运行期）；`VerifiedReadAuthority` |
| 验收命令 | `cargo test -p memory-runtime --lib`；`cargo test -p memory-storage-sqlite --lib`；PowerShell 重复定义扫描 `pub struct IndexWatermark` 期望 1 处 |
| diff 上限 | 180 行 |
| 前置 | `W-RT-05a`、`W-RT-04a` |
| 回滚 | revert 单 PR + 保留前一工作项产物 |

判据：单一可审计纯函数转换；`verified_generation` 不得伪造；`has_gap` 不得默认 `false`；unknown/gap 原样保真；删除 `AuthorityProvider: Sealed` 这一权威替代路径。

### 2.4 W3 上下文生命周期与 Forget

| 字段 | W-RT-08a |
|---|---|
| 目标 | 建立四阶段枚举、legacy serde 逆向映射与局部 Region 升级语义 |
| crate / 符号 | `memory-context`：`Stage0Full`、`Stage1Compressed`、`Stage2Pointer`、`Stage3Offloaded`、`promote`/`demote`/`classify`、`RegionDigest`、`new_entity_or_symbol_jump` |
| 验收命令 | `cargo test -p memory-context --lib`；`cargo test -p memory-context --test content_hash_integrity`；新增映射用例 `[待创建] memory-context/tests/stage_legacy_serde_mapping.rs` |
| diff 上限 | 220 行 |
| 前置 | 无 |
| 回滚 | revert 单 PR + 保留前一工作项产物 |

判据：`Stage0Full → Stage1Compressed → Stage2Pointer → Stage3Offloaded`；`promote` 为 `Stage3 -> Stage0`，`demote` 为 `Stage0 -> Stage3`；legacy 映射固定 old `S0 -> Stage3Offloaded`、`S1 -> Stage2Pointer`、`S2 -> Stage1Compressed`、`S3 -> Stage0Full`；局部升级不得全局重置；多轮 User/Assistant 顺序不随阶段变化。

| 字段 | W-RT-12a |
|---|---|
| 目标 | T1 在线逻辑抑制与物理清除彻底解耦 |
| crate / 符号 | `AuthoritativeForgetFence`、`StorageFenceProjection`、`SqliteUnitOfWork`、持久化清理任务表 |
| 验收命令 | `cargo test -p memory-storage-sqlite --test sc_physical_evidence`；`cargo test -p memory-event-store-sqlite --test forget_fence_real_schema`；新增 `[待创建] memory-storage-sqlite/tests/t1_does_not_wait_for_vacuum.rs` |
| diff 上限 | 220 行 |
| 前置 | `W-RT-01a`、`W-RT-03a` |
| 回滚 | revert 单 PR + 保留前一工作项产物 |

判据：T1 以权威 Fence + 投影事务提交为完成边界；不等待 `VACUUM`、不等待 checkpoint、不关闭全部连接、不等待后台物理清除；提交后旧授权与旧索引证据立即不可用。`ms` 目标值为 `[待实测校准]`。

| 字段 | W-RT-13a |
|---|---|
| 目标 | T2 独立、可中断、可重试的物理清除 worker |
| crate / 符号 | T2 worker；FTS5 `'delete'`/`rebuild` 调用点；`PRAGMA secure_delete` 与 FTS5 `'secure-delete'` 运行时版本检查 |
| 验收命令 | `cargo test -p memory-storage-sqlite --test sc_physical_evidence`；`cargo test -p memory-event-store-sqlite --test resilience`；新增 `[待创建] memory-storage-sqlite/tests/t2_retry_under_long_reader.rs` |
| diff 上限 | 260 行 |
| 前置 | `W-RT-12a` |
| 回滚 | revert 单 PR + 保留前一工作项产物 |

判据：长读阻塞时不宣称物理清除完成；可干净重试；重试不得恢复已被 Fence 禁止的数据；T2 不阻塞 T1；T1 完成时间不得等同物理清除完成时间。

| 字段 | W-RT-14a |
|---|---|
| 目标 | 主库/WAL/SHM/Journal/Backup 各自独立的物理清除证据 |
| crate / 符号 | 物理清除状态记录表；备份与快照清除审计；Canary 零命中证明位 |
| 验收命令 | `cargo test -p memory-storage-sqlite --test sc_physical_evidence`；`cargo test -p memory-storage-sqlite --test sc18_backup_restore_profile`；PowerShell 审计脚本 `[待创建] scripts/ci/check_erasure_artifact_states.ps1` |
| diff 上限 | 220 行 |
| 前置 | `W-RT-13a` |
| 回滚 | revert 单 PR + 保留前一工作项产物 |

判据：五类artifact 状态独立记录、独立审计；不得以"数据库行已删除"充当全部物理介质清除证明；明文 SQLite 最高只宣称 `L3`。

### 2.5 W4 缓存、ThinkingView 与 BMCP

| 字段 | W-RT-09a |
|---|---|
| 目标 | Host Thinking 回读与历史 Assistant 正文隔离，digest 失效可靠 |
| crate / 符号 | `memory-context`：`ThinkingView`、`ViewId`、`ViewRef`、`ViewLifecycle`、`HostMessageAnchor`、`BodyAlias`、`CacheBreakpoint`；`memory-runtime` 读取边界 |
| 验收命令 | `cargo test -p memory-context --lib`；`cargo test -p memory-runtime --lib`；新增 `[待创建] memory-context/tests/thinking_readback_isolation.rs` |
| diff 上限 | 200 行 |
| 前置 | `W-RT-08a` |
| 回滚 | revert 单 PR + 保留前一工作项产物 |

判据：`HostMessageAnchor` 仅定位/审计，永不充当权威正文；`BodyAlias` 读取须重校验 D Fence + Permission Epoch；`ThinkingWindow.k` 与 `RetentionPolicy` 分离；`CacheBreakpoint` 是结构化元数据（`provider`/`model`/`prefix_digest`/`schema_digest`/`cache_policy`），不得伪装为对话消息；不得静默截断。

| 字段 | W-RT-10a |
|---|---|
| 目标 | `Balanced` 默认 + 三档策略五项语义等价不变量 |
| crate / 符号 | `CachePolicy::{HighCache, Balanced, LowCache}`；缓存执行路径；投影阈值入口 |
| 验收命令 | `cargo test -p memory-context --lib`；`cargo test -p memory-runtime --lib`；新增 `[待创建] memory-context/tests/cache_policy_semantic_equivalence.rs` |
| diff 上限 | 220 行 |
| 前置 | `W-RT-08a`、`W-RT-09a` |
| 回滚 | revert 单 PR + 保留前一工作项产物 |

判据：三档在 Authorization、Forget Visibility、Canonical Data、Conversation Ordering、Trust/Taint 五项上完全一致；安全门禁永不为召回或缓存命中率让路；Provider 缓存阈值留在 Adapter Capability 表，不作为全局常量。

| 字段 | W-RT-11a |
|---|---|
| 目标 | High-Cache 尾部轮换以完整 `ConversationTurn` 为单位 |
| crate / 符号 | `ConversationTurn`、`ToolCall`、`ToolResult`、尾部轮换入口 |
| 验收命令 | `cargo test -p memory-context --lib`；新增 `[待创建] memory-context/tests/high_cache_turn_rotation.rs` |
| diff 上限 | 160 行 |
| 前置 | `W-RT-08a`、`W-RT-10a` |
| 回滚 | revert 单 PR + 保留前一工作项产物 |

判据：不拆分单轮；`ToolCall`/`ToolResult` 始终配对；不因预算变化改变历史顺序；不以静默截断满足上限。

| 字段 | W-RT-15a |
|---|---|
| 目标 | 调用身份唯一由 `TransportContext` 派生的 `AuthenticatedCaller` 决定 |
| crate / 符号 | `bmcp-server`：`TransportContext`、`CallerAuthenticator`、`AuthenticatedCaller`；`bmcp-protocol` 的 `params.principal_id` 仅作普通数据 |
| 验收命令 | `cargo test -p bmcp-server --test rt_scenarios`；`cargo test -p bmcp-server --test tool_dispatch`；新增 `[待创建] bmcp-server/tests/caller_identity_from_transport.rs` |
| diff 上限 | 220 行 |
| 前置 | `W-RT-05a`、`W-RT-04a` |
| 回滚 | revert 单 PR + 保留前一工作项产物 |

判据：`AuthenticatedCaller` 字段私有、仅由可信 `TransportContext`（HTTP / mTLS / 受控 stdio 进程身份）派生；`params.principal_id` 与客户端命名空间字段永不建立身份、永不覆盖 `AuthenticatedCaller`；身份缺失或派生失败即拒绝。

| 字段 | W-RT-16a |
|---|---|
| 目标 | Search/Read 授权边界对跨租户未授权 principal fail-closed |
| crate / 符号 | `AuthenticatedCaller`、授权判定、`VerifiedReadAuthority`、`tenant`/`scope`/`principal` |
| 验收命令 | `cargo test -p bmcp-server --test rt_scenarios`；`cargo test -p memory-authorization --lib`；新增 `[待创建] bmcp-server/tests/cross_tenant_denied.rs` |
| diff 上限 | 180 行 |
| 前置 | `W-RT-15a`、`W-RT-06a` |
| 回滚 | revert 单 PR + 保留前一工作项产物 |

判据：未授权跨租户请求 fail-closed；不得从客户端参数推导授权；授权失败不返回部分内容；缺授权上下文时不得取默认 principal。

| 字段 | W-RT-17a |
|---|---|
| 目标 | `Untrusted` Taint 在 Search/Read/Compression/Projection 全路径不可逆传播 |
| crate / 符号 | `ProvenanceRecord`、`ContentTrust`、`TaintSet`（`untrusted_source`/`derived_from_untrusted`）；`memory-runtime` 读取管线；`memory-context` 压缩/投影 |
| 验收命令 | `cargo test -p memory-runtime --lib`；`cargo test -p memory-context --lib`；`cargo test -p bmcp-server --test rt_scenarios`；新增 `[待创建] memory-context/tests/taint_survives_compression.rs` |
| diff 上限 | 240 行 |
| 前置 | `W-RT-04a`、`W-RT-09a`、`W-RT-15a` |
| 回滚 | revert 单 PR + 保留前一工作项产物 |

判据：`memory.search_candidates` 与 `memory.read_verified` 均附 `ProvenanceRecord`/`ContentTrust`/`TaintSet`；压缩、摘要、投影、缓存、agent 跳转均不得清除 Taint；无法判定来源时不得提升信任级别。

| 字段 | W-RT-18a |
|---|---|
| 目标 | 单一 `tool_catalog.rs` 驱动 `tools/list`、`tools/call` 分派与 Authz，并跑 8+ 项 parity |
| crate / 符号 | `bmcp-server`：`tool_catalog.rs`、`ToolDescriptor`（`ToolIdentity`/`InputSchema`/`OutputSchema`/`RequiredCapability`/`RequiredPrincipalClass`/`RequiredScope`/`AllowedPhase`/`ExecutionHandler`/`OutputTaintPolicy`）；`Phase 1` 只暴露 `ProtocolDiagnostics` 与两个 `MemoryRead` 工具 |
| 验收命令 | `cargo test -p bmcp-server --test protocol_parity`；`cargo test -p bmcp-server --test tool_dispatch`；PowerShell parity 脚本 `[待创建] scripts/ci/check_tool_catalog_parity.ps1` |
| diff 上限 | 260 行 |
| 前置 | `W-RT-15a`、`W-RT-16a`、`W-RT-17a` |
| 回滚 | revert 单 PR + 保留前一工作项产物 |

判据：`Schema<->Dispatch`、`Catalog<->Authz`、`OutputSchema<->ActualReturn`、`InputParity`、`PhaseParity`、`IdentityParity`、`EffectParity`、未知/未授权工具 fail-closed 共 8 项以上；`tools/list` 可见性不得替代 `tools/call` 运行时再授权；CI 不得静默跳过 parity 步骤。

### 2.6 W5 系统级验收

| 字段 | W-RT-20b |
|---|---|
| 目标 | 全 14 crate（+`brain-bench`）依赖图与并发压力、崩溃恢复检查过 CI |
| crate / 符号 | `benchmarks/brain-bench` 场景集（并发 Forget+Read/Index、多租户扫描、超大 scope、长读 WAL 增长、T1/T2 延迟、崩溃恢复、幂等重试） |
| 验收命令 | `cargo metadata --format-version 1 --no-deps` + `[待创建] scripts/ci/check_dependency_dag.ps1`；`cargo clippy --workspace --all-targets -- -D warnings`；`cargo test --workspace --all-targets`；`cargo run -p brain-bench --release -- [待实测校准] 场景清单` |
| diff 上限 | 300 行（场景与判据，不含实现改动） |
| 前置 | `W-RT-19a`、`W-RT-20a` 及 W1..W4 全部进入可运行验证 |
| 回滚 | revert 单 PR + 保留前一工作项产物 |

判据：依赖图与冻结矩阵逐边一致；压力场景不以绕过 `memory-runtime` 的方式证明生产安全；不把 benchmark 启动当作长跑完成。

---

## 3. 里程碑切分 / Milestones

里程碑按「可交付能力」切分，不按 PR 数或行数切分。措辞一律是**可运行验证**，不是「通过」。

### M1 领域结构与依赖隔离

包含 `W-RT-19a`、`W-RT-20a`、`W-RT-05a`、`W-RT-04a`、`W-RT-06a`。

| RT | 结束时**可运行验证**的内容 |
|---|---|
| `RT-04` | 证据结构拒绝反序列化与非受检构造（负向用例全绿） |
| `RT-05` | 五类型唯一性与跨域重放拒绝 |
| `RT-06` | Epoch 前推使旧证据失效 |
| `RT-19` | compiler SQLite 依赖扫描零命中 + clippy 通过 |
| `RT-20`（部分） | 依赖矩阵与 workspace 结构检查可执行 |

M1 **不**证明事务原子性、并发安全、物理清除。

### M2 权威事务与索引一致性

包含 `W-RT-01a`、`W-RT-02a`、`W-RT-03a`、`W-RT-07a`。

| RT | 可运行验证的内容 |
|---|---|
| `RT-01` | 单 UoW、7 Port、多表回滚与提交顺序 |
| `RT-02` | FTS 写入受 D Authority 约束 |
| `RT-03` | Forget/Read/Index 并发失败关闭 |
| `RT-07` | 水位单一转换保真 gap/unknown |

M2 **不**证明断电、进程崩溃与多进程调度下的全一致性。

### M3 生命周期、Forget 与上下文

包含 `W-RT-08a`、`W-RT-12a`、`W-RT-13a`、`W-RT-14a`、`W-RT-09a`、`W-RT-10a`、`W-RT-11a`。

| RT | 可运行验证的内容 |
|---|---|
| `RT-08` | 阶段映射、legacy 兼容、顺序不变、局部升级 |
| `RT-09` | Thinking 回读隔离与 digest 失效 |
| `RT-10` | 三档策略五项等价 |
| `RT-11` | 整轮轮换与工具配对 |
| `RT-12` | T1 不等物理清除 |
| `RT-13` | T2 长读阻塞与重试 |
| `RT-14` | 五类 artifact 独立审计 |

M3 **不**证明真实磁盘介质、文件系统快照、备份系统已物理清除。

### M4 BMCP 可信读取与系统集成

包含 `W-RT-15a`、`W-RT-16a`、`W-RT-17a`、`W-RT-18a`、`W-RT-20b`。

| RT | 可运行验证的内容 |
|---|---|
| `RT-15` | `TransportContext` 身份派生与参数忽略 |
| `RT-16` | 跨租户拒绝 |
| `RT-17` | Taint 全链路保持 |
| `RT-18` | 目录与 8+ 项 parity |
| `RT-20`（完整） | DAG、并发压力、崩溃恢复记录齐备 |

M4 结束仍须单独记录故障注入、崩溃恢复与长跑 benchmark 结果，**不能用普通 CI 代替**。

---

## 4. 本轮不可证明清单 / Not provable this round

以下性质不能仅凭 `cargo test` 或静态审查证明；对应 `RT` 本轮状态只能是 `NOT_AVAILABLE` 或 `Pending`。

| RT | 不可证明性质 | 必需验证方式 | 所需基础设施 |
|---|---|---|---|
| `RT-01` | 任一步骤崩溃时全部参与表原子回滚 | 分阶段故障注入 + 进程终止 + 重启后库检查 | 可销毁 SQLite 目录、注入点、独立进程驱动 |
| `RT-02` | 竞争下 D Authority 与 FTS 写入始终一致 | Forget/FTS 并发竞争与中断注入 | 并发 worker、事务竞争夹具 |
| `RT-03` | 多线程/多进程下无 split-brain | 高并发随机调度 + 故障注入 | 多进程压力环境、可重复随机种子 |
| `RT-12` | 真实在线延迟达到 `ms` 级 | 生产规模数据延迟测量 | 性能机、可控负载、`[待实测校准]` 目标值 |
| `RT-13` | 长读/checkpoint/worker 被杀均可重试 | 长读锁持有 + worker kill/restart | 独立进程与锁竞争环境 |
| `RT-14` | 全部物理介质与备份副本均已清除 | 真实文件系统与备份恢复检查 | 独立备份环境、文件系统审计工具 |
| `RT-20` | 长期并发与资源耗尽下仍正确 | 多轮长跑、资源耗尽、监控归档 | 独立压力机、数据集、监控与结果归档 |

部分可证、部分不可证的边界（必须分开记录）：

- `RT-04` 可用编译期负向测试证明 API 不可达，但「跨进程证据不可伪造」需运行期攻击测试。
- `RT-05`/`RT-06` 需 principal/tenant/scope 组合矩阵与持久化证据重放设施。
- `RT-07` 需 property-based 测试证明 gap/unknown 长期不丢。
- `RT-08`/`RT-11` 需长对话随机阶段变换与工具轮次压力生成器。
- `RT-10` 需固定数据集与可重复 benchmark，数值全为 `[待实测校准]`。
- `RT-15`/`RT-16`/`RT-17` 需多 Transport 攻击测试与多租户身份切换。
- `RT-18` 需 CI 负向测试：故意制造 parity 漂移，验证 CI 必然失败。

每项不可证明性质必须记录：环境版本、数据规模、注入位置、执行次数、实际观察、未覆盖场景、日志与原始结果文件。缺关键证据即保持 `Pending` / `NOT_AVAILABLE`。

---

## 5. `[待实测校准]` 与「不得硬编码」清单 / Calibration placeholders

### 5.1 数值参数（全部 `[待实测校准]`）

| 参数 | RT 归属 | 必须测量的内容 | 约束 |
|---|---|---|---|
| T1 抑制延迟目标 | `RT-12` | 在线抑制延迟分布 | 不得用 `VACUUM` 时间替代 |
| T2 重试间隔 / 次数 / 并发度 | `RT-13` | 长读阻塞下的重试预算与锁竞争 | 三项独立测量 |
| checkpoint 策略 | `RT-13`、`RT-14` | WAL 清理对读写的影响 | 不得由 T1 等待 |
| fallback 扫描字节 / 版本 / token / 候选 / 超时上限 | `RT-02` | `Lexical Fallback` 预算 | 五项均为硬上限 |
| 水位推进频率 | `RT-07` | 持久与运行期同步成本 | — |
| Region 升级阈值 / `ProjectionThresholds` | `RT-08` | 压缩与读取成本 | — |
| `ThinkingWindow.k` / View 生命周期预算 | `RT-09` | 生命周期与回收成本 | 与 `RetentionPolicy` 分离 |
| 三档 CachePolicy 预算 / Provider 缓存阈值 | `RT-10` | 内存、延迟、token、缓存容量 | 阈值属 Adapter Capability 表 |
| High-Cache 尾部预算 | `RT-11` | 保留轮次预算 | 以整轮为单位 |
| Prompt/Wire 两层容量预算 | `RT-09`、`RT-10` | 序列化容量 | 超预算触发重规划或 fail-closed |
| Search 候选上限 / Read 内容上限 | `RT-15`、`RT-16`、`RT-17` | 返回预算 | — |
| 并发压力规模 / benchmark 数据规模 / 显著性样本界 | `RT-03`、`RT-20` | 压测与统计 | — |

### 5.2 不得硬编码的行为假设

| 假设 | RT | 正确行为 |
|---|---|---|
| 投影必等于权威 Fence | `RT-01`、`RT-02` | 只允许 `<=` |
| `generation` 可代表所有 cursor | `RT-05`、`RT-07` | 独立域类型 |
| 缺 gap 信息 = 无 gap | `RT-07` | 保留 unknown |
| 反序列化证据天然可信 | `RT-04` | 经权威路径重验 |
| Forget 完成 = 物理文件清除 | `RT-12`、`RT-14` | T1/T2 分离 |
| T1 可等待 checkpoint | `RT-12` | 禁止 |
| FTS5 默认可用于生产 | `RT-02` | 默认 `Lexical Fallback` |
| 旧 Assistant 文本 = Host Thinking | `RT-09` | 隔离 |
| `CacheBreakpoint` 是对话消息 | `RT-09` | 结构化元数据 |
| 参数 `principal_id` 可认证调用者 | `RT-15` | 只信 `TransportContext` |
| 压缩可清除 Taint | `RT-17` | 不可逆传播 |
| 未知工具可用默认 dispatch | `RT-18` | 拒绝 |
| 缺安全证据时允许继续 | `RT-03`、`RT-16` | fail-closed |

---

## 6. FTS5 非生产默认与外置向量库 Phase 2 / Checkpoints

### 6.1 FTS5 非生产默认

在 `SC-04..18` 与 `TAB-G1..G5` 全部满足前，生产检索一律 `Lexical Fallback`；FTS5 仅离线影子评估，不得返回结果、不得参与准入。

| 检查点 | 机器判定要求 | RT |
|---|---|---|
| 生产返回禁用 | 生产检索入口不调用 FTS5 结果 | `RT-02` |
| 生产准入禁用 | FTS5 不参与准入决策 | `RT-02` |
| 仅影子运行 | 影子结果不进入正式返回路径 | `RT-02` |
| 写入受 D 权威 | FTS 写入依赖当前权威 | `RT-01`、`RT-02` |
| 有界 fallback | 五项上限齐备 | `RT-02` |
| 安全过滤 | Scope/Lifecycle/Fence/Epoch 全过滤 | `RT-02`、`RT-03` |
| 确定性排序 | 同输入同快照稳定排序 | `RT-02` |
| 返回前重校验 | 返回前重验权威快照 | `RT-02`、`RT-03` |

检查命令（施工验收用；仓库当前无对应脚本者标 `[待创建]`）：

```powershell
powershell -NoProfile -Command "Select-String -Path crates/memory-storage-sqlite/src/*.rs -Pattern 'upsert_fts5_entry|rebuild_fts5_index|erase_and_reindex|search_fts5'"
powershell -NoProfile -Command "Get-ChildItem crates -Recurse -Filter *.rs | Select-String -Pattern 'fts5_search|search_fts5'"
```

`Lexical Fallback` 固定契约：有界扫描 + Scope 过滤 + Lifecycle 过滤 + Fence 过滤 + Epoch 过滤 + 确定性排序 + 返回前权威快照重校验；任一项失败即拒绝返回未经校验的内容。

### 6.2 外置向量库 Phase 2

`SqliteVectorIndex` 现状（`vector_index.rs` 自起事务、独立 `vector_forget_fences` 表）是**待治理现状**，不构成增加第二权威的理由。Phase 1 检查点：

- `brain.sqlite` 是唯一物理权威库；
- 向量索引不得拥有独立 Forget 权威；
- 不得存在独立 `vector_forget_fences` 第二 Fence 来源；
- 索引失效记录在统一事务边界内；
- 向量结果不得绕过 Scope/Lifecycle/Fence/Epoch 校验。

Phase 2 准入检查点：Authority 唯一 / 外部索引更新具备事务后置可审计状态 / 外部水位不得伪造 `verified_generation` / 外部结果返回前重验 D 权威 / Taint 保留 / T1 与 T2 分别可审计 / 外部索引不可用不影响权威数据 / 可从权威数据重建且不可反向恢复已遗忘数据。

机器检查：

```powershell
powershell -NoProfile -Command "Get-ChildItem crates -Recurse -Filter *.rs | Select-String -Pattern 'vector_forget_fences'"
powershell -NoProfile -Command "Get-ChildItem crates -Recurse -Filter *.rs | Select-String -Pattern 'transaction_with_behavior'"
cargo metadata --format-version 1 --no-deps
```

以上命令只用于发现违规入口，**不构成** Phase 2 准入证明。Phase 2 的接线、部署、迁移、恢复与性能评估不在本轮范围。

---

## 7. 第一批可开工的三个工作项 / First three

三项互不为前置，可顺序执行，也可在独立 worktree 并行。

1. **`W-RT-19a`（P0）**：现状已实测确认 `rusqlite` + `default = ["sqlite"]` 存在；不依赖 D Authority、Fence、UoW 或 FTS5；改动集中在 `memory-compiler/Cargo.toml` 与依赖使用面；可独立编译、测试、回滚。
2. **`W-RT-08a`（P0）**：四阶段枚举与 legacy 映射属 `memory-context` 内部结构；现状缺失已实测确认；不依赖 SQLite 事务、BMCP 身份或 FTS5；为 `RT-09`/`RT-10`/`RT-11` 提供稳定基础。本项只建阶段语义与兼容结构，不提前实现缓存策略。
3. **`W-RT-20a`（P0）**：依赖方向偏差与缺 `brain-bench` 已实测确认；矩阵盘点不需等任何业务实现；可先形成机器可读期望图，提前暴露后续阻塞边。本项只固定矩阵与检查方式，**不得在冻结矩阵之外自行发明依赖关系**。

---

## 8. 现状取证附录（2026-12-02 实测） / Measured baseline

以下为把契约翻成工作项时的实测依据（`origin/main @ 97f68978b7`），供评审直接复核。

| # | 事实 | 位置 | 对应门禁 |
|---|---|---|---|
| 1 | `rusqlite 0.43`（optional）+ 两个 SQLite adapter（optional）+ `default = ["sqlite"]` | `crates/memory-compiler/Cargo.toml` | `RT-19` |
| 2 | `upsert_fts5_entry`/`advance_fts5_watermark`/`rebuild_fts5_index`/`erase_and_reindex` 各自 `transaction_with_behavior(Immediate)`；`is_fenced` 读本地投影（`memory-storage-sqlite/src/lib.rs:174`） | `crates/memory-storage-sqlite/src/fts5.rs:116/216/300/402` | `RT-02`、`BR-01` |
| 3 | `vector_index.rs` 自起事务 229/333/564/628，并有独立 `vector_forget_fences` 表 | `crates/memory-storage-sqlite/src/vector_index.rs` | `#2206` 补遗、`RT-02` |
| 4 | `memory-event-store` 仅 1 个 trait `EventStore`（`accept`/`status`/`replay`），无 7 Port | `crates/memory-event-store/src/lib.rs` | `BR-07`、`RT-01` |
| 5 | `D_AUTHORITY_ISSUER: &str = "D"`，issuer 以裸字符串比较（252/299/427/574/640…） | `crates/memory-event-store-sqlite/src/authoritative_fence.rs:58` | `BR-02`、`RT-04` |
| 6 | `brain-cli` 有 `restore-authoritative` 子命令，可自行写 `issuer: D_AUTHORITY_ISSUER` | `crates/brain-cli/src/main.rs:522/1251/1306/1881` | `BR-02` |
| 7 | `authoritative_fence.rs` 存在 **3 份**：event-store-sqlite（有 issuer 列）、storage-sqlite（`AuthoritativeCanonicalFence` 无 issuer 字段）、memory-compiler（转发适配器） | 三个 crate 的 `src/authoritative_fence.rs` | `RT-01`、`RT-05` |
| 8 | `CanonicalFenceTargetKind` 重复定义 | `memory-event-store-sqlite/src/authoritative_fence.rs:77`、`memory-storage-sqlite/src/authoritative_fence.rs:6` | `RT-05` |
| 9 | `observe_fence`/`install_fence` 本地自增 `fence_generation`、`protocol_sequence`；`final_publication_gate` 在同一 SQLite 序列域内自增 | `crates/memory-compiler/src/admission.rs:901/913/927-931/952/1018` | `#2181`、`RT-01` |
| 10 | 四类 cursor 定义在 runtime（21/25/27），`PermissionEpoch(u64)` 在 authorization（176），均不在 `memory-domain` | `memory-runtime/src/lib.rs`、`memory-authorization/src/lib.rs:176` | `RT-05` |
| 11 | `IndexWatermark` 重复定义两份；`DerivedIndexWatermark` 在 runtime；`AuthorityProvider: Sealed` 仍在 | `memory-storage/src/lib.rs:30`、`memory-storage-sqlite/src/fts5.rs:10`、`memory-runtime/src/verified_read.rs:62/167/194` | `RT-07`、`BR-02` |
| 12 | 依赖实测偏差：`bmcp-server` 仅依赖 `bmcp-protocol`；`memory-runtime` 仅依赖 `memory-authorization`；`agent-integration` 不依赖 `memory-runtime`；`memory-context` 反向依赖三个 SQLite/store crate；`brain-cli` 依赖 `memory-compiler`；无 `benchmarks/brain-bench` 成员 | 各 `Cargo.toml` | `RT-20` |
| 13 | `memory-context` 中不存在 `Stage0Full`/`Stage3Offloaded` | `crates/memory-context/src` | `RT-08`（及 09/10/11 前置） |
| 14 | 约 80 个集成测试文件存在（含 `sc_fts5_erasure`、`sc_physical_evidence`、`forget_fence_real_schema`、`resilience`、`sc_restore_anti_rollback`、`rt_scenarios`） | `crates/*/tests/` | 仅作"可运行验证"入口，**不构成通过** |

第 12 项的核心偏差：冻结矩阵要求 `memory-context` 只依赖 `memory-domain`，实际反向依赖 SQLite 层；`bmcp-server` 与 `memory-runtime` 的依赖面远小于冻结定义；`agent-integration` 未接 `memory-runtime`。这些是 `RT-20a` 要公开的偏差，不是 `RT-20a` 要顺手修掉的东西。

---

## 9. 施工完成定义 / Definition of done

进入最终治理验收前须同时满足：

1. `RT-01..RT-20` 均有独立工作项与可追溯 PR。
2. 每个工作项都有明确验收命令，且命令在 Windows PowerShell 下可直接执行。
3. 每个 `RT` 的安全不变量都有对应负向测试（不是只有正常路径）。
4. 不存在未说明的跨域类型转换；不存在第二 Forget Authority；不存在绕过 UoW 的索引写入。
5. T1/T2 完成状态可独立审计；明文 SQLite 不宣称 `L4`。
6. FTS5 保持非生产默认，直至独立准入评审。
7. `CachePolicy` 与全部数值参数均有实测依据。
8. BMCP 身份、授权、Provenance、ContentTrust、Taint 形成闭环。
9. 14 crate DAG 与 `brain-bench` 有机器可验证的依赖检查。
10. 故障注入、崩溃恢复、长跑 benchmark 的未证明事项均有独立结果记录。

**裁决原则**：结构完成不等于安全证明；测试可运行不等于测试通过；测试通过不等于生产准入；T1 完成不等于 T2 物理清除完成；本文件不构成任何 `RT` 已通过的声明。
