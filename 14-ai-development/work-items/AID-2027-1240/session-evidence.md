---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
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
        - "14-ai-development/work-items/AID-2027-1240/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-13"
      last_verification_note: "Records Issue #3101 cross-layer PermissionEpoch & #1191 Option C convergence and AID-2027-1240 registration; not Owner ratification."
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
    canonical_scope: "Informative worker-session provenance for Issue #4085 (tracks #3101) and AID-2027-1240."
    canonical_scope_id: "ai-development/aid-2027-1240-session-evidence"
    canonical_scope_keywords:
      - "session-evidence"
      - "issue-4085"
      - "issue-3101"
      - "aid-2027-1240"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Session Evidence — AID-2027-1240 (Issue #4085 / Tracks #3101)

## Work item

- **Work Item ID:** `AID-2027-1240`
- **Issue:** `#4085` (compliant target tracking issue; tracks `#3101`)
- **Pull Request:** `#4080`
- **Base Branch / SHA:** `release/2026-12-15` (`c49af4bfafa3216387a992361f677c0c4aa250bc`)
- **Source Branch:** `docs/issue-3101-permission-epoch-partial-scope`
- **Claim Ref:** `refs/heads/aid-claims/AID-2027-1240` (`28a8cbeb5bd9bea58b6f8386325c49e1cecf5c04`)
- **PR Binding Event Ref:** `refs/heads/aid-claim-events/AID-2027-1240/20261213T013115Z-67a5cae33efc` (`d1d0952bab3cef53512ce41e157d916f628c3d83`)
- **Date:** `2026-12-13`

## Session role / use case

Pure-architecture specification convergence for P0 Issue `#3101` (`09-security-governance`, `05-memory-runtime`, `08-bmcp-protocol`) and Work Item provenance registration (`AID-2027-1240`) targeting `release/2026-12-15`.

## Session identity

- `implementing_ai_session`: `NOT_EXPOSED_BY_PLATFORM` (platform session ID not exposed to the worker execution environment; see `manifest.yaml` `session_reference_status: NOT_RECORDED`).

## Actual AI input

Captured verbatim in `14-ai-development/work-items/AID-2027-1240/prompt-v1.md` (SHA-256 `7f84a96e58c9dbbfb18588b32cfbef1e48bbd1e6b2deb14dd8175dac6600a20f`, 3000 bytes, Git blob `ad4db46b3ea9efa5717ebf18a8a7e3d7b9795506`).

## AI-visible output

1. Added normative `§15.1` (`#partial-scope-projection-and-anti-leakage`) to `09-security-governance/scope-and-revocation-policy.md` (blob `d3a9a36014b86861b221d9d41ae0af3f51c62ee4`), `docs/en/09-security-governance/scope-and-revocation-policy.md` (blob `4227581ac24cf0309419c00b50bf51f7f095cb2f`), and `docs/zh-CN/09-security-governance/scope-and-revocation-policy.md` (blob `9b18c33871f070dff0daf5756f36ac13c9607335`), formally recording `#1191` Option C, clarifying that the security governance boundary (I) owns the anti-oracle `RESOURCE_NOT_FOUND` vs. `SCOPE_PROJECTION_DENIED` decision, and resolving the dangling `#partial-scope-projection-and-anti-leakage` anchor from `09-security-governance/partial-scope-projection-addendum.md`.
2. Updated `05-memory-runtime/working-set-and-cache.md` (blob `918ee541caaf335caa58e88ab7ecd79ac0a72941`), `docs/en/05-memory-runtime/working-set-and-cache.md` (blob `849d3ae24fd6afd5b4e8d00ae2cd8fc362efaa08`), and `docs/zh-CN/05-memory-runtime/working-set-and-cache.md` (blob `1cb9cdbafeedf67e2aeb58ac22f8e06494689f93`) to require `projection_kind` (`CANONICAL | PARTIAL_SCOPE_PROJECTION`) and `authorized_scope_fingerprint` cache-key isolation and immediate invalidation on `PERMISSION_EPOCH_RESYNC_FAILED`, positioned at the end of `## 8` before `## 9. Permission Revocation` so existing `AID-2026-345` carrier anchor line 106 remains unshifted.
3. Updated `08-bmcp-protocol/mcp-transport-and-memory-read-contract.md` (blob `279e4cfa3b3cdb99e95b2e234b7fc3aef1491e75`) and `08-bmcp-protocol/mcp-transport-and-memory-read-contract.en.md` (blob `135726fdbcb1b1da0e2fb7343b5aec4df5bd7f67`) §4.5 to mandate `MemoryReadPort` non-canonical projection discrimination (`projection_mode`, `is_canonical_memory_version: false`, `aggregate_derivation_policy`, fail-closed `NON_CANONICAL_PROJECTION_CONTRACT_VIOLATION`, and preserving Layer-09 anti-oracle `RESOURCE_NOT_FOUND` / `SCOPE_PROJECTION_DENIED` decisions without override).
4. Registered Work Item files `14-ai-development/work-items/AID-2027-1240/manifest.yaml`, `14-ai-development/work-items/AID-2027-1240/prompt-v1.md`, and `14-ai-development/work-items/AID-2027-1240/session-evidence.md` bound to `refs/heads/aid-claims/AID-2027-1240` and PR `#4080` (`refs/heads/aid-claim-events/AID-2027-1240/20261213T013115Z-67a5cae33efc`).


5. Narrowed the authoritative `claim_revision_refs` membership statement explicitly to `PARTIAL_SCOPE_PROJECTION` in the Layer-09 root contract (blob `f4a66f53d542b47fa26ba0f364afdee85e76e6da`) and scope/revocation policy (blob `d3a9a36014b86861b221d9d41ae0af3f51c62ee4`), with EN mirrors (blobs `f550a1a3728a76b18dbc14dd178fbed1d1e83b85` and `4227581ac24cf0309419c00b50bf51f7f095cb2f`) and zh-CN mirrors (blobs `ca3ecb975b22048beda415ce11177f943d24016d` and `9b18c33871f070dff0daf5756f36ac13c9607335`); all four mirror Source revision / 源版本 pointers bind the corresponding updated root blob.

## Verification commands for the rebased PR head

- `python3 scripts/check_document_management.py --require-changed origin/release/2026-12-15`
- `BASE_SHA=c49af4bfafa3216387a992361f677c0c4aa250bc HEAD_SHA=HEAD python3 scripts/check_bilingual_docs.py`
- `python3 scripts/check_source_revision_pointers.py`
- `python3 scripts/ci/check_repository_hygiene.py --base origin/release/2026-12-15 --head HEAD`
- `python3 scripts/ci/check_work_item_uniqueness.py --base origin/release/2026-12-15 --head HEAD --registry-ref origin/work-item-claims --remote origin --pull-request 4080 --repository oahcom/AiMemoryBrainArchitecture --pull-request-head-ref docs/issue-3101-permission-epoch-partial-scope`
- `GITHUB_REPOSITORY=oahcom/AiMemoryBrainArchitecture PR_NUMBER=4080 AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC=<UTC timestamp ending in Z> python3 -m scripts.governance.session_evidence.validate`

- Supporting repository-wide pointer cleanup: corrected the pre-existing English and Chinese `docs/en/02-domain-model/domain-extension-boundary.md` and `docs/zh-CN/02-domain-model/domain-extension-boundary.md` mirror pointers to root source blob `138d32c44b541713a97ba30b3b8b5705590852d5`; this was required for the repository-wide source-revision gate and did not alter the Layer-09/05/08 normative scope.
