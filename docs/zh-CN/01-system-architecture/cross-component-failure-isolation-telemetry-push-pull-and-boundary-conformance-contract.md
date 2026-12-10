# 跨组件 7 轴故障隔离、Push-First/有界 Pull 遥测与 A-DEV-01 边界一致性契约（CM19-06）

- 源规范：[`01-system-architecture/cross-component-failure-isolation-telemetry-push-pull-and-boundary-conformance-contract.md`](../../../01-system-architecture/cross-component-failure-isolation-telemetry-push-pull-and-boundary-conformance-contract.md)
- 源版本：ed4848233a01312bbdfcbe77869c37ad381685f1

## 1. 范围、非重叠边界与不变量
- **关联 Issue / 赛道**：`#3766`（`CM19-06`，Owner A 主责；Owner C/D/E/F/G/H/I 会签）。
- **Stage 1 范围**：形式化 `system-boundaries.md §6`（`SB-03`）Push-First + 有界 Pull/Heartbeat 遥测活性、`§9` 7 轴故障隔离与非伪造矩阵，以及 `§10` + `A-DEV-01` 声明式边界验收一致性向量（`BA-01..BA-09`）。
- **显式非重叠边界**：不重复 `CM16-05`（`#3494`）、`CM16-06`（`#3495`）或 `CM18-06`（`#3661`）。Stage 2 回链更新 `01-system-architecture/system-boundaries.md`、`01-system-architecture/system-overview.md` 与 `01-system-architecture/component-interactions.md`。
- **约束不变量**：`I-01`、`I-03`、`I-06`、`I-07`、`I-10`、`I-12`、`I-13`、`I-15`、`I-16`、`I-17`、`I-18`、`I-22`、`I-23`、`I-24`。
- **校准规则**：所有拉取速率、突发、退避、心跳间隔/超时与最大载荷字节上限均标注 `[TO_VALIDATE]`（`I-22`）。

## 2. `BoundedTelemetryPushPullLivenessContract`（闭合 `§6` 与 `SB-03`）
1. **Push-First 主通道与严格有界次通道**：
   - 主通道为 `push_first`；次通道 `bounded_pull_and_heartbeat` 仅限 `liveness_probe`、`sequence_gap_reconciliation` 与 `reconnect_applied_version_sync`，受 `max_pull_rate_per_min [TO_VALIDATE]`、`pull_burst_limit [TO_VALIDATE]`、`heartbeat_timeout_ms [TO_VALIDATE]` 与 `max_pull_payload_bytes [TO_VALIDATE]` 约束。
2. **字段白名单与防内省黑名单**：
   - 强制执行 `allowed_pull_fields[]` 与 `forbidden_introspection_fields[]`（明禁 `hidden_chain_of_thought`、`raw_reasoning_tokens`、`private_agent_heap`、`raw_model_kv_cache`、`secret_credentials_or_tokens`）；命中越权字段即刻 Fail-Closed（`ERR_CM19_06_INTROSPECTION_FORBIDDEN`）。
3. **单调流序与超时状态**：
   - 严格单调 `stream_seq`：乱序旧包标 `OUT_OF_ORDER_IGNORED` 且不覆盖新态，缺口标 `GAP_INCOMPLETE`，超时显式暴露 `HEARTBEAT_STALE` / `ENVIRONMENT_OBSERVATION_STALE`。

## 3. `SevenAxisFailureIsolationMatrixContract`（闭合 `§9`）
- 结构化覆盖全部 7 轴（`AXIS-01-LLM`、`AXIS-02-COMPILER`、`AXIS-03-INDEX-CACHE`、`AXIS-04-AGENT-ADAPTER`、`AXIS-05-ENV-ADAPTER`、`AXIS-06-SKILL-LIBRARY`、`AXIS-07-GOVERNANCE`），明确各轴 `owner`、`allowed_degradation`、`forbidden_cascade`、`non_fabrication_invariant` 与 `fail_closed_mandatory`：
  - `AXIS-01-LLM` / `AXIS-02-COMPILER`：故障时同步 Event Ingress 持久化 100% 不受阻塞且零已接受事件丢失。
  - `AXIS-03-INDEX-CACHE`：滞后于 `ForgetFence` 或 `PermissionEpoch` 时强制 Fail-Closed。
  - `AXIS-04-AGENT-ADAPTER` / `AXIS-05-ENV-ADAPTER`：断连后显式暴露 `ENVIRONMENT_OBSERVATION_STALE` 且零虚构新鲜环境态；`live_freshness_required=true` 强制返回 `ERR_CM19_06_ENV_STATE_STALE`。
  - `AXIS-06-SKILL-LIBRARY`：宕机严禁级联拖垮 Canonical Read/Write 与 Retrieval（`I-01`/`I-03`）。
  - `AXIS-07-GOVERNANCE`：强制 `fail_closed_mandatory: true` 且 `allowed_degradation: []`（`ERR_CM19_06_GOVERNANCE_FAIL_CLOSED`）。

## 4. `BoundaryAcceptanceAndADEV01ConformanceContract`（`BA-01..BA-09`）
- 声明式正/负向一致性向量 `BA-01..BA-09` 1-to-1 覆盖 `system-boundaries.md §10 #1–#9`（直写 Canonical 拒绝、前瞻不升格结果、`I-12` 数据不提权、多环境隔离、Context 编辑不改 Canonical、`Applied` 需显式 ACK、Skill 非执行边界、Governance Fail-Closed、LLM/Compiler 故障不阻塞 Event 持久化），将规范层 `A-DEV-01` 责任矩阵在 Owner `A–I` 间闭环（物理模块符号映射留由 `A-OPEN-01` 实现阶段追踪）。

## 5. Fail-Closed 错误码与可证伪验收门禁
- **核心错误码**：`ERR_CM19_06_INTROSPECTION_FORBIDDEN`、`ERR_CM19_06_PULL_RATE_LIMIT_EXCEEDED`、`ERR_CM19_06_ENV_STATE_STALE`、`ERR_CM19_06_DIRECT_CANONICAL_WRITE_DENIED`、`ERR_CM19_06_PROSPECTIVE_PROMOTION_DENIED`、`ERR_CM19_06_UNTRUSTED_DATA_ELEVATION`、`ERR_CM19_06_ENV_ISOLATION_VIOLATION`、`ERR_CM19_06_GOVERNANCE_FAIL_CLOSED`。
- **验收门禁**：
  - `GATE-CM19-06-01`：请求黑名单/非白名单内省字段或超 `max_pull_rate_per_min` 100% 触发 Fail-Closed 拒绝与审计记录。
  - `GATE-CM19-06-02`：混沌切断 LLM 与 Memory Compiler 时，同步 Event Ingress 持久化接受率 100% 不受阻塞且零已接受事件丢失。
  - `GATE-CM19-06-03`：Environment Adapter 断连超 `heartbeat_timeout_ms` 时 100% 暴露 `ENVIRONMENT_OBSERVATION_STALE` 且零虚构新鲜态；`live_freshness_required=true` 100% 返回 `ERR_CM19_06_ENV_STATE_STALE`。
  - `GATE-CM19-06-04`：Skill Library 宕机时 Canonical Read/Write 与 Retrieval 100% 可用且零自动技能执行；Governance 宕机时受保护操作 100% Fail-Closed。
  - `GATE-CM19-06-05`：`BA-01..BA-09` 全部 9 组边界验收正/负向向量 100% 通过且与 Owner `A–I` 映射零偏差。
  - `GATE-CM19-06-06`：双语 `docs/{en,zh-CN}/` 镜像满足 `I-23`/`I-24`，速率/心跳阈值均标 `[TO_VALIDATE]`（`I-22`）。
