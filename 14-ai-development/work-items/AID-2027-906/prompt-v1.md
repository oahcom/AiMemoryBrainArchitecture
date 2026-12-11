Track BV Work Item backfill and compliance fix for PR #3716 (Issue #3450) on oahcom/AiMemoryBrainArchitecture targeting release/2026-12-10:

1. Sync branch with latest origin/release/2026-12-10 (88ec0983d2d39b085fe346dda07566c610d26a84).
2. Preserve all delivered changes across 3 path(s) and fix any DM-01 or - Source: format issues:
   - 09-security-governance/inference-provider-cache-isolation-and-external-forget-escalation-contract.md
   - docs/en/09-security-governance/inference-provider-cache-isolation-and-external-forget-escalation-contract.md
   - docs/zh-CN/09-security-governance/inference-provider-cache-isolation-and-external-forget-escalation-contract.md
3. Claim independent 1-to-1 Work Item AID-2027-906 via scripts/ci/claim_work_item.py and add its 3-file bundle (manifest.yaml, prompt-v1.md, session-evidence.md).
4. Strictly preserve 0 changes to crates/** and 14-ai-development/work-items/INDEX.md.
5. Verify all 8 local CI gates pass with 0 self-violations, push via SSH remote, and update PR #3716 body.
