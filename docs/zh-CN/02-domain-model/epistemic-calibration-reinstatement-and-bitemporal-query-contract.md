---
document_metadata:
  domain: "domain-model"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3657 (CM18-02)：认识论校准、声明恢复与双时态查询契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3657（CM18-02）的纯架构规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "认识论方法限定置信度校准、非原地声明恢复与四轴双时态查询契约"
    canonical_conflict_status: "None"
    normative_status: "Normative"
  bilingual_counterpart:
    source: "02-domain-model/epistemic-calibration-reinstatement-and-bitemporal-query-contract.md"
    en: "docs/en/02-domain-model/epistemic-calibration-reinstatement-and-bitemporal-query-contract.md"
    zh-CN: null
  steward: "Architecture Governance"
---

# 认识论校准、声明恢复与双时态查询契约（CM18-02）

- 源规范：[`02-domain-model/epistemic-calibration-reinstatement-and-bitemporal-query-contract.md`](../../../02-domain-model/epistemic-calibration-reinstatement-and-bitemporal-query-contract.md)
- 源版本：cbaf48447b495f357c1cf4ee873ba2acaa417a4d

## 1. 范围、非重叠边界与不变量
- **关联 Issue / 赛道**：`#3657`（`CM18-02`），主责 **Owner B（Domain Model）**；联合会签 `Owner A, D, E, F, G, I`。
- **Stage 1 范围**：独立规范契约，闭环 `02-domain-model/epistemic-and-temporal-semantics.md` 审计发现的 4 类认知与审计故障：未校准原始分误作概率、原地反撤回破坏审计血缘、四轴时间混用污染历史视图、以及跨异构方法盲目聚合掩盖冲突。
- **Stage 2 后续衔接**：既有重叠 PR 合入后，在 `02-domain-model/epistemic-and-temporal-semantics.md` 与 `02-domain-model/core-entities.md` 中补充最小反链。
- **显式非重叠边界**：模糊时间区间代数与三值 Allen 逻辑委托 `CM17-01 (#3536)`；安全/密码学层擦除与防静默复活证明委托 `SEC19-06 (#3586)`。零 `crates/**` 改动，严格限定于 `I-01..I-24`。
- **约束不变量**：`I-04`、`I-05`、`I-14`、`I-15`、`I-22`、`I-23`、`I-24`；与 `COG-20261209-01`（`OWNER-DECISION-FACT-RETRACTION-001`、权限单调性、无 `[t2, t3)` 时间渗漏）保持一致。
- **经验阈值规则**：所有未实测统计阈值与时间窗口上限均显式标注 `[TO_VALIDATE]`，待可复现实证测量验证（遵循 `I-22` 实证测量纪律）。

## 2. MethodQualifiedConfidenceCalibrationContractV1
1. **分数与方法限定**：
   - 每条置信度记录必须携带 `raw_score`、`calibrated_value`、`scale`（`PROBABILITY_0_1 | LOG_ODDS | ORDINAL_TIER | UNBOUNDED_SCORE`）、`method_ref`、`calibration_population` 与 `calibration_status`（`CALIBRATED | UNCALIBRATED_RAW | STALE_DRIFT | INSUFFICIENT_SAMPLES`）。
   - 非 `CALIBRATED` 状态下 `calibrated_value` 必须强制为 `null`；处于 `CALIBRATED` 状态时必须为 `[0, 1]` 内有限值。严禁将 LLM 原始 logit 或自评分数直接写入 `calibrated_value` 或 `confidence.value` 作为已校准概率。
   - **与 `COG-20261209-01`（`02-domain-model/epistemic-and-temporal-semantics.md` §4.2）的规范映射**：`calibrated_value` 与 `ConfidenceRecord.calibrated_probability` 构成 1:1 对应。`ConfidenceRecord.calibration_status` 必须持久化规范 4 值枚举（`CALIBRATED | UNCALIBRATED | STALE | UNKNOWN`），伴随的 `MethodQualifiedConfidenceCalibrationContractV1` 记录保留细粒度契约状态（`CALIBRATED | UNCALIBRATED_RAW | STALE_DRIFT | INSUFFICIENT_SAMPLES`），并按如下确定性全映射投影至 `ConfidenceRecord.calibration_status`：`CALIBRATED -> CALIBRATED`、`UNCALIBRATED_RAW -> UNCALIBRATED`、`STALE_DRIFT -> STALE`、`INSUFFICIENT_SAMPLES -> UNCALIBRATED`（规范值 `UNKNOWN` 专用于缺失有效契约状态或溯源校验失败的记录，严禁提升为 `CALIBRATED`）。两套枚举中任何未识别、缺失或非法状态值都必须 fail-closed 返回 `ERR_EPI_TEMP_UNCALIBRATED_CONFIDENCE_REJECTED`，并始终维持 `calibration_status != CALIBRATED` 时 `calibrated_value == null` / `ConfidenceRecord.calibrated_probability == null`。
2. **统计校准阈值与有效期窗口**：
   - `calibration_sample_size >= 500 [TO_VALIDATE]`。
   - `ece <= 0.05 [TO_VALIDATE]`（高风险域 `<= 0.02 [TO_VALIDATE]`）。
   - `mce <= 0.10 [TO_VALIDATE]`；`brier_score <= 0.15 [TO_VALIDATE]`。
   - `valid_until <= 90d [TO_VALIDATE]`（自校准时间戳起算）。
   - 任何未校准、过期、样本不足或指标超阈的记录进入概率决策时，必须 fail-closed 返回 `ERR_EPI_TEMP_UNCALIBRATED_CONFIDENCE_REJECTED` 或 `ERR_EPI_TEMP_CALIBRATION_STALE_OR_UNDERPOWERED`。
3. **禁止跨方法盲目聚合守卫**：
   - `aggregation_compatibility_key = hash(scale, method_ref, calibration_population)`。
   - 检测到 `distinct(aggregation_compatibility_key) > 1` 时，算术平均或跨方法盲目聚合必须 fail-closed 返回 `ERR_EPI_TEMP_CROSS_METHOD_AGGREGATION_FORBIDDEN`。
   - 调用方必须改为透传保留冲突可见性的分方法证据向量（`I-04`、`I-14`），或走显式注册的元校准器。

## 3. AppendOnlyClaimReinstatementLineageV1
1. **强制追加式新版本**：
   - 恢复必须创建新声明版本且满足 `reinstated_claim_id != prior_retracted_claim_id`。
   - 原已撤回记录永久保持不可变终态 `RETRACTED`；原地修改或反撤回必须 fail-closed 触发 `ERR_EPI_TEMP_INPLACE_REINSTATEMENT_FORBIDDEN`。
2. **必填恢复血缘字段与 `COG-20261209-01` 映射**：
   - 每条 `AppendOnlyClaimReinstatementLineageV1` 血缘记录必须携带 `retraction_record_id`、`lineage_relation: REINSTATES_AFTER_RETRACTION`、`reinstatement_reason_code`、非空 `new_evidence_refs`、重新评估的 `reassessed_confidence_ref`（严禁复用旧置信度）、`authorized_by`（满足权限单调性 `>=` 原撤回权限）以及经验证的 `forget_fence_clearance_ref`（证明目标声明不属于任何生效 ForgetFence 域）。
   - **规范关系映射（`02-domain-model/epistemic-and-temporal-semantics.md` §2.1 与 `02-domain-model/relationships-and-provenance.md` §2.1）**：本契约原样保留已登记为 `aimba.core.rel/supersedes_retraction`（`semver: 1.0.0`；非权威符号标签 `SUPERSEDES_RETRACTION`）的 `ReinstatementLink` 规范边关系，不替代或冲突该关系。每条携带 `lineage_relation: REINSTATES_AFTER_RETRACTION` 的 `AppendOnlyClaimReinstatementLineageV1` 记录必须与指向同一不可变 `retraction_record_id` 及新版本 `reinstated_claim_id` 的 `ReinstatementLink(aimba.core.rel/supersedes_retraction@1.0.0)` 建立 1:1 绑定（写入路径裸用无版本 `SUPERSEDES_RETRACTION` 依 `GATE-DOM-02` fail-closed 拒绝）。针对同一 `retraction_record_id`，同一时刻至多允许一条生效的 `ReinstatementLink(aimba.core.rel/supersedes_retraction@1.0.0)` 取代该撤回记录（由单调 `transaction_time` / 乐观并发串行化；针对同一 `retraction_record_id` 的并发竞争恢复必须 fail-closed 触发 `ERR_EPI_TEMP_REINSTATEMENT_CYCLE_OR_DEPTH_EXCEEDED`）。
3. **防震荡、环路与 ForgetFence 守卫**：
   - 连续撤回-恢复震荡深度必须满足 `max_reinstatement_hops <= 3 [TO_VALIDATE]`；血缘环路或超深必须 fail-closed 触发 `ERR_EPI_TEMP_REINSTATEMENT_CYCLE_OR_DEPTH_EXCEEDED`。
   - 任何指向 ForgetFence 覆盖域的恢复——或缺失/未通过 `forget_fence_clearance_ref` 非归属核验的恢复——必须无条件 fail-closed 触发 `ERR_EPI_TEMP_FORGET_FENCE_REINSTATEMENT_DENIED`（对 ForgetFence 覆盖域严禁任何绕过或豁免；密码学防复活证明委托 `SEC19-06 (#3586)`）。
   - 令 `t2` 为 `prior_retracted_claim_id` 的撤回 `transaction_time`，`t3`（`t3 > t2`）为授权恢复 `reinstated_claim_id` 的 `transaction_time`。`reinstated_claim_id` 必须设置 `tx_from == t3`（严禁回填至 `[t2, t3)`），其 `valid_time` 区间不得渗漏至 `[t2, t3)` 期间的历史时点查询。恢复同时必须遵守 `OWNER-DECISION-FACT-RETRACTION-001`（禁止自动复活 `FactOutcome::Revoked`）。

## 4. FourAxisBitemporalQueryContractV1
1. **四条正交半开时间轴**：
   - 严格区分 `event_time`、`valid_time`（`[valid_from, valid_to)`）、`recorded_time` 与 `transaction_time`（`[tx_from, tx_to)`）；所有区间采用左闭右开 `[start, end)` 语义。
   - `transaction_time` 作为第四轴由系统单调维护，严禁回写过去或指定未来事务时间。
2. **双时态审计求值语义**：
   - 历史时点审计查询按 `B(T1, T2) = { c | c.tx_from <= T2 < c.tx_to AND c.valid_from <= T1 < c.valid_to AND NOT RetractedBy(c, T2) }` 求值。
   - `ReinstatementLink(aimba.core.rel/supersedes_retraction@1.0.0)`（符号标签 `SUPERSEDES_RETRACTION`）永不清除 `T2 >= t2` 时的 `RetractedBy(prior_retracted_claim_id, T2)`：对任意位于 `[t2, t3)` 内的 `T2`，`prior_retracted_claim_id` 被 `RetractedBy` 排除，而 `reinstated_claim_id` 因 `T2 < reinstated_claim_id.tx_from == t3` 被排除（保证已撤回状态确定性重放且零 `[t2, t3)` 渗漏）；对 `T2 >= t3`，当 `reinstated_claim_id.valid_from <= T1 < reinstated_claim_id.valid_to` 且 `NOT RetractedBy(reinstated_claim_id, T2)` 时，`B(T1, T2)` 观测到 `reinstated_claim_id`。
3. **防轴混用与水位线守卫**：
   - 严禁以 `recorded_time` 替代 `known_by_t2`（触发 `ERR_EPI_TEMP_AXIS_CONFLATION_DETECTED`）；满足 `recorded_time < T2 < tx_from` 的迟到写入不得出现在 `B(T1, T2)` 中。
   - 满足 `known_by_t2 > current_tx_watermark` 的未来事务时间查询必须 fail-closed 触发 `ERR_EPI_TEMP_FUTURE_TX_TIME_FORBIDDEN`。
   - 时钟偏差诊断容忍上限：`clock_skew_tolerance_ms: 5000 [TO_VALIDATE]`（严禁据此放行 `known_by_t2 > current_tx_watermark` 查询）。

## 5. 规范 Fail-Closed 错误码
- `ERR_EPI_TEMP_UNCALIBRATED_CONFIDENCE_REJECTED`：需要已校准概率时传入非 `CALIBRATED` 分数，或 `calibration_status != CALIBRATED` 时 `calibrated_value` 非空。
- `ERR_EPI_TEMP_CROSS_METHOD_AGGREGATION_FORBIDDEN`：跨 `distinct(aggregation_compatibility_key) > 1` 发起聚合。
- `ERR_EPI_TEMP_CALIBRATION_STALE_OR_UNDERPOWERED`：校准过期（`valid_until`）、`calibration_sample_size < 500 [TO_VALIDATE]` 或 ECE/MCE/Brier 超阈。
- `ERR_EPI_TEMP_INPLACE_REINSTATEMENT_FORBIDDEN`：尝试原地修改或反撤回既有 `RETRACTED` 声明 ID。
- `ERR_EPI_TEMP_REINSTATEMENT_CYCLE_OR_DEPTH_EXCEEDED`：恢复引入血缘环路或超过 `max_reinstatement_hops <= 3 [TO_VALIDATE]`。
- `ERR_EPI_TEMP_FORGET_FENCE_REINSTATEMENT_DENIED`：恢复指向 ForgetFence 覆盖域（无条件拒绝）或缺少有效的 `forget_fence_clearance_ref` 非归属核验证明。
- `ERR_EPI_TEMP_FUTURE_TX_TIME_FORBIDDEN`：查询指定 `known_by_t2 > current_tx_watermark` 或尝试写入未来 `transaction_time`。
- `ERR_EPI_TEMP_AXIS_CONFLATION_DETECTED`：查询或写入混用不同时间轴（例如以 `recorded_time` 替代 `known_by_t2`）。

## 6. 可证伪验收门禁（`GATE-CM18-02-01..06`）
- `GATE-CM18-02-01`：异构 `method_ref` 或 `calibration_population` 聚合必须返回 `ERR_EPI_TEMP_CROSS_METHOD_AGGREGATION_FORBIDDEN`。
- `GATE-CM18-02-02`：未校准、过期或样本不足记录进入概率决策必须触发 `ERR_EPI_TEMP_UNCALIBRATED_CONFIDENCE_REJECTED` 或 `ERR_EPI_TEMP_CALIBRATION_STALE_OR_UNDERPOWERED`。
- `GATE-CM18-02-03`：原地修改 `RETRACTED` 触发 `ERR_EPI_TEMP_INPLACE_REINSTATEMENT_FORBIDDEN`；合法恢复必须创建新 ID（`reinstated_claim_id != prior_retracted_claim_id`）、保留原记录不可变 `RETRACTED` 状态、将 `lineage_relation: REINSTATES_AFTER_RETRACTION` 与 `ReinstatementLink(aimba.core.rel/supersedes_retraction@1.0.0)`（符号标签 `SUPERSEDES_RETRACTION`；裸用无版本写入依 `GATE-DOM-02` fail-closed 拒绝）1:1 绑定、附带非空 `new_evidence_refs` 与新 `reassessed_confidence_ref`、强制执行跳数/环路守卫，无条件拒绝 ForgetFence 覆盖域恢复（`ERR_EPI_TEMP_FORGET_FENCE_REINSTATEMENT_DENIED`），并证明任意 `T2` 位于 `[t2, t3)` 时的时点查询 `B(T1, T2)` 均观测到已撤回状态（零 `reinstated_claim_id` 渗漏），而 `T2 >= t3` 观测到 `reinstated_claim_id` 且 `prior_retracted_claim_id` 永久保持 `RETRACTED`。
- `GATE-CM18-02-04`：注入 `recorded_time < T2 < tx_from` 的迟到写入不得出现在 `B(T1, T2)` 中；未来 `known_by_t2 > current_tx_watermark` 触发 `ERR_EPI_TEMP_FUTURE_TX_TIME_FORBIDDEN`；时间轴混用触发 `ERR_EPI_TEMP_AXIS_CONFLATION_DETECTED`。
- `GATE-CM18-02-05`：全量未实测阈值标注 `[TO_VALIDATE]` 待可复现实证测量验证（遵循 `I-22` 纪律），严格限定 `I-01..I-24`、零 `crates/**` 改动。
- `GATE-CM18-02-06`：`docs/{en,zh-CN}/` 双语镜像（含精确源版本指针）与 `CM17-01 (#3536)` / `SEC19-06 (#3586)` 委托边界 100% 对齐（`I-23`、`I-24`）。

## 7. 一手外部标准参考
- [Guo et al. (2017) — On Calibration of Modern Neural Networks (PMLR 70)](https://proceedings.mlr.press/v70/guo17a/guo17a.pdf)
- [Gneiting & Raftery (2007) — Strictly Proper Scoring Rules (JASA)](https://sites.stat.washington.edu/raftery/Research/PDF/Gneiting2007jasa.pdf)
- [Brier (1950) — Verification of Forecasts Expressed in Terms of Probability](https://journals.ametsoc.org/view/journals/mwre/78/1/1520-0493_1950_078_0001_vofeit_2_0_co_2.xml)
- [Kulkarni & Michels (2012) — Temporal Features in SQL:2011 (ACM SIGMOD Record)](https://sigmodrecord.org/2012/09/30/temporal-features-in-sql2011/)
- [Time in XTDB — Bitemporality](https://docs.xtdb.com/about/time-in-xtdb.html)
- [Datomic Information Model](https://docs.datomic.com/datomic-overview.html)
- [W3C PROV-O](https://www.w3.org/TR/prov-o/)
<!-- Aimba-Supersedes-Reconciliation: #3971 (57752862f0ec8f6a526a3575615e8c2d487c012e) -->
