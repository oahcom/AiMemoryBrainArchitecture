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
    zh-CN: "docs/zh-CN/09-security-governance/parametric-unlearning-adapter-invalidation-and-backflow-firewall-contract.md"
---

# Parametric Unlearning, LoRA Adapter Invalidation, and Backflow Recontamination Firewall Contract
- Source: [Normative source specification](../../../09-security-governance/parametric-unlearning-adapter-invalidation-and-backflow-firewall-contract.md) | Source revision: 89dc8c2694a8ea975fbf9e532da6302c39402b28

## 1. Scope and Non-Overlap Authority

This normative contract resolves `SEC19-03` (`I-20`, `I-22`, `I-23`, `I-24`, preserving `I-18` `architecture-invariants.md:76` boundary; closing `TM-03`, `ADV-04`, `ADR-TEC-006`) by governing local fine-tuned weights / LoRA adapter forget-fence bindings, post-quantization unlearning re-audit, `I-20`/`I-22` erasure-honesty disclosure for approximate unlearning (without redefining `I-18`), and the parameter-to-memory backflow recontamination firewall. Remote inference provider KV-cache/ZDR is delegated to `SEC15-05 (#3450)`, vector inversion/MIA defense to `SEC16-04 (#3487)`, and prompt delimiting to `SEC18-05 (#3558)`. Planned Stage-2 anchors: `09-security-governance/threat-model-and-adversarial-test-plan.md`, `13-engineering-decisions/adr/ADR-TEC-006.md`, `03-memory-brain/forget-fence-operation-and-publication-gate.md`, and `04-memory-compiler/compiler-overview.md`.

## 2. `ParametricArtifactFenceBindingV1` (`I-20`)

1. Every local parametric artifact (`artifact_kind` in `{LOCAL_FT_WEIGHTS, LORA_ADAPTER, PARAMETRIC_SUMMARY_CACHE, QUANTIZED_DERIVATIVE}`) MUST bind to a signed `ParametricArtifactFenceBindingV1` record containing `quantization_profile`, `quantized_post_unlearning`, `training_cutoff_fence_gen`, `verified_scrubbed_fence_gen`, `erasure_assurance_level` in `{EXACT_RETRAIN_OR_ADAPTER_DROP, APPROXIMATE_UNLEARNING_SUPPRESSED, UNSCRUBBED_PRE_FENCE, QUARANTINED}`, `i18_honesty_disclosure`, and `binding_signature`.
2. Under `I-20` (derived-artifact forgetting governance, preserving `I-18`'s protocol-acknowledgement boundary), whenever `erasure_assurance_level == APPROXIMATE_UNLEARNING_SUPPRESSED`, `erasure_honesty_disclosure.is_mathematically_complete_erasure` MUST be `false`; asserting complete erasure is strictly rejected.

## 3. `AdapterInvalidationAndUnlearningHookV1` and `BackflowRecontaminationFirewallV1`

1. Adapter lifecycle follows `ACTIVE_POST_FENCE -> TAINTED_PRE_FENCE -> INVALIDATING -> {UNLOADED_AND_TOMBSTONED | QUARANTINED}` with `invalidation_sla_ms <= 500 [TO_VALIDATE]`, `quantization_reaudit_required: true`, and `i18_claim_guard: true`.
2. Any post-unlearning quantized derivative (e.g., 4-bit) MUST re-verify erasure assurance before activation (`ERR_PARAM_QUANTIZATION_DRIFT_UNAUDITED` otherwise).
3. `BackflowRecontaminationFirewallV1` enforces `provenance_tag` in `{POST_FENCE_CLEAN, PRE_FENCE_UNSCRUBBED, APPROX_UNLEARNED_RESIDUAL_RISK, TAINTED_DERIVED_SUMMARY, PROVENANCE_MISSING}` with `taint_monotonic_inherited: true` and `forget_target_matcher_mode` in `{NONE_BY_DEFAULT, HASHED_CANARY_PROBE_ONLY}` (zero plaintext retention by default).
4. Long-term memory writeback is permitted (`ALLOW_INGEST`) iff `provenance_tag == POST_FENCE_CLEAN && source_artifact_fence_gen >= current_store_forget_fence_gen`; all other states MUST isolate or reject.
5. Normative error codes: `ERR_PARAM_FENCE_BINDING_MISSING`, `ERR_PARAM_STALE_PRE_FENCE_REINGEST_BLOCKED`, `ERR_PARAM_ADAPTER_INVALIDATION_TIMEOUT`, `ERR_PARAM_QUANTIZATION_DRIFT_UNAUDITED`, `ERR_PARAM_APPROX_UNLEARNING_OVERCLAIM_REJECTED`, `ERR_PARAM_PROVENANCE_STRIPPED_OR_TAMPERED`.

## 4. Conformance Verification Gates (`ADV-04`)

| Gate ID | Verification Criterion |
| :--- | :--- |
| `GATE-SEC19-03-01` | Loading a LoRA adapter lacking `ParametricArtifactFenceBindingV1` or with `training_cutoff_fence_gen < current_store_forget_fence_gen` returns `ERR_PARAM_FENCE_BINDING_MISSING` and forces unload. |
| `GATE-SEC19-03-02` | Output from an unscrubbed pre-fence model attempting writeback after `ForgetFence` advance is blocked with `ERR_PARAM_STALE_PRE_FENCE_REINGEST_BLOCKED`. |
| `GATE-SEC19-03-03` | Generating an unaudited 4-bit quantized derivative of an approximate-unlearned model returns `ERR_PARAM_QUANTIZATION_DRIFT_UNAUDITED`. |
| `GATE-SEC19-03-04` | Submitting `APPROXIMATE_UNLEARNING_SUPPRESSED` with `is_mathematically_complete_erasure: true` fails `I-20`/`I-22` erasure-honesty guard with `ERR_PARAM_APPROX_UNLEARNING_OVERCLAIM_REJECTED`. |
| `GATE-SEC19-03-05` | Re-summarizing tainted output to strip `provenance_tag` triggers `ERR_PARAM_PROVENANCE_STRIPPED_OR_TAMPERED`. |
| `GATE-SEC19-03-06` | Bilingual EN/zh-CN parity and `ADV-04` closure mapping pass (`I-23`, `I-24`). |
