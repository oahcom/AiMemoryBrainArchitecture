Converge oahcom/AiMemoryBrainArchitecture PR #3351 (Refs #3119, Split 3/3 from #3255: Layer-04 idempotency request-digest JCS profile & H/E retention reconciliation) onto release/2026-12-10:

1. Verify PR #3351 is synced with origin/release/2026-12-10 and has strict 0 file overlap against all other OPEN PRs, preserving the 3 pure-architecture documentation files:
   - 04-memory-compiler/idempotency-digest-and-retention-reconciliation-contract.md
   - docs/en/04-memory-compiler/idempotency-digest-and-retention-reconciliation-contract.md
   - docs/zh-CN/04-memory-compiler/idempotency-digest-and-retention-reconciliation-contract.md
2. Claim 1-to-1 Work Item AID-2027-522 via scripts/ci/claim_work_item.py and add only its 3-file Work Item bundle (manifest.yaml with review node, prompt-v1.md, session-evidence.md with ## Session role / use case and ## AI-visible output). Never modify crates/**, 14-ai-development/work-items/INDEX.md, or Issue #3119 body.
3. Run local validation checks (bilingual docs, document management, repository hygiene, work-item documentation links/manifest schema/registry/session identity), push to PR #3351, and update PR #3351 body to bind AID-2027-522.
