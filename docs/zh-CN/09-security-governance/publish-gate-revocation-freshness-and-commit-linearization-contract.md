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
      last_verification_note: "Issue #3496（SEC17-01 发布门禁撤销新鲜度与提交线性化）的规范性纯架构契约；运行时实现与 Owner 批复单独追踪。"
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
    canonical_scope: "SEC17-01 publish-gate revocation freshness proof and commit linearization contract closing CR-P1-01 and PublishDerivedIfFenceCurrent TOCTOU window (Issue #3496)"
    canonical_scope_id: "security-governance/publish-gate-revocation-freshness-and-commit-linearization"
    canonical_scope_keywords:
      - sec17-01
      - publish-gate
      - revocation-freshness
      - commit-linearization
      - toctou
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/publish-gate-revocation-freshness-and-commit-linearization-contract.md"
    en: "docs/en/09-security-governance/publish-gate-revocation-freshness-and-commit-linearization-contract.md"
    zh-CN: null
---

# SEC17-01 发布门禁撤销新鲜度与提交线性化契约

- 版本：1.0.0-draft
- 状态：**Draft / 规范性架构目标**
- 源规范：[规范性原文](../../../09-security-governance/publish-gate-revocation-freshness-and-commit-linearization-contract.md)
- 源版本：900158367c543c26460fa4d9feb01fb1abf9902e
- 归属：主责 `Owner I`（Security/Auth）；协审 `Owner D`（Memory Brain）、`Owner G`（Storage/Context）
- 锚定不变量：`I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`（严禁新增 `I-25`）
- 范围：收口 Issue `#3496`（`CR-P1-01` 与 `PublishDerivedIfFenceCurrent` TOCTOU 窗口）的 Stage 1 独立纯架构契约；与 `SEC16-01`（`#3484`）、`SEC16-02`（`#3485`）及 `SR20-01` 零重叠。Stage 2 对 `03-memory-brain/forget-fence-operation-and-publication-gate.md`（L308、L362、L367、L495-496）的最小回链待重叠 PR 合入后执行。

## 1. 威胁模型与红队基线

1. `03-memory-brain/forget-fence-operation-and-publication-gate.md` 在跨模块授权新鲜度（L308）、`PublishDerivedIfFenceCurrent` 与权限撤销定序（L362）、调用方自报 `epoch` 拒绝协议（L367）以及最终提交点 `PermissionEpoch` 线性化（L495-496）仍处于 OPEN 状态，暴露出与 ZooKeeper `setACL` 竞态（`CVE-2026-100235`）、会话撤销竞态（`CVE-2026-123804`）及 Zanzibar "New Enemy" 异常同构的 CWE-367 TOCTOU 窗口。
2. 本契约对标 Google Zanzibar `Zookie` 因果新鲜度、Spanner 有界 commit-wait 排空、Raft `ReadIndex` 线性化领导权屏障、NIST SP 800-207 逐事务 PEP/PDP 校验以及 IETF OAuth 撤销安全实践（`RFC 7009`、`RFC 9700`、`RFC 9770`）。

## 2. `AuthoritativeFreshnessProofEnvelope` 契约

1. `Owner I` MUST 签发并签名（Ed25519 或 ECDSA P-256）`AuthoritativeFreshnessProofEnvelope`，绑定 `policy_domain_id`、`principal_id`、`scope_id`、`action_digest`（含操作名、派生制品哈希、目标 scope、期望 `ForgetFenceGeneration` 与幂等键）、`permission_epoch`、`revocation_watermark`、`issued_at_utc`、`commit_validity_window_ms`（`TO_VALIDATE`，`I-22`）与 `signature`。
2. `Owner I` 在签发发布证明时 MUST 强制启用 `BYPASS_DECISION_CACHE_LINEARIZABLE`，且 MUST NOT 复用 `SEC16-01` 决策缓存中的 `ALLOW` 条目。
3. `Owner G` 在提交点 MUST 对 `Owner I` 签名与 `action_digest` 执行密码学校验；`Owner G` MUST NOT 接受调用方自报的裸 `permission_epoch` 或依赖未签名的裸整数比较。

## 3. `PublishVisibilityCommitLinearizationProtocol`（单原子指针翻转）

1. **Phase 1（同库原子事务）**：`Owner D` MUST 先以 `STAGED_INVISIBLE` 写入派生制品；`Owner G` MUST 在单一 `SERIALIZABLE` 或行锁 CAS 事务内原子校验 `AuthoritativeFreshnessProofEnvelope`、`ForgetFenceGeneration`（`I-20`）、`PermissionEpoch` 与 `revocation_watermark`，并直接翻转可见性为 `VISIBLE`，杜绝“已批待显”中间窗口。
2. **Phase 2+（跨共识组双 `ReadIndex` 与撤销围栏）**：`Owner I` MUST 经 Raft `ReadIndex` 屏障后签发证明；`Owner G` MUST 经 Raft `ReadIndex` 确认领导权并在 Raft apply 阶段执行原子 `CAS_FLIP_VISIBLE`。
3. **撤销可见性屏障**：在收到 `Owner G` 持久化 `RevocationFenceBarrier` ACK 或完成 `commit_validity_window_ms + max_clock_skew_ms`（`TO_VALIDATE`，`I-22`）有界排空前，`Owner I` MUST NOT 返回 `REVOCATION_EFFECTIVE`。

## 4. 失败封闭错误码优先级与重试语义

| 优先级 | 错误码 | 触发条件 |
|---|---|---|
| 1 | `ERR_CALLER_EPOCH_FORBIDDEN` | 调用方裸 `epoch`、非 `Owner I` 签名，或 `scope_id` / `artifact_content_hash` / `action_digest` 被篡改。 |
| 2 | `ERR_LINEARIZATION_INDETERMINATE_FAIL_CLOSED` | `Owner G` 旧 Leader 分区、`ReadIndex` 失败，或 `I <-> G` `RevocationFenceBarrier` 通道中断。 |
| 3 | `ERR_FRESHNESS_PROOF_EXPIRED` | Apply 延迟超过 `commit_validity_window_ms`（`TO_VALIDATE`）或时钟偏差超过 `max_clock_skew_ms`（`TO_VALIDATE`）。 |
| 4 | `ERR_REVOCATION_PRECEDED_COMMIT` | `CAS_FLIP_VISIBLE` 前已提交的 `PermissionEpoch` 或 `revocation_watermark` 已推进至证明之后。 |

1. 提交前遭遇不确定超时时，调用方使用同幂等键重试（`I-16`）MUST 重新向 `Owner I` 申请新鲜证明，且 MUST NOT 绕过任何已提交的撤销。

## 5. 六条可证伪红队 CI 与符合性门禁

| 门禁 ID | 对抗场景 | 强制断言 |
|---|---|---|
| `GATE-SEC17-01-01` | 注入 1,000 组随机延迟并发 `(PublishDerivedIfFenceCurrent, RevokePermission)` 竞态 | `REVOCATION_EFFECTIVE` 后 0% 撤销前证明变为 `VISIBLE`；被拦截项 100% 返回 `ERR_REVOCATION_PRECEDED_COMMIT`。 |
| `GATE-SEC17-01-02` | 预热 `SEC16-01` 缓存 `ALLOW` 后立即撤销，再申请发布证明并重放旧证明 | 证明签发强制 `cache_hit = false`；旧证明在 `Owner G` 100% 被拒收。 |
| `GATE-SEC17-01-03` | 提交裸 `permission_epoch`、篡改 `scope_id` / `artifact_content_hash` 或伪造签名 | 100% 返回 `ERR_CALLER_EPOCH_FORBIDDEN`。 |
| `GATE-SEC17-01-04` | 延迟 Raft apply 超过 `commit_validity_window_ms`（`TO_VALIDATE`）或注入超偏未来时间 | 100% 返回 `ERR_FRESHNESS_PROOF_EXPIRED`。 |
| `GATE-SEC17-01-05` | 隔离 `Owner G` 旧 Leader 或阻断 `I <-> G` 屏障通道，恢复后用同幂等键重试 | 100% 以 `ERR_LINEARIZATION_INDETERMINATE_FAIL_CLOSED` 失败封闭；恢复后重试遵守 `I-16` 不绕过撤销。 |
| `GATE-SEC17-01-06` | `I-22` / `I-23` / `I-24` 纯架构与双语对等校验 | 全部延迟与窗口阈值标注 `TO_VALIDATE`；主文档与 EN/ZH-CN 章节、字段、错误码与门禁 1-to-1 对等。 |
