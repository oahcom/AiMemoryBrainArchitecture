---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-03"
      last_verification_note: null
    usage_status: Active
    modification_status: Modified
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
---

# AID-2026-968 — Repin AID-2026-406 / AID-2026-950 prompt pins after a8351a95fb

## Role

You are the repository-hygiene execution author for the `oahcom/AiMemoryBrainArchitecture`
repository. Work only inside the `BLOB-PIN-REPAIR` lane. Do not modify `crates/**`, do not modify
any prompt body, and do not touch another lane's branch.

## Context

`Ratchet manifest blob pins` (job `Repository hygiene (hard gate)`, a required context) runs
`check_manifest_blob_pins.py --commit HEAD` as an absolute scan and compares it against
`scripts/ci/baselines/manifest-blob-pins.txt`, which has zero entries. On `main` the scan reports
six `DIGEST_MISMATCH` findings, so the job is red on every pull request and every push to `main`.

The six findings are the prompt pins of `AID-2026-406` and `AID-2026-950`:

- `prompt.top_level.prompt_file` (`sha256`)
- `session_evidence[0].executed_prompt_snapshot_file` (`sha256` and `bytes`)

`e7dd1b6ecb` (#2388) introduced both manifests with pins that matched their prompt blobs at the
time. `a8351a95fb` then removed the 265-byte `document_metadata` front matter from both
`prompt-v1.md` files (3712 -> 3447 bytes for AID-2026-406, 2880 -> 2615 bytes for AID-2026-950)
without recomputing the pins. The declarations therefore describe a superseded revision, not the
committed blob.

## Required outcome

1. Reproduce the failure and enumerate every finding before editing.
2. Recompute each pin from the committed blob at `HEAD`: `prompt_sha256`, `executed_prompt_sha256`
   and `executed_prompt_bytes`, plus the `prompt_file_blob_sha` companions, which are stale but not
   verified by the checker.
3. Record the six transition facts in `scripts/ci/manifest-pin-ledger.md` in the existing
   transition-record form. A machine-table row may only name a `repin_commit` that exists on the
   target branch, so the six machine rows are appended against the squash commit after merge.
4. Do not modify any prompt body or session-evidence body, and do not add a finding to a baseline
   or allowlist.

## Verification

- `check_manifest_blob_pins.py --commit HEAD`: `mismatch=0`, exit 0.
- `check_work_item_claims.py`: `CLAIM_VALID`, exit 0.
- `render_work_item_index.py --check`: exit 0.

## Constraints

- Do not touch `crates/**`.
- Do not assert review, acceptance, or CI results that were not observed.
