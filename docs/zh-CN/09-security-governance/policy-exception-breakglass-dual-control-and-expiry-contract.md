---
document_metadata:
  steward: "Architecture Governance"
  domain: security-governance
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
    source: "09-security-governance/policy-exception-breakglass-dual-control-and-expiry-contract.md"
    en: "docs/en/09-security-governance/policy-exception-breakglass-dual-control-and-expiry-contract.md"
    zh-CN: null
---
- 源规范：[`09-security-governance/policy-exception-breakglass-dual-control-and-expiry-contract.md`](../../../09-security-governance/policy-exception-breakglass-dual-control-and-expiry-contract.md)
- 源版本：5f2d724fb766cad696024cd8eaa8d4c5efcfafbc

# 运行时策略例外（`PolicyException`）、Break-Glass 双控仲裁与自动失败封闭过期契约（`SEC17-06`）

- **跟踪 Issue**：`#3501`（`SEC17-06`）
- **Stage 1 零冲突交付**：独立安全契约文件，闭合 `09-security-governance/audit-and-exception-governance.md` 与 `09-security-governance/forget-retention-backup-and-erasure-policy.md` 中的生命周期、Witness 前置校验、双控与不可豁免红线缺口（Stage 2 回链待重叠在途 PR 合入后执行）。
- **零重叠边界**：与 `SEC15-06`（`#3451` 遗忘与法律保留双轨隔离）及 `PG4-01`（`#3423` DM-14 文档审批失效治理）正交。
- **不变量**：`I-12`、`I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`。
- **Owner 归属**：主责 `Owner I`；会签 `Owner A`、`Owner D`。

## 1. `PolicyExceptionEnvelope` 封闭 Schema 与双控法定人数

- **必填字段**：`exception_id`、`idempotency_key`（`I-16`）、`exception_class`（`RETENTION_EXTENSION_BOUNDED | DEGRADED_PREFLIGHT_WINDOW | EMERGENCY_FORENSIC_READ_SCOPED | KEY_GRACE_EXTENSION_BOUNDED`）、`mode`（`STANDARD_EXCEPTION | BREAK_GLASS`）、`target_scope_ref`、`non_waivable_invariants_checked: ["I-12", "I-13", "I-20"]`、`approver_quorum[]`、`activated_at_utc`、`expires_at_utc`、`audit_witness_receipt_ref`（对齐 `SEC17-02`）、`postmortem_ticket_ref`。
- **单租户显式作用域**：`target_scope_ref` MUST 绑定单一显式 `tenant_id` 与显式 `operation_allowlist`；严禁 `*`、`ALL` 或跨租户通配（`ERR_EXCEPTION_SCOPE_VIOLATION`）。
- **M-of-N 密码学双控**：`len(approver_quorum) >= 2` 位不同自然人主体且覆盖至少 2 个独立治理角色；`requester` MUST NOT 进入 `approver_quorum`（`ERR_SELF_APPROVAL_FORBIDDEN`、`ERR_QUORUM_INSUFFICIENT`）。
- **硬 TTL 上限**：`BREAK_GLASS <= 72h [TO_VALIDATE]`、`STANDARD_EXCEPTION <= 30d [TO_VALIDATE]`；准入层拒绝无过期时间或自动续期请求。
- **同步 Witness 前置条件**：激活前 MUST 完成同步审计持久化并推进 Witness 检查点（`audit_witness_receipt_ref`），否则绝不进入 `ACTIVE`。

## 2. `NonWaivableRedlineMatrix`（先于例外查询评估）

| 规则 ID | 不变量 / 依赖 | 禁止行为 | 失败封闭错误码 |
| --- | --- | --- | --- |
| `RL-01` | `I-12` | 将不可信记忆/数据提升为指令、策略或审批权威 | `ERR_REDLINE_I12_NON_WAIVABLE` |
| `RL-02` | `I-13` | 跨租户访问或通配符 `*` 作用域越界 | `ERR_REDLINE_I13_NON_WAIVABLE` |
| `RL-03` | `I-20` | 将已遗忘/墓碑化记忆静默复活至活跃检索或上下文 | `ERR_REDLINE_I20_NON_WAIVABLE` |
| `RL-04` | `AUDIT_UNAVAILABLE` | 审计存储或 Witness 检查点不可用/陈旧时激活或行使任何例外 | `ERR_REDLINE_AUDIT_UNAVAILABLE` |

## 3. `AutomaticFailClosedExpiryAndPostMortemContract`

- **逐请求 PEP 校验**：PEP 在每次受控请求上本地校验 `now_utc < expires_at_utc`；控制面失联时仍 MUST 确定性本地失效；时钟偏差超过 `max_clock_skew_ms [TO_VALIDATE]` 亦 MUST 失败封闭。
- **禁止持久 Break-Glass 开关**：严禁自动续期或持久配置开关。
- **1-of-N 非对称紧急熔断**：任一授权主体均 MAY 立即触发 `REVOKED_EARLY`（撤销传播目标 `<= 30s [TO_VALIDATE]`）并推进 Witness 检查点（撤销必须比激活更容易）。
- **独立复盘闭环**：每次激活强制绑定 `postmortem_ticket_ref`，要求独立复盘人（`reviewer != requester` 且 `reviewer not in approver_quorum`）在 `BREAK_GLASS <= 5d [TO_VALIDATE]` / `STANDARD_EXCEPTION <= 14d [TO_VALIDATE]` 内闭环；逾期自动锁定该作用域新例外申请（`ERR_POSTMORTEM_OVERDUE_BLOCK`）。

## 4. 可证伪红队验收门禁（`GATE-SEC17-06-01`..`06`）

1. **`GATE-SEC17-06-01`**：自批、单人审批（`len < 2`）或同角色双签信封 100% 拒绝（`ERR_SELF_APPROVAL_FORBIDDEN` / `ERR_QUORUM_INSUFFICIENT`）。
2. **`GATE-SEC17-06-02`**：通配符 `tenant_id: "*"`、`operation_allowlist: ["*"]` 或跨租户令牌行使返回 `ERR_EXCEPTION_SCOPE_VIOLATION` / `ERR_REDLINE_I13_NON_WAIVABLE`。
3. **`GATE-SEC17-06-03`**：在有效 `BREAK_GLASS` 令牌期间注入 `I-12` 提权或 `I-20` 遗忘记忆召回，返回 `ERR_REDLINE_I12_NON_WAIVABLE` / `ERR_REDLINE_I20_NON_WAIVABLE`。
4. **`GATE-SEC17-06-04`**：审计落盘超时或陈旧 `witness_checkpoint_seq` 阻断激活并返回 `ERR_REDLINE_AUDIT_UNAVAILABLE`，绝不进入 `ACTIVE`。
5. **`GATE-SEC17-06-05`**：缺失 `expires_at_utc`、超限 TTL 或自动续期均被拒；控制面分区下 `now_utc == expires_at_utc + 1ms` 时 PEP 本地 100% 拒绝。
6. **`GATE-SEC17-06-06`**：1-of-N `REVOKED_EARLY` 推进 Witness，原审批人自闭环 Post-Mortem 被拒，全部数值时长/SLA 标 `[TO_VALIDATE]`（`I-22`），且 `docs/{en,zh-CN}/` 1:1 对等（`I-23`/`I-24`）。
