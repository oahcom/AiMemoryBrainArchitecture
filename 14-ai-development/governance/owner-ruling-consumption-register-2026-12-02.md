---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: reference
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# 所有者裁决消费登记表 — 2026-12-02

## 目的与权限边界

本登记表记录仓库工作与证据对四项所有者（Owner）裁决的有限、既已存在的消费情况。它仅作为可追溯性参考。

本登记表不批准、不追认、也不修订任何裁决。它不主张任何裁决已被完整实现。所谓"已记录消费"，仅指所标识的工作或证据在所述边界内使用了裁决的特定部分。

下列证据路径指出支撑每条记录的资料库产物。凡该产物记录的是计划、候选依据或测试，而非已合并的实现，本登记表一并保留该限制。

## 1. BMCP 1.2.17 状态裁决

- decision_stem:
  `OWNER-RULING-bmcp-1217-status-2026-12-01`

- applied_scope:
  - §2.3 —— 状态更正的目标，及其与已发布的 `DECIDED` 主张之间的区别。
  - §3.4 —— BMCP 1.2.17 仅可作为第一阶段（Phase 1）的对照基线；这并不使其成为已批准或规范性的基线。

- applied_result:
  `AID-2026-908` 的会话证据将该裁决记录为候选依据，并明确区分"已发布的裁决"与"已合并或经独立接受的权威"。该工作使用了该裁决有限的状态区分：BMCP 1.2.17 仅被视为第一阶段的对照基线，而非有争议的 `DECIDED` 主张成立之证明。

- evidence:
  - `14-ai-development/work-items/AID-2026-908/session-evidence.md`
  - `14-ai-development/work-items/AID-2026-908/authority-status-register.md`

- not_covered:
  - 本记录不确立该裁决已合并进 `main`。
  - 本记录不确立所有者对 BMCP 1.2.17 的批准。
  - 本记录不主张所有下游文档或消费方均已迁移至该裁决。
  - 本记录不主张整个 ADR 已被实现。

## 2. BMCP 符合性主张裁决

- decision_stem:
  `OWNER-RULING-bmcp-conformance-claims-2026-12-01`

- applied_scope:
  - §1.5 与 §3.4，仅限于生成式规范表的来源绑定边界：生成的 Rust 规范表必须与权威的 BMCP 1.2.17 JSON Schema 保持绑定，且生成的消息类型序列必须与其声明的常量保持一致。

- applied_result:
  `AID-2026-921` 恢复了 schema 漂移的回归覆盖。其测试将内嵌 schema 与权威来源 schema 进行比对，并校验生成的分支消息类型序列与公开的消息类型常量一致。这是对该裁决狭窄的"来源绑定与生成表一致性"边界的消费；并非一般性的符合性认证。

- evidence:
  - `14-ai-development/work-items/AID-2026-921/manifest.yaml`
  - `crates/bmcp-protocol/tests/unified_1_2_17_schema_drift.rs`
  - `crates/bmcp-protocol/src/unified_1_2_17_specs.rs`
  - `crates/bmcp-protocol/tools/gen_branch_specs.py`

- not_covered:
  - 这不确立运行时的完整递归 JSON Schema 校验。
  - 这不确立每一条 BMCP 符合性主张或夹具均已获独立验证。
  - 这不主张 AID-2026-921 已获独立评审或所有者接受。
  - 这不主张整个 ADR 已被实现。

## 3. BMCP 存储契约缺口裁决

- decision_stem:
  `OWNER-RULING-bmcp-storage-contract-gaps-2026-12-01`

- applied_scope:
  - §1 第 2 项 —— PostgreSQL 原生证据必须被显式表示；不得以 SQLite 内部值替代 PostgreSQL 原生证据。
  - §2.2 —— 相应的存储计划依赖与实现顺序。
  - §1 第 10 项 —— SC-18 的故障转移、备份与恢复责任边界。

- applied_result:
  `AID-2026-908` 的会话证据在存储补丁计划中记录了这些裁决约束。特别是，此前被阻塞的计划行，在对 PostgreSQL 原生证据显式采用 `NOT_APPLICABLE` 处理并满足所述依赖后，已被记录为可执行。这是在计划层面消费这些约束的证据；其本身并不证明每一项由此产生的存储行为均已交付或通过验收。

- evidence:
  - `14-ai-development/work-items/AID-2026-908/session-evidence.md`
  - `14-ai-development/work-items/AID-2026-908/implementation-patch-plan.md`

- not_covered:
  - 这不主张所有 PostgreSQL 原生证据路径均已实现。
  - 这不主张 SC-18 已具备完整的端到端故障转移与恢复验收证据。
  - 这不主张所有存储契约缺口均已关闭。
  - 这不主张整个 ADR 已被实现。

## 4. 门禁死锁裁决

- decision_stem:
  `OWNER-RULING-gate-deadlocks-2026-12-01`

- applied_scope:
  - §1(A) 与 §1.3 —— 历史失败债务台账的边界：历史失败记录在独立台账中，以指定的
    事件标识为键；现有的"只减不增"基线保持不变，CI 只读取台账而不修改它。

- applied_result:
  `AID-2026-926` 实现了独立的 `RED_REQUIRED_MERGE` 历史债务台账，以及对应的只读扣减行为。现有的"只减不增"基线原样保留。这是对该裁决中台账特定部分的消费，并非"所有门禁死锁补救措施或裁决每一节均已实现"的证据。

- evidence:
  - `14-ai-development/work-items/AID-2026-926/manifest.yaml`
  - `14-ai-development/work-items/AID-2026-926/session-evidence.md`
  - `scripts/ci/baselines/red-required-merges-debt.json`
  - `scripts/ci/check_red_required_merges.py`
  - `scripts/ci/test_red_required_merges_debt.py`

- not_covered:
  - 这不主张 §1(A) 与 §1.3 之外的其他章节或工作流已被实现。
  - 这不主张所有门禁死锁均已消除。
  - 这不主张债务台账改变了原始基线。
  - 这不主张整个 ADR 已被实现。

## 5. V3 架构冻结契约

- decision_stem:
  `architecture-freeze-v3-contract`

- applied_scope:
  - §1 — 本契约作为 `#2180`–`#2186` 后续执行与 `RT-01`–`RT-20` 验收的规范性依据；
    这里只消费它作为仓内可核验载体的来源绑定作用。

- applied_result:
  `AID-2026-952` 的工作项清单把 V3 冻结契约（外部来源
  `ARCH_FREEZE_2180_2186_V3`，仓内载体
  `13-engineering-decisions/architecture-freeze-v3-contract.md`）的 `BR-01` 与 `NT-06`
  条款作为其需求的规范性依据。这是对该契约作为规范性来源的消费，不是其任何条款已通过验收的证据。

- evidence:
  - `14-ai-development/work-items/AID-2026-952/manifest.yaml`
  - `13-engineering-decisions/architecture-freeze-v3-contract.md`
  - `13-engineering-decisions/architecture-freeze-v3-contract.en.md`
  - `scripts/ci/rt_gates.json`

- not_covered:
  - 这不主张 `RT-01`–`RT-20` 中任何一项门禁已经通过。
  - 这不主张 `#2180`–`#2186` 的任何执行已完成。
  - 这不主张本契约已被独立评审或已被所有者追认。
  - 这不主张本契约的任何条款已被完整实现。

## 6. V3 Phase 1 Owner 批准裁决

- decision_stem:
  `OWNER-RULING-2026-12-02-V3-APPROVED`

- applied_scope:
  - 本裁决确认 BMCP Unified 1.2.17 作为 Phase 1 协议基线的 Owner 批准状态。
  - 仅消费其明确的 Phase 1 基线批准及对应证据来源边界。
  - 不将该批准扩展为当前 schema 版本批准、完整符合性认证或 release 授权。

- applied_result:
  仓库中的
  `14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md`
  保存了 V3 Owner ruling 的来源指纹、批准范围和证据边界。
  本登记明确记录该 ruling 的 Phase 1 基线批准状态，
  并将其与后续独立符合性验证及实现验收区分。
  该记录不声称整个 BMCP Unified 实现已经完成，
  也不声称任何未验证的运行时行为已经通过验收。

- evidence:
  - `14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md`
  - `ARCHITECTURE_ROADMAP.md`
  - `08-bmcp-protocol/protocol-index.md`

- not_covered:
  - 不主张 BMCP 1.2.17 之外的 schema 版本已经获批。
  - 不主张完整递归 JSON Schema 运行时校验已经实现。
  - 不主张所有协议符合性声明均已独立验证。
  - 不主张任何 release 已因此获准发布。
  - 不主张 V3 ruling 的全部内容均已实现。

## 登记表限制

以上六条记录的是有限消费事实及其证据位置。它们不改变任何被引用 ADR 的批准状态、生命周期状态、steward 或权威级别。在并无记录之处，它们不创设所有者批准、独立评审或验收证据。
