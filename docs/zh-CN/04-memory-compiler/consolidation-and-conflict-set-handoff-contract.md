---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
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
    source: "04-memory-compiler/consolidation-and-conflict-set-handoff-contract.md"
    en: "docs/en/04-memory-compiler/consolidation-and-conflict-set-handoff-contract.md"
    zh-CN: null
---
- 源规范：[`04-memory-compiler/consolidation-and-conflict-set-handoff-contract.md`](../../../04-memory-compiler/consolidation-and-conflict-set-handoff-contract.md)
- 源版本：cdc5ce9ff57e5854831c294f5abdf757a271a244

# 编译器整合候选合成、中性 `ConflictSet` 移交与 4 检查点 `I-20` 门禁契约（`CM17-04`）

- **跟踪 Issue**：`#3540`（`CM17-04`，收口 `E-OPEN-01`）
- **Stage 1 零冲突交付**：独立内存编译器契约文件，闭合 `04-memory-compiler/README.md` 与 `04-memory-compiler/compiler-overview.md` 中的 `E-OPEN-01` 缺口（Stage 2 回链待重叠在途 PR 合入后执行）。
- **零重叠边界**：与 `CM15-03 (#3419)`（实体消歧/别名合并）、`CM15-04 (#3420)`（提取管线/错误预算）及 `CM16-02`/`CM16-03` 严格正交。
- **不变量**：`I-04`、`I-05`、`I-06`、`I-14`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`。
- **Owner 归属**：主责 `Owner E`；会签 `Owner D`、`Owner B`、`Owner F`、`Owner G`、`Owner I`。

## 1. `CompilerConsolidationCandidateSynthesisContract`

- **确定性中性输出**：内容寻址 `consolidation_candidate_id`，限定 `output_envelope_class`（`NEUTRAL_CANDIDATE_PROPOSITION | NEUTRAL_EXTRACTION_IR`），并通过 `authority_boundary_guard` 严禁铸造 `ClaimRef`/`FactRef` 或将置信度直接提升为事实。
- **溯源与离群保留**：完整保留 `source_episodic_candidate_refs[]`（`I-04`/`I-05`）；异议/离群情节严格遵循 `unmerged_outlier_disposition`（`PRESERVE_AS_STANDALONE_CANDIDATE | ATTACH_AS_DISSENTING_EVIDENCE`），严禁静默丢弃。
- **聚类阈值（`I-22`）**：`min_cluster_support_count [TO_VALIDATE]` 与 `cluster_similarity_threshold [TO_VALIDATE]`。

## 2. `ConflictSetProposalAndDAuthorityHandoffContract`

- **中性提案信封**：`CandidateConflictProposal` 携带 `emitter_owner: OWNER_E_MEMORY_COMPILER`、`authority_receiver: OWNER_D_CONFLICT_SET_AUTHORITY`、`conflict_type`（`DIRECT_CONTRADICTION_REBUT | PREMISE_UNDERCUT | TEMPORAL_SUPERSEDENCE_CANDIDATE | ENTITY_ATTRIBUTE_COLLISION | SCOPE_OVERLAP_AMBIGUITY`）以及基数 `>= 2` 的 `competing_candidate_refs[]`。
- **防静默覆盖守卫（`I-14`）**：`silent_overwrite_guard` 禁止编译器侧自行裁定胜者或丢弃竞争候选；Owner E 结果态与 Owner D 的 `ConflictSet` 裁决生命周期严格正交。

## 3. `ConsolidationForgetAndIdempotencyGateContract`

- **4 检查点 `I-20` ForgetFence**：强制在以下 4 个节点执行围栏校验：
  1. `WINDOW_OPEN`
  2. `PRE_CLUSTER`
  3. `PRE_SYNTHESIS_COMMIT`
  4. `PRE_D_HANDOFF`
  任一命中即执行 `ABORT_IMMEDIATELY_AND_STRIP_AFFECTED_CANDIDATES`，日志、摘要与提案中严禁回显已遗忘内容。
- **幂等与窗口参数（`I-16`、`I-22`）**：确定性 `idempotency_key` 保障相同窗口重放产出一致候选 ID；`window_duration_sec [TO_VALIDATE]`、`window_max_candidates [TO_VALIDATE]` 与 `window_lateness_grace_sec [TO_VALIDATE]`。

## 4. 可证伪验收门禁（`GATE-CM17-04-01`..`06`）

1. **`GATE-CM17-04-01`**：整合输出仅允许 `NEUTRAL_CANDIDATE_PROPOSITION` 或 `NEUTRAL_EXTRACTION_IR`；任何 `ClaimRef`/`FactRef` 铸造 fail-closed 拒绝。
2. **`GATE-CM17-04-02`**：全部 `source_episodic_candidate_refs[]` 与异议离群项无静默丢失。
3. **`GATE-CM17-04-03`**：`CandidateConflictProposal` 携带 `>= 2` 竞争引用并阻断编译器侧胜者裁定（`I-14`）。
4. **`GATE-CM17-04-04`**：全部 4 个 `I-20` ForgetFence 检查点立即中止并剥离受影响候选，零已遗忘内容回显。
5. **`GATE-CM17-04-05`**：相同整合窗口重放产生一致 `idempotency_key` 与候选 ID（`I-16`），与 `CM15-03 (#3419)` / `CM15-04 (#3420)` 零重叠。
6. **`GATE-CM17-04-06`**：`docs/en/` 与 `docs/zh-CN/` 双语对等（`I-23`/`I-24`）及全部数值阈值标注 `[TO_VALIDATE]`（`I-22`）100% 通过。
