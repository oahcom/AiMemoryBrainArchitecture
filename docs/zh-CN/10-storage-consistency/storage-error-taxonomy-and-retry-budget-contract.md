---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Draft / Candidate（Issue #3227 拟议规范目标，合入并通过 Owner 批准前非最终规范性 SSOT）；Rust 实现不属本仓范围。"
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
    canonical_status: Candidate
    canonical_scope: "Cross-domain StorageError five-class semantic taxonomy, two-tier bounded retry budget, and unsuppressible audit decision contract"
    canonical_scope_id: "consistency-recovery/storage-error-taxonomy-and-retry-budget"
    canonical_scope_keywords:
      - storage-error-taxonomy
      - retry-budget
      - fail-closed
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "10-storage-consistency/storage-error-taxonomy-and-retry-budget-contract.md"
    en: "docs/en/10-storage-consistency/storage-error-taxonomy-and-retry-budget-contract.md"
    zh-CN: null
---

# 跨存储域 StorageError 语义分类、重试预算与审计决策契约

- 状态：**Draft / Candidate**（v1.0.0-draft；拟议规范目标，合入并通过 Owner 批准前非最终 SSOT；GOV-DOC-002 元数据三元组：`decision_status: Draft`、`canonical_status: Candidate`、`normative_status: Normative`）
- 源规范：[规范性原文](../../../10-storage-consistency/storage-error-taxonomy-and-retry-budget-contract.md)
- 源版本：ea3855f3002cab30390cf2e9418aee64b68f9fe5
- 范围：Issue `#3227`（替代 `#3135`）纯架构契约，锚定 `origin/release/2026-12-10`；Fail-Closed 语义对齐 A1（`#3220`）、A2（`#3221`）、A3（`#3223`）与 `#3226`。Rust 实现不属本仓范围（`rust-impl-out-of-scope`）。

## 1. 基线折叠锚点与仓库边界
1. **已核实基线锚点**：当前存储 crate 在 `crates/memory-storage/src/lib.rs:10-46`（`StorageError`）、`crates/memory-storage-sqlite/src/lib.rs:211`、`crates/memory-event-store-sqlite/src/lib.rs:311`、`crates/memory-event-store-sqlite/src/payload.rs:54` 与 `crates/memory-storage-sqlite/src/forget.rs:80-98`（`ForgetT2RetryPolicy`）暴露扁平错误枚举与有损映射。未经核实的汇总计数一律排除。
2. **纯架构仓边界**：本仓仅冻结规范性分类、重试数学边界、审计强制规则与可机检门禁；任何实施严禁（MUST NOT）在本架构仓修改 `crates/**`。

## 2. 五类互斥语义分类模型
跨域 `D1`–`D5` 的全部存储故障必须（MUST）映射至以下五个互斥语义类别之一：
1. **`Transient`（瞬态故障）**：根因已证明的瞬时锁/忙竞争（`WriteLockBusy`、`WalCheckpointBusy`、瞬态 `TransactionUnavailable`）、根因已证明的瞬态 I/O 背压（严格区分于非锁竞争磁盘满/持久性 I/O 故障，后者必须（MUST）映射为 `Integrity`），或根因已证明的瞬态读取/检查点/后端不可用（瞬态后端 `HistoryUnavailable`）。全部 `Transient` 子类的重试准入均受第 3 节单点权威规则（Online Tier 与 Background Tier）及第 3.5 条（写路径重放安全前置条件）统一约束；任何根因被擦除、未知或不可区分的情形严禁（MUST NOT）归类为 `Transient`，而必须（MUST）以 `Integrity` 执行 Fail-Closed（`retry_budget = 0`）。
2. **`Integrity`（完整性损坏）**：结构或数据损坏、校验和/摘要不匹配、持久化载荷解码失败、溯源/历史链缺失损坏，或危及持久性的非锁竞争存储/I/O 写失败（`ContentDigestMismatch`、持久化 `InvalidSchema`、`ProvenanceIncomplete`、损坏/截断 `HistoryUnavailable`、存储/I/O 或根因不可区分 Fail-Closed 的 `WriteTransactionFailed`）。
3. **`Conflict`（并发/版本冲突）**：并发、版本、幂等或发布状态冲突（`StaleVersion`、`IdempotencyConflict`、`PublicationStateConflict`、`VersionImmutable`）。
4. **`Security`（安全拒绝）**：鉴权、签名、`PermissionEpoch`、作用域边界或遗忘/撤销拒绝（`PermissionDenied`、`ScopeMismatch`、`Forgotten`、策略门控 `NotFoundOrNotVisible`、策略/遗忘脱敏 `HistoryUnavailable`）。
5. **`Invariant`（架构不变量违背）**：架构不变量破坏、锁序违规、非法引用或违背架构不变量的写失败（`InvalidReference`、违背不变量的 `WriteTransactionFailed`、纪元/见证回退）。
- **`HistoryUnavailable`（`crates/memory-storage/src/lib.rs:21`）**：必须（MUST）按权威根因归类（历史链缺失/损坏/截断或根因未知/被擦除归 `Integrity`，策略/遗忘脱敏归 `Security`，仅根因已证明的瞬态后端/读取不可用按第 3 节准入归 `Transient`），且严禁（MUST NOT）盲目折叠为 `Transient`。
- **`WriteTransactionFailed`（`crates/memory-storage/src/lib.rs:33-37`）**：必须（MUST）按权威根因区分映射，而非整体归入 `Invariant`：真正违背架构不变量或状态机后置条件归 `Invariant`，非锁竞争存储/I/O、磁盘满或损坏类写失败归 `Integrity`，策略/只读权限拒绝归 `Security`，并发/唯一性冲突归 `Conflict`。当底层 SQLite 错误原因被擦除或不可区分时，适配器严禁（MUST NOT）降级为可重试的 `Transient`，而必须（MUST）以 `Integrity` 执行 Fail-Closed 处置，保持 `retry_budget = 0`（`attempts = 1`）并触发不可抑制的 `CRITICAL` 审计事件。
- **`TransactionUnavailable`**：仅当权威根因明确证明为瞬态 SQLite 锁/忙竞争时，才可（MUST）归类为 `Transient`。确定性初始化失败（包括数据库打开、WAL 设置、`PRAGMA` 初始化，以及 `PRAGMA secure_delete` 被关闭或无法验证）严禁（MUST NOT）视为瞬态：`secure_delete` 策略失败归类为 `Security`；其他确定性 open/WAL/PRAGMA 初始化失败归类为 `Integrity`。若根因已被擦除、未知或无法与确定性失败区分，适配器必须（MUST）以 `Integrity` 执行 Fail-Closed，保持 `retry_budget = 0`（`attempts = 1`）并触发不可抑制的 `CRITICAL` 审计事件；所有确定性或未知情形均严禁重试。
- **`InvalidSchema`**：必须（MUST）按来源消歧。调用方提供的无效 `ScopeRef` 值或参数归类为调用方输入错误 `Invariant`（`retry_budget = 0`）；持久化 JSON 解码或已存储 scope 校验失败归类为 `Integrity`（`retry_budget = 0` 并执行完整性/审计处置）。若来源信息已丢失、未知或不可区分，适配器必须（MUST）保守地以 `Integrity` 执行 Fail-Closed、零重试及不可抑制的 `CRITICAL` 审计；严禁（MUST NOT）猜测为调用方输入错误。

## 3. 两级有界重试预算与不可抑制审计契约
1. **零重试与不可抑制审计类**：`Integrity`、`Security` 与 `Invariant` 必须（MUST）强制 `retry_budget = 0`，且在 Fail-Closed 返回前必须（MUST）触发不可抑制审计事件（`unsuppressible_audit = true`）。
2. **冲突对账处置**：`Conflict` 严禁（MUST NOT）执行盲目原地重试；调用方必须（MUST）执行全新重新读取（`re-read`）并依据最新权威状态对账（`reconcile`）。
3. **瞬态在线前台路径（Online Tier）与显式基线收紧**：前台重试必须（MUST）冻结 `max_attempts = 3`（含首次尝试，最多重试 2 次）、`initial_delay = 50ms`、`2x` 指数退避、`max_delay = 250ms`（叠加 `±20%` 抖动）及端到端 `total_budget = 1000ms`（含 `busy_timeout`）。单次重试切片的 SQLite `PRAGMA busy_timeout` 必须（MUST）钳制为 `min(250ms, remaining_budget)`，杜绝单次 `5000ms` 阻塞击穿 `1000ms` 上限。相对 `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md`（§3.3）的 `5s baseline`，此处 `1000ms` 总预算属于针对在线交互前台路径的显式声明收紧（作为 `Draft / Candidate` 拟议目标待 Owner 批准生效，绝非静默覆盖基线）。预算耗尽后存储层必须（MUST）返回不可自愈错误并写入结构化诊断，关键路径必须（MUST）立即 Fail-Closed 中止。写操作与状态跃迁操作在任何重试前还必须（MUST）额外满足第 3.5 条前置条件。
4. **瞬态后台维护路径（Background Tier，含 WAL Checkpoint）与 `5s` 基线对齐**：离线/恢复 `wal_checkpoint(TRUNCATE)`（`#3226`）与 `ForgetT2RetryPolicy`（`crates/memory-storage-sqlite/src/forget.rs:80-98`）必须（MUST）共享同一隔离后台退避基线：`max_attempts = 5`、`initial_delay = 100ms`、`2x` 指数退避、`max_delay = 1000ms`、`±20%` 抖动、硬性总墙钟上限 `total_wall_clock_cap = 5000ms`（包含退避等待与 SQLite 执行时间）及单次重试切片 `PRAGMA busy_timeout <= min(250ms, remaining_budget)`（其中 `remaining_budget` 指后台自身剩余的 `5000ms` 墙钟预算）。该总窗口直接对齐并保留 `five-domain-physical-consistency-and-lock-order.md`（§3.3）的 `5s baseline` 上限，将其拆解为有界单次重试切片。后台预算严禁（MUST NOT）与前台 `1000ms` 在线预算混算。当重试耗尽，或 `wal_checkpoint(TRUNCATE)` 仍返回 `busy != 0`、`log_frames != checkpointed_frames` 或存在残留未截断 WAL 帧时，引擎必须（MUST）写入结构化诊断、转为阻断态并进入/保持 `RestoreFenced`；严禁（MUST NOT）静默忽略、假落盘或无限循环重试。后台变更类操作（含 `forget`）在任何重试前还必须（MUST）额外满足第 3.5 条前置条件。
5. **写路径幂等与重放安全前置条件**：任何写操作或状态跃迁操作（含 `commit_version`、`prepare`、`publish`、`forget` 或任意变更事务）在发生 `Transient` 故障后执行重试前，调用方或存储层必须（MUST）至少满足以下三项前置条件之一：（a）**已证实回滚/未提交**——引擎权威确认失败尝试已回滚或从未进入提交/持久化阶段；（b）**携带操作级幂等键且请求摘要一致**——写请求携带与规范请求摘要绑定的操作级幂等键并强制执行幂等去重（若摘要不一致，必须（MUST）映射为 `Conflict` / `IdempotencyConflict` 且零盲目重试）；或（c）**重放前执行权威读/对账**——调用方在重放前读取权威已提交状态确认提交结果，若已提交则跳过重放。当写操作提交结果未知或存在歧义且未满足（a）–（c）中任一条件时，严禁（MUST NOT）盲目重放写操作；该操作必须（MUST）先执行权威对账或立即 Fail-Closed 中止并写入结构化诊断（后台围栏路径须进入或保持 `RestoreFenced`）。

## 4. 禁止错误降级折叠规则
跨层错误适配器严禁（MUST NOT）将 `Integrity`、`Security` 或 `Invariant` 降级折叠为可重试的 `Transient` 或模糊泛化错误。特别是将持久化 JSON/schema 解码失败（如 `memory-event-store-sqlite/src/lib.rs:311` 与 `payload.rs:54`）映射为 `TransactionUnavailable` 属于 Fail-Closed 契约违规，必须（MUST）予以拒绝。

## 5. 可机检分类与可证伪门禁矩阵

| 错误类别 | 典型触发源 | 允许重试次数 | 审计级别 | 跨层传播禁止折叠 | 必需 Fail-Closed 决策 |
| --- | --- | --- | --- | --- | --- |
| `Transient` | 根因已证明的瞬态锁/忙竞争（`WriteLockBusy`、`WalCheckpointBusy`、瞬态 `TransactionUnavailable`）、根因已证明的瞬态 I/O 背压（非持久性损坏）及根因已证明的瞬态后端/读取 `HistoryUnavailable` | 前台 `<=2`（`max_attempts=3`, `1000ms`）；后台 `<=4`（`max_attempts=5`, `5000ms`）；写路径须满足第 3.5 条重放安全前置条件（提交结果未知时 `0` 次盲目重试） | 预算耗尽写入结构化诊断 | 无限重试；前后台预算混算；提交结果未知时盲目重放写操作 | 返回不可自愈错误；关键路径中止；后台 checkpoint 进入 `RestoreFenced` |
| `Integrity` | 摘要不匹配、持久化 `InvalidSchema`、根因被擦除/未知的 `TransactionUnavailable` 或 `InvalidSchema`、确定性 open/WAL/PRAGMA 初始化失败、持久化解码/模式损坏及非锁竞争存储/I/O | `0` | 不可抑制审计（`CRITICAL`） | 折叠为 `Transient` / `TransactionUnavailable` | Fail-Closed 中止；隔离/围栏受损存储 |
| `Conflict` | `StaleVersion`、`IdempotencyConflict`、`PublicationStateConflict` | `0` 次盲目重试 | 标准冲突遥测 | 未 `re-read` 的盲目原地重试 | 拒绝写入；强制 `re-read` + 权威 `reconcile` |
| `Security` | `PermissionDenied`、`ScopeMismatch`、关闭/无法验证的 `secure_delete`、`Forgotten`、纪元拒绝 | `0` | 不可抑制审计（`SECURITY`） | 折叠为 `Transient` 或泛化未找到 | 立即 Fail-Closed 拒绝；保持作用域/遗忘围栏 |
| `Invariant` | 调用方输入无效 `ScopeRef`/参数（`InvalidSchema` 来源）、锁序违规、违背不变量的 `WriteTransactionFailed`、纪元回退 | `0` | 不可抑制审计（`CRITICAL`） | 折叠为 `Transient` 或静默吞错 | 立即 Fail-Closed 中止；阻断不安全推进 |

### 可证伪负向边界断言

| 门禁 ID | 输入前提 | 违规条件 | 预期 Fail-Closed 结果 |
| --- | --- | --- | --- |
| `SE-01` | 在线 `Transient` 且 `remaining_budget = 180ms` | 单次配置 `busy_timeout > 180ms`（如 `5000ms`）或超 `1000ms` | 门禁失败；必须（MUST）拒绝任何未钳制的 `busy_timeout > min(250ms, remaining_budget)` 尝试并在预算耗尽时 Fail-Closed 中止 |
| `SE-02` | 持久化行/事件 JSON 解码失败 | 适配器映射为 `Transient` / `TransactionUnavailable` | 门禁失败；必须（MUST）上抛 `Integrity`、`retry_budget = 0` 且触发不可抑制审计 |
| `SE-03` | 任意域发生 `Security` 或 `Invariant` 故障 | 触发重试（`attempts > 1`）或审计事件被抑制 | 门禁失败；必须（MUST）立即中止、`retry_budget = 0` 且触发不可抑制审计 |
| `SE-04` | 版本或幂等键触发 `Conflict` | 调用方未执行 `re-read` 即盲目原地重试 | 门禁失败；必须（MUST）拒绝盲目重试并强制 `re-read` + `reconcile` |
| `SE-05` | 后台 `wal_checkpoint(TRUNCATE)`（`#3226`） | `max_attempts = 5` 或 `total_wall_clock_cap = 5000ms` 耗尽，或 `busy != 0`/`log_frames != checkpointed_frames`/存在残留 WAL 帧 | 必须（MUST）写入结构化诊断、阻断推进并进入/保持 `RestoreFenced` |
| `SE-06` | 前台与后台并发发生 `Transient` 故障 | 后台重试占用或拉长前台 `1000ms` 预算 | 门禁失败；两级预算必须（MUST）严格隔离（`1000ms` 与 `5000ms`） |
| `SE-07` | 历史链损坏/截断或策略/遗忘脱敏引发的 `HistoryUnavailable` | 适配器盲目折叠为可重试的 `Transient` | 门禁失败；必须（MUST）按根因归类为 `Integrity` 或 `Security`、`retry_budget = 0` 且触发不可抑制审计 |
| `SE-08` | 非锁竞争磁盘满/I/O 故障或根因被擦除/不可区分引发的 `WriteTransactionFailed` | 适配器将普通存储/I/O 故障误判为 `Invariant` 或降级为可重试的 `Transient` | 门禁失败；必须（MUST）按根因归类（存储/I/O 或不可区分 Fail-Closed 兜底归 `Integrity`，仅架构不变量破坏归 `Invariant`）、`retry_budget = 0` 且触发不可抑制 `CRITICAL` 审计 |
| `SE-09` | `secure_delete` 被关闭/无法验证，或 `open()` 将确定性 open/WAL/PRAGMA 初始化失败折叠为 `TransactionUnavailable` | 适配器将其视为可重试 `Transient`，或在已知确定性失败后仍重试 | 门禁失败；必须（MUST）零重试 Fail-Closed；`secure_delete` 策略失败归 `Security`，其他确定性初始化失败归 `Integrity`，并触发不可抑制审计 |
| `SE-10` | `TransactionUnavailable` 或 `InvalidSchema` 的根因来源被擦除、未知或不可区分 | 适配器猜测为 `Transient` 或调用方输入 `Invariant`，或执行任何重试 | 门禁失败；必须（MUST）采用保守 `Integrity` 兜底、`retry_budget = 0`、Fail-Closed 并触发不可抑制 `CRITICAL` 审计 |
| `SE-11` | 调用方提交空或无效 `ScopeRef`/scope 参数，校验返回 `InvalidSchema` | 适配器将调用方输入校验错误归为持久化数据损坏或重试 | 门禁失败；必须（MUST）归类为调用方输入 `Invariant`，零重试并立即拒绝 |
| `SE-12` | 持久化 scope JSON 解码/校验失败并返回 `InvalidSchema` | 适配器将持久化数据失败归类为调用方输入 `Invariant` 或重试 | 门禁失败；必须（MUST）归类为 `Integrity`、执行完整性/审计处置并强制零重试；与 `SE-11` 明确区分 |
| `SE-13` | 写操作或状态跃迁操作（`commit_version`、`prepare`、`publish`、`forget`）遭遇 `Transient` 故障且提交结果未知，同时无已证实回滚、无幂等键且未执行权威读/对账 | 调用方或适配器执行盲目写重试 | 门禁失败；必须（MUST）拒绝盲目写重放，且必须（MUST）要求先执行权威读/对账或写入结构化诊断后 Fail-Closed 中止 |
| `SE-14` | 写操作或状态跃迁操作在 `Transient` 故障后携带操作级幂等键重试，但重放载荷的请求摘要不一致 | 存储层静默覆盖、重复执行变更或继续按 `Transient` 重试 | 门禁失败；必须（MUST）按 `Conflict`（`IdempotencyConflict`）拒绝重放、`0` 次盲目重试并强制 `re-read` + `reconcile` |
