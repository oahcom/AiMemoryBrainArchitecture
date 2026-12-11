Track O Work Item registration for oahcom/AiMemoryBrainArchitecture PR #3569 (Closes #3398) targeting release/2026-12-10:

1. Rebase branch `arch/issue-3398-namespace-canonicalization-security-contract` cleanly onto latest `origin/release/2026-12-10` inside `/home/ubuntu/.worktrees/wt-tracko-3569`.
2. Claim independent 1-to-1 Work Item ID `AID-2027-196` via `scripts/ci/claim_work_item.py` bound to PR #3569.
3. Add only the 3-file Work Item bundle (`14-ai-development/work-items/AID-2027-196/manifest.yaml`, `prompt-v1.md`, `session-evidence.md`), explicitly declaring all 3 external business documentation paths:
   - 08-bmcp-protocol/namespace-canonicalization-security-and-conformance-vectors-contract.md
   - docs/en/08-bmcp-protocol/namespace-canonicalization-security-and-conformance-vectors-contract.md
   - docs/zh-CN/08-bmcp-protocol/namespace-canonicalization-security-and-conformance-vectors-contract.md
4. Do not modify `crates/**`, `14-ai-development/work-items/INDEX.md`, or unrelated files.
5. Verify `scripts/ci/check_work_item_documentation_links.py --tree HEAD` and local doc checks pass with 0 new violations, update PR #3569 body with explicit per-line paths and `AID-2027-196`, and push.
