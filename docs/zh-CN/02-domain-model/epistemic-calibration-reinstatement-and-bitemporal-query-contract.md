# 认识论校准、声明恢复与双时态查询契约（CM18-02）

- 源规范：[`02-domain-model/epistemic-calibration-reinstatement-and-bitemporal-query-contract.md`](../../../02-domain-model/epistemic-calibration-reinstatement-and-bitemporal-query-contract.md)
- 源版本：74d8f09521995ee550b500a7a4337fc1c0851eae

## 1. 范围、非重叠边界与不变量
- **关联 Issue / 赛道**：`#3657`（`CM18-02`，Owner B）。
- **Stage 1 范围**：定义方法限定认识论置信度校准、仅追加声明恢复血缘以及四轴双时态查询语义的独立规范契约。
- **显式非重叠边界**：模糊时间区间与三值 Allen 代数归口 `CM17-01 (#3536)`；密码学擦除与反复活证明归口 `SEC19-06 (#3586)`。
- **约束不变量**：`I-04`、`I-05`、`I-14`、`I-15`、`I-22`、`I-23`、`I-24`。
- **校准规则**：所有未校准统计与时间窗口阈值均标注 `[TO_VALIDATE]`。

## 2. MethodQualifiedConfidenceCalibrationContractV1
1. **分数与方法限定**：
   - 每个认识论分数携带 `raw_score`、`calibrated_value`（非 `CALIBRATED` 状态必须为 `null`）、`scale`（`PROBABILITY_0_1 | LOG_ODDS | ORDINAL_TIER | UNBOUNDED_SCORE`）、`method_ref` 与 `calibration_population`。
   - `calibration_status` 状态集：`CALIBRATED | UNCALIBRATED_RAW | STALE_DRIFT | INSUFFICIENT_SAMPLES`。
2. **统计校准阈值**：
   - `calibration_sample_size >= 500 [TO_VALIDATE]`。
   - `ece <= 0.05 [TO_VALIDATE]`（高风险域 `<= 0.02 [TO_VALIDATE]`）。
   - `mce <= 0.10 [TO_VALIDATE]`；`brier_score <= 0.15 [TO_VALIDATE]`。
   - `valid_until <= 90d [TO_VALIDATE]`（自校准时间戳起算）。
3. **禁止跨方法聚合**：
   - `aggregation_compatibility_key = hash(scale, method_ref, calibration_population)`。
   - 跨不同 `aggregation_compatibility_key` 的合并或平均必须 fail-closed 拒绝。

## 3. AppendOnlyClaimReinstatementLineageV1
1. **仅追加恢复**：
   - 严禁原地修改或直接复活已撤回声明。
   - 恢复必须创建新声明且满足 `reinstated_claim_id != prior_retracted_claim_id`，通过 `REINSTATES_AFTER_RETRACTION` 建立血缘。
2. **证据、重评与遗忘围栏放行**：
   - 恢复必须附带非空 `new_evidence_refs`、新的 `reassessed_confidence_ref` 以及已验证的 `forget_fence_clearance_ref`。
   - 血缘链长度满足 `max_reinstatement_hops <= 3 [TO_VALIDATE]`，环路必须 fail-closed 拒绝。

## 4. FourAxisBitemporalQueryContractV1
1. **四正交时间轴**：
   - `event_time`、`valid_time`、`recorded_time`、`transaction_time` 严禁混用；所有区间采用半开 `[start, end)` 语义。
2. **双时态时点查询公式**：
   - `B(T1, T2)` 选择同时满足 `valid_start <= T1 < valid_end` 与 `tx_start <= T2 < tx_end` 的声明，且 `T2 <= current_tx_now + clock_skew_tolerance_ms`。
   - 超出 `clock_skew_tolerance_ms: 5000 [TO_VALIDATE]` 的未来 `transaction_time` 查询必须 fail-closed 拒绝。

## 5. 规范错误码
- `ERR_EPI_TEMP_UNCALIBRATED_CONFIDENCE_REJECTED`：需要已校准概率时提供了非 `CALIBRATED` 分数，或未校准时 `calibrated_value` 非空。
- `ERR_EPI_TEMP_CROSS_METHOD_AGGREGATION_FORBIDDEN`：跨不匹配的 `aggregation_compatibility_key` 聚合。
- `ERR_EPI_TEMP_CALIBRATION_STALE_OR_UNDERPOWERED`：校准过期（`valid_until`）、样本量不足或 ECE/MCE/Brier 超阈。
- `ERR_EPI_TEMP_INPLACE_REINSTATEMENT_FORBIDDEN`：尝试原地修改或反撤回既有声明 ID。
- `ERR_EPI_TEMP_REINSTATEMENT_CYCLE_OR_DEPTH_EXCEEDED`：恢复引入血缘环或超出 `max_reinstatement_hops`。
- `ERR_EPI_TEMP_FORGET_FENCE_REINSTATEMENT_DENIED`：缺失或未通过 `forget_fence_clearance_ref`。
- `ERR_EPI_TEMP_FUTURE_TX_TIME_FORBIDDEN`：查询指定了超出时钟偏差容忍的未来 `transaction_time`。
- `ERR_EPI_TEMP_AXIS_CONFLATION_DETECTED`：查询谓词混用不同时间轴。

## 6. 验证门禁
- `GATE-CM18-02-01`：`calibrated_value` 空值约束与 ECE/MCE/Brier/样本量/`valid_until` 强制测试。
- `GATE-CM18-02-02`：`aggregation_compatibility_key` 不匹配 fail-closed 拒绝测试。
- `GATE-CM18-02-03`：仅追加 `REINSTATES_AFTER_RETRACTION` 血缘与原地修改拒绝测试。
- `GATE-CM18-02-04`：`forget_fence_clearance_ref` 与 `max_reinstatement_hops` 环路/深度保护测试。
- `GATE-CM18-02-05`：半开区间 `[start, end)` 与 `B(T1, T2)` 双时态求值测试。
- `GATE-CM18-02-06`：未来 `transaction_time`（`clock_skew_tolerance_ms`）与轴混用 fail-closed 测试。
