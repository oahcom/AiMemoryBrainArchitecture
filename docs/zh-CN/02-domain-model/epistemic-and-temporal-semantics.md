---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "452257540daf626aae9bddc2acfcde1850921a22d558356745065cd256e5f21c"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-200/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-11-27"
      last_verification_note: "为原本无 front-matter 的镜像补 GOV-DOC-002 分类：仅记录 domain、role、状态与规范源路径（依据正文自述：Status: Core distinctions DECIDED）；不主张规范权威，也不证明与源语义对等。补元数据前正文 blob：0d90727ffdf1800463e8089135f8d0de2a96f48d。"
    usage_status: Active
    modification_status: Pending-Reapproval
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/epistemic-and-temporal-semantics.md"
    en: "docs/en/02-domain-model/epistemic-and-temporal-semantics.md"
    zh-CN: null
---
# 认知与时间语义

- 文档 ID：DOMAIN-EPISTEMIC-TEMPORAL-001
- 版本：1.0
- 源规范：[规范性原文](../../../02-domain-model/epistemic-and-temporal-semantics.md)
- 源版本： 601213f4d6b4c81f66654a4c682653e775d9d9ed
- 对应英文：[Epistemic and Temporal Semantics](../../en/02-domain-model/epistemic-and-temporal-semantics.md)
- 状态：核心概念区分为 DECIDED；`TimeValue` 规范化、不可逆 `Claim` 撤回/恢复、GRADE `strength_tier` 及四轴 `ConfidenceRecord` 校准契约已在 `COG-20261209-01`（Issue `#3197`）收敛（待审批及独立运行时验证）
- Owner：Memory Domain Model（MB-01；Owner B）
- 关联不变量与权威记录：`I-01`、`I-05`、`I-14`、`I-15`、`I-23`、`I-24`；`OWNER-DECISION-FACT-RETRACTION-001`

## 1. 目的与边界

Brain 必须保留各种声明，同时避免夸大其确定性，并区分事件发生时间与 Brain 获知或记录该信息的时间。本文定义语义字段、状态转换约束与可证伪契约门禁，不定义模型校准算法、验证算法或查询排序。

本规范保留既有 `EvidenceLink` / `Claim` / `Fact` 权威边界及 Owner B 的决策权威。本文仅定义规范性领域契约与 CI 门禁标准，不授权在 `crates/**` 中进行 Rust 实现，且在独立实现并验证之前不主张运行时一致性。

## 2. Epistemic Status（认知状态）

**DECIDED：** Epistemic Status 回答“该命题基于什么、处于什么认知地位？”它独立于 Memory Lifecycle。

| 状态 | 含义 | 最低依据 |
|---|---|---|
| Observed | 对状态或事件的直接捕获观察 | Observer/Sensor/Adapter 身份、Scope、观察时间或明确未知 |
| Reported | 某来源作出命题声明；Brain 尚未独立验证 | 可识别的报告来源及来源 Evidence |
| Inferred | 通过声明的过程从前提推导而来 | 父级 Claim/Evidence、方法引用、派生时间 |
| Verified | 通过声明的验证程序或权威 Attestation | 验证方法、验证者/来源、Evidence、验证时间 |
| Disputed | 仍存在实质不兼容的 Claim 或 Evidence 立场，尚未解决 | Conflict 记录或不兼容立场引用 |
| Retracted | 经授权来源/流程撤回先前声明，或该声明被判定无效 | 原因、Actor/Authority、时间、保留的原始声明 |

这不是线性的置信度等级。Observed 也可能进入 Disputed；Reported 以后可以被 Verified；Inferred 可以被 Retracted。Verified 不意味着永远真实。

```mermaid
stateDiagram-v2
 [*] --> Observed
 [*] --> Reported
 [*] --> Inferred
 Observed --> Verified: verification evidence
 Reported --> Verified: independent verification
 Inferred --> Verified: verification procedure
 Observed --> Disputed: conflict discovered
 Reported --> Disputed: conflict discovered
 Inferred --> Disputed: conflict discovered
 Verified --> Disputed: counter-evidence
 Disputed --> Verified: explicit resolution
 Disputed --> Retracted: authorized withdrawal
 Observed --> Retracted: source correction
 Reported --> Retracted: reporter withdraws
 Inferred --> Retracted: invalid derivation
 Verified --> Retracted: verification invalidated
```

### 2.1 不可逆撤回与追加式恢复（`COG-20261209-01`）

**DECIDED：** 状态转换以追加方式记录修订/事件。`Retracted` 在被撤回的 `ClaimRevision` 及其撤回事件上是终态且不可逆的：

1. **追加式不可变性：** `Retracted` 状态转换及其底层 `ClaimRevision` MUST NOT 就地修改、覆写或删除。
2. **显式 `ReinstatementLink`：** 恢复 MUST 仅通过追加指向不可变撤回记录的新 `ReinstatementLink` 表示（若主张自 `t3` 起恢复命题效力，则关联新的后继 `Claim` / `ClaimRevision`），绝不修改或删除原始撤回记录。
3. **强制关系类型：** 每条 `ReinstatementLink` MUST 携带 `SUPERSEDES_RETRACTION` 关系。
4. **权威单调性：** 签发 `ReinstatementLink` 的 Actor 或治理决策权威级别 MUST 大于或等于（`>=`）原始撤回的权威级别；低于原撤回权威级别的恢复尝试 MUST 被拒绝。
5. **禁止自动复活 `FactOutcome::Revoked`：** 与 `OWNER-DECISION-FACT-RETRACTION-001` 一致，追加 `ReinstatementLink` MUST NOT 自动复活任何后继 `FactRevision` 为 `FactOutcome::Revoked` 的 `Fact`。重新确立 Fact 必须经过独立且明确授权的 `Resolution` 与独立 `Attestation`。
6. **禁止 `[t2, t3)` 时间泄漏：** 若 Claim 在 `t2` 被撤回并在 `t3`（`t3 >= t2`）通过 `ReinstatementLink` 恢复，则已撤回区间 `[t2, t3)` MUST NOT 被视为有效或追溯恢复。在 `[t2, t3)` 内求值的双时态与 as-of 查询 MUST 观察到已撤回状态。
7. **确定性重放：** 完整事件与 Provenance 历史 MUST 被保留，使重放追加式事件流能够确定性复现撤回、无效 `[t2, t3)` 窗口以及 `t3` 之后的恢复状态。

## 3. Intent、Plan、Prediction 与 Outcome

**DECIDED：** Intent、Plan、Goal、Prediction、Pending Action 和 Hypothetical 都是面向未来或带模态限定的陈述。没有 Outcome Evidence 时，不得将其提升为已完成 Event 或 Verified Claim。

- planned：期望执行的未来动作；不代表已经执行。
- pending：已提交/等待结果；Outcome 未知。
- predicted：预测，不是观察。
- attempted：已尝试动作；不代表成功。
- outcome：已捕获的结果；解释仍需要 Evidence。
- observed：已捕获的观察；观察者可靠性仍需单独限定。

Agent 说“我将拯救这个世界”，只能支持一条 Reported Intent/Plan，不能证明世界已经获救。

## 4. Confidence、Relevance、Trust、Evidence Strength

| 维度 | 回答的问题 | 语义 |
|---|---|---|
| Confidence | 声明的方法在多大程度上估计该 Claim 得到支持？ | Claim 级别，受方法和校准约束 |
| Relevance | 该资产现在对某项任务有多大用处？ | 依赖 Query/Context 的 Runtime 估计 |
| Trust | 某来源/Actor/通道在声明领域内有多可靠？ | Governance/来源评估 |
| Evidence Strength | 某项具体 Evidence 对 Claim 的支持/反驳有多直接、实质？ | 针对 Claim-Evidence 关系的评估 |

规则：
1. Confidence 不等于真理；没有方法、量表和校准上下文时没有明确意义。
2. Relevance 不得改变 Epistemic Status。
3. 来源 Trust 不会自动转移给该来源产生的每个 Claim。
4. Evidence Strength 只针对特定 Claim-Evidence 链接，不是 Evidence 的全局属性。
5. 同一来源的多个副本不构成独立佐证。
6. 缺失或未校准的 Confidence MUST 保持 `null`/unknown，且 MUST NOT 编造或视作已校准概率。

### 4.1 `EvidenceAssessment` 与 GRADE `strength_tier` 契约（`COG-20261209-01`）

**DECIDED：**
- **关系角色的唯一归属：** `EvidenceLink.role` 是承载证据关系角色（`supporting`、`contradicting`、`contextual` 等）的唯一权威字段。`EvidenceAssessment` MUST NOT 定义或携带 `role` 字段。
- **规范 `EvidenceAssessment` 字段：** `evidence_link_ref`、`claim_ref`、`evidence_ref`、`strength_tier`、`method_ref`、`assessed_at`。
- **封闭四级 GRADE 枚举：** `strength_tier` MUST 规范化为精确的 `HIGH | MODERATE | LOW | INSUFFICIENT`。任何第五等级、自由文本标签或隐式别名均 MUST NOT 被接受。

### 4.2 四轴 `ConfidenceRecord` 与概率校准契约（`COG-20261209-01`）

**DECIDED：**
- **四个正交维度：** 证据强度（`EvidenceAssessment.strength_tier`）、认知置信度（`ConfidenceRecord.raw_score` / 方法限定估计值）、时间确定性（`TimeValue.certainty`）与校准状态（`ConfidenceRecord.calibration_status`）MUST 保持为独立维度；实现 MUST NOT 将它们合并为单一综合分数。
- **规范 `ConfidenceRecord` 字段：** `raw_score`、`scale`、`method_ref`、`calibration_population`、`calibration_status`（`CALIBRATED | UNCALIBRATED | STALE | UNKNOWN`）、`calibrated_probability`（`float | null`）、`assessed_at`。
- **校准概率不变量：** 只要 `calibration_status != CALIBRATED`，`calibrated_probability` MUST 为 `null`。
- **已校准值域约束：** 非空 `calibrated_probability` MUST 仅在 `calibration_status == CALIBRATED` 时允许，MUST 为有限实数（非 `NaN` 且非 `±Infinity`），且 MUST 位于闭区间 `[0, 1]` 内。

跨多条评估的数值聚合公式仍为 OPEN。

## 5. 时间模型

最少包含三个时间轴：
- **Event Time：** 被描述事件实际发生的时间。
- **Recorded At：** Brain 持久化记录该信息的时间。
- **Valid Time：** Claim 或 Relation 声称成立的时间区间。

三者不得相互替代。

### Event Time

可能未知、近似，或由来源报告。相关时保留来源时区/精度，并单独规范化。推断出的时间必须带有方法和不确定性。

### Recorded At

由 Brain 在持久化接受成功提交时赋值，不可变。Replay 保留原 Recorded At，并添加重放元数据。

### Valid Time

限定命题成立的时间。默认区间为左闭右开 `[from, to)`：
- 起止均已知：有限区间；
- 只有 from：开放结束区间；
- 只有 to：起点未知；
- 两者都没有：未知/未指定，不代表“始终有效”。

时间点断言必须明确采用点语义，不得编造持续时间。

**CANDIDATE：** 将 Canonical Version 提交时间作为第四个操作/事务时间轴，用于回答“Brain 在时间 T 认为事实是什么？”它不同于 Event Time 和 Valid Time。

## 6. 双时态历史与不确定时间

**DECIDED：** 分别保留 Valid Time 历史和 Recorded Time 历史。新报告不得抹去旧 Claim 的历史有效性。

示例：2026-04-01 记录的信息称某设备自 2026-03-10 起一直位于 Room A。Event/Effective Time 是 2026-03-10，Recorded At 是 2026-04-01，Valid Time 从 2026-03-10 开始。

### 6.1 规范化 `TimeValue` 表示（`COG-20261209-01`）

**DECIDED：** 不确定或模糊时间表达（如“五月初”“下午三点左右”“去年冬天”）MUST 保留 `source_text` 并避免制造虚假精确度。规范化 `TimeValue` MUST 携带四个显式时间端点及边界、时区与确定性元数据：

| 字段 | 类型 / 取值 | 语义 |
|---|---|---|
| `start_lower` | `timestamp \| null` | 最早可能开始时刻（`null` = 未知 / `-∞`） |
| `start_upper` | `timestamp \| null` | 最晚可能开始时刻（`null` = 未知） |
| `end_lower` | `timestamp \| null` | 最早可能结束时刻（`null` = 未知） |
| `end_upper` | `timestamp \| null` | 最晚可能结束时刻（`null` = 未知 / `+∞`） |
| `start_inclusive` | `bool`（默认 `true`） | 起始边界为闭（`[`）还是开（`(`） |
| `end_inclusive` | `bool`（默认 `false`） | 结束边界为闭（`]`）还是开（`)`） |
| `precision` | `enum`（`INSTANT \| SECOND \| MINUTE \| HOUR \| DAY \| MONTH \| SEASON \| YEAR \| UNKNOWN`） | 声明的时间粒度，不得编造更细精度 |
| `timezone_mode` | `enum`（`EXPLICIT_OFFSET \| IANA_TZ \| FLOATING_UNKNOWN`） | 时区限定模式 |
| `timezone` | `string \| null` | 显式偏移量或 IANA 时区；`FLOATING_UNKNOWN` 时为 `null` |
| `certainty` | `enum`（`EXACT \| APPROXIMATE \| INFERRED \| UNKNOWN`） | 时间确定性轴（独立于认知置信度） |
| `source_text` | `string` | 来源时间原话 |

**端点顺序与校验规则：**
1. 凡成对端点均已知时，合法 `TimeValue` MUST 满足：`start_lower <= start_upper`、`end_lower <= end_upper`、`start_lower <= end_lower`、`start_upper <= end_upper` 且 `start_lower <= end_upper`。
2. 当 `start_lower == end_upper`（两者均已知）时，仅当 `start_inclusive == true` 且 `end_inclusive == true` 作为时间点断言才有效；退化的开/半开区间（如 `[t, t)`）MUST 判定为无效并拒绝。
3. 任何端点倒置或非法顺序 MUST 确定性校验失败，MUST NOT 静默交换或强行修正。

**`FLOATING_UNKNOWN` 有界时区不确定性：**
- 当 `timezone_mode == FLOATING_UNKNOWN` 时，规范化 MUST NOT 将时间戳静默强制转换为 UTC 或单一时间点。
- 投影到 UTC 比较轴时，规范化 MUST 将时区不确定性显式限定在浮动本地时间边界的 `±14` 小时内：有效下界端点偏移 `-14h`（`effective_start_lower = start_lower - 14h`、`effective_end_lower = end_lower - 14h`），有效上界端点偏移 `+14h`（`effective_start_upper = start_upper + 14h`、`effective_end_upper = end_upper + 14h`），同时保留 `source_text` 与 `timezone_mode = FLOATING_UNKNOWN`。

### 6.2 符号化 `evaluate_temporal_overlap(A, B)` 契约（`COG-20261209-01`）

**DECIDED：** 时间重叠评估 MUST 在 `A` 与 `B` 的有效（含时区不确定性边界）四端点表示上进行符号求值，并从 `{DEFINITELY_OVERLAPPING, DEFINITELY_DISJOINT, POSSIBLY_OVERLAPPING, INVALID_INPUT}` 返回确定性结果：

1. **非法输入：** 若 `A` 或 `B` 违反上述端点顺序或退化边界规则，`evaluate_temporal_overlap(A, B)` MUST 返回 `INVALID_INPUT`。
2. **`DEFINITELY_DISJOINT`：** 当且仅当 `A` 与 `B` 的最大可能范围 `[start_lower, end_upper]` 不可能相交时返回：
   - `A.end_upper` 与 `B.start_lower` 均已知且（`A.end_upper < B.start_lower` 或（`A.end_upper == B.start_lower` 且非（`A.end_inclusive` 且 `B.start_inclusive`））），或
   - `B.end_upper` 与 `A.start_lower` 均已知且（`B.end_upper < A.start_lower` 或（`B.end_upper == A.start_lower` 且非（`B.end_inclusive` 且 `A.start_inclusive`）））。
   - 特别地，相邻半开区间 `[t1, t2)` 与 `[t2, t3)` 在共享边界 `t2` 处 `A.end_inclusive == false`，因此确定性求值为 `DEFINITELY_DISJOINT`；而闭区间 `[t1, t2]` 与 `[t2, t3]` 两端均闭合，在 `t2` 相交，求值为 `DEFINITELY_OVERLAPPING`。
3. **`DEFINITELY_OVERLAPPING`：** 当且仅当 `A` 与 `B` 的每一种合法实现 MUST 共享至少一个时刻时返回——即 `A` 与 `B` 各自存在非空保证核心 `[start_upper, end_lower]`（`start_upper`、`end_lower` 均已知）且两者的保证核心相交：
   - （`A.start_upper < B.end_lower` 或（`A.start_upper == B.end_lower` 且 `A.start_inclusive` 且 `B.end_inclusive`）），且
   - （`B.start_upper < A.end_lower` 或（`B.start_upper == A.end_lower` 且 `B.start_inclusive` 且 `A.end_inclusive`））。
4. **`POSSIBLY_OVERLAPPING`：** 对所有其余合法输入返回，包括含未知（`null`）端点且既无法证明不相交也无法证明保证核心相交的输入，以及不确定性包络或 `±14h` `FLOATING_UNKNOWN` 包络重叠但保证核心未相交的输入。未知边界 MUST NOT 被坍缩为 `DEFINITELY_OVERLAPPING` 或 `DEFINITELY_DISJOINT`。

## 7. 冲突与时间共存

如果 Subject、Predicate、Scope、Environment、Modality 或 Valid Time 不同，看似矛盾的 Claim 可能同时成立。冲突检测比较 Canonical Subject、Predicate/Polarity、Object Value、Scope/Environment、基于符号化 `evaluate_temporal_overlap` 的 Valid Time 重叠、Epistemic Status/Evidence 和 Modality。

只有在语义不兼容、Scope 兼容且时间窗口非不相交（`DEFINITELY_OVERLAPPING` 或 `POSSIBLY_OVERLAPPING`，并保留重叠分类）的 Claim 才是冲突候选。相同 Agent 在两个不同 Environment Scope 中的状态默认不构成冲突。

## 8. 输入、输出与工作流

输入：来源 Event/Evidence、Candidate Claim、时间表达式、Scope、方法/Actor 元数据。输出：规范化 `TimeValue` 记录、认知限定、`EvidenceAssessment` 与 `ConfidenceRecord` 载荷、校验问题和明确的不确定性。

工作流：
1. 保留来源时间表达和归属。
2. 只规范化 Evidence 能支持的内容；对 `FLOATING_UNKNOWN` 应用 `±14h` 不确定性边界而非强制转 UTC。
3. 在持久化接受成功提交时赋值 Recorded At。
4. 在保留来源链和不确定性的前提下推导 Event Time。
5. 只有声明本身支持时才赋值 Valid Time。
6. 根据 Evidence/处理过程分配 Epistemic Status，而不是根据相似度。
7. 通过 `evaluate_temporal_overlap` 区分时间共存与真实冲突。
8. 输出带限定的 Claim、`EvidenceAssessment`（无 `role`、带 GRADE `strength_tier`）、`ConfidenceRecord`（非 `CALIBRATED` 时 `calibrated_probability` 为 `null`）和 Provenance。

## 9. 状态、并发与恢复

Epistemic 变更采用追加修订/事件。并发的验证、撤回、恢复和争议操作必须携带期望 Claim/Version；过期操作应拒绝。来源时间派生及追加式撤回/恢复历史的 Replay 必须确定性。模型辅助推断必须保留模型/方法版本和输入 Digest。

时间解析失败时，保留来源文本并将规范化时间标记为 Unknown。Evidence 不可用时不得伪造验证。无法评估 Confidence 不应阻止保存 Reported Claim，但前提是 `calibration_status` 非 `CALIBRATED` 且 `calibrated_probability` 为 `null`。

## 10. 安全与性能

时间元数据可能暴露作息和位置模式；必须应用 Scope 和 Permission 规则。时间索引在返回前必须进行 Scope 过滤。

**TO_VALIDATE：** 分别测量时间查询延迟、冲突检测成本、近似/相对/带时区表达的规范化错误率、误判冲突率和漏判冲突率。

## 11. 验收测试与可证伪 CI 门禁

核心行为预期：
- 仅通过接收流程，Reported Intent 永远不会变成 Outcome。
- Verified 必须具备方法和 Evidence。
- Disputed 必须保留不兼容立场。
- Retraction 必须保留历史声明及授权/原因。
- Event Time 与 Recorded At 可以不同，且都可查询。
- Valid Time 变化必须保留历史。
- 未知时间不代表无限期有效。
- 不同 Environment Scope 默认不构成冲突。
- 更新 Relevance 不得改变 Epistemic Status。
- 缺少方法/量表的 Confidence 必须拒绝或标记为未校准且 `calibrated_probability = null`。

### 可证伪 CI 门禁（`COG-20261209-01`）

以下三项门禁在刻意构造的反例上均 MUST 失败，在合规契约上均通过：

- **GATE-EPI-01 — Schema 与字段归属：** schema/契约测试拒绝 `EvidenceAssessment.role`，拒绝非 GRADE `strength_tier` 取值（`HIGH | MODERATE | LOW | INSUFFICIENT` 之外的任意值），并强制 `EvidenceLink.role` 作为唯一的证据关系角色字段。
- **GATE-EPI-02 — 时间代数：** 确定性边界/性质测试覆盖全部四个 `TimeValue` 端点（`start_lower`、`start_upper`、`end_lower`、`end_upper`）、`±14h` `FLOATING_UNKNOWN` 时区不确定性（拒绝静默转 UTC 或单点化）、开/闭边界相等、未知边界、端点倒置（`INVALID_INPUT`）以及符号化 `evaluate_temporal_overlap` 结果（`DEFINITELY_OVERLAPPING`、`DEFINITELY_DISJOINT`、`POSSIBLY_OVERLAPPING`、`INVALID_INPUT`）。
- **GATE-EPI-03 — 追加式事件语义：** 重放测试证明原始撤回不可变、`ReinstatementLink` 强制 `SUPERSEDES_RETRACTION` 关系、权威单调性（`reinstatement_authority >= retraction_authority`）、不自动复活 `FactOutcome::Revoked`（`OWNER-DECISION-FACT-RETRACTION-001`）、无 `[t2, t3)` 时间泄漏，以及在 `calibration_status != CALIBRATED` 时 `calibrated_probability = null`（仅在 `CALIBRATED` 时为 `[0, 1]` 内有限实数）。

## 12. 开放决策与接口

- **已收敛（`COG-20261209-01`，待审批及独立运行时验证）：** `TimeValue` 四端点与 `±14h` `FLOATING_UNKNOWN` 契约、符号化 `evaluate_temporal_overlap`、不可逆 `Retracted` + 追加式 `ReinstatementLink`（`SUPERSEDES_RETRACTION`）、`EvidenceAssessment` 字段归属与 GRADE `strength_tier`，以及四轴 `ConfidenceRecord` 校准契约。
- **CANDIDATE：** 双时态查询契约：在 T 时有效，并且在 T2 时已知。
- **TO_VALIDATE：** Confidence 校准算法、多评估聚合公式、Evidence Strength 评估规则、来源 Trust 维护，以及 `crates/**` 中的独立运行时实现与一致性验证。
- Compiler 提供 Modality、来源类型、派生方法和时间来源链。
- Lifecycle Manager 保留不可变 Claim 历史。
- Runtime 将 Relevance 视为任务相关属性，而不是 Canonical Truth。
