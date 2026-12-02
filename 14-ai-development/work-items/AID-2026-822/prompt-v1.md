---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: prompt-snapshot
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Not-Applicable
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Executed prompt snapshot (v1)

## Assignment as supplied

You are a subagent spawned by another session. Windows PowerShell, WSL is prohibited.
Repository `D:\code\AiMemoryBrainArchitecture`, token file `D:\code\_aimb\.ghtok`.
REST quota exhausted; use only GraphQL and the git protocol.

Goal: take the completed baseline branch `feat/2026-12-01-authz-baseline-rebuild` @ `13b263e4bc`
through the repository governance flow and open it as a pull request against `main`.
Open the pull request only; do not merge.

Verified current state supplied with the assignment:

- worktree `D:\code\_aimb\wt-baseline`, branch at that head, working tree clean;
- the change touches only `crates/memory-authorization/src/{epoch_registry.rs,lib.rs,audit.rs}`;
- `cargo test -p memory-authorization` reports 142 unit tests and 2 doc tests green; the clippy
  `-D warnings` and `cargo fmt --check` results reported by the implementing subagent were both
  exit 0.

Tasks:

1. Register the work item, following the AID-2026-820 precedent: manifest, session evidence,
   INDEX membership row, and a create-only claim record committed on its own. The claim number
   must be verified free in both the tree and the remote claim refs before use; the actual number
   used is reported back.
2. Open the pull request with base `main` and the baseline branch as head, no rebase. Title
   `feat(authz): extend PolicyDomain to tenant/grant-domain/issuer and add per-domain watermark
   (AID-2026-822)`. Body follows the #2096 shape: `## Summary` covering the three-dimensional
   `PolicyDomain` with its hand-written `Hash`, the `InvalidationSeq` newtype and the
   `InvalidationEvent.sequence` migration, `watermark(&PolicyDomain)` with per-domain monotonicity
   and unknown-domain fail-closed behaviour, plus the clock-regression-per-domain bug fix and the
   six `ReasonCode` variants with `from_wire`; `## Verification` with the three commands and their
   real results; `## Breaking change` naming the single permitted break (removal of
   `PolicyDomain(pub OpaqueId)` tuple construction and `.0` access, with every other #2096 public
   symbol retained); and the three trailing declaration lines for the work item id, AI assistance
   and the session evidence reference. Every repository path in the body sits inside a fenced code
   block so the PR-body path-claim gate never reads it as a claim.
3. Open the pull request through the GraphQL `createPullRequest` mutation, then report the first
   CI round from `statusCheckRollup`, listing each red item and attributing it to this pull request
   or to an existing red on `main`.

Boundaries: no changes to `crates/` beyond the already-committed branch content, no changes to
`scripts/`, no merge, no closing of other pull requests, no force push, no commit on another
author's branch, and no polling loop beyond three attempts.
