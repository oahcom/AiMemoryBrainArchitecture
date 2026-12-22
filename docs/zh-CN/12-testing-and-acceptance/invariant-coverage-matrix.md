---
document_metadata:
  steward: "Architecture Governance"
  domain: testing-acceptance
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verification_note: "中文镜像已锚定至规范根目录 12-testing-and-acceptance/invariant-coverage-matrix.md（Issue #3112 AC-3）。"
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "12-testing-and-acceptance/invariant-coverage-matrix.md"
    en: "docs/en/12-testing-and-acceptance/invariant-coverage-matrix.md"
    zh-CN: null
---

# Layer-12 逐条不变量双向覆盖矩阵（`I-01..I-24` ↔ `TC-01..TC-12` ↔ `RT-01..RT-20`）

- 文档 ID：DOC-TEST-002
- 版本：1.1
- 关联 Issue：`#3112`（与 `#2620` 协同；纯架构契约，`0 crates/**`）
- 协调方：A — Principal Integration
- 参与方：Owners B/C/D/E/F/G/H/I、Architecture Governance、Testing/QA
- 源规范：[Layer-12 逐条不变量双向覆盖矩阵（规范源）](../../../12-testing-and-acceptance/invariant-coverage-matrix.md)
- 源版本：9c5414cbea61c2d8a03bee42e9c6282c402147ab
- 对应英文：[Layer-12 Bidirectional Invariant Coverage Matrix](../../en/12-testing-and-acceptance/invariant-coverage-matrix.md)
- 状态：`Draft` / `TO_VALIDATE`（纯架构可追踪性契约；不宣称任何未闭环 `RT` 为 `PROVEN` 或任何测试为 `PASS`）

## 1. 适用范围、权威层级与三轴裁决对齐

本文档闭环 Issue `#3112` AC-3，提供完整的逐条不变量双向可追踪覆盖矩阵，串联全部 24 条规范架构不变量（`00-governance/architecture-invariants.md` 中的 `I-01..I-24`）、全部 12 个跨模块一致性测试套件（`12-testing-and-acceptance/cross-module-conformance-guide.md` 即 `DOC-TEST-001` 中的 `TC-01..TC-12`）与全部 20 项运行时验收门禁（`13-engineering-decisions/rt-evidence-ledger.md`、`scripts/ci/rt_verdict_v2.py`、`scripts/ci/schemas/rt_verdict_v2.schema.json` 与 `scripts/ci/rt_gates_provenance.py` 中的 `RT-01..RT-20`；替代已在 `#4131` De-Rust 移除的 Rust 时代 `scripts/ci/rt_contract.json` 与 `scripts/ci/rt_gates.json`）。

1. **实时裁决单一权威源**：`RT-01..RT-20` 的实时 `coverage_complete` 布尔值、基线 SHA 与可执行门禁命令继续以 `13-engineering-decisions/rt-evidence-ledger.{md,en.md}`、`scripts/ci/rt_verdict_v2.py`、`scripts/ci/schemas/rt_verdict_v2.schema.json` 与 `scripts/ci/rt_gates_provenance.py` 为唯一权威源。本矩阵仅记录架构级双向追踪与可证伪闭环判据，不覆盖实时台账裁决。
2. **三轴裁决对齐**：遵循 `13-engineering-decisions/layer-12-testing-and-acceptance-governance.md`，每条验收项 MUST 在三个正交维度下评估：
   - **Axis 1（设计就绪态）**：`TO_VALIDATE` | `DESIGN_FROZEN`。
   - **Axis 2（执行与证据完整性）**：`NOT_RUN` | `BLOCKED` | `FAIL` | `PASS`。
   - **Axis 3（证明深度）**：`UNVERIFIED` | `TESTED` | `DST_CHECKED` | `PROVEN`（既有台账中的 `PARTIAL` 过渡映射为 `TESTED`；仅当 `DESIGN_FROZEN` + 满足 `AV-01..AV-06` 的 `PASS` + `coverage_complete == true` 且具备形式化与 DST 双钥匙证据时方可晋升 `PROVEN`）。
3. **未映射、已规划与同义反复 Fail-Closed 规则**：任何缺少显式 `TC-*` 或 `RT-*` 映射、仅映射到已规划纯架构门禁（`RT-21..RT-23`，尚未登记于 `rt-evidence-ledger` 或 `rt_verdict_v2.py`）、或仅映射到同义反复测试（如 `RT-08`）的不变量，在下方可证伪纯架构判据获得可执行证据满足前，MUST 维持 `UNVERIFIED` / `PLANNED_UNVERIFIED` / `NON_RT_DESIGN_ONLY`。

## 2. 正向矩阵：`I-01..I-24` → 层级（01–10 / 治理）→ `TC-01..TC-12` → `RT-01..RT-20` 与可证伪闭环判据

| 不变量 | 规范摘要（`00-governance/architecture-invariants.md`） | 涉及层级（01–10 / 治理） | 负责 Owner | 关联 `TC-*` | 关联 `RT-*` / CI 门禁 | 覆盖分类 | 未闭环/不可测项的可证伪纯架构验收判据 |
|---|---|---|---|---|---|---|---|
| `I-01` | Brain 是规范记忆资产与其所管理内存上下文的逻辑权威 | 01, 03, 06, 10 | A, D, G | `TC-04`, `TC-05`, `TC-08` | `RT-01`, `RT-02`, `RT-03` | `RT_PARTIAL` | 若任一非 Brain/非 D 模块在 `ActiveWriteTx` 外篡改规范状态或私自签发权威游标/围栏，或 `AdmissionLedgerPort` 绕过 7-Port UoW，即判伪。 |
| `I-02` | Agent 不得定义或覆盖 Brain 内部记忆组织规则 | 01, 07, 08 | A, C, H | `TC-01`, `TC-11` | `RT-15`, `RT-18` | `RT_PARTIAL` | 若 Agent Payload 或请求头能覆盖内部存储模式、组织策略或主体身份（`TransportContext` 必须覆盖 `params.principal_id`），即判伪。 |
| `I-03` | Brain 独立于任何特定 Agent 框架、LLM 或推理供应商 | 01, 04, 07, 08 | A, C, E, H | `TC-11`, `TC-12` | `RT-18`, `RT-19`, `RT-20` | `RT_PARTIAL` | 若任一核心 crate（`01..06`、`10`）引入供应商 SDK/框架或违反全工作区依赖图隔离（`crate-layering` + `RT-19`/`RT-20`），即判伪。 |
| `I-04` | Event、Memory、Fact、Entity、Relation 与 Evidence 为独立领域概念 | 02 | B | `TC-01`, `TC-10` | `RT-04`（仅 Evidence；其余非 RT） | `RT_PROVEN_PARTIAL_GAP` | `RT-04` 已证 Evidence 不可伪造；若 Event/Memory/Fact/Entity/Relation 在未获批准 ADR 及 `TC-01` 负向类型混淆测试前可静默跨界强转，即判伪。 |
| `I-05` | 每条派生记忆保留至源证据的溯源，或显式记录溯源不可用原因 | 02, 04, 05 | B, D, E | `TC-01`, `TC-04`, `TC-10` | `RT-04`（仅 Evidence；谱系非 RT） | `RT_PARTIAL` | 若任一编译/派生记忆在缺少可验证 `Evidence` 引用或显式 `provenance_unavailable_reason` 时提交成功，或在压缩/合并后谱系断裂，即判伪。 |
| `I-06` | 意图、计划、预测与待执行动作不得自动视为已完成结果或已验证事实 | 02, 04 | B, E | `TC-01`, `TC-03`, `TC-10` | `RT-21`（已规划 / `TO_VALIDATE`；`GATE-COMP-01` / `TC-03`） | `PLANNED_UNVERIFIED` | 若未执行意图、计划或预测在缺少显式结果证据事件时被提升为 `VerifiedFact` 或 `CompletedOutcome`（`AF-04-PLAN-NO-PROMOTE`），即判伪。 |
| `I-07` | 编辑 Memory Context 不得直接变更 Canonical Memory | 03, 06 | D, G | `TC-04`, `TC-08` | `RT-01`, `RT-08`, `RT-09`, `RT-10` | `RT_UNVERIFIED_TAUTOLOGY` | 若上下文编辑/投影/压缩导致存储中规范记忆行发生变更即判伪；须替换同义反复 `RT-08` 并增加上下文变更前后规范哈希等值断言。 |
| `I-08` | 移除上下文条目不等同于遗忘或删除其规范记忆 | 03, 06, 10 | D, G, I | `TC-06`, `TC-08` | `RT-11`, `RT-12` | `RT_PARTIAL` | 若上下文驱逐或尾部轮转（`RT-11`）触发规范遗忘/删除或推进 `ForgetFenceGeneration`，或移除后规范读取失败，即判伪。 |
| `I-09` | 上下文变更须版本化，并绑定基线版本或显式全量快照切换 | 06 | G | `TC-05`, `TC-08` | `RT-08`, `RT-10`, `RT-11` | `RT_UNVERIFIED_TAUTOLOGY` | 若过期 `base_version` 的 `ChangeSet` 未被拒绝或协调即生效，或全量快照切换未产生显式单调版本跃迁，即判伪。 |
| `I-10` | 上下文投递仅在显式 Adapter 确认后方为 `Applied` | 06, 07 | G, H, C | `TC-08`, `TC-09` | `RT-22`（已规划 / `TO_VALIDATE`；`TC-09`） | `PLANNED_UNVERIFIED` | 若 Brain 在下发/投递时即标为 `Applied`，而未收到绑定精确最终提交请求摘要的 Adapter `AppliedAttestation`，即判伪。 |
| `I-11` | 上下文变更在已定义的推理上下文装配边界生效 | 06, 07 | G, C, H | `TC-08`, `TC-09`, `TC-11` | `RT-08`, `RT-09`, `RT-10`, `RT-11` | `RT_UNVERIFIED_TAUTOLOGY` | 若轮中或装配中途的变更泄漏至在途 Prompt，或 `RT-08..RT-11` 缺乏运行时 Prompt 装配与 Provider Wire 端到端边界证明，即判伪。 |
| `I-12` | 记忆内容属于不可信数据，永不获得系统/开发者指令权限 | 06, 07, 08, 09 | C, H, I | `TC-02`, `TC-11` | `RT-17`, `RT-18` | `RT_PARTIAL` | 若不可信记忆字节逃逸受管数据区域进入系统/开发者指令角色、在压缩/缓存中丢失污点标记（`RT-17`）或绕过 `OutputTaintPolicy`（`RT-18`），即判伪。 |
| `I-13` | Scope 与权限显式且独立强制执行；保持 Agent、任务、会话与环境隔离 | 02, 05, 08, 09 | I, B, F, H | `TC-02`, `TC-07` | `RT-05`, `RT-06`, `RT-15`, `RT-16` | `RT_PARTIAL` | 若跨用户/Agent/任务/会话/环境查询泄漏内容、数量或存在性，或 `bmcp-server` 生产读路径绕过 `VerifiedReadAuthority` 并硬编码 `signature_status: Unchecked`，即判伪。 |
| `I-14` | 冲突主张不得静默覆盖；溯源与裁决历史须保持可审计 | 02, 03, 04 | B, D, E | `TC-01`, `TC-04`, `TC-10` | `RT-01`, `RT-04` | `RT_PARTIAL` | 若两条不同证据的冲突主张原地覆盖而未生成保留双方溯源链的可审计冲突/替代记录，即判伪。 |
| `I-15` | 事件时间、记录时间与有效时间不得混淆 | 02, 04, 05 | B, E, F | `TC-03`, `TC-05`, `TC-10` | `RT-05`, `RT-07` | `RT_PARTIAL` | 若按 `valid_at` 查询/过滤仅按 `recorded_at` 或 `event_time` 排序返回，或回溯补录事件破坏单调游标/水位推进，即判伪。 |
| `I-16` | 改变状态的协议操作在定义幂等范围内重试须保持幂等 | 03, 04, 08, 10 | D, E, H | `TC-03`, `TC-04` | `RT-01`, `RT-05`, `RT-18` | `RT_PARTIAL` | 若重放同一幂等键产生重复规范副作用，或相同幂等键携带不同 Payload 摘要却执行成功而非 Fail-Closed 冲突拒绝，即判伪。 |
| `I-17` | 上下文版本具有唯一权威序列；并发变更须串行化或以显式并发控制解决 | 06, 10 | G, D | `TC-05`, `TC-08` | `RT-01`, `RT-05`, `RT-08` | `RT_UNVERIFIED_TAUTOLOGY` | 若基于同一 `base_version` 的两个并发 `ChangeSet` 同时写入成功或产生分叉历史序，即判伪；须补齐非同义反复 CAS 与 `RT-08` 阶段转换测试。 |
| `I-18` | Adapter 确认仅证明协议级应用，不证明模型理解或行为合规 | 07, 08 | C, H | `TC-09`, `TC-11` | `RT-23`（已规划 / `TO_VALIDATE`；`TC-09`, `TC-11`） | `PLANNED_UNVERIFIED` | 若任一 API/Schema/证明契约将 `AppliedAttestation` 夸大为模型语义理解或下游行为合规宣称，即判伪。 |
| `I-19` | 上下文压缩在保留数据允许时须保留源引用及详情展开能力 | 06, 09 | G, B, I | `TC-08`, `TC-10` | `RT-09`, `RT-11`, `RT-17` | `RT_PARTIAL` | 若压缩后条目丢失未遗忘记录的规范源指针、在允许条件下无法重新展开、或反而展开了已遗忘/已撤销记录，即判伪。 |
| `I-20` | 遗忘与保留治理须按声明策略覆盖派生记录与二级表示 | 03, 04, 05, 06, 09, 10 | D, F, G, I | `TC-05`, `TC-06`, `TC-07` | `RT-02`, `RT-03`, `RT-06`, `RT-07`, `RT-12`, `RT-13`, `RT-14` | `RT_PARTIAL` | 若已遗忘目标仍可通过 FTS5、向量索引、缓存、WAL/SHM/备份恢复或擦除中途 OS 崩溃重启被读出，或 `bmcp-server` 生产读/遗忘路径绕过 `VerifiedReadAuthority`，即判伪。 |
| `I-21` | 子系统边界不意味着必须拆分为独立进程、服务或 crate | 01, 10 | A, D, E | `TC-12`（分层/DAG） | `RT-19`, `RT-20` | `RT_PARTIAL` | 若架构分层在进程内 Trait Port 即可满足处强制跨进程 RPC，或 `memory-compiler` 保留 `rusqlite` 直连（`RT-19`）或破坏 14-Crate DAG（`RT-20`），即判伪。 |
| `I-22` | 性能宣称必须在声明的硬件、数据与工作负载下提供可复现测量 | 01, 05, 10, 12 | Engineering, A | `TC-12` | `RT-13`, `RT-20` | `RT_PARTIAL` | 若吞吐/延迟/预算宣称省略硬件配置、语料/种子、并发度或百分位算法，或 `nt10.rs` 在长读 WAL、T2 清理延迟或崩溃恢复上仍报 `ScenarioOutcome::unsupported`，即判伪。 |
| `I-23` | 每次架构设计或语义架构变更必须在同一变更集内包含中英文文档 | 00-governance | A, Architecture Governance | `NONE`（GOV-DOC-001） | `NONE`（`scripts/check_bilingual_docs.py`） | `CI_GOVERNANCE_GATE` | 若任一 PR 修改规范根目录 `.md` 文档而未在同一变更集更新对应中英文配对件（或合规限期 `STALE` 例外），即判伪。 |
| `I-24` | 架构文档验收要求双语语义对等、稳定标识对等、决策状态一致与可追溯源版本 | 00-governance | A, Architecture Governance | `NONE`（GOV-DOC-001/002） | `NONE`（`check_document_management.py`, `check_source_revision_pointers.py`） | `CI_GOVERNANCE_GATE` | 若中英文镜像 `decision_status` 不一致、`Source revision`/`源版本` 陈旧或非 40 位 blob SHA、有根文档仍标 `NO_AUTHORITATIVE_SOURCE` 或规范 ID/约束偏离，即判伪。 |

### 2.1 Issue `#3112` 重点跨层不变量可证伪验收映射

为直接闭环 Issue `#3112` 显式指出的三类跨层验收断层，以下复合验收判据将 01–10 层核心契约逐条绑定至 Layer-12 `TC-*` 与 `RT-*` 门禁：

| 跨层不变量主题 | 锚定不变量 | 涉及层级 | 映射 `TC-*` / `RT-*` | 可证伪纯架构验收判据 |
|---|---|---|---|---|
| **跨层 Forget 防回流（Anti-Resurrection）** | `I-08`, `I-20` | 03, 04, 05, 06, 09, 10 | `TC-05`, `TC-06`, `TC-07` / `RT-02`, `RT-03`, `RT-12`, `RT-13`, `RT-14` | 若已遗忘目标仍可通过 FTS5、向量索引、缓存回填、Context 展开、WAL/SHM/备份恢复或中途崩溃恢复被读取/重建，或 Context 移除错误推进 `ForgetFenceGeneration`，即判伪。 |
| **`PermissionEpoch` 撤销传播** | `I-13`, `I-20` | 02, 05, 06, 08, 09 | `TC-02`, `TC-07`, `TC-08` / `RT-05`, `RT-06`, `RT-15`, `RT-16` | 若已撤销权限仍放行排队/租约任务、返回缓存/索引数据，或 `bmcp-server` 生产读路径绕过 `VerifiedReadAuthority` 接受过期 `PermissionEpoch`，即判伪。 |
| **跨分区 Snapshot 共同切面** | `I-15`, `I-20` | 03, 05, 10 | `TC-05`, `TC-07` / `RT-05`, `RT-07` | 若跨分区读取观测到不同水位线的撕裂快照、将 zero-generation 水位转为非 `unknown` 状态，或在分区边界丢失 gap 语义，即判伪。 |

## 3. 反向矩阵 1：`TC-01..TC-12` → `I-01..I-24` 与 `RT-01..RT-20`

| 套件 | 负责 Owner | 覆盖不变量（`I-*`） | 关联 `RT-*` 门禁 | 纯架构退出门槛 |
|---|---|---|---|---|
| `TC-01` 领域身份和引用 | B | `I-02`, `I-04`, `I-05`, `I-06`, `I-14` | `RT-04`, `RT-21`（已规划 / `TO_VALIDATE`；非 Evidence 待补） | 全部领域实体/事实/主张身份 ADR 获批，且非强转与不可变版本解析测试可执行。 |
| `TC-02` Scope/身份/权限 | I | `I-12`, `I-13` | `RT-06`, `RT-15`, `RT-16` | `bmcp-server` 生产读写路径接入 `VerifiedReadAuthority`，拒绝伪造 Payload 身份且零跨租户泄漏。 |
| `TC-03` Event Accepted/Idempotency | E | `I-06`, `I-15`, `I-16` | `RT-21`（已规划 / `TO_VALIDATE`；`GATE-COMP-01`） | Event 与可恢复编译意图持久化、幂等重试、摘要冲突拒绝与 `AF-04-PLAN-NO-PROMOTE` 端到端验证通过。 |
| `TC-04` Canonical Commit/Revision/Lifecycle | D | `I-01`, `I-05`, `I-07`, `I-14`, `I-16` | `RT-01`, `RT-02` | 单 `SqliteUnitOfWork`（`ActiveWriteTx`）覆盖含 `AdmissionLedgerPort` 在内的全部 7 个 Port 并具备失败原子回滚。 |
| `TC-05` Typed Cursor/Watermark | D / E / G / A | `I-01`, `I-09`, `I-15`, `I-17`, `I-20` | `RT-02`, `RT-05`, `RT-07` | 零跨命名空间游标强转；D 唯一签发 `CanonicalCommitCursor` 与 `ForgetFence`；zero-generation 保持 `unknown`。 |
| `TC-06` Forget/Anti-resurrection | I | `I-08`, `I-20` | `RT-02`, `RT-03`, `RT-12`, `RT-13`, `RT-14` | T1 在线遗忘、T2 物理擦除、备份恢复门控与跨进程 OS 崩溃擦除恢复均零复活派生物。 |
| `TC-07` Retrieval Freshness/Cache | F | `I-13`, `I-20` | `RT-03`, `RT-06`, `RT-07`, `RT-16` | 多分区水位边界、`PermissionEpoch`/`ForgetFenceGeneration` 缓存失效与零 `Unchecked` 生产绕过。 |
| `TC-08` Context CAS/Reconciliation/Delivery | G | `I-01`, `I-07`, `I-08`, `I-09`, `I-10`, `I-11`, `I-17`, `I-19` | `RT-08`, `RT-09`, `RT-10`, `RT-11`, `RT-22`（已规划 / `TO_VALIDATE`） | 替换同义反复 `RT-08`；证明 CAS 串行化、混合污点三策略缓存等价（`RT-10`）与运行时/Wire 装配（`RT-09`、`RT-11`）。 |
| `TC-09` Applied Final-request Attestation | H | `I-10`, `I-11`, `I-18` | `RT-22`, `RT-23`（已规划 / `TO_VALIDATE`） | `Applied` 状态严格绑定最终提交请求的 Adapter 证明，且不宣称模型理解。 |
| `TC-10` Provenance/Lifecycle/Temporal | B | `I-04`, `I-05`, `I-06`, `I-14`, `I-15`, `I-19` | `RT-04`, `RT-21`（已规划 / `TO_VALIDATE`；时间/谱系待补） | 三时间轴（`event_time`、`recorded_at`、`valid_at`）分离、冲突历史保留与压缩源指针保留均获证明。 |
| `TC-11` Adapter/Security Prompt Boundary | C | `I-02`, `I-03`, `I-11`, `I-12`, `I-18` | `RT-17`, `RT-18`, `RT-23`（已规划 / `TO_VALIDATE`） | 不可信记忆严格限制在受管数据区；`OutputTaintPolicy` 与 `EffectParity` 在实时 Adapter/BMCP 链路获证。 |
| `TC-12` Workload/Performance | Engineering | `I-03`, `I-21`, `I-22` | `RT-13`, `RT-19`, `RT-20` | 完整 14-Crate DAG、`memory-compiler` 去存储解耦与 `nt10.rs` 在声明硬件/语料下零 `ScenarioOutcome::unsupported`。 |

## 4. 反向矩阵 2：`RT-01..RT-20` → `I-01..I-24`、`TC-01..TC-12` 与未闭环项可证伪判据

De-Rust（`#4131`）前的历史实时覆盖汇总锚定至 `13-engineering-decisions/rt-evidence-ledger.md` 与 `scripts/ci/schemas/rt_verdict_v2.schema.json`（`/20` 基线分母保持不变）：**1/20 `coverage_complete=true`（`RT-04`）**、**18/20 `PARTIAL`**、**1/20 `UNVERIFIED` 同义反复（`RT-08`）**。下方追加的已规划纯架构门禁 `RT-21..RT-23`（`PLANNED_UNVERIFIED` / `TO_VALIDATE`）仅作追踪用途，**尚未登记**于 `rt-evidence-ledger` 与 `scripts/ci/rt_verdict_v2.py`。

| RT 编号 | 台账 / 裁决状态（`rt-evidence-ledger.md`） | 覆盖不变量（`I-*`） | 关联 `TC-*` | 未闭环缺口的可证伪纯架构闭环判据（与 `#2620` 协同） |
|---|---|---|---|---|
| `RT-01` | `PARTIAL`（`coverage_complete=false`） | `I-01`, `I-07`, `I-14`, `I-16`, `I-17` | `TC-04` | 在 `AdmissionLedgerPort` 仍用独立 `with_immediate_tx` 而非共享 7-Port `ActiveWriteTx`、或仍以 `SqliteVectorIndex::set_watermark` 充当第 7 Port 时判伪。 |
| `RT-02` | `PARTIAL`（`coverage_complete=false`） | `I-01`, `I-20` | `TC-04`, `TC-05`, `TC-06` | 若任一生产 raw FTS 写路径可绕过 D Authority 门控或自授权 `canonical_forget_fences`，即判伪。 |
| `RT-03` | `PARTIAL`（`coverage_complete=false`） | `I-01`, `I-20` | `TC-06`, `TC-07` | 在 `bmcp-server` 生产 `[dependencies]` 未依赖 `memory-runtime` 或 `sqlite_memory_read.rs` 绕过 `VerifiedReadAuthority` 硬编码 `signature_status: Unchecked` 时判伪。 |
| `RT-04` | `PROVEN`（`coverage_complete=true`） | `I-04`, `I-05`, `I-14` | `TC-01`, `TC-10` | 四类 Evidence 结构体的私有构造、serde 拒绝与篡改拒绝已闭合；一旦引入公开构造器或未校验反序列化即重新判伪。 |
| `RT-05` | `PARTIAL`（`coverage_complete=false`） | `I-13`, `I-15`, `I-16`, `I-17` | `TC-05` | 在 `bmcp-server` 生产读路径绕过 `VerifiedReadAuthority` 或接受跨域游标/纪元重放时判伪。 |
| `RT-06` | `PARTIAL`（`coverage_complete=false`） | `I-13`, `I-20` | `TC-02`, `TC-07` | 在 `bmcp-server` 生产读路径未接入 `VerifiedReadAuthority` 以拦截撤销后过期 `PermissionEpoch` 时判伪。 |
| `RT-07` | `PARTIAL`（`coverage_complete=false`） | `I-15`, `I-20` | `TC-05`, `TC-07` | 若 zero-generation 水位转为非 `unknown` 状态，或多分区快照边界断言未能保留 gap，即判伪。 |
| `RT-08` | `UNVERIFIED`（`coverage_complete=false`，`#4465` 替换规范已定义） | `I-07`, `I-09`, `I-11`, `I-17` | `TC-08` | 在 `rt_08_history_ordering.rs` 仍仅断言 `history == history.clone()` 而未调用生产 Stage 转换函数时判伪；替换规范验收标准 MUST：(1) 将多轮历史传入生产 Stage 转换并断言严格排序不变量；(2) 断言转换前后规范哈希严格一致（`I-07`）；(3) 断言并发 `base_version` 下 CAS 拒绝（`I-09`/`I-17`）；(4) 断言装配中途零泄漏（`I-11`）。下游实现执行仍为 `TO_VALIDATE`。 |
| `RT-09` | `PARTIAL`（`coverage_complete=false`） | `I-07`, `I-11`, `I-19` | `TC-08` | 若 `ThinkingView` 隔离与摘要失效未在生产渲染与投影路径获得端到端绑定证明，即判伪。 |
| `RT-10` | `PARTIAL`（`coverage_complete=false`） | `I-07`, `I-09`, `I-11` | `TC-08` | 在混合污点批次（同批含 `clean` + `untrusted`）未于运行时 E2E 装配中证明三档缓存策略语义等价前判伪。 |
| `RT-11` | `PARTIAL`（`coverage_complete=false`） | `I-08`, `I-09`, `I-11`, `I-19` | `TC-08` | 在整轮 `ConversationTurn` 尾部轮转与 `ToolCall`/`ToolResult` 配对未于运行时 Prompt 装配及 Provider Wire E2E 测试中获证前判伪。 |
| `RT-12` | `PARTIAL`（`coverage_complete=false`） | `I-08`, `I-20` | `TC-06` | 在 `bmcp-server`/runtime 端到端在线 T1 Forget 未实现不等待 `VACUUM` 或全局断连的实证前判伪。 |
| `RT-13` | `PARTIAL`（`coverage_complete=false`） | `I-20`, `I-22` | `TC-06`, `TC-12` | 在 `nt10.rs` 对生产长读 WAL 竞争与 T2 物理清理延迟基准仍报 `ScenarioOutcome::unsupported` 时判伪。 |
| `RT-14` | `PARTIAL`（`coverage_complete=false`） | `I-20` | `TC-06` | 在跨进程 OS 崩溃中途擦除恢复未证明 WAL/SHM/Journal/Backup/Snapshot 零明文残留与幂等重启前判伪。 |
| `RT-15` | `PARTIAL`（`coverage_complete=false`） | `I-02`, `I-13` | `TC-02` | 在 `bmcp-server` 生产读路径仍绕过 `VerifiedReadAuthority` 或硬编码 `Unchecked` 而非端到端绑定 `TransportContext` 身份时判伪。 |
| `RT-16` | `PARTIAL`（`coverage_complete=false`） | `I-13` | `TC-02`, `TC-07` | 在 `bmcp-server` 生产读路径仍直连存储而非经由 `VerifiedReadAuthority` 强制执行 Fail-Closed 跨租户授权时判伪。 |
| `RT-17` | `PARTIAL`（`coverage_complete=false`） | `I-12`, `I-19` | `TC-11` | 在生产读路径绕过 `VerifiedReadAuthority` 或完整压缩/摘要链路缺乏不可逆污点传播 E2E 证明时判伪。 |
| `RT-18` | `PARTIAL`（`coverage_complete=false`） | `I-02`, `I-03`, `I-12`, `I-16` | `TC-11` | 在 `rt_18_catalog_parity.rs` 仍输出超范围 `RT18_EIGHT_PARITY_DIMENSIONS_PASS` 且缺失 `OutputTaintPolicy` 与 `EffectParity` 运行时证明时判伪。 |
| `RT-19` | `PARTIAL`（`coverage_complete=false`） | `I-03`, `I-21` | `TC-12` | 若 `memory-compiler` 重新引入 `rusqlite` 或 `default = ["sqlite"]`，或在 Rust 解冻后未通过全工作区编译与依赖复核，即判伪。 |
| `RT-20` | `PARTIAL`（`coverage_complete=false`） | `I-03`, `I-21`, `I-22` | `TC-12` | 在 `nt10.rs` 仍保留 3 项 `ScenarioOutcome::unsupported`（长读 WAL、T2 清理延迟、崩溃恢复）或缺乏强制全量 CI 门禁时判伪。 |
| `RT-21` | `PLANNED_UNVERIFIED`（`coverage_complete=false`，`TO_VALIDATE`） | `I-06` | `TC-01`, `TC-03`, `TC-10` | 若未执行意图、计划或预测在缺少显式结果证据事件时被提升为 `VerifiedFact` 或 `CompletedOutcome`（`GATE-COMP-01` / `AF-04-PLAN-NO-PROMOTE`），即判伪。 |
| `RT-22` | `PLANNED_UNVERIFIED`（`coverage_complete=false`，`TO_VALIDATE`） | `I-10` | `TC-08`, `TC-09` | 若 Brain 在下发/投递时即标为 `Applied`，而未收到绑定精确最终提交请求摘要的 Adapter `AppliedAttestation`，即判伪。 |
| `RT-23` | `PLANNED_UNVERIFIED`（`coverage_complete=false`，`TO_VALIDATE`） | `I-18` | `TC-09`, `TC-11` | 若任一 API/Schema/证明契约将 `AppliedAttestation` 夸大为模型语义理解或下游行为合规宣称，即判伪。 |

## 5. 非声明边界（Non-Claims）与纯架构约束

- 本文档为 `NORMATIVE_ROOTS` 规范根（`12-testing-and-acceptance/invariant-coverage-matrix.md`）的中文镜像，当前 `decision_status: Draft`、`verification_status: Unverified`，待 Owner A 与 Owners B–I 签批，不构成人工 Owner 批准。
- 本契约严格遵守 `0 crates/**`，未修改任何 Rust 代码、CI 运行时测试契约（`scripts/ci/rt_*`）或 PR `#3466` 修改的文件。
- 本文档不宣称任何未闭环 `RT` 已达 `PROVEN`，亦不宣称任何测试套件已达 `PASS`；实时执行态与覆盖态继续以 `13-engineering-decisions/rt-evidence-ledger.{md,en.md}`、`scripts/ci/rt_verdict_v2.py`、`scripts/ci/schemas/rt_verdict_v2.schema.json` 与 `scripts/ci/rt_gates_provenance.py` 为唯一权威源。
