Converge oahcom/AiMemoryBrainArchitecture PR #3445 (Issue #3248) onto active release branch release/2026-12-10:

1. Sync branch arch/issue-3248-conflict-set-forget-t1-idempotency onto latest origin/release/2026-12-10 in /home/ubuntu/.worktrees/wt-trackt-3445 with 0 conflicts, preserving exactly the 3 bilingual documentation files:
   - 03-memory-brain/conflict-set-forget-propagation-and-t1-idempotency-contract.md
   - docs/en/03-memory-brain/conflict-set-forget-propagation-and-t1-idempotency-contract.md
   - docs/zh-CN/03-memory-brain/conflict-set-forget-propagation-and-t1-idempotency-contract.md
2. Claim independent 1-to-1 Work Item AID-2027-336 via scripts/ci/claim_work_item.py and add only its 3-file Work Item bundle (manifest.yaml explicitly declaring all 3 external documentation paths, prompt-v1.md, session-evidence.md with ## AI-visible output). Never modify crates/** or 14-ai-development/work-items/INDEX.md.
3. Ensure PR #3445 body includes Closes #3248, BILINGUAL-MANIFEST: COMPLETE, Work Item ID AID-2027-336, and explicit per-line changed file paths (no brace expansion).
4. Verify scripts/ci/check_work_item_documentation_links.py --tree HEAD, scripts/check_bilingual_docs.py, and scripts/test_check_document_management.py pass locally with 0 new violations, perform L0 diff self-audit, and push the branch.
