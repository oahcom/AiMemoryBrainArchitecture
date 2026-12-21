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
        - "Issue #3491 (CM16-02): CanonicalSourceSpanWireProfile, ForgetCascadeLineageHandoffContract, and LocalGpuDegradationHysteresisAndBenchmarkContract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3491 (CM16-02); runtime conformance remains OPEN/Unverified."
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
    canonical_status: "Canonical"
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
    source: null
    en: "docs/en/04-memory-compiler/multimodal-source-span-lineage-and-gpu-degradation-benchmark-contract.md"
    zh-CN: "docs/zh-CN/04-memory-compiler/multimodal-source-span-lineage-and-gpu-degradation-benchmark-contract.md"
  steward: "Architecture Governance"
---

# Multimodal `CanonicalSourceSpan` Wire Profile, Forget Cascade Lineage, and Local GPU Degradation Hysteresis Contract (`CM16-02`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3491` / `CM16-02`)
> **Authority & Boundaries**: Complements `04-memory-compiler/extraction-and-normalization.md` (§11 Failure recovery, §18 Open questions, §19.1 Claim/Fact canonical publication order, §19.2 Producer Admission and PublicationParticipant Admission) and `01-system-architecture/system-quality-attributes.md` (`QA-05a/b/c`) via deferred Stage-2 back-links for zero file collision. Strictly binds to `I-05`, `I-12`, `I-20`, `I-22`, `I-23`, `I-24` within the 24 canonical invariants (`I-01..I-24`).

## 1. `CanonicalSourceSpanWireProfile`

All multimodal spans MUST serialize under **RFC 8785 JCS** canonical UTF-8 with `schema_version: "cm16-02.span.v1"` and **zero floating-point fields**:
- `IMAGE`: integer micro-units `[0, 1_000_000]` bounding box `(x_min_u, y_min_u, x_max_u, y_max_u)`.
- `TEXT`: NFC-normalized UTF-8 `(byte_start, byte_end, codepoint_start, codepoint_end)`.
- `MEDIA`: `(track_id, start_ms, end_ms, keyframe_index)`.
- `STREAM`: monotonic `(seq_start, seq_end, chunk_digest_sha256)`.
- Mandatory security & provenance fields: `root_source_digest` (SHA-256), `derived_artifact_refs[]`, `taint_class: "external_untrusted"` (per `SEC12-03` 5-level SSOT), `taint_origin: "UNTRUSTED_MULTIMODAL_DERIVATIVE"` (per `SEC13-06`, `I-12`), and `span_digest_sha256` (`I-05`).

## 2. `ForgetCascadeLineageHandoffContract` (`I-20`)

- Deterministic cascade key: `forget_cascade_key = "fck:v1:" + root_source_digest`.
- **Pre-Publication Dependency Registration**: Before publishing any multimodal derivative, Owner E MUST obtain a durable Owner D registration receipt `(registration_receipt_id, authoritative_forget_fence_generation)` bound to `forget_cascade_key`.
- If `root_source_digest` is already tombstoned, ingestion MUST fail closed with `REJECTED_ALREADY_FORGOTTEN` and zero writes.

## 3. `LocalGpuDegradationHysteresisAndBenchmarkContract` (`I-22`)

- **Dual-Watermark Hysteresis (`>= 13%` deadband, step-up recovery only, no skip-level jumps)**:
  - `S0 -> S1`: VRAM utilization `u >= 0.85` for `3 s`; recover `S1 -> S0` at `u <= 0.72` for `30 s`.
  - `S1 -> S2`: VRAM utilization `u >= 0.93` for `2 s`; recover `S2 -> S1` at `u <= 0.65` for `60 s`.
  - `S2 -> S3`: OOM or critical pressure; recover strictly step-by-step `S3 -> S2 -> S1 -> S0`.
- **Reference Hardware Ceilings (`TO_VALIDATE` per `I-22`)**: `HW-LOCAL-12G <= 6.0 GiB`, `HW-LOCAL-16G <= 10.0 GiB`, `HW-LOCAL-UMA-24G <= 8.0 GiB`, `arena_extend_strategy = kSameAsRequested`; `QA-05a/b/c` and `QA-05-HYST` explicitly remain `TO_VALIDATE`.

## 4. Falsifiable Acceptance Gates (`GATE-CM16-02-01`..`06`)

- `GATE-CM16-02-01`: Any `CanonicalSourceSpan` containing JSON floats or non-JCS key ordering fails schema validation.
- `GATE-CM16-02-02`: Any multimodal derivative omitting `taint_class == "external_untrusted"` (per `SEC12-03`) or `taint_origin == "UNTRUSTED_MULTIMODAL_DERIVATIVE"` (per `SEC13-06`) fails CI (`I-12`).
- `GATE-CM16-02-03`: Publishing a derivative without a valid Owner D `registration_receipt_id` bound to `fck:v1:<root_source_digest>` fails closed (`I-20`).
- `GATE-CM16-02-04`: Re-ingesting a tombstoned `root_source_digest` returns `REJECTED_ALREADY_FORGOTTEN` with zero writes (`I-20`).
- `GATE-CM16-02-05`: State-machine tests verify `>= 13%` deadband and reject any skip-level recovery transition (e.g., `S3 -> S0`).
- `GATE-CM16-02-06`: `I-22` honesty & `I-23`/`I-24` bilingual parity confirm `QA-05a/b/c` stay `TO_VALIDATE` and all 3 bilingual files ship together.
