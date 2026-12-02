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

- Pick a crate and gap not already occupied by an open pull request. The following surfaces were
  declared occupied: memory-storage-sqlite, memory-authorization, memory-domain, memory-context,
  brain-cli, memory-runtime, memory-event-store, memory-compiler.
- Allowed candidate crates were limited to bmcp-protocol, bmcp-server, agent-integration,
  memory-store and memory-storage.
- Prefer pure logic; no new dependency; do not change existing public signatures, CI, checkers or
  memory-domain.
- New file at most 250 lines including tests, at least five unit tests covering the normal path and
  at least two fail-closed paths.
