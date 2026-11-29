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

## Session role / use case

Authoring and design session for a CI gate defect: the manifest base-pointer checker
resolved every `base_commit_sha` against this repository's object database, including
pointers declared by a manifest that explicitly names another repository. The session
produced the patch, the regression tests, the work-item carrier text and the pull-request
description. The coordinator applied them mechanically and executed the verification
commands.

## Actual AI input

The dispatched prompt is pinned verbatim at `14-ai-development/work-items/AID-2026-406/prompt-v1.md`
(SHA-256 `02694b38fd7c9f869e2f5fe814ed9da1bbaacbaebc27ff85091a5fd9b65fbd2b`, 4956 bytes).

It supplied: the repository and `main` commit under audit; the failing job and the local
reproduction of the `BASELINE_NEW INVALID` finding for `AID-2026-313`; the measured fact that
the checker never reads the `repository` field; the request for a minimal patch, the tests,
a work-item carrier and a PR skeleton; and the instruction that the eight-entry baseline must
not be extended. It also asked for the `#1499` delivery comment and the `#1463` disposition.

## AI-visible output

The reply returned, in full: the `manifest_repository_scope()` helper with its slug
normalisation; the `scan_commit()` insertion that skips a foreign-repository manifest and
records `INCOMPLETE` for an unparseable scope; two regression tests asserting that an
external-repository pointer produces no finding while a local-repository pointer still fails
closed; the carrier template; the PR body skeleton; the `#1499` delivery comment; and the
`#1463` disposition. The archived reply is `replies/reply-6b0a20de-151148.md` in the
`chatgpt-session-ops` workspace (15040 characters).

## Coordinator execution

Recorded facts, measured locally in this branch:

- Before the change, at `main` `349e840281b2af99b944bac6e9a5eea738ab0040`, the checker exited 1
  with `manifests=188 recognized=184 valid=175 invalid=8 incomplete=1` and one
  `BASELINE_NEW INVALID` finding naming `AID-2026-313` `base_commit_sha`
  `ea7bdd36607bcf99d8b68ccd647f4ee2ea7639e5`, whose manifest declares
  `repository: oahcom/chatgpt-session-ops`.
- After the change, the same command exits 0 with
  `manifests=189 recognized=184 declarations=184 valid=176 invalid=7 policy=0 incomplete=1`;
  the seven INVALID and one INCOMPLETE entries are exactly the eight baseline entries, and
  `AID-2026-313` no longer contributes a finding.
- `python scripts/ci/test_check_manifest_base_pointers.py` reports `Ran 18 tests ... OK`
  (16 pre-existing, 2 added).
- `scripts/ci/baselines/manifest-base-pointers.txt` is byte-identical to `main`; no entry was
  added, removed or reworded.
- The work-item ID was claimed in the authoritative ledger before any file was written
  (`CLAIMED AID-2026-406 for PR None at dea849a322a0cb5887a5ac97c8d70eae1be70ff5`), and the
  opened pull request `#1648` was attached to that claim afterwards
  (`claim: AID-2026-406 attach PR 1648`, ledger commit
  `129b555d07e2943134f2052958a2ef267915691c`).

## Not verified

- CI execution of the repository-hygiene workflow on this head.
- Independent exact-head review; `reviewer_identity` remains `NOT_ASSIGNED`.
- Owner acceptance; `acceptance_authority` remains `NOT_ASSIGNED`.
