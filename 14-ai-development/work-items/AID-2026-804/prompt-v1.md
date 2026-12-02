You are a subagent spawned by another session.
Windows PowerShell，禁止 WSL。仓库 `D:\code\AiMemoryBrainArchitecture`，token `D:\code\_aimb\.ghtok`。**一个 CI 工具修复 PR，不碰 `crates/`。**

## 问题（已实测，勿重复排查）
`scripts/ci/claim_work_item_id.py` 的 `_blob_text()` **只走 REST**：`GET /git/blobs/{sha}`。而 `check_id_absent_from_tree()` 会对 base tree 里**每一个** `TREE_MANIFEST_RE` 匹配的 `manifest.yaml` 加 `INDEX.md` 逐个取 blob，用 `ThreadPoolExecutor(max_workers=8)` 并发——当前约 **350–400 个 blob / 每次 claim**。

两个后果，今天都真实发生了：
1. **间歇性失败**：`http.client.IncompleteRead(510885 bytes read, 5297 more expected)`、`RemoteDisconnected: Remote end closed connection without response`。`--id AID-2026-838 --pull-request 2341` **连续 4 次 exit 2 失败**（其中一次明确落在 `GET /git/blobs/23b514342562da477195e1caa85e524389b5e727`）。
2. **烧光 REST core**：5000/小时被 claim 打穿多次，期间所有 PR 创建与 claim 全部 403。

`base_tree_entries()` 已经有本地兜底 `_local_tree_entries()`（`git ls-tree -r <base_sha>`，由 `#2189` 合入），**但 blob 读取没有**，所以本地兜底省下的请求又被 blob 打回去了。

## 修复（已在本机验证有效，请照此实现）
在 `scripts/ci/claim_work_item_id.py` 增加本地 blob 读取，**优先本地、API 兜底**，与既有 `_local_tree_entries` 的失败语义对齐（本地缺失是 `ApiError`，再回落远端）：

```python
def _local_blob_text(blob_sha: str, repo_root: str) -> str:
    probe = subprocess.run(["git", "cat-file", "-e", f"{blob_sha}^{{blob}}"],
                           cwd=repo_root, capture_output=True, text=True)
    if probe.returncode != 0:
        raise ApiError(f"blob {blob_sha} is not present in the local repository at {repo_root}")
    read = subprocess.run(["git", "cat-file", "blob", blob_sha],
                          cwd=repo_root, capture_output=True)
    if read.returncode != 0:
        detail = read.stderr.decode("utf-8", "replace").strip()
        raise ApiError(f"git cat-file blob {blob_sha} failed in {repo_root}: {detail}")
    return read.stdout.decode("utf-8", "replace")
```

`_blob_text(api, blob_sha, repo_root=None)` 先试 `_local_blob_text(blob_sha, repo_root or os.getcwd())`，失败再走原来的 REST 逻辑（**原有的 base64 encoding 校验、`validate=True` 解码、错误文案全部保留，不要删**）。

**正确性论证必须写进代码注释与 PR 正文**：git blob 是内容寻址的，本地对象与 API 返回的字节**必然一致**，所以占用判定不依赖谁提供字节；本地缺失才回落远端（覆盖"这个 checkout 从没 fetch 过该 base commit"的情况）。

## 硬约束
- **不得放宽任何判定语义**：`ID_ALREADY_PRESENT_IN_BASE_TREE` 的三路信号（canonical manifest 路径 / 某 manifest 声明该 id / INDEX 已登记）一条都不许弱化。
- 不得吞掉 `ApiError`：本地失败不能静默当成"blob 不存在"。本地读失败 → 回落远端；远端也失败 → 抛出，claim 不进行。
- 不碰 `crates/`、不改 claim 的 CLI 参数、不改 record 格式与 ref 命名。

## 测试（≥5，加在 `scripts/ci/` 下与现有测试同风格）
1. 本地对象存在 → **不发起任何 HTTP 请求**（用假 api 对象计数断言 `api.call` 调用次数为 0），内容与 `git cat-file` 一致；
2. 本地对象不存在 → **恰好回落到远端一次**，且返回远端内容；
3. 远端返回非 base64 / `encoding != "base64"` → 仍按原逻辑报错（回归保护）；
4. 本地 blob 含非 ASCII（中文/emoji）→ 正确按 UTF-8 解码，不 mojibake；
5. `check_id_absent_from_tree` 端到端：对一个**已存在**的 AID 仍能判 `ID_ALREADY_PRESENT_IN_BASE_TREE`（用真实 base tree，证明兜底没削弱判定）。

## 验证
```
python -X utf8 -m pytest scripts/ci/ -k "claim" -q
python -X utf8 scripts/ci/claim_work_item.py --help
```
并**实测一次真实 claim**证明它不再 IncompleteRead：用一个明显未占用的号，对**任意一个已存在的 PR** 跑：
```
$env:GITHUB_TOKEN=(Get-Content D:\code\_aimb\.ghtok -Raw).Trim()
python -X utf8 scripts/ci/claim_work_item.py --id <本PR自己的AID> --pull-request <本PR号>
```
（先建 PR 再 claim，这与正常流程一致。）

## 交付
- 从最新 `origin/main` 起分支 `fix/2026-12-02-claim-local-blob-fallback`。
- AID：`git ls-remote origin "refs/heads/aid-claims/AID-2026-8*"` + `git grep "AID-2026-8" origin/main` 双检取最小空闲号（**避开 803/826/829/830/833/834/835/836/837/838**）。目录含 `manifest.yaml`（**必须有 `session_reference_status`**）、`session-evidence.md`、`prompt-v1.md`（本任务书逐字）。
- `render_work_item_index.py --write` → 提交 → push（**严禁 force push**）→ 开 PR（REST 目前可用，core 约 4000）。
- 标题 `fix(ci): read claim manifests from the local object database before the REST blob API (AID-2026-8XX)`。
- 正文：`## Summary`（含 350–400 blob/次 与 IncompleteRead 实测证据）、`## Why local is sound`（内容寻址论证）、`## Verification`（真实输出，含那次真实 claim）、`## Breaking change`（无）、`## Not claimed`（"未改变任何占用判定语义"）、`## Related issue(s)`（`NONE` + 空映射表头）、三行 trailer（代码块外）；仓库路径全放 ``` 围栏。
- 若 PR 出现 `CONFLICTING`：`git merge origin/main`（**不要 rebase、不要 force push**），`INDEX.md` 冲突按「取 `origin/main` 版本 + 重跑 `render_work_item_index.py --write`」解决，再 push。

## 回报（≤10 行）
AID、PR 号与 URL、head、改动的函数与行数、5 条测试各自的说法与结果、真实 claim 的输出（证明无 IncompleteRead）、`api.call` 请求数从多少降到多少、clippy/fmt 是否需要（纯 Python 说明即可）、mergeable 与红项归因。
