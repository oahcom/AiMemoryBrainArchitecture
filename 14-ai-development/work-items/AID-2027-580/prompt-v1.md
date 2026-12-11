Converge oahcom/AiMemoryBrainArchitecture PR #3549 (Close P1 startup liveness race in candidate_isolation._WRAPPER_SCRIPT (#3533)) onto active release branch release/2026-12-10:

1. Preserve and validate the exact scoped files for PR #3549 on branch `fix/pr3086-candidate-isolation-race`:
   - scripts/governance/merge_group/candidate_isolation.py
   - scripts/governance/merge_group/test_v65_isolation_and_v14.py
2. Claim an independent 1-to-1 Work Item ID via scripts/ci/claim_work_item.py (AID-2027-580) and add only its 3-file Work Item bundle (manifest.yaml, prompt-v1.md, session-evidence.md). Never modify 14-ai-development/work-items/INDEX.md, crates/**, or main.
3. Verified stripped AID-2027-148/ and restored 14-ai-development/work-items/INDEX.md to origin/release/2026-12-10; verified pytest scripts/governance/merge_group/test_v65_isolation_and_v14.py -q.
4. Run all local governance, bilingual, document-management, work-item manifest/link, and repository-hygiene validators to 0 violations, push to origin `fix/pr3086-candidate-isolation-race`, and update PR #3549 body to bind AID-2027-580.
