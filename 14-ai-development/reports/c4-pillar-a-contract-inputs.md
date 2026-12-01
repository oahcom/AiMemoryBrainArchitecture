---
document_metadata:
  domain: ai-development
  role: review-report
  steward: USER-PRINCIPAL-DELEGATED
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      evidence_reference: []
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Draft contract inputs addressed to Pillar A. The anchors were read from the candidate PR heads and the implementing branches; ratification, CI and Owner acceptance remain unverified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: c4-pillar-a-contract-inputs
    canonical_scope_keywords:
      - "BMCP 1.2.17"
      - "append-only enforcement layer"
      - "brain-cli exit status"
      - "ProducerRegistrationHighWater"
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# BMCP 1.2.17 四项契约未决输入草案

## 文档定位

本文档是提交给 Pillar A 基线评估的契约输入草案，围绕四项尚未收敛的契约问题提出可供采纳的规范性文字或待决问题。本文档仅表达输入建议，不代表相关契约已经批准、生效或成为 canonical current version。本文档不修改代码、不改变现有实现行为，也不构成 H Owner、Architecture Owner 或 D 权威的批准。六份候选 PR 全部为 CANDIDATE：`#2062` 新增 Convergence Ledger 明写 `canonical current version: NOT DECLARED`，1.2.17 待 H Owner 与 Architecture Owner 批准。

## C2 — 不可变的实现层级

### 建议措辞

1. MemoryVersion 与 LifecycleEvent 的 append-only 不变式必须由持久化层强制执行，不得仅依赖 adapter、仓储 API 或调用方遵守约定。
2. 对采用 SQLite 的实现，承载规范事件及其关联 payload、outbox 的持久化表必须拒绝对既有记录的 UPDATE；违反该要求的写入必须由数据库引擎中止。
3. 不可变性要求不得阻止契约明确授权的遗忘删除操作；适用的删除义务必须继续执行。
4. 持久化层的写入保护不得替代读取侧的完整性验证。消费者仍必须验证读取记录及其摘要，以识别底层保护机制被绕过后的历史篡改。

### 理由

现有契约已经规定了语义级不可变性，但没有明确规定该不变式必须在哪个实现层级得到强制执行。

如果 append-only 仅由 adapter 或仓储方法约定实现，绕过 API 的 SQL 写入仍可能修改历史记录。运维脚本、数据库迁移、被攻陷的进程以及直接使用 sqlite3 建立的连接，都可能成为绕过应用层约束的写入路径。

将 UPDATE 拒绝规则下沉至 SQLite 引擎，可以使绕过 API 的写入同样触发 ABORT，从而把历史不可变性从调用约定提升为持久化层不变式。

但数据库触发器不能防止有权修改 schema 的主体删除触发器后再篡改历史数据。因此，数据库级写入强制与读取侧摘要校验承担不同职责：前者阻止正常数据库写入路径修改既有记录，后者检测保护机制被绕过后的数据篡改。两者互补，不得相互替代。

### 代码与测试锚点

- 现有语义契约：
  - `docs/architecture-convergence/ARCH-CONVERGENCE-001-CANONICAL-TRANSACTION.md:30`（MemoryVersion "append-only, exact version references"）
  - `docs/architecture-convergence/ARCH-CONVERGENCE-001-CANONICAL-TRANSACTION.md:37`（LifecycleEvent "Append-only canonical lifecycle transition record"）
- SQLite 实现：
  - `crates/memory-event-store-sqlite/src/lib.rs:160-173`：三张表 `accepted_events` / `event_payloads` / `compile_outbox` 各自建立一条 `CREATE TRIGGER IF NOT EXISTS ... BEFORE UPDATE ... SELECT RAISE(ABORT, ...)`。
  - `crates/memory-event-store-sqlite/src/forget_fence.rs:196-198`：遗忘义务保留直接 `DELETE` 行为，触发器只拦截 `UPDATE`。
- 测试：
  - `crates/memory-event-store-sqlite/src/lib.rs`：`accepted_event_and_payload_updates_are_rejected_without_changing_rows`
  - `crates/memory-event-store-sqlite/src/payload.rs`：`rejected_accept_does_not_consume_sequence_and_cursor_is_exclusive`
  - `crates/memory-event-store-sqlite/tests/resilience.rs`：`ordered_read_rejects_payload_and_verified_digest_tampering`。该测试先通过 `DROP TRIGGER` 模拟敌意写入者，再验证读取侧摘要校验仍拒绝被篡改的数据。

### 不采纳的后果

如果契约只保留语义级 append-only 要求，而不规定持久化层强制机制，直接 SQL 写入仍可能修改已接受事件及其 payload。此类修改可能绕过应用层验证，使历史事件与后续 replay 所依据的数据不一致。

如果只要求数据库触发器而不要求读取侧摘要校验，拥有 schema 修改权限的主体可以先删除触发器，再篡改 payload 或摘要关联数据，使读取路径缺少独立的完整性检测。

如果将 UPDATE 与 DELETE 一并禁止，则可能直接阻断契约要求的遗忘删除义务，导致已授权删除无法执行。

### 若采纳需要谁批准

- H Owner：批准将 append-only 的持久化强制要求纳入 BMCP 1.2.17 的契约边界。
- Architecture Owner：批准将 SQLite 数据库级 UPDATE 拒绝机制及读取侧完整性验证明确为架构实现要求。

## C8 — brain-cli 退出码

### 建议措辞

本项存在两个互斥选项，须由 Pillar A 选择其中之一，不得同时采纳。

**选项 A：将退出码纳入正式契约。**

1. `brain-cli` 必须以退出码 `0` 表示成功路径，以退出码 `1` 表示命令用法错误或运行错误。
2. 本契约不区分信号终止语义，不承诺 `2` 及以上退出码的具体含义。
3. 子命令必须遵守上述成功与失败分类；不得将运行失败报告为成功退出。

**选项 B：将退出码排除在协议契约面之外。**

1. `brain-cli` 的进程退出码属于 CLI 实现细节，不构成 BMCP 协议契约。
2. 各 CLI 实现可以根据自身命令结构、运行环境及运维需求定义退出码。
3. 本协议不得对跨模块的 CLI 退出码数值或分类施加一致性要求。

### 理由

退出码是否属于协议契约面，决定了 CI、发布流水线和运维自动化能否依赖跨版本稳定的进程状态约定。

**选项 A 的理由：**

CI 脚本及运维自动化通常使用进程退出码作为门禁依据。统一规定 `0` 为成功、`1` 为 usage 或运行错误，可以为自动化调用方提供稳定的最低限度判断依据。

但将 usage 错误与运行错误合并为 `1`，意味着发布流水线无法仅凭退出码区分参数配置错误与执行阶段故障。需要进一步区分这两类故障的调用方，必须依赖 stderr 内容或其他结构化诊断信息，而不能将不同退出码作为既有保证。

此外，一旦退出码被纳入正式契约，未来增加子命令、引入细分错误分类或适配不同执行环境时，就可能受到既有数值约定限制。选项 A 因此提供跨模块一致性，但牺牲部分 CLI 演进灵活性。

**选项 B 的理由：**

将退出码排除在协议契约面之外，可以避免协议层锁定具体 CLI 实现的错误分类和退出码空间，使子命令能够根据自身需求演进。

代价是 CI 脚本与运维系统不能把跨模块一致的退出码分类视为协议保证。需要区分参数错误与运行错误的发布流水线，也不能假设不同子命令会提供统一的数值区分，必须依赖实现自身提供的诊断接口或明确的部署约定。

### 代码与测试锚点

- 本地契约：
  - `crates/brain-cli/README.md:80-87`：`0` 表示成功路径，`1` 表示命令用法或运行错误。
- 实现：
  - `crates/brain-cli/src/main.rs:93-98`：`Err` → `eprintln!` + `exit(1)`。
  - `crates/brain-cli/src/main.rs:437-442`：未知 verb → `Err(usage())`。
- 测试（位于未合并分支 `fix/c4-agent-delivery-write-then-commit`）：
  - `crates/brain-cli/tests/exit_code_contract.rs`：`unknown_verb_exits_one_and_prints_usage`
  - `crates/brain-cli/tests/exit_code_contract.rs`：`delivery_failure_does_not_change_success_exit_code`

### 不采纳的后果

如果不明确选择是否将退出码纳入契约，CI 与运维调用方无法判断当前退出码行为究竟是跨版本保证还是当前实现偶然行为。

如果选择选项 A，却没有明确限定契约范围，未来子命令可能被迫沿用不适合其执行模型的退出码分类；如果同时把 usage 与运行错误绑定到 `1`，发布流水线也无法通过退出码独立识别两种故障。

如果选择选项 B，却仍有调用方假设所有模块遵循 `0`/`1` 的统一约定，升级或替换 CLI 实现后可能出现错误门禁判断，导致失败任务被误判为成功，或正常的非零状态被误判为协议违约。

### 若采纳需要谁批准

- H Owner：批准是否将 CLI 进程退出码纳入 BMCP 1.2.17 的正式契约范围。
- Architecture Owner：如选择选项 A，批准该约定作为跨模块架构约束；如选择选项 B，确认退出码属于实现层细节，不纳入架构协议一致性要求。

## C3 — 消费者游标与 ProducerRegistrationHighWater

### 问题陈述

需要裁决：消费者读取事件所使用的本地持久化游标，是否可以独立于 `ProducerRegistrationHighWater` 定义，还是必须由 D 权威的生产者注册水位派生或绑定。

本项不提出规范性采纳措辞。在获得权威裁决前，不将两种游标解释为等价，也不改变当前实现的游标语义。

### 两侧语义

**本地消费者存储游标：**

本实现使用 SQLite 的 `event_row` 作为有序读取位置。该字段是单个 SQLite 数据库内部的 `AUTOINCREMENT` 行标识，在同一个数据库的写入过程中单调递增。

`event_row > ?1` 表示排他读取位置，即后续读取只返回行标识大于给定游标的记录。该游标描述的是单库内的读取进度，不表达生产者身份，也不代表跨生产者注册状态。

**ProducerRegistrationHighWater：**

候选契约将 `producer_registration_high_water` 定义为 D 权威的生产者注册裁切真值。其作用是判断生产者本地序列是否处于已注册的有效范围内，而不是描述某个消费者在某个 SQLite 数据库中的读取位置。

候选条款明确规定：

- `owner_local_sequence <= producer_registration_high_water` 是单一裁切真值。
- 必须使用该单一裁切依据，不得维护第二套裁切机制。
- R-MC-09 的裁切判定中，超出水位为 `INVALID`，缺少水位值为 `UNKNOWN`。
- D 拥有的 Receiver、Sequence、RegistryVersion、HighWater 不得由其他主体铸造或本地推进。

相邻的 ForgetFence currentness 条款还规定，本地数值比较不得将候选提升为 CURRENT 或 deliverable。

### 混用的错误后果

如果将本地 SQLite 读取位置解释为生产者注册水位，多生产者或多数据库场景下就可能发生错误裁切。

例如，将“本地已经读取到第 N 行”当作“该 producer 的注册水位为 N”，会把数据库内部的行位置错误映射为生产者注册授权边界。

这种混用可能导致：

- 将尚未注册或尚未达到 D 权威水位的输入错误判定为可交付。
- 将已经注册且处于有效范围内的输入错误判定为 `INVALID`。
- 在多个生产者共享消费者或多个数据库分别保存事件时，因本地行号与生产者序列不具有相同语义而产生不一致的 replay 边界。
- 通过本地数值比较间接推导 D 拥有的注册状态，违反权威归属边界。

如果最终裁决要求存储游标也必须由 D 权威派生，本实现当前使用的 `event_row` 就需要替换为绑定 `producer_registration_high_water` 的类型化判据。这不仅改变游标类型，还会改变 replay 边界及其有效性判定。

### 需要谁裁决

- D 权威：裁决 `ProducerRegistrationHighWater` 的权威语义、生产者注册裁切边界，以及消费者存储游标是否必须由其派生或绑定。
- H Owner：确认消费者读取游标与 ForgetFence、交付资格等契约之间的边界要求。
- Architecture Owner：在 D 权威裁决后，确认本地持久化游标与权威注册水位之间的架构映射关系。

### 裁决前我方行为

当前实现保持现状不动。

继续使用 SQLite `event_row` 作为单库内有序读取的排他游标，不将其解释为 `ProducerRegistrationHighWater`，不使用它推导生产者注册资格，也不以本地数值比较提升候选状态。

在 D 权威完成裁决前，不替换游标类型、不改变 replay 边界，也不增加第二套注册水位裁切逻辑。

### 代码与测试锚点

- 本地有序读取：
  - `crates/memory-event-store-sqlite/src/payload.rs:228`：使用 `event_row > ?1` 执行排他游标读取。
  - `crates/memory-event-store-sqlite/src/lib.rs:139`：`event_row` 定义为 `AUTOINCREMENT`。
- 候选契约：
  - `04-memory-compiler/phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.md:55`：`owner_local_sequence <= producer_registration_high_water` 单一裁切真值。
  - `04-memory-compiler/phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.md:76`：MUST use that single cutoff, MUST NOT 维护第二套裁切。
  - `04-memory-compiler/phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.md:204-214`：R-MC-09 裁切判定，超水位 `INVALID`，缺值 `UNKNOWN`。
  - `04-memory-compiler/phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.md:287`：MUST NOT 铸造或本地推进 D 拥有的 Receiver/Sequence/RegistryVersion/HighWater。
- 相邻契约：
  - `06-memory-context/phase-3.8.23-g-1.2.17-forget-fence-currentness-consumer-convergence.md:329`：本地数值比较 MUST NOT 把候选提升为 CURRENT 或 deliverable。

## C10 — BMCP 1.2.17 Schema

### 建议措辞

本项暂不提出可采纳的规范性措辞，仅登记为待 ratify 后重新评估的契约输入。

### 理由

`#1999` 的 errata 与 unified schema 涉及 `ownerSnapshot` 和 inventory epoch 别名，属于协议线格式层面的变更。

本实现涉及的四个 crate：

- `memory-event-store`
- `memory-event-store-sqlite`
- `agent-integration`
- `brain-cli`

均不存在与上述 schema 字段或别名直接对应的代码面。因此，在相关 schema 尚未 ratify 前，不宜将其解释为当前四个 crate 必须实施的代码级契约要求。

本项只登记影响范围和重新评估条件，不对 schema 的具体设计、字段语义或兼容策略提出建议。

### 代码与测试锚点

- 候选 schema 输入：`#1999` 的 errata 与 unified schema，涉及 `ownerSnapshot` / inventory epoch 别名。
- 当前代码范围：
  - `memory-event-store`
  - `memory-event-store-sqlite`
  - `agent-integration`
  - `brain-cli`
- 当前四个 crate 无对应代码面。

### 不采纳的后果

如果在 schema ratify 前将候选字段或别名直接提升为现行实现义务，可能导致当前代码提前绑定尚未批准的线格式语义。

如果 schema ratify 后不重新评估，可能遗漏协议线格式变更对后续集成、序列化及兼容性边界的影响。

### 若采纳需要谁批准

- H Owner：确认 schema 变更进入 BMCP 1.2.17 契约范围的前置条件。
- Architecture Owner：在 schema ratify 后确认四个 crate 是否存在需要调整的架构或实现边界。

## 未决项清单

| 编号 | 一句话 | 归属裁决方 | 阻塞什么 |
|---|---|---|---|
| C2 | append-only 是否必须在持久化引擎层强制执行，并与读取侧完整性校验互补。 | H Owner / Architecture Owner | SQLite 持久化不可变性要求及其跨模块实现基线。 |
| C3 | 消费者本地读取游标是否必须由 D 权威的 ProducerRegistrationHighWater 派生或绑定。 | D 权威（H Owner / Architecture Owner 确认关联边界） | 多生产者、多数据库场景下的 replay 边界及注册资格判定。 |
| C8 | brain-cli 退出码是否属于正式协议契约，或仅属于 CLI 实现细节。 | H Owner / Architecture Owner | 跨模块 CLI 退出码一致性及 CI、运维调用约定。 |
| C10 | `ownerSnapshot` / inventory epoch schema 变更在 ratify 后是否影响当前四个 crate。 | H Owner / Architecture Owner | BMCP 1.2.17 schema 线格式变更的后续实现范围评估。 |
