Track CN2 Work Item backfill and compliance closure for PR #3877 (Issue #3765, umbrella #1870) on oahcom/AiMemoryBrainArchitecture targeting release/2026-12-11:

1. Preserve all non-overlapping changes across 6 path(s):
   - 06-memory-context/context-reconciliation.md
   - 06-memory-context/context-version-immutability-decision.md
   - docs/en/06-memory-context/context-reconciliation.md
   - docs/en/06-memory-context/context-version-immutability-decision.md
   - docs/zh-CN/06-memory-context/context-reconciliation.md
   - docs/zh-CN/06-memory-context/context-version-immutability-decision.md
2. Claim independent 1-to-1 Work Item AID-2027-924 via scripts/ci/claim_work_item.py with native v2 PR_BOUND and add its 3-file bundle (manifest.yaml, prompt-v1.md, session-evidence.md) anchored to base_commit_sha 88ec0983d2d39b085fe346dda07566c610d26a84.
3. Strictly preserve 0 changes to crates/** and 14-ai-development/work-items/INDEX.md.
4. Verify all official local CI gates and live Session Evidence (SE_LIVE rc=0), REST PATCH PR #3877 body first, then push via SSH.
