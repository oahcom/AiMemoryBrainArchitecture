# Prompt Snapshot — AID-2027-080

Task: Maintain a Session-Evidence-compliant replacement Issue (#3193) and replacement PR (#3195, branch `docs/replace-pr-3178-compliant-issue`, targeting `release/2026-12-09`) for superseded PR 3178 on `oahcom/AiMemoryBrainArchitecture`.

Scope and Constraints:
1. Reference tracking Issue #3193 with its initial `AI-assisted work: YES` declaration and recorded session reference `conversation:6b189c4a-cb3c-83e8-8e0e-fb8731f12889`; never edit Issue #3193 after creation.
2. Rebase onto active `origin/release/2026-12-09` (`behind_by == 0`) and perform substantive structural complexity degradation across the 6 bilingual Draft architecture specifications (originally derived from commit `62b0bd97d5`): eliminate cross-section ForgetFence / `SC-5D-04` / BMCP validator duplication, converge to single-source contracts with explicit fail-closed boundaries, update `Source revision` blob pointers, and preserve `decision_status: Draft` and `0 crates/**`.
3. Never reference undeclared Issue 3132 in PR #3195 body, commit messages, Issue #3193 traceability links, or `manifest.yaml` `issue_refs` (link only `#3193`, `#1867`, `#1873`).
4. Register `14-ai-development/work-items/AID-2027-080/{manifest.yaml,prompt-v1.md,session-evidence.md,session-evidence-packaging.md}` with an authoritative claim ref (`refs/heads/aid-claims/AID-2027-080`), verify all 6 Required CI gates + Session Evidence + Prompt-to-commit trace + Work Item ID claim pass, complete 2 consecutive rounds of 2/2 independent cold-start ChatGPT reviews with `verify_review_evidence PASS`, and pause before merge.
