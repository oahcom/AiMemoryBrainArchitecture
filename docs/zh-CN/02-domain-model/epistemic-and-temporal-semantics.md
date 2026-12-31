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
- 源规范：[规范性原文](../../../02-domain-model/epistemic-and-temporal-semantics.md)（双语源版本权威源；在 Owner 审批前 GOV-DOC-002 canonical_status 保持 Non-Canonical）
- 源版本： 8405ef138d6b766d0d05c167b5eca3ffc789cf51
- 对应英文：[Epistemic and Temporal Semantics](../../en/02-domain-model/epistemic-and-temporal-semantics.md)
- 状态：核心概念区分为 DECIDED；`COG-20261209-01`（Issue `#3197`，待审批及独立运行时验证）
- Owner：Memory Domain Model（MB-01；Owner B）
- 关联不变量与权威记录：`I-01`、`I-05`、`I-14`、`I-15`、`I-23`、`I-24`；`OWNER-DECISION-FACT-RETRACTION-001`

## 1. 目的与边界

Brain 保留各类断言而不过度夸大确定性，并严格区分事件发生时间与记录时间。本规范定义规范性领域字段、状态转换约束与可证伪契约门禁（保留 Owner B 下的 `EvidenceLink` / `Claim` / `Fact` 边界）；不定义校准、验证或排序算法，不授权在 `crates/**` 中实现代码，且在独立验证前不主张运行时一致性。

## 2. Epistemic Status（认知状态）

**DECIDED：** Epistemic Status 回答“该命题的依据与认知地位是什么？”，独立于 Memory 生命周期。

| 状态 | 含义 | 最低依据 |
|---|---|---|
| Observed | 对状态或事件的直接观察 | Observer/Sensor/Adapter 身份、Scope、观察时间或明确未知 |
| Reported | 来源作出的命题声明，Brain 尚未独立验证 | 可识别报告来源及来源 Evidence |
| Inferred | 通过声明过程从前提推导得出 | 父级 Claim/Evidence、方法引用、派生时间 |
| Verified | 通过声明验证程序或权威 Attestation | 验证方法、验证者/来源、Evidence、验证时间 |
| Disputed | 存在未解决的实质不兼容 Claim 或 Evidence 立场 | Conflict 记录或不兼容立场引用 |
| Retracted | 经授权来源/流程撤回或判定无效的先前声明 | 原因、Actor/Authority、时间、保留的原始声明 |

这不是线性置信度阶梯：Observed 可转为 Disputed，Reported 可转为 Verified，Inferred 可被 Retracted，Verified 亦不代表永恒为真。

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

**DECIDED：** 状态转换采用追加式修订/事件记录。`Retracted` 在被撤回的 `ClaimRevision` 及其撤回事件上是终态且不可逆的：

1. **追加式不可变性：** `Retracted` 状态转换及其底层 `ClaimRevision` MUST NOT 就地修改、覆写或删除。
2. **显式 `ReinstatementLink`：** 恢复 MUST 仅通过追加指向不可变撤回记录的 `ReinstatementLink` 表示（自 `t3` 起续立命题效力时关联新的后继 `Claim` / `ClaimRevision`），绝不修改或删除原始撤回记录。
3. **强制关系类型：** 每条 `ReinstatementLink` MUST 携带已在 `02-domain-model/relationships-and-provenance.md` §2.1 登记的核心内核 SemVer 关系 `aimba.core.rel/supersedes_retraction`（`semver: 1.0.0`，不可变身份四元组 `("aimba.core.rel", "aimba.core.rel", "aimba.core.rel/supersedes_retraction", "1.0.0")`）。简短符号标签 `SUPERSEDES_RETRACTION` 仅为非权威简写；写入路径中裸用无版本 `SUPERSEDES_RETRACTION` MUST 依 `GATE-DOM-02` 执行 fail-closed 拒绝。
4. **权威单调性：** 签发恢复的 Actor 或治理决策权威级别在治理授权等级序下 MUST `>=` 原始撤回权威级别；更低、未知或不可比较权威级别的恢复尝试 MUST 执行 fail-closed 拒绝。
5. **禁止自动复活 `FactOutcome::Revoked`：** 依据 `OWNER-DECISION-FACT-RETRACTION-001`，追加 `ReinstatementLink` MUST NOT 自动复活任何后继 `FactRevision` 为 `FactOutcome::Revoked` 的 `Fact`；重新确立 Fact 需要独立授权的 `Resolution` 与 `Attestation`。
6. **禁止 `[t2, t3)` 时间泄漏：** 若在 `t2` 撤回并在 `t3`（`t3 >= t2`）恢复，`[t2, t3)` MUST NOT 被视为有效或追溯恢复；`[t2, t3)` 内的双时态与 as-of 查询 MUST 观察到已撤回状态。
7. **确定性重放：** 完整事件与 Provenance 历史 MUST 被保留，使事件流重放确定性复现撤回、无效 `[t2, t3)` 窗口与 `t3` 之后的恢复状态。

## 3. Intent、Plan、Prediction 与 Outcome

**DECIDED：** 面向未来或带模态限定的陈述（`intent`、`plan`、`goal`、`prediction`、`pending action`、`hypothetical`，含 `planned`、`pending`、`predicted`、`attempted` 状态）在缺少结果 Evidence 时 MUST NOT 提升为已完成的 `outcome` / `observed` Event 或 `Verified` Claim（例如 Agent 声明的意图仅支持 `Reported` 计划，而非已完成 Event）。

## 4. Confidence、Relevance、Trust、Evidence Strength

| 维度 | 回答的问题 | 语义 |
|---|---|---|
| Confidence | 声明方法估计该 Claim 得到多大支持？ | Claim 级别，受方法与校准限定 |
| Relevance | 该资产当前对某任务有多大用处？ | 依赖 Query/Context 的 Runtime 估计 |
| Trust | 某来源/Actor/通道在声明领域内有多可靠？ | Governance/来源评估 |
| Evidence Strength | 某条 Evidence 对 Claim 的支持/反驳有多直接？ | 针对特定 Claim-Evidence 链接的评估 |

规则：Confidence 不等于真理且需要方法、量表与校准上下文；Relevance MUST NOT 改变认知状态；来源 Trust 不自动转移至 Claim；Evidence Strength 仅作用于链接而非 Evidence 全局；同一来源的重复副本不构成独立佐证；缺失或未校准的 Confidence MUST 保持 `null`/unknown，且 MUST NOT 编造或视作已校准概率。

### 4.1 `EvidenceAssessment` 与 GRADE `strength_tier` 契约（`COG-20261209-01`）

**DECIDED：**
- **关系角色的唯一归属：** `EvidenceLink.role` 是证据关系角色（`supporting`、`contradicting`、`contextual` 等）的唯一权威字段。`EvidenceAssessment` MUST NOT 定义或携带 `role`；携带 `EvidenceAssessment.role` 的载荷 MUST 执行 fail-closed 拒绝。
- **规范字段：** `evidence_link_ref`、`claim_ref`、`evidence_ref`、`strength_tier`、`method_ref`、`assessed_at`。
- **封闭四级 GRADE 枚举：** `strength_tier` MUST 为 `HIGH | MODERATE | LOW | INSUFFICIENT`；任何第五等级、别名或自由文本标签均 MUST NOT 被接受。

### 4.2 四轴 `ConfidenceRecord` 与概率校准契约（`COG-20261209-01`）

**DECIDED：**
- **四个正交维度：** 证据强度（`EvidenceAssessment.strength_tier`）、认知置信度（`ConfidenceRecord.raw_score`）、时间确定性（`TimeValue.certainty`）与校准状态（`ConfidenceRecord.calibration_status`）MUST 保持独立，且 MUST NOT 合并为单一综合分数。
- **规范字段：** `raw_score`、`scale`、`method_ref`、`calibration_population`、`calibration_status`（`CALIBRATED | UNCALIBRATED | STALE | UNKNOWN`）、`calibrated_probability`（`float | null`）、`assessed_at`。
- **校准不变量（fail-closed）：** 只要 `calibration_status != CALIBRATED`，`calibrated_probability` MUST 为 `null`。非空 `calibrated_probability` MUST 仅在 `calibration_status == CALIBRATED` 时允许，MUST 为有限实数（非 `NaN`/`±Infinity`），且 MUST 位于 `[0, 1]` 内；任何违约或未知 `calibration_status` 均 MUST 执行 fail-closed 拒绝。

### 4.3 Evidence `attestation` 类型与规范 `Fact` 语义边界（Owner 裁决 D-2，`#1160`）

**DECIDED（Owner 裁决 D-2，Issue `#1160`）：**
- **`evidence_kind=attestation` 的外部来源域：** `evidence_kind=attestation` 表示在 Brain 治理边界之外由外部签发或捕获的证明制品（如证书、签名声明、传感器捕获或签名日志），其真值不由 Brain 计算。其来源域 MUST 为外部，并 MUST 携带 `issuer` 身份与 `artifact_digest`（与 `02-domain-model/core-entities.md` §8 中的 `CanonicalSourceIdentity` 保持一致）。
- **按派生关系严格区分：** `Evidence` 是被提交的外部输入（外部证明或捕获材料）；`Fact` / `FactRevision` 是 Brain 经由授权 `Resolution` 派生出的独立受治理结论（Brain 内部 Attestation）。外部 attestation 是**关于某事的证据**，而 `Fact` 是**针对某事的结论**。同一外部制品同时承担两种角色时，MUST 保持两条独立记录（`Evidence` 与 `Fact`/`FactRevision`）。
- **严禁将 `Fact` / `FactRevision` 作为 `Evidence` 引用（硬拒绝）：** 任何 `Claim`、`Relation` 或其他 `FactRevision` 均 MUST NOT 将 `Fact` 或 `FactRevision` 作为 `Evidence` 引用（无论是作为 `Evidence.source_ref` 还是通过 `EvidenceLink`）。任何此类尝试均 MUST 以 fail-closed 硬拒绝（而非仅作不建议），因为 `Fact` 派生自 `Evidence`，引用 `Fact` 作为 `Evidence` 会形成自证循环（`fact_revision_citing_fact_as_evidence_rejected`）。若某外部证明制品已被捕获为 `Evidence` 并支撑某 `Fact`，下游引用 MUST 通过 `EvidenceLink` 指向该 `EvidenceRef`，绝不指向该 `Fact` 或 `FactRevision`。
- **单一 `EvidenceRef` 去重：** 在同一已声明的 `normalization_profile_version` 下，同一外部证明制品被捕获为 `Evidence` 时，MUST 按完整三元组 `CanonicalSourceIdentity = ("external-attestation:" + canonical_issuer_id, canonical_artifact_digest, normalization_profile_version)`（由输入 `(issuer, artifact_digest)` 依 `02-domain-model/core-entities.md` §8 经 `CanonicalSourceIdentity` 规范化得出，其中 `PrincipalRef` 签发方校验归属 Owner I 权威 `09-security-governance/principal-actor-and-authorization-contract.md` 且具体准入期源注册表映射属于跨 Owner 接口）去重并解析为唯一规范 `EvidenceRef`（`duplicate_external_attestation_yields_one_evidence_ref`）。跨不同 `normalization_profile_version` 时严禁隐式合并，仅当在已登记的源注册表/规范化 profile 接口（`02-domain-model/core-entities.md` §8）下存在显式、不可变且可审计的跨版本映射声明时，方可归并至同一规范 `EvidenceRef`。基于该外部证明构建 `Fact` 时，`FactRevision` 通过 `EvidenceLinkRef` 引用同一个 `EvidenceRef`，Brain 与下游消费者均不得重复捕获为冗余 `EvidenceRef`。
- **跨 Owner 授权与来源级 Forget/撤回接口（`PROPOSED / PENDING D/I RATIFICATION`）：** 与 `02-domain-model/core-entities.md`（「跨 Owner 权威边界（Owner B / Owner D / Owner I）」）一致，Owner B 在本节的 `DECIDED` 范围严格限于领域层的 `Evidence` 与 `Fact` 分离、无环引用及单 `EvidenceRef` 去重。拟议的跨 Owner 执行与决策接口——即主体级访问授权（Owner I 权威，`09-security-governance/scope-and-revocation-policy.md`）在读取/查询时按请求主体与范围判定而不修改全局 `Evidence.availability_state` 或使其他已授权主体的 `Fact` 失效，而来源级 `Forget`（Owner D 执行权威，`03-memory-brain/**`）、外部 attestation 撤回或 Owner I 撤销契约下显式受治理的全局撤销则更新单一共享 `Evidence.availability_state` 并按 `EvidenceLink` 支撑资格丧失规则（`02-domain-model/core-entities.md` §8 与 `02-domain-model/relationships-and-provenance.md` §12.3.1）传播至引用 `Fact` 且不混淆 `Evidence`/`Fact` 身份或以历史谱系授权披露已遗忘内容——仍归类为 **`PROPOSED / PENDING D/I RATIFICATION`**，在显式记录 D/I 双边批准前不单方面确立、冻结或取代 Owner D 或 Owner I 规范契约。

## 5. 时间模型

最少包含三个不可互替的时间轴：**Event Time**（事件实际发生时间；可未知/近似，推断时带方法与不确定性）、**Recorded At**（Brain 持久化接受时的不可变时间戳，重放时保留原值）与 **Valid Time**（命题成立区间；默认左闭右开 `[from, to)`，未知端点绝不代表“始终有效”，时间点断言 MUST NOT 编造持续时间）。

**CANDIDATE：** 保留规范版本提交时间作为第四个事务时间轴，用于回答“Brain 在时间 T 认为事实是什么？”。

## 6. 双时态历史与不确定时间

**DECIDED：** 分别保留有效时间历史与记录时间历史；新报告 MUST NOT 抹去旧 Claim 的历史有效性。

### 6.1 规范化 `TimeValue` 表示（`COG-20261209-01`）

**DECIDED：** 不确定或模糊时间表达 MUST 保留 `source_text` 且不得制造虚假精度。规范化 `TimeValue` MUST 携带：

| 字段 | 类型 / 取值 | 语义 |
|---|---|---|
| `start_lower` | `timestamp \| null` | 最早可能开始时刻（`null` = 未知 / `-∞`） |
| `start_upper` | `timestamp \| null` | 最晚可能开始时刻（`null` = 未知） |
| `end_lower` | `timestamp \| null` | 最早可能结束时刻（`null` = 未知） |
| `end_upper` | `timestamp \| null` | 最晚可能结束时刻（`null` = 未知 / `+∞`） |
| `start_inclusive` | `bool`（默认 `true`） | 起始边界为闭（`[`）或开（`(`） |
| `end_inclusive` | `bool`（默认 `false`） | 结束边界为闭（`]`）或开（`)`） |
| `precision` | `enum`（`INSTANT \| SECOND \| MINUTE \| HOUR \| DAY \| MONTH \| SEASON \| YEAR \| UNKNOWN`） | 声明粒度，不得编造更细精度 |
| `timezone_mode` | `enum`（`EXPLICIT_OFFSET \| IANA_TZ \| FLOATING_UNKNOWN`） | 时区限定模式 |
| `timezone` | `string \| null` | 显式偏移量或 IANA 时区；当且仅当 `FLOATING_UNKNOWN` 时为 `null` |
| `certainty` | `enum`（`EXACT \| APPROXIMATE \| INFERRED \| UNKNOWN`） | 时间确定性轴（独立于认知置信度） |
| `source_text` | `string` | 来源时间原话 |

**校验规则（fail-closed）：**
1. 凡成对端点均已知时，`TimeValue` MUST 满足 `start_lower <= start_upper`、`end_lower <= end_upper`、`start_lower <= end_lower`、`start_upper <= end_upper` 且 `start_lower <= end_upper`。
2. 当 `start_lower == end_upper`（两者均已知）时，仅当 `start_inclusive == true` 且 `end_inclusive == true` 作为时间点断言才有效；`[t, t)` 等退化开/半开区间 MUST 被拒绝。
3. 当 `timezone_mode == FLOATING_UNKNOWN` 时 `timezone` MUST 为 `null`，当 `timezone_mode == EXPLICIT_OFFSET` 时 MUST 为合法的非空 UTC 偏移量（如 `Z` 或 `±HH:MM`），当 `timezone_mode == IANA_TZ` 时 MUST 为合法的非空 IANA 时区标识（如 `Asia/Tokyo`）；任何跨模式不匹配均 MUST 校验失败并返回 `INVALID_INPUT`。
4. 任何端点倒置、退化边界或时区不一致均 MUST 确定性校验失败，且 MUST NOT 静默交换或强制修正。

**`FLOATING_UNKNOWN` 有界时区不确定性：**
- 当 `timezone_mode == FLOATING_UNKNOWN` 时，规范化 MUST NOT 强制转为 UTC 或单一时刻。
- 投影至 UTC 比较轴时，规范化 MUST 将不确定性限定为 `±14h`：`effective_start_lower = start_lower - 14h`、`effective_end_lower = end_lower - 14h`、`effective_start_upper = start_upper + 14h`、`effective_end_upper = end_upper + 14h`，同时保留 `source_text` 与 `timezone_mode = FLOATING_UNKNOWN`。

### 6.2 符号化 `evaluate_temporal_overlap(A, B)` 契约（`COG-20261209-01`）

**DECIDED：** 重叠评估 MUST 在 `A` 与 `B` 的有效（含时区边界）四端点值上符号求值，并确定性返回 `{DEFINITELY_OVERLAPPING, DEFINITELY_DISJOINT, POSSIBLY_OVERLAPPING, INVALID_INPUT}`：

1. **`INVALID_INPUT`：** 若 `A` 或 `B` 违反 §6.1 任一端点、边界或时区规则，以 fail-closed 返回。
2. **`DEFINITELY_DISJOINT`：** 当且仅当最大可能范围 `[start_lower, end_upper]` 不可能相交时返回：
   - `A.end_upper` 与 `B.start_lower` 均已知且（`A.end_upper < B.start_lower` 或（`A.end_upper == B.start_lower` 且非（`A.end_inclusive` 且 `B.start_inclusive`））），或
   - `B.end_upper` 与 `A.start_lower` 均已知且（`B.end_upper < A.start_lower` 或（`B.end_upper == A.start_lower` 且非（`B.end_inclusive` 且 `A.start_inclusive`）））。
   - 相邻半开区间 `[t1, t2)` 与 `[t2, t3)` 求值为 `DEFINITELY_DISJOINT`；闭区间 `[t1, t2]` 与 `[t2, t3]` 求值为 `DEFINITELY_OVERLAPPING`。
3. **`DEFINITELY_OVERLAPPING`：** 当且仅当 `A` 与 `B` 各自具有已知且非空的保证核心 `[start_upper, end_lower]`（即 `start_upper < end_lower` 或（`start_upper == end_lower` 且 `start_inclusive` 且 `end_inclusive`））且保证核心相交时返回：
   - （`A.start_upper < B.end_lower` 或（`A.start_upper == B.end_lower` 且 `A.start_inclusive` 且 `B.end_inclusive`）），且
   - （`B.start_upper < A.end_lower` 或（`B.start_upper == A.end_lower` 且 `B.start_inclusive` 且 `A.end_inclusive`））。
4. **`POSSIBLY_OVERLAPPING`：** 对所有其余合法输入返回（包括未知 `null` 端点或 `±14h` 包络重叠但保证核心未相交的情形）。未知边界 MUST NOT 坍缩为 `DEFINITELY_OVERLAPPING` 或 `DEFINITELY_DISJOINT`。

## 7. 冲突与时间共存

仅当语义不兼容、Scope/Environment 兼容且 Valid Time 非不相交（`DEFINITELY_OVERLAPPING` 或 `POSSIBLY_OVERLAPPING`，并保留该分类）时才构成冲突候选。同一 Agent 在不同 Environment Scope 中默认不构成冲突。

## 8. 输入、输出与工作流

输入：来源 Event/Evidence、候选 Claim、时间表达式、Scope 与方法/Actor 元数据。输出：规范化 `TimeValue`（§6.1）、认知限定（§2）、`EvidenceAssessment`（§4.1）、`ConfidenceRecord`（§4.2）、校验错误及显式不确定性。

工作流：（1）保留原始时间表达与归属；（2）按 §6.1 规范化时间并在持久化接受时赋值不可变 `Recorded At`；（3）严格依据证据/过程而非相似度分配认知状态；（4）通过 `evaluate_temporal_overlap`（§6.2）区分时间冲突与共存；（5）输出经校验的 `Claim`、`EvidenceAssessment`、`ConfidenceRecord` 与 Provenance。

## 9. 状态、并发与恢复

认知变更采用携带期望 Claim/Version 与调用方唯一 `operation_id`（幂等键）的追加式修订/事件；过期并发操作 MUST 被拒绝，除非该 `operation_id` 匹配已持久化事件。携带相同 `operation_id` 与一致规范载荷的重复重试 MUST 返回原始持久化事件/结果且不重复追加记录，而以冲突载荷复用同一 `operation_id` MUST 执行 fail-closed 拒绝。历史时间戳迁移将精确时间戳映射为带显式时区/偏移的 `[t, t]`（缺失时区时映射为 `FLOATING_UNKNOWN` `±14h`），无法解析的值保留为未知（`source_text`）。来源时间派生与撤回/恢复历史的重放具有确定性；模型辅助推断保留模型/方法版本与输入摘要。时间解析失败时保留 `source_text` 并标记未知；缺少 Evidence 时 MUST NOT 伪造验证；当 `calibration_status != CALIBRATED` 且 `calibrated_probability == null` 时，缺失置信度不阻塞保存 `Reported` Claim。

## 10. 安全与性能

时间元数据可能暴露作息与位置；须执行 Scope 与权限规则，且时间索引返回前 MUST 完成 Scope 过滤。**TO_VALIDATE：** 时间查询延迟、冲突检测成本、规范化错误率及误判/漏判冲突率。

## 11. 验收测试与可证伪 CI 门禁

以下四项门禁在刻意构造的反例上均 MUST 失败，在合规输入上均通过：

- **GATE-EPI-01 — Schema 与字段归属：** 拒绝 `EvidenceAssessment.role`，拒绝 `HIGH | MODERATE | LOW | INSUFFICIENT` 之外的非 GRADE `strength_tier`，并强制 `EvidenceLink.role` 为唯一证据角色字段。
- **GATE-EPI-02 — 时间代数：** 确定性性质/边界测试覆盖四端点 `TimeValue` 顺序、退化 `[t, t)` 拒绝、时区模式一致性、`±14h` `FLOATING_UNKNOWN` 边界（拒绝 UTC/单点强制转换）、未知边界及 `evaluate_temporal_overlap` 全部四种结果。
- **GATE-EPI-03 — 追加式事件与校准语义：** 重放测试证明撤回不可变、幂等重试去重（及冲突载荷 `operation_id` 的 fail-closed 拒绝）、`ReinstatementLink` 强制携带已登记核心内核关系 `aimba.core.rel/supersedes_retraction`（`1.0.0`，符号标签 `SUPERSEDES_RETRACTION`，裸用无版本标识符写入依 `GATE-DOM-02` fail-closed 拒绝）、权威单调性（`>=`）、不自动复活 `FactOutcome::Revoked`（`OWNER-DECISION-FACT-RETRACTION-001`）、无 `[t2, t3)` 时间泄漏，以及 `calibration_status != CALIBRATED` 时 `calibrated_probability == null`（仅在 `CALIBRATED` 时为 `[0, 1]` 内有限实数）。
- **GATE-EPI-04 — Evidence `attestation` 与规范 `Fact` 边界（Owner 裁决 D-2，`#1160`）：** fail-closed 拒绝测试证明 `fact_revision_citing_fact_as_evidence_rejected`（将任何 `Fact`/`FactRevision` 作为 `Evidence` 引用时直接硬拒绝，杜绝自证循环）与 `duplicate_external_attestation_yields_one_evidence_ref`（捕获同一外部证明制品——含已声明的已登记 `normalization_profile_version` 所允许的签发方别名或确定性摘要别名（如已识别 `<hash_alg>` 的大小写十六进制折叠），在该 `normalization_profile_version` 下规范化并归并至同一完整三元组 `CanonicalSourceIdentity = ("external-attestation:" + canonical_issuer_id, canonical_artifact_digest, normalization_profile_version)`，或仅经由在 `02-domain-model/core-entities.md` §8 已登记源注册表/规范化 profile 接口下声明的显式、不可变且可审计的跨版本映射跨版本归并——时仅产生唯一共享 `EvidenceRef`，供 `FactRevision` 通过 `EvidenceLinkRef` 引用；而任何无法解析的 `issuer`、未验证/未映射的 `PrincipalRef`、未登记/未识别的摘要算法、缺失算法前缀或不可验证的非规范摘要编码 MUST 保持为 `UNKNOWN`（fail-closed），且 MUST NOT 并入任何 `CanonicalSourceIdentity`）。

## 12. 开放决策与接口

- **CANDIDATE：** 双时态查询契约（在 `T` 有效，在 `T2` 已知）。
- **TO_VALIDATE：** 置信度校准算法、多评估聚合公式、证据强度评分细则、来源信任维护，以及 `crates/**` 中的独立运行时实现与一致性验证。
- **接口：** Compiler 提供 Modality、来源类型、派生方法与时间来源链；Lifecycle Manager 保留不可变 Claim 历史；Runtime 将 Relevance 视为任务相关属性，而非规范真理。
