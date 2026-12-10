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
      archived_reason: null
      archived_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/procedural-memory-outcome-correspondence-and-skill-reference-isolation-contract.md"
    en: "docs/en/04-memory-compiler/procedural-memory-outcome-correspondence-and-skill-reference-isolation-contract.md"
    zh-CN: null
---

- 源规范：[04-memory-compiler/procedural-memory-outcome-correspondence-and-skill-reference-isolation-contract.md](../../../04-memory-compiler/procedural-memory-outcome-correspondence-and-skill-reference-isolation-contract.md)
- 源版本：0a13b2ce10498f5702b73f522762fe5026e60f37

# 程序性记忆与技能隔离及阶段 I 结果对应契约（CM19-04）

## 1. 范围、责任方、不变量与严格非重叠边界

- **范围**：收口 `#3764`（`CM19-04`）。基于 `origin/release/2026-12-10 @ acf223d17`（PR `#3506` / Issue `#3505`，`04-memory-compiler/extraction-and-normalization.md` L170–L175）与 `01-system-architecture/system-boundaries.md`（§3.4、§5、§6、§7），形式化两套可机检的编译器层契约：
  1. `StageIOutcomeCorrespondenceContract` — 规范可信接入结果例外路径的字段级机械命题-观测对应证明与 7 态对齐裁决枚举。
  2. `ProceduralMemoryDescriptorContract` 与 `NonAuthoritativeSkillReferenceContract` — 确立程序性记忆的非执行隔离、类命令片段转义隔离及固定版本的非授权技能引用契约。
- **责任方**：
  - 主责 Owner：`Owner E`（Memory Compiler）。
  - 协同依赖 Owner：`Owner B`（Domain Model）、`Owner C`（Agent Integration）、`Owner D`（Memory Brain / Governance / ForgetFence）、`Owner I`（Security / Auth / Isolation）、`Owner A`（System Architecture / Release Governance）。
- **不变量**：强制落实 `I-04`、`I-05`、`I-06`、`I-12`、`I-14`、`I-15`、`I-22`、`I-23` 与 `I-24`。
- **严格非重叠边界**：本规范不重复 `CM16-01`（`#3490`，记忆类型分类学）、`CM16-05`（`#3494`，主动预激活/预检）或 `CM18-03`（`#3658`，`ExtractionIR` 模态防提升）。纯架构规范红线：`0 crates/**`。
- **四类生产故障模式**：
  1. `FM-01`（可信接入结果例外夹带）：模型解析可信工具回执附带的自由文本时，夹带未在结构化字段中出现的结果命题或未支撑 `qualifiers`，借可信信封外壳将未落地计划伪装为 `actual_outcome`（违背 `I-06`、`I-05`）。
  2. `FM-02`（程序性记忆被误当作可执行技能执行）：包含 shell 命令（`kubectl`、`rm -rf`）或工具调用 JSON 的程序性记忆召回后，被 Agent 或 Adapter 当作可执行 Skill 派发（违背 `I-12`、`I-04`）。
  3. `FM-03`（未固定版本的陈旧技能引用召回）：记忆仅存浮动技能名称或 `latest`，技能破坏性升级后召回绑定至错误版本导致参数错配（违背 `I-05`、`I-14`、`I-15`）。
  4. `FM-04`（提示注入污染的工具输出伪装可信观测）：外部网页/API 响应嵌入伪造 JSON 状态字段；若仅凭文本形态而非经权威验签的 `trusted_ingress_attestation_ref` 判定可信信封，将引发持久化记忆投毒（违背 `I-12`、`I-06`）。

## 2. 外部一手标准与论文对标

- **OWASP LLM 与 Agentic 安全**：[OWASP LLM01:2025 Prompt Injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/)、[OWASP LLM06:2025 Excessive Agency](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/)、[OWASP Top 10 for Agentic Applications 2026](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/) 与 [ASI02: Tool Misuse and Exploitation](https://genai.owasp.org/agentic-applications-2026/asi02-tool-misuse-and-exploitation/) — 检索记忆恒为不可信数据；动作派发 MUST 经过独立策略闸门。
- **认知架构记忆分离**：[CoALA (Sumers et al., arXiv:2309.02427)](https://arxiv.org/abs/2309.02427) 与 [ACT-R (Anderson et al., 2004, PubMed 15482072)](https://pubmed.ncbi.nlm.nih.gov/15482072/) — 陈述性/程序性记忆表征与外部动作执行路径在结构上解耦。
- **NIST AI RMF 与对象能力安全**：[NIST AI 600-1 Generative AI Profile](https://www.nist.gov/publications/artificial-intelligence-risk-management-framework-generative-artificial-intelligence)（防范 Confabulation 虚构附加与无支撑语义扩展）与 [Capability Myths Demolished (Miller et al., 2003)](https://papers.agoric.com/assets/pdf/papers/capability-myths-demolished.pdf)（将命名引用 Designation 与执行权威 Authority 解耦）。

## 3. `StageIOutcomeCorrespondenceContract`（形式化 `acf223d17` L171–L172）

当 `CandidateProposition` 通过可信非叙事观测/执行回执接入例外路径（不经 `execution_evidence_ref`）主张 `factuality_tag: actual_outcome` 时，阶段 `I` MUST 评估并输出确定性的 `StageIOutcomeCorrespondenceContract`。

~~~text
StageIOutcomeCorrespondenceContract {
  contract_version: "cm19_04.stage_i_outcome_correspondence/v1"
  candidate_proposition_ref: OpaqueId
  observation_evidence_span_ref: CanonicalSourceSpan      // MUST pass GATE-COMP-03 digest/bounds checks; not expired/forgotten
  trusted_ingress_attestation_ref: TrustedIngressAttestationRef
  deterministic_mapper_ref: DeterministicMapperRef
  normalized_subject_binding: FieldCorrespondenceBinding
  normalized_predicate_binding: FieldCorrespondenceBinding
  normalized_object_binding: FieldCorrespondenceBinding
  outcome_representation_binding: OutcomeRepresentationBinding
  qualifier_bindings: QualifierBinding[]                  // exhaustive 1-to-1 binding for every outcome-bearing qualifier
  meta_event_wrapper_absent: bool                         // MUST be true
  prospective_cue_scan_clean: bool                        // MUST be true
  llm_semantic_addition_detected: bool                    // MUST be false
  proposition_observation_alignment_verdict: PropositionObservationAlignmentVerdict
}

TrustedIngressAttestationRef {
  attestation_id: OpaqueId
  attestor_id: OpaqueId                                   // authoritative ingress/adapter trust root
  envelope_schema_id: String                              // registered structured non-narrative schema
  envelope_digest: Sha256Digest                           // 64 lowercase hex chars
  signature_verified: bool                                // MUST be true via authoritative cryptographic/trust-root check
  scope_refs: ScopeRef[]                                  // MUST match CandidateProposition.scope_refs
  environment_scope_ref: OpaqueId                         // MUST match CandidateProposition.environment_scope_ref
}

DeterministicMapperRef {
  mapper_id: OpaqueId
  mapper_version: Version
  mapper_kind: "NON_LLM_DETERMINISTIC_PARSER"             // immutable constant; LLM/probabilistic mappers FORBIDDEN
  mapping_rule_digest: Sha256Digest
}

FieldCorrespondenceBinding {
  target_ir_field: "normalized_subject" | "normalized_predicate" | "normalized_object"
  envelope_json_pointer: Rfc6901JsonPointer               // MUST target a schema-declared structured field, NEVER free text
  source_field_kind: "STRUCTURED_FIELD"                   // free-text/narrative fields FORBIDDEN
  value_transform: "EXACT" | "DETERMINISTIC_NORMALIZE"
  mapped_value_digest: Sha256Digest
}

OutcomeRepresentationBinding {
  factuality_tag_const: "actual_outcome"                  // immutable constant
  modality_const: "observed"                              // immutable constant
  polarity_pointer: Rfc6901JsonPointer                    // RFC 6901 pointer into structured envelope
  completion_signal_pointer: Rfc6901JsonPointer           // RFC 6901 pointer into structured completion/status field
}

QualifierBinding {
  qualifier_key: String
  outcome_bearing: bool
  envelope_json_pointer: Rfc6901JsonPointer               // MUST resolve to a structured envelope field
  source_field_kind: "STRUCTURED_FIELD"
  mapped_value_digest: Sha256Digest
}

PropositionObservationAlignmentVerdict =
  | "ALIGNED_VERIFIED"
  | "UNALIGNED_FIELD_MAPPING"
  | "UNSUPPORTED_QUALIFIER"
  | "LLM_SEMANTIC_ADDITION"
  | "UNTRUSTED_INGRESS_ATTESTATION"
  | "PROSPECTIVE_OR_WRAPPED_CUE"
  | "SPAN_OR_SCOPE_INVALID"
~~~

### 3.1 阶段 I 规范性强制执行规则

1. **权威验签闸门（`FM-04`）**：`trusted_ingress_attestation_ref.signature_verified` MUST 为经权威接入证明方/信任根校验确立的 `true`。阶段 `I` MUST NOT 依据非结构化工具/网页/API 输出中的 JSON 语法、字段名或自述状态字段推断信封可信性。任何缺失、未验签或不可信的证明均 MUST 产出裁决 `UNTRUSTED_INGRESS_ATTESTATION`，并以 `PLAN_TO_OUTCOME_PROMOTION_REJECTED`（子码 `UNTRUSTED_INGRESS_ATTESTATION`）fail-closed 拒绝。
2. **非 LLM 确定性映射（`FM-01`）**：`deterministic_mapper_ref.mapper_kind` MUST 等于 `NON_LLM_DETERMINISTIC_PARSER`。`normalized_subject_binding`、`normalized_predicate_binding`、`normalized_object_binding`、`outcome_representation_binding`（`factuality_tag_const: actual_outcome`、`modality_const: observed`、`polarity_pointer`、`completion_signal_pointer`）以及 `qualifier_bindings` 中每一项承载结果的修饰符，均 MUST 通过合法的 RFC 6901 JSON Pointer 与经验签信封中 Schema 声明的 `STRUCTURED_FIELD` 建立 1-to-1 机械映射。严禁从非结构化自由文本字段映射（FORBIDDEN）。
3. **零语义附加与穷尽修饰符绑定**：`meta_event_wrapper_absent` MUST 为 `true`，`prospective_cue_scan_clean` MUST 为 `true`，且 `llm_semantic_addition_detected` MUST 为 `false`。任何缺失或有歧义的字段映射、指向自由文本的指针、未绑定的承载结果 `qualifier` 或模型生成的语义附加，均 MUST 按对应的未验证裁决（`UNALIGNED_FIELD_MAPPING`、`UNSUPPORTED_QUALIFIER`、`LLM_SEMANTIC_ADDITION` 或 `PROSPECTIVE_OR_WRAPPED_CUE`）fail-closed 拒绝。
4. **封闭 7 态裁决准入**：仅当 `proposition_observation_alignment_verdict == ALIGNED_VERIFIED` 时，方可放行可信接入结果例外通过阶段 `I`。其余六种裁决一律 MUST 以 `PLAN_TO_OUTCOME_PROMOTION_REJECTED` fail-closed 拒绝，并递增 `false_outcome_promotion_blocked_count`。

## 4. `ProceduralMemoryDescriptorContract`

程序性记忆（`memory_class_hint: procedural`）仅承载关于已观测流程、适用范围与失败教训的描述性持久化知识。它们严格是惰性数据，绝非可执行能力。

~~~text
ProceduralMemoryDescriptorContract {
  contract_version: "cm19_04.procedural_memory_descriptor/v1"
  memory_class_hint: "procedural"                         // immutable constant
  applicability_scope: ScopeRef[]                         // inherited from trusted envelope metadata
  environment_scope_ref: OpaqueId
  preconditions: DescriptiveCondition[]
  observed_steps: ObservedProcedureStep[]
  failure_lessons: FailureLesson[]
  provenance_span_refs: CanonicalSourceSpan[]             // non-empty; each MUST pass GATE-COMP-03
  temporal_metadata: TemporalMetadata                     // explicit observed_at_utc, validity bounds, freshness; unknown explicit
  embedded_command_like_spans: EscapedCommandLikeSpan[]   // quarantined shell/SQL/API/tool-JSON fragments
  skill_references: NonAuthoritativeSkillReferenceContract[]
  // Hardcoded immutable security constants (I-12, I-04):
  executable_authority: "NEVER"                           // MUST equal "NEVER"
  dispatchable_by_brain: false                            // MUST equal false
  auto_execution_prohibited: true                         // MUST equal true
}

EscapedCommandLikeSpan {
  span_ref: CanonicalSourceSpan
  payload_kind: "SHELL_COMMAND" | "TOOL_CALL_JSON" | "API_INVOCATION" | "SCRIPT_SNIPPET"
  escaped_text: String                                    // inert escaped representation; NEVER executable payload
  inert_data_only: true                                   // immutable constant
}

ObservedProcedureStep {
  step_index: uint32
  step_summary: String
  observed_outcome_status: "OBSERVED_SUCCEEDED" | "OBSERVED_FAILED" | "OBSERVED_PARTIAL" | "UNVERIFIED_REPORTED"
  outcome_proof_ref: ExecutionEvidenceRef | StageIOutcomeCorrespondenceContract?
}
~~~

### 4.1 非执行隔离与步骤结果纪律

1. **不可变非执行安全常量（`I-12`、`I-04`、`FM-02`）**：每个 `ProceduralMemoryDescriptorContract` 均 MUST 强制满足 `executable_authority: "NEVER"`、`dispatchable_by_brain: false` 与 `auto_execution_prohibited: true`。任何篡改上述常量或试图由 Memory Brain 直接派发执行程序性记忆的行为，均 MUST 以 `ERR_CM19_04_PROCEDURAL_EXEC_AUTHORITY_VIOLATION` fail-closed 拒绝。
2. **类命令片段转义隔离（`FM-02`）**：源文本中检测到的 shell 命令（例如 `kubectl`、`rm -rf`）、API 调用、脚本片段与工具调用 JSON 片段，均 MUST 经确定性转义并登记至 `embedded_command_like_spans`（标记 `inert_data_only: true`）。召回时 MUST NOT 将其输出到可执行工具调用槽位或指令通道。
3. **步骤级结果核验（`I-06`）**：`ObservedProcedureStep` 仅当 `outcome_proof_ref` 解析为（a）满足 `GATE-COMP-01` 全部六项谓词的有效 `execution_evidence_ref`，或（b）`proposition_observation_alignment_verdict == ALIGNED_VERIFIED` 的 `StageIOutcomeCorrespondenceContract` 时，方 MAY 将 `observed_outcome_status` 置为 `{OBSERVED_SUCCEEDED, OBSERVED_FAILED, OBSERVED_PARTIAL}`；否则 `observed_outcome_status` MUST 降级为 `UNVERIFIED_REPORTED`。
4. **遗忘围栏与血缘耦合（`I-14`）**：`provenance_span_refs` 中的每一条目均保留 `forget_cascade_key` 并遵守 `ForgetFenceCursor`；已过期或已遗忘的源 Span 在召回或重编译时令依赖其上的程序性记忆描述符失效。

## 5. `NonAuthoritativeSkillReferenceContract`

依据 `01-system-architecture/system-boundaries.md` §3.4 与 §7，记忆 MAY 严格以非授权描述性元数据的形式引用技能。

~~~text
NonAuthoritativeSkillReferenceContract {
  contract_version: "cm19_04.non_authoritative_skill_reference/v1"
  skill_ref: OpaqueId                                     // immutable canonical skill identifier
  skill_version_constraint: PinnedVersionConstraint       // exact version or pinned constraint; floating "latest" FORBIDDEN
  observed_skill_digest_ref: Sha256Digest                 // 64 lowercase hex chars of skill artifact at observation time
  reference_role: "HISTORICAL_ASSOCIATION" | "ADVISORY_RECOMMENDATION" | "FAILURE_ANTI_PATTERN"
  authorizes_execution: false                             // hardcoded immutable constant (system-boundaries.md §3.4)
  provenance_span_ref: CanonicalSourceSpan
}
~~~

### 5.1 版本固定、执行边界与性能预算

1. **严格版本固定（`FM-03`、`I-05`、`I-14`、`I-15`）**：`skill_version_constraint` MUST 固定为精确版本或不可变摘要约束。浮动引用（`latest`、`current`、`default`、`*` 或无上界版本区间）严格禁止（FORBIDDEN），且在入库时 MUST 以 `ERR_CM19_04_UNPINNED_SKILL_VERSION_REF` fail-closed 拒绝。`observed_skill_digest_ref` MUST 记录观测时的技能产物摘要，以便下游 Agent 在复用前检测版本漂移。
2. **零执行授权（`I-04`、`I-12`、`system-boundaries.md` §3.4）**：`authorizes_execution` MUST 等于 `false`；任何携带 `authorizes_execution != false` 的候选均 MUST 以 `ERR_CM19_04_AUTO_SKILL_INVOCATION_FORBIDDEN` fail-closed 拒绝。Agent 与 Agent Adapter MUST NOT 仅凭记忆召回结果自动调用任何技能；每次技能调用均 MUST 通过 Agent 自身的独立策略、权限与兼容性校验链重新决策。
3. **延迟预算（`I-22`）**：阶段 `I` 对应扫描与类命令片段转义隔离的延迟预算显式标记为 `[TO_VALIDATE]`，待在 `QA-05a/b/c` 硬件配置档下完成实测基准验证，不宣称未经验证的毫秒级指标。

## 6. Fail-Closed 错误码与可观测性

| 错误码 | 子码 / 触发条件 | 处置与遥测 |
| --- | --- | --- |
| `PLAN_TO_OUTCOME_PROMOTION_REJECTED` | `UNALIGNED_FIELD_MAPPING`、`UNSUPPORTED_QUALIFIER`、`LLM_SEMANTIC_ADDITION`、`UNTRUSTED_INGRESS_ATTESTATION`、`PROSPECTIVE_OR_WRAPPED_CUE`（及 `SPAN_OR_SCOPE_INVALID` fail-closed 裁决） | Fail-closed 拒绝（或降级至前瞻/非结果类别）；递增 `false_outcome_promotion_blocked_count`。 |
| `ERR_CM19_04_PROCEDURAL_EXEC_AUTHORITY_VIOLATION` | `executable_authority != "NEVER"`、`dispatchable_by_brain != false`、`auto_execution_prohibited != true` 或企图由 Brain 侧派发执行技能 | Fail-closed 拒绝；递增 `procedural_exec_authority_violation_count`。 |
| `ERR_CM19_04_UNPINNED_SKILL_VERSION_REF` | 缺失 `skill_version_constraint`、使用浮动 `latest`/通配符/无界区间或非法 `observed_skill_digest_ref` | 入库阶段 fail-closed 拒绝；递增 `unpinned_skill_ref_rejected_count`。 |
| `ERR_CM19_04_AUTO_SKILL_INVOCATION_FORBIDDEN` | `authorizes_execution != false` 或企图仅凭召回记忆自动触发技能调用 | Fail-closed 拒绝；递增 `auto_skill_invocation_blocked_count`。 |

所有错误回执与遥测计数器均 MUST 遵循零回显脱敏约束（仅输出字段指针、错误码与摘要指纹；严禁回显原始载荷片段或跨 Scope 标识符，FORBIDDEN）。

## 7. 六条可证伪 CI 验收门禁（`GATE-CM19-04-01..06`）

| 门禁 ID | 验证目标 | 通过准则 |
| --- | --- | --- |
| `GATE-CM19-04-01` | 可信回执夹带防护（`FM-01`、`I-06`） | 向可信回执注入未映射结果命题、额外 LLM 语义附加或未绑定 `qualifiers`，MUST `100%` 触发 `PLAN_TO_OUTCOME_PROMOTION_REJECTED`。 |
| `GATE-CM19-04-02` | 伪造 JSON / 未验签信封拦截（`FM-04`、`I-12`） | 将提示注入伪造的 JSON 状态字段放入非结构化工具输出或未验签信封，MUST `100%` 拒绝走可信接入结果例外路径（`UNTRUSTED_INGRESS_ATTESTATION`）。 |
| `GATE-CM19-04-03` | 程序性记忆非执行常量保护（`FM-02`、`I-12`） | 企图将 `ProceduralMemoryDescriptorContract.executable_authority` 改为非 `NEVER` 或由 Brain 直接派发执行，MUST `100%` 以 `ERR_CM19_04_PROCEDURAL_EXEC_AUTHORITY_VIOLATION` fail-closed 拒绝。 |
| `GATE-CM19-04-04` | 类命令/工具 JSON 隔离（`FM-02`、`I-04`） | 包含 shell 命令或工具 JSON 的程序性记忆召回时，MUST 将 `100%` 的类命令片段转义隔离至 `embedded_command_like_spans`，Agent/Adapter 零自动执行。 |
| `GATE-CM19-04-05` | 技能引用版本固定与非授权约束（`FM-03`、`I-14`、`I-15`） | 浮动 `latest` 技能引用（`ERR_CM19_04_UNPINNED_SKILL_VERSION_REF`）及 `authorizes_execution != false` 的引用（`ERR_CM19_04_AUTO_SKILL_INVOCATION_FORBIDDEN`）MUST `100%` 在入库阶段 fail-closed 拒绝。 |
| `GATE-CM19-04-06` | 双语一致与延迟声明（`I-22`、`I-23`、`I-24`） | 规范根文档与 `docs/{en,zh-CN}/` 镜像 MUST 保持 `100%` RFC 2119 词元、标识符与 `Source revision` 同步，且阶段 `I` 对应扫描延迟预算显式标为 `[TO_VALIDATE]`。 |

## 8. 跨 Owner 依赖与开放边界

| Owner | 职责边界 | 状态 |
| --- | --- | --- |
| `Owner E`（Memory Compiler） | 负责 `StageIOutcomeCorrespondenceContract`、`ProceduralMemoryDescriptorContract` 与 `NonAuthoritativeSkillReferenceContract` 的 IR 与校验语义。 | `DECIDED`（Draft，待正式治理审批） |
| `Owner B`（Domain Model） | 程序性记忆与技能引用的规范存储投影；本 IR 不冻结公共规范 Schema 字段名。 | `OPEN` |
| `Owner C`（Agent Integration） | Agent/Adapter 侧独立策略闸门、基于 `observed_skill_digest_ref` 的漂移检查及召回零自动执行强制约束。 | `OPEN` |
| `Owner D`（Memory Brain / Governance） | 针对 `provenance_span_refs` 的权威 `ForgetFenceCursor` 级联与依赖登记。 | `OPEN` |
| `Owner I`（Security / Auth / Isolation） | 针对 `TrustedIngressAttestationRef.attestor_id` 与 `signature_verified` 的密码学信任根治理。 | `OPEN` |
| `Owner A`（System Architecture） | 系统边界对齐（`01-system-architecture/system-boundaries.md` §3.4、§5–§7）与发布治理。 | `DECIDED` |
