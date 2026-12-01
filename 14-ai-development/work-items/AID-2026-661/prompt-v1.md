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
      last_verification_note: "Executed prompt snapshot preserved as supplied task material. Independent prompt provenance, review, and Owner acceptance are not asserted."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# Executed prompt snapshot - AID-2026-661

This file is the executed prompt snapshot for the M08 shard task. It is a copy
of the instruction the parent session delivered to this execution session,
reduced only by dropping unrelated harness boilerplate.

## Task as delivered

新增 `crates/memory-authorization/src/obligation.rs`：把
`09-security-governance/principal-actor-and-authorization-contract.md` 第 4 节
`PolicyDecision.obligations[]` 与第 4.2 节 fail-closed 规则落成可执行 Rust 契约 +
单测 —— 决策携带的义务必须被边界逐条满足才放行，不允许"有义务但被忽略"。

Hard boundaries:

- Only `crates/memory-authorization/` may change, plus the work-item directory
  and one `INDEX.md` row.
- No new governance/CI/INDEX PR; this PR is code + unit tests. Do not merge.
- `crates/` code and tests must stay at or below 400 lines.
- GitHub operations use GraphQL only; REST quota is exhausted.

Required coverage, each with at least one test:

1. `Obligation` enum with at least `AuditRequired`, `RetentionHold`,
   `Minimize`, `ApprovalRequired`.
2. The boundary must declare what it satisfies (`ObligationFulfillment`);
   an unsatisfied obligation denies (`ObligationError::Unsatisfied`), it does
   not warn.
3. Unknown/future obligations (`Obligation::Unrecognized(String)`) fail closed.
4. Obligations are conjunctive: all must be satisfied.
5. A capability cannot self-declare satisfaction; proof must come from the
   boundary side (`BoundaryAttestation` vs `CapabilityClaimedObligations`).
6. An empty obligation set is allowed.
7. When audit and minimization obligations coexist, the audit record must not
   contain the minimized original text.

Implementation constraints: depend only on `memory-domain` + `std`; small
public API (`Obligation`, `ObligationSet`, `BoundaryAttestation`,
`ObligationError`, `enforce_obligations`); `ObligationError` derives
`Clone, Debug, Eq, PartialEq` plus `Display`/`Error`; no `unwrap_or(true)`, no
filtering unknown obligations; `lib.rs` only gains `mod obligation;` and the
re-export; tests live in `#[cfg(test)] mod tests` and are named `obligation_*`.
