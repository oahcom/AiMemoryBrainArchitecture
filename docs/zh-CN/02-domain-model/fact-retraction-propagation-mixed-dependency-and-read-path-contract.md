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
      last_verification_note: "Issue #3761 的 Draft/Candidate 阶段 1 中文镜像规范；Owner 验收与可执行验证仍待完成。"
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
    canonical_scope: "Normative design contract for FactRevision retraction propagation, mixed-dependency semantics, and read-path behavior (Issue #3761 / CM19-01)"
    canonical_scope_id: "domain-model/fact-retraction-propagation-mixed-dependency-and-read-path"
    canonical_scope_keywords:
      - fact-retraction-propagation
      - mixed-dependency
      - read-path-quarantine
      - pending-propagation
      - owner-decision-fact-retraction-001
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/fact-retraction-propagation-mixed-dependency-and-read-path-contract.md"
    en: "docs/en/02-domain-model/fact-retraction-propagation-mixed-dependency-and-read-path-contract.md"
    zh-CN: null
---

# FactRevision 撤回传播、混合依赖语义与读路径行为契约

- 版本：1.0.0-draft
- 状态：**Draft / Candidate**（拟议规范性架构契约；合入并通过 Owner B、D、F、G、I 验收前非最终 SSOT）
- 源规范：[规范性原文](../../../02-domain-model/fact-retraction-propagation-mixed-dependency-and-read-path-contract.md)
- 源版本：d6f327d8b95f750f9d4a0d2533d28c60ed87e72d
- 追踪 Issue：`#3761`（`CM19-01`，Owner B；会签 D / F / G / I）
- 阶段 1 零碰撞边界：仅新增本独立契约及其 EN/ZH-CN 双语镜像；阶段 2 对 `02-domain-model/phase-2-domain-extension.md` 与 `02-domain-model/domain-model-overview.md` 的最小交叉引用更新滞后至后续小 PR 完成。与 `CM18-02`（`#3657`）及 `SEC19-06`（`#3586`）正交，收口 `OWNER-DECISION-FACT-RETRACTION-001` 刻意未定义的 4 项语义及 `D`/`I` 交接边界（`pending_i()` / `pending_d()`）。严禁修改 `crates/**`、`scripts/**`、`00-governance/**` 或 `14-ai-development/work-items/INDEX.md`。

## 1. 目标、不变量与外部权威标准

本规范收口 `OWNER-DECISION-FACT-RETRACTION-001` 的四项未定义语义（触发与授权、作用域、混合依赖、读路径行为），并以 Owner I 授权与 Owner D 规范提交显式交接替代 `pending_i()` / `pending_d()` 占位符。

- **强制执行的不变量：**
  - `I-04` / `I-14`：`FactRevision` 原件与 `pinned_claim_revision_refs` MUST 保持字节级不可变；撤销 MUST 追加后继修订而非原地修改或物理删除历史。
  - `I-05`：陈旧或部分撤回的 Fact MUST NOT 泄露至 `ACTIVE_SERVING` 响应。
  - `I-13`：无鉴权后台自动传播 MUST NOT 绕过 Owner I `authorization_decision_ref`。
  - `I-16`：撤回传播 MUST 绑定 Owner D `canonical_commit_ref`、`expected_head_revision_ref` CAS 与幂等 `operation_id`。
  - `I-20`：`Retraction`（`Revoked`）MUST 严格区分于 `Forget`；`HISTORICAL_AUDIT` MUST NOT 暴露 `SUPPRESSED_FORGOTTEN` 条目。
  - `I-22`：未校准的实时合取检查 P99 开销与传播待决窗口上限 MUST 标注 `[TO_VALIDATE]`。
  - `I-23` / `I-24`：双语镜像与规范标识符 MUST 保持 1:1:1 同步。

- **外部权威参考：**
  - W3C PROV-DM：[The PROV Data Model](https://www.w3.org/TR/prov-dm/)（`Invalidation`、`wasRevisionOf`、`Agent`/`Responsibility`）。
  - 真值维护系统：Doyle (1979) [A Truth Maintenance System](https://www.semanticscholar.org/paper/A-Truth-Maintenance-System-Doyle/f08f699374a27cdbc2c1ecf050ae285b01bda723)；de Kleer (1986) [An Assumption-based TMS](https://www.researchgate.net/publication/220546361_An_assumption-based_TMS)。
  - W3C Bitstring Status List v1.0：[Bitstring Status List v1.0](https://www.w3.org/TR/vc-bitstring-status-list/)。
  - 溯源半环：Green, Karvounarakis & Tannen (PODS 2007) [Provenance Semirings](https://dl.acm.org/doi/10.1145/1265530.1265535)；Senellart (DROPS OASIcs 2024) [Provenance](https://drops.dagstuhl.de/entities/document/10.4230/OASIcs.Tannen.9)。

## 2. `FactRevocationPropagationEnvelope`（触发与 `D`/`I` 交接）

1. **仅限受权触发**：每次撤回传播 MUST 声明 `trigger_kind` 属于 `{EXPLICIT_ATTESTOR_CALL, GOVERNED_STEWARD_WORKFLOW, SCHEDULED_RECONCILIATION_AGENT}`、`trigger_actor_ref` 与非空 `triggering_claim_revisions[]`。无鉴权自动推理 MUST NOT 写入 `FactOutcome::Revoked`。
2. **强制 `I` 与 `D` 绑定**：信封 MUST 绑定 Owner I `authority_binding.authorization_decision_ref`（MUST NOT 为 `pending_i()`）及 Owner D `canonical_commit_binding.canonical_commit_ref`（MUST NOT 为 `pending_d()`），并附带 `expected_head_revision_ref` CAS 与 `operation_id` 幂等键。
3. **禁止自动复活**：承接 `epistemic-and-temporal-semantics.md §2.1 L97`，后续 `ReinstatementLink` MUST NOT 自动复活已提交的 `FactOutcome::Revoked`。

## 3. `FactMixedDependencyDispositionContract`（作用域与混合依赖）

1. **不可变引脚保留**：后继 `FactRevision` 记录 MUST 原样保留 `pinned_claim_revision_refs`，并将依赖划分为互斥且并集全覆盖的 `retracted_dependency_subset_refs` 与 `surviving_dependency_subset_refs`。原地 `retracted: bool` 标志或删引脚 MUST NOT 被允许（`I-04`、`I-14`）。
2. **三类显式混合依赖策略**：
   - `ANY_PINNED_RETRACTED`（默认强制 fail-closed）：任一固定引脚撤回即 MUST 追加 `FactOutcome::Revoked`。
   - `ATTESTATION_REQUIRED_SUBSET`（需预声明 `required_subset_refs`）：必需引脚受损 MUST 追加 `FactOutcome::Revoked`；仅辅助引脚受损 MUST 追加 `FactOutcome::ReassessmentRequired`。
   - `ALL_PINNED_RETRACTED`（仅限析取独立证据）：部分撤回 MUST 追加 `FactOutcome::ReassessmentRequired`（MUST NOT 静默维持 `Active`）；全撤回 MUST 追加 `FactOutcome::Revoked`。

## 4. `FactReadPathEvaluationContract`（读路径行为）

1. **模式隔离（`ACTIVE_SERVING` vs `HISTORICAL_AUDIT`）**：`ACTIVE_SERVING` MUST 仅返回 `SERVABLE_ACTIVE`。受权 `HISTORICAL_AUDIT` MAY 读取 `SUPPRESSED_REVOKED`、`QUARANTINED_REASSESSMENT_REQUIRED` 与 `PENDING_PROPAGATION_QUARANTINED`，且 MUST NOT 暴露 `SUPPRESSED_FORGOTTEN` 或 `DENIED_UNAUTHORIZED`（`I-13`、`I-20`）。
2. **待决窗口实时合取隔离**：在传播待决窗口内（上限 `[TO_VALIDATE]`，`I-22`），`ACTIVE_SERVING` MUST 实时校验固定 `ClaimRevision` 状态（P99 开销 `[TO_VALIDATE]`），且只要任一必需引脚已 `Retracted` 即 MUST 返回 `PENDING_PROPAGATION_QUARANTINED`，不得从读路径私自写回规范状态。
3. **精确历史上下文固定**：Owner G 按精确 `FactRevisionRef` 读取历史 `ContextVersion` 时，运行时 MUST NOT 静默漂移至最新头修订。

## 5. Fail-Closed 错误码与可证伪验收门禁

| 错误码 | 触发条件 | 强制处置 |
| --- | --- | --- |
| `ERR_FACT_REV_UNAUTHENTICATED_AUTO_PROPAGATION` | 缺失合法 `trigger_kind` 或 Owner I 授权即尝试撤回 | Fail-closed 拒绝（`I-13`） |
| `ERR_FACT_REV_PLACEHOLDER_AUTHORITY_REJECTED` | 绑定中出现 `pending_i()` 或 `pending_d()` 占位符 | Fail-closed 拒绝 |
| `ERR_FACT_REV_INPLACE_MUTATION_FORBIDDEN` | 企图修改 `pinned_claim_revision_refs` 或添加 `retracted: bool` | 永久拒绝（`I-04`/`I-14`） |
| `ERR_FACT_REV_SUBSET_PARTITION_INVALID` | 撤回/存活子集重叠或遗漏固定引脚 | 拒绝写入后继 |
| `ERR_FACT_REV_HEAD_CAS_CONFLICT` | `expected_head_revision_ref` 失配或同 `operation_id` 异载荷 | 返回 CAS 冲突拒绝（`I-16`） |
| `ERR_FACT_REV_FORGOTTEN_AUDIT_LEAK_BLOCKED` | `HISTORICAL_AUDIT` 或读路径遇到 `SUPPRESSED_FORGOTTEN` | 完全抑制（`I-20`） |

- `GATE-CM19-01-01`：无鉴权自动触发与携带 `pending_i()` / `pending_d()` 占位符的请求 MUST 100% fail-closed 拒绝。
- `GATE-CM19-01-02`：`ANY_PINNED_RETRACTED`、`ATTESTATION_REQUIRED_SUBSET` 与 `ALL_PINNED_RETRACTED` 正负向量 MUST 全部通过且 `pinned_claim_revision_refs` 字节级不可变。
- `GATE-CM19-01-03`：待决窗口内 `ACTIVE_SERVING` 对已撤回必需引脚 MUST 100% 返回 `PENDING_PROPAGATION_QUARANTINED`。
- `GATE-CM19-01-04`：`HISTORICAL_AUDIT` MUST 可读带完整溯源的 `SUPPRESSED_REVOKED`，同时返回 0 条 `SUPPRESSED_FORGOTTEN`。
- `GATE-CM19-01-05`：幂等 `operation_id` 重放 MUST 返回原后继；异载荷必触发 CAS 冲突；`ReinstatementLink` MUST NOT 自动复活 `Revoked` Fact。
- `GATE-CM19-01-06`：阶段 1 双语 EN/ZH-CN 镜像对等与 `[TO_VALIDATE]` 标注校验（`I-22`/`I-23`/`I-24`）。
