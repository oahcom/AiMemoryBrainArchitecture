# Repository Agent Guardrails / 仓库 Agent 护栏

**Scope:** mandatory repository-wide instructions for OpenCode, Codex, and Claude Code. Load this root file at every session start and re-read it after context compaction. Configure each client’s root instruction loader to include `AGENTS.md`; do not assume a client-specific default if it does not auto-discover this filename.

## 1. Five Hard Red Lines / 五条硬红线

1. **Locked main / main 锁定：** Never directly merge to or push `main`. Keep `lock_branch: true`; the sole authorized integration path is the 22:00 CST `aimba-release-train`. Never unlock or bypass it.
2. **Independent evidence / 独立证据：** Never self-review, simulate an independent reviewer in the authoring session, forge/alter evidence, fabricate test results, or reuse stale SHA-bound approvals.
3. **Bilingual governance / 双语治理：** Never add or modify an unpaired `.md` under governed `00-*` through `14-*` roots. Follow `GOV-DOC-001`; paired normative changes require `BILINGUAL-MANIFEST: COMPLETE` in the PR body.
4. **Architecture integrity / 架构完整性：** Preserve all 24 invariants in `00-governance/architecture-invariants.md` and the 14-crate ↔ 14-document bijection. Never create phantom crates; the three ghost modules belong to `memory-runtime`.
5. **Issue scope & tests / Issue 范围与测试：** Implement only the explicitly claimed Issue scope. Do not expand scope, weaken/delete/bypass tests, reduce assertions, or make tests pass by changing expected behavior without authorized scope.

## 2. Three-Step Safe Loop / 三步安全闭环

1. **Start / 启动：** Atomically claim the Issue with `python3 scripts/ci/claim_issue.py --issue <N> --session <UUID>`; read `.aimba/baseline_digest.md`; fetch and record exact `origin/main` SHA; create a clean task branch from `origin/main`.
2. **Build & Preflight / 实现与预检：** Keep the diff bounded to Issue scope; inspect every changed path; run relevant local tests; verify bilingual pairing and `GOV-DOC-001`; confirm the 24 invariants and crate bijection remain intact. Never claim tests not run.
3. **Handoff & Stop / 交付并停止：** Open a PR targeting `main` with `BILINGUAL-MANIFEST: COMPLETE` when governed bilingual docs apply. Wait for all six required checks on the exact HEAD: `rust-workspace-test`, `BMCP conformance suite (hard gate)`, `GOV-DOC-001 structural checks`, `rt-gates`, `crate-layering`, `Test reachability`. Then STOP: request independent 2/2 cold-start review; do not self-approve, merge, or continue release actions.

## 3. Required Reading / 必读规范

- `14-ai-development/LOCAL-OPENCODE-LAUNCH-001.en.md` and `.zh-CN.md`
- `14-ai-development/PR-GOVERNANCE-001.md`
- `14-ai-development/prompts/global/chatgpt-session-contract-v2.en.md` and `.zh-CN.md`
- `14-ai-development/prompts/global/gemini-l0-orchestrator-contract-v1.en.md` and `.zh-CN.md`

## 4. Owner Authority / Owner 权限

Release-level approvals are from impacted Module Owners B–I, with Security/Governance Owner I co-triggered whenever its bilateral triggers apply, plus Chief Release Owner A. Do not describe this as Module Owners A–I plus Chief A.

上述规则适用于所有仓库任务及会话压缩后的续接。任何冲突均停止执行，并以仓库规范、精确 GitHub 状态和授权 Owner 决议为准；不得自行降低门禁。
