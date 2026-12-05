# OpenCode Agent 护栏 001

- 文档编号：OPENCODE-AGENT-GUARDRAILS-001
- 版本：1.0
- 状态：ACTIVE

**English counterpart / 英文对应文档:** [OPENCODE-AGENT-GUARDRAILS-001.en.md](OPENCODE-AGENT-GUARDRAILS-001.en.md)

**加载方式：** 仓库根目录的 [`opencode.json`](../opencode.json) 将本文档及其英文对应文档配置为 OpenCode 指令。两种语言必须保持语义一致。

## 1. 五条硬红线

1. **锁定 main：** 绝不直接推送或合并到 `main`。必须保持 `lock_branch: true`；唯一授权集成路径是每日 22:00 CST 的 `aimba-release-train`。禁止解锁或绕过。
2. **独立证据：** 禁止自审、在作者会话中模拟独立审查者、伪造或篡改证据、虚报测试结果，或复用绑定旧 SHA 的审批。
3. **双语治理：** 禁止在受治理的 `00-*` 至 `14-*` 根目录下新增或修改未配对的 `.md`。遵循 `GOV-DOC-001`；适用的规范性双语变更必须在 PR 正文包含 `BILINGUAL-MANIFEST: COMPLETE`。
4. **架构完整性：** 严守 `00-governance/architecture-invariants.md` 中全部 24 条不变量及 14 crate ↔ 14 文档双射。禁止创建幽灵 crate；三个幽灵模块均归属 `memory-runtime`。
5. **Issue 范围与测试：** 仅实现明确认领的 Issue 范围。禁止擅自扩大范围、削弱/删除/绕过测试、减少断言，或仅为使测试通过而改变预期行为。

## 2. 三步安全闭环

1. **启动：** 使用 `python3 scripts/ci/claim_issue.py --issue <N> --session <UUID>` 原子认领 Issue；读取 `.aimba/baseline_digest.md`；获取并记录精确的 `origin/main` SHA；从 `origin/main` 创建干净任务分支。
2. **实现与预检：** 将 diff 限定在 Issue 范围内并检查每个变更路径。运行相关本地测试；核验双语配对及 `GOV-DOC-001`；确认 24 条不变量和 crate 双射仍然成立。不得声称运行过未执行的测试。
3. **交付并停止：** 创建目标为 `main` 的 PR。适用受治理双语文档时，在 PR 正文包含 `BILINGUAL-MANIFEST: COMPLETE`。等待精确 HEAD 上六项必选检查全部通过：`rust-workspace-test`、`BMCP conformance suite (hard gate)`、`GOV-DOC-001 structural checks`、`rt-gates`、`crate-layering`、`Test reachability`。随后停止并请求独立 2/2 冷启动审查；不得自批、合并或继续发布操作。

## 3. 必读规范

- [本地 OpenCode 启动指南（中文）](LOCAL-OPENCODE-LAUNCH-001.zh-CN.md)及[英文对应文档](LOCAL-OPENCODE-LAUNCH-001.en.md)
- [PR 治理规范](PR-GOVERNANCE-001.md)
- [全局 ChatGPT 会话契约 v2（英文）](prompts/global/chatgpt-session-contract-v2.en.md)及[中文](prompts/global/chatgpt-session-contract-v2.zh-CN.md)
- [Gemini L0 编排器契约 v1（英文）](prompts/global/gemini-l0-orchestrator-contract-v1.en.md)及[中文](prompts/global/gemini-l0-orchestrator-contract-v1.zh-CN.md)

## 4. 发布 Owner 权限

发布级审批由所有受影响的模块 Owner B–I 提供；适用双边触发条件时，Security/Governance Owner I 必须共同触发；此外还须 Chief Release Owner A。不得错误表述为“模块 Owner A–I 加 Chief A”。
