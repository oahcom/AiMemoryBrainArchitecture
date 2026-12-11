---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance"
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
      last_verification_note: "Issue #3405 (SEC14-02) 的 Draft/Candidate 阶段 1 规范性架构契约；Owner I/D/H 验收与可执行验证仍待完成。"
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
    canonical_status: Candidate
    canonical_scope: "Normative contract for backup media sanitization scheduling, minimal-predicate Legal Hold suspension/resumption, and three-state external copy erasure attestation (Issue #3405 / SEC14-02)"
    canonical_scope_id: "security-governance/backup-erasure-schedule-external-copy-attestation"
    canonical_scope_keywords:
      - backup-erasure
      - media-sanitization
      - legal-hold
      - external-copy-attestation
      - forget-fence-overlay
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/backup-erasure-schedule-and-external-copy-attestation-contract.md"
    en: "docs/en/09-security-governance/backup-erasure-schedule-and-external-copy-attestation-contract.md"
    zh-CN: null
---

# 备份介质净化排程、最小谓词 Legal Hold 与外部副本三态擦除举证契约

- 版本：1.0.0-draft | 状态：**Draft / Candidate** | 追踪：`#3405`（`SEC14-02`），关联：`#1872`
- 源规范：[规范性原文](../../../09-security-governance/backup-erasure-schedule-and-external-copy-attestation-contract.md)
- 源版本：b49fbc3b710f93bca04a7b1867d96c73b48258c3
- 锚点：`09-security-governance/forget-retention-backup-and-erasure-policy.md`（L55, L62–66, L71–76, L81, L95）。阶段 1 零碰撞独立契约；与 `#3333` 及 `#3383` 正交；不修改运行时代码。

## 1. 目标、不变量与所有权

本规范在不冻结运行时实现细节的前提下，闭合备份擦除、Legal Hold 作用域与外部副本举证中的三类合规与复活缺口。
强制执行的不变量：`I-20`（遗忘覆盖所有派生记录与二次副本；未核验的外部 `HTTP 200`/`ACK` 严禁（MUST NOT）虚报为 `PhysicallyErased`；备份恢复必须（MUST）叠加 `ForgetFence`）、`I-16`（擦除与 Legal Hold 恢复状态机幂等可重试）以及 `I-23`/`I-24`（双语语义对等）。
所有权边界：Owner I（主责治理、挂起策略与举证）、Owner D（`ForgetFence` 恢复叠加）与 Owner H（外部回执传输契约）。

## 2. 备份介质净化排程（`BackupErasureScheduleRecord`）

| 字段 | 规范性约束 |
|---|---|
| `sanitization_tier` | 严格映射 NIST SP 800-88 Rev. 2 枚举 `CLEAR \| PURGE \| DESTROY`；云端加密卷与对象存储必须（MUST）采用 `PURGE` 级加密密钥销毁或可验证逻辑净化，并附带 ISO/IEC 27040:2024 双重证据。 |
| `beyond_use_isolated_at` | UTC 时间戳；备份副本必须（MUST）在遗忘指令生效起 `<= 24h` 内进入生产“超出使用范围（beyond use）”隔离态。 |
| `mandatory_forget_fence_overlay` | 强制常量 `true`；任何备份快照恢复（Restore）或时间点恢复（PITR）在重放前必须（MUST）同步加载最新 `ForgetFence` 滤网，若 `ForgetFence` 不可用、纪元过期或校验失败，必须（MUST）Fail-Closed 中止。恢复流水线严禁（MUST NOT）绕过 `ForgetFence` 或复活已遗忘记录。 |
| `scheduled_purge_deadline_utc` 与 `verification_certificate_ref` | 必须（MUST）绑定可机审净化回执，记录校验方法、执行者身份、UTC 时间戳与加密哈希指纹。 |

## 3. 最小谓词 Legal Hold（`LegalHoldSuspensionContract`）

- `hold_scope_predicate`：必须（MUST）声明强制 5 元组 `{tenant_id, principal_id, scope_namespace, time_window_start_utc, time_window_end_utc}`，且严禁（MUST NOT）包含通配符 `*`、空字段或全库冻结表达式。
- `legal_authority_ref`：必须（MUST）绑定有效法务工单或司法令状编号及签发机构。
- `review_interval_days`：严禁（MUST NOT）超过 `90` 天；超期未复核的挂起记录必须（MUST）触发升级告警。
- 生命周期状态机：`ACTIVE_HOLD -> RELEASED -> ERASURE_RESUMED -> COMPLETED`。从 `RELEASED` 迁移至 `ERASURE_RESUMED` 必须（MUST）在 `<= 24h` SLA 内完成，且全部状态迁移必须（MUST）幂等可重试（`I-16`）。操作者仅在持有续期 `legal_authority_ref` 与新复核周期时可（MAY）延长 `ACTIVE_HOLD`。

## 4. 外部副本三态擦除举证（`ExternalCopyErasureAttestation`）

`attestation_tier` 必须（MUST）严格沿三态单向收敛（`NOTIFIED -> ACK_UNVERIFIED -> AUDITED_ERASURE_PROVEN`）：

1. `NOTIFIED`：已依据 GDPR Art. 17(2) 向外部接收方发出擦除通知。
2. `ACK_UNVERIFIED`：外部节点返回了 `HTTP 200` 或异步 `ACK`，但未提供独立可验证的净化证明。
3. `AUDITED_ERASURE_PROVEN`：已收到经签名的独立可验证净化证明、独立抽检结果或加密密钥销毁证据；唯一具备映射到全局终态 `PhysicallyErased` 资格的状态。

协议层状态机严禁（MUST NOT）将 `NOTIFIED` 或 `ACK_UNVERIFIED` 映射为 `PhysicallyErased`；任何此类迁移必须（MUST）作为 `I-20` 违规被拒绝。调用方可（MAY）查询 `attestation_tier` 以区分待外部核验与已证物理擦除。

## 5. 可证伪红队验收门禁（`SPECIFIED / NOT RUN`）

| 门禁编号 | 可证伪验证准则 |
|---|---|
| `GATE-SEC-BKP-01` | 在 `ForgetFence` 不可用或纪元过期时执行 Restore / PITR，必须（MUST）100% Fail-Closed 中止且零已遗忘记录复活。 |
| `GATE-SEC-BKP-02` | 缺失 `beyond_use_isolated_at <= 24h` 的备份记录必须（MUST）被合规审计门禁标红并阻断。 |
| `GATE-SEC-BKP-03` | 包含 `*` 或缺失 5 元组任一谓词字段的 Legal Hold 请求必须（MUST）100% 拒绝。 |
| `GATE-SEC-BKP-04` | 将 `ACTIVE_HOLD` 置为 `RELEASED` 后，挂起遗忘任务必须（MUST）在 `<= 24h` 内自动迁入 `ERASURE_RESUMED` 且不丢单、不重复脏写。 |
| `GATE-SEC-BKP-05` | 注入外部纯 `HTTP 200` / 异步 `ACK` 并尝试推进至 `PhysicallyErased` 时，必须（MUST）被拒绝并锁定在 `ACK_UNVERIFIED`。 |
| `GATE-SEC-BKP-06` | 根规范、EN 与 ZH-CN 契约必须（MUST）保持 100% 枚举、SLA 阈值、状态迁移与 RFC 2119 动词对等（`I-23`/`I-24`）。 |

## 6. 权威一手参考

- NIST SP 800-88 Rev. 2（Final, Sep 2025）—— 介质净化指南与 FAQ。
- EU GDPR（Regulation 2016/679）Art. 17；EDPB 遗忘权联合执法行动报告。
- UK ICO 遗忘权与备份“Beyond Use”指南；EDRM 保全计划与 Legal Hold 指南；ISO/IEC 27040:2024 存储安全标准。
