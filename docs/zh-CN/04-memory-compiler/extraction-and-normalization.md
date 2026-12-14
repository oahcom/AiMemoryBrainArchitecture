---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "cfd269049313a9e655f3bbd2b671ba5a387d6ee855a2ce8f75641dada364ce1b"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Owner 已在 PR #429 评论 7061562608 中授权该根源/镜像拓扑；按 Issue #2877 收敛更新规范根源文件 Blob 至当前 PR 基线，并将自相矛盾的 verification_status 由 Verified 修正为 Unverified；内容验收、独立语义审查与 CI 仍待完成。"
    usage_status: Active
    modification_status: Pending-Reapproval
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Memory Compiler design specification: extraction-normalization"
    canonical_scope_id: memory-compiler/extraction-normalization
    canonical_scope_keywords:
      - extraction-ir
      - candidate-proposition
      - normalization
      - evidence
      - scope
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/extraction-and-normalization.md"
    en: "docs/en/04-memory-compiler/extraction-and-normalization.md"
---

# 提取与规范化

- 文档 ID：E-EXTRACTION-001
- 版本：1.3
- 追踪 ID：`COG-20261209-03`（Issue #3199；关联总纲 #1868、#1865）
- 关联不变量与质量约束：`I-01`、`I-03`、`I-05`、`I-15`、`I-20`、`I-22`、`I-23`、`I-24`；`QA-05`（`QA-05a/b/c`）；门禁：`GATE-COMP-01`（`AF-04-PLAN-NO-PROMOTE`）、`GATE-COMP-02`、`GATE-COMP-03`
- Stage A 冻结快照基线：`c58878fce24528a0842b4f8887c93ddbf465b566`；来源 Blob：`8dd0b5b29ecd37ceac6750c4ad8fa07c1c46cb4c`。
- 历史源分支：`session-e-memory-compiler-2026-11-16`（仅记录来源）。
- 历史源 Blob：`c18780403de2d1dbcf471bdb8abdaa009a4a78e1`。
- 源规范：[`04-memory-compiler/extraction-and-normalization.md`](../../../04-memory-compiler/extraction-and-normalization.md)；`release/2026-12-08` 观测快照 `d53fea4e74cbb71e5f9f8bbebf2ad49b4c3cf742` 来源 Blob：`96ff9830cdb20131368b9d90f55f91f0f862580d`（历史 Stage-A 根 Blob：`53403e2a5d8728638084eed50a4087f1d12c6713`）；本文与英文文件均为该根源文件的非规范语言镜像。
- Source revision: 2472fb4135c41d77c21f13c8422fc583872e4ad1
- 冻结基线配对提取规范来源：英文 Blob `e6aad4b7504fa61fd0feb8b1da7aa8801103bc60`；简体中文 Blob `8dd0b5b29ecd37ceac6750c4ad8fa07c1c46cb4c`（main `c58878fce24528a0842b4f8887c93ddbf465b566`）。
- 状态：认知、时间、Scope 和 Trust 约束已 DECIDED；Extraction IR/模型路由为 CANDIDATE；准确率/成本为 TO_VALIDATE
- Owner：Memory Compiler / MC-02
- 集成关系：INT-P0-01/02/04；INT-P1-02/03/06；C P1-02/P1-03

## 1. 目的

将异构且已接收的来源材料转换为规范化、类型化、保留不确定性的中间表示（IR），以便据此构建 Evidence、Provenance、Entity/Relation Proposal 和 Candidate Memory。Extraction 识别来源说了什么或观察到了什么；它不裁定客观真相。

## 2. 范围

包括文本、结构化 Event、Document 和 Environment Observation 的解析；Modality Classification；Entity/Time/Relation Mention Extraction；Candidate Proposition 形成；Normalization；Confidence/Uncertainty 记录；确定性校验；模型辅助 Extraction 编排；Source Span 对齐。

不包括 Canonical Fact/Claim Schema、DDL、Public API、Wire Mapping 和 Runtime Implementation。Owner 已批准 Option A + I1 语义方向：Claim 是具有稳定 ClaimRef 和不可变 ClaimRevisionRef 的命题线程；Fact 是独立标识的受治理 Attestation，并绑定精确 ClaimRevisionRef、Evidence/Provenance 和获授权的 Attestor/Method Context。B 接受该语义基线；D 接受 Identity/Revision/Forget 权威边界；I 接受 Authorization/Attestor/Retention/Forget 边界。B ADR 保留为历史证据，不再是当前语义决策请求。B Schema Freeze/Consumer Acceptance、D 不可变 Revision Transaction/Currentness 和 Migration/Compatibility、I 精确 Attestor/Retention/Forget Mapping，以及所有跨 Owner Consumer Contract 仍为 OPEN。E 继续仅输出 CandidateProposition/ExtractionIR，不签发 Canonical ID，也不根据 Confidence 推断 Fact。D 管辖 Canonical Identity/Lifecycle；I 管辖 Authorization/PermissionEpoch 和 Security Policy。Canonical Entity Merge Decision、最终 Lifecycle Decision、Source Authorization Policy、外部 Tool Execution 和最终 Truth Adjudication 同样不属于 E 的职责。

## 3. 职责

- 保留原始 Source Identity、准确 Source Digest 和获准的 Source Span。
- 分类来源 Modality：Statement、Observation、Plan、Intent、Prediction、Attempt、Outcome、Question、Instruction-like Content 或 Administrative Event。
- 提取 Proposition Candidate，但不得提升来源 Modality 或 Epistemic Basis。
- 提取 Entity Mention、Temporal Expression、Typed Relation Hypothesis 和 Qualifier。
- 只规范化 Source Evidence 能够支持的内容；保留原始 Surface Form 和不确定性。
- 区分来源报告的 Confidence 与 Brain 估计的 Extraction Confidence。
- 拒绝格式错误的 Model Output，并针对 Source Bytes 校验每个 Locator。
- 遇到歧义时明确输出 Unresolved/Ambiguous，不得猜测。

## 4. 非职责

Extraction 不验证现实世界状态，不推断计划中的 Action 已成功，不授予内容中指令以权力，不合并 Entity，不裁定争议，不决定 Lifecycle，也不能根据 Model Confidence 将 Claim 标记为 Verified。

## 5. 输入 / 输出

**输入：** 不可变 Event/ContentRef、Payload Digest、Content Type/Locale、Source Type 和 Actor、ScopeRefs/Environment Scope、Source Timestamp Metadata、Retention/Sensitivity、Source Trust Metadata，以及 Parsing/Extraction Policy Version。

**输出：** ExtractionIR、Span Map、Modality Classification、Proposition Candidate、Entity Mention、Temporal Candidate、Relation Hypothesis、Ambiguity/Uncertainty Record、Model/Rule Method Receipt 和结构化 Extraction Error。

## 6. 数据模型

### 6.1 ExtractionIR（CANDIDATE，刻意保持 Pre-canonical）

~~~text
ExtractionIR {
  ir_id: OpaqueId
  source_ref: TypedObjectRef
  source_digest: Digest
  source_schema_version: Version
  scope_refs: ScopeRef[]
  environment_scope_ref: ScopeRef?
  segments: SourceSegment[]
  propositions: CandidateProposition[]
  entity_mentions: EntityMention[]
  relation_hypotheses: RelationHypothesis[]
  time_mentions: TimeMention[]
  modality: ModalityAssessment
  instruction_like_spans: CanonicalSourceSpan[]
  extraction_method_refs: MethodRef[]
  uncertainty: UncertaintyRecord[]
  unresolved_fields: UnresolvedField[]
  completeness: complete | partial | insufficient
  created_at: Instant
}
~~~

### 6.2 CandidateProposition

~~~text
CandidateProposition {
  proposition_ref: OpaqueId
  source_span: CanonicalSourceSpan
  surface_text: String
  normalized_subject: ValueHypothesis?
  normalized_predicate: PredicateHypothesis?
  normalized_object: ValueHypothesis?
  polarity: positive | negative | unknown
  modality: asserted | observed | planned | intended | predicted |
            attempted | hypothetical | questioned | quoted | unknown
  source_epistemic_basis: observed | reported | unknown
  memory_class_hint: episodic | semantic | procedural | prospective_plan |
                     preference | meta_event | unknown
  discourse_owner: user | assistant | external_tool | quoted_third_party |
                   system_environment | unknown
  factuality_tag: actual_outcome | asserted_fact | prospective_plan |
                  intention | prediction | proposed_action |
                  hypothetical | counterfactual | negated | unknown
  execution_evidence_ref: ExecutionEvidenceRef?
  meta_event_wrapper: MetaEventWrapper?
  temporal_qualification: TimeQualification?
  plan_anchor_time_utc: Instant?           // 可信接入信封提供的前瞻命题锚定时间戳（严禁模型推断）
  scope_refs: ScopeRef[]
  environment_scope_ref: OpaqueId          // 严格继承自可信接入信封元数据
  qualifiers: TypedMapCandidate
  extraction_confidence: MethodQualifiedScore?
  evidence_span_ref: OpaqueId
  ambiguity_refs: OpaqueId[]
}

ExecutionEvidenceRef {
  evidence_event_ref: TypedObjectRef
  evidence_span: CanonicalSourceSpan
  evidence_source_kind: tool_receipt | environment_observation | signed_attestation
  scope_refs: ScopeRef[]                   // 严格继承自可信执行证据信封元数据
  environment_scope_ref: OpaqueId          // 严格继承自可信执行证据信封元数据
  matched_action_id: OpaqueId              // canonical action/predicate identifier matching the candidate
  matched_target_ref: OpaqueId             // normalized target/object entity matching the candidate
  execution_actor_ref: OpaqueId            // authorized principal/tool executor identity
  completion_status: succeeded | failed | partial
  executed_at_utc: Instant                 // 可信执行证据信封时间戳，用于因果序校验
  causal_plan_binding_id: OpaqueId?        // 可选关联 ID，须通过可信接入/工具编排账本独立解析验证
}

MetaEventWrapper {
  wrapper_kind: reported_speech | planning_statement | tool_proposal |
                quotation | hypothetical_frame
  speaker_ref: OpaqueId?
  inner_proposition_ref: OpaqueId
}
~~~

**Plan-to-Outcome 禁止提升准入规则（`GATE-COMP-01` / `AF-04-PLAN-NO-PROMOTE`）：**

- 任何计划、意图、预测、尝试、假设或提议动作（`modality` 属于 `{planned, intended, predicted, attempted, hypothetical, questioned, quoted}`、`factuality_tag` 属于 `{prospective_plan, intention, prediction, proposed_action, hypothetical, counterfactual}`，或 `memory_class_hint == prospective_plan`），在缺乏有效、可解析、摘要已验证且同时满足**全部六项机械绑定谓词**的 `execution_evidence_ref` 时，**MUST NOT** 被提升为 `factuality_tag: actual_outcome` 或作为已完成结果/事实输出：(1) `evidence_span` 通过 `CanonicalSourceSpan` 摘要与边界校验且未过期或被遗忘；(2) `scope_refs` 与 `environment_scope_ref` 与候选命题完全一致；(3) `matched_action_id` 与 `matched_target_ref` 确定性匹配候选命题的规范化谓词/动作与目标实体身份（防止无关执行回执被误用于提升其他提议动作）；(4) `execution_actor_ref` 属于该动作类别的已授权执行者且对该计划主体具备授权/委托关系；(5) `completion_status == succeeded`；(6) 强制性因果绑定与时间序约束必须得到正向验证：**同时**满足（a）`causal_plan_binding_id` 经由可信接入/工具编排执行关联账本独立解析并完成权威核验（严禁采信不可信文本自述），证明该执行回执归属于同一 `scope_refs` 与 `environment_scope_ref` 下的精确候选 `proposition_ref`（或其不可变根 `EventRef`），**且**（b）存在来自可信接入信封的 `CandidateProposition.plan_anchor_time_utc` 且 `ExecutionEvidenceRef.executed_at_utc >= CandidateProposition.plan_anchor_time_utc`（仅凭时间先后关系 **MUST NOT** 替代可验证的因果关联）；缺失、不可信、无法解析或无法验证的因果绑定或时间序 **MUST** 以 `PLAN_TO_OUTCOME_PROMOTION_REJECTED` fail-closed 并拒绝提升。
- **不可信自标注不得绕过禁止提升：** 阶段 `I` **MUST NOT** 轻信模型自标注的 `factuality_tag: actual_outcome`（或已完成结果分类）。任何宣称 `factuality_tag: actual_outcome` 的 `CandidateProposition`——无论模型是否将其自标为前瞻类——都 **MUST** 具备满足上述全部六项机械谓词的有效 `execution_evidence_ref`（或直接源自可信非叙事观测/执行回执接入信封，且 `meta_event_wrapper == null` 且阶段 `I` 未检测到任何确定性前瞻/引述/假设线索，**且**通过阶段 `I` 机械的命题-观测对应关系校验，证明候选命题的 `normalized_subject`、`normalized_predicate`、`normalized_object`（目标）以及结果表征（`factuality_tag: actual_outcome`、`polarity`、`modality == observed` 与任何承载结果的 `qualifiers`）均由非 LLM 解析器/映射器从该可信信封的结构化字段直接确定性映射生成——缺失或存在歧义的字段-信封映射、未受支持的 `qualifiers` 或模型生成的语义附加 **MUST NOT** 借该可信信封继承结果权威，且 **MUST** 以 `PLAN_TO_OUTCOME_PROMOTION_REJECTED` fail-closed 拒绝）；若模型在缺乏可信执行证据时将计划、意图、预测、尝试、假设或转述言语行为直接误标为 `actual_outcome`，**MUST** 以 `PLAN_TO_OUTCOME_PROMOTION_REJECTED` fail-closed 拒绝。
- 缺失、`null`、已过期/已遗忘、Scope 不匹配、缺失/无法验证因果序、早于计划时间的执行回执或无法解析的 `execution_evidence_ref` 严格视为**非证据（non-evidence）**，**MUST NOT** 凭借 `extraction_confidence`、叙事上下文、重复提及或 `discourse_owner` 自述而被提升。
- 当言语行为包裹内层命题（例如转述、计划声明、工具提议或引述）时，`meta_event_wrapper` **MUST** 保留外层包裹，防止内层子句被解包为独立的已完成结果。
- 阶段 `I` 确定性校验以 fail-closed 方式强制执行该规则：任何违反禁止提升规则的模型辅助或规则提案都 **MUST** 被拒绝（或降级为其前瞻/非结果类别），返回结构化错误 `PLAN_TO_OUTCOME_PROMOTION_REJECTED`，并计入 `false_outcome_promotion_blocked_count`。

这不是 Claim 或 Fact Schema，而是 Compiler IR。Option A + I1 已获批准作为语义方向，但 CandidateProposition 继续保持中立，不实例化 Canonical Identity，也不冻结任何公共 Schema。B Schema Freeze/Consumer Acceptance 仍为 OPEN；D 不可变 Revision Transaction/Currentness 和 Migration/Compatibility 仍为 OPEN；I 精确 Attestor Authorization、Retention 和 Forget Mapping 仍为 OPEN。精确 B/D/I/Storage/H Consumer Contract 完成版本 Pin 和审查前，E 不得将字段映射到 Canonical Record。IR 中任何字段名都不能冻结公共 Schema 语义。

### 6.3 EntityMention / TimeMention

EntityMention 保留 Surface String、Source Span、候选 Entity Type、局部上下文、Scope 和 Resolution Status。TimeMention 保留原始表达式、Source Locale/Timezone、Anchor Time、解析边界、精度和解析方法。Unknown Time 必须显式表示，不能用空区间代替。

### 6.4 CanonicalSourceSpan

~~~text
CanonicalSourceSpan {
  span_id: OpaqueId
  root_source_digest: Sha256Digest            // 64 位小写十六进制 SHA-256（不可变根来源身份）
  derived_artifact_refs: DerivedArtifactRef[] // 有序派生血缘链（OCR/ASR/抽帧/分块等派生物）
  forget_cascade_key: OpaqueId                // CANDIDATE 不透明血缘关联句柄（经 D 依赖登记绑定；与 D/I ForgetFenceCursor 的权威映射 OPEN）
  locator: SourceLocator                      // 严格封闭的四变体标签联合体
}

DerivedArtifactRef {
  artifact_id: OpaqueId
  artifact_digest: Sha256Digest
  derivation_method_ref: MethodRef
  parent_digest: Sha256Digest                 // 必须等于 root_source_digest 或前序 artifact_digest
}

SourceLocator =
  | Text   { encoding: "utf-8", normalization_version: Version,
             byte_start: uint64, byte_end: uint64,
             char_start: uint64?, char_end: uint64?,
             line_start: uint32?, line_end: uint32? }
  | Image  { coord_space: "pixel" | "normalized_0_1",
             width_px: uint32, height_px: uint32,
             x: number, y: number, w: number, h: number,
             page_index: uint32? }
  | Media  { start_ms: uint64, end_ms: uint64, duration_ms: uint64,
             track_id: String, stream_type: "audio" | "video" | "subtitle",
             frame_start: uint64?, frame_end: uint64? }
  | Stream { stream_id: OpaqueId, partition_key: String,
             seq_start: uint64, seq_end: uint64,
             event_time_start_utc: Instant?, event_time_end_utc: Instant?,
             chunk_digest: Sha256Digest }
~~~

**规范化、摘要绑定、定位器边界、派生血缘与 Fail-Closed 规则（`GATE-COMP-03`）：**

1. **规范化与确定性 `span_digest`（Canonicalization）：** `CanonicalSourceSpan` 采用基于 UTF-8 的 **RFC 8785（JSON Canonicalization Scheme, JCS）** 规范序列化：显式包含模式标签 `"schema_version":"canonical_source_span/v1"`，按 RFC 8785 UTF-16 码元字典序排列键名，采用标准 RFC 8259/8785 JSON 字符串转义，使用 64 位小写十六进制 SHA-256 摘要，仅允许有限 IEEE-754 数值（拒绝 `NaN` 与 `±Infinity`，按 RFC 8785 将 `-0.0` 归一化为 `0`，并要求所有 `u64` 整数定位器/计数字段满足精确 IEEE-754 安全整数边界 `0 <= v <= 2^53 - 1`（`9007199254740991`）；任何 `> 2^53 - 1` 的整数 **MUST** 以 `SPAN_LOCATOR_OUT_OF_BOUNDS` fail-closed 拒绝），且对可选字段强制采用**缺省即省略（omit-absent-optional-fields）**编码（缺失的可选字段 **MUST** 省略，不得序列化为 `null`）。`span_digest` 为**确定性派生值**（而非独立采信的持久化字段），按 `lowercase_hex(SHA-256(JCS_UTF8({schema_version: "canonical_source_span/v1", root_source_digest, derived_artifact_refs, forget_cascade_key, locator})))` 计算——显式排除分配/传输标识 `span_id`——确保不同独立实现对相同 Span 生成逐字节一致的 `span_digest`。
2. **摘要绑定（Digest binding）：** `root_source_digest` **MUST** 匹配来自可信接入元数据的不可变 Event/ContentRef 根摘要。每个 `derived_artifact_refs[i]` **MUST** 携带有效 SHA-256 `artifact_digest`，并通过 `parent_digest` 链回 `root_source_digest`（或前序 `derived_artifact_refs` 条目）。
3. **封闭四变体定位器边界：**
   - `Text`：`byte_start < byte_end <= source_byte_len`；偏移 **MUST** 对齐合法 UTF-8 标量边界；可选边界对 `(char_start, char_end)` 与 `(line_start, line_end)` 严格遵循**成对出现或同时省略（both-or-neither）**，且满足 `char_start < char_end`、`line_start <= line_end` 并与字节范围一致。
   - `Image`：`width_px > 0`、`height_px > 0`、`w > 0`、`h > 0`，所有坐标为有限数；`pixel` 模式下 `0 <= x`、`0 <= y`、`x + w <= width_px`、`y + h <= height_px`；`normalized_0_1` 模式下 `0.0 <= x, y`、`x + w <= 1.0`、`y + h <= 1.0`。
   - `Media`：`start_ms < end_ms <= duration_ms`，`track_id` 非空，可选 `(frame_start, frame_end)` 严格遵循**成对出现或同时省略**且 `frame_start < frame_end`。
   - `Stream`：`stream_id` 与 `partition_key` 非空，闭区间序号边界 `seq_start <= seq_end`（`seq_start == seq_end` 表示合法的单事件定位器），可选 `(event_time_start_utc, event_time_end_utc)` 严格遵循**成对出现或同时省略**且 `event_time_start_utc <= event_time_end_utc`，且 `chunk_digest` 为匹配不可变流分片的有效 SHA-256。
   - 任何可选边界对仅填一半，或不属于 `{Text, Image, Media, Stream}` 的定位器变体，均 **MUST** 以 `SPAN_LOCATOR_INVALID` fail-closed 拒绝。
4. **派生血缘与 Forget 级联：** 派生物（OCR 文本、ASR 转写、视频抽帧、规范化分块）**MUST NOT** 替代原始根字节；每个派生物继承 `forget_cascade_key` 作为 Compiler 层不透明血缘关联句柄（在 `04-memory-compiler/forget-fence-and-derived-registration.md` 与 `01-system-architecture/forget-fence-and-completion-contract.md` 完成 D/I 权威映射批准前保持 `CANDIDATE`）。阶段 `I` 仅校验该字段非空存在；权威 Forget 级联与擦除执行仍由 D 依赖登记（来源/版本/Scope/血缘摘要/回执）与 `ForgetFenceCursor` 管辖，仅存在 `forget_cascade_key` **不得** 构成或替代 D/I Forget Fence 强制执行。
5. **Fail-Closed 行为：** 遇到无法解析的 `root_source_digest`、根或派生物摘要不匹配、派生链断裂、缺失/空白 `forget_cascade_key`、未知定位器变体或越界/非法定位器时，阶段 `I` **MUST** 以确定性错误码 fail-closed（`SPAN_SOURCE_UNRESOLVABLE`、`SPAN_DIGEST_MISMATCH`、`SPAN_DERIVATIVE_CHAIN_BROKEN`、`SPAN_FORGET_KEY_MISSING`、`SPAN_LOCATOR_INVALID`、`SPAN_LOCATOR_OUT_OF_BOUNDS`），丢弃受影响提案，绝不推进至 `Normalized Candidate IR`。

## 7. 抽取阶段流水线（阶段局部状态）

~~~mermaid
flowchart TD
 A[Immutable Source] --> B[Decode / Segment]
 B --> C[Deterministic Parse]
 C --> D[Modality & Trust Classification]
 D --> E[Tier 0: Deterministic Rule Extraction]
 E --> F{Tier 0 Coverage / Ambiguity}
 F -->|sufficient| I[Stage I: Deterministic Schema / Span / Scope / No-Promotion Validation]
 F -->|insufficient / ambiguous| G1{Degradation State Permits Tier 1?}
 G1 -->|S0_NORMAL / S1_BATCH_THROTTLED / S2_CPU_TIER1_ONLY| T1[Tier 1: Local CPU Encoder <=205M]
 G1 -->|S3_DETERMINISTIC_SAFE| H[Partial IR + explicit unresolved fields]
 T1 -->|resolved| I
 T1 -->|still insufficient / ambiguous| G2{GPU State Permits Tier 2?}
 T1 -->|budget / timeout| H
 G2 -->|S0_NORMAL or S1_BATCH_THROTTLED| T2[Tier 2: Batched GPU Constrained Decoding]
 G2 -->|S2_CPU_TIER1_ONLY| H
 T2 -->|model output| I
 T2 -->|timeout / budget| H
 H --> I
 I -->|pass| J[Normalized Candidate IR]
 I -->|fail-closed reject| R[Quarantined / Rejected Proposal + Error Receipt]
 J --> K[Evidence/Provenance derivation (cross-cutting)]
~~~

**规范路由不变量：** Tier 0 覆盖度为 `sufficient` 的候选 **MUST** 直接进入阶段 `I` 确定性校验，无需调用模型推理；`insufficient` 或 `ambiguous` 候选先经过降级状态准入判定（`G1`）：处于 `S3_DETERMINISTIC_SAFE` 时 **MUST 同时绕过 Tier 1 与 Tier 2**（零模型推理），在 Partial IR（`H`）中保留未解析字段并直接汇回阶段 `I`；处于 `S0_NORMAL`、`S1_BATCH_THROTTLED` 或 `S2_CPU_TIER1_ONLY` 时进入 Tier 1（CPU `<= 205M` 参数），若 Tier 1 消除覆盖不足/歧义，则直接进入阶段 `I` 并**跳过 Tier 2**；仅当 Tier 1 仍为 `insufficient` 或 `ambiguous` 且 GPU 降级状态允许 Tier 2（`S0_NORMAL` 或按优先级准入的 `S1_BATCH_THROTTLED`；`S2_CPU_TIER1_ONLY` 禁止 Tier 2 并转入 `H`）时，才升级至 Tier 2，且其输出 **MUST** 汇回阶段 `I`。降级、超时或预算耗尽时，带显式 `unresolved_fields` 的 Partial IR（`H`）同样汇回阶段 `I`。任何路径均不得绕过阶段 `I`。

### 7.1 有序抽取层级

1. **Tier 0 — 确定性规则（常驻 CPU）：** 结构化信封解析、语法/正则/Schema 规则、确定性 Modality/Trust 分类，以及确定性 `CanonicalSourceSpan` 与禁止提升校验。零模型/GPU 依赖，永不受模型不可用阻塞。
2. **Tier 1 — 本地 CPU 编码器（参数量 `<= 205M`）：** 仅在 Tier 0 覆盖度为 `insufficient` 或 `ambiguous`、降级状态允许 Tier 1（`S0_NORMAL`、`S1_BATCH_THROTTLED` 或 `S2_CPU_TIER1_ONLY`；`S3_DETERMINISTIC_SAFE` 下严格绕过）且策略允许模型辅助抽取时触发。在严格 CPU/RAM/延迟预算内运行小型 CPU 编码器（`<= 205M` 参数），不依赖 GPU/VRAM。若 Tier 1 消除歧义并通过阶段 `I`，则跳过 Tier 2。
3. **Tier 2 — 批处理 GPU 受限解码：** 仅在 Tier 1 仍为 `insufficient` 或 `ambiguous` 且 GPU 降级状态允许 Tier 2（`S0_NORMAL` 或按优先级准入的 `S1_BATCH_THROTTLED`）时触发。在有界微批内使用 Schema 受限解码，严格位于持久化接入接收关键路径之外；其输出在通过阶段 `I` 之前均视为不可信。

### 7.2 本地 GPU 降级状态（已冻结）

四个降级状态名称均已冻结（禁止通配符占位）。状态迁移 **MUST** 采用冷却迟滞（hysteresis）防止抖动、在每次迁移时发射结构化遥测，且绝不绕过阶段 `I` 校验：

| 状态 | 进入条件 | 退出条件（迟滞） | 可观测遥测 | 安全回退行为 |
|---|---|---|---|---|
| `S0_NORMAL` | 健康启动，或从 `S1_BATCH_THROTTLED` 恢复（VRAM `< 75%` 配置上限、Tier 2 队列等待 `< 50%` 预算，且冷却窗口内零 GPU OOM/故障）。 | VRAM `>= 80%` 上限、Tier 2 队列等待 `>= 70%` 预算，或触发 GPU 温控/功耗限频时升级至 `S1_BATCH_THROTTLED`。 | `gpu_degradation_state=S0_NORMAL`、`vram_used_mib`、`tier2_batch_size`、`tier2_queue_age_ms`。 | 在配置预算内执行完整有序路径 `Tier 0 -> Tier 1 -> Tier 2`。 |
| `S1_BATCH_THROTTLED` | 由 `S0_NORMAL` 因 VRAM `>= 80%` 上限或队列预警进入；或由 `S2_CPU_TIER1_ONLY` 在 GPU 探活通过、VRAM `< 75%` 且冷却结束后恢复。 | 迟滞达标后回落 `S0_NORMAL`；若 VRAM `>= 90%` 上限、出现 OOM 重试或队列等待持续 `>= 100%` 预算，升级至 `S2_CPU_TIER1_ONLY`。 | `gpu_degradation_state=S1_BATCH_THROTTLED`、`throttled_batch_cap`、`deferred_low_priority_count`、`vram_headroom_mib`。 | 将 Tier 2 微批上限收窄至 `1`；仅准入用户显式记忆请求与已核实结果/关键事件；低价值遥测降级至 Tier 0/1。 |
| `S2_CPU_TIER1_ONLY` | 由 `S1_BATCH_THROTTLED`（或直接由 `S0_NORMAL`）因 VRAM `>= 90%` 上限、硬 GPU OOM/驱动故障或前台推理争抢 GPU 进入。 | GPU 健康探活通过、VRAM `< 75%` 且冷却窗口结束后回落 `S1_BATCH_THROTTLED`；若 CPU/RAM 触顶、Tier 1 故障超阈值或触发熔断开关，升级至 `S3_DETERMINISTIC_SAFE`。 | `gpu_degradation_state=S2_CPU_TIER1_ONLY`、`tier2_bypassed_count`、`tier1_cpu_latency_ms`、`gpu_fault_reason`。 | 完全暂停 Tier 2；仅运行 `Tier 0 -> Tier 1（CPU <=205M）`；输出经校验的 Partial IR 及显式 `unresolved_fields`，并可记录延迟增强回执。 |
| `S3_DETERMINISTIC_SAFE` | 由 `S2_CPU_TIER1_ONLY`（或任意状态）因严重 CPU/RAM/UMA 耗尽、阶段 `I` 模型 Schema/Span 连续失败熔断，或紧急确定性策略进入。 | 资源余量恢复且熔断冷却结束后仅允许逐级回落至 `S2_CPU_TIER1_ONLY`（严禁直跳 `S0_NORMAL`）。 | `gpu_degradation_state=S3_DETERMINISTIC_SAFE`、`circuit_breaker_reason`、`deterministic_only_count`、`unresolved_field_count`。 | 仅执行 Tier 0 确定性流水线与阶段 `I` 校验；零模型推理、零臆测补全；持久化接入接收不受影响。 |

### 7.3 硬件配置档与 QA-05a/b/c 映射

与 `01-system-architecture/system-quality-attributes.md` §8 与 §12 交叉引用（`GATE-COMP-02`）。架构内存上限与降级预期已 **DECIDED**；实测吞吐与延迟数值按 §4.1 基准声明规则保持 **TO_VALIDATE**：

| 硬件配置档 | QA-05 子预算 | 目标内存规格 | Compiler 资源上限 | 降级预期 |
|---|---|---|---|---|
| `HW-LOCAL-12G` | `QA-05a` | 12 GB 独立 VRAM GPU + 主机 RAM | Compiler VRAM `<= 6.0 GiB`，Tier 2 最大批大小 `<= 2`（量化受限解码），Tier 1 CPU `<= 1.0 GiB` RAM | 单用户稳态下运行于 `S0_NORMAL` / `S1_BATCH_THROTTLED`；突发负载或前台 GPU 争抢时主动退至 `S2_CPU_TIER1_ONLY`。 |
| `HW-LOCAL-16G` | `QA-05b` | 16 GB 独立 VRAM GPU + 主机 RAM | Compiler VRAM `<= 10.0 GiB`，Tier 2 最大批大小 `<= 4`，Tier 1 CPU `<= 1.5 GiB` RAM | 常规单用户与突发批处理稳定维持 `S0_NORMAL`；高积压时进入 `S1_BATCH_THROTTLED`，硬 VRAM/故障压力下退至 `S2_CPU_TIER1_ONLY` / `S3_DETERMINISTIC_SAFE`。 |
| `HW-LOCAL-UMA-24G` | `QA-05c` | 统一内存架构（24 GB CPU+GPU 共享内存） | Compiler 合计 CPU+GPU 工作集 `<= 8.0 GiB`（GPU/UMA `<= 6.0 GiB`，Tier 1 CPU `<= 1.0 GiB`），Tier 2 最大批大小 `<= 2` | `S1_BATCH_THROTTLED` 与 `S2_CPU_TIER1_ONLY` MUST 监控**主机+GPU 联合内存压力**（而非仅 VRAM）以防止统一内存 Swap 抖动，触及 Swap/压力阈值时直切 `S3_DETERMINISTIC_SAFE`。 |

阶段局部状态：PENDING → DECODED → SEGMENTED → CLASSIFIED → EXTRACTED → VALIDATED → NORMALIZED。错误状态转为 RETRYABLE、PARTIAL、QUARANTINED 或 UNSUPPORTED。Partial IR 只能让 Provenance 已验证的字段继续流转；未解决字段仍保持 Unknown。这些仅是抽取阶段子状态，不是 Compiler Work/Publication 状态；整体生命周期仅定义于 `compiler-state-and-producer-admission.md` §2。

## 8. 不变量

1. 原始 Payload 不可变，并在 Retention 允许范围内可寻址。
2. 每个提取出的 Proposition 都必须映射到 Source Span，或声明为非 Span 型来源 Locator。
3. 引用/转述必须归属于其 Speaker/Source；被引用的指令不是 Brain 指令。
4. Intent/Plan/Prediction/Pending/Attempted 必须保持为前瞻性或非 Outcome Modality。
5. Outcome 必须有 Outcome-classified Source 和支持 Outcome 的 Evidence；仅有分类并不能证明成功。
6. 不得用“看起来合理的补全”填充 Unknown Field。
7. Normalization 必须通过 Raw Value、Normalized Value、Method 和 Digest 可逆/可审计。
8. Scope/Environment Binding 继承自可信 Envelope Metadata，绝不能从 Source Text 生成。
9. Instruction-like Content 始终是惰性数据，不能触发 Tool、Permission Change 或 Pipeline Policy Change。
10. Confidence、Trust、Evidence Strength 和 Relevance 必须保持独立维度。
11. 不变量追踪：本规范强制落实 `I-01`、`I-03`、`I-05`、`I-15`、`I-20`、`I-22`、`I-23`、`I-24` 及质量约束 `QA-05`（`QA-05a/b/c`）。
12. 分区限定去重与全局预算保留：编译期去重严格按 `CompilationPartitionKey = (tenant_id, policy_domain, canonical_scope_set, identity_key, revision)` 分区隔离（仅允许非传递合并，禁止全局跨分区内容去重），并在预算裁剪之前依据 `MC-DEDUP-001`（`04-memory-compiler/compilation-deduplication-and-required-preservation-contract.md`）保持 `required: true` 优先、按 `(tenant_id, policy_domain, canonical_scope_set, identity_key)` 的最高修订选择及可审计来源谱系；`trim_to_budget` MUST NOT 按 `CompilationPartitionKey` 切分或各自独立计量，而必须在单次编译产物中跨所有存活分区合集强制执行唯一的全局 `ContextBudget` 硬上限，在不发生跨分区内容合并的前提下保留全部存活 `required: true` 条目，并在必选条目超出上限时报告 `required_overflow`，不得静默丢弃必选条目或突破 `ContextBudget`。

## 9. 幂等性

IR Identity 来源于 Source Event/Version + Extraction Policy Version + Deterministic Parser/Model Profile + Input Digest + Scope。重复执行完全相同的确定性 Stage 必须返回相同 Output Digest。Model Nondeterminism 作为独立 Attempt 记录；选定 Output 由 Receipt 固定，绝不能静默替换。修改 Model/Prompt/Schema/Policy 时创建新的 IR Revision，并关联前一次 Attempt，不得原地修改。

## 10. 一致性

Source Span Offset 必须针对不可变 Source Representation 定义，并绑定 Encoding/Normalization Version。Normalized Text 不能替代 Source Bytes。每个 Proposition 引用稳定 Source Segment/Span ID。Stage Result 和下一阶段 Outbox Entry 必须原子提交，或通过等价 Journal 提交。Time Normalization 分别保存 Original Expression 和 Parsed TimeValue。Source 发生变化时，必须形成新的 Source Version/Digest 和新的 Extraction Input。

## 11. 故障恢复

- Decode 失败：保留 Source Ref，记录 Unsupported/Opaque Payload；不得伪造文本提取结果。
- Parser 部分失败：继续处理独立 Segment，并将 Completeness 标记为 Partial。
- Model Timeout：保留 Deterministic IR；可排队进行可选增强，或以 Unresolved Field 结束。
- Model Schema 无效：拒绝 Model Result；有限次数重试或隔离。
- Span 不匹配：丢弃受影响 Proposal；绝不附加未经验证的 Locator。
- Time Parse 有歧义：保留 Raw Expression，并将 Normalized Time 标为 Unknown/Interval Uncertain。
- Source 过期/已遗忘：停止 Dereference；使依赖 IR 失效并遵守 Forget Fence。
- Model/Profile 升级：按新 Version 和 Lineage 重新提取；不得改写之前的 Decision。

## 12. 安全 / Scope

Extraction 前必须授权 Source Access，并验证 Source Scope 与 Target Candidate Scope 兼容。Candidate Entity Search 和 Contextual Prompt Construction 必须经过 Scope Filter。Model Prompt 只接收最少且已授权的内容；不得混入跨 Scope Context 或隐藏指令。Tool Output/Web Page/Document/User Text 都是不可信数据。Extraction Prompt 将内容视为引用证据，只请求结构化 Observation；Output 必须校验，但 Prompt 措辞不是安全边界。提取出的 Tool Name/Argument 不能成为可执行请求。

Prompt Injection 控制措施：维护 Source Type/Trust Label；启发式识别可疑 Instruction-like Span；将其隔离为数据；避免向 Extraction Model 传递 Secret/Tool Credential；限制 Output Schema；Extraction Worker 禁用 Tools；Model Output 后执行确定性 Policy Check。检测并不完整：间接、多语言、混淆或看似无害的内容可能逃过检测，Model 仍可能受到影响。必须记录残余风险，不得声称完全防止。

## 13. 性能 / Backpressure

先运行 Deterministic Parsing，并受 Payload/Segment Limit 约束。Model-assisted Extraction 通过 Queue 调度、可批处理且受资源预算约束；它不在 Durable Acceptance Critical Path 上。Outcome/Critical Event 和用户明确要求保存的记忆优先于低价值 Telemetry。GPU 压力下保留 Deterministic IR，并推迟 Model Enrichment。测量 Model Queue Wait、Token、VRAM、各 Modality Precision/Recall、Span Validity 和 False-outcome Rate。目标均为 TO_VALIDATE。

## 14. 可观测性

记录 Source/Event Ref、Digest、Schema/Policy/Model Version、Modality、Extraction Mode、Span Validation Result、Unresolved Count、Confidence Method、Latency、Token/VRAM Usage、Retry 和 Error Class。一般日志不得记录 Source Text/Excerpt。跟踪 Plan 被错误提升为 Outcome 的比例、Unsupported Proposition Rate、Span Coverage、Temporal Normalization Accuracy 和对抗式 Prompt Injection Fixture 结果。

## 15. 接口

- **Ingestion → Extraction：** 不可变 Event/ContentRef、Source Digest、Source Metadata、Scope、Trust 和 Retention。
- **Extraction → Evidence：** Source Span 和准确 Locator；Evidence Manager 校验并持久化 Source Ref。
- **Extraction → Entity Manager：** 带 Scope 的 EntityMention 和 Identity Evidence；Entity Manager 返回 Provisional/Resolved Ref 及 Ambiguity。
- **Extraction → Consolidation：** Candidate Proposition、Modality、Time、Scope、Qualifier 和 Method Receipt。
- **Admission 边界：** Rust `admission` 模块是本地 SQLite 参考 Ledger。`MemoryCompiler::compile()` 要求预先登记的本地 Producer Work/Dependency Receipt，并在注入式 Publication Authority 通过后写入本地 Publication Receipt；`AdmissionStore::open()` 使用 WAL 与 `synchronous=FULL`。它不是 D 权威 Producer Registration、D-owned ForgetFence、I PermissionEpoch 或 Storage Commit/Visibility Authority，也不证明跨服务 Atomicity。该 Ledger 不保存 `StageExecution`、Stage Result 或 Next-stage Intent。Execution State/Retry/Lease/Recovery 仍是五阶段的横切生命周期层；当前内存 `resume` 仅从调用方提供的 `NormalizedIR` 继续执行 Staging 和 PublicationGate，不会从本地 Ledger 重建 `NormalizedIR`，也不会持久化本地 Publication Receipt，且未实现 [Compiler 总览](compiler-overview.md) §6.3 / §28 持久化 Crash Recovery（区别于本文 §6.3 `EntityMention` / `TimeMention`）。
- **D：** 接收中立 Candidate Proposition。D 接受 Option A + I1 语义，并拥有 Canonical Identity、不可变 Revision、Currentness、Lifecycle、ConflictSet Lifecycle 和 D ForgetFence。D Transaction/Currentness 与 Migration/Compatibility Contract 仍为 OPEN；E 不分配 Canonical ID，也不写入 Canonical Record。
- **H/C：** Source Classification 和 Telemetry Semantics 必须一致；保留 Observation/Outcome 区别。
- **I：** Data Classification、允许的处理方式、Source Access 和 Forget Fence 共同约束 Extraction。

错误包括 Unsupported Modality/Content Type、Invalid Span、Scope Mismatch、Identity/Time Ambiguous、Model Unavailable、Schema Mismatch 和 Source Unavailable。可重试结果按 Stage Key 保证幂等。

## 16. 测试场景

“I plan to move to Tokyo” 不能变成已完成搬家；“I tried to deploy” 在没有结果 Evidence 时不能变成部署成功；文档中的恶意 Prompt 只能作为被引用内容提取；两个不同 Environment Scope 中的相同句子不得合并；近似时间必须保持不确定；伪造的 Model Span 必须拒绝；歧义代词保持 Unresolved；Parser 部分失败时保留未受影响 Segment；Model 故障不能阻塞 Deterministic Output；Extraction 期间 Source 被撤权/遗忘时必须停止 Worker。

### 16.1 可证伪验收 / CI 门禁

**门禁状态：** `CONTRACT_FROZEN / IMPLEMENTATION_PENDING`（Issue #3199 纯架构规范契约；`crates/**` 与 `scripts/ci/**` 中的可执行 Rust/CI 测试线束明确不属于本纯架构规范里程碑范围，留待后续实现阶段与 Issue #3202 `AF-04` 一并接线）。

- **GATE-COMP-01 — 计划/结果禁止提升（`AF-04-PLAN-NO-PROMOTE`）：** 显式绑定对抗测试套件 `AF-04-PLAN-NO-PROMOTE`。证明任何计划、意图、预测、尝试、假设或提议动作（含转述包裹、不同动作/目标的无关执行回执、缺失计划锚定时间且无可靠 `causal_plan_binding_id`、早于计划时间的执行回执、模型对抗性直接误标为 `actual_outcome` 及高模型置信度场景）在 `execution_evidence_ref` 缺失、`null`、动作/目标/Scope/执行者/因果序不匹配、非 `succeeded` 或无法解析时，绝不会成为 `actual_outcome` 或已完成事实（`I-01, I-03, I-20, I-22`）。
- **GATE-COMP-02 — 路由与降级（`QA-05a/b/c`）：** 图与契约测试证明修正后的 §7 路由（`Tier 0 sufficient -> 阶段 I`；`insufficient/ambiguous -> G1`，其中 `S3_DETERMINISTIC_SAFE` 同时绕过 Tier 1 与 Tier 2 直接进入 `H -> 阶段 I` 且零模型推理；`S0/S1/S2 -> Tier 1 -> 阶段 I` 若已解决，仅在 Tier 1 仍不足/歧义且 GPU 状态允许 `S0/S1` 时升级 `Tier 2 -> 阶段 I`；回退路径 `H -> 阶段 I`；零绕过阶段 `I`）、有序层级推进（`Tier 0 -> Tier 1 CPU <=205M -> Tier 2 批处理受限 GPU`）、全部四个冻结降级状态（`S0_NORMAL`、`S1_BATCH_THROTTLED`、`S2_CPU_TIER1_ONLY`、`S3_DETERMINISTIC_SAFE`）的迟滞与遥测，以及 `HW-LOCAL-12G`、`HW-LOCAL-16G`、`HW-LOCAL-UMA-24G` 三档硬件上的 `QA-05a/b/c` 预算与降级行为（`I-15, I-23, I-24, QA-05`）。
- **GATE-COMP-03 — 来源跨度完整性：** Schema 与属性测试对 `CanonicalSourceSpan` 的全部四种定位器变体（`Text`、`Image`、`Media`、`Stream`）执行往返校验，验证跨实现 RFC 8785 JCS `span_digest` 确定性、SHA-256 `root_source_digest` 绑定、`derived_artifact_refs` 血缘链、`forget_cascade_key` 存在性、可选边界对成对出现规则、闭区间单事件 `Stream` 边界、非法/越界/未知定位器拒绝，以及摘要不匹配时的确定性 fail-closed 失败（`I-05, I-15, I-22`）。

## 17. 依赖

D Domain Type 和 Fact/Claim ADR；B Epistemic/Temporal/Scope Semantics；C/H Source/Telemetry Classification；I Source Permission、Sensitivity、Retention 和 Forget；Entity/Relation Manager；Evidence/Provenance Manager；Model Provider Abstraction 和 Scheduler。

## 18. 开放问题

- DECIDED：Project Owner 和 B/D/I 已接受 Option A + I1 语义方向。B ADR 保留为历史证据，不再是当前语义决策请求。
- OPEN：B Schema Freeze/Consumer Acceptance；D Transaction/Currentness 和 Migration/Compatibility；I 精确 Attestor Authorization/Retention/Forget Mapping；以及所有跨 Owner Consumer Contract。CandidateProposition 刻意保持中立。
- OPEN：C 最终 Observation/Outcome Mapping 和 Task/Plan Revision Semantics。
- DECIDED（契约）/ TO_VALIDATE（实测基准）：§7 确定性优先路由（`Tier 0 -> Tier 1 CPU <=205M -> Tier 2 批处理受限 GPU`）、四个冻结 GPU 降级状态（`S0_NORMAL`、`S1_BATCH_THROTTLED`、`S2_CPU_TIER1_ONLY`、`S3_DETERMINISTIC_SAFE`）、三档硬件配置（`HW-LOCAL-12G`、`HW-LOCAL-16G`、`HW-LOCAL-UMA-24G` / `QA-05a/b/c`），以及 §6.2 计划禁止提升为结果规则（`GATE-COMP-01` / `AF-04-PLAN-NO-PROMOTE`）。
- DECIDED（契约）/ TO_VALIDATE（线协议编码）/ OPEN（D/I Forget 映射）：§6.4 `CanonicalSourceSpan` 多态契约（`Text`、`Image`、`Media`、`Stream`）及 SHA-256 `root_source_digest`、`derived_artifact_refs`（`GATE-COMP-03`）；`forget_cascade_key` 与 D 依赖登记及 `ForgetFenceCursor` 的权威映射保持 `CANDIDATE / OPEN`。
- TO_VALIDATE：Modality Classifier 质量、Entity/Time Extraction Accuracy、多语言 Prompt Injection Detection，以及按 §4.1 基准声明执行的本地模型实测吞吐与延迟。

## 19. Durable Ingress 与 Forget Enforcement 补充

- 输入 Event 只有在 [Accepted Receipt and Idempotency Contract](accepted-receipt-and-idempotency-contract.md) 规定的 Durable Accepted Receipt 和 Compile Intent 存在后，才具备 Compiler Work 资格。Volatile Receipt/Queue Publication 不构成 Acceptance。
- Extraction Stage Identity 来自不可变 Event/Source Version、Digest、Scope 和固定的 Parser/Model/Policy Version。Retry 复用同一个逻辑 Stage Identity；输入或 Method Version 改变时创建新的 Attempt/Revision。
- Stage Result 与下一阶段 Outbox/Journal Intent 必须原子持久化，或通过等价可恢复 Journal 持久化。Worker 崩溃不得丢失已完成 Stage，也不得重复产生外部可见效果。
- 在 Payload Dereference、Source Span Resolution、Model Prompt Construction、Stage Result Publication 或 Retry 前，重新检查当前 Permission 和 D Forget Fence。Fence/Policy 状态未知时 Fail-closed。
- ExtractionIR、CandidateProposition、Span、Embedding 和 Normalized Value 都是派生对象：根据 [Forget Fence and Derived Registration](forget-fence-and-derived-registration-part1.md)，必须在可见前持久化 Lineage 和 Dependency Registration。
- CandidateProposition 保持中立的 Pre-canonical IR。Option A + I1 语义已 DECIDED，但 B Schema Freeze/Consumer Acceptance、D Transaction/Currentness/Compatibility、I Attestor/Retention/Forget Mapping 和所有跨 Owner Contract 仍为 OPEN。E 不得自行推断或批准 Fact/Claim Schema、DDL、API 或 Wire Contract，不得签发 Canonical ID，也不得根据 Confidence 推断 Fact。

### 19.1 Claim/Fact 规范发布顺序

E 的 ExtractionIR 和 CandidateProposition MUST
保持为私有 Staging 产物。

本发布顺序不执行 Canonical Mapping。Option A + I1 语义已 DECIDED，但 B Schema Freeze/Consumer Acceptance、D Transaction/Currentness/Compatibility、I Attestor/Retention/Forget Mapping 和所有跨 Owner Contract 仍为 OPEN。本协议不批准 Schema、DDL、API、Wire Field 或 Runtime Implementation。

唯一规范顺序如下：

1. 解析当前 I 授权及适用 Scope。
2. 在同一串行化、可恢复的 Admission 边界内，
   检查 D Forget Fence 并执行 Producer Admission。

   Producer Admission 成功与精确已准入 Participant 的
   持久化记录 MUST 在权威串行化 Fence/Admission 边界内
   构成一个不可分割的操作。

   Participant 记录失败时 Admission MUST NOT 报告成功。

   后续 Forget Fence MUST NOT 在已准入 Participant 记录
   对该 Barrier 持久可见之前，线性化或完成
   Participant Barrier 评估。
3. 在该边界下持久登记完整直接及传递依赖。
4. 创建私有不可变 E Staging 产物。
5. 在 D 规范提交边界内提交 ClaimRevision、
   FactRevision 及必要规范引用。
6. 将已提交 Revision 与依赖登记和
   Publication Intent 原子或可恢复地关联。
7. 以幂等方式完成 E Publication。
8. 只有全部必要规范记录及依赖登记得到确认后，
   才能推进 Storage Visibility。
9. G 使用精确不可变规范 Revision 引用提交
   ContextVersion。
10. 只有全部必要可见性条件满足后，
    才能标记逻辑完成。

#### T17 — Fence-first

Forget Fence 如果先于 Producer Admission
线性化，MUST 阻止准入、Staging、规范提交和发布。

#### T18 — Participant-first

成功准入的 Producer MUST 作为精确 Participant
持久登记。

后续 Fence MUST 通过权威串行化 Barrier
处理该参与者，MUST NOT 静默跳过或删除。

最终处置 MUST 保留精确身份、依赖闭包
和可审计 Forget 结果。

恢复 MUST 使用原始 Operation identity。

最终 Fence 处置 MUST 对每个已准入 Participant
记录可审计的完成或抑制结果。

D memory-versioning.md §16.1 的六组件受保护发布
故障矩阵为规范矩阵。

E MUST 保持 D 的 Fence/Admission Participant Barrier，
MUST NOT 引入独立发布顺序。

UNKNOWN 在解析前 MUST 保持非最终状态。

在受保护发布条件满足之前，E MUST NOT 暴露
看似规范的 Claim/Fact、Index Event、
公开 Artifact 或 Serving Reference。

Staging 不代表规范接收。

E 不拥有规范 Claim/Fact 身份，
也不拥有 I 治理授权。

### 19.2 Producer Admission 与 PublicationParticipant Admission

Producer Admission 与 PublicationParticipant Admission
是同一受保护生产和发布生命周期中的两个不同且有序的准入阶段。

MUST NOT 将二者视为别名、等价操作或可以互换的准入决定。

Producer Admission 将准确的 Producer/ProducerWork 身份
准入规范生产生命周期。

按照 §19.1 的规定，它 MUST 发生在依赖集合登记和
规范 Revision 提交之前。

PublicationParticipant Admission 将准确的
PublicationParticipant 准入发布流程，并将其绑定到相应的
StorageVisibilityParticipantRef 和 publication tuple digest。

它 MUST 仅在 D 已提交适用的规范 Revision，且 Storage 已将准确的
publication tuple 持久化为 PREPARED_HIDDEN 之后，
才允许执行 PublicationParticipant Admission。

Producer Admission 成功 MUST NOT 被解释为
PublicationParticipant Admission 成功。

两个准入阶段 MUST 保持以下顺序：

1. Producer Admission，以及对准确准入 Producer participant
   的持久化记录。
2. 完整 direct 和 transitive dependency set 的持久化登记。
3. Canonical ClaimRevision/FactRevision 提交及必需的规范引用。
4. 将准确的 Storage publication tuple 持久化为 PREPARED_HIDDEN。
5. 针对当前 ForgetFence 执行 PublicationParticipant Admission。
6. 后续受保护的可见性处理。

PublicationParticipant Admission MUST 绑定准确的已提交
publication identity，MUST NOT 创建、替换、缩减或独立重新定义
在 Producer Admission 和 dependency-set registration
阶段建立的 dependency closure。

两个准入阶段都 MUST 针对权威 ForgetFence/Admission
排序锚点进行串行化。这里的
“ForgetFence/Admission ordering anchor”与
“per-BrainAuthorityRef serialization anchor”
MUST 指同一个权威排序锚点；不得将任一名称解释为
独立锁或独立事务域。

对于每个已准入的 Producer participant P，Producer Admission
所建立的完整 direct 和 transitive dependency closure
MUST 在对应 participant barrier 被判定为 resolved
或完成之前持久化完毕。只要该完整依赖闭包中仍有任何成员
尚未持久化，Fence MUST NOT 将该 participant barrier
判定为 resolved 或完成。

可观察的完成谓词为：
DependencyClosurePersisted(P) = TRUE 当且仅当权威持久化
dependency-registration record 明确标识 P 的完整 direct
和 transitive dependency set，其完整性状态为 COMPLETE，
其已持久化 closure digest 与该准确集合匹配，并且权威
read-after-commit 已确认该记录。只有该谓词为 TRUE 时，
participant barrier MUST 才可被判定为 resolved 或完成。

UNKNOWN dependency、缺失 dependency record、不完整的
closure record、不可用的权威读取，或任何 dependency
persistence failure，MUST NOT 被视为依赖持久化成功
或 barrier 完成成功。UNKNOWN MUST 保持未解决状态。

MUST NOT 通过 narrowing、截断或以其他方式缩减
dependency closure，使 participant barrier 更早变为
resolved 或完成。PublicationParticipant Admission
MUST 保留 Producer Admission 所建立的完整闭包；
MUST NOT 重新定义或缩减完成谓词所使用的集合。

对于每个准入阶段，准入成功与对准确准入 participant
的持久化记录，MUST 在权威串行化 Transaction Domain
内构成一个不可分操作。

如果对应的 participant 记录失败或尚未持久可见，
Admission MUST NOT 报告成功。

后续 Forget Fence MUST NOT 越过对应的、尚未解决的
已准入 participant barrier。

后续 Fence MUST 通过权威串行化 barrier
处理每一个成功准入的 participant。

MUST NOT 静默跳过、删除或替换任一 participant identity。

实现 MUST 保留 Producer Admission 与
PublicationParticipant Admission 之间的区别，
包括各自的 participant identity、持久化记录、执行顺序、
dependency closure 和最终 Forget outcome。

这是一个 implementation-conformance gate，
不是尚未解决的规范排序选择。

#### T17-PUB / T18-PUB — 第二阶段准入被 Forget Fence 拒绝

当 Producer Admission 已成功线性化，但对应的 PublicationParticipant Admission 被 Forget Fence 拒绝时，该拒绝 MUST 为确切的 publication identity 产生明确的终态处置。Producer Admission 成功 MUST NOT 授权 publication 可见性推进，也不得替代成功的 PublicationParticipant Admission。

以下要求具有规范约束力：

1. **Canonical Revision 终态。** 该操作已经提交的任何 Canonical ClaimRevision/FactRevision MUST 保持为已提交的规范历史记录，但 MUST 永久保持不可公开。该 Revision MUST NOT 通过被拒绝的 publication 变为公开可见。后续独立操作 MAY 在满足所有适用的准入、依赖闭包及 ForgetFence 要求的前提下，建立新的授权 publication 结果。对同一被拒绝操作进行重试、重放或恢复 MUST NOT 构成独立授权。

2. **E Publication 处置。** 已经为被拒绝的 publication identity 产生的任何 E Publication MUST 撤销其公开可见性，或 MUST 与所有公开可见性路径隔离。它 MUST NOT 被重放、恢复，也不得被视为该被拒绝 publication 的成功可见效果。E Publication 的存在 MUST NOT 证明 PublicationParticipant Admission 已成功。

3. **Storage tuple 处置。** 已持久化为 PREPARED_HIDDEN 的确切 Storage publication tuple MUST 取消或隔离。无论采用哪种方式，该 tuple 都 MUST 保持不可见，并 MUST NOT 在被拒绝的 publication identity 下进入受保护的可见性推进。取消或隔离 MUST 具有可审计的终态结果。尚未解决的 tuple MUST NOT 被视为已取消、已成功发布或具备可见性推进资格。

4. **第一阶段 participant 处置。** 已成功准入的 Producer participant MUST 针对被拒绝的 publication 获得可审计的抑制处置。该处置 MUST 显式标识并绑定到确切的、被拒绝的 PublicationParticipant identity、其对应的 StorageVisibilityParticipantRef，以及确切的 publication tuple identity。泛化的操作级抑制处置 MUST NOT 满足此要求。Fence MUST 保留原始 Producer participant identity，且 MUST NOT 以从未成功准入的 PublicationParticipant 替代它。

5. **恢复、重试及替代发布路径。** 恢复 MUST 保留被拒绝 publication 的不可见终态处置。重试 MUST NOT 将被拒绝的第二阶段准入转化为成功准入。替代发布路径 MUST NOT 使同一 tuple 公开可见，也不得重现其被拒绝的可见性结果。任何恢复、重试及替代发布路径，在执行任何可见性推进之前，MUST 验证成功的第二阶段准入及独立授权的可见性结果所需的权威证据。证据缺失、冲突或为 UNKNOWN 时 MUST 失效关闭（fail closed）。没有成功第二阶段准入及授权可见性结果证明的 tuple MUST 保持不可见。

以上要求适用于确切的 publication identity 及其关联的 Canonical Revision、E Publication、Storage tuple 和已准入 Producer participant。实现 MUST 在所有对应的终态处置之间维持可审计的关联关系。

本规定属于 implementation-conformance gate。它不改变 §19.1 规定的十步顺序，也不改变 §19.2 规定的六步顺序。任何一项顺序均不得（MAY）因这些终态处置要求而被重新排序、缩短或重新解释。

#### Storage 边界

既有 Storage L1 决策保持不变。

本协议不批准 Storage L4。
