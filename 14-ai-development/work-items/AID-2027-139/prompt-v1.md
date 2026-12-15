Implement pure-architecture contract and compliant PR for oahcom/AiMemoryBrainArchitecture Issue #3413 (SR17-04: Activation Two-Stage Lexicographic Decision, 15-Dimensional Untrusted Feature Isolation, and Conflict-Set Preservation Contract) targeting release/2026-12-10 in /home/ubuntu/.worktrees/wt-issue-3413:
1. Verify zero file overlap with all OPEN PRs by authoring the Stage 1 standalone normative contract with synchronized bilingual mirrors:
   - 05-memory-runtime/activation-two-stage-decision-and-conflict-preservation-contract.md
   - docs/en/05-memory-runtime/activation-two-stage-decision-and-conflict-preservation-contract.md
   - docs/zh-CN/05-memory-runtime/activation-two-stage-decision-and-conflict-preservation-contract.md
2. Claim 1-to-1 Work Item AID-2027-139 via scripts/ci/claim_work_item.py and populate manifest.yaml, prompt-v1.md, and session-evidence.md (including ## AI-visible output) without modifying crates/** or 14-ai-development/work-items/INDEX.md.
3. Pass all four local validation suites with 0 failures and 0 violations, push the branch, create the PR targeting release/2026-12-10 with explicit per-line changed paths and Closes #3413 (never running gh pr merge), and clean up the worktree.
