---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Owner A"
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
        - "14-ai-development/work-items/AID-2027-1230/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-12"
      last_verification_note: "Records Issue #4075 implementation and AID-2027-1230 registration; not Owner ratification."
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
    canonical_scope: "Informative worker-session provenance for Issue #4075 and AID-2027-1230."
    canonical_scope_id: "ai-development/aid-2027-1230-session-evidence"
    canonical_scope_keywords:
      - "session-evidence"
      - "manifest-base-pointers"
      - "squash-provenance"
      - "repository-hygiene"
      - "issue-4075"
      - "aid-2027-1230"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Session Evidence — AID-2027-1230 (Issue #4075)

## Work item

- **Work Item ID:** `AID-2027-1230`
- **Issue:** `#4075` (`Replace hardcoded #4036 exemption with deterministic squash/release provenance`)
- **Pull Request:** `#4064`
- **Initial Execution Baseline:** `release/2026-12-12` (`a36c675db317fcd6d68529ceed2d7e8904271d22`)
- **Current PR Target Base:** `release/2026-12-13` (`858b0ca823d97bb715ff71c214cf31b658b41359`)
- **Source Branch:** `fix/issue-4059-manifest-base-pointer-squash-provenance`
- **Claim Ref:** `refs/heads/aid-claims/AID-2027-1230` (`bd1d1d44d241a6e3687d2152433e3b34044cdbfa`, principal `oahcom0831-design`)
- **Date:** `2026-12-12`

## Session role / use case

AI-assisted implementation, verification, and Work Item provenance registration for Issue `#4075` / PR `#4064` (`AID-2027-1230`) targeting `release/2026-12-13` (`858b0ca823d97bb715ff71c214cf31b658b41359`; initial execution baseline `release/2026-12-12`).

## Session identity

- `implementing_ai_session`: `NOT_EXPOSED_BY_PLATFORM` (platform session ID not exposed to the worker execution environment; see `manifest.yaml` `session_reference_status: NOT_RECORDED`).

## Actual AI input

Captured verbatim in `14-ai-development/work-items/AID-2027-1230/prompt-v1.md`.

> **Issue Rebinding & Audit Note (`#4068 -> #4075`):** `prompt-v1.md` is an immutable verbatim executed-prompt snapshot locked by `prompt_sha256` (`c557997739183e39192561ad7152e34a164f3cb0801184a701d04e5a9aa56e8c`) and `prompt_file_blob_sha` (`b8b7c45a6c39f4c352f45b0a3ff4aede2a2ae57d`) in `manifest.yaml`. It therefore preserves its original references to Issue `#4068` and the initial `--base-commit` draft. Subsequently, PR `#4064` and Work Item `AID-2027-1230` were rebound from `#4068` to compliant Issue `#4075`, and Round-1 audit remediation removed the unused `--base-commit` CLI flag and `.github/workflows/repository-hygiene.yml` pass-through so all provenance checks execute unconditionally via `is_verified_squashed_release_base`.

## AI-visible output

1. Removed `_HISTORICAL_SQUASHED_RELEASE_BASE_COMMITS` in `scripts/ci/check_manifest_base_pointers.py` and implemented deterministic fail-closed `is_verified_squashed_release_base` (restricted to protected `release/*` branch refs and successor release-branch provenance) without dead CLI flags.
2. Expanded unit test coverage to 47 tests (25 subtests) across `scripts/ci/test_check_manifest_base_pointers.py` (709 LOC, blob `ce7e24d68711a97cd9c634895f3c47e106b5b2f8`) and `scripts/ci/test_check_manifest_base_pointers_release_promotion.py` (534 LOC, blob `e22ab41e0a0ffda63a8a5be0cb65230acb931f5c`), keeping all files `<1000 LOC`, and removed the unused `--base-commit` pass-through from `.github/workflows/repository-hygiene.yml`.
3. Claimed immutable create-only A-claim `refs/heads/aid-claims/AID-2027-1230` (`bd1d1d44d241a6e3687d2152433e3b34044cdbfa`, recording `pull_request_number: 4064` and initial `issue_number: 4068`, subsequently closed as `not_planned` duplicate of `#4075`), verified B-ledger projection on `origin/work-item-claims` (`pull_request: 4064`, `ref_commit_sha: bd1d1d44d241a6e3687d2152433e3b34044cdbfa`) via `claim_work_item.py --repair-projection`, and registered Work Item bundle `14-ai-development/work-items/AID-2027-1230/` (`manifest.yaml`, `prompt-v1.md`, `session-evidence.md`) tracking active compliant Issue `#4075`.
4. **R1 P1-01 Security Remediation (`2026-12-13`)**: Removed plain mutable `refs/tags/{branch}` / `refs/tags/release/` resolution paths from `scripts/ci/check_manifest_base_pointers.py` and added negative security tests covering direct and successor release-tag impersonation.
5. **R2 P1-01 & P1-02 Remediation (`2026-12-13`)**:
   - **P1-01 (Archive Tag Trust Anchor Removal)**: Removed unprotected `refs/tags/archive/release/*` and `refs/tags/archive/release-YYYY-MM-DD` trust anchors from `scripts/ci/check_manifest_base_pointers.py` (`resolve_release_branch`, `list_release_branches`, and docstrings; 957 LOC, blob `f85a0d54922e16ae5f21390989db06c5dffb287f`) because repository Rulesets (`28372909`, `28908783`) protect branches only (`target: branch`) and do not enforce tag immutability; kept fail-closed resolution restricted strictly to protected `refs/remotes/origin/release/*` and `refs/heads/release/*` branch refs. Updated `scripts/ci/test_check_manifest_base_pointers_release_promotion.py` (`test_deleted_release_branch_rejects_unprotected_archive_and_release_tags`, 534 LOC, blob `e22ab41e0a0ffda63a8a5be0cb65230acb931f5c`) to assert fail-closed rejection (`returncode == 1`, `reason=commit_is_not_ancestor`) for both annotated and lightweight `archive/release/*` and `archive/release-YYYY-MM-DD` tags.
   - **P1-02 (A-claim / B-ledger / Issue Provenance Reconciliation)**: Verified `check_work_item_claims.py` (PASS), `check_work_item_uniqueness.py` (PASS), and `claim_work_item.py --id AID-2027-1230 --pull-request 4064 --repair-projection` (PASS; B-ledger aligned to `bd1d1d44d241a6e3687d2152433e3b34044cdbfa`), and reconciled wording across `manifest.yaml`, `session-evidence.md`, and PR `#4064` body so immutable A-claim (`#4068`, closed `not_planned` duplicate) vs active compliant tracking Issue (`#4075`) provenance is explicit and consistent.
