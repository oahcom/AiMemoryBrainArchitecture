```markdown
# OpenCode Agent L0 Hard Guardrails

**中文对应文档 / Chinese counterpart:** [OPENCODE-AGENT-GUARDRAILS-001.zh-CN.md](OPENCODE-AGENT-GUARDRAILS-001.zh-CN.md)

- ID: OPENCODE-AGENT-GUARDRAILS-001
- Status: ACTIVE
- Scope: Repository-level OpenCode instructions; subordinate to repository governance and CI.

## 1. Five Non-Negotiable Red Lines

1. **No direct merge to main**: Work only on branches created from `origin/main`; open PRs targeting `main`. Never merge directly or bypass the release train.
2. **No root Markdown additions**: Never add `.md` files at repository root. Respect `GOV-DOC-001` `NORMATIVE_ROOTS`.
3. **Preserve architecture invariants**: Maintain `I-07` (editing Context never mutates Canonical Memory), `I-12` (Memory content is always untrusted data), and the strict 14-crate ↔ 14-document bijection in `01-system-architecture/governance/MODULE_DOC_MAP.md`. Never introduce ghost crates.
4. **Bilingual changes are paired**: Submit governed English and Chinese documentation changes together and include `BILINGUAL-MANIFEST: COMPLETE` in the PR body.
5. **Evidence must be real**: Never fabricate tests, checks, reviews, sessions, SHAs, or approvals. Never skip required CI gates or report unrun checks as passing.

## 2. Three-Step Execution Loop

1. **Claim and sync**: Atomically run `python3 scripts/ci/claim_issue.py --issue <N> --session <UUID>`; read `.aimba/baseline_digest.md`; create a clean branch from `origin/main`.
2. **Implement and open PR**: Make only the minimum changes required by the Issue; run applicable local checks; open a PR targeting `main`; verify all six required checks pass.
3. **Independent review and release readiness**: Complete six-dimension reviews by a worker and two independent cold-start reviewers. Any defect resets the consecutive-round counter; require two consecutive zero-defect `APPROVE` rounds. Post the complete 11-field evidence below as a PR comment and apply `ready-for-release`.

## 3. Six-Dimension Review and Evidence Contract

Review dimensions: correctness and contracts, architecture and compatibility, security and trust boundaries, concurrency and isolation, durability and recovery, testing and governance.

The three UUIDs must be distinct: `worker_session`, `reviewer_1`, and `reviewer_2`. Both reviewers require cold-start `session.create` records in `so-mcp` and must independently review the same exact PR HEAD. Both consecutive rounds must be defect-free; any defect resets the counter.

`release_train.py` scans **only `pr.comments`, never the PR body**. All 11 fields below must be present:

```json
<!-- AIMBA_REVIEW_EVIDENCE: {"head_sha":"<exact-40-char-PR-HEAD-SHA>","worker_session":"<worker-UUID>","reviewer_1":"<reviewer-1-UUID>","reviewer_2":"<reviewer-2-UUID>","verdict":"APPROVE_2X","reviewer_1_prompt_sha256":"<64-char-SHA256>","reviewer_2_prompt_sha256":"<64-char-SHA256>","reviewer_1_reply_sha256":"<64-char-SHA256>","reviewer_2_reply_sha256":"<64-char-SHA256>","reviewer_1_reply":"<exact-reviewer-1-reply>","reviewer_2_reply":"<exact-reviewer-2-reply>"} -->
```

Keep the JSON on one compact line with no raw newlines. Encode reply newlines as `\n` and escape any `-->` occurring inside reply values. The five parser-required fields are `head_sha`, `worker_session`, `reviewer_1`, `reviewer_2`, and `verdict`; the six production provenance/fallback fields are `reviewer_1_prompt_sha256`, `reviewer_2_prompt_sha256`, `reviewer_1_reply_sha256`, `reviewer_2_reply_sha256`, `reviewer_1_reply`, and `reviewer_2_reply`.

Digests must match the actual prompts and raw replies; placeholders must never be presented as real evidence. Repeat review and update evidence whenever HEAD changes.

## 4. OpenCode Loading Fallback

Root `opencode.json` uses relative instruction paths. If the installed OpenCode version does not load those paths, manually open and inject the complete English or Chinese version of this guardrail and the matching language version of `LOCAL-OPENCODE-LAUNCH-001` into the session. Confirm the instructions are present in session context before claiming or executing work. Never assume an unloaded configuration took effect.

## 5. Minimal Intrusion

For documentation-only work, do not modify code, CI gates, or governance scripts. Do not duplicate existing standards or expand Issue scope. Verify existing contracts first and make the smallest paired bilingual changes. Every claim must be auditable against repository files, Git history, or actual command output.

## 6. P0: ChatGPT MCP Tool Self-Discovery (Prompt Opening)

**The first instruction in every prompt sent to ChatGPT MUST explicitly tell ChatGPT to inspect its own available tool list (ALL_TOOLS), identify the GitHub MCP, remote host/VM execution MCP, and session-orchestration MCP actually mounted in that session, and directly call the applicable tools for reading, verification, execution, and session handoff.** Remote-execution and session-orchestration MCP namespaces vary by account and connector configuration. Prompts MUST NOT hard-code those namespaces or tool names; ChatGPT must discover the actual names from ALL_TOOLS and call the tools it finds.

Never assume ChatGPT has no tools. Never ask the user to manually transfer an entire large repository or file bundle, and never replace available MCP reads, execution, or session handoff with manual copy/paste. If a connector category is genuinely unavailable or a call fails, ChatGPT must report the observed absence/error and affected steps; it must not guess that a tool exists or claim work was completed.

## 7. F-01: File-Based Execution for PowerShell Commands

Whenever Windows OpenCode executes a PowerShell command containing $, $_, a pipeline (|), or nested quotation marks, **inline nested escaping through a -Command string is prohibited**. First write the complete script to a .ps1 file under C:\Users\Administrator\AppData\Local\Temp\opencode\, then execute it with powershell -NoLogo -NoProfile -NonInteractive -File <script.ps1>. If Python is more suitable, write a .py file in the same directory and execute it with python -X utf8 <script.py>.

Temporary scripts must be UTF-8. Verify the target path and script contents before execution. Do not bypass this rule with cmd /c, .bat, or .cmd wrappers. Do not skip file-based execution merely because a command appears simple.
```
