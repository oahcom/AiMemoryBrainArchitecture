---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-475/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Authoring record; repository application, local tests, CI, independent review and Owner acceptance are not verified."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-475"
      - "Issue #1750"
      - "AID-2026-423 INDEX prompt digest and tracking Issue correction"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---
# AID-2026-475 — Resolve the AID-2026-423 INDEX prompt digests and tracking Issue

You are the governance work-item author for repository `oahcom/AiMemoryBrainArchitecture`. The coordinating operator will mechanically write every output block into the repository. Produce exact, complete, paste-ready content. Do not omit content, use "same as above", or wrap file contents in Markdown code fences.

## Objective

Complete the three remaining placeholders in the existing `AID-2026-423` row in `14-ai-development/work-items/INDEX.md`, and register this narrowly scoped correction as `AID-2026-475`, tracked by Issue `#1750`.

The AID-2026-423 row is already merged work. Do not change its title, owner, class/risk, status, scope, review, or acceptance text. Replace only these three values:

- `PLACEHOLDER_SHA256` with `b8c8821443e3527d783147dc7bbcdffe1a5c445807435d102cc77330dc00ce3c`
- `PLACEHOLDER_GIT_BLOB_SHA` with `8deb25b4581539b93f20a505e11f4e71ab39462f`
- `PLACEHOLDER_ISSUE` with `#1714`

The resulting row must otherwise be byte-for-byte identical to the supplied original row.

Insert a new ten-column `AID-2026-475` row immediately after the corrected AID-2026-423 row. Use `USER-PRINCIPAL-DELEGATED` as owner, `DOC/GOVERNANCE / R1` as class/risk, and accurately describe the work as a metadata-only INDEX correction. Until the prompt file is committed and measured, use the literal tokens `__PROMPT_SHA256__`, `__PROMPT_BYTES__`, and `__PROMPT_BLOB_SHA__` in the new row and manifest fields. The coordinating operator will replace them mechanically after measurement.

## Repository facts supplied by the coordinating operator

1. At measurement time, `origin/main` was `f21a82040d7162fa4acf20d4343ce0565a41c7cd`. The repository is highly concurrent: main advanced three times in thirty minutes. Use the supplied SHA as the manifest base pointer, but the actual PR base at merge time must be the then-current `origin/main`.
2. The remote ref lookup for `refs/heads/aid-claims/AID-2026-423` returned empty output. The complete measured set of 28 `refs/heads/aid-claims/*` refs did not include AID-2026-423.
3. On a candidate commit changing only the three placeholders in the AID-2026-423 INDEX row, the coordinating operator ran:
   `python scripts/ci/check_work_item_claims.py --base-ref origin/main --head-ref HEAD --remote origin`
   It returned `WORK ITEM ID CLAIM: PASS (… claim_refs=28 checked=0 violations=0 mode=changed)` with exit code 0.
4. The checker mechanism was inspected: `candidates = introduced | duplicated | (index_added & set(head_ids))`. The AID-2026-423 row enters `index_added` because its text changes. Since `claims.get("AID-2026-423")` is `None` and the ID is already present in the base tree, the checker takes `continue` and reports no violation.
5. Therefore, no remote ref deletion is required for this row correction. The earlier `CLAIM_TREE_MISMATCH ... the id is already present in the base tree` failure applied only while the AID-2026-423 claim ref existed; that ref has since been removed.
6. Scanning all `refs/remotes/origin` branches found no branch containing the corrected AID-2026-423 row. There is no parallel branch carrying this exact correction.
7. PR #1752 adds `check_aid_claim_integrity.py`, `ever-seen.json`, and a workflow. It does not change the decision logic in `check_work_item_claims.py`. PRs #1742 and #1733 are claim-authority merge entry points. None blocks this correction.
8. AID-2026-435 has an overlapping `scope.in_scope` statement saying it will correct the AID-2026-423 INDEX row using supplied prompt digests, Issue number, test result, and merge facts. Its scanned branch does not actually modify the row, and its PR has not landed. AID-2026-475 owns only the three-placeholder correction to that one AID-2026-423 row. If AID-2026-435 continues, it must remove or narrow the overlapping scope and must not duplicate or overwrite this correction.

## Required output and governance boundary

Prepare the exact INDEX edits, the AID-2026-475 manifest, this complete prompt snapshot, a session-evidence record, a Chinese comment for Issue #1750, and a complete PR body following the repository's PR template structure.

The Issue comment must explicitly state that the AID-2026-423 claim ref is absent, the local `check_work_item_claims.py` candidate passed with only the INDEX row correction, and no ref deletion is necessary. It must choose one of the three dispositions—delete the residual ref, modify a checker, or register an exception—and explain the choice and reusable future pass/fail criterion. The disposition must not imply that a nonexistent ref still needs deletion. Resolve the AID-2026-435 scope overlap explicitly.

The PR body must include:

- `Related issue(s): #1750`
- `AI-assisted work: YES`
- `Session evidence reference(s): ` followed on the same line by the backtick-wrapped path `14-ai-development/work-items/AID-2026-475/session-evidence.md`
- The Issue mapping table with header `| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |`, its Markdown separator row, and exact data row `| #1750 | LEGACY_UNDECLARED | N/A |`
- `BILINGUAL-MANIFEST: COMPLETE`
- Changed paths limited to `14-ai-development/work-items/INDEX.md` and the three AID-2026-475 files
- A truthful verification section: local claim checker PASS (exit 0), document management PASS, hygiene PASS, uniqueness PASS, registry PASS, and test reachability PASS; blob pins, base pointers, schema, and PR-body gates remain pending exact-Head verification and will be filled by the coordinating operator.

Do not state that the work is merged, the Issue is closed, or Owner confirmation has occurred. This is an initial work-item registration and proposed correction, not a claim that the repository has already accepted the change.

## Scope exclusions

Do not delete any claim ref: the AID-2026-423 ref is already absent. Do not modify either checker. Do not change PR #1752, PR #1742, PR #1733, their branches, or their workflows. Do not change the AID-2026-423 manifest or implementation. Do not perform or claim any AID-2026-435 implementation. Do not edit any other INDEX row.

## Session identity

The implementing AI session identifier is:
`6b0bebd1-35b8-83ec-8aac-71bd6c9c13f7`

The manifest and session-evidence file must record this exact identifier. The prompt SHA-256, byte count, and Git blob pin for the new AID-2026-475 prompt snapshot are intentionally unresolved placeholders until the coordinating operator measures the committed prompt file. Do not invent these measurements.
