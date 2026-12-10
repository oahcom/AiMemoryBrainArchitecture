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
    source: "09-security-governance/anti-replay-nonce-window-and-pre-commit-recheck-contract.md"
    en: "docs/en/09-security-governance/anti-replay-nonce-window-and-pre-commit-recheck-contract.md"
    zh-CN: null
---

- 源规范：[09-security-governance/anti-replay-nonce-window-and-pre-commit-recheck-contract.md](../../../09-security-governance/anti-replay-nonce-window-and-pre-commit-recheck-contract.md)
- 源版本：322f9ff691deb90ecf095fee6a05deb51cc108d0

# 防重放 Nonce 留存窗口、时钟偏移信封与 N9 提交前/披露前线性化复核契约（`SEC16-02`）

- **跟踪 Issue**：`#3485`（`SEC16-02`）
- **Stage 1 零碰撞交付**：独立安全契约，闭合 `09-security-governance/phase1-stateless-authorization-ruling-and-adr.md` 的 N7 防重放与 N9 提交前/披露前复核缺口（Stage 2 最小回链待重叠在途 PR 合入后补齐）。
- **关联不变量**：`I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`。
- **责任人**：主责 `Owner I`；协同 `Owner D`、`Owner G`、`Owner H`。

## 1. `AntiReplayWindowContract`（N7 闭环）

- **留存窗口硬不等式**：
  `nonce_retention_ttl_sec >= max_token_lifetime_sec + 2 * max_clock_skew_sec + gc_safety_margin_sec`
  （默认基线 `420s >= 300s + 2*30s + 60s`，具体数值按 `I-22` 标记 `[TO_VALIDATE]`）。
- **复合主键**：`(issuer_id, tenant_id, principal_id, nonce_or_jti)`。
- **原子首次消费**：MUST 执行单条原子操作（`INSERT ... ON CONFLICT DO NOTHING` 或分布式 CAS，要求 `rows_affected == 1`），严禁 `SELECT` 后 `INSERT` 竞态。
- **饱和 Fail-Closed**：防重放存储满载或不可达时，严禁 LRU 驱逐未过期 Nonce（阻断 `CVE-2026-65905` 类窗口绕过），MUST 返回 `ERR_ANTIREPLAY_STORE_SATURATED -> AUTHORIZATION_INDETERMINATE`。

## 2. `ClockSkewAndExpiryEnvelope` 与幂等键正交分离（`I-16`）

- **时间序硬约束**：强制 `iat <= nbf < exp`、`exp - iat <= max_token_lifetime_sec`、`iat/nbf <= now + max_clock_skew_sec`、`now < exp + max_clock_skew_sec`；在途执行预算 MUST 受 `CLOCK_MONOTONIC` 约束。
- **严格正交（`auth_request_nonce != bmcp_idempotency_key`）**：
  - 两者相等 MUST 立即拒收并返回 `ERR_AUTH_NONCE_CONFLATED_WITH_IDEMPOTENCY_KEY`。
  - 合法 `I-16` 重试复用同一 `bmcp_idempotency_key`，但必须铸造全新 `auth_request_nonce` 与 `iat`。

## 3. `N9LinearizationRecheckProtocol`（N9 闭环）

- **Phase 1（单存储原子事务）**：在同一原子写事务工作单元提交前原子复核 `(principal_revoked == false, i_permission_epoch == pinned_epoch, authoritative_forget_fence_generation == pinned_fence)`；读路径在字节外发前 MUST 执行 `N9_POST_READ_EPOCH_CHECK`。
- **Phase 2+（分布式/拆仓）**：提交与披露前执行带围栏的线性化 OCC / ReadIndex 复核；任何漂移立即将状态机从 `VALIDATED` 转迁为 `REJECTED`，零提交、零字节披露。

## 4. 可证伪红队验收门禁（`GATE-SEC16-02-01..06`）

- `GATE-SEC16-02-01`：对同一 `(issuer_id, tenant_id, principal_id, nonce_or_jti)` 并发发起 64 路请求，严格仅 1 路成功，其余 63 路重放拒绝。
- `GATE-SEC16-02-02`：防重放存储满载后重放未过期 Nonce，必返 `ERR_ANTIREPLAY_STORE_SATURATED`（0 次 LRU 驱逐放行）。
- `GATE-SEC16-02-03`：注入 `exp - iat > max_token_lifetime_sec`、超 `max_clock_skew_sec` 或窗口上界重放（`CVE-2026-65905` 类），100% 拒绝。
- `GATE-SEC16-02-04`：`auth_request_nonce == bmcp_idempotency_key` 100% 返回 `ERR_AUTH_NONCE_CONFLATED_WITH_IDEMPOTENCY_KEY`；复用 `bmcp_idempotency_key` 配合新 `auth_request_nonce` 按 `I-16` 幂等返回原结果。
- `GATE-SEC16-02-05`：在鉴权通过与 `COMMIT`/字节披露之间注入主体撤销或 `ForgetFence` 抬升，100% 转入 `REJECTED`，零落盘、零明文外泄。
- `GATE-SEC16-02-06`：同变更集双语公式、错误码与状态迁移 100% 对等（`I-23`/`I-24`）。

## 5. 一手规范参考

- [IETF RFC 9449 — OAuth 2.0 Demonstrating Proof of Possession (DPoP)](https://datatracker.ietf.org/doc/html/rfc9449)
- [IETF RFC 9421 — HTTP Message Signatures](https://www.rfc-editor.org/info/rfc9421/)
- [IETF RFC 7519 — JSON Web Token (JWT)](https://www.rfc-editor.org/info/rfc7519/)
- [NIST SP 800-63B-4 — Digital Identity Guidelines](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-63B-4.pdf)
- [NVD — CVE-2026-65905](https://nvd.nist.gov/vuln/detail/cve-2026-65905)
