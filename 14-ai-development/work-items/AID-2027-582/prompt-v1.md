Converge oahcom/AiMemoryBrainArchitecture PR #3156 (Add append-only protection-change-records ledger and validator (#1946)) onto active release branch release/2026-12-10:

1. Preserve and validate the exact scoped files for PR #3156 on branch `feat/1946-protection-change-records-governance`:
   - .github/workflows/protection-change-records.yml
   - 14-ai-development/governance/protection-change-records/README.en.md
   - 14-ai-development/governance/protection-change-records/README.md
   - 14-ai-development/governance/protection-change-records/records/README.en.md
   - 14-ai-development/governance/protection-change-records/records/README.md
   - scripts/governance/check_protection_change_records.py
   - tests/test_check_protection_change_records.py
2. Claim an independent 1-to-1 Work Item ID via scripts/ci/claim_work_item.py (AID-2027-582) and add only its 3-file Work Item bundle (manifest.yaml, prompt-v1.md, session-evidence.md). Never modify 14-ai-development/work-items/INDEX.md, crates/**, or main.
3. Verified pytest tests/test_check_protection_change_records.py -q and all local governance, bilingual, and hygiene checks.
4. Run all local governance, bilingual, document-management, work-item manifest/link, and repository-hygiene validators to 0 violations, push to origin `feat/1946-protection-change-records-governance`, and update PR #3156 body to bind AID-2027-582.
