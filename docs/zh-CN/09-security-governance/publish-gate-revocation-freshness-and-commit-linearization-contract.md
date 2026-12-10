---
document_metadata:
  domain: "security-governance"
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
        - "Issue #3496 (SEC17-01)：发布门禁撤销新鲜度与提交线性化契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3496（SEC17-01）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "密码学撤销新鲜度证明信封与单原子可见性提交线性化协议（闭合 CR-P1-01 与 PublishDerivedIfFenceCurrent TOCTOU 窗口）"
    canonical_scope_id: "security-governance/publish-gate-revocation-freshness-linearization"
    canonical_scope_keywords:
      - "publish-gate"
      - "revocation-freshness"
      - "commit-linearization"
      - "cr-p1-01"
      - "sec17-01"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "09-security-governance/publish-gate-revocation-freshness-and-commit-linearization-contract.md"
    en: "docs/en/09-security-governance/publish-gate-revocation-freshness-and-commit-linearization-contract.md"
    zh-CN: null
  steward: "Owner I（主责：安全与授权）、Owner D（记忆大脑）、Owner G（存储与上下文）"
---
# 发布门禁撤销新鲜度与提交线性化契约（`SEC17-01` / `CR-P1-01`）

- 源规范：[根级完整规范文档](../../../09-security-governance/publish-gate-revocation-freshness-and-commit-linearization-contract.md)
- 源文件版本：208f448758f75e101ece5b574fbb7d80717cdd36
- 英文对应：[Publish Gate Revocation Freshness and Commit Linearization Contract](../../en/09-security-governance/publish-gate-revocation-freshness-and-commit-linearization-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3496` 的 Stage-1 纯架构契约；绑定 `I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`，不引入 `I-25`；协同 `03-memory-brain/forget-fence-operation-and-publication-gate.md`，不重复 `SEC16-01`/`SEC16-02`/`SR20-01`）。
## 1. `AuthoritativeFreshnessProofEnvelope`
- 绑定 `policy_domain_id`、`principal_id`、`scope_id`、`action_digest`（操作名、派生制品摘要、规范化 scope、期望 `ForgetFenceGeneration`、幂等键）、`permission_epoch`、`revocation_watermark`、`issued_at_utc`、`commit_validity_window_ms`（`[TO_VALIDATE]`）与 `signature`（`Owner I` Ed25519 / ECDSA P-256）；硬禁调用方自报裸 `permission_epoch`、未经信封校验的整数比较及复用 `SEC16-01` 缓存（强制 `BYPASS_DECISION_CACHE_LINEARIZABLE`）。
## 2. `PublishVisibilityCommitLinearizationProtocol`
- 强制 Phase 1 单原子 `STAGED_INVISIBLE` -> `VISIBLE` CAS 与 Phase 2+ 双 Raft `ReadIndex` + apply 阶段 `CAS_FLIP_VISIBLE`。`Owner I` MUST NOT 在收到 `Owner G` 持久化 `RevocationFenceBarrier` ACK 或排空 `commit_validity_window_ms + max_clock_skew_ms`（`[TO_VALIDATE]`）前返回 `REVOCATION_EFFECTIVE`。
- 优先级：`1) ERR_CALLER_EPOCH_FORBIDDEN > 2) ERR_LINEARIZATION_INDETERMINATE_FAIL_CLOSED > 3) ERR_FRESHNESS_PROOF_EXPIRED > 4) ERR_REVOCATION_PRECEDED_COMMIT`。超时重试遵循 `I-16`，MUST 重新向 `Owner I` 获取新鲜证明。
## 3. 可证伪验收门禁（`GATE-SEC17-01-01`..`06`）
- `GATE-SEC17-01-01`：注入延迟执行 1,000 组并发发布/撤销；`REVOCATION_EFFECTIVE` 后零旧证明可见，阻断提交返回 `ERR_REVOCATION_PRECEDED_COMMIT`。
- `GATE-SEC17-01-02`：以 `ALLOW` 预热缓存后撤销，要求 `cache_hit = false`，`Owner G` 拒绝全部旧证明重放。
- `GATE-SEC17-01-03`：对调用方自报 epoch、篡改 scope/制品摘要及非 Owner I 签名返回 `ERR_CALLER_EPOCH_FORBIDDEN`。
- `GATE-SEC17-01-04`：将 Raft apply 延迟超有效窗口并注入超偏差未来时间戳，返回 `ERR_FRESHNESS_PROOF_EXPIRED`。
- `GATE-SEC17-01-05`：隔离退位 `Owner G` Leader 或分区 I/G 屏障通道，返回 `ERR_LINEARIZATION_INDETERMINATE_FAIL_CLOSED` 并证明同幂等键重试不可绕过已提交撤销。
- `GATE-SEC17-01-06`：核验全部数值阈值为 `[TO_VALIDATE]`（`I-22`）且根/EN/ZH 1:1 对齐（`I-23`/`I-24`）。
## 4. 校验、定序与重试契约
### 4.1 证明校验
`Owner G` MUST 先校验受信任 `Owner I` 签名与完整 `action_digest` 再消费任何字段（单动作单 scope）。消费者 MUST NOT 依据调用方整数推断顺序；新鲜度来自 `Owner I` 线性化读取与签名水位。`issued_at_utc` 与 `commit_validity_window_ms` 按可信时间/偏差策略校验（`I-22` `[TO_VALIDATE]`，无生产默认值）；无效、过期或超偏差证明在可见性前拒绝。
### 4.2 线性化与撤销生效语义
Phase 1 中原子 CAS 是唯一可见性线性化点；预检不得授权异步翻转。Phase 2+ 由 `Owner I`/`Owner G` `ReadIndex` 与持久化 Raft apply + 幂等记录决定提交结果。apply 后响应丢失属结果未知：调用方 MUST 协调同一幂等键，MUST NOT 假定中止而发起新可见性尝试。`Owner I` 仅在持久化 `RevocationFenceBarrier` ACK 或完整有效期+偏差排空（`[TO_VALIDATE]`）后发布 `REVOCATION_EFFECTIVE`；否则双方均失败封闭。
### 4.3 确定性失败矩阵
| 条件 | 必须结果 |
|---|---|
| 调用方提供 epoch、篡改 scope/制品/动作或非 Owner I 签名 | `ERR_CALLER_EPOCH_FORBIDDEN`；不得写入可见性 |
| I/G `ReadIndex` 法定多数/Leader 失败、退位 Leader 或缺屏障 ACK | `ERR_LINEARIZATION_INDETERMINATE_FAIL_CLOSED`；不得写入可见性或 `REVOCATION_EFFECTIVE` |
| 证明过期、`issued_at_utc` 超偏差或 apply 晚于有效窗口 | `ERR_FRESHNESS_PROOF_EXPIRED`；不得写入可见性 |
| 已提交撤销水位/屏障先于可见性线性化 | `ERR_REVOCATION_PRECEDED_COMMIT`；不得写入可见性 |
| 提交响应丢失或结果不可证明 | `ERR_LINEARIZATION_INDETERMINATE_FAIL_CLOSED`；协调同一幂等键 |
| 分区、脑裂或失去法定多数 | 以 indeterminate 失败封闭；恢复后重读权威状态并按 `I-16` 重取证明 |
重叠条件按 §2 优先级（仅当权威定序已知时返回 `ERR_REVOCATION_PRECEDED_COMMIT`）。超时或 Leader 变更重试 MUST 按 `I-16` 重取新鲜证明并重校验 `action_digest` 与幂等键。
## 5. 符合性门禁与证据状态
`GATE-SEC17-01-01..06` 为验收标准而非执行证据；**运行时/集成/并发测试：`NOT RUN`**。门禁数值均为测试目标或 `[TO_VALIDATE]`（`I-22`）；`I-23`/`I-24` 约束双语一致性；`I-01..I-24` 不变（无 `I-25`）。
## 6. 外部参考与实现边界
Raft ReadIndex、Zanzibar 因果新鲜度、Spanner commit-wait、NIST SP 800-207 与 OAuth 撤销指南仅作外部设计参考（不声称实现、认证或仓库 SLO）。纯架构契约：零 crate、Rust、Python CI 或运行时代码变更。
## 7. 与既有 Forget Fence 契约的关系
Stage 1 仅新增本规范及 EN/ZH 镜像；向 `03-memory-brain/forget-fence-operation-and-publication-gate.md` 的回链延后至重叠 PR `#3461` 稳定后完成，不免除后续可追溯性更新。
