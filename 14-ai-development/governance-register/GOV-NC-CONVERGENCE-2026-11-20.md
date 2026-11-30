---
document_metadata:
  steward: "A — Principal Integration / Architecture Governance"
  domain: ai-development
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "No approval record exists in this repository; recorded as NOT_RECORDED rather than inferred."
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
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
---
# 治理收敛定义与执行边界

**载体**：`GOV-NC-CONVERGENCE-2026-11-20`
**状态**：`ACTIVE` — 行为约束部分即日生效；平台能力部分等待 Owner 决策
**来源**：Owner 裁决 P5（协调会话 `6b00735c`，2026-11-20 复检后）
**关联登记**：`DIRECT-MAIN-001`、`SELF-AUTH-002`、`MERGE-AFTER-RULING-003`、`AC-UNMET-CLOSURE-004`

---

## 1. 为什么需要这份文件

前一阶段的做法是：假定门禁能阻止违规，然后记录门禁被违反。

该假定已被三次实测否定：

| PR | reviews | 合并时 check 状态 | 建立到合并 |
|---|---:|---|---:|
| #390 | 0 | 2 × `NOT_EXECUTED` | 36m41s |
| #394 | 0 | 1 × `NOT_EXECUTED` | **14s** |
| #395 | 0 | 1 × `NOT_EXECUTED` | 9m49s |

平台侧强制不可用（`branches/main/protection` → 403，token 持有 `admin: true`）。因此不能继续把「有 PR」「检查显示 failure」「已合并」当作治理安全保障。

本文档把治理目标从「假定门禁能阻止违规」改为「明确记录、限制授权、验证结果，并将平台能力缺口提交 Owner 决策」。

**这不意味着接受无审查合并成为正常流程。**

---

## 2. 三个层次

### 层次一：记录收敛（当前可执行）

已达成的判定标准：

- 所有已发现的直推、无审查合并、未执行检查、未授权豁免，均有独立登记。
- 每条登记具备：时间、commit SHA、PR 号、操作者可归属状态、检查结果、处置状态。
- 不把 `NOT_EXECUTED` 算作 PASS，也不算作实质 FAIL。
- 不把平台允许合并等同于治理合规。
- 不把未验证根因写成事实。

当前登记覆盖：

| 失效类别 | 登记 | 规模 |
|---|---|---|
| 变更未经 PR 进入 `main` | `DIRECT-MAIN-001` | 53 个 commit |
| 裁定权由被裁定方自己发布 | `SELF-AUTH-002` | 1 份文书、7 次关闭 |
| PR 存在但门禁未满足即合并 | `MERGE-AFTER-RULING-003` | 3 个 PR |
| Issue 在自定 AC 未满足时关闭 | `AC-UNMET-CLOSURE-004` | 1 个 Issue，4/10 条 AC 不满足 |

### 层次二：平台能力决策（等待 Owner）

Owner 必须决定是否：

1. 升级仓库所属计划，获得适用的分支保护能力；
2. 将仓库公开，以满足对应功能条件；
3. 接受平台无法强制保护的现实，并正式定义风险接受边界。

**在这个决策作出之前：**

- 不得宣称 M-3 已解决。
- 不得把 M-3 写成单纯的「待执行任务」。
- 正确状态为 `PLATFORM_UNAVAILABLE`。

该项的唯一载体是 Issue #283（`PLATFORM-RESIDUAL — required-check enforcement and branch controls`）。#396 已并入其中。

### 层次三：行为约束（立即生效，不冒充技术保护）

以下为本会话的**自我约束**，不是对他人能力的描述，也不构成技术门禁：

| # | 约束 |
|---|---|
| B-1 | 不得将「PR 创建成功」当成合并许可 |
| B-2 | 未完成独立审查和 exact-Head 检查的 PR，不得由本会话主动合并 |
| B-3 | Owner 的明确保持 OPEN 指令继续具有治理约束力 |
| B-4 | 发现未经授权的合并，必须登记为治理不合规，不得追认为合规 |
| B-5 | 不得把「平台无法阻止」改写成「治理允许」 |

---

## 3. 暂停边界的准确范围

在平台强制保护不可用期间，对于需要通过 `main` 合并的治理变更：

**允许：**

- 准备文件、测试、证据。
- 创建 PR。
- 执行本地验证。
- 执行远端只读核验。

**不允许：**

- 由本会话自行合并 PR。
- 将未审查合并当作正常交付路径。
- 把「已合并」当作「已验收」。

**若其他有权限的账号仍然合并：**

- 按实际事实登记。
- 不追认为合规。
- 不因此改变登记的 `OPEN` 状态。

这不是声称可以阻止其他管理员。这是明确本会话自身的授权边界。

---

## 4. 与既有裁决的一致性

| 裁决 | 来源 | 本文档的对应 |
|---|---|---|
| 不得自任命 acceptance_authority / sponsor / accountable_owner | 任务书 + 协调会话 | §2 层次三 B-2；`SELF-AUTH-002` §6 |
| 不得绕过分支保护 | 任务书 | §2 层次二；无法执行，故记录为 `PLATFORM_UNAVAILABLE` |
| 不得擅自合并 | 任务书 + P6 | §3 不允许项 |
| 不得把 CI 未跑当测试通过 | 任务书 + P7 | §2 层次一第三条 |
| 不得把同一会话自审描述成独立审查 | 任务书 | `SELF-AUTH-002` 全篇 |

本文档不新设任何权力，不任命任何人，不解除任何 `NOT_ASSIGNED` 状态。

---

## 5. 收敛的判定

**当前可判定为收敛的：** 层次一。所有已知失效均已有可检索登记，且登记内容可被第三方复现。

**当前不可判定为收敛的：** 层次二。需要 Owner 决策。

**层次三不是收敛条件，是行为边界。** 它约束本会话，不约束他人。

因此本文档的诚实表述是：

> 治理状态为 `RECORDED_NOT_PREVENTED`（已记录，未阻止）。

这个表述不能升级为 `REMEDIATED`，直到：

1. 平台能力决策作出并实施；
2. 或所有参与方在无技术强制下持续遵守，且有足够时长的观察记录。

**记录完整不等于风险消失；平台不可强制不等于治理门禁失效后可以继续照常合并。**

---

## 6. 明确未做的事

- 未任命任何 Sponsor / accountable_owner / acceptance_authority。
- 未解除任何 `NOT_ASSIGNED`。
- 未放行 AID-2026-023/024/026 的 R2。
- 未重开除 #384 以外的任何 Issue（#384 的重开依据是独立裁决 P1）。
- 未 revert 任何 commit。
- 未修改 `PR-GOVERNANCE-001`。
- 未声称本文档具有技术强制力。

---

## 7. 相关

- `GOV-NC-2026-11-20-DIRECT-MAIN-001` §8 C-3、§13
- `GOV-NC-2026-11-20-MERGE-AFTER-RULING-003` §8 M-3、§11.1
- Issue #283（平台能力唯一载体）
- Issue #352（CI 配额耗尽）
- `14-ai-development/PR-GOVERNANCE-001.md` §3 / §4 / §5
