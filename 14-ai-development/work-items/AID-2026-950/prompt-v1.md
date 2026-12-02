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

# AID-2026-950 — Correct the S0/S3 memory-context projection inversion to Stage0Full..Stage3Offloaded

Repository: `oahcom/AiMemoryBrainArchitecture`
Branch: `fix/2183-stage-semantics`
Base: `main` at `e112b3b710e`
Related issue: #2183
Merged pull request: #2259 (`9621c6ffb91099141b64bb7b4f71145cb957e5a7`), merged 2026-12-02T11:04:10Z

## Provenance

This snapshot is a reconstruction, not a captured transmission. The pull request merged
before any work-item record existed for AID-2026-950, so the text that was actually sent to the
implementing session was never stored. What follows states only what the merged pull
request record itself contains: its title, its body, and its changed-file list
(1 file, +525/-39). No sentence here should be read as the original prompt.

## Objective

Correct the inverted S0/S3 projection semantics in the memory-context orthogonal projection module so that the stage mapping reads Stage0Full through Stage3Offloaded in the intended direction, closing issue #2183.

## In scope

- `crates/memory-context/src/orthogonal/memory_projection.rs`
- `14-ai-development/work-items/AID-2026-950/`

## Out of scope

- Any other crate, any public signature, any dependency and any storage or protocol contract.
- Declaring the behaviour change accepted; acceptance authority stays NOT_ASSIGNED.

## Contract

- S0 and S3 must not be swapped: Stage0Full is the full projection and Stage3Offloaded the offloaded one.
- No public item signature and no dependency may change.


## Delivered

Corrected the S0/S3 projection inversion in the orthogonal memory projection module so the stage mapping runs Stage0Full..Stage3Offloaded, as recorded by the merged pull request #2259 (+525/-39 in one file). The pull request named AID-2026-950 in its own body but carried no work-item record; this file was added afterwards and states no acceptance.

## Standing instruction carried by this work item

Record what was measured; never upgrade an unmeasured claim. Where a result was not
captured before the merge, write that it was not captured instead of inventing it. The
acceptance authority stays `NOT_ASSIGNED`.
