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
        - "14-ai-development/work-items/AID-2027-1249/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-13"
      last_verification_note: "Records Issue #4091 modularization split of check_repository_hygiene.py from PR #3960 and AID-2027-1249 registration; not Owner ratification."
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
    canonical_scope: "Informative worker-session provenance for Issue #4091 and AID-2027-1249."
    canonical_scope_id: "ai-development/aid-2027-1249-session-evidence"
    canonical_scope_keywords:
      - "session-evidence"
      - "issue-4091"
      - "pr-3960-split"
      - "repository-hygiene"
      - "aid-2027-1249"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Session Evidence — AID-2027-1249 (Issue #4091)

## Work item

- **Work Item ID:** `AID-2027-1249`
- **Issue:** `#4091` (`[CI][Refactor] Split check_repository_hygiene.py into cohesive submodules (<850 LOC) and admit trusted-roots/approval-signers.json (split from PR #3960)`)
- **Base Branch / SHA:** `release/2026-12-16` (`769f3729220cf515cbfcede7e0375395c79b7a28`)
- **Source Branch:** `refactor/split-repository-hygiene-from-3960`
- **Claim Ref:** `refs/heads/aid-claims/AID-2027-1249` (`5bc0e148ffc01b27e807547dce8d2fd41360afd0`, principal `oahcom0831-design`)
- **Date:** `2026-12-13`

## Session role / use case

AI-assisted lossless extraction of the 5-file `scripts/ci/check_repository_hygiene.py` modularization refactor out of PR #3960 into a standalone PR targeting `release/2026-12-13`, local CI gate verification, and Work Item provenance registration for Issue #4091 (`AID-2027-1249`).

## Session identity

- `implementing_ai_session`: `NOT_EXPOSED_BY_PLATFORM` (platform session ID not exposed to the worker execution environment; see `manifest.yaml` `session_reference_status: NOT_RECORDED`).

## Actual AI input

Captured verbatim in `14-ai-development/work-items/AID-2027-1249/prompt-v1.md` (SHA-256 `0a97b99aabc6a679b22826178c359f81a6fbcabc7242e3c0ce7bb4750615741c`, 957 bytes, Git blob `0d87e19266e18bce492d8e20f28b7ad1f1a0f71a`).

## AI-visible output

1. Extracted the 5 cohesive repository hygiene modules from PR #3960 onto `origin/release/2026-12-13`:
   - `scripts/ci/check_repository_hygiene.py`
   - `scripts/ci/hygiene_manifest_checks.py`
   - `scripts/ci/hygiene_path_admission.py` (includes exact-path admission for `trusted-roots/approval-signers.json`)
   - `scripts/ci/hygiene_review_parser.py`
   - `scripts/ci/hygiene_review_ratchet.py`
2. Registered `14-ai-development/work-items/AID-2027-1249/` (`manifest.yaml`, `prompt-v1.md`, `session-evidence.md`) bound to Issue `#4091` (total changed files: 8/8).
3. Verified all 187 repository hygiene unit tests (`test_check_repository_hygiene`, `test_repository_hygiene_ratchet`, `test_hygiene_schema_rules`) and all 8 local governance/CI gates pass (`EXIT=0`).


## Baseline Synchronization

- Semantically merged `origin/release/2026-12-13` (`2cf0ae521e10e93bd58289a4d2dc4d00aa0838f3`, `#4131` CI compression & pure-arch De-Rust) into the modularized repository hygiene submodules (`hygiene_path_admission.py`, `hygiene_review_ratchet.py`, `check_repository_hygiene.py`), preserving both De-Rust admission/fallback rules and PR `#4092` modularization.

## Baseline Re-sync — `release/2026-12-15` (2026-12-15)

- Pure merge (`git merge --no-edit`, no rebase, no force-push) of `origin/release/2026-12-15` (`265266496c461481f61311c3674238dc8a89ff3c`) into `refactor/split-repository-hygiene-from-3960`. The only incoming change was `scripts/ci/test_pr_issue_lifecycle.py` (+31); no `scripts/ci/**` hygiene file changed between `release/2026-12-14` (`b9f5293faf38cf3f6a9c44f46fa3525f6e81702d`) and `release/2026-12-15`, so no release-side hygiene logic was dropped or overwritten by the earlier split.
- Lossless-split re-audit against the release monolith (`scripts/ci/check_repository_hygiene.py`, blob `8e18fe06875ca6996dca244bdc871fc044c489d9`, byte-identical on both release branches):
  - 36/36 monolith functions are present in the split (`missing=0`); 2 test-only helpers were added (`_effective_derust_cutoff_commit`, `_effective_derust_cutoff_date`), both defaulting to `DERUST_CUTOFF_COMMIT` / `DERUST_CUTOFF_DATE`.
  - 61/61 module-level names are present; the only value delta is the intentional `trusted-roots/approval-signers.json` admission row (Issue `#3334` / SEC12-06) carried by the split commit.
  - `main()` is byte-identical between monolith and facade.
  - 5 functions differ only by dependency-injection hooks added for testability (`run_git_fn`, `freeze_commit`, `frozen_finding_count`); default behaviour is unchanged.
- Local verification (Python 3.12.3, Windows PowerShell):
  - `pytest scripts/ci/test_hygiene_schema_rules.py scripts/ci/test_repository_hygiene_push_before.py scripts/ci/test_repository_hygiene_ratchet.py scripts/test_check_repository_hygiene.py` → `194 passed, 1 skipped, 8 failed`. The 8 failures are the `bash`-driven CI-segment tests and reproduce identically on the unmodified `release/2026-12-15` tree (`8 failed, 194 passed, 1 skipped`), i.e. pre-existing Windows `bash`/path failures, not split regressions.
  - `pytest scripts/ci/tests/test_migrate_review_contract.py scripts/ci/tests/test_review_contract_baseline.py scripts/ci/test_work_item_id_width.py` → `72 passed` (facade re-export surface intact).
  - `check_repository_hygiene.py` check functions invoked directly on `HEAD`: prohibited-path `0`, work-item manifest consistency `violations=0` (799 manifests), new-file admission `7 new path(s) checked` → pass. The full CLI exits `2` on Windows with `[WinError 206]` (git argument-length limit) and does the same on the unmodified release tree.
  - `scripts/ci/check_manifest_blob_pins.py --commit HEAD` → `pins_checked=2784 mismatch=0`.
- Scope check: 8/8 allowed files, `0` `crates/**` paths, no `14-ai-development/work-items/INDEX.md` change.

## Baseline Re-sync — `release/2026-12-15` (`05b17c52822b`, 2026-12-15)

- Clean merge (`git merge --no-edit`) of `origin/release/2026-12-15` (`05b17c52822b870003ea651577dbf0200de4d79d`) into `refactor/split-repository-hygiene-from-3960` with zero conflicts.
- Synchronized `manifest.yaml` `base_commit_sha` to `05b17c52822b870003ea651577dbf0200de4d79d` and updated `session-evidence.md` `blob_sha`.
- Verified locally on `vm-43-ubuntu`: `python3 -m pytest` repository hygiene suites (`275 passed, 79 subtests passed`), `scripts/ci/run_gov_doc_001_step.sh`, `scripts/ci/check_repository_hygiene.py`, and `scripts/ci/check_manifest_blob_pins.py`.

## Baseline Re-sync — `release/2026-12-15` (`43b500941fe1`, 2026-12-15)

- Clean merge (`git merge --no-edit`, no rebase/force-push) of `origin/release/2026-12-15` (`43b500941fe155a86f46465fc9dc05131a0f5d68`) into `refactor/split-repository-hygiene-from-3960` with zero conflicts (`.github/workflows/pr-gate.yml` auto-merged cleanly; no release-side changes to `scripts/ci/check_repository_hygiene.py`).
- Synchronized `manifest.yaml` `base_commit_sha` to `43b500941fe155a86f46465fc9dc05131a0f5d68` and refreshed `documentation[*].blob_sha` pins.
- Verified locally on `vm-43-ubuntu`: repository hygiene pytest suites (`278 passed`), `scripts/ci/run_gov_doc_001_step.sh`, `scripts/ci/check_repository_hygiene.py`, `scripts/ci/check_manifest_blob_pins.py`, `< 1,000` LOC cap, and `0 crates/**` / `0 benchmarks/**` / `0 *.rs` / `0 Cargo.*`.

## Baseline Re-sync — `release/2026-12-16` (`51365149f2b4`, 2026-12-16)

- Clean merge (`git merge --no-edit`, no rebase/force-push) of `origin/release/2026-12-16` (`51365149f2b4e9611b53e854caf693699264a8a4`) into `refactor/split-repository-hygiene-from-3960` with zero conflicts.
- Synchronized `manifest.yaml` `base_branch` to `release/2026-12-16`, `base_commit_sha` to `51365149f2b4e9611b53e854caf693699264a8a4`, and refreshed `documentation[*].blob_sha` pins.
- Verified locally on `vm-43-ubuntu`: `scripts/ci/run_gov_doc_001_step.sh`, `scripts/check_source_revision_pointers.py`, `< 1,000` LOC cap, and `0 crates/**` / `0 benchmarks/**` / `0 *.rs` / `0 Cargo.*`.

## Baseline Re-sync — `release/2026-12-16` (`769f3729220c`, 2026-12-16)

- Merged `origin/release/2026-12-16` (`769f3729220cf515cbfcede7e0375395c79b7a28`, including PR `#3960` SEC12-06 trusted-roots fencing and `tree_entries` non-regular Git tree mode checks) into `refactor/split-repository-hygiene-from-3960`.
- Resolved conflicts cleanly across `.github/workflows/repository-hygiene.yml`, `scripts/ci/check_repository_hygiene.py`, `scripts/ci/hygiene_path_admission.py`, and `scripts/ci/hygiene_review_parser.py`, removing the superseded PR `#3960` split duplicates (`scripts/ci/hygiene_work_items.py`, `scripts/ci/hygiene_review_contract.py`) while preserving PR `#4092`'s 5-module split, `compute_review_validator_sha256()`, and all SEC12-06 trusted-roots checks (`CHECK_VERSION = "2026-12-13.1"`, `tree_entries`, `_is_trusted_roots_namespace_path`).
- Synchronized `manifest.yaml` `base_commit_sha` to `769f3729220cf515cbfcede7e0375395c79b7a28` and refreshed all `documentation[*].blob_sha` pins.
- Verified locally on `vm-43-ubuntu`: repository hygiene unit test suites (214 tests PASS including `test_hygiene_review_split.py` and `test_check_repository_hygiene_trusted_roots.py`), `scripts/ci/run_gov_doc_001_step.sh`, `scripts/check_source_revision_pointers.py`, `< 1,000` LOC cap, and `0 crates/**` / `0 benchmarks/**` / `0 *.rs` / `0 Cargo.*`.
