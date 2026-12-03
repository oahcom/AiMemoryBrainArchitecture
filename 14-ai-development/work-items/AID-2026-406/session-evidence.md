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
      last_verification_note: "Reconstructed from the merged pull request #1634 record (title, body, changed-file list, merge commit). The original platform-transmitted prompt bytes were not captured before the merge, so this snapshot is not the exact text that was dispatched."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-406 — session evidence (backfilled after merge)

## What this file is

AID-2026-406 was claimed on `ci/2026-11-29-hygiene-ratchet-filter` but the pull request merged without a work-item
record. The claim ref therefore exists with no manifest in the base tree. This file
restates the facts that the merged pull request itself preserves, and says plainly which
facts were never captured. Nothing here is a verification claim.

## Recorded facts

| Field | Value |
|---|---|
| Work item | `AID-2026-406` |
| Pull request | #1634 |
| Merge commit | `da989a527123df731a458f8f943d3a5e84e5370c` |
| Merged at (UTC) | 2026-11-29T09:03:00Z |
| Head branch | `ci/2026-11-29-hygiene-ratchet-filter` |
| Base commit | `b6196c47da929d137e751671787484e489d7d23b` |
| Related issue | #1350 |
| Related legacy evidence | [14-ai-development/work-items/AID-2026-358/session-evidence.md](../AID-2026-358/session-evidence.md) (opencode 2.4 implementation session context for Issue #1350; no stable platform session ID was recorded, distinct from no session context) |
| Changed files | 5 files, +427/-5 |

Files carried by the merged pull request:

- `.github/workflows/repository-hygiene.yml`
- `scripts/ci/filter_manifest_blob_pin_diagnostics.py`
- `scripts/ci/gate_ratchet.py`
- `scripts/ci/test_gate_ratchet.py`
- `scripts/ci/test_repository_hygiene_ratchet.py`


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

The current prompt file was measured as 3447 bytes, SHA-256
`bd585a9383a68cf57b09e5e54e6b6c91decc4abf33cb8e8783a87bfb5600bb19`,
Git blob SHA-1
`d180d3ff61a3eac16c8a93351185c3cba2e5024e`.

The manifest pins were synchronized with these current file bytes.
The corresponding ledger transition records the byte-count change
from 3712 to 3447.

This correction establishes current file integrity only. It does not
establish that the current file, or the earlier PR-branch version,
is a verified reconstruction of the exact prompt supplied to the
historical implementation session.

`executed_prompt_provenance` remains `NOT_VERIFIED`.
`session_reference_status` remains `NOT_RECORDED`.

No historical execution evidence was reconstructed or upgraded.
