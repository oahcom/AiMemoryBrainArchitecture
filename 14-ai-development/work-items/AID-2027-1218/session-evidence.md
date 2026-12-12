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
      last_verification_note: "Records Issue #4031 (replacing #3334) / PR #3960 implementation, DIRECTORY_TO_OWNER mapping, and AID-2027-1218 registration; not Owner ratification."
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
    canonical_scope: "Informative worker-session provenance for Issue #4031 / PR #3960 and AID-2027-1218."
    canonical_scope_id: "ai-development/aid-2027-1218-session-evidence"
    canonical_scope_keywords:
      - "session-evidence"
      - "issue-4031"
      - "issue-3334"
      - "pr-3960"
      - "aid-2027-1218"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Session Evidence — AID-2027-1218 (Issue #4031 / PR #3960)

## Work item

- **Work Item ID:** `AID-2027-1218`
- **Issue:** `#4031` (replacing `#3334`, `[SEC12-06][P0][Owner I+A+H+C] APR-2026 v2 DSSE/Sigstore anti-tamper validator & 9-vector CVE red-team gate`)
- **Pull Request:** `#3960`
- **Base Branch / SHA:** `release/2026-12-12` (`ecd1f4dfc662e389ddfdcc63393f2d8153d3b1ea`)
- **Source Branch:** `fix/issue-3334-apr-dsse-redteam-gate`
- **Claim Ref:** `refs/heads/aid-claims/AID-2027-1218` (`cfd0f4c39551b63051cdc8de4b3bcf09e9ad1867`, principal `oahcom0831-design`)
- **Date:** `2026-12-12`

## Session role / use case

AI-assisted implementation, fast-track `DIRECTORY_TO_OWNER` compliance remediation for `trusted-roots`, local CI gate verification, and Work Item provenance registration for Issue #4031 / PR #3960 (`AID-2027-1218`) targeting `release/2026-12-12`.

## Session identity

- `implementing_ai_session`: `NOT_EXPOSED_BY_PLATFORM` (platform session ID not exposed to the worker execution environment; see `manifest.yaml` `session_reference_status: NOT_RECORDED`).

## Actual AI input

Captured verbatim in `14-ai-development/work-items/AID-2027-1218/prompt-v1.md` (SHA-256 `3aa45f63aa40576e8185fde26573d8ac9e5c30f5ec82d81ff6e552666d18fc7f`, 2721 bytes, Git blob `0e3f78a966b0a0ff596f2ba8ba07f9f96c3786f0`).

## AI-visible output

1. Delivered the `SEC12-06` APR-2026 v2 DSSE/Sigstore anti-tamper validator (`scripts/ci/check_approval_dsse.py`, `scripts/ci/approval_dsse_crypto.py`, `scripts/ci/approval_dsse_selftest.py`), 9-vector CVE red-team regression gate (`scripts/ci/check_cve_redteam_gate.py`, `.github/workflows/security-redteam-gate.yml`), offline signer trust-root registry (`trusted-roots/approval-signers.json`), and bilingual governance/security/BMCP/SQLite hardening specification updates.
2. Added `"trusted-roots": "I"` to `DIRECTORY_TO_OWNER` in `scripts/ci/fast_track/path_owner_resolver.py`, added regression coverage in `tests/ci/fast_track/test_path_owner_resolver.py`, and synchronized Section 3.1 of `00-governance/release-fast-track-preapproval-contract.md` and its `docs/en/` and `docs/zh-CN/` mirrors.
3. Claimed `refs/heads/aid-claims/AID-2027-1218` bound to Issue `#4031` / PR `#3960` and registered `14-ai-development/work-items/AID-2027-1218/` (`manifest.yaml`, `prompt-v1.md`, `session-evidence.md`).
4. Verified local `document_management`, `session_evidence`, `work_item_uniqueness`, `repository_hygiene`, fast-track resolver unit tests, and DSSE/CVE red-team unit tests pass 100%.
