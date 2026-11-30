---
document_metadata:
  domain: ai-development
  role: review-report
  steward: AI Development Governance Steward
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      evidence_reference: []
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: This report records the delegated Owner disposition of Issue #265 AC6 as [x], qualified as Operationally usable; universal coverage not established. The coordinator original [ ] dissent and its later withdrawal are both kept verbatim in section 8. The authorization source is the operator instruction issued on 2026-11-29, not a natural-person signature.
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Issue #265 — Prompt-to-Commit Debt Ledger Recalculation

## 测量块（Measurement block）

```text
AUDIT_HEAD=4b6ff4d20030fbb03d3da6ef1ee2bc4fe4b23acd
AUDIT_REF=origin/main
IS_SHALLOW=false

TOTAL=208

EVIDENCE_READY=195
EVIDENCE_NONE=13

PIN_NONE=143
PIN_BLOB_PIN=64
PIN_COMMIT_PIN=1

COMMIT_ABSENT=189
COMMIT_REACHABLE=19

SHAPE_TOP=122
SHAPE_SESSION=73
SHAPE_NONE=13

CLASS_TRACEABLE=18
CLASS_UNPINNED=130
CLASS_NO_COMMIT=47
CLASS_NO_EVIDENCE=13

CHECKER_AUDIT:
python scripts/ci/check_prompt_commit_trace.py --commit 4b6ff4d20030fbb03d3da6ef1ee2bc4fe4b23acd --base 4b6ff4d20030fbb03d3da6ef1ee2bc4fe4b23acd --audit-only

CHECKER_JSON:
python scripts/ci/check_prompt_commit_trace.py --commit 4b6ff4d20030fbb03d3da6ef1ee2bc4fe4b23acd --base 4b6ff4d20030fbb03d3da6ef1ee2bc4fe4b23acd --audit-only --json

SHALLOW_REPOSITORY_CHECK:
git rev-parse --is-shallow-repository

AUDIT_HEAD_CHECK:
git rev-parse HEAD
git rev-parse origin/main
```

交叉核对：

```text
18 + 130 + 47 + 13 = 208
122 + 73 + 13 = 208
195 + 13 = 208
```

## 1. 目的与范围

本报告重新计算 Issue #265 所涉及的 prompt-to-commit 账目，记录当前 manifest 中的 evidence、pin、commit 和 prompt 声明形状，并按统一规则将记录划分为四类。

本次审计以测量块所列提交为唯一审计点。此前审计点上的数量、分类及新增名单均由本报告中的当前测量结果取代，不应继续用于描述当前状态。

本报告是信息性重算报告，不是对底层债务记录的批准，也不构成 Issue #265 的关闭决定。

## 2. 方法与判定口径

### 2.1 Evidence

`Evidence READY` 表示记录声明了 digest，且该 digest 与其所指向的 prompt snapshot 文件内容 SHA-256 一致。

`Evidence NONE` 表示记录没有可用于该项核验的 digest 声明。

Evidence 状态只回答快照内容是否有可核验的 digest，不代表该记录已经具备不可变的 Git 对象 pin，也不代表其 prompt 来源 commit 已被证明可达。

### 2.2 Pin

Pin 按 manifest 中的声明分类：

- `NONE`：没有 `prompt_file_blob_sha`，也没有 `prompt_file_commit_sha`。
- `BLOB_PIN`：声明了 `prompt_file_blob_sha`。
- `COMMIT_PIN`：声明了 `prompt_file_commit_sha`。

`BLOB_PIN` 和 `COMMIT_PIN` 是不同类型的 pin 声明。Evidence digest 不会自动转化为 Git blob pin。

### 2.3 Commit

`REACHABLE` 要求 commit 声明是可解析的完整 commit ID，并且该 commit 是审计 HEAD 的祖先。

`ABSENT` 表示 commit 未声明，或声明值不是有效的完整 commit ID。

执行可达性判断前，必须确认仓库不是 shallow repository。测量块记录的 `git rev-parse --is-shallow-repository` 结果为 `false`。浅克隆可能缺少历史对象，导致 `git merge-base --is-ancestor` 失败并产生错误的不可达判断；因此，不能在未确认完整历史的浅克隆中将该失败解释为真实的 commit 不可达。

### 2.4 Digest 与 Git object pin 不可互换

`executed_prompt_sha256` 是 prompt snapshot 内容的 SHA-256 digest；`prompt_file_blob_sha` 是 Git blob 对象的 SHA-1 标识。两者属于不同哈希空间，不能互相替代。

前者可以用于验证 snapshot 内容；后者用于标识 Git blob 对象。仅有 SHA-256 digest，不等于已经建立不可变 Git blob pin。

## 3. 当前 manifest 测量结果

### 3.1 Evidence、Pin 与 Commit

所有当前数量均以文首测量块为准。

Evidence 维度区分可核验的 snapshot digest 与没有 digest 的记录。Pin 维度区分无 pin、blob pin 与 commit pin。Commit 维度则区分缺失或格式无效的声明，以及能够解析并且可从审计 HEAD 到达的 commit。

这些维度彼此独立，不应将某一维度的状态推导为另一维度的状态。例如，Evidence READY 不代表存在 pin；存在 pin 也不自动证明所声明的 commit 可达。

### 3.2 Prompt 声明形状与 checker 的读取范围

当前 manifest 的 prompt 声明形状分为：

- `TOP`：使用顶层 `prompt_sha256` 与 `prompt_file`。
- `SESSION`：使用 `session_evidence[].executed_prompt_sha256` 与 `executed_prompt_snapshot_file`，没有对应的顶层声明形状。
- `NONE`：两种声明形状均不存在。

`scripts/ci/check_prompt_commit_trace.py` 的 `audit()` 读取顶层 `TOP` 形状，不读取 `SESSION` 形状。因此，`SESSION` 形状的记录对该函数不可见；它们可能被报告为 `NO_TRACE`、`digest_not_verified` 或 `prompt_dimension: ABSENT`。

这属于 checker 的读取范围问题，不能直接解释为相应记录没有 session evidence，也不能把 checker 的 `NO_TRACE` 输出等同于对全部 manifest 声明形状完成了证据核验。

## 4. 四类债务分类

分类规则如下：

- `TRACEABLE`：Evidence READY、有 pin，且 commit REACHABLE。
- `UNPINNED`：Evidence READY，但没有 pin。
- `NO_COMMIT`：Evidence READY、有 pin，但 commit 不属于 REACHABLE。
- `NO_EVIDENCE`：Evidence 不是 READY。

四类互斥，且覆盖当前 manifest 全部记录。数量及总量交叉核对见文首测量块。

### 4.1 TRACEABLE

以下记录满足 Evidence READY、有 pin 且 commit REACHABLE：

AID-2026-041、042、043、047、048、049、059、061、212、303、327、329、332、342、350、380、401、402

### 4.2 UNPINNED

以下记录满足 Evidence READY，但没有 pin：

AID-2026-001、012、013、014、016、023、024、025、026、031、050、051、052、053、054、055、056、057、058、060、062、063、064、066、067、068、069、070、071、072、073、074、075、076、077、078、079、080、081、082、084、085、089、090、091、092、094、096、097、098、099、100、101、102、103、104、105、106、107、108、109、111、112、114、115、116、140、150、170、172、173、174、183、186、188、189、190、191、192、193、197、198、199、200、204、210、211、240、241、242、250、251、252、253、254、255、256、260、264、265、267、268、269、279、280、281、284、285、286、287、290、291、292、295、297、302、311、321、323、324、325、326、328、330、331、340、348、349、351、395

### 4.3 NO_COMMIT

以下记录满足 Evidence READY、有 pin，但 commit 不属于 REACHABLE：

AID-2026-002、003、007、011、033、034、040、044、045、046、293、294、296、312、313、341、343、344、345、346、347、357、358、360、361、362、381、382、383、384、385、386、387、388、396、403、404、408、410、411、414、415、416、417、418、419、421

### 4.4 NO_EVIDENCE

以下记录的 Evidence 状态不是 READY：

AID-2026-004、005、006、008、009、029、030、093、095、110、113、261、FIX-2026-P1-T1

## 5. 与旧快照的差异

旧快照为 `e89e0828`。与旧快照相比，当前 manifest 总量增加；没有删除记录。

新增名单如下，按本次实测原样列出：

AID-2026-034、AID-2026-313、AID-2026-350、AID-2026-383、AID-2026-385、AID-2026-386、AID-2026-387、AID-2026-388、AID-2026-396、AID-2026-401、AID-2026-402、AID-2026-403、AID-2026-404、AID-2026-408、AID-2026-410、AID-2026-411、AID-2026-414、AID-2026-415、AID-2026-416、AID-2026-417、AID-2026-418、AID-2026-419、AID-2026-421

新增与删除数量、旧快照与当前快照总量的算术关系，以文首测量块所列结果为准。

## 6. Session Evidence 与 checker 可见性

`SESSION` 形状通过 `session_evidence[]` 中的 `executed_prompt_sha256` 和 `executed_prompt_snapshot_file` 保存执行 prompt 的摘要及快照路径。

当前 checker 的 `audit()` 只读取顶层 `prompt_sha256` 与 `prompt_file`。它没有把 `session_evidence[]` 中的执行 prompt 声明纳入相同的读取路径。因此，不能仅凭 checker 对顶层字段的输出，就断言 SESSION 记录没有 prompt evidence。

同时，session snapshot 的 SHA-256 digest 不等于 Git blob SHA-1 pin。读取 session evidence 可以改善证据识别和核验，但不能在没有对应 Git pin 的情况下宣称已建立不可变对象绑定。

## 7. 账目解释与边界

本次分类将 Evidence、Pin、Commit 和声明形状分开处理，避免把 snapshot 内容核验、Git 对象固定和 commit 可达性混为一谈。

`TRACEABLE` 只表示记录同时满足本报告定义的三项条件。它不表示其余记录都没有任何证据，也不表示这一类别的数量已经构成普遍覆盖。

`UNPINNED` 与 `NO_COMMIT` 是不同的债务状态：前者缺少 pin；后者虽有 pin，但没有满足本报告要求的可达 commit。两者都不能据此称为已经可追溯。

`NO_EVIDENCE` 表示本次定义下没有 READY evidence；它本身不构成对 AC6 验收结果的单独裁决。

## 8. AC6 disposition and dissent

Issue #265 的 AC6 由代行会话 `6b0beb0c` 于 `2026-11-29` 代行裁定。

授权来源为：「操作方当日指令，非自然人签署」。

裁决状态为 `[x]`，限定语为：「运行上可用、普遍覆盖未建立」。

协调方原有 `[ ]` 异议及其撤回理由：异议的前提是「零覆盖也能过」。该前提已被 TRACEABLE 类中的独立逐条复核结果证伪，因此协调方撤回该异议。

协调方撤回异议不改变 Owner 已作出的 `[x]` 裁决，也不改变 AC6 的验收判据。Issue #265 仍不关闭。唯一关闭前置条件是：当前 manifest 中每条 `NO_TRACE` 均逐条对应正式债务记录，且正式台账分类与当前 manifest 一致。

## 9. Non-claims

本报告明确不主张：

- `UNPINNED` 已经可追溯。
- `NO_COMMIT` 已经可追溯。
- `TRACEABLE` 的数量足以证明普遍覆盖或充分覆盖。
- `NO_EVIDENCE` 因证据缺失而自动导致 AC6 不成立。
- 本次重算改变了 AC6 的验收判据。
- 本次重算使 AC6 的判据变得更严格或更宽松。
- checker 对顶层字段的读取结果，已经覆盖并核验全部 SESSION 形状声明。

本次工作是账目口径修正，不改变 AC6 的验收判据。

## 10. 结论

本报告以文首测量块指定的当前 `origin/main` 审计点重新计算 manifest，并按 Evidence、Pin、Commit 和 prompt 声明形状分别呈现结果。

正式关闭 Issue #265 前，仍须满足本报告 AC6 disposition and dissent 一节所列的唯一关闭前置条件：当前 manifest 中每条 `NO_TRACE` 均逐条对应正式债务记录，且正式台账分类与当前 manifest 一致。
