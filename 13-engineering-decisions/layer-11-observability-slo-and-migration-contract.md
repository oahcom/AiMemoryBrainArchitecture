---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: decision-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate Layer-11 contract; Owner A-I ratification is not recorded."
    usage_status: Active
    modification_status: Modified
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
    canonical_scope: "英文文件是候选 Layer-11 可观测性、SLO 与迁移契约的内容权威源；治理状态仍为 Draft。"
    canonical_scope_id: null
    canonical_scope_keywords:
      - layer-11
      - observability
      - slo-degradation
      - phase-2-migration
      - rollback-boundary
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Layer-11 候选契约：可观测性、SLO、降级与迁移

- **双语镜像**：[`docs/en`](../docs/en/13-engineering-decisions/layer-11-observability-slo-and-migration-contract.md) / [`docs/zh-CN`](../docs/zh-CN/13-engineering-decisions/layer-11-observability-slo-and-migration-contract.md)

- **Issue**：#3111 · **状态**：Draft / Non-Canonical / Informative。
- **内容权威源**：本组契约仅以英文文件为内容权威源；中文文件是结构等价的翻译，不构成第二份规范。
- **治理边界**：Owner A 负责系统就绪协调；领域决策仍由 Owners B–I 按 `01-system-architecture/system-boundaries.md` §§16.3–16.4 裁决。本文件不宣称已获批准或已有运行时实现。

## 1. 范围与上位依据

本契约补齐贯穿 `04 → 03/10 → 05 → 06 → 07/08` 的 Layer-11 可观测性与演进约束，并覆盖 `02-domain-model/phase-2-domain-extension.md` 中的 Phase 2 模型。既有预算 `B1–B5` 与故障条件 `FC-01..FC-07` 仍由 `01-system-architecture/system-boundaries.md` §16 统一定义；本文件只规定其遥测、告警和迁移后果。本契约继续存放于 `13-engineering-decisions/`；提升至独立 Layer-11 目录必须另行授权治理变更。

## 2. 可观测性与安全不变量

### 2.1 关联键与游标阶段

每条事件、跨度与审计记录 MUST 携带 `trace_id`、`operation_id`、`layer_id`、`tenant_id`、`scope_id`、`permission_epoch`、`schema_user_version` 和 `cursor_stage`。`layer_id` 仅可取 `04|03|10|05|06|07|08|09`。

- 在 Owner D 规范提交之前，记录 MUST 使用 `PRE_CANONICAL`，且 `canonical_commit_cursor` 必须为空；通过 `trace_id` 与 `operation_id` 关联。严禁伪造游标，合规的提交前事件 MUST NOT 被标记为 `UNCORRELATED_VIOLATION`。
- 在规范提交时及之后，记录 MUST 使用 `POST_CANONICAL`、准确且非空的 Owner D 签发 `canonical_commit_cursor`，以及 `forget_fence_epoch`。阶段不匹配 MUST 标记为 `UNCORRELATED_VIOLATION`，并排除在合规验收证据之外。

### 2.2 审计持久性与脱敏

涉及 `ForgetFence`、`PermissionEpoch`、`RESTORE_FENCED` 和授权拒绝的安全审计项 MUST 在外部成功前完成防篡改持久化并带有单调序号。若接收端不可用、存储只读或哈希链校验失败，受影响的写入、遗忘、恢复与权限变更 MUST fail closed；MUST NOT 静默容忍审计丢失。

日志、指标、追踪和错误信息 MUST NOT 暴露已遗忘明文、内容摘录、向量/Token 特征、凭据、能力令牌、签名密钥、未授权的部分范围数据或跨租户载荷。指标标签 MUST 保持有限基数，且 MUST NOT 包含自由文本或用户内容；受保护对象仅可用加盐单向哈希或不透明 tombstone ID 表示。

## 3. SLO 预算与 Fail-Closed 降级

### 3.1 阈值类别

B1 持久化确认（`100%`，未确认写入为零）与 B4 Forget 暴露（`0`）属于零容忍不变量；任何超时或错误预算均 MUST NOT 放宽它们。B4 要求 Forget 控制面校验可达且通过；若不可达、失败、不完整或任何目标发生非零暴露，受影响读取、发布、上下文组装与恢复 MUST fail closed。其他位置配置的超时/滞后上限 MUST 显式、有限、可解析且严格为正。

### 3.2 B1–B5 运行映射

| 预算 | 信号与违约条件 | 必须执行的 Fail-Closed 动作 |
|---|---|---|
| B1 / FC-01 · Owner D | 缺少持久化回执或存在任何未确认写入。 | 拒绝写入；MUST NOT 确认仅缓存或未确认状态。 |
| B2 / FC-02–03 · Owner D | `max_snapshot_assembly_wait`（自收到请求起立即计时、早于排队/受理，且由 `01-system-architecture/system-boundaries.md` §15.7 排他治理）缺失/无效/非有限/非正/无界、超时届满，或缺少/无效的参与方集合、参与方身份、游标可比性或 §§15.6–15.8 要求的共同切面证明。 | 组装开始前拒绝无效上限；超时或参与方/切面证明缺失或无效时，MUST fail closed 且 MUST NOT 返回部分或拼接视图。 |
| B3 / FC-04 · Owner F | `max_watermark_lag` 缺失/无效/非有限/非正/无界、同分区且同权威谱系内实测水位滞后（索引消费者可见规范水位与 `IndexWatermark` 位置之间由 Owner D 签发的规范提交游标推进序号之整数差；提交前 Owner E 受理进度无 Owner D 游标，MUST 排除在 B3 滞后计算之外且 MUST NOT 伪造游标；规范化后的 Owner E 派生生产进度仅在 Owner D 提交并分配分区/权威本地游标后进入 B3 计账）超过 `max_watermark_lag`，或单向水位依赖（§16.5）遭破坏。 | 将索引标记为 `STALE`；拒绝新鲜度敏感读取或返回显式受限/降级结果，且 MUST NOT 将过期索引数据呈现为规范事实。Owner F 保持只读消费者身份，MUST NOT 回调、变更或阻断上游发布。 |
| B4 / FC-05 · Owner I | 暴露窗口不为零，或 Forget 控制面校验不可达、失败或不完整。 | 对受影响读取、发布、上下文组装与恢复执行 fail-closed；MUST NOT 绕过 `VerifiedReadAuthority`。 |
| B5 / FC-06–07 · Owner A | `max_recovery_convergence_duration`（单位毫秒，自节点恢复流程启动时计时，且以存储契约 §3.3 (A9-4) 为唯一计时起点权威）缺失/无效/非有限/非正/无界、证据完整率低于 100%、任一参与分区 cursor、Forget catch-up proof 或 pending-commit tri-state evidence 缺失、`UNKNOWN` / `UNKNOWN_RECONCILIATION` 未解决，或期限届满。 | 保持范围 `NON-READY`；UNKNOWN 状态 MUST NOT 视为恢复成功。仅当已持久隔离且所有读取、写入、索引、缓存、快照、投递及其他可见性路径均被阻断时，才可继续排除准入；否则持续 NON-READY，直至所有操作有确定终态且证据完整。 |

### 3.3 端到端 SLO 与错误预算

使用版本化 `slo_config_version` 与单一 30d 滚动窗口；所有具体有限正值阈值均由 Owners D/F/G/I 写入该版本化配置，本文件不臆造数值。写入提交指标 `e2e_write_commit_latency_ms` [ms] 按 p99 对照 `max_e2e_write_commit_p99_ms`，检索读取指标 `e2e_read_retrieval_latency_ms` [ms] 对照 `max_e2e_read_retrieval_p99_ms`，遗忘传播指标 `e2e_forget_propagation_latency_ms` [ms] 对照 `max_e2e_forget_propagation_p99_ms`；服务端 `server_error_ratio` [ratio] 对照 `max_e2e_error_ratio`，`error_budget_burn_rate` [x] 对照 `max_error_budget_burn_rate`。跟踪 `error_budget_burn_ratio`；耗尽判据严格为 `error_budget_burn_ratio >= 1.0`。配置缺失/无效，或任一延迟、服务端错误率、消耗速率或耗尽条件违约时，MUST 告警并冻结非安全发布。只有连续两个 30d 窗口均满足全部配置阈值后才允许恢复。错误预算 MUST NOT 削弱 B1 或 B4；B4 暴露始终为零容忍。

## 4. Phase 2 迁移与安全回滚

### 4.1 Schema 门禁

迁移 MUST 使用单调递增的 Schema 版本契约，并验证版本化迁移清单摘要。若 Schema 高于二进制支持范围、低于支持下限或校验和不匹配，MUST fail closed，且不得自动修复或重建 Schema。只有在 `02-domain-model/phase-2-domain-extension.md` §8 中的 `B-P2-XO-01`（Owner I 安全/Attestor 授权引用、Owner B 领域绑定及 Owner D 规范持久化确认）与 `B-P2-XO-02`（Owner D 与 Owner B 的规范提交、不可变修订、依赖登记及 Forget 语义）同时完成全部前置依赖、满足解除阻塞/退出条件、通过生成并核验针对精确约定契约版本/SHA 的不可伪造已验证引用以可证明地关闭 §9 `pending_i()`/`pending_d()` 占位窗口，并获得 Owner B/D/I 针对该版本/SHA 的显式签核后，Fact/FactRevision 才 MAY 进入生产切换。

### 4.2 回填与单路径切换

回填 MUST 确定性且可重放幂等，保留 `ForgetFence` 与 `PermissionEpoch`，并 MUST NOT 复活已遗忘数据。仅在 Schema 兼容性验证通过且 Owners B/D/G/H 联合启用后才启动有界 Dual-Read 窗口；其联合定义的上界为 `dual_read_cutoff_schema_version` 与有限正值 `max_dual_read_window_duration_ms`，版本化差异阈值键为 `max_dual_read_parity_drift`。任一时刻恰有一个权威读取路径和一个权威写入路径；次级路径只允许只读影子比较，MUST NOT 服务用户流量或确认写入。仅当全部回填记录及参与游标均已对账、约定的一致性摘要验证通过且不存在未解决对账工作时，才算对账完成。退出触发条件包括：全部 B1–B5 门禁正常且对账完成、达到 `dual_read_cutoff_schema_version`、差异超过 `max_dual_read_parity_drift`、超时或任一 B1–B5 门禁失败。仅当对账完成且全部 B1–B5 门禁正常时才算成功切换；若在切换完成前达到 `dual_read_cutoff_schema_version` 时对账未完成或任一门禁失败，或发生超时、差异超限或任一 B1–B5 失败，必须以 fail-closed 终止 Dual-Read 窗口、停止 Phase 2 写入，在按 §4.3 通过 Phase 1 兼容路径安全检查且不降低不可逆水位之前拒绝受影响读取，且不得延长或静默重启窗口。成功切换后，永久禁用兼容路由，旧路径 MUST NOT 再接收请求，任何旧路由请求 MUST 拒绝且不得回退。路由切换必须原子执行，任何门禁缺失均拒绝请求。

### 4.3 不可逆状态与回滚

`ForgetFence` 墓碑、`PermissionEpoch` 撤销和已提交审计锚点均不可逆。回滚 MUST NOT 降低这些水位，也不得重新暴露已遗忘数据或已撤销权限。在切换完成前发生门禁失败时，停止 Phase 2 写入，仅在 Phase 1 兼容路径通过安全检查且不降低不可逆水位后才可回切；成功切换后发生门禁失败时，受影响的 Phase 2 操作以 fail-closed 冻结，不得回退至已退役的 Phase 1 路径。快照恢复在独立防回滚验证及 Forget 重放证明暴露为零之前 MUST 保持 `RESTORE_FENCED`；否则范围持续为 `NON-READY`。

## 5. Fail-Closed 边界与非宣称

未知、不完整、不可验证或互相矛盾的证据均不代表成功：受影响操作或范围 MUST 保持拒绝 / `NON-READY`。本契约仍是 Draft 候选文件，不宣称已获 Owner A–I 批准，也不宣称已实现 Rust、持久化存储迁移或基准测试。中文对应文件仅翻译同一权威源，MUST NOT 被视为独立权威。
