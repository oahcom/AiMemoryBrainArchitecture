Implement pure-architecture contract and compliant PR for oahcom/AiMemoryBrainArchitecture Issue #3340 (SR15-06: EventStore Schema Upcasting, Outbox Poison-Pill Isolation, and SQLite Production Guardrails) targeting release/2026-12-10 in /home/ubuntu/.worktrees/wt-issue-3340:
1. Verify zero file overlap with all OPEN PRs by authoring a standalone normative contract with synchronized bilingual mirrors:
   - 04-memory-compiler/eventstore-upcasting-outbox-poison-pill-and-sqlite-guardrails-contract.md
   - docs/en/04-memory-compiler/eventstore-upcasting-outbox-poison-pill-and-sqlite-guardrails-contract.md
   - docs/zh-CN/04-memory-compiler/eventstore-upcasting-outbox-poison-pill-and-sqlite-guardrails-contract.md
2. Claim 1-to-1 Work Item AID-2027-138 via scripts/ci/claim_work_item.py and populate manifest.yaml, prompt-v1.md, and session-evidence.md (including ## AI-visible output) without modifying crates/** or 14-ai-development/work-items/INDEX.md.
3. Pass all four local validation suites with 0 failures and 0 violations, push the branch, create the PR targeting release/2026-12-10 with explicit per-line changed paths and Closes #3340 (never running gh pr merge), and clean up the worktree.
