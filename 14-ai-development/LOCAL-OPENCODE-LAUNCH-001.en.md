# Local OpenCode / Agent Launch Guide (Daily 22:00 CST Release Train)

- Guide ID: AI-PROMPT-LOCAL-LAUNCH-001
- Version: 1.1
- Status: ACTIVE

**中文对应文档 / Chinese counterpart:** [LOCAL-OPENCODE-LAUNCH-001.zh-CN.md](LOCAL-OPENCODE-LAUNCH-001.zh-CN.md)
**OpenCode auto-loaded instructions:** [root opencode.json](../opencode.json), [guardrails (EN)](OPENCODE-AGENT-GUARDRAILS-001.en.md), and [guardrails (ZH-CN)](OPENCODE-AGENT-GUARDRAILS-001.zh-CN.md)

## 1. Entry & Baseline Sync (Fail-Open)
Before picking up a task in a local OpenCode / Codex / Claude Code session:

1. Claim the target GitHub Issue atomically (also syncs `baseline-digest:baseline-digest.md` into `.aimba/baseline_digest.md` in Fail-Open mode):
   ```bash
   python3 scripts/ci/claim_issue.py --issue <ISSUE_NUMBER> --session <UNIQUE_SESSION_ID>
   ```
2. Read `.aimba/baseline_digest.md` (if present) for the latest `main` SHA, required checks, and active governance baseline.
3. Branch cleanly from `origin/main`: `git checkout -b feat/issue-<N>-<slug> origin/main`.

## 2. PR & Machine-Verifiable Review Gate
1. Open a Pull Request targeting `main` (never `release/*` directly).
2. All six admission-blocking required contexts must pass on the exact latest HEAD SHA:
   - `rust-workspace-test`
   - `BMCP conformance suite (hard gate)`
   - `GOV-DOC-001 structural checks`
   - `rt-gates`
   - `crate-layering`
   - `Test reachability`
   Only these six required contexts block admission; informational or unrelated checks do not substitute for them.
3. Obtain 2 consecutive independent cold-start 6-dimension `APPROVE` reviews from three distinct sessions: `worker_session`, `reviewer_1`, and `reviewer_2`. Record the complete evidence object as a **PR comment only** (`pr.comments`), never in the PR body. Its `head_sha` must equal the current full 40-character PR HEAD.
4. Apply label `ready-for-release` only after the applicable admission gates pass.

## 3. Daily 22:00 CST Release Train Boarding
- Never merge directly into `main`; `main` is protected with `lock_branch: true`. The sole authorized integration path is the 22:00 CST `aimba-release-train`.
- The release train performs the governed promotion and refreshes the baseline digest. Do not manually unlock, push, or merge `main`.

## 4. Canonical Evidence Schema
The `<!-- AIMBA_REVIEW_EVIDENCE: {...} -->` marker is posted in a PR **comment** (`pr.comments`), not the PR body. Include all 11 production fields:
```json
{
  "head_sha": "<exact full 40-character PR HEAD SHA>",
  "worker_session": "<worker session UUID>",
  "reviewer_1": "<reviewer 1 session UUID>",
  "reviewer_2": "<reviewer 2 session UUID>",
  "verdict": "APPROVE_2X",
  "reviewer_1_prompt_sha256": "<verified SHA-256 of exact reviewer 1 prompt>",
  "reviewer_2_prompt_sha256": "<verified SHA-256 of exact reviewer 2 prompt>",
  "reviewer_1_reply_sha256": "<verified SHA-256 of exact reviewer 1 raw reply>",
  "reviewer_2_reply_sha256": "<verified SHA-256 of exact reviewer 2 raw reply>",
  "reviewer_1_reply": "<exact raw reviewer 1 reply>",
  "reviewer_2_reply": "<exact raw reviewer 2 reply>"
}
```
The three session IDs must be distinct. Hashes must be computed from the exact prompt/reply bytes and independently verified; never invent, normalize, or forge evidence.

## 5. Normative References
- [OpenCode Agent Guardrails 001 (EN)](OPENCODE-AGENT-GUARDRAILS-001.en.md)
- [OpenCode Agent Guardrails 001 (ZH-CN)](OPENCODE-AGENT-GUARDRAILS-001.zh-CN.md)

- [PR-GOVERNANCE-001.md](PR-GOVERNANCE-001.md)
- [Global ChatGPT Session Contract v2 (EN)](prompts/global/chatgpt-session-contract-v2.en.md)
- [Global ChatGPT Session Contract v2 (ZH-CN)](prompts/global/chatgpt-session-contract-v2.zh-CN.md)
- [Gemini L0 Orchestrator Contract v1 (EN)](prompts/global/gemini-l0-orchestrator-contract-v1.en.md)
- [Gemini L0 Orchestrator Contract v1 (ZH-CN)](prompts/global/gemini-l0-orchestrator-contract-v1.zh-CN.md)
