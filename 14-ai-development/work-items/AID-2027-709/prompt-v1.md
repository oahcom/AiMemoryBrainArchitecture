Complete 1-to-1 Work Item registration (AID-2027-709) and local compliance convergence for oahcom/AiMemoryBrainArchitecture PR #3668 (Issue #3586, branch `e09-3586-silent-reinstatement-prevention-contract`) targeting `release/2026-12-10`:

1. Verify PR #3668 is synced with `origin/release/2026-12-10` (`behind_by == 0`), touches 0 out-of-bounds files (`crates/**`, `14-ai-development/work-items/INDEX.md`, `00-governance/**`), and passes `check_document_management.py`, `check_bilingual_docs.py`, `check_source_revision_pointers.py`, and `check_repository_hygiene.py` with 0 own violations (fixing any `DM-01` or `Source:` / `Source revision:` pointer issues on the PR's 3 documentation files if present).
2. Claim independent 1-to-1 Work Item `AID-2027-709` via `scripts/ci/claim_work_item.py` bound to PR #3668 and Issue #3586, and create its 3-file bundle:
   - `14-ai-development/work-items/AID-2027-709/manifest.yaml`
   - `14-ai-development/work-items/AID-2027-709/prompt-v1.md`
   - `14-ai-development/work-items/AID-2027-709/session-evidence.md`
   covering the 3 documentation files:
   - `09-security-governance/silent-reinstatement-prevention-and-provenance-independence-contract.md`
   - `docs/en/09-security-governance/silent-reinstatement-prevention-and-provenance-independence-contract.md`
   - `docs/zh-CN/09-security-governance/silent-reinstatement-prevention-and-provenance-independence-contract.md`
3. Update PR #3668 body with `Closes #3586`, `Work Item: AID-2027-709`, `BILINGUAL-MANIFEST: COMPLETE`, and explicit per-line changed file paths (no brace expansion).
4. Verify all 8 local CI/governance validators pass with 0 own violations before pushing `e09-3586-silent-reinstatement-prevention-contract` to `origin`.
