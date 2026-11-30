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
        - "14-ai-development/work-items/AID-2026-356/manifest.yaml"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Verbatim task prompt text for AID-2026-356, preserved below the front matter unchanged; the front matter is repository metadata required by DM-01. Provenance is NOT_VERIFIED and no platform prompt identifier is claimed."
    usage_status: Active
    modification_status: Active-Modified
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
    canonical_scope: "AID-2026-356 prompt snapshot containing the task text that produced the governance documentation package."
    canonical_scope_id: "ai-development/aid-2026-356-prompt-v1"
    canonical_scope_keywords:
      - "AID-2026-356"
      - "prompt snapshot"
      - "governance documentation"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "USER-PRINCIPAL-DELEGATED"
---

# A 线任务：双 claim 系统「所有权与一致性协议 v1」（Owner 席位，自裁自产）

你同时是 Session Owner（可自裁）与本协议的作者。执行者只搬运，不改写。

## 共享事实块（实测，2026-11-29，逐字可信）

### 双 claim 系统（两套都是 required，互不相通，无跨系统原子性）

```text
系统 A  refs/heads/work-item-claims
        writer = scripts/ci/claim_work_item.py
        原子性 = 非强制 push（服务端 ref CAS）；失败 exit 3 LOST_THE_RACE
        已存在 CLAIMED/MERGED 时 exit 1 REFUSED；无 --bind / --release / --abandon
        台账 = 14-ai-development/work-items/registry/work-item-claims.yaml（单文件，188+ 条记录）
        记录字段：work_item_id / status / repository / pull_request / owner_work_item /
                  claimed_at / updated_at / expires_at / head_sha / merge_commit_sha /
                  reservation{method,ref,ref_commit_sha} / evidence[] / history[]
        门禁 = Work-item claim uniqueness（scripts/ci/check_work_item_uniqueness.py）
               is_own_claim() 要求 CLAIMED + 同 PR + 同 repository

系统 B  refs/heads/aid-claims/<AID>
        writer = scripts/ci/claim_work_item_id.py claim
        原子性 = POST /git/refs（201 唯一创建；409/422 => ALREADY_CLAIMED，exit 3）
        记录 = scripts/ci/aid-claims/records/<AID>.yaml（在 claim ref 的提交树里）
        记录字段：schema_version=1 / work_item_id / status / claim{principal,actor,
                  issue_number,pull_request_number,source_branch,created_at,expires_at,nonce}
                  / target{manifest_path} / provenance{kind,claim_commit,claim_commit_derivation}
        注意：writer 恒写 claim.pull_request_number: null
        门禁 = Work item ID claim（scripts/ci/check_work_item_claims.py）
```

### 六连败时间线（六个连续候选全部秒级被抢）

```text
407  07:56:28Z  系统A 被 PR #1634 占用
408  08:00:21Z  系统A 被 manual claim 占用
409  08:16:12Z  系统A 由本执行取得（PR #1661）；08:17:22Z 系统B 被 PR #1633 取得 -> 分裂
410  08:19:02Z  系统A 被 PR #1633；系统B 亦被 #1633
411  系统B 被 PR #1633；本执行按裁定把 411 写进 manifest 并 push -> 无效分裂态
412  08:31:05Z  系统B 由本执行取得（claim commit b497b830）；08:31:11Z 系统A 被 PR #1663 -> 分裂
```

### 当前状态

```text
PR #1661  Draft / open / head aa26e6e5 / base be7f4a76 / 25 of 28 checks success
          body: Work Item ID: UNRESOLVED + 六候选竞争表
残留      409 台账记录（PR #1661）保留；412 aid-claims ref 保留；不释放、不转让、不删除
Owner 裁定（第 58/59 轮）
          暂停取号；不授权 OFFSET、不授权指定 ID、不授权 max+1
          恢复顺序固定：1 双系统所有权与一致性协议 -> 2 合法取得新 ID 的路径
                        -> 3 修 F1/F2 -> 4 F3 单独立项 -> 5 离线并发测试+真实门禁验证
                        -> 才恢复 PR #1661
```

### 三个已确认缺陷

```text
F1  check_work_item_claims.py 第 212-216 行逐字：
      bound = claim.get("pull_request_number")
      if bound is not None and pull_request is not None and bound != pull_request:
          problems.append(f"claim is bound to pull request {bound}, this change is {pull_request}")
    而 claim_work_item_id.py 恒写 pull_request_number: null
    => 绑定校验整段被跳过 => 任何引入同名 AID 的 PR 都被判为已 claim
    实测：PR #1661 的 411 属于 #1633，Work item ID claim 仍 success（假绿）
F2  同一 head：GOV-DOC-002 内嵌 uniqueness 报
      VIOLATION: WORK_ITEM_ID_UNREGISTERED AID-2026-411 ... no claim in refs/heads/work-item-claims
    而独立 Work-item claim uniqueness 报 success
    => 两个 required 门禁对同一事实结论相反
F3  Session Evidence 对历史 Issue 报
      MISSING: Issue #1499: undeclared historical Issue must use LEGACY_UNDECLARED and N/A
    与第 57 轮 W-4 的 | #1499 | YES | 路径 | 表冲突
```

### 治理约束（不可违反）

```text
- 方案、裁决、文案、代码一律由 ChatGPT 会话产出；执行者只搬运、落盘、验证，不自行写代码。
- 不删除、不转让、不释放任何既有 claim。
- 不改 branch protection、不 Ready、不 merge、不动 Issue #1499 / #1562、
  不动 AID-2026-313 与 ops PR #161。
- 所有结论必须给逐字产物（规则文本、字段契约、判定表、验收命令），不接受泛泛建议。
- 不知道的事实写 NOT_RECORDED，不得编造。
```


## 你的任务

产出**可直接作为仓库治理规范的逐字文本**：《Work Item ID 双 claim 系统所有权与一致性协议 v1》。

必须覆盖并逐条给出可判定的措辞（不要「建议」「考虑」这类软表述）：

```text
1. 单一真相源：是否指定系统 A 为权威、系统 B 为派生？或两者并列？给判定规则与理由。
   若并列，必须给「两者冲突时以谁为准」的逐字规则。
2. 所有权契约：定义「claim 属于本 PR」的充分必要条件。
   必须回答：pull_request_number 为 null 时该记录对哪个 PR 生效？
   是否允许 source_branch 作为归属证据？是否允许 manifest_path 作为归属证据？
   给出一个布尔判定函数式的伪代码（不是真实代码文件，是规范里的形式化描述）。
3. 部分成功处置：A 成功 / B 失败，或 B 成功 / A 失败的合法后续动作。
   明确禁止项（删除、转让、ABANDONED、改 pull_request）与允许项。
   给出「孤儿 claim 的声明方式」（例如在 PR body / 台账备注中的固定字段）。
4. 取号协议：在无跨系统原子性的前提下，合法取号序列的逐字步骤，含：
   预检项、写入顺序、每一步的失败分支、重试上限、放弃条件、必须留存的证据。
   若你认为必须新增原子能力（例如把两个系统合并为一个 ref、或引入 pending 状态），
   给出该改动的完整设计（字段、状态机、迁移、回滚），并标注它属于新工作项。
5. 状态机：A 与 B 的联合状态表（CLAIMED/REFUSED/LOST/UNRESOLVED/ORPHAN/SPLIT 等），
   每个状态的可执行动作与不可执行动作。
6. 验收标准：至少 10 条可离线复现的并发测试用例（场景、初始状态、并发动作、
   期望结局、期望残留、断言点），以及每条用例对应的门禁断言。
7. 迁移与恢复：现有 409 / 412 残留如何在新协议下表述（不授权释放），
   PR #1661 在新协议下的最小恢复步骤。
```

## 输出格式

```text
- 直接给规范正文（Markdown），标题层级清晰，可整段贴进仓库文档。
- 每个规则编号（R1、R2…），便于后续引用与裁定。
- 结尾给「本规范未解决项」清单，逐条说明为什么不能在本规范内解决。
- 不要问我问题；缺事实就用 NOT_RECORDED 占位并继续。
```
