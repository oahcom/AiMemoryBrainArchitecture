---
document_metadata:
  steward: "Architecture Governance"
  domain: agent-integration
  role: design-specification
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
      last_verification_note: null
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
    source: "07-agent-integration/telemetry-operational-bounds-otel-crosswalk-and-redaction-contract.md"
    en: "docs/en/07-agent-integration/telemetry-operational-bounds-otel-crosswalk-and-redaction-contract.md"
    zh-CN: null
---

- 源规范：[07-agent-integration/telemetry-operational-bounds-otel-crosswalk-and-redaction-contract.md](../../../07-agent-integration/telemetry-operational-bounds-otel-crosswalk-and-redaction-contract.md)
- 源版本：389d4c83a8e7f0e0a238e511a8a4bec27437bf70

# 遥测运行限额、OTel GenAI 映射、导出前脱敏与 `I-06` 认识论护栏契约（`PG4-04`）

- **跟踪 Issue**：`#3426`（`PG4-04`）
- **Stage 1 零碰撞交付**：独立规范契约，闭合 `07-agent-integration/telemetry-model.md` 的 `CANDIDATE`/`TO_VALIDATE` 缺口（Stage 2 最小反链待重叠在途 PR 合入后补齐）。
- **关联不变量**：`I-06`、`I-12`、`I-13`、`I-20`、`I-22`、`I-23`、`I-24`。
- **责任人**：主责 `Owner C`（Agent Integration）；协审 `Owner I`（Security & Privacy）、`Owner D`（Governance）。

## 1. Minimum / Enhanced 剖面与 OTel GenAI / W3C 映射

1. **Minimum 必选核心字段**：`event_id`（UUIDv7/ULID）、`traceparent`（W3C 55 字符）、`emitted_at_utc_ms`、`agent_id`/`agent_version`（`gen_ai.agent.*`）、`session_id`（Scope 内假名化，映射 `gen_ai.conversation.id`）、`scope_ref_digest`（`sha256:<hex>`）、`operation_kind ∈ {INVOKE_AGENT, MODEL_CALL, TOOL_CALL, MEMORY_RETRIEVAL, ACTION_SUBMIT}`、`epistemic_class`；条件必选：`tool_call_id`/`tool_name`、`outcome_status`/`verified_outcome_digest`。
2. **Enhanced 扩展受限红线**：不得（MUST NOT）透传任意未定型 Agent-native 对象；`extensions` 键必须（MUST）匹配 `^x\.[a-z][a-z0-9_-]{1,23}\.[a-z][a-z0-9_.-]{1,63}$`，值必须（MUST）仅限标量或单层同构标量数组，单事件扩展键 `<= 16`、嵌套深度 `<= 1`。

## 2. 分级运行限额、保留窗口与 Activation SLO（`I-20`、`I-22`）

| 级别 | 覆盖事件 | 采样策略 | 载荷上限（Min / Enh） | 运行默认保留上限 *（非规范默认值；受 Owner I 策略约束）* | Activation SLO（绑定 `I-22` 基线） |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `T0_CRITICAL` | `CONFIRMED_OUTCOME`、`PENDING_ACTION`、安全/Forget 审计 | `ALWAYS_ON`（100%） | `8 KiB` / `32 KiB` | `<= 90d`（脱敏审计 `<= 365d`） | `P50 <= 150ms`、`P95 <= 500ms`、`P99 <= 1500ms` |
| `T1_OPERATIONAL` | `OBSERVATION`、`TOOL_CALL`、`MEMORY_RETRIEVAL`、`MODEL_CALL` 摘要 | 按 TraceID 尾采样（错误/慢尾 100%，正常 `10%-100%`） | `4 KiB` / `16 KiB` | `<= 30d` | `P50 <= 500ms`、`P95 <= 2000ms`、`P99 <= 5000ms` |
| `T2_DIAGNOSTIC` | 高频心跳、`PLAN` 草稿 | 限频或 `1%-10%`（单 Agent `<= 1 event / 5s`） | `2 KiB` / `4 KiB` | `<= 7d` | 背压优先丢弃并计 `dropped_t2_events_total`，严禁阻塞主路径 |

- **批量与属性上限**：单次 OTLP 批次 `<= 2 MiB`（为 4 MiB gRPC 默认上限留 50% 余量）；属性数 `<= 32`（Min）/ `<= 64`（Enh）；超限截断必须（MUST）携带 `payload_truncated=true` 与 `original_payload_sha256`。
- **保留期与法定保全权威让渡（`I-20`）**：权威保留上限、法定保全（Legal Hold）与隐私例外完全归 `Owner I`（`09-security-governance/`）所有。上表中的分级时长（`90d` / `365d` / `30d` / `7d`）仅为非规范运行默认遥测值；凡 `Owner I` 权威策略或生效中的法定保全指定了更严格或覆盖性保留规则时，遥测管线必须（MUST）执行 `Owner I` 指令。
- **Forget 联动与权威让渡（`I-20`）**：权威 Forget 生命周期语义、完成 SLA 与目标清单覆盖完全归 `Owner D`（`03-memory-brain/`）与 `Owner I`（`09-security-governance/global-forget-target-inventory-and-completion-evidence.md`）所有。Owner C 遥测层必须（MUST）消费 D/I 下发的 Forget 指令，并在 D/I 规定期限内完成有界遥测 Sink 删除或等效假名盐值 Crypto-Shredding（此处记录的 `24h` 仅作双边精确版本 D/I 批准前的非规范运行默认遥测值）。
- **Forget 运行故障恢复与证据契约绑定**：遥测 Forget 执行在面对异构 Sink 部分删除、Sink 不可用/无响应、假名盐值 Crypto-Shredding 失败或完成状态不确定时必须（MUST）Fail-Closed。每条遥测对账记录与完成回执均必须（MUST）遵循 Owner I 规范逐目标证据模式（`09-security-governance/global-forget-target-inventory-and-completion-evidence.md` §6 逐目标证据、§7 全局完成聚合，以及适用时的 §8 H 域适配器 ACK 映射），强制绑定 `ForgetOperationId`、`TargetId`（已注册 Sink/盐值存储标识）、清单封签 ID/版本（inventory seal ID/version）、精确 `ScopeRef` 覆盖、`action`、D 域 `ForgetFence` 引用、条件必选 `PermissionEpoch`（权限敏感动作必选，绝不替代 D 域 `ForgetFence`）、能力/证据契约版本、尝试 ID（attempt ID）、目标状态（`Pending | Confirmed | Failed | Unknown | PolicyException`）、时间戳、已认证生产者/责任方身份、完整性证明、校验方与审计关联（并附运行诊断字段 `sink_id`、`failure_class`、`attempt_count`、`last_error_code`）。遥测局部 `Confirmed` 回执仅证明 Owner C 遥测子系统 Sink/盐值存储完成，绝不构成 D 域规范 Forget 完成或 I 域全局 Forget 完成。任何缺失、不完整或不可验证证据必须（MUST）Fail-Closed 映射为 `Unknown` 或 `Failed`（严禁映射为 `Confirmed`），重试耗尽时必须（MUST）将未决目标上报升级至 `Owner D`/`Owner I` 完成跟踪链路，严禁静默成功。
- **度量诚实性（`I-22`）**：所有 `telemetry_to_activation_slo_ms` 声明必须（MUST）绑定可复现硬件与负载基线。

## 3. `I-06` 认识论互斥与导出前 `Redaction Gate`

1. **单一互斥枚举**：`epistemic_class ∈ {PLAN, PENDING_ACTION, OBSERVATION, CONFIRMED_OUTCOME}`：
   - `PENDING_ACTION`：必须（MUST）携带 `submission_ack_id` 与 `action_intent_digest`，不得（MUST NOT）携带 `verified_outcome_digest` 或 `VERIFIED_SUCCESS/FAILURE`，且绝不得（MUST NOT）因 OTel `SpanStatus=OK/UNSET` 隐式升格。
   - `CONFIRMED_OUTCOME`：必须（MUST）同时携带 `verified_outcome_digest` 与非空 `verification_source`，缺失则强制降级为 `OBSERVATION` 并标注 `epistemic_downgraded_reason=MISSING_VERIFICATION_EVIDENCE`。
2. **导出前零明文脱敏（`I-12`、`I-13`）**：默认禁止导出原始记忆明文、完整 `gen_ai.input/output.messages`、密钥与 PII；导出前 `Redaction Gate` 必须（MUST）剔除跨 Scope 原始标识并置位 `redaction_applied=true` 与 `redaction_policy_version`，无法安全替换时 Fail-Closed 丢弃敏感字段。

## 4. 可证伪验收门禁（`GATE-INT-TEL-01..06`）

- `GATE-INT-TEL-01`：未声明顶层字段、任意嵌套 Agent-native 对象或不合 `^x\..*` 命名空间的扩展键 100% 拒绝。
- `GATE-INT-TEL-02`：5 类 `operation_kind` 与 OTel GenAI / W3C `traceparent` 双向映射零语义丢失且零状态误升格。
- `GATE-INT-TEL-03`：`PENDING_ACTION` 携带 `verified_outcome_digest` 或缺少 `verification_source` 的 `CONFIRMED_OUTCOME` 负例 100% 拒绝或降级（`I-06`）。
- `GATE-INT-TEL-04`：超限载荷与背压注入下，`T0_CRITICAL` 保持 100% 采样并附截断摘要，`T2` 优先降级不阻断主路径。
- `GATE-INT-TEL-05`：注入原始记忆明文、跨 Scope 原始标识与 PII/密钥后，导出流明文泄漏率为 `0`（`I-12`/`I-13`）。
- `GATE-INT-TEL-06`：`T0/T1/T2` 运行默认保留上限明确向 `Owner I` 让渡权威策略/法定保全归属，Forget 执行向 `Owner D`/`Owner I` 让渡规范 SLA/生命周期权威，遥测局部回执严格绑定 Owner I §6 逐目标证据模式（含 `action` 与条件 `PermissionEpoch`，并与 §7 D/I 全局完成及 §8 H 域适配器映射明确隔离），缺失/不可验证/部分删除/销毁失败结果均 Fail-Closed 映射为 `Unknown`/`Failed`（`I-20`），`telemetry_to_activation_slo_ms` 绑定基线（`I-22`），同变更集双语 100% 对等（`I-23`/`I-24`）。

## 5. 一手规范参考

- [OpenTelemetry GenAI Attributes Registry](https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/)
- [OpenTelemetry — OTLP Specification](https://opentelemetry.io/docs/specs/otlp/)
- [W3C Trace Context](https://www.w3.org/TR/trace-context/)
- [NIST SP 800-92 Rev. 1 (IPD) — Cybersecurity Log Management Planning Guide](https://csrc.nist.gov/pubs/sp/800/92/r1/ipd)
- [NIST SP 800-122 — Guide to Protecting the Confidentiality of PII](https://csrc.nist.gov/pubs/sp/800/122/final)
- [Google SRE Workbook — Implementing SLOs](https://sre.google/workbook/implementing-slos/)
