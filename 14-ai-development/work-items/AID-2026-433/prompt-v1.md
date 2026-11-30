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
      last_verification_note: "This file records the Owner-authorized ledger repair instruction. It is not a platform conversation export; prompt provenance remains NOT_VERIFIED."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-433 — repin the 71 date migration ledger resolutions

## Authorization

Owner ruling 117 authorizes a ledger-only reference repair after PR #1703
was squash-merged.

The actual squash merge commit is:

`2d06cfb1fd1a5ed6e3e6babb0ac75e2dae88d6e7`

The pre-squash data branch commit previously cited by the ledger is:

`36c41d3b05a7c948ba3faf5c95a4a19aa1868e42`

The pre-squash branch commit is not an ancestor of main. The ledger must
therefore identify the commit that actually landed the migration on main.

## Required operation

Regenerate the ledger using the repository-owned builder:

