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

# AID-2026-406 — Filter manifest blob-pin diagnostics and wire the unresolved-ledger ratchet

Repository: `oahcom/AiMemoryBrainArchitecture`
Branch: `ci/2026-11-29-hygiene-ratchet-filter`
Base: `main` at `b6196c47da9`
Related issue: #1350
Merged pull request: #1634 (`da989a527123df731a458f8f943d3a5e84e5370c`), merged 2026-11-29T09:03:00Z

## Provenance

This snapshot is a reconstruction, not a captured transmission. The pull request merged
before any work-item record existed for AID-2026-406, so the text that was actually sent to the
implementing session was never stored. What follows states only what the merged pull
request record itself contains: its title, its body, and its changed-file list
(5 files, +427/-5). No sentence here should be read as the original prompt.

## Objective

Repair the repository-hygiene manifest blob-pin ratchets while preserving the existing workflow behaviour: separate manifest blob-pin findings from unresolved-ledger findings, wire the manifest-blob-pins-unresolved ratchet, and fail closed when the wrapped checker exits 2 or emits output the filter cannot classify.

## In scope

- `.github/workflows/repository-hygiene.yml`
- `scripts/ci/filter_manifest_blob_pin_diagnostics.py`
- `scripts/ci/gate_ratchet.py`
- `scripts/ci/test_gate_ratchet.py`
- `scripts/ci/test_repository_hygiene_ratchet.py`
- `14-ai-development/work-items/AID-2026-406/`

## Out of scope

- Changing checker classification, the blob-pin baseline entries or any required workflow context.
- Editing crates/**, product code or any storage, domain or protocol specification.
- Re-running or re-recording the historical base measurement of an incomplete base checkout.

## Contract

- The candidate differential scan keeps using --diff-base "$BASE_SHA".
- Advisory-only handling for an incomplete historical base measurement is preserved.
- Candidate exit-1 tolerance is preserved so the ratchet adjudicates completed findings.
- The sed pipeline is replaced by a diagnostic filter that classifies findings explicitly.
- A wrapped checker exit 2 and unclassified diagnostic output are reported as INCOMPLETE.


## Delivered

Replaced the shell sed pipeline in the repository-hygiene blob-pin step with scripts/ci/filter_manifest_blob_pin_diagnostics.py, which separates manifest blob-pin findings from unresolved-ledger findings, treats a wrapped exit 2 and unclassifiable output as INCOMPLETE, and keeps the candidate exit-1 tolerance. Wired the manifest-blob-pins-unresolved ratchet in gate_ratchet.py and added regression coverage for diagnostic classification, workflow wiring and ratchet behaviour. Merged as #1634; the pull request carried no work-item record, so this file was added afterwards.

## Standing instruction carried by this work item

Record what was measured; never upgrade an unmeasured claim. Where a result was not
captured before the merge, write that it was not captured instead of inventing it. The
acceptance authority stays `NOT_ASSIGNED`.
