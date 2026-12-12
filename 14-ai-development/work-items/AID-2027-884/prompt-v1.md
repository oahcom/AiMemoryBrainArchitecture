Governance architecture lead task for PR #3929 (AID-2027-884) on oahcom/AiMemoryBrainArchitecture targeting release/2026-12-11 (base b469602acc90fcf0d2a78b3ac8b3c7c5539f08e2):

1. Establish a Fail-Closed Rollup PR work-item claim inheritance mechanism via strict TDD (RED -> GREEN -> REFACTOR) to resolve Class-B Rollup PR P0 gate false positives without weakening active PR anti-collision invariants:
   - .github/workflows/document-management.yml
   - .github/workflows/work-item-id-claim.yml
   - scripts/ci/check_work_item_claims.py
   - scripts/ci/check_work_item_uniqueness.py
   - scripts/ci/test_rollup_work_item_claim_inheritance.py
   - scripts/ci/work_item_claim_events.py
2. Claim independent 1-to-1 Work Item AID-2027-884 via scripts/ci/claim_work_item.py bound to PR #3929 and add its 3-file bundle (manifest.yaml, prompt-v1.md, session-evidence.md).
3. Strictly preserve 0 changes to crates/** and 14-ai-development/work-items/INDEX.md.
4. Verify all unit tests (237/237) and local governance/CI validators pass with EXIT=0, update PR #3929 body with traceability metadata, and push via SSH remote.
