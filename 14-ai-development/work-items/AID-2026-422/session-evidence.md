---
document_metadata:
  domain: ai-development
  role: work-record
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
        - "14-ai-development/work-items/AID-2026-422/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Session identity and executed-prompt provenance have not been independently established."
    usage_status: Active
    modification_status: Active-Modified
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
    canonical_scope: "Design-decision session identity, input/output provenance, and documentation evidence for AID-2026-422."
    canonical_scope_id: "ai-development/aid-2026-422-session-evidence"
    canonical_scope_keywords:
      - "AID-2026-422"
      - "EventStore::accept"
      - "design decision session"
      - "session evidence"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# Session role / use case

Design-decision session for AID-2026-422: determine the smallest
architectural change that makes authorization before durable Event
acceptance a general acceptance-boundary invariant.

This is a documentation-only session. It does not implement the
selected design.

# Actual AI input

The task specification is preserved in `prompt-v1.md`.

It supplied the measured current behavior of `EventStore::accept`,
the SQLite probe observations, the reported authorization integration
gap, the measured production ingress and implementation counts, and
the four candidate designs.

The requested decision was to compare the candidates against the
invariant that an Event must not become durably accepted unless the
acceptance operation has established that an authenticated principal
is authorized to emit into the relevant scope.

The existing design decision record is preserved at:

`14-ai-development/work-items/AID-2026-422/design-decision-record.md`

That record is final for this task and is not rewritten by this
session-evidence document.

The implementing AI session identity is NOT_RECORDED.
The authenticity and completeness of the original platform input are
not independently established.

# AI-visible output

The existing decision record selects:

- An authorization-aware `EventStore::accept` contract.
- An injected authorization authority.
- Trusted per-call principal and authorization context.
- Authorization validation before durable persistence.
- Fail-closed behavior when authorization cannot be established.
- Removal or fail-closed treatment of any legacy unauthenticated
  acceptance path capable of persistence.

The decision rejects a CLI-only guard as the final security boundary
and rejects a parallel authorized method while an unauthenticated
persistence path remains operational.

The decision separately identifies compilation cost and semantic
migration cost and avoids automatically expanding an acceptance-only
change to the 105 measured `read_*` call sites.

The decision leaves authentication protocol details, capability
format, multi-scope policy, replay/backfill handling, read
authorization, performance, and compatibility scheduling open.

# Execution evidence

The operator supplied the following probe command and results:

`cargo test -p memory-event-store-sqlite -- --nocapture`

Reported exit code: 0.

Reported results:

- Library unit tests: 28 passed, compared with 27 before the probe.
- Integration binaries: 5, 2, and 6 tests passed respectively.
- Doc-tests: 0 tests.
- `INTERSECTION_ONLY`: accepted.
- `DISJOINT_SCOPE`: rejected with `ScopeMismatch`.
- `PRODUCER_IDENTITY`: distinct caller-supplied producer identities
  accepted into the same scope.
- `PRODUCTION_SHAPE`: identical declared and caller-supplied scope
  sets accepted.

These are supplied execution results, not independently reproduced
results of this documentation-only session.

# Execution boundary

No production implementation was performed.

No production source code was changed.

No test was added, removed, or modified by this design-decision
deliverable.

No workflow was changed.

The supplied probe evidence is historical input to the decision,
not a test execution claimed by this session.

# Provenance and review status

`implementing_ai_session` is `NOT_RECORDED`.

`executed_prompt_provenance` is `NOT_VERIFIED`.

`session_reference_status` is `NOT_RECORDED`.

No independent review has been performed.

No independent reviewer identity is assigned.

No Owner acceptance is asserted.

**Issue #1134 remains OPEN.**

**Status: DESIGN DECISION RECORDED — IMPLEMENTATION NOT PERFORMED.**
