Converge oahcom/AiMemoryBrainArchitecture PR #3438 (Issue #3149) onto active release branch release/2026-12-10:

1. Sync branch docs/09-security-3149-zero-trust-write-retrieval onto latest origin/release/2026-12-10 in /home/ubuntu/.worktrees/wt-trackt-3438 with 0 conflicts, preserving exactly the 3 bilingual documentation files:
   - 09-security-governance/zero-trust-memory-write-and-retrieval-side-channel-contract.md
   - docs/en/09-security-governance/zero-trust-memory-write-and-retrieval-side-channel-contract.md
   - docs/zh-CN/09-security-governance/zero-trust-memory-write-and-retrieval-side-channel-contract.md
2. Claim independent 1-to-1 Work Item AID-2027-335 via scripts/ci/claim_work_item.py and add only its 3-file Work Item bundle (manifest.yaml explicitly declaring all 3 external documentation paths, prompt-v1.md, session-evidence.md with ## AI-visible output). Never modify crates/** or 14-ai-development/work-items/INDEX.md.
3. Ensure PR #3438 body includes Closes #3149, BILINGUAL-MANIFEST: COMPLETE, Work Item ID AID-2027-335, and explicit per-line changed file paths (no brace expansion).
4. Verify scripts/ci/check_work_item_documentation_links.py --tree HEAD, scripts/check_bilingual_docs.py, and scripts/test_check_document_management.py pass locally with 0 new violations, perform L0 diff self-audit, and push the branch.
