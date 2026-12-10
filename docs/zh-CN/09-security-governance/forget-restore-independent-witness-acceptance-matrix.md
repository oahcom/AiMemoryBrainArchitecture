---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance (Owner D logical Fence; Owner I Witness adjudication)"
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
      last_verified_date: "2026-12-10"
      last_verification_note: "Pure-architecture contract for Issue #3064; does not claim runtime external Witness or TTL hard enforcement has shipped."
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
    canonical_scope: "Pure-architecture Forget/Restore independent Witness gap mapping and repeatable acceptance matrix for Issue #3064"
    canonical_scope_id: "security-governance/forget-restore-independent-witness-acceptance-matrix"
    canonical_scope_keywords:
      - "forget"
      - "restore"
      - "anti-rollback"
      - "witness"
      - "acceptance-matrix"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/forget-restore-independent-witness-acceptance-matrix.md"
    en: "docs/en/09-security-governance/forget-restore-independent-witness-acceptance-matrix.md"
    zh-CN: null
---

# Forget / Restore 独立 Witness 实现差距映射与恢复验收矩阵

- 源规范：[09-security-governance/forget-restore-independent-witness-acceptance-matrix.md](../../../09-security-governance/forget-restore-independent-witness-acceptance-matrix.md)
- 源版本：d0667b25893f60bc9894e0b1b7fcb1ff2f5262b0
- English mirror：[EN](../../en/09-security-governance/forget-restore-independent-witness-acceptance-matrix.md)


## 1. 权威边界与纯架构范围

Owner D 持有单调 Forget Fence 签发、代际与提交游标的唯一逻辑权威；Owner I 治理独立故障域 Witness 裁决与恢复防回滚策略。本契约面向 Issue #3064 定义纯架构级验收标准，不修改 `crates/**`，且 MUST NOT 被解释为运行时外部 Witness 校验或 TTL 硬强制已经交付。

## 2. 核心实现差距映射

| 差距编号 | 架构要求 | 当前基线差距 | Fail-Closed 规则 |
|---|---|---|---|
| GAP-W1 | 独立故障域 Witness 新鲜度（`LocalHardwareWitness` / `CloudExternalWitness`） | 本地文件 HMAC Anchor 校验位于本机故障域，并非独立故障域 Witness 新鲜度证明。 | 候选激活 MUST NOT 将本地 HMAC Anchor 校验视为外部 Witness 新鲜度。 |
| GAP-W2 | 可检测整机回滚的外部单调控制面 | 本地 Live Authority 比较无法检测将候选与在线状态一并回滚的整机/整盘回滚。 | 恢复校验 MUST 拒绝仅依赖本地水位相等的放行判定。 |
| GAP-W3 | 介质级物理擦除证明 | 逻辑 Forget 与应用层覆写或 unlink 无法证明重映射介质块或底层快照已完成物理擦除。 | 文档与遥测 MUST NOT 将逻辑覆写夸大为物理介质擦除。 |
| GAP-W4 | `tombstone_retention_ttl > max_backup_retention_ttl` 运行时硬强制 | `restore_gate.rs` 尚未实现带有限正值备份保留期证据上界的硬强制校验。 | 缺失、非正、无界或缺乏证据支持的备份 TTL MUST 强制隔离。 |
| GAP-W5 | 已禁用的遗留 Fence 基线与诚实清理声明 | 遗留 Event Store 模式保持可读，而 `forget_fence.rs` 中本地 `record_forget()` 与 `restore_backup()` 保持禁用；恢复激活清理同时存在尽力而为与返回错误路径。 | 清理结果 MUST NOT 被夸大为有保证的零残留物理清除。 |

## 3. 可重复恢复验收矩阵（全部状态禁止 Active）

以下每种失败状态均为独立、可重复的故障注入测试。在全部四种状态下，进入 `Active` MUST 被禁止，候选状态 MUST 保持 `QUARANTINED` 或 Fail-Closed 拒绝激活。

| 失败状态 | 触发条件 | 必需裁决 | 必需隔离与错误状态 |
|---|---|---|---|
| Witness ACK 丢失 | Witness ACK 缺失、超时、不可达或密码学校验无效。 | MUST 拒绝激活并保持 `QUARANTINED`。 | 记录缺失 ACK 证据；禁止 `Active`。 |
| 提交后崩溃（Scenario B） | D 已持久化提交第 `N+1` 代，但 Witness 在崩溃前未持久化确认 `N+1`。 | MUST 隔离候选并要求独立 D 账本对账证据。 | 对账完成前阻断服务；禁止 `Active`。 |
| 过期备份恢复（Scenario A） | Witness 或 D 权威已持久化推进至 `N+1` 而恢复了第 `N` 代，含导致本地 Live Authority 同步过期的整机回滚。 | MUST 以 `StaleVersion` 回滚隔离拒绝激活。 | 维持 `QUARANTINED` 隔离；禁止 `Active`。 |
| TTL 越界 | `tombstone_retention_ttl <= max_backup_retention_ttl`，或备份 TTL 未知、无界、非正或缺少备份目录证据支持。 | MUST 拒绝激活并保持 `QUARANTINED`。 | 输出 TTL 越界拒绝证据；禁止 `Active`。 |

## 4. 必需故障注入证据记录

每次可重复验收运行 MUST 记录：fixture 或快照 ID 与摘要、D 账本标识、Witness 标识与高水位线、TTL 输入（适用时）、校验裁决、进程退出或错误状态以及最终隔离状态。重跑 MUST NOT 覆盖先前失败记录，进程重启 MUST NOT 自动解除 `QUARANTINED` 候选的隔离状态。
