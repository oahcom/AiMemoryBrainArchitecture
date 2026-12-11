---
document_metadata:
  domain: "memory-compiler"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3491 (CM16-02): English mirror of multimodal CanonicalSourceSpan wire profile, forget cascade lineage, and local GPU degradation hysteresis contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3491 (CM16-02); runtime verification remains OPEN/Unverified."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "Float-free RFC 8785 JCS CanonicalSourceSpan wire profile, pre-publication Owner D forget cascade registration, and >=13% deadband local GPU degradation hysteresis"
    canonical_scope_id: "memory-compiler/multimodal-source-span-lineage-gpu-hysteresis"
    canonical_scope_keywords:
      - "canonical-source-span"
      - "forget-cascade"
      - "gpu-hysteresis"
      - "cm16-02"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "04-memory-compiler/multimodal-source-span-lineage-and-gpu-degradation-benchmark-contract.md"
    en: null
    zh-CN: "docs/zh-CN/04-memory-compiler/multimodal-source-span-lineage-and-gpu-degradation-benchmark-contract.md"
  steward: "Owner E (Primary: Memory Compiler), Owner D (Memory Brain), Owner F (Memory Runtime), Owner I (Security / Retention)"
---

# Multimodal `CanonicalSourceSpan` Wire Profile, Forget Cascade Lineage, and Local GPU Degradation Hysteresis Contract (`CM16-02`)

- Source: [Canonical root contract](../../../04-memory-compiler/multimodal-source-span-lineage-and-gpu-degradation-benchmark-contract.md)
- Source revision: a55ef89eb337260943d2363c026ccd1d46f48e75
- Chinese counterpart: [多模态 CanonicalSourceSpan 线协议、遗忘级联血缘与本地 GPU 降级迟滞契约](../../zh-CN/04-memory-compiler/multimodal-source-span-lineage-and-gpu-degradation-benchmark-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3491` / `CM16-02`; binds to `I-05`, `I-12`, `I-20`, `I-22`, `I-23`, `I-24` within `I-01..I-24`).

## 1. Float-Free `CanonicalSourceSpanWireProfile` & Forget Cascade Handoff

- All multimodal spans MUST serialize under RFC 8785 JCS UTF-8 (`cm16-02.span.v1`) with zero floats: `IMAGE` micro-units `[0, 1_000_000]`, `TEXT` NFC byte/codepoint offsets, `MEDIA` `(track_id, start_ms, end_ms, keyframe_index)`, `STREAM` `(seq_start, seq_end, chunk_digest_sha256)`, plus `root_source_digest`, `derived_artifact_refs[]`, `taint_class: "UNTRUSTED_MULTIMODAL_DERIVATIVE"` (`I-12`), and `span_digest_sha256`.
- `forget_cascade_key = "fck:v1:" + root_source_digest`; Owner E MUST obtain pre-publication Owner D `registration_receipt_id`, and tombstoned roots MUST fail closed with `REJECTED_ALREADY_FORGOTTEN` (`I-20`).

## 2. GPU Degradation Hysteresis & Acceptance Gates (`GATE-CM16-02-01`..`06`)

- Dual-watermark `>= 13%` deadband (`S0->S1` `>=0.85/3s` & `S1->S0` `<=0.72/30s`; `S1->S2` `>=0.93/2s` & `S2->S1` `<=0.65/60s`; strict step-up `S3->S2->S1->S0`), reference ceilings `HW-LOCAL-12G/16G/UMA-24G` and `QA-05a/b/c`/`QA-05-HYST` marked `TO_VALIDATE` (`I-22`).
- `GATE-CM16-02-01..06` verify float-free JCS, `I-12` taint class, pre-pub `registration_receipt_id`, `REJECTED_ALREADY_FORGOTTEN`, `>= 13%` hysteresis/no-skip recovery, and `I-22`/`I-23`/`I-24` parity.
