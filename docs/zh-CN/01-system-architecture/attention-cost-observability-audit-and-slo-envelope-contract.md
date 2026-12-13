---
document_metadata:
  domain: "architecture"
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
        - "Issue #3661 (CM18-06)：注意力成本可观测性、Fail-Closed 审计与 SLO 信封契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3661（CM18-06）的纯架构规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "注意力成本遥测预算、Fail-Closed 审计日志状态机与 AU-5/SLO 信封契约"
    canonical_conflict_status: "None"
    normative_status: "Normative"
  bilingual_counterpart:
    source: "01-system-architecture/attention-cost-observability-audit-and-slo-envelope-contract.md"
    en: "docs/en/01-system-architecture/attention-cost-observability-audit-and-slo-envelope-contract.md"
    zh-CN: null
  steward: "Owner A（主责：系统架构）、Owner D、Owner E、Owner F、Owner G、Owner I"
---
# 注意力成本、可观测性审计与 SLO 包络契约（CM18-06）
- 源规范：[根级完整规范文档](../../../01-system-architecture/attention-cost-observability-audit-and-slo-envelope-contract.md)
- 源文件版本：484b3d5e85b2dc19da9faeb0656647e384535ce8
- 英文对应：[Attention-Cost, Observability Audit, and SLO Envelope Contract](../../en/01-system-architecture/attention-cost-observability-audit-and-slo-envelope-contract.md)
## 1. 范围、零重叠边界与不变量
- **Issue / 权责**：`#3661`（`CM18-06`, `QA-02, QA-03, QA-05`）；主责 `Owner A`，会签 `Owner C..I`。Stage 1 独立契约（`0 crates/**`，无新增不变量）。Stage 2 回链目标：`01-system-architecture/system-quality-attributes.md`、`component-interactions.md`、`ATTENTION-COST-001.en.md`、`ATTENTION-COST-001.zh-CN.md`。
- **零重叠与校准（`I-22`）**：评估语料（`QA-01/04/06`）委托 `CM16-06 (#3495)`，ONNX/重排延迟委托 `SR23-03 (#3602)`；对齐 `CM18-03 (#3658)` Tier 1 配额与 `CM16-02 (#3491)` 四态 GPU 迟滞。绑定 `I-07, I-13, I-19, I-20, I-22, I-23, I-24`；未校准阈值 MUST 标注 `[TO_VALIDATE]`。
## 2. AttentionCostAndContextDistractionBudgetV1（`I-07`, `I-19`, `I-22`）
1. **预算解耦**：上下文组装 MUST NOT 直接将 `model_declared_window_tokens` 用作记忆注入上限；须声明 `effective_attention_budget_tokens [TO_VALIDATE]`、`effective_ratio_cap [TO_VALIDATE]`、`memory_injection_share_cap [TO_VALIDATE]`、`max_injected_items [TO_VALIDATE]`。
2. **干扰控制**：`position_layout_policy: EDGE_ANCHORED | CHRONOLOGICAL_BOUNDED`、`semantic_distractor_density`（`warn_threshold [TO_VALIDATE]`、`hard_cap_threshold [TO_VALIDATE]`）、`marginal_utility_floor [TO_VALIDATE]`、`coherence_trap_guard: true`。
3. **溢出阶梯**：严禁静默截断关键约束；MUST 依序执行：`1) DEDUP_AND_PRUNE_LOW_UTILITY -> 2) COMPRESS_EPISODIC_TO_SUMMARY（I-19 溯源）-> 3) EVICT_MIDDLE_BAND_NON_CRITICAL -> 4) HARD_REJECT_OR_EXPLICIT_TRUNCATION_MARKER（degraded=true, evicted_count）`。
## 3. ObservabilityOutageAuditFailureModeMatrixV1（`I-13`, `I-20`）
1. **分类**：**`AUDIT_FAIL_CLOSED`**（5 类，严禁静默丢失）：`FORGET_AND_FORGET_FENCE_MUTATION`、`AUTHZ_POLICY_AND_TENANT_ISOLATION_CHANGE`、`APPLIED_CONTEXT_COMMIT_AND_PROVENANCE_SEAL`、`MEMORY_CONFLICT_RESOLUTION_AND_MANUAL_OVERRIDE`、`PRIVILEGED_ADMIN_AND_EXPORT_ACTION`。**`TELEMETRY_FAIL_OPEN`**（4 类，MUST NOT 引发读路径雪崩）：`RECALL_AND_CONTEXT_READ_LATENCY_HISTOGRAMS`、`CACHE_HIT_RATIO_AND_THROUGHPUT_COUNTERS`、`DISTRIBUTED_DEBUG_TRACES_AND_VERBOSE_SPANS`、`BACKGROUND_COMPILER_PROGRESS_METRICS`。
2. **本地加密审计日志状态机**：`NORMAL -> LOCAL_WAL_BUFFERING -> BUFFER_HIGH_WATERMARK_ALERT -> AUDIT_FAIL_CLOSED_MUTATION_HALT`。参数：`max_buffer_bytes [TO_VALIDATE]`、`max_buffer_duration_sec [TO_VALIDATE]`、`0.0 < low_watermark_ratio [TO_VALIDATE] < high_watermark_ratio [TO_VALIDATE] < 1.0`，`byte_ratio = buffered_bytes / max_buffer_bytes`，`age_ratio = oldest_unflushed_age_sec / max_buffer_duration_sec`。
| 状态迁移 | 守卫条件 | 强制效果 |
|---|---|---|
| `NORMAL -> LOCAL_WAL_BUFFERING` | 任一 `AUDIT_FAIL_CLOSED` 记录遇汇不可用或超时 | 持久化追加刷盘至本地加密审计日志；触发实时告警（`AU-5(2)`）。 |
| `LOCAL_WAL_BUFFERING -> BUFFER_HIGH_WATERMARK_ALERT` | `byte_ratio >= high_watermark_ratio` 或 `age_ratio >= high_watermark_ratio` | 触发 `AU-5(1)` 容量告警与 `AU-5(2)` 实时告警；继续本地写入。 |
| `BUFFER_HIGH_WATERMARK_ALERT -> AUDIT_FAIL_CLOSED_MUTATION_HALT`（或任意态遇刷盘 I/O 失败） | `buffered_bytes >= max_buffer_bytes` 或 `oldest_unflushed_age_sec >= max_buffer_duration_sec` 或刷盘失败 | `AU-5(4)` 部分停机：仅阻断 5 类 `AUDIT_FAIL_CLOSED` 变更（`ERR_SYS_QA_AUDIT_WAL_OVERFLOW` / `ERR_SYS_QA_AUDIT_BACKEND_UNAVAILABLE_FAIL_CLOSED`）；授权只读 Recall 可继续（`observability_degraded=true`）。 |
| `AUDIT_FAIL_CLOSED_MUTATION_HALT -> BUFFER_HIGH_WATERMARK_ALERT` | 审计汇恢复且重放确认 `buffered_bytes < max_buffer_bytes` 且 `oldest_unflushed_age_sec < max_buffer_duration_sec` 且可写 | 非终态恢复：确认排空至硬上限以下后解除变更停机。 |
| `BUFFER_HIGH_WATERMARK_ALERT -> LOCAL_WAL_BUFFERING` | `byte_ratio <= low_watermark_ratio` 且 `age_ratio <= low_watermark_ratio` | 清除高水位告警（迟滞防抖）。 |
| `LOCAL_WAL_BUFFERING -> NORMAL` | 审计汇恢复且 `buffered_bytes == 0` | 恢复直写审计汇；清除 `observability_degraded`。 |
3. **NIST SP 800-53 Rev. 5 `AU-5(1)/(2)/(4)` 规范映射**：
| 控制项 | 告警接收方 | 时限 | 触发条件与替代审计能力边界 |
|---|---|---|---|
| `AU-5(1)` 容量 | `Security/Governance On-Call`, `Platform SRE` | `au5_1_alert_timeframe_sec [TO_VALIDATE]` | `byte_ratio >= high_watermark_ratio [TO_VALIDATE]` 或 `age_ratio >= high_watermark_ratio [TO_VALIDATE]`。 |
| `AU-5(2)` 实时告警 | `Security/Governance On-Call`, `Platform SRE` | `au5_2_realtime_alert_sec [TO_VALIDATE]` | (1) 审计汇中断/超时、(2) 触及高水位、(3) 硬上限溢出（`ERR_SYS_QA_AUDIT_WAL_OVERFLOW`）、(4) 本地刷盘 I/O 失败（`ERR_SYS_QA_AUDIT_BACKEND_UNAVAILABLE_FAIL_CLOSED`）。 |
| `AU-5(4)` 失败动作 | `Security/Governance On-Call`, `Platform SRE` | 触发即生效（`0` 静默丢弃） | 部分停机（`AUDIT_FAIL_CLOSED_MUTATION_HALT`；只读 Recall 带 `observability_degraded=true`）。替代能力：严格低于硬上限的活跃加密本地日志（`LOCAL_WAL_BUFFERING`/`BUFFER_HIGH_WATERMARK_ALERT`）；溢出或刷盘失败即丧失替代能力，MUST 立即失败封闭停机。 |
## 4. HardwareProfiledSloRtoRpoEnvelopeV1（`I-22`, `QA-02`, `QA-03`, `QA-05`）
- **三类画像**：`TIER_LOCAL_CPU_ONLY`、`TIER_LOCAL_GPU_12_16GB`（对齐 `HW-LOCAL-12G/16G`、`CM18-03`、`CM16-02 (#3491)`、`foreground_reserved_vram_gib [TO_VALIDATE]`、`background_compiler_vram_cap_gib [TO_VALIDATE]`、`FOREGROUND_STRICT_PRIORITY_YIELD`、进程级 OOM 隔离）、`TIER_SERVER_DEDICATED`。均声明 `p50/p95/p99 [TO_VALIDATE]`、`RTO/RPO/MTD [TO_VALIDATE]`、`audit_availability_slo [TO_VALIDATE]`。
- **声明纪律**：`require_profile_id_for_any_slo_claim: true`、`forbid_unmeasured_numeric_assertion: true`（无 `system-quality-attributes.md` §4.1 基准报告不得省略 `[TO_VALIDATE]`）。
## 5. 规范性失败封闭错误码（`ERR_SYS_QA_*`）
- `ERR_SYS_QA_ATTENTION_BUDGET_EXCEEDED`：四步溢出阶梯后仍超 `effective_attention_budget_tokens`。
- `ERR_SYS_QA_DISTRACTION_PENALTY_DEGRADED`：`semantic_distractor_density` 或 `coherence_trap_guard` 触发降级。
- `ERR_SYS_QA_AUDIT_BACKEND_UNAVAILABLE_FAIL_CLOSED`：审计汇不可用且本地日志无法接收 `AUDIT_FAIL_CLOSED` 记录。
- `ERR_SYS_QA_AUDIT_WAL_OVERFLOW`：本地日志触及 `max_buffer_bytes`/`max_buffer_duration_sec` 进入 `AUDIT_FAIL_CLOSED_MUTATION_HALT`。
- `ERR_SYS_QA_SLO_PROFILE_UNDECLARED`：SLO/RTO/RPO/MTD 或延迟声明缺 `profile_id`。
- `ERR_SYS_QA_VRAM_QUOTA_PREEMPTED`：后台 Owner E 编译因 `FOREGROUND_STRICT_PRIORITY_YIELD` 或显存上限让出/被抢占。
## 6. 可证伪验证门禁（`GATE-CM18-06-01..06`）
- `GATE-CM18-06-01`：显式委托 `CM16-06 (#3495)` 与 `SR23-03 (#3602)`，零重叠、`0 crates/**`。
- `GATE-CM18-06-02`：任何未引用基准报告的延迟/预算/RTO/RPO/MTD/SLO/告警/显存省略 `[TO_VALIDATE]` 即失败（`I-22`）。
- `GATE-CM18-06-03`：5 类 `AUDIT_FAIL_CLOSED` + 4 类 `TELEMETRY_FAIL_OPEN` 绑定、4 态日志迁移/迟滞与完整 `AU-5(1)/(2)/(4)` 映射（`I-13`/`I-20`）。
- `GATE-CM18-06-04`：有效预算与 `model_declared_window_tokens` 解耦、`EDGE_ANCHORED`/`CHRONOLOGICAL_BOUNDED`、`coherence_trap_guard: true`、四步溢出阶梯、禁止静默截断（`I-07`/`I-19`）。
- `GATE-CM18-06-05`：Stage 2 覆盖全部 4 份目标文档、Owner A–I 合法、零未声明不变量。
- `GATE-CM18-06-06`：根文档、`docs/en/`、`docs/zh-CN/` 100% 对齐（`I-23`/`I-24`）。
## 7. 外部权威标准参考
- [Liu et al. (TACL 2024) — Lost in the Middle](https://aclanthology.org/2024.tacl-1.9/) | [Hsieh et al. (COLM 2024) — RULER](https://arxiv.org/abs/2404.06654) | [Modarressi et al. (ICML 2025) — NoLiMa](https://arxiv.org/abs/2502.05167) | [Chroma (2025) — Context Rot](https://www.trychroma.com/research/context-rot) | [NIST SP 800-53 Rev. 5 (AU-5)](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) | [Google SRE Book — SLOs](https://sre.google/sre-book/service-level-objectives/) | [NIST SP 800-34 Rev. 1](https://csrc.nist.gov/pubs/sp/800/34/r1/upd1/final)
