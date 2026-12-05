# OpenCode Agent Guardrails 001

- Document ID: OPENCODE-AGENT-GUARDRAILS-001
- Version: 1.1
- Status: ACTIVE

**Chinese counterpart / 中文对应文档:** [OPENCODE-AGENT-GUARDRAILS-001.zh-CN.md](OPENCODE-AGENT-GUARDRAILS-001.zh-CN.md)

**Activation:** The repository-root `opencode.json` loads this document and its Chinese counterpart as OpenCode instructions. Keep both language files semantically aligned.

## 1. Five Hard Red Lines

1. **Locked main:** Never directly push to or merge into `main`. Keep `lock_branch: true`; the sole authorized integration path is the 22:00 CST `aimba-release-train`. Never unlock or bypass it.
2. **Independent evidence:** Never self-review, simulate an independent reviewer in the authoring session, forge or alter evidence, fabricate test results, or reuse stale SHA-bound approvals.
3. **Bilingual governance:** Never add or modify an unpaired `.md` under governed `00-*` through `14-*` roots. Follow `GOV-DOC-001`; paired normative changes require `BILINGUAL-MANIFEST: COMPLETE` in the PR body.
4. **Architecture integrity:** Preserve all 24 invariants in `00-governance/architecture-invariants.md` and the 14-crate ↔ 14-document bijection. Never create phantom crates; the three ghost modules belong to `memory-runtime`.
5. **Issue scope and tests:** Implement only the explicitly claimed Issue scope. Never expand scope, weaken/delete/bypass tests, reduce assertions, or change expected behavior merely to make tests pass.

## 2. Three-Step Safe Loop

1. **Start with an Issue and audit:** Create/identify the GitHub Issue before implementation; atomically claim it with `python3 scripts/ci/claim_issue.py --issue <N> --session <UUID>`. Before coding, answer all six mandatory engineering-audit questions in the Issue:
   - What exact problem is solved?
   - What is the measured/estimated resolution rate, and what remains unsolved?
   - What real-world tests and verification were performed, with evidence?
   - How much complexity is introduced (files, branches, dependencies, states, and maintenance burden)?
   - How is complexity governed, and what hidden bugs or failure modes remain?
   - Does every change address the verified root cause 100%, with no unrelated scope?
   Read `.aimba/baseline_digest.md`, record the exact `origin/main` SHA, and create a clean task branch.
2. **Build and preflight:** Keep the diff within Issue scope and inspect every changed path. Run relevant local tests; verify bilingual pairing and `GOV-DOC-001`; confirm the 24 invariants and crate bijection remain intact. Before boarding/batching, compare the complete changed-path set against every candidate/open PR in the same release batch; any path overlap blocks boarding until explicitly resolved and rechecked. Never claim tests not run.
3. **Handoff and stop:** Open a PR targeting `main`. When governed bilingual documents apply, include `BILINGUAL-MANIFEST: COMPLETE`. Wait for all six required checks on the exact HEAD: `rust-workspace-test`, `BMCP conformance suite (hard gate)`, `GOV-DOC-001 structural checks`, `rt-gates`, `crate-layering`, and `Test reachability`. Then stop for three-party, six-dimension review: author/worker plus two distinct independent cold-start reviewers. Both reviewers must complete each of two consecutive rounds with zero defects/findings; any finding resets the consecutive-round count to zero. Do not self-approve, merge, or continue release actions.

## 3. Required Reading

- [Local OpenCode Launch Guide (EN)](LOCAL-OPENCODE-LAUNCH-001.en.md) and [Chinese counterpart](LOCAL-OPENCODE-LAUNCH-001.zh-CN.md)
- [PR Governance](PR-GOVERNANCE-001.md)
- [Global ChatGPT Session Contract v2 (EN)](prompts/global/chatgpt-session-contract-v2.en.md) and [ZH](prompts/global/chatgpt-session-contract-v2.zh-CN.md)
- [Gemini L0 Orchestrator Contract v1 (EN)](prompts/global/gemini-l0-orchestrator-contract-v1.en.md) and [ZH](prompts/global/gemini-l0-orchestrator-contract-v1.zh-CN.md)

## 4. Release Owner Authority

Release-level approvals come from impacted Module Owners B–I, with Security/Governance Owner I co-triggered whenever its bilateral triggers apply, plus Chief Release Owner A. Do not describe this as Module Owners A–I plus Chief A.

## 5. Manual Startup Fallback

If OpenCode does not recognize the repository-root `opencode.json` or its `instructions` array, start from the repository root and explicitly inject the bilingual guardrails and launch guide as the initial prompt:

```bash
opencode run "$(cat 14-ai-development/OPENCODE-AGENT-GUARDRAILS-001.zh-CN.md 14-ai-development/OPENCODE-AGENT-GUARDRAILS-001.en.md 14-ai-development/LOCAL-OPENCODE-LAUNCH-001.zh-CN.md)"
```

Do not proceed with implementation unless the three instruction documents have been loaded/read; if the command is unavailable, open `opencode` and paste the same concatenated contents as the first instruction message.
