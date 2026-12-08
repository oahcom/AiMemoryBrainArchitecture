IMPORTANT: Inspect ALL_TOOLS and directly use your available GitHub, remote VM/Node, and session orchestration MCP tools to read source, PR and CI state and verify on the remote node; caller MCP connection instructions are not automatically visible remotely.

Role: Builder / Co-Design Partner for `oahcom/AiMemoryBrainArchitecture` (base: `origin/release/2026-12-08`).

Task (Issue #3037 / PR #3033 / Work Item AID-2027-066):
Add a uniform, minimal, bilingual-parity hard gate across all 6 active AMBA prompt, guardrail, PR template, and review contract groups:
"Before debugging, designing, editing code, or reviewing, first inspect and understand the original code's design intent, boundary contracts, and invariants; never patch symptoms blindly or silently erode existing contracts."

In-scope active files (25 files; zero edits to historical v1 contracts, archived work-items, Rust code, or CI workflows):
1. `.ai/BASELINE_PROMPT.md`
2. `.github/PULL_REQUEST_TEMPLATE.md`
3. `.github/codex/prompts/owner-worker.md`, `prompts/global-project-developer.md`, `prompts/global-architecture-reviewer.md`
4. `14-ai-development/OPENCODE-AGENT-GUARDRAILS-001.{en,zh-CN}.md`, `14-ai-development/review-input-contract.{en,zh-CN}.md` (<= 8 KiB ceiling)
5. `14-ai-development/master-prompts/` (`00_GLOBAL_OPERATING_CONTRACT`, `T2_research_first_architecture_discovery`, `T5_bounded_s1_authoring`, `T6_cold_start_l3_review`, `T7_blocked_pr_triage_rebase`, `ENGINEERING_MASTER_PROMPT_LIBRARY` in `{en,zh-CN}.md`)
6. `14-ai-development/prompts/global/chatgpt-session-contract-v2.{en,zh-CN}.md`, `14-ai-development/prompts/global/gemini-l0-orchestrator-contract-v1.{en,zh-CN}.md`

Governance requirements:
- Target `release/2026-12-08` only (never locked `main`).
- Preserve all existing Prompt ID/Version/Status metadata and 24 architecture invariants.
- Pass all 6 required CI checks + Session Evidence + 2 consecutive independent cold-start 6-dimension APPROVE rounds.
