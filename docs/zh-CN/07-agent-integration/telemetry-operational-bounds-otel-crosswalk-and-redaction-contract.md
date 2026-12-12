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
- 源版本：a66d3388d1b265009d3774ebb96ec0012961839d

# 遥测运行限额、OTel GenAI 映射、导出前脱敏与 `I-06` 认识论护栏契约（`PG4-04`）

- **跟踪 Issue**：`#3426`（`PG4-04`）
- **Stage 1 零碰撞交付**：独立规范契约，闭合 `07-agent-integration/telemetry-model.md` 的 `CANDIDATE`/`TO_VALIDATE` 缺口（Stage 2 最小反链待重叠在途 PR 合入后补齐）。
- **关联不变量**：`I-06`、`I-12`、`I-13`、`I-20`、`I-22`、`I-23`、`I-24`。
- **责任人**：主责 `Owner C`（Agent Integration）；协审 `Owner I`（Security & Privacy）、`Owner D`（Governance）。

## 1. Minimum / Enhanced 剖面与 OTel GenAI / W3C 映射

1. **Minimum 必选核心字段**：`event_id`（UUIDv7/ULID）、`traceparent`（W3C 55 字符）、`emitted_at_utc_ms`、`agent_id`/`agent_version`（`gen_ai.agent.*`）、`session_id`（Scope 内假名化，映射 `gen_ai.conversation.id`）、`scope_ref_digest`（`sha256:<hex>`）、`operation_kind ∈ {INVOKE_AGENT, MODEL_CALL, TOOL_CALL, MEMORY_RETRIEVAL, ACTION_SUBMIT}`、`epistemic_class`；条件必选：`tool_call_id`/`tool_name`、`outcome_status`/`verified_outcome_digest`。
2. **Enhanced 扩展受限红线**：不得（MUST NOT）透传任意未定型 Agent-native 对象；`extensions` 键必须（MUST）匹配 `^x\.[a-z][a-z0-9_-]{1,23}\.[a-z][a-z0-9_.-]{1,63}$`，值必须（MUST）仅限标量或单层同构标量数组，单事件扩展键 `<= 16`、嵌套深度 `<= 1`。

## 2. 分级运行限额、非规范性保留示例与 Activation SLO（`I-20`、`I-22`）

**Forget 与保留策略的权责边界：** Owner D 的规范设计参考为 `03-memory-brain/forget-fence-operation-and-publication-gate.md` §1–§3、§8；Owner I 的规范设计参考为 `09-security-governance/forget-retention-backup-and-erasure-policy.md` §2–§3、§7、§10–§11。两份源文件当前均标记 `decision_status: Under-Review`、`approval_applicability: Not-Applicable-To-Current-Version`；它们是权责边界参考，并非已批准的当前版本删除 SLA 或保留/Legal Hold 策略。`14-ai-development/work-items/AID-2026-001/owner-d-i-forget-authority-matrix.md` §1–§4 提出 D/I 职责划分，§6 明确说明其不构成 D/I 批准证据。`00-governance/implementation-evidence/2026-11-26-a-i-storage-acceptance-matrix.md` 中历史拟议 I-20 行标记为 `BLOCKED`；后续“I-01…I-24 final delegated authority-mapping adjudication”则将 Owner I 记录为权责方、D/E/F/G/H/Storage 记录为依赖方，I-20 状态为 `VERIFIABLE`（I-20 行）。该状态仅表示映射可追溯，并非已获接受：§156 明确排除领域 Owner 接受，Owner D 与 Owner I 的代理处置仍为 `CONDITIONAL`（“2026-11-26 cross-Owner dispositions”章节）。这些记录不能证明 D/I 已对精确版本作出双边批准。因此，本 C 负责的遥测映射**不**设立或覆盖规范性 Forget 删除 SLA、Crypto-Shredding 截止期、全局保留期限、备份处置、Legal Hold 规则、例外或完成判定条件。本文中的任何具体时长，包括 `<= 24h`、`90d`、`365d`、`30d` 和 `7d`，**仅为非规范性运行默认值/示例**；只有在 Owner D 与 Owner I 的适用策略获得批准并绑定精确版本后，才可按该策略执行。不得将其解释为 C 单方设定的规范性目标，也不得据此认定 Forget 已完成。

| 级别 | 覆盖事件 | 采样策略 | 载荷上限（Min / Enh） | 保留期示例（非规范性） | Activation SLO（绑定 `I-22` 基线） |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `T0_CRITICAL` | `CONFIRMED_OUTCOME`、`PENDING_ACTION`、安全/Forget 审计 | `ALWAYS_ON`（100%） | `8 KiB` / `32 KiB` | `<= 90d`（脱敏审计 `<= 365d`） | `P50 <= 150ms`、`P95 <= 500ms`、`P99 <= 1500ms` |
| `T1_OPERATIONAL` | `OBSERVATION`、`TOOL_CALL`、`MEMORY_RETRIEVAL`、`MODEL_CALL` 摘要 | 按 TraceID 尾采样（错误/慢尾 100%，正常 `10%-100%`） | `4 KiB` / `16 KiB` | `<= 30d` | `P50 <= 500ms`、`P95 <= 2000ms`、`P99 <= 5000ms` |
| `T2_DIAGNOSTIC` | 高频心跳、`PLAN` 草稿 | 限频或 `1%-10%`（单 Agent `<= 1 event / 5s`） | `2 KiB` / `4 KiB` | `<= 7d` | 背压优先丢弃并计 `dropped_t2_events_total`，严禁阻塞主路径 |

- **批量与属性上限**：单次 OTLP 批次 `<= 2 MiB`（为 4 MiB gRPC 默认上限留 50% 余量）；属性数 `<= 32`（Min）/ `<= 64`（Enh）；超限截断必须（MUST）携带 `payload_truncated=true` 与 `original_payload_sha256`。
- **度量诚实性（`I-22`）**：所有 `telemetry_to_activation_slo_ms` 声明必须（MUST）绑定可复现硬件与负载基线。

## 3. `I-06` 认识论互斥与导出前 `Redaction Gate`

1. **单一互斥枚举**：`epistemic_class ∈ {PLAN, PENDING_ACTION, OBSERVATION, CONFIRMED_OUTCOME}`：
   - `PENDING_ACTION`：必须（MUST）携带 `submission_ack_id` 与 `action_intent_digest`，不得（MUST NOT）携带 `verified_outcome_digest` 或 `VERIFIED_SUCCESS/FAILURE`，且绝不得（MUST NOT）因 OTel `SpanStatus=OK/UNSET` 隐式升格。
   - `CONFIRMED_OUTCOME`：必须（MUST）同时携带 `verified_outcome_digest` 与非空 `verification_source`，缺失则强制降级为 `OBSERVATION` 并标注 `epistemic_downgraded_reason=MISSING_VERIFICATION_EVIDENCE`。
2. **导出前零明文脱敏（`I-12`、`I-13`）**：默认禁止导出原始记忆明文、完整 `gen_ai.input/output.messages`、密钥与 PII；导出前 `Redaction Gate` 必须（MUST）剔除跨 Scope 原始标识并置位 `redaction_applied=true` 与 `redaction_policy_version`，无法安全替换时 Fail-Closed 丢弃敏感字段。

## 4. Forget 遥测失败恢复与可观测性

本节仅约束遥测 Sink 及遥测自身拥有的假名化密钥材料，不定义全局 Forget 状态机或完成判定条件。

1. **权责与范围：** 仅处理绑定 D 签发的 `ForgetOperationId` / `ForgetFence` 引用，以及适用的 I 授权、目标清单和保留策略处置结果的遥测清理请求。各次尝试必须保持操作身份与目标范围稳定。不得从遥测事件或调用方自报状态推断授权。
2. **部分删除：** 对每个已登记遥测 Sink / 后端独立跟踪，并使用非 PII 回执/引用记录 `Confirmed`、`Pending`、`Failed` 或 `Unknown`。部分成功仍是部分成功；不得把缺失、失败或未经验证的目标折算为成功，也不得仅凭遥测证据报告全局 Forget 完成。
3. **Sink / 后端不可用：** 目标不可用期间，阻止相关数据继续导出及普通访问。在不可用目标之外持久化最小化、不可重构的重试意图，使用相同操作/目标身份进行幂等重试，并保留尝试及回执历史。不得仅因请求已入队或 Sink 不再响应而标记删除完成。
4. **盐值轮换 / Crypto-Shredding 失败：** 除非密钥管理权责方提供绑定精确密钥版本和范围的可验证销毁证据，否则必须报告 `Failed` 或 `Unknown`。已请求或尝试轮换不等于销毁证明；应持续保持抑制、保留失败证据，并仅通过获授权的幂等恢复路径重试。副本、托管密钥或其他可恢复密钥路径尚未核清时，不得声称 Crypto-Shredding 已完成。
5. **重试与死信升级：** 执行有界且可观测的重试策略，不得另行创设 Forget 截止期限。重试耗尽或永久拒绝的任务必须进入持久化死信队列，记录操作 ID、目标身份、最后已知处置状态及非敏感失败类别；告警遥测 Steward，并将未解决的权责/策略决策升级给 Owner D 与 Owner I。重放前必须重新验证当前 D Fence 与 I 授权/策略。
6. **完成状态不确定及回报：** 超时、ACK 丢失、后端不可用、回执缺失或密钥销毁结果含糊，均保持 `Unknown` / 未完成。必须向 D/I Forget 验证路径回报逐目标处置及证据引用，包括操作/Fence 引用、目标集摘要、尝试次数、最近尝试时间和脱敏失败原因。输出隐私安全的目标结果、重试、死信积压和完成状态不确定计数；不得包含原始主体标识、载荷、密钥或可重构摘要。

## 5. 可证伪验收门禁（`GATE-INT-TEL-01..06`）

- `GATE-INT-TEL-01`：未声明顶层字段、任意嵌套 Agent-native 对象或不合 `^x\..*` 命名空间的扩展键 100% 拒绝。
- `GATE-INT-TEL-02`：5 类 `operation_kind` 与 OTel GenAI / W3C `traceparent` 双向映射零语义丢失且零状态误升格。
- `GATE-INT-TEL-03`：`PENDING_ACTION` 携带 `verified_outcome_digest` 或缺少 `verification_source` 的 `CONFIRMED_OUTCOME` 负例 100% 拒绝或降级（`I-06`）。
- `GATE-INT-TEL-04`：超限载荷与背压注入下，`T0_CRITICAL` 保持 100% 采样并附截断摘要，`T2` 优先降级不阻断主路径。
- `GATE-INT-TEL-05`：注入原始记忆明文、跨 Scope 原始标识与 PII/密钥后，导出流明文泄漏率为 `0`（`I-12`/`I-13`）。
- `GATE-INT-TEL-06`：分级采样/背压行为、批次/属性上限及带基线的 `telemetry_to_activation_slo_ms`（`I-22`）具备可复现性，并在同一变更集中实现 100% 中英对等（`I-23`/`I-24`）；Forget / 保留策略仍归 Owner D/I 负责。

## 6. 一手规范参考

- [OpenTelemetry GenAI Attributes Registry](https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/)
- [OpenTelemetry — OTLP Specification](https://opentelemetry.io/docs/specs/otlp/)
- [W3C Trace Context](https://www.w3.org/TR/trace-context/)
- [NIST SP 800-92 Rev. 1 (IPD) — Cybersecurity Log Management Planning Guide](https://csrc.nist.gov/pubs/sp/800/92/r1/ipd)
- [NIST SP 800-122 — Guide to Protecting the Confidentiality of PII](https://csrc.nist.gov/pubs/sp/800/122/final)
- [Google SRE Workbook — Implementing SLOs](https://sre.google/workbook/implementing-slos/)
