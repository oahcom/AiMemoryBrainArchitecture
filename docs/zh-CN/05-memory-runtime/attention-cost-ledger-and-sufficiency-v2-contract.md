---
document_metadata:
  steward: "Owner F (Memory Runtime)"
  domain: "memory-runtime"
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
        - "Issue #3201 Part B (COG-20261209-05: Runtime Attention-Cost Ledger GATE-AC-01/02, SufficiencyReport v2 GATE-MC-01)"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-architecture normative contract convergence for #3201 Part B on release/2026-12-11; downstream Rust implementation and conformance tests remain unexecuted."
    usage_status: "Active"
    modification_status: "Modified"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Candidate"
    canonical_scope: "Runtime convergence SSOT for Owner F runtime attention-cost ledger and SufficiencyReport v2 read-only metacognitive contract (#3201 Part B)"
    canonical_scope_id: "memory-runtime/attention-cost-ledger-sufficiency-v2"
    canonical_scope_keywords:
      - "attention-cost-ledger"
      - "sufficiency-report-v2"
      - "metacognitive-readonly"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "05-memory-runtime/attention-cost-ledger-and-sufficiency-v2-contract.md"
    en: "docs/en/05-memory-runtime/attention-cost-ledger-and-sufficiency-v2-contract.md"
    zh-CN: null
---
# 运行时注意力成本台账与 SufficiencyReport v2 契约
- 源规范：[规范性原文](../../../05-memory-runtime/attention-cost-ledger-and-sufficiency-v2-contract.md)
- 源版本：095d110f2287fc00540a0ce3d3b4baa523732600
> **纯架构收敛 SSOT（`05-memory-runtime`，Owner F，`#3201` / `COG-20261209-05` Part B）。** 在 `release/2026-12-11` 上收敛 Owner F 运行时注意力成本台账（§2，`GATE-AC-01`、`GATE-AC-02`）与 `SufficiencyReport` v2（`GATE-MC-01`）。纯文档契约：对 `crates/**`、`scripts/ci/**` 与 `.github/workflows/**` 零修改。
## 1. 权威边界与元认知非越权规则（`#3201` Part B）
- **Owner F（`05-memory-runtime`）** 拥有运行时注意力成本台账计量与运行时侧充分性投影；**Owner G（`06-memory-context`）** 拥有 `ContextVersion` 与 `context-budget-and-sufficiency.md`；**Owner D（`03-memory-brain`）** 拥有 `ForgetFenceGeneration` 与规范 Claim；**Owner I（`09-security-governance`）** 拥有 `PermissionEpoch` 与外部动作授权。关联不变量：`I-05`、`I-07`、`I-14`、`I-20`、`I-23`、`I-24`。
- **元认知非越权与拆分范围：** `SufficiencyReport` v2 输出严格为 **只读且仅作建议（read-only and advisory）**，**MUST NOT** 变更 Claim、提升事实、覆盖 D/I 权威或授权外部动作。Part B 与 Part A（`preflight-matrix-and-stage0-transition-gate-contract.md`）配对；Phase-B 跨文档同步（`GATE-AC-02`）已落地，剩余完整闭合 `#3201` 仍需下游可执行验收（`NOT RUN`）。
## 2. 运行时注意力成本台账（`#3201` / `GATE-AC-01`、`GATE-AC-02`）
本节定义面向记忆运行时转换与动作的 Owner F 规范性运行时注意力成本台账契约，并已与 `01-system-architecture/ATTENTION-COST-001.{en,zh-CN}.md` §2.6 完成同步（保持中英双语语义等价）：
### 2.1 逐转换/逐动作必需计量字段
每次准入或拒绝的运行时转换/动作 **MUST** 输出结构化 §2 台账记录，包含：
- `entry_id`、`timestamp_utc`、`session_id`、`task_id`、`transition_key`；
- `action_risk_class`（Part A §2.1，或仅在 `REJECTED_UNACCOUNTED` 且缺失/非法时取显式哨兵 `UNATTRIBUTED`）与 `adapter_tier`（Part A §2.1，或仅在 `REJECTED_UNACCOUNTED` 且缺失/非法时取 `UNATTRIBUTED`）；
- `gate_class`（Part A §3.1，或仅在 `REJECTED_UNACCOUNTED` 且缺失/非法时取显式哨兵 `UNATTRIBUTED`）与 `backoff_layer`（Part A §3.2，或仅在 `REJECTED_UNACCOUNTED` 且缺失/非法时取显式哨兵 `UNATTRIBUTED`，与合法 `NONE` 严格区分）；所有 `RESERVED_IN_FLIGHT`、`ACCOUNTED` 与 `REJECTED_OVER_BUDGET` 记录 **MUST** 携带非哨兵的合法归因值；
- `budget_unit`：字面量 `"attention_budget_units"`（所有窗口预算记账的统一规范整数单位）；
- `compute_units`（`uint64 | null`）、`token_budget_spent`（`uint64 | null`）、`latency_ms`（`uint64 | null`）（原始遥测维度：对所有 `ACCOUNTED` 记录及执行后 `OVERRUN_DEBT_OVERFLOW`（`REJECTED_UNACCOUNTED`）记录必填非空 `uint64`；仅在准入前 `REJECTED_UNACCOUNTED` 且对应遥测输入缺失、非法或未计量时，或在 `RESERVED_IN_FLIGHT` / 准入前 `REJECTED_OVER_BUDGET` 尚未执行计量时可为 `null`；实现 **MUST NOT** 以 `0` 替代不可用或非法遥测，确保实测零值与缺失/非法输入严格区分）；
- `cost_policy_version`（`string`，仅在 `REJECTED_UNACCOUNTED` 且会话成本策略缺失、未冻结或非法时可为 `null`）：每个会话冻结的生效 **Owner F 运行时成本策略配置** 不可变非空 UTF-8 配置版本 ID（对所有 `RESERVED_IN_FLIGHT`、`ACCOUNTED` 与 `REJECTED_OVER_BUDGET` 记录必填非空；缺失、负值、非有限、全零或越界权重均以 `UNACCOUNTED_TRANSITION_REJECTED` 失败关闭）。默认权重与允许整数基点范围（`10000 bp = 1.0`，至少一项权重 `> 0`）：`w_compute_bp` 默认 `10000`（`[1, 1000000]`）、`w_token_bp` 默认 `10000`（`[1, 1000000]`）、`w_latency_bp` 默认 `100`（`[0, 1000000]`）；
- `estimated_cost`（`uint64`，单位 `attention_budget_units`，仅在 `REJECTED_UNACCOUNTED` 且有效服务端权威成本输入、策略权重或无溢出算术不可用时可为 `null`）：对所有 `RESERVED_IN_FLIGHT`、`ACCOUNTED` 与 `REJECTED_OVER_BUDGET` 记录必填非空，由 Owner F 运行时依据会话冻结权重三元组 `(w_compute_bp, w_token_bp, w_latency_bp)` 在服务端权威计算的准入前成本上界，采用精确宽整数（`uint128`）中间算术且**严禁中间饱和**：`raw_u128 = u128(compute_units_est) * u128(w_compute_bp) + u128(tokens_est) * u128(w_token_bp) + u128(latency_ms_est) * u128(w_latency_bp)` 且 `estimated_cost = ceil_div_u128(raw_u128, 10000)`（严格向上取整以杜绝成本低估；若必需输入/权重缺失或非法、`raw_u128` 发生 `uint128` 溢出或 `estimated_cost > uint64::MAX`，运行时 **MUST** 输出 `REJECTED_UNACCOUNTED` 拒绝台账记录，置 `estimated_cost = null`、`actual_cost = null` 且零窗口预算变更，并以 `UNACCOUNTED_TRANSITION_REJECTED` 失败关闭拒绝；客户端传入的成本值 **MUST** 被忽略）；
- `actual_cost`（`uint128`，单位 `attention_budget_units`，仅在 `RESERVED_IN_FLIGHT` 或准入前 `REJECTED_*` 时可为 `null`）：终态结算时必需的非空服务端权威已提交成本（涵盖 `ACCOUNTED` 及执行后 `OVERRUN_DEBT_OVERFLOW` `REJECTED_UNACCOUNTED` 记录），依据实际计量遥测 `(compute_units, token_budget_spent, latency_ms)` 与**同一会话冻结权重三元组** `(w_compute_bp, w_token_bp, w_latency_bp)` 确定性计算：`actual_raw_u128 = u128(compute_units) * u128(w_compute_bp) + u128(token_budget_spent) * u128(w_token_bp) + u128(latency_ms) * u128(w_latency_bp)` 且 `actual_cost = ceil_div_u128(actual_raw_u128, 10000)`。因所有合法遥测操作数均为 `uint64` 且权重均 `<= 1,000,000` bp，`actual_raw_u128 <= 3 * u128(u64::MAX) * 1,000,000 < u128::MAX`，故 `actual_cost: uint128` **保证精确且永不溢出**——杜绝已执行的不可抢占/不可逆外部动作因 `uint64` 溢出无法入账（任意 `actual_cost > u128(reserved_total)` 含 `actual_cost > uint64::MAX` 均按 §2.2 确定性结转至 `uint128` `window_overrun_debt`；若按 §2.2(2)(c) 在 `window_overrun_debt` 上执行 `checked_add_u128` 发生 `uint128` 溢出，持久化输出的执行后 `REJECTED_UNACCOUNTED` 台账记录与 `OVERRUN_DEBT_OVERFLOW` 审计记录均 **MUST** 保留精确非空 `uint128` `actual_cost` 与实测遥测，严禁将其置为 `null`；客户端传入的实际成本值 **MUST** 被忽略）；
- `window_budget_ceiling`（uint64）、`window_budget_spent`（uint64，当前窗口内预留额度内已结算实际成本与活跃预留的累计 `attention_budget_units`）、`window_overrun_debt`（`uint128`，严格单调不减、不可释放的精确超额债务，单位 `attention_budget_units`，在不可抢占步骤完成且 `actual_cost > reserved_total` 时通过 `checked_add_u128` 累算；窗口滚动后历史关闭窗口内的债务不可变保留，新窗口从 `0` 起算）与 `window_budget_remaining`（`uint64`，基于精确 `uint128` 总量 `total_used_u128 = u128(window_budget_spent) + window_overrun_debt` 计算：当 `total_used_u128 >= u128(window_budget_ceiling)` 时为 `0`，否则为 `u64(u128(window_budget_ceiling) - total_used_u128)`），满足 `window_budget_spent <= window_budget_ceiling`；
- `accounting_status`：`RESERVED_IN_FLIGHT` | `ACCOUNTED` | `REJECTED_OVER_BUDGET` | `REJECTED_UNACCOUNTED`（其中 `REJECTED_UNACCOUNTED` 涵盖 `actual_cost = null` 的准入前拒绝，以及按 §2.2(2)(c) 保留非空 `uint128` `actual_cost`、非空 `uint64` 实测遥测、非空 `cost_policy_version`/`estimated_cost` 与合法非哨兵归因的执行后 `OVERRUN_DEBT_OVERFLOW` 拒绝）。
### 2.2 失败关闭预算与归因规则
1. **零未入账转换与缺失成本失败关闭：** 任何缺少有效 §2 台账条目、缺少或非法 `(gate_class, backoff_layer)` 归因、或缺少有效服务端权威成本输入/策略权重（含缺失、负值、非有限值或溢出操作数）的转换 **MUST** 以 `UNACCOUNTED_TRANSITION_REJECTED` 失败关闭拒绝，并持久化输出 `REJECTED_UNACCOUNTED` 拒绝台账记录（与 `REJECTED_OVER_BUDGET` 严格区分）：无法有效计算估算成本时 `estimated_cost = null`，会话策略配置本身缺失或非法时 `cost_policy_version = null`，准入前拒绝时 `actual_cost = null`（而按规则 2(c) 发生执行后 `uint128` `window_overrun_debt` 溢出时，持久化 `REJECTED_UNACCOUNTED` 台账记录与 `OVERRUN_DEBT_OVERFLOW` 审计记录均 **MUST** 保留非空 `uint128` `actual_cost`、非空 `uint64` 实测遥测、非空 `cost_policy_version`/`estimated_cost` 与合法非哨兵归因），任何不可用或非法原始遥测维度（`compute_units`、`token_budget_spent`、`latency_ms`）置 `null`（严禁填 `0`），任何缺失或非法归因字段记为 `UNATTRIBUTED`，且对 `window_budget_spent` 与 `window_overrun_debt` 零变更。
2. **有界预算强制执行、原子预留与单调超额债务：** 每笔预留均不可变绑定 `(reservation_id, origin_window_id)`（`window_id = (window_start_utc, window_seq)`），维护不可变逐窗口切片账本 `reserved_slices: OrderedMap<window_id, uint64>`（`reserved_current = reserved_slices.get(current_window_id).unwrap_or(0)`，`reserved_prior_u128 = sum_{w < current_window_id} u128(reserved_slices[w])`），并以精确 `uint128` 聚合总预留（`reserved_total_u128 = reserved_prior_u128 + u128(reserved_current)`，**严禁静默回绕或饱和**；若任一准入或追加预留导致 `reserved_total_u128 > uint64::MAX` 或 `reserved_current`/`window_budget_spent` 发生 `checked_add` 溢出，运行时 **MUST** 以 `UNACCOUNTED_TRANSITION_REJECTED` 失败关闭拒绝且不产生任何部分切片变更；合法时 `reserved_total: uint64 = u64(reserved_total_u128)`），且至多结算一次（重复终态结算为严格幂等 no-op，所有窗口账本保持不变）。准入阶段 **MUST** 通过 CAS 或串行窗口锁原子校验 `checked_add_u128(checked_add_u128(u128(window_budget_spent), window_overrun_debt), u128(estimated_cost)) <= u128(window_budget_ceiling)`（任何 `uint128` 溢出或超限 **MUST** 在慢路径检索/模型执行前以 `ATTENTION_BUDGET_EXCEEDED` 失败关闭；精确边界 `== window_budget_ceiling` 允许准入），初始化 `reserved_slices = {current_window_id: estimated_cost}` 并执行 `window_budget_spent' = window_budget_spent + estimated_cost`。执行过程 **MUST NOT** 无条件超出 `reserved_total`：在任何需要 `needed_cost > reserved_total` 的步骤之前，运行时 **MUST** 在 `current_window_id` 原子追加预留 `delta = needed_cost - reserved_total`，同时满足 `reserved_total_u128 <= uint64::MAX` 聚合校验（溢出返回 `UNACCOUNTED_TRANSITION_REJECTED`）与溢出检查上限规则（额度不足返回 `ATTENTION_BUDGET_EXCEEDED`），并更新 `window_budget_spent' = window_budget_spent + delta` 与 `reserved_slices[current_window_id] += delta`。窗口滚动（`W_k -> W_{k+1}`）时，`reserved_slices[W_k]` 冻结为**不可变关闭窗口切片**（计入 `reserved_prior_u128`），新窗口 `reserved_slices[W_{k+1}]` 从 `0` 起算。**关闭窗口不可退终态（Closed-Window Non-Refundable Finality）：** 窗口 `w < current_window_id` 一旦关闭即不可逆写（永不回退扣减历史窗口 `window_budget_spent(w)`）；关闭窗口切片仍计入 `reserved_total` 以抵扣 `actual_cost`（防止在 `current_window_id` 重复计费），但正常完成或执行前中止后未被消耗的历史窗口切片明确归类为不可退的 `forfeited_closed_reservation(w)`。终态结算迁移严格确定并在每个窗口 `w` 上保持精确 `uint128` 逐窗口守恒（`u128(window_budget_spent(w)) + window_overrun_debt(w) == total_committed_actual_u128(w) + total_forfeited_closed_reservation_u128(w) + total_active_reserved_u128(w)`，其中开放窗口 `total_forfeited_closed_reservation_u128(w) == 0`，关闭窗口不可变保留其 `window_budget_spent(w)` 与 `window_overrun_debt(w)`），杜绝饱和丢失、重复计费与下溢：（a）执行完成且 `actual_cost <= reserved_total` 时，运行时按 **`window_id` 升序 FIFO 顺序** 在 `reserved_slices` 上确定性分摊 `actual_cost`（令 `remaining = actual_cost`；按 `w` 升序逐窗计算 `alloc(w) = min(remaining, reserved_slices[w])`、`remaining -= alloc(w)`，并将 `alloc(w)` 计入 `total_committed_actual_u128(w)`）：每个关闭窗口 `w < current_window_id` 将 `forfeited(w) = reserved_slices[w] - alloc(w)` 确定性计入 `total_forfeited_closed_reservation_u128(w)`（永不修改关闭窗口 `window_budget_spent(w)` 或 `window_overrun_debt(w)`），`current_window_id` 仅从 `current_window.window_budget_spent` 原子释放 `release_current = reserved_current - alloc(current_window_id) == min(reserved_total - actual_cost, reserved_current)`（`window_budget_spent' = window_budget_spent - release_current`，`window_overrun_debt` 保持不变）；（b）执行前中止时，仅从 `current_window.window_budget_spent` 原子释放 `reserved_current`（跨窗口滚动后无当前窗口切片时为 `0`），所有关闭窗口切片 `reserved_slices[w]`（`w < current_window_id`）均记为对应关闭窗口的不可退 `forfeited_closed_reservation`，`window_overrun_debt` 保持不变；（c）若不可抢占计量步骤完成且 `actual_cost > u128(reserved_total)`（含 `actual_cost > uint64::MAX`），`reserved_slices` 中全部切片保留在各自所属窗口已结算账目中，**仅将未被预留覆盖的超额部分** `excess = actual_cost - u128(reserved_total)`（`uint128`）通过 `checked_add_u128` 原子记入 `current_window.window_overrun_debt`（若 `checked_add_u128` 发生 `uint128` 溢出，运行时 **MUST** 持久化输出配对的执行后 `REJECTED_UNACCOUNTED` §2 台账记录与 `OVERRUN_DEBT_OVERFLOW` 审计记录——二者均保留已执行动作的合法非哨兵归因、冻结 `cost_policy_version`、`estimated_cost`、精确非空 `uint64` 实测遥测与精确非空 `uint128` `actual_cost`（严禁执行后置空）——以 `UNACCOUNTED_TRANSITION_REJECTED` 拒绝、零部分计数器变更并持久化跨窗口全局准入停机状态以在跨窗口滚动后永久失败关闭阻断所有后续准入（直至运维人员显式恢复），杜绝已执行不可逆动作丢失；否则在无溢出累算债务时输出携带 `origin_window_id` 的 `OVERRUN_DEBT_RECORDED`）。因 `window_budget_remaining` 始终基于精确 `uint128` 总量 `u128(window_budget_spent) + window_overrun_debt` 与 `u128(window_budget_ceiling)` 重新计算，释放 `release_current` 永不洗白超额债务，仅当已结算 + 活跃预留 + 单调超额债务总和严格低于 `window_budget_ceiling` 时才会增加 `window_budget_remaining`。
3. **跨文档一致性（`GATE-AC-02`，Phase-A 定义 / Phase-B 同步）：** 本契约锁定权威词表（`action_risk_class`、`adapter_tier`、`enforcement_guarantee` 与 §2 / `ATTENTION-COST-001` §2.6 台账字段名）。Phase-B 跨文档同步已完整落地至 `01-system-architecture/{ATTENTION-COST-001.{en,zh-CN},data-flows,component-interactions,system-overview}.md`、`05-memory-runtime/{preflight-matrix-and-stage0-transition-gate-contract,activation-policy-engine}.md`、`06-memory-context/context-budget-and-sufficiency.md` 与 `07-agent-integration/adapter-capability-tiers.{md,zh-CN.md}`（及受维护双语镜像）。
---
## 3. `SufficiencyReport` v2 只读元认知契约（`#3201` / `GATE-MC-01`）
`SufficiencyReport` v2（`schema_version: "2.0"`）扩展 `06-memory-context/context-budget-and-sufficiency.md` §6 / §9.4，引入由 Runtime/Context 协作生成的共享只读 `metacognitive_signals` 块。
### 3.1 版本化 Schema 结构
- `schema_version`：字面量 `"2.0"`
- `context_version_ref`、`requirement_profile_version`、`watermark_vector[]`（按分区四维水位线）
- `sufficiency_outcome`：`SUFFICIENT` | `CONDITIONALLY_SUFFICIENT` | `INSUFFICIENT` | `UNKNOWN`
- `metacognitive_signals`：
  - `gap_taxonomy[]`：强类型缺口描述符数组（`gap_class`、`severity`、`detection_evidence`、`affected_dimension`、`policy_safe_summary`）
  - `parametric_confabulation_risk`：`{ score_bp: 0..=10000, normalized_score: 0.0..=1.0, band: LOW | MODERATE | HIGH | CRITICAL, uncertainty_state: MEASURED | INDETERMINATE }`
  - `advisory_epistemic_posture`：`GROUNDED_SUFFICIENT` | `GROUNDED_WITH_GAPS` | `CONTESTED_UNCERTAIN` | `INSUFFICIENT_ABSTAIN` | `UNKNOWN_FAIL_CLOSED`
  - `read_only_attestation`：字面量 `true`（强制执行不可变更/不可授权不变量）
### 3.2 七类具名 `gap_taxonomy[]` 与检测证据

| # | 缺口类别 | 必需检测证据 |
|---|---|---|
| 1 | `COVERAGE_OMISSION` | 必需任务/画像维度在 `WORKING_SET_RETURNED` 中缺失。 |
| 2 | `FRESHNESS_LAG` | 一条或多条四维水位线分量落后于请求的新鲜度下界。 |
| 3 | `FENCE_OR_AUTH_SUPPRESSION` | 策略安全且不泄露信息的指示，表明 D ForgetFence 或 I `PermissionEpoch` 限制了可见性（MUST NOT 泄露被抑制 ID、数量或分数）。 |
| 4 | `CONFLICT_UNRESOLVED` | 范围内两条及以上活跃 Claims 携带未解决冲突标记。 |
| 5 | `PROVENANCE_INCOMPLETE` | 缺失、断裂或未经核验的规范来源/证据血缘引用。 |
| 6 | `CAPACITY_TRUNCATION` | 预算向量上限或 `max_scan_docs` 边界阻断了穷举评估。 |
| 7 | `ENVIRONMENT_OR_SCOPE_MISMATCH` | 缺失、过期或错配的 `EnvironmentRef` / Scope 绑定。 |

### 3.3 `parametric_confabulation_risk` 分档与失败关闭不确定性
- **规范分值与分档：** `score_bp`（`0..=10000` 整数基点）为规范唯一真源；`normalized_score` **MUST** 等于 `score_bp / 10000.0`（精确 4 位小数表示；若 `score_bp`、`normalized_score` 与 `band` 不一致则以 `UNKNOWN_FAIL_CLOSED` 失败关闭）。分档：`LOW`（`[0.00, 0.25)` / `0..2499 bp`）、`MODERATE`（`[0.25, 0.50)` / `2500..4999 bp`）、`HIGH`（`[0.50, 0.75)` / `5000..7499 bp`）、`CRITICAL`（`[0.75, 1.00]` / `7500..10000 bp`）。
- **失败关闭不确定性：** 若必需输入缺失或 `uncertainty_state == INDETERMINATE`，运行时 **MUST** 输出 `band = CRITICAL`（绝不得默认为 `0.0` / `LOW`），并将 `advisory_epistemic_posture` 置为 `UNKNOWN_FAIL_CLOSED`。
### 3.4 只读非越权不变量（`I-05, I-07, I-14, I-20, I-23, I-24`）
`SufficiencyReport` v2 与 `advisory_epistemic_posture` **MUST NOT**：
1. 修改、撤回或创建任何规范 Claim 或 MemoryVersion；
2. 将转述/推断声明提升为已核验事实；
3. 覆盖 Owner D ForgetFence/生命周期或 Owner I `PermissionEpoch` 权威；
4. 授权或执行任何外部动作（动作授权专属于预检与 Owner I 策略）。
---
## 4. 可证伪验证矩阵（`GATE-AC-01`、`GATE-AC-02`、`GATE-MC-01`）
> **执行状态（`Phase-A 纯文档`）：** `GATE-AC-01`、`GATE-AC-02` 与 `GATE-MC-01` 的可执行测试在本 PR 中为 **`NOT RUN`**，仍为 `#3201` 闭合前的强制下游验收门禁。

| 向量 / 门禁 ID | 场景 / 输入 | 预期确定性结果 |
|---|---|---|
| `GATE-AC-01` | 预算精确边界（`== ceiling` 与 `+1`）、并发预留/追加竞争、多窗口滚动（`reserved_slices`）+ `reserved_total_u128 > uint64::MAX` 溢出 + 精确/`actual_cost < reserved_prior_u128`/超额/滚动后中止/重复结算、缺失/溢出 `uint128`/`uint64` 成本输入或未入账转换 | 精确触顶仅允许一次准入；`+1`、并发落败或追加预留额度不足以 `ATTENTION_BUDGET_EXCEEDED` 失败关闭；缺失/非法成本输入、缺失归因或 `reserved_total_u128 > uint64::MAX` 聚合溢出以 `UNACCOUNTED_TRANSITION_REJECTED` 失败关闭（零部分变更）；滚动后执行前中止仅释放 `reserved_current` 并将关闭窗口切片记为不可退 `forfeited_closed_reservation`；跨至少 2 个关闭窗口（`W1 < W2 < W3`）且 `actual_cost < reserved_prior_u128` 的正常结算按 `window_id` 升序 FIFO 确定性分摊 `actual_cost`（`alloc(w)` 计入 `total_committed_actual_u128(w)`、关闭窗口 `reserved_slices[w] - alloc(w)` 计入 `total_forfeited_closed_reservation_u128(w)`）并释放 `reserved_current`；不可抢占超额（含经精确 `uint128` `actual_cost` 表示的 `actual_cost > uint64::MAX`）仅将 `actual_cost - u128(reserved_total)` 通过 `checked_add_u128` 记入精确 `uint128` 单调 `window_overrun_debt`（跨 `uint64::MAX` 边界无饱和丢失且不丢弃已执行不可逆动作，`uint128` 债务累加器溢出时持久化输出配对的执行后 `REJECTED_UNACCOUNTED` 台账记录与 `OVERRUN_DEBT_OVERFLOW` 审计记录并保留精确非空遥测与 `uint128` `actual_cost`，同时持久化跨窗口全局准入停机状态以在跨窗口滚动后阻断所有后续准入（直至运维人员显式恢复），历史关闭窗口债务不可变保留）；重复终态结算为幂等 no-op 且所有窗口账本不变；精确 `uint128` 逐窗口守恒等式（`u128(window_budget_spent) + window_overrun_debt == total_committed_actual_u128 + total_forfeited_closed_reservation_u128 + total_active_reserved_u128`）零饱和丢失、零重复计费成立且输出完整 §2 台账字段。 |
| `GATE-AC-02` | Phase-A 词表锁定与 Phase-B 跨文档同步检查（`SYNCED` —— `ATTENTION-COST-001` §2.6、`data-flows` / `component-interactions` / `system-overview`、`preflight-matrix` / `activation-policy-engine` / `context-budget-and-sufficiency` / `adapter-capability-tiers` 及双语镜像全部同步） | 强制所有范围内架构、运行时、上下文与适配器规范文档（及受维护 EN/ZH-CN 双语镜像）中的规范风险/层级/保障/§2.6 台账词表完全一致。 |
| `GATE-MC-01` | 缺失证据或尝试变更时的 `SufficiencyReport` v2 生成 | 校验全部 7 类 `gap_taxonomy[]`、`[0.0, 1.0]` 臆测风险（不确定时为 `CRITICAL`）、`read_only_attestation == true`，并拒绝任何 Claim 变更或外部动作授权。 |
