Pre-governance Work Item bundle backfill for oahcom/AiMemoryBrainArchitecture PR #3590 (Issue #3277) targeting release/2026-12-10:

1. Sync worktree wt-trackbg-3590 cleanly onto latest origin/release/2026-12-10 (behind_by == 0), preserving the 3 zero-overlap Pure-Arch documentation files:
   - 01-system-architecture/adr-ssot-vocabulary-and-production-storage-guardrails-contract.md
   - docs/en/01-system-architecture/adr-ssot-vocabulary-and-production-storage-guardrails-contract.md
   - docs/zh-CN/01-system-architecture/adr-ssot-vocabulary-and-production-storage-guardrails-contract.md
2. Claim 1-to-1 Work Item AID-2027-984 via scripts/ci/claim_work_item.py bound to PR #3590 and Issue #3277, and create its 3-file Work Item bundle (manifest.yaml with review block and exact sha256/bytes/blob_sha, prompt-v1.md, and session-evidence.md with Session role / use case, Actual AI input, and AI-visible output). Never modify crates/**, 14-ai-development/work-items/INDEX.md, or main.
3. Preserve Closes #3277 and bind AID-2027-984 with explicit per-line changed paths in PR #3590 body.
4. Pass all 5 local pre-governance checks (check_work_item_manifest_schema.py, check_work_item_documentation_links.py, check_session_identity.py --preflight, check_work_item_placeholders.py, precheck_pr_body.py) with 0 new violations before pushing and updating the PR body.
