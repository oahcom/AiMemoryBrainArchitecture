Track 27 Work Item registration and Session Evidence closure for PR #3933 on oahcom/AiMemoryBrainArchitecture targeting release/2026-12-11:

1. Merge latest origin/release/2026-12-11 (3fe59d5f1497615d27bf487f44c187a13d528e49) into fix/release-promotion-work-item-claim-ancestry and preserve all 6 delivered CI/workflow changes:
   - .github/workflows/document-management.yml
   - .github/workflows/work-item-id-claim.yml
   - scripts/ci/check_work_item_claims.py
   - scripts/ci/check_work_item_uniqueness.py
   - scripts/ci/release_promotion_claim.py
   - scripts/ci/test_release_promotion_work_item_claims.py
2. Claim independent 1-to-1 Work Item AID-2027-950 bound to PR #3933 via scripts/ci/claim_work_item.py and add its 3-file bundle (manifest.yaml, prompt-v1.md, session-evidence.md).
3. Strictly preserve 0 changes to crates/** and 14-ai-development/work-items/INDEX.md.
4. Pass all local deterministic CI validators with 0 violations, update PR #3933 body with AID-2027-950 and canonical session evidence reference, and push to origin.
