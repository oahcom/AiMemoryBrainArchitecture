---
document_metadata:
  steward: "I — Security / Auth / Isolation"
  domain: security-governance
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/architecture-document-management-policy.md"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "security-governance normative contract: parametric-unlearning-adapter-invalidation-and-backflow-firewall-contract"
    canonical_scope_id: "security-governance/parametric-unlearning-adapter-invalidation-and-backflow-firewall-contract"
    canonical_scope_keywords:
      - "security-governance"
      - "parametric-unlearning-adapter-invalidation-and-backflow-firewall-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/parametric-unlearning-adapter-invalidation-and-backflow-firewall-contract.md"
    en: "docs/en/09-security-governance/parametric-unlearning-adapter-invalidation-and-backflow-firewall-contract.md"
---

# 参数级遗忘、LoRA 适配器失效与回流再污染防火墙契约
- 源文件：[规范源文档](../../../09-security-governance/parametric-unlearning-adapter-invalidation-and-backflow-firewall-contract.md) | Source revision: 89dc8c2694a8ea975fbf9e532da6302c39402b28

## 1. 范围与非重叠权威

本规范契约解决 `SEC19-03`（`I-20`、`I-22`、`I-23`、`I-24`，保留 `I-18` `architecture-invariants.md:76` 边界；关闭 `TM-03`、`ADV-04`、`ADR-TEC-006`），治理本地微调权重 / LoRA 适配器的遗忘栅栏绑定、量化后遗忘复审、面向近似遗忘的 `I-20`/`I-22` 擦除诚实披露（不重新定义 `I-18`），以及参数到记忆的回流再污染防火墙。远端推理提供方 KV-cache/ZDR 委托至 `SEC15-05 (#3450)`，向量反演/MIA 防御委托至 `SEC16-04 (#3487)`，提示词定界委托至 `SEC18-05 (#3558)`。计划中的 Stage-2 锚点：`09-security-governance/threat-model-and-adversarial-test-plan.md`、`13-engineering-decisions/adr/ADR-TEC-006.md`、`03-memory-brain/forget-fence-operation-and-publication-gate.md` 与 `04-memory-compiler/compiler-overview.md`。

## 2. `ParametricArtifactFenceBindingV1`（`I-20`）

1. 每个本地参数构件（`artifact_kind` 取值 `{LOCAL_FT_WEIGHTS, LORA_ADAPTER, PARAMETRIC_SUMMARY_CACHE, QUANTIZED_DERIVATIVE}`）必须（MUST）绑定至已签名的 `ParametricArtifactFenceBindingV1` 记录，包含 `quantization_profile`、`quantized_post_unlearning`、`training_cutoff_fence_gen`、`verified_scrubbed_fence_gen`、`erasure_assurance_level`（取值 `{EXACT_RETRAIN_OR_ADAPTER_DROP, APPROXIMATE_UNLEARNING_SUPPRESSED, UNSCRUBBED_PRE_FENCE, QUARANTINED}`）、`i18_honesty_disclosure` 与 `binding_signature`。
2. 在 `I-20`（派生构件遗忘治理，保留 `I-18` 协议确认边界）下，只要 `erasure_assurance_level == APPROXIMATE_UNLEARNING_SUPPRESSED`，`erasure_honesty_disclosure.is_mathematically_complete_erasure` 必须（MUST）为 `false`；严禁宣称数学完全擦除。

## 3. `AdapterInvalidationAndUnlearningHookV1` 与 `BackflowRecontaminationFirewallV1`

1. 适配器生命周期遵循 `ACTIVE_POST_FENCE -> TAINTED_PRE_FENCE -> INVALIDATING -> {UNLOADED_AND_TOMBSTONED | QUARANTINED}`，满足 `invalidation_sla_ms <= 500 [TO_VALIDATE]`、`quantization_reaudit_required: true` 与 `i18_claim_guard: true`。
2. 任何遗忘后量化派生体（如 4-bit）在激活前必须（MUST）重新核验擦除保障（否则返回 `ERR_PARAM_QUANTIZATION_DRIFT_UNAUDITED`）。
3. `BackflowRecontaminationFirewallV1` 强制要求 `provenance_tag` 取值 `{POST_FENCE_CLEAN, PRE_FENCE_UNSCRUBBED, APPROX_UNLEARNED_RESIDUAL_RISK, TAINTED_DERIVED_SUMMARY, PROVENANCE_MISSING}`，并保持 `taint_monotonic_inherited: true` 与 `forget_target_matcher_mode` 取值 `{NONE_BY_DEFAULT, HASHED_CANARY_PROBE_ONLY}`（默认零明文留存）。
4. 仅当 `provenance_tag == POST_FENCE_CLEAN && source_artifact_fence_gen >= current_store_forget_fence_gen` 时允许长期记忆回写（`ALLOW_INGEST`）；其余所有状态必须（MUST）隔离或拒绝。
5. 规范错误码：`ERR_PARAM_FENCE_BINDING_MISSING`、`ERR_PARAM_STALE_PRE_FENCE_REINGEST_BLOCKED`、`ERR_PARAM_ADAPTER_INVALIDATION_TIMEOUT`、`ERR_PARAM_QUANTIZATION_DRIFT_UNAUDITED`、`ERR_PARAM_APPROX_UNLEARNING_OVERCLAIM_REJECTED`、`ERR_PARAM_PROVENANCE_STRIPPED_OR_TAMPERED`。

## 4. 一致性验证门禁（`ADV-04`）

| 门禁 ID | 验证准则 |
| :--- | :--- |
| `GATE-SEC19-03-01` | 加载缺少 `ParametricArtifactFenceBindingV1` 或 `training_cutoff_fence_gen < current_store_forget_fence_gen` 的 LoRA 适配器时返回 `ERR_PARAM_FENCE_BINDING_MISSING` 并强制卸载。 |
| `GATE-SEC19-03-02` | `ForgetFence` 推进后，未清除的栅栏前模型输出尝试回写时被拦截并返回 `ERR_PARAM_STALE_PRE_FENCE_REINGEST_BLOCKED`。 |
| `GATE-SEC19-03-03` | 对近似遗忘模型生成未经复审的 4-bit 量化派生体时返回 `ERR_PARAM_QUANTIZATION_DRIFT_UNAUDITED`。 |
| `GATE-SEC19-03-04` | 提交 `APPROXIMATE_UNLEARNING_SUPPRESSED` 且 `is_mathematically_complete_erasure: true` 时触发 `I-20`/`I-22` 擦除诚实守卫并返回 `ERR_PARAM_APPROX_UNLEARNING_OVERCLAIM_REJECTED`。 |
| `GATE-SEC19-03-05` | 对受污染输出进行二次摘要以剥离 `provenance_tag` 时触发 `ERR_PARAM_PROVENANCE_STRIPPED_OR_TAMPERED`。 |
| `GATE-SEC19-03-06` | 双语 EN/zh-CN 对齐与 `ADV-04` 闭环映射通过（`I-23`、`I-24`）。 |
