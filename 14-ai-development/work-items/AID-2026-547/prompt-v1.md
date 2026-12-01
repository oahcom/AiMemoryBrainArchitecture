---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# 任务 E+F：required-context audit 的 fail-closed 修复（INCOMPLETE 不得变绿 + App 身份绑定）

## 环境
- Windows PowerShell，**禁止 WSL**（不得 wsl / wsl.exe / 裸 bash）。
- 仓库 `D:\code\AiMemoryBrainArchitecture`，token `D:\code\_aimb\.ghtok`，**自建独立 worktree**。
- REST 配额常年 403：优先 GraphQL；写操作做完就停。
- **不要用 `python -c "..."` 跑带引号的代码**，写成 `.py` 文件再运行；落盘用 python `open(...,encoding="utf-8")`。

## 背景（已裁定，不要重新论证）
main `3d39fdedb` 上这个门禁**在配额耗尽时是绿的**：

- `scripts/ci/check_required_context_execution.py` 判定层没问题（`verdict=INCOMPLETE`、exit 2）。
- **但 `.github/workflows/required-context-audit.yml` L57-60 把 exit 2 转成 `::notice::` + `exit 0`** → job 绿。
- `--all-open` 路径更糟：L976-989 恒 `return 0`，`worst` 只写 stderr。
- 线上实测：最近 60 次运行 38 failure / 22 success，抽查 4 次 success 的审计步骤全是 `Verdict: INCOMPLETE / Reason: not-yet-scheduled`（head 年龄门槛 600s 而 workflow 在 synchronize 瞬间跑）。**成功 = 没审计。**
- `--expected-app-id` 在 checker 里存在（L517-526、CLI L890-895），但 **workflow 从不传**，线上是惰性能力。

## 必须先看：有一条并行 lane 正在用"删测试"的方式让它变绿

分支 `fix/2026-12-01-required-context-audit-selfcheck`（head `21a81bd1b`）的改法是：

- 把 `test_cli_all_open_preserves_full_audit_and_exit_aggregation` 改名为 `..._reports_every_pull_request_without_failing`；
- 把断言 `assertEqual(exit_code, 2)` 改成 `assertEqual(exit_code, 0)`；
- **整段删除 `AllOpenAggregationTests`**（含 `test_per_pull_request_verdicts_are_reported_not_fatal`、`test_unlistable_open_pull_requests_is_incomplete`）。

**这是把 bug 写进测试，不是修 bug。** 裁决明确："不能只把最坏结果打印到 stderr，然后无条件 `return 0`"。

你的做法必须是**反向**的：保留并加强这些测试，让 `--all-open` 真的聚合。**不得删除或弱化任何现有测试**。

## 要实现的三件事

### 1. checker 的 `--all-open` 真实聚合
- 必须聚合所有 PR 的实际 verdict，而不是恒 `return 0`。
- 判定优先级建议：任一 `FAILED`/`ABSENT`/`STALE` → 非零；任一 `INCOMPLETE` 且原因为 `api-error` → exit 2；仅 `not-yet-scheduled`/`pending` → 有界等待后仍不确定则 exit 2。
- 退出码语义与 `EXIT_CODES` 保持一致，不要发明新码。

### 2. workflow 的 INCOMPLETE 按原因分类（不得一律 notice）

| checker 结果 | workflow 行为 | 能否算审计通过 |
|---|---|---|
| `PASS` | 成功 | 是 |
| `api-error` | **失败**，保留诊断 | 否 |
| `not-yet-scheduled` | 有界等待/重试；超期仍不确定 → **失败** | 否 |
| `pending` | 同上 | 否 |
| 其他 `INCOMPLETE` | 失败（除非有经批准的独立非阻断语义） | 否 |

`not-yet-scheduled` 可以是暂时状态，但**不能被记成一次成功审计**。

### 3. `--expected-app-id` 接线（安全修复，不是范围扩张）
- workflow 必须显式传入 `--expected-app-id`。
- **App ID 来自受控的仓库/工作流配置，不能从待审计 PR 的输入取得。**
- 配置缺失、格式错误、无法确认 App 身份 → `INCOMPLETE` 或明确失败，**绝不退化成"不校验 App"**。
- 若仓库里已有可信的 app id 来源（例如某个 config 文件或既有 workflow 的 `--expected-app-id` 值），复用它并在 PR body 里注明出处；找不到就**停下来回报**，不要自己编一个 id。

## 测试（一条都不能少）
1. `--all-open`：任一 PR `FAILED` → 非零（恢复原来的聚合断言）。
2. `--all-open`：列表本身失败 → exit 2。
3. `--all-open`：全部 `not-yet-scheduled` → 不能返回 0（超期后）。
4. workflow 语义：`api-error` 不被转成成功。
5. `--expected-app-id`：正确 id 匹配通过。
6. `--expected-app-id`：**不同 App 的同名 check 不得通过**。
7. `--expected-app-id`：缺配置 → 不能静默关闭校验（fail-closed）。
8. `--expected-app-id`：PR 侧提供的恶意/错误配置不能覆盖可信预期值。
9. 回归：现有全部测试仍通过，**没有任何一条被删除或放宽**。

## 自己的 PR 怎么过门禁
- 顺序：建分支 → 先开 Draft PR → `claim_work_item.py --id <AID> --pull-request <N> --issue <Issue>` → 再推实现。
- AID 申请前先 `git ls-remote` 看最新已占用编号（有并行代理）。
- Issue 创建时就要写 `AI-assisted work: YES` + evidence 路径（temporal check 自 2026-12-01T00:00:00Z 已生效）。

## 绝对禁止
- 不删除、不改弱任何现有测试。
- 不碰 `check_work_item_uniqueness.py` / claim / binding 相关文件（并行 lane 在做）。
- 不碰 `red-required-merges`。
- 不把 `INCOMPLETE` 当 PASS，不缩小审计覆盖面。
- 不采纳 `fix/2026-12-01-required-context-audit-selfcheck` 的测试改动。

## 回报
- 分支、head、PR 号
- `--all-open` 聚合的新退出码矩阵
- workflow 分类实现方式（哪几行、怎么区分 reason）
- `--expected-app-id` 的可信来源出处
- 9 条测试实际输出 + 证明"没有删除任何测试"的 diff 证据
- 未做/做不了的部分与原因
