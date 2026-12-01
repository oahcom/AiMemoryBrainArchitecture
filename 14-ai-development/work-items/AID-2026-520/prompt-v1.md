---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "Prompt text is archived from the supplied original task specification. The executor must mechanically repin the committed snapshot measurements. The platform-side transmission record and original transmitted byte sequence are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# 任务：堵住不可变 AID claim 的无绑定创建源头（AID-2026-520）

## 本会话任务与角色

你是 AiMemoryBrainArchitecture 仓库的工作项作者（L2 实现会话）。

本工作项针对不可变 AID claim 的创建约束缺陷，负责产出实现方案对应的工作项文档、会话证据、INDEX 登记行以及 Pull Request 标题和正文。

仓库：`oahcom/AiMemoryBrainArchitecture`

工作项：`AID-2026-520`

分支：`fix/aid-claim-requires-binding-target`

Pull Request：`#1861`（draft）

Claim ref：`refs/heads/aid-claims/AID-2026-520`

Claim ref object SHA：

`4e2fc9f6f64c918b8260de1df839a836bdb53a29`

Claim record 已创建且不可修改：

- `claim.pull_request_number: 1861`
- `claim.issue_number: null`
- principal / actor: `oahcom`

基线：

- Base branch: `main`
- Base commit: `0de6293178e7aae5587bfe1e2773e25f898a8fe6`

工作日期：2026-12-01。

执行环境：Windows PowerShell，Python 3.12.3。

## 已确认的机制缺陷

ruleset 28372909 对 `refs/heads/aid-claims/*` 实施不可变保护：

- update 禁止；
- deletion 禁止；
- non-fast-forward 禁止；
- bypass_actors 为空。

claim 一经创建不可修改。

然而，原有 `claim_work_item_id.py` 允许创建 `claim.pull_request_number: null` 的记录。

二者结合导致：创建时没有绑定目标的 claim 永远无法绑定到 PR，`check_work_item_uniqueness.py` 会将其判定为：

`AID_ALREADY_CLAIMED ... (pull request None)`

任何引用该 AID 的 PR 都可能永久无法通过唯一性门禁。

已发生四次事故：

| 事故 PR | 原号 → 新号 |
|---|---|
| #1743 | AID-2026-446 → 454 |
| #1751 | AID-2026-447 → 459 |
| #1834 | AID-2026-474 → 516 |
| #1835 | AID-2026-476 →（未落地，已改判关闭） |

另有 AID-2026-500 孤儿 claim。

这些号码成为永久不可用的预留号码。

## 本次实现内容

实现已提供，且据执行方报告通过本地定向测试。

### 1. Claim 创建入口强制绑定目标

`claim_work_item_id.py`：

- 增加 `UNBOUND_CLAIM_PROBLEM`。
- `validate_request` 在 `issue_number` 与 `pull_request_number` 均为空时拒绝请求。
- 错误信息说明 ruleset 28372909 的不可变约束及永久无法补写绑定的后果。
- 要求调用方提供 `--pull-request <N>` 或 `--issue <N>`。
- 在写入任何 blob、tree、commit 或 ref 之前 fail closed。

### 2. Claim wrapper 同步预检

`claim_work_item.py`：

- 引入 `UNBOUND_CLAIM_PROBLEM`。
- 在调用底层工具前执行无绑定目标检查。
- 无绑定目标时输出 `CLAIM CONFIGURATION` 并返回 exit code 4。
- 新增 `--issue` 参数。
- 将 issue 编号透传给底层 claim 工具。
- 无绑定请求不会调用底层工具。

### 3. 改善历史孤儿诊断

`check_work_item_uniqueness.py`：

在 `AID_ALREADY_CLAIMED` 诊断中增加明确提示：

- 无 PR 绑定的 claim 不可修复；
- claim refs 具有不可变约束；
- 必须使用新 AID 重新登记。

### 4. 回归测试

`test_claim_work_item_id.py`：

- 新增无绑定目标时不写任何内容的测试。
- 新增仅提供 PR 绑定的测试。
- 新增仅提供 Issue 绑定的测试。
- 调整历史 null-binding 记录的测试，明确其仅为历史 tombstone 形态，新创建请求必须被拒绝。

`test_work_item_claims.py`：

- 新增 wrapper 无绑定时返回 exit 4 且不调用底层工具的测试。
- 新增 `--issue` 参数透传测试。

## 本次实现边界

本次工作只修复创建时的绑定校验缺陷。

明确不做：

- 不放宽 ruleset 28372909。
- 不为 claim ref 增加更新或删除通道。
- 不改变 `is_own_claim()` 的判定语义。
- 不改变 `a_claim_authorises()` 的判定语义。
- 不尝试修复已经创建的不可变孤儿 claim。
- 不改变 issue-origin claim 的授权行为。
- 不改变工作项唯一性门禁的基本判定规则。

本工作项的核心原则：

**不可变性继续保持，创建时必须保证 claim 已经绑定到有效目标。**

## 本次工作项验收口径

1. 不提供 `--pull-request` 和 `--issue` 时，底层 claim 创建入口必须拒绝请求。
2. 拒绝发生在任何 blob、tree、commit、ref 写入之前。
3. 错误信息必须明确包含 immutable 及永久无法绑定的后果。
4. wrapper 无绑定请求必须返回 exit 4。
5. wrapper 无绑定请求不得调用底层工具。
6. 仅提供 `--pull-request N` 时，claim 记录必须正确写入 PR 绑定。
7. 仅提供 `--issue N` 时，claim 记录必须保持正确的 issue-origin 形态。
8. 历史 null-PR claim 仍能被表示为历史 tombstone，但不得作为新 claim 创建。
9. 唯一性诊断必须说明不可修复及需要换号重新登记。
10. ruleset、授权语义和 issue-origin 行为不得被破坏。
11. 两个指定定向 unittest 文件必须通过。
12. 独立审查、精确 Head CI、平台集成和 Owner 接受必须单独取得证据，不得以本地测试通过代替。

---

# 被执行的原始任务书（忠实归档）

你是「ζ线：堵住孤儿 claim 的源头」代理。这是一个防漏改动，不是救火：救火已经救了四次，每次都要换号、重写 manifest/INDEX/PR 正文、重跑 19 项检查。Windows PowerShell，禁 WSL / bash -lc / Linux 路径。

【要解决的机制缺陷（已用四次事故证明）】
refs/heads/aid-claims/* 被 ruleset 28372909 锁死（update + deletion + non_fast_forward 全禁、bypass_actors: []）——claim 一经创建不可修改。而 claim_work_item.py 允许创建一个 claim.pull_request_number: null 的记录。两者相乘的后果是：

一个创建时没写 pull_request_number 的 claim，永远无法绑定到任何 PR，而 check_work_item_claims.py 会把它判成 AID_ALREADY_CLAIMED … (pull request None)，使任何引用该 AID 的 PR 永久红。

已发生四次，每次都只能靠换号绕过：
#1743：AID-2026-446 → 454
#1751：AID-2026-447 → 459
#1834：AID-2026-474 → 516
#1835：AID-2026-476 →（未落地，已改判关闭）

另有 AID-2026-500 孤儿。这些号现在都是不可用预留号，永久占用号位空间。

【要做的事（最小改动，别重写）】
1. 创建时强制绑定目标，fail closed：claim_work_item.py（或 scripts/ci/ 下实际负责创建 claim 的入口）在创建 record 时必须提供至少一个绑定目标——--pull-request <N> 或 --issue <N>；两者都缺 → 直接报错退出，不写任何文件。错误信息要写清后果：claim refs are immutable (ruleset 28372909); a claim created without a binding target can never be bound and will block every PR that cites this AID。
2. 不要放宽 ruleset、不要给 claim ref 加更新通道、不要改 is_own_claim() 的判定语义——immutability 是设计意图，缺的是「创建时校验」。
3. 回归测试（至少 3 条，必须能证明修复有效）：
   - 无 --pull-request 且无 --issue → 非零退出、不产生 record 文件、错误信息含 immutable；
   - 只给 --pull-request N → 成功且 record 里 claim.pull_request_number: N；
   - 只给 --issue N → 成功且 issue-origin 形态正确（参考 #1801 已合并的 issue-origin 授权逻辑，不要破坏它）。
4. 若仓库里已有「null-PR claim 视为合法」的测试，不要删，改为明确断言「历史 null-PR claim 只作为 tombstone 存在、不得被新创建」。
5. 顺带（若成本低于 20 行）：在 check_work_item_claims.py 的诊断里，把 (pull request None) 的提示补一句「该 claim 不可修复，需换号重登记」，减少后来者的误判时间。

【流程（照抄，不要自创）】
1. 先 create-only push 占号：只含 scripts/ci/aid-claims/records/AID-2026-NNN.yaml 的最小提交，claim.pull_request_number: <你的PR号> 必须在里面；git push origin <commit>:refs/heads/aid-claims/AID-2026-NNN（非 force）。这次改动本身就是「创建时必须绑定 PR」，你自己必须示范正确做法。被拒就换下一个号，最多两次。空闲号从 520 起试（先三处交叉确认：无 A ref、ledger 无该号、main 树无该目录）。
2. 让 ChatGPT 出 PR 正文与工作项三件套内容（manifest.yaml / prompt-v1.md / session-evidence.md）+ INDEX.md 的 9 列行。形状逐字节对照已绿模板：14-ai-development/work-items/AID-2026-454/、AID-2026-438/、AID-2026-459/。
3. python D:\code\_aimb\bin\repin_prompt.py <PR> <manifest> <本地prompt> --apply 重钉（absent-prompt 哨兵 sha 全 0 + bytes 0 不得改成非零）。
4. 本地复验（40 位完整 sha）：python scripts/ci/test_claim_work_item*.py、check_work_item_claims.py、check_work_item_uniqueness.py、check_traceability.py --index-only、check_document_management.py --require-changed。
5. BEHIND 先 git merge --no-ff origin/main（禁 rebase/force）→ 全绿 → draft 转正 → mergePullRequest(expectedHeadOid=<head>)。
6. 已知红灯解法：review baseline growth … REVIEW_NODE_MISSING = 分支落后，合并 main 即消失，别改内容；C3_DOC_EXTERNAL_TO_WORK_ITEMS = manifest 的 documentation 至少一条指向 work-items/** 之外；issue_refs 必须 ⊆ 正文 Related issue(s)；老 Issue 用 LEGACY_UNDECLARED | N/A。

【纪律】不得自己撰写任何进仓库/PR 的正文（ChatGPT 出：cd D:\code\chatgpt-session-ops；--account acct2 --new <file> / --account acct2 <conv> <file>，回复在 scripts\accounts\acct2\replies\；限速轮换 acct3/acct5）。不 rebase、不 force、不为变绿改门禁判定逻辑。不碰 #1838 / #1795 / #1848 / #1823 / #1799 / #1704。

---

## 本工作项硬约束

1. manifest 的 documentation 至少一条必须指向 `work-items/**` 之外。
2. `session_evidence[].issue_refs` 必须严格为 `[]`。
3. 不登记或引用任何 Related Issue。
4. 不使用 `LEGACY_UNDECLARED`。
5. prompt 摘要占位字段必须使用执行器约定的占位符：
   - `prompt_sha256` 与 `executed_prompt_sha256`：`1111111111111111111111111111111111111111111111111111111111111111`
   - `prompt_file_blob_sha`：`2222222222222222222222222222222222222222`
   - `executed_prompt_bytes`：`1`
6. 会话 ID 使用 `6b0dc94f-5eb0-83ec-aebb-c43c59fe43c4`，由执行器机械替换。
7. INDEX 行中的 `{PROMPT_SHA256}`、`{PROMPT_BYTES}`、`{PROMPT_BLOB}` 由执行器通过 repin 机械替换。
8. PR 正文 Changed paths 必须严格包含且仅包含以下九条：
   - `scripts/ci/claim_work_item_id.py`
   - `scripts/ci/claim_work_item.py`
   - `scripts/ci/check_work_item_uniqueness.py`
   - `scripts/ci/test_claim_work_item_id.py`
   - `scripts/ci/test_work_item_claims.py`
   - `14-ai-development/work-items/AID-2026-520/manifest.yaml`
   - `14-ai-development/work-items/AID-2026-520/prompt-v1.md`
   - `14-ai-development/work-items/AID-2026-520/session-evidence.md`
   - `14-ai-development/work-items/INDEX.md`
9. PR 正文必须声明 `Related issue(s): NONE`。
10. PR 正文必须包含全部规定的治理字段及空的 per-Issue 映射表。
11. Decisions 状态必须勾选 `PROPOSED`，不得声称已经接受。
12. 未获得独立审查、精确 Head CI 或 Owner 接受证据时，必须明确标记为未验证或待处理。
13. 仅报告已提供的本地测试结果，不得将其描述为 PR Head CI 结果。
14. Windows PowerShell 为执行环境，禁止使用 WSL、bash -lc 或 Linux 路径。

## 验收口径

- 无绑定目标的底层 claim 请求拒绝且不产生写入。
- 无绑定目标的 wrapper 请求返回 exit 4 且不调用底层工具。
- PR-only 与 issue-only 两种绑定形态均正确。
- 历史 tombstone 的表达能力保留。
- orphan claim 诊断明确说明不可修复、需要换号。
- ruleset 和授权判定语义保持不变。
- 两个指定测试文件的本地结果分别为 55 tests OK 和 31 tests OK。
- PR Head 的完整治理检查仍须由执行方在实际提交后完成。
- 独立审查和 Owner acceptance 不得提前宣称完成。
