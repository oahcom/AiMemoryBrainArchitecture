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
- 源版本：7c757128330f0b7ca82a4276c22144f43fa21383

# 编译器整合候选合成、中性 `ConflictSet` 移交与 4 检查点 `I-20` 门禁契约（`CM17-04`）

- **跟踪 Issue**：`#3540`（`CM17-04`，收口 `E-OPEN-01`）
- **第一阶段零碰撞交付**：独立 `Non-Canonical` 第一阶段规范草案，收口 `04-memory-compiler/README.md` 与 `04-memory-compiler/compiler-overview.md` 中的 `E-OPEN-01`（第二阶段规范批准与回链延后至重叠开放 PR 合入后执行）。
- **显式零重叠边界**：与 `CM15-03 (#3419)`（实体消解/别名合并）、`CM15-04 (#3420)`（抽取流水线/错误预算）及 `CM16-02`/`CM16-03` 严格互斥。
- **不变量**：`I-04`、`I-05`、`I-06`、`I-14`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`。
- **责任人**：主责 `Owner E`；会签 `Owner D`、`Owner B`、`Owner F`、`Owner G`、`Owner I`。

## 1. `CompilerConsolidationCandidateSynthesisContract`

- **确定性中性输出**：内容寻址 `consolidation_candidate_id`，携带 `output_envelope_class`（`NEUTRAL_CANDIDATE_PROPOSITION | NEUTRAL_EXTRACTION_IR`）及显式 `authority_boundary_guard`，禁止铸造 `ClaimRef`/`FactRef` 或将置信度晋升为 Fact。
- **溯源与离群点保留**：完整保留 `source_episodic_candidate_refs[]`（`I-04`/`I-05`）；异议/离群情景遵循 `unmerged_outlier_disposition`（`PRESERVE_AS_STANDALONE_CANDIDATE | ATTACH_AS_DISSENTING_EVIDENCE`），绝不静默丢弃。
- **聚类阈值（`I-22`）**：`min_cluster_support_count [TO_VALIDATE]` 与 `cluster_similarity_threshold [TO_VALIDATE]`。

## 2. `ConflictSetProposalAndDAuthorityHandoffContract`

- **中性提案信封（对齐跨模块契约 §15）**：`CandidateConflictProposal` MUST 携带 `schema_version`（`1.0.0`）、`proposal_id`、`proposal_version`、`emitter_owner: OWNER_E_MEMORY_COMPILER`、`authority_receiver: OWNER_D_CONFLICT_SET_AUTHORITY`、`actor_id`、`scope_id`、`correlation_id`、`causation_id`、`idempotency_key`、`proposal_payload_digest`（`RFC8785-JCS+SHA256`）、`conflict_type`（`DIRECT_CONTRADICTION_REBUT | PREMISE_UNDERCUT | TEMPORAL_SUPERSEDENCE_CANDIDATE | ENTITY_ATTRIBUTE_COLLISION | SCOPE_OVERLAP_AMBIGUITY`）以及 `competing_candidate_refs[]`（基数 `>= 2`）。
- **D 侧失败、超时与重复语义**：
  - 具有相同 `(idempotency_key, proposal_payload_digest)` 的重复投递 MUST 视为幂等空操作并返回先前的 Owner D `ConflictSet` 回执。
  - 相同 `idempotency_key` 但 `proposal_payload_digest` 不同时 MUST 失败封闭并返回 `IDEMPOTENCY_CONFLICT`。
  - Owner D 超时、`UNKNOWN` ACK 或瞬时不可用时，MUST NOT 丢弃提案或推进整合游标；Owner E MUST 进入 `D_HANDOFF_PENDING_RECONCILE`，且仅在重新通过 `PRE_D_HANDOFF` 后使用同一 `idempotency_key` 幂等重试。
- **静默覆盖守卫（`I-14`）**：`silent_overwrite_guard` 禁止编译器侧胜者裁决或丢弃竞争候选；Owner E 结果状态与 Owner D 的 `ConflictSet` 消解生命周期严格正交。

## 3. `ConsolidationForgetAndIdempotencyGateContract`

- **4 检查点 `I-20` ForgetFence 与 Owner D 屏障线性化**：必须在以下位置执行强制栅栏校验：
  1. `WINDOW_OPEN`：在读取窗口输入前校验 `d_forget_fence_cursor` 并获取 Owner D `ProducerWorkItem` 准入。
  2. `PRE_CLUSTER`：在候选聚类前立即重新校验 `d_forget_fence_cursor`。
  3. `PRE_SYNTHESIS_COMMIT`：先将不可变合成输出私密暂存，随后在任何可见性转换之前校验 `ForgetFence` 并向 Owner D 调用/解析 `RegisterDerivedDependency`（在 `PublishDerivedIfFenceCurrent` 提交可见性前，暂存输出保持严格私密）。
  4. `PRE_D_HANDOFF`：在 `CandidateConflictProposal` 可见前，重新校验 `ForgetFence` 并通过与 `InstallForgetFence` 可线性化的 Owner D `PublishDerivedIfFenceCurrent` 最终发布/移交门禁。
  持久化拒绝——即栅栏命中（`FORGET_FENCE_HIT`）、已关闭的 D 侧屏障（`PRODUCER_BARRIER_CLOSED`）或未校验的依赖登记（`DEPENDENCY_REGISTRATION_FAILED`）——MUST 失败封闭并执行 `ABORT_IMMEDIATELY_AND_STRIP_AFFECTED_CANDIDATES`，且在日志、摘要或提案中零遗忘内容回显。相反，瞬时 `UNKNOWN`/`UNAVAILABLE` 栅栏权威状态（`FORGET_FENCE_AUTHORITY_UNKNOWN`）MUST NOT 推断中止或剥离/丢弃私密暂存状态；其 MUST 失败封闭、零发布且零遗忘内容回显，进入非终态 `FAILED_PARKED`（对应 `compiler-state-and-producer-admission.md` §2 与 §C 中的 `UNKNOWN_RECONCILIATION`），同时保留私密暂存状态与稳定操作身份以待 Owner D 权威对账（绝不关闭 Owner D 屏障），直至权威栅栏校验恢复成功或持久化拒绝将其收敛为 `SUPPRESSED_NO_PUBLICATION`。处置状态映射严格区分第一阶段事件存储入口拒绝结果与 Owner D 规范的 E-to-D 终态处置词汇表（`compiler-state-and-producer-admission.md` §C）：`FORGOTTEN_TOMBSTONE` 仅为事件存储入口拒绝结果（`phase-1-event-store-contract.md`）；而在 E-to-D `CompleteProducerWork` 边界上，持久化的 `FORGET_FENCE_HIT`、`PRODUCER_BARRIER_CLOSED` 或 `DEPENDENCY_REGISTRATION_FAILED` 结果映射至 `SUPPRESSED_NO_PUBLICATION`（若在零输出时持久取消则映射至 `CANCELLED_NO_OUTPUT`）。
  - **Owner D 规范操作结果至交接处置映射表（`forget-fence-operation-and-publication-gate.md` §3.2、§3.5、§3.6、§3.9）**：

    | 结果类别 | Owner D 规范操作结果 | 编译器门禁分类 | 必需交接处置 |
    | --- | --- | --- | --- |
    | 持久化拒绝 | `FENCE_CLOSED`（§3.2 `RegisterProducerWork`） | `PRODUCER_BARRIER_CLOSED` | MUST 失败封闭并执行 `ABORT_IMMEDIATELY_AND_STRIP_AFFECTED_CANDIDATES`（E-to-D `CompleteProducerWork` 终态处置：`SUPPRESSED_NO_PUBLICATION` 或 `CANCELLED_NO_OUTPUT`），零遗忘内容回显。 |
    | 持久化拒绝 | `SOURCE_FENCED`（§3.5 `RegisterDerivedDependency`） | `FORGET_FENCE_HIT` | MUST 失败封闭并执行 `ABORT_IMMEDIATELY_AND_STRIP_AFFECTED_CANDIDATES`（E-to-D `CompleteProducerWork` 终态处置：`SUPPRESSED_NO_PUBLICATION` 或 `CANCELLED_NO_OUTPUT`），零遗忘内容回显。 |
    | 持久化拒绝 | `FENCE_ADVANCED_OR_COVERS_ANCESTOR`（§3.6 `PublishDerivedIfFenceCurrent`） | `FORGET_FENCE_HIT` | MUST 失败封闭并执行 `ABORT_IMMEDIATELY_AND_STRIP_AFFECTED_CANDIDATES`（E-to-D `CompleteProducerWork` 终态处置：`SUPPRESSED_NO_PUBLICATION` 或 `CANCELLED_NO_OUTPUT`），零遗忘内容回显。 |
    | 依赖登记错误 | `LINEAGE_INCOMPLETE`（§3.5 `RegisterDerivedDependency`） | `DEPENDENCY_REGISTRATION_FAILED` | MUST 失败封闭并执行 `ABORT_IMMEDIATELY_AND_STRIP_AFFECTED_CANDIDATES`（E-to-D `CompleteProducerWork` 终态处置：`SUPPRESSED_NO_PUBLICATION` 或 `CANCELLED_NO_OUTPUT`）；MUST NOT 归类为瞬时 `FORGET_FENCE_AUTHORITY_UNKNOWN`，零遗忘内容回显。 |
    | 瞬时 / 未决权威状态 | `FENCE_UNKNOWN`（§3.2/§3.5/§3.6/§3.9）、`DEPENDENCY_NOT_DURABLE`（§3.6）、`STORAGE_ATOMICITY_UNAVAILABLE`（§3.6）、`RECONCILIATION_UNAVAILABLE`（§3.9） | `FORGET_FENCE_AUTHORITY_UNKNOWN` | MUST 失败封闭进入非终态 `FAILED_PARKED`（保留私密暂存状态与稳定操作身份以待 Owner D 对账）；MUST NOT 过早剥离候选或关闭 Owner D 屏障，零发布且零遗忘内容回显。 |
- **幂等与窗口重放规则（`I-16`、`I-22`）**：
  - 确定性 `idempotency_key` 与 `consolidation_candidate_id` MUST 基于 `(scope_id, window_id, canonical_sorted(source_episodic_candidate_refs[]), input_episodes_digest, clustering_policy_version, schema_version)` 通过 `RFC8785-JCS+SHA256` 计算。
  - 输入 MUST 在哈希或聚类前按 `(source_event_ts, episodic_candidate_id)` 字典序排序，确保重放顺序绝不改变候选 ID。
  - 在相同 `(scope_id, window_id)` 下以不同的 `input_episodes_digest` 或 `clustering_policy_version` 重放 MUST 失败封闭并返回 `IDEMPOTENCY_CONFLICT`，除非分配新的 `window_id`。
  - 在合成提交或 D 移交 ACK 前发生崩溃恢复时，恢复流程 MUST 查询既有 `idempotency_key` 状态：摘要一致则恢复而不铸造新 ID，摘要不一致则失败封闭并返回 `IDEMPOTENCY_CONFLICT`。
  - 窗口参数：`window_duration_sec [TO_VALIDATE]`、`window_max_candidates [TO_VALIDATE]` 与 `window_lateness_grace_sec [TO_VALIDATE]`。

## 4. 可证伪验收门禁（`GATE-CM17-04-01`..`06`）

1. **`GATE-CM17-04-01`**：整合严格输出 `NEUTRAL_CANDIDATE_PROPOSITION` 或 `NEUTRAL_EXTRACTION_IR`；任何 `ClaimRef`/`FactRef` 铸造失败封闭。
2. **`GATE-CM17-04-02`**：完整保留全部 `source_episodic_candidate_refs[]` 与异议离群点，无静默丢失。
3. **`GATE-CM17-04-03`**：`CandidateConflictProposal` 携带全部 §15 信封字段、`>= 2` 竞争引用及幂等/冲突/超时 D 移交语义，并阻断编译器侧胜者裁决（`I-14`）。
4. **`GATE-CM17-04-04`**：全部 4 个 `I-20` ForgetFence 检查点按 §3 一对一映射表与 Owner D 生产者屏障 / 依赖登记 / 发布门禁线性化：持久化 Owner D 拒绝与 `RegisterDerivedDependency` 谱系拒绝（`FENCE_CLOSED` -> `PRODUCER_BARRIER_CLOSED`、`SOURCE_FENCED` -> `FORGET_FENCE_HIT`、`FENCE_ADVANCED_OR_COVERS_ANCESTOR` -> `FORGET_FENCE_HIT`、`LINEAGE_INCOMPLETE` -> `DEPENDENCY_REGISTRATION_FAILED`）执行 `ABORT_IMMEDIATELY_AND_STRIP_AFFECTED_CANDIDATES`（`SUPPRESSED_NO_PUBLICATION`/`CANCELLED_NO_OUTPUT`），而瞬时/未决 Owner D 结果（`FENCE_UNKNOWN`、`DEPENDENCY_NOT_DURABLE`、`STORAGE_ATOMICITY_UNAVAILABLE`、`RECONCILIATION_UNAVAILABLE` -> `FORGET_FENCE_AUTHORITY_UNKNOWN`）失败封闭进入非终态 `FAILED_PARKED` 并保留私密状态与稳定操作身份以待 Owner D 对账且绝不过早剥离候选，全部保持零遗忘内容回显。
5. **`GATE-CM17-04-05`**：重放相同整合窗口通过规范排序与 `IDEMPOTENCY_CONFLICT` 守卫产生完全一致的 `idempotency_key` 与候选 ID（`I-16`），且与 `CM15-03 (#3419)` / `CM15-04 (#3420)` 零重叠。
6. **`GATE-CM17-04-06`**：双语 `docs/en/` 与 `docs/zh-CN/` 一致性（`I-23`/`I-24`）及全部数值阈值的 `[TO_VALIDATE]` 标注（`I-22`）100% 通过。
