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
      last_verification_note: "Implementation behaviour and local test measurements are coordinator-reported. The session identifier is supplied, but original platform-transmitted prompt bytes and prompt provenance are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-716 Session Evidence

## Session role / use case

IMPLEMENTER - encode the frozen TAB-G1..TAB-G5 gate definitions as executable Rust
assertions, with each gate classified as TEST_PROVABLE_NOW, PARTIAL or NOT_PROVABLE.

Implementing AI session identifier: `6b0eac89-721c-83ec-acc3-3ecba7579480` (acct5, ChatGPT
API channel via `chatgpt_send.py`). The coordinator pasted the returned file verbatim,
compiled it, and re-submitted the exact compiler/test output for correction. The session
identifier is recorded as supplied; original prompt bytes and provenance are not
independently verified.

## Actual AI input

The task snapshot is recorded at:

`14-ai-development/work-items/AID-2026-716/prompt-v1.md`

The authorized task required one test per gate, observable-behaviour-only assertions, an
explicit classification per gate, `#[ignore = "<missing condition>"]` or an
`## Explicit non-claims` entry for unprovable gates (both registered in the file header),
no `src/` change, no new dependency, and no governance/CI/INDEX carrier beyond this
evidence directory.

## AI-visible output

Authoring session: `6b0eac89-721c-83ec-acc3-3ecba7579480`.

Gate classification, with the verbatim definitions from
`13-engineering-decisions/technology-architecture-blueprint.md` lines 757/759/761/763/765:

| Gate | Verbatim definition | Classification | Proven side | Not claimed |
| --- | --- | --- | --- | --- |
| TAB-G1 | Required domain boundaries, terminology, ownership, invariants, and cross-module interfaces MUST be explicitly documented and accepted by their accountable owners. | PARTIAL | Adapter-SDK stand-in `agent-integration` declares no persistence dependency; the four E2E-VS-01 crate directories are absent; a tampered snapshot is rejected as `InvalidSnapshot`; the file adapter persists exactly one `<session>.json` record whose bytes carry the applied version. | Accountable-owner acceptance. |
| TAB-G2 | Canonical Memory ownership, identity, lifecycle, consistency, retention, and deletion semantics MUST be specified without unresolved ownership conflicts. | PARTIAL | Storage-enforced identity, version chain, idempotency replay and conflict, stale-version rejection, idempotent delete, targeted forget leaving another namespace readable; current pointer and stored receipt survive a close/reopen; the replay lookup returns `None` after the memory-level fence; change paging honours `limit` and its cursor. | Ownership-conflict resolution and retention policy acceptance. |
| TAB-G3 | Public interfaces, schemas, versioning, error semantics, idempotency, and compatibility obligations MUST have explicit contracts and validation criteria. | PARTIAL | Typed `AdapterError::TierInsufficient` with required/actual tiers; `VersionGap { current, received }`; applied snapshot retained after rejection; delivery transitions reject `Delivered -> Applied`, require an attestation, reject a mismatched attestation version, and treat `Applied` as terminal. | Released-version compatibility obligations. |
| TAB-G4 | Authorization, capability boundaries, auditability, privacy, and global Forget obligations MUST have testable acceptance criteria. | PARTIAL | Protected-region write refusal, protected-marker leak refusal, cross-namespace read invisibility, per-namespace change ledger; version-level forget fences only the named version (the current version stays readable), the ledger hides only the fenced record, and a repeated version forget returns the same fence sequence. | Cross-store global Forget; namespace-fence reconciliation remains an open question. |
| TAB-G5 | Required automated tests, integration evidence, operational checks, owner sign-offs, and release criteria MUST be satisfied before declaring the architecture frozen. | NOT_PROVABLE | Registered as `#[test] #[ignore = "NOT_PROVABLE: accountable-owner sign-off records, ..."]` with an empty body. | Owner sign-off records, release-criteria acceptance, operational checks outside this repository. |

E2E-VS-01 contract crates `brain-ingress`, `brain-storage`, `brain-context` and
`brain-adapter-sdk` do not exist in this workspace. Labelled stand-ins are used:
`agent-integration` (adapter SDK), `memory-storage` + `memory-storage-sqlite` (storage),
`memory-context` (context), `brain` binary (ingress orchestration). `memory-authorization`
is not a dependency of `brain-cli`, so capability-boundary proof uses
`agent_integration::authorize`.

Local measurements (clean-room, dedicated target `D:\code\_lcs\target-scmatrix-6`,
`CC` = WinGet WinLibs `mingw64\bin\gcc.exe`, so no shared-target staleness):

- `cargo test -p brain-cli --test tab_g_acceptance_gates` -> `4 passed; 0 failed; 1 ignored`, exit 0, no warnings.
- `cargo test --no-fail-fast` (workspace) -> exit 0; 70 test targets; 862 passed; 0 failed; 1 ignored.
- `cargo test -p brain-cli --no-fail-fast` (after strengthening) -> exit 0; 13 test targets; 35 passed; 0 failed; 1 ignored.

Not asserted here: GitHub Actions results for this branch, independent exact-Head review,
Owner acceptance, and any TAB-G gate closure. These tests produce reproducible evidence
only where marked TEST_PROVABLE_NOW and do not constitute Gate A acceptance.
