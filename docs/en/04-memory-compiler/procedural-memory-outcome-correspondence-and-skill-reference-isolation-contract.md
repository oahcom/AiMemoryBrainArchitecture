---
document_metadata:
  domain: memory-compiler
  role: design-specification
  steward: "Owner E (Primary, Memory Compiler); Owner A/B/C/D/I (Cross-Domain Co-Review)"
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
        - "14-ai-development/work-items/AID-2027-459/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Stage 1 candidate architecture contract for Issue #3764 (CM19-04); Owner adjudication and runtime verification pending (Root blob 4cc439166d8c51b54f43f31f9b452a82a1290e82)."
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
    canonical_scope: "procedural-memory-outcome-correspondence-and-skill-reference-isolation-contract"
    canonical_scope_id: "memory-compiler/procedural-memory-outcome-correspondence-and-skill-reference-isolation-contract"
    canonical_scope_keywords:
      - "cm19-04"
      - "procedural-memory"
      - "skill-isolation"
      - "stage-i-outcome"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/procedural-memory-outcome-correspondence-and-skill-reference-isolation-contract.md"
    zh-CN: "docs/zh-CN/04-memory-compiler/procedural-memory-outcome-correspondence-and-skill-reference-isolation-contract.md"
---

# Procedural Memory vs Skill Isolation and Stage I Outcome Correspondence Contract

- Source: [Normative source specification](../../../04-memory-compiler/procedural-memory-outcome-correspondence-and-skill-reference-isolation-contract.md)
- Source revision: 4cc439166d8c51b54f43f31f9b452a82a1290e82
- Owner: Owner E (Primary, Memory Compiler); Owner A/B/C/D/I (Cross-Domain Co-Review)
- Status: **CANDIDATE (Stage 1 Architecture Contract)** — Tracks Issue `#3764` (`CM19-04`); invariants `I-04`, `I-05`, `I-06`, `I-12`, `I-14`, `I-15`, `I-22`, `I-23`, `I-24`.
- Baseline anchors: `04-memory-compiler/extraction-and-normalization.md`, `01-system-architecture/system-boundaries.md`.

## 1. Scope, Non-Overlap Boundary, and Baseline Anchors

This Stage 1 pure-architecture contract closes the `CM19-04` normative gaps for Issue `#3764` on baseline `origin/release/2026-12-10 @ acf223d17` (invariants `I-04`, `I-05`, `I-06`, `I-12`, `I-14`, `I-15`, `I-22`, `I-23`, `I-24`). It strictly preserves the 24 canonical invariants (`I-01`–`I-24`) and does not modify runtime code (`rust-impl-out-of-scope`) or contested upstream files touched by concurrent open PRs.

- **Non-overlap boundary**: Does not duplicate CM16-01 (#3490 memory taxonomy), CM16-05 (#3494 proactive pre-activation/pre-check), or CM18-03 (#3658 ExtractionIR modality anti-promotion). Focuses exclusively on: (1) formalizing Stage I proposition-observation mechanical correspondence on top of acf223d17; and (2) establishing non-executable isolation and non-authoritative skill reference contracts for procedural memory.

### 1.1 Exact Baseline Gap Anchors

- `04-memory-compiler/extraction-and-normalization.md` L170–L174 (precise edit L171 at `acf223d17`): requires trusted ingress outcome exceptions without `execution_evidence_ref` to pass Stage I non-LLM deterministic mapper validation, but lacks field-level correspondence proof schema, verdict enum, and L300 invariant tracing (`I-04`/`I-06`/`I-12`/`I-14`).
- `01-system-architecture/system-boundaries.md` §3.4 L109–L111 (Skill Library boundary), §5 L172/L178 (memory is always data, never instruction), §6 L186 (prospective fields MUST NOT promote to outcome), §7 L193/L195 (Brain is not a skill execution runtime): prose statements only, lacking machine-checkable compiler-layer procedural memory descriptor and non-authoritative skill reference contracts.

## 2. Production Failure Modes Prevented

1. **FM-01 (Trusted ingress outcome exception smuggling)**: When parsing trusted tool receipts with free text, unmapped outcome propositions or unsupported qualifiers smuggle ungrounded plans into `actual_outcome` inside a trusted envelope (violates `I-06`/`I-05`).
2. **FM-02 (Procedural memory misexecuted as executable skill)**: Recalled procedural memory containing `kubectl`, `rm -rf`, or tool JSON is dispatched by Agent/Adapter as an executable Skill (violates `I-12`/`I-04`).
3. **FM-03 (Unpinned stale skill reference recall)**: Memory stores only a floating name or `latest`, recalling mismatched workflow steps after breaking skill upgrades (violates `I-05`/`I-14`/`I-15`).
4. **FM-04 (Prompt-injected tool output masquerading as trusted observation)**: External web/API responses embed forged JSON status fields; trusting text shape without signature-verified `trusted_ingress_attestation_ref` causes persistent memory poisoning (violates `I-12`/`I-06`).

## 3. Normative Field-Level Contracts

### 3.1 `StageIOutcomeCorrespondenceContract` (Formalizes `acf223d17` L171)

Stage I validation MUST bind `observation_evidence_span_ref` (verified via `GATE-COMP-03` digest check), `trusted_ingress_attestation_ref` (`signature_verified: true`, authoritative signature verification rather than free-text self-attestation), and `deterministic_mapper_ref` (`mapper_kind: NON_LLM_DETERMINISTIC_PARSER`).

`normalized_subject`, `normalized_predicate`, `normalized_object`, `outcome_representation_binding` (`factuality_tag_const: actual_outcome`, `modality_const: observed`, `completion_signal_pointer` RFC 6901 JSON Pointer), and all `qualifier_bindings` MUST map 1-to-1 from structured envelope fields and MUST NOT map from unstructured free-text fields.

The validator MUST enforce `meta_event_wrapper_absent: true`, `prospective_cue_scan_clean: true`, and `llm_semantic_addition_detected: false`, emitting a strict 7-state `proposition_observation_alignment_verdict`; only `ALIGNED_VERIFIED` MAY pass, and all other verdicts MUST reject with `PLAN_TO_OUTCOME_PROMOTION_REJECTED`.

### 3.2 `ProceduralMemoryDescriptorContract`

`memory_class_hint: procedural` MUST carry descriptive knowledge only (`applicability_scope`, `preconditions`, `observed_steps`, `failure_lessons`, `provenance_span_refs`, `temporal_metadata`).

Immutable safety constants MUST be hardcoded: `executable_authority: NEVER`, `dispatchable_by_brain: false`, `auto_execution_prohibited: true` (`I-12`). Any shell/API command snippets in source text MUST be escaped and isolated into `embedded_command_like_spans` and MUST NOT be treated as executable payloads; each step's `observed_outcome_status` MAY be marked `OBSERVED_*` only with verified outcome evidence or §3.1 conformance, otherwise it MUST downgrade to `UNVERIFIED_REPORTED` (`I-06`).

### 3.3 `NonAuthoritativeSkillReferenceContract`

Skill references MUST bind immutable `skill_ref`, exact `skill_version_constraint` (floating `latest` MUST NOT be used), `observed_skill_digest_ref`, `reference_role ∈ {HISTORICAL_ASSOCIATION, ADVISORY_RECOMMENDATION, FAILURE_ANTI_PATTERN}`, and hardcoded `authorizes_execution: false` (`system-boundaries.md §3.4`).

Agent / Adapter MUST NOT automatically invoke skills based solely on memory retrieval results and MUST re-decide through its own independent policy and permission chain. Stage I correspondence scan latency budgets are marked `[TO_VALIDATE]` (`I-22`).

## 4. Fail-Closed Error Codes and Falsifiable Acceptance Gates

- **Canonical error codes**: `PLAN_TO_OUTCOME_PROMOTION_REJECTED`, `ERR_CM19_04_PROCEDURAL_EXEC_AUTHORITY_VIOLATION`, `ERR_CM19_04_UNPINNED_SKILL_VERSION_REF`, `ERR_CM19_04_AUTO_SKILL_INVOCATION_FORBIDDEN`

1. **`GATE-CM19-04-01`**: Injecting unmapped outcome propositions, extra LLM semantic additions, or unbound qualifiers into trusted receipts 100% triggers PLAN_TO_OUTCOME_PROMOTION_REJECTED.
2. **`GATE-CM19-04-02`**: Prompt-injected forged JSON status fields in unstructured tool output or unverified envelopes 100% rejected from trusted ingress exception path.
3. **`GATE-CM19-04-03`**: Attempts to set ProceduralMemoryDescriptorContract executable_authority to non-NEVER or dispatch execution from Brain 100% fail-closed rejected.
4. **`GATE-CM19-04-04`**: When recalling procedural memory containing command/tool JSON, all command snippets are escaped into embedded_command_like_spans with zero auto-execution.
5. **`GATE-CM19-04-05`**: Floating latest skill references or skill references with authorizes_execution != false 100% rejected from admission.
6. **`GATE-CM19-04-06`**: Stage 1 spec & docs/{en,zh-CN}/ mirrors satisfy I-23/I-24; latency budgets marked [TO_VALIDATE] per I-22.

## 5. External Authoritative References

- [OWASP LLM01:2025 Prompt Injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/)
- [OWASP LLM06:2025 Excessive Agency](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/)
- [OWASP Top 10 for Agentic Applications 2026](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/)
- [OWASP ASI02: Tool Misuse and Exploitation](https://genai.owasp.org/agentic-applications-2026/asi02-tool-misuse-and-exploitation/)
- [CoALA (Sumers et al., arXiv:2309.02427)](https://arxiv.org/abs/2309.02427)
- [ACT-R (Anderson et al., 2004, PubMed 15482072)](https://pubmed.ncbi.nlm.nih.gov/15482072/)
- [NIST AI 600-1 Generative AI Profile](https://www.nist.gov/publications/artificial-intelligence-risk-management-framework-generative-artificial-intelligence)
- [Capability Myths Demolished (Miller et al., 2003)](https://papers.agoric.com/assets/pdf/papers/capability-myths-demolished.pdf)
