---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "Records the supplied activation-window facts and AI-authored implementation/test blocks. Repository application and execution results are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-502 Session Evidence

## Session role / use case

IMPLEMENTER — centralize the red-required-merges gate activation lower bound so callers can narrow the audit period but cannot widen it to include pre-activation history.

Repository: `oahcom/AiMemoryBrainArchitecture`.

Base: `main`, `BASE_COMMIT_PLACEHOLDER`.

Related Issue: #1845.

Implementing AI session: NOT_RECORDED.

## Actual AI input

The supplied task established:

- Current main tip `2b308d158`.
- Gate activation source: PR #1666, commit `675708b13`.
- Activation commit author timestamp: `2026-11-29T10:57:57Z`.
- PR #1839 has already moved the workflow's `--since` argument to that timestamp.
- The workflow duplication must now be removed.
- The checker must define `GATE_ACTIVATION_UTC` as the single source of truth.
- A pure `effective_since(requested, until, days)` function must clamp explicit and default windows.
- The `main()` function must use the helper.
- Offline tests must verify early-request clamping, later-request preservation, exact constant value and absence of workflow `--since`.
- No baseline, threshold, classification, exit-code or unrelated workflow changes are permitted.

## AI-visible output

The AI-authored output consists of:

1. A documented `GATE_ACTIVATION_UTC` constant.
2. A pure `effective_since()` implementation.
3. A replacement of the inline lower-bound calculation in `main()`.
4. A workflow replacement block removing only the duplicated `--since` argument.
5. An offline pytest file covering the activation boundary and workflow contract.
6. The AID-2026-502 manifest and prompt snapshot.

This evidence records authored output only. It does not assert repository application, successful test execution, CI success, independent review or Owner acceptance.

Prompt digest, prompt byte count, Git blob pin and implementing AI session identifier remain pending local coordinator verification.
