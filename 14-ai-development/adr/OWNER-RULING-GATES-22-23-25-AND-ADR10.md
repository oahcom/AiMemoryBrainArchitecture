---
document_metadata:
  domain: ai-development
  role: decision-record
  steward: Architecture Governance
  lifecycle:
    approval:
      decision_status: Approved
      approver: "Owner ruling recorded from explicit repository instruction"
      decision_date: "2026-11-30"
      approved_version:
        scheme: content-hash
        value: "__BODY_SHA256__"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/adr/ADR-010-DUAL-AUTHORITY-WORK-ITEM-CLAIMS.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "PR #1733 DUAL-AUTHORITY is present at the pinned baseline; defect measurements remain operator-reported historical evidence."
    usage_status: Active
    modification_status: Pending-Reapproval
  authority:
    canonical_status: Canonical
    canonical_scope: "Owner rulings for DEF-gates-22, DEF-gates-23 and DEF-gates-25"
    canonical_scope_id: ai-development/owner-ruling-gates-22-23-25-and-adr10
    canonical_scope_keywords:
      - DEF-gates-22
      - DEF-gates-23
      - DEF-gates-25
      - DUAL-AUTHORITY
      - ADR-10
    canonical_conflict_status: None
    normative_status: Normative
---

# OWNER-RULING-GATES-22-23-25-AND-ADR10

**Date:** 2026-11-30  
**Baseline:** `58668e08f967b5a3190786e3840f5c9d3c1c5159` (PR #1733 merged)

## Controlling authority

This ruling adopts the post-merge PR #1733 DUAL-AUTHORITY contract and supersedes earlier proposals that made the YAML ledger the sole allocator or demoted `aid-claims` refs.

- **A — sole allocation authority:** `refs/heads/aid-claims/<AID>`. New claims use exactly one create-only `POST /git/refs`; only HTTP 201 establishes allocation. Existing refs are never overwritten or force-updated.
- **B — read-only projection and historical ledger:** `refs/heads/work-item-claims`, containing `14-ai-development/work-items/registry/work-item-claims.yaml`. For new claims B is projected only after A succeeds. B cannot independently allocate an ID.
- **D — base-tree historical reservation:** an ID present in the base tree remains reserved even if an older A or B representation is absent. B-only and D-only historical reservations remain unavailable and are preserved as `HISTORICAL_RESERVED`.

The controlled writer is `scripts/ci/claim_work_item.py`. It validates A/B/D, creates A first, projects B using compare-and-swap, then reads back both. A successful A creation is never rolled back because B projection fails. A-only means `WORK_ITEM_PROJECTION_INCOMPLETE`; B-only or D-only means `WORK_ITEM_ID_ALREADY_RESERVED`. `READY` requires verified A and B readback.

## DEF-gates-22 — claim authority

Adopt the A→B contract above. Preserve every historical `HISTORICAL_RESERVED` record. No checker, workflow, document, or operator instruction may describe B as the sole allocator or treat A as optional.

This documentation change does not claim any additional remote A ref, B projection, or historical ledger rewrite.

## DEF-gates-23 — prompt-to-commit trace debt

Keep newly introduced PR-delta findings distinct from unresolved historical `NO_TRACE` debt. The PR ratchet is incremental and MUST NOT be described as a complete historical-debt inventory. Historical `NO_TRACE` records remain visible in full audit output until explicitly resolved; base advancement alone is not resolution. A ratchet line disappearing after merge is not debt closure.

Previously reported `NO_TRACE=181`, `TRACEABLE=15`, and PR #1640 observations are operator-reported historical measurements, not current counts.

## DEF-gates-25 — branch-protection truthfulness

Separate measured current state from target state. Repository prose MUST NOT describe a protection API value as effective without readback of the exact payload. Targets must be labelled as targets.

AID-2026-417 records an operator-reported 2026-11-29 read of `strict=false` and 17 required contexts, contrasting with governance prose stating `strict=true` and 16 platform-required contexts. It also reports 19 declared contexts, including two non-required contexts. These are historical operator-reported observations, not a fresh read at this commit.

No branch-protection API mutation is made or claimed. Any target change requires authorized approval, a narrow update, and readback of the complete payload. Set-inclusion validation alone does not prove strict mode or prose counts.

## Adoption and limits

ADR-10 (`ADR-010-DUAL-AUTHORITY-WORK-ITEM-CLAIMS.md`) is adopted as the durable decision record for DEF-gates-22. This ruling records dispositions for all three defects.

This documentation change does not claim a GitHub A claim or B projection for AID-2026-1200, a branch-protection change, CI success, PR creation, or merge. Those require authenticated remote operations and readbacks.
