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
      last_verification_note: "Reconstructed normalized snapshot. The original platform bytes and provenance are not independently verified. Coordinator execution results were not available when this document was authored."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---
# AID-2026-481 — Prompt v1

## Reconstruction and provenance

This file is a reconstructed, normalized snapshot of the operator's delivered task instructions in the ChatGPT conversation dated 2026-11-30.

It is not claimed to be a byte-for-byte export of the platform-transmitted prompt. No original platform session identifier, implementing-session identifier or model name is asserted. The original prompt provenance is NOT_VERIFIED.

## Role

Act as the sole author of the proposed repository changes and their associated governance records for `oahcom/AiMemoryBrainArchitecture`.

The coordinator is a mechanical operator who applies authored output, executes commands and reports measured results. Do not delegate implementation decisions to the coordinator.

## Repository and execution constraints

- Repository: `oahcom/AiMemoryBrainArchitecture`.
- Base branch: `main`.
- Base commit: `b3a8e7f625872bdfb26882aa9596db202183d53a`.
- Environment: Windows PowerShell, Git 2.x, Python 3.12.
- No WSL or `bash -lc`.
- No rebase or force-push.
- Behind branches are integrated using `git merge --no-ff origin/main`.
- GitHub REST quota may be exhausted. Use GraphQL for reads where necessary and REST for writes where available.
- Do not invent CI results, local measurements, review outcomes or acceptance decisions.

## Objective

Implement the Owner-directed convergence of the Required Context Audit workflow's execution scope.

The existing workflow audits every open pull request on every event through an unconditional `--all-open` invocation. This causes the workflow to make the health of an individual pull request depend on unrelated open pull requests.

The Owner has ruled that the default pull-request event must audit only the pull request that triggered the workflow. Full-corpus auditing must remain available for scheduled and repository-wide audit events.

## Authoritative workflow facts

The existing `.github/workflows/required-context-audit.yml` has these triggers:

- push to `main`;
- schedule using cron `17 */2 * * *`;
- workflow_dispatch.

It is a read-only drift alarm and is not itself a required context.

Its permissions are:

- contents: read;
- pull-requests: read;
- checks: read;
- statuses: read.

It runs the offline self-test before auditing.

The existing audit command unconditionally invokes:
