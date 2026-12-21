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
        - "Issue #3491 (CM16-02)：多模态 CanonicalSourceSpan 线协议、遗忘级联血缘与本地 GPU 降级迟滞契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3491（CM16-02）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "无浮点 RFC 8785 JCS CanonicalSourceSpan 线协议、发布前 Owner D 遗忘级联登记与 >=13% 死区本地 GPU 降级迟滞"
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
    en: "docs/en/04-memory-compiler/multimodal-source-span-lineage-and-gpu-degradation-benchmark-contract.md"
    zh-CN: null
  steward: "Architecture Governance"
---

# 多模态 `CanonicalSourceSpan` 线协议、遗忘级联血缘与本地 GPU 降级迟滞契约（`CM16-02`）

- 源规范：[根级完整规范文档](../../../04-memory-compiler/multimodal-source-span-lineage-and-gpu-degradation-benchmark-contract.md)
- 源文件版本：c94d0a31d3622940cad5b287693f557ab434421d
- 英文对应：[Multimodal CanonicalSourceSpan Wire Profile, Forget Cascade Lineage, and Local GPU Degradation Hysteresis Contract](../../en/04-memory-compiler/multimodal-source-span-lineage-and-gpu-degradation-benchmark-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3491` / `CM16-02` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-05`、`I-12`、`I-20`、`I-22`、`I-23`、`I-24`，严格遵守 `I-01..I-24`）。

## 1. 无浮点 `CanonicalSourceSpanWireProfile` 与遗忘级联交接

- 所有多模态 Span MUST 采用 RFC 8785 JCS UTF-8（`cm16-02.span.v1`）序列化且零浮点字段：`IMAGE` 微单位 `[0, 1_000_000]`、`TEXT` NFC 字节/码点区间、`MEDIA` `(track_id, start_ms, end_ms, keyframe_index)`、`STREAM` `(seq_start, seq_end, chunk_digest_sha256)`，强制携带 `root_source_digest`、`derived_artifact_refs[]`、`taint_class: "external_untrusted"`（对齐 `SEC12-03` 5 级 SSOT）、`taint_origin: "UNTRUSTED_MULTIMODAL_DERIVATIVE"`（对齐 `SEC13-06`，`I-12`）与 `span_digest_sha256`。
- `forget_cascade_key = "fck:v1:" + root_source_digest`；发布前 Owner E MUST 获取 Owner D `registration_receipt_id`，已墓碑化根源 MUST Fail-Closed 返回 `REJECTED_ALREADY_FORGOTTEN`（`I-20`）。

## 2. 本地 GPU 降级迟滞与可证伪验收门禁（`GATE-CM16-02-01`..`06`）

- 双水位 `>= 13%` 死区迟滞（`S0->S1` `>=0.85/3s`、`S1->S0` `<=0.72/30s`；`S1->S2` `>=0.93/2s`、`S2->S1` `<=0.65/60s`；严格逐级恢复 `S3->S2->S1->S0`）；硬件天花板 `HW-LOCAL-12G/16G/UMA-24G` 与 `QA-05a/b/c`/`QA-05-HYST` 标注 `TO_VALIDATE`（`I-22`）。
- `GATE-CM16-02-01..06` 验证无浮点 JCS、`I-12` 污点标记、发布前依赖登记、`REJECTED_ALREADY_FORGOTTEN`、迟滞死区与禁止跳级恢复，以及 `I-22`/`I-23`/`I-24` 对等。
