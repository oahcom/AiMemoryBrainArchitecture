# OpenCode Agent 护栏 001

- 文档编号：OPENCODE-AGENT-GUARDRAILS-001
- 版本：1.1
- 状态：ACTIVE

**English counterpart / 英文对应文档:** [OPENCODE-AGENT-GUARDRAILS-001.en.md](OPENCODE-AGENT-GUARDRAILS-001.en.md)

**加载方式：** 仓库根目录的 `opencode.json` 将本文档及其英文对应文档配置为 OpenCode 指令。两种语言必须保持语义一致。

## 1. 五条硬红线

1. **锁定 main：** 绝不直接推送或合并到 `main`。必须保持 `lock_branch: true`；唯一授权集成路径是每日 22:00 CST 的 `aimba-release-train`。禁止解锁或绕过。
2. **独立证据：** 禁止自审、在作者会话中模拟独立审查者、伪造或篡改证据、虚报测试结果，或复用绑定旧 SHA 的审批。
3. **双语治理：** 禁止在受治理的 `00-*` 至 `14-*` 根目录下新增或修改未配对的 `.md`。遵循 `GOV-DOC-001`；适用的规范性双语变更必须在 PR 正文包含 `BILINGUAL-MANIFEST: COMPLETE`。
4. **架构完整性：** 严守 `00-governance/architecture-invariants.md` 中全部 24 条不变量及 14 crate ↔ 14 文档双射。禁止创建幽灵 crate；三个幽灵模块均归属 `memory-runtime`。
5. **Issue 范围与测试：** 仅实现明确认领的 Issue 范围。禁止擅自扩大范围、削弱/删除/绕过测试、减少断言，或仅为使测试通过而改变预期行为。

## 2. 三步安全闭环

1. **先建 Issue 并完成审计：** 必须在实现前创建/确认 GitHub Issue，并使用 `python3 scripts/ci/claim_issue.py --issue <N> --session <UUID>` 原子认领。编码前须在 Issue 中逐项回答六项必答工程审计：
   - 具体解决了什么问题？
   - 解决率是多少，仍有哪些未解决部分？
   - 做了哪些实战测试与验证，证据是什么？
   - 引入多少复杂度（文件、分支、依赖、状态及维护负担）？
   - 如何治理复杂度，还存在哪些隐藏 bug 或失效模式？
   - 每项改动是否 100% 针对已验证根因，且无无关范围？
   读取 `.aimba/baseline_digest.md`，记录精确的 `origin/main` SHA，并创建干净任务分支。
2. **实现与预检：** 将 diff 限定在 Issue 范围内并检查每个变更路径。运行相关本地测试；核验双语配对及 `GOV-DOC-001`；确认 24 条不变量和 crate 双射仍然成立。上车/批量处理前，必须将完整变更路径集合与同一发布批次的所有候选/开放 PR 比对；任何路径重叠都必须阻断上车，直至明确解决并重新核验。不得声称运行过未执行的测试。
3. **交付并停止：** 创建目标为 `main` 的 PR。适用受治理双语文档时，在 PR 正文包含 `BILINGUAL-MANIFEST: COMPLETE`。等待精确 HEAD 上六项必选检查全部通过：`rust-workspace-test`、`BMCP conformance suite (hard gate)`、`GOV-DOC-001 structural checks`、`rt-gates`、`crate-layering`、`Test reachability`。随后执行三方六维审查：作者/worker 加两名不同且独立冷启动的 reviewer。两名 reviewer 均须在连续两轮中完成六维审查且零缺陷/零发现；任何发现都会将连续轮次计数清零。不得自批、合并或继续发布操作。

## 3. 必读规范

- [本地 OpenCode 启动指南（中文）](LOCAL-OPENCODE-LAUNCH-001.zh-CN.md)及[英文对应文档](LOCAL-OPENCODE-LAUNCH-001.en.md)
- [PR 治理规范](PR-GOVERNANCE-001.md)
- [全局 ChatGPT 会话契约 v2（英文）](prompts/global/chatgpt-session-contract-v2.en.md)及[中文](prompts/global/chatgpt-session-contract-v2.zh-CN.md)
- [Gemini L0 编排器契约 v1（英文）](prompts/global/gemini-l0-orchestrator-contract-v1.en.md)及[中文](prompts/global/gemini-l0-orchestrator-contract-v1.zh-CN.md)

## 4. 发布 Owner 权限

发布级审批由所有受影响的模块 Owner B–I 提供；适用双边触发条件时，Security/Governance Owner I 必须共同触发；此外还须 Chief Release Owner A。不得错误表述为“模块 Owner A–I 加 Chief A”。

## 5. 手动启动兜底

若 OpenCode 不识别仓库根目录的 `opencode.json` 或其 `instructions` 数组，请在仓库根目录执行以下命令，将双语护栏与启动指南显式注入初始提示词：

```bash
opencode run "$(cat 14-ai-development/OPENCODE-AGENT-GUARDRAILS-001.zh-CN.md 14-ai-development/OPENCODE-AGENT-GUARDRAILS-001.en.md 14-ai-development/LOCAL-OPENCODE-LAUNCH-001.zh-CN.md)"
```

只有确认已加载/阅读这三份指令文档后才能开始实现；若命令不可用，则启动 `opencode`，并将同样拼接的完整内容作为第一条指令消息粘贴。
