Converge oahcom/AiMemoryBrainArchitecture PR #3430 (Issue #3091) onto active release branch release/2026-12-11:

1. Sync branch arch/pr3253-s2-eventstore-outbox-watermark onto latest origin/release/2026-12-11 in /home/ubuntu/.worktrees/wt-trackt-3430 with 0 conflicts, preserving exactly the 3 bilingual documentation files:
   - 10-storage-consistency/phase-1-eventstore-outbox-and-watermark-contract.md
   - docs/en/10-storage-consistency/phase-1-eventstore-outbox-and-watermark-contract.md
   - docs/zh-CN/10-storage-consistency/phase-1-eventstore-outbox-and-watermark-contract.md
2. Claim independent 1-to-1 Work Item AID-2027-334 via scripts/ci/claim_work_item.py and add only its 3-file Work Item bundle (manifest.yaml explicitly declaring all 3 external documentation paths, prompt-v1.md, session-evidence.md with ## AI-visible output). Never modify crates/** or 14-ai-development/work-items/INDEX.md.
3. Ensure PR #3430 body includes Closes #3091, BILINGUAL-MANIFEST: COMPLETE, Work Item ID AID-2027-334, and explicit per-line changed file paths (no brace expansion).
4. Verify scripts/ci/check_work_item_documentation_links.py --tree HEAD, scripts/check_bilingual_docs.py, and scripts/test_check_document_management.py pass locally with 0 new violations, perform L0 diff self-audit, and push the branch.
