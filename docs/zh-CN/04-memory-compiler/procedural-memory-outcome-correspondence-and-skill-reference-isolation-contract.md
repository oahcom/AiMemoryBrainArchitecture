---
document_metadata:
  domain: memory-compiler
  role: design-specification
  steward: "Owner E（主责，Memory Compiler）；Owner A/B/C/D/I（跨域联审）"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2027-459/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Issue #3764（CM19-04）的 Stage 1 候选架构契约；待 Owner 裁决与运行时核验（已锁定 Root blob 4cc439166d8c51b54f43f31f9b452a82a1290e82）。"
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
    canonical_scope: "procedural-memory-outcome-correspondence-and-skill-reference-isolation-contract"
    canonical_scope_id: "memory-compiler/procedural-memory-outcome-correspondence-and-skill-reference-isolation-contract"
    canonical_scope_keywords:
      - "cm19-04"
      - "procedural-memory"
      - "skill-isolation"
      - "stage-i-outcome"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/procedural-memory-outcome-correspondence-and-skill-reference-isolation-contract.md"
    en: "docs/en/04-memory-compiler/procedural-memory-outcome-correspondence-and-skill-reference-isolation-contract.md"
---

# 程序性记忆与技能隔离及阶段 I 结果对应契约

- 源规范：[规范性原文](../../../04-memory-compiler/procedural-memory-outcome-correspondence-and-skill-reference-isolation-contract.md)
- 源版本：4cc439166d8c51b54f43f31f9b452a82a1290e82
- 责任人：Owner E（主责，Memory Compiler）；Owner A/B/C/D/I（跨域联审）
- 状态：**CANDIDATE（Stage 1 架构契约）** — 追踪 Issue `#3764`（`CM19-04`）；关联不变量 `I-04`、`I-05`、`I-06`、`I-12`、`I-14`、`I-15`、`I-22`、`I-23`、`I-24`。
- 基线锚点：`04-memory-compiler/extraction-and-normalization.md`、`01-system-architecture/system-boundaries.md`。

## 1. 范围、非重叠边界与基线锚点

本 Stage 1 纯架构契约在基线 `origin/release/2026-12-10 @ acf223d17` 上收口 Issue `#3764`（`CM19-04`，关联不变量 `I-04`、`I-05`、`I-06`、`I-12`、`I-14`、`I-15`、`I-22`、`I-23`、`I-24`）的全部规范层缺口。本契约严格保留 24 条核心架构不变量（`I-01`–`I-24`），不修改任何运行时代码（`rust-impl-out-of-scope`）或被在途 PR 占用的上游基线文件。

- **严格非重叠边界**：不重复 CM16-01（#3490 记忆类型分类学）、CM16-05（#3494 主动预激活/预检）或 CM18-03（#3658 ExtractionIR 模态防提升），专攻：（1）在 acf223d17 基础上形式化可信接入结果例外的阶段 I 命题-观测机械对应契约；（2）确立程序性记忆与可执行技能的非执行隔离及非授权技能引用契约。

### 1.1 精确基线缺口锚点

- `04-memory-compiler/extraction-and-normalization.md` L170–L174（`acf223d17` 精确改动 L171）：已要求不经 `execution_evidence_ref` 的可信接入结果例外必须通过阶段 I 非 LLM 确定性映射器校验，但全文件缺少字段级对应证明 Schema、裁决枚举，且 L300 不变量追溯遗漏 `I-04`/`I-06`/`I-12`/`I-14`。
- `01-system-architecture/system-boundaries.md` §3.4 L109–L111（Skill Library 边界）、§5 L172/L178（记忆恒为数据非指令）、§6 L186（前瞻字段不得 (MUST NOT) 升格结果）、§7 L193/L195（Brain 非技能执行运行时）：仅有原则声明，缺少编译器层程序性记忆描述符与非授权技能引用的可机检契约。

## 2. 防范的生产故障模式

1. **FM-01（可信接入结果例外夹带）**：模型解析可信工具回执附带自由文本时，夹带未在结构化字段中出现的结果命题或未支撑 `qualifiers`，借可信信封外壳将未落地计划伪装为 `actual_outcome`（违背 `I-06`/`I-05`）。
2. **FM-02（程序性记忆被误当作可执行技能执行）**：包含 `kubectl`/`rm -rf`/工具 JSON 的程序性记忆召回后被 Agent/Adapter 当作可执行 Skill 派发（违背 `I-12`/`I-04`）。
3. **FM-03（未固定版本的陈旧技能引用召回）**：记忆仅存浮动名称或 `latest`，技能破坏性升级后召回错版本流程导致参数错配（违背 `I-05`/`I-14`/`I-15`）。
4. **FM-04（提示注入污染的工具输出伪装可信观测）**：外部网页/API 响应嵌入伪造 JSON 状态字段，若仅凭文本形态而非经权威验签的 `trusted_ingress_attestation_ref` 判定可信信封，将引发持久化记忆投毒（违背 `I-12`/`I-06`）。

## 3. 字段级规范契约

### 3.1 `StageIOutcomeCorrespondenceContract`（形式化 `acf223d17` L171）

阶段 I 校验必须 (MUST) 绑定 `observation_evidence_span_ref`（通过 `GATE-COMP-03` 摘要校验）、`trusted_ingress_attestation_ref`（`signature_verified: true`，权威验签，非自由文本自述）与 `deterministic_mapper_ref`（`mapper_kind: NON_LLM_DETERMINISTIC_PARSER`）。

`normalized_subject`、`normalized_predicate`、`normalized_object`、`outcome_representation_binding`（`factuality_tag_const: actual_outcome`、`modality_const: observed`、`completion_signal_pointer` RFC 6901 JSON Pointer）及全部承载结果的 `qualifier_bindings` 必须 (MUST) 1-to-1 机械映射自结构化信封字段，严禁 (MUST NOT) 映射自非结构化自由文本字段。

校验器必须 (MUST) 强制 `meta_event_wrapper_absent: true`、`prospective_cue_scan_clean: true`、`llm_semantic_addition_detected: false`，显式产出 7 态 `proposition_observation_alignment_verdict`；仅 `ALIGNED_VERIFIED` 可以 (MAY) 放行，其余一律必须 (MUST) 拒绝并返回 `PLAN_TO_OUTCOME_PROMOTION_REJECTED`。

### 3.2 `ProceduralMemoryDescriptorContract`

`memory_class_hint: procedural` 必须 (MUST) 仅承载描述性知识（`applicability_scope`、`preconditions`、`observed_steps`、`failure_lessons`、`provenance_span_refs`、`temporal_metadata`）。

必须 (MUST) 硬编码不可变安全常量：`executable_authority: NEVER`、`dispatchable_by_brain: false`、`auto_execution_prohibited: true`（`I-12`）；源文本中的 shell/API 命令片段必须 (MUST) 转义登记至 `embedded_command_like_spans` 隔离，严禁 (MUST NOT) 作为可执行载荷；每一步 `observed_outcome_status` 仅在具备已验证结果证据或通过 3.1 契约时方可以 (MAY) 标 `OBSERVED_*`，否则必须 (MUST) 降级 `UNVERIFIED_REPORTED`（`I-06`）。

### 3.3 `NonAuthoritativeSkillReferenceContract`

技能引用必须 (MUST) 绑定不可变 `skill_ref`、精确版本约束 `skill_version_constraint`（严禁 (MUST NOT) 浮动 `latest`）与观测时摘要 `observed_skill_digest_ref`、`reference_role ∈ {HISTORICAL_ASSOCIATION, ADVISORY_RECOMMENDATION, FAILURE_ANTI_PATTERN}`，以及硬编码常量 `authorizes_execution: false`（`system-boundaries.md §3.4`）。

Agent / Adapter 严禁 (MUST NOT) 仅凭记忆检索结果自动调用技能，必须 (MUST) 通过自身独立策略与权限链重新决策。阶段 I 对应扫描延迟预算标 `[TO_VALIDATE]`（`I-22`）。

## 4. Fail-Closed 错误码与可证伪验收门禁

- **规范错误码**：`PLAN_TO_OUTCOME_PROMOTION_REJECTED`、`ERR_CM19_04_PROCEDURAL_EXEC_AUTHORITY_VIOLATION`、`ERR_CM19_04_UNPINNED_SKILL_VERSION_REF`、`ERR_CM19_04_AUTO_SKILL_INVOCATION_FORBIDDEN`

1. **`GATE-CM19-04-01`**：向可信回执注入未映射结果命题、额外 LLM 语义附加或未绑定 qualifier，100% 触发 PLAN_TO_OUTCOME_PROMOTION_REJECTED。
2. **`GATE-CM19-04-02`**：将提示注入伪造的 JSON 状态字段放入非结构化工具输出或未验签信封，100% 拒绝走可信接入例外路径。
3. **`GATE-CM19-04-03`**：企图将 ProceduralMemoryDescriptorContract 的 executable_authority 改为非 NEVER 或由 Brain 直接派发执行，100% Fail-Closed 拒绝。
4. **`GATE-CM19-04-04`**：包含命令/工具 JSON 的程序性记忆召回时，所有命令片段被转义隔离至 embedded_command_like_spans，Agent 零自动执行。
5. **`GATE-CM19-04-05`**：浮动 latest 技能引用或 authorizes_execution != false 的技能引用 100% 拒绝入库。
6. **`GATE-CM19-04-06`**：Stage 1 独立规范及 docs/{en,zh-CN}/ 双语镜像满足 I-23/I-24，延迟预算标 [TO_VALIDATE]（I-22）。

## 5. 外部权威参考

- [OWASP LLM01:2025 Prompt Injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/)
- [OWASP LLM06:2025 Excessive Agency](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/)
- [OWASP Top 10 for Agentic Applications 2026](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/)
- [OWASP ASI02: Tool Misuse and Exploitation](https://genai.owasp.org/agentic-applications-2026/asi02-tool-misuse-and-exploitation/)
- [CoALA (Sumers et al., arXiv:2309.02427)](https://arxiv.org/abs/2309.02427)
- [ACT-R (Anderson et al., 2004, PubMed 15482072)](https://pubmed.ncbi.nlm.nih.gov/15482072/)
- [NIST AI 600-1 Generative AI Profile](https://www.nist.gov/publications/artificial-intelligence-risk-management-framework-generative-artificial-intelligence)
- [Capability Myths Demolished (Miller et al., 2003)](https://papers.agoric.com/assets/pdf/papers/capability-myths-demolished.pdf)
