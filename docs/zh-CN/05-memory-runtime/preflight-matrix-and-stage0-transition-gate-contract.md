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
        - "Issue #3201 Part A (COG-20261209-05: 4x3 preflight matrix GATE-PF-01, Stage-0 transition throttling GATE-PF-02)"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-architecture normative contract convergence for #3201 Part A on release/2026-12-11; downstream Rust implementation and conformance tests remain unexecuted."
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
    canonical_scope: "Runtime convergence SSOT for orthogonal 4x3 preflight decision matrix and Stage-0 zero-LLM transition throttling gate (#3201 Part A)"
    canonical_scope_id: "memory-runtime/preflight-matrix-stage0-transition-gate"
    canonical_scope_keywords:
      - "preflight-matrix"
      - "transition-throttling"
      - "stage0-gate"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "05-memory-runtime/preflight-matrix-and-stage0-transition-gate-contract.md"
    en: "docs/en/05-memory-runtime/preflight-matrix-and-stage0-transition-gate-contract.md"
    zh-CN: null
---
# 正交 4×3 预检决策矩阵与 Stage-0 转换门控契约
- 源规范：[规范性原文](../../../05-memory-runtime/preflight-matrix-and-stage0-transition-gate-contract.md)
- 源版本：be10746f6f3faf6e9532edf4908ce496d6334ca5
> **纯架构收敛 SSOT（`05-memory-runtime`，Owner F，`#3201` / `COG-20261209-05` Part A）。** 在 `release/2026-12-11` 上收敛 `GATE-PF-01` 与 `GATE-PF-02`。纯文档契约：对 `crates/**`、`scripts/ci/**` 与 `.github/workflows/**` 零修改。
## 1. 权威边界与阶段范围（`#3201` Part A）
- **Owner F（`05-memory-runtime`）** 拥有运行时预检强制执行与 Stage-0 转换节流；**Owner D（`03-memory-brain`）** 拥有 `ForgetFenceGeneration`；**Owner I（`09-security-governance`）** 拥有 `PermissionEpoch` 与显式策略/外部动作授权；**Owner H（`07-agent-integration` / `08-bmcp-protocol`）** 拥有 Adapter 能力层级认证（`adapter-capability-tiers.md`）。关联不变量：`I-05`、`I-07`、`I-14`、`I-20`、`I-23`、`I-24`。
- **拆分与阶段范围：** `#3201` Part A 覆盖 §2（`GATE-PF-01`）与 §3（`GATE-PF-02`）；配对 Part B（`05-memory-runtime/attention-cost-ledger-and-sufficiency-v2-contract.md`）覆盖 `ATTENTION-COST-001` §2.6（`GATE-AC-01`）与只读 `SufficiencyReport` v2（`GATE-MC-01`）。Phase-B 跨文档一致性同步（`GATE-AC-02`）已完整收敛至 `01-system-architecture/{ATTENTION-COST-001.{en,zh-CN},data-flows,component-interactions,system-overview}.md`、`05-memory-runtime/activation-policy-engine.md`、`06-memory-context/context-budget-and-sufficiency.md` 与 `07-agent-integration/adapter-capability-tiers.{md,zh-CN.md}`（及受维护双语镜像）；完整闭合 `#3201` 仍需下游可执行验收（`NOT RUN`）。
## 2. 正交 4×3 预检决策矩阵（`#3201` / `GATE-PF-01`）
动作风险与 Adapter 能力层级为**严格正交双轴**。当 `action_risk_class`、`adapter_tier`、能力证据或 `enforcement_guarantee` 缺失、非法或未知时，严禁任何默认放行（default-allow）行为。
### 2.1 独立正交轴
- **`action_risk_class`（4 个枚举值）：** `Read-Only-Internal`、`Reversible-Local`、`Policy-Sensitive`、`Irreversible-External`。
- **`adapter_tier`（3 个层级 + 旁路子态）：** `Tier-1`（完整推理边界）、`Tier-2`（`controlled_hook` 与 `bypassed`）、`Tier-3`（事件与主动召回）。
- **`enforcement_guarantee`（封闭枚举）：** `FULL_BOUNDARY`、`CONTROLLED_HOOK_ONLY`、`ADVISORY_ONLY`、`NONE`。
### 2.2 穷举 12 单元格 + 旁路/未知预检矩阵

| `action_risk_class` | `adapter_tier` | 必需预检项 | 允许执行范围 | `enforcement_guarantee` | 失败/禁止时的失败关闭结果 |
|---|---|---|---|---|---|
| `Read-Only-Internal` | `Tier-1` | Scope + `PermissionEpoch` + `ForgetFence` | 在完整边界证明下放行 | `FULL_BOUNDARY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Read-Only-Internal` | `Tier-2`（`controlled_hook`） | Scope + `PermissionEpoch` + `ForgetFence` + 钩子证明 | 仅在受控钩子上放行 | `CONTROLLED_HOOK_ONLY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Read-Only-Internal` | `Tier-3` | Scope + `PermissionEpoch` + `ForgetFence` | 仅作为纯数据主动召回响应放行 | `ADVISORY_ONLY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Reversible-Local` | `Tier-1` | Scope + `PermissionEpoch` + `ForgetFence` + 回滚句柄 | 在完整边界证明下放行 | `FULL_BOUNDARY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Reversible-Local` | `Tier-2`（`controlled_hook`） | Scope + `PermissionEpoch` + `ForgetFence` + 钩子证明 + 回滚句柄 | 仅在受控钩子上放行 | `CONTROLLED_HOOK_ONLY` | `FAIL_CLOSED_UNSUPPORTED`（钩子未验证时） / `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Reversible-Local` | `Tier-3` | Scope + `PermissionEpoch` + `ForgetFence` | 仅放行建议性提案（禁止主动变更） | `ADVISORY_ONLY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Policy-Sensitive` | `Tier-1` | Scope + I 显式策略授权 + `PermissionEpoch` + `ForgetFence` + 边界证明 | 严格在已证明的 Tier-1 边界内放行 | `FULL_BOUNDARY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Policy-Sensitive` | `Tier-2`（`controlled_hook`） | Scope + I 显式策略授权 + `PermissionEpoch` + `ForgetFence` + 已核验非旁路钩子证明 | 仅在非旁路钩子证明通过时放行 | `CONTROLLED_HOOK_ONLY` | `FAIL_CLOSED_UNSUPPORTED`（旁路或缺少证明） / `FAIL_CLOSED_POLICY_DENIED`（Scope、I 授权或 `PermissionEpoch` 失败） / `STALE_FENCE`（`ForgetFence` 过期或不可验证） |
| `Policy-Sensitive` | `Tier-3` | 预检阶段无条件拒绝 | **PROHIBITED** | `NONE` | `FAIL_CLOSED_UNSUPPORTED` |
| `Irreversible-External` | `Tier-1` | Scope + I 显式授权 + `PermissionEpoch` + `ForgetFence` + 幂等键 + 完整边界证明 | 严格在已证明的 Tier-1 边界内放行 | `FULL_BOUNDARY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Irreversible-External` | `Tier-2`（`controlled_hook`） | Scope + I 显式授权 + `PermissionEpoch` + `ForgetFence` + 幂等键 + 已核验非旁路钩子证明 | 仅在非旁路钩子证明通过时放行 | `CONTROLLED_HOOK_ONLY` | `FAIL_CLOSED_UNSUPPORTED`（旁路或缺少证明） / `FAIL_CLOSED_POLICY_DENIED`（Scope、I 授权、`PermissionEpoch` 或幂等键失败） / `STALE_FENCE`（`ForgetFence` 过期或不可验证） |
| `Irreversible-External` | `Tier-3` | 预检阶段无条件拒绝 | **PROHIBITED** | `NONE` | `FAIL_CLOSED_UNSUPPORTED` |
| `Read-Only-Internal` | `Tier-2`（`bypassed`） | Scope + `PermissionEpoch` + `ForgetFence` + 旁路检测 | 允许作为建议性/纯数据读取（无钩子强制边界） | `ADVISORY_ONLY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Reversible-Local` | `Tier-2`（`bypassed`） | 检测到旁路或缺少钩子覆盖证明 | **PROHIBITED**（旁路钩子上禁止未验证的本地变更） | `NONE` | `FAIL_CLOSED_UNSUPPORTED` |
| `Policy-Sensitive` 或 `Irreversible-External` | `Tier-2`（`bypassed`） | 检测到旁路或缺少钩子覆盖证明 | **PROHIBITED** | `NONE` | `FAIL_CLOSED_UNSUPPORTED` |
| 任意（或 `Unknown`） | `Unknown` / 缺少能力或保障 | 失败关闭能力校验 | **PROHIBITED**（零默认放行） | `NONE` | `FAIL_CLOSED_UNKNOWN_CAPABILITY` |

## 3. Stage-0 零 LLM 五类状态转换门控与三层退避台账（`#3201` / `GATE-PF-02`）
在调用任何 LLM 或高成本检索/规划工作之前，所有运行时状态转换 **MUST** 先经过确定性 **Stage-0 零 LLM 转换门控**（Stage-0 内允许 `0` 次 LLM 调用）。
### 3.1 五类确定性状态转换分类

| 类别 | 确定性准入规则 | LLM 调用 | 必需动作 |
|---|---|---|---|
| `NO_OP_EQUIVALENT` | 在未变更的 Owner D `ForgetFenceGeneration` 与未变更的 Owner I `PermissionEpoch`（独立强类型命名空间）下 `requested_state_digest == prior_state_digest` | `0`（禁止） | 幂等丢弃；记录 `DECISION_DROPPED_NOOP`。 |
| `FAST_PATH_DETERMINISTIC` | 满足全部硬门控的机械/元数据转换（如缓存驱逐、心跳、水位线游标更新） | `0`（禁止） | 确定性执行，不消耗慢路径预算。 |
| `BOUNDED_THROTTLED` | 原则上合法，但键当前处于活跃 `rejection_backoff` 或 `slow_path_band` 冷却窗口内 | `0`（禁止） | 携带确定性 `next_eligible_utc` 延迟/拒绝；返回 `TRANSITION_THROTTLED`。 |
| `SLOW_PATH_ELIGIBLE` | 通过全部硬门控、未退役、未处于拒绝退避且 `slow_path_band` 令牌可用的实质状态增量 | 仅允许下游调用 | 准入有界慢路径；计入 `ATTENTION-COST-001` §2.6 台账。 |
| `HARD_REJECT_TERMINAL` | 违反 `one_shot_retirement`、4×3 预检、Fence/Permission 不变量或状态格式非法 | `0`（禁止） | 失败关闭拒绝；更新台账；返回 `TRANSITION_HARD_REJECTED`。 |

### 3.2 三层显式退避机制与确定性配置
**配置权威来源（Owner F 运行时策略配置）：** 退避参数在每个会话中冻结于不可变的 Owner F 运行时策略快照。缺失、非法或越界配置 **MUST** 以 `HARD_REJECT_TERMINAL`（`reason_code: INVALID_THROTTLE_CONFIG`）失败关闭：
- `base_backoff_ms`：默认 `500`，允许范围 `[100, 10000]`
- `max_backoff_ms`：默认 `60000`，允许范围 `[base_backoff_ms, 300000]`
- `expiry_ttl_ms`：默认 `300000`，允许范围 `[max_backoff_ms, 3600000]`
- `window_duration_ms`：默认 `60000`，允许范围 `[1000, 3600000]`
- `max_slow_path_per_window`：默认 `4`，允许范围 `[1, 64]`
- `max_concurrent_slow_path`：默认 `1`，允许范围 `[1, 8]`
- `slow_path_lease_ttl_ms`：默认 `30000`，允许范围 `[1000, 300000]`

1. **`one_shot_retirement`：** 通过持久化权威存储 `SessionOneShotRetirementRecord`，对跨所有 `task_id` 的会话全局键 `retirement_key = (tenant_id, session_id, transition_key)` 永久退役不可重复转换（同时 `TransitionThrottlingLedger` 继续作为按任务级 `ledger_key = (tenant_id, session_id, task_id, transition_key)` 键控的审计与节流台账）。在准入任何不可重复转换前，Stage-0 **MUST** 在会话线性化点对 `SessionOneShotRetirementRecord(tenant_id, session_id, transition_key)` 执行原子会话级认领/比较并交换（唯一键插入或基于 `retirement_version` 的 `CAS`）。若已存在活跃（`CLAIMED_IN_FLIGHT` 或 `RETIRED`）记录，或另一并发任务赢得原子认领，则失败方或后续尝试 **MUST** 归类为 `HARD_REJECT_TERMINAL`（`reason_code: ONE_SHOT_TRANSITION_RETIRED`，`next_eligible_utc = null`）且零下游执行；若全局退役存储不可用或不可验证，Stage-0 **MUST** 以 `HARD_REJECT_TERMINAL`（`reason_code: ONE_SHOT_RETIREMENT_STORE_UNAVAILABLE`）失败关闭。依据 `03-memory-brain/forget-fence-operation-and-publication-gate.md` 与 `09-security-governance/principal-actor-and-authorization-contract.md`，`PermissionEpoch`（Owner I）与 `ForgetFenceGeneration`（Owner D）属于独立强类型命名空间，**MUST NEVER** 合并为标量、互相数值比较或替代。
2. **`rejection_backoff`：** 所有 Stage-0 时间戳（`evaluated_at_utc`、`last_rejection_utc`、`window_start_utc`、`next_eligible_utc`）均为毫秒精度 UTC RFC-3339 时刻，算术运算一律通过双射映射为整数 **Unix 纪元毫秒（`int64`，UTC 纪元 `1970-01-01T00:00:00.000Z`）** 执行（`to_epoch_ms` / `from_epoch_ms`）；`attempt_count`、`consecutive_rejections` 与 `slow_path_window_count` 均使用 `saturating_add(1)` 递增（永不回绕为 `0`）。对连续拒绝（`consecutive_rejections >= 1`）施加防溢出饱和指数冷却：`shift = min(consecutive_rejections - 1, 31)`、`backoff_ms = u64(min(u128(max_backoff_ms), u128(base_backoff_ms) << shift))`，且 `next_eligible_utc = from_epoch_ms(to_epoch_ms(last_rejection_utc) + backoff_ms)`。当 `to_epoch_ms(evaluated_at_utc) < to_epoch_ms(next_eligible_utc)` 时，尝试 **MUST** 以零 LLM 调用归类为 `BOUNDED_THROTTLED`。
3. **`slow_path_band`：** 按 `(session_id, task_id, window_duration_ms)` 施加确定性滚动窗口准入上限（`max_slow_path_per_window` 与 `max_concurrent_slow_path`），其中 `window_start_ms = (to_epoch_ms(evaluated_at_utc) // window_duration_ms) * window_duration_ms`（整数向下整除）且 `window_start_utc = from_epoch_ms(window_start_ms)`。窗口计数溢出时置 `next_eligible_utc = from_epoch_ms(window_start_ms + window_duration_ms)`；并发上限溢出时置 `next_eligible_utc = from_epoch_ms(to_epoch_ms(evaluated_at_utc) + base_backoff_ms)`。并发准入 **MUST** 在 `(session_id, task_id, window_duration_ms)` 维度经由单一线性化点（串行化作用域锁或原子 CAS）原子预留携带作用域单调递增 `lease_fencing_token`（`uint64`）的槽位租约（`reservation_id`、`owner_worker_id`、`lease_fencing_token`、`acquired_at_utc`、`lease_expires_utc = from_epoch_ms(to_epoch_ms(acquired_at_utc) + slow_path_lease_ttl_ms)`），仅允许在未过期（`to_epoch_ms(evaluated_at_utc) < to_epoch_ms(lease_expires_utc)`）且 `(reservation_id, owner_worker_id, lease_fencing_token)` 匹配时执行归属校验续租，执行归属校验的幂等释放且严禁计数下溢，并在 `to_epoch_ms(evaluated_at_utc) >= to_epoch_ms(lease_expires_utc)` 时原子回收崩溃或遗弃 Worker 的过期租约（吊销被回收的 `lease_fencing_token`、向超时 Worker 发送协作取消信号并发出 `SLOW_PATH_LEASE_RECLAIMED`）。每次下游慢路径派发与终态提交 **MUST** 在线性化点校验当前活跃且未过期的 `(reservation_id, owner_worker_id, lease_fencing_token)`；任何携带已回收、已过期或已过时 `lease_fencing_token` 的恢复/过期 Worker **MUST** 以 `STALE_SLOW_PATH_LEASE_REJECTED` 失败关闭拒绝，且不产生任何下游副作用或计数变更。溢出尝试 **MUST** 归类为 `BOUNDED_THROTTLED`（触及预算上限时以 `ATTENTION_BUDGET_EXCEEDED` 失败关闭）。
### 3.3 转换节流台账 Schema 与确定性过期/重置规则
每次 Stage-0 评估 **MUST** 记录或更新包含以下必需字段的 `TransitionThrottlingLedger` 条目：
- `ledger_key`：规范元组 `(tenant_id, session_id, task_id, transition_key)`；`prior_state` / `requested_state`：强类型状态枚举与规范摘要
- `transition_class`：§3.1 中五类之一；`reason_code`：确定性 `SCREAMING_SNAKE_CASE` 原因码
- `attempt_count`（uint64）、`consecutive_rejections`（uint32）、`slow_path_window_count`（uint32）、`active_slow_path_count`（uint32）、`active_reservations[]`（`reservation_id`、`owner_worker_id`、`lease_fencing_token`、`acquired_at_utc`、`lease_expires_utc`）、`last_reclaimed_fencing_token`（uint64）；`window_start_utc`（RFC-3339）、`window_duration_ms`（uint64）、`last_rejection_utc`（RFC-3339 或 `null`）、`next_eligible_utc`（RFC-3339 或 `null`）
- `decision`：`ADMIT_FAST` | `ADMIT_SLOW` | `DROP_NOOP` | `THROTTLE_DEFER` | `REJECT_TERMINAL`；`backoff_layer`：`NONE` | `ONE_SHOT_RETIREMENT` | `REJECTION_BACKOFF` | `SLOW_PATH_BAND`
- `retirement_trigger`：`POLICY_AUTH` | `FORGET_FENCE` | `TERMINAL_RULE` | `ONE_SHOT_COMPLETED` | `null`；`retired_at_permission_epoch`：Owner I `PermissionEpoch` 或 `null`（仅且必须在 `POLICY_AUTH` 时填充）；`retired_at_forget_fence_generation`：Owner D `ForgetFenceGeneration` 或 `null`（仅且必须在 `FORGET_FENCE` 时填充）；`audit_provenance_ref`：不可变请求/链路关联 ID
- 持久化权威 `SessionOneShotRetirementRecord`（唯一键 `retirement_key = (tenant_id, session_id, transition_key)`）：`state`（`CLAIMED_IN_FLIGHT` | `RETIRED` | `CLEARED`）、`retirement_version`（`uint64`，单调递增 CAS 版本）、`claimed_by_task_id`、`retirement_trigger`（`POLICY_AUTH` | `FORGET_FENCE` | `TERMINAL_RULE` | `ONE_SHOT_COMPLETED`）、`retired_at_permission_epoch`（Owner I `PermissionEpoch` 或 `null`，仅且必须在 `POLICY_AUTH` 时填充）、`retired_at_forget_fence_generation`（Owner D `ForgetFenceGeneration` 或 `null`，仅且必须在 `FORGET_FENCE` 时填充）、`retired_at_utc`（RFC-3339）、`cleared_at_utc`（RFC-3339 或 `null`）、`clearance_audit_ref`（不可变回执 ID 或 `null`）
**确定性过期与重置规则：**
- `rejection_backoff` 仅在一次经验证的 `ADMIT_FAST`/`ADMIT_SLOW` 成功后，或当 `to_epoch_ms(evaluated_at_utc) >= to_epoch_ms(last_rejection_utc) + expiry_ttl_ms` 且期间无新拒绝时重置 `consecutive_rejections = 0` 与 `last_rejection_utc = null`。
- `slow_path_band` 当 `to_epoch_ms(evaluated_at_utc) >= to_epoch_ms(window_start_utc) + window_duration_ms` 时确定性重置 `slow_path_window_count = 0`，并推进 `window_start_utc = from_epoch_ms((to_epoch_ms(evaluated_at_utc) // window_duration_ms) * window_duration_ms)`。
- `one_shot_retirement` **MUST NOT** 仅凭墙钟 TTL 过期，且无关纪元推进 **MUST NOT** 隐式清除退役。清除 **MUST** 基于 `retirement_version` 通过 `CAS` 原子更新 `SessionOneShotRetirementRecord`（`state -> CLEARED`，记录 `cleared_at_utc` 与 `clearance_audit_ref`），并在 `TransitionThrottlingLedger` 中写入对应任务级审计记录，严格满足对应 `retirement_trigger` 的分权威谓词：(a) `POLICY_AUTH` 仅在 Owner I 证明 `current_permission_epoch` 在受影响的 Owner I 策略域内严格替代 `retired_at_permission_epoch` 时清除；(b) `FORGET_FENCE` 仅在 Owner D 证明 `current_forget_fence_generation > retired_at_forget_fence_generation`（Owner D 命名空间内）时清除；(c) `TERMINAL_RULE` / `ONE_SHOT_COMPLETED`（或对 (a)/(b) 的人工覆盖）仅可通过依据 `I-13` 经 **Owner I 认证授权的运维重置**清除，必须校验 `retirement_key` 对应的精确 `(tenant_id, ScopeRef)` 并记录不可变审计回执（`clearance_audit_ref` / `audit_provenance_ref`、已认证主体 ID、原因）；未认证、越域或未审计重置均以 `HARD_REJECT_TERMINAL` 失败关闭。严禁跨命名空间纪元比较。
## 4. 可证伪验证矩阵（`GATE-PF-01`、`GATE-PF-02`）
> **执行状态（`Phase-A 纯文档`）：** `GATE-PF-01` 与 `GATE-PF-02` 的可执行测试在本 PR 中为 **`NOT RUN`**，仍为 `#3201` 闭合前的强制下游验收门禁。

| 向量 / 门禁 ID | 场景 / 输入 | 预期确定性结果 |
|---|---|---|
| `GATE-PF-01` | 全部 12 组 `(action_risk_class x adapter_tier)` + 旁路 Tier-2 + 未知能力 | 穷举矩阵一致；Tier-3 与旁路 Tier-2 对 `Policy-Sensitive` / `Irreversible-External` 返回 `FAIL_CLOSED_UNSUPPORTED` / `NONE`；旁路 Tier-2 对 `Reversible-Local` 亦返回 `FAIL_CLOSED_UNSUPPORTED` / `NONE`，对 `Read-Only-Internal` 降级为 `ADVISORY_ONLY`；Tier-2 `controlled_hook` 高风险操作（`Policy-Sensitive` / `Irreversible-External`）严格区分能力/钩子缺失（`FAIL_CLOSED_UNSUPPORTED`）、策略/Scope/纪元/幂等键拒绝（`FAIL_CLOSED_POLICY_DENIED`）与 Fence 失效（`STALE_FENCE`），三类失败均阻断执行；未知能力以 `FAIL_CLOSED_UNKNOWN_CAPABILITY` 失败关闭。 |
| `GATE-PF-02` | 覆盖 5 类 Stage-0 转换、顺序与并发跨任务一次性转换尝试及 3 层退避的重复转换 | Stage-0 内 `0` 次 LLM 调用；`one_shot_retirement` 强制执行会话全局 `SessionOneShotRetirementRecord` 原子 CAS（并发或顺序跨任务中至多一个任务可认领 `(tenant_id, session_id, transition_key)`，失败/后续任务以 `ONE_SHOT_TRANSITION_RETIRED` 失败关闭，存储不可用时失败关闭，且仅匹配分权威谓词或 Owner I 认证的 CAS 清除可解锁复用）；`rejection_backoff` 强制指数冷却；`slow_path_band` 限制窗口与并发准入、回收过期租约（`SLOW_PATH_LEASE_RECLAIMED`）、校验归属续租/取消，并对恢复的过期 Worker 以 `STALE_SLOW_PATH_LEASE_REJECTED` 失败关闭拒绝。 |
