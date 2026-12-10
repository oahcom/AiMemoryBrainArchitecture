Backfill an independent 1-to-1 Work Item evidence bundle (AID-2027-993) for oahcom/AiMemoryBrainArchitecture PR #3597 (Closes #3324; historical umbrella #1873) targeting release/2026-12-11:

1. Preserve all 17 existing pure-architecture specification and baseline files changed on branch arch/issue-3324-h-idempotency-fencing with 0 changes to crates/** or 14-ai-development/work-items/INDEX.md:
   - 08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md
   - 08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md
   - 08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md
   - 08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md
   - 08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md
   - docs/en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md
   - docs/en/08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md
   - docs/en/08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md
   - docs/en/08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md
   - docs/en/08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md
   - docs/zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md
   - docs/zh-CN/08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md
   - docs/zh-CN/08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-1.md
   - docs/zh-CN/08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract-part-2.md
   - docs/zh-CN/08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md
   - scripts/bilingual-baseline.txt
   - scripts/ci/baselines/bilingual-docs.txt
2. Claim AID-2027-993 atomically via scripts/ci/claim_work_item.py bound to PR #3597 and add only the 3-file Work Item bundle (manifest.yaml, prompt-v1.md, session-evidence.md).
3. Keep Closes #3324 in PR #3597 body without editing post-cutoff Issue #3324, align Related issue(s) and Per-Issue Session Evidence table to pre-policy umbrella Issue #1873 (LEGACY_UNDECLARED | N/A), list all 20 changed files explicitly, verify all local governance gates (GOV-DOC-001, GOV-DOC-002, Session Evidence, Work item ID claim, Test reachability), update PR #3597 body first, and push via SSH.
