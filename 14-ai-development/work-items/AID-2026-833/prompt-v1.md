You are a subagent spawned by another session.
Windows PowerShell，禁止 WSL。仓库 `D:\code\AiMemoryBrainArchitecture`，token `D:\code\_aimb\.ghtok`。**这是一个独立的 CI 脚本修复 PR**，不得把 authz 功能代码混进来。

## Owner 裁决（原文 `D:\code\chatgpt-session-ops\scripts\accounts\acct3\replies\reply-6b0ce1c9-131131.md`）
**Q1 = B**：给 `scripts/ci/claim_work_item_id.py` 的 `base_tree_entries()` 加**本地 Git 兜底**——REST 读取失败时改用 `git ls-tree -r --name-only <base_sha>`；必须校验目标 commit/tree 对象存在，取不到本地对象时**明确失败**，不得返回不完整结果或静默跳过文件。`_blob_text()` 仍可用 REST，但读取失败必须明确报错，不能把截断内容当完整 blob。
这是独立 CI 脚本修复，**需要单独 PR**，不得塞进任何 authz 功能 PR。

## 已复现的故障（不要重新排查）
`GET /git/trees/{sha}?recursive=1` 的 ~1.0MB 响应在本机链路稳定截断，6/6 次都在 ~981KB 处抛 `http.client.IncompleteRead`：
```
File "scripts/ci/claim_work_item_id.py", line 344, in base_tree_entries
  status, data = api.call("GET", api.repo_path(f"/git/trees/{tree_sha}?recursive=1"))
http.client.IncompleteRead: IncompleteRead(981463 bytes read, 28940 more expected)
```
配额充足（core 938 / graphql 4964），不是限流。

## 任务
1. 从最新 `origin/main` 起新分支 `fix/2026-12-02-claim-tree-local-git-fallback`。
2. 按裁决改 `scripts/ci/claim_work_item_id.py`：
   - `base_tree_entries()` 增加本地 git 兜底（`git ls-tree -r --name-only <base_sha>`，需在仓库根执行；`base_sha` 必须能被 `git cat-file -e <sha>^{commit}` 校验，否则明确报错退出）；
   - `_blob_text()` 读取失败明确报错（不得返回截断内容）；
   - **不要**改 claim 语义、record 格式、ref 命名、`render_record()` 输出；**不要**改其它脚本。
3. 补测试：仓库 `scripts/ci/tests/` 下有既有测试（例如 `test_check_claim_authority_drift.py` 之类）。请为该兜底加至少 2 条测试：① REST 失败 + 本地对象存在 → 返回完整条目；② 本地对象缺失 → 明确失败（不是空 dict）。若测试框架需要 mock `api.call`，按既有测试的写法来。
4. 验证：
```
python -X utf8 -m pytest scripts/ci/tests -k claim -q
python -X utf8 scripts/ci/check_test_reachability.py
```
（若该检查要求新测试文件被 workflow 引用，按仓库既有规则处理并说明。）
5. 用**修好后的脚本**给自己这个 PR 做 claim：AID 用 `AID-2026-833`（先 `git ls-remote origin "refs/heads/aid-claims/AID-2026-833"` 与 `git grep "AID-2026-833" origin/main` 双检，被占则顺延 834、835…，**避开 828–832**）。work item 目录 `14-ai-development/work-items/AID-2026-833/` 需含 `manifest.yaml`、`session-evidence.md`、`prompt-v1.md`（`prompt-v1.md` = **本任务书原文逐字**，不得润色；session-evidence 里注明"来源：实际下发给子代理的任务书；ChatGPT 会话侧原始裁决请求 NOT_AVAILABLE"）。然后 `python -X utf8 scripts/render_work_item_index.py --write`。
6. 开 PR（base `main`），标题 `fix(ci): fall back to local git when the recursive tree response is truncated (AID-2026-833)`；正文含 `## Summary`、`## Verification`（真实测试输出）、`## Breaking change`（写"无"）、末尾三行 `Work Item ID: <AID>` / `AI-assisted work: YES` / `Session evidence reference(s): 14-ai-development/work-items/<AID>/session-evidence.md`；**仓库路径全放进 ``` 围栏**。
7. 用修好的脚本跑 `claim_work_item.py --id <AID> --pull-request <PR号>`（`$env:GITHUB_TOKEN` = `.ghtok` 内容）。这是**自举验证**：如果修好后仍然截断，说明兜底没生效，必须继续修到成功为止（最多 3 轮）。
8. GraphQL 读 PR 的 `mergeable` 与 `statusCheckRollup`，红项归因。

## 边界
只改 `scripts/ci/claim_work_item_id.py` 与它的测试、以及自己的 work item 目录；**不要**碰 `crates/`；不改其它脚本；不 merge、不 force push、不碰别人分支与 PR；禁止 sleep/轮询超过 3 次。

## 回报（≤12 行）
实际 AID、PR 号与 URL、新 head、改了哪些行（函数级）、两条测试名与结果、claim 是否成功（这是核心判据）、`test_reachability` 结论、mergeable 与红项归因、遗留问题。
