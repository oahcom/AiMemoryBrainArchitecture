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

# Session role / use case

Authoring session for AID-2026-671, the M08 partition slice of the payload-claim binding work. The
session selected the work item, named the governing requirement (contract §10), and produced the new
`crates/memory-authorization/src/binding.rs` together with the `lib.rs` module and re-export lines.

implementing_ai_session: 9router/hermes (opencode 2.4 subagent, M08 partition executor)

## Actual AI input

The M08 dispatch prompt: the contract section reference (lines 287-289), the six required semantics,
the public-API list, the fail-closed rules, the 400-line budget, the test-naming rule and the
delivery/report format. No other repository file was supplied; the crate was read from the worktree.

## AI-visible output

The complete content of `crates/memory-authorization/src/binding.rs` (claim dimensions, claim and
authenticated types, `VerifiedTransport`, `compare_claims`, `ClaimMismatch`,
`SecurityAuditEvent`, six `binding_*` tests) and the two-line `lib.rs` wiring (`mod binding;` plus the
`pub use binding::{...}` list).

## Coordinator verification (measured, not asserted)

- `cargo test -p memory-authorization`: 28 passed, 0 failed (22 pre-existing + 6 new `binding_*`).
- `cargo clippy -p memory-authorization --all-targets -- -D warnings`: exit 0, no warnings.
- `cargo fmt -p memory-authorization -- --check`: exit 0, no diff.
- `git diff --numstat` over `crates/`: 400 insertions, 0 deletions (393 `binding.rs` + 7 `lib.rs`).

## Not verified

- Prompt provenance is `NOT_VERIFIED`; the relay that delivered the prompt does not prove model
  identity.
- Exact-Head CI, independent review and Owner acceptance are not asserted.
