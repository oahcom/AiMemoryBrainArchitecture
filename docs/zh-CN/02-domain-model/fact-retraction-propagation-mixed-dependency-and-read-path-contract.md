---
document_metadata:
  domain: domain-model
  role: design-specification
  steward: "Owner B"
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
      last_verified_date: "2026-12-10"
      last_verification_note: "GOV-DOC-002 document_metadata backfill for Stage 1 normative contract."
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
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/fact-retraction-propagation-mixed-dependency-and-read-path-contract.md"
    en: "docs/en/02-domain-model/fact-retraction-propagation-mixed-dependency-and-read-path-contract.md"
    zh-CN: null
---
# FactRevision 撤回传播、混合依赖语义与读路径行为契约（CM19-01）

- 源规范：[`02-domain-model/fact-retraction-propagation-mixed-dependency-and-read-path-contract.md`](../../../02-domain-model/fact-retraction-propagation-mixed-dependency-and-read-path-contract.md)
- 源版本：4d00169946fce0ce675bba299741573664f60b35

## 1. 范围、非重叠边界与不变量
- **关联 Issue / 赛道**：`#3761`（`CM19-01`，Owner B 主责；Owner D/F/G/I 会签）。
- **Stage 1 范围**：收口 `OWNER-DECISION-FACT-RETRACTION-001` 刻意未定义的 4 项语义（触发者与授权边界、作用域、混合依赖处置、读路径行为），并闭环 `B-P2-XO-01`/`B-P2-XO-02` 与 Owner D/I 的交接边界。
- **显式非重叠边界**：不重复 `CM18-02`（`#3657` Claim 恢复与置信度校准）或 `SEC19-06`（`#3586` 静默恢复安全）。Stage 2 回链更新 `02-domain-model/phase-2-domain-extension.md` 与 `02-domain-model/domain-model-overview.md`。
- **约束不变量**：`I-04`、`I-05`、`I-13`、`I-14`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`。
- **校准规则**：实时合取检查 P99 开销与传播待决窗口上限均标注 `[TO_VALIDATE]`（`I-22`）。

## 2. `FactRevocationPropagationEnvelope`（触发授权与 D/I 交接）
1. **仅限显式受权触发**：
   - 必填字段：`trigger_kind` 属于 `{EXPLICIT_ATTESTOR_CALL, GOVERNED_STEWARD_WORKFLOW, SCHEDULED_RECONCILIATION_AGENT}`、`trigger_actor_ref` 以及非空 `triggering_claim_revisions[]`。严禁无鉴权后台自动推理写入。
2. **硬绑定 D/I 权威证明**：
   - 必须绑定 Owner I `authority_binding.authorization_decision_ref`（拒绝 `pending_i()`）与 Owner D `canonical_commit_binding.canonical_commit_ref`（拒绝 `pending_d()`），并执行 `expected_head_revision_ref` CAS 校验与 `operation_id` 幂等约束。
   - 相同 `operation_id` 同载荷重试幂等返回原后继；异载荷触发冲突拒绝。
3. **禁止自动复活**：
   - 后续对已撤回 `ClaimRevision` 追加的 `ReinstatementLink` 严禁自动复活已提交的 `FactOutcome::Revoked` 修订。

## 3. `FactMixedDependencyDispositionContract`（作用域与混合依赖）
1. **不可变原始引脚**：
   - 单条后继 `FactRevision` 字节级完整保留原 `pinned_claim_revision_refs`，并划分为互斥且并集全覆盖的 `retracted_dependency_subset_refs` 与 `surviving_dependency_subset_refs`。
   - 严禁添加可变 `retracted: bool` 或原地删改引脚（`I-04`/`I-05`）。
2. **三类显式处置策略**：
   - `ANY_PINNED_RETRACTED`（默认强制 fail-closed）：任一固定引脚撤回即追加 `FactOutcome::Revoked`。
   - `ATTESTATION_REQUIRED_SUBSET`（需原 Attestation 预声明 `required_subset_refs`）：必需子集受损则追加 `FactOutcome::Revoked`；仅辅助引脚受损则追加 `FactOutcome::ReassessmentRequired`。
   - `ALL_PINNED_RETRACTED`（仅限析取独立证据组）：部分撤回追加 `FactOutcome::ReassessmentRequired`（绝不静默维持 `Active`）；全撤回追加 `FactOutcome::Revoked`。

## 4. `FactReadPathEvaluationContract`（读路径隔离与 `Retraction != Forget`）
1. **在线服务与历史审计模式分离**：
   - `ACTIVE_SERVING` 仅返回 `SERVABLE_ACTIVE`。
   - 受权 `HISTORICAL_AUDIT` 可读取 `SUPPRESSED_REVOKED`、`QUARANTINED_REASSESSMENT_REQUIRED` 与 `PENDING_PROPAGATION_QUARANTINED`（完整保留原修订、后继与理由），但严禁暴露 `SUPPRESSED_FORGOTTEN` 与 `DENIED_UNAUTHORIZED`（`I-20`/`I-13`）。
2. **传播待决窗口隔离**：
   - 传播待决窗口内（`max_pending_propagation_window [TO_VALIDATE]`），`ACTIVE_SERVING` 执行实时合取校验（`conjunctive_check_p99_overhead [TO_VALIDATE]`），一旦发现任一必需固定 `ClaimRevision` 已 `Retracted`，即刻裁定 `PENDING_PROPAGATION_QUARANTINED` 屏蔽且读路径不得私自写回 `Revoked`。
   - Owner G 按精确 `FactRevisionRef` 读取历史 `ContextVersion` 时严禁静默漂移至最新头。

## 5. Fail-Closed 错误码与可证伪验收门禁
- **核心错误码**：`ERR_FACT_REV_UNAUTHENTICATED_AUTO_PROPAGATION`、`ERR_FACT_REV_PLACEHOLDER_AUTHORITY_REJECTED`、`ERR_FACT_REV_INPLACE_MUTATION_FORBIDDEN`、`ERR_FACT_REV_SUBSET_PARTITION_INVALID`、`ERR_FACT_REV_HEAD_CAS_CONFLICT`、`ERR_FACT_REV_FORGOTTEN_AUDIT_LEAK_BLOCKED`。
- **验收门禁**：
  - `GATE-CM19-01-01`：无鉴权自动触发及携带 `pending_i()`/`pending_d()` 占位符 100% Fail-Closed 拒绝。
  - `GATE-CM19-01-02`：三类混合依赖策略正负向量全通过，原 `pinned_claim_revision_refs` 字节级不可变且禁止 `retracted: bool`。
  - `GATE-CM19-01-03`：传播待决窗口内 `ACTIVE_SERVING` 100% 返回 `PENDING_PROPAGATION_QUARANTINED` 屏蔽，零陈旧 Fact 泄露。
  - `GATE-CM19-01-04`：`HISTORICAL_AUDIT` 完整可读 `SUPPRESSED_REVOKED` 且对 `SUPPRESSED_FORGOTTEN` 100% 阻断（`Retraction != Forget`）。
  - `GATE-CM19-01-05`：`operation_id` 同载荷重试幂等、异载荷冲突拒绝，且 `ReinstatementLink` 不自动复活 `Revoked` Fact。
  - `GATE-CM19-01-06`：双语 `docs/{en,zh-CN}/` 镜像满足 `I-23`/`I-24`，未校准阈值均标 `[TO_VALIDATE]`（`I-22`）。
