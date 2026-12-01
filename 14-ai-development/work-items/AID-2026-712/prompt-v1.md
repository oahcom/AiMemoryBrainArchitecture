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
      last_verification_note: "Task snapshot records the authorized scope and coordinator-reported measurements. Original platform-transmitted prompt bytes and provenance are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-712 — SC-10 / SC-16 slice-level reproducible evidence tests

Repository: `oahcom/AiMemoryBrainArchitecture`
Pull request: #2005
Branch: `test/aid-2026-622-sc-visibility-boundary`
Assigned baseline: `main` at `d448fd6f657c70e6748870745848e81989e65983`
Date: 2026-12-01

This work item was first carried as `AID-2026-622` on PR #2005. That id was already held by an
A-only claim with `pull_request: null` while PR #2017 also used it, and A refs are create-only, so
the work item was rebound to `AID-2026-712`. The branch name still carries the original id because
the GitHub API accepts no head-branch change for an open pull request; `source_branch` is not
ownership evidence.

## Assignment

Produce a Rust integration test that gives slice-level, reproducible evidence for two checks in
`10-storage-consistency/storage-physical-consistency-contract.md` §8, and state plainly what it
does not prove.

- SC-10 (`EVIDENCE_REQUIRED`): read-your-writes and post-commit visibility must hold on every
  authoritative read path, and a replica must prove its applied position / current Fence before
  serving.
- SC-16 (`DOCUMENTED_ONLY`): G's ContextVersion / delivery / Applied state must remain owned by G,
  and a Storage receipt must never be treated as Delivered / Accepted / Applied.
- §9: passing unit tests MUST NOT close these checks.

## Implementation requirements

1. New file `crates/brain-cli/tests/sc_visibility_state_boundary.rs`; no change to any `src/`.
2. Three tests named `sc_10_read_your_writes_across_every_authoritative_read_path`,
   `sc_10_aborted_commit_leaves_no_visible_state` and
   `sc_16_storage_receipt_never_promotes_delivery_state`.
3. Every authoritative read path asserted individually — `read_current`, `read_memory`,
   `read_version`, `list_changes` — with the failing path named in each message.
4. Commit failure injected through the event store's own failure shape: a temporary
   `BEFORE INSERT ... RAISE(ABORT)` trigger. `rusqlite` is not a dependency of `brain-cli` and no
   dependency may be added, so the equivalent existing-API rejections (stale fence
   `StaleVersion`, idempotency `IdempotencyConflict`) are used instead and that substitution is
   stated in the file header.
5. No new dependency; deterministic; temporary SQLite files (including `-wal` / `-shm`) cleaned up.
6. The file header must state that replica convergence is not proven here and that SC-10 remains
   `EVIDENCE_REQUIRED`.

## Constraints

- No claim ref created by the executor for this work item; the id was assigned by the operator.
- No governance, CI, INDEX or work-item-registry change in this pull request.
- No `sleep` / polling; pull-request status read through `oc_tools.py pr-status`.
