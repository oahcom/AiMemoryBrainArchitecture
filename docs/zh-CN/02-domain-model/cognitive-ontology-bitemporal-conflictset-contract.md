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
- 源版本：bcd8089c0ccd7ea3d98864e96cb8626cd3258369
- 关联追踪：#3341（CM13-01）、B-ADR-FACT-CLAIM-001、B-DEC-006、B-P2-XO-05；不变量 `I-01, I-04, I-05, I-06, I-12, I-13, I-14, I-15, I-23, I-24`
- 范围：独立逻辑本体契约增补；避开 `core-entities.md` 与 `phase-2-domain-extension.md` 的并行修改零碰撞；不定义物理存储 DDL 或实现宣称。

## 1. 受控五类核心与受控扩展 `MemoryKind` 及非命题白名单

1. **封闭核心与受控扩展**：与 `core-entities.md` 及 `memory-kind-boundaries-and-candidate-lifecycle-disposition-contract.md`（`CM16-01`）保持一致，`MemoryKind` 冻结五类核心枚举（`EPISODIC | SEMANTIC | PROCEDURAL_DESCRIPTION | PREFERENCE | ENVIRONMENT_STATE`，即 `episodic`、`semantic`、`procedural-description`、`preference`、`environment-state`）及匹配 `^ext\.(owner-[a-i])\.[a-z][a-z0-9-]{2,48}$` 的受控扩展（`goal`/`intent`/`plan` 归为受控扩展）。未注册或格式错误的类型必须以 `ERR_UNREGISTERED_MEMORY_KIND` fail-closed 拒绝。
2. **非命题白名单**：仅 `EPISODIC` 与 `PROCEDURAL_DESCRIPTION` 允许空 `claims[]`；命题核心类别（`SEMANTIC`、`PREFERENCE`、`ENVIRONMENT_STATE`）及命题型 `goal`/`intent`/`plan` 扩展强制满足 `claims.len >= 1`。
3. **前瞻与执行防注入门禁**：与 `CM16-01` 一致，`goal`/`intent`/`plan` 扩展强制 `fact_promotion_policy == PROHIBITED` 且严禁直接晋升为已验证 `Fact`（`I-06`）；任何已兑现结果必须作为独立的带 `Evidence` 的 `Fact` 断言记录，而非将 `GOAL` 记录本身升格。`PROCEDURAL_DESCRIPTION` 强制携带 `executable: false`（`execution_authority == DATA_ONLY_NON_EXECUTABLE`，`I-12`）以防执行注入。
4. **巩固不可变性**：`EPISODIC -> SEMANTIC` 必须经 `Provenance(consolidation)` 新建 `Memory` 对象，严禁原地改写不可变情景记录。

## 2. `B-ADR-FACT-CLAIM-001` 收敛与 `Fact` 撤回状态机

- **统一收口状态**：`B-ADR-FACT-CLAIM-001` 收敛为 `DECIDED (Option A + I1 semantic model); OPEN (physical DDL/wire)`。
- **废止历史直连**：正式废除 `FactRevision -> EvidenceRef` 直连与 `Evidence.role` 字段；所有 `FactRevision` 证据谱系必须经由精确 `ClaimRevisionRef` 绑定继承。
- **确定性撤回状态映射**：当支撑 `ClaimRevision` 转入 `Retracted` 时：
  - 若剩余独立有效支撑 `ClaimRevision == 0`：原子追加 `FactOutcome::Revoked` 并将 `Fact` 聚合置为 `INVALIDATED`。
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
- **显式拒绝 AGM Recovery 公理**：AIMBA 采用有限显式 Belief Base 语义；撤回后再重立前提严禁自动复活旧 `Fact` 或派生 `Inferred` Claim（前提被撤回时强制转入 `Disputed` / `REASSESSMENT_REQUIRED`）。

## 5. 可证伪 CI 验证门禁

- **Gate-CM13-01-A**：未知/未注册 `MemoryKind`（`ERR_UNREGISTERED_MEMORY_KIND`）、命题记忆空 `claims[]`、将 `goal`/`intent`/`plan`（或 `preference`/`procedural-description`）直接晋升为已验证 `Fact`（`I-06`）、或 `PROCEDURAL_DESCRIPTION` 缺 `executable: false`（`I-12`）必须 100% fail-closed。
- **Gate-CM13-01-B**：跨文档校验 `B-ADR-FACT-CLAIM-001` 一致性（0 处 `Evidence.role` 残留）与 `INVALIDATED` / `REASSESSMENT_REQUIRED` 确定性撤回迁移。
- **Gate-CM13-01-C**：四类双时态查询在 `[t2, t3)` 撤回-重立窗内 0 复活，且 `ConflictSet` 严禁静默覆盖或空成员。
