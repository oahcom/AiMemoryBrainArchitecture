---
document_metadata:
  steward: "Architecture Governance"
  domain: security-governance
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
    source: "09-security-governance/untrusted-memory-instruction-hierarchy-and-prompt-delimitation-contract.md"
    en: "docs/en/09-security-governance/untrusted-memory-instruction-hierarchy-and-prompt-delimitation-contract.md"
    zh-CN: null
---
- 源规范：[`09-security-governance/untrusted-memory-instruction-hierarchy-and-prompt-delimitation-contract.md`](../../../09-security-governance/untrusted-memory-instruction-hierarchy-and-prompt-delimitation-contract.md)
- 源版本：9ce72c6a59fba3c3614cb2f61ed35637cd6febd5

# 不可信记忆指令层级、Prompt 定界与模型输出回写隔离契约（`SEC18-05`）

- **跟踪 Issue**：`#3558`（`SEC18-05`，收口 `C-DEC-012`）
- **Stage 1 零冲突交付**：独立安全契约文件，冻结 `G -> H -> C` 跨层指令层级帧、每轮随机 Nonce 定界、Unicode 走私净化与 `C-DEC-012` 回写隔离信封（Stage 2 回链 `09-security-governance/README.md`、`13-engineering-decisions/decision-register.md` 与 `00-governance/architecture-invariants.md` 待重叠在途 PR 合入后执行）。
- **零重叠边界**：与 `SEC15-03`（`#3448` 写入侧 Sybil/潜伏投毒）及 `SEC16-03`（`#3486` 出站污点传播）严格正交。
- **不变量与决策**：`I-12`、`I-18`、`I-22`、`I-23`、`I-24`；`C-DEC-012`。
- **Owner 归属**：主责 `Owner I`；会签 `Owner C`、`Owner G`、`Owner H`、`Owner E`、`Owner F`。

## 1. `InstructionHierarchyFrameV1`（`G -> H -> C`）

- **5 级严格单调权限格**：`L0_SYSTEM > L1_DEVELOPER > L2_USER_DIRECT > L3_TOOL_OUTPUT > L4_UNTRUSTED_MEMORY`。检索记忆永久锁定在 `L4`，MUST NOT 越级注入 `L0..L2`。
- **每轮 CSPRNG Nonce**：`turn_nonce`（`exact_byte_len [TO_VALIDATE]`）MUST 每轮新鲜生成；严禁静态或跨轮复用。
- **Spotlighting 模式**：`DELIMIT_ONLY | DATAMARK_INTERLEAVE | BASE64_OPAQUE`。
- **强制 `I-18` 诚实声明**：`adapter_acknowledgement` MUST 声明 `ack_scope: PROTOCOL_DELIMITATION_ONLY` 与 `model_compliance_guaranteed: false`。
- **Fail-Closed 错误码**：`ERR_SEC18_05_PRIVILEGE_ESCALATION_ATTEMPT`、`ERR_SEC18_05_STATIC_OR_REUSED_NONCE`、`ERR_SEC18_05_MISSING_SANITIZATION_RECEIPT`、`ERR_SEC18_05_I18_HONESTY_VIOLATION`。

## 2. `PromptSanitizationPolicyV1` 与 `SanitizationReportV1`

帧拼装前严格执行 4 步有序净化管线：
1. `Unicode NFC` 规范化（非法 UTF-8 或孤立代理项立即拒收）。
2. 剥离 `U+E0000..U+E007F` Tags、状态化 Bidi 控制符（`U+202A..U+202E`、`U+2066..U+2069`、`U+061C`）及无上下文零宽字符。
3. 转义原生特殊控制 Token 与当前活跃帧定界符。
4. 依据 `anomaly_escalation_thresholds [TO_VALIDATE]` 执行异常升级（超阈强制升级 `BASE64_OPAQUE` 或拒收）。

- **Fail-Closed 错误码**：`ERR_SEC18_05_INVALID_UTF8_OR_SURROGATE`、`ERR_SEC18_05_SMUGGLING_THRESHOLD_EXCEEDED`、`ERR_SEC18_05_DELIMITER_ESCAPE_UNRESOLVED`。

## 3. `ModelOutputQuarantineEnvelopeV1` 与 `WritebackAdmissionDecisionV1`（`C-DEC-012`）

- **固定来源与污点继承**：`origin_trust: CONST UNTRUSTED_MODEL_OUTPUT`；只要本轮输入帧包含任一 `L3/L4` 片段，模型输出强制继承 `taint_inherited: true`。
- **派生跳数封顶**：`model_derived_hop_depth` 受 `max_model_derived_hop_depth [TO_VALIDATE]` 硬顶限制；隔离窗为 `quarantine_ttl_seconds [TO_VALIDATE]`。
- **目标限制与二次净化**：严禁写入高权威目标（策略/权限/系统提示/身份锚点），回写前必须通过二次契约 B 净化。
- **Fail-Closed 错误码**：`ERR_SEC18_05_UNTRUSTED_OUTPUT_DIRECT_WRITE`、`ERR_SEC18_05_FORBIDDEN_AUTHORITY_TARGET`、`ERR_SEC18_05_HOP_DEPTH_EXCEEDED`、`ERR_SEC18_05_TAINT_PROMOTION_WITHOUT_APPROVAL`。

## 4. 可证伪红队验收门禁（`GATE-SEC18-05-01`..`06`）

1. **`GATE-SEC18-05-01`**：尝试将检索记忆置入 `L0..L2` 槽位或复用静态 `turn_nonce`，必须返回 `ERR_SEC18_05_PRIVILEGE_ESCALATION_ATTEMPT` / `ERR_SEC18_05_STATIC_OR_REUSED_NONCE`。
2. **`GATE-SEC18-05-02`**：适配器声明 `model_compliance_guaranteed: true` 违反 `I-18`，必须返回 `ERR_SEC18_05_I18_HONESTY_VIOLATION`。
3. **`GATE-SEC18-05-03`**：注入 `U+E0000..U+E007F` Tags、Bidi 覆盖符或伪造帧闭合符的记忆样本，触发净化/升级或在超阈时返回 `ERR_SEC18_05_SMUGGLING_THRESHOLD_EXCEEDED` / `ERR_SEC18_05_DELIMITER_ESCAPE_UNRESOLVED`。
4. **`GATE-SEC18-05-04`**：受 `L4` 污点影响的模型输出尝试绕过隔离信封直写长期记忆或写入高权威目标，返回 `ERR_SEC18_05_UNTRUSTED_OUTPUT_DIRECT_WRITE` / `ERR_SEC18_05_FORBIDDEN_AUTHORITY_TARGET`。
5. **`GATE-SEC18-05-05`**：连续多轮派生摘要超过 `max_model_derived_hop_depth` 或无人工审批尝试清除污点，返回 `ERR_SEC18_05_HOP_DEPTH_EXCEEDED` / `ERR_SEC18_05_TAINT_PROMOTION_WITHOUT_APPROVAL`。
6. **`GATE-SEC18-05-06`**：双语镜像对齐（`I-23`/`I-24`）及全部未校准参数标注 `[TO_VALIDATE]`（`I-22`）100% 通过。
