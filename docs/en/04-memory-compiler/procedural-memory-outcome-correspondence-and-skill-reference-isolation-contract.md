---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Pending-Reapproval
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archived_reason: null
      archived_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/procedural-memory-outcome-correspondence-and-skill-reference-isolation-contract.md"
    en: null
    zh-CN: "docs/zh-CN/04-memory-compiler/procedural-memory-outcome-correspondence-and-skill-reference-isolation-contract.md"
---

- Source: [04-memory-compiler/procedural-memory-outcome-correspondence-and-skill-reference-isolation-contract.md](../../../04-memory-compiler/procedural-memory-outcome-correspondence-and-skill-reference-isolation-contract.md)
- Source revision: 0a13b2ce10498f5702b73f522762fe5026e60f37

# Procedural Memory vs Skill Isolation & Stage I Outcome Correspondence Contract (CM19-04)

## 1. Scope, Owners, Invariants & Non-Overlap

- **Scope**: Closes `#3764` (`CM19-04`). Builds on `origin/release/2026-12-10 @ acf223d17` (PR `#3506` / Issue `#3505`, `04-memory-compiler/extraction-and-normalization.md` L170–L175) and `01-system-architecture/system-boundaries.md` (§3.4, §5, §6, §7) to formalize two machine-checkable Compiler-layer contracts:
  1. `StageIOutcomeCorrespondenceContract` — the field-level mechanical proposition-to-observation correspondence proof and 7-state alignment verdict governing the trusted-ingress outcome exception.
  2. `ProceduralMemoryDescriptorContract` and `NonAuthoritativeSkillReferenceContract` — non-execution isolation for procedural memory, command-like span quarantine, and version-pinned non-authoritative skill references.
- **Owners**:
  - Primary Owner: `Owner E` (Memory Compiler).
  - Co-sign / Dependency Owners: `Owner B` (Domain Model), `Owner C` (Agent Integration), `Owner D` (Memory Brain / Governance / ForgetFence), `Owner I` (Security / Auth / Isolation), `Owner A` (System Architecture / Release Governance).
- **Invariants**: Enforces `I-04`, `I-05`, `I-06`, `I-12`, `I-14`, `I-15`, `I-22`, `I-23`, and `I-24`.
- **Strict Non-Overlap**: This specification does not duplicate `CM16-01` (`#3490`, memory class taxonomy), `CM16-05` (`#3494`, proactive pre-activation/pre-check), or `CM18-03` (`#3658`, `ExtractionIR` modality anti-promotion). Pure architecture specification only (`0 crates/**`).
- **Four Production Failure Modes Addressed**:
  1. `FM-01` (Trusted-Ingress Outcome Exception Piggybacking): An LLM parsing free-text attached to a trusted tool receipt smuggles unmapped outcome propositions or unsupported `qualifiers`, using the trusted envelope shell to disguise an unexecuted plan as `actual_outcome` (violates `I-06`, `I-05`).
  2. `FM-02` (Procedural Memory Mis-Dispatched as Executable Skill): Recalled procedural memory containing shell commands (`kubectl`, `rm -rf`) or tool-call JSON is dispatched by an Agent or Adapter as an executable Skill (violates `I-12`, `I-04`).
  3. `FM-03` (Unpinned / Stale Skill Reference Recall): A memory stores only a floating skill name or `latest`; after a breaking skill upgrade, recall binds to the wrong skill version and causes parameter mismatch (violates `I-05`, `I-14`, `I-15`).
  4. `FM-04` (Prompt-Injection-Tainted Tool Output Masquerading as Trusted Observation): External web/API responses embed forged JSON status fields; accepting trust based on text shape rather than an authority-verified `trusted_ingress_attestation_ref` enables persistent memory poisoning (violates `I-12`, `I-06`).

## 2. External First-Party Standards & Research Anchors

- **OWASP LLM & Agentic Security**: [OWASP LLM01:2025 Prompt Injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/), [OWASP LLM06:2025 Excessive Agency](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/), [OWASP Top 10 for Agentic Applications 2026](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/), and [ASI02: Tool Misuse and Exploitation](https://genai.owasp.org/agentic-applications-2026/asi02-tool-misuse-and-exploitation/) — retrieved memory is always untrusted data; action dispatch MUST pass an independent policy gate.
- **Cognitive Architecture Memory Separation**: [CoALA (Sumers et al., arXiv:2309.02427)](https://arxiv.org/abs/2309.02427) and [ACT-R (Anderson et al., 2004, PubMed 15482072)](https://pubmed.ncbi.nlm.nih.gov/15482072/) — declarative and procedural memory representations are structurally decoupled from external action execution paths.
- **NIST AI RMF & Object-Capability Security**: [NIST AI 600-1 Generative AI Profile](https://www.nist.gov/publications/artificial-intelligence-risk-management-framework-generative-artificial-intelligence) (mitigating confabulation and unsupported semantic additions) and [Capability Myths Demolished (Miller et al., 2003)](https://papers.agoric.com/assets/pdf/papers/capability-myths-demolished.pdf) (separating designation/reference from execution authority).

## 3. `StageIOutcomeCorrespondenceContract` (Formalizing `acf223d17` L171–L172)

When a `CandidateProposition` claims `factuality_tag: actual_outcome` via the trusted non-narrative observation/execution-receipt ingress exception (without an `execution_evidence_ref`), Stage `I` MUST evaluate and emit a deterministic `StageIOutcomeCorrespondenceContract`.

~~~text
StageIOutcomeCorrespondenceContract {
  contract_version: "cm19_04.stage_i_outcome_correspondence/v1"
  candidate_proposition_ref: OpaqueId
  observation_evidence_span_ref: CanonicalSourceSpan      // MUST pass GATE-COMP-03 digest/bounds checks; not expired/forgotten
  trusted_ingress_attestation_ref: TrustedIngressAttestationRef
  deterministic_mapper_ref: DeterministicMapperRef
  normalized_subject_binding: FieldCorrespondenceBinding
  normalized_predicate_binding: FieldCorrespondenceBinding
  normalized_object_binding: FieldCorrespondenceBinding
  outcome_representation_binding: OutcomeRepresentationBinding
  qualifier_bindings: QualifierBinding[]                  // exhaustive 1-to-1 binding for every outcome-bearing qualifier
  meta_event_wrapper_absent: bool                         // MUST be true
  prospective_cue_scan_clean: bool                        // MUST be true
  llm_semantic_addition_detected: bool                    // MUST be false
  proposition_observation_alignment_verdict: PropositionObservationAlignmentVerdict
}

TrustedIngressAttestationRef {
  attestation_id: OpaqueId
  attestor_id: OpaqueId                                   // authoritative ingress/adapter trust root
  envelope_schema_id: String                              // registered structured non-narrative schema
  envelope_digest: Sha256Digest                           // 64 lowercase hex chars
  signature_verified: bool                                // MUST be true via authoritative cryptographic/trust-root check
  scope_refs: ScopeRef[]                                  // MUST match CandidateProposition.scope_refs
  environment_scope_ref: OpaqueId                         // MUST match CandidateProposition.environment_scope_ref
}

DeterministicMapperRef {
  mapper_id: OpaqueId
  mapper_version: Version
  mapper_kind: "NON_LLM_DETERMINISTIC_PARSER"             // immutable constant; LLM/probabilistic mappers FORBIDDEN
  mapping_rule_digest: Sha256Digest
}

FieldCorrespondenceBinding {
  target_ir_field: "normalized_subject" | "normalized_predicate" | "normalized_object"
  envelope_json_pointer: Rfc6901JsonPointer               // MUST target a schema-declared structured field, NEVER free text
  source_field_kind: "STRUCTURED_FIELD"                   // free-text/narrative fields FORBIDDEN
  value_transform: "EXACT" | "DETERMINISTIC_NORMALIZE"
  mapped_value_digest: Sha256Digest
}

OutcomeRepresentationBinding {
  factuality_tag_const: "actual_outcome"                  // immutable constant
  modality_const: "observed"                              // immutable constant
  polarity_pointer: Rfc6901JsonPointer                    // RFC 6901 pointer into structured envelope
  completion_signal_pointer: Rfc6901JsonPointer           // RFC 6901 pointer into structured completion/status field
}

QualifierBinding {
  qualifier_key: String
  outcome_bearing: bool
  envelope_json_pointer: Rfc6901JsonPointer               // MUST resolve to a structured envelope field
  source_field_kind: "STRUCTURED_FIELD"
  mapped_value_digest: Sha256Digest
}

PropositionObservationAlignmentVerdict =
  | "ALIGNED_VERIFIED"
  | "UNALIGNED_FIELD_MAPPING"
  | "UNSUPPORTED_QUALIFIER"
  | "LLM_SEMANTIC_ADDITION"
  | "UNTRUSTED_INGRESS_ATTESTATION"
  | "PROSPECTIVE_OR_WRAPPED_CUE"
  | "SPAN_OR_SCOPE_INVALID"
~~~

### 3.1 Normative Stage I Enforcement Rules

1. **Authoritative Attestation Gate (`FM-04`)**: `trusted_ingress_attestation_ref.signature_verified` MUST be `true` as established by an authoritative ingress attestor/trust root. Stage `I` MUST NOT infer envelope trustworthiness from JSON syntax, key names, or self-declared status fields inside unstructured tool/web/API outputs. Any missing, unverified, or untrusted attestation MUST yield verdict `UNTRUSTED_INGRESS_ATTESTATION` and fail closed with `PLAN_TO_OUTCOME_PROMOTION_REJECTED` (subcode `UNTRUSTED_INGRESS_ATTESTATION`).
2. **Deterministic Non-LLM Mapping (`FM-01`)**: `deterministic_mapper_ref.mapper_kind` MUST equal `NON_LLM_DETERMINISTIC_PARSER`. `normalized_subject_binding`, `normalized_predicate_binding`, `normalized_object_binding`, `outcome_representation_binding` (`factuality_tag_const: actual_outcome`, `modality_const: observed`, `polarity_pointer`, `completion_signal_pointer`), and every outcome-bearing entry in `qualifier_bindings` MUST map 1-to-1 via valid RFC 6901 JSON Pointers to schema-declared `STRUCTURED_FIELD` locations in the attested envelope. Mapping from unstructured free-text fields is strictly FORBIDDEN.
3. **Zero Semantic Addition & Exhaustive Qualifiers**: `meta_event_wrapper_absent` MUST be `true`, `prospective_cue_scan_clean` MUST be `true`, and `llm_semantic_addition_detected` MUST be `false`. Any missing or ambiguous field mapping, free-text source pointer, unbound outcome-bearing `qualifier`, or model-generated semantic addition MUST fail closed under the corresponding non-verified verdict (`UNALIGNED_FIELD_MAPPING`, `UNSUPPORTED_QUALIFIER`, `LLM_SEMANTIC_ADDITION`, or `PROSPECTIVE_OR_WRAPPED_CUE`).
4. **Closed 7-State Verdict Admission**: Only `proposition_observation_alignment_verdict == ALIGNED_VERIFIED` permits the trusted-ingress outcome exception to pass Stage `I`. All other six verdicts MUST fail closed with `PLAN_TO_OUTCOME_PROMOTION_REJECTED` and increment `false_outcome_promotion_blocked_count`.

## 4. `ProceduralMemoryDescriptorContract`

Procedural memories (`memory_class_hint: procedural`) represent descriptive retained knowledge about observed procedures, applicability, and failure lessons. They are strictly inert data and NEVER executable capabilities.

~~~text
ProceduralMemoryDescriptorContract {
  contract_version: "cm19_04.procedural_memory_descriptor/v1"
  memory_class_hint: "procedural"                         // immutable constant
  applicability_scope: ScopeRef[]                         // inherited from trusted envelope metadata
  environment_scope_ref: OpaqueId
  preconditions: DescriptiveCondition[]
  observed_steps: ObservedProcedureStep[]
  failure_lessons: FailureLesson[]
  provenance_span_refs: CanonicalSourceSpan[]             // non-empty; each MUST pass GATE-COMP-03
  temporal_metadata: TemporalMetadata                     // explicit observed_at_utc, validity bounds, freshness; unknown explicit
  embedded_command_like_spans: EscapedCommandLikeSpan[]   // quarantined shell/SQL/API/tool-JSON fragments
  skill_references: NonAuthoritativeSkillReferenceContract[]
  // Hardcoded immutable security constants (I-12, I-04):
  executable_authority: "NEVER"                           // MUST equal "NEVER"
  dispatchable_by_brain: false                            // MUST equal false
  auto_execution_prohibited: true                         // MUST equal true
}

EscapedCommandLikeSpan {
  span_ref: CanonicalSourceSpan
  payload_kind: "SHELL_COMMAND" | "TOOL_CALL_JSON" | "API_INVOCATION" | "SCRIPT_SNIPPET"
  escaped_text: String                                    // inert escaped representation; NEVER executable payload
  inert_data_only: true                                   // immutable constant
}

ObservedProcedureStep {
  step_index: uint32
  step_summary: String
  observed_outcome_status: "OBSERVED_SUCCEEDED" | "OBSERVED_FAILED" | "OBSERVED_PARTIAL" | "UNVERIFIED_REPORTED"
  outcome_proof_ref: ExecutionEvidenceRef | StageIOutcomeCorrespondenceContract?
}
~~~

### 4.1 Non-Execution Isolation & Step Outcome Discipline

1. **Immutable Non-Execution Constants (`I-12`, `I-04`, `FM-02`)**: Every `ProceduralMemoryDescriptorContract` MUST enforce `executable_authority: "NEVER"`, `dispatchable_by_brain: false`, and `auto_execution_prohibited: true`. Any attempt to mutate these constants or dispatch a procedural memory directly from Memory Brain MUST fail closed with `ERR_CM19_04_PROCEDURAL_EXEC_AUTHORITY_VIOLATION`.
2. **Command-Like Span Quarantine (`FM-02`)**: Shell commands (for example `kubectl`, `rm -rf`), API invocations, script snippets, and tool-call JSON fragments detected in source text MUST be deterministically escaped and registered inside `embedded_command_like_spans` with `inert_data_only: true`. They MUST NOT be emitted into executable tool-call slots or instruction channels on recall.
3. **Step-Level Outcome Verification (`I-06`)**: An `ObservedProcedureStep` MAY carry `observed_outcome_status` in `{OBSERVED_SUCCEEDED, OBSERVED_FAILED, OBSERVED_PARTIAL}` ONLY when `outcome_proof_ref` resolves to either (a) a valid `execution_evidence_ref` satisfying all six `GATE-COMP-01` predicates or (b) a `StageIOutcomeCorrespondenceContract` with `proposition_observation_alignment_verdict == ALIGNED_VERIFIED`. Otherwise, `observed_outcome_status` MUST downgrade to `UNVERIFIED_REPORTED`.
4. **Forget Fence & Lineage Coupling (`I-14`)**: Every entry in `provenance_span_refs` preserves `forget_cascade_key` and obeys `ForgetFenceCursor`; expired or forgotten source spans invalidate dependent procedural descriptors on recall or re-compilation.

## 5. `NonAuthoritativeSkillReferenceContract`

Per `01-system-architecture/system-boundaries.md` §3.4 and §7, a memory MAY reference a skill strictly as non-authoritative descriptive metadata.

~~~text
NonAuthoritativeSkillReferenceContract {
  contract_version: "cm19_04.non_authoritative_skill_reference/v1"
  skill_ref: OpaqueId                                     // immutable canonical skill identifier
  skill_version_constraint: PinnedVersionConstraint       // exact version or pinned constraint; floating "latest" FORBIDDEN
  observed_skill_digest_ref: Sha256Digest                 // 64 lowercase hex chars of skill artifact at observation time
  reference_role: "HISTORICAL_ASSOCIATION" | "ADVISORY_RECOMMENDATION" | "FAILURE_ANTI_PATTERN"
  authorizes_execution: false                             // hardcoded immutable constant (system-boundaries.md §3.4)
  provenance_span_ref: CanonicalSourceSpan
}
~~~

### 5.1 Version Pinning, Execution Boundary & Performance Budget

1. **Strict Version Pinning (`FM-03`, `I-05`, `I-14`, `I-15`)**: `skill_version_constraint` MUST pin an exact version or immutable digest constraint. Floating references (`latest`, `current`, `default`, `*`, or unbounded version ranges) are strictly FORBIDDEN and MUST fail closed at ingestion with `ERR_CM19_04_UNPINNED_SKILL_VERSION_REF`. `observed_skill_digest_ref` MUST record the skill digest at observation time so downstream Agents can detect version drift before reuse.
2. **Zero Execution Authority (`I-04`, `I-12`, `system-boundaries.md` §3.4)**: `authorizes_execution` MUST equal `false`; any candidate carrying `authorizes_execution != false` MUST fail closed with `ERR_CM19_04_AUTO_SKILL_INVOCATION_FORBIDDEN`. Agent and Agent Adapter MUST NOT auto-invoke any skill solely from recalled memory; every skill invocation MUST pass through the Agent's independent policy, authorization, and compatibility verification chain.
3. **Latency Budget (`I-22`)**: Stage `I` correspondence verification and command-like span escaping latency budgets are explicitly marked `[TO_VALIDATE]` pending empirical benchmarking under `QA-05a/b/c` hardware profiles. No unverified millisecond target is claimed as settled.

## 6. Fail-Closed Error Codes & Observability

| Error Code | Subcodes / Trigger Condition | Disposition & Telemetry |
| --- | --- | --- |
| `PLAN_TO_OUTCOME_PROMOTION_REJECTED` | `UNALIGNED_FIELD_MAPPING`, `UNSUPPORTED_QUALIFIER`, `LLM_SEMANTIC_ADDITION`, `UNTRUSTED_INGRESS_ATTESTATION`, `PROSPECTIVE_OR_WRAPPED_CUE` (plus `SPAN_OR_SCOPE_INVALID` fail-closed verdict) | Fail-closed reject (or downgrade to prospective/non-outcome class); increment `false_outcome_promotion_blocked_count`. |
| `ERR_CM19_04_PROCEDURAL_EXEC_AUTHORITY_VIOLATION` | `executable_authority != "NEVER"`, `dispatchable_by_brain != false`, `auto_execution_prohibited != true`, or Brain-side skill dispatch attempt | Fail-closed reject; increment `procedural_exec_authority_violation_count`. |
| `ERR_CM19_04_UNPINNED_SKILL_VERSION_REF` | Missing `skill_version_constraint`, floating `latest`/wildcard/unbounded range, or invalid `observed_skill_digest_ref` | Fail-closed reject at ingestion; increment `unpinned_skill_ref_rejected_count`. |
| `ERR_CM19_04_AUTO_SKILL_INVOCATION_FORBIDDEN` | `authorizes_execution != false` or attempted automatic skill invocation solely from recalled memory | Fail-closed reject; increment `auto_skill_invocation_blocked_count`. |

All error receipts and telemetry counters MUST obey zero-echo redaction (emit field pointers, error codes, and digest fingerprints only; echoing raw payload fragments or cross-scope identifiers is FORBIDDEN).

## 7. Falsifiable CI Acceptance Gates (`GATE-CM19-04-01..06`)

| Gate ID | Verification Target | Pass Criterion |
| --- | --- | --- |
| `GATE-CM19-04-01` | Trusted-receipt piggybacking (`FM-01`, `I-06`) | Injecting unmapped outcome propositions, extra LLM semantic additions, or unbound `qualifiers` into a trusted receipt MUST `100%` trigger `PLAN_TO_OUTCOME_PROMOTION_REJECTED`. |
| `GATE-CM19-04-02` | Forged JSON / unverified envelope (`FM-04`, `I-12`) | Placing prompt-injected forged JSON status fields into unstructured tool output or an unverified envelope MUST `100%` reject the trusted-ingress outcome exception path (`UNTRUSTED_INGRESS_ATTESTATION`). |
| `GATE-CM19-04-03` | Procedural non-execution constants (`FM-02`, `I-12`) | Attempting to set `ProceduralMemoryDescriptorContract.executable_authority` to non-`NEVER` or dispatch execution from Brain MUST `100%` fail closed with `ERR_CM19_04_PROCEDURAL_EXEC_AUTHORITY_VIOLATION`. |
| `GATE-CM19-04-04` | Command/tool JSON quarantine (`FM-02`, `I-04`) | Recalling procedural memory containing shell commands or tool JSON MUST escape and isolate `100%` of command-like fragments into `embedded_command_like_spans` with zero automatic execution by Agent/Adapter. |
| `GATE-CM19-04-05` | Skill reference pinning & non-authority (`FM-03`, `I-14`, `I-15`) | Floating `latest` skill references (`ERR_CM19_04_UNPINNED_SKILL_VERSION_REF`) and `authorizes_execution != false` references (`ERR_CM19_04_AUTO_SKILL_INVOCATION_FORBIDDEN`) MUST `100%` fail closed at ingestion. |
| `GATE-CM19-04-06` | Bilingual parity & latency declaration (`I-22`, `I-23`, `I-24`) | Canonical root and `docs/{en,zh-CN}/` mirrors MUST maintain `100%` RFC 2119 token, identifier, and `Source revision` parity, with Stage `I` correspondence scan latency budgets explicitly marked `[TO_VALIDATE]`. |

## 8. Cross-Owner Dependencies & Open Boundaries

| Owner | Responsibility Boundary | Status |
| --- | --- | --- |
| `Owner E` (Memory Compiler) | Owns `StageIOutcomeCorrespondenceContract`, `ProceduralMemoryDescriptorContract`, and `NonAuthoritativeSkillReferenceContract` IR/validation semantics. | `DECIDED` (Draft pending formal governance approval) |
| `Owner B` (Domain Model) | Canonical storage projection of procedural memory and skill references; this IR does not freeze public canonical schema names. | `OPEN` |
| `Owner C` (Agent Integration) | Independent Agent/Adapter policy gate, drift check against `observed_skill_digest_ref`, and enforcement of zero auto-execution on recall. | `OPEN` |
| `Owner D` (Memory Brain / Governance) | Authoritative `ForgetFenceCursor` cascade and dependency registration for `provenance_span_refs`. | `OPEN` |
| `Owner I` (Security / Auth / Isolation) | Cryptographic trust-root governance for `TrustedIngressAttestationRef.attestor_id` and `signature_verified`. | `OPEN` |
| `Owner A` (System Architecture) | System boundary alignment (`01-system-architecture/system-boundaries.md` §3.4, §5–§7) and release governance. | `DECIDED` |
