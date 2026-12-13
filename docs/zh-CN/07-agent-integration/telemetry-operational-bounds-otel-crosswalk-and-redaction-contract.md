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
- 源版本：3f89111b3f824c977da7c0112f83d9ed2e6aac3f

# 遥测运行限额、OTel GenAI 映射、导出前脱敏与 `I-06` 认识论护栏契约（`PG4-04`）

- **跟踪 Issue**：`#3426`（`PG4-04`）
- **Stage 1 零碰撞交付**：独立规范契约，闭合 `07-agent-integration/telemetry-model.md` 的 `CANDIDATE`/`TO_VALIDATE` 缺口（Stage 2 最小反链待重叠在途 PR 合入后补齐）。
- **关联不变量**：`I-06`、`I-12`、`I-13`、`I-20`、`I-22`、`I-23`、`I-24`。
- **责任人**：主责 `Owner C`（Agent Integration）；协审 `Owner I`（Security & Governance）、`Owner D`（Memory Brain）。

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
- **Forget 联动与 Owner D / Owner I 权责暂行让渡（`I-20`）**：Owner C 不拥有 Forget 生命周期或治理策略制定权，亦不单方面发布、规范确立或声称任何 D/I 联合契约已获双边批准（`14-ai-development/work-items/AID-2026-001/owner-d-i-forget-authority-matrix.md` 按其 §4.1/§6 属待审 `PROPOSED` 澄清提案，尚待 Owner D 与 Owner I 双边精确版本批准）。以下对照 `03-memory-brain/forget-fence-operation-and-publication-gate.md`、`09-security-governance/global-forget-target-inventory-and-completion-evidence.md` 及该暂行提案所列边界仅作非规范让渡背景：**`Owner D`**（`03-memory-brain/`）独占规范 Forget 领域语义与生命周期事实（`ForgetOperation` / `ForgetOperationId`、规范生命周期状态迁移、D 域完成判定条件、唯一 `ForgetFence` / `ForgetFenceCursor` 签发、`ProducerRegistrationHighWater` / `WorkItemBarrier` 及 D 侧规范依赖清单 `FGT_FAM_01`），不定义全局目标清单策略、法定/策略完成 SLA、`PermissionEpoch` 或跨系统治理完成；**`Owner I`**（`09-security-governance/`）独占安全/治理策略与跨系统证据/完成判定标准（请求方认证与授权 / `PermissionEpoch`、隐私/保留/法定保全/例外策略、依据 `09-security-governance/global-forget-legal-hold-and-completion-envelope-v2-contract.md` 的法定/策略完成 SLA、全局封闭世界 `ProducerDomainInventoryEpoch` 与 `TargetInventorySeal`（`FGT_FAM_06`）、独立防回滚见证/锚点（`FGT_FAM_07`）、逐目标证据要求（§6）以及跨系统治理完成评估（§7）），不签发/推进 D 域 `ForgetFence` 亦不重定义 D 域规范生命周期状态。仅限 Owner C 遥测层自身边界内，在 Owner D 与 Owner I 分别完成双边精确版本批准后，Owner C 遥测管线必须（MUST）让渡并消费 Owner D 的规范 `ForgetOperation` / `ForgetFence` 指令以及 Owner I 的治理策略、`TargetInventorySeal`、`PermissionEpoch` 与 Owner I 规定的完成 SLA 期限（此处记录的 `24h` 仅作权威 Owner I SLA 策略绑定及双边精确版本 D/I 批准前的非规范运行默认遥测值）。
- **假名盐值 Crypto-Shredding 与遥测落盘数据物理删除的严格边界（`I-20`）**：销毁或轮换 `pseudonym-salt`（`epoch_salt`）绝不得（MUST NOT）无条件等同于遥测落盘 Sink 数据的物理删除（`PhysicalErasureComplete`）。依据 `09-security-governance/non-reconstructive-observability-telemetry-minimization-and-support-bundle-contract.md`（`SEC18-04`）、`09-security-governance/forget-retention-backup-and-erasure-policy.md` 与 `09-security-governance/cryptographic-erasure-key-hierarchy-and-media-proof-contract.md`（`SEC15-01`），`pseudonym-salt` Crypto-Shredding 仅破坏盲化假名标识（`session_id`、`CLASS_1_BLINDED_ID`）的可关联性；其仅在同时满足以下两项前提时方可（MAY）满足不可重构可观测性去关联要求：（a）该盐值覆盖的全部落盘遥测记录已严格通过导出前零明文脱敏（`Redaction Gate` / `SEC18-04`），不含任何可恢复主体载荷、明文、PII 或未盲化跨 Scope 标识；且（b）Owner I 适用保留/擦除策略明确允许对该目标类别采用盐值去关联替代即时 Sink 清除。凡落盘遥测 Sink 记录包含可恢复/未盲化数据，或 Owner I 策略要求对 Sink/备份副本执行物理擦除时，Owner C 的职责严格限定于遥测导出侧有界 Sink 配合（阻断/隔离新写入、协同触发 Sink 侧清理流程，并上报遥测通道状态与逐目标证据）；权威 `SEC15-01` 三层密钥层次契约、保留/法定保全/隐私策略、审计治理与全局完成验收归属于 `Owner I`（主责），而物理存储/介质及主体级非派生 DEK 加密擦除执行（含全部 5 项强制前置检查及不可逆 KMS 销毁证明 `CRYPTO_PURGED_ATTESTED`，严禁以 `PendingDeletion`/`DESTROY_SCHEDULED` 充数）由 `Owner G`（协同责任方，Storage & Media）在 `Owner I` 的 `SEC15-01` 契约与安全/合规策略约束下执行。Owner C 绝不得（MUST NOT）直接执行 `SEC15-01` DEK/KMS 加密擦除，亦绝不得（MUST NOT）仅凭 `pseudonym-salt` 销毁或遥测侧配合声明 `PhysicalErasureComplete`；凡依经批准 Owner I 例外保留的落盘 Sink/备份副本，必须（MUST）上报为 `PolicyException` / `ApprovedRetentionException`（与 `PhysicalErasureComplete` 严格互斥）。
- **Forget 运行故障恢复与证据契约绑定**：遥测 Forget 执行在面对异构 Sink 部分删除、Sink 不可用/无响应、`pseudonym-salt` 去关联失败、上游 `Owner G` `SEC15-01` DEK 加密擦除失败或完成状态不确定时必须（MUST）Fail-Closed。每条遥测对账记录与完成回执均必须（MUST）遵循 Owner I 规范逐目标证据模式（`09-security-governance/global-forget-target-inventory-and-completion-evidence.md` §6 逐目标证据、§7 I 域全局完成聚合，以及适用时的 §8 H 域适配器 ACK 映射），强制绑定 `ForgetOperationId`、`TargetId`（已注册 Sink/盐值存储标识）、清单封签 ID/版本（inventory seal ID/version）、精确 `ScopeRef` 覆盖、明确限定动作范围的 `action`（严格区分 Owner C 的 `pseudonym_salt_shred_unlinkability` 与 `telemetry_sink_deletion` 导出侧配合，以及 `Owner G` 权威执行的 `sec15_01_dek_crypto_erasure` / KMS 销毁证明，防止盐值销毁或遥测侧回执被误归类为 `Owner G` 物理/DEK 擦除）、D 域 `ForgetFence` 引用、条件必选 `PermissionEpoch`（权限敏感动作必选，绝不替代 D 域 `ForgetFence`）、能力/证据契约版本、尝试 ID（attempt ID）、目标状态（`Pending | Confirmed | Failed | Unknown | PolicyException`）、时间戳、已认证生产者/责任方身份、完整性证明、校验方与审计关联（并附运行诊断字段 `sink_id`、`failure_class`、`attempt_count`、`last_error_code`）。对于 `action=pseudonym_salt_shred_unlinkability`，回执还必须（MUST）额外绑定全部适用 `SEC18-04` 通道证明字段与校验规则（`authoritative_forget_fence_generation`、`inventory_epoch`、`retention_disposition`、策略版本摘要、`epoch_salt` 销毁/轮换证明、零命中扫描签名及权威签发者身份/签名，并依据 `09-security-governance/non-reconstructive-observability-telemetry-minimization-and-support-bundle-contract.md` §3 拒绝过期的 `authoritative_forget_fence_generation` 或 `inventory_epoch`）；任何缺失、过期或不可验证的 `SEC18-04` 通道证据均必须（MUST）保持 `Unknown` 或 `Failed`（严禁标记为 `Confirmed`）。遥测局部 `Confirmed` 回执仅证明 Owner C 遥测子系统在所声明 `action` 范围内的导出侧配合/通道状态，绝不构成 `Owner G` `SEC15-01` 物理/DEK 擦除或 KMS 销毁证明、D 域规范 Forget 完成、I 域全局 Forget 完成或未经证实的 `PhysicalErasureComplete`。任何缺失、不完整或不可验证证据必须（MUST）Fail-Closed 映射为 `Unknown` 或 `Failed`（严禁映射为 `Confirmed`），重试耗尽时必须（MUST）将未决遥测目标上报升级至 `Owner I` 跨系统完成跟踪与例外治理链路（引用 Owner D 不可变 `ForgetOperationId` 与 `ForgetFence`），严禁静默成功。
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
- `GATE-INT-TEL-06`：`T0/T1/T2` 运行默认保留上限明确向 `Owner I` 让渡权威保留/法定保全/例外归属，Forget 联动将 Forget 生命周期与治理权威明确让渡给 `Owner D` 与 `Owner I`（暂行引用 `PROPOSED` D/I 权责矩阵且不声称单方面规范发布或 D/I 双边已批准，仅约束 Owner C 遥测层消费经双边批准的 `Owner D` 生命周期/`ForgetFence` 指令与 `Owner I` 治理/SLA/§6–§7 策略），严禁将 `pseudonym-salt` 加密擦除无条件等同于遥测落盘数据物理删除（将 `Owner C` 职责严格限定于导出侧有界 Sink 配合、通道状态/证据上报以及经 `Owner I` 策略允许且严格零明文脱敏记录的标识去关联，同时将权威 `SEC15-01` 三层密钥层次契约与安全/合规治理保留给 `Owner I`（主责），并将物理/主体级非派生 DEK 加密擦除执行与 KMS 销毁证明保留给受 `Owner I` 策略/合规审计约束的 `Owner G`（协同责任方，Storage & Media）），遥测局部回执严格绑定 Owner I §6 逐目标证据模式（含限定动作范围的 `action` 与条件 `PermissionEpoch`，并与 D 域完成、§7 I 域全局完成及 §8 H 域适配器映射明确隔离），缺失/不可验证/部分删除/销毁失败结果均 Fail-Closed 映射为 `Unknown`/`Failed`（`I-20`），`telemetry_to_activation_slo_ms` 绑定基线（`I-22`），同变更集双语 100% 对等（`I-23`/`I-24`）。

## 5. 一手规范参考

- [OpenTelemetry GenAI Attributes Registry](https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/)
- [OpenTelemetry — OTLP Specification](https://opentelemetry.io/docs/specs/otlp/)
- [W3C Trace Context](https://www.w3.org/TR/trace-context/)
- [NIST SP 800-92 Rev. 1 (IPD) — Cybersecurity Log Management Planning Guide](https://csrc.nist.gov/pubs/sp/800/92/r1/ipd)
- [NIST SP 800-122 — Guide to Protecting the Confidentiality of PII](https://csrc.nist.gov/pubs/sp/800/122/final)
- [Google SRE Workbook — Implementing SLOs](https://sre.google/workbook/implementing-slos/)
