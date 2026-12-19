Track O Work Item registration for oahcom/AiMemoryBrainArchitecture PR #3568 (Closes #3397) targeting release/2026-12-10:

1. Rebase branch `arch/pg3-02-normative-source-pin-scope-authority-3397` cleanly onto latest `origin/release/2026-12-10` inside `/home/ubuntu/.worktrees/wt-tracko-3568`.
2. Claim independent 1-to-1 Work Item ID `AID-2027-195` via `scripts/ci/claim_work_item.py` bound to PR #3568.
3. Add only the 3-file Work Item bundle (`14-ai-development/work-items/AID-2027-195/manifest.yaml`, `prompt-v1.md`, `session-evidence.md`), explicitly declaring all 3 external business documentation paths:
   - 00-governance/normative-source-pin-and-scope-authority-contract.md
   - docs/en/00-governance/normative-source-pin-and-scope-authority-contract.md
   - docs/zh-CN/00-governance/normative-source-pin-and-scope-authority-contract.md
4. Do not modify `crates/**`, `14-ai-development/work-items/INDEX.md`, or unrelated files.
5. Verify `scripts/ci/check_work_item_documentation_links.py --tree HEAD` and local doc checks pass with 0 new violations, update PR #3568 body with explicit per-line paths and `AID-2027-195`, and push.
