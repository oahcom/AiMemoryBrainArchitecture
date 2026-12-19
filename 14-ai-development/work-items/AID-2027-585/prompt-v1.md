Converge oahcom/AiMemoryBrainArchitecture PR #3154 (Quote #1196/#1208 step names and isolate #1208 execution in bilingual-docs (#1875)) onto active release branch release/2026-12-10:

1. Preserve and validate the exact scoped files for PR #3154 on branch `fix/1875-ac3-bilingual-workflow-steps`:
   - .github/workflows/bilingual-docs.yml
   - tests/test_ac3_fail_closed_fixtures.py
2. Claim an independent 1-to-1 Work Item ID via scripts/ci/claim_work_item.py (AID-2027-585) and add only its 3-file Work Item bundle (manifest.yaml, prompt-v1.md, session-evidence.md). Never modify 14-ai-development/work-items/INDEX.md, crates/**, or main.
3. Verified pytest tests/test_ac3_fail_closed_fixtures.py -q and all local governance and hygiene checks; confirmed BILINGUAL-MANIFEST: COMPLETE in PR body.
4. Run all local governance, bilingual, document-management, work-item manifest/link, and repository-hygiene validators to 0 violations, push to origin `fix/1875-ac3-bilingual-workflow-steps`, and update PR #3154 body to bind AID-2027-585.
