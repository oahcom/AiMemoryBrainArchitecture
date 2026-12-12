---
document_metadata:
  domain: ai-development
  role: work-record
  steward: NOT_ASSIGNED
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
        - "14-ai-development/work-items/AID-2027-1218/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-12"
      last_verification_note: "Prompt snapshot for Issue #4031 (replacing #3334) / PR #3960 (AID-2027-1218)."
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
    canonical_scope: "Executed prompt snapshot for Issue #4031 / PR #3960 (AID-2027-1218)."
    canonical_scope_id: "ai-development/aid-2027-1218-prompt-v1"
    canonical_scope_keywords:
      - "prompt"
      - "issue-4031"
      - "issue-3334"
      - "pr-3960"
      - "aid-2027-1218"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Executed Prompt Snapshot — AID-2027-1218 (Issue #4031 / PR #3960)

1. Implement the `SEC12-06` APR-2026 v2 DSSE / Sigstore anti-tamper validator (`scripts/ci/check_approval_dsse.py`, `scripts/ci/approval_dsse_crypto.py`, `scripts/ci/approval_dsse_selftest.py`), offline trust-root signer registry (`trusted-roots/approval-signers.json`), and 9-vector CVE red-team regression gate (`scripts/ci/check_cve_redteam_gate.py`, `.github/workflows/security-redteam-gate.yml`) with bilingual threat-model, SQLite CVE hardening, and BMCP contract updates.
2. Map `trusted-roots` to Owner `I` in `scripts/ci/fast_track/path_owner_resolver.py` (`DIRECTORY_TO_OWNER`), sync unit tests (`tests/ci/fast_track/test_path_owner_resolver.py`), and update `00-governance/release-fast-track-preapproval-contract.md` plus its `docs/en/` and `docs/zh-CN/` mirrors so `trusted-roots/approval-signers.json` resolves cleanly under fast-track owner checks.
3. Claim `refs/heads/aid-claims/AID-2027-1218` bound to Issue `#4031` / PR `#3960` and register `14-ai-development/work-items/AID-2027-1218/` (`manifest.yaml`, `prompt-v1.md`, `session-evidence.md`) conforming to Metadata Schema v4, ensuring all modified/added files remain compliant and local `document_management`, `session_evidence`, `work_item_uniqueness`, and `repository_hygiene` gates pass 100%.
