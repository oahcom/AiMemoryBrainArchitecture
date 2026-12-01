---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "Task snapshot records the authorized scope and the coordinator-reported local measurements. Original platform-transmitted prompt bytes and provenance are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-716 - TAB-G1..G5 freeze gates as executable Rust assertions

Repository: `oahcom/AiMemoryBrainArchitecture`
Pull request: pending
Branch: `test/tab-g-acceptance-gates`
Assigned baseline: `main` at `d448fd6f657c70e6748870745848e81989e65983`
Date: 2026-12-01

## Assignment

Turn the frozen TAB-G1..TAB-G5 gate definitions in
`13-engineering-decisions/technology-architecture-blueprint.md` (lines 753-793) into
executable Rust assertions in a new file `crates/brain-cli/tests/tab_g_acceptance_gates.rs`.

## Implementation requirements

1. One `#[test]` per gate, named `tab_g1_<short>` ... `tab_g5_<short>`.
2. Classify every gate as `TEST_PROVABLE_NOW`, `PARTIAL` or `NOT_PROVABLE`; a
   `NOT_PROVABLE` gate is registered either as `#[test] #[ignore = "<reason>"]` naming the
   missing external condition, or in the PR's `## Explicit non-claims` section. Both forms
   must be registered in the file header comment.
3. Assertions must come from observable behaviour only - returned `Result`/enum values,
   `Option` contents, process exit status, stdout/stderr text, file bytes - never from
   comments or doc strings.
4. Do not modify `src/`, do not add dependencies, and do not create governance, CI, INDEX
   or work-item-registration carriers beyond this work-item evidence directory.
5. Deterministic and repeatable: no sleeps, no network, temp files removed per test
   including the `<path>-wal` and `<path>-shm` siblings.

## Constraints discovered during implementation

- The E2E-VS-01 contract crates `brain-ingress`, `brain-storage`, `brain-context` and
  `brain-adapter-sdk` do not exist in the workspace. Equivalent crates are used as
  stand-ins and labelled as such in the test header: `agent-integration` (adapter SDK),
  `memory-storage` + `memory-storage-sqlite` (storage), `memory-context` (context), and
  the `brain` binary (ingress orchestration). The absence itself is recorded as a
  non-claim, not papered over.
- `memory-authorization` is not a dependency of `brain-cli`, so capability-boundary proof
  uses `agent_integration::authorize` instead.
