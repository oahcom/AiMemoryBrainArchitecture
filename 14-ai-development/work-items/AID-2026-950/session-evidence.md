---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-02"
      last_verification_note: "Reconstructed from the merged pull request #2259 record (title, body, changed-file list, merge commit). The pull request body itself marks the session evidence, session id, prompt hash and reviewer as PENDING, so this snapshot cannot be the exact dispatched text."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-950 — session evidence (backfilled after merge)

## What this file is

AID-2026-950 was claimed on `fix/2183-stage-semantics` but the pull request merged without a work-item
record. The claim ref therefore exists with no manifest in the base tree. This file
restates the facts that the merged pull request itself preserves, and says plainly which
facts were never captured. Nothing here is a verification claim.

## Recorded facts

| Field | Value |
|---|---|
| Work item | `AID-2026-950` |
| Pull request | #2259 |
| Merge commit | `9621c6ffb91099141b64bb7b4f71145cb957e5a7` |
| Merged at (UTC) | 2026-12-02T11:04:10Z |
| Head branch | `fix/2183-stage-semantics` |
| Base commit | `e112b3b710ec3db919cb49b8b8312762624b486c` |
| Related issue | #2183 |
| Changed files | 1 file, +525/-39 |

Files carried by the merged pull request:

- `crates/memory-context/src/orthogonal/memory_projection.rs`


## Not captured — stated as absent, not as passing

- **Implementing session**: no session identifier was recorded, because the pull request
  merged before any work-item record existed for this id.
- **Prompt bytes**: the transmitted prompt text was not stored; `prompt-v1.md` is a
  reconstruction from the merged pull request and is marked `NOT_VERIFIED`.
- **Local test output**: no transcript exists for this work item.
- **Exact-Head CI**: no run result was attached to the work item.
- **Review and acceptance**: no reviewer and no Owner acceptance were recorded.

A later reader must treat every one of these as **absent**, not as satisfied. The claim
record itself is immutable and still reads `CLAIMED`; this backfill does not rewrite it.

## Why the manifest exists now

`check_work_item_claims.py` reports `CLAIM_TREE_MISMATCH` for a claim whose candidate tree
carries no manifest. The claim cannot be deleted or renumbered (the ruleset protects the
ref, and renaming a work-item directory was ruled out at AID-2026-913). The only remaining
repair is to land the missing record and state the missing evidence honestly, which is what
this file does.
