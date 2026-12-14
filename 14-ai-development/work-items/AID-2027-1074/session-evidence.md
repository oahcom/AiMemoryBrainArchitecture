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
        - "14-ai-development/work-items/AID-2027-1074/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-12"
      last_verification_note: "Records Track 97 1-to-1 Work Item AID-2027-1074 implementation and verification evidence for Issue #1831; not Owner ratification or independent acceptance."
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: "Informative worker-session provenance for Issue #1831 and AID-2027-1074."
    canonical_scope_id: "ai-development/AID-2027-1074-session-evidence"
    canonical_scope_keywords:
      - "session-evidence"
      - "issue-1831"
      - "aid-claims"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    en: null
    zh-CN: null
---
# Session Evidence

## Work item

AID-2027-1074 — fix(governance): add stale work-item claim ref lifecycle auditor and regression tests (#1831).

## Session role / use case

AI-assisted Track 97 implementation and verification for Issue `#1831`, atomically claiming `AID-2027-1074` via `scripts/ci/claim_work_item.py` and delivering the stale claim ref lifecycle auditor, regression test suite, workflow registration, and 3-file Work Item bundle. This record does not claim independent review, Owner ratification, or `AIMBA_REVIEW_EVIDENCE`.

## Session identity

implementing_ai_session: NOT_AVAILABLE

- `session_reference_status`: `NOT_RECORDED`.
- No unrelated session or conversation UUID is substituted.

## Actual AI input

The exact Track 97 task prompt is archived verbatim in `14-ai-development/work-items/AID-2027-1074/prompt-v1.md` (SHA-256 `a5a352eac2f10aa20537931ae7cf5b07ec4d3ff2a5a16755cb1b6d05e9b42761`, 556 bytes).

## AI-visible output

- Added `scripts/ci/audit_stale_work_item_claims.py` defining and auditing the logical-retirement lifecycle of immutable `refs/heads/aid-claims/AID-*` references against the base tree.
- Added `scripts/ci/test_audit_stale_work_item_claims.py` (19 passing regression tests covering retired merged claims, manifest-only updates, `PR_BOUND` transfers, source-branch PR disambiguation, unresolved terminal-PR fail-closed behavior, corrupt/mismatched/conflicting event ordering, contested/unverified stale claims, active-claim collisions, duplicate-ID detection, and CLI flags; includes 17 malformed-record subtests plus 8 malformed/conflicting event-order subcases).
- Updated `scripts/ci/work_item_claim_events.py` helper support and registered both scripts in `.github/workflows/repository-hygiene.yml` for `check_test_reachability.py` compliance.
- Audited live `AID-2026-400` (`RETIRED_HISTORICAL`, PR `#1689` MERGED), `AID-2026-437` (`RETIRED_HISTORICAL`, PR `#1739` MERGED), and `AID-2026-438` (`STALE_CONTESTED`, PR `#1767` CLOSED) against `c72d25639571977d978ce85e9683b10e2ee5b4bd` (822 total claim refs, 517 in base tree).
- Claimed `AID-2027-1074` atomically via `scripts/ci/claim_work_item.py` (`refs/heads/aid-claims/AID-2027-1074` + `origin/work-item-claims` projection).

## Verification boundary

Covers all 8 files declared in `14-ai-development/work-items/AID-2027-1074/manifest.yaml` (including `scripts/ci/work_item_claim_events.py` and `scripts/ci/check_work_item_claims.py`). Does not modify `crates/**`, `main`, `14-ai-development/work-items/INDEX.md`, or branch protection.
- Pull Request: #4004 (https://github.com/oahcom/AiMemoryBrainArchitecture/pull/4004)
- body_sha256: `a3ca8f426fdfb89d04f9dc7918978099e39c3aa5a99b41618b1838de1a4540ab`
