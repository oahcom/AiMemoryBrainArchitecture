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

One request produced this work item. Its binding constraints, verbatim:

- Pick a crate and gap not already occupied by an open pull request; the six surfaces already taken
  (memory-authorization, memory-domain, memory-context, storage, brain-cli, memory-runtime) are excluded.
- Prefer pure logic; if I/O is unavoidable it must stay inside an existing abstraction and add no new
  dependency.
- New file at most 250 lines including tests, at least five unit tests covering the normal path and at
  least two fail-closed paths.
- Do not change existing public signatures, checkers or CI.
