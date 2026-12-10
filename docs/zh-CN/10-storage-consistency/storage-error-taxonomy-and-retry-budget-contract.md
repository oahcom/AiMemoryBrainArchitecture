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
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3227"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "Draft / Candidate（PR #3258 原子拆包 1/1，Issue #3227 拟议规范目标，合入并通过 Owner 批准前非最终规范性 SSOT）。"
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
- 源版本：ba502c50504ab5c2ca40969fb43807f6708d3f29
- 范围：Issue `#3227`（替代 `#3135`；源自 PR `#3258` 原子拆包 1/1）纯架构契约，锚定 `origin/release/2026-12-10`；Fail-Closed 语义对齐 A1（`#3220`）、A2（`#3221`）、A3（`#3223`）与 `#3226`。具体存储引擎实现归属外部实现仓。

## 1. 错误折叠边界与纯架构范围
1. **逻辑错误折叠边界**：跨域 `D1`–`D5` 的存储适配器暴露逻辑错误表面（`StorageError`）、持久化载荷/模式解码边界与后台维护/遗忘重试策略（`ForgetT2RetryPolicy`）。禁止跨越这些边界进行有损扁平化折叠；未经核实的汇总错误计数一律排除。
2. **纯架构仓边界**：本仓仅冻结规范性分类、重试数学边界、审计强制规则与可机检门禁；具体存储引擎实现严格归属本架构仓之外。

## 2. 五类互斥语义分类模型
跨域 `D1`–`D5` 的全部存储故障 MUST 映射至以下五个互斥语义类别之一：
1. **`Transient`**：有明确根因证明的瞬态锁/繁忙争用（`WriteLockBusy`、`CheckpointBusy`、瞬态 `TransactionUnavailable`）、有明确根因证明的瞬态 I/O 背压（严格区分于非繁忙磁盘满/持久性 I/O 故障，后者 MUST 归为 `Integrity`），或有明确根因证明的瞬态读取/检查点/后端不可用（瞬态后端 `HistoryUnavailable`）。所有 `Transient` 子类的重试准入均受第 3 节（在线层 vs. 后台层）与第 3.5 节（写路径重放安全前置条件）的唯一权威规则约束；任何根因已被抹除、未知或不可区分的故障 MUST NOT 归类为 `Transient`，MUST Fail-Closed 归为 `Integrity`（`retry_budget = 0`）。
2. **`Integrity`**：结构或数据损坏、校验和或摘要失配、持久化载荷解码失败、谱系或历史链不完整/损坏，或危及持久性的非繁忙存储/I/O 写入失败（`ContentDigestMismatch`、持久化 `InvalidSchema`、`ProvenanceIncomplete`、损坏/截断 `HistoryUnavailable`、存储/I/O 或未归因 Fail-Closed `WriteTransactionFailed`）。
3. **`Conflict`**：并发、版本、幂等性或发布状态冲突（`StaleVersion`、`IdempotencyConflict`、`PublicationStateConflict`、`VersionImmutable`）。
4. **`Security`**：认证、签名、`PermissionEpoch`、作用域边界或遗忘/撤销拒绝（`PermissionDenied`、`ScopeMismatch`、`Forgotten`、策略门控 `NotFoundOrNotVisible`、策略/遗忘脱敏 `HistoryUnavailable`）。
5. **`Invariant`**：架构不变量破坏、锁序违规、无效引用或违反不变量的写入失败（`InvalidReference`、违反不变量的 `WriteTransactionFailed`、纪元/Witness 回退）。
- **`HistoryUnavailable`**：MUST 按权威根因分类（谱系缺失/损坏/截断或未知/抹除根因归 `Integrity`，策略/遗忘脱敏归 `Security`，仅第 3 节准入的有根因证明瞬态后端/读不可用归 `Transient`），MUST NOT 盲目折叠为 `Transient`。
- **`WriteTransactionFailed`**：MUST 按权威根因分类，不得整体折叠为 `Invariant`：真正架构不变量或状态机违背归 `Invariant`，非繁忙存储/I/O、磁盘满或损坏写失败归 `Integrity`，策略/只读拒绝归 `Security`，并发/唯一性冲突归 `Conflict`。当底层存储错误根因被抹除或不可区分时，适配器 MUST NOT 降级为可重试 `Transient`，MUST Fail-Closed 归为 `Integrity`（`retry_budget = 0`，`attempts = 1`）并输出不可抑制 `CRITICAL` 审计事件。
- **`TransactionUnavailable`**：仅当权威根因证明属瞬态锁/繁忙争用时 MUST 归类为 `Transient`。确定性初始化失败——包括存储打开、持久性日志初始化、引擎参数初始化以及禁用或无法验证的安全擦除策略——MUST NOT 视为瞬态：安全擦除策略失败归 `Security`；其余确定性打开/日志/参数初始化失败归 `Integrity`。若根因已抹除、未知或无法与确定性失败区分，适配器 MUST Fail-Closed 归为 `Integrity`（`retry_budget = 0`，`attempts = 1`）并输出不可抑制 `CRITICAL` 审计事件；禁止重试。
- **`InvalidSchema`**：MUST 按来源消歧。调用方传入的无效 `ScopeRef` 或参数归调用方输入 `Invariant`（`retry_budget = 0`）；持久化 JSON 解码或已存作用域校验失败归 `Integrity`（`retry_budget = 0`）并执行完整性/审计处置。若来源已抹除、未知或不可区分，适配器 MUST Fail-Closed 归为 `Integrity`（零重试 + 不可抑制 `CRITICAL` 审计），MUST NOT 猜测为调用方输入。

## 3. 两层有界重试预算与不可抑制审计契约
1. **零重试与不可抑制审计类别**：`Integrity`、`Security` 与 `Invariant` MUST 强制 `retry_budget = 0`，并在 Fail-Closed 返回前 MUST 输出不可抑制审计事件（`unsuppressible_audit = true`）。
2. **Conflict 协调**：`Conflict` MUST NOT 执行盲目原地重试；调用方 MUST 针对最新权威状态执行全新 `re-read` 与 `reconcile`。
3. **Transient 在线层（前台路径）与显式基线收紧**：前台重试 MUST 冻结 `max_attempts = 3`（1 次初始尝试加至多 2 次重试）、`initial_delay = 50ms`、`2x` 指数退避、`max_delay = 250ms`（`±20%` 抖动）与端到端 `total_budget = 1000ms`（含单次锁等待）。单次尝试锁等待超时 MUST 钳制为 `min(250ms, remaining_budget)` 作为单次重试切片，确保单次 `5000ms` 等待永不突破 `1000ms` 上限。相对于 `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md`（§3.3）中的 `5s` 基线，本 `1000ms` 总预算是显式声明的前台收紧，严格限定于在线交互路径（作为 `Draft / Candidate` 目标待 Owner 批准，非静默替换）。预算耗尽时，存储 MUST 返回带结构化诊断的非自愈错误，关键路径 MUST Fail-Closed 中止。写与状态迁移操作在任何重试前还 MUST 满足第 3.5 节。
4. **Transient 后台层（仅限本地维护重试上限）**：离线/恢复持久性日志检查点/截断（`#3226`）与 `ForgetT2RetryPolicy` MUST 共享隔离的本地维护重试基线：`max_attempts = 5`、`initial_delay = 100ms`、`2x` 指数退避、`max_delay = 1000ms`、`±20%` 抖动，以及硬墙钟上限 `total_wall_clock_cap = 5000ms`（包含退避等待与存储执行耗时），且单次尝试锁等待超时 `<= min(250ms, remaining_budget)`（其中 `remaining_budget` 为后台层 `5000ms` 剩余预算）。此 `5000ms` / `max_attempts = 5` 预算仅属于本地维护重试上限，MUST NOT 被复用、延长或解释为 B3 收敛预算或 B5 恢复就绪预算。后台层预算 MUST 与在线层 `1000ms` 预算严格隔离。重试耗尽，或检查点/截断仍未完成或报告残留未截断日志帧时，引擎 MUST 记录结构化诊断、进入阻塞态并进入或保持 `RestoreFenced`。重试耗尽、阻塞态及 `RestoreFenced` 均不构成恢复就绪。变更类后台操作在重试前还 MUST 满足第 3.5 节。
5. **写路径幂等性与重放安全前置条件**：在 `Transient` 故障后重试任何写或状态迁移操作（含 `commit_version`、`prepare`、`publish`、`forget` 或任意变更事务）前，调用方或存储层 MUST 满足以下三项前置条件之一：(a) **已证回滚 / 未提交态**——引擎权威确认失败尝试已回滚或从未进入提交/持久化；(b) **带匹配请求摘要的操作级幂等键**——写操作携带绑定规范请求摘要的操作级幂等键并强制幂等去重（摘要失配 MUST 映射为 `Conflict` / `IdempotencyConflict` 且零盲目重试）；或 (c) **重放前权威读取协调**——调用方在重放前读取权威已提交状态，若已提交则跳过重放。只要写入提交结果未知或存在歧义且 (a)–(c) 均未满足，禁止盲目写重放（`MUST NOT`）；操作 MUST 先执行权威协调，或带结构化诊断 Fail-Closed 中止（围栏后台路径同时进入或保持 `RestoreFenced`）。
- **B3 — Owner F 派生索引追赶：** Owner F 的追赶 MUST 仅受显式配置的有限正值 `max_watermark_lag` 约束。Storage 重试预算及 `Transient` 重试 MUST NOT 被复用以满足、掩盖或延长该上限。F MUST 始终作为只读消费者，消费不可变、单向的 `IndexWatermark` 推进事件，MUST NOT 回调上游、门控上游或延迟上游发布。
- **B5 — Owner A 离线/重启恢复就绪：** Owner A 仅负责协调恢复就绪。就绪 MUST 要求在显式配置的有限正值 `max_recovery_convergence_duration` 内，全部适用恢复证据达到 100% 完整。重试耗尽、阻塞态及 `RestoreFenced` MUST NOT 被报告、推断或接受为恢复就绪。

## 4. 防降级折叠禁令
跨层错误适配器 MUST NOT 将 `Integrity`、`Security` 或 `Invariant` 降级或折叠为可重试 `Transient` 或不透明泛化错误。具体而言，将持久化 JSON/模式解码失败映射为 `TransactionUnavailable` 属于 Fail-Closed 契约违规，MUST 予以拒绝。

## 5. 可机检分类与可证伪门禁矩阵

| 错误类别 | 典型触发源 | 最大重试次数 | 审计级别 | 禁止跨层折叠 | 必需 Fail-Closed 决策 |
| --- | --- | --- | --- | --- | --- |
| `Transient` | 有根因证明的瞬态锁/繁忙争用（`WriteLockBusy`、`CheckpointBusy`、瞬态 `TransactionUnavailable`）、瞬态 I/O 背压（非持久性）与瞬态后端/读 `HistoryUnavailable` | 在线 `<=2`（`max_attempts=3`、`1000ms`）；后台 `<=4`（`max_attempts=5`、`5000ms`）；写操作须满足第 3.5 节重放安全（未知提交结果 `0` 盲目重试） | 耗尽时输出结构化诊断 | 无界重试；在线/后台预算混用；未知提交结果盲目写重放 | 返回非自愈错误；关键路径中止；后台检查点进入 `RestoreFenced` |
| `Integrity` | 摘要失配、持久化 `InvalidSchema`、未知/抹除根因 `TransactionUnavailable` 或 `InvalidSchema`、确定性打开/日志/参数初始化失败、持久化解码/模式损坏、非繁忙存储/I/O | `0` | 不可抑制审计（`CRITICAL`） | 折叠为 `Transient` / `TransactionUnavailable` | Fail-Closed 中止；隔离/围栏受影响存储 |
| `Conflict` | `StaleVersion`、`IdempotencyConflict`、`PublicationStateConflict` | `0` 盲目重试 | 标准冲突遥测 | 未 `re-read` 盲目原地重试 | 拒绝写入；强制 `re-read` + 权威 `reconcile` |
| `Security` | `PermissionDenied`、`ScopeMismatch`、禁用/不可验证安全擦除策略、`Forgotten`、纪元拒绝 | `0` | 不可抑制审计（`SECURITY`） | 折叠为 `Transient` 或泛化未找到 | 立即 Fail-Closed 拒绝；维持作用域/遗忘围栏 |
| `Invariant` | 调用方输入无效 `ScopeRef`/参数（`InvalidSchema` 来源）、锁序违规、违反不变量的 `WriteTransactionFailed`、纪元回退 | `0` | 不可抑制审计（`CRITICAL`） | 折叠为 `Transient` 或静默吞错 | 立即 Fail-Closed 中止；阻断不安全推进 |

### 可证伪负向边界断言

| 门禁 ID | 输入前置条件 | 违规条件 | 预期 Fail-Closed 结果 |
| --- | --- | --- | --- |
| `SE-01` | 在线 `Transient` 且 `remaining_budget = 180ms` | 尝试配置单次锁等待超时 `> 180ms`（如 `5000ms`）或超过 `1000ms` | 门禁失败；MUST 拒绝任何锁等待 `> min(250ms, remaining_budget)` 的未钳制尝试，耗尽时 Fail-Closed 中止 |
| `SE-02` | 持久化行/事件 JSON 解码失败 | 适配器将故障映射为 `Transient` / `TransactionUnavailable` | 门禁失败；MUST 暴露 `Integrity`（`retry_budget = 0`）与不可抑制审计 |
| `SE-03` | 任意域发生 `Security` 或 `Invariant` 故障 | 尝试重试（`attempts > 1`）或抑制审计事件 | 门禁失败；MUST 立即中止（`retry_budget = 0`）并输出不可抑制审计 |
| `SE-04` | 版本或幂等键发生 `Conflict` | 调用方未执行 `re-read` 即盲目原地重试 | 门禁失败；MUST 拒绝盲目重试并强制 `re-read` + `reconcile` |
| `SE-05` | 后台持久性日志检查点/截断（`#3226`） | 耗尽 `max_attempts = 5` 或 `total_wall_clock_cap = 5000ms`，或仍存繁忙争用/未完成检查点/残留日志帧 | MUST 输出结构化诊断、阻断推进并进入/保持 `RestoreFenced` |
| `SE-06` | 在线与后台并发发生 `Transient` 故障 | 后台重试消耗或延长在线 `1000ms` 预算 | 门禁失败；两层预算 MUST 严格隔离（`1000ms` vs `5000ms`） |
| `SE-07` | 源于谱系损坏/截断或策略/遗忘脱敏的 `HistoryUnavailable` | 适配器盲目将其折叠为可重试 `Transient` | 门禁失败；MUST 按根因归类为 `Integrity` 或 `Security`（`retry_budget = 0`）并输出不可抑制审计 |
| `SE-08` | 源于非繁忙磁盘满/I/O 故障或抹除/不可区分根因的 `WriteTransactionFailed` | 适配器将普通存储/I/O 故障归为 `Invariant` 或降级为可重试 `Transient` | 门禁失败；MUST 按根因分类（存储/I/O 或不可区分 Fail-Closed 兜底归 `Integrity`；仅架构违背归 `Invariant`），`retry_budget = 0` 且输出不可抑制 `CRITICAL` 审计 |
| `SE-09` | 安全擦除策略禁用/不可验证，或存储打开将确定性打开/日志/参数初始化失败折叠为 `TransactionUnavailable` | 适配器将其视为可重试 `Transient` 或在已知确定性根因后仍重试 | 门禁失败；MUST 零重试 Fail-Closed；安全擦除策略失败归 `Security`，其余确定性初始化失败归 `Integrity`，并输出不可抑制审计 |
| `SE-10` | `TransactionUnavailable` 或 `InvalidSchema` 的根因来源已抹除、未知或不可区分 | 适配器猜测为 `Transient` 或调用方输入 `Invariant`，或执行任意重试 | 门禁失败；MUST 采用保守 `Integrity` 兜底、`retry_budget = 0`、Fail-Closed 与不可抑制 `CRITICAL` 审计 |
| `SE-11` | 调用方传入空或无效 `ScopeRef`/作用域参数且校验返回 `InvalidSchema` | 适配器将调用方输入校验归为持久化数据损坏或执行重试 | 门禁失败；MUST 归类为调用方输入 `Invariant`（零重试）并立即拒绝 |
| `SE-12` | 持久化作用域 JSON 解码/校验失败并返回 `InvalidSchema` | 适配器将持久化数据故障归为调用方输入 `Invariant` 或执行重试 | 门禁失败；MUST 归类为 `Integrity`、执行完整性/审计处置并强制零重试；与 `SE-11` 严格区分 |
| `SE-13` | 写或状态迁移操作（`commit_version`、`prepare`、`publish`、`forget`）遇 `Transient` 故障且提交结果未知，同时无已证回滚、无幂等键、无权威读取协调 | 调用方或适配器执行盲目写重试 | 门禁失败；MUST 拒绝盲目写重放，MUST 要求权威读取协调或带结构化诊断 Fail-Closed 中止 |
| `SE-14` | 写或状态迁移操作在 `Transient` 故障后携带操作级幂等键重试，但请求摘要失配 | 存储静默覆盖、重复执行变更或继续按 `Transient` 重试 | 门禁失败；MUST 作为 `Conflict`（`IdempotencyConflict`）以 `0` 盲目重试拒绝重放，并强制 `re-read` + `reconcile` |
| `SE-15` | Owner F 消费不可变 `IndexWatermark` 推进事件，且配置有限正值 `max_watermark_lag` | 复用 Storage `Transient` 重试满足或延长滞后上限，或 Owner F 门控上游发布 | 门禁失败；MUST 将超限索引数据标记为陈旧并拒绝新鲜度敏感使用；MUST NOT 阻断上游发布 |
| `SE-16` | 后台维护检查点/截断使用 `max_attempts = 5` 和 `5000ms` | 将维护上限复用或延长为 B3 收敛预算或 B5 就绪预算，或将耗尽/阻塞/`RestoreFenced` 报告为就绪 | 门禁失败；MUST 在适用时保持阻塞/`RestoreFenced` 状态；维护上限 MUST NOT 建立收敛或恢复就绪 |
| `SE-17` | Owner A 恢复流程启动时具有有限正值 `max_recovery_convergence_duration` | 在全部适用证据达到 100% 完整前或期限之后报告就绪，包括重试耗尽、阻塞态或 `RestoreFenced` 时 | 门禁失败；MUST 保持未就绪、拒绝正常流量并输出证据不完整/超时诊断，直至在期限内达到 100% 完整 |
