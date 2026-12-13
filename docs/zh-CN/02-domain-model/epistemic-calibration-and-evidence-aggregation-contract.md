---
document_metadata:
  authority:
    canonical_conflict_status: None
    canonical_status: Non-Canonical
    normative_status: Informative
  bilingual_counterpart:
    source: 02-domain-model/epistemic-calibration-and-evidence-aggregation-contract.md
  domain: domain-model
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      last_verified_date: null
      verification_status: Unverified
    modification_status: Modified
    usage_status: Active
  role: design-specification
  steward: Architecture Governance（信息性伴生文件；Owner B 主责；Owner A–I 之外不存在第十 Owner）
---
# 认知校准、血缘去重证据聚合与信源信任契约
- 文档 ID：DOMAIN-EPISTEMIC-CAL-001 ; 版本：1.0
- 源规范：[规范性原文](../../../02-domain-model/epistemic-calibration-and-evidence-aggregation-contract.md)
- 源版本：1043104e86d6523a238fc153203c061ddcd8c0db
- 对应英文：[Epistemic Calibration, Ancestry-Deduplicated Evidence Aggregation, and Source Trust Contract](../../en/02-domain-model/epistemic-calibration-and-evidence-aggregation-contract.md) ; 状态：Draft（`#3390` / CM14-02 纯架构契约；待 Owner 评审） ; Owner：Owner B（主责：领域模型）；Owner E（编译期校准与抽取）；Owner D（规范溯源与冲突持久化）；Owner F（只读检索与排序消费方） ; 关联不变量：`I-05`、`I-06`、`I-14`、`I-23`、`I-24`（严格保持 24 条规范不变量 `I-01`–`I-24`；不新增任何不变量） ; 伴生规范：`02-domain-model/epistemic-and-temporal-semantics.md`
## 1. 目的、范围与权责边界
本规范定义 Issue `#3390` 所要求的 Phase-2 领域模型契约，涵盖认知置信度校准与漂移门控、血缘去重的主观逻辑证据聚合、确定性 GRADE 四步矩阵以及域隔离的信源信任折扣。 1. **职责划分**：Owner B 治理认知状态机与聚合代数；Owner E 治理编译期校准画像与抽取输出；Owner D 治理规范溯源与 `ACTIVE_CONFLICT` 持久化；Owner F 仅作为只读检索与排序消费方，绝对不得 (MUST NOT) 覆写规范真值或压制冲突证据。Owner A–I 之外不存在第十 Owner。 2. **不变量守恒**：所有契约均严格运行于 `I-01`–`I-24` 之内（`I-05`、`I-06`、`I-14`、`I-23`、`I-24`），不新增任何不变量。 3. **零碰撞伴生范围**：本次变更不修改 `02-domain-model/epistemic-and-temporal-semantics.md`；延迟的原位交叉链接记录于第 7 节。
## 2. `CalibrationProfile` 与运行时漂移门控
抽取器输出的原始置信度分数在用于驱动自动认知晋升前必须 (MUST) 经过校准（`I-06`）。 **2.1 准入基线:** `CalibrationProfile` 在激活前必须 (MUST) 在留出校准集上同时满足以下四项准入阈值：
| 指标 | 阈值 | 依据 |
| :--- | :--- | :--- |
| 校准样本量（$N_{\text{cal}}$） | $N_{\text{cal}} \ge 200$ | 保证分箱估计的统计稳定性 |
| 期望校准误差（$\text{ECE}$） | $\text{ECE} \le 0.05$ | 约束平均置信度-准确率偏差 |
| 最大校准误差（$\text{MCE}$） | $\text{MCE} \le 0.12$ | 约束最坏分箱失准度 |
| Brier 技能分数（$\text{BSS}$） | $\text{BSS} > 0$ | 确认校准优于气候学基线 |
任何未通过准入基线的画像都绝对不得 (MUST NOT) 被激活用于自动晋升。 **2.2 漂移状态机（`CALIBRATED -> STALE`）:** 1. **漂移触发器**：当出现种群稳定性指数 $\text{PSI} \ge 0.25$、自适应保形推断（ACI）经验覆盖率偏差超出配置容差、或 ADWIN 变点触发中的任一条件时，`CALIBRATED` 画像必须 (MUST) 转换至 `STALE`。 2. **晋升门控（`I-06`）**：当 `CalibrationProfile` 处于 `STALE` 状态时，自动认知晋升必须 (MUST) 被阻断。恢复需要签发并准入新的已校准画像版本。
## 3. 血缘去重证据聚合
同一源头的重复转述或辛迪加分发副本绝对不得 (MUST NOT) 虚增认知信念。 **3.1 血缘聚类与双融合算子:** 1. **血缘聚类（`I-05`）**：输入证据观点必须 (MUST) 按其 `I-05` 血缘原始祖先簇（`ancestry_root_id`）分组。 2. **簇内平均融合（$\underline{\oplus}$）**：共享同一 `ancestry_root_id` 的多条观点必须 (MUST) 使用主观逻辑平均融合（$\underline{\oplus}$）合并，以防止相关副本虚增信念质量。 3. **簇间累积融合（$\oplus$）**：来自独立祖先根的各簇输出观点必须 (MUST) 使用主观逻辑累积融合（$\oplus$）合并。 **3.2 冲突持久化（`ACTIVE_CONFLICT`）:** 1. **冲突阈值**：当聚合证据产生 `conflict_index >= 0.25` 时，领域模型必须 (MUST) 通过 Owner D 持久化 `ACTIVE_CONFLICT` 记录，并同时保留冲突双方证据簇的引用（`I-14`）。 2. **只读消费约束**：Owner F 检索与排序层可 (MAY) 对展示结果进行排序或标注，但绝对不得 (MUST NOT) 修改规范 `ACTIVE_CONFLICT` 状态或丢弃任一冲突证据引用。
## 4. 确定性 GRADE 四步矩阵
确定性等级（`High`、`Moderate`、`Low`、`VeryLow`）必须 (MUST) 通过四步 GRADE 矩阵确定性计算： 1. **基线赋值**：依据研究/信源设计类别赋予初始确定性。 2. **五项降级因子**：评估 `Risk of Bias`、`Inconsistency`、`Indirectness`、`Imprecision` 与 `Publication Bias`（每项降低 0、1 或 2 级）。 3. **三项升级因子**：评估 `Large Effect`、`Dose-Response` 与 `Plausible Confounding`。 4. **硬偏倚否决锁（`upgrade_locked`）**：若 `Risk of Bias`（或任一配置的关键降级判据）将 `upgrade_locked = true` 置位，则三项升级因子绝对不得 (MUST NOT) 被应用。
## 5. 域隔离的 `SourceTrustRecord` 与非传递折扣
**5.1 域作用域化的 Beta 信任:** 每条 `SourceTrustRecord` 都必须 (MUST) 将 Beta 信任参数 $(\alpha, \beta)$ 与时间衰减 $\lambda$ 严格限定在单一 `domain_scope` 内。来自某一 `domain_scope` 的信任记录绝对不得 (MUST NOT) 被隐式跨 `domain_scope` 复用。 **5.2 非传递信任折扣:** 当通过 Jøsang 信任折扣算子 $T_S \otimes \omega_C = \omega' = (b', d', u', a')$ 将信源信任观点 $T_S$ 折扣至声明观点 $\omega_C = (b_C, d_C, u_C, a_C)$ 时，该算子必须 (MUST) 保证 $b' \le b_C$，从而确保传递转发绝不会将信念放大到超过原声明信念。
## 6. 验收门禁（`GATE-EPI-CAL-01` .. `GATE-EPI-CAL-06`）
| 门禁 ID | 契约范围 | 通过标准 |
| :--- | :--- | :--- |
| `GATE-EPI-CAL-01` | `CalibrationProfile` 准入 | 强制执行 $N_{\text{cal}} \ge 200$、$\text{ECE} \le 0.05$、$\text{MCE} \le 0.12$ 与 $\text{BSS} > 0$ |
| `GATE-EPI-CAL-02` | 漂移状态机 | 在 $\text{PSI} \ge 0.25$、ACI 偏差或 ADWIN 时由 `CALIBRATED -> STALE`；`STALE` 阻断自动晋升（`I-06`） |
| `GATE-EPI-CAL-03` | 血缘去重融合 | 强制执行簇内平均融合（$\underline{\oplus}$）与簇间累积融合（$\oplus$） |
| `GATE-EPI-CAL-04` | 冲突持久化 | `conflict_index >= 0.25` 时经 Owner D 持久化 `ACTIVE_CONFLICT` 并保留双方引用（`I-14`）；Owner F 只读 |
| `GATE-EPI-CAL-05` | GRADE 四步矩阵 | 确定性 5 降级 + 3 升级因子与硬 `upgrade_locked` 偏倚否决锁 |
| `GATE-EPI-CAL-06` | `SourceTrustRecord` 隔离 | 严格 `domain_scope` 隔离（禁止跨域复用）且 $T_S \otimes \omega_C$ 保证 $b' \le b_C$ |
## 7. 外部规范参考与延迟原位交叉链接待办
**7.1 外部规范参考:** - Chuan Guo et al., *On Calibration of Modern Neural Networks*, ICML 2017（`https://arxiv.org/abs/1706.04599`） ; Yaniv Ovadia et al., *Can You Trust Your Model's Uncertainty?*, NeurIPS 2019（`https://arxiv.org/abs/1906.02530`） ; Isaac Gibbs & Emmanuel Candès, *Adaptive Conformal Inference Under Distribution Shift*, NeurIPS 2021（`https://arxiv.org/abs/2106.00170`） ; Anastasios N. Angelopoulos & Stephen Bates, *A Gentle Introduction to Conformal Prediction and Distribution-Free Uncertainty Quantification*（`https://arxiv.org/abs/2107.07511`） ; Albert Bifet & Ricard Gavaldà, *Learning from Time-Changing Data with Adaptive Windowing (ADWIN)*, SDM 2007 ; Audun Jøsang, *Subjective Logic*（Cumulative & Averaging Fusion, 2010；Trust Transitivity, TrustBus 2009） ; GRADE Working Group, *GRADE Handbook*（`https://gradepro.org/handbook/`） **7.2 延迟原位交叉链接待办:** 为保持与正在修改 `02-domain-model/` 的在途 PR 零碰撞隔离，以下原位交叉链接更新延迟至后续索引同步 PR 处理：
- 在 `02-domain-model/epistemic-and-temporal-semantics.md` 中链接本契约。
