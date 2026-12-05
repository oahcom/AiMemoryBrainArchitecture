# Session role / use case

Implementation authoring and governance convergence for AID-2026-1014 (PR #2799, Issue #2806): upgrade Owner A–I prompts to `v2`/`v3`, prepend Global ChatGPT Session Contract v2 in `scripts/ci/release_approval.py`, update `scripts/ci/generate_baseline_digest.py`, add `.ai/BASELINE_PROMPT.md` with `.ai` non-documentation exclusion registration, and harden `_parse_single_approval_block` in `scripts/ci/release_approval.py` to enforce all 6 required fields fail-closed.

## Actual AI input

Authorized operator brief recorded verbatim in `14-ai-development/work-items/AID-2026-1014/prompt-v1.md` (SHA-256 `354b662568c969ccd6bb9c8e03fe56647f674db1987ccbf53fc36d113b368f87`, `1001` bytes, git blob `d447c82863b904a05d3ecbc3850f858fa853d650`).

Scope convergence note: the immutable `prompt-v1.md` snapshot (blob-pinned and never edited) originally mentioned resolving the dangling `AID-2026-1013` prompt sentinel. Per the `Work-item claim uniqueness` (`WORK_ITEM_MANIFEST_NOT_OWNED`) gate, all `AID-2026-1013` manifest and `INDEX.md` edits have been converged out of PR #2799 into a separate work item so `14-ai-development/work-items/AID-2026-1013/` and its `INDEX.md` row remain byte-identical to `origin/main`.

## AI-visible output

- 9 new bilingual Owner prompt files (`A/C/E/F/G/H owner-session-v2.md`, `B/D/I owner-session-v3.md`) marked `PROPOSED — becomes ACTIVE upon release-train promotion to main; prior version remains immutable`; historical `v1`/`v2` files unchanged.
- Updated `14-ai-development/prompts/owners/README.md` and `scripts/ci/config/release-owners.json`.
- Updated `scripts/ci/release_approval.py` (`build_owner_review_prompt` prepends Global Contract v2 via `trusted_ref` with fail-closed checks and fallback) and `scripts/ci/test_release_approval.py`.
- Updated `scripts/ci/generate_baseline_digest.py` (`scope_repository`, `v2_owners`/`v3_owners`, `ai-memory-adapter`) and `scripts/ci/test_generate_baseline_digest.py`.
- Added `.ai/BASELINE_PROMPT.md` (4024 bytes <= 4096, embedded bilingual EN/ZH) and registered `.ai` / `.ai/BASELINE_PROMPT.md` exclusion in `00-governance/document-scope-registry.yaml` and `scripts/check_bilingual_docs.py`.
- Hardened `_parse_single_approval_block` in `scripts/ci/release_approval.py` to require all 6 fields explicitly (with non-empty `summary` and canonical `none`/`[]` `rejected_prs` on `APPROVE`) and added negative unit tests.

## Coordinator verification

Local Python tests (`test_generate_baseline_digest.py` 18/18, `test_release_approval.py` 20/20, `test_release_train.py` 38/38), `check_bilingual_docs.py`, `check_test_reachability.py` (148 reachable, 0 unreachable), `check_line_endings.py`, and manifest blob-pin ratchet checks executed cleanly with exit code 0 after rebasing onto `origin/main` (`636494a11a`).

## Not verified

Remote GitHub CI for the final PR HEAD, 2/2 independent cold-start ChatGPT reviews (`AIMBA_REVIEW_EVIDENCE`), and Stage 1 / Stage 2 release-train Owner approvals are verified separately on the exact pushed HEAD SHA.
