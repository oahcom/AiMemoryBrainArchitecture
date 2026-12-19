Track CG Work Item registration and baseline sync for PR #3580 (Issue #3143) on oahcom/AiMemoryBrainArchitecture targeting release/2026-12-10:

1. Sync branch with latest origin/release/2026-12-10 (88ec0983d2d39b085fe346dda07566c610d26a84).
2. Preserve all delivered changes across 3 path(s):
   - 10-storage-consistency/offline-anti-rollback-erasure-and-durability-contract.md
   - docs/en/10-storage-consistency/offline-anti-rollback-erasure-and-durability-contract.md
   - docs/zh-CN/10-storage-consistency/offline-anti-rollback-erasure-and-durability-contract.md
3. Claim independent 1-to-1 Work Item AID-2027-951 via scripts/ci/claim_work_item.py and add its 3-file bundle (manifest.yaml, prompt-v1.md, session-evidence.md).
4. Strictly preserve 0 changes to crates/** and 14-ai-development/work-items/INDEX.md.
5. Verify all local CI gates pass with 0 self-violations, push via SSH remote, and update PR #3580 body.
