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
- **Base Branch / SHA:** `release/2026-12-15` (`7d4ee2858abd2d9f1c398e83dd43671a5d0fdb22`)
- **Source Branch:** `fix/issue-3334-apr-dsse-redteam-gate`
- **Claim Ref:** `refs/heads/aid-claims/AID-2027-1218` (`cfd0f4c39551b63051cdc8de4b3bcf09e9ad1867`, principal `oahcom0831-design`)
- **Date:** `2026-12-12`

## Session role / use case

AI-assisted implementation, fast-track `DIRECTORY_TO_OWNER` compliance remediation for `trusted-roots`, local CI gate verification, and Work Item provenance registration for Issue #4031 / PR #3960 (`AID-2027-1218`) targeting `release/2026-12-15`.

## Session identity

- `implementing_ai_session`: `NOT_EXPOSED_BY_PLATFORM` (platform session ID not exposed to the worker execution environment; see `manifest.yaml` `session_reference_status: NOT_RECORDED`).

## Actual AI input

Captured verbatim in `14-ai-development/work-items/AID-2027-1218/prompt-v1.md` (SHA-256 `3aa45f63aa40576e8185fde26573d8ac9e5c30f5ec82d81ff6e552666d18fc7f`, 2721 bytes, Git blob `0e3f78a966b0a0ff596f2ba8ba07f9f96c3786f0`).

## AI-visible output

1. Delivered the `SEC12-06` APR-2026 v2 DSSE/Sigstore anti-tamper validator (`scripts/ci/check_approval_dsse.py`, `scripts/ci/approval_dsse_crypto.py`, `scripts/ci/approval_dsse_selftest.py`), offline signer trust-root registry (`trusted-roots/approval-signers.json`), and bilingual governance/BMCP specification updates; the 12-file CVE Red-Team slice (`scripts/ci/check_cve_redteam_gate.py`, `scripts/ci/test_check_cve_redteam_gate.py`, `.github/workflows/security-redteam-gate.yml`, `02-domain-model/sqlite-adapter-cve-hardening-addendum.md` and mirrors, and `09-security-governance/` security docs and mirrors) has been independently split into child PR `#4188`.
2. Verified the existing `"trusted-roots": "I"` mapping loaded from `scripts/ci/config/release-owners.json` by `scripts/ci/fast_track/path_owner_resolver.py`, added regression coverage in `tests/ci/fast_track/test_path_owner_resolver.py`, and synchronized Section 3.1 of `00-governance/release-fast-track-preapproval-contract.md` and its `docs/en/` and `docs/zh-CN/` mirrors.
3. Claimed `refs/heads/aid-claims/AID-2027-1218` bound to Issue `#4031` / PR `#3960` and registered `14-ai-development/work-items/AID-2027-1218/` (`manifest.yaml`, `prompt-v1.md`, `session-evidence.md`).
4. Verified local `document_management`, `session_evidence`, `work_item_uniqueness`, `repository_hygiene`, fast-track resolver unit tests, and DSSE/CVE red-team unit tests pass 100%.
5. Losslessly extracted the 5-file `scripts/ci/check_repository_hygiene.py` modularization refactor (`check_repository_hygiene.py`, `hygiene_manifest_checks.py`, `hygiene_path_admission.py`, `hygiene_review_parser.py`, `hygiene_review_ratchet.py`) into standalone PR `#4092` (Issue `#4091` / `AID-2027-1249`) and split the 12-file CVE Red-Team slice into child PR `#4188`, scoping PR `#3960` to its exact 30 changed files (`30/30`, including `scripts/ci/approval_dsse_trust_roots.py` and `scripts/ci/test_bmcp_transport_security_controls.py`, with `scripts/test_check_repository_hygiene_trusted_roots.py` covering trusted-roots admission rather than modifying `scripts/test_check_repository_hygiene.py`).
6. Synced latest `origin/release/2026-12-15` (`b2830d5343fab86e0f66efaaf3515b597b81980a`) cleanly into PR `#3960`, bound KMS declared algorithm to public key type/curve in `scripts/ci/approval_dsse_crypto.py` with negative regression tests, and refreshed `AID-2027-1218` `base_commit_sha` and `blob_sha` pins.
7. **Runtime Verification Boundary (Contract Pre-Gate):** Confirmed the repository currently contains no BMCP Rust/production transport runtime implementation (`crates/` absent). `scripts/ci/test_bmcp_transport_security_controls.py` is explicitly documented as a `SPEC-DEFINED` contract reference guard and bilingual parity unit test rather than a production runtime substitute; actual production endpoint enforcement depends on subsequent Rust/runtime implementation.

### Blind Round-2 P1 Closure (2026-12-15)
- **P1-a**: Expanded `AID-2027-1218/manifest.yaml` `scope.in_scope` and `implementation.files_changed` to cover all PR #3960 changed files (now 30/30 after extracting `scripts/ci/approval_dsse_trust_roots.py`), populated `session_evidence[0].issue_refs` with `["#4031"]`, synced `base_commit_sha` to merge-base with `origin/release/2026-12-15` (`b2830d5343fab86e0f66efaaf3515b597b81980a`), and re-pinned all `blob_sha` values to exact working-tree/HEAD blobs.
- **P1-b**: Wired `OUT_APR_DSSE_GATE: ${{ steps.apr_dsse_gate.outcome }}` into `.github/workflows/pr-gate.yml` (`Aggregate GOV-DOC-001 structural checks verdict`) and added `apr_dsse_gate=${OUT_APR_DSSE_GATE:-}` to the blocking hard-gate loop in `scripts/ci/aggregate_gov_doc_001_verdict.sh`.

### Round-3 P1 Security & Metadata Closure (2026-12-15)
- **R2 P1-01 (Trust-Root Binding & Non-Downgradeable Quorum Floor)**: Extracted `scripts/ci/approval_dsse_trust_roots.py` (keeping all CI modules strictly `< 1,000` lines), enforced hard non-downgradeable floors (`required_v2_signatures >= 2`, `distinct_roles_required is True`), bound default `trusted-roots/approval-signers.json` loading in `scripts/ci/check_approval_dsse.py` to protected `--base-ref` (`git show <base-ref>:trusted-roots/approval-signers.json`), blocked candidate PR threshold downgrades, forbidden-list removals, deletions, trust-root/APR co-mutations, and bootstrap v2 self-authorization, and added 5 negative regression tests in `scripts/ci/test_check_approval_dsse_security.py`.
- **R1 P1-01 (Work-Item Metadata Sync)**: Updated `AID-2027-1218/manifest.yaml` (`base_commit_sha`, `scope.in_scope`, `implementation.files_changed`, `prompt_file_commit_sha`, and all `documentation[].blob_sha` pins) and unified `session-evidence.md` changed-file counts to `30/30`.

### Release-Train Base Sync (2026-12-15)
- Merged latest `origin/release/2026-12-15` (`7d4ee2858abd2d9f1c398e83dd43671a5d0fdb22`) cleanly into PR `#3960` (`behind_by == 0`), refreshed `AID-2027-1218` `base_commit_sha` and `documentation[].blob_sha` pins, and re-verified local GOV-DOC-001 and DSSE/security unit test suites.
