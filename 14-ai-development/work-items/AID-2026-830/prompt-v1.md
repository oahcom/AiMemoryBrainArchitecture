You are a subagent spawned by another session.
Windows PowerShell，禁止 WSL。仓库 `D:\code\AiMemoryBrainArchitecture`，token `D:\code\_aimb\.ghtok`（REST 配额可能为 0，GraphQL 充足）。**独立 CI 工具修复 PR，不得混入 authz 功能代码。**

## Owner 裁决（`D:\code\chatgpt-session-ops\scripts\accounts\acct3\replies\reply-6b0ce1c9-145330.md`）
- Q1 要求：为 `scripts/render_work_item_index.py` 增加 **`--prune`** 与相应测试；**prune 只允许删除没有对应 work-item 目录的行**，不得删除有效目录的登记行；
- Q2 = B：与 claim 脚本修复（#2189）**保持两个独立 PR**，不许合并。

## 已确认的问题
`render()` 只做增量：收集现有行 → 算 `missing`（有目录无行）→ 追加；`missing` 为空即 `return text`。**它从不删除"有行无目录"的行**，`--check` 也发现不了。实际后果：main 的 `INDEX.md:525` 残留一行 `AID-2026-823`（该目录不存在，是改号成 828 的遗留），`--check` 仍返回 0，只有 `check_repository_hygiene.py` 抓到了。

## 任务
1. 从最新 `origin/main` 起分支 `fix/2026-12-02-render-index-prune`。
2. 改 `scripts/render_work_item_index.py`：
   - 新增 `--prune` 开关（与 `--write` 组合使用；`--prune` 单独出现时的行为请选择最保守的一种并在 PR 里说明）；
   - prune 语义严格限定：**只删除 ID 不在现有 work-item 目录集合中的行**；对合法目录的行**绝不删除**；不重排、不改格式、不动表头；
   - 默认（不带 `--prune`）行为**完全不变**，`--check` 语义也不变（`--check` 仍只报缺失）。
   - 建议加安全阀：若探测到的待删行数超过某个阈值（例如 >5），拒绝执行并报错退出，避免误删。
3. 补测试（放 `scripts/ci/tests/` 既有测试文件或新建，遵循仓库既有 pytest 风格），至少 4 条：
   - 有目录无行 → 现有行为（追加），不带 `--prune` 时不变；
   - 有行无目录 → 带 `--prune` 删除该行；
   - 合法行（有目录有行）→ 带 `--prune` 时**不被删除**；
   - 待删行数超阈值 → 拒绝执行并返回非零。
4. 验证：
```
python -X utf8 -m pytest scripts/ci/tests -k render -q
python -X utf8 scripts/render_work_item_index.py --check
python -X utf8 scripts/ci/check_test_reachability.py
```
5. AID 登记：用 **`AID-2026-830`**（先 `git ls-remote origin "refs/heads/aid-claims/AID-2026-830"` 与 `git grep "AID-2026-830" origin/main` 双检；被占则顺延 831/832/834…）。目录 `14-ai-development/work-items/AID-2026-830/` 需含 `manifest.yaml`、`session-evidence.md`、`prompt-v1.md`（**本任务书原文逐字**，注明来源"实际下发给子代理的任务书"，并保留"ChatGPT 会话侧原始裁决请求 NOT_AVAILABLE"）。然后 `render_work_item_index.py --write`。
6. 提交 + push + 开 PR（base `main`）。标题 `fix(ci): add --prune to the work-item index renderer (AID-2026-830)`；正文含 `## Summary`（说明幻影行问题、渲染器无 prune、`--check` 检测不到）、`## Verification`（真实输出）、`## Breaking change`（无：默认行为不变）、`## Relation`（与 #2189 独立，不合并）、末尾三行 `Work Item ID: <AID>` / `AI-assisted work: YES` / `Session evidence reference(s): ...`；仓库路径全放 ``` 围栏。
7. claim：`python -X utf8 scripts/ci/claim_work_item.py --id <AID> --pull-request <PR号>`（`$env:GITHUB_TOKEN` = `.ghtok` 内容）。**已知该脚本会间歇性 `IncompleteRead` 或 `HTTP 403`（配额）**：最多重试 10 次，每次间隔 5–10 秒；若连续 403 说明配额耗尽，等待配额重置（用 `GET /rate_limit` 看 `core.reset`）后再试，最多等 6 分钟。把最终结果如实写进回报。
8. GraphQL 读 PR 的 `mergeable` 与 `statusCheckRollup`。

## 边界
只改 `scripts/render_work_item_index.py` 与它的测试、以及自己的 work item 目录；不碰 `crates/`、不改其它脚本、不 merge、不 force push、不碰别人 PR。

## 回报（≤12 行）
实际 AID、PR 号与 URL、新 head、`--prune` 的安全阀设计（阈值与拒绝行为）、四条测试名与结果、默认行为是否零变化（给证据）、`--check` 语义是否未变、claim 结果（含重试次数）、mergeable 与红项归因。
