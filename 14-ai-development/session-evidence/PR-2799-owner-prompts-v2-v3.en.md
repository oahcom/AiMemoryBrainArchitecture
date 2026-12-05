---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: 14-ai-development/session-evidence/PR-2799-owner-prompts-v2-v3.en.md
    en: 14-ai-development/session-evidence/PR-2799-owner-prompts-v2-v3.en.md
    zh-CN: 14-ai-development/session-evidence/PR-2799-owner-prompts-v2-v3.zh-CN.md
---

# Session Evidence — PR #2799 Owner Prompts v2/v3, Global Contract v2 Prepending, and Baseline Prompt

## 1. Task inputs

- Tracking Issue: `#2804`
- Pull Request: `#2799` (`feat/release-train-owner-prompts-v2-v3` -> `main`)
- Governance constraints: version immutability for executed Owner prompt files (`v1`/`v2` retained unchanged), daily 22:00 CST release-train promotion (no direct merges to `main`), `GOV-DOC-001` bilingual structural checks, and `release_approval.py` trusted Git ref enforcement.

## 2. AI-assisted work

AI assistance was used to draft the new Owner A–I `v2`/`v3` prompt files, update `14-ai-development/prompts/owners/README.md`, update `scripts/ci/config/release-owners.json`, update `scripts/ci/release_approval.py`, `scripts/ci/generate_baseline_digest.py`, and their unit tests, add `.ai/BASELINE_PROMPT.md` with its `GOV-DOC-001` / `GOV-DOC-002` non-documentation exclusion registration, and draft this evidence record.

All changes were authorized by the repository owner and submitted via PR `#2799` for CI verification and independent cold-start ChatGPT review.

## 3. Changes

1. `14-ai-development/prompts/owners/{A,C,E,F,G,H}/owner-session-v2.md` and `{B,D,I}/owner-session-v3.md`: new active bilingual Owner prompts aligned with Global ChatGPT Session Contract v2 and `AIMBA_RELEASE_APPROVAL`; all historical `v1`/`v2` files remain untouched.
2. `14-ai-development/prompts/owners/README.md`: updated active prompt table and clarified `ACTIVE` vs `PROPOSED` lifecycle wording.
3. `scripts/ci/config/release-owners.json`: added `global_contract_path` and updated Owner A–I `prompt_path` entries to `v2`/`v3`.
4. `scripts/ci/release_approval.py` and `scripts/ci/test_release_approval.py`: prepended Global Contract v2 via `_read_repo_file(..., trusted_ref=trusted_ref)` with explicit-path fail-closed validation, omitted-path fallback, and unit tests.
5. `scripts/ci/generate_baseline_digest.py` and `scripts/ci/test_generate_baseline_digest.py`: added `scope_repository`, updated `active_prompts` (`v2_owners`/`v3_owners`), and added `ai-memory-adapter` to `repo_boundaries`.
6. `.ai/BASELINE_PROMPT.md`, `00-governance/document-scope-registry.yaml`, and `scripts/check_bilingual_docs.py`: added embedded bilingual baseline prompt (`<= 4096` bytes) and registered exact-path non-documentation exclusion for `.ai`.
7. `14-ai-development/session-evidence/PR-2799-owner-prompts-v2-v3.{en,zh-CN}.md`: this bilingual session evidence record.

## 4. Local verification

- `python3 scripts/check_bilingual_docs.py`: PASS
- `python3 -m unittest discover -s scripts/ci -p 'test_generate_baseline_digest.py' -v`: 18/18 OK
- `python3 -m unittest discover -s scripts/ci -p 'test_release_approval.py' -v`: 18/18 OK
- `python3 -m unittest discover -s scripts/ci -p 'test_release_train.py' -v`: 38/38 OK
- `python3 scripts/ci/check_test_reachability.py`: 148 reachable, 0 unreachable
- `python3 scripts/ci/check_line_endings.py`: 0 violations

## 5. Outstanding work

- Remote GitHub CI for the final PR HEAD and 2/2 independent cold-start ChatGPT reviews (`AIMBA_REVIEW_EVIDENCE`) are verified separately on the exact pushed HEAD SHA before applying `ready-for-release`.
- Release-train promotion to `main` remains governed by the daily 22:00 CST release train and Stage 1 / Stage 2 Owner approvals.
