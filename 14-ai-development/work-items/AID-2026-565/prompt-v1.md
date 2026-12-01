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

# AID-2026-565 — M1 MA job.terminal acceptance tests

Prompt ID: `AIMB-MA-JOB-TERMINAL-EVENT-2026-003`

## Objective

Add a focused integration-test file at:

`crates/brain-cli/tests/ma_job_terminal_event.rs`

The file must contain exactly four focused tests covering the existing MA `job.terminal` event mapping and `EventStore::accept()` idempotent acceptance behavior.

## Authoritative baseline

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `main`
- Base commit: `6d2090fbbc3f3887e4d14fb3d207c5f82781dc11`
- Authorization and tracking Issue: #1944
- Work Item: `AID-2026-565`

Before writing tests, inspect the implementation and existing test conventions at the pinned base. Derive event fields, constructors, expected values, and API usage from the source code. Do not invent event fields, types, serialization rules, or behavior that the source contract does not establish.

## Required test coverage

Implement four tests in the target file:

1. **Terminal event mapping:** exercise the existing MA `job.terminal` mapping path and assert that the resulting event is the expected terminal event according to the current source contract.
2. **Mapped event data:** assert that the mapping preserves the relevant source event data in the corresponding event fields. Determine the exact fields and expected values from the implementation at the pinned base.
3. **First acceptance:** pass the mapped event through `EventStore::accept()` and assert the successful first-acceptance result and persisted/observable state using the existing API.
4. **Duplicate acceptance:** submit the same logical event again through `EventStore::accept()` and assert the existing idempotency contract. Assert the observable result and stored state; do not infer an unprovided return-value convention.

## Scope boundaries

- Add only `crates/brain-cli/tests/ma_job_terminal_event.rs`.
- Add exactly four focused tests.
- Do not modify production source files.
- Do not modify `EventStore` implementation, schema, migrations, or production behavior.
- Do not change unrelated tests, fixtures, workflows, governance scripts, manifests, or documentation.
- Do not take ownership of AID-2026-550 or AID-2026-545.
- Do not expand the work beyond MA `job.terminal` event mapping and `EventStore::accept()` idempotent acceptance.

If the pinned source does not expose the necessary behavior or test seams, stop and report the exact missing seam. Do not broaden scope or modify production code to create one.

## Validation

Run the narrowest relevant Rust test command first, then the repository-prescribed formatting and validation commands applicable to the changed file. Record the exact commands, exit codes, and results. Do not report a test as passing unless it was executed against the candidate tree.

## Required evidence and closeout

The implementation author must record:

- The exact base SHA and resulting candidate commit SHA.
- The four test names and the behavior each verifies.
- Exact test commands, exit codes, and output summaries.
- Any limitations or unavailable test evidence.
- The prompt SHA-256, byte count, and Git blob SHA derived from the exact committed prompt bytes.

Independent review must evaluate the exact candidate head and its test evidence. Acceptance remains pending until the designated acceptance authority records an explicit decision.

## Completion constraints

A passing test run is necessary but not sufficient for completion. Do not claim independent review, Owner acceptance, or final acceptance unless the corresponding evidence is recorded. Do not alter this prompt after its digest and blob identity have been pinned; any authorized prompt change requires a new immutable prompt version and corresponding digest update.
