# 本地 OpenCode / Agent 启动与上车指南（每日 22:00 CST 发布列车）

- 指南编号：AI-PROMPT-LOCAL-LAUNCH-001
- 版本：2.0
- 状态：ACTIVE

**English counterpart / 英文对应文档：** [LOCAL-OPENCODE-LAUNCH-001.en.md](LOCAL-OPENCODE-LAUNCH-001.en.md)

## 1. 自动加载与入口认领

1. OpenCode 从仓库根目录 `opencode.json` 自动加载三份护栏；若相对路径未生效，按照 `OPENCODE-AGENT-GUARDRAILS-001` 的手动回退说明注入。
2. 原子认领目标 Issue，并以 Fail-Open 模式同步基线：
   ```bash
   python3 scripts/ci/claim_issue.py --issue <N> --session <UUID>
   ```
3. 读取 `.aimba/baseline_digest.md`（若存在），核对最新 `origin/main` 基线和治理要求。
4. 创建干净分支：`git checkout -b feat/issue-<N>-<slug> origin/main`。

## 2. PR 与必选检查

1. 提交目标为 `main` 的 PR；禁止直接提交或合并至 `main`，禁止直接以 `release/*` 为目标。
2. 在最新 HEAD 上确认六项检查全绿：
   - `BMCP conformance suite (hard gate)`
   - `GOV-DOC-001 structural checks`
   - `Test reachability`
   - `rust-workspace-test`
   - `rt-gates`
   - `crate-layering`
3. 双语文档必须成对提交，PR body 标注 `BILINGUAL-MANIFEST: COMPLETE`。
4. 应用 `ready-for-release` 前，完成 worker 加两名独立冷启动 reviewer 的六维度审查，并取得连续两轮零缺陷 `APPROVE`。

## 3. 11 字段机器审查证据

三个会话 UUID 必须互不相同：`worker_session`、`reviewer_1`、`reviewer_2`。两个 reviewer 必须在 `so-mcp` 留下冷启动 `session.create` 记录。证据必须绑定当前精确 PR HEAD。

**必须将完整 `AIMBA_REVIEW_EVIDENCE` HTML 注释放入 PR Conversation comment。** `scripts/ci/release_train.py` 只扫描 `pr.comments`，PR body 不构成有效证据。

`AIMBA_REVIEW_EVIDENCE` 必须保持为单行紧凑 JSON，不得包含原始换行；回复中的换行须编码为 `\n`，回复值内部的 `-->` 必须转义。解析器要求的五个字段是 `head_sha`、`worker_session`、`reviewer_1`、`reviewer_2` 和 `verdict`；生产环境来源与回退验证所需的六个字段是 `reviewer_1_prompt_sha256`、`reviewer_2_prompt_sha256`、`reviewer_1_reply_sha256`、`reviewer_2_reply_sha256`、`reviewer_1_reply` 和 `reviewer_2_reply`。具体 JSON 模板见 `OPENCODE-AGENT-GUARDRAILS-001`。摘要必须对应真实提示词和回复；HEAD 变化必须重新审查。

## 4. 每日 22:00 CST 发布列车

- `main` 在发布列车窗口外保持锁定，禁止直接合并。
- 发布列车验证 `ready-for-release` PR 的必选检查与评论证据；不合格 PR 不得放行。
- 发布列车负责批量集成、失败二分与淘汰，并按既定治理流程完成发布和基线刷新。不得将文档描述替代实际发布状态或机器验证结果。
