---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    en: "docs/en/14-ai-development/reports/convergence-pr-3960-issue-4031.md"
    zh-CN: "docs/zh-CN/14-ai-development/reports/convergence-pr-3960-issue-4031.md"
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
        - "14-ai-development/reports/convergence-pr-3960-issue-4031.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-29"
      last_verification_note: "Explicit-parent replay for PR #3960 onto main 1708328fe0: 12 conflicts (8/12 exact main/release parity), 2 dead refactored modules omitted, 0 merge-back conflicts; 87 targeted DSSE/redteam/hygiene tests passed."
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
    canonical_scope: "Conflict-resolved combine replay verification record for PR #3960 onto origin/main."
    canonical_scope_id: "ai-development/convergence-pr-3960-issue-4031-release-2026-12-29"
    canonical_scope_keywords:
      - "convergence-verification"
      - "pr-3960"
      - "issue-4031"
      - "release-2026-12-29"
      - "cherry-pick-conflict-after-main-hotfix"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Convergence Verification Record: PR #3960 (Issue #4031)

- **Target Historical PR**: `#3960` (`3b6ee2232eac6120c3d5ae6b43f4c18a6624576a`) — `feat(sec12-06): add APR-2026 v2 DSSE validator and 9-vector CVE redteam gate (Refs #4031)`
- **Attestation PR**: `#4635` (merged)
- **Related issue(s)**: `#4031`
- **Track classification**: `cherry_pick_conflict_after_main_hotfix`
- **Verification baseline**: `origin/main` @ `1708328fe0f65dd84aa6a0f6d6261d8f68dee3b8`; `origin/release/2026-12-29` @ `c0c375c4ee0044c0b4669a7a4a3726326333a10a`
- **Source parent**: `a320fe3c4cab768b4cf9a40d61991399b72eb11c`
- **Direct cherry-pick**: exit `1`; 12 conflicted paths: `.github/workflows/pr-gate.yml`, `.github/workflows/repository-hygiene.yml`, `14-ai-development/work-items/AID-2027-1218/manifest.yaml`, `14-ai-development/work-items/AID-2027-1218/session-evidence.md`, `scripts/ci/aggregate_gov_doc_001_verdict.sh`, `scripts/ci/approval_dsse_crypto.py`, `scripts/ci/approval_dsse_selftest.py`, `scripts/ci/check_approval_dsse.py`, `scripts/ci/check_repository_hygiene.py`, `scripts/ci/hygiene_review_parser.py`, `scripts/ci/run_pr_gate_segments_456.sh`, and `scripts/ci/test_check_approval_dsse_security.py`.
- **Conflict-path comparison**: exact `(mode, blob)` parity between main and release on `8/12` paths. All core APR-2026 v2 DSSE validator, trust-root, redteam test, and `G1 APR-v2 DSSE Anti-Tamper Gate` functionality from `#3960` is already superseded on `origin/main` via `#4322`, `#4563/#4568`, `#4701`, `#4722`, and `#4858`. Current `origin/main` revisions were retained on all 12 conflicted paths (preserving later main security hotfixes and `aggregate_gov_doc_001_verdict.sh` removal), and the two dead modules refactored/deleted on both branches (`scripts/ci/hygiene_review_contract.py`, `scripts/ci/hygiene_work_items.py`) were not resurrected.
- **Combined main-side net diff**: synthetic commit `218451e75bf396dbf7a5d53be34cea996c8ec523`, tree `aa5376118c82f388e29e00045b55b635bd9480c6`; 1 file changed, `1` insertion, `0` deletions (`.github/workflows/ci-docs-protocol-hygiene.yml` wiring `test_check_repository_hygiene_trusted_roots.py`, already present on `origin/release/2026-12-29`).
- **Incremental merge-back**: `0` conflicts against `origin/release/2026-12-29`; merge-back tree: `d2e164f3249b32421f2f2c940c82660a3d20ca2c`.
- **Targeted tests**: `scripts/ci/check_approval_dsse.py --self-test` — 8/8 passed; `test_check_approval_dsse.py` + `test_check_approval_dsse_security.py` + `test_bmcp_transport_security_controls.py` — 71/71 passed; `scripts/test_check_repository_hygiene_trusted_roots.py` — 8/8 passed (87 total).
- **Carrier scope**: the reconciliation PR adds only this trilingual verification record. The synthetic main-side net diff above is replay evidence, not a production-code edit in the carrier branch.
