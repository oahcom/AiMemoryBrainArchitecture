---
document_metadata:
  steward: "user-authorized operator (delegated by account owner)"
  domain: ai-development
  role: analysis
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-400/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "Documents the nested gate-A reconstruction declaration traversal gap, its reviewed checker-tree behavior, and synthetic fixture reproduction. No current in-tree trigger, completed remediation, merge, or independent review is claimed."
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
    canonical_scope: "Analysis of nested gate-A reconstruction declaration traversal and legacy blob locator recognition for AID-2026-400"
    canonical_scope_id: "ai-development/aid-2026-400-defect-2-nested-gate-a"
    canonical_scope_keywords:
      - "nested-manifest"
      - "gate-a-reconstruction"
      - "legacy-blob"
      - "checker-traversal"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# DEFECT-2 — Nested gate-A reconstruction declarations are not traversed by the manifest blob-pin checker

- Status: OPEN — latent checker-contract gap
- Classification: checker-contract-gap
- Current in-tree trigger: NOT_OBSERVED
- Reproduction status: REPRODUCED_WITH_SYNTHETIC_FIXTURES
- Reviewed checker tree: `9d60851c`
- Historical affected work item: `AID-2026-100`

## Summary

The manifest blob-pin checker reviewed at `9d60851c` does not traverse the
nested `baseline_and_source_evidence.gate_a_reconstruction` declaration
location for the legacy `reconstructed_root_blob` field.

The checker reads `gate_a_reconstruction` from the top level of the manifest.
Its nested compatibility handling for `baseline_and_source_evidence` reads
`authored_indexes`, but does not provide a corresponding nested fallback for
`gate_a_reconstruction`.

The recursive declaration walker does not close this gap: it recognizes
`*blob_sha256*` key shapes, while the legacy key `reconstructed_root_blob`
does not match that shape.

Consequently, a declaration using the nested legacy key can be silently
ignored rather than checked. Synthetic fixtures reproduce the difference
between the nested and top-level forms.

This is a latent checker-contract gap, not a claim that a current manifest
is presently producing a finding.

## Current trigger status

The previously identified in-tree trigger was the nested
`reconstructed_root_blob` declaration in the `AID-2026-100` manifest.

That declaration was removed by the changes associated with PR #1527,
including commits:

- `aa2a0b830`
- `3162d7ed1`

The coordinator's latest-main inspection reported that the `AID-2026-100`
manifest no longer contains the nested reconstruction digest declaration.
The remaining reconstruction entries identify `root`, `en_mirror`, and
`zh_cn_mirror` paths without the affected digest field.

No current in-tree `gate_a_reconstruction` checker finding was observed in
the reported checker output.

Therefore:

- The historical trigger instance is no longer present.
- The checker read-path behavior was still reproducible with synthetic
  fixtures in the reviewed tree.
- The absence of a current trigger does not establish that the checker
  correctly handles the nested declaration shape.
- This record does not claim that a current manifest is failing, or that
  the current checker emits a finding for this condition.

The read-path verification described below was performed against checker
tree `9d60851c`. It must not be represented as a fresh exact-head
verification of later main commits. Recheck the behavior against the exact
stable base before treating this record as a current implementation
assessment.

## Read-path evidence

In the reviewed checker tree `9d60851c`:

1. The checker reads the top-level declaration using
   `document.get("gate_a_reconstruction", [])`.
2. The code also reads `baseline_and_source_evidence`, but its nested
   compatibility handling selects `authored_indexes`; it does not select
   nested `gate_a_reconstruction`.
3. The recursive `walk_declarations` traversal recognizes keys matching
   the `*blob_sha256*` shape.
4. The legacy key `reconstructed_root_blob` does not match that shape and
   is therefore not picked up by that recursive traversal.

The relevant code locations reported for that reviewed tree were:

- `scripts/ci/check_manifest_blob_pins.py`, lines 336–349:
  recursive declaration traversal.
- `scripts/ci/check_manifest_blob_pins.py`, line 445:
  top-level `gate_a_reconstruction` read.
- `scripts/ci/check_manifest_blob_pins.py`, lines 459–462:
  nested `baseline_and_source_evidence` handling that selects
  `authored_indexes` without a `gate_a_reconstruction` fallback.

Line numbers are specific to the reviewed tree and may move in later
revisions.

## Synthetic reproduction

The coordinator reported a synthetic-repository comparison using the same
incorrect digest:

| Fixture representation | Reported checker result |
| --- | --- |
| Nested `gate_a_reconstruction` with `reconstructed_root_blob` | `pins=0`, exit 0 |
| Top-level `gate_a_reconstruction` with `reconstructed_root_blob` | `MISMATCH`, exit 1 |
| Nested declaration renamed to `reconstructed_root_blob_sha256` | `UNBOUND_BLOB_SHA256`, exit 1 |

This demonstrates that the nested legacy key can be silently ignored,
while the top-level declaration and the SHA-256-shaped nested key are
recognized by different checker paths.

These are synthetic fixture results. They are not evidence that a current
main-tree manifest contains the triggering declaration.

## Impact and limits

The defect is a potential false-negative in manifest blob-pin validation
for the affected nested legacy declaration shape.

The known historical `AID-2026-100` instance has been removed. No current
in-tree impact is asserted on the basis of that removed instance.

The synthetic reproduction establishes the checker behavior for the
tested shapes. It does not establish that every possible nested declaration
is ignored, nor does it establish the presence of additional affected
manifests.

This record does not claim:

- that the current main tree contains an affected declaration;
- that the current checker emits a finding for this condition;
- that PR #1527 fixed the checker read path;
- that the synthetic fixture results are a substitute for exact-head
  verification;
- or that this record authorizes a checker, manifest, ledger, or workflow
  change.

## Required follow-up for closure

Before closing this record, an exact stable-main review must establish one
of the following:

1. The checker now recognizes and validates the nested
   `baseline_and_source_evidence.gate_a_reconstruction` declaration shape,
   with regression tests proving that an incorrect nested digest cannot
   pass silently; or
2. The applicable manifest contract explicitly disallows that nested
   declaration shape, and the checker rejects it rather than silently
   ignoring it.

The verification must include both a valid nested declaration and an
incorrect nested digest, and must demonstrate the expected checker result
for each.

If neither condition is met, retain this record as an open latent
checker-contract gap. The absence of a current in-tree trigger alone is
not sufficient grounds for closure.

## Evidence references

- Reviewed checker tree: `9d60851c`.
- Historical trigger removal: PR #1527, commits `aa2a0b830` and
  `3162d7ed1`.
- Checker source: `scripts/ci/check_manifest_blob_pins.py`.
- Historical manifest: `14-ai-development/work-items/AID-2026-100/manifest.yaml`.
- Synthetic nested, top-level, and SHA-256-shaped fixture results:
  coordinator-reported reproduction results for the reviewed checker tree.

## Scope

This is an audit record only. It does not modify or authorize changes to
the checker, manifests, ledger, workflows, or the manifest blob-pin
baseline.
