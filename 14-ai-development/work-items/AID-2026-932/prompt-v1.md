---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Executed prompt snapshot

The work item was authored in one request. The request asked for a single new module in
`crates/memory-runtime`, with these binding constraints, verbatim:

- New file `crates/memory-runtime/src/forget_fence_activation.rs`, no change to existing public
  signatures, no dependency outside `memory-domain`, no I/O, no clock, no network.
- The activation decision MUST fail closed when the applicable schema artifact lacks
  `$defs/forgetFenceGeneration` or its currentness proof.
- A generation that does not match the requested fence MUST be rejected.
- An unestablished authority ordering MUST be reported as unknown, and currentness MUST NOT be
  inferred from namespace or numeric ordering of generations.
- Delivery limit: 250 lines including tests, at least five tests covering the three fail-closed
  situations.

The delivered module and its test list are recorded in `manifest.yaml` and `session-evidence.md`.
