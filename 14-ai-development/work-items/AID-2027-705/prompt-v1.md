Complete 1-to-1 Work Item registration (AID-2027-705) and local compliance convergence for oahcom/AiMemoryBrainArchitecture PR #3664 (Issue #3198, branch `docs/issue-3198-cog-20261209-02-lifecycle-relation-exact-lineage-contract`) targeting `release/2026-12-10`:

1. Verify PR #3664 is synced with `origin/release/2026-12-10` (`behind_by == 0`), touches 0 out-of-bounds files (`crates/**`, `14-ai-development/work-items/INDEX.md`, `00-governance/**`), and passes `check_document_management.py`, `check_bilingual_docs.py`, `check_source_revision_pointers.py`, and `check_repository_hygiene.py` with 0 own violations (fixing any `DM-01` or `Source:` / `Source revision:` pointer issues on the PR's 3 documentation files if present).
2. Claim independent 1-to-1 Work Item `AID-2027-705` via `scripts/ci/claim_work_item.py` bound to PR #3664 and Issue #3198, and create its 3-file bundle:
   - `14-ai-development/work-items/AID-2027-705/manifest.yaml`
   - `14-ai-development/work-items/AID-2027-705/prompt-v1.md`
   - `14-ai-development/work-items/AID-2027-705/session-evidence.md`
   covering the 3 documentation files:
   - `02-domain-model/lifecycle-rejected-consolidated-relation-vocabulary-and-exact-lineage-contract.md`
   - `docs/en/02-domain-model/lifecycle-rejected-consolidated-relation-vocabulary-and-exact-lineage-contract.md`
   - `docs/zh-CN/02-domain-model/lifecycle-rejected-consolidated-relation-vocabulary-and-exact-lineage-contract.md`
3. Update PR #3664 body with `Closes #3198`, `Work Item: AID-2027-705`, `BILINGUAL-MANIFEST: COMPLETE`, and explicit per-line changed file paths (no brace expansion).
4. Verify all 8 local CI/governance validators pass with 0 own violations before pushing `docs/issue-3198-cog-20261209-02-lifecycle-relation-exact-lineage-contract` to `origin`.
