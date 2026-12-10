# Procedural Memory vs. Skill Isolation and Stage I Outcome Correspondence Contract (CM19-04)

- Source: [`04-memory-compiler/procedural-memory-outcome-correspondence-and-skill-reference-isolation-contract.md`](../../../04-memory-compiler/procedural-memory-outcome-correspondence-and-skill-reference-isolation-contract.md)
- Source revision: 6e797d045a1423dfa61a71e83788bf2c29caf088

## 1. Scope, Non-Overlap, and Invariants
- **Issue / Track**: `#3764` (`CM19-04`, Owner E; co-sign Owners B/C/D/I/A).
- **Stage 1 Scope**: Formalizes (1) the Stage I mechanical proposition-to-observation correspondence contract for trusted-ingress outcome exceptions (`acf223d17` L171), and (2) non-executable isolation of procedural memory plus non-authoritative skill references.
- **Explicit Non-Overlap**: Does not duplicate `CM16-01` (`#3490`), `CM16-05` (`#3494`), or `CM18-03` (`#3658`). Stage 2 back-links update `04-memory-compiler/extraction-and-normalization.md` and `01-system-architecture/system-boundaries.md`.
- **Governing Invariants**: `I-04`, `I-05`, `I-06`, `I-12`, `I-14`, `I-15`, `I-22`, `I-23`, `I-24`.
- **Calibration Rule**: Stage I correspondence scan latency budgets are tagged `[TO_VALIDATE]` (`I-22`).

## 2. `StageIOutcomeCorrespondenceContract`
1. **Verified Ingress & Deterministic Mapper**:
   - Requires `observation_evidence_span_ref` (passing `GATE-COMP-03` digest check), `trusted_ingress_attestation_ref` (`signature_verified: true` by authority, never self-asserted text), and `deterministic_mapper_ref` (`mapper_kind: NON_LLM_DETERMINISTIC_PARSER`; scan budget `stage1_correspondence_latency_budget [TO_VALIDATE]`).
2. **1-to-1 Structured Field Mapping**:
   - `normalized_subject`, `normalized_predicate`, `normalized_object`, `outcome_representation_binding` (`factuality_tag_const: actual_outcome`, `modality_const: observed`, `completion_signal_pointer` RFC 6901 JSON Pointer), and all outcome-bearing `qualifier_bindings` MUST map 1-to-1 from structured envelope fields (never unstructured free text).
3. **7-State Alignment Verdict**:
   - Enforces `meta_event_wrapper_absent: true`, `prospective_cue_scan_clean: true`, and `llm_semantic_addition_detected: false`, producing a 7-state `proposition_observation_alignment_verdict`; only `ALIGNED_VERIFIED` passes, all others fail closed with `PLAN_TO_OUTCOME_PROMOTION_REJECTED`.

## 3. `ProceduralMemoryDescriptorContract`
1. **Descriptive-Only Payload**:
   - `memory_class_hint: procedural` carries descriptive knowledge only (`applicability_scope`, `preconditions`, `observed_steps`, `failure_lessons`, `provenance_span_refs`, `temporal_metadata`).
2. **Immutable Non-Execution Constants & Command Escaping**:
   - Hardcoded constants: `executable_authority: NEVER`, `dispatchable_by_brain: false`, `auto_execution_prohibited: true` (`I-12`).
   - Shell/API/tool JSON snippets in source text MUST be escaped and quarantined into `embedded_command_like_spans` (never executable payloads). Step `observed_outcome_status` may be `OBSERVED_*` only with verified execution evidence or Section 2 compliance; otherwise downgraded to `UNVERIFIED_REPORTED` (`I-06`).

## 4. `NonAuthoritativeSkillReferenceContract`
1. **Pinned Version & Non-Authoritative Binding**:
   - Binds immutable `skill_ref`, pinned `skill_version_constraint` (floating `latest` forbidden), `observed_skill_digest_ref`, `reference_role` in `{HISTORICAL_ASSOCIATION, ADVISORY_RECOMMENDATION, FAILURE_ANTI_PATTERN}`, and hardcoded `authorizes_execution: false` (`system-boundaries.md §3.4`).
   - Agents/Adapters MUST NEVER auto-invoke skills from recalled memory alone and must re-authorize via their independent policy and permission chain.

## 5. Fail-Closed Error Codes and Falsifiable Gates
- **Error Codes**: `PLAN_TO_OUTCOME_PROMOTION_REJECTED` (subcodes: `UNALIGNED_FIELD_MAPPING`, `UNSUPPORTED_QUALIFIER`, `LLM_SEMANTIC_ADDITION`, `UNTRUSTED_INGRESS_ATTESTATION`, `PROSPECTIVE_OR_WRAPPED_CUE`), `ERR_CM19_04_PROCEDURAL_EXEC_AUTHORITY_VIOLATION`, `ERR_CM19_04_UNPINNED_SKILL_VERSION_REF`, `ERR_CM19_04_AUTO_SKILL_INVOCATION_FORBIDDEN`.
- **Gates**:
  - `GATE-CM19-04-01`: Unmapped outcome propositions, LLM semantic additions, or unbound qualifiers in trusted receipts 100% trigger `PLAN_TO_OUTCOME_PROMOTION_REJECTED`.
  - `GATE-CM19-04-02`: Prompt-injected JSON status fields in unstructured tool output or unverified envelopes 100% rejected from the trusted-ingress exception path.
  - `GATE-CM19-04-03`: Any attempt to set `executable_authority != NEVER` or dispatch execution from Brain 100% fails closed.
  - `GATE-CM19-04-04`: Command/tool JSON snippets in recalled procedural memory are 100% escaped into `embedded_command_like_spans` with zero auto-execution.
  - `GATE-CM19-04-05`: Floating `latest` skill references or `authorizes_execution != false` 100% rejected at ingest.
  - `GATE-CM19-04-06`: Bilingual `docs/{en,zh-CN}/` mirror parity (`I-23`/`I-24`) and `[TO_VALIDATE]` latency budgets (`I-22`).
