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
# 双语文档分层策略

- **文档 ID：** AI-DOC-BILINGUAL-TIERING
- **版本：** 1.0
- **状态：** PROPOSED（待项目治理权威正式采纳）
- **Owner：** Integration Owner（分类规则）；各领域 Owner（其领域文档）
- **英文对应：** [bilingual-tiering-policy.en.md](bilingual-tiering-policy.en.md)
- **上位依据：** GOV-DOC-001、AI-STD-001 §7.1、AI-EXEC-001 §3、AI-EXEC-002 §7.1

## 1. 目的与适用范围

本策略为仓库文档建立可审计的双语分层：明确哪些文档必须提供中英文版本、哪些文档可选择双语、哪些文档以中文为优先权威版本。分层用于安排文档交付与审查，不改变任何领域 Owner 的决策权，不降低上位规范规定的双语门禁。

本策略的分类数量基线如下。这些数字来自对全仓库 593 个 Markdown 文件的逐文件分类提案（`14-ai-development/work-items/FIX-2026-P1-T3/tier-mapping-proposal.yaml`，基线提交 `f0a3747b279bcb83297b4490f5cd0bb3e1dbfc17`，状态 PROPOSAL）：

| 层级 | 逐文件数 | 目录规则覆盖 | 语言策略 | 约束 |
|---|---:|---:|---|---|
| Tier 1 | 26 | — | 必须双语 | 每个文件均须有中文与英文版本 |
| Tier 2 | 10 | — | 可选双语 | 仅限明确列入白名单的文件 |
| Tier 3 | 27 | 192（reviews/） | 中文优先 | 是否增加英文版须经 Owner 确认 |
| 待确认（UNKNOWN/TIER1_CANDIDATE） | — | 338（docs/、prompts/、14-ai-development/、13-engineering-decisions/） | 人工确认 | UNKNOWN 不得自动晋升，视为 BLOCKED |

逐文件 63 个 + 目录规则覆盖 530 个 = 593 个，全库无遗漏。目录规则是分析性分组而非最终分类：其覆盖的文件在逐文件确认前维持 UNKNOWN（人工确认）或 TIER1_CANDIDATE（待逐文件核验）状态。

**与早期规划数字（32/15/30）的关系：** 本策略草案在实施前曾以规划估算登记 Tier 1=32、Tier 2=15、Tier 3=30。这些是分类规则设计阶段的目标上限，不是对仓库实际文件的清点结果。实施阶段的逐文件清点（基线 `f0a3747b`）产生了上表实际数量：Tier 1 = 26，实际清点结果，取代规划估算 32，因部分规划候选经逐文件核验不符合 Tier 1 架构契约标准；Tier 2 = 10，实际清点结果，取代规划估算 15，白名单按同一标准收紧；Tier 3 逐文件 = 27，实际清点结果，取代规划估算 30，清点将散落在 recovery/、scripts/ 与仓库根目录的会议及验收记录一并纳入逐文件清单。规划数字与实际基线的差异已由本节说明取代；此后任何引用均须使用实际基线，并以逐文件清单的提交 SHA 为准。

以上数量不得被解释为允许新增、删除或重新分类文件。实际路径归属必须由经授权的逐文件分类清单确定；不得仅凭目录、扩展名、文件名或自动启发式推断分类。

## 2. 分层定义

### 2.1 Tier 1 — 强制双语（基线 26 个逐文件登记）

1. 每个 Tier 1 文件 MUST 同时具有中文与英文对应版本；两者须在同一变更集中创建或更新。
2. 两种语言必须表达相同的规范含义、约束强度、决策状态、稳定标识、示例和链接关系。
3. 任一语言版本缺失或实质不一致，均视为未完成（NOT DONE），并阻止相关交付进入 ACCEPTED；不得以工作量、翻译延迟或分类工具结果为由豁免。
4. **Tier 1 不允许降级。** 任何将 Tier 1 改为 Tier 2、Tier 3 或其他较低义务级别的提议均无效，除非项目治理权威通过独立、明确的规范修订正式变更本策略及其分类基线；普通 Owner 确认、脚本输出或单次任务批准均不能构成降级授权。
5. 中文与英文文件应相互链接，并记录共同源版本或同一变更集标识。

### 2.2 Tier 2 — 白名单可选双语（基线 10 个白名单文件）

1. Tier 2 仅适用于经明确批准的白名单路径（基线清单登记 10 个）。白名单之外的文件不得因相似用途、目录位置或作者判断而自动归入 Tier 2。
2. 对白名单内文件，可由负责 Owner 根据读者、维护成本和使用场景决定是否提供英文对应版本；选择双语时仍须满足语义一致和双向链接要求。
3. **Tier 2 的可选双语属性绝不豁免架构语义变化的双语门禁。** 只要某项修改影响或可能影响架构含义、接口/协议、数据模型、状态机、权限边界、跨模块契约或系统行为，即使文件属于 Tier 2，也 MUST 按 GOV-DOC-001、AI-STD-001 §7.1 和 AI-EXEC-002 §7.1 同步更新权威中文与英文文档，并提供语义一致性证据。
4. Tier 2 不是对上位双语要求的例外，也不是把架构语义变更标记为“可选翻译”的依据。
5. 白名单变更必须有可追溯的 Owner/治理批准记录；增删路径不得由脚本自动执行。

### 2.3 Tier 3 — 中文优先（基线 27 个逐文件登记，另有 192 个 reviews/ 目录规则文件）

1. Tier 3 文件以中文作为默认权威版本；不得仅因存在英文读者或自动化工具支持而推定必须翻译。
2. 是否创建或维护英文对应版本，**必须由该文件的责任 Owner 明确确认**，并记录确认人、范围、目标读者及维护责任。
3. Owner 确认“无需英文版”仅表示该文件在当前分类下维持中文优先，不构成对架构语义双语门禁或其他上位规范的豁免。
4. 若 Tier 3 文件的修改影响架构语义，仍须依上位规范更新必要的中英文权威文档；必要时先将受影响的规范性文档识别为 Tier 1 或其他适当类别，并走正式分类变更流程。不得以 Tier 3 标签阻断必要的双语更新。

## 3. 分类权威与未知分类（F1）

1. 分类以经批准的逐文件清单为唯一权威来源。每条记录至少包含：仓库相对路径、Tier、适用语言要求、责任 Owner、批准依据/记录、清单版本或提交 SHA。
2. 自动检查只能验证已知分类、路径覆盖和规则一致性；不得自行推断或静默补齐缺失分类。
3. **未知分类必须标记为 `UNKNOWN` 并等待人工确认。** 工具必须输出文件路径和待确认状态，不得将其默认归入 Tier 2 或 Tier 3，不得自动修复分类，也不得将 UNKNOWN 报告为 PASS。
4. 人工确认须由有权确定该文件分类的 Owner 或治理授权者作出，并更新逐文件清单；在确认前，该文件的分类门禁状态为 BLOCKED / NEEDS_CONFIRMATION。
5. 文件移动、重命名、新增、删除或职责变化均须重新核验分类；路径变更不得继承旧分类而不留审计记录。

## 4. 双语一致性与审查要求

对必须双语的文件，以及因架构语义变化触发双语门禁的文件，审查者 MUST 基于同一源版本比较：

- 规范含义与 MUST/SHOULD/MAY 等约束强度；
- 稳定 ID、字段名、API/协议标识及状态值；
- 决策状态、Owner、例外条件和关闭标准；
- 示例、命令、配置键、路径及引用；
- 双向链接、版本/来源标记和变更范围。

实质差异、缺失对应版本或无法确认同源关系时，结果为 FAIL / BLOCKED，不得以“基本翻译一致”代替证据。纯翻译不得引入新决策或改变规范强度。

## 5. 分类变更与例外

1. Tier 1、Tier 2 白名单或 Tier 3 的重新分类，必须通过正式变更记录说明理由、影响文件、提议者、批准者、生效版本及迁移安排。
2. Tier 1 不得通过普通例外降级。若上位规范允许临时 STALE 处理，必须由有权治理主体正式批准，注明权威临时版本、Owner、跟踪 Issue 和截止日期；该例外不改变 Tier 1 分类。
3. Tier 2 的白名单资格不得被解释为架构语义变化的豁免。
4. Tier 3 英文版本的创建与否由责任 Owner 确认；分类争议或 Owner 不明时，标记 UNKNOWN 并升级，不得由实现者代替 Owner 决定。

## 6. 交付记录与验收

每次涉及本策略的实质变更应记录：

- 变更文件路径、变更前后 Tier 及其批准依据；
- 中文/英文文件路径及共同源版本；
- 语义、标识、状态、示例和链接的一致性检查结果；
- UNKNOWN 项、人工确认者及确认记录；
- 未完成事项、责任 Owner 和客观关闭条件。

验收不得将 NOT RUN、UNKNOWN、缺失或未确认状态当作 PASS。Tier 1 双语完整性、Tier 2 架构语义双语门禁、Tier 3 Owner 确认均须有可追溯证据。

## 7. 与上位规范的关系

本策略是文档分类与执行规则，不取代 GOV-DOC-001、AI-STD-001、AI-EXEC-001、AI-EXEC-002 或任何领域 Owner 契约。发生冲突时以上位规范及正式治理决议为准。本策略不得被用于削弱架构语义变更的双语义务、独立审查、验收或发布门禁。

## 8. 生效

本文在治理权威正式采纳前为 PROPOSED。采纳记录须明确批准者、生效日期、采用的逐文件分类清单版本及其 SHA。任何自动化实现均须遵循本策略，尤其是 UNKNOWN 人工确认、Tier 1 不可降级及架构语义双语门禁。

采纳记录的空白表格见 `14-ai-development/work-items/ADOPTION-EVIDENCE-2026-P1/adoption-record-template.md`；已就绪证据与仍缺失证据的汇编见同目录 `adoption-evidence-dossier.md`。两份均为准备材料：不构成采纳，不得被引用为已采纳，也不得被引用为批准者已存在。
