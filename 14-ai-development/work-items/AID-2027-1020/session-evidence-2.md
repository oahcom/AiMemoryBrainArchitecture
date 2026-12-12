---
document_metadata:
  domain: ai-development
  role: work-record
  steward: NOT_ASSIGNED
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
        - "14-ai-development/work-items/AID-2027-1020/session-evidence-2.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-11"
      last_verification_note: "Records PR #3954 follow-up orphan-claim ref pin (AID-2027-1054, AID-2027-1066) and AID-2027-1020 provenance closure on release/2026-12-12; not Owner ratification or independent acceptance."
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
    canonical_scope: "Informative follow-up worker-session provenance for Issue #3304, PR #3954 orphan-claim unlock, and AID-2027-1020 provenance closure."
    canonical_scope_id: "ai-development/AID-2027-1020-session-evidence-2"
    canonical_scope_keywords:
      - "session-evidence"
      - "issue-3304"
      - "gov-doc-002"
      - "dm-14"
      - "aid-claim-orphan-refs"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Session Evidence 2 — AID-2027-1020 (PR #3954 Follow-Up & Provenance Closure)

## Work item

- **Work Item ID:** `AID-2027-1020` (supersedes pre-claim draft ID `AID-2027-116` recorded in immutable `prompt-v1.md`)
- **Issue / PR:** `#3304` / PR `#3954` (`fix(docs): repair #3183 DM-02/DM-12 regressions and add strict DM-14 metadata-repair whitelist (#3304)`)
- **Base Branch / SHA:** `release/2026-12-12` (`88607ad7c0adfec6c39dd7469d90a0118942f87e`)
- **Source Branch:** `fix/issue-3304-dm14-metadata-repair`
- **Claim Ref:** `refs/heads/aid-claims/AID-2027-1020` (`d2d30e8cdc929870f8f1b9443d0d3cf7360444e7`, principal `oahcom0831-design`)
- **Date:** `2026-12-11`

## Session role / use case

Follow-up orphan-claim ref pinning (`AID-2027-1054` and `AID-2027-1066` in `scripts/ci/baselines/aid-claim-orphan-refs.txt`) and provenance closure for PR `#3954` / Work Item `AID-2027-1020` on `release/2026-12-12` addressing the 3 P1 provenance discrepancies flagged in cold-start independent review `r2` (`6b1c4d89-a134-83ec-bb52-672d6c9fb44b`, 0 P0 implementation defects).

## Session identity

- `implementing_ai_session`: `NOT_EXPOSED_BY_PLATFORM` (platform session ID not exposed to the worker execution environment; see `manifest.yaml` `session_reference_status: NOT_RECORDED`).

## Actual AI input

Captured verbatim in `14-ai-development/work-items/AID-2027-1020/prompt-v2.md` (SHA-256 `3fd490ce9de6b5589db2939602b1b507bebe9fd1322e2031d321d9b2f6837445`, 2411 bytes, Git blob `3bb37c08bb46edcdbeb5682c3c30660a6da7ac99`). Immutable `14-ai-development/work-items/AID-2027-1020/prompt-v1.md` was preserved byte-for-byte untouched. `prompt-v2.md` 为基线同步前基于历史 merge-base `c72d25639571977d978ce85e9683b10e2ee5b4bd` 编写的不可变提示词，当前最终基线为 `88607ad7c0adfec6c39dd7469d90a0118942f87e`。

## AI-visible output

1. Documented the follow-up orphan-claim ref pin in `scripts/ci/baselines/aid-claim-orphan-refs.txt` (commit `127e0f244e59e5dc534e72f2c8bbda62213dbec7`), pinning immutable orphan refs `AID-2027-1054` (`6981b9e68e08f44008cd4b823d2a2f4e0d14cde4`) and `AID-2027-1066` (`c72d25639571977d978ce85e9683b10e2ee5b4bd`).
2. Preserved immutable `14-ai-development/work-items/AID-2027-1020/prompt-v1.md` untouched and added `prompt-v2.md` + `session-evidence-2.md` recording the actual `AID-2027-1020` / `release/2026-12-12` scope and honest platform session status (`NOT_EXPOSED_BY_PLATFORM` / `NOT_RECORDED`).
3. Updated `14-ai-development/work-items/AID-2027-1020/manifest.yaml` with `base_commit_sha: f94672bc821368861de3e97bbacef293c9b67efd`, `scripts/ci/baselines/aid-claim-orphan-refs.txt`, `prompt-v2.md` (exact SHA-256 `3fd490ce9de6b5589db2939602b1b507bebe9fd1322e2031d321d9b2f6837445`, 2411 bytes, Git blob `3bb37c08bb46edcdbeb5682c3c30660a6da7ac99`), and `session-evidence-2.md`.
4. Re-verified all local governance, hygiene, work-item, session-identity, bilingual, and DM-14 unit test gates and aligned the PR `#3954` description (exact 13 changed files, verified claim ref `d2d30e8cdc929870f8f1b9443d0d3cf7360444e7`, semicolon-delimited session evidence references, and exact HEAD verification evidence).
5. Closed cold-start review `r2` (`6b1c56b6-ea1c-83ec-b6ce-20d27533f688`) P1-01..P1-04 after merging `origin/release/2026-12-12` (`f94672bc821368861de3e97bbacef293c9b67efd`): tightened `bilingual_counterpart` repair whitelist in `scripts/dm14_metadata_repair.py` to explicit 1-to-1 error-mapped actions (forbidding `source`/`en`/`zh-CN`/`source_absence_reason` rewrites), isolated `_collect_counterpart_docs()` strictly to `git show <merge_base>:<target>` vs `git show HEAD:<target>`, added negative unit tests for `source`/`en`/`zh-CN` rewrites and healthy-base dual-file mutation, verified `BILINGUAL-EXCEPTION: APPROVED` is structurally required by `scripts/check_bilingual_docs.py` for the untouched unclassified mirror stubs, and corrected `session-evidence.md` Base SHA to `f94672bc821368861de3e97bbacef293c9b67efd`.
6. Closed cold-start review P1-01 and P1-02: bound each removed `bilingual_counterpart.mirrors` entry 1-to-1 to an explicit `DM-02`/`DM-12` error in `scripts/dm14_metadata_repair.py` (blob `946141839eb6b8c52c9f88357643b1b8e2fd75fb`), enforced byte-for-byte equality on raw opening/closing front-matter delimiter lines in `split_closed_frontmatter()`, and added mixed valid/invalid `mirrors` pruning plus `---`/`...` swap, trailing-space, and CRLF/LF delimiter unit tests in `tests/test_dm14_metadata_repair.py` (blob `2e3322fc7a870466bd0e168c5dfabffd5d628aa0`).
7. Closed R1+R2 P1 findings on merge-base `88607ad7c0adfec6c39dd7469d90a0118942f87e`: isolated base/HEAD DM-12 evaluation in `scripts/dm14_metadata_repair.py` onto per-revision temporary trees materialized strictly from `git ls-tree`/`git show` (blocking HEAD counterpart deletion + archive mirror removal bypass), switched `mirrors[idx]` DM-02 index matching to exact regex integer extraction (`mirrors[1]` vs `mirrors[10]`), aligned `manifest.yaml`/`session-evidence*.md`/PR `#3954` base SHA to `88607ad7c0adfec6c39dd7469d90a0118942f87e`, aligned PR `#3954` Invariant 4 wording with DM-14 append-only `A` semantics, and added regression tests for all three in `tests/test_dm14_metadata_repair.py`.

## Bilingual exception authority reconciliation (2026-12-12)

- Empirically verified DM-01/DM-12/DM-14 triad prevents eliminating `BILINGUAL-EXCEPTION: APPROVED` via mirror edits: (1) editing the 4 unclassified mirror stubs under `docs/{en,zh-CN}/04-memory-compiler/phase-1-event-store-contract*.md` without `document_metadata:` fails `DM-01` (4 errors); (2) adding `document_metadata:` without `bilingual_counterpart.source` fails `DM-12` (4 errors); (3) adding `document_metadata:` with `bilingual_counterpart.source` fails `DM-12` (4 errors) because the 2 historical-archive root contracts cannot add `bilingual_counterpart.mirrors` under `DM-14` Invariant 2.
- Reconciled `AID-2027-1020/manifest.yaml` governance authority fields (`accountable_owner: Architecture Governance`, `acceptance_authority: Product Owner`, `risk: LOW`, `review.exception_ref` linked to Issue `#3304` bilingual exception); formal Product Owner ratification remains pending PR merge (`review.status: PENDING`).
