---
document_metadata:
  domain: ai-development
  role: work-record
  steward: USER-PRINCIPAL-DELEGATED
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
- **Current PR Target Base:** `release/2026-12-13` (`4652786f5da32ca2d78e88fb3964d666e3dd2535`)
- **Source Branch:** `fix/issue-4059-manifest-base-pointer-squash-provenance`
- **Claim Ref:** `refs/heads/aid-claims/AID-2027-1230` (`bd1d1d44d241a6e3687d2152433e3b34044cdbfa`, principal `oahcom0831-design`)
- **Date:** `2026-12-12`

## Session role / use case

AI-assisted implementation, verification, and Work Item provenance registration for Issue `#4075` / PR `#4064` (`AID-2027-1230`) targeting `release/2026-12-13` (`4652786f5da32ca2d78e88fb3964d666e3dd2535`; initial execution baseline `release/2026-12-12`).

## Session identity

- `implementing_ai_session`: `NOT_EXPOSED_BY_PLATFORM` (platform session ID not exposed to the worker execution environment; see `manifest.yaml` `session_reference_status: NOT_RECORDED`).

## Actual AI input

Captured verbatim in `14-ai-development/work-items/AID-2027-1230/prompt-v1.md`.

> **Issue Rebinding & Audit Note (`#4068 -> #4075`):** `prompt-v1.md` is an immutable verbatim executed-prompt snapshot locked by `prompt_sha256` (`18d5c1de9ff145d2c7be48453c33d03c906004cef8ae290c483b76cec4ee09fd`) and `prompt_file_blob_sha` (`541cc34fb865c69ed991eac69ae7850a5e07792b`) in `manifest.yaml`. It therefore preserves its original references to Issue `#4068` and the initial `--base-commit` draft. Subsequently, PR `#4064` and Work Item `AID-2027-1230` were rebound from `#4068` to compliant Issue `#4075`, and Round-1 audit remediation removed the unused `--base-commit` CLI flag and `.github/workflows/repository-hygiene.yml` pass-through so all provenance checks execute unconditionally via `is_verified_squashed_release_base`.

## AI-visible output

1. Removed `_HISTORICAL_SQUASHED_RELEASE_BASE_COMMITS` in `scripts/ci/check_manifest_base_pointers.py` and implemented deterministic fail-closed `is_verified_squashed_release_base` (restricted to remote `refs/remotes/origin/release/*` convergence refs and successor remote release-branch provenance under CI-controlled checkout; GitHub Ruleset / branch-protection enforcement is a separate repository-administration boundary) without dead CLI flags.
2. Expanded unit test coverage to 47 tests (25 subtests) across `scripts/ci/test_check_manifest_base_pointers.py` (709 LOC, blob `ce7e24d68711a97cd9c634895f3c47e106b5b2f8`) and `scripts/ci/test_check_manifest_base_pointers_release_promotion.py` (591 LOC, blob `211cddfae8d8e095e606701a4cd74759e56bab4e`), keeping all files `<1000 LOC`, and removed the unused `--base-commit` pass-through from `.github/workflows/repository-hygiene.yml`.
3. Claimed immutable create-only A-claim `refs/heads/aid-claims/AID-2027-1230` (`bd1d1d44d241a6e3687d2152433e3b34044cdbfa`, recording `pull_request_number: 4064` and initial `issue_number: 4068`, subsequently closed as `not_planned` duplicate of `#4075`), verified B-ledger projection on `origin/work-item-claims` (`pull_request: 4064`, `ref_commit_sha: bd1d1d44d241a6e3687d2152433e3b34044cdbfa`) via `claim_work_item.py --repair-projection`, and registered Work Item bundle `14-ai-development/work-items/AID-2027-1230/` (`manifest.yaml`, `prompt-v1.md`, `session-evidence.md`) tracking active compliant Issue `#4075`.
4. **R1 P1-01 Security Remediation (`2026-12-13`)**: Removed plain mutable `refs/tags/{branch}` / `refs/tags/release/` resolution paths from `scripts/ci/check_manifest_base_pointers.py` and added negative security tests covering direct and successor release-tag impersonation.
5. **R2 P1-01 & P1-02 Remediation (`2026-12-13`)**:
   - **P1-01 (Archive Tag Trust Anchor Removal)**: Removed unprotected `refs/tags/archive/release/*` and `refs/tags/archive/release-YYYY-MM-DD` trust anchors from `scripts/ci/check_manifest_base_pointers.py` (`resolve_release_branch`, `list_release_branches`, and docstrings; 957 LOC, blob `f85a0d54922e16ae5f21390989db06c5dffb287f`) because repository Rulesets (`28372909`, `28908783`) protect branches only (`target: branch`) and do not enforce tag immutability; kept fail-closed resolution restricted to release branch refs (further narrowed in item 6 below to remote `refs/remotes/origin/release/*` only, rejecting local `refs/heads/release/*`). Updated `scripts/ci/test_check_manifest_base_pointers_release_promotion.py` (`test_deleted_release_branch_rejects_unprotected_archive_and_release_tags`, 534 LOC, blob `e22ab41e0a0ffda63a8a5be0cb65230acb931f5c`) to assert fail-closed rejection (`returncode == 1`, `reason=commit_is_not_ancestor`) for both annotated and lightweight `archive/release/*` and `archive/release-YYYY-MM-DD` tags.
   - **P1-02 (A-claim / B-ledger / Issue Provenance Reconciliation)**: Verified `check_work_item_claims.py` (PASS), `check_work_item_uniqueness.py` (PASS), and `claim_work_item.py --id AID-2027-1230 --pull-request 4064 --repair-projection` (PASS; B-ledger aligned to `bd1d1d44d241a6e3687d2152433e3b34044cdbfa`), and reconciled wording across `manifest.yaml`, `session-evidence.md`, and PR `#4064` body so immutable A-claim (`#4068`, closed `not_planned` duplicate) vs active compliant tracking Issue (`#4075`) provenance is explicit and consistent.
6. **R2 Trust-Boundary & Baseline Sync Remediation (`2026-12-13`)**:
   - **P1 (Local `refs/heads/release/*` Trust Anchor Removal & Trust-Boundary Calibration)**: Removed local `refs/heads/release/*` / `refs/heads/{branch}` lookup and listing from `resolve_release_branch` and `list_release_branches` in `scripts/ci/check_manifest_base_pointers.py` (953 LOC, blob `2d947657b99a662f76a2182503ad1b3cc2789b81`) so provenance verification strictly trusts remote `refs/remotes/origin/release/*` convergence pointers under CI-controlled checkout. Calibrated docstrings and evidence wording to clarify that GitHub Ruleset / branch-protection enforcement on `release/*` (where Ruleset `28908783` currently restricts branch creation only) is a separate repository-administration boundary. Refactored `scripts/ci/test_check_manifest_base_pointers_release_promotion.py` (591 LOC, blob `211cddfae8d8e095e606701a4cd74759e56bab4e`) to push/fetch against a real bare `origin` remote and added fail-closed negative assertions (`returncode == 1`, `reason=commit_is_not_ancestor`) proving forged local `refs/heads/release/*` branches (both direct and successor) are rejected.
   - **P2 (Baseline Note Sync)**: Synced `Current PR Target Base` to `release/2026-12-13` (`4652786f5da32ca2d78e88fb3964d666e3dd2535`), aligned with `manifest.yaml` `base_commit_sha`.
