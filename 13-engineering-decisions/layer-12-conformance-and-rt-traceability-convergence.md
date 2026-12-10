---
document_metadata:
  domain: architecture
  role: reference
  steward: "Architecture Governance"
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
        - "Issue #3112; pure-architecture convergence only"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "收敛 Layer-12 验收索引、唯一裁决口径映射与 I-01..I-24 ↔ RT-01..RT-20 逐条双向追踪（#3112）。"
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
    canonical_status: Canonical
    canonical_scope: "Layer-12 conformance root and RT traceability convergence"
    canonical_scope_id: "architecture/layer-12-conformance-and-rt-traceability-convergence"
    canonical_scope_keywords:
      - layer-12
      - conformance
      - rt-traceability
      - verdict-crosswalk
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "13-engineering-decisions/layer-12-conformance-and-rt-traceability-convergence.md"
    en: "13-engineering-decisions/layer-12-conformance-and-rt-traceability-convergence.en.md"
    zh-CN: "13-engineering-decisions/layer-12-conformance-and-rt-traceability-convergence.md"
---
# Layer-12 一致性收敛入口、裁决口径映射与 `I-01`–`I-24` ↔ `RT-01..RT-20` 追踪契约（`#3112`）

> **关联 Issue：** `#3112`（父单 `#2620`，Umbrella `#1865`–`#1873`）
> **不变量锚点：** `I-01`–`I-24`（严格保持已冻结的 24 条架构不变量；严禁新增第 25 条不变量）

## 1. Layer-12 统一验收矩阵索引（四源收敛）

为消除治理文档、工程决策、对抗测试矩阵与 Layer-12 镜像之间的四头分裂（`#3112`），本 `13-engineering-decisions/` 下受控文档确立为 **Layer-12 规范收敛总索引**，在单一可追踪模型下绑定四处验收制品：

| 制品路径 | 在 Layer-12 中的职责 | 权威性与范围 |
|---|---|---|
| `13-engineering-decisions/layer-12-conformance-and-rt-traceability-convergence.md`（及 `.en.md`） | 规范 Layer-12 收敛总索引与 `I-01`–`I-24` 追踪（`#3112`） | 定义四源索引、统一裁决状态映射与 `I-01`–`I-24` ↔ `RT-01`–`RT-20` 双向追踪矩阵 |
| `docs/en/12-testing-and-acceptance/cross-module-conformance-guide.md`（及 `docs/zh-CN/...`） | `DOC-TEST-001` 一致性与故障注入指南 | 定义 `TC-01`–`TC-12`、证据标准与关键故障场景 |
| `13-engineering-decisions/rt-evidence-ledger.md`（及 `.en.md`） | 机读门禁 `RT-01`–`RT-20` 证据台账 | 将 `RT-01`–`RT-20` 映射至 `scripts/ci/rt_gates.json` 与 `scripts/ci/rt_contract.json` |
| `00-governance/implementation-evidence/2026-11-26-a-i-storage-acceptance-matrix.md` | 跨 Owner A–I 与 Storage/Consistency Gate A 验收矩阵 | 追踪各 Owner 代理处置与 Gate A 关闭条件 |
| `docs/architecture-convergence/ARCH-CONVERGENCE-001-ADVERSARIAL-TEST-MATRIX.md` | 历史对抗审查测试矩阵 | 信息性对抗场景清单，已归并映射至 `TC-01`–`TC-12` 与 `RT-01`–`RT-20` |

*顺序门禁说明：* `13-engineering-decisions/layer-12-testing-and-acceptance-governance.md` 与 `00-governance/implementation-evidence/2026-11-26-20-decision-acceptance-register.md` 由在途 PR `#3466` 独立治理，本交付保持 100% 零合并碰撞。

## 2. 统一裁决状态机映射（`DOC-TEST-001` ↔ `rt-evidence-ledger` ↔ `rt_contract.json`）

所有测试套件（`TC-01`–`TC-12`）与回归门禁（`RT-01`–`RT-20`）必须（MUST）遵守以下唯一、Fail-Closed 状态转换映射。完全阻塞且无证明为 `UNVERIFIED`；部分阻塞但有可复核部分证明为 `PARTIAL`；完整证明为 `PROVEN`；可复现失败反例为 `FAIL`。除完整证明对应的 `PROVEN` 外，所有状态均必须保持 `coverage_complete: false`：

| `DOC-TEST-001` 状态 | `rt-evidence-ledger` 判定 | `rt_contract.json` 状态 | 规范转换与关闭条件 |
|---|---|---|---|
| `TO_VALIDATE` | `UNVERIFIED` | `coverage_complete: false`（`UNVERIFIED`） | 候选设计或待审契约；严禁（MUST NOT）声称已执行或 `PROVEN` |
| `NOT_RUN` | `UNVERIFIED` | `coverage_complete: false`（`UNVERIFIED`） | 存在可执行测试或计划，但缺少精确 Head 运行证据 |
| `BLOCKED`（完全阻塞、无证明） | `UNVERIFIED` | `coverage_complete: false`（`UNVERIFIED`） | 必需依赖缺失且无有效部分证明；不得推断覆盖或质量结论 |\n| `BLOCKED`（部分阻塞、有部分证明） | `PARTIAL` | `coverage_complete: false`（`UNVERIFIED`） | 已有可复核的部分证明，但至少一项必需依赖/路径仍阻塞；明确记录缺口 |
| `FAIL`（可复现失败反例） | `FAIL` | `FAIL`（CI 门禁失败） | 存在可复现反例；若仅证明无效/同义反复而无反例，则保持 `UNVERIFIED`（如 `RT-08`） |
| `PASS`（部分套件） | `PARTIAL` | `coverage_complete: false`（`UNVERIFIED`） | 本地/单元测试通过，但仍有 ≥1 条不变量或生产路径证明未闭合 |
| `PASS`（全量不变量闭合） | `PROVEN` | `coverage_complete: true`（`PASS`） | 精确 Head 留存 `test result: ok.` 且全量映射不变量零跳测、零生产旁路 |

## 3. 核心不变量（`I-01`–`I-24`）↔ `RT-01..RT-20` 逐条双向可追踪覆盖矩阵

严格保持 `00-governance/architecture-invariants.md` 冻结的 24 条架构不变量（`I-01`–`I-24`，严禁新增第 25 条不变量），逐条映射至 `TC-01`–`TC-12`、`RT-01`–`RT-20`（或治理静态门禁）与可证伪纯架构验收判据（Rust 侧解冻仍由 `#2620` 追踪）：

| 不变量 | 冻结定义锚点（`architecture-invariants.md`） | 涉及层级 | 映射 `TC` 套件 | 映射 `RT` / 治理门禁 | 可证伪验收判据与当前台账缺口 |
|---|---|---|---|---|---|
| `I-01` | Brain 为规范记忆资产与所管理 Memory Context 的逻辑权威 | `03-memory-brain`、`06-memory-context` | `TC-04`、`TC-08` | `RT-01`、`RT-02`、`RT-03` | 单 UoW 权威提交与 D Authority 门控（`RT-01`/`RT-02`/`RT-03` `PARTIAL`） |
| `I-02` | Agent 不得定义或覆盖 Brain 内部记忆组织规则 | `07-agent-integration`、`03-memory-brain` | `TC-01`、`TC-04` | `RT-02`、`RT-15`、`RT-16` | 拒绝越权覆盖与未经授权直写（`RT-02`/`RT-15`/`RT-16` `PARTIAL`） |
| `I-03` | Brain 独立于特定 Agent 框架、LLM 或推理供应商 | `01-system-architecture`、`08-bmcp-protocol` | `TC-09`、`TC-11` | `RT-18`、`RT-19` | 协议解耦与 crate 依赖分层静态门禁（`RT-18`/`RT-19` `PARTIAL`） |
| `I-04` | Event、Memory、Fact、Entity、Relation 与 Evidence 为独立域概念 | `02-domain-model` | `TC-01`、`TC-10` | `RT-04`、`RT-05` | 四类 `Evidence` 私有构造与防篡改（`RT-04` `PROVEN`）；域游标隔离（`RT-05` `PARTIAL`） |
| `I-05` | 派生记忆保留溯源或显式记录溯源不可用原因 | `02-domain-model`、`04-memory-compiler` | `TC-10` | `RT-04`、`RT-17` | 不可变溯源与污点继承（`RT-04` `PROVEN`；`RT-17` 生产读接线 `PARTIAL`） |
| `I-06` | Intent、Plan、Prediction 与 Pending Action 不自动视作已达成结果或已验证事实 | `02-domain-model`、`07-agent-integration` | `TC-01`、`TC-10` | `RT-04`、`RT-18` | 意图/执行证据分离（`RT-04` `PROVEN`；`EffectParity` 运行时证明 `RT-18` `PARTIAL`） |
| `I-07` | 编辑 Memory Context 不直接变更 Canonical Memory | `06-memory-context`、`03-memory-brain` | `TC-08` | `RT-01`、`RT-09`、`RT-11` | Context 变更与 Canonical 提交隔离（`RT-01`/`RT-09`/`RT-11` `PARTIAL`） |
| `I-08` | 移除上下文条目不等价于遗忘或删除其 Canonical Memory | `06-memory-context`、`03-memory-brain` | `TC-06`、`TC-08` | `RT-03`、`RT-11`、`RT-12` | 上下文淘汰与物理遗忘路径正交（`RT-03`/`RT-11`/`RT-12` `PARTIAL`） |
| `I-09` | 上下文变更带版本并与基线版本或显式全量快照迁移绑定 | `06-memory-context` | `TC-05`、`TC-08` | `RT-05`、`RT-07`、`RT-11` | 版本游标与快照转换（`RT-05`/`RT-07`/`RT-11` `PARTIAL`） |
| `I-10` | 上下文投递仅在显式 Adapter 回执后才记为 `Applied` | `07-agent-integration`、`08-bmcp-protocol` | `TC-08`、`TC-09` | `RT-18` | `Applied` 回执与状态跃迁门禁（`RT-18` `PARTIAL`） |
| `I-11` | 上下文变更在已定义的推理上下文装配边界生效 | `06-memory-context`、`05-memory-runtime` | `TC-07`、`TC-08` | `RT-08`、`RT-09`、`RT-10`、`RT-11` | Stage 排序（`RT-08` 同义反复 `UNVERIFIED`）与装配等价（`RT-09`/`RT-10`/`RT-11` `PARTIAL`） |
| `I-12` | 记忆内容为不可信数据且永不获得系统/开发者指令权威 | `09-security-governance`、`06-memory-context` | `TC-11` | `RT-09`、`RT-10`、`RT-17` | 不可逆污点传播与提示边界隔离（`RT-09`/`RT-10`/`RT-17` `PARTIAL`） |
| `I-13` | Scope 与 Permission 显式且独立强制执行；保留 Agent、Task、Session 与环境隔离 | `09-security-governance`、`08-bmcp-protocol` | `TC-02`、`TC-11` | `RT-06`、`RT-15`、`RT-16` | `PermissionEpoch` 撤销与跨租户 Fail-Closed（`RT-06`/`RT-15`/`RT-16` `PARTIAL`） |
| `I-14` | 冲突声明不静默覆盖；溯源与消解历史保持可审计 | `02-domain-model`、`03-memory-brain` | `TC-04`、`TC-10` | `RT-01`、`RT-04`、`RT-05` | 冲突隔离与审计留痕（`RT-04` `PROVEN`；`RT-01`/`RT-05` `PARTIAL`） |
| `I-15` | 事件时间、记录时间与生效时间不混同 | `02-domain-model`、`05-memory-runtime` | `TC-05`、`TC-10` | `RT-05`、`RT-07` | 多维时间戳与水位转换保留（`RT-05`/`RT-07` `PARTIAL`） |
| `I-16` | 状态变更协议操作的重试在定义的幂等域内保持幂等 | `08-bmcp-protocol`、`05-memory-runtime` | `TC-03`、`TC-05` | `RT-05`、`RT-06`、`RT-18` | 7 维重放拒绝与幂等撤销（`RT-05`/`RT-06`/`RT-18` `PARTIAL`） |
| `I-17` | 上下文版本具有单一权威序列；并发变更通过显式并发控制串行化或消解 | `06-memory-context`、`10-storage-consistency` | `TC-04`、`TC-08` | `RT-01`、`RT-11` | 单 UoW 串行化与 `WriteLockBusy` 拒绝（`RT-01`/`RT-11` `PARTIAL`） |
| `I-18` | Adapter 回执证明协议层应用，不证明模型理解或行为依从 | `07-agent-integration`、`08-bmcp-protocol` | `TC-09`、`TC-11` | `RT-18` | 协议回执与语义依从边界分离（`RT-18` `PARTIAL`） |
| `I-19` | 上下文压缩保留源引用及在保留数据允许时展开细节的能力 | `06-memory-context` | `TC-08` | `RT-09`、`RT-17` | 压缩后溯源引用与污点保留（`RT-09`/`RT-17` `PARTIAL`） |
| `I-20` | 遗忘与保留治理按声明策略覆盖派生记录与二级表示 | `03-memory-brain`、`10-storage-consistency` | `TC-06` | `RT-02`、`RT-03`、`RT-12`、`RT-13`、`RT-14` | T1/T2 遗忘、防复活与 日志/索引/备份物理擦除（`RT-02`/`RT-03`/`RT-12`/`RT-13`/`RT-14` `PARTIAL`） |
| `I-21` | 子系统边界不隐含独立进程、服务或 Crate | `01-system-architecture` | `TC-12` | `RT-19`、`RT-20` | 14-crate DAG 分层与模块化单体拓扑验证（`RT-19`/`RT-20` `PARTIAL`） |
| `I-22` | 性能声明要求在声明的硬件、数据与负载下可复现测量 | `12-testing-and-acceptance`、`01-system-architecture` | `TC-12` | `RT-20` | `nt10.rs` 基准（3 项仍为 `unsupported`，`RT-20` `PARTIAL`） |
| `I-23` | 所有架构设计或语义变更须在同变更集包含中英文文档（受 `GOV-DOC-001` 约束） | `00-governance` | — | `GOV-DOC-001`（`check_bilingual_docs.py`） | 同 PR 中英双语变更集完整性门禁（`PASS`） |
| `I-24` | 架构文档验收要求双语语义一致、稳定标识一致、决策状态匹配与可追踪源版本 | `00-governance` | — | `GOV-DOC-002`（`check_source_revision_pointers.py`、`check_document_management.py`） | 双语语义/ID/状态/源版本一致性门禁（`PASS`） |

### 双向反向索引（`RT-01`–`RT-20` → `I-01`–`I-24`）

- `RT-01` → `I-01, I-07, I-14, I-17`；`RT-02` → `I-01, I-02, I-20`；`RT-03` → `I-01, I-08, I-20`；`RT-04` → `I-04, I-05, I-06, I-14`；`RT-05` → `I-04, I-09, I-14, I-15, I-16`
- `RT-06` → `I-13, I-16`；`RT-07` → `I-09, I-15`；`RT-08` → `I-11`；`RT-09` → `I-07, I-11, I-12, I-19`；`RT-10` → `I-11, I-12`
- `RT-11` → `I-07, I-08, I-09, I-11, I-17`；`RT-12` → `I-08, I-20`；`RT-13` → `I-20`；`RT-14` → `I-20`；`RT-15` → `I-02, I-13`
- `RT-16` → `I-02, I-13`；`RT-17` → `I-05, I-12, I-19`；`RT-18` → `I-03, I-06, I-10, I-16, I-18`；`RT-19` → `I-03, I-21`；`RT-20` → `I-21, I-22`
