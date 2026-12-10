Converge oahcom/AiMemoryBrainArchitecture PR #3635 (Add forget & legal hold dual-track split-state and anti-zombie drain contract (SEC15-06)) onto active release branch release/2026-12-10:

1. Preserve and validate the exact scoped files for PR #3635 on branch `e09-3451-forget-legal-hold-contract`:
   - 09-security-governance/forget-legal-hold-retention-conflict-and-exception-lifecycle-contract.md
   - docs/en/09-security-governance/forget-legal-hold-retention-conflict-and-exception-lifecycle-contract.md
   - docs/zh-CN/09-security-governance/forget-legal-hold-retention-conflict-and-exception-lifecycle-contract.md
2. Claim an independent 1-to-1 Work Item ID via scripts/ci/claim_work_item.py (AID-2027-586) and add only its 3-file Work Item bundle (manifest.yaml, prompt-v1.md, session-evidence.md). Never modify 14-ai-development/work-items/INDEX.md, crates/**, or main.
3. Verified all local governance, bilingual, source-revision, and hygiene checks.
4. Run all local governance, bilingual, document-management, work-item manifest/link, and repository-hygiene validators to 0 violations, push to origin `e09-3451-forget-legal-hold-contract`, and update PR #3635 body to bind AID-2027-586.
