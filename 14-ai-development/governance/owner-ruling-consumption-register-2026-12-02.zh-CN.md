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
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
---

# Owner 裁决消费登记册 — 2026-12-02

## 目的与权限边界

本登记册记录仓库工作及证据对四份既有 Owner 裁决的受限消费事实。本文件仅为可追溯性参考。

本登记册不批准、不追认或修订任何裁决。本登记册不声称任何裁决已得到完整实施。记录中的消费仅表示所标识的工作或证据在所述边界内使用了该裁决的指定部分。

以下证据路径用于标识支持各项记录的仓库制品。如果某项制品记录的是计划、候选依据或测试，而非已合并的实现，本登记册将保留这一限制。

## 1. BMCP 1.2.17 状态裁决

- decision_stem:
  `OWNER-RULING-bmcp-1217-status-2026-12-01`

- applied_scope:
  - §2.3 — 状态修正目标，以及该目标与已发布的 `DECIDED` 声明之间的区别。
  - §3.4 — BMCP 1.2.17 仅可用作 Phase 1 比较基线；这并不意味着它是已批准或规范性的基线。

- applied_result:
  `AID-2026-908` 会话证据将该裁决记录为候选依据，并明确区分已发布的裁决与已合并或独立接受的权威依据。相关工作使用了该裁决中受限的状态区分：BMCP 1.2.17 仅被视为 Phase 1 比较基线，而不是证明存在争议的 `DECIDED` 声明有效的依据。

- evidence:
  - `14-ai-development/work-items/AID-2026-908/session-evidence.md`
  - `14-ai-development/work-items/AID-2026-908/authority-status-register.md`

- not_covered:
  - 本记录不确立该裁决已合并到 `main`。
  - 本记录不确立 Owner 已批准 BMCP 1.2.17。
  - 本记录不声称所有下游文档或使用方均已迁移至该裁决。
  - 本记录不声称整个 ADR 已得到实施。

## 2. BMCP 一致性声明裁决

- decision_stem:
  `OWNER-RULING-bmcp-conformance-claims-2026-12-01`

- applied_scope:
  - §1.5 和 §3.4，仅限于生成规范的源绑定边界：生成的 Rust 规范表必须继续与权威 BMCP 1.2.17 JSON Schema 保持绑定关系，并且生成的消息类型序列必须继续与其声明的常量保持一致。

- applied_result:
  `AID-2026-921` 恢复了 schema 漂移回归覆盖。其测试将嵌入的 schema 与权威源 schema 进行比较，并检查生成的分支消息类型序列是否与公开的消息类型常量一致。这属于对该裁决中狭义源绑定及生成表一致性边界的消费；这并非一般性一致性认证。

- evidence:
  - `14-ai-development/work-items/AID-2026-921/manifest.yaml`
  - `crates/bmcp-protocol/tests/unified_1_2_17_schema_drift.rs`
  - `crates/bmcp-protocol/src/unified_1_2_17_specs.rs`
  - `crates/bmcp-protocol/tools/gen_branch_specs.py`

- not_covered:
  - 本记录不确立运行时已执行完整的递归 JSON Schema 验证。
  - 本记录不确立每一项 BMCP 一致性声明或测试样例均已得到独立验证。
  - 本记录不声称 AID-2026-921 已经过独立审查或获得 Owner 接受。
  - 本记录不声称整个 ADR 已得到实施。

## 3. BMCP 存储契约缺口裁决

- decision_stem:
  `OWNER-RULING-bmcp-storage-contract-gaps-2026-12-01`

- applied_scope:
  - §1，第 2 项 — 必须明确表示 PostgreSQL 原生证据；不得使用 SQLite 内部值替代 PostgreSQL 原生证据。
  - §2.2 — 相应的存储计划依赖关系及实施顺序。
  - §1，第 10 项 — SC-18 故障转移、备份和恢复的责任边界。

- applied_result:
  `AID-2026-908` 会话证据在存储补丁计划中记录了这些裁决约束。具体而言，此前受阻的计划行被记录为可执行，其依据是对 PostgreSQL 原生证据明确采用 `NOT_APPLICABLE` 处理方式，以及所述依赖关系。这是计划中消费约束的证据；其本身并不能证明所有由此产生的存储行为均已交付或通过验收。

- evidence:
  - `14-ai-development/work-items/AID-2026-908/session-evidence.md`
  - `14-ai-development/work-items/AID-2026-908/implementation-patch-plan.md`

- not_covered:
  - 本记录不声称所有 PostgreSQL 原生证据路径均已实现。
  - 本记录不声称 SC-18 已具备完整的端到端故障转移与恢复验收证据。
  - 本记录不声称所有存储契约缺口均已关闭。
  - 本记录不声称整个 ADR 已得到实施。

## 4. 门禁死锁裁决

- decision_stem:
  `OWNER-RULING-gate-deadlocks-2026-12-01`

- applied_scope:
  - §1(A) 和 §1.3 — 历史失败债务台账边界：历史失败记录在独立台账中，并以指定的事件身份作为键；现有的仅缩减基线保持不变，且 CI 读取该台账而不对其进行修改。

- applied_result:
  `AID-2026-926` 实现了独立的历史 RED_REQUIRED_MERGE 债务台账及相应的只读扣减行为。现有的仅缩减基线保持不变。这是对该裁决中台账专属部分的消费，并非所有门禁死锁补救措施或该裁决的所有章节均已实施的证据。

- evidence:
  - `14-ai-development/work-items/AID-2026-926/manifest.yaml`
  - `14-ai-development/work-items/AID-2026-926/session-evidence.md`
  - `scripts/ci/baselines/red-required-merges-debt.json`
  - `scripts/ci/check_red_required_merges.py`
  - `scripts/ci/test_red_required_merges_debt.py`

- not_covered:
  - 本记录不声称 §1(A) 和 §1.3 之外的章节或工作流已得到实施。
  - 本记录不声称所有门禁死锁均已消除。
  - 本记录不声称债务台账改变了原始基线。
  - 本记录不声称整个 ADR 已得到实施。

## 登记册限制

以上四项记录的是受限消费事实及其证据位置。它们不改变任何被引用 ADR 的批准状态、生命周期状态、管理责任方或权限。对于没有相应记录的情况，它们不创建 Owner 批准、独立审查或验收证据。
