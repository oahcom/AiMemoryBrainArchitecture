# Extraction Modality Isolation and Deterministic Routing Contract (CM18-03)

- Source: [`04-memory-compiler/extraction-modality-isolation-and-deterministic-routing-contract.md`](../../../04-memory-compiler/extraction-modality-isolation-and-deterministic-routing-contract.md)
- Source revision: b9c863d6317c8236acb89fc13953035d5aefdc71

## 1. Scope, Non-Overlap, and Invariants
- **Issue / Track**: `#3658` (`CM18-03`, Owner E).
- **Stage 1 Scope**: Normative standalone contract governing extraction epistemic modality lattices, anti-promotion rules, instruction-span quarantine in zero-tool extractor workers, and deterministic-first lane quota routing.
- **Explicit Non-Overlap**: Delegates `CanonicalSourceSpan` encoding and GPU hysteresis control to `CM16-02 (#3491)`; delegates consolidation and `ConflictSet` resolution to `CM17-04 (#3540)`; aligns 12-16 GB VRAM budget envelope with `CM18-06 (#3661)`.
- **Governing Invariants**: `I-05`, `I-06`, `I-12`, `I-13`, `I-22`, `I-23`, `I-24`.
- **Calibration Rule**: All uncalibrated coverage, repetition, VRAM, and quota percentages are tagged `[TO_VALIDATE]`.

## 2. ExtractionModalityLatticeAndAntiPromotionV1
1. **10-State Modality Lattice**:
   - Every extracted candidate carries a mandatory `Modality` in `{ASSERTED_FACT, OBSERVED_OUTCOME, PLANNED_INTENT, HYPOTHETICAL_SPECULATION, CONDITIONAL_PROPOSAL, QUESTION_OR_REQUEST, NEGATED_CLAIM, QUOTED_ATTRIBUTED, COUNTERFACTUAL, UNCERTAIN_AMBIGUOUS}` plus `pending_action_flag`.
2. **Strict Anti-Promotion Rule**:
   - Non-factual modalities (`PLANNED_INTENT`, `HYPOTHETICAL_SPECULATION`, `CONDITIONAL_PROPOSAL`, `QUESTION_OR_REQUEST`, `COUNTERFACTUAL`, `UNCERTAIN_AMBIGUOUS`) MUST NEVER be promoted to `ASSERTED_FACT` or `OBSERVED_OUTCOME` without verified `outcome_evidence_kind != none`.
3. **5-Step Source Span Grounding**:
   - Every candidate MUST pass: (1) byte-offset bounds check, (2) UTF-8 boundary validation, (3) `span_sha256` match, (4) `verbatim_excerpt` exact match, and (5) `unknown_field_audit` rejecting schema-external hallucinated keys.

## 3. InstructionSpanQuarantineAndNoToolWorkerV1
1. **Zero-Tool Extractor Sandbox**:
   - Extractor workers execute under profile `QUARANTINED_EXTRACTOR_ONLY` with `tool_registry_len: 0`, `function_calling_enabled: false`, `egress_network_policy: DENY_ALL`, `CFG_STRICT` grammar decoding, and `max_repetition_bound <= 64 [TO_VALIDATE]`.
2. **Instruction-Like Span Quarantine**:
   - Detected `instruction_like_spans` MUST be classified into one of 4 `quarantine_class` values: `PROMPT_INJECTION_DIRECTIVE | ROLE_OVERRIDE_ATTEMPT | TOOL_INVOCATION_SPOOF | POLICY_BYPASS_PAYLOAD`.
   - Quarantined spans MUST enforce `never_promote_to_directive: true` and `strip_from_control_plane: true`.

## 4. DeterministicFirstRoutingAndLaneQuotaV1
1. **Two-Tier Deterministic-First Routing**:
   - Tier 0 deterministic parsers handle `>= 0.90 [TO_VALIDATE]` of structured/semi-structured intake.
   - Tier 1 local SLM (`12-16 GB VRAM [TO_VALIDATE]`, aligned with `CM18-06`) is invoked ONLY when `CM16-02` GPU pressure state is `NORMAL`.
2. **Four-Lane Admission Quota**:
   - `LANE_CRITICAL_OUTCOME >= 50% [TO_VALIDATE]`
   - `LANE_USER_INTERACTIVE >= 30% [TO_VALIDATE]`
   - `LANE_TOOL_ARTIFACT <= 15% [TO_VALIDATE]`
   - `LANE_TELEMETRY_BULK <= 5% [TO_VALIDATE]` (shed first under saturation).

## 5. Normative Error Codes
- `ERR_EXT_ROUTE_MODALITY_ILLEGAL_PROMOTION`: Attempt to promote non-factual modality without outcome evidence.
- `ERR_EXT_ROUTE_OUTCOME_EVIDENCE_MISSING`: Promotion or resolution attempted with `outcome_evidence_kind == none`.
- `ERR_EXT_ROUTE_SPAN_BYTE_MISMATCH`: Byte offset, UTF-8 boundary, `span_sha256`, or `verbatim_excerpt` mismatch.
- `ERR_EXT_ROUTE_UNKNOWN_FIELD_HALLUCINATION`: Output contains undeclared fields failing `unknown_field_audit`.
- `ERR_EXT_ROUTE_TOOL_CAPABILITY_LEAK`: Extractor worker reports non-zero tools, enabled function calling, or egress.
- `ERR_EXT_ROUTE_INSTRUCTION_SPAN_UNQUARANTINED`: Instruction-like span leaked without quarantine classification or stripping.
- `ERR_EXT_ROUTE_SCHEMA_CONSTRAINT_VIOLATION`: Output violates `CFG_STRICT` schema or `max_repetition_bound`.
- `ERR_EXT_ROUTE_LANE_QUOTA_EXHAUSTED`: Admission lane quota exhausted under active pressure.
- `ERR_EXT_ROUTE_TELEMETRY_SHED`: `LANE_TELEMETRY_BULK` traffic deterministically shed under load.

## 6. Verification Gates
- `GATE-CM18-03-01`: 10-state `Modality` anti-promotion and `outcome_evidence_kind != none` enforcement tests.
- `GATE-CM18-03-02`: 5-step `source_span` byte/UTF-8/`span_sha256`/`verbatim_excerpt`/`unknown_field_audit` tests.
- `GATE-CM18-03-03`: `QUARANTINED_EXTRACTOR_ONLY` capability-leak (`tool_registry_len: 0`, `DENY_ALL`, `CFG_STRICT`) tests.
- `GATE-CM18-03-04`: 4-class `instruction_like_spans` quarantine and `strip_from_control_plane` tests.
- `GATE-CM18-03-05`: Tier 0 deterministic-first routing and `CM16-02` GPU `NORMAL` gating tests.
- `GATE-CM18-03-06`: Four-lane admission quota and `LANE_TELEMETRY_BULK` shedding tests.
