---
document_metadata:
  domain: memory-compiler
  role: design-specification
  steward: "Architecture Governance (Issue #3199 pure-architecture companion contract; affected domain Owners retain implementation responsibility)"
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
        - "AID-2027-277; Issue #3199 pure-architecture companion contract; no Owner approval asserted"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "Pure-architecture companion contract for Issue #3199; implementation and runtime test conformance are tracked separately."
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
    canonical_scope: "Pure-architecture companion contract for Issue #3199 covering §7 deterministic-first routing, frozen GPU degradation states, CanonicalSourceSpan, and plan-to-outcome non-promotion"
    canonical_scope_id: "memory-compiler/canonical-source-span-routing-and-no-plan-promotion-contract"
    canonical_scope_keywords:
      - memory-compiler
      - routing
      - canonical-source-span
      - plan-no-promote
      - gpu-degradation
      - qa-05
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "04-memory-compiler/canonical-source-span-routing-and-no-plan-promotion-contract.md"
---

- Source: [Normative source specification](../../../04-memory-compiler/canonical-source-span-routing-and-no-plan-promotion-contract.md)
- Source revision: d058a820cc568dd4b54808659b0a2eda662094e2

# Memory Compiler §7 Routing, CanonicalSourceSpan, and Plan-to-Outcome Non-Promotion Contract

This companion specification closes the pure-architecture contract requirements tracked under Issue `#3199` (`COG-20261209-03`, Parent Umbrella `#1865`) for Layer-04 (`04-memory-compiler`). It preserves the 24 frozen architectural invariants (`I-01` through `I-24`; no `I-25` is introduced) and anchors directly to [Extraction and Normalization](../../../04-memory-compiler/extraction-and-normalization.md) (§6.2, §6.4, §7, §16.1) and [System Quality Attributes](../../../01-system-architecture/system-quality-attributes.md) (§8, §12).

## 1. Scope and Invariant Traceability

- **Linked invariants:** `I-01`, `I-03`, `I-05`, `I-15`, `I-20`, `I-22`, `I-23`, `I-24` (within the 24-invariant baseline `I-01`..`I-24`).
- **Quality constraint:** `QA-05` (`QA-05a`, `QA-05b`, `QA-05c`).
- **Contract boundary:** Pure-architecture normative companion contract (`CONTRACT_FROZEN / IMPLEMENTATION_PENDING`). Executable Rust code (`crates/**`) and CI test harness wiring remain out of scope for this specification milestone.

## 2. §7 Deterministic-First Extraction Routing and Ordered Tiers

All extraction candidates **MUST** follow the deterministic-first, Stage `I`-convergent routing invariant:

1. **Tier 0 — Deterministic rules (always-on CPU):** Structured envelope parsing, grammar/schema extraction, modality/trust classification, and deterministic validation. A `sufficient` Tier 0 candidate **MUST** route directly to **Stage `I` deterministic validation** without invoking model inference.
2. **Gate `G1` — Degradation-state admission for Tier 1:** An `insufficient` or `ambiguous` Tier 0 candidate evaluates `G1`:
   - Under `S3_DETERMINISTIC_SAFE`, **both Tier 1 and Tier 2 MUST be bypassed** (zero model inference), emitting Partial IR (`H`) with explicit `unresolved_fields` directly into Stage `I`.
   - Under `S0_NORMAL`, `S1_BATCH_THROTTLED`, or `S2_CPU_TIER1_ONLY`, the candidate enters **Tier 1 (Local CPU encoder, `<= 205M` parameters)**. If Tier 1 resolves coverage/ambiguity, it routes directly to Stage `I` and **skips Tier 2**.
3. **Gate `G2` — GPU degradation admission for Tier 2:** Only when Tier 1 remains `insufficient` or `ambiguous` AND GPU degradation state permits Tier 2 (`S0_NORMAL` or priority-gated `S1_BATCH_THROTTLED`; `S2_CPU_TIER1_ONLY` prohibits Tier 2 and routes to `H`) may the candidate escalate to **Tier 2 (Batched GPU constrained decoding)** off the durable ingestion acceptance critical path.
4. **Universal Stage `I` convergence:** Every Tier 0, Tier 1, Tier 2, and Partial IR (`H`) output **MUST** converge on Stage `I` deterministic schema, span, scope, and no-promotion validation. **No path may bypass Stage `I`.**

## 3. Four Frozen Local-GPU Degradation States and QA-05a/b/c Profiles

### 3.1 Frozen Degradation State Machine

State names are frozen without wildcards; transitions **MUST** apply cooldown hysteresis and emit structured telemetry:

| State | Admission & Safe Fallback Behavior | Key Hysteresis & Telemetry |
| --- | --- | --- |
| `S0_NORMAL` | Full ordered path `Tier 0 -> Tier 1 -> Tier 2` within profile budgets. | Escalates to `S1_BATCH_THROTTLED` at VRAM `>= 80%` ceiling or Tier 2 queue age `>= 70%` budget; recovers from `S1` when VRAM `< 75%` and queue age `< 50%` over cooldown. |
| `S1_BATCH_THROTTLED` | Caps Tier 2 micro-batch to `1`; admits only explicit user memory requests and verified outcome/critical events; defers low-value telemetry to Tier 0/1. | Escalates to `S2_CPU_TIER1_ONLY` at VRAM `>= 90%`, OOM retry, or queue age `>= 100%` budget; emits `throttled_batch_cap` and `deferred_low_priority_count`. |
| `S2_CPU_TIER1_ONLY` | Suspends Tier 2 completely; runs `Tier 0 -> Tier 1 (CPU <= 205M)` only; emits validated Partial IR (`H`) with explicit `unresolved_fields`. | Recovers to `S1_BATCH_THROTTLED` after GPU health probe passes, VRAM `< 75%`, and cooldown elapses; escalates to `S3_DETERMINISTIC_SAFE` on CPU/RAM breach or Tier 1 fault threshold. |
| `S3_DETERMINISTIC_SAFE` | Tier 0 deterministic pipeline and Stage `I` validation only; zero model inference and zero fabricated completions; durable ingestion acceptance unaffected. | Steps down strictly to `S2_CPU_TIER1_ONLY` after headroom and circuit-breaker cooldown pass (never jumps directly to `S0_NORMAL`). |

### 3.2 Hardware Profiles Mapped to QA-05a/b/c

| Hardware Profile | QA-05 Sub-Budget | Compiler Resource Ceiling | Degradation Expectation |
| --- | --- | --- | --- |
| `HW-LOCAL-12G` | `QA-05a` | Compiler VRAM `<= 6.0 GiB`, Tier 2 max batch `<= 2`, Tier 1 CPU `<= 1.0 GiB` RAM | Steady `S0_NORMAL` / `S1_BATCH_THROTTLED`; proactive step to `S2_CPU_TIER1_ONLY` under burst or foreground GPU contention. |
| `HW-LOCAL-16G` | `QA-05b` | Compiler VRAM `<= 10.0 GiB`, Tier 2 max batch `<= 4`, Tier 1 CPU `<= 1.5 GiB` RAM | Sustains `S0_NORMAL` across standard and burst batches; steps to `S1_BATCH_THROTTLED` under heavy backlog and `S2_CPU_TIER1_ONLY` / `S3_DETERMINISTIC_SAFE` on hard pressure. |
| `HW-LOCAL-UMA-24G` | `QA-05c` | Combined CPU+GPU working set `<= 8.0 GiB` (GPU/UMA `<= 6.0 GiB`, Tier 1 CPU `<= 1.0 GiB`), Tier 2 max batch `<= 2` | `S1_BATCH_THROTTLED` and `S2_CPU_TIER1_ONLY` **MUST** monitor combined host+GPU memory pressure to prevent UMA swap thrashing, escalating directly to `S3_DETERMINISTIC_SAFE` on swap/pressure breach. |

## 4. §6.4 CanonicalSourceSpan and Closed Four-Variant SourceLocator

1. **Canonicalization & deterministic `span_digest`:** `CanonicalSourceSpan` canonicalizes using **RFC 8785 (JCS)** over UTF-8 with `"schema_version":"canonical_source_span/v1"`, lowercase 64-hex SHA-256 digests, IEEE-754 safe-integer bounds `0 <= v <= 2^53 - 1` (`9007199254740991`), and omit-absent-optional-fields encoding. `span_digest` is deterministically derived over `{schema_version, root_source_digest, derived_artifact_refs, forget_cascade_key, locator}` (excluding `span_id`).
2. **Root & derivative binding:** `root_source_digest` (64 lowercase hex SHA-256) **MUST** match the immutable ingress Event/ContentRef digest; every `derived_artifact_refs[i]` **MUST** carry a valid SHA-256 `artifact_digest` chaining `parent_digest` back to `root_source_digest`.
3. **Forget linkage:** Each derivative inherits non-empty `forget_cascade_key` as an opaque Compiler-layer lineage handle (`CANDIDATE` pending D/I Forget Fence authority; presence alone does not substitute for D Dependency Registration or `ForgetFenceCursor`).
4. **Closed 4-variant `SourceLocator`:**
   - `Text`: `byte_start < byte_end <= source_byte_len` on valid UTF-8 scalar boundaries; optional `(char_start, char_end)` and `(line_start, line_end)` enforce strict both-or-neither presence.
   - `Image`: finite `width_px > 0`, `height_px > 0`, `w > 0`, `h > 0` within `pixel` (`x + w <= width_px`, `y + h <= height_px`) or `normalized_0_1` (`x + w <= 1.0`, `y + h <= 1.0`).
   - `Media`: `start_ms < end_ms <= duration_ms`, non-empty `track_id`, optional `(frame_start, frame_end)` with both-or-neither presence and `frame_start < frame_end`.
   - `Stream`: non-empty `stream_id` and `partition_key`, inclusive `seq_start <= seq_end`, optional `(event_time_start_utc, event_time_end_utc)` with both-or-neither presence, and valid SHA-256 `chunk_digest`.
5. **Fail-closed Stage `I` error codes:** Unresolvable root, digest mismatch, broken derivative chain, missing `forget_cascade_key`, unknown variant, or invalid/out-of-bounds locator **MUST** fail closed with `SPAN_SOURCE_UNRESOLVABLE`, `SPAN_DIGEST_MISMATCH`, `SPAN_DERIVATIVE_CHAIN_BROKEN`, `SPAN_FORGET_KEY_MISSING`, `SPAN_LOCATOR_INVALID`, or `SPAN_LOCATOR_OUT_OF_BOUNDS`.

## 5. §6.2 CandidateProposition Fields and Plan-to-Outcome Non-Promotion

Every `CandidateProposition` carries five normative modality/evidence fields: `memory_class_hint`, `discourse_owner`, `factuality_tag`, `execution_evidence_ref`, and `meta_event_wrapper`.

A prospective proposition (plan, intent, prediction, pending/attempted action, hypothetical, or wrapped speech act) **MUST NEVER** be promoted to `actual_outcome` unless **all six predicates** hold deterministically in Stage `I`; failure on any predicate **MUST** fail closed with **`PLAN_TO_OUTCOME_PROMOTION_REJECTED`**:

1. `execution_evidence_ref` is present, non-`null`, and resolves to a trusted outcome-classified record.
2. The referenced execution record matches the candidate's target action and target object.
3. The referenced execution record matches the candidate's trusted `Scope` and `environment_scope`.
4. The referenced execution record matches the candidate's authorized actor/principal binding.
5. Causal temporal order is verified (execution occurs after the plan anchor timestamp, or carries a verifiable `causal_plan_binding_id`).
6. The execution record terminal status is explicitly `succeeded`.

Untrusted model self-classification directly as `actual_outcome` (regardless of model confidence) without satisfying all six predicates **MUST** be rejected with `PLAN_TO_OUTCOME_PROMOTION_REJECTED`.

## 6. Falsifiable Acceptance Gates (`CONTRACT_FROZEN / IMPLEMENTATION_PENDING`)

- **`GATE-COMP-01` (`AF-04-PLAN-NO-PROMOTE`):** Proves plans, intentions, predictions, attempts, wrapped speech acts, mismatched/pre-plan/non-`succeeded` receipts, and adversarial high-confidence model self-classifications never promote to `actual_outcome` (`I-01, I-03, I-20, I-22`).
- **`GATE-COMP-02` (`QA-05a/b/c`):** Proves §7 deterministic-first routing, zero Stage `I` bypass, ordered `Tier 0 -> Tier 1 (CPU <= 205M) -> Tier 2 (batched GPU)` escalation, all four frozen degradation states (`S0_NORMAL`, `S1_BATCH_THROTTLED`, `S2_CPU_TIER1_ONLY`, `S3_DETERMINISTIC_SAFE`), and `HW-LOCAL-12G` / `HW-LOCAL-16G` / `HW-LOCAL-UMA-24G` ceilings (`I-15, I-23, I-24, QA-05`).
- **`GATE-COMP-03` (`CanonicalSourceSpan` integrity):** Proves round-trip across `{Text, Image, Media, Stream}`, RFC 8785 JCS `span_digest` determinism, SHA-256 root/derivative chain binding, `forget_cascade_key` presence, and fail-closed rejection on digest mismatch or invalid/out-of-bounds locators (`I-05, I-15, I-22`).
