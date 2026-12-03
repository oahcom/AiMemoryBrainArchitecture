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

### Manifest prompt-pin correction

The prompt file was shortened by exactly 265 bytes in the peer-review
provenance correction commit `a8351a95fb`, before pull request #2388
was squash-merged as `c7487d57add55ca9c59492a3140daab9c3d175ba`.

The peer-review change removed the five-line section titled
"Standing instruction carried by this work item". The deletion was
retained in the squash-merged tree and is not reverted by this correction.

The manifest initially retained the digest and byte count measured
against the earlier PR-branch version. This caused the manifest blob-pin
ratchet to report DIGEST_MISMATCH against the current file.

The current prompt file was measured as 2615 bytes, SHA-256
`af4f735b3869cca42558fe44d17ba8e536423cc45a732edc6b860c1d788a2aab`,
Git blob SHA-1
`0dbd37b1cd6c3961be85a695b4bc54ea7c7237e9`.

The manifest pins were synchronized with these current file bytes.
The corresponding ledger transition records the byte-count change
from 2880 to 2615.

This correction establishes current file integrity only. It does not
establish that the current file, or the earlier PR-branch version,
is a verified reconstruction of the exact prompt supplied to the
historical implementation session.

`executed_prompt_provenance` remains `NOT_VERIFIED`.
`session_reference_status` remains `NOT_RECORDED`.

No historical execution evidence was reconstructed or upgraded.
