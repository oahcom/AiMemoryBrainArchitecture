---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-12-02"
      last_verification_note: "失败步骤的 stderr 原文取自 GitHub Actions run 46857498518 的 job 日志；文件行号取自 origin/main 5958ff0382 的 worktree；check run 结论与 output.summary 取自 GitHub REST API。所有数字均为本次会话实测，无跨会话转抄。"
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - session-evidence
      - check-run-binding
      - ci-diagnosis
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Session Evidence 输入绑定步骤全 PR 失败诊断（M20-EVIDENCE-BIND）

**Status:** CANDIDATE
**基线：** `oahcom/AiMemoryBrainArchitecture` `origin/main@5958ff0382`（2026-12-02 19:04 +0800）
**诊断对象：** `.github/workflows/session-evidence.yml` 的 `validate` job 内 `Bind Session Evidence input to Check Run` 步骤
**影响面：** PR #2236 / #2240 / #2241 / #2242 / #2245 同一 job 全部 failure
**取证方式：** 只读取证 + 本机 worktree 复现；未修改 `.github/`、未修改任何脚本

---

## 0. 一句话结论

失败不是权限问题，也不是 PR body 内容问题：`scripts/ci/bind_session_evidence_input.py` 在读取当前 job 的 Check Run 时，把 GitHub 返回的 `output.summary = null` 当成非法类型抛出 `BindingError`，而该字段在 marker 被 PATCH 写入之前**必然是 null**。因此这条步骤在任何 PR 上都不可能绿，与 PR 内容无关。

---

## 1. 实际错误原文（非推测）

失败 run：`46857498518` / job `143377750125`（PR #2245，head `8eeb5543c033`，event=`pull_request`，attempt=1）。

同一 job 的 token 权限（日志开头原样输出）：

```
##[group]GITHUB_TOKEN Permissions
Checks: write
Contents: read
Issues: read
Metadata: read
PullRequests: read
##[endgroup]
```

步骤结论：

| 序号 | 步骤 | 结论 |
|---|---|---|
| #5 | `Validate session evidence` | failure（该 PR body 本身不合格，与本诊断无关） |
| #6 | `Bind the verdict to the body it judged` | success（capture 快照已写出） |
| #7 | `Ensure job summary contains a verdict` | success |
| #8 | `Bind Session Evidence input to Check Run` | failure |

失败步骤 stderr 原文：

```
Session Evidence input binding: Check Run output.summary is not a string
##[error]Process completed with exit code 1.
```

这条消息在脚本里只有一处可能抛出（`scripts/ci/bind_session_evidence_input.py:262`）。而到达该行之前，脚本已经成功完成了两轮 API 调用（`/actions/runs/{id}/attempts/{n}/jobs`、`/commits/{sha}/check-runs`）。因此：

- 不是 403，不是限流，不是"找不到 check run"；
- 也不是 `actions: read` 缺失导致的（否则错误会停在 L207 且文案为 `GitHub API GET failed: HTTP Error 403`）。

---

## 2. 代码路径与炸点

`scripts/ci/bind_session_evidence_input.py`（382 行）：

| 行号 | 作用 | 本次运行结果 |
|---|---|---|
| L198-217 | 列出当前 attempt 的 jobs，找唯一 `name == "Session Evidence"` 的 job，解析 `check_run_url` | 成功 |
| L236-257 | 按 `check_name=Session Evidence` 取 check runs，按 id+name+head_sha 唯一匹配 | 成功 |
| **L258-263** | 取 `output.summary` 并做 `isinstance(str)` 校验 | **炸点** |
| L266-274 | PATCH check run，写入 `AI-GATE-INPUT-SHA256: <digest>` | 未执行 |
| L300-313 | 6 次 × 2s 轮询读回 marker 校验 | 未执行 |
| L316-363 | `finalize` 总控：读快照 → 找 check run → 幂等 → PATCH → verify → PR body 重算比对 | 在第二步退出 |

炸点代码：

```python
output = found[0].get("output")
if not isinstance(output, dict):
    raise BindingError("Check Run output is invalid")
summary = output.get("summary", "")
if not isinstance(summary, str):
    raise BindingError("Check Run output.summary is not a string")
```

`dict.get(key, default)` 只在 key **不存在**时返回默认值。GitHub 对 Actions job 的 check run 在 summary 从未被 PATCH 过时返回 `{"summary": null}`，于是 `summary is None`，`isinstance(None, str)` 为 False，确定性抛错。

旁证：PR #2245 的 head 上 10 次重跑产生的 10 个 `Session Evidence` check run，`output.summary` 全部为 null / 长度 0。

---

## 3. 为什么这条步骤"机制上不可能绿"

1. workflow 级 `permissions`（L27-30）与 `validate` job 级 `permissions`（L113-117）都没有 `actions: read`，但 `checks: write` 存在。
2. 该步骤 `if: always()`（L493-494）无条件执行。
3. push / workflow_dispatch 下步骤内部提前 `exit 0`（L506-510，`NOT_APPLICABLE`），**根本不调用脚本**；所以 main 上的 `Session Evidence` 是绿的（实测 `main@5958ff0382` 上该 check = success），而那次运行什么也没绑定。
4. pull_request / merge_group 下必然走到 L258-263，必然读到 `summary = null`，必然失败。
5. 引入时间线：finalize 步骤与 `checks: write` 由 `d7fa32c04d`（2026-12-01，PR #2082）引入；`4ea14b1938`（2026-12-02 13:07 +0800，PR #2160）恢复 pull_request/merge_group 触发器并给 finalize 加 push 早退分支。`git log -S 'actions: read'` 对该 workflow 返回空——该文件从未声明过 `actions: read`。恢复触发器后，所有 PR 立即全部失败（#2150 05:12Z、#2200 06:24Z、#2236 09:24Z、#2245 10:07Z 起 10 次）。

结论：这不是"某个 PR 的偶发"，而是脚本在真实 API 返回形态下必然失败；只要 PR 事件触发，就必红。

---

## 4. 权限事实：`actions: read` 缺失，但不是本次根因

- workflow 级（L27-30）：`contents: read` / `pull-requests: read` / `issues: read`。
- `validate` job 级（L113-117）：`contents: read` / `pull-requests: read` / `issues: read` / `checks: write`（job 级**覆盖**workflow 级，不合并）。
- 日志中的 `GITHUB_TOKEN Permissions` 与上述一致，确实没有 Actions 读权限。
- 但本次运行的 jobs 列表调用返回 200（否则错误文案不会是 summary 类型错误）。故补 `actions: read` 对当前失败是 no-op。

它是纵深防御缺口，不是根因；把它当根因提交会得到"改了权限仍然红"的假修复。

---

## 5. 三个修法（按代价从低到高）

### 修法 A：权限调整（`actions: read`）

- 位置：`.github/workflows/session-evidence.yml` L113-117，增加 1 行 `actions: read`。
- 改动量：1 文件 / 1 行；不需要改脚本。
- 对当前错误：**无效**（no-op）。当前两轮 GET 已成功，失败发生在本地类型检查。
- 价值：消除未来 jobs API 因权限收紧而 403 的风险；与兄弟 workflow `bilingual-docs.yml` L15-19 的权限面保持一致。

### 修法 B：step 降级

三条子路径：

- B1 `continue-on-error: true`（L493 加一行）：步骤红不再拖垮 job，`Session Evidence` 会变绿。
- B2 把 binding 移出 required context：但 required context 是 job 名 `Session Evidence`，不是步骤名，因此必须改 job 结构或 ruleset。
- B3 拆独立 workflow：至少 2 个 workflow 文件 + 触发器 + required checks 重配 + 时序验证。

对当前错误：B1 只改变错误传播，不修复绑定；B2/B3 若不修脚本仍会失败，只是不再阻塞合并。

### 修法 C：修脚本逻辑

- C1（必须）：L258-263 归一化 null：

  ```python
  output = found[0].get("output")
  if not isinstance(output, dict):
      output = {}
  summary = output.get("summary")
  if summary is None:
      summary = ""
  if not isinstance(summary, str):
      raise BindingError("Check Run output.summary is not a string")
  ```

  与兄弟脚本 `bind_gov_doc_001_input.py` L413-421 的既有实现一致。必须补 `summary=null` / `output=null` / `output` 缺失 三类夹具，并保留 `summary=123`、`summary=[]` 仍然失败。
- C2：给 `request()`（L170-196）加 403/429 有界指数退避（参照 `bind_gov_doc_001_input.py` L30、L281-311）。对当前错误无直接效果，属稳健性。
- C3：去掉服务端 `check_name` 过滤（L236-240），改为拉全量 + `Link` 分页 + 本地按 head_sha+name 过滤。同样不是本次根因；兄弟脚本在 `6ab7210d17`（PR #2241，2026-12-02 17:56）里做过同样的改动，理由是"某些 token 类型/权限组合对该查询参数返回 403"。

代价排序：A（1 行）< C1（约 5 行 + 3 个夹具）< C2/C3（各约 30-60 行 + 多组夹具）< B2/B3（多文件 + 门禁重配）。

---

## 6. 掩盖风险

| 修法 | 掩盖风险 | 判定 |
|---|---|---|
| A 权限 | 低。会让人误以为"加权限就该绿"，但实际无效，反而暴露判断草率 | 可接受，但不能单独作为修复 |
| B1 `continue-on-error` | **高**。job 变绿但 marker 从未写入；`#1074` 引入的"body 变更后旧绿失效"保护静默消失，没人会知道 | 不可作为最终形态 |
| B2/B3 拆/移 | 中高。binding 异步化后，validation 已绿、binding 未完成时 PR 就可能进入合并判断，required check 的同步语义被破坏 | 需独立机制补偿才可考虑 |
| C1 null 归一化 | 低。若写成 `str(output.get("summary") or "")` 会把 `0` / `False` / `[]` 一起吞掉，扩大允许类型、掩盖真实 API 异常 | 用 `is None` 单独分支即可 |
| C2 重试 | 中。重试可能掩盖权限配置错误或配额问题，必须设上限且耗尽即失败，绝不把 403/429 转成成功 | 可接受 |
| C3 本地过滤 | 中。若为处理多匹配改成"取最新/取最大 id"，会把历史 attempt 的 check run 当成当前的，PATCH 到错误对象后 verify 也"成功"，绑定实际失效 | 必须继续 fail-closed，唯一性依据仍是当前 attempt jobs 返回的 `check_run_url` |

---

## 7. 推荐项

**最小充分修复 = C1（根因）+ 3 个 null 夹具**；**C2/C3 与 `actions: read` 作为同一 PR 内的加固项，但提交说明必须区分 "root cause fix" 与 "resilience hardening"**。

明确不做：`continue-on-error`、把 binding 移出 required context、把多匹配改成"取最新"。

验收（缺一不可）：

1. 单测：`summary=null` / `output=null` / `output` 缺失 均不再抛类型错误；`summary=123` 仍失败。
2. 真实 PR：`Session Evidence` 绿，且直接读该 head 的 check run summary，必须含 `AI-GATE-INPUT-SHA256: <64 hex>`，且该 digest 等于当前 PR body 的 SHA-256。
3. body 变更：改 PR body 但不改 head，重跑后 marker 必须更新为新 body 的 digest；旧 digest 不得继续代表新 body。
4. 重跑 attempt：同一 head 至少重跑两次，marker 必须落在当前 attempt 的 check run 上，不得覆盖历史 attempt。

---

## 8. 未决 / 需实测

- `PATCH /check-runs/{id}` 对 Actions job 的 check run 是否被 `checks: write` 完全允许：现有证据只能证明 GET 成功，PATCH 从未执行过。**需实测。**
- verify 的 6×2s 窗口是否足够覆盖 PATCH 后读一致性延迟：**需实测**（记录 0/2/4/8/12s 的实际可见时间）。
- `merge_group` 分支的完整链路（`HEAD_SHA` 语义、members manifest、check run 匹配）：**需实测**。
- `Ensure job summary contains a verdict`（#7）写的是 job summary，不是 Checks API 的 `output.summary`；实测已证明"job summary 有 verdict"并不等于"`output.summary` 非 null"。两者不是同一数据源，C1 必须独立处理 null。

---

## 9. 证据清单（可复现）

| 证据 | 取得方式 |
|---|---|
| 失败步骤 stderr 原文 | `GET /repos/oahcom/AiMemoryBrainArchitecture/actions/runs/46857498518/logs`（zip 内 `2_Session Evidence.txt`） |
| token 权限清单 | 同上，日志开头 `GITHUB_TOKEN Permissions` 分组 |
| 10 次重跑全 failure、`output.summary` 全 null | `GET /repos/.../commits/8eeb5543c033/check-runs?check_name=Session%20Evidence` |
| main 上同名 check = success | `GET /repos/.../commits/5958ff0382/check-runs` |
| 权限块与步骤定义 | `.github/workflows/session-evidence.yml` L27-30、L109-117、L493-511 |
| 炸点与调用链 | `scripts/ci/bind_session_evidence_input.py` L198-263、L266-313 |
| 引入时间线 | `git log -- .github/workflows/session-evidence.yml scripts/ci/bind_session_evidence_input.py` |
| 兄弟脚本既有修复 | `git show 6ab7210d17 -- .github/workflows/bilingual-docs.yml scripts/ci/bind_gov_doc_001_input.py` |
