---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    en: "docs/en/14-ai-development/reports/attestations/attest-pr-4027-2026-12-23-v1-marker.md"
    zh-CN: "docs/zh-CN/14-ai-development/reports/attestations/attest-pr-4027-2026-12-23-v1-marker.md"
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
        - "14-ai-development/reports/attestations/attest-pr-4027-2026-12-23-v1-marker.md"
        - "14-ai-development/reports/attestations/attest-pr-4027-2026-12-21.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-23"
      last_verification_note: "Non-empty 1-to-1 canonical v1 retroactive attestation for historical commit 9743196158394f449e2545ee8b7e347fe1545ab4 (PR #4027) on release/2026-12-23 (base 6c61713342f82e72e6b9b47b798c9c8deb91ef8b), replacing empty merge commit #4490 (fb23cf6e8734)."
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
    canonical_scope: "Non-empty 1-to-1 canonical v1 retroactive attestation for PR #4027 on release/2026-12-23."
    canonical_scope_id: "ai-development/retroactive-attestation-pr-4027-2026-12-23-v1-marker"
    canonical_scope_keywords:
      - "retroactive-attestation"
      - "pr-4027"
      - "release-2026-12-23"
      - "release-train"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Retroactive Attestation Marker Replacement — PR `#4027` (`release/2026-12-23`)

## 1. Base Verification

- Related issue(s): NONE (`no-issue-required`)
- Base branch: `release/2026-12-23`
- Verified base HEAD: `6c61713342f82e72e6b9b47b798c9c8deb91ef8b`
- Target historical PR: `#4027` (`fix(gov-doc-002): unblock release/2026-12-12 base (27 provenance + #3954 DM-02/DM-12 & DM-14 allowlist)`)
- Target historical commit SHA: `9743196158394f449e2545ee8b7e347fe1545ab4`
- Historical merge timestamp: `2026-12-12T03:52:29Z`
- Prior empty attestation merge PR: `#4490` (`fb23cf6e87348c703a1f2cdaa61587c4fdfbd723`, `2026-12-22T10:58:13Z`, labeled `release-ejected`)
- Scope cardinality: **1 commit per PR** (compliant with `#4432` strict 1-to-1 attestation boundary).

## 2. Replacement Rationale

Prior attestation PR `#4490` (`fb23cf6e87348c703a1f2cdaa61587c4fdfbd723`, now labeled `release-ejected`) resulted in an empty merge commit (0 changed files) because its target files (`attest-pr-4027-2026-12-21.md` and its EN/zh-CN mirrors) already existed on the base branch. This single-commit dated addendum introduces 3 genuinely new trilingual files relative to both `origin/main` and `origin/release/2026-12-23`, guaranteeing a non-empty cherry-pick while carrying the strict 1-to-1 canonical v1 JSON marker in the git commit message (`%B`), PR body, and attestation records.

## 3. Attested Strict-Ancestor Commit (1)

| Target SHA | Historical PR | Strict Ancestor of `6c617133` | Files Changed / Subsequent Commits | Scope Summary |
| :--- | :--- | :--- | :--- | :--- |
| `9743196158394f449e2545ee8b7e347fe1545ab4` | `#4027` | YES | 50 files / 456 later commits | Remediates 27 `APPROVED_WITHOUT_PROVENANCE` items per C22, absorbs `#3954` DM-02/DM-12 and DM-14 allowlist fixes with `scripts/dm14_metadata_repair.py` and `tests/test_dm14_metadata_repair.py`, and adds `14-ai-development/work-items/AID-2027-1149` plus EN/zh-CN mirrors. |

## 4. Boundaries

- Zero modifications to existing files, `crates/**`, `scripts/**`, `14-ai-development/work-items/INDEX.md`, or `.github/workflows/**`.
- Does not touch `main` and does not claim Owner ratification.
- Canonical v1 JSON attestation marker is carried in the commit message body, the PR body, and these trilingual attestation records (outside code fences and inline backticks, strict 1-to-1 scope).

<!-- aimba-retroactive-attestation: {"version":1,"attested_commits":["9743196158394f449e2545ee8b7e347fe1545ab4"],"reason":"Replace empty merge commit #4490 (fb23cf6e8734) with non-empty 1-to-1 retroactive attestation for PR #4027 (974319615839) on release/2026-12-23"} -->
