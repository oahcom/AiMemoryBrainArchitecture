---
document_metadata:
  domain: ai-development
  role: work-record
  steward: Architecture Governance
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
        - "14-ai-development/work-items/AID-2027-964/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-11"
      last_verification_note: "Records AID-2027-964 TIER_3_OS_KEYCHAIN_ONLY offline lease fail-closed remediation and bilingual mirror sync for PR #3934; not Owner ratification or independent acceptance."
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
    canonical_scope: "Informative worker-session provenance for PR #3934 and AID-2027-964."
    canonical_scope_id: "ai-development/AID-2027-964-session-evidence"
    canonical_scope_keywords:
      - "session-evidence"
      - "pr-3934"
      - "tier3-offline-lease-fail-closed"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    en: null
    zh-CN: null
---
# Session Evidence

## Work item

AID-2027-964 — fix(owner-i): tighten TIER_3_OS_KEYCHAIN_ONLY offline lease ceiling to 0 ms fail-closed (PR `#3934`, Issue `#1868`, targeting `release/2026-12-11`).

## Session role / use case

AI-assisted fail-closed contract remediation for `10-storage-consistency/unified-forget-restore-fenced-witness-contract.md` (§7.2) and its `docs/en/` and `docs/zh-CN/` mirrors, plus `AID-2027-964` work-item provenance registration. Does not claim independent review, Owner ratification, or `AIMBA_REVIEW_EVIDENCE`.

## Session identity

implementing_ai_session: 7f7e40b5-8b24-426d-a4be-a70e40a27552

- `session_reference_status`: `RECORDED`.
- Recorded implementing AI session UUID v4 matches `manifest.yaml` (`implementing_ai_session` and `review.implementation_identity`).

## Actual AI input

The exact task prompt snapshot is archived verbatim in `14-ai-development/work-items/AID-2027-964/prompt-v1.md` (SHA-256 `53b16ebd1820164a40d716a1d181a07da5455e8e69308e64e22b18ae4d1857d8`, 1297 bytes).

## AI-visible output

- Claimed `AID-2027-964` atomically via `scripts/ci/claim_work_item.py` bound directly to PR `#3934`.
- Split `TIER_2_HW_KEY_ATTESTED_NO_NV` and `TIER_3_OS_KEYCHAIN_ONLY` in §7.2 item 1 and tightened `TIER_3_OS_KEYCHAIN_ONLY` deterministic offline lease hard ceiling to `= 0 ms` (fail-closed).
- Restricted positive offline lease validation to `Tiers 1–2` and expanded strict zero enforcement (`max_offline_witness_sync_lease_ms == 0`) to `Tiers 3–4`.
- Synchronized `docs/en/10-storage-consistency/unified-forget-restore-fenced-witness-contract.md` and `docs/zh-CN/10-storage-consistency/unified-forget-restore-fenced-witness-contract.md` with updated `Source revision` / `源版本` pointers.

## Verification boundary

This Work Item covers the 3 scoped contract files of PR `#3934` plus the 3 `AID-2027-964` Work Item files.

## Acceptance and authority

Informative provenance record only. Does not constitute Product Owner or Architecture Governance approval, independent review, or merge authorization.

## Final disposition

- Disposition: IMPLEMENTED for `AID-2027-964` (PR `#3934`).
- Reviewer identity: `Architecture Governance` (independent review pending).
- Owner approval: `PENDING`.
