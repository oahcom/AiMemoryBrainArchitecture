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
        - "14-ai-development/work-items/AID-2026-442/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Prompt snapshot produced by this conversation; the operator has written it to the local working tree and reported local test results. CI, independent review, and merge have not been verified."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-442"
      - "Issue #1753"
      - "required-context supersession and GOV-DOC-001 input binding"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---
# AID-2026-442 閳?Implementation Prompt

## Repository and authority
- Repository: `oahcom/AiMemoryBrainArchitecture`.
- Base branch: `main`.
- Base commit: `cecf692f59c4525b5ba59fa90fe2c5bb137d972f`.
- Tracking issue: `#1753`.
- Work Item: `AID-2026-442`.
- Implement only the scope listed in this work item.

## P2 閳?required-context supersession audit
- The auditor previously retained only the latest Check Run per required context.
- This can hide an earlier failure when a later success exists for the same PR head SHA and context.
- The required-context inventory advances from 16 to 19 entries. The complete ordered 19-context inventory is:
  1. `GOV-DOC-001 structural checks`
  2. `Branch freshness vs base`
  3. `audit`
  4. `GOV-DOC-002 metadata checks`
  5. `BMCP protocol index (hard gate)`
  6. `BMCP conformance suite (hard gate)`
  7. `Schema non-empty audit (hard gate)`
  8. `Bilingual docs coverage (ratchet)`
  9. `Rust clippy (hard gate)`
  10. `Repository hygiene (hard gate)`
  11. `Rust format (hard gate)`
  12. `Rust doctests (hard gate)`
  13. `Session Evidence`
  14. `Session Evidence self-test (base)`
  15. `Session Evidence self-test (head)`
  16. `rust-workspace-test`
  17. `Session identity ratchet`
  18. `Work-item claim uniqueness`
  19. `Session identity preflight`
- The three additions after the original 16 entries are `Session identity ratchet`, `Work-item claim uniqueness`, and `Session identity preflight`, in that order.
- The 16-context observation ends at `2026-11-30T06:58:20Z`; the 19-context observation begins at that instant.
- Record the source as `GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection`, HTTP Date `2026-11-30T06:58:20Z`.
- Describe this as an observed inventory, not authoritative branch-protection or ruleset state.
- PR #1728 merged at `2026-11-30T06:23:12Z`, head SHA `10ac45d8751ac6e5107afbd7557d3e35f6fb0402`.
- GOV-DOC-001 run `141669727043` failed at `06:18:58Z`; run `141670018348` succeeded at `06:19:20Z`.
- Session Evidence runs `141669727305` and `141670036518` both succeeded, at `06:18:55Z` and `06:19:17Z`.
- All four historical runs had empty `output.title`, `output.summary`, and `output.text`; their input identity is `UNAVAILABLE`.
- Emit independent `REQUIRED_CONTEXT_SUPERSESSION` events for every pre-merge failure paired with its first later success for the same head SHA and context.
- Success閳姱uccess emits no event. Success閳姁ailure emits no supersession event and remains subject to the existing red Finding.
- Exclude post-merge runs.
- `same_verified_input` is true only when both strict input identities exist and match.
- Missing identity is `UNAVAILABLE`; duplicate or malformed markers and incomplete evidence fail closed.
- Supersession events must never enter `compare_failure_sets` or the baseline.

## P1 閳?GOV-DOC-001 input binding
- Preserve the required job name `GOV-DOC-001 structural checks`.
- Hash the exact UTF-8 PR body supplied to `check_bilingual_docs.py`.
- Write `AI-GATE-INPUT-SHA256: <64 lowercase hex>` into this job's own Check Run `output.summary` using Checks API `checks: write`.
- Identify the current Check Run using head SHA, check name, workflow run ID, and run attempt; do not update an unrelated run.
- Read the Check Run summary back and verify the marker.
- Before success, reread the PR body and compare its digest with the captured digest.
- For `merge_group`, retain the existing `candidate.py --exec "python3 scripts/check_bilingual_docs.py"` behavior.
- Compute a deterministic queue digest over candidate metadata and all member PR numbers, head SHAs, and body SHA-256 values.
- At finalize, compare the captured queue digest, the exact queue snapshot used by the gate, and a freshly resolved queue.
- Any missing evidence, API failure, Check Run lookup/write/readback failure, or input mismatch must exit nonzero.
- `merge_group` must not be disabled or made unconditionally failing.

## Prohibitions
- Do not change rulesets, branch protection, or `enforce_admins`.
- Do not rename any required context.
- Do not append or rewrite `scripts/ci/baselines/red-required-merges.txt`.
- Do not change the legacy `RED_REQUIRED_MERGE` record format.
- Do not rewrite AID-2026-439 A/B records.
- Do not weaken any existing gate condition.
- Do not claim local tests, CI, review, or merge that have not actually occurred.
