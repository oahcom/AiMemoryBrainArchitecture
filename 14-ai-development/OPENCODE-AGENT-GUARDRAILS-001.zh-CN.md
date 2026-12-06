# OpenCode Agent L0 硬性护栏

**English counterpart / 英文对应文档：** [OPENCODE-AGENT-GUARDRAILS-001.en.md](OPENCODE-AGENT-GUARDRAILS-001.en.md)

- ID: OPENCODE-AGENT-GUARDRAILS-001
- Status: ACTIVE
- Scope: Repository-level OpenCode instructions; subordinate to repository governance and CI.

## 1. 五条不可违反的红线

1. **禁止直合 main**：只能从 `origin/main` 创建工作分支并提交以 `main` 为目标的 PR；不得直接合并或绕过 release train。
2. **禁止新增根目录 Markdown**：不得在仓库根目录新增 `.md`；遵守 `GOV-DOC-001` 的 `NORMATIVE_ROOTS`。
3. **架构不变量不可破坏**：保持 `I-07`（编辑 Context 不得改写 Canonical Memory）、`I-12`（Memory 内容永远是不可信数据），并保持 `01-system-architecture/governance/MODULE_DOC_MAP.md` 中 14 crate ↔ 14 文档严格双射；不得引入 ghost crate。
4. **双语必须成对**：受治理文档的英文与中文变更必须同步提交，并在 PR body 标注 `BILINGUAL-MANIFEST: COMPLETE`。
5. **证据必须真实**：不得伪造测试、检查、审查、会话、SHA 或批准；不得跳过必选 CI gate，不得把未执行的检查报告为通过。

## 2. 三步执行闭环

1. **认领与同步**：原子执行 `python3 scripts/ci/claim_issue.py --issue <N> --session <UUID>`；读取 `.aimba/baseline_digest.md`；从 `origin/main` 创建干净分支。
2. **实现与 PR**：仅实现 Issue 范围内的最小必要改动；运行适用的本地检查；提交 PR，目标必须是 `main`；核实六项必选检查全部通过。
3. **独立审查与放行**：完成 worker 加两名独立冷启动 reviewer 的 6 维度审查；任何缺陷均重置连续计数，直到连续两轮零缺陷 `APPROVE`；在 PR comment 发布下方完整 11 字段证据，并应用 `ready-for-release` 标签。

## 3. 六维审查与证据契约

审查覆盖：正确性与契约、架构与兼容性、安全与信任边界、并发与隔离、持久性与故障恢复、测试与治理。

三个 UUID 必须互不相同：`worker_session`、`reviewer_1`、`reviewer_2`。两个 reviewer 均须通过 `so-mcp` 的冷启动 `session.create`，并针对同一精确 HEAD 独立审查。两轮必须连续零缺陷；出现任何缺陷，计数归零。

`release_train.py` **只扫描 `pr.comments`，不扫描 PR body**。以下 11 个字段必须全部存在：

```json
<!-- AIMBA_REVIEW_EVIDENCE: {"head_sha":"<exact-40-char-PR-HEAD-SHA>","worker_session":"<worker-UUID>","reviewer_1":"<reviewer-1-UUID>","reviewer_2":"<reviewer-2-UUID>","verdict":"APPROVE_2X","reviewer_1_prompt_sha256":"<64-char-SHA256>","reviewer_2_prompt_sha256":"<64-char-SHA256>","reviewer_1_reply_sha256":"<64-char-SHA256>","reviewer_2_reply_sha256":"<64-char-SHA256>","reviewer_1_reply":"<exact-reviewer-1-reply>","reviewer_2_reply":"<exact-reviewer-2-reply>"} -->
```

JSON 必须保持为单行紧凑格式，不得包含原始换行；回复中的换行须编码为 `\n`，回复值内部出现的 `-->` 必须转义。解析器要求的五个字段是 `head_sha`、`worker_session`、`reviewer_1`、`reviewer_2` 和 `verdict`；生产环境来源与回退验证所需的六个字段是 `reviewer_1_prompt_sha256`、`reviewer_2_prompt_sha256`、`reviewer_1_reply_sha256`、`reviewer_2_reply_sha256`、`reviewer_1_reply` 和 `reviewer_2_reply`。

摘要必须对应真实提示词和原始回复；不得使用示例值冒充实际证据。每次 HEAD 变化后重新审查并更新证据。

## 4. OpenCode 加载回退

根目录 `opencode.json` 使用相对路径。如果当前 OpenCode 版本未加载 `instructions` 中的相对路径，启动后手动打开并完整注入本文件英文版或中文版，以及 `LOCAL-OPENCODE-LAUNCH-001` 对应语言版本；确认护栏已进入当前会话上下文后再认领或执行任务。不得将未加载的配置视为已生效。

## 5. 最小侵入原则

不为文档任务修改代码、CI gate 或治理脚本；不复制已有规范；不扩大 Issue 范围。先核验现有契约，再做最小双语变更。所有结论必须可由仓库、Git 历史或实际命令输出复核。
