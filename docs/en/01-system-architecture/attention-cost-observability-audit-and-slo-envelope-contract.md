---
document_metadata:
  domain: "architecture"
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
        - "Issue #3661 (CM18-06): English mirror of attention-cost observability, audit, and SLO envelope contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3661 (CM18-06); runtime verification remains OPEN/Unverified."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "Attention-cost telemetry budgets, fail-closed audit journal state machine, and AU-5/SLO envelope contract"
    canonical_conflict_status: "None"
    normative_status: "Normative"
  bilingual_counterpart:
    source: "01-system-architecture/attention-cost-observability-audit-and-slo-envelope-contract.md"
    en: null
    zh-CN: "docs/zh-CN/01-system-architecture/attention-cost-observability-audit-and-slo-envelope-contract.md"
  steward: "Owner A (Primary: System Architecture), Owner D, Owner E, Owner F, Owner G, Owner I"
---
# Attention-Cost, Observability Audit, and SLO Envelope Contract (CM18-06)
- Source: [Normative Root Specification](../../../01-system-architecture/attention-cost-observability-audit-and-slo-envelope-contract.md)
- Source revision: 484b3d5e85b2dc19da9faeb0656647e384535ce8
- Chinese counterpart: [注意力成本、可观测性审计与 SLO 包络契约](../../zh-CN/01-system-architecture/attention-cost-observability-audit-and-slo-envelope-contract.md)
## 1. Scope, Non-Overlap, and Invariants
- **Issue / Ownership**: `#3661` (`CM18-06`, `QA-02, QA-03, QA-05`); Primary `Owner A`, joint sign-off `Owner C..I`. Stage 1 standalone contract (`0 crates/**`, no new invariants). Stage 2 back-links: `01-system-architecture/system-quality-attributes.md`, `01-system-architecture/component-interactions.md`, `01-system-architecture/ATTENTION-COST-001.en.md`, `01-system-architecture/ATTENTION-COST-001.zh-CN.md`.
- **Non-Overlap & Calibration (`I-22`)**: Delegates eval corpora (`QA-01/04/06`) to `CM16-06 (#3495)` and ONNX/reranker latency to `SR23-03 (#3602)`; aligns Tier 1 quotas with `CM18-03 (#3658)` and 4-state GPU hysteresis (`S0_NORMAL -> S1_BATCH_THROTTLED -> S2_CPU_TIER1_ONLY -> S3_DETERMINISTIC_SAFE`) with `CM16-02 (#3491)`. Binds `I-07, I-13, I-19, I-20, I-22, I-23, I-24`; uncalibrated thresholds MUST carry `[TO_VALIDATE]`.
## 2. AttentionCostAndContextDistractionBudgetV1 (`I-07`, `I-19`, `I-22`)
1. **Budget Decoupling**: Context assembly MUST NOT use `model_declared_window_tokens` directly as memory injection ceiling; requires `effective_attention_budget_tokens [TO_VALIDATE]`, `effective_ratio_cap [TO_VALIDATE]`, `memory_injection_share_cap [TO_VALIDATE]`, `max_injected_items [TO_VALIDATE]`.
2. **Distraction Controls**: `position_layout_policy: EDGE_ANCHORED | CHRONOLOGICAL_BOUNDED`, `semantic_distractor_density` (`warn_threshold [TO_VALIDATE]`, `hard_cap_threshold [TO_VALIDATE]`), `marginal_utility_floor [TO_VALIDATE]`, `coherence_trap_guard: true`.
3. **Overflow Ladder**: Silent truncation of critical constraints forbidden; MUST execute: `1) DEDUP_AND_PRUNE_LOW_UTILITY -> 2) COMPRESS_EPISODIC_TO_SUMMARY (I-19 provenance) -> 3) EVICT_MIDDLE_BAND_NON_CRITICAL -> 4) HARD_REJECT_OR_EXPLICIT_TRUNCATION_MARKER (degraded=true, evicted_count)`.
## 3. ObservabilityOutageAuditFailureModeMatrixV1 (`I-13`, `I-20`)
1. **Classes**: **`AUDIT_FAIL_CLOSED`** (5 classes, silent loss forbidden): `FORGET_AND_FORGET_FENCE_MUTATION`, `AUTHZ_POLICY_AND_TENANT_ISOLATION_CHANGE`, `APPLIED_CONTEXT_COMMIT_AND_PROVENANCE_SEAL`, `MEMORY_CONFLICT_RESOLUTION_AND_MANUAL_OVERRIDE`, `PRIVILEGED_ADMIN_AND_EXPORT_ACTION`. **`TELEMETRY_FAIL_OPEN`** (4 classes, MUST NOT cascade read avalanche): `RECALL_AND_CONTEXT_READ_LATENCY_HISTOGRAMS`, `CACHE_HIT_RATIO_AND_THROUGHPUT_COUNTERS`, `DISTRIBUTED_DEBUG_TRACES_AND_VERBOSE_SPANS`, `BACKGROUND_COMPILER_PROGRESS_METRICS`.
2. **Local Audit-Journal State Machine**: `NORMAL -> LOCAL_WAL_BUFFERING -> BUFFER_HIGH_WATERMARK_ALERT -> AUDIT_FAIL_CLOSED_MUTATION_HALT`. Bounds: `max_buffer_bytes [TO_VALIDATE]`, `max_buffer_duration_sec [TO_VALIDATE]`, `0.0 < low_watermark_ratio [TO_VALIDATE] < high_watermark_ratio [TO_VALIDATE] < 1.0`, `byte_ratio = buffered_bytes / max_buffer_bytes`, `age_ratio = oldest_unflushed_age_sec / max_buffer_duration_sec`.
| Transition | Guard Condition | Mandatory Effect |
|---|---|---|
| `NORMAL -> LOCAL_WAL_BUFFERING` | Sink unavailable/timeout on `AUDIT_FAIL_CLOSED` | Append/flush to encrypted local audit journal; real-time alert (`AU-5(2)`). |
| `LOCAL_WAL_BUFFERING -> BUFFER_HIGH_WATERMARK_ALERT` | `byte_ratio >= high_watermark_ratio` OR `age_ratio >= high_watermark_ratio` | Emit `AU-5(1)` capacity & `AU-5(2)` alerts; continue local writes. |
| `BUFFER_HIGH_WATERMARK_ALERT -> AUDIT_FAIL_CLOSED_MUTATION_HALT` (or any state on flush I/O fail) | `buffered_bytes >= max_buffer_bytes` OR `oldest_unflushed_age_sec >= max_buffer_duration_sec` OR durable-flush failure | `AU-5(4)` partial shutdown: halt ONLY 5 `AUDIT_FAIL_CLOSED` mutation paths (`ERR_SYS_QA_AUDIT_WAL_OVERFLOW` / `ERR_SYS_QA_AUDIT_BACKEND_UNAVAILABLE_FAIL_CLOSED`); read-only Recall MAY continue (`observability_degraded=true`). |
| `AUDIT_FAIL_CLOSED_MUTATION_HALT -> BUFFER_HIGH_WATERMARK_ALERT` | Sink healthy AND replay verifies `buffered_bytes < max_buffer_bytes` AND `oldest_unflushed_age_sec < max_buffer_duration_sec` AND writable | Non-terminal recovery: lift mutation halt after verified drain below hard cap. |
| `BUFFER_HIGH_WATERMARK_ALERT -> LOCAL_WAL_BUFFERING` | `byte_ratio <= low_watermark_ratio` AND `age_ratio <= low_watermark_ratio` | Clear high-watermark alert (hysteresis). |
| `LOCAL_WAL_BUFFERING -> NORMAL` | Sink healthy AND `buffered_bytes == 0` | Resume direct sink commits; clear `observability_degraded`. |
3. **NIST SP 800-53 Rev. 5 `AU-5(1)/(2)/(4)` Mapping**:
| Control | Recipients | Timeframe | Triggers & Alternative Audit Capability Boundary |
|---|---|---|---|
| `AU-5(1)` Capacity | `Security/Governance On-Call`, `Platform SRE` | `au5_1_alert_timeframe_sec [TO_VALIDATE]` | `byte_ratio >= high_watermark_ratio [TO_VALIDATE]` OR `age_ratio >= high_watermark_ratio [TO_VALIDATE]`. |
| `AU-5(2)` Real-Time Alerts | `Security/Governance On-Call`, `Platform SRE` | `au5_2_realtime_alert_sec [TO_VALIDATE]` | (1) Sink outage/timeout, (2) high-watermark breach, (3) hard-cap overflow (`ERR_SYS_QA_AUDIT_WAL_OVERFLOW`), (4) durable-flush I/O failure (`ERR_SYS_QA_AUDIT_BACKEND_UNAVAILABLE_FAIL_CLOSED`). |
| `AU-5(4)` Action on Failure | `Security/Governance On-Call`, `Platform SRE` | Immediate (`0` silent drops) | Partial shutdown (`AUDIT_FAIL_CLOSED_MUTATION_HALT`; read-only Recall with `observability_degraded=true`). Alternative capability: active encrypted local journal strictly below hard cap (`LOCAL_WAL_BUFFERING`/`BUFFER_HIGH_WATERMARK_ALERT`); overflow or flush failure loses alternative capability and MUST halt fail-closed. |
## 4. HardwareProfiledSloRtoRpoEnvelopeV1 (`I-22`, `QA-02`, `QA-03`, `QA-05`)
- **Profiles**: `TIER_LOCAL_CPU_ONLY`, `TIER_LOCAL_GPU_12_16GB` (`HW-LOCAL-12G/16G`, `CM18-03`, `CM16-02 (#3491)`, `foreground_reserved_vram_gib [TO_VALIDATE]`, `background_compiler_vram_cap_gib [TO_VALIDATE]`, `FOREGROUND_STRICT_PRIORITY_YIELD`, process OOM isolation), `TIER_SERVER_DEDICATED`. Each declares `p50/p95/p99 [TO_VALIDATE]`, `RTO/RPO/MTD [TO_VALIDATE]`, `audit_availability_slo [TO_VALIDATE]`.
- **Claim Discipline**: `require_profile_id_for_any_slo_claim: true`, `forbid_unmeasured_numeric_assertion: true` (no numeric claim omits `[TO_VALIDATE]` without a `system-quality-attributes.md` §4.1 benchmark report).
## 5. Normative Fail-Closed Error Codes (`ERR_SYS_QA_*`)
- `ERR_SYS_QA_ATTENTION_BUDGET_EXCEEDED`: Exceeds `effective_attention_budget_tokens` after 4-step ladder.
- `ERR_SYS_QA_DISTRACTION_PENALTY_DEGRADED`: `semantic_distractor_density` or `coherence_trap_guard` triggered degradation.
- `ERR_SYS_QA_AUDIT_BACKEND_UNAVAILABLE_FAIL_CLOSED`: Sink unavailable and local journal cannot accept `AUDIT_FAIL_CLOSED` record.
- `ERR_SYS_QA_AUDIT_WAL_OVERFLOW`: Local journal reached `max_buffer_bytes`/`max_buffer_duration_sec` -> `AUDIT_FAIL_CLOSED_MUTATION_HALT`.
- `ERR_SYS_QA_SLO_PROFILE_UNDECLARED`: SLO/RTO/RPO/MTD or latency omitted `profile_id`.
- `ERR_SYS_QA_VRAM_QUOTA_PREEMPTED`: Background Owner E compilation yielded/preempted under `FOREGROUND_STRICT_PRIORITY_YIELD` or VRAM cap.
## 6. Falsifiable Verification Gates (`GATE-CM18-06-01..06`)
- `GATE-CM18-06-01`: Explicit delegation to `CM16-06 (#3495)` and `SR23-03 (#3602)`, zero overlap, `0 crates/**`.
- `GATE-CM18-06-02`: Fails (`I-22`) if any uncalibrated latency/budget/RTO/RPO/MTD/SLO/alert/VRAM omits `[TO_VALIDATE]`.
- `GATE-CM18-06-03`: 5 `AUDIT_FAIL_CLOSED` + 4 `TELEMETRY_FAIL_OPEN` bindings, 4-state journal transitions/hysteresis, complete `AU-5(1)/(2)/(4)` mapping (`I-13`/`I-20`).
- `GATE-CM18-06-04`: Effective budget decoupled from `model_declared_window_tokens`, `EDGE_ANCHORED`/`CHRONOLOGICAL_BOUNDED`, `coherence_trap_guard: true`, 4-step overflow ladder, no silent truncation (`I-07`/`I-19`).
- `GATE-CM18-06-05`: Stage 2 back-link coverage of all 4 targets, valid Owners A–I, zero undeclared invariants.
- `GATE-CM18-06-06`: 100% alignment across canonical, `docs/en/`, `docs/zh-CN/` (`I-23`/`I-24`).
## 7. Primary External Standard References
- [Liu et al. (TACL 2024) — Lost in the Middle](https://aclanthology.org/2024.tacl-1.9/) | [Hsieh et al. (COLM 2024) — RULER](https://arxiv.org/abs/2404.06654) | [Modarressi et al. (ICML 2025) — NoLiMa](https://arxiv.org/abs/2502.05167) | [Chroma (2025) — Context Rot](https://www.trychroma.com/research/context-rot) | [NIST SP 800-53 Rev. 5 (AU-5)](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) | [Google SRE Book — SLOs](https://sre.google/sre-book/service-level-objectives/) | [NIST SP 800-34 Rev. 1](https://csrc.nist.gov/pubs/sp/800/34/r1/upd1/final)
