---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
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
      last_verification_note: null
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
    source: "02-domain-model/cognitive-ontology-bitemporal-conflictset-contract.md"
    en: "docs/en/02-domain-model/cognitive-ontology-bitemporal-conflictset-contract.md"
    zh-CN: null
---
# 认知记忆本体、选择性双时态与 ConflictSet 契约（CM13-01）

- 文档 ID：DOMAIN-MODEL-CM13-01
- 版本：1.0
- 状态：Draft（待 Owner B / Owner A / Owner D / Owner I 签批）
- Owner：Memory Domain Model（Owner B）
- 源规范：[02-domain-model/cognitive-ontology-bitemporal-conflictset-contract.md](../../../02-domain-model/cognitive-ontology-bitemporal-conflictset-contract.md)
- 源版本：79cca2709aaaf26e5325a5b889bb6642f420a962
- 关联追踪：#3341（CM13-01）、B-ADR-FACT-CLAIM-001、B-DEC-006、B-P2-XO-05；不变量 `I-01, I-04, I-05, I-06, I-12, I-13, I-14, I-15, I-23, I-24`
- 范围：独立逻辑本体契约增补；避开 `core-entities.md` 与 `phase-2-domain-extension.md` 的并行修改零碰撞；不定义物理存储 DDL 或实现宣称。

## 1. 受控五类核心 + 受控 `GOAL` 扩展 `MemoryKind` 与非命题白名单

1. **冻结五类核心枚举与受控 `GOAL` 扩展**：与 `02-domain-model/core-entities.md` 及 `02-domain-model/memory-kind-boundaries-and-candidate-lifecycle-disposition-contract.md`（`CM16-01`）对齐，核心 `memory_kind` 词汇冻结为五类互斥类别（`episodic` / `EPISODIC`、`semantic` / `SEMANTIC`、`procedural-description` / `PROCEDURAL_DESCRIPTION`、`preference` / `PREFERENCE`、`environment-state` / `ENVIRONMENT_STATE`），前瞻性 `GOAL` 作为受控扩展（`ext.owner-b.goal`，满足 `^ext\.(owner-[a-i])\.[a-z][a-z0-9-]{2,48}$`）登记；未注册或格式非法类别必须以 `ERR_UNREGISTERED_MEMORY_KIND` fail-closed 拒绝。
2. **非命题白名单**：仅 `episodic`（`EPISODIC`）与 `procedural-description`（`PROCEDURAL_DESCRIPTION`）允许空 `claims[]`；核心命题类别（`semantic`、`preference`、`environment-state`）及受控前瞻扩展 `GOAL`（`ext.owner-b.goal`）强制满足 `claims.len >= 1`。
3. **前瞻与执行防注入门禁**：严格禁止将 `GOAL`（`ext.owner-b.goal`）或其他 `goal`/`intent`/`plan` 记忆直接晋升为 `Verified` `Fact`（`fact_promotion_policy == PROHIBITED`，对齐 `CM16-01` 与 `I-06`）；当观测到显式 `outcome` Event/Evidence 时，必须通过 `Provenance` 新建独立的 `semantic` 记录承载已验证事实，不得直接升格原 `GOAL` 记录。`procedural-description`（`PROCEDURAL_DESCRIPTION`）强制携带 `execution_authority == DATA_ONLY_NON_EXECUTABLE` / `executable: false`（`I-12`）以防执行注入。
4. **巩固不可变性**：`EPISODIC -> SEMANTIC` 必须经 `Provenance(consolidation)` 新建 `Memory` 对象，严禁原地改写不可变情景记录。

## 2. `B-ADR-FACT-CLAIM-001` 收敛与 `Fact` 撤回状态机

- **统一收口状态**：`B-ADR-FACT-CLAIM-001` 收敛为 `DECIDED (Option A + I1 semantic model); OPEN (physical DDL/wire)`。
- **废止历史直连**：正式废除 `FactRevision -> EvidenceRef` 直连与 `Evidence.role` 字段；所有 `FactRevision` 证据谱系必须经由精确 `ClaimRevisionRef` 绑定继承。
- **确定性撤回状态映射**：当支撑 `ClaimRevision` 转入 `Retracted` 时：
  - 若剩余独立有效支撑 `ClaimRevision == 0`：原子退出 `ACTIVE` 可见性并将可变 `Fact` 聚合置为 `UNSUPPORTED`（不可见；与 `phase-1-domain-model-freeze.md` §Bug-03 及 `ADR-001` 对齐）；仅单独、显式授权的治理撤回/失效决策可将 `UNSUPPORTED` 转为终态 `INVALIDATED` 并追加 `FactOutcome::Revoked`。
  - 若仍存其他独立有效支撑：将 `Fact` 聚合置为 `REASSESSMENT_REQUIRED`（对外不可见），等待 Owner I/B 授权重评估。

## 3. 五轴时间语义与选择性双时态（`B-DEC-006`）

1. **五条规范时间轴**：`event_time`（事件发生时间）、`observed_at`（观测时间）、`recorded_at`（摄入记录时间）、`valid_time`（半开有效区间 `[start, end)`）与 `commit_time`（由 Owner D 在提交点单写签发，闭合 `B-P2-XO-05`）。
2. **选择性双时态实体矩阵**：
   - **强制双时态（`valid_time` + `commit_time`）**：`ClaimRevision`、`FactRevision`、`Relation`。
   - **单时态（仅追加）**：`Event`、`Evidence`、`Provenance`、`EPISODIC`、`ContextEntry`。
3. **四类冻结查询谓词**：基于半开区间 `[start, end)` 冻结 `CURRENT_AS_OF_NOW`、`VALID_AT(T)`、`AS_KNOWN_AT(T2)` 与 `BITEMPORAL(T, T2)`。

## 4. `ConflictSet` 一等本体与非 AGM 信念库修正

- **规范实体结构**：`ConflictSet(conflict_set_id, member_claim_revision_refs[>=2], conflict_kind, overlap_classification, scope_refs, environment_scope_id, lifecycle_state, resolution_refs[], aggregate_revision)`。
- **生命周期枚举**：`lifecycle_state ∈ {OPEN, UNDER_REVIEW, RESOLVED, COEXISTENT_SCOPED, DISSOLVED}`；严禁静默覆盖或成员数 `< 2`。
- **允许转换矩阵、前置条件与授权主体**：
  - `OPEN -> UNDER_REVIEW`：启动冲突分诊（`member_claim_revision_refs.len >= 2`，`aggregate_revision` 单调递增）；授权主体：Owner B / Owner I 或经授权的冲突分诊工作流。
  - `OPEN -> COEXISTENT_SCOPED` | `UNDER_REVIEW -> COEXISTENT_SCOPED`：必须满足**作用域完整性约束**——每条成员主张均须携带非空且互不相交或显式限定的 `scope_refs` 及有效 `environment_scope_id`，证明其适用范围不重叠且无语义矛盾；授权主体：Owner B / Owner I。
  - `OPEN -> DISSOLVED` | `UNDER_REVIEW -> DISSOLVED` | `COEXISTENT_SCOPED -> DISSOLVED`：必须满足**合法处置条件**——至少一条成员 `ClaimRevision` 已转入 `Retracted`/`Superseded` 或经 `Provenance` 去重归并，使有效冲突成员数降至 `< 2`，并在 `resolution_refs[]` 记录消解依据；授权主体：Owner B / Owner I（或 Owner D 提交点撤回传播）。
  - `UNDER_REVIEW -> RESOLVED`（及仅限确定性策略自动裁决的 `OPEN -> RESOLVED`）：必须具备**非空且有效的 `resolution_refs[]` 裁决证据**（替代/撤回 `ClaimRevisionRef` 或经签名的 Owner I/B 裁决 `Evidence`/`Provenance` 引用）且 `aggregate_revision` 单调递增；授权主体：Owner I / Owner B 裁决权限主体。
  - `COEXISTENT_SCOPED -> UNDER_REVIEW`：当新增重叠的 `scope_refs` / `environment_scope_id` 使作用域共存失效时触发；授权主体：Owner B / Owner I。
  - **终态约束与 Fail-Closed 强制拒绝**：`RESOLVED` 与 `DISSOLVED` 为终态（禁止任何出向转换；新出现的矛盾必须新建 `ConflictSet`）。任何未知 `lifecycle_state`、未列入矩阵的非法状态转换、未授权主体操作、进入 `RESOLVED` 缺少非空有效 `resolution_refs[]`、进入 `COEXISTENT_SCOPED` 缺少完整 `scope_refs`/`environment_scope_id`、或进入 `DISSOLVED` 不满足合法处置条件，均必须 **`fail-closed` 强制拒绝**（`ERR_CONFLICTSET_INVALID_TRANSITION`）。
- **显式拒绝 AGM Recovery 公理**：AIMBA 采用有限显式 Belief Base 语义；撤回后再重立前提严禁自动复活旧 `Fact` 或派生 `Inferred` Claim（前提被撤回时强制转入 `Disputed` / `REASSESSMENT_REQUIRED`）。

## 5. 可证伪 CI 验证门禁

- **Gate-CM13-01-A**：未注册或格式非法 `MemoryKind`（`ERR_UNREGISTERED_MEMORY_KIND`）、命题记忆空 `claims[]`、任何将 `GOAL`（`ext.owner-b.goal`）直接晋升为 `Verified` `Fact` 的尝试（`I-06`），或 `PROCEDURAL_DESCRIPTION` 缺 `executable: false` / `DATA_ONLY_NON_EXECUTABLE`（`I-12`）必须 100% fail-closed。
- **Gate-CM13-01-B**：跨文档校验 `B-ADR-FACT-CLAIM-001` 一致性（0 处 `Evidence.role` 残留）与 `UNSUPPORTED`（归零不可见，需显式治理撤回方转 `INVALIDATED` + `FactOutcome::Revoked`）/ `REASSESSMENT_REQUIRED` 确定性撤回迁移。
- **Gate-CM13-01-C**：四类双时态查询在 `[t2, t3)` 撤回-重立窗内 0 复活、`ConflictSet` 严禁静默覆盖或空成员，且负向门禁必须验证对未知 `lifecycle_state`、非法或终态出向转换、未授权主体、缺有效 `resolution_refs[]` 进入 `RESOLVED`、缺完整 `scope_refs`/`environment_scope_id` 进入 `COEXISTENT_SCOPED` 及不满足合法条件进入 `DISSOLVED` 的 100% `fail-closed` 拒绝（`ERR_CONFLICTSET_INVALID_TRANSITION`）。
