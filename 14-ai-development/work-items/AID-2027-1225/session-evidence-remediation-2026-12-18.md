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
        - "14-ai-development/work-items/AID-2027-1225/session-evidence-remediation-2026-12-18.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-18"
      last_verification_note: "Forward-fix remediation addendum superseding the prohibited auto_bypassed closing condition in DM-14 frozen AID-2027-1225/session-evidence.md and syncing prompt-v1.md digests; not Owner ratification."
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
    canonical_scope: "Forward-fix governance remediation addendum for AID-2027-1225 (PR #4065)."
    canonical_scope_id: "ai-development/aid-2027-1225-session-evidence-remediation-2026-12-18"
    canonical_scope_keywords:
      - "session-evidence"
      - "remediation"
      - "issue-3880"
      - "aid-2027-1225"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Session Evidence Remediation Addendum — AID-2027-1225 (PR #4065 / Issue #3880)

## 1. Remediation Purpose

Because `14-ai-development/work-items/AID-2027-1225/session-evidence.md` is content-frozen under `DM-14` (`historical-archive`), this additive remediation record formally retracts and supersedes the P1 governance defect identified by independent double-blind review:

- **Retracted clause (`session-evidence.md` §5.2 row 7):** `或仓库 2-run hard-cap 自动旁路条件 run=2/2 status=auto_bypassed`.
- **Corrected normative closing condition:** Technical CI, 2x independent cold-start review (`AIMBA_REVIEW_EVIDENCE` v2), and Owner Gate must strictly satisfy `status=passed` with zero bypass or automatic override (`auto_bypassed` is prohibited).
- **Synced `prompt-v1.md` digests (matching `manifest.yaml` and committed Git blob):**
  - `executed_prompt_sha256`: `629bb3d07199ddbfe774ded9b8893b36fd0bde170e3e5004703b03521a410d23`
  - `executed_prompt_bytes`: `2160`
  - `prompt_file_blob_sha`: `42933f5b5c0369828cb3eadda230251b37c345ae`

## 2. Session role / use case

Forward-fix governance evidence remediation on `release/2026-12-18` (`fd177d51738ceac2fd895caf33f906b2a6892506`) for merged PR `#4065` (`c49af4bfafa3216387a992361f677c0c4aa250bc`).

## 3. Actual AI input

Operator instruction to remediate the independent double-blind review P1 governance defect (`auto_bypassed` verdict violation in `AID-2027-1225` / PR `#4065`) without modifying DM-14 frozen historical archive files or touching `.github/workflows/**`, `scripts/ci/**`, or `crates/**`.

## 4. AI-visible output

Added `14-ai-development/work-items/AID-2027-1225/session-evidence-remediation-2026-12-18.md` and registered its exact Git blob pin in `14-ai-development/work-items/AID-2027-1225/manifest.yaml`.
