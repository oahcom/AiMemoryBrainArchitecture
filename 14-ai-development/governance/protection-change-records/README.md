---
document_metadata:
  domain: ai-development
  role: reference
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

# branch protection 变更记录

对 `main` 分支保护配置的每一次已知变更的 append-only 记录，以及批准当前基线
时所依据的授权。

## 这个机制能做什么、不能做什么

仓库归个人账号所有。`GET /orgs/oahcom/audit-log` 返回 `404`，也没有其他
actor 级别的数据源，因此**谁（哪个人、哪个 token）改过 branch protection
无法被证实**。这是结构性缺口，不是本目录的缺陷。

> 本机制提供持续的状态漂移检测与可追溯的基线治理。它不提供完整的 actor 级
> 审计能力，也不保证能发现两次观测之间发生并回滚的瞬时变更。
>
> This mechanism provides continuous state-drift detection and traceable baseline governance. It does not provide complete actor-level auditability or guarantee detection of transient changes that occur and revert between observations.

具体来说：

- 周期性快照能发现**持续存在**的漂移；它看不见两次采样之间改动后又改回的变化。
- 记录**绝不能把检测者写成变更者**。执行者未知时，`attribution.status` 为
  `unattributable`，`attribution.actor` 为 `null`。
- 只有证据能证明时，`change.changed_at` 才记录变更时间；否则为 `null` 且
  `changed_at_status: unknown`。**PR 合并时间不是 protection 变更时间的证据**：
  追平基线的 PR 是在事实之后才合入的。
- 无法确定具体时刻时，用 `change.observed_interval` 界定变更可能发生的窗口。

## 三个互相不可替代的对象

| 对象 | 回答什么 |
|---|---|
| `scripts/ci/baselines/protection-fingerprint.json` | 仓库**批准**的是什么 |
| `records/PCR-*.yaml` | **观测到**什么变化、能否归因 |
| `scripts/ci/check_protection_change_records.py` | 记录集是否**完整、append-only 且诚实** |

线上存在不等于已经批准；批准也不能代替线上观测。

## `check_protection_change_records.py` 强制的规则

1. 每条记录通过 `schema.json` 校验，且文件名等于 `record_id`。
2. `record_id` 唯一。
3. base ref 上已有的记录不可变：不得修改、不得删除。
4. 新记录必须引用真实存在的 `AID`（`14-ai-development/work-items/<AID>/manifest.yaml`）。
5. `scripts/ci/baselines/protection-fingerprint.json` 的 `fingerprint` 一旦变化，
   必须有一条新记录，其 `change.after.contexts_count` 等于新基线的上下文字数。
   **即使线上平台已经报告了那个数字，只改 JSON 数字也不算批准。**
6. `unattributable` 记录不得写执行者，也不得断言 `changed_at`。
7. 标记 `retrospective_unattributed` 的记录必须是无法归因的；
   `approved_with_aid` 的记录必须引用 AID。
8. `completeness: partial` 不得携带 `fingerprint`。恢复不全就如实写不全，
   不允许把部分证据包装成完整观测。

## 新增一条记录

1. 认领真实工作项（`scripts/ci/claim_work_item_id.py`），**不得编造 AID**。
2. 复制当前基线 fingerprint，实施变更，用真实观测填写 `before` / `after` / `diff`。
3. 新增 `records/PCR-<年份>-<编号>.yaml`，**不得修改已有文件**。
4. 若基线同时变化，记录必须与本 PR 同体：两者是同一个批准单元。

## 历史

`records/` 补录的是在还没有本机制时被改动、却从未留下记录的那几次漂移：

| 记录 | 变更 | 归因 |
|---|---|---|
| `PCR-2026-001` | `strict` true → false → true | 无法归因 |
| `PCR-2026-002` | contexts 16 → 19 | 无法归因 |
| `PCR-2026-003` | contexts 19 → 22 | 无法归因 |
| `PCR-2026-004` | contexts 22 → 23 | 无法归因 |

补录记录标记为 `retrospective_unattributed`。它们**不声称**变更发生当时已被
批准；它们声称的是：变更发生了、被发现了、且无法归因。
