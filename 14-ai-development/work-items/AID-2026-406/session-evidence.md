---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: "2026-11-29"
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-406/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: Authoring output and coordinator execution are recorded as observed; CI execution, independent review and Owner acceptance are not verified by this record.
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-406"
      - "session evidence"
      - "repository scope"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-406 — Session Evidence

## Authoring

- Authoring session: ChatGPT conversation `6b0a20de-b1c8-83ec-9399-5eb04fd70bc9`, dispatched through `chatgpt-session-ops` on account `acct6`; reply archived at `replies/reply-6b0a20de-151148.md` (15040 characters).
- The reply supplied the checker patch, the two regression tests, the work-item carrier template and the PR body skeleton. The coordinator applied them without changing their logic.
- The dispatched prompt is pinned verbatim in `prompt-v1.md`; the document metadata block above the body is registration metadata added at commit time.

## Coordinator execution

Recorded facts, measured locally in this branch:

- Before the change, at `main` `349e840281b2af99b944bac6e9a5eea738ab0040`, the checker exited 1 with `manifests=188 recognized=184 valid=175 invalid=8 incomplete=1` and one `BASELINE_NEW INVALID` finding naming `AID-2026-313` `base_commit_sha` `ea7bdd36607bcf99d8b68ccd647f4ee2ea7639e5`, whose manifest declares `repository: oahcom/chatgpt-session-ops`.
- After the change, the same command exits 0 with `manifests=188 recognized=183 declarations=183 valid=175 invalid=7 policy=0 incomplete=1`; the seven INVALID and one INCOMPLETE entries are exactly the eight baseline entries, and `AID-2026-313` no longer contributes a finding.
- `python scripts/ci/test_check_manifest_base_pointers.py` reports `Ran 18 tests ... OK` (16 pre-existing, 2 added).
- `scripts/ci/baselines/manifest-base-pointers.txt` is byte-identical to `main`; no entry was added, removed or reworded.
- The work-item ID was claimed in the authoritative ledger before any file was written: `CLAIMED AID-2026-406 for PR None at dea849a322a0cb5887a5ac97c8d70eae1be70ff5`.

## Not verified

- CI execution of the repository-hygiene workflow on this head.
- Independent exact-head review; `reviewer_identity` remains `NOT_ASSIGNED`.
- Owner acceptance; `acceptance_authority` remains `NOT_ASSIGNED`.
