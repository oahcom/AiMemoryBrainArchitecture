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
    source: "02-domain-model/claim-identity-classification-and-entity-merge-split-lineage-contract.md"
    en: "docs/en/02-domain-model/claim-identity-classification-and-entity-merge-split-lineage-contract.md"
    zh-CN: null
---
# 确定性 CI-01..CI-13 Claim 身份分类与 Entity 合并/拆分重定向谱系契约（CM19-02）

- 源规范：[`02-domain-model/claim-identity-classification-and-entity-merge-split-lineage-contract.md`](../../../02-domain-model/claim-identity-classification-and-entity-merge-split-lineage-contract.md)
- 源版本：75eb66e337c88f8b6f54cd917e6cdfd67d626e02

## 1. 范围、非重叠边界与不变量
- **关联 Issue / 赛道**：`#3762`（`CM19-02`，Owner B 主责；Owner D/E/F/G/I 会签）。
- **Stage 1 范围**：形式化确定性 `CI-01..CI-13` Claim 身份分类决策信封、歧义 Fail-Closed 拒绝，以及不改写历史 `ClaimRevisionRef` 的 Entity 合并/Unmerge/拆分重定向谱系契约。
- **显式非重叠边界**：不重复 `CM16-01`（`#3490`）、`CM18-01`（`#3655`）或 `CM18-02`（`#3657`）。Stage 2 回链更新 `02-domain-model/domain-model-overview.md`、`02-domain-model/phase-2-domain-extension.md` 与 `02-domain-model/core-entities.md`。
- **约束不变量**：`I-04`、`I-05`、`I-13`、`I-14`、`I-16`、`I-22`、`I-23`、`I-24`。
- **校准规则**：`max_redirect_hops`（初始建议 `<= 3`）与 `max_split_fanout` 均标注 `[TO_VALIDATE]`（`I-22`）。

## 2. `ClaimIdentityClassificationDecisionEnvelope`（`CI-01..CI-13`）
1. **确定性评估绑定**：
   - 绑定 `(candidate_proposition_canonical_digest, baseline_claim_revision_ref, rule_engine_version, normalization_profile_version)`，并全量枚举 `CI-01..CI-13` 维度状态为 `UNCHANGED | CHANGED_SUBSTANTIVE | CHANGED_PRESENTATIONAL | AMBIGUOUS`。
2. **严格三态输出**：
   - 裁决枚举仅限 `NEW_CLAIM | NEW_REVISION | AMBIGUOUS_REJECTED_FOR_GOVERNANCE`。
   - 任一 `CI-01..CI-08` 实质变化强制 `NEW_CLAIM`，任一 `AMBIGUOUS` 维度强制 `AMBIGUOUS_REJECTED_FOR_GOVERNANCE` 并附 `governance_ticket_ref` 转交 Owner D；严禁静默回退 `NEW_REVISION`。
3. **跨 Scope 授权证明（`CI-08`）**：
   - 命中 `CI-08` 时强制附带 `scope_transition_proof`（源/目标双侧独立 Owner I `AuthorizationDecisionRef`），严禁跨 Scope 复用原 `ClaimRef`（`I-13`）；F/G 仅消费精确 `resulting_claim_revision_ref`。

## 3. `EntityMergeRedirectAndSuccessorContract`
1. **追加式重定向与 Unmerge**：
   - 记录 append-only `EntityRedirectRecord`（`operation_kind` 属于 `{MERGE_REDIRECT, UNMERGE_COMPENSATION}`），永久冻结源 `EntityRef` 为 `merged` 且永不复用；强制 `historical_rewrite_policy: FORBIDDEN_IMMUTABLE_HISTORY`，确保历史 `ClaimRevisionRef` 字节摘要完全不变（`I-04`/`I-05`）。
2. **无环有界解析与跨 Scope 鉴权**：
   - Owner D 提交前校验无自环/多跳环且 `redirect_hop_count <= max_redirect_hops [TO_VALIDATE]`；跨 Scope 合并强制附 Owner I 双侧授权引用。

## 4. `EntitySplitAllocationAndLineageContract`
1. **活跃下游引用全量分配**：
   - 冻结源 `EntityRef` 为 `split` 并声明 `len(child_entity_refs) >= 2`（`max_split_fanout [TO_VALIDATE]`），逐项覆盖全部活跃下游引用为 `ALLOCATED | DUPLICATED_EXPLICIT | UNALLOCATED_AMBIGUOUS`。
   - 严禁使用 `HEURISTIC_SIMILARITY` 启发式自动分配（`I-14`/`I-16`）。
2. **歧义隔离与历史原样保留**：
   - `UNALLOCATED_AMBIGUOUS` 必须绑定 `quarantine_ticket_ref` 并隔离出 F/G 确定性上下文装配；历史精确 `ClaimRevisionRef` 原样保留源 `EntityRef`。

## 5. Fail-Closed 错误码与可证伪验收门禁
- **核心错误码**：`ERR_CLAIM_CLASSIFICATION_AMBIGUOUS`、`ERR_CLAIM_CLASSIFICATION_NONDETERMINISTIC`、`ERR_CLAIM_SILENT_REVISION_FALLBACK_FORBIDDEN`、`ERR_CLAIM_CROSS_SCOPE_TRANSFER_UNAUTHORIZED`、`ERR_CLAIM_REVISION_EXACT_REF_REQUIRED`、`ERR_ENTITY_REDIRECT_CYCLE_DETECTED`、`ERR_ENTITY_REDIRECT_DEPTH_EXCEEDED`、`ERR_ENTITY_HISTORY_MUTATION_FORBIDDEN`、`ERR_ENTITY_SPLIT_COVERAGE_INCOMPLETE`、`ERR_ENTITY_SPLIT_HEURISTIC_ALLOCATION_FORBIDDEN`。
- **验收门禁**：
  - `GATE-CM19-02-01`：`CI-01..CI-13` 全量与歧义向量重放确定性 100% 一致，零实质变更落入 `NEW_REVISION`，零歧义静默回退。
  - `GATE-CM19-02-02`：`CI-08` 缺源/目标任一授权或企图复用原 `ClaimRef` 100% 拒绝且源 Scope 私有证据零泄露。
  - `GATE-CM19-02-03`：自环、多跳环、超 `max_redirect_hops` 与源 `EntityRef` 复用 100% 拒绝。
  - `GATE-CM19-02-04`：合并/Unmerge/拆分前后历史 `ClaimRevisionRef` 字节摘要 100% 不变且 Unmerge 可完整审计回放。
  - `GATE-CM19-02-05`：拆分遗漏活跃引用或使用启发式分配 100% 拒绝，`UNALLOCATED_AMBIGUOUS` 100% 隔离出确定性装配。
  - `GATE-CM19-02-06`：双语 `docs/{en,zh-CN}/` 镜像满足 `I-23`/`I-24`，跳数/扇出上限均标 `[TO_VALIDATE]`（`I-22`）。
