# Prompt Snapshot — AID-2027-080

Task: Create a Session-Evidence-compliant replacement Issue (#3193) and replacement PR (#3195, branch `docs/replace-pr-3178-compliant-issue`, targeting `release/2026-12-09`) for superseded PR 3178 on `oahcom/AiMemoryBrainArchitecture`.

Scope and Constraints:
1. Create tracking Issue #3193 in one shot with initial `AI-assisted work: YES` declaration and verified session reference `conversation:6b189c4a-cb3c-83e8-8e0e-fb8731f12889`; never edit Issue #3193 after creation.
2. Branch from clean `origin/main` (`b8a19a0b06ae1704bb2fb061dcde3bf07daa7159`) and reuse byte-for-byte the 6 approved bilingual Draft architecture specifications from commit `62b0bd97d5` (preserving their original historical `62b0bd97d5` frontmatter/scope text so PR #3195 remains `MERGEABLE` with 0 `add/add` conflicts against active `release/2026-12-09` during Batch-8 and after rebuild).
3. Never reference undeclared Issue 3132 in PR #3195 body, commit messages, Issue #3193 traceability links, or `manifest.yaml` `issue_refs` (link only `#3193`, `#1867`, `#1873`).
4. Register `14-ai-development/work-items/AID-2027-080/{manifest.yaml,prompt-v1.md,session-evidence.md}` with an authoritative claim ref (`refs/heads/aid-claims/AID-2027-080`), verify all 6 Required CI gates + Session Evidence + GOV-DOC-002 + Work Item ID claim pass, complete 2/2 independent cold-start ChatGPT reviews (`account="auto"`) with `verify_review_evidence PASS`, and pause before merge.
