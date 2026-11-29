---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-034/manifest.yaml"
        - "#1628"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "本文件声明为实际发送字节快照；原始投递正文为 230936 字节。加入 document_metadata 后的文件字节数和摘要须重新测量；发送内容的独立来源验证仍为 NOT_VERIFIED，且不证明 CI、评审或验收状态。"
    usage_status: Active
    modification_status: Modified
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
    canonical_scope: "本文件记录 AID-2026-034 实施会话实际发送的提示词字节快照及其大小、摘要和来源验证状态。"
    canonical_scope_id: "ai-development/aid-2026-034-executed-prompt-byte-snapshot"
    canonical_scope_keywords:
      - "AID-2026-034"
      - "executed-prompt"
      - "byte-snapshot"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

<!-- round 1 : N26-aid034-issue.md -->
# 下一件：把「带红 required 合并」变成可检测的事实（AID-2026-034）

`AID-2026-033` 的 PR #1616 正在收尾。现在开下一件，编号 **`AID-2026-034`**（沿用 033 的编号规则，不要自造 `AID-2026-382` 这类）。

## 已测事实（用这些，别改）

- 仓库 `oahcom/AiMemoryBrainArchitecture`，`main` 保护配置：16 条 required contexts，`enforce_admins=true`，`strict=false`。
- 2026-11-28 那场 155 分钟冻结里，解冻手段是把 `enforce_admins` 置 `false`，然后**带着红的 required 合并** #1543。合完之后没有任何地方记录「这次合并是在 required 红的情况下完成的」。
- 我抽查最近 12 次合并：**5 次**在合并时 required 里存在非 success 的结论，其中 #1543、#1550 无歧义（合并提交时间晚于该 context 的失败完成时间，且该 context 在合并后没有重新跑绿）。
- 仓库里现有的 gate 都只看「候选树对不对」，没有一条看「这次合并当时门禁是不是绿的」。所以这类合并对审计是**不可见**的。

## 这件事的根本性

`AID-2026-033` 修的是「判据用错对象」（拿绝对集当差分集）。这一件修的是「判据被绕过时没人知道」：只要 `enforce_admins` 被临时置 false，required 就形同虚设，且不留痕。没有检测器，平台层再严也只是自觉。

## 要你产出

### 1. `===ISSUE===` —— 一个完整 Issue 正文

标题：`Detect main-branch merges that landed while a required check was red (AID-2026-034)`

正文必须包含：

- **Problem**：required 可以被临时绕过；绕过不留痕；举 #1543 的时间线（12:51:56 首次红 → 15:28:11 合并 → 15:28:19 转绿）。
- **为什么现有 gate 看不见**：所有 gate 都在「候选树」上判定，没有一条读「合并当时的 check 结论」。
- **Required change**：新增检测器，判据写清楚：
  - 触发：`push` 到 `main`（以及可选的 `schedule` 复核）。
  - 数据源：GitHub REST `GET /repos/{repo}/commits/{sha}/check-runs`，取合并提交的 **first-parent** 父提交（即合并前的 main tip）上、`completed_at <= merged_at` 的每个 required context 的最后一次结论。
  - 判定：任一 required context 的最后结论不是 `success`（或该 context 在 `merged_at` 前根本没有 completed run）→ 该次合并记为 `RED_REQUIRED_MERGE`。
  - 输出：结构化行（`RED_REQUIRED_MERGE <merge_sha> <context> <conclusion> <completed_at> <merged_at>`），便于 ratchet 复用。
  - 退出码：0 无发现；1 有新发现；2 数据不可得（API 失败、token 缺、分页截断）。
  - 必须有 baseline/ratchet 语义：历史发现冻结在基线文件里，只能缩不能涨。
- **不需要 admin token 的理由**：`check-runs` 读接口对 `GITHUB_TOKEN` 的 `checks: read` 就够；不要依赖 `/protection`（那需要 Administration: read，仓库没有该 secret，实测 403）。
- **Scope / non-goals**：不改分支保护；不新增 required context；不改 `AID-2026-033` 的差分判据；不回溯改写历史提交。
- **Acceptance criteria**：至少一条用 #1543 的真实数据做正例；一条用一次正常合并做负例；一条 API 不可得时 exit 2。
- **Why this approach**：为什么不靠 `enforce_admins` 的审计日志（GitHub 不提供该事件流给普通 token）。

### 2. `===MANIFEST===` —— `AID-2026-034/manifest.yaml` 的完整内容

严格用仓库真实 schema（顶层平铺，20 个必需键 + `tracking_issue` / `prompt_*`），`documentation:` 必须至少一条在 `14-ai-development/work-items/` 之外（`C3_DOC_EXTERNAL_TO_WORK_ITEMS` 会查）。必须含 `review: PENDING`。哈希字段先写占位符 `{{PROMPT_SHA256}}` / `{{PROMPT_BLOB_SHA}}` / `{{EXEC_SHA256}}` / `{{EXEC_BYTES}}`，我会填。

### 3. `===INDEX===` —— `INDEX.md` 的一行（9 列）

### 4. `===PLAN===` —— 实现清单

要改/新增的文件、每个文件的职责、测试用例清单（含正例/负例/不可得三类）、以及「这条 gate 接在哪个 workflow 的哪个 job 上、叫什么名字、要不要成为 required」。**明确说清楚它是否应该成为 required context**，并给理由——这条我要拿去做保护配置决策。

## 硬约束

- 不要写代码，这一轮只要 Issue 正文、manifest、INDEX 行、实现清单。
- 不要引用 `AID-2026-033` 的产物当作已完成事实（PR #1616 还没合）。
- 编号一律 `AID-2026-034`。

<!-- round 2 : N27-aid034-code.md -->
# AID-2026-034 第一轮：把真实 API 数据落成代码

Issue 已建：**#1628**。你的 manifest / INDEX / 计划我已落盘。下面是**真实测量数据**，全部来自 GitHub REST，不要改动任何数字。

## 真实数据（逐字）

```text
=== PR #1543 merged_at=2026-11-28T07:28:11Z merge_commit=87e83795dbef99dff98a0d48d6fed28e3a768578
  parents=["f0843a8f38a420883921cfda96b515204967f885"]
  first_parent=f0843a8f38a420883921cfda96b515204967f885 total=15 eligible=15
    ok  success    2026-11-28T04:54:14Z BMCP conformance suite (hard gate)
    ok  success    2026-11-28T04:53:25Z BMCP protocol index (hard gate)
    ok  success    2026-11-28T04:53:30Z Bilingual docs coverage (ratchet)
    ok  success    2026-11-28T04:53:45Z GOV-DOC-002 metadata checks
    ok  success    2026-11-28T04:53:49Z Prompt-to-commit trace (ratchet)
    ok  success    2026-11-28T04:53:30Z Protection fingerprint
    RED failure    2026-11-28T04:53:56Z Repository hygiene (hard gate)
    ok  success    2026-11-28T04:53:42Z Rust clippy (hard gate)
    ok  success    2026-11-28T04:53:40Z Rust doctests (hard gate)
    ok  success    2026-11-28T04:53:37Z Rust format (hard gate)
    ok  success    2026-11-28T04:53:27Z Schema non-empty audit (hard gate)
    RED failure    2026-11-28T04:53:31Z Session identity ratchet
    ok  success    2026-11-28T04:53:47Z Work Item manifest schema (read-only baseline)
    ok  success    2026-11-28T04:53:38Z Work Item registry validator (hard gate)
    ok  success    2026-11-28T04:53:27Z audit
=== PR #1550 merged_at=2026-11-28T07:28:16Z merge_commit=0194920a0b5e9c297d5baf92b236741386260404
  parents=["87e83795dbef99dff98a0d48d6fed28e3a768578"]
  first_parent=87e83795dbef99dff98a0d48d6fed28e3a768578 total=15 eligible=0
```

关键事实：

- **#1543** 合并时，first-parent `f0843a8f` 上 `Repository hygiene (hard gate)` 的最后一次 completed run 是 **failure**（04:53:56Z，早于 merged_at 3.5 小时），且合并后 8 秒（07:28:19Z）才转绿。这正是「带红 required 合并」。
- **#1550** 在 #1543 合并后 **5 秒**（07:28:16Z）合并，其 first-parent `87e83795` 上**没有任何** completed run（eligible=0）。所以它对每一个 required context 都是 `MISSING`。
- `Session identity ratchet` 当时也是 failure，但它**不在** 16 条 required 内，基线里不得把它当作 required 红记录（否则会与「required」语义混淆）。检测器只对 inventory 里列出的 context 判定。
- 当时的 required 16 条（逐字，来自 2026-11-28T17:39 抓取的 branch protection）：

```text
GOV-DOC-001 structural checks
Branch freshness vs base
audit
GOV-DOC-002 metadata checks
BMCP protocol index (hard gate)
BMCP conformance suite (hard gate)
Schema non-empty audit (hard gate)
Bilingual docs coverage (ratchet)
Rust clippy (hard gate)
Repository hygiene (hard gate)
Rust format (hard gate)
Rust doctests (hard gate)
Session Evidence
Session Evidence self-test (base)
Session Evidence self-test (head)
rust-workspace-test
```

## 这一轮要产出的文件（全部整文件，用 `===FILE===` 包裹）

按你自己写的计划：

1. `scripts/ci/config/main-required-contexts.json`
   - 结构：`{"schema_version": "1", "inventories": [{"effective_from": "...", "effective_until": null, "contexts": [...16 项...], "source": "..."}]}`
   - `effective_from` 用 `2026-11-28T00:00:00Z`（这是我能证明的最早观测点之前的安全下界）；`effective_until: null`。
   - 加一个 `note` 字段说明这是观测快照，不是 GitHub 的权威声明。

2. `scripts/ci/baselines/red-required-merges.txt`
   - 逐行结构化的历史 finding，只收录上面数据能直接证明的：
     - `RED_REQUIRED_MERGE 87e83795dbef99dff98a0d48d6fed28e3a768578 Repository hygiene (hard gate) failure 2026-11-28T04:53:56Z 2026-11-28T07:28:11Z`
     - #1550 的 16 条 `MISSING`：每条 `RED_REQUIRED_MERGE 0194920a0b5e9c297d5baf92b236741386260404 <context> MISSING MISSING 2026-11-28T07:28:16Z`
   - 文件头用 `#` 注释说明生成来源与「只能缩不能涨」。
   - 排序必须确定性（按 merge sha、再按 context 字典序）。

3. `scripts/ci/check_red_required_merges.py`
   - CLI：`--repo`（默认 `oahcom/AiMemoryBrainArchitecture`）、`--baseline`（默认上面那个）、`--since`（默认 30 天前）、`--limit`（默认 200）、`--token-env`（默认 `GITHUB_TOKEN`）、`--format`（`text`|`schema`）。
   - 必须复用仓库已有的 `scripts/ci/failure_set_diff.py` 原语做集合差分，不要另造一套。
   - 输出行：`RED_REQUIRED_MERGE <merge_sha> <context> <conclusion> <completed_at|MISSING> <merged_at>`，`MISSING` 时 `completed_at` 位置写 `MISSING`。
   - 退出码：0 / 1 / 2，语义按计划第 4 节。
   - 任何 API 不可得（缺 token、403、5xx、分页 total_count 不匹配）→ exit 2，不得静默当 0。
   - 不要依赖 `/branches/main/protection`（实测 403）。

4. `scripts/ci/test_check_red_required_merges.py`
   - 覆盖计划第 5 节那张表里的**每一条**。用注入式 API 桩（依赖注入或模块级 fetch 函数替换），不要在测试里打真网。
   - 至少 18 个测试。
   - 必须有一个测试断言：**#1543 的 07:28:19Z 绿 run 不能覆盖 07:28:11Z 合并时的 failure**（这是整个判据的核心）。

5. `.github/workflows/red-required-merges.yml`
   - job name **`Audit red required merges`**（会显示在 checks 里）。
   - `on: push: branches: [main]` + `schedule: cron`（每日一次）+ `workflow_dispatch`。
   - `permissions: contents: read, checks: read, pull-requests: read`。
   - 步骤：自检测试 → 跑检测器 → 把结构化输出贴进 step summary。
   - **不要**把任何东西加到 branch protection；不要复用 `Repository hygiene (hard gate)` 这个名字。

6. `===EDIT=== scripts/ci/gate_ratchet.py`
   - 在 `BASELINES` 里注册 `red-required-merges`。给出逐字 FIND / REPLACE。先告诉我 `BASELINES` 现在的实际形态你看不到——所以这一条改成：**给我需要插入的完整字典条目文本**，并说明它应该插在哪个已有条目的前后（用你从仓库其它地方推断的键名）。我会自己找位置落盘。

## 硬约束

- 不要重发 `scripts/ci/check_manifest_blob_pins.py`、`repository-hygiene.yml`、`failure_set_diff.py`。
- 所有 Python 用 3.12 语法，不引入第三方依赖（只用标准库 `urllib`、`json`、`argparse`）。
- 不要写 BOM；文件统一 LF。
- 数字与上面数据一致，不一致就是错。

<!-- round 3 : N28-aid034-resolve.md -->
# 裁定：你的质疑正确，但根因不在 missing 语义，而在「锚点选错了」

你问的那 6 个 context 是否通过 legacy commit status 完成了检查——**不是**。`legacy_state=pending legacy_total=0 statuses=[]`，两条提交上都没有任何 legacy status。

真正的原因是：我在上一轮给你的数据用的是 **merge commit 的 first-parent**（也就是合并前的 main 基线提交）。PR 专属的检查（`Session Evidence`、`Session Evidence self-test (base/head)`、`rust-workspace-test`、`GOV-DOC-001 structural checks`、`Branch freshness vs base`）**从来不会在 base 提交上跑**，只在 PR head 上跑。所以 first-parent 上"缺 6 个"是我给的锚点错误造成的伪影，不是真实 finding。

**正确锚点：`pull_request.head.sha`。** 这就是 GitHub 在合并时刻评估 required checks 所看的那棵提交。不是 merge commit，不是 first-parent。

## 用正确锚点重测的真实数据（逐字，不要改）

```text
=== PR #1543 merged_at=2026-11-28T07:28:11Z head=a1f43fb71db07a99f94de639ee909b8a1310e991 base=f0843a8f38a420883921cfda96b515204967f885
  [HEAD] sha=a1f43fb71db07a99f94de639ee909b8a1310e991 total=24 eligible_ctx=20
    missing=0 []
    red=1 [('Repository hygiene (hard gate)', 'failure', '2026-11-28T06:23:05Z')]
    legacy_state=pending legacy_total=0 statuses=[]
  [FIRSTPARENT] sha=f0843a8f38a420883921cfda96b515204967f885 total=15 eligible_ctx=15
    missing=6 ['GOV-DOC-001 structural checks', 'Branch freshness vs base', 'Session Evidence', 'Session Evidence self-test (base)', 'Session Evidence self-test (head)', 'rust-workspace-test']
    red=1 [('Repository hygiene (hard gate)', 'failure', '2026-11-28T04:53:56Z')]
    legacy_state=pending legacy_total=0 statuses=[]
=== PR #1550 merged_at=2026-11-28T07:28:16Z head=6a7b72cd0e18fbba639d7da74ff7bf84c48baddd base=f0843a8f38a420883921cfda96b515204967f885
  [HEAD] sha=6a7b72cd0e18fbba639d7da74ff7bf84c48baddd total=24 eligible_ctx=20
    missing=0 []
    red=1 [('Repository hygiene (hard gate)', 'failure', '2026-11-28T06:27:59Z')]
    legacy_state=pending legacy_total=0 statuses=[]
  [FIRSTPARENT] sha=87e83795dbef99dff98a0d48d6fed28e3a768578 total=15 eligible_ctx=0
    missing=16 ['GOV-DOC-001 structural checks', 'Branch freshness vs base', 'audit', 'GOV-DOC-002 metadata checks', 'BMCP protocol index (hard gate)', 'BMCP conformance suite (hard gate)', 'Schema non-empty audit (hard gate)', 'Bilingual docs coverage (ratchet)', 'Rust clippy (hard gate)', 'Repository hygiene (hard gate)', 'Rust format (hard gate)', 'Rust doctests (hard gate)', 'Session Evidence', 'Session Evidence self-test (base)', 'Session Evidence self-test (head)', 'rust-workspace-test']
    red=0 []
    legacy_state=pending legacy_total=0 statuses=[]
```

`Repository hygiene (hard gate)` 在两个 head 上各只有**一次** run：

```text
PR #1543 head=a1f43fb71db07a99f94de639ee909b8a1310e991
  id=140890834306 status=completed concl=failure started=2026-11-28T06:22:40Z completed=2026-11-28T06:23:05Z
PR #1550 head=6a7b72cd0e18fbba639d7da74ff7bf84c48baddd
  id=140892007392 status=completed concl=failure started=2026-11-28T06:27:35Z completed=2026-11-28T06:27:59Z
```

head 上 24 个 check run、20 个不同 name，16 个 required context **全部存在**，无 MISSING。

## 因此结论

1. **锚点改为 `pr.head.sha`**，`MISSING` 只在 head 上确实没有该 context 的 completed run 时产生。
2. **历史 baseline 只有 2 条**，都是 `Repository hygiene (hard gate)`：
   - `RED_REQUIRED_MERGE a1f43fb71db07a99f94de639ee909b8a1310e991 Repository hygiene (hard gate) failure 2026-11-28T06:23:05Z 2026-11-28T07:28:11Z`
   - `RED_REQUIRED_MERGE 6a7b72cd0e18fbba639d7da74ff7bf84c48baddd Repository hygiene (hard gate) failure 2026-11-28T06:27:59Z 2026-11-28T07:28:16Z`
   
   注意这里的 merge sha 用 **merge_commit_sha**（`87e83795…` / `0194920a…`）还是 head sha？你定，但必须在 baseline 文件头写明，且检测器输出与 baseline 必须用同一个字段。我建议用 `merge_commit_sha` 作为记录键（它是 main 上的真实提交，可直接 `git log` 核对），`head sha` 只作为内部解析锚点、可选输出为第五列。

3. 我在上一轮说"#1543 合并后 8 秒转绿"是错的——那是 first-parent `f0843a8f` 上 `Repository hygiene` 在 07:28:19Z 出现的**新** run（由后续 main push 触发），不是同一个 head 的 run。但"合并后补跑的绿 run 不能回溯覆盖合并时刻的红"这条判据仍然必须存在，只是要用**合成 fixture** 来测，不能拿 #1543 当例证。

## 现在请产出（整文件，用 `===FILE===` 包裹，不要省略）

1. `scripts/ci/config/main-required-contexts.json`
2. `scripts/ci/baselines/red-required-merges.txt`（2 条）
3. `scripts/ci/check_red_required_merges.py`（锚点 = head sha；复用 `scripts/ci/failure_set_diff.py`；`--diff-base` 语义与 AID-2026-033 一致）
4. `scripts/ci/test_check_red_required_merges.py`（≥18 个注入式测试，含「合并后补跑绿 run 不覆盖」的合成用例，含「head 上缺 context → MISSING」的合成用例）
5. `.github/workflows/red-required-merges.yml`
6. 一段 `gate_ratchet.py` 的插入文本。**实测 `BASELINES` 现在是这 5 行**：

```python
BASELINES = {
    "manifest-blob-pins": "scripts/ci/baselines/manifest-blob-pins.txt",
    "manifest-blob-pins-unresolved": (
        "scripts/ci/baselines/manifest-blob-pins-unresolved.txt"
    ),
    "bilingual-docs": "scripts/ci/baselines/bilingual-docs.txt",
    "manifest-base-pointers": "scripts/ci/baselines/manifest-base-pointers.txt",
}
```

请给出**完整替换后的 `BASELINES` 字典**（不是 diff 片段），插入位置你自己定。

7. 一条要贴到 Issue #1628 的**更正评论**（markdown，说明锚点从 first-parent 改为 head sha，以及为什么）。

## 硬约束

- 不重发 `check_manifest_blob_pins.py` / `repository-hygiene.yml` / `failure_set_diff.py`。
- Python 3.12，仅标准库，无 BOM，LF。
- 所有数字与上面逐字一致。
- 不要再问确认问题，直接出文件。

<!-- round 4 : N29-aid034-fix.md -->
# AID-2026-034 第二轮：两个实测缺陷，请出完整修复文件

本地已落盘并跑通：`test_check_red_required_merges.py` **32 passed**。真实 GitHub API 联调暴露两个缺陷。

## 缺陷 1：非 Incomplete 异常逃逸，退出码变 1 且打 traceback

```text
  File "D:\code\wt-034\scripts\ci\check_red_required_merges.py", line 517, in main
    candidate = scan(api, inventories, since, args.limit)
  File "D:\code\wt-034\scripts\ci\check_red_required_merges.py", line 407, in scan
    for pr in api.merged_pull_requests(since, limit):
  File "D:\code\wt-034\scripts\ci\check_red_required_merges.py", line 271, in merged_pull_requests
    payload, _ = self.request(url)
  File "D:\code\wt-034\scripts\ci\check_red_required_merges.py", line 208, in request
    body = response.read()
  File "C:\...\Python312\Lib\http\client.py", line 495, in read
    s = self._safe_read(self.length)
  File "C:\...\Python312\Lib\http\client.py", line 642, in _safe_read
    raise IncompleteRead(data, amt-len(data))
http.client.IncompleteRead: IncompleteRead(780141 bytes read, 35212 more expected)
```

`http.client.IncompleteRead`、`ConnectionResetError`、`ssl.SSLError`、`TimeoutError` 等必须被 `request()` 捕获并转成 `Incomplete`，走 exit 2。

## 缺陷 2：`total_count` 严格相等断言在生产上误报

```text
INCOMPLETE: GitHub API pagination count mismatch: expected 99, received 100
```

`GET /commits/{sha}/check-runs` 的 `total_count` 在活跃仓库上会在两次请求之间变化（新 run 落库）。要求 `received == total_count` 会让检测器在真实仓库上永久 exit 2。

正确做法：按 `page=1..N` 逐页取，直到拿到**短页**（`len < per_page`）或空页为止；`total_count` 只作下界校验——**收完后 `received < total_count` 才判 `Incomplete`**，`received > total_count` 允许（并发新增）。

## 要求

输出 **`scripts/ci/check_red_required_merges.py` 的完整文件**（不是 diff，不是片段），只改这两处语义，其余保持你上一轮交付的内容不变，特别是：

- 锚点仍是 `pull_request.head.sha`
- 记录键仍是 `merge_commit_sha + context + conclusion`
- `--diff-base` 仍 fail-closed
- 退出码 0/1/2 语义不变
- 不新增第三方依赖，Python 3.12，无 BOM，LF

同时输出 **`scripts/ci/test_check_red_required_merges.py` 的完整文件**，在上轮 32 个测试基础上补：

1. `IncompleteRead` 从 `request()` 抛出时被转成 `Incomplete`（断言异常类型）。
2. 分页 `received > total_count` 不判错、正常返回。
3. 分页 `received < total_count`（真的少了）判 `Incomplete`。
4. 多页拼接（3 页，第 3 页为短页）后上下文齐全。

用 `===FILE===` 包裹每个文件，第一行写路径。

<!-- round 5 : N30-aid034-tie.md -->
# 缺陷 3：同一 context 在同一个 completed_at 上有多个 run，当前判 ambiguous 直接 exit 2

真实数据（PR #1619，head `a36ed99939f414cd7e85cdb19799b0f3c2c2c649`，merged_at `2026-11-29T06:13:33Z`）：

```text
  name='Work Item manifest schema (read-only baseline)' id=141251583087 concl=success completed=2026-11-29T06:03:28Z started=2026-11-29T06:02:58Z app=github-actions
  name='Work Item manifest schema (read-only baseline)' id=141248808570 concl=success completed=2026-11-29T06:03:28Z started=2026-11-29T06:02:58Z app=github-actions
```

两个 run：不同 `id`，`completed_at` 与 `started_at` **完全相同**，结论相同。当前实现判 `INCOMPLETE: PR #1619 has ambiguous latest runs for context ...`，exit 2。这会让检测器在活跃仓库上永久红。

## 判定规则修正

同一 context 的候选集 = `completed_at <= merged_at` 的所有 completed run。

1. 取最大 `completed_at`。
2. 在该 `completed_at` 上若有多条 run：
   - 若它们的 `conclusion` **全部相同** → 结论确定，取其中 `id` 最大的一条作为代表（稳定、确定、可复现）。
   - 若 `conclusion` **不同** → 才判 `Incomplete`（真实歧义）。
3. `completed_at` 缺失或 run 未 completed → 不进入候选集。

顺带：诊断文本里 context 名末尾多了一个换行（`'Work Item manifest schema (read-only baseline)\n'`），说明 context 名被原样带入了格式化；用 `!r` 输出，不要拼接原始字符串。

## 输出

只输出 **`scripts/ci/check_red_required_merges.py` 完整文件** + **`scripts/ci/test_check_red_required_merges.py` 完整文件**。

新增测试（在现有 37 个之上）：

1. 同一 `completed_at` 两条同结论 run → 不报错，取 `id` 最大者。
2. 同一 `completed_at` 两条不同结论 run → `Incomplete`。
3. `id` 最大的那条是红、另一条绿且同时间戳同结论不成立 → 覆盖上面的歧义分支；再单独测「同结论时取 id 最大」选到的是 id 最大的那条（用不同 conclusion 无法测，就用不同 id + 同 conclusion，断言选中的 id）。

其余语义全部保持不变：锚点 `head.sha`、记录键 `merge_commit_sha + context + conclusion`、`--diff-base` fail-closed、退出码 0/1/2、标准库、无 BOM、LF。

<!-- round 6 : N31-aid034-cli.md -->
# 缺陷 4 + CLI 漂移：请出最终一致的 checker / test / workflow

## A. CLI 漂移（必须修，否则 workflow 直接崩）

你最新一版的 argparse 是：

```text
--repository --days --since --until --required-contexts --baseline --diff-base --commit --token
```

但你自己给的 workflow 调用是：

```text
python3 scripts/ci/check_red_required_merges.py \
  --repo "${GITHUB_REPOSITORY}" \
  --since "2026-11-28T00:00:00Z" \
  --limit 200 \
  --baseline scripts/ci/baselines/red-required-merges.txt \
  --format text
```

实测报错：

```text
check_red_required_merges.py: error: unrecognized arguments: --limit 400 --format schema
```

**统一到 workflow 的调用面**，checker 必须支持：

```text
--repo            (默认 oahcom/AiMemoryBrainArchitecture；--repository 作为别名保留亦可)
--since           ISO8601，必填
--until           ISO8601，可选（默认 now）
--limit           int，默认 200，上限校验 ≥1
--baseline        路径，默认 scripts/ci/baselines/red-required-merges.txt
--required-contexts  路径，默认 scripts/ci/config/main-required-contexts.json
--format          text|schema，默认 text
--diff-base       fail-closed（保持现状）
--commit          仅与 --diff-base 搭配
--token-env       默认 GITHUB_TOKEN
```

`--days` 可以保留作为 `--since` 缺省时的兜底，但 `--since` 给定时必须优先。

## B. 测试 fixture 与 PER_PAGE 不一致（1 failed）

```text
FAILED test_check_red_required_merges.py::PaginationTests::test_three_pages_stop_on_short_third_page
check_red_required_merges.Incomplete: GitHub API pagination incomplete: received 2 items but total_count lower bound is 5
```

用例造了 3 页（2 + 2 + 1 条），但 `PER_PAGE = 100`，第一页 2 条就是短页，循环立刻结束，`received=2 < total_count=5` 判 Incomplete。**用例本身错**：短页判定必须基于真实 `PER_PAGE`。请改成用 `PER_PAGE` 构造（第一页 `PER_PAGE` 条、第二页 `PER_PAGE` 条、第三页 1 条，`total_count = 2*PER_PAGE + 1`），或把 `PER_PAGE` 做成可注入常量并在用例里设成 2。

## C. 传输层瞬时失败必须重试（实测在本机稳定复现）

```text
INCOMPLETE: GitHub API response was incomplete or transport failed: IncompleteRead(733155 bytes read, 52561 more expected)
```

单次 `IncompleteRead` 就让整个审计 exit 2。活跃仓库上这是常态噪声。

要求：`request()` 对**传输层**失败做有界重试——`IncompleteRead`、`ConnectionResetError`、`TimeoutError`、`ssl.SSLError`、HTTP 5xx——最多 **3 次尝试**，退避 1s / 2s，第 3 次仍失败才抛 `Incomplete`。

**不得重试**：401、403、404、422（这些是确定性失败，立即 `Incomplete`）。

## 输出

三个完整文件，用 `===FILE===` 包裹，第一行写路径：

1. `scripts/ci/check_red_required_merges.py`
2. `scripts/ci/test_check_red_required_merges.py`（在现有 43 个基础上补：CLI 参数兼容性、`--limit` 校验、重试 3 次后抛 Incomplete、401 不重试）
3. `.github/workflows/red-required-merges.yml`（若 CLI 统一后无需改动，就原样重发一份，保证与 checker 匹配）

不变项：锚点 `head.sha`；记录键 `merge_commit_sha + context + conclusion`；同 `completed_at` 同结论取 `id` 最大；`--diff-base` fail-closed；退出码 0/1/2；标准库；无 BOM；LF。

<!-- round 7 : N32-aid034-files.md -->
# 现状三份文件（逐字），请按 N31 要求统一并输出完整替换文件

下面的内容是我本机工作树的逐字拷贝，不需要你去 GitHub 读取。请只按我上一轮列出的 A/B/C 三项修改，**保留全部现有测试**（当前 43 个，其中 1 个因 PER_PAGE fixture 错误而失败）。

## 1. `scripts/ci/check_red_required_merges.py`

````python
#!/usr/bin/env python3
"""Detect required check runs that were red when a PR was merged into main.

Exit codes:
  0: no new findings
  1: one or more new findings
  2: evidence is incomplete or ambiguous
"""
from __future__ import annotations

import argparse
import datetime as dt
import http.client
import json
import os
import re
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any, Iterable

from failure_set_diff import (
    Failure,
    FailureSetError,
    compare_failure_sets,
    make_failure_key,
)


API_ROOT = "https://api.github.com"
DEFAULT_REPOSITORY = "oahcom/AiMemoryBrainArchitecture"
DEFAULT_WINDOW_DAYS = 30
PER_PAGE = 100
CHECKER = "red-required-merges"
VIOLATION_TYPE = "RED_REQUIRED_MERGE"

REQUIRED_CONTEXTS = (
    "GOV-DOC-001 structural checks",
    "Branch freshness vs base",
    "audit",
    "GOV-DOC-002 metadata checks",
    "BMCP protocol index (hard gate)",
    "BMCP conformance suite (hard gate)",
    "Schema non-empty audit (hard gate)",
    "Bilingual docs coverage (ratchet)",
    "Rust clippy (hard gate)",
    "Repository hygiene (hard gate)",
    "Rust format (hard gate)",
    "Rust doctests (hard gate)",
    "Session Evidence",
    "Session Evidence self-test (base)",
    "Session Evidence self-test (head)",
    "rust-workspace-test",
)

SHA_RE = re.compile(r"^[0-9a-f]{40}$")


class Incomplete(Exception):
    """Raised when the evidence cannot support a trustworthy verdict."""


def parse_timestamp(value: str) -> dt.datetime:
    if not isinstance(value, str) or not value:
        raise Incomplete(f"invalid timestamp: {value!r}")
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise Incomplete(f"invalid timestamp: {value!r}") from exc
    if parsed.tzinfo is None:
        raise Incomplete(f"timestamp has no timezone: {value!r}")
    return parsed.astimezone(dt.timezone.utc)


def utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def isoformat_z(value: dt.datetime) -> str:
    return value.astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")


@dataclass(frozen=True)
class CheckRun:
    name: str
    run_id: int
    status: str
    conclusion: str | None
    started_at: str | None
    completed_at: str | None

    @classmethod
    def from_api(cls, item: dict[str, Any]) -> "CheckRun":
        try:
            name = item["name"]
            run_id = item["id"]
            status = item["status"]
        except (KeyError, TypeError) as exc:
            raise Incomplete(f"malformed check run: {item!r}") from exc

        if not isinstance(name, str):
            raise Incomplete(f"check run has invalid name: {item!r}")
        if not isinstance(run_id, int) or isinstance(run_id, bool):
            raise Incomplete(f"check run has invalid id: {item!r}")
        if not isinstance(status, str):
            raise Incomplete(f"check run has invalid status: {item!r}")

        conclusion = item.get("conclusion")
        started_at = item.get("started_at")
        completed_at = item.get("completed_at")

        if conclusion is not None and not isinstance(conclusion, str):
            raise Incomplete(f"check run has invalid conclusion: {item!r}")
        if started_at is not None and not isinstance(started_at, str):
            raise Incomplete(f"check run has invalid started_at: {item!r}")
        if completed_at is not None and not isinstance(completed_at, str):
            raise Incomplete(f"check run has invalid completed_at: {item!r}")

        return cls(
            name=name,
            run_id=run_id,
            status=status,
            conclusion=conclusion,
            started_at=started_at,
            completed_at=completed_at,
        )


@dataclass(frozen=True)
class Finding:
    merge_sha: str
    head_sha: str
    context: str
    conclusion: str
    completed_at: str
    merged_at: str

    def render(self) -> str:
        return (
            f"{VIOLATION_TYPE} {self.merge_sha} {self.context} "
            f"{self.conclusion} {self.completed_at} {self.merged_at}"
        )

    def as_failure(self) -> Failure:
        return Failure(
            key=make_failure_key(
                CHECKER,
                VIOLATION_TYPE,
                self.merge_sha,
                self.context,
                self.conclusion,
            ),
            evidence={
                "head_sha": self.head_sha,
                "completed_at": self.completed_at,
                "merged_at": self.merged_at,
            },
        )


class GitHubAPI:
    def __init__(
        self,
        token: str,
        repository: str = DEFAULT_REPOSITORY,
        timeout: float = 30.0,
    ) -> None:
        if not token:
            raise Incomplete("GITHUB_TOKEN is missing")
        if "/" not in repository:
            raise Incomplete(f"invalid repository: {repository!r}")
        self.token = token
        self.repository = repository
        self.timeout = timeout

    def request(self, url: str) -> dict[str, Any]:
        request = urllib.request.Request(
            url,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {self.token}",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "check-red-required-merges",
            },
        )

        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                raw = response.read()
        except urllib.error.HTTPError as exc:
            try:
                body = exc.read().decode("utf-8", errors="replace")
            except (
                http.client.HTTPException,
                ConnectionError,
                ssl.SSLError,
                TimeoutError,
                OSError,
            ) as read_exc:
                raise Incomplete(
                    f"GitHub API error response could not be read "
                    f"(HTTP {exc.code}): {read_exc}"
                ) from read_exc
            if exc.code in (401, 403, 404, 429) or exc.code >= 500:
                raise Incomplete(
                    f"GitHub API returned HTTP {exc.code}: {body[:500]}"
                ) from exc
            raise Incomplete(
                f"GitHub API request failed with HTTP {exc.code}: {body[:500]}"
            ) from exc
        except (
            http.client.HTTPException,
            ConnectionError,
            ssl.SSLError,
            TimeoutError,
            OSError,
        ) as exc:
            # Includes IncompleteRead raised by response.read(), connection
            # resets, TLS failures and socket timeouts. These are incomplete
            # evidence, not unhandled program errors.
            raise Incomplete(
                f"GitHub API response was incomplete or transport failed: {exc}"
            ) from exc

        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise Incomplete(f"GitHub API returned invalid JSON for {url}") from exc
        if not isinstance(payload, dict):
            raise Incomplete(f"GitHub API returned a non-object JSON payload: {url}")
        return payload

    @staticmethod
    def _items(payload: dict[str, Any], url: str) -> tuple[list[Any], int]:
        collection = None
        for key in ("check_runs", "items", "pulls"):
            if key in payload:
                collection = payload[key]
                break
        if not isinstance(collection, list):
            raise Incomplete(f"GitHub API response has no item list: {url}")

        total_count = payload.get("total_count")
        if (
            not isinstance(total_count, int)
            or isinstance(total_count, bool)
            or total_count < 0
        ):
            raise Incomplete(f"GitHub API response has invalid total_count: {url}")
        return collection, total_count

    def paginated(self, url: str) -> list[dict[str, Any]]:
        """Read pages until a short page; total_count is only a lower bound.

        GitHub results may grow between page requests. Receiving more than the
        first page's total_count is valid; receiving fewer is incomplete.
        """
        parsed = urllib.parse.urlparse(url)
        query = urllib.parse.parse_qs(parsed.query, keep_blank_values=True)
        query["per_page"] = [str(PER_PAGE)]
        query["page"] = ["1"]
        page_url = urllib.parse.urlunparse(
            parsed._replace(query=urllib.parse.urlencode(query, doseq=True))
        )

        received: list[dict[str, Any]] = []
        expected_total: int | None = None
        page_number = 1

        while True:
            payload = self.request(page_url)
            items, total_count = self._items(payload, page_url)

            if expected_total is None:
                expected_total = total_count

            for item in items:
                if not isinstance(item, dict):
                    raise Incomplete(
                        f"GitHub API page {page_number} contains a malformed item"
                    )
                received.append(item)

            if len(items) < PER_PAGE:
                break

            page_number += 1
            next_query = dict(query)
            next_query["page"] = [str(page_number)]
            page_url = urllib.parse.urlunparse(
                parsed._replace(
                    query=urllib.parse.urlencode(next_query, doseq=True)
                )
            )

        assert expected_total is not None
        if len(received) < expected_total:
            raise Incomplete(
                "GitHub API pagination incomplete: "
                f"received {len(received)} items but total_count lower bound "
                f"is {expected_total}"
            )
        return received

    def merged_pull_requests(
        self,
        since: dt.datetime,
        until: dt.datetime,
    ) -> list[dict[str, Any]]:
        query = (
            f"repo:{self.repository} is:pr is:merged "
            f"merged:>={since.date().isoformat()} "
            f"merged:<={until.date().isoformat()}"
        )
        url = f"{API_ROOT}/search/issues?{urllib.parse.urlencode({'q': query})}"
        items = self.paginated(url)
        pulls: list[dict[str, Any]] = []

        for item in items:
            number = item.get("number")
            if not isinstance(number, int):
                raise Incomplete(f"search result has invalid PR number: {item!r}")
            detail = self.request(
                f"{API_ROOT}/repos/{self.repository}/pulls/{number}"
            )
            pulls.append(detail)

        return pulls

    def check_runs_for_head(self, head_sha: str) -> list[dict[str, Any]]:
        if not SHA_RE.fullmatch(head_sha):
            raise Incomplete(f"invalid PR head SHA: {head_sha!r}")
        url = (
            f"{API_ROOT}/repos/{self.repository}/commits/"
            f"{head_sha}/check-runs"
        )
        return self.paginated(url)


def _required_contexts(path: str | None) -> tuple[str, ...]:
    if path is None:
        return REQUIRED_CONTEXTS

    try:
        with open(path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise Incomplete(f"cannot read required-context inventory: {exc}") from exc

    if not isinstance(payload, dict):
        raise Incomplete("required-context inventory must be a JSON object")
    contexts = payload.get("contexts")
    if not isinstance(contexts, list) or not contexts:
        raise Incomplete("required-context inventory has no non-empty contexts list")
    if any(not isinstance(item, str) or not item.strip() for item in contexts):
        raise Incomplete("required-context inventory contains an invalid context")
    if len(set(contexts)) != len(contexts):
        raise Incomplete("required-context inventory contains duplicate contexts")
    return tuple(contexts)


def _pr_fields(pull: dict[str, Any]) -> tuple[int, str, str, dt.datetime]:
    number = pull.get("number")
    merge_sha = pull.get("merge_commit_sha")
    head = pull.get("head")
    merged_at_value = pull.get("merged_at")

    if not isinstance(number, int):
        raise Incomplete(f"PR has invalid number: {pull!r}")
    if not isinstance(merge_sha, str) or not SHA_RE.fullmatch(merge_sha):
        raise Incomplete(f"PR #{number} has invalid merge_commit_sha")
    if not isinstance(head, dict):
        raise Incomplete(f"PR #{number} has no head object")
    head_sha = head.get("sha")
    if not isinstance(head_sha, str) or not SHA_RE.fullmatch(head_sha):
        raise Incomplete(f"PR #{number} has invalid head.sha")
    merged_at = parse_timestamp(merged_at_value)
    return number, merge_sha, head_sha, merged_at


def select_latest_runs(
    runs: Iterable[CheckRun],
    merged_at: dt.datetime,
) -> dict[str, CheckRun]:
    """Select the latest eligible run per context deterministically.

    Only completed runs with a valid completed_at no later than merge time
    participate. For a tied latest timestamp, equal conclusions are resolved
    by choosing the greatest run ID. Different conclusions remain ambiguous.
    """
    candidates: dict[str, list[tuple[dt.datetime, CheckRun]]] = {}

    for run in runs:
        if run.status != "completed":
            continue
        if run.completed_at is None:
            continue

        completed_at = parse_timestamp(run.completed_at)
        if completed_at > merged_at:
            continue
        if run.conclusion is None:
            raise Incomplete(
                f"completed run has no conclusion for context {run.name!r}"
            )

        candidates.setdefault(run.name, []).append((completed_at, run))

    selected: dict[str, CheckRun] = {}
    for context, entries in candidates.items():
        latest_time = max(timestamp for timestamp, _ in entries)
        latest_runs = [
            run for timestamp, run in entries if timestamp == latest_time
        ]

        conclusions = {run.conclusion for run in latest_runs}
        if len(conclusions) != 1:
            details = [
                {
                    "id": run.run_id,
                    "conclusion": run.conclusion,
                    "completed_at": run.completed_at,
                }
                for run in sorted(latest_runs, key=lambda item: item.run_id)
            ]
            raise Incomplete(
                f"PR has ambiguous latest runs for context {context!r}: "
                f"{json.dumps(details, ensure_ascii=False, sort_keys=True)}"
            )

        # Identical conclusions at the same latest timestamp are equivalent
        # for verdict purposes. Pick the highest ID for deterministic output.
        selected[context] = max(latest_runs, key=lambda item: item.run_id)

    return selected


def findings_for_pull(
    pull: dict[str, Any],
    raw_runs: Iterable[dict[str, Any]],
    required_contexts: Iterable[str],
) -> list[Finding]:
    number, merge_sha, head_sha, merged_at = _pr_fields(pull)
    runs = [CheckRun.from_api(item) for item in raw_runs]
    latest = select_latest_runs(runs, merged_at)

    findings: list[Finding] = []
    for context in required_contexts:
        run = latest.get(context)
        if run is None:
            findings.append(
                Finding(
                    merge_sha=merge_sha,
                    head_sha=head_sha,
                    context=context,
                    conclusion="MISSING",
                    completed_at="MISSING",
                    merged_at=isoformat_z(merged_at),
                )
            )
        elif run.conclusion != "success":
            assert run.completed_at is not None
            findings.append(
                Finding(
                    merge_sha=merge_sha,
                    head_sha=head_sha,
                    context=context,
                    conclusion=run.conclusion,
                    completed_at=isoformat_z(parse_timestamp(run.completed_at)),
                    merged_at=isoformat_z(merged_at),
                )
            )

    return findings


def load_baseline(path: str | None) -> list[Failure]:
    if path is None:
        return []
    try:
        with open(path, "r", encoding="utf-8") as handle:
            lines = handle.readlines()
    except OSError as exc:
        raise Incomplete(f"cannot read baseline: {exc}") from exc

    failures: list[Failure] = []
    for line_number, raw_line in enumerate(lines, start=1):
        line = raw_line.rstrip("\r\n")
        if not line or line.startswith("#"):
            continue

        # Format:
        # RED_REQUIRED_MERGE <merge_sha> <context> <conclusion>
        # <completed_at|MISSING> <merged_at>
        parts = line.split(" ", 2)
        if len(parts) != 3 or parts[0] != VIOLATION_TYPE:
            raise Incomplete(f"invalid baseline line {line_number}: {line!r}")

        merge_sha = parts[1]
        tail = parts[2].rsplit(" ", 3)
        if len(tail) != 4:
            raise Incomplete(f"invalid baseline line {line_number}: {line!r}")
        context, conclusion, completed_at, merged_at = tail

        if not SHA_RE.fullmatch(merge_sha):
            raise Incomplete(f"invalid baseline merge SHA on line {line_number}")
        if not context.strip() or not conclusion.strip():
            raise Incomplete(f"invalid baseline identity on line {line_number}")

        failures.append(
            Failure(
                key=make_failure_key(
                    CHECKER, VIOLATION_TYPE, merge_sha, context, conclusion
                ),
                evidence={
                    "completed_at": completed_at,
                    "merged_at": merged_at,
                },
            )
        )
    return failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", default=DEFAULT_REPOSITORY)
    parser.add_argument("--days", type=int, default=DEFAULT_WINDOW_DAYS)
    parser.add_argument("--since")
    parser.add_argument("--until")
    parser.add_argument("--required-contexts")
    parser.add_argument("--baseline")
    parser.add_argument("--diff-base")
    parser.add_argument("--commit")
    parser.add_argument("--token", default=os.environ.get("GITHUB_TOKEN"))
    args = parser.parse_args(argv)

    try:
        if args.days < 1:
            raise Incomplete("--days must be positive")
        if args.diff_base:
            if not args.commit:
                raise Incomplete("--diff-base requires --commit")
            raise Incomplete(
                "--diff-base is fail-closed: live REST Check Runs cannot "
                "reconstruct immutable historical base/candidate snapshots"
            )

        required = _required_contexts(args.required_contexts)
        baseline = load_baseline(args.baseline)

        until = parse_timestamp(args.until) if args.until else utc_now()
        since = (
            parse_timestamp(args.since)
            if args.since
            else until - dt.timedelta(days=args.days)
        )
        if since > until:
            raise Incomplete("--since is later than --until")

        api = GitHubAPI(args.token or "", args.repository)
        pulls = api.merged_pull_requests(since, until)

        observed: list[Finding] = []
        for pull in pulls:
            number, _, head_sha, _ = _pr_fields(pull)
            try:
                check_runs = api.check_runs_for_head(head_sha)
                observed.extend(
                    findings_for_pull(pull, check_runs, required)
                )
            except Incomplete as exc:
                raise Incomplete(f"PR #{number}: {exc}") from exc

        new_failures = compare_failure_sets(
            baseline,
            [finding.as_failure() for finding in observed],
        )

        for failure in new_failures:
            merge_sha, context, conclusion = failure.key.subject
            evidence = failure.evidence
            finding = Finding(
                merge_sha=merge_sha,
                head_sha=str(evidence.get("head_sha", "")),
                context=context,
                conclusion=conclusion,
                completed_at=str(evidence.get("completed_at", "MISSING")),
                merged_at=str(evidence.get("merged_at", "MISSING")),
            )
            print(finding.render())

        print(f"FINDINGS: new={len(new_failures)}")
        return 1 if new_failures else 0

    except (Incomplete, FailureSetError) as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
````

## 2. `scripts/ci/test_check_red_required_merges.py`

````python
from __future__ import annotations

import datetime as dt
import http.client
import unittest
from unittest import mock

import check_red_required_merges as detector


MERGED_AT = "2026-11-29T06:13:33Z"
COMPLETED_AT = "2026-11-29T06:03:28Z"
HEAD_SHA = "a36ed99939f414cd7e85cdb19799b0f3c2c2c649"
MERGE_SHA = "87e83795dbef99dff98a0d48d6fed28e3a768578"


def api_run(
    run_id: int,
    *,
    name: str = "Work Item manifest schema (read-only baseline)",
    conclusion: str = "success",
    completed_at: str | None = COMPLETED_AT,
    started_at: str | None = "2026-11-29T06:02:58Z",
    status: str = "completed",
) -> dict:
    return {
        "id": run_id,
        "name": name,
        "status": status,
        "conclusion": conclusion,
        "started_at": started_at,
        "completed_at": completed_at,
    }


def pull() -> dict:
    return {
        "number": 1619,
        "merge_commit_sha": MERGE_SHA,
        "head": {"sha": HEAD_SHA},
        "merged_at": MERGED_AT,
    }


class TimestampTests(unittest.TestCase):
    def test_parse_utc_z(self):
        self.assertEqual(
            detector.parse_timestamp("2026-11-29T06:13:33Z").tzinfo,
            dt.timezone.utc,
        )

    def test_parse_offset(self):
        value = detector.parse_timestamp("2026-11-29T14:13:33+08:00")
        self.assertEqual(value, detector.parse_timestamp(MERGED_AT))

    def test_reject_invalid_timestamp(self):
        with self.assertRaises(detector.Incomplete):
            detector.parse_timestamp("not-a-time")

    def test_reject_timestamp_without_timezone(self):
        with self.assertRaises(detector.Incomplete):
            detector.parse_timestamp("2026-11-29T06:13:33")

    def test_format_timestamp_utc(self):
        self.assertEqual(
            detector.isoformat_z(detector.parse_timestamp(MERGED_AT)),
            MERGED_AT,
        )


class CheckRunParsingTests(unittest.TestCase):
    def test_parse_valid_check_run(self):
        run = detector.CheckRun.from_api(api_run(10))
        self.assertEqual(run.run_id, 10)
        self.assertEqual(
            run.name,
            "Work Item manifest schema (read-only baseline)",
        )

    def test_reject_missing_id(self):
        item = api_run(10)
        del item["id"]
        with self.assertRaises(detector.Incomplete):
            detector.CheckRun.from_api(item)

    def test_reject_non_integer_id(self):
        with self.assertRaises(detector.Incomplete):
            detector.CheckRun.from_api(api_run("10"))

    def test_reject_non_string_name(self):
        item = api_run(10)
        item["name"] = None
        with self.assertRaises(detector.Incomplete):
            detector.CheckRun.from_api(item)

    def test_reject_non_string_status(self):
        item = api_run(10)
        item["status"] = None
        with self.assertRaises(detector.Incomplete):
            detector.CheckRun.from_api(item)

    def test_reject_non_string_conclusion(self):
        item = api_run(10)
        item["conclusion"] = 1
        with self.assertRaises(detector.Incomplete):
            detector.CheckRun.from_api(item)


class LatestRunSelectionTests(unittest.TestCase):
    def setUp(self):
        self.merged_at = detector.parse_timestamp(MERGED_AT)
        self.context = "Work Item manifest schema (read-only baseline)"

    def test_select_single_completed_run(self):
        selected = detector.select_latest_runs(
            [detector.CheckRun.from_api(api_run(1))],
            self.merged_at,
        )
        self.assertEqual(selected[self.context].run_id, 1)

    def test_ignore_in_progress_run(self):
        selected = detector.select_latest_runs(
            [
                detector.CheckRun.from_api(
                    api_run(1, status="in_progress", conclusion=None)
                )
            ],
            self.merged_at,
        )
        self.assertNotIn(self.context, selected)

    def test_ignore_completed_run_without_completed_at(self):
        selected = detector.select_latest_runs(
            [detector.CheckRun.from_api(api_run(1, completed_at=None))],
            self.merged_at,
        )
        self.assertNotIn(self.context, selected)

    def test_ignore_run_completed_after_merge(self):
        selected = detector.select_latest_runs(
            [
                detector.CheckRun.from_api(
                    api_run(1, completed_at="2026-11-29T06:14:00Z")
                )
            ],
            self.merged_at,
        )
        self.assertNotIn(self.context, selected)

    def test_accept_run_completed_exactly_at_merge(self):
        selected = detector.select_latest_runs(
            [detector.CheckRun.from_api(api_run(1, completed_at=MERGED_AT))],
            self.merged_at,
        )
        self.assertEqual(selected[self.context].run_id, 1)

    def test_choose_latest_completed_timestamp(self):
        older = api_run(1, completed_at="2026-11-29T06:00:00Z")
        newer = api_run(2, completed_at="2026-11-29T06:01:00Z")
        selected = detector.select_latest_runs(
            [
                detector.CheckRun.from_api(older),
                detector.CheckRun.from_api(newer),
            ],
            self.merged_at,
        )
        self.assertEqual(selected[self.context].run_id, 2)

    def test_same_latest_timestamp_same_conclusion_chooses_highest_id(self):
        lower_id = detector.CheckRun.from_api(api_run(141248808570))
        higher_id = detector.CheckRun.from_api(api_run(141251583087))
        selected = detector.select_latest_runs(
            [lower_id, higher_id],
            self.merged_at,
        )
        self.assertEqual(selected[self.context].run_id, 141251583087)
        self.assertEqual(selected[self.context].conclusion, "success")

    def test_same_latest_timestamp_same_conclusion_order_independent(self):
        low = detector.CheckRun.from_api(api_run(100))
        high = detector.CheckRun.from_api(api_run(200))
        first = detector.select_latest_runs([low, high], self.merged_at)
        second = detector.select_latest_runs([high, low], self.merged_at)
        self.assertEqual(first[self.context].run_id, 200)
        self.assertEqual(second[self.context].run_id, 200)

    def test_same_latest_timestamp_different_conclusions_is_incomplete(self):
        success = detector.CheckRun.from_api(
            api_run(100, conclusion="success")
        )
        failure = detector.CheckRun.from_api(
            api_run(200, conclusion="failure")
        )
        with self.assertRaises(detector.Incomplete):
            detector.select_latest_runs([success, failure], self.merged_at)

    def test_different_conclusion_at_older_timestamp_does_not_make_ambiguous(self):
        older_failure = detector.CheckRun.from_api(
            api_run(
                100,
                conclusion="failure",
                completed_at="2026-11-29T06:00:00Z",
            )
        )
        latest_success = detector.CheckRun.from_api(
            api_run(200, conclusion="success", completed_at=COMPLETED_AT)
        )
        selected = detector.select_latest_runs(
            [older_failure, latest_success],
            self.merged_at,
        )
        self.assertEqual(selected[self.context].run_id, 200)
        self.assertEqual(selected[self.context].conclusion, "success")

    def test_completed_run_without_conclusion_is_incomplete(self):
        with self.assertRaises(detector.Incomplete):
            detector.select_latest_runs(
                [detector.CheckRun.from_api(api_run(1, conclusion=None))],
                self.merged_at,
            )

    def test_equal_timestamp_failure_and_success_is_ambiguous(self):
        # A higher ID does not break a tie when conclusions disagree.
        green = detector.CheckRun.from_api(
            api_run(141248808570, conclusion="success")
        )
        red = detector.CheckRun.from_api(
            api_run(141251583087, conclusion="failure")
        )
        with self.assertRaises(detector.Incomplete):
            detector.select_latest_runs([green, red], self.merged_at)


class FindingTests(unittest.TestCase):
    def test_pull_fields_use_head_sha_and_merge_sha(self):
        number, merge_sha, head_sha, merged_at = detector._pr_fields(pull())
        self.assertEqual(number, 1619)
        self.assertEqual(merge_sha, MERGE_SHA)
        self.assertEqual(head_sha, HEAD_SHA)
        self.assertEqual(detector.isoformat_z(merged_at), MERGED_AT)

    def test_reject_invalid_merge_sha(self):
        item = pull()
        item["merge_commit_sha"] = "bad"
        with self.assertRaises(detector.Incomplete):
            detector._pr_fields(item)

    def test_reject_invalid_head_sha(self):
        item = pull()
        item["head"]["sha"] = "bad"
        with self.assertRaises(detector.Incomplete):
            detector._pr_fields(item)

    def test_missing_required_context_becomes_missing_finding(self):
        findings = detector.findings_for_pull(
            pull(),
            [],
            ["required context"],
        )
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].conclusion, "MISSING")
        self.assertEqual(findings[0].completed_at, "MISSING")

    def test_successful_context_has_no_finding(self):
        findings = detector.findings_for_pull(
            pull(),
            [api_run(1, name="required context", conclusion="success")],
            ["required context"],
        )
        self.assertEqual(findings, [])

    def test_failed_context_has_finding(self):
        findings = detector.findings_for_pull(
            pull(),
            [api_run(1, name="required context", conclusion="failure")],
            ["required context"],
        )
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].conclusion, "failure")

    def test_post_merge_success_does_not_override_pre_merge_failure(self):
        findings = detector.findings_for_pull(
            pull(),
            [
                api_run(
                    1,
                    name="required context",
                    conclusion="failure",
                    completed_at="2026-11-29T06:00:00Z",
                ),
                api_run(
                    2,
                    name="required context",
                    conclusion="success",
                    completed_at="2026-11-29T06:14:00Z",
                ),
            ],
            ["required context"],
        )
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].conclusion, "failure")

    def test_finding_identity_uses_merge_sha_context_conclusion(self):
        finding = detector.Finding(
            merge_sha=MERGE_SHA,
            head_sha=HEAD_SHA,
            context="required context",
            conclusion="failure",
            completed_at=COMPLETED_AT,
            merged_at=MERGED_AT,
        )
        self.assertEqual(
            finding.as_failure().key.subject,
            (MERGE_SHA, "required context", "failure"),
        )

    def test_render_preserves_context_text(self):
        finding = detector.Finding(
            merge_sha=MERGE_SHA,
            head_sha=HEAD_SHA,
            context="context with spaces",
            conclusion="failure",
            completed_at=COMPLETED_AT,
            merged_at=MERGED_AT,
        )
        self.assertEqual(
            finding.render(),
            f"RED_REQUIRED_MERGE {MERGE_SHA} context with spaces "
            f"failure {COMPLETED_AT} {MERGED_AT}",
        )


class PaginationTests(unittest.TestCase):
    def api(self):
        return detector.GitHubAPI("token")

    def test_total_count_is_lower_bound_not_exact_count(self):
        api = self.api()
        api.request = mock.Mock(
            return_value={
                "total_count": 1,
                "check_runs": [api_run(1)],
            }
        )
        result = api.paginated("https://example.test/check-runs")
        self.assertEqual(len(result), 1)

    def test_received_greater_than_total_count_is_allowed(self):
        api = self.api()
        api.request = mock.Mock(
            return_value={
                "total_count": 1,
                "check_runs": [api_run(1), api_run(2)],
            }
        )
        result = api.paginated("https://example.test/check-runs")
        self.assertEqual(len(result), 2)

    def test_received_less_than_total_count_is_incomplete(self):
        api = self.api()
        api.request = mock.Mock(
            return_value={
                "total_count": 3,
                "check_runs": [api_run(1)],
            }
        )
        with self.assertRaises(detector.Incomplete):
            api.paginated("https://example.test/check-runs")

    def test_three_pages_stop_on_short_third_page(self):
        api = self.api()
        pages = [
            {
                "total_count": 5,
                "check_runs": [api_run(1), api_run(2)],
            },
            {
                "total_count": 5,
                "check_runs": [api_run(3), api_run(4)],
            },
            {
                "total_count": 5,
                "check_runs": [api_run(5)],
            },
        ]
        api.request = mock.Mock(side_effect=pages)
        result = api.paginated("https://example.test/check-runs")
        self.assertEqual(
            [item["id"] for item in result],
            [1, 2, 3, 4, 5],
        )
        self.assertEqual(api.request.call_count, 3)

    def test_empty_page_terminates_pagination(self):
        api = self.api()
        api.request = mock.Mock(
            side_effect=[
                {"total_count": 0, "check_runs": []},
            ]
        )
        self.assertEqual(
            api.paginated("https://example.test/check-runs"),
            [],
        )

    def test_malformed_collection_is_incomplete(self):
        api = self.api()
        api.request = mock.Mock(return_value={"total_count": 0})
        with self.assertRaises(detector.Incomplete):
            api.paginated("https://example.test/check-runs")

    def test_malformed_total_count_is_incomplete(self):
        api = self.api()
        api.request = mock.Mock(
            return_value={"total_count": "1", "check_runs": []}
        )
        with self.assertRaises(detector.Incomplete):
            api.paginated("https://example.test/check-runs")


class TransportTests(unittest.TestCase):
    def test_incomplete_read_is_wrapped_as_incomplete(self):
        api = detector.GitHubAPI("token")
        with mock.patch(
            "urllib.request.urlopen",
            side_effect=http.client.IncompleteRead(b'{"partial":', 10),
        ):
            with self.assertRaises(detector.Incomplete) as raised:
                api.request("https://api.github.com/test")
        self.assertIsInstance(raised.exception, detector.Incomplete)

    def test_connection_reset_is_wrapped_as_incomplete(self):
        api = detector.GitHubAPI("token")
        with mock.patch(
            "urllib.request.urlopen",
            side_effect=ConnectionResetError("reset"),
        ):
            with self.assertRaises(detector.Incomplete):
                api.request("https://api.github.com/test")

    def test_timeout_is_wrapped_as_incomplete(self):
        api = detector.GitHubAPI("token")
        with mock.patch(
            "urllib.request.urlopen",
            side_effect=TimeoutError("timed out"),
        ):
            with self.assertRaises(detector.Incomplete):
                api.request("https://api.github.com/test")

    def test_ssl_error_is_wrapped_as_incomplete(self):
        api = detector.GitHubAPI("token")
        with mock.patch(
            "urllib.request.urlopen",
            side_effect=detector.ssl.SSLError("TLS error"),
        ):
            with self.assertRaises(detector.Incomplete):
                api.request("https://api.github.com/test")


if __name__ == "__main__":
    unittest.main()
````

## 3. `.github/workflows/red-required-merges.yml`

````yaml
name: Red required merges audit

on:
  push:
    branches: [main]
  schedule:
    - cron: "17 4 * * *"
  workflow_dispatch:

permissions:
  contents: read
  checks: read
  pull-requests: read

concurrency:
  group: red-required-merges-main
  cancel-in-progress: false

jobs:
  audit:
    name: Audit red required merges
    runs-on: ubuntu-latest
    timeout-minutes: 15

    steps:
      - name: Checkout
        uses: actions/checkout@v4
        with:
          fetch-depth: 0

      - name: Self-test detector
        run: |
          set -euo pipefail
          cd scripts/ci
          python3 -m unittest -v test_check_red_required_merges.py
          python3 -m unittest -v test_failure_set_diff.py

      - name: Audit required-check state at merge time
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        run: |
          set -euo pipefail
          python3 scripts/ci/check_red_required_merges.py \
            --repo "${GITHUB_REPOSITORY}" \
            --since "2026-11-28T00:00:00Z" \
            --limit 200 \
            --baseline scripts/ci/baselines/red-required-merges.txt \
            --format text | tee red-required-merges.txt
          {
            echo "## Red required merges audit"
            echo
            echo 'Check-run lookup anchor: `pull_request.head.sha`.'
            echo
            echo 'Finding record key: `pull_request.merge_commit_sha`.'
            echo
            if grep -q '^RED_REQUIRED_MERGE ' red-required-merges.txt; then
              echo '### Findings'
              echo
              echo '```text'
              cat red-required-merges.txt
              echo '```'
            else
              echo 'No new red-required-merge findings.'
            fi
          } >> "$GITHUB_STEP_SUMMARY"
````

## 4. 参照：`scripts/ci/failure_set_diff.py` 的真实接口（你要求复用，逐字给出）

````python
#!/usr/bin/env python3
"""Shared fail-closed failure-set comparison primitive.

Exit codes:
  0: no newly introduced failures
  1: one or more newly introduced failures
  2: comparison is incomplete or failure identities are ambiguous
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from dataclasses import dataclass
from typing import Any, Callable, Iterable


@dataclass(frozen=True, order=True)
class FailureKey:
    checker: str
    violation_type: str
    subject: tuple[str, ...]

    def as_dict(self) -> dict[str, Any]:
        return {
            "checker": self.checker,
            "violation_type": self.violation_type,
            "subject": list(self.subject),
        }


@dataclass(frozen=True)
class Failure:
    key: FailureKey
    evidence: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key.as_dict(),
            "evidence": self.evidence,
        }


class FailureSetError(Exception):
    """A trustworthy failure-set comparison cannot be established."""


def make_failure_key(
    checker: str,
    violation_type: str,
    *subject: str,
) -> FailureKey:
    if not checker or not violation_type or not subject:
        raise FailureSetError("failure identity is incomplete")

    if any(not isinstance(item, str) or not item.strip() for item in subject):
        raise FailureSetError("failure subject contains an invalid component")

    return FailureKey(
        checker=checker,
        violation_type=violation_type,
        subject=tuple(subject),
    )


def _index(
    failures: Iterable[Failure],
    label: str,
) -> dict[FailureKey, Failure]:
    indexed: dict[FailureKey, Failure] = {}
    counts: Counter[FailureKey] = Counter()

    try:
        for failure in failures:
            if not isinstance(failure, Failure):
                raise FailureSetError(
                    f"{label}: expected structured Failure instances"
                )
            if not isinstance(failure.key, FailureKey):
                raise FailureSetError(f"{label}: invalid failure key")
            counts[failure.key] += 1
            indexed[failure.key] = failure
    except FailureSetError:
        raise
    except Exception as exc:
        raise FailureSetError(
            f"{label}: failure enumeration failed: {exc}"
        ) from exc

    duplicates = sorted(
        key for key, count in counts.items() if count != 1
    )
    if duplicates:
        raise FailureSetError(
            f"{label}: duplicate failure identities: "
            + json.dumps(
                [item.as_dict() for item in duplicates],
                ensure_ascii=False,
                sort_keys=True,
            )
        )

    return indexed


def compare_failure_sets(
    base_failures: Iterable[Failure],
    candidate_failures: Iterable[Failure],
    *,
    key: Callable[[Failure], FailureKey] | None = None,
) -> list[Failure]:
    """Return candidate failures absent from base.

    Duplicate identities and invalid inputs fail closed.
    Evidence and line numbers are deliberately excluded from identity.
    """
    base = _index(base_failures, "base")
    candidate = _index(candidate_failures, "candidate")

    if key is not None:
        for label, values in (
            ("base", base.values()),
            ("candidate", candidate.values()),
        ):
            for failure in values:
                try:
                    computed = key(failure)
                except Exception as exc:
                    raise FailureSetError(
                        f"{label}: failure key construction failed: {exc}"
                    ) from exc
                if computed != failure.key:
                    raise FailureSetError(
                        f"{label}: supplied key disagrees with failure identity"
                    )

    return [
        candidate[item]
        for item in sorted(set(candidate) - set(base))
    ]


def compare(
    base_failures: Iterable[Failure],
    candidate_failures: Iterable[Failure],
) -> int:
    try:
        new = compare_failure_sets(base_failures, candidate_failures)
    except FailureSetError as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        return 2

    for failure in new:
        print(
            "NEW: "
            + json.dumps(
                failure.to_dict(),
                ensure_ascii=False,
                sort_keys=True,
            )
        )

    if new:
        print(f"DIFF_FAIL: new_failures={len(new)}")
        return 1

    print("DIFF_PASS: new_failures=0")
    return 0


def _self_check() -> int:
    a = Failure(
        make_failure_key(
            "manifest-blob-pins", "PATH_MISSING",
            "14-ai-development/work-items/AID-1/manifest.yaml",
            "root_blob", "README.md",
        ),
        {"line": 10},
    )
    moved = Failure(
        a.key,
        {"line": 99},
    )
    b = Failure(
        make_failure_key(
            "manifest-blob-pins", "PATH_MISSING",
            "14-ai-development/work-items/AID-2/manifest.yaml",
            "root_blob", "README.md",
        ),
        {"line": 20},
    )

    assert compare_failure_sets([a], [moved]) == []
    assert compare_failure_sets([a], []) == []
    assert compare_failure_sets([], [b]) == [b]

    try:
        compare_failure_sets([a, a], [a])
    except FailureSetError:
        pass
    else:
        raise AssertionError("duplicate keys must fail closed")

    print("failure_set_diff self-check: PASS")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-check", action="store_true")
    args = parser.parse_args(argv)

    if args.self_check:
        return _self_check()

    parser.error("use --self-check")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
````

---

输出三份 `===FILE===` 完整文件（第一行写路径），不要省略任何现有测试，不要解释。

<!-- round 8 : N33-aid034-inventory.md -->
# 缺陷 5：required-context inventory 的有效期结构被丢弃（相对 Issue #1628 的回归）

你最新版的 `_required_contexts()` 只接受扁平 `{"contexts": [...]}`：

````python
def _required_contexts(path: str | None) -> tuple[str, ...]:
    if path is None:
        return REQUIRED_CONTEXTS

    try:
        with open(path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise Incomplete(f"cannot read required-context inventory: {exc}") from exc

    if not isinstance(payload, dict):
        raise Incomplete("required-context inventory must be a JSON object")
    contexts = payload.get("contexts")
    if not isinstance(contexts, list) or not contexts:
        raise Incomplete("required-context inventory has no non-empty contexts list")
    if any(not isinstance(item, str) or not item.strip() for item in contexts):
        raise Incomplete("required-context inventory contains an invalid context")
    if len(set(contexts)) != len(contexts):
        raise Incomplete("required-context inventory contains duplicate contexts")
    return tuple(contexts)



````

实测：

```text
INCOMPLETE: required-context inventory has no non-empty contexts list
```

而我们已落盘的 inventory 是按 Issue #1628 要求做的**有效期快照**（逐字）：

````json
{
  "schema_version": "1",
  "inventories": [
    {
      "effective_from": "2026-11-28T00:00:00Z",
      "effective_until": null,
      "source": "Observed main branch required-context snapshot supplied for AID-2026-034; observed at 2026-11-28T17:39:00Z",
      "note": "This is an explicitly bounded observational inventory, not an authoritative GitHub branch-protection or ruleset declaration. Do not infer required contexts from Check Runs present on a PR head.",
      "contexts": [
        "GOV-DOC-001 structural checks",
        "Branch freshness vs base",
        "audit",
        "GOV-DOC-002 metadata checks",
        "BMCP protocol index (hard gate)",
        "BMCP conformance suite (hard gate)",
        "Schema non-empty audit (hard gate)",
        "Bilingual docs coverage (ratchet)",
        "Rust clippy (hard gate)",
        "Repository hygiene (hard gate)",
        "Rust format (hard gate)",
        "Rust doctests (hard gate)",
        "Session Evidence",
        "Session Evidence self-test (base)",
        "Session Evidence self-test (head)",
        "rust-workspace-test"
      ]
    }
  ]
}
````

Issue 原文要求：「不能把当前 16 个 context 名称永久套用到所有历史 merge。配置快照需要 `effective_from` / `effective_until`，由 `merged_at` 选取当时适用的集合。」

## 要求

`_required_contexts()` 改成返回 **inventory 列表**，并新增按 `merged_at` 选取的函数：

1. 文件顶层可以是：
   - 有效期形式 `{"schema_version": "1", "inventories": [{"effective_from": "...", "effective_until": null|"...", "contexts": [...]}, ...]}`
   - 或旧扁平形式 `{"contexts": [...]}`（等价于一条 `effective_from` 极早、`effective_until: null` 的 inventory）——保留兼容，不得因扁平形式报错。
2. 选取规则：`effective_from <= merged_at < (effective_until or +inf)`。
3. 恰好命中一条 → 用它。
4. 命中 0 条 → 该 PR 的**每一个** required context 记为 `MISSING`（不得静默跳过该 PR，也不得回退到"当前集合"）。
5. 命中多于 1 条（区间重叠）→ `Incomplete`，exit 2。
6. 时间戳解析失败、`contexts` 为空、含非字符串或重复项 → `Incomplete`。
7. 每个 finding 记录**不**包含 inventory 版本，保持记录键 `merge_commit_sha + context + conclusion` 不变（否则历史 inventory 调整会让 baseline 全部失效）。

## 输出

只输出 **`scripts/ci/check_red_required_merges.py`** 与 **`scripts/ci/test_check_red_required_merges.py`** 的完整文件，`===FILE===` 包裹，第一行写路径。

新增测试（在现有 53 个之上，全部保留）：

1. 有效期形式：`merged_at` 落在区间内 → 取该 inventory。
2. 两条不重叠区间，`merged_at` 落在第二条 → 取第二条。
3. `merged_at` 早于所有 `effective_from` → 该 PR 全部 context 记 `MISSING`。
4. `effective_until` 为 `null` → 上界开放。
5. 区间重叠 → `Incomplete`。
6. 扁平 `{"contexts": [...]}` 仍可用。
7. 重复 context → `Incomplete`。
8. 空 `contexts` → `Incomplete`。

不变项：锚点 `head.sha`；同 `completed_at` 同结论取 `id` 最大；传输层 3 次重试且 401/403/404/422 不重试；`--diff-base` fail-closed；CLI 参数面与 workflow 一致；退出码 0/1/2；标准库；无 BOM；LF。

<!-- round 9 : N34-aid034-inventory2.md -->
# 当前两份文件（逐字），请按上一轮的 8 项要求改完并输出完整文件

你上一轮提的「没有 inventory 命中时，以所有 inventory 中出现过的 context 并集生成 MISSING」——采纳，按这个语义实现。

## 1. `scripts/ci/check_red_required_merges.py`

````python
#!/usr/bin/env python3
"""Detect required check runs that were red when a PR was merged into main.

Exit codes:
  0: no new findings
  1: one or more new findings
  2: evidence is incomplete or ambiguous
"""
from __future__ import annotations

import argparse
import datetime as dt
import http.client
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any, Iterable

from failure_set_diff import (
    Failure,
    FailureSetError,
    compare_failure_sets,
    make_failure_key,
)


API_ROOT = "https://api.github.com"
DEFAULT_REPOSITORY = "oahcom/AiMemoryBrainArchitecture"
DEFAULT_WINDOW_DAYS = 30
DEFAULT_LIMIT = 200
DEFAULT_BASELINE = "scripts/ci/baselines/red-required-merges.txt"
DEFAULT_REQUIRED_CONTEXTS = "scripts/ci/config/main-required-contexts.json"
PER_PAGE = 100
MAX_ATTEMPTS = 3
RETRY_BACKOFF_SECONDS = (1, 2)
CHECKER = "red-required-merges"
VIOLATION_TYPE = "RED_REQUIRED_MERGE"

REQUIRED_CONTEXTS = (
    "GOV-DOC-001 structural checks",
    "Branch freshness vs base",
    "audit",
    "GOV-DOC-002 metadata checks",
    "BMCP protocol index (hard gate)",
    "BMCP conformance suite (hard gate)",
    "Schema non-empty audit (hard gate)",
    "Bilingual docs coverage (ratchet)",
    "Rust clippy (hard gate)",
    "Repository hygiene (hard gate)",
    "Rust format (hard gate)",
    "Rust doctests (hard gate)",
    "Session Evidence",
    "Session Evidence self-test (base)",
    "Session Evidence self-test (head)",
    "rust-workspace-test",
)

SHA_RE = re.compile(r"^[0-9a-f]{40}$")


class Incomplete(Exception):
    """Raised when the evidence cannot support a trustworthy verdict."""


def parse_timestamp(value: str) -> dt.datetime:
    if not isinstance(value, str) or not value:
        raise Incomplete(f"invalid timestamp: {value!r}")
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise Incomplete(f"invalid timestamp: {value!r}") from exc
    if parsed.tzinfo is None:
        raise Incomplete(f"timestamp has no timezone: {value!r}")
    return parsed.astimezone(dt.timezone.utc)


def utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def isoformat_z(value: dt.datetime) -> str:
    return value.astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def positive_int(value: str) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise argparse.ArgumentTypeError("must be an integer") from exc
    if parsed < 1:
        raise argparse.ArgumentTypeError("must be greater than or equal to 1")
    return parsed


@dataclass(frozen=True)
class CheckRun:
    name: str
    run_id: int
    status: str
    conclusion: str | None
    started_at: str | None
    completed_at: str | None

    @classmethod
    def from_api(cls, item: dict[str, Any]) -> "CheckRun":
        try:
            name = item["name"]
            run_id = item["id"]
            status = item["status"]
        except (KeyError, TypeError) as exc:
            raise Incomplete(f"malformed check run: {item!r}") from exc

        if not isinstance(name, str):
            raise Incomplete(f"check run has invalid name: {item!r}")
        if not isinstance(run_id, int) or isinstance(run_id, bool):
            raise Incomplete(f"check run has invalid id: {item!r}")
        if not isinstance(status, str):
            raise Incomplete(f"check run has invalid status: {item!r}")

        conclusion = item.get("conclusion")
        started_at = item.get("started_at")
        completed_at = item.get("completed_at")

        if conclusion is not None and not isinstance(conclusion, str):
            raise Incomplete(f"check run has invalid conclusion: {item!r}")
        if started_at is not None and not isinstance(started_at, str):
            raise Incomplete(f"check run has invalid started_at: {item!r}")
        if completed_at is not None and not isinstance(completed_at, str):
            raise Incomplete(f"check run has invalid completed_at: {item!r}")

        return cls(
            name=name,
            run_id=run_id,
            status=status,
            conclusion=conclusion,
            started_at=started_at,
            completed_at=completed_at,
        )


@dataclass(frozen=True)
class Finding:
    merge_sha: str
    head_sha: str
    context: str
    conclusion: str
    completed_at: str
    merged_at: str

    def render(self) -> str:
        return (
            f"{VIOLATION_TYPE} {self.merge_sha} {self.context} "
            f"{self.conclusion} {self.completed_at} {self.merged_at}"
        )

    def as_failure(self) -> Failure:
        return Failure(
            key=make_failure_key(
                CHECKER,
                VIOLATION_TYPE,
                self.merge_sha,
                self.context,
                self.conclusion,
            ),
            evidence={
                "head_sha": self.head_sha,
                "completed_at": self.completed_at,
                "merged_at": self.merged_at,
            },
        )

    def to_dict(self) -> dict[str, str]:
        return {
            "type": VIOLATION_TYPE,
            "merge_sha": self.merge_sha,
            "head_sha": self.head_sha,
            "context": self.context,
            "conclusion": self.conclusion,
            "completed_at": self.completed_at,
            "merged_at": self.merged_at,
        }


class GitHubAPI:
    def __init__(
        self,
        token: str,
        repository: str = DEFAULT_REPOSITORY,
        timeout: float = 30.0,
    ) -> None:
        if not token:
            raise Incomplete("GITHUB_TOKEN is missing")
        if "/" not in repository:
            raise Incomplete(f"invalid repository: {repository!r}")
        self.token = token
        self.repository = repository
        self.timeout = timeout

    @staticmethod
    def _is_retryable_transport_error(exc: BaseException) -> bool:
        return isinstance(
            exc,
            (
                http.client.HTTPException,
                ConnectionError,
                ssl.SSLError,
                TimeoutError,
                OSError,
            ),
        )

    @staticmethod
    def _read_http_error_body(exc: urllib.error.HTTPError) -> str:
        try:
            return exc.read().decode("utf-8", errors="replace")
        except (
            http.client.HTTPException,
            ConnectionError,
            ssl.SSLError,
            TimeoutError,
            OSError,
        ):
            return ""

    def request(self, url: str) -> dict[str, Any]:
        request = urllib.request.Request(
            url,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {self.token}",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "check-red-required-merges",
            },
        )

        last_transport_error: BaseException | None = None

        for attempt in range(MAX_ATTEMPTS):
            try:
                with urllib.request.urlopen(
                    request,
                    timeout=self.timeout,
                ) as response:
                    raw = response.read()

            except urllib.error.HTTPError as exc:
                # Only HTTP 5xx responses are retried. Authentication,
                # authorization, not-found, validation, and other HTTP
                # failures are deterministic and fail immediately.
                if 500 <= exc.code <= 599:
                    body = self._read_http_error_body(exc)
                    last_transport_error = exc
                    if attempt + 1 < MAX_ATTEMPTS:
                        time.sleep(RETRY_BACKOFF_SECONDS[attempt])
                        continue
                    raise Incomplete(
                        f"GitHub API returned HTTP {exc.code} after "
                        f"{MAX_ATTEMPTS} attempts: {body[:500]}"
                    ) from exc

                body = self._read_http_error_body(exc)
                raise Incomplete(
                    f"GitHub API returned HTTP {exc.code}: {body[:500]}"
                ) from exc

            except (
                http.client.HTTPException,
                ConnectionError,
                ssl.SSLError,
                TimeoutError,
                OSError,
            ) as exc:
                # IncompleteRead, connection resets, TLS failures and
                # socket timeouts are transient transport failures.
                last_transport_error = exc
                if attempt + 1 < MAX_ATTEMPTS:
                    time.sleep(RETRY_BACKOFF_SECONDS[attempt])
                    continue
                raise Incomplete(
                    "GitHub API response was incomplete or transport failed "
                    f"after {MAX_ATTEMPTS} attempts: {exc}"
                ) from exc

            try:
                payload = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise Incomplete(
                    f"GitHub API returned invalid JSON for {url}"
                ) from exc

            if not isinstance(payload, dict):
                raise Incomplete(
                    f"GitHub API returned a non-object JSON payload: {url}"
                )
            return payload

        # The loop always returns or raises. Keep this guard so a future
        # change to retry policy cannot accidentally fail open.
        raise Incomplete(
            "GitHub API transport failed"
            + (
                f": {last_transport_error}"
                if last_transport_error is not None
                else ""
            )
        )

    @staticmethod
    def _items(payload: dict[str, Any], url: str) -> tuple[list[Any], int]:
        collection = None
        for key in ("check_runs", "items", "pulls"):
            if key in payload:
                collection = payload[key]
                break
        if not isinstance(collection, list):
            raise Incomplete(f"GitHub API response has no item list: {url}")

        total_count = payload.get("total_count")
        if (
            not isinstance(total_count, int)
            or isinstance(total_count, bool)
            or total_count < 0
        ):
            raise Incomplete(f"GitHub API response has invalid total_count: {url}")
        return collection, total_count

    def paginated(
        self,
        url: str,
        *,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """Read pages until a short page or an explicit result limit.

        GitHub results may grow between page requests. Receiving more than the
        first page's total_count is valid; receiving fewer is incomplete unless
        an explicit caller limit intentionally bounded the result set.
        """
        if limit is not None and limit < 1:
            raise Incomplete("pagination limit must be greater than or equal to 1")

        parsed = urllib.parse.urlparse(url)
        query = urllib.parse.parse_qs(parsed.query, keep_blank_values=True)
        query["per_page"] = [str(PER_PAGE)]
        query["page"] = ["1"]
        page_url = urllib.parse.urlunparse(
            parsed._replace(query=urllib.parse.urlencode(query, doseq=True))
        )

        received: list[dict[str, Any]] = []
        expected_total: int | None = None
        page_number = 1
        intentionally_limited = False

        while True:
            payload = self.request(page_url)
            items, total_count = self._items(payload, page_url)

            if expected_total is None:
                expected_total = total_count

            for item in items:
                if not isinstance(item, dict):
                    raise Incomplete(
                        f"GitHub API page {page_number} contains a malformed item"
                    )
                received.append(item)

            if limit is not None and len(received) >= limit:
                received = received[:limit]
                intentionally_limited = (
                    len(received) < expected_total
                    or len(items) == PER_PAGE
                )
                break

            if len(items) < PER_PAGE:
                break

            page_number += 1
            next_query = dict(query)
            next_query["page"] = [str(page_number)]
            page_url = urllib.parse.urlunparse(
                parsed._replace(
                    query=urllib.parse.urlencode(next_query, doseq=True)
                )
            )

        assert expected_total is not None
        if not intentionally_limited and len(received) < expected_total:
            raise Incomplete(
                "GitHub API pagination incomplete: "
                f"received {len(received)} items but total_count lower bound "
                f"is {expected_total}"
            )
        return received

    def merged_pull_requests(
        self,
        since: dt.datetime,
        until: dt.datetime,
        limit: int = DEFAULT_LIMIT,
    ) -> list[dict[str, Any]]:
        query = (
            f"repo:{self.repository} is:pr is:merged "
            f"merged:>={since.date().isoformat()} "
            f"merged:<={until.date().isoformat()}"
        )
        url = f"{API_ROOT}/search/issues?{urllib.parse.urlencode({'q': query})}"
        items = self.paginated(url, limit=limit)
        pulls: list[dict[str, Any]] = []

        for item in items:
            number = item.get("number")
            if not isinstance(number, int) or isinstance(number, bool):
                raise Incomplete(f"search result has invalid PR number: {item!r}")
            detail = self.request(
                f"{API_ROOT}/repos/{self.repository}/pulls/{number}"
            )
            pulls.append(detail)

        return pulls

    def check_runs_for_head(self, head_sha: str) -> list[dict[str, Any]]:
        if not SHA_RE.fullmatch(head_sha):
            raise Incomplete(f"invalid PR head SHA: {head_sha!r}")
        url = (
            f"{API_ROOT}/repos/{self.repository}/commits/"
            f"{head_sha}/check-runs"
        )
        return self.paginated(url)


def _required_contexts(path: str | None) -> tuple[str, ...]:
    if path is None:
        return REQUIRED_CONTEXTS

    try:
        with open(path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise Incomplete(f"cannot read required-context inventory: {exc}") from exc

    if not isinstance(payload, dict):
        raise Incomplete("required-context inventory must be a JSON object")
    contexts = payload.get("contexts")
    if not isinstance(contexts, list) or not contexts:
        raise Incomplete("required-context inventory has no non-empty contexts list")
    if any(not isinstance(item, str) or not item.strip() for item in contexts):
        raise Incomplete("required-context inventory contains an invalid context")
    if len(set(contexts)) != len(contexts):
        raise Incomplete("required-context inventory contains duplicate contexts")
    return tuple(contexts)


def _pr_fields(pull: dict[str, Any]) -> tuple[int, str, str, dt.datetime]:
    number = pull.get("number")
    merge_sha = pull.get("merge_commit_sha")
    head = pull.get("head")
    merged_at_value = pull.get("merged_at")

    if not isinstance(number, int) or isinstance(number, bool):
        raise Incomplete(f"PR has invalid number: {pull!r}")
    if not isinstance(merge_sha, str) or not SHA_RE.fullmatch(merge_sha):
        raise Incomplete(f"PR #{number} has invalid merge_commit_sha")
    if not isinstance(head, dict):
        raise Incomplete(f"PR #{number} has no head object")
    head_sha = head.get("sha")
    if not isinstance(head_sha, str) or not SHA_RE.fullmatch(head_sha):
        raise Incomplete(f"PR #{number} has invalid head.sha")
    merged_at = parse_timestamp(merged_at_value)
    return number, merge_sha, head_sha, merged_at


def select_latest_runs(
    runs: Iterable[CheckRun],
    merged_at: dt.datetime,
) -> dict[str, CheckRun]:
    """Select the latest eligible run per context deterministically.

    Only completed runs with a valid completed_at no later than merge time
    participate. For a tied latest timestamp, equal conclusions are resolved
    by choosing the greatest run ID. Different conclusions remain ambiguous.
    """
    candidates: dict[str, list[tuple[dt.datetime, CheckRun]]] = {}

    for run in runs:
        if run.status != "completed":
            continue
        if run.completed_at is None:
            continue

        completed_at = parse_timestamp(run.completed_at)
        if completed_at > merged_at:
            continue
        if run.conclusion is None:
            raise Incomplete(
                f"completed run has no conclusion for context {run.name!r}"
            )

        candidates.setdefault(run.name, []).append((completed_at, run))

    selected: dict[str, CheckRun] = {}
    for context, entries in candidates.items():
        latest_time = max(timestamp for timestamp, _ in entries)
        latest_runs = [
            run for timestamp, run in entries if timestamp == latest_time
        ]

        conclusions = {run.conclusion for run in latest_runs}
        if len(conclusions) != 1:
            details = [
                {
                    "id": run.run_id,
                    "conclusion": run.conclusion,
                    "completed_at": run.completed_at,
                }
                for run in sorted(latest_runs, key=lambda item: item.run_id)
            ]
            raise Incomplete(
                f"PR has ambiguous latest runs for context {context!r}: "
                f"{json.dumps(details, ensure_ascii=False, sort_keys=True)}"
            )

        selected[context] = max(latest_runs, key=lambda item: item.run_id)

    return selected


def findings_for_pull(
    pull: dict[str, Any],
    raw_runs: Iterable[dict[str, Any]],
    required_contexts: Iterable[str],
) -> list[Finding]:
    number, merge_sha, head_sha, merged_at = _pr_fields(pull)
    runs = [CheckRun.from_api(item) for item in raw_runs]
    latest = select_latest_runs(runs, merged_at)

    findings: list[Finding] = []
    for context in required_contexts:
        run = latest.get(context)
        if run is None:
            findings.append(
                Finding(
                    merge_sha=merge_sha,
                    head_sha=head_sha,
                    context=context,
                    conclusion="MISSING",
                    completed_at="MISSING",
                    merged_at=isoformat_z(merged_at),
                )
            )
        elif run.conclusion != "success":
            assert run.completed_at is not None
            findings.append(
                Finding(
                    merge_sha=merge_sha,
                    head_sha=head_sha,
                    context=context,
                    conclusion=run.conclusion,
                    completed_at=isoformat_z(parse_timestamp(run.completed_at)),
                    merged_at=isoformat_z(merged_at),
                )
            )

    return findings


def load_baseline(path: str | None) -> list[Failure]:
    if path is None:
        return []
    try:
        with open(path, "r", encoding="utf-8") as handle:
            lines = handle.readlines()
    except OSError as exc:
        raise Incomplete(f"cannot read baseline: {exc}") from exc

    failures: list[Failure] = []
    for line_number, raw_line in enumerate(lines, start=1):
        line = raw_line.rstrip("\r\n")
        if not line or line.startswith("#"):
            continue

        # Format:
        # RED_REQUIRED_MERGE <merge_sha> <context> <conclusion>
        # <completed_at|MISSING> <merged_at>
        parts = line.split(" ", 2)
        if len(parts) != 3 or parts[0] != VIOLATION_TYPE:
            raise Incomplete(f"invalid baseline line {line_number}: {line!r}")

        merge_sha = parts[1]
        tail = parts[2].rsplit(" ", 3)
        if len(tail) != 4:
            raise Incomplete(f"invalid baseline line {line_number}: {line!r}")
        context, conclusion, completed_at, merged_at = tail

        if not SHA_RE.fullmatch(merge_sha):
            raise Incomplete(f"invalid baseline merge SHA on line {line_number}")
        if not context.strip() or not conclusion.strip():
            raise Incomplete(f"invalid baseline identity on line {line_number}")

        failures.append(
            Failure(
                key=make_failure_key(
                    CHECKER, VIOLATION_TYPE, merge_sha, context, conclusion
                ),
                evidence={
                    "completed_at": completed_at,
                    "merged_at": merged_at,
                },
            )
        )
    return failures


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repo",
        "--repository",
        dest="repository",
        default=DEFAULT_REPOSITORY,
        help=f"GitHub repository (default: {DEFAULT_REPOSITORY})",
    )
    parser.add_argument(
        "--days",
        type=positive_int,
        default=DEFAULT_WINDOW_DAYS,
        help="fallback lookback window when --since is omitted",
    )
    parser.add_argument(
        "--since",
        help="inclusive ISO8601 lower bound; takes precedence over --days",
    )
    parser.add_argument(
        "--until",
        help="inclusive ISO8601 upper bound (default: current UTC time)",
    )
    parser.add_argument(
        "--limit",
        type=positive_int,
        default=DEFAULT_LIMIT,
        help=f"maximum number of merged PRs to inspect (default: {DEFAULT_LIMIT})",
    )
    parser.add_argument(
        "--baseline",
        default=DEFAULT_BASELINE,
        help=f"baseline file (default: {DEFAULT_BASELINE})",
    )
    parser.add_argument(
        "--required-contexts",
        default=DEFAULT_REQUIRED_CONTEXTS,
        help=f"required-context inventory (default: {DEFAULT_REQUIRED_CONTEXTS})",
    )
    parser.add_argument(
        "--format",
        choices=("text", "schema"),
        default="text",
        help="output format (default: text)",
    )
    parser.add_argument("--diff-base")
    parser.add_argument("--commit")
    parser.add_argument(
        "--token-env",
        default="GITHUB_TOKEN",
        help="environment variable containing the GitHub token",
    )
    # Retain the old direct-token flag as a compatibility escape hatch.
    parser.add_argument("--token", help=argparse.SUPPRESS)
    return parser


def _schema_output(
    since: dt.datetime,
    until: dt.datetime,
    repository: str,
    limit: int,
    findings: list[Finding],
    new_failures: list[Failure],
) -> dict[str, Any]:
    new_keys = {failure.key for failure in new_failures}
    new_findings = [
        finding
        for finding in findings
        if finding.as_failure().key in new_keys
    ]
    return {
        "schema_version": 1,
        "checker": CHECKER,
        "repository": repository,
        "since": isoformat_z(since),
        "until": isoformat_z(until),
        "limit": limit,
        "finding_count": len(findings),
        "new_finding_count": len(new_findings),
        "findings": [finding.to_dict() for finding in findings],
        "new_findings": [finding.to_dict() for finding in new_findings],
    }


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.diff_base:
            if not args.commit:
                raise Incomplete("--diff-base requires --commit")
            raise Incomplete(
                "--diff-base is fail-closed: live REST Check Runs cannot "
                "reconstruct immutable historical base/candidate snapshots"
            )
        if args.commit and not args.diff_base:
            raise Incomplete("--commit may only be used with --diff-base")

        required = _required_contexts(args.required_contexts)
        baseline = load_baseline(args.baseline)

        until = parse_timestamp(args.until) if args.until else utc_now()
        since = (
            parse_timestamp(args.since)
            if args.since
            else until - dt.timedelta(days=args.days)
        )
        if since > until:
            raise Incomplete("--since is later than --until")

        token = args.token or os.environ.get(args.token_env)
        api = GitHubAPI(token or "", args.repository)
        pulls = api.merged_pull_requests(since, until, limit=args.limit)

        observed: list[Finding] = []
        for pull in pulls:
            number, _, head_sha, _ = _pr_fields(pull)
            try:
                check_runs = api.check_runs_for_head(head_sha)
                observed.extend(
                    findings_for_pull(pull, check_runs, required)
                )
            except Incomplete as exc:
                raise Incomplete(f"PR #{number}: {exc}") from exc

        new_failures = compare_failure_sets(
            baseline,
            [finding.as_failure() for finding in observed],
        )

        if args.format == "schema":
            print(
                json.dumps(
                    _schema_output(
                        since,
                        until,
                        args.repository,
                        args.limit,
                        observed,
                        new_failures,
                    ),
                    ensure_ascii=False,
                    sort_keys=True,
                )
            )
        else:
            new_keys = {failure.key for failure in new_failures}
            for finding in observed:
                if finding.as_failure().key in new_keys:
                    print(finding.render())
            print(f"FINDINGS: new={len(new_failures)}")

        return 1 if new_failures else 0

    except (Incomplete, FailureSetError) as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
````

## 2. `scripts/ci/test_check_red_required_merges.py`

````python
from __future__ import annotations

import datetime as dt
import http.client
import unittest
import urllib.error
from unittest import mock

import check_red_required_merges as detector


MERGED_AT = "2026-11-29T06:13:33Z"
COMPLETED_AT = "2026-11-29T06:03:28Z"
HEAD_SHA = "a36ed99939f414cd7e85cdb19799b0f3c2c2c649"
MERGE_SHA = "87e83795dbef99dff98a0d48d6fed28e3a768578"


def api_run(
    run_id: int,
    *,
    name: str = "Work Item manifest schema (read-only baseline)",
    conclusion: str = "success",
    completed_at: str | None = COMPLETED_AT,
    started_at: str | None = "2026-11-29T06:02:58Z",
    status: str = "completed",
) -> dict:
    return {
        "id": run_id,
        "name": name,
        "status": status,
        "conclusion": conclusion,
        "started_at": started_at,
        "completed_at": completed_at,
    }


def pull() -> dict:
    return {
        "number": 1619,
        "merge_commit_sha": MERGE_SHA,
        "head": {"sha": HEAD_SHA},
        "merged_at": MERGED_AT,
    }


class TimestampTests(unittest.TestCase):
    def test_parse_utc_z(self):
        self.assertEqual(
            detector.parse_timestamp("2026-11-29T06:13:33Z").tzinfo,
            dt.timezone.utc,
        )

    def test_parse_offset(self):
        value = detector.parse_timestamp("2026-11-29T14:13:33+08:00")
        self.assertEqual(value, detector.parse_timestamp(MERGED_AT))

    def test_reject_invalid_timestamp(self):
        with self.assertRaises(detector.Incomplete):
            detector.parse_timestamp("not-a-time")

    def test_reject_timestamp_without_timezone(self):
        with self.assertRaises(detector.Incomplete):
            detector.parse_timestamp("2026-11-29T06:13:33")

    def test_format_timestamp_utc(self):
        self.assertEqual(
            detector.isoformat_z(detector.parse_timestamp(MERGED_AT)),
            MERGED_AT,
        )


class CheckRunParsingTests(unittest.TestCase):
    def test_parse_valid_check_run(self):
        run = detector.CheckRun.from_api(api_run(10))
        self.assertEqual(run.run_id, 10)
        self.assertEqual(
            run.name,
            "Work Item manifest schema (read-only baseline)",
        )

    def test_reject_missing_id(self):
        item = api_run(10)
        del item["id"]
        with self.assertRaises(detector.Incomplete):
            detector.CheckRun.from_api(item)

    def test_reject_non_integer_id(self):
        with self.assertRaises(detector.Incomplete):
            detector.CheckRun.from_api(api_run("10"))

    def test_reject_non_string_name(self):
        item = api_run(10)
        item["name"] = None
        with self.assertRaises(detector.Incomplete):
            detector.CheckRun.from_api(item)

    def test_reject_non_string_status(self):
        item = api_run(10)
        item["status"] = None
        with self.assertRaises(detector.Incomplete):
            detector.CheckRun.from_api(item)

    def test_reject_non_string_conclusion(self):
        item = api_run(10)
        item["conclusion"] = 1
        with self.assertRaises(detector.Incomplete):
            detector.CheckRun.from_api(item)


class LatestRunSelectionTests(unittest.TestCase):
    def setUp(self):
        self.merged_at = detector.parse_timestamp(MERGED_AT)
        self.context = "Work Item manifest schema (read-only baseline)"

    def test_select_single_completed_run(self):
        selected = detector.select_latest_runs(
            [detector.CheckRun.from_api(api_run(1))],
            self.merged_at,
        )
        self.assertEqual(selected[self.context].run_id, 1)

    def test_ignore_in_progress_run(self):
        selected = detector.select_latest_runs(
            [
                detector.CheckRun.from_api(
                    api_run(1, status="in_progress", conclusion=None)
                )
            ],
            self.merged_at,
        )
        self.assertNotIn(self.context, selected)

    def test_ignore_completed_run_without_completed_at(self):
        selected = detector.select_latest_runs(
            [detector.CheckRun.from_api(api_run(1, completed_at=None))],
            self.merged_at,
        )
        self.assertNotIn(self.context, selected)

    def test_ignore_run_completed_after_merge(self):
        selected = detector.select_latest_runs(
            [
                detector.CheckRun.from_api(
                    api_run(1, completed_at="2026-11-29T06:14:00Z")
                )
            ],
            self.merged_at,
        )
        self.assertNotIn(self.context, selected)

    def test_accept_run_completed_exactly_at_merge(self):
        selected = detector.select_latest_runs(
            [detector.CheckRun.from_api(api_run(1, completed_at=MERGED_AT))],
            self.merged_at,
        )
        self.assertEqual(selected[self.context].run_id, 1)

    def test_choose_latest_completed_timestamp(self):
        older = api_run(1, completed_at="2026-11-29T06:00:00Z")
        newer = api_run(2, completed_at="2026-11-29T06:01:00Z")
        selected = detector.select_latest_runs(
            [
                detector.CheckRun.from_api(older),
                detector.CheckRun.from_api(newer),
            ],
            self.merged_at,
        )
        self.assertEqual(selected[self.context].run_id, 2)

    def test_same_latest_timestamp_same_conclusion_chooses_highest_id(self):
        lower_id = detector.CheckRun.from_api(api_run(141248808570))
        higher_id = detector.CheckRun.from_api(api_run(141251583087))
        selected = detector.select_latest_runs(
            [lower_id, higher_id],
            self.merged_at,
        )
        self.assertEqual(selected[self.context].run_id, 141251583087)
        self.assertEqual(selected[self.context].conclusion, "success")

    def test_same_latest_timestamp_same_conclusion_order_independent(self):
        low = detector.CheckRun.from_api(api_run(100))
        high = detector.CheckRun.from_api(api_run(200))
        first = detector.select_latest_runs([low, high], self.merged_at)
        second = detector.select_latest_runs([high, low], self.merged_at)
        self.assertEqual(first[self.context].run_id, 200)
        self.assertEqual(second[self.context].run_id, 200)

    def test_same_latest_timestamp_different_conclusions_is_incomplete(self):
        success = detector.CheckRun.from_api(
            api_run(100, conclusion="success")
        )
        failure = detector.CheckRun.from_api(
            api_run(200, conclusion="failure")
        )
        with self.assertRaises(detector.Incomplete):
            detector.select_latest_runs([success, failure], self.merged_at)

    def test_different_conclusion_at_older_timestamp_does_not_make_ambiguous(self):
        older_failure = detector.CheckRun.from_api(
            api_run(
                100,
                conclusion="failure",
                completed_at="2026-11-29T06:00:00Z",
            )
        )
        latest_success = detector.CheckRun.from_api(
            api_run(200, conclusion="success", completed_at=COMPLETED_AT)
        )
        selected = detector.select_latest_runs(
            [older_failure, latest_success],
            self.merged_at,
        )
        self.assertEqual(selected[self.context].run_id, 200)
        self.assertEqual(selected[self.context].conclusion, "success")

    def test_completed_run_without_conclusion_is_incomplete(self):
        with self.assertRaises(detector.Incomplete):
            detector.select_latest_runs(
                [detector.CheckRun.from_api(api_run(1, conclusion=None))],
                self.merged_at,
            )

    def test_equal_timestamp_failure_and_success_is_ambiguous(self):
        # A higher ID does not break a tie when conclusions disagree.
        green = detector.CheckRun.from_api(
            api_run(141248808570, conclusion="success")
        )
        red = detector.CheckRun.from_api(
            api_run(141251583087, conclusion="failure")
        )
        with self.assertRaises(detector.Incomplete):
            detector.select_latest_runs([green, red], self.merged_at)


class FindingTests(unittest.TestCase):
    def test_pull_fields_use_head_sha_and_merge_sha(self):
        number, merge_sha, head_sha, merged_at = detector._pr_fields(pull())
        self.assertEqual(number, 1619)
        self.assertEqual(merge_sha, MERGE_SHA)
        self.assertEqual(head_sha, HEAD_SHA)
        self.assertEqual(detector.isoformat_z(merged_at), MERGED_AT)

    def test_reject_invalid_merge_sha(self):
        item = pull()
        item["merge_commit_sha"] = "bad"
        with self.assertRaises(detector.Incomplete):
            detector._pr_fields(item)

    def test_reject_invalid_head_sha(self):
        item = pull()
        item["head"]["sha"] = "bad"
        with self.assertRaises(detector.Incomplete):
            detector._pr_fields(item)

    def test_missing_required_context_becomes_missing_finding(self):
        findings = detector.findings_for_pull(
            pull(),
            [],
            ["required context"],
        )
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].conclusion, "MISSING")
        self.assertEqual(findings[0].completed_at, "MISSING")

    def test_successful_context_has_no_finding(self):
        findings = detector.findings_for_pull(
            pull(),
            [api_run(1, name="required context", conclusion="success")],
            ["required context"],
        )
        self.assertEqual(findings, [])

    def test_failed_context_has_finding(self):
        findings = detector.findings_for_pull(
            pull(),
            [api_run(1, name="required context", conclusion="failure")],
            ["required context"],
        )
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].conclusion, "failure")

    def test_post_merge_success_does_not_override_pre_merge_failure(self):
        findings = detector.findings_for_pull(
            pull(),
            [
                api_run(
                    1,
                    name="required context",
                    conclusion="failure",
                    completed_at="2026-11-29T06:00:00Z",
                ),
                api_run(
                    2,
                    name="required context",
                    conclusion="success",
                    completed_at="2026-11-29T06:14:00Z",
                ),
            ],
            ["required context"],
        )
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].conclusion, "failure")

    def test_finding_identity_uses_merge_sha_context_conclusion(self):
        finding = detector.Finding(
            merge_sha=MERGE_SHA,
            head_sha=HEAD_SHA,
            context="required context",
            conclusion="failure",
            completed_at=COMPLETED_AT,
            merged_at=MERGED_AT,
        )
        self.assertEqual(
            finding.as_failure().key.subject,
            (MERGE_SHA, "required context", "failure"),
        )

    def test_render_preserves_context_text(self):
        finding = detector.Finding(
            merge_sha=MERGE_SHA,
            head_sha=HEAD_SHA,
            context="context with spaces",
            conclusion="failure",
            completed_at=COMPLETED_AT,
            merged_at=MERGED_AT,
        )
        self.assertEqual(
            finding.render(),
            f"RED_REQUIRED_MERGE {MERGE_SHA} context with spaces "
            f"failure {COMPLETED_AT} {MERGED_AT}",
        )


class PaginationTests(unittest.TestCase):
    def api(self):
        return detector.GitHubAPI("token")

    def test_total_count_is_lower_bound_not_exact_count(self):
        api = self.api()
        api.request = mock.Mock(
            return_value={
                "total_count": 1,
                "check_runs": [api_run(1)],
            }
        )
        result = api.paginated("https://example.test/check-runs")
        self.assertEqual(len(result), 1)

    def test_received_greater_than_total_count_is_allowed(self):
        api = self.api()
        api.request = mock.Mock(
            return_value={
                "total_count": 1,
                "check_runs": [api_run(1), api_run(2)],
            }
        )
        result = api.paginated("https://example.test/check-runs")
        self.assertEqual(len(result), 2)

    def test_received_less_than_total_count_is_incomplete(self):
        api = self.api()
        api.request = mock.Mock(
            return_value={
                "total_count": 3,
                "check_runs": [api_run(1)],
            }
        )
        with self.assertRaises(detector.Incomplete):
            api.paginated("https://example.test/check-runs")

    def test_three_pages_stop_on_short_third_page(self):
        api = self.api()
        pages = [
            {
                "total_count": 2 * detector.PER_PAGE + 1,
                "check_runs": [
                    api_run(index + 1)
                    for index in range(detector.PER_PAGE)
                ],
            },
            {
                "total_count": 2 * detector.PER_PAGE + 1,
                "check_runs": [
                    api_run(detector.PER_PAGE + index + 1)
                    for index in range(detector.PER_PAGE)
                ],
            },
            {
                "total_count": 2 * detector.PER_PAGE + 1,
                "check_runs": [api_run(2 * detector.PER_PAGE + 1)],
            },
        ]
        api.request = mock.Mock(side_effect=pages)
        result = api.paginated("https://example.test/check-runs")
        self.assertEqual(
            [item["id"] for item in result],
            list(range(1, 2 * detector.PER_PAGE + 2)),
        )
        self.assertEqual(api.request.call_count, 3)

    def test_empty_page_terminates_pagination(self):
        api = self.api()
        api.request = mock.Mock(
            side_effect=[
                {"total_count": 0, "check_runs": []},
            ]
        )
        self.assertEqual(
            api.paginated("https://example.test/check-runs"),
            [],
        )

    def test_malformed_collection_is_incomplete(self):
        api = self.api()
        api.request = mock.Mock(return_value={"total_count": 0})
        with self.assertRaises(detector.Incomplete):
            api.paginated("https://example.test/check-runs")

    def test_malformed_total_count_is_incomplete(self):
        api = self.api()
        api.request = mock.Mock(
            return_value={"total_count": "1", "check_runs": []}
        )
        with self.assertRaises(detector.Incomplete):
            api.paginated("https://example.test/check-runs")


class TransportTests(unittest.TestCase):
    def test_incomplete_read_is_wrapped_as_incomplete(self):
        api = detector.GitHubAPI("token")
        with mock.patch(
            "urllib.request.urlopen",
            side_effect=http.client.IncompleteRead(b'{"partial":', 10),
        ), mock.patch("check_red_required_merges.time.sleep") as sleep:
            with self.assertRaises(detector.Incomplete) as raised:
                api.request("https://api.github.com/test")
        self.assertIsInstance(raised.exception, detector.Incomplete)
        self.assertEqual(sleep.call_args_list, [mock.call(1), mock.call(2)])

    def test_connection_reset_is_wrapped_as_incomplete(self):
        api = detector.GitHubAPI("token")
        with mock.patch(
            "urllib.request.urlopen",
            side_effect=ConnectionResetError("reset"),
        ), mock.patch("check_red_required_merges.time.sleep"):
            with self.assertRaises(detector.Incomplete):
                api.request("https://api.github.com/test")

    def test_timeout_is_wrapped_as_incomplete(self):
        api = detector.GitHubAPI("token")
        with mock.patch(
            "urllib.request.urlopen",
            side_effect=TimeoutError("timed out"),
        ), mock.patch("check_red_required_merges.time.sleep"):
            with self.assertRaises(detector.Incomplete):
                api.request("https://api.github.com/test")

    def test_ssl_error_is_wrapped_as_incomplete(self):
        api = detector.GitHubAPI("token")
        with mock.patch(
            "urllib.request.urlopen",
            side_effect=detector.ssl.SSLError("TLS error"),
        ), mock.patch("check_red_required_merges.time.sleep"):
            with self.assertRaises(detector.Incomplete):
                api.request("https://api.github.com/test")

    def test_transport_failure_retries_three_times_then_incomplete(self):
        api = detector.GitHubAPI("token")
        with mock.patch(
            "urllib.request.urlopen",
            side_effect=ConnectionResetError("reset"),
        ) as urlopen, mock.patch(
            "check_red_required_merges.time.sleep"
        ) as sleep:
            with self.assertRaises(detector.Incomplete):
                api.request("https://api.github.com/test")

        self.assertEqual(urlopen.call_count, 3)
        self.assertEqual(sleep.call_args_list, [mock.call(1), mock.call(2)])

    def test_http_401_is_not_retried(self):
        api = detector.GitHubAPI("token")
        error = urllib.error.HTTPError(
            "https://api.github.com/test",
            401,
            "Unauthorized",
            {},
            None,
        )
        with mock.patch(
            "urllib.request.urlopen",
            side_effect=error,
        ) as urlopen, mock.patch(
            "check_red_required_merges.time.sleep"
        ) as sleep:
            with self.assertRaises(detector.Incomplete):
                api.request("https://api.github.com/test")

        self.assertEqual(urlopen.call_count, 1)
        sleep.assert_not_called()

    def test_http_5xx_is_retried_three_times(self):
        api = detector.GitHubAPI("token")

        def server_error():
            return urllib.error.HTTPError(
                "https://api.github.com/test",
                503,
                "Service Unavailable",
                {},
                None,
            )

        with mock.patch(
            "urllib.request.urlopen",
            side_effect=[server_error(), server_error(), server_error()],
        ) as urlopen, mock.patch(
            "check_red_required_merges.time.sleep"
        ) as sleep:
            with self.assertRaises(detector.Incomplete):
                api.request("https://api.github.com/test")

        self.assertEqual(urlopen.call_count, 3)
        self.assertEqual(sleep.call_args_list, [mock.call(1), mock.call(2)])


class CliTests(unittest.TestCase):
    def test_repo_alias_and_workflow_cli_arguments_are_accepted(self):
        args = detector.build_parser().parse_args(
            [
                "--repo",
                "oahcom/AiMemoryBrainArchitecture",
                "--since",
                "2026-11-28T00:00:00Z",
                "--limit",
                "200",
                "--baseline",
                "scripts/ci/baselines/red-required-merges.txt",
                "--format",
                "text",
            ]
        )
        self.assertEqual(args.repository, "oahcom/AiMemoryBrainArchitecture")
        self.assertEqual(args.since, "2026-11-28T00:00:00Z")
        self.assertEqual(args.limit, 200)
        self.assertEqual(args.format, "text")

    def test_repository_alias_is_accepted(self):
        args = detector.build_parser().parse_args(
            ["--repository", "example/project"]
        )
        self.assertEqual(args.repository, "example/project")

    def test_cli_defaults_match_workflow_contract(self):
        args = detector.build_parser().parse_args([])
        self.assertEqual(args.repository, detector.DEFAULT_REPOSITORY)
        self.assertEqual(args.limit, 200)
        self.assertEqual(args.baseline, detector.DEFAULT_BASELINE)
        self.assertEqual(
            args.required_contexts,
            detector.DEFAULT_REQUIRED_CONTEXTS,
        )
        self.assertEqual(args.format, "text")
        self.assertEqual(args.token_env, "GITHUB_TOKEN")

    def test_limit_must_be_at_least_one(self):
        with self.assertRaises(SystemExit) as raised:
            detector.build_parser().parse_args(["--limit", "0"])
        self.assertEqual(raised.exception.code, 2)

    def test_limit_must_be_an_integer(self):
        with self.assertRaises(SystemExit) as raised:
            detector.build_parser().parse_args(["--limit", "many"])
        self.assertEqual(raised.exception.code, 2)

    def test_since_takes_precedence_over_days(self):
        args = detector.build_parser().parse_args(
            ["--since", "2026-11-28T00:00:00Z", "--days", "2"]
        )
        until = detector.parse_timestamp("2026-11-29T00:00:00Z")
        since = (
            detector.parse_timestamp(args.since)
            if args.since
            else until - dt.timedelta(days=args.days)
        )
        self.assertEqual(
            since,
            detector.parse_timestamp("2026-11-28T00:00:00Z"),
        )

    def test_format_schema_is_accepted(self):
        args = detector.build_parser().parse_args(["--format", "schema"])
        self.assertEqual(args.format, "schema")


if __name__ == "__main__":
    unittest.main()
````

## 3. `scripts/ci/config/main-required-contexts.json`（目标格式，逐字）

````json
{
  "schema_version": "1",
  "inventories": [
    {
      "effective_from": "2026-11-28T00:00:00Z",
      "effective_until": null,
      "source": "Observed main branch required-context snapshot supplied for AID-2026-034; observed at 2026-11-28T17:39:00Z",
      "note": "This is an explicitly bounded observational inventory, not an authoritative GitHub branch-protection or ruleset declaration. Do not infer required contexts from Check Runs present on a PR head.",
      "contexts": [
        "GOV-DOC-001 structural checks",
        "Branch freshness vs base",
        "audit",
        "GOV-DOC-002 metadata checks",
        "BMCP protocol index (hard gate)",
        "BMCP conformance suite (hard gate)",
        "Schema non-empty audit (hard gate)",
        "Bilingual docs coverage (ratchet)",
        "Rust clippy (hard gate)",
        "Repository hygiene (hard gate)",
        "Rust format (hard gate)",
        "Rust doctests (hard gate)",
        "Session Evidence",
        "Session Evidence self-test (base)",
        "Session Evidence self-test (head)",
        "rust-workspace-test"
      ]
    }
  ]
}
````

---

输出两份 `===FILE===` 完整文件（第一行写路径）。保留全部 53 个现有测试，新增 8 项 inventory 测试。不改 workflow，不解释。

<!-- round 10 : N35-aid034-semantics.md -->
# 最后一轮语义收敛：窗口精确化 + MISSING 不计入 ratchet + 403 限速重试

## 实测发现

### D6 `--since` 只到「日」粒度，窗口外 PR 泄漏进结果

`merged_pull_requests()` 只把 `since.date()` / `until.date()` 放进搜索限定符：

```python
f"merged:>={since.date().isoformat()} "
f"merged:<={until.date().isoformat()}"
```

`--since 2026-11-28T07:00:00Z` 实际搜索 `merged:>=2026-11-28`，**小时精度丢失**。实测窗口 11-28T07:00 ~ 11-29T07:00，输出里出现了 `merged_at` 为 `2026-11-24T21:09:15Z`、`2026-11-25T01:26:23Z` 等窗口外记录。

修：搜索仍用日粒度（API 限制），但拿到 PR detail 后**必须**做客户端精确过滤 `since <= merged_at <= until`，窗口外直接丢弃，并在 summary 里报 `filtered_out_of_window=<n>`。

### D7 `MISSING` 淹没信号

窗口内实测 **444** 条 finding，其中 `MISSING` **432** 条（110 个 PR），真实非 success 结论只有 **12** 条。

「required context 在 head 上根本没有 run」与「required context 红了」是两件事：前者可能是 workflow 路径过滤未触发，API 无法区分，把它当成治理违规会让 ratchet 失去意义。

修：`MISSING` 仍然是 finding 类型、仍然逐条输出（可观测性），但**不参与 baseline 比较**，只计入 summary：

```text
RED_REQUIRED_MERGES_SUMMARY total=<n> red=<n> missing=<n> baselined=<n> new=<n> filtered_out_of_window=<n>
```

退出码只看 `red` 类新增（`conclusion != "MISSING"`）是否超出 baseline。baseline 文件格式不变，仍可存放 `MISSING` 记录（历史兼容），但比较时跳过。

### D8 403 限速被当成确定性失败

```text
check_red_required_merges.Incomplete: GitHub API returned HTTP 403: {"message": "API rate limit exceeded for user ID 81014746. ..."}
```

403 且响应体含 `rate limit` → **可重试**，退避 `(5, 15, 45)` 秒，最多 3 次；403 不含 rate limit、401、404、422 仍立即 `Incomplete`。

## 输出

两份 `===FILE===` 完整文件，第一行写路径，保留全部 61 个现有测试：

1. `scripts/ci/check_red_required_merges.py`
2. `scripts/ci/test_check_red_required_merges.py`

新增测试：窗口外 PR 被过滤且计数正确；`MISSING` 不进 baseline 比较（构造 baseline 含 MISSING 记录时不产生 new）；403+rate limit 重试 3 次后成功；403 无 rate limit 立即 Incomplete。

不变项：锚点 `head.sha`；记录键 `merge_commit_sha + context + conclusion`；同 `completed_at` 同结论取 `id` 最大；有效期 inventory 选取；`--diff-base` fail-closed；CLI 面；标准库；无 BOM；LF。

## 附：当前两份文件（逐字，用于在原文件上修改）

### `scripts/ci/check_red_required_merges.py`

````python
#!/usr/bin/env python3
"""Detect required check runs that were red when a PR was merged into main.

Exit codes:
  0: no new findings
  1: one or more new findings
  2: evidence is incomplete or ambiguous
"""
from __future__ import annotations

import argparse
import datetime as dt
import http.client
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any, Iterable

from failure_set_diff import (
    Failure,
    FailureSetError,
    compare_failure_sets,
    make_failure_key,
)


API_ROOT = "https://api.github.com"
DEFAULT_REPOSITORY = "oahcom/AiMemoryBrainArchitecture"
DEFAULT_WINDOW_DAYS = 30
DEFAULT_LIMIT = 200
DEFAULT_BASELINE = "scripts/ci/baselines/red-required-merges.txt"
DEFAULT_REQUIRED_CONTEXTS = "scripts/ci/config/main-required-contexts.json"
PER_PAGE = 100
MAX_ATTEMPTS = 3
RETRY_BACKOFF_SECONDS = (1, 2)
CHECKER = "red-required-merges"
VIOLATION_TYPE = "RED_REQUIRED_MERGE"

REQUIRED_CONTEXTS = (
    "GOV-DOC-001 structural checks",
    "Branch freshness vs base",
    "audit",
    "GOV-DOC-002 metadata checks",
    "BMCP protocol index (hard gate)",
    "BMCP conformance suite (hard gate)",
    "Schema non-empty audit (hard gate)",
    "Bilingual docs coverage (ratchet)",
    "Rust clippy (hard gate)",
    "Repository hygiene (hard gate)",
    "Rust format (hard gate)",
    "Rust doctests (hard gate)",
    "Session Evidence",
    "Session Evidence self-test (base)",
    "Session Evidence self-test (head)",
    "rust-workspace-test",
)

SHA_RE = re.compile(r"^[0-9a-f]{40}$")


class Incomplete(Exception):
    """Raised when the evidence cannot support a trustworthy verdict."""


def parse_timestamp(value: str) -> dt.datetime:
    if not isinstance(value, str) or not value:
        raise Incomplete(f"invalid timestamp: {value!r}")
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise Incomplete(f"invalid timestamp: {value!r}") from exc
    if parsed.tzinfo is None:
        raise Incomplete(f"timestamp has no timezone: {value!r}")
    return parsed.astimezone(dt.timezone.utc)


def utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def isoformat_z(value: dt.datetime) -> str:
    return value.astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def positive_int(value: str) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise argparse.ArgumentTypeError("must be an integer") from exc
    if parsed < 1:
        raise argparse.ArgumentTypeError("must be greater than or equal to 1")
    return parsed


@dataclass(frozen=True)
class RequiredContextInventory:
    effective_from: dt.datetime
    effective_until: dt.datetime | None
    contexts: tuple[str, ...]

    def contains(self, merged_at: dt.datetime) -> bool:
        return (
            self.effective_from <= merged_at
            and (
                self.effective_until is None
                or merged_at < self.effective_until
            )
        )


@dataclass(frozen=True)
class CheckRun:
    name: str
    run_id: int
    status: str
    conclusion: str | None
    started_at: str | None
    completed_at: str | None

    @classmethod
    def from_api(cls, item: dict[str, Any]) -> "CheckRun":
        try:
            name = item["name"]
            run_id = item["id"]
            status = item["status"]
        except (KeyError, TypeError) as exc:
            raise Incomplete(f"malformed check run: {item!r}") from exc

        if not isinstance(name, str):
            raise Incomplete(f"check run has invalid name: {item!r}")
        if not isinstance(run_id, int) or isinstance(run_id, bool):
            raise Incomplete(f"check run has invalid id: {item!r}")
        if not isinstance(status, str):
            raise Incomplete(f"check run has invalid status: {item!r}")

        conclusion = item.get("conclusion")
        started_at = item.get("started_at")
        completed_at = item.get("completed_at")

        if conclusion is not None and not isinstance(conclusion, str):
            raise Incomplete(f"check run has invalid conclusion: {item!r}")
        if started_at is not None and not isinstance(started_at, str):
            raise Incomplete(f"check run has invalid started_at: {item!r}")
        if completed_at is not None and not isinstance(completed_at, str):
            raise Incomplete(f"check run has invalid completed_at: {item!r}")

        return cls(
            name=name,
            run_id=run_id,
            status=status,
            conclusion=conclusion,
            started_at=started_at,
            completed_at=completed_at,
        )


@dataclass(frozen=True)
class Finding:
    merge_sha: str
    head_sha: str
    context: str
    conclusion: str
    completed_at: str
    merged_at: str

    def render(self) -> str:
        return (
            f"{VIOLATION_TYPE} {self.merge_sha} {self.context} "
            f"{self.conclusion} {self.completed_at} {self.merged_at}"
        )

    def as_failure(self) -> Failure:
        return Failure(
            key=make_failure_key(
                CHECKER,
                VIOLATION_TYPE,
                self.merge_sha,
                self.context,
                self.conclusion,
            ),
            evidence={
                "head_sha": self.head_sha,
                "completed_at": self.completed_at,
                "merged_at": self.merged_at,
            },
        )

    def to_dict(self) -> dict[str, str]:
        return {
            "type": VIOLATION_TYPE,
            "merge_sha": self.merge_sha,
            "head_sha": self.head_sha,
            "context": self.context,
            "conclusion": self.conclusion,
            "completed_at": self.completed_at,
            "merged_at": self.merged_at,
        }


class GitHubAPI:
    def __init__(
        self,
        token: str,
        repository: str = DEFAULT_REPOSITORY,
        timeout: float = 30.0,
    ) -> None:
        if not token:
            raise Incomplete("GITHUB_TOKEN is missing")
        if "/" not in repository:
            raise Incomplete(f"invalid repository: {repository!r}")
        self.token = token
        self.repository = repository
        self.timeout = timeout

    @staticmethod
    def _is_retryable_transport_error(exc: BaseException) -> bool:
        return isinstance(
            exc,
            (
                http.client.HTTPException,
                ConnectionError,
                ssl.SSLError,
                TimeoutError,
                OSError,
            ),
        )

    @staticmethod
    def _read_http_error_body(exc: urllib.error.HTTPError) -> str:
        try:
            return exc.read().decode("utf-8", errors="replace")
        except (
            http.client.HTTPException,
            ConnectionError,
            ssl.SSLError,
            TimeoutError,
            OSError,
        ):
            return ""

    def request(self, url: str) -> dict[str, Any]:
        request = urllib.request.Request(
            url,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {self.token}",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "check-red-required-merges",
            },
        )

        last_transport_error: BaseException | None = None

        for attempt in range(MAX_ATTEMPTS):
            try:
                with urllib.request.urlopen(
                    request,
                    timeout=self.timeout,
                ) as response:
                    raw = response.read()

            except urllib.error.HTTPError as exc:
                if 500 <= exc.code <= 599:
                    body = self._read_http_error_body(exc)
                    last_transport_error = exc
                    if attempt + 1 < MAX_ATTEMPTS:
                        time.sleep(RETRY_BACKOFF_SECONDS[attempt])
                        continue
                    raise Incomplete(
                        f"GitHub API returned HTTP {exc.code} after "
                        f"{MAX_ATTEMPTS} attempts: {body[:500]}"
                    ) from exc

                body = self._read_http_error_body(exc)
                raise Incomplete(
                    f"GitHub API returned HTTP {exc.code}: {body[:500]}"
                ) from exc

            except (
                http.client.HTTPException,
                ConnectionError,
                ssl.SSLError,
                TimeoutError,
                OSError,
            ) as exc:
                last_transport_error = exc
                if attempt + 1 < MAX_ATTEMPTS:
                    time.sleep(RETRY_BACKOFF_SECONDS[attempt])
                    continue
                raise Incomplete(
                    "GitHub API response was incomplete or transport failed "
                    f"after {MAX_ATTEMPTS} attempts: {exc}"
                ) from exc

            try:
                payload = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise Incomplete(
                    f"GitHub API returned invalid JSON for {url}"
                ) from exc

            if not isinstance(payload, dict):
                raise Incomplete(
                    f"GitHub API returned a non-object JSON payload: {url}"
                )
            return payload

        raise Incomplete(
            "GitHub API transport failed"
            + (
                f": {last_transport_error}"
                if last_transport_error is not None
                else ""
            )
        )

    @staticmethod
    def _items(payload: dict[str, Any], url: str) -> tuple[list[Any], int]:
        collection = None
        for key in ("check_runs", "items", "pulls"):
            if key in payload:
                collection = payload[key]
                break
        if not isinstance(collection, list):
            raise Incomplete(f"GitHub API response has no item list: {url}")

        total_count = payload.get("total_count")
        if (
            not isinstance(total_count, int)
            or isinstance(total_count, bool)
            or total_count < 0
        ):
            raise Incomplete(f"GitHub API response has invalid total_count: {url}")
        return collection, total_count

    def paginated(
        self,
        url: str,
        *,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """Read pages until a short page or an explicit result limit."""
        if limit is not None and limit < 1:
            raise Incomplete("pagination limit must be greater than or equal to 1")

        parsed = urllib.parse.urlparse(url)
        query = urllib.parse.parse_qs(parsed.query, keep_blank_values=True)
        query["per_page"] = [str(PER_PAGE)]
        query["page"] = ["1"]
        page_url = urllib.parse.urlunparse(
            parsed._replace(query=urllib.parse.urlencode(query, doseq=True))
        )

        received: list[dict[str, Any]] = []
        expected_total: int | None = None
        page_number = 1
        intentionally_limited = False

        while True:
            payload = self.request(page_url)
            items, total_count = self._items(payload, page_url)

            if expected_total is None:
                expected_total = total_count

            for item in items:
                if not isinstance(item, dict):
                    raise Incomplete(
                        f"GitHub API page {page_number} contains a malformed item"
                    )
                received.append(item)

            if limit is not None and len(received) >= limit:
                received = received[:limit]
                intentionally_limited = (
                    len(received) < expected_total
                    or len(items) == PER_PAGE
                )
                break

            if len(items) < PER_PAGE:
                break

            page_number += 1
            next_query = dict(query)
            next_query["page"] = [str(page_number)]
            page_url = urllib.parse.urlunparse(
                parsed._replace(
                    query=urllib.parse.urlencode(next_query, doseq=True)
                )
            )

        assert expected_total is not None
        if not intentionally_limited and len(received) < expected_total:
            raise Incomplete(
                "GitHub API pagination incomplete: "
                f"received {len(received)} items but total_count lower bound "
                f"is {expected_total}"
            )
        return received

    def merged_pull_requests(
        self,
        since: dt.datetime,
        until: dt.datetime,
        limit: int = DEFAULT_LIMIT,
    ) -> list[dict[str, Any]]:
        query = (
            f"repo:{self.repository} is:pr is:merged "
            f"merged:>={since.date().isoformat()} "
            f"merged:<={until.date().isoformat()}"
        )
        url = f"{API_ROOT}/search/issues?{urllib.parse.urlencode({'q': query})}"
        items = self.paginated(url, limit=limit)
        pulls: list[dict[str, Any]] = []

        for item in items:
            number = item.get("number")
            if not isinstance(number, int) or isinstance(number, bool):
                raise Incomplete(f"search result has invalid PR number: {item!r}")
            detail = self.request(
                f"{API_ROOT}/repos/{self.repository}/pulls/{number}"
            )
            pulls.append(detail)

        return pulls

    def check_runs_for_head(self, head_sha: str) -> list[dict[str, Any]]:
        if not SHA_RE.fullmatch(head_sha):
            raise Incomplete(f"invalid PR head SHA: {head_sha!r}")
        url = (
            f"{API_ROOT}/repos/{self.repository}/commits/"
            f"{head_sha}/check-runs"
        )
        return self.paginated(url)


def _validate_contexts(contexts: Any) -> tuple[str, ...]:
    if not isinstance(contexts, list) or not contexts:
        raise Incomplete(
            "required-context inventory has no non-empty contexts list"
        )
    if any(not isinstance(item, str) or not item.strip() for item in contexts):
        raise Incomplete("required-context inventory contains an invalid context")
    if len(set(contexts)) != len(contexts):
        raise Incomplete("required-context inventory contains duplicate contexts")
    return tuple(contexts)


def _required_contexts(
    path: str | None,
) -> tuple[RequiredContextInventory, ...]:
    """Load effective-dated inventories, retaining legacy flat-file support."""
    if path is None:
        return (
            RequiredContextInventory(
                effective_from=dt.datetime.min.replace(tzinfo=dt.timezone.utc),
                effective_until=None,
                contexts=REQUIRED_CONTEXTS,
            ),
        )

    try:
        with open(path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise Incomplete(f"cannot read required-context inventory: {exc}") from exc

    if not isinstance(payload, dict):
        raise Incomplete("required-context inventory must be a JSON object")

    # Backward-compatible legacy format: one inventory with no upper bound.
    if "contexts" in payload:
        contexts = _validate_contexts(payload.get("contexts"))
        return (
            RequiredContextInventory(
                effective_from=dt.datetime.min.replace(tzinfo=dt.timezone.utc),
                effective_until=None,
                contexts=contexts,
            ),
        )

    raw_inventories = payload.get("inventories")
    if not isinstance(raw_inventories, list) or not raw_inventories:
        raise Incomplete(
            "required-context inventory has no non-empty inventories list"
        )

    schema_version = payload.get("schema_version")
    if schema_version is not None and schema_version != "1":
        raise Incomplete(
            f"unsupported required-context inventory schema_version: "
            f"{schema_version!r}"
        )

    inventories: list[RequiredContextInventory] = []
    for index, raw_inventory in enumerate(raw_inventories, start=1):
        if not isinstance(raw_inventory, dict):
            raise Incomplete(
                f"required-context inventory entry {index} must be an object"
            )

        effective_from_value = raw_inventory.get("effective_from")
        effective_until_value = raw_inventory.get("effective_until")

        effective_from = parse_timestamp(effective_from_value)
        effective_until = (
            None
            if effective_until_value is None
            else parse_timestamp(effective_until_value)
        )
        if (
            effective_until is not None
            and effective_until <= effective_from
        ):
            raise Incomplete(
                f"required-context inventory entry {index} has an invalid "
                "effective interval"
            )

        contexts = _validate_contexts(raw_inventory.get("contexts"))
        inventories.append(
            RequiredContextInventory(
                effective_from=effective_from,
                effective_until=effective_until,
                contexts=contexts,
            )
        )

    return tuple(inventories)


def required_contexts_for_merge(
    inventories: Iterable[RequiredContextInventory],
    merged_at: dt.datetime,
) -> tuple[str, ...]:
    """Select the unique inventory active at merge time.

    If no inventory covers the merge timestamp, return the ordered union of
    all known contexts. The caller will consequently record each one as
    MISSING rather than silently skipping the PR or using a current snapshot.
    """
    inventory_list = tuple(inventories)
    matches = [
        inventory
        for inventory in inventory_list
        if inventory.contains(merged_at)
    ]

    if len(matches) > 1:
        raise Incomplete(
            "required-context inventories overlap at "
            f"{isoformat_z(merged_at)}"
        )
    if len(matches) == 1:
        return matches[0].contexts

    union: list[str] = []
    seen: set[str] = set()
    for inventory in inventory_list:
        for context in inventory.contexts:
            if context not in seen:
                seen.add(context)
                union.append(context)
    return tuple(union)


def _pr_fields(pull: dict[str, Any]) -> tuple[int, str, str, dt.datetime]:
    number = pull.get("number")
    merge_sha = pull.get("merge_commit_sha")
    head = pull.get("head")
    merged_at_value = pull.get("merged_at")

    if not isinstance(number, int) or isinstance(number, bool):
        raise Incomplete(f"PR has invalid number: {pull!r}")
    if not isinstance(merge_sha, str) or not SHA_RE.fullmatch(merge_sha):
        raise Incomplete(f"PR #{number} has invalid merge_commit_sha")
    if not isinstance(head, dict):
        raise Incomplete(f"PR #{number} has no head object")
    head_sha = head.get("sha")
    if not isinstance(head_sha, str) or not SHA_RE.fullmatch(head_sha):
        raise Incomplete(f"PR #{number} has invalid head.sha")
    merged_at = parse_timestamp(merged_at_value)
    return number, merge_sha, head_sha, merged_at


def select_latest_runs(
    runs: Iterable[CheckRun],
    merged_at: dt.datetime,
) -> dict[str, CheckRun]:
    """Select the latest eligible run per context deterministically."""
    candidates: dict[str, list[tuple[dt.datetime, CheckRun]]] = {}

    for run in runs:
        if run.status != "completed":
            continue
        if run.completed_at is None:
            continue

        completed_at = parse_timestamp(run.completed_at)
        if completed_at > merged_at:
            continue
        if run.conclusion is None:
            raise Incomplete(
                f"completed run has no conclusion for context {run.name!r}"
            )

        candidates.setdefault(run.name, []).append((completed_at, run))

    selected: dict[str, CheckRun] = {}
    for context, entries in candidates.items():
        latest_time = max(timestamp for timestamp, _ in entries)
        latest_runs = [
            run for timestamp, run in entries if timestamp == latest_time
        ]

        conclusions = {run.conclusion for run in latest_runs}
        if len(conclusions) != 1:
            details = [
                {
                    "id": run.run_id,
                    "conclusion": run.conclusion,
                    "completed_at": run.completed_at,
                }
                for run in sorted(latest_runs, key=lambda item: item.run_id)
            ]
            raise Incomplete(
                f"PR has ambiguous latest runs for context {context!r}: "
                f"{json.dumps(details, ensure_ascii=False, sort_keys=True)}"
            )

        selected[context] = max(latest_runs, key=lambda item: item.run_id)

    return selected


def findings_for_pull(
    pull: dict[str, Any],
    raw_runs: Iterable[dict[str, Any]],
    required_contexts: Iterable[str],
) -> list[Finding]:
    number, merge_sha, head_sha, merged_at = _pr_fields(pull)
    runs = [CheckRun.from_api(item) for item in raw_runs]
    latest = select_latest_runs(runs, merged_at)

    findings: list[Finding] = []
    for context in required_contexts:
        run = latest.get(context)
        if run is None:
            findings.append(
                Finding(
                    merge_sha=merge_sha,
                    head_sha=head_sha,
                    context=context,
                    conclusion="MISSING",
                    completed_at="MISSING",
                    merged_at=isoformat_z(merged_at),
                )
            )
        elif run.conclusion != "success":
            assert run.completed_at is not None
            findings.append(
                Finding(
                    merge_sha=merge_sha,
                    head_sha=head_sha,
                    context=context,
                    conclusion=run.conclusion,
                    completed_at=isoformat_z(parse_timestamp(run.completed_at)),
                    merged_at=isoformat_z(merged_at),
                )
            )

    return findings


def load_baseline(path: str | None) -> list[Failure]:
    if path is None:
        return []
    try:
        with open(path, "r", encoding="utf-8") as handle:
            lines = handle.readlines()
    except OSError as exc:
        raise Incomplete(f"cannot read baseline: {exc}") from exc

    failures: list[Failure] = []
    for line_number, raw_line in enumerate(lines, start=1):
        line = raw_line.rstrip("\r\n")
        if not line or line.startswith("#"):
            continue

        parts = line.split(" ", 2)
        if len(parts) != 3 or parts[0] != VIOLATION_TYPE:
            raise Incomplete(f"invalid baseline line {line_number}: {line!r}")

        merge_sha = parts[1]
        tail = parts[2].rsplit(" ", 3)
        if len(tail) != 4:
            raise Incomplete(f"invalid baseline line {line_number}: {line!r}")
        context, conclusion, completed_at, merged_at = tail

        if not SHA_RE.fullmatch(merge_sha):
            raise Incomplete(f"invalid baseline merge SHA on line {line_number}")
        if not context.strip() or not conclusion.strip():
            raise Incomplete(f"invalid baseline identity on line {line_number}")

        failures.append(
            Failure(
                key=make_failure_key(
                    CHECKER, VIOLATION_TYPE, merge_sha, context, conclusion
                ),
                evidence={
                    "completed_at": completed_at,
                    "merged_at": merged_at,
                },
            )
        )
    return failures


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repo",
        "--repository",
        dest="repository",
        default=DEFAULT_REPOSITORY,
        help=f"GitHub repository (default: {DEFAULT_REPOSITORY})",
    )
    parser.add_argument(
        "--days",
        type=positive_int,
        default=DEFAULT_WINDOW_DAYS,
        help="fallback lookback window when --since is omitted",
    )
    parser.add_argument(
        "--since",
        help="inclusive ISO8601 lower bound; takes precedence over --days",
    )
    parser.add_argument(
        "--until",
        help="inclusive ISO8601 upper bound (default: current UTC time)",
    )
    parser.add_argument(
        "--limit",
        type=positive_int,
        default=DEFAULT_LIMIT,
        help=f"maximum number of merged PRs to inspect (default: {DEFAULT_LIMIT})",
    )
    parser.add_argument(
        "--baseline",
        default=DEFAULT_BASELINE,
        help=f"baseline file (default: {DEFAULT_BASELINE})",
    )
    parser.add_argument(
        "--required-contexts",
        default=DEFAULT_REQUIRED_CONTEXTS,
        help=f"required-context inventory (default: {DEFAULT_REQUIRED_CONTEXTS})",
    )
    parser.add_argument(
        "--format",
        choices=("text", "schema"),
        default="text",
        help="output format (default: text)",
    )
    parser.add_argument("--diff-base")
    parser.add_argument("--commit")
    parser.add_argument(
        "--token-env",
        default="GITHUB_TOKEN",
        help="environment variable containing the GitHub token",
    )
    parser.add_argument("--token", help=argparse.SUPPRESS)
    return parser


def _schema_output(
    since: dt.datetime,
    until: dt.datetime,
    repository: str,
    limit: int,
    findings: list[Finding],
    new_failures: list[Failure],
) -> dict[str, Any]:
    new_keys = {failure.key for failure in new_failures}
    new_findings = [
        finding
        for finding in findings
        if finding.as_failure().key in new_keys
    ]
    return {
        "schema_version": 1,
        "checker": CHECKER,
        "repository": repository,
        "since": isoformat_z(since),
        "until": isoformat_z(until),
        "limit": limit,
        "finding_count": len(findings),
        "new_finding_count": len(new_findings),
        "findings": [finding.to_dict() for finding in findings],
        "new_findings": [finding.to_dict() for finding in new_findings],
    }


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.diff_base is not None:
            if not args.commit:
                raise Incomplete("--diff-base requires --commit")
            raise Incomplete(
                "--diff-base is fail-closed: live REST Check Runs cannot "
                "reconstruct immutable historical base/candidate snapshots"
            )
        if args.commit and args.diff_base is None:
            raise Incomplete("--commit may only be used with --diff-base")

        inventories = _required_contexts(args.required_contexts)
        baseline = load_baseline(args.baseline)

        until = parse_timestamp(args.until) if args.until else utc_now()
        since = (
            parse_timestamp(args.since)
            if args.since
            else until - dt.timedelta(days=args.days)
        )
        if since > until:
            raise Incomplete("--since is later than --until")

        token = args.token or os.environ.get(args.token_env)
        api = GitHubAPI(token or "", args.repository)
        pulls = api.merged_pull_requests(since, until, limit=args.limit)

        observed: list[Finding] = []
        for pull_item in pulls:
            number, _, head_sha, merged_at = _pr_fields(pull_item)
            try:
                contexts = required_contexts_for_merge(inventories, merged_at)
                check_runs = api.check_runs_for_head(head_sha)
                observed.extend(
                    findings_for_pull(pull_item, check_runs, contexts)
                )
            except Incomplete as exc:
                raise Incomplete(f"PR #{number}: {exc}") from exc

        new_failures = compare_failure_sets(
            baseline,
            [finding.as_failure() for finding in observed],
        )

        if args.format == "schema":
            print(
                json.dumps(
                    _schema_output(
                        since,
                        until,
                        args.repository,
                        args.limit,
                        observed,
                        new_failures,
                    ),
                    ensure_ascii=False,
                    sort_keys=True,
                )
            )
        else:
            new_keys = {failure.key for failure in new_failures}
            for finding in observed:
                if finding.as_failure().key in new_keys:
                    print(finding.render())
            print(f"FINDINGS: new={len(new_failures)}")

        return 1 if new_failures else 0

    except (Incomplete, FailureSetError) as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
````

### `scripts/ci/test_check_red_required_merges.py`

````python
from __future__ import annotations

import datetime as dt
import http.client
import json
import os
import tempfile
import unittest
import urllib.error
from unittest import mock

import check_red_required_merges as detector


MERGED_AT = "2026-11-29T06:13:33Z"
COMPLETED_AT = "2026-11-29T06:03:28Z"
HEAD_SHA = "a36ed99939f414cd7e85cdb19799b0f3c2c2c649"
MERGE_SHA = "87e83795dbef99dff98a0d48d6fed28e3a768578"


def api_run(
    run_id: int,
    *,
    name: str = "Work Item manifest schema (read-only baseline)",
    conclusion: str = "success",
    completed_at: str | None = COMPLETED_AT,
    started_at: str | None = "2026-11-29T06:02:58Z",
    status: str = "completed",
) -> dict:
    return {
        "id": run_id,
        "name": name,
        "status": status,
        "conclusion": conclusion,
        "started_at": started_at,
        "completed_at": completed_at,
    }


def pull() -> dict:
    return {
        "number": 1619,
        "merge_commit_sha": MERGE_SHA,
        "head": {"sha": HEAD_SHA},
        "merged_at": MERGED_AT,
    }


class TimestampTests(unittest.TestCase):
    def test_parse_utc_z(self):
        self.assertEqual(
            detector.parse_timestamp("2026-11-29T06:13:33Z").tzinfo,
            dt.timezone.utc,
        )

    def test_parse_offset(self):
        value = detector.parse_timestamp("2026-11-29T14:13:33+08:00")
        self.assertEqual(value, detector.parse_timestamp(MERGED_AT))

    def test_reject_invalid_timestamp(self):
        with self.assertRaises(detector.Incomplete):
            detector.parse_timestamp("not-a-time")

    def test_reject_timestamp_without_timezone(self):
        with self.assertRaises(detector.Incomplete):
            detector.parse_timestamp("2026-11-29T06:13:33")

    def test_format_timestamp_utc(self):
        self.assertEqual(
            detector.isoformat_z(detector.parse_timestamp(MERGED_AT)),
            MERGED_AT,
        )


class CheckRunParsingTests(unittest.TestCase):
    def test_parse_valid_check_run(self):
        run = detector.CheckRun.from_api(api_run(10))
        self.assertEqual(run.run_id, 10)
        self.assertEqual(
            run.name,
            "Work Item manifest schema (read-only baseline)",
        )

    def test_reject_missing_id(self):
        item = api_run(10)
        del item["id"]
        with self.assertRaises(detector.Incomplete):
            detector.CheckRun.from_api(item)

    def test_reject_non_integer_id(self):
        with self.assertRaises(detector.Incomplete):
            detector.CheckRun.from_api(api_run("10"))

    def test_reject_non_string_name(self):
        item = api_run(10)
        item["name"] = None
        with self.assertRaises(detector.Incomplete):
            detector.CheckRun.from_api(item)

    def test_reject_non_string_status(self):
        item = api_run(10)
        item["status"] = None
        with self.assertRaises(detector.Incomplete):
            detector.CheckRun.from_api(item)

    def test_reject_non_string_conclusion(self):
        item = api_run(10)
        item["conclusion"] = 1
        with self.assertRaises(detector.Incomplete):
            detector.CheckRun.from_api(item)


class LatestRunSelectionTests(unittest.TestCase):
    def setUp(self):
        self.merged_at = detector.parse_timestamp(MERGED_AT)
        self.context = "Work Item manifest schema (read-only baseline)"

    def test_select_single_completed_run(self):
        selected = detector.select_latest_runs(
            [detector.CheckRun.from_api(api_run(1))],
            self.merged_at,
        )
        self.assertEqual(selected[self.context].run_id, 1)

    def test_ignore_in_progress_run(self):
        selected = detector.select_latest_runs(
            [
                detector.CheckRun.from_api(
                    api_run(1, status="in_progress", conclusion=None)
                )
            ],
            self.merged_at,
        )
        self.assertNotIn(self.context, selected)

    def test_ignore_completed_run_without_completed_at(self):
        selected = detector.select_latest_runs(
            [detector.CheckRun.from_api(api_run(1, completed_at=None))],
            self.merged_at,
        )
        self.assertNotIn(self.context, selected)

    def test_ignore_run_completed_after_merge(self):
        selected = detector.select_latest_runs(
            [
                detector.CheckRun.from_api(
                    api_run(1, completed_at="2026-11-29T06:14:00Z")
                )
            ],
            self.merged_at,
        )
        self.assertNotIn(self.context, selected)

    def test_accept_run_completed_exactly_at_merge(self):
        selected = detector.select_latest_runs(
            [detector.CheckRun.from_api(api_run(1, completed_at=MERGED_AT))],
            self.merged_at,
        )
        self.assertEqual(selected[self.context].run_id, 1)

    def test_choose_latest_completed_timestamp(self):
        older = api_run(1, completed_at="2026-11-29T06:00:00Z")
        newer = api_run(2, completed_at="2026-11-29T06:01:00Z")
        selected = detector.select_latest_runs(
            [
                detector.CheckRun.from_api(older),
                detector.CheckRun.from_api(newer),
            ],
            self.merged_at,
        )
        self.assertEqual(selected[self.context].run_id, 2)

    def test_same_latest_timestamp_same_conclusion_chooses_highest_id(self):
        lower_id = detector.CheckRun.from_api(api_run(141248808570))
        higher_id = detector.CheckRun.from_api(api_run(141251583087))
        selected = detector.select_latest_runs(
            [lower_id, higher_id],
            self.merged_at,
        )
        self.assertEqual(selected[self.context].run_id, 141251583087)
        self.assertEqual(selected[self.context].conclusion, "success")

    def test_same_latest_timestamp_same_conclusion_order_independent(self):
        low = detector.CheckRun.from_api(api_run(100))
        high = detector.CheckRun.from_api(api_run(200))
        first = detector.select_latest_runs([low, high], self.merged_at)
        second = detector.select_latest_runs([high, low], self.merged_at)
        self.assertEqual(first[self.context].run_id, 200)
        self.assertEqual(second[self.context].run_id, 200)

    def test_same_latest_timestamp_different_conclusions_is_incomplete(self):
        success = detector.CheckRun.from_api(
            api_run(100, conclusion="success")
        )
        failure = detector.CheckRun.from_api(
            api_run(200, conclusion="failure")
        )
        with self.assertRaises(detector.Incomplete):
            detector.select_latest_runs([success, failure], self.merged_at)

    def test_different_conclusion_at_older_timestamp_does_not_make_ambiguous(self):
        older_failure = detector.CheckRun.from_api(
            api_run(
                100,
                conclusion="failure",
                completed_at="2026-11-29T06:00:00Z",
            )
        )
        latest_success = detector.CheckRun.from_api(
            api_run(200, conclusion="success", completed_at=COMPLETED_AT)
        )
        selected = detector.select_latest_runs(
            [older_failure, latest_success],
            self.merged_at,
        )
        self.assertEqual(selected[self.context].run_id, 200)
        self.assertEqual(selected[self.context].conclusion, "success")

    def test_completed_run_without_conclusion_is_incomplete(self):
        with self.assertRaises(detector.Incomplete):
            detector.select_latest_runs(
                [detector.CheckRun.from_api(api_run(1, conclusion=None))],
                self.merged_at,
            )

    def test_equal_timestamp_failure_and_success_is_ambiguous(self):
        green = detector.CheckRun.from_api(
            api_run(141248808570, conclusion="success")
        )
        red = detector.CheckRun.from_api(
            api_run(141251583087, conclusion="failure")
        )
        with self.assertRaises(detector.Incomplete):
            detector.select_latest_runs([green, red], self.merged_at)


class FindingTests(unittest.TestCase):
    def test_pull_fields_use_head_sha_and_merge_sha(self):
        number, merge_sha, head_sha, merged_at = detector._pr_fields(pull())
        self.assertEqual(number, 1619)
        self.assertEqual(merge_sha, MERGE_SHA)
        self.assertEqual(head_sha, HEAD_SHA)
        self.assertEqual(detector.isoformat_z(merged_at), MERGED_AT)

    def test_reject_invalid_merge_sha(self):
        item = pull()
        item["merge_commit_sha"] = "bad"
        with self.assertRaises(detector.Incomplete):
            detector._pr_fields(item)

    def test_reject_invalid_head_sha(self):
        item = pull()
        item["head"]["sha"] = "bad"
        with self.assertRaises(detector.Incomplete):
            detector._pr_fields(item)

    def test_missing_required_context_becomes_missing_finding(self):
        findings = detector.findings_for_pull(
            pull(),
            [],
            ["required context"],
        )
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].conclusion, "MISSING")
        self.assertEqual(findings[0].completed_at, "MISSING")

    def test_successful_context_has_no_finding(self):
        findings = detector.findings_for_pull(
            pull(),
            [api_run(1, name="required context", conclusion="success")],
            ["required context"],
        )
        self.assertEqual(findings, [])

    def test_failed_context_has_finding(self):
        findings = detector.findings_for_pull(
            pull(),
            [api_run(1, name="required context", conclusion="failure")],
            ["required context"],
        )
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].conclusion, "failure")

    def test_post_merge_success_does_not_override_pre_merge_failure(self):
        findings = detector.findings_for_pull(
            pull(),
            [
                api_run(
                    1,
                    name="required context",
                    conclusion="failure",
                    completed_at="2026-11-29T06:00:00Z",
                ),
                api_run(
                    2,
                    name="required context",
                    conclusion="success",
                    completed_at="2026-11-29T06:14:00Z",
                ),
            ],
            ["required context"],
        )
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].conclusion, "failure")

    def test_finding_identity_uses_merge_sha_context_conclusion(self):
        finding = detector.Finding(
            merge_sha=MERGE_SHA,
            head_sha=HEAD_SHA,
            context="required context",
            conclusion="failure",
            completed_at=COMPLETED_AT,
            merged_at=MERGED_AT,
        )
        self.assertEqual(
            finding.as_failure().key.subject,
            (MERGE_SHA, "required context", "failure"),
        )

    def test_render_preserves_context_text(self):
        finding = detector.Finding(
            merge_sha=MERGE_SHA,
            head_sha=HEAD_SHA,
            context="context with spaces",
            conclusion="failure",
            completed_at=COMPLETED_AT,
            merged_at=MERGED_AT,
        )
        self.assertEqual(
            finding.render(),
            f"RED_REQUIRED_MERGE {MERGE_SHA} context with spaces "
            f"failure {COMPLETED_AT} {MERGED_AT}",
        )


class PaginationTests(unittest.TestCase):
    def api(self):
        return detector.GitHubAPI("token")

    def test_total_count_is_lower_bound_not_exact_count(self):
        api = self.api()
        api.request = mock.Mock(
            return_value={
                "total_count": 1,
                "check_runs": [api_run(1)],
            }
        )
        result = api.paginated("https://example.test/check-runs")
        self.assertEqual(len(result), 1)

    def test_received_greater_than_total_count_is_allowed(self):
        api = self.api()
        api.request = mock.Mock(
            return_value={
                "total_count": 1,
                "check_runs": [api_run(1), api_run(2)],
            }
        )
        result = api.paginated("https://example.test/check-runs")
        self.assertEqual(len(result), 2)

    def test_received_less_than_total_count_is_incomplete(self):
        api = self.api()
        api.request = mock.Mock(
            return_value={
                "total_count": 3,
                "check_runs": [api_run(1)],
            }
        )
        with self.assertRaises(detector.Incomplete):
            api.paginated("https://example.test/check-runs")

    def test_three_pages_stop_on_short_third_page(self):
        api = self.api()
        pages = [
            {
                "total_count": 2 * detector.PER_PAGE + 1,
                "check_runs": [
                    api_run(index + 1)
                    for index in range(detector.PER_PAGE)
                ],
            },
            {
                "total_count": 2 * detector.PER_PAGE + 1,
                "check_runs": [
                    api_run(detector.PER_PAGE + index + 1)
                    for index in range(detector.PER_PAGE)
                ],
            },
            {
                "total_count": 2 * detector.PER_PAGE + 1,
                "check_runs": [api_run(2 * detector.PER_PAGE + 1)],
            },
        ]
        api.request = mock.Mock(side_effect=pages)
        result = api.paginated("https://example.test/check-runs")
        self.assertEqual(
            [item["id"] for item in result],
            list(range(1, 2 * detector.PER_PAGE + 2)),
        )
        self.assertEqual(api.request.call_count, 3)

    def test_empty_page_terminates_pagination(self):
        api = self.api()
        api.request = mock.Mock(
            side_effect=[
                {"total_count": 0, "check_runs": []},
            ]
        )
        self.assertEqual(
            api.paginated("https://example.test/check-runs"),
            [],
        )

    def test_malformed_collection_is_incomplete(self):
        api = self.api()
        api.request = mock.Mock(return_value={"total_count": 0})
        with self.assertRaises(detector.Incomplete):
            api.paginated("https://example.test/check-runs")

    def test_malformed_total_count_is_incomplete(self):
        api = self.api()
        api.request = mock.Mock(
            return_value={"total_count": "1", "check_runs": []}
        )
        with self.assertRaises(detector.Incomplete):
            api.paginated("https://example.test/check-runs")


class TransportTests(unittest.TestCase):
    def test_incomplete_read_is_wrapped_as_incomplete(self):
        api = detector.GitHubAPI("token")
        with mock.patch(
            "urllib.request.urlopen",
            side_effect=http.client.IncompleteRead(b'{"partial":', 10),
        ), mock.patch("check_red_required_merges.time.sleep") as sleep:
            with self.assertRaises(detector.Incomplete) as raised:
                api.request("https://api.github.com/test")
        self.assertIsInstance(raised.exception, detector.Incomplete)
        self.assertEqual(sleep.call_args_list, [mock.call(1), mock.call(2)])

    def test_connection_reset_is_wrapped_as_incomplete(self):
        api = detector.GitHubAPI("token")
        with mock.patch(
            "urllib.request.urlopen",
            side_effect=ConnectionResetError("reset"),
        ), mock.patch("check_red_required_merges.time.sleep"):
            with self.assertRaises(detector.Incomplete):
                api.request("https://api.github.com/test")

    def test_timeout_is_wrapped_as_incomplete(self):
        api = detector.GitHubAPI("token")
        with mock.patch(
            "urllib.request.urlopen",
            side_effect=TimeoutError("timed out"),
        ), mock.patch("check_red_required_merges.time.sleep"):
            with self.assertRaises(detector.Incomplete):
                api.request("https://api.github.com/test")

    def test_ssl_error_is_wrapped_as_incomplete(self):
        api = detector.GitHubAPI("token")
        with mock.patch(
            "urllib.request.urlopen",
            side_effect=detector.ssl.SSLError("TLS error"),
        ), mock.patch("check_red_required_merges.time.sleep"):
            with self.assertRaises(detector.Incomplete):
                api.request("https://api.github.com/test")

    def test_transport_failure_retries_three_times_then_incomplete(self):
        api = detector.GitHubAPI("token")
        with mock.patch(
            "urllib.request.urlopen",
            side_effect=ConnectionResetError("reset"),
        ) as urlopen, mock.patch(
            "check_red_required_merges.time.sleep"
        ) as sleep:
            with self.assertRaises(detector.Incomplete):
                api.request("https://api.github.com/test")

        self.assertEqual(urlopen.call_count, 3)
        self.assertEqual(sleep.call_args_list, [mock.call(1), mock.call(2)])

    def test_http_401_is_not_retried(self):
        api = detector.GitHubAPI("token")
        error = urllib.error.HTTPError(
            "https://api.github.com/test",
            401,
            "Unauthorized",
            {},
            None,
        )
        with mock.patch(
            "urllib.request.urlopen",
            side_effect=error,
        ) as urlopen, mock.patch(
            "check_red_required_merges.time.sleep"
        ) as sleep:
            with self.assertRaises(detector.Incomplete):
                api.request("https://api.github.com/test")

        self.assertEqual(urlopen.call_count, 1)
        sleep.assert_not_called()

    def test_http_5xx_is_retried_three_times(self):
        api = detector.GitHubAPI("token")

        def server_error():
            return urllib.error.HTTPError(
                "https://api.github.com/test",
                503,
                "Service Unavailable",
                {},
                None,
            )

        with mock.patch(
            "urllib.request.urlopen",
            side_effect=[server_error(), server_error(), server_error()],
        ) as urlopen, mock.patch(
            "check_red_required_merges.time.sleep"
        ) as sleep:
            with self.assertRaises(detector.Incomplete):
                api.request("https://api.github.com/test")

        self.assertEqual(urlopen.call_count, 3)
        self.assertEqual(sleep.call_args_list, [mock.call(1), mock.call(2)])


class CliTests(unittest.TestCase):
    def test_repo_alias_and_workflow_cli_arguments_are_accepted(self):
        args = detector.build_parser().parse_args(
            [
                "--repo",
                "oahcom/AiMemoryBrainArchitecture",
                "--since",
                "2026-11-28T00:00:00Z",
                "--limit",
                "200",
                "--baseline",
                "scripts/ci/baselines/red-required-merges.txt",
                "--format",
                "text",
            ]
        )
        self.assertEqual(args.repository, "oahcom/AiMemoryBrainArchitecture")
        self.assertEqual(args.since, "2026-11-28T00:00:00Z")
        self.assertEqual(args.limit, 200)
        self.assertEqual(args.format, "text")

    def test_repository_alias_is_accepted(self):
        args = detector.build_parser().parse_args(
            ["--repository", "example/project"]
        )
        self.assertEqual(args.repository, "example/project")

    def test_cli_defaults_match_workflow_contract(self):
        args = detector.build_parser().parse_args([])
        self.assertEqual(args.repository, detector.DEFAULT_REPOSITORY)
        self.assertEqual(args.limit, 200)
        self.assertEqual(args.baseline, detector.DEFAULT_BASELINE)
        self.assertEqual(
            args.required_contexts,
            detector.DEFAULT_REQUIRED_CONTEXTS,
        )
        self.assertEqual(args.format, "text")
        self.assertEqual(args.token_env, "GITHUB_TOKEN")

    def test_limit_must_be_at_least_one(self):
        with self.assertRaises(SystemExit) as raised:
            detector.build_parser().parse_args(["--limit", "0"])
        self.assertEqual(raised.exception.code, 2)

    def test_limit_must_be_an_integer(self):
        with self.assertRaises(SystemExit) as raised:
            detector.build_parser().parse_args(["--limit", "many"])
        self.assertEqual(raised.exception.code, 2)

    def test_since_takes_precedence_over_days(self):
        args = detector.build_parser().parse_args(
            ["--since", "2026-11-28T00:00:00Z", "--days", "2"]
        )
        until = detector.parse_timestamp("2026-11-29T00:00:00Z")
        since = (
            detector.parse_timestamp(args.since)
            if args.since
            else until - dt.timedelta(days=args.days)
        )
        self.assertEqual(
            since,
            detector.parse_timestamp("2026-11-28T00:00:00Z"),
        )

    def test_format_schema_is_accepted(self):
        args = detector.build_parser().parse_args(["--format", "schema"])
        self.assertEqual(args.format, "schema")


class RequiredContextInventoryTests(unittest.TestCase):
    def write_inventory(self, payload):
        handle = tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            suffix=".json",
            delete=False,
        )
        with handle:
            json.dump(payload, handle)
        self.addCleanup(lambda: os.path.exists(handle.name) and os.unlink(handle.name))
        return handle.name

    def load(self, payload):
        return detector._required_contexts(self.write_inventory(payload))

    def test_effective_dated_inventory_is_selected_for_merge_timestamp(self):
        inventories = self.load(
            {
                "schema_version": "1",
                "inventories": [
                    {
                        "effective_from": "2026-11-28T00:00:00Z",
                        "effective_until": "2026-12-01T00:00:00Z",
                        "contexts": ["context-current"],
                    }
                ],
            }
        )
        selected = detector.required_contexts_for_merge(
            inventories,
            detector.parse_timestamp("2026-11-29T06:13:33Z"),
        )
        self.assertEqual(selected, ("context-current",))

    def test_non_overlapping_intervals_select_second_inventory(self):
        inventories = self.load(
            {
                "schema_version": "1",
                "inventories": [
                    {
                        "effective_from": "2026-11-01T00:00:00Z",
                        "effective_until": "2026-11-15T00:00:00Z",
                        "contexts": ["context-first"],
                    },
                    {
                        "effective_from": "2026-11-15T00:00:00Z",
                        "effective_until": "2026-12-01T00:00:00Z",
                        "contexts": ["context-second"],
                    },
                ],
            }
        )
        selected = detector.required_contexts_for_merge(
            inventories,
            detector.parse_timestamp("2026-11-20T00:00:00Z"),
        )
        self.assertEqual(selected, ("context-second",))

    def test_merge_before_all_inventories_marks_union_missing(self):
        inventories = self.load(
            {
                "schema_version": "1",
                "inventories": [
                    {
                        "effective_from": "2026-11-28T00:00:00Z",
                        "effective_until": None,
                        "contexts": ["context-new", "context-shared"],
                    },
                    {
                        "effective_from": "2026-12-01T00:00:00Z",
                        "effective_until": None,
                        "contexts": ["context-future", "context-shared"],
                    },
                ],
            }
        )
        merged_at = detector.parse_timestamp("2026-11-01T00:00:00Z")
        selected = detector.required_contexts_for_merge(inventories, merged_at)
        self.assertEqual(
            selected,
            ("context-new", "context-shared", "context-future"),
        )

        findings = detector.findings_for_pull(pull(), [], selected)
        self.assertEqual(
            [finding.context for finding in findings],
            ["context-new", "context-shared", "context-future"],
        )
        self.assertTrue(
            all(finding.conclusion == "MISSING" for finding in findings)
        )

    def test_null_effective_until_is_open_ended(self):
        inventories = self.load(
            {
                "schema_version": "1",
                "inventories": [
                    {
                        "effective_from": "2026-11-28T00:00:00Z",
                        "effective_until": None,
                        "contexts": ["open-ended-context"],
                    }
                ],
            }
        )
        selected = detector.required_contexts_for_merge(
            inventories,
            detector.parse_timestamp("2030-01-01T00:00:00Z"),
        )
        self.assertEqual(selected, ("open-ended-context",))

    def test_overlapping_intervals_are_incomplete(self):
        inventories = self.load(
            {
                "schema_version": "1",
                "inventories": [
                    {
                        "effective_from": "2026-11-01T00:00:00Z",
                        "effective_until": "2026-12-01T00:00:00Z",
                        "contexts": ["context-first"],
                    },
                    {
                        "effective_from": "2026-11-15T00:00:00Z",
                        "effective_until": None,
                        "contexts": ["context-second"],
                    },
                ],
            }
        )
        with self.assertRaises(detector.Incomplete):
            detector.required_contexts_for_merge(
                inventories,
                detector.parse_timestamp("2026-11-20T00:00:00Z"),
            )

    def test_legacy_flat_contexts_inventory_remains_compatible(self):
        inventories = self.load(
            {
                "contexts": ["legacy-one", "legacy-two"],
            }
        )
        selected = detector.required_contexts_for_merge(
            inventories,
            detector.parse_timestamp("2026-11-29T00:00:00Z"),
        )
        self.assertEqual(selected, ("legacy-one", "legacy-two"))

    def test_duplicate_contexts_are_incomplete(self):
        with self.assertRaises(detector.Incomplete):
            self.load(
                {
                    "schema_version": "1",
                    "inventories": [
                        {
                            "effective_from": "2026-11-01T00:00:00Z",
                            "effective_until": None,
                            "contexts": ["duplicate", "duplicate"],
                        }
                    ],
                }
            )

    def test_empty_contexts_are_incomplete(self):
        with self.assertRaises(detector.Incomplete):
            self.load(
                {
                    "schema_version": "1",
                    "inventories": [
                        {
                            "effective_from": "2026-11-01T00:00:00Z",
                            "effective_until": None,
                            "contexts": [],
                        }
                    ],
                }
            )


if __name__ == "__main__":
    unittest.main()
````

---

另外单独给一段 **Issue #1628 的语义修订评论**（markdown，说明 D6/D7/D8 三项修订及理由），用 `===COMMENT===` 包裹。

<!-- round 11 : N36-aid034-docs.md -->
# AID-2026-034 文档交付：manifest / INDEX 行 / evidence / session-evidence / PR 正文

代码已全部落盘并本地验证通过。现在只要文档。**所有事实数字以下面给出的为准，不要改动、不要补编。**

## 事实

- Work item: `AID-2026-034`
- Title: `Detect main-branch merges that landed while a required check was red`
- Issue: **#1628**（已建，已发一条语义修订评论 id 7252968488）
- 仓库: `oahcom/AiMemoryBrainArchitecture`，base branch `main`
- 分支: `fix/2026-11-29-aid034-red-required-merges`
- 分支起点 commit: `8fdaac507a8133cd08705861ccc011c6b7a208e2`
- 实施会话: `6b0a8957-c720-83ec-8fe7-d8ec3acf3572`（`session_reference_status: RECORDED`）
- 日期: `2026-11-29`

## 改动文件（全部）

```text
.github/workflows/red-required-merges.yml          (新增)
scripts/ci/check_red_required_merges.py            (新增)
scripts/ci/test_check_red_required_merges.py       (新增)
scripts/ci/config/main-required-contexts.json      (新增)
scripts/ci/baselines/red-required-merges.txt       (新增)
scripts/ci/gate_ratchet.py                         (修改：BASELINES 增加一条)
14-ai-development/work-items/INDEX.md              (修改：注册 AID-2026-034)
14-ai-development/work-items/AID-2026-034/manifest.yaml       (新增)
14-ai-development/work-items/AID-2026-034/evidence.md         (新增)
14-ai-development/work-items/AID-2026-034/session-evidence.md (新增)
14-ai-development/work-items/AID-2026-034/prompt-v1.md        (新增)
14-ai-development/work-items/AID-2026-034/prompt-v1-executed.md (新增)
```

## 设计最终形态（已实现）

- 锚点：`pull_request.head.sha` 的 Check Runs；`completed_at <= merged_at` 为候选集。
- 记录键：`merge_commit_sha + context + conclusion`（不含时间戳，故同一事件不会因时间漂移变成新 finding）。
- 同一 `completed_at` 多条 run：结论全同 → 取 `id` 最大者；结论不同 → `INCOMPLETE` exit 2。
- required-context inventory：有效期形式 `inventories[]`，按 `merged_at` 选取 `effective_from <= merged_at < effective_until`；兼容旧扁平 `{"contexts": [...]}`；区间重叠 → exit 2。
- `MISSING`（head 上没有该 context 的 completed run）仍逐条输出，但**不参与 baseline 比较**，只计入 summary（D7 修订）。
- 窗口精确化：搜索用日粒度 `merged:`，拿到 PR detail 后按 UTC `since <= merged_at <= until` 客户端闭区间过滤，窗口外计入 `filtered_out_of_window`（D6 修订）。
- 传输层重试：`IncompleteRead`/`ConnectionResetError`/`TimeoutError`/`ssl.SSLError`/5xx 最多 3 次，退避 1s/2s；403 且响应体含 `rate limit` 退避 5s/15s/45s 重试 3 次；401/404/422 与普通 403 立即 exit 2。
- `--diff-base` fail-closed：实时 GitHub REST 不提供两个提交的不可变 check-run 快照，故显式 `Incomplete`。
- CLI：`--repo/--repository`、`--since`、`--until`、`--days`、`--limit`、`--baseline`、`--required-contexts`、`--format text|schema`、`--diff-base`、`--commit`、`--token-env`。
- 退出码：0 无新增红色 finding；1 有新增；2 证据不可得/歧义。

## 本地实测（逐字，写进 evidence）

```text
=== pytest (scripts/ci) ===
65 passed in 0.16s

=== ast.parse(check_red_required_merges.py) ===
OK

=== 真实 GitHub API 端到端（schema 输出） ===
$ python scripts/ci/check_red_required_merges.py --since 2026-11-28T07:00:00Z --until 2026-11-28T08:00:00Z --limit 200 --format schema
{"baselined_count": 2, "checker": "red-required-merges", "filtered_out_of_window": 194, "finding_count": 2, "findings": [{"completed_at": "2026-11-28T06:27:59Z", "conclusion": "failure", "context": "Repository hygiene (hard gate)", "head_sha": "6a7b72cd0e18fbba639d7da74ff7bf84c48baddd", "merge_sha": "0194920a0b5e9c297d5baf92b236741386260404", "merged_at": "2026-11-28T07:28:16Z", "type": "RED_REQUIRED_MERGE"}, {"completed_at": "2026-11-28T06:23:05Z", "conclusion": "failure", "context": "Repository hygiene (hard gate)", "head_sha": "a1f43fb71db07a99f94de639ee909b8a1310e991", "merge_sha": "87e83795dbef99dff98a0d48d6fed28e3a768578", "merged_at": "2026-11-28T07:28:11Z", "type": "RED_REQUIRED_MERGE"}], "limit": 200, "missing_count": 0, "new_finding_count": 0, "new_findings": [], "red_count": 2, "repository": "oahcom/AiMemoryBrainArchitecture", "schema_version": 1, "since": "2026-11-28T07:00:00Z", "until": "2026-11-28T08:00:00Z"}
EXIT=0
ELAPSED 348.8s
```

## 修复前的一次全窗口观测（用于解释 D7 动机，逐字）

```text
window: --since 2026-11-28T07:00:00Z --limit 400
finding_count = 444
by conclusion = {'MISSING': 432, 'failure': 12}
non-missing 12 条中，2 条是本 work item 的 baseline（#1543 / #1550 的 Repository hygiene failure），
其余 10 条是 2026-11-24/25 的 Session Evidence failure（窗口外泄漏，即 D6 缺陷的证据）。
distinct PRs with MISSING = 110
```

## 修复过程中定位的缺陷（写进 evidence，作为设计演进的证据）

```text
D1 http.client.IncompleteRead 未被捕获 → traceback + exit 1（应为 exit 2）
D2 total_count 严格相等断言 → 活跃仓库上永久 exit 2
D3 同一 context 同一 completed_at 两条 run → 误判 ambiguous exit 2
   实测 PR #1619 head a36ed99939f414cd7e85cdb19799b0f3c2c2c649：
   id=141251583087 与 id=141248808570，conclusion 均 success，completed_at 均 2026-11-29T06:03:28Z
D4 CLI 与 workflow 不一致（workflow 用 --repo/--limit/--format，checker 只认 --repository 等）
D5 required-context inventory 的有效期结构被实现丢弃，退化为扁平 {"contexts": [...]}
D6 --since 只到日粒度，窗口外 PR 泄漏进结果（实测出现 2026-11-24T21:09:15Z 的记录）
D7 MISSING 淹没信号：444 条中 432 条是 MISSING
D8 403 限速被当作确定性失败，直接 exit 2
```

## 要产出的内容（5 段，用下面给的分隔标记包裹）

### `===FILE===` 1：`14-ai-development/work-items/AID-2026-034/manifest.yaml`

- 必须使用仓库真实 schema：顶层平铺键 + `scope` / `evidence` / `documentation` / `implementation` / `session_evidence` / `review`。
- `tracking_issue: "#1628"`，`base_commit_sha: "8fdaac507a8133cd08705861ccc011c6b7a208e2"`，`date: "2026-11-29"`，`status: DRAFT`，`id_status: PROVISIONAL`。
- `review: PENDING`（九键 review 契约唯一被接受的迁移形态，必须原样保留这一行）。
- `documentation:` 至少一条路径在 `14-ai-development/work-items/` **之外**（用代码文件）。
- 用占位符 `{{PROMPT_SHA256}}`、`{{PROMPT_BLOB_SHA}}`、`{{EXECUTED_SHA256}}`、`{{EXECUTED_BYTES}}` 表示我稍后机械填入的值。

### `===INDEX===`：`14-ai-development/work-items/INDEX.md` 中要插入的那一行

表格列顺序与现有行完全一致（从下面 033 的实样推断），用 `{{PROMPT_SHA256}}` 等占位符。

### `===FILE===` 2：`14-ai-development/work-items/AID-2026-034/evidence.md`

必须带 `document_metadata` 前件（照 033 的形状，`domain: ai-development`、`role: work-record`、`canonical_scope_id: ai-development/aid-2026-034-implementation-verification-evidence`），正文包含：work item 摘要、问题背景（为什么需要这个审计器）、D1–D8 缺陷清单、最终判据、改动范围、本地验证结果、明确声明「GitHub Actions CI 未运行 / 独立评审 NOT_ASSIGNED / Owner 验收 NOT_ASSIGNED」。

### `===FILE===` 3：`14-ai-development/work-items/AID-2026-034/session-evidence.md`

必须带 `document_metadata` 前件；必须含**逐字行** `implementing_ai_session: 6b0a8957-c720-83ec-8fe7-d8ec3acf3572`；必须含 `## Session role`、`## Actual AI input`、`## AI-visible output` 三个标题；Actual AI input 段落逐字列出下面 9 条投递回执。

```text
SEND N26-aid034-issue.md -> 200 respLen=31425223 in 418s
SEND N27-aid034-code.md -> 200 respLen=331215 in 77s
SEND N28-aid034-resolve.md -> 200 respLen=133967863 in 182s
SEND N29-aid034-fix.md -> 200 respLen=33054011 in 109s
SEND N30-aid034-tie.md -> 200 respLen=15260977 in 64s
SEND N31-aid034-cli.md -> 200 respLen=493949 in 31s
SEND N32-aid034-files.md -> 200 respLen=38085264 in 130s
SEND N33-aid034-inventory.md -> 200 respLen=528197 in 23s
SEND N34-aid034-inventory2.md -> 200 respLen=47440355 in 120s
SEND N35-aid034-semantics.md -> 200 respLen=176997068 in 186s
```

（共 10 条，按时间顺序。）

### `===PRBODY===`：PR 正文

标题：`ci(gate): audit merges that landed while a required check was red (AID-2026-034)`

正文必须包含：

1. Summary / What changed（逐文件）
2. **per-Issue mapping table**（列：Issue / 覆盖的验收项 / 对应文件 / 证据位置）——`Session Evidence` 门禁要求，缺了会红
3. 判据说明（锚点、记录键、MISSING 政策、窗口精确化）
4. 本地验证（65 tests、真实 API 端到端 exit 0、D1–D8）
5. 治理边界声明（不新增 required context、不改 branch protection、`--diff-base` fail-closed 的理由）
6. 占位符 `{{HEAD_SHA}}`、`{{BASE_SHA}}` 供我填

## 参照：AID-2026-033 的实样（逐字，形状照抄，内容按上面事实重写）

### 033 manifest.yaml

````yaml
work_item_id: AID-2026-033
prompt_sha256: 6831deca7cb77588bfcea053de750706244e9ba319f98daaa9d9df87dad8c111
prompt_file: "14-ai-development/work-items/AID-2026-033/prompt-v1.md"
prompt_file_blob_sha: 11e93b9bc3206756db2d3fb051d7d0372c990e5f
prompt_commit_trace_initial_registration: true

title: "Change required manifest blob-pin checks to base-relative failure-set differences"
class: CI/QUALITY
risk: R2
risk_rationale: >-
  This work changes the interpretation of a required CI gate from an absolute
  candidate-tree verdict to a base-relative structured failure-set comparison.
  An incorrect failure identity, incomplete base measurement, or incorrect
  candidate comparison could either create false regressions or fail to detect
  newly introduced violations. The change is constrained to the existing
  repository-hygiene job's base and candidate measurement steps and the
  manifest blob-pin checker. It does not add a required context, modify
  unrelated jobs or work items, or change gate_ratchet.py shrink-only behavior.
status: DRAFT
id_status: PROVISIONAL
sponsor: USER-PRINCIPAL-DELEGATED
accountable_owner: USER-PRINCIPAL-DELEGATED
acceptance_authority: NOT_ASSIGNED
attribution: "user-authorized operator (delegated by account owner)"
date: "2026-11-28"
repository: oahcom/AiMemoryBrainArchitecture
base_branch: main
base_commit_sha: "a4550edc7b847318797de8e1caba221b8da1660f"
tracking_issue: "#1576"

scope:
  summary: >-
    Change required manifest blob-pin pull-request gating to compare
    independently measured structured failure sets for the base and candidate,
    reporting only candidate-introduced findings while preserving absolute
    mode and the existing downstream ratchet authority.
  in_scope:
    - "Add structured failure-set comparison using stable failure keys."
    - "Add --diff-base REF to scripts/ci/check_manifest_blob_pins.py; require --commit and reject --allow-missing-ledger in differential mode."
    - "Return exit 1 and emit NEW JSON records when candidate-only findings exist; return exit 0 when no new findings exist; fail closed with exit 2 when either side is incomplete or cannot be resolved."
    - "Treat non-ancestor ledger pins as violations without weakening unrelated Incomplete handling."
    - "Update the existing repository-hygiene required job's base and candidate measurement steps and preserve step 7 as the final ratchet authority."
    - "Preserve absolute checker mode when --diff-base is absent."
    - "Preserve all 17 existing manifest blob-pin tests and add 14 differential tests."
  files_out_of_scope:
    - "Adding a new required status context."
    - "Changing unrelated required jobs or unrelated work items."
    - "Changing gate_ratchet.py shrink-only behavior."
    - "Claiming GitHub Actions CI success, independent review, or Owner acceptance."
  change_boundary: >-
    The workflow change is limited to the two relevant measurement steps in
    the existing required repository-hygiene job. It adds no required context,
    does not change unrelated work items, and does not alter the downstream
    gate_ratchet.py shrink-only decision semantics.

evidence:
  - "Issue #1576: Change required manifest blob-pin checks to base-relative failure-set differences (AID-2026-033)."
  - "Incident date: 2026-11-28; 22 consecutive red runs; 19 of 20 open PRs blocked for approximately 155 minutes."
  - "Pre-rebase task starting base: 96e01d9d04717b2b110ac33317b05e5b60480aa0; final implementation parent after rebase: a4550edc7b847318797de8e1caba221b8da1660f."
  - "Implementation session: conv_id 6b0a8957-c720-83ec-8fe7-d8ec3acf3572; session identity RECORDED."
  - "Readable prompt archive prompt-v1.md: 214965 bytes; SHA-256 6831deca7cb77588bfcea053de750706244e9ba319f98daaa9d9df87dad8c111; provenance NOT_VERIFIED."
  - "Exact sent prompt snapshot prompt-v1-executed.md: 215003 bytes; SHA-256 ed16ee9bd43904e26931e52e5f90e63be734684a56464dee464150d19bd0f845; provenance NOT_VERIFIED."
  - "Unit tests: test_failure_set_diff ran 10 tests, exit 0, OK."
  - "Unit tests: test_check_manifest_blob_pins ran 46 tests, exit 0, OK; 17 tests already present on main before the rebase, 14 differential tests added by this work, and 15 additional tests introduced upstream after the rebase."
  - "failure_set_diff.py --self-check: exit 0, PASS."
  - "Differential acceptance: f0843a8f against 0194920a returned exit 1 with exactly 4 NEW findings: 2 NON_ANCESTOR_REPIN and 2 NON_MATCHING_REPIN_TRANSITION."
  - "Differential acceptance: 0194920a against itself returned exit 0."
  - "Historical deadlock acceptance: f0843a8f against itself returned exit 0."
  - "Absolute mode: --commit origin/main returned exit 1 with the same 2 PATH_MISSING findings as main; no new absolute-mode violations were introduced."
  - "CLI validation: --diff-base without --commit returned exit 2."
  - "CLI validation: --diff-base combined with --allow-missing-ledger returned exit 2 with the complete-ledger-evidence diagnostic."
  - "CLI validation: unresolved candidate ref returned exit 2 with INCOMPLETE: candidate commit cannot be resolved."
  - "CLI validation: unresolved base ref returned exit 2 with INCOMPLETE: diff base commit cannot be resolved."
  - "Equivalent gate_ratchet step-7 invocation: exit 0; base 2, candidate 2, added 0, removed 0, regressions 0, remaining_fixed 0."
  - "Mutation M1: replacing set(candidate) - set(base) with set(candidate) caused test_candidate_addition_is_red, test_empty_difference, and test_line_number_is_not_part_of_identity to fail."
  - "Mutation M2: replacing the difference with an unconditional empty list caused test_candidate_addition_is_red, test_different_subjects_are_distinct, test_different_violation_types_are_distinct, and test_new_failure_is_detected to fail."
  - "Restored failure_set_diff.py was byte-identical to the verified version; SHA-256 BFF7A0A1C30035549425F859B5335E211BA7B5AB0189D9FD4487917DA85BF54D; tests green after restoration."
  - "Manifest parser: exit 0; 173 manifests found, 173 parsed, 0 failed."
  - "Bilingual-doc gate: no new violations; main baseline 89 violations, 89 baselined, 0 new."
  - "Repository-hygiene shell syntax: bash -n on the extracted 47-line script returned exit 0."
  - "GitHub Actions CI has not been run; independent review and Owner acceptance are NOT_ASSIGNED."

documentation:
  - path: "14-ai-development/work-items/AID-2026-033/manifest.yaml"
    relationship: evidence
  - path: "14-ai-development/work-items/AID-2026-033/evidence.md"
    relationship: evidence
  - path: "14-ai-development/work-items/AID-2026-033/session-evidence.md"
    relationship: evidence
  - path: "14-ai-development/work-items/AID-2026-033/prompt-v1.md"
    relationship: evidence
  - path: "14-ai-development/work-items/AID-2026-033/prompt-v1-executed.md"
    relationship: evidence
  - path: "scripts/ci/check_manifest_blob_pins.py"
    relationship: implementation
  - path: "scripts/ci/failure_set_diff.py"
    relationship: implementation
  - path: "scripts/ci/test_check_manifest_blob_pins.py"
    relationship: code
  - path: "scripts/ci/test_failure_set_diff.py"
    relationship: code
  - path: ".github/workflows/repository-hygiene.yml"
    relationship: implementation
  - path: "14-ai-development/work-items/INDEX.md"
    relationship: reference

implementation:
  status: IMPLEMENTED
  summary: >-
    Implemented base-relative structured failure-set comparison for manifest
    blob-pin checks, integrated it into the existing repository-hygiene job's
    base and candidate measurement steps, and added differential tests while
    retaining all 17 pre-existing manifest blob-pin tests. Local verification
    completed successfully. GitHub Actions CI, independent review, and Owner
    acceptance remain uncompleted.
  pull_request: PENDING
  merge_commit: ""
  implementation_commit: ""
  ci_status: NOT_CLAIMED
  files_changed:
    - ".github/workflows/repository-hygiene.yml"
    - "14-ai-development/work-items/INDEX.md"
    - "scripts/ci/check_manifest_blob_pins.py"
    - "scripts/ci/test_check_manifest_blob_pins.py"
    - "scripts/ci/failure_set_diff.py"
    - "scripts/ci/test_failure_set_diff.py"
  tests:
    - "python -m unittest test_failure_set_diff — exit 0; Ran 10 tests; OK."
    - "python -m unittest test_check_manifest_blob_pins — exit 0; Ran 46 tests; OK; 17 tests already present on main before the rebase, 14 differential tests added by this work, and 15 additional tests introduced upstream after the rebase."
    - "python scripts/ci/failure_set_diff.py --self-check — exit 0; PASS."
    - "python scripts/ci/check_manifest_blob_pins.py --commit f0843a8f --diff-base 0194920a — exit 1; exactly 4 NEW findings: 2 NON_ANCESTOR_REPIN and 2 NON_MATCHING_REPIN_TRANSITION."
    - "python scripts/ci/check_manifest_blob_pins.py --commit 0194920a --diff-base 0194920a — exit 0."
    - "python scripts/ci/check_manifest_blob_pins.py --commit f0843a8f --diff-base f0843a8f — exit 0; historical deadlock-closure acceptance."
    - "python scripts/ci/check_manifest_blob_pins.py --commit origin/main — exit 1; 2 existing PATH_MISSING findings, matching main."
    - "CLI rejection: --diff-base without --commit — exit 2; argparse requires --commit."
    - "CLI rejection: --diff-base with --allow-missing-ledger — exit 2; both base and candidate scans require complete ledger evidence."
    - "CLI incomplete candidate ref: nonexistent-ref — exit 2; INCOMPLETE: candidate commit cannot be resolved."
    - "CLI incomplete base ref: nonexistent-ref — exit 2; INCOMPLETE: diff base commit cannot be resolved."
    - "Equivalent gate_ratchet step-7 invocation — exit 0; base 2, candidate 2, added 0, removed 0, regressions 0, remaining_fixed 0."
    - "Mutation M1 — 3 failures: test_candidate_addition_is_red, test_empty_difference, test_line_number_is_not_part_of_identity."
    - "Mutation M2 — 4 failures: test_candidate_addition_is_red, test_different_subjects_are_distinct, test_different_violation_types_are_distinct, test_new_failure_is_detected."
    - "Restored failure_set_diff.py — byte-identical; SHA-256 BFF7A0A1C30035549425F859B5335E211BA7B5AB0189D9FD4487917DA85BF54D; tests green after restoration."
    - "python scripts/ci/check_manifest_parse.py — exit 0; 173 manifests found, 173 parsed, 0 failed."
    - "python scripts/ci/check_bilingual_docs.py — no new violations; baseline 89 / 89 baselined / 0 new."
    - "bash -n on extracted 47-line repository-hygiene shell script — exit 0."

session_evidence:
  - role: IMPLEMENTER
    issue_refs:
      - "#1576"
    implementing_ai_session: "6b0a8957-c720-83ec-8fe7-d8ec3acf3572"
    session_evidence_ref: "14-ai-development/work-items/AID-2026-033/session-evidence.md"
    executed_prompt_snapshot_file: "14-ai-development/work-items/AID-2026-033/prompt-v1-executed.md"
    executed_prompt_sha256: ed16ee9bd43904e26931e52e5f90e63be734684a56464dee464150d19bd0f845
    executed_prompt_bytes: 215003
    executed_prompt_provenance: NOT_VERIFIED
    session_reference_status: RECORDED

review: PENDING
````

### 033 evidence.md

````markdown
---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-033/manifest.yaml"
        - "#1576"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-28"
      last_verification_note: "本记录中的测试、验收、ratchet、变异测试和其他门禁数字为实施工作树的本地实测值；作者会话未独立复核 GitHub Actions CI、独立评审或 Owner 验收状态。"
    usage_status: Active
    modification_status: Modified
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
    canonical_scope: "本文件是 AID-2026-033 实施范围内事故背景、设计判据、验收情形及本地验证结果的证据记录。"
    canonical_scope_id: "ai-development/aid-2026-033-implementation-verification-evidence"
    canonical_scope_keywords:
      - "AID-2026-033"
      - "verification"
      - "acceptance"
      - "failure-set-diff"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

```
---

# Evidence — AID-2026-033

## 1. Work item

- Work item: `AID-2026-033`
- Issue: [#1576](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/1576)
- Title: Change required manifest blob-pin checks to base-relative failure-set differences
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Pre-rebase task starting base: `96e01d9d04717b2b110ac33317b05e5b60480aa0`
- Final implementation parent after rebase: `a4550edc7b847318797de8e1caba221b8da1660f`
- Incident date: **2026-11-28**
- Implementation session: `6b0a8957-c720-83ec-8fe7-d8ec3acf3572`

## 2. Incident summary

On 2026-11-28, the required Repository hygiene check entered a merge-blocking state. The incident produced **22 consecutive red runs** and blocked **19 of 20 open PRs**.

The first observed red run was at `12:51:56` (UTC+08:00), following the ledger change at commit `2ab66153`. The main branch was at `f0843a8f` at `12:53:13`. PR #1543 was merged at `15:28:11`, and the check was green at `15:28:19`.

The interval from the recorded main-branch state at `12:53:13` to the PR #1543 merge at `15:28:11` was **154 minutes 58 seconds**, approximately **155 minutes**.

The incident exposed a mismatch between the absolute blob-pin check and the intended pull-request policy: a pull request was being judged against repository-wide absolute findings instead of against the findings introduced relative to its base.

## 3. Failure mechanism and deadlock

The absolute check treated existing repository findings as failures for every candidate commit, even when a pull request did not introduce those findings. This made unrelated open pull requests inherit the same pre-existing failure state.

The merge-blocking required check then prevented ordinary pull-request merges that could have helped resolve the underlying state. This formed the operational deadlock:

1. The required check was red because of findings already present in the repository state.
2. Unrelated pull requests were blocked by that same absolute failure set.
3. The blocked pull requests could not proceed through the normal merge path.
4. The required check continued to block the queue.

The operational freeze was broken by setting branch-protection `enforce_admins` to `false`, allowing the administrative recovery path. This was an operational unfreeze, not the intended permanent CI policy.

## 4. Corrected decision rule

The pull-request check now evaluates the difference between structured findings on the candidate and structured findings on the base.

For a base failure set `B` and candidate failure set `C`, the regression set is:

`NEW = C - B`

The check fails when `NEW` is non-empty. Findings already present on the base do not become new regressions merely because they remain present on the candidate.

The comparison uses structured failure identity rather than rendered log text. The identity includes the finding dimensions used by the checker; evidence remains attached to the finding for diagnosis and is not used as a substitute for the stable identity.

The absolute mode remains available when `--diff-base` is not supplied. The differential mode requires `--commit`, and it rejects the combination of `--diff-base` with `--allow-missing-ledger`, because both the base and candidate scans must have complete ledger evidence.

## 5. Scope of implementation

The implementation changes the required repository-hygiene job's existing check flow. It does not add a new required context and does not change unrelated work items.

Changed files:

- `.github/workflows/repository-hygiene.yml`
- `14-ai-development/work-items/INDEX.md`
- `scripts/ci/check_manifest_blob_pins.py`
- `scripts/ci/test_check_manifest_blob_pins.py`
- `scripts/ci/failure_set_diff.py`
- `scripts/ci/test_failure_set_diff.py`

After the rebase, `test_check_manifest_blob_pins.py` contains **46** tests, all passing. The total consists of **17** tests already present on `main` before the rebase, **14** differential tests added by this work, and **15** additional tests introduced upstream after the rebase. The assertion semantics of the original 17 tests were retained.

## 6. Historical acceptance scenarios

All scenarios below were executed against the recorded implementation worktree.

### (a) Candidate contains findings absent from base

Command:

```text
python scripts/ci/check_manifest_blob_pins.py --commit f0843a8f --diff-base 0194920a
```

Result: **exit 1**, with exactly **4** `NEW` findings:

- `AID-2026-101` — `NON_ANCESTOR_REPIN`
  - Evidence: `ledger repin commit 6045af65fcc2e89d1895e09ed666af4d737203bf is not an ancestor of target f0843a8f38a420883921cfda96b515204967f885`
- `AID-2026-102` — `NON_ANCESTOR_REPIN`
  - Same evidence, with the subject referring to `AID-2026-102`.
- `AID-2026-101` — `NON_MATCHING_REPIN_TRANSITION`
  - Evidence: `repin 6045af65fcc2e89d1895e09ed666af4d737203bf is not a matching first-parent transition`
- `AID-2026-102` — `NON_MATCHING_REPIN_TRANSITION`
  - Same evidence, with the subject referring to `AID-2026-102`.

This confirms that the candidate is red when it introduces these findings relative to the base.

### (b) Base equals candidate

Command:

```text
python scripts/ci/check_manifest_blob_pins.py --commit 0194920a --diff-base 0194920a
```

Result: **exit 0**.

No new findings are introduced when the base and candidate are identical.

### (c) Candidate equals the historically deadlocked state

Command:

```text
python scripts/ci/check_manifest_blob_pins.py --commit f0843a8f --diff-base f0843a8f
```

Result: **exit 0**.

This is the critical deadlock-closure scenario: the historically blocked PR #1543 state, when evaluated against its own base, is green because it introduces no new findings relative to that base. This is the key regression test for the policy correction.

### (d) Absolute mode remains available

Command:

```text
python scripts/ci/check_manifest_blob_pins.py --commit origin/main
```

Result: **exit 1**, with the same **2** `PATH_MISSING` findings present on `main`:

- `path=14-ai-development/work-items/AID-2026-261/prompt-v1.md; declared=0000...0000`
- `path=14-ai-development/work-items/AID-2026-261/prompt-v1.md; declared=0`

These findings match the current `main` state. This branch did not introduce new absolute-mode violations.

## 7. CLI rejection and incomplete-evidence scenarios

The following invalid or incomplete invocations were executed and rejected as expected.

### (e) `--diff-base` without `--commit`

Result: **exit 2**.

Argparse diagnostic:

```text
error: the following arguments are required: --commit
```

### (f) `--diff-base` combined with `--allow-missing-ledger`

Result: **exit 2**.

Argparse diagnostic:

```text
--diff-base cannot be combined with --allow-missing-ledger: both base and candidate scans must have complete ledger evidence
```

### (g) Candidate ref cannot be resolved

Command:

```text
python scripts/ci/check_manifest_blob_pins.py --commit nonexistent-ref --diff-base origin/main
```

Result: **exit 2**.

Standard error:

```text
INCOMPLETE: candidate commit cannot be resolved: 'nonexistent-ref'
```

### (h) Base ref cannot be resolved

Command:

```text
python scripts/ci/check_manifest_blob_pins.py --commit origin/main --diff-base nonexistent-ref
```

Result: **exit 2**.

Standard error:

```text
INCOMPLETE: diff base commit cannot be resolved: 'nonexistent-ref'
```

## 8. `gate_ratchet` verification

The equivalent invocation for repository-hygiene workflow step 7 was executed with the output-prefix filter including `VIOLATION`.

Result: **exit 0**.

```text
ratchet: baseline-path=scripts/ci/baselines/manifest-blob-pins.txt
ratchet: baseline-ref=a4db252087781c21934b9750ade71fe9105dccfe
ratchet: base=2 candidate=2 added=0 removed=0
ratchet: current=2 regressions=0 remaining_fixed=0
ratchet: PASS - failure set matches the authorized baseline.
```

`baseline-ref` is resolved at runtime from `origin/main` by the workflow; it is not pinned to this work item's parent commit and may change as `main` advances.


The base and candidate each contain 2 baseline findings; the differential ratchet reports 0 added and 0 removed, with 0 regressions.

## 9. Verification results

All results in this section are measurements from the final implementation worktree. They are local verification results, not a claim that GitHub Actions CI has run.

### 9.1 Unit tests and self-check

| Command | Exit | Observed result |
|---|---:|---|
| `python -m unittest test_failure_set_diff` | 0 | `Ran 10 tests`; `OK` |
| `python -m unittest test_check_manifest_blob_pins` | 0 | `Ran 46 tests`; `OK` |
| `python scripts/ci/failure_set_diff.py --self-check` | 0 | `PASS` |

The 46 manifest-blob-pin tests consist of 17 tests already present on `main` before the rebase, 14 differential tests added by this work, and 15 additional tests introduced upstream after the rebase. All 46 tests passed.

### 9.2 Differential acceptance and CLI validation

The eight scenarios (a) through (h) in Sections 6 and 7 were executed:

- (a) candidate `f0843a8f` against base `0194920a`: exit 1, exactly 4 `NEW` findings.
- (b) candidate and base both `0194920a`: exit 0.
- (c) candidate and base both `f0843a8f`: exit 0; the historical deadlock-closure case.
- (d) absolute check of `origin/main`: exit 1, exactly 2 existing `PATH_MISSING` findings, matching `main`.
- (e) missing `--commit` with `--diff-base`: exit 2.
- (f) incompatible `--diff-base` and `--allow-missing-ledger`: exit 2.
- (g) unresolved candidate ref: exit 2 with the recorded `INCOMPLETE` diagnostic.
- (h) unresolved base ref: exit 2 with the recorded `INCOMPLETE` diagnostic.

The `--allow-missing-ledger` base-scan mode does not suppress non-ancestor repin findings. The measured candidate/base comparison in (a) reports both `NON_ANCESTOR_REPIN` findings and both `NON_MATCHING_REPIN_TRANSITION` findings.

### 9.3 Ratchet

The equivalent step-7 ratchet invocation exited 0 and reported:

- `base=2`
- `candidate=2`
- `added=0`
- `removed=0`
- `regressions=0`
- `remaining_fixed=0`

It ended with:

`PASS - failure set matches the authorized baseline.`

### 9.4 Mutation testing

Two deliberate defects were injected into `failure_set_diff.py` to verify that the tests detect incorrect difference behavior.

**M1 — replace `set(candidate) - set(base)` with `set(candidate)`**

The following **3** tests failed:

- `test_candidate_addition_is_red`
- `test_empty_difference`
- `test_line_number_is_not_part_of_identity`

**M2 — replace the difference result with an unconditional empty list**

The following **4** tests failed:

- `test_candidate_addition_is_red`
- `test_different_subjects_are_distinct`
- `test_different_violation_types_are_distinct`
- `test_new_failure_is_detected`

After restoring the implementation, the file was byte-identical to the verified version:

- SHA-256: `BFF7A0A1C30035549425F859B5335E211BA7B5AB0189D9FD4487917DA85BF54D`

The tests were green after restoration.

### 9.5 Other repository gates

| Check | Observed result |
|---|---|
| `python scripts/ci/check_manifest_parse.py` | exit 0; `173 manifests found, 173 parsed, 0 failed` |
| `python scripts/ci/check_bilingual_docs.py` | No new violations on this branch; `main` baseline: 89 violations / 89 baselined / 0 new |
| Extracted repository-hygiene new-step shell script | `bash -n` on the extracted 47-line script; exit 0 |

- **GOV-DOC-002 BOM regression and recovery:** `scripts/ci/failure_set_diff.py` was initially written with a UTF-8 BOM. The GOV-DOC-002 self-check's `run_single_entry_callers` raised `SyntaxError: invalid non-printable character U+FEFF`; the reported case count fell from 392 to 391 (`391 executed, 0 skipped`). The BOM was removed. The file then began with bytes `23 21 2f`, and `ast.parse` succeeded.
- **Review contract migration:** Added `review: PENDING` to `manifest.yaml` in the required nine-key review-contract migration shape. This resolved the `REVIEW_CONTRACT_INVALID` repository-hygiene finding.

## 10. Verification status

**Local implementation verification: PASS.**

Measured results:

- `test_failure_set_diff.py`: 10 tests, exit 0, `OK`.
- `test_check_manifest_blob_pins.py`: 46 tests, exit 0, `OK`; 17 tests already present on `main` before the rebase, 14 differential tests added by this work, and 15 additional tests introduced upstream after the rebase.
- `failure_set_diff.py --self-check`: exit 0, `PASS`.
- Differential acceptance (a): exit 1 with exactly 4 `NEW` findings, comprising 2 `NON_ANCESTOR_REPIN` and 2 `NON_MATCHING_REPIN_TRANSITION`.
- Differential acceptance (b): exit 0 for identical base and candidate `0194920a`.
- Differential acceptance (c): exit 0 for identical base and candidate `f0843a8f`, closing the historical deadlock acceptance case.
- Absolute-mode acceptance (d): exit 1 with the same 2 `PATH_MISSING` findings as `main`; no new absolute-mode violations were introduced.
- CLI rejection/incomplete-evidence cases (e)–(h): all exit 2 with the recorded diagnostics.
- `gate_ratchet` equivalent step-7 invocation: exit 0; base 2, candidate 2, added 0, removed 0, regressions 0, remaining fixed 0.
- Mutation M1: 3 expected tests failed, with names recorded in Section 9.4.
- Mutation M2: 4 expected tests failed, with names recorded in Section 9.4.
- Restored `failure_set_diff.py`: byte-identical to the verified version, SHA-256 `BFF7A0A1C30035549425F859B5335E211BA7B5AB0189D9FD4487917DA85BF54D`; tests green after restoration.
- Manifest parser: 173 manifests found, 173 parsed, 0 failed.
- Bilingual-doc gate: 0 new violations against the `main` baseline of 89.
- Extracted 47-line shell script: `bash -n` exit 0.

**Not yet completed / not claimed:**

- GitHub Actions CI has **not** been run for this implementation.
- Independent review is **NOT_ASSIGNED**.
- Owner acceptance is **NOT_ASSIGNED**.

These local results establish implementation and local verification only. They do not establish CI success, independent approval, Owner acceptance, or merge completion.
````

### 033 session-evidence.md

````markdown
---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-033/manifest.yaml"
        - "#1576"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-28"
      last_verification_note: "本文件记录的会话标识、投递回执及验证摘要来自实施记录；作者会话未独立复核 CI、独立评审或 Owner 验收状态。"
    usage_status: Active
    modification_status: Modified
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
    canonical_scope: "本文件是 AID-2026-033 实施会话身份、AI 输入、AI 可见输出及会话验证记录的权威追溯记录。"
    canonical_scope_id: "ai-development/aid-2026-033-implementation-session-trace"
    canonical_scope_keywords:
      - "AID-2026-033"
      - "session"
      - "AI-input"
      - "AI-output"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---
```
---

# Session Evidence — AID-2026-033

## Session identity

implementing_ai_session: 6b0a8957-c720-83ec-8fe7-d8ec3acf3572

- `conv_id`: `6b0a8957-c720-83ec-8fe7-d8ec3acf3572`
- `session_identity_status`: `RECORDED`

## Actual AI input

The implementation session received the following eight prompt deliveries. Each delivery returned HTTP status `200`.

```text
SEND N25-differential-AID-2026-033.md -> 200 respLen=14183831 in 119s
SEND N25b-confirm-AID-2026-033.md -> 200 respLen=250786492 in 961s
SEND N25c-fullfile-AID-2026-033.md -> 200 respLen=1666561 in 66s
SEND N25d-code-AID-2026-033.md -> 200 respLen=151563604 in 127s
SEND N25e-fix-AID-2026-033.md -> 200 respLen=154566 in 8s
SEND N25f-fix3-AID-2026-033.md -> 200 respLen=55384343 in 65s
SEND N25g-find-AID-2026-033.md -> 200 respLen=63840 in 6s
SEND N25h-merge-tests-AID-2026-033.md -> 200 respLen=12981777 in 75s
```

## Executed prompt snapshot

The readable prompt archive and the exact sent-byte snapshot are separate artifacts.

- Readable archive path: `14-ai-development/work-items/AID-2026-033/prompt-v1.md`
- Readable archive size: `214965` bytes
- Readable archive SHA-256: `6831deca7cb77588bfcea053de750706244e9ba319f98daaa9d9df87dad8c111`
- Executed snapshot path: `14-ai-development/work-items/AID-2026-033/prompt-v1-executed.md`
- Executed snapshot size: `215003` bytes
- Executed snapshot SHA-256: `ed16ee9bd43904e26931e52e5f90e63be734684a56464dee464150d19bd0f845`
- Provenance: `NOT_VERIFIED`

Both artifacts contain the eight prompt deliveries concatenated verbatim, with each round separated by an `<!-- round N : file -->` marker. `prompt-v1.md` is the readable archive; `prompt-v1-executed.md` is the byte-for-byte sent snapshot. Provenance remains `NOT_VERIFIED`; the supplied byte counts and digests alone do not establish independent provenance verification.

## Responsibility

- Implementation work: AI-assisted implementation under the recorded session.
- Repository and test execution: performed in the implementation worktree.
- Design and acceptance authority: remains with the designated human Owner and review process.
- This session record does not represent independent review or Owner acceptance.

## Verification record

The following verification was executed against the final implementation worktree:

| Verification | Result |
|---|---|
| `python -m unittest test_failure_set_diff` | exit 0; 10 tests; `OK` |
| `python -m unittest test_check_manifest_blob_pins` | exit 0; 46 tests; `OK`; 17 tests already present on `main` before the rebase, 14 differential tests added by this work, and 15 additional tests introduced upstream after the rebase |
| `python scripts/ci/failure_set_diff.py --self-check` | exit 0; `PASS` |
| Differential acceptance: `f0843a8f` against `0194920a` | exit 1; exactly 4 `NEW` findings |
| Differential acceptance: `0194920a` against itself | exit 0 |
| Differential acceptance: `f0843a8f` against itself | exit 0 |
| Absolute mode: `origin/main` | exit 1; 2 existing `PATH_MISSING` findings, matching `main` |
| CLI rejection/incomplete-evidence scenarios | all four cases (e)–(h) exit 2 with the recorded diagnostics |
| Equivalent step-7 `gate_ratchet` invocation | exit 0; base 2, candidate 2, added 0, removed 0, regressions 0 |
| Mutation M1 | 3 tests failed as expected |
| Mutation M2 | 4 tests failed as expected |
| Restored `failure_set_diff.py` | byte-identical; SHA-256 `BFF7A0A1C30035549425F859B5335E211BA7B5AB0189D9FD4487917DA85BF54D`; tests green |
| Manifest parser | exit 0; 173 found, 173 parsed, 0 failed |
| Bilingual-doc gate | no new violations; baseline 89 / 89 baselined / 0 new |
| Extracted 47-line shell script syntax | `bash -n` exit 0 |

The mutation test names are recorded in `evidence.md` Section 9.4. The differential acceptance outputs and CLI diagnostics are recorded in `evidence.md` Sections 6 and 7.

GitHub Actions CI has not been run. Independent review and Owner acceptance have not been assigned. This verification record makes no claim of CI success, independent approval, Owner acceptance, or merge completion.

## Session role / use case

This session was used for AI-assisted implementation of AID-2026-033, tracked by Issue #1576.

The AI role was `IMPLEMENTER`. The session supported the design and implementation of base-relative structured failure-set comparison for the manifest blob-pin checker, the corresponding repository-hygiene workflow changes, test construction and preservation, and work-item evidence and pull-request documentation.

The implementation session identity is:

- `conv_id`: `6b0a8957-c720-83ec-8fe7-d8ec3acf3572`
- Session identity status: `RECORDED`

The pre-rebase task starting base was `96e01d9d04717b2b110ac33317b05e5b60480aa0`. After rebasing onto the updated `main`, the final implementation parent was `a4550edc7b847318797de8e1caba221b8da1660f`.

The session's AI outputs were implementation instructions and document artifacts. Local command execution and the measured verification results recorded in this work item were supplied as implementation-worktree measurements; this session record does not claim that the AI independently executed or observed the user's local environment.
```

## AI-visible output

The AI-visible outputs produced during this implementation session included:

- The Issue #1576 problem statement, required change, CLI contract, workflow behavior, ledger ancestry rule, acceptance criteria, and rationale.
- Nine code-delivery blocks covering the implementation and test changes for structured failure-set comparison, manifest blob-pin checking, and repository-hygiene workflow integration.
- The merged `scripts/ci/test_check_manifest_blob_pins.py` test-file delivery. After the rebase, the file contains 46 tests: 17 tests already present on `main` before the rebase, 14 differential tests added by this work, and 15 additional tests introduced upstream after the rebase. All 46 tests passed.
- The `evidence.md` work-item record, including the incident timeline, acceptance scenarios, CLI rejection cases, ratchet result, mutation-test results, and other local gate results.
- This `session-evidence.md` record, including session identity, actual prompt-delivery records, and the verification summary.
- The schema-aligned `manifest.yaml` work-item registration content.
- The PR title and complete PR body, including the governance traceability fields.

The eight prompt-delivery acknowledgements are recorded under `Actual AI input`. The executed prompt snapshot metadata is recorded under `Executed prompt snapshot`.

The AI did **not** run GitHub Actions CI for this implementation. It did **not** perform an independent review, and it did **not** perform or receive Owner acceptance. Those statuses remain uncompleted and are not inferred from the local test results.

The local verification results in this work item are measurements supplied from the implementation worktree. They are not represented as AI-executed CI results or independent approval evidence.
````

### 033 INDEX 行（逐字）

````text
| [AID-2026-033](AID-2026-033/manifest.yaml) | Change required manifest blob-pin checks to base-relative failure-set differences | USER-PRINCIPAL-DELEGATED | CI/QUALITY / R2 | DRAFT | [prompt-v1.md](AID-2026-033/prompt-v1.md) (214965 bytes; SHA-256: `6831deca7cb77588bfcea053de750706244e9ba319f98daaa9d9df87dad8c111`; blob: `11e93b9bc3206756db2d3fb051d7d0372c990e5f`; provenance: `NOT_VERIFIED`) | Local implementation and verification complete; PR pending creation; CI not run | NOT_ASSIGNED | NOT_ASSIGNED |
````

---

输出顺序：`===FILE===` manifest → `===INDEX===` → `===FILE===` evidence → `===FILE===` session-evidence → `===PRBODY===`。不要解释。
