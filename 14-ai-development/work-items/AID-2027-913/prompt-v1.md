Batch-61 Work Item traceability and Session Evidence remediation for PR #3937 on oahcom/AiMemoryBrainArchitecture targeting release/2026-12-11:

1. Preserve all delivered changes across 3 path(s) on base 3fe59d5f1497615d27bf487f44c187a13d528e49:
   - 10-storage-consistency/unified-forget-restore-fenced-witness-contract.md
   - docs/en/10-storage-consistency/unified-forget-restore-fenced-witness-contract.md
   - docs/zh-CN/10-storage-consistency/unified-forget-restore-fenced-witness-contract.md
2. Claim independent 1-to-1 Work Item AID-2027-913 via scripts/ci/claim_work_item.py and add its 3-file bundle (manifest.yaml, prompt-v1.md, session-evidence.md).
   (Related issue #3582 is LEGACY_UNDECLARED for AI-assisted work; BILINGUAL-MANIFEST: COMPLETE included in PR body.)
3. Strictly preserve 0 changes to crates/** and 14-ai-development/work-items/INDEX.md.
4. Verify all local CI validators pass with 0 PR-scoped errors, update PR #3937 body with structured traceability, push, and sync head SHA.
