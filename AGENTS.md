# Repository Agent Guardrails / 仓库 Agent 护栏

**Scope:** mandatory repository-wide instructions for OpenCode, Codex, and Claude Code. Load this root file at every session start and re-read it after context compaction. Configure each client’s root instruction loader to include `AGENTS.md`; do not assume a client-specific default if it does not auto-discover this filename.
**适用范围：** 本文件是 OpenCode、Codex、Claude Code 的全仓强制指令。每次会话启动时加载，并在上下文压缩后重新读取。若客户端不会自动发现此文件，必须配置其根指令加载器显式载入 `AGENTS.md`。

## 1. Five Hard Red Lines / 五条硬红线

1. **Locked main / main 锁定：** Never directly merge to or push `main`. Keep `lock_branch: true`; the sole authorized integration path is the 22:00 CST `aimba-release-train`. Never unlock or bypass it.
   **禁止直推直合：** 绝不直接推送或合并到 `main`。必须保持 `lock_branch: true`；唯一授权集成路径是每日 22:00 CST 的 `aimba-release-train`。禁止解锁或绕过。
2. **Independent evidence / 独立证据：** Never self-review, simulate an independent reviewer in the authoring session, forge/alter evidence, fabricate test results, or reuse stale SHA-bound approvals.
   **独立证据：** 禁止自审、在作者会话中模拟独立审查、伪造/篡改证据、虚报测试结果，或复用绑定旧 SHA 的审批。
3. **Bilingual governance / 双语治理：** Never add or modify an unpaired `.md` under governed `00-*` through `14-*` roots. Follow `GOV-DOC-001`; paired normative changes require `BILINGUAL-MANIFEST: COMPLETE` in the PR body.
   **双语治理：** 禁止在受控的 `00-*` 至 `14-*` 根目录新增或修改未配对的 `.md`。遵循 `GOV-DOC-001`；规范性双语变更必须在 PR 正文标注 `BILINGUAL-MANIFEST: COMPLETE`。
4. **Architecture integrity / 架构完整性：** Preserve all 24 invariants in `00-governance/architecture-invariants.md` and the 14-crate ↔ 14-document bijection. Never create phantom crates; the three ghost modules belong to `memory-runtime`.
   **架构完整性：** 严守 `00-governance/architecture-invariants.md` 的全部 24 条不变量及 14 crate ↔ 14 文档双射。禁止创建幽灵 crate；三个幽灵模块均归属 `memory-runtime`。
5. **Issue scope & tests / Issue 范围与测试：** Implement only the explicitly claimed Issue scope. Do not expand scope, weaken/delete/bypass tests, reduce assertions, or make tests pass by changing expected behavior without authorized scope.
   **Issue 范围与测试：** 仅实现已明确认领的 Issue 范围。未经授权不得扩大范围、削弱/删除/绕过测试、减少断言，或通过篡改预期行为使测试通过。

## 2. Three-Step Safe Loop / 三步安全闭环

1. **Start / 启动：** Atomically claim the Issue with `python3 scripts/ci/claim_issue.py --issue <N> --session <UUID>`; read `.aimba/baseline_digest.md`; fetch and record exact `origin/main` SHA; create a clean task branch from `origin/main`.
   **启动：** 使用上述脚本原子认领 Issue；读取 `.aimba/baseline_digest.md`；获取并记录精确的 `origin/main` SHA；从 `origin/main` 创建干净任务分支。
2. **Build & Preflight / 实现与预检：** Keep the diff bounded to Issue scope; inspect every changed path; run relevant local tests; verify bilingual pairing and `GOV-DOC-001`; confirm the 24 invariants and crate bijection remain intact. Never claim tests not run.
   **实现与预检：** 将 diff 限定在 Issue 范围内并逐一检查变更路径；运行相关本地测试；核验双语配对及 `GOV-DOC-001`；确认 24 条不变量和 crate 双射未被破坏。不得声称运行过未执行的测试。
3. **Handoff & Stop / 交付并停止：** Open a PR targeting `main` with `BILINGUAL-MANIFEST: COMPLETE` when governed bilingual docs apply. Wait for all six required checks on the exact HEAD: `rust-workspace-test`, `BMCP conformance suite (hard gate)`, `GOV-DOC-001 structural checks`, `rt-gates`, `crate-layering`, `Test reachability`. Then STOP: request independent 2/2 cold-start review; do not self-approve, merge, or continue release actions.
   **交付并停止：** 创建目标为 `main` 的 PR；适用受控双语文档时在正文写入 `BILINGUAL-MANIFEST: COMPLETE`。等待精确 HEAD 上六项检查全部通过：`rust-workspace-test`、`BMCP conformance suite (hard gate)`、`GOV-DOC-001 structural checks`、`rt-gates`、`crate-layering`、`Test reachability`。随后必须停止并请求独立 2/2 冷启动审查；不得自批、合并或继续发布操作。

## 3. Required Reading / 必读规范

- `14-ai-development/LOCAL-OPENCODE-LAUNCH-001.en.md` and `.zh-CN.md`
- `14-ai-development/PR-GOVERNANCE-001.md`
- `14-ai-development/prompts/global/chatgpt-session-contract-v2.en.md` and `.zh-CN.md`
- `14-ai-development/prompts/global/gemini-l0-orchestrator-contract-v1.en.md` and `.zh-CN.md`

## 4. Owner Authority / Owner 权限

Release-level approvals are from impacted Module Owners B–I, with Security/Governance Owner I co-triggered whenever its bilateral triggers apply, plus Chief Release Owner A. Do not describe this as Module Owners A–I plus Chief A.
发布级审批由所有受影响的模块 Owner B–I 提供；适用双边触发条件时，Security/Governance Owner I 必须共同触发；此外还须 Chief Release Owner A。不得错误表述为“模块 Owner A–I 加 Chief A”。

上述规则适用于所有仓库任务及会话压缩后的续接。任何冲突均停止执行，并以仓库规范、精确 GitHub 状态和授权 Owner 决议为准；不得自行降低门禁。
