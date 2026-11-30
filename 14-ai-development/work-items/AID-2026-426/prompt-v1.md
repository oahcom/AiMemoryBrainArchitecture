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
        - "14-ai-development/work-items/AID-2026-426/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Snapshot of the defect-fix design instruction; application and verification are pending."
    usage_status: Active
    modification_status: Unmodified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-426"
      - "manifest base pointer repository identity"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-426 — Make manifest base-pointer repository identity case-insensitive

## Repository identity

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Work Item: `AID-2026-426`
- Base branch: `main`
- Exact base commit: `430cd6f730f2c92f1afc5ccfa794f13992f27a54`
- Defect carrier: `scripts/ci/check_manifest_base_pointers.py`
- Existing related work item: `AID-2026-384`

## Observed defect

The base-pointer checker compares the output of `normalize_repository()` with `SELF_REPOSITORY` using raw case-sensitive string equality.

GitHub repository owner and repository identity is case-insensitive. Case variants of the current repository are therefore incorrectly classified as external repositories.

External findings are printed separately and are excluded from both the baseline exact-set comparison and the exit-code decision. A manifest can consequently evade missing-object and non-ancestor validation by changing only the case of its repository declaration.

The defect affects plain owner/repository values, mapping declarations, HTTPS URLs, SSH URLs, git@ URLs, and base-tree declarations.

A repeated `.git` suffix also escapes the current one-suffix normalization.

## Required implementation

Introduce a dedicated self-repository identity predicate.

The predicate must:

1. Compare identities case-insensitively.
2. Remove repeated trailing `.git` suffixes.
3. Ignore trailing slash characters.
4. Preserve the existing `SELF_REPOSITORY` constant.
5. Preserve the existing `normalize_repository()` output.
6. Be used at both repository comparison sites in `inspect_pointer()`.

Do not modify external finding serialization.

## Required tests

Extend `scripts/ci/test_check_manifest_base_pointers.py`.

Cover:

- Uppercase plain owner/repository.
- Lowercase repository name.
- Mixed-case repository mapping name.
- Mixed-case HTTPS URL.
- Mixed-case SSH URL.
- Repeated `.git` suffix.
- Mixed-case base_tree_sha declaration.
- Mixed-case repository with a non-ancestor commit.
- Mixed-case repository with an empty exact-set baseline.
- Genuinely different repository remains external.
- External local ancestor remains hard-invalid.

All existing tests must remain intact.

## Strict non-goals

Do not:

- Change finding categories.
- Change finding identity strings.
- Change baseline contents.
- Change exit-code semantics.
- Add EXTERNAL_REPOSITORY to the baseline.
- Add external findings to scan.findings.
- Change the merge-group ratchet filter.
- Change workflow triggers.
- Change branch protection or required contexts.
- Modify AID-2026-384, AID-2026-408, or AID-2026-313.
- Introduce a remote repository lookup.
- Turn genuinely different repositories into self-repositories.

## Verification

Run the checker unit tests and the repository's required local gates.

The candidate commit must be checked both with and without the existing baseline.

The checker must reject case-variant declarations for missing and non-ancestor local pointers, while retaining the existing external-repository behavior.

## Completion boundary

The operator may apply the authored changes, calculate prompt hashes and blob pins, claim the work item, commit, push, and open a PR.

No test pass, CI pass, independent review, merge, or Owner acceptance is asserted by this snapshot.
