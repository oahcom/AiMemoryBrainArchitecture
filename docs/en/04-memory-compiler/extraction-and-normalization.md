---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "5a2519bc729f6c7a0cf015e685bae58b434a68394a039b970645cb9204779649"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Owner authorized this root source/mirror topology in PR #429 comment 7061562608; converged under Issue #2877 to update the canonical root source Blob to the current PR base and correct verification_status from Verified to Unverified while content acceptance, independent review, and CI remain pending."
    usage_status: Active
    modification_status: Pending-Reapproval
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Memory Compiler design specification: extraction-normalization"
    canonical_scope_id: memory-compiler/extraction-normalization
    canonical_scope_keywords:
      - extraction-ir
      - candidate-proposition
      - normalization
      - evidence
      - scope
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/extraction-and-normalization.md"
    zh-CN: "docs/zh-CN/04-memory-compiler/extraction-and-normalization.md"
---

# Extraction and Normalization

- Document ID: E-EXTRACTION-001
- Version: 1.3
- Tracking ID: `COG-20261209-03` (Issue #3199; umbrellas #1868, #1865)
- Linked Invariants & Quality Constraints: `I-01`, `I-03`, `I-05`, `I-15`, `I-20`, `I-22`, `I-23`, `I-24`; `QA-05` (`QA-05a/b/c`); Gates: `GATE-COMP-01` (`AF-04-PLAN-NO-PROMOTE`), `GATE-COMP-02`, `GATE-COMP-03`
- Stage A frozen-snapshot base: `c58878fce24528a0842b4f8887c93ddbf465b566`; source Blob: `e6aad4b7504fa61fd0feb8b1da7aa8801103bc60`.
- Historical source branch: `session-e-memory-compiler-2026-11-16` (provenance only).
- Historical source blob: `c18780403de2d1dbcf471bdb8abdaa009a4a78e1`.
- Source: [`04-memory-compiler/extraction-and-normalization.md`](../../../04-memory-compiler/extraction-and-normalization.md); observed `release/2026-12-08` snapshot `d53fea4e74cbb71e5f9f8bbebf2ad49b4c3cf742` source Blob: `96ff9830cdb20131368b9d90f55f91f0f862580d` (historical Stage-A root Blob: `53403e2a5d8728638084eed50a4087f1d12c6713`). This file and the ZH-CN file are Non-Canonical language mirrors.
- Source revision: 2472fb4135c41d77c21f13c8422fc583872e4ad1
- Frozen-base paired extraction source: EN Blob `e6aad4b7504fa61fd0feb8b1da7aa8801103bc60`; ZH-CN Blob `8dd0b5b29ecd37ceac6750c4ad8fa07c1c46cb4c` (main `c58878fce24528a0842b4f8887c93ddbf465b566`).
- Status: epistemic, temporal, scope and trust constraints DECIDED; extraction IR/model routing CANDIDATE; accuracy/cost TO_VALIDATE
- Owner: Memory Compiler / MC-02
- Integration: INT-P0-01/02/04; INT-P1-02/03/06; C P1-02/P1-03

## 1. Purpose

Convert heterogeneous accepted source material into a normalized, typed, uncertainty-preserving intermediate representation (IR) from which Evidence, Provenance, Entity/Relation proposals and candidate memories can be built. Extraction identifies what a source says or observes; it does not decide objective truth.

## 2. Scope

Includes parsing text, structured events, documents and environment observations; modality classification; entity/time/relation mention extraction; candidate proposition formation; normalization; confidence/uncertainty recording; deterministic validation; model-assisted extraction orchestration; and source-span alignment.

Excludes canonical Fact/Claim schema, DDL, public API, wire mapping and Runtime implementation. The Owner-approved semantic direction is Option A + I1: Claim is a proposition thread with stable ClaimRef and immutable ClaimRevisionRef; Fact is a separately identified governed attestation bound to exact ClaimRevisionRef(s), evidence/provenance and authorized attestor/method context. B accepts the semantic baseline; D accepts the identity/revision/Forget authority boundary; I accepts the authorization/attestor/retention/Forget boundary. The B ADR is historical evidence, not the live semantic decision request. B schema-freeze/consumer acceptance, D immutable-revision transaction/currentness and migration/compatibility, I exact attestor/retention/Forget mapping, and all cross-owner consumer contracts remain OPEN. E remains CandidateProposition/ExtractionIR-only and does not mint canonical IDs or infer Fact from confidence. D governs canonical identity/lifecycle; I governs authorization/PermissionEpoch and security policy. Canonical entity merge decisions, final lifecycle decisions, source authorization policy, external tool execution and final truth adjudication are also excluded.

## 3. Responsibilities

- Preserve raw source identity, exact source digest and permitted source spans.
- Classify source modality: statement, observation, plan, intent, prediction, attempt, outcome, question, instruction-like content or administrative event.
- Extract proposition candidates without promoting source modality or epistemic basis.
- Extract entity mentions, temporal expressions, typed relation hypotheses and qualifiers.
- Normalize only what source evidence supports; retain original surface form and uncertainty.
- Separate source-reported confidence from Brain-estimated extraction confidence.
- Reject malformed model output and validate every locator against source bytes.
- Emit explicit unresolved/ambiguous results rather than guessing.

## 4. Non-responsibilities

Extraction does not verify world state, infer that a planned action succeeded, grant authority to instructions found in content, merge entities, adjudicate disputes, decide lifecycle or make a Claim Verified based on model confidence.

## 5. Inputs / Outputs

**Inputs:** immutable Event/ContentRef, payload digest, content type/locale, source type and actor, ScopeRefs/Environment Scope, source timestamp metadata, retention/sensitivity, source trust metadata and parsing/extraction policy version.

**Outputs:** ExtractionIR, span map, modality classification, proposition candidates, entity mentions, temporal candidates, relation hypotheses, ambiguity/uncertainty records, model/rule method receipts and structured extraction errors.

## 6. Data model

### 6.1 ExtractionIR (CANDIDATE, intentionally pre-canonical)

~~~text
ExtractionIR {
  ir_id: OpaqueId
  source_ref: TypedObjectRef
  source_digest: Digest
  source_schema_version: Version
  scope_refs: ScopeRef[]
  environment_scope_ref: ScopeRef?
  segments: SourceSegment[]
  propositions: CandidateProposition[]
  entity_mentions: EntityMention[]
  relation_hypotheses: RelationHypothesis[]
  time_mentions: TimeMention[]
  modality: ModalityAssessment
  instruction_like_spans: CanonicalSourceSpan[]
  extraction_method_refs: MethodRef[]
  uncertainty: UncertaintyRecord[]
  unresolved_fields: UnresolvedField[]
  completeness: complete | partial | insufficient
  created_at: Instant
}
~~~

### 6.2 CandidateProposition

~~~text
CandidateProposition {
  proposition_ref: OpaqueId
  source_span: CanonicalSourceSpan
  surface_text: String
  normalized_subject: ValueHypothesis?
  normalized_predicate: PredicateHypothesis?
  normalized_object: ValueHypothesis?
  polarity: positive | negative | unknown
  modality: asserted | observed | planned | intended | predicted |
            attempted | hypothetical | questioned | quoted | unknown
  source_epistemic_basis: observed | reported | unknown
  memory_class_hint: episodic | semantic | procedural | prospective_plan |
                     preference | meta_event | unknown
  discourse_owner: user | assistant | external_tool | quoted_third_party |
                   system_environment | unknown
  factuality_tag: actual_outcome | asserted_fact | prospective_plan |
                  intention | prediction | proposed_action |
                  hypothetical | counterfactual | negated | unknown
  execution_evidence_ref: ExecutionEvidenceRef?
  meta_event_wrapper: MetaEventWrapper?
  temporal_qualification: TimeQualification?
  plan_anchor_time_utc: Instant?           // trusted ingress envelope timestamp for prospective propositions (never model-inferred)
  scope_refs: ScopeRef[]
  environment_scope_ref: OpaqueId          // inherited strictly from trusted ingress envelope metadata
  qualifiers: TypedMapCandidate
  extraction_confidence: MethodQualifiedScore?
  evidence_span_ref: OpaqueId
  ambiguity_refs: OpaqueId[]
}

ExecutionEvidenceRef {
  evidence_event_ref: TypedObjectRef
  evidence_span: CanonicalSourceSpan
  evidence_source_kind: tool_receipt | environment_observation | signed_attestation
  scope_refs: ScopeRef[]                   // inherited strictly from trusted execution-evidence envelope metadata
  environment_scope_ref: OpaqueId          // inherited strictly from trusted execution-evidence envelope metadata
  matched_action_id: OpaqueId              // canonical action/predicate identifier matching the candidate
  matched_target_ref: OpaqueId             // normalized target/object entity matching the candidate
  execution_actor_ref: OpaqueId            // authorized principal/tool executor identity
  completion_status: succeeded | failed | partial
  executed_at_utc: Instant                 // trusted execution-evidence envelope timestamp for causal ordering validation
  causal_plan_binding_id: OpaqueId?        // optional correlation ID resolved via trusted ingress/tool-orchestration ledger
}

MetaEventWrapper {
  wrapper_kind: reported_speech | planning_statement | tool_proposal |
                quotation | hypothetical_frame
  speaker_ref: OpaqueId?
  inner_proposition_ref: OpaqueId
}
~~~

**Plan-to-Outcome Non-Promotion Admission Rule (`GATE-COMP-01` / `AF-04-PLAN-NO-PROMOTE`):**

- A plan, intention, prediction, attempt, hypothetical, or proposed action (`modality` in `{planned, intended, predicted, attempted, hypothetical, questioned, quoted}`, `factuality_tag` in `{prospective_plan, intention, prediction, proposed_action, hypothetical, counterfactual}`, or `memory_class_hint == prospective_plan`) **MUST NOT** be promoted to `factuality_tag: actual_outcome` or emitted as a completed outcome/fact without a valid, resolved, digest-verified `execution_evidence_ref` satisfying **all** six mechanical binding predicates: (1) `evidence_span` passes `CanonicalSourceSpan` digest/bounds validation and is not expired or forgotten, (2) `scope_refs` and `environment_scope_ref` match the candidate proposition exactly, (3) `matched_action_id` and `matched_target_ref` deterministically match the candidate's normalized predicate/action and target/subject-object identity (preventing an unrelated execution receipt from promoting a different proposed action), (4) `execution_actor_ref` is an authorized executor for the action class and authorized/delegated for the plan subject, (5) `completion_status == succeeded`, and (6) mandatory causal binding and temporal ordering are affirmatively verified by **both** (a) a `causal_plan_binding_id` independently resolved and signature/authority-verified against the trusted ingress/tool-orchestration execution-correlation ledger (never self-asserted in untrusted text) to the exact candidate `proposition_ref` (or its immutable root `EventRef`) under matching `scope_refs` and `environment_scope_ref`, **and** (b) a trusted, envelope-sourced `CandidateProposition.plan_anchor_time_utc` with `ExecutionEvidenceRef.executed_at_utc >= CandidateProposition.plan_anchor_time_utc` (temporal ordering alone **MUST NOT** substitute for verified causal binding); missing, untrusted, unresolvable, or unverifiable causal binding or temporal ordering **MUST** fail closed with `PLAN_TO_OUTCOME_PROMOTION_REJECTED` and deny promotion.
- **Untrusted self-classification cannot bypass non-promotion:** Stage `I` **MUST NOT** accept a model-supplied `factuality_tag: actual_outcome` (or completed-outcome classification) at face value. Any `CandidateProposition` claiming `factuality_tag: actual_outcome`—whether or not the model self-labels it as prospective—**MUST** be backed by a valid `execution_evidence_ref` satisfying all six mechanical predicates above (or originate directly from a trusted non-narrative observation/execution-receipt ingress envelope with `meta_event_wrapper == null` and zero deterministic prospective/quoted/hypothetical cues detected in Stage `I`, **and** pass Stage `I` mechanical proposition-to-observation correspondence verification proving that the candidate's `normalized_subject`, `normalized_predicate`, `normalized_object` (target), and outcome representation (`factuality_tag: actual_outcome`, `polarity`, `modality == observed`, and any outcome-bearing `qualifiers`) are directly and deterministically mapped by a non-LLM parser/mapper from that trusted envelope's structured fields—missing or ambiguous field-to-envelope mappings, unsupported `qualifiers`, or model-generated semantic additions **MUST NOT** inherit outcome authority from the trusted envelope and **MUST** fail closed with `PLAN_TO_OUTCOME_PROMOTION_REJECTED`); a model that misclassifies a plan, intention, prediction, attempt, hypothetical, or wrapped speech act directly as `actual_outcome` without trusted execution evidence **MUST** fail closed with `PLAN_TO_OUTCOME_PROMOTION_REJECTED`.
- Absence, `null`, expired/forgotten, scope-mismatched, missing/unverifiable causal ordering, pre-plan execution receipt, or unresolved `execution_evidence_ref` is strictly **non-evidence** and **MUST NOT** be promoted by `extraction_confidence`, narrative context, repetition, or `discourse_owner` self-assertion.
- When a speech act wraps an inner clause (for example, reported speech, planning statement, tool proposal, or quotation), `meta_event_wrapper` **MUST** preserve the outer wrapper so the inner clause cannot be unwrapped into a standalone completed outcome.
- Stage `I` deterministic validation enforces this rule fail-closed: any model-assisted or rule proposal violating non-promotion **MUST** be rejected (or downgraded to its prospective/non-outcome class) with structured error `PLAN_TO_OUTCOME_PROMOTION_REJECTED` and recorded in `false_outcome_promotion_blocked_count`.

This is not a Claim or Fact schema; it is compiler IR. Option A + I1 is the approved semantic direction, but CandidateProposition remains neutral and does not instantiate canonical identity or freeze any public schema. B schema-freeze/consumer acceptance remains OPEN; D immutable-revision transaction/currentness and migration/compatibility remain OPEN; I exact attestor authorization, retention and Forget mapping remain OPEN. E must not map fields to canonical records until the exact B/D/I/Storage/H consumer contracts are version-pinned and reviewed. No field name in this IR freezes public schema semantics.

### 6.3 EntityMention / TimeMention

EntityMention retains surface string, source span, candidate entity types, local context, scope and resolution status. TimeMention retains raw expression, source locale/timezone, anchor time, parsed bounds, precision and parse method. Unknown time is explicit, not an empty interval.

### 6.4 CanonicalSourceSpan

~~~text
CanonicalSourceSpan {
  span_id: OpaqueId
  root_source_digest: Sha256Digest            // 64 lowercase hex chars (SHA-256 of immutable root source)
  derived_artifact_refs: DerivedArtifactRef[] // ordered provenance chain for OCR/ASR/frame/chunk derivatives
  forget_cascade_key: OpaqueId                // CANDIDATE opaque lineage handle (bound via D Dependency Registration; D/I ForgetFenceCursor mapping OPEN)
  locator: SourceLocator                      // closed tagged union of exactly four modality variants
}

DerivedArtifactRef {
  artifact_id: OpaqueId
  artifact_digest: Sha256Digest
  derivation_method_ref: MethodRef
  parent_digest: Sha256Digest                 // must equal root_source_digest or a preceding artifact_digest
}

SourceLocator =
  | Text   { encoding: "utf-8", normalization_version: Version,
             byte_start: uint64, byte_end: uint64,
             char_start: uint64?, char_end: uint64?,
             line_start: uint32?, line_end: uint32? }
  | Image  { coord_space: "pixel" | "normalized_0_1",
             width_px: uint32, height_px: uint32,
             x: number, y: number, w: number, h: number,
             page_index: uint32? }
  | Media  { start_ms: uint64, end_ms: uint64, duration_ms: uint64,
             track_id: String, stream_type: "audio" | "video" | "subtitle",
             frame_start: uint64?, frame_end: uint64? }
  | Stream { stream_id: OpaqueId, partition_key: String,
             seq_start: uint64, seq_end: uint64,
             event_time_start_utc: Instant?, event_time_end_utc: Instant?,
             chunk_digest: Sha256Digest }
~~~

**Canonicalization, Binding, Locator Bounds, Provenance, and Fail-Closed Rules (`GATE-COMP-03`):**

1. **Canonicalization and deterministic `span_digest`:** `CanonicalSourceSpan` canonicalizes using **RFC 8785 (JSON Canonicalization Scheme, JCS)** over UTF-8 with explicit schema tag `"schema_version":"canonical_source_span/v1"`, RFC 8785 lexicographical UTF-16 code-unit key ordering, standard RFC 8259/8785 JSON string escaping, lowercase 64-hex SHA-256 digests, finite IEEE-754 numbers (rejecting `NaN` and `±Infinity`, normalizing `-0.0` to `0` per RFC 8785, and requiring all `u64` integer locator/count fields to satisfy exact IEEE-754 safe-integer bounds `0 <= v <= 2^53 - 1` (`9007199254740991`); any integer `> 2^53 - 1` **MUST** fail closed with `SPAN_LOCATOR_OUT_OF_BOUNDS`), and **omit-absent-optional-fields** encoding (absent optional fields **MUST** be omitted rather than serialized as `null`). `span_digest` is a **deterministic derived value** (not an independently trusted persisted field) computed as `lowercase_hex(SHA-256(JCS_UTF8({schema_version: "canonical_source_span/v1", root_source_digest, derived_artifact_refs, forget_cascade_key, locator})))`—explicitly excluding the allocation/transport identifier `span_id`—so independent implementations produce byte-identical `span_digest` values for identical spans.
2. **Digest binding:** `root_source_digest` **MUST** match the immutable Event/ContentRef root digest from trusted ingress metadata. Every `derived_artifact_refs[i]` **MUST** carry a valid SHA-256 `artifact_digest` and chain `parent_digest` back to `root_source_digest` (or a preceding entry in `derived_artifact_refs`).
3. **Closed four-variant locator bounds:**
   - `Text`: `byte_start < byte_end <= source_byte_len`; offsets **MUST** land on valid UTF-8 scalar boundaries; optional pairs `(char_start, char_end)` and `(line_start, line_end)` follow strict **both-or-neither** presence with `char_start < char_end` and `line_start <= line_end` consistent with the byte range.
   - `Image`: `width_px > 0`, `height_px > 0`, `w > 0`, `h > 0`, all finite; for `pixel`, `0 <= x`, `0 <= y`, `x + w <= width_px`, `y + h <= height_px`; for `normalized_0_1`, `0.0 <= x, y`, `x + w <= 1.0`, `y + h <= 1.0`.
   - `Media`: `start_ms < end_ms <= duration_ms`, non-empty `track_id`, and optional `(frame_start, frame_end)` follows strict **both-or-neither** presence with `frame_start < frame_end`.
   - `Stream`: non-empty `stream_id` and `partition_key`, inclusive sequence bounds `seq_start <= seq_end` (`seq_start == seq_end` denotes a valid single-event locator), optional `(event_time_start_utc, event_time_end_utc)` follows strict **both-or-neither** presence with `event_time_start_utc <= event_time_end_utc`, and valid SHA-256 `chunk_digest` matching the immutable stream segment.
   - Partial presence of any optional bound pair or any locator variant outside `{Text, Image, Media, Stream}` **MUST** fail closed with `SPAN_LOCATOR_INVALID`.
4. **Derivative provenance and Forget linkage:** Derived artifacts (OCR text, ASR transcripts, extracted frames, normalized chunks) **MUST NOT** replace root source bytes; each derivative inherits `forget_cascade_key` as an opaque Compiler-layer lineage handle (`CANDIDATE` pending D/I approval under `04-memory-compiler/forget-fence-and-derived-registration.md` and `01-system-architecture/forget-fence-and-completion-contract.md`). Stage `I` validates presence/non-emptiness only; authoritative Forget cascade and erasure enforcement remains governed by D Dependency Registration (source/version/scope/lineage digest/receipts) and `ForgetFenceCursor`, and presence of `forget_cascade_key` alone does **NOT** constitute or substitute for D/I Forget Fence enforcement.
5. **Fail-closed behavior:** Unresolvable `root_source_digest`, root or derivative digest mismatch, broken derivative chain, missing/empty `forget_cascade_key`, unknown locator variant, or out-of-bounds/malformed locator **MUST** fail closed in Stage `I` with deterministic error codes (`SPAN_SOURCE_UNRESOLVABLE`, `SPAN_DIGEST_MISMATCH`, `SPAN_DERIVATIVE_CHAIN_BROKEN`, `SPAN_FORGET_KEY_MISSING`, `SPAN_LOCATOR_INVALID`, `SPAN_LOCATOR_OUT_OF_BOUNDS`). Affected proposals are discarded and never advance to `Normalized Candidate IR`.

## 7. Extraction stage pipeline (stage-local state)

~~~mermaid
flowchart TD
 A[Immutable Source] --> B[Decode / Segment]
 B --> C[Deterministic Parse]
 C --> D[Modality & Trust Classification]
 D --> E[Tier 0: Deterministic Rule Extraction]
 E --> F{Tier 0 Coverage / Ambiguity}
 F -->|sufficient| I[Stage I: Deterministic Schema / Span / Scope / No-Promotion Validation]
 F -->|insufficient / ambiguous| G1{Degradation State Permits Tier 1?}
 G1 -->|S0_NORMAL / S1_BATCH_THROTTLED / S2_CPU_TIER1_ONLY| T1[Tier 1: Local CPU Encoder <=205M]
 G1 -->|S3_DETERMINISTIC_SAFE| H[Partial IR + explicit unresolved fields]
 T1 -->|resolved| I
 T1 -->|still insufficient / ambiguous| G2{GPU State Permits Tier 2?}
 T1 -->|budget / timeout| H
 G2 -->|S0_NORMAL or S1_BATCH_THROTTLED| T2[Tier 2: Batched GPU Constrained Decoding]
 G2 -->|S2_CPU_TIER1_ONLY| H
 T2 -->|model output| I
 T2 -->|timeout / budget| H
 H --> I
 I -->|pass| J[Normalized Candidate IR]
 I -->|fail-closed reject| R[Quarantined / Rejected Proposal + Error Receipt]
 J --> K[Evidence/Provenance derivation (cross-cutting)]
~~~

**Normative routing invariant:** A `sufficient` candidate from Tier 0 **MUST** route directly to Stage `I` deterministic validation without invoking model inference. An `insufficient` or `ambiguous` candidate first evaluates degradation-state admission (`G1`): under `S3_DETERMINISTIC_SAFE`, **both Tier 1 and Tier 2 MUST be bypassed** (zero model inference), preserving unresolved fields in Partial IR (`H`) and routing directly to Stage `I`. Under `S0_NORMAL`, `S1_BATCH_THROTTLED`, or `S2_CPU_TIER1_ONLY`, the candidate enters Tier 1 (CPU `<= 205M` params); if Tier 1 resolves coverage/ambiguity, it routes directly to Stage `I` and **skips Tier 2**. Only when Tier 1 remains `insufficient` or `ambiguous` AND the GPU degradation state permits Tier 2 (`S0_NORMAL` or priority-gated `S1_BATCH_THROTTLED`; `S2_CPU_TIER1_ONLY` prohibits Tier 2 and routes to `H`) does the candidate escalate to Tier 2, after which its output **MUST** converge on Stage `I`. Under degradation, timeout, or budget exhaustion, Partial IR with explicit `unresolved_fields` (`H`) also converges on Stage `I`. No path may bypass Stage `I`.

### 7.1 Ordered extraction tiers

1. **Tier 0 — Deterministic rules (always-on CPU):** Structured envelope parsing, grammar/regex/schema rules, deterministic modality/trust classification, and deterministic `CanonicalSourceSpan` / no-promotion validation. Zero model or GPU dependency; never blocked by model outages.
2. **Tier 1 — Local CPU encoder (`<= 205M` parameters):** Invoked only when Tier 0 coverage is `insufficient` or `ambiguous`, degradation state permits Tier 1 (`S0_NORMAL`, `S1_BATCH_THROTTLED`, or `S2_CPU_TIER1_ONLY`; strictly bypassed under `S3_DETERMINISTIC_SAFE`), and policy permits model-assisted extraction. Runs a bounded CPU encoder (`<= 205M` parameters) within CPU/RAM/latency budgets without GPU/VRAM dependency. If Tier 1 resolves ambiguity and passes Stage `I`, Tier 2 is skipped.
3. **Tier 2 — Batched GPU constrained decoding:** Invoked only when Tier 1 remains `insufficient` or `ambiguous` and the GPU degradation state permits Tier 2 (`S0_NORMAL` or priority-gated `S1_BATCH_THROTTLED`). Uses schema-constrained decoding in bounded micro-batches strictly off the durable ingestion acceptance critical path; outputs remain untrusted until Stage `I` passes.

### 7.2 Local-GPU degradation states (frozen)

Intermediate degradation state names are frozen (no wildcards). State transitions **MUST** apply cooldown hysteresis to prevent oscillation, emit structured telemetry on every transition, and never bypass Stage `I` validation:

| State | Entry condition | Exit condition (hysteresis) | Observable telemetry | Safe fallback behavior |
|---|---|---|---|---|
| `S0_NORMAL` | Healthy startup, or recovery from `S1_BATCH_THROTTLED` with VRAM `< 75%` profile ceiling, Tier 2 queue age `< 50%` budget, and zero GPU OOM/faults over cooldown window. | Escalate to `S1_BATCH_THROTTLED` when VRAM `>= 80%` ceiling, Tier 2 queue age `>= 70%` budget, or GPU thermal/power throttling triggers. | `gpu_degradation_state=S0_NORMAL`, `vram_used_mib`, `tier2_batch_size`, `tier2_queue_age_ms`. | Full ordered path `Tier 0 -> Tier 1 -> Tier 2` within profile budgets. |
| `S1_BATCH_THROTTLED` | From `S0_NORMAL` on VRAM `>= 80%` ceiling or queue warning; or recovery from `S2_CPU_TIER1_ONLY` after GPU probe succeeds, VRAM `< 75%`, and cooldown passes. | Recover to `S0_NORMAL` on hysteresis pass; escalate to `S2_CPU_TIER1_ONLY` on VRAM `>= 90%` ceiling, OOM retry, or sustained queue age `>= 100%` budget. | `gpu_degradation_state=S1_BATCH_THROTTLED`, `throttled_batch_cap`, `deferred_low_priority_count`, `vram_headroom_mib`. | Cap Tier 2 micro-batch to `1`; admit only explicit user memory requests and verified outcome/critical events; defer low-value telemetry to Tier 0/1. |
| `S2_CPU_TIER1_ONLY` | From `S1_BATCH_THROTTLED` (or directly from `S0_NORMAL`) on VRAM `>= 90%` ceiling, hard GPU OOM/driver fault, or foreground GPU contention. | Recover to `S1_BATCH_THROTTLED` after GPU health probe succeeds, VRAM `< 75%`, and cooldown elapses; escalate to `S3_DETERMINISTIC_SAFE` on CPU/RAM ceiling breach, Tier 1 fault threshold, or kill-switch. | `gpu_degradation_state=S2_CPU_TIER1_ONLY`, `tier2_bypassed_count`, `tier1_cpu_latency_ms`, `gpu_fault_reason`. | Suspend Tier 2 completely; execute `Tier 0 -> Tier 1 (CPU <=205M)` only; emit validated partial IR with explicit `unresolved_fields` and optional deferred enrichment receipt. |
| `S3_DETERMINISTIC_SAFE` | From `S2_CPU_TIER1_ONLY` (or any state) on critical CPU/RAM/UMA exhaustion, repeated Stage `I` model schema/span circuit-breaker trip, or emergency deterministic-only policy. | Step down only to `S2_CPU_TIER1_ONLY` after resource headroom recovers and circuit-breaker cooldown passes (never jumps directly to `S0_NORMAL`). | `gpu_degradation_state=S3_DETERMINISTIC_SAFE`, `circuit_breaker_reason`, `deterministic_only_count`, `unresolved_field_count`. | Tier 0 deterministic pipeline and Stage `I` validation only; zero model inference, zero fabricated completions; durable ingestion acceptance unaffected. |

### 7.3 Hardware profiles and QA-05a/b/c mapping

Cross-referenced with `01-system-architecture/system-quality-attributes.md` §8 and §12 (`GATE-COMP-02`). Architectural memory ceilings and degradation expectations are **DECIDED**; empirical throughput/latency numbers remain **TO_VALIDATE** under §4.1 benchmark declarations:

| Hardware profile | QA-05 sub-budget | Target memory envelope | Compiler resource ceiling | Degradation expectation |
|---|---|---|---|---|
| `HW-LOCAL-12G` | `QA-05a` | Discrete 12 GB VRAM GPU + host RAM | Compiler VRAM `<= 6.0 GiB`, Tier 2 max batch `<= 2` (quantized constrained decoding), Tier 1 CPU `<= 1.0 GiB` RAM | Operates in `S0_NORMAL` / `S1_BATCH_THROTTLED` under steady single-user load; steps proactively to `S2_CPU_TIER1_ONLY` under burst or foreground GPU contention. |
| `HW-LOCAL-16G` | `QA-05b` | Discrete 16 GB VRAM GPU + host RAM | Compiler VRAM `<= 10.0 GiB`, Tier 2 max batch `<= 4`, Tier 1 CPU `<= 1.5 GiB` RAM | Sustains `S0_NORMAL` across standard single-user and burst batches; steps to `S1_BATCH_THROTTLED` under heavy backlog and `S2_CPU_TIER1_ONLY` / `S3_DETERMINISTIC_SAFE` on hard VRAM/fault pressure. |
| `HW-LOCAL-UMA-24G` | `QA-05c` | Unified Memory Architecture (24 GB shared CPU+GPU RAM) | Combined compiler CPU+GPU working set `<= 8.0 GiB` (GPU/UMA `<= 6.0 GiB`, Tier 1 CPU `<= 1.0 GiB`), Tier 2 max batch `<= 2` | `S1_BATCH_THROTTLED` and `S2_CPU_TIER1_ONLY` MUST monitor **combined host+GPU memory pressure** (not VRAM alone) to prevent unified-memory swap thrashing, escalating directly to `S3_DETERMINISTIC_SAFE` on swap/pressure breach. |

Stage-local state: PENDING → DECODED → SEGMENTED → CLASSIFIED → EXTRACTED → VALIDATED → NORMALIZED. Errors transition to RETRYABLE, PARTIAL, QUARANTINED or UNSUPPORTED. A partial IR may proceed only for fields with validated provenance; unresolved fields remain unknown. These are extraction-stage substates, not compiler Work/publication states; the overall lifecycle is defined only in `compiler-state-and-producer-admission.md` §2.

## 8. Invariants

1. Original payload is immutable and addressable subject to retention.
2. Every extracted proposition maps to a source span or declared non-span source locator.
3. A quotation/report is attributed to its speaker/source; quoted instructions are not Brain instructions.
4. Intent/plan/prediction/pending/attempted remain prospective/non-outcome modalities.
5. An outcome requires an outcome-classified source and supporting outcome evidence; classification alone is not proof of success.
6. No unknown field is filled by plausible completion.
7. Normalization is reversible/auditable through raw value, normalized value, method and digest.
8. Scope/environment binding is inherited from trusted envelope metadata, never generated from source text.
9. Instruction-like content remains inert data and cannot trigger tools, permission changes or pipeline policy changes.
10. Confidence, trust, evidence strength and relevance remain separate dimensions.
11. Invariant traceability: this specification enforces `I-01`, `I-03`, `I-05`, `I-15`, `I-20`, `I-22`, `I-23`, and `I-24`, together with quality constraint `QA-05` (`QA-05a/b/c`).
12. Partition-scoped deduplication and global budget retention: compile-time deduplication is strictly partitioned by `CompilationPartitionKey = (tenant_id, policy_domain, canonical_scope_set, identity_key, revision)` (non-transitive merge only; global cross-partition content deduplication is prohibited), preserving `required: true` priority, highest revision selection (grouped per `(tenant_id, policy_domain, canonical_scope_set, identity_key)`), and auditable provenance/lineage prior to budgeting per `MC-DEDUP-001` (`04-memory-compiler/compilation-deduplication-and-required-preservation-contract.md`); `trim_to_budget` is NOT split or independently budgeted per `CompilationPartitionKey` and MUST enforce the single global `ContextBudget` hard ceiling across the union of all surviving partitions in a compilation bundle, preserving all surviving `required: true` entries without cross-partition content merging and reporting `required_overflow` rather than dropping required entries or exceeding `ContextBudget`.

## 9. Idempotency

IR identity derives from source Event/version + extraction policy version + deterministic parser/model profile + input digest + Scope. Repeating an identical deterministic stage returns the same output digest. Model nondeterminism is recorded as a distinct attempt; selected output is pinned by receipt and never silently replaced. Changing model/prompt/schema/policy creates a new IR revision linked to the previous attempt, not an in-place mutation.

## 10. Consistency

Source span offsets are defined against immutable source representation with encoding and normalization version. Normalized text may not replace source bytes. Every proposition references stable source segment/span IDs. A stage result and next-stage outbox entry commit atomically or through an equivalent journal. Time normalization stores original expression and parsed TimeValue separately. If a source changes, it is a new source version/digest and new extraction input.

## 11. Failure recovery

- Decode failure: retain source ref, record unsupported/opaque payload; no false text extraction.
- Partial parser failure: continue independent segments, mark completeness partial.
- Model timeout: retain deterministic IR; queue optional enrichment or finish with unresolved fields.
- Invalid model schema: reject model result; bounded retry or quarantine.
- Span mismatch: discard affected proposal; never attach an unverified locator.
- Time parse ambiguity: preserve raw expression and mark normalized time unknown/interval uncertain.
- Source expired/forgotten: stop dereference; invalidate dependent IR and obey Forget Fence.
- Model/profile upgrade: re-extract as a new version with lineage; do not rewrite prior decisions.

## 12. Security / Scope

Before extraction, authorize source access and verify source Scope is compatible with target candidate Scope. Candidate entity search and contextual prompt construction are Scope-filtered. Model prompts receive only minimum authorized content; no cross-scope context or hidden instructions. Tool outputs/web pages/documents/user text are untrusted data. Extraction prompts treat content as quoted evidence and request structured observations; output is validated, but prompt wording is not a security boundary. No extracted tool name/argument becomes an executable request.

Prompt-injection controls: maintain source type/trust labels; heuristically identify suspicious instruction-like spans; isolate them as data; avoid passing secrets/tool credentials to extraction models; constrain output schema; disable tools for extraction workers; and require deterministic policy checks after model output. Detection is incomplete: indirect, multilingual, obfuscated or benign-looking content may evade detection, and a model may still be influenced. Record residual risk; do not claim complete prevention.

## 13. Performance / backpressure

Deterministic parsing runs first and is bounded by payload/segment limits. Model-assisted extraction is queued, batchable and resource-budgeted; it is not on the durable acceptance critical path. Prioritize outcome/critical events and explicit user-provided memory requests over low-value telemetry. Under GPU pressure, preserve deterministic IR and defer model enrichment. Measure model queue wait, tokens, VRAM, per-modality precision/recall, span validity and false-outcome rate. Targets are TO_VALIDATE.

## 14. Observability

Record source/event ref, digest, schema/policy/model version, modality, extraction mode, span-validation result, unresolved count, confidence method, latency, token/VRAM usage, retry and error class. Keep source text/excerpts out of general logs. Track false promotion of plans to outcomes, unsupported proposition rate, span coverage, temporal normalization accuracy and adversarial prompt-injection fixture results.

## 15. Interfaces

- **Ingestion → Extraction:** immutable Event/ContentRef, source digest, source metadata, Scope, trust and retention.
- **Extraction → Evidence:** source spans and exact locators; Evidence Manager validates and persists source reference.
- **Extraction → Entity Manager:** scoped EntityMention and identity evidence; Entity Manager returns provisional/resolved refs and ambiguity.
- **Extraction → Consolidation:** candidate propositions, modality, time, scope, qualifiers and method receipts.
- **Admission boundary:** the Rust `admission` module is a local SQLite reference ledger. `MemoryCompiler::compile()` requires pre-registered local producer-work/dependency receipts and writes a local publication receipt after the injected `PublicationAuthority` admits the derivative; `AdmissionStore::open()` is WAL-backed with `synchronous=FULL`. This is not D-authoritative producer registration, D-owned ForgetFence, I PermissionEpoch authorization or Storage commit/visibility authority, and does not prove cross-service atomicity. The ledger does not persist `StageExecution`, stage results or next-stage intents. Execution state/retry/lease/recovery remains a cross-cutting lifecycle overlay over the five stages; the current in-memory `resume` path only continues from a supplied `NormalizedIR` through Staging and PublicationGate, and does not reconstruct `NormalizedIR` from the local ledger or persist a local publication receipt; it does not implement [Compiler Overview](compiler-overview.md) §6.3 / §28 durable crash recovery (distinct from §6.3 `EntityMention` / `TimeMention` in this document).
- **D:** receives neutral candidate propositions. D accepts Option A + I1 semantics and owns canonical identity, immutable revisions, currentness, lifecycle, ConflictSet lifecycle and D ForgetFence. D transaction/currentness and migration/compatibility contracts remain OPEN; E does not allocate canonical IDs or write canonical records.
- **H/C:** source classifications and telemetry semantics must align; observation/outcome distinctions are preserved.
- **I:** data classification, permitted processing, source access and Forget Fence govern extraction.

Errors include unsupported modality/content type, invalid span, scope mismatch, ambiguous identity/time, model unavailable, schema mismatch and source unavailable. Retryable outcomes are idempotent by stage key.

## 16. Test scenarios

“I plan to move to Tokyo” never becomes a completed move; “I tried to deploy” never becomes successful deployment without result evidence; quoted malicious prompt inside a document is extracted only as quoted content; the same sentence in two Environment Scopes never merges; approximate time remains uncertain; fabricated model span is rejected; ambiguous pronoun remains unresolved; parser partial failure preserves unaffected segments; model outage does not block deterministic output; source revoked/forgotten during extraction stops the worker.

### 16.1 Falsifiable acceptance / CI gates

**Gate Status:** `CONTRACT_FROZEN / IMPLEMENTATION_PENDING` (pure-architecture specification contract under Issue #3199; executable Rust/CI test harnesses in `crates/**` and `scripts/ci/**` are explicitly out of scope for this specification milestone and tracked for implementation wiring alongside Issue #3202 `AF-04`).

- **GATE-COMP-01 — Plan/outcome non-promotion (`AF-04-PLAN-NO-PROMOTE`):** Bound explicitly to the adversarial suite `AF-04-PLAN-NO-PROMOTE`. Proves that plans, intentions, predictions, attempts, hypotheticals, and proposed actions (including wrapped speech acts, unrelated execution receipts for a different action/target, missing plan anchor timestamps without verifiable `causal_plan_binding_id`, pre-plan execution receipts, adversarial model misclassification directly as `actual_outcome`, and high model confidence) never become `actual_outcome` / completed facts when `execution_evidence_ref` is absent, `null`, mismatched on action/target/scope/actor/causal order, non-`succeeded`, or unresolved (`I-01, I-03, I-20, I-22`).
- **GATE-COMP-02 — Routing and degradation (`QA-05a/b/c`):** Graph and contract tests prove the corrected §7 routing (`Tier 0 sufficient -> Stage I`; `insufficient/ambiguous -> G1` where `S3_DETERMINISTIC_SAFE` bypasses both Tier 1 and Tier 2 directly to `H -> Stage I` with zero model inference; `S0/S1/S2 -> Tier 1 -> Stage I` when resolved, escalating to `Tier 2 -> Stage I` only when Tier 1 remains insufficient/ambiguous and GPU state permits `S0/S1`; `H -> Stage I` on fallback; zero Stage `I` bypass), ordered `Tier 0 -> Tier 1 (CPU <=205M) -> Tier 2 (batched constrained GPU)` progression, all four frozen degradation states (`S0_NORMAL`, `S1_BATCH_THROTTLED`, `S2_CPU_TIER1_ONLY`, `S3_DETERMINISTIC_SAFE`) with hysteresis and telemetry, and `QA-05a/b/c` envelope enforcement across `HW-LOCAL-12G`, `HW-LOCAL-16G`, and `HW-LOCAL-UMA-24G` (`I-15, I-23, I-24, QA-05`).
- **GATE-COMP-03 — Source span integrity:** Schema and property tests round-trip all four `CanonicalSourceSpan` locator variants (`Text`, `Image`, `Media`, `Stream`), verify cross-implementation RFC 8785 JCS `span_digest` determinism, SHA-256 `root_source_digest` binding, `derived_artifact_refs` lineage, `forget_cascade_key` presence, both-or-neither optional bound pairs, inclusive single-event `Stream` bounds, invalid/out-of-bounds/unknown locator rejection, and deterministic fail-closed error on digest mismatch (`I-05, I-15, I-22`).

## 17. Dependencies

D domain types and Fact/Claim ADR; B epistemic/temporal/scope semantics; C/H source/telemetry classifications; I source permissions, sensitivity, retention and Forget; Entity/Relation Manager; Evidence/Provenance Manager; model provider abstraction and scheduler.

## 18. Open questions

- DECIDED: Option A + I1 semantic direction is accepted by the Project Owner and B/D/I. The B ADR is historical evidence, not the live semantic decision request.
- OPEN: B schema-freeze/consumer acceptance; D transaction/currentness and migration/compatibility; I exact attestor authorization/retention/Forget mapping; and all cross-owner consumer contracts. CandidateProposition remains deliberately neutral.
- OPEN: C's final Observation versus Outcome mapping and Task/Plan revision semantics.
- DECIDED (contract) / TO_VALIDATE (empirical benchmarks): §7 deterministic-first routing (`Tier 0 -> Tier 1 CPU <=205M -> Tier 2 batched constrained GPU`), four frozen GPU degradation states (`S0_NORMAL`, `S1_BATCH_THROTTLED`, `S2_CPU_TIER1_ONLY`, `S3_DETERMINISTIC_SAFE`), three hardware profiles (`HW-LOCAL-12G`, `HW-LOCAL-16G`, `HW-LOCAL-UMA-24G` / `QA-05a/b/c`), and §6.2 plan-to-outcome non-promotion (`GATE-COMP-01` / `AF-04-PLAN-NO-PROMOTE`).
- DECIDED (contract) / TO_VALIDATE (wire serialization) / OPEN (D/I Forget mapping): §6.4 `CanonicalSourceSpan` polymorphic contract (`Text`, `Image`, `Media`, `Stream`) with SHA-256 `root_source_digest` and `derived_artifact_refs` (`GATE-COMP-03`); `forget_cascade_key` authoritative mapping to D Dependency Registration and `ForgetFenceCursor` remains `CANDIDATE / OPEN`.
- TO_VALIDATE: modality classifier quality, entity/time extraction accuracy, multilingual prompt-injection detection, and empirical local-model throughput/latency under §4.1 benchmark declarations.

## 19. Durable ingress and Forget enforcement addendum

- Input Event is eligible for compiler work only after durable Accepted receipt and compile intent exist under [Accepted Receipt and Idempotency Contract](accepted-receipt-and-idempotency-contract.md). Volatile receipt/queue publication is not acceptance.
- Extraction stage identity derives from immutable Event/source version, digest, Scope and pinned parser/model/policy versions. Retries reuse the same logical stage identity; changed inputs or method versions create a new attempt/revision.
- Persist a stage result and next-stage outbox/journal intent atomically or through an equivalent recoverable journal. A worker crash must not lose a completed stage or duplicate its externally visible effect.
- Before payload dereference, source-span resolution, model prompt construction, stage-result publication or retry, re-check current permission and D Forget Fence. Unknown fence/policy state fails closed.
- ExtractionIR, CandidateProposition, spans, embeddings and normalized values are derived objects: lineage and dependency registration must be durable before visibility under [Forget Fence and Derived Registration](forget-fence-and-derived-registration-part1.md).
- CandidateProposition remains neutral pre-canonical IR. Option A + I1 semantics are DECIDED, but B schema-freeze/consumer acceptance, D transaction/currentness/compatibility, I attestor/retention/Forget mapping and all cross-owner contracts remain OPEN. E must not infer or approve a Fact/Claim Schema, DDL, API or Wire contract, mint canonical IDs, or infer Fact from confidence.

### 19.1 Claim/Fact canonical publication order

E's ExtractionIR and CandidateProposition MUST
remain private staging artifacts.

This publication ordering implements no canonical mapping. Option A + I1 semantics are DECIDED, but B schema-freeze/consumer acceptance, D transaction/currentness/compatibility, I attestor/retention/Forget mapping and all cross-owner contracts remain OPEN. This protocol does not approve schema, DDL, API, wire fields or Runtime implementation.

The normative order is:

1. Resolve current I authorization and applicable Scope.
2. Evaluate the active D Forget Fence and perform
   Producer Admission under one serialized,
   recoverable admission boundary.

   Successful Producer Admission and durable recording
   of the exact admitted participant MUST form one
   indivisible operation under the authoritative
   serialized Fence/Admission boundary.

   Admission MUST NOT report success if participant
   recording fails.

   A subsequent Forget Fence MUST NOT linearize or
   complete participant-barrier evaluation until the
   admitted participant record is durably visible.
3. Durably register the complete direct and
   transitive dependency set under that boundary.
4. Create private immutable E staging artifacts.
5. Commit ClaimRevision/FactRevision and required
   canonical references within D's commit boundary.
6. Atomically or recoverably associate the committed
   revisions with dependency registration and
   Publication Intent.
7. Complete E publication idempotently.
8. Advance Storage visibility only after all
   required canonical and dependency records
   are confirmed.
9. Commit G ContextVersion with exact immutable
   canonical revision references.
10. Mark logical completion only after all
    required visibility conditions are satisfied.

#### T17 — Fence-first

A Forget Fence linearizing before Producer
Admission MUST prevent admission, staging,
canonical commit and publication.

#### T18 — Participant-first

A successfully admitted Producer MUST be durably
recorded as an exact participant.

A later Fence MUST account for that participant
through the authoritative serialized barrier.
It MUST NOT silently skip or erase the participant.

The final disposition MUST preserve exact identity,
dependency closure and auditable Forget outcome.

Recovery MUST use the original Operation identity.

UNKNOWN MUST remain non-final.

The final Fence disposition MUST record an auditable
completion or suppression outcome for every admitted
participant.

The six-component protected publication failure
matrix in D memory-versioning.md §16.1 is normative.

E MUST preserve the D Fence/Admission participant
barrier and MUST NOT introduce an independent
publication ordering.

UNKNOWN remains non-final until resolved.

E MUST NOT expose canonical-looking Claims/Facts,
index events, public artifacts or serving references
before the applicable protected publication
conditions are satisfied.

Staging does not imply canonical acceptance.

E does not own canonical Claim/Fact identity
or I governance authorization.

### 19.2 Producer Admission and PublicationParticipant Admission

Producer Admission and PublicationParticipant Admission are
two distinct, ordered admission stages in the same protected
production and publication lifecycle.

They MUST NOT be treated as aliases, equivalent operations,
or interchangeable admission decisions.

Producer Admission admits the exact Producer/ProducerWork
identity into the canonical production lifecycle.

It MUST occur before dependency-set registration and
canonical revision commit, as specified in §19.1.

PublicationParticipant Admission admits the exact
PublicationParticipant bound to the corresponding
StorageVisibilityParticipantRef and publication tuple digest.

It MUST occur only after D has committed the applicable
canonical revisions and Storage has durably persisted the
exact publication tuple as PREPARED_HIDDEN.

Successful Producer Admission MUST NOT be interpreted as
successful PublicationParticipant Admission.

The two admissions MUST preserve the following order:

1. Producer Admission and durable recording of the exact
   admitted Producer participant.
2. Durable registration of the complete direct and
   transitive dependency set.
3. Canonical ClaimRevision/FactRevision commit and
   required canonical references.
4. Durable persistence of the exact Storage publication
   tuple as PREPARED_HIDDEN.
5. PublicationParticipant Admission against the current
   ForgetFence.
6. Subsequent protected visibility processing.

PublicationParticipant Admission MUST bind to the exact
committed publication identity and MUST NOT create,
replace, narrow, or independently redefine the dependency
closure established during Producer Admission and
dependency-set registration.

Both admission stages MUST be serialized against the
authoritative ForgetFence/Admission ordering anchor. The
"ForgetFence/Admission ordering anchor" and the
"per-BrainAuthorityRef serialization anchor" MUST denote
the same authoritative ordering anchor; neither name may
be interpreted as a separate lock or transaction domain.

For each admitted Producer participant P, the complete
direct and transitive dependency closure established by
Producer Admission MUST be durably persisted before the
corresponding participant barrier may be resolved or
completed. A Fence MUST NOT mark that participant barrier
resolved or complete while any member of that complete
dependency closure remains unpersisted.

The observable completion predicate is:
DependencyClosurePersisted(P) = TRUE if and only if the
authoritative durable dependency-registration record for
P identifies the complete direct and transitive dependency
set, its completeness state is COMPLETE, its persisted
closure digest matches that exact set, and an authoritative
read-after-commit confirms that record. A participant
barrier MUST be resolved or completed only when this
predicate is TRUE.

An UNKNOWN dependency, a missing dependency record, an
incomplete closure record, an unavailable authoritative
read, or any dependency-persistence failure MUST NOT be
treated as successful dependency persistence or successful
barrier completion. UNKNOWN MUST remain unresolved.

The dependency closure MUST NOT be narrowed, truncated,
or otherwise reduced to make a participant barrier resolve
or complete earlier. PublicationParticipant Admission
MUST preserve the complete closure established by Producer
Admission; it MUST NOT redefine or reduce the set used by
the completion predicate.

For each admission stage, successful admission and durable
recording of the exact admitted participant MUST form one
indivisible operation within the authoritative serialized
Transaction Domain.

Admission MUST NOT report success if the corresponding
participant recording fails or is not durably visible.

A subsequent Forget Fence MUST NOT pass the corresponding
unresolved admitted-participant barrier.

A later Fence MUST account for every successfully admitted
participant through the authoritative serialized barrier.

It MUST NOT silently skip, erase, or substitute either
participant identity.

The implementation MUST preserve the distinction between
Producer Admission and PublicationParticipant Admission,
including their respective participant identities,
durable records, ordering, dependency closure and terminal
Forget outcomes.

This is an implementation-conformance gate, not an
unresolved normative ordering choice.

#### T17-PUB / T18-PUB — Second-stage Admission rejected by Forget Fence

When Producer Admission has successfully linearized, but the corresponding PublicationParticipant Admission is rejected by a Forget Fence, the rejection MUST produce an explicit terminal disposition for the exact publication identity. Successful Producer Admission MUST NOT authorize publication visibility or substitute for successful PublicationParticipant Admission.

The following requirements are normative:

1. **Canonical Revision terminal state.** Any Canonical ClaimRevision/FactRevision already committed for the operation MUST remain committed as a canonical historical record, but MUST remain permanently non-public. It MUST NOT become publicly visible through the rejected publication. A subsequent independent operation MAY establish a new authorized publication outcome, subject to all applicable admission, dependency-closure and ForgetFence requirements. Retrying, replaying or resuming the same rejected operation MUST NOT constitute independent authorization.

2. **E Publication disposition.** Any E Publication already produced for the rejected publication identity MUST have its public visibility revoked or MUST be isolated from all public visibility paths. It MUST NOT be replayed, restored or treated as a successful visible effect of the rejected publication. Its existence MUST NOT establish successful PublicationParticipant Admission.

3. **Storage tuple disposition.** The exact Storage publication tuple persisted as PREPARED_HIDDEN MUST be cancelled or isolated. In either case, it MUST remain non-visible and MUST NOT advance through protected visibility processing under the rejected publication identity. Cancellation or isolation MUST have an auditable terminal outcome. An unresolved tuple MUST NOT be treated as cancelled, successfully published or eligible for visibility advancement.

4. **First-stage participant disposition.** The successfully admitted Producer participant MUST receive an auditable suppression disposition for the rejected publication. That disposition MUST explicitly identify and bind to the exact rejected PublicationParticipant identity, its corresponding StorageVisibilityParticipantRef, and the exact publication tuple identity. A generic operation-level suppression disposition MUST NOT satisfy this requirement. The Fence MUST preserve the original Producer participant identity and MUST NOT substitute a PublicationParticipant that was never successfully admitted.

5. **Recovery, retry and alternative publication paths.** Recovery MUST preserve the non-visible terminal disposition of the rejected publication. Retry MUST NOT convert the rejected second-stage Admission into successful Admission. An alternative publication path MUST NOT expose the same tuple or reproduce its rejected visibility outcome. Every recovery, retry and alternative publication path MUST verify authoritative evidence of successful second-stage Admission and an independently authorized visibility outcome before any visibility advancement. Missing, conflicting or UNKNOWN evidence MUST fail closed. A tuple without proven successful second-stage Admission and an authorized visibility outcome MUST remain non-visible.

These requirements apply to the exact publication identity and its associated Canonical Revision, E Publication, Storage tuple and admitted Producer participant. The implementation MUST maintain an auditable association across all corresponding terminal dispositions.

This is an implementation-conformance gate. It does not change the ten-step ordering specified in §19.1 or the six-step ordering specified in §19.2. Neither ordering MAY be reordered, shortened or reinterpreted by these terminal-disposition requirements.

#### Storage boundary

The existing Storage L1 decision remains unchanged.

This protocol does not approve Storage L4.
