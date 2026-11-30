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
      last_verification_note: "Authored outputs are recorded from the current conversation. The prompt snapshot is reconstructed and normalized; original platform-transmitted bytes and provenance are not independently verified. Coordinator execution results have not been reported."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-481 Session Evidence

## Session role / use case

IMPLEMENTER — author the event-specific execution-scope change for the read-only Required Context Audit workflow, preserving full-corpus auditing for repository-wide events while isolating pull-request-triggered audits to their own PR.

The work also adds offline regression coverage and its associated governance records.

## Actual AI input

The operator supplied:

- The repository identity and exact main base SHA `b3a8e7f625872bdfb26882aa9596db202183d53a`.
- The complete existing Required Context Audit workflow.
- The existing checker's CLI contract, including `--pr`, `--all-open` mutual exclusion, pagination and worst-exit-code behavior.
- The existing offline unittest coverage and its injected API design.
- The Owner ruling requiring single-PR auditing on `pull_request` events and full-corpus auditing on `push` to main, `schedule` and `workflow_dispatch`.
- The requirement to retain `--require-test-merge`, preserve read-only permissions and keep the workflow non-required.
- The Session Evidence validator's work-item, manifest-reference and evidence-heading requirements.
- The assignment of reserved work-item ID AID-2026-481, with claim allocation pending restoration of REST quota.
- The AID-2026-454 manifest as the structural model.

The prompt snapshot committed alongside this evidence is a reconstructed, normalized representation of those instructions:

`14-ai-development/work-items/AID-2026-481/prompt-v1.md`

Its digest, byte count and Git blob identity remain placeholders until the coordinator measures the committed file.

No original platform-transmitted prompt bytes, implementing-session identifier or model identity are available to assert.

## AI-visible output

The authored outputs for this work item are:

1. A complete replacement workflow definition selecting the audit scope by event:
   - `pull_request` invokes `--pr` with the triggering PR number.
   - `push` to main, `schedule` and `workflow_dispatch` invoke `--all-open`.
   - Every execution mode retains `--require-test-merge`.
2. A decision that the existing checker implementation requires no change because its existing CLI already supports both execution modes and their required behavior.
3. An offline unittest diff covering single-PR dispatch isolation and full-corpus evaluation with worst-exit-code propagation.
4. A conventional commit message and PR title.
5. A complete proposed PR body containing the required verification placeholder.
6. The AID-2026-481 manifest, reconstructed prompt snapshot and this session-evidence record.
7. An INDEX registration-row proposal.
8. A NO ADR decision, because this change implements an existing Owner ruling without creating a new normative governance rule.

The authored workflow and test proposals are not evidence that the coordinator has applied them or that they pass execution.

## Execution boundary

The operator has not yet reported local execution results for the proposed workflow or tests.

The following remain unverified:

- Application of the workflow and test changes.
- Local execution of `scripts/ci/test_check_required_context_execution.py`.
- Workflow YAML validation.
- Repository governance gates.
- Corrected-head GitHub Actions results.
- The committed prompt SHA-256, byte count and Git blob digest.
- Formal work-item claim allocation.
- Independent exact-head review.
- Owner acceptance.

The existing checker was inspected and found to support the required single-PR and all-open modes. No checker source modification was proposed.

No workflow permissions, branch-protection rules, required-context declarations, verdict semantics or merge-ref freshness requirements are intentionally changed.

No implementing platform session identifier or model identity is recorded.
