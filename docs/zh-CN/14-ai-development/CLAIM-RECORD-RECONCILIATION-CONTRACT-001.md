# 申领记录对账与 PR-to-AID 基数契约（`#1759`）

- **文档编号**：`CLAIM-RECORD-RECONCILIATION-CONTRACT-001`
- **关联 Issue**：`#1759`（*chore(governance): reconcile the ledger-only, ref-only and multi-AID claim records*）
- **状态**：规范性契约（纯架构治理收敛）
- **目标分支**：`release/2026-12-12`
- **可执行门禁**：`scripts/ci/reconcile_claim_authorities.py`

<!-- BEGIN_ISSUE_1759_CLAIM_RECONCILIATION_CONTRACT -->

## 1. 双权威对账范围

工作项申领标识横跨三个可独立审计的 Git 数据源：
1. **权威 A（Claim Refs）**：只创不改的引用 `refs/heads/aid-claims/AID-*`。
2. **权威 B（Claim Ledger）**：`work-item-claims` 分支上的只追加账本记录。
3. **目标树清单元数据**：`14-ai-development/work-items/AID-*/manifest.yaml`。

对账默认必须保持**严格只读**（`--dry-run`）。严禁为了消除已观测漂移而静默删除或改写任何历史申领引用、账本记录或清单文件。

## 2. 六类异常切片与确定性分类

新鲜双权威盘点发现的每条差异都必须归类至以下六个确定性切片之一或多个：

| 切片 | 代码 | 定义 | 默认处置 |
| --- | --- | --- | --- |
| Slice A | `A_ONLY` | 权威 A 存在申领引用，但缺少权威 B 账本投影或目标树清单。 | `PENDING_OWNER_DECISION`（补齐投影或通过只追加历史显式释放）。 |
| Slice B | `TREE_ONLY` | 目标树存在清单目录，但缺少对应权威 B 账本行。 | `PENDING_OWNER_DECISION`（历史回填或前注册表豁免）。 |
| Slice C | `NULL_PR` | 账本行 `pull_request: null`（遗留普通提交锚点、引导哨兵或可恢复 PR）。 | `PENDING_OWNER_DECISION`（保留空值、附历史废弃引导哨兵或回填实证 PR）。 |
| Slice D | `MULTI_AID_PR` | 单个 Pull Request 关联了多个 `AID-*` 工作项。 | `HISTORICAL_BATCH_ALLOWLISTED`（`#354`、`#625`、`#1056`、`#1067`）或 `CARDINALITY_VIOLATION` / `PENDING_OWNER_DECISION`。 |
| Slice E | `STALE_CLAIMED_IN_TREE` | 工作项清单已落入目标树，但账本行仍保持 `CLAIMED`。 | `PENDING_OWNER_DECISION`（维持纯占位语义或追加 `CLAIMED -> MERGED` 状态迁移）。 |
| Slice F | `ABANDONED_WITHOUT_HISTORY` | 账本行状态为 `ABANDONED`，但缺少只追加历史迁移记录与原因。 | `PENDING_OWNER_DECISION`（在不伪造事实前提下补全实证前序状态/时间戳/原因）。 |

## 3. PR-to-AID 基数强制约束

- **默认规则（1:1 基数）**：每个新增 Pull Request 在权威 A 与权威 B 中最多只能拥有 **1 个** `AID-*` 工作项。
- **显式历史白名单**：仅在历史盘点中识别已验证的批量注册 PR（`#354`、`#625`、`#1056`、`#1067`）及显式冻结待裁决历史 PR（`#1329`、`#1661`、`#1663`、`#1685`）。
- **默认失败闭环（Fail-Closed）**：任何新引入且关联 `>= 2` 个不同 `AID-*` 的 Pull Request 在 `--check-cardinality` 检查中必须报错 `PR_AID_CARDINALITY_VIOLATION`。

## 4. 十二项待裁决 Owner 问题（`#1759`）

在经审计的 Owner 裁决落地前，对账器将全部 12 项未决问题显式标记为 `PENDING_OWNER_DECISION`：
- `Q01`：Slice A 六条仅引用记录（补投影 vs 显式释放）。
- `Q02`：`AID-2026-447` / `AID-2026-449` 共享 Issue `#719` 与分支 `fix/branch-freshness-doctrine`。
- `Q03`：`AID-2026-448` / `AID-2026-450` 无 Issue 关联占位。
- `Q04`：Slice B 17 条仅树记录（账本回填 vs 前注册表豁免）。
- `Q05`：Slice C 七条普通提交锚点迁移记录（`AID-2026-004/005/006/008/009/011/014`）。
- `Q06`：引导哨兵 `AID-2026-262` / `AID-2026-263`。
- `Q07`：`AID-2026-313` 归属 PR `#1458` 判定。
- `Q08`：历史批量注册 PR（`#354`、`#625`、`#1056`、`#1067`）。
- `Q09`：`AID-2026-151` / `AID-2026-174` / `AID-2026-188` 在 PR `#1329` / `#1337` 下的重编号关系。
- `Q10`：PR `#1661`（`AID-2026-409`/`420`）与 PR `#1663`（`AID-2026-412`/`414`）共享 PR 记录。
- `Q11`：PR `#1685` 下 `AID-2026-427` / `AID-2026-431` 的独立性判定。
- `Q12`：合并后 `CLAIMED -> MERGED` 生命周期语义（47 条滞留记录）以及 `AID-2026-187`、`AID-2026-333`、`AID-2026-406` 的 `ABANDONED` 历史记录。

## 5. 可审计、可断点续跑的迁移协议

未来任何获授权执行 Owner 裁决的迁移流程必须：
1. 先执行只读 `--dry-run` 并锁定 `authority_a_fingerprint` 与 `authority_b_commit_sha`。
2. 输出幂等、带检查点的迁移计划（`checkpoint_id`、`step_id`、`work_item_id`、`precondition`、`append_only_action`、`owner_decision_ref`）。
3. 对任何 `owner_decision_ref` 仍为 `PENDING_OWNER_DECISION` 的步骤拒绝执行（fail-closed）。
4. 迁移后重新运行只读校验，实证零未批准基数违规且零未解释双权威漂移。

<!-- END_ISSUE_1759_CLAIM_RECONCILIATION_CONTRACT -->
