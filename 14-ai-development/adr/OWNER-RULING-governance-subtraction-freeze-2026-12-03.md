---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: decision-record
  lifecycle:
    approval:
      decision_status: Approved
      approver: "USER-PRINCIPAL-DELEGATED (session ses_dc5f9642effefCwV1X2ImVt6bx)"
      approved_version:
        scheme: content-hash
        value: "b1ea8c18c27911760f34b9923b0990e31f8c521de0c98c83f58205e8bbb486e9"
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference:
        - "origin/main = e3385b8823401d2054d28229e6ee3ac5ebd32079"
        - "GitHub branch protection: strict=false; three required checks"
        - "main check-runs: six consecutive pushes without required-check failure"
        - "2026-12-03 OPEN PR inventory: four PRs; no qualifying PR"
        - "Approval is exercised by the coordinating session on behalf of USER-PRINCIPAL-DELEGATED; this is not third-party independent approval or independent review."
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: "新增治理类变更冻结决定，不替代既有决定记录。"
      effective_date: "2026-12-03, upon merge"
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
---

# 治理类变更冻结

## 1. 决定与权限边界

本文件由 `USER-PRINCIPAL-DELEGATED` 名义作出，由协调会话代为行使 Owner 权限，会话标识为 `ses_dc5f9642effefCwV1X2ImVt6bx`。

必须明确：本文件由协调会话代为行使，不构成第三方独立批准，也不构成独立评审。本文件不声称已获得任何独立主体的批准或背书。

仓库已将自签授权冒充 Owner 行为登记为治理缺陷：

`14-ai-development/governance-register/GOV-NC-2026-11-20-SELF-AUTH-002.md`

其失效模式原文为 `Self-issued delegation presented as Owner act`，当前状态为 `OPEN` / `NOT_REMEDIATED`。本决定不得被解释为对该缺陷的修复、豁免或状态变更。

## 2. 冻结范围与决定

治理类变更定义为：PR 只修改 `.github/workflows/*`、`00-governance/*`、`14-ai-development/*`、`scripts/ci/*`，且不修改 `crates/**`。

冻结对象是此类 PR 的新增，包括新建和继续推进；不是对已经合入提交的追溯性审查或撤销。

自本文件合入起，冻结期内治理类 PR 暂停新建与推进，除非符合第 3 节的逐条白名单准入规则。未列入白名单的 PR，不得以紧急修复、历史任务、文档整理或主题相近为由自动获得推进资格。

## 3. 白名单与准入证据

白名单只认在冻结期内确实修复 main 上红着的必需 check 的 PR。不得凭 PR 标题、任务名称、变更主题或作者声明列入。

分支保护实测为 `strict: false`，三条必需 check 为：

1. `rust-workspace-test`
2. `BMCP conformance suite (hard gate)`
3. `GOV-DOC-001 structural checks`

准入必须逐条提供三条必需 check 的实测结论，并证明目标 PR 的变更实际修复了 main 上对应的 `failure`。仅有 `success`、`in_progress`、`MISSING` 或未触发运行，均不足以证明修复了 main 上的红色门禁。

**按测量时刻为空。**

测量时刻：2026-12-03，同一批次；基线 `origin/main` 为 `e3385b8823401d2054d28229e6ee3ac5ebd32079`（2026-12-03 12:26:44 +0800）。

测量方法：读取 GitHub branch protection 的必需 check 配置，并逐个读取当时全部 OPEN PR 的 head commit check-runs；同时读取 main 基线及此前连续 push 的 check-runs，核对是否存在仍未修复的必需 check `failure`。

测量结果：

| OPEN PR | 三条必需 check 实测结论 | 白名单 |
|---|---|---|
| #2438 | 三条均 `MISSING` | 不准入 |
| #2435 | 三条均 `in_progress`，conclusion 为空 | 不准入 |
| #2433（Draft） | 三条全部 `success` | 不准入 |
| #2429（Draft） | 三条均 `in_progress` | 不准入 |

main 当前基线 `e3385b8823`：`rust-workspace-test` 为 `success`，`GOV-DOC-001 structural checks` 为 `success`，`BMCP conformance suite (hard gate)` 当时仍在运行（无 conclusion）。

自 `8ebdc7a9b7`（2026-12-03T04:12:59Z）起，连续 **6** 次 push 未出现任一必需 check 的 `failure`（其中若干 commit 因路径过滤未产生 `rust-workspace-test` 运行，属未触发，不是失败）。

此前 `GOV-DOC-001 structural checks` 在 main 上于 `9809592b60`（2026-12-03T04:11:05Z）与 `275fd03e49`（2026-12-03T04:12:46Z）两次 push 上为 `failure`，自 `8ebdc7a9b7` 起转绿。更早的一次同类红发生于 2026-12-02T18:20Z 至 2026-12-03T02:11Z 之间，由 `c98d1d9c63`（`fix(ci): give GOV-DOC-001 a real push event mode (AID-2026-982)`，PR #2405）修复后转绿。

因此，测量时刻没有任何 OPEN PR 在修复 main 上红着的必需 check，白名单为空。不得为凑足白名单而列入上述任何 PR。

仓库存在持续性 PR 流量，测量窗口内 main 每 1–3 分钟有新合入。因此白名单采用动态实测准入，不采用固定 PR 编号作为永久资格。

## 4. 解冻条件

冻结不因某一次成功运行或某个 PR 合入自动解除。

机器可判定的解冻条件同时满足以下要求：

1. 三条必需 check 在 main 上连续 **10 次 push** 均产生 `success`。
2. 每次 push 的三条 check 均须有明确 `success` conclusion；`MISSING`、`in_progress`、`failure` 或其他非成功结论均不得计入。
3. 该连续观测期间，不得发生新增治理豁免或 baseline 变更。
4. 必须取得覆盖完整连续 10 次 push 的 check-runs 记录及治理配置差异证据。

当前仅有连续 **6** 次 push 未出现必需 check 的 `failure`，且部分运行因路径过滤未触发，因此上述解冻条件尚未满足。

满足机器判定条件本身不自动解冻，仍须依照第 6 节形成新的仓内解除决定。

## 5. 自我限制与不溯及事项

本决定的约束严格限定如下：

1. 本冻结不溯及已合入提交，不要求回滚任何已合入变更。
2. 不影响 `crates/**` 的架构收敛工作与实现侧 PR。
3. 不改变任何既有 ADR 或决策记录的效力。
4. 不改变 `08-bmcp-protocol/protocol-index.md:114` 的 `canonical current version: NOT DECLARED` 结论。
5. 不修改既有 baseline、允许集、豁免、门禁阈值或其他治理参数。

本文件自身不受本冻结约束：冻结自本文件合入起生效，而本文件的落盘发生在此之前。该例外仅说明生效时间顺序，不构成后续治理 PR 的一般豁免。

## 6. 解除主体与程序

本冻结只能由 `USER-PRINCIPAL-DELEGATED`（协调会话代为行使）以新的仓内决定记录解除，且该解除同样不构成独立批准。

解除记录必须明确引用本文件，提供解冻条件的完整实测证据，并明确解除生效时间。不得由外部主体、独立评审主体或其他未经本决定授权的身份自行宣布解除。

## 7. 生效状态

`EFFECTIVE UPON MERGE`

本文件自合入仓库时生效。合入之前不对治理类 PR 产生冻结约束；合入之后按本文件规定执行。

## 8. 与既有记录的关系

本文件不取代 `OWNER-RULING-2026-12-02-V3-APPROVED.md`。

本文件不改 `14-ai-development/governance/owner-ruling-consumption-register-2026-12-02.md`。

本文件不修改任何既有文件，采用 append-only 原则，仅新增本决定及其英文镜像。既有记录继续保持原有效力，不因本文件新增而自动失效、修订或改变状态。
