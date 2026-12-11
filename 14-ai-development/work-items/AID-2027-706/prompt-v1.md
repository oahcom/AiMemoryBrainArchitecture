Complete 1-to-1 Work Item registration (AID-2027-706) and local compliance convergence for oahcom/AiMemoryBrainArchitecture PR #3665 (Issue #3490, branch `docs/issue-3490-cm16-01-memory-kind-boundaries-candidate-disposition-contract`) targeting `release/2026-12-10`:

1. Verify PR #3665 is synced with `origin/release/2026-12-10` (`behind_by == 0`), touches 0 out-of-bounds files (`crates/**`, `14-ai-development/work-items/INDEX.md`, `00-governance/**`), and passes `check_document_management.py`, `check_bilingual_docs.py`, `check_source_revision_pointers.py`, and `check_repository_hygiene.py` with 0 own violations (fixing any `DM-01` or `Source:` / `Source revision:` pointer issues on the PR's 3 documentation files if present).
2. Claim independent 1-to-1 Work Item `AID-2027-706` via `scripts/ci/claim_work_item.py` bound to PR #3665 and Issue #3490, and create its 3-file bundle:
   - `14-ai-development/work-items/AID-2027-706/manifest.yaml`
   - `14-ai-development/work-items/AID-2027-706/prompt-v1.md`
   - `14-ai-development/work-items/AID-2027-706/session-evidence.md`
   covering the 3 documentation files:
   - `02-domain-model/memory-kind-boundaries-and-candidate-lifecycle-disposition-contract.md`
   - `docs/en/02-domain-model/memory-kind-boundaries-and-candidate-lifecycle-disposition-contract.md`
   - `docs/zh-CN/02-domain-model/memory-kind-boundaries-and-candidate-lifecycle-disposition-contract.md`
3. Update PR #3665 body with `Closes #3490`, `Work Item: AID-2027-706`, `BILINGUAL-MANIFEST: COMPLETE`, and explicit per-line changed file paths (no brace expansion).
4. Verify all 8 local CI/governance validators pass with 0 own violations before pushing `docs/issue-3490-cm16-01-memory-kind-boundaries-candidate-disposition-contract` to `origin`.
