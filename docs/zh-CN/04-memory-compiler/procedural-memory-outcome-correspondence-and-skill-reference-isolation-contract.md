# 程序性记忆与技能隔离及阶段 I 结果对应契约（CM19-04）

- 源规范：[`04-memory-compiler/procedural-memory-outcome-correspondence-and-skill-reference-isolation-contract.md`](../../../04-memory-compiler/procedural-memory-outcome-correspondence-and-skill-reference-isolation-contract.md)
- 源版本：6e797d045a1423dfa61a71e83788bf2c29caf088

## 1. 范围、非重叠边界与不变量
- **关联 Issue / 赛道**：`#3764`（`CM19-04`，Owner E 主责；Owner B/C/D/I/A 会签）。
- **Stage 1 范围**：形式化（1）`acf223d17` L171 可信接入结果例外的阶段 I 命题-观测机械对应契约；以及（2）程序性记忆的非执行隔离与非授权技能引用契约。
- **显式非重叠边界**：不重复 `CM16-01`（`#3490`）、`CM16-05`（`#3494`）或 `CM18-03`（`#3658`）。Stage 2 回链更新 `04-memory-compiler/extraction-and-normalization.md` 与 `01-system-architecture/system-boundaries.md`。
- **约束不变量**：`I-04`、`I-05`、`I-06`、`I-12`、`I-14`、`I-15`、`I-22`、`I-23`、`I-24`。
- **校准规则**：阶段 I 对应扫描延迟预算标注 `[TO_VALIDATE]`（`I-22`）。

## 2. `StageIOutcomeCorrespondenceContract`
1. **权威验签与非 LLM 确定性映射器**：
   - 强制绑定 `observation_evidence_span_ref`（通过 `GATE-COMP-03` 摘要校验）、`trusted_ingress_attestation_ref`（权威验签 `signature_verified: true`，非自由文本自述）与 `deterministic_mapper_ref`（`mapper_kind: NON_LLM_DETERMINISTIC_PARSER`；延迟预算 `stage1_correspondence_latency_budget [TO_VALIDATE]`）。
2. **结构化字段 1-to-1 机械映射**：
   - `normalized_subject`、`normalized_predicate`、`normalized_object`、`outcome_representation_binding`（`factuality_tag_const: actual_outcome`、`modality_const: observed`、`completion_signal_pointer` RFC 6901 JSON Pointer）及全部承载结果的 `qualifier_bindings` 必须 1-to-1 映射自结构化信封字段（严禁映射自非结构化自由文本）。
3. **7 态对齐裁决**：
   - 强制 `meta_event_wrapper_absent: true`、`prospective_cue_scan_clean: true`、`llm_semantic_addition_detected: false`，产出 7 态 `proposition_observation_alignment_verdict`；仅 `ALIGNED_VERIFIED` 放行，其余一律 `PLAN_TO_OUTCOME_PROMOTION_REJECTED`。

## 3. `ProceduralMemoryDescriptorContract`
1. **纯描述性载荷**：
   - `memory_class_hint: procedural` 仅承载描述性知识（`applicability_scope`、`preconditions`、`observed_steps`、`failure_lessons`、`provenance_span_refs`、`temporal_metadata`）。
2. **不可变非执行常量与命令转义隔离**：
   - 硬编码常量：`executable_authority: NEVER`、`dispatchable_by_brain: false`、`auto_execution_prohibited: true`（`I-12`）。
   - 源文本中的 shell/API/工具 JSON 片段必须转义登记至 `embedded_command_like_spans` 隔离，绝不作为可执行载荷；每步 `observed_outcome_status` 仅在具备已验证结果证据或通过第 2 节契约时方可标 `OBSERVED_*`，否则降级 `UNVERIFIED_REPORTED`（`I-06`）。

## 4. `NonAuthoritativeSkillReferenceContract`
1. **固定版本与非授权引用**：
   - 绑定不可变 `skill_ref`、精确 `skill_version_constraint`（禁止浮动 `latest`）、`observed_skill_digest_ref`、`reference_role` 属于 `{HISTORICAL_ASSOCIATION, ADVISORY_RECOMMENDATION, FAILURE_ANTI_PATTERN}`，以及硬编码常量 `authorizes_execution: false`（`system-boundaries.md §3.4`）。
   - Agent/Adapter 严禁仅凭记忆检索结果自动调用技能，必须通过独立策略与权限链重新决策。

## 5. Fail-Closed 错误码与可证伪验收门禁
- **核心错误码**：`PLAN_TO_OUTCOME_PROMOTION_REJECTED`（子码：`UNALIGNED_FIELD_MAPPING`、`UNSUPPORTED_QUALIFIER`、`LLM_SEMANTIC_ADDITION`、`UNTRUSTED_INGRESS_ATTESTATION`、`PROSPECTIVE_OR_WRAPPED_CUE`）、`ERR_CM19_04_PROCEDURAL_EXEC_AUTHORITY_VIOLATION`、`ERR_CM19_04_UNPINNED_SKILL_VERSION_REF`、`ERR_CM19_04_AUTO_SKILL_INVOCATION_FORBIDDEN`。
- **验收门禁**：
  - `GATE-CM19-04-01`：向可信回执注入未映射结果命题、额外 LLM 语义附加或未绑定 `qualifier`，100% 触发 `PLAN_TO_OUTCOME_PROMOTION_REJECTED`。
  - `GATE-CM19-04-02`：将提示注入伪造的 JSON 状态字段放入非结构化工具输出或未验签信封，100% 拒绝走可信接入例外路径。
  - `GATE-CM19-04-03`：企图将 `executable_authority` 改为非 `NEVER` 或由 Brain 直接派发执行，100% Fail-Closed 拒绝。
  - `GATE-CM19-04-04`：包含命令/工具 JSON 的程序性记忆召回时 100% 转义隔离至 `embedded_command_like_spans`，零自动执行。
  - `GATE-CM19-04-05`：浮动 `latest` 技能引用或 `authorizes_execution != false` 100% 拒绝入库。
  - `GATE-CM19-04-06`：双语 `docs/{en,zh-CN}/` 镜像满足 `I-23`/`I-24`，延迟预算标 `[TO_VALIDATE]`（`I-22`）。
