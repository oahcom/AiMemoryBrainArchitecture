---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance（候选纯架构增补契约；待 Owner 裁决；不声称运行时实现）"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "AID-2027-157；候选纯架构增补契约，不声称已获 Owner 规范批准"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "仅为候选纯架构增补契约；Owner 批准与实现核验尚待完成。"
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
    canonical_scope: "SEC14-02 备份介质净化排程、最小谓词 Legal Hold 挂起恢复与外部副本三态擦除举证增补契约"
    canonical_scope_id: "security-governance/backup-erasure-schedule-and-external-copy-attestation-contract"
    canonical_scope_keywords:
      - "backup-sanitization"
      - "legal-hold"
      - "external-copy-attestation"
      - "forget-fence"
      - "sec14-02"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/backup-erasure-schedule-and-external-copy-attestation-contract.md"
---

# 备份介质净化排程、最小谓词 Legal Hold 挂起恢复与外部副本三态擦除举证契约（SEC14-02）

- 源规范：[规范性原文](../../../09-security-governance/backup-erasure-schedule-and-external-copy-attestation-contract.md)
- 源版本：4fcd271d310db8bbaa47f4636fc4c84f2c8089fa

> **候选纯架构增补契约**：待 Owner 裁决。严格维持 `I-01`–`I-24` 不变量（零 `I-25`、零 `crates/**`）。

## 1. 范围、基线锚点与零碰撞边界

本纯架构增补契约收口 Issue `#3405`（父 Umbrella `#1872`，关联不变量 `I-16`、`I-20`、`I-23`、`I-24`）所追踪的 `SEC14-02` 备份净化、最小谓词法律保留与外部副本擦除举证缺口。本契约严格维持 24 条既有架构不变量（`I-01`–`I-24`），不新增任何不变量编号，亦不修改运行时代码（`crates/**`）。

- **锚定上游基线**：`09-security-governance/forget-retention-backup-and-erasure-policy.md`（L55、L62–66、L71–76、L81、L95）。
- **零碰撞边界**：对 `forget-retention-backup-and-erasure-policy.md` 的直接回写推迟至该文件上的并发开放 PR 合入后执行；本独立增补契约与所有并发 PR 保持 100% 零文件碰撞。
- **主责 Owner**：Owner I（主责：擦除治理、净化分级与外部举证）+ Owner D（`ForgetFence` 恢复叠加）+ Owner H（外部回执传输契约）。

## 2. 威胁模型与缺口收口摘要

1. **备份“超出使用范围”隔离无硬时限且恢复路径缺少防复活阻断**：既有策略仅要求按周期覆盖，未绑定 NIST SP 800-88 Rev. 2 净化分级、`<= 24h` 隔离 SLA，以及灾备恢复（Restore / PITR）在 `ForgetFence` 不可用时的 Fail-Closed 中止机制。
2. **Legal Hold 过度冻结与永不释放漏洞**：缺少最小化作用域谓词约束时，通配符 `*` 可能冻结整库并导致合法遗忘请求无限期停摆。
3. **外部副本“伪物理擦除”虚报（违反 `I-20`）**：下游第三方或外部检索副本仅返回 `HTTP 200` 或异步 `ACK` 时，严禁在缺乏独立可验净化证明或密码学密钥销毁证明的情况下晋升为 `PhysicallyErased`。

## 3. 字段级规范契约

### 3.1 `BackupErasureScheduleRecord`

每个承载主体记忆数据的备份介质或不可变快照必须维护可机审的 `BackupErasureScheduleRecord`：

| 字段 | 类型 / 约束 | 规范要求 |
| --- | --- | --- |
| `sanitization_tier` | `CLEAR \| PURGE \| DESTROY` | 严格映射 NIST SP 800-88 Rev. 2。云端加密卷与对象存储必须采用 `PURGE` 级密码学密钥销毁或可验证逻辑净化，并附带 ISO/IEC 27040:2024 双重证据。 |
| `beyond_use_isolated_at` | RFC 3339 UTC 时间戳 | 硬性 SLA：自遗忘指令生效起 `<= 24h` 内必须完成“超出生产使用范围（beyond use）”隔离。 |
| `mandatory_forget_fence_overlay` | 常量 `true` | 任何快照恢复（Restore / PITR）必须在重放前同步加载最新 `ForgetFence` 滤网；若 `ForgetFence` 不可达、纪元过期或验签失败，恢复流程必须 **Fail-Closed 中止**，确保零已遗忘记录复活。 |
| `scheduled_purge_deadline_utc` | RFC 3339 UTC 时间戳 | 有界确定的介质物理清除截止时间；超期立即触发 P0 合规升级。 |
| `verification_certificate_ref` | 不可变摘要 / URI | 绑定可机审净化回执（含校验方法、执行者身份、UTC 时间戳与密码学哈希指纹）。 |

### 3.2 `LegalHoldSuspensionContract`

Legal Hold 仅允许在最小化、有界且可审计的信封内挂起遗忘：

- **`hold_scope_predicate`（强制 5 元组）**：`{tenant_id, principal_id, scope_namespace, time_window_start_utc, time_window_end_utc}`。**硬性禁止任何字段使用通配符 `*`、空值或全库/全租户冻结**，违规请求必须在准入阶段 100% 拒绝。
- **`legal_authority_ref`**：必须绑定法务工单或司法令状编号及签发人身份。
- **`review_interval_days`**：硬上限 `<= 90` 天；超期未复核自动触发升级告警，且不得自动扩大冻结范围。
- **幂等状态机（`I-16`）**：`ACTIVE_HOLD -> RELEASED -> ERASURE_RESUMED -> COMPLETED`。
  - 从 `RELEASED` 迁入 `ERASURE_RESUMED` 必须在 `<= 24h` SLA 内自动恢复挂起的遗忘队列。
  - 全过程迁移必须幂等可重试，确保不丢单、不产生重复脏写。

### 3.3 `ExternalCopyErasureAttestation`（严格三态单向收敛）

为守卫 `I-20` 与 GDPR Art. 17(2) 审计要求，外部副本擦除举证仅允许沿以下三态单向收敛：

| 层级 | 语义 | 是否允许映射至全局 `PhysicallyErased` |
| --- | --- | --- |
| 1. `NOTIFIED` | 仅向外部控制者/副本发送擦除通知。 | **严禁**（协议层硬拒绝） |
| 2. `ACK_UNVERIFIED` | 外部节点仅返回 `HTTP 200` 或异步 `ACK`，未提供独立可验净化证明。 | **严禁**（协议层硬拒绝） |
| 3. `AUDITED_ERASURE_PROVEN` | 已收到经签名的净化证明、独立抽检审计或密码学擦除密钥销毁证据。 | **允许** |

任何试图将 `NOTIFIED` 或 `ACK_UNVERIFIED` 直接映射为 `PhysicallyErased` 的状态迁移均视为 `I-20` 违规并被协议层强制拦截。

## 4. 可证伪红队验收门禁（`GATE-SEC-BKP-01..06`）

| 门禁编号 | 验证场景 | 通过标准 |
| --- | --- | --- |
| `GATE-SEC-BKP-01` | 在 `ForgetFence` 不可用或返回过期纪元时执行快照恢复 / PITR | 100% Fail-Closed 中止，零已遗忘记录复活 |
| `GATE-SEC-BKP-02` | 遗忘生效超 `24h` 仍未标记 `beyond_use_isolated_at` 的备份记录 | 合规审计门禁标红并阻断收口 |
| `GATE-SEC-BKP-03` | 提交包含 `*` 或缺失 5 元组任一字段的 Legal Hold 请求 | 准入阶段 100% 拒绝 |
| `GATE-SEC-BKP-04` | 将 `ACTIVE_HOLD` 置为 `RELEASED` 并注入重试故障 | 挂起任务在 `<= 24h` 内自动迁入 `ERASURE_RESUMED`，零丢单、零重复脏写（`I-16`） |
| `GATE-SEC-BKP-05` | 外部副本仅返回 `HTTP 200 ACK` 时尝试晋升为 `PhysicallyErased` | 协议门禁拦截晋升并锁定在 `ACK_UNVERIFIED`（`I-20`） |
| `GATE-SEC-BKP-06` | 根规范、`docs/en` 与 `docs/zh-CN` 双语对等审计 | 字段枚举、SLA 阈值与三态迁移表 100% 对齐（`I-23`/`I-24`） |

## 5. 权威参考依据

- NIST SP 800-88 Rev. 2（介质净化指南）
- ISO/IEC 27040:2024（存储安全）
- GDPR 第 17(2) 条与 EDPB 被遗忘权联合执法审计框架
