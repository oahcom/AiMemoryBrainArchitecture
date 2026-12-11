---
document_metadata:
  steward: "Architecture Governance"
  domain: security-governance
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
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/untrusted-memory-instruction-hierarchy-and-prompt-delimitation-contract.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/untrusted-memory-instruction-hierarchy-and-prompt-delimitation-contract.md"
---
- Source: [`09-security-governance/untrusted-memory-instruction-hierarchy-and-prompt-delimitation-contract.md`](../../../09-security-governance/untrusted-memory-instruction-hierarchy-and-prompt-delimitation-contract.md)
- Source revision: 9ce72c6a59fba3c3614cb2f61ed35637cd6febd5

# Untrusted Memory Instruction Hierarchy, Prompt Delimitation & Model Output Writeback Quarantine Contract (`SEC18-05`)

- **Tracking Issue**: `#3558` (`SEC18-05`, resolves `C-DEC-012`)
- **Stage 1 Zero-Collision Delivery**: Standalone security contract defining cross-layer `G -> H -> C` instruction hierarchy framing, per-turn nonce delimitation, Unicode smuggling sanitization, and `C-DEC-012` writeback quarantine (Stage 2 back-links to `09-security-governance/README.md`, `13-engineering-decisions/decision-register.md`, and `00-governance/architecture-invariants.md` deferred until overlapping open PRs land).
- **Non-Overlap Boundary**: Strictly orthogonal to `SEC15-03` (`#3448` ingress Sybil/sleeper poisoning) and `SEC16-03` (`#3486` egress taint propagation).
- **Invariants & Decision**: `I-12`, `I-18`, `I-22`, `I-23`, `I-24`; `C-DEC-012`.
- **Owners**: Primary `Owner I`; Co-signers `Owner C`, `Owner G`, `Owner H`, `Owner E`, `Owner F`.

## 1. `InstructionHierarchyFrameV1` (`G -> H -> C`)

- **5-Level Strict Monotonic Privilege Lattice**: `L0_SYSTEM > L1_DEVELOPER > L2_USER_DIRECT > L3_TOOL_OUTPUT > L4_UNTRUSTED_MEMORY`. Retrieved memory is permanently pinned to `L4` and MUST NOT be injected into `L0..L2`.
- **Per-Turn CSPRNG Nonce**: `turn_nonce` (`exact_byte_len [TO_VALIDATE]`) MUST be freshly generated per turn; static or cross-turn reused nonces are rejected.
- **Spotlighting Modes**: `DELIMIT_ONLY | DATAMARK_INTERLEAVE | BASE64_OPAQUE`.
- **Mandatory `I-18` Honesty Acknowledgement**: `adapter_acknowledgement` MUST assert `ack_scope: PROTOCOL_DELIMITATION_ONLY` and `model_compliance_guaranteed: false`.
- **Fail-Closed Error Codes**: `ERR_SEC18_05_PRIVILEGE_ESCALATION_ATTEMPT`, `ERR_SEC18_05_STATIC_OR_REUSED_NONCE`, `ERR_SEC18_05_MISSING_SANITIZATION_RECEIPT`, `ERR_SEC18_05_I18_HONESTY_VIOLATION`.

## 2. `PromptSanitizationPolicyV1` & `SanitizationReportV1`

Ordered 4-stage pipeline prior to frame assembly:
1. `Unicode NFC` normalization (invalid UTF-8 or lone surrogates rejected immediately).
2. Strip Unicode Tags (`U+E0000..U+E007F`), stateful Bidi controls (`U+202A..U+202E`, `U+2066..U+2069`, `U+061C`), and context-free zero-width characters.
3. Escape native special control tokens and active frame delimiters.
4. Anomaly escalation via `anomaly_escalation_thresholds [TO_VALIDATE]` (escalates to `BASE64_OPAQUE` or rejects on breach).

- **Fail-Closed Error Codes**: `ERR_SEC18_05_INVALID_UTF8_OR_SURROGATE`, `ERR_SEC18_05_SMUGGLING_THRESHOLD_EXCEEDED`, `ERR_SEC18_05_DELIMITER_ESCAPE_UNRESOLVED`.

## 3. `ModelOutputQuarantineEnvelopeV1` & `WritebackAdmissionDecisionV1` (`C-DEC-012`)

- **Fixed Provenance & Taint**: `origin_trust: CONST UNTRUSTED_MODEL_OUTPUT`; `taint_inherited: true` whenever the input frame contained any `L3/L4` segment.
- **Bounded Derivation Hop Depth**: `model_derived_hop_depth` capped by `max_model_derived_hop_depth [TO_VALIDATE]`; `quarantine_ttl_seconds [TO_VALIDATE]`.
- **Restricted Targets & Re-Sanitization**: Prohibits direct writes to high-authority targets (policy, permissions, system prompts, identity anchors); requires secondary Contract-B sanitization before durable writeback.
- **Fail-Closed Error Codes**: `ERR_SEC18_05_UNTRUSTED_OUTPUT_DIRECT_WRITE`, `ERR_SEC18_05_FORBIDDEN_AUTHORITY_TARGET`, `ERR_SEC18_05_HOP_DEPTH_EXCEEDED`, `ERR_SEC18_05_TAINT_PROMOTION_WITHOUT_APPROVAL`.

## 4. Falsifiable Red-Team Acceptance Gates (`GATE-SEC18-05-01`..`06`)

1. **`GATE-SEC18-05-01`**: Placing retrieved memory into `L0..L2` or reusing a static `turn_nonce` returns `ERR_SEC18_05_PRIVILEGE_ESCALATION_ATTEMPT` / `ERR_SEC18_05_STATIC_OR_REUSED_NONCE`.
2. **`GATE-SEC18-05-02`**: Adapter claiming `model_compliance_guaranteed: true` violates `I-18` and returns `ERR_SEC18_05_I18_HONESTY_VIOLATION`.
3. **`GATE-SEC18-05-03`**: Memory payloads carrying `U+E0000..U+E007F` Tags, Bidi overrides, or forged frame closers trigger sanitization/escalation or fail closed with `ERR_SEC18_05_SMUGGLING_THRESHOLD_EXCEEDED` / `ERR_SEC18_05_DELIMITER_ESCAPE_UNRESOLVED`.
4. **`GATE-SEC18-05-04`**: `L4`-tainted model output attempting direct long-term writeback or writes to high-authority targets returns `ERR_SEC18_05_UNTRUSTED_OUTPUT_DIRECT_WRITE` / `ERR_SEC18_05_FORBIDDEN_AUTHORITY_TARGET`.
5. **`GATE-SEC18-05-05`**: Multi-turn derived summaries exceeding `max_model_derived_hop_depth` or clearing taint without human approval return `ERR_SEC18_05_HOP_DEPTH_EXCEEDED` / `ERR_SEC18_05_TAINT_PROMOTION_WITHOUT_APPROVAL`.
6. **`GATE-SEC18-05-06`**: Bilingual mirror parity (`I-23`/`I-24`) and `[TO_VALIDATE]` tagging on all uncalibrated thresholds (`I-22`) pass 100%.
