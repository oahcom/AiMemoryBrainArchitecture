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
- 源版本：e23b3af933a0c82aea6da8cce699ad0eb7964aef

# 防重放 Nonce 留存窗口、时钟偏移信封与 N9 提交前/披露前线性化复核契约（`SEC16-02`）

- **跟踪 Issue**：`#3485`（`SEC16-02`）
- **Stage 1 零碰撞交付**：独立安全契约，闭合 `09-security-governance/phase1-stateless-authorization-ruling-and-adr.md`（§2 L58、§3 L89–92、§4 L104、§5 N7 & N9 L119/L121）的 N7 防重放与 N9 提交前/披露前复核缺口，并作为 `SEC16-06` 导出前 N9 复核的上游线性化协议基座（Stage 2 最小回链待重叠在途 PR 合入后补齐）。
- **关联不变量**：`I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`。
- **责任人**：主责 `Owner I`；协同 `Owner D`、`Owner G`、`Owner H`。

## 1. `AntiReplayWindowContract`（N7 闭环）

- **留存窗口硬不等式**：
  `nonce_retention_ttl_sec >= max_token_lifetime_sec + 2 * max_clock_skew_sec + gc_safety_margin_sec`
  （默认基线 `420s >= 300s + 2*30s + 60s`，具体数值按 `I-22` 标记 `[TO_VALIDATE]`）。校验器本地配置的（严禁调用方控制的）`uint64` 参数 `max_clock_skew_sec` MUST 满足硬上限 `0 < max_clock_skew_sec <= 300` 秒（`300s` 硬上限；暂定默认基线 `30s` `[TO_VALIDATE]`），且留存窗口下界 MUST 采用受检 `uint64` 算术求值；`max_clock_skew_sec == 0`、`> 300` 或 `uint64` 溢出 MUST 按 Fail-Closed 拒收为 `AUTHORIZATION_INDETERMINATE`。
- **复合主键**：`(issuer_id, tenant_id, principal_id, nonce_or_jti)`。
- **原子首次消费**：首次消费记录 MUST 执行单条原子操作（`INSERT ... ON CONFLICT DO NOTHING` 或分布式 CAS，要求 `rows_affected == 1`）。非原子 `SELECT` 后 `INSERT` 查重写入 MUST NOT 被使用。重复或重放 Nonce MUST 拒收并返回 `ERR_ANTIREPLAY_NONCE_REPLAY -> AUTHORIZATION_INDETERMINATE`。
- **饱和 Fail-Closed**：防重放存储满载或不可达时，对未过期 Nonce 的 LRU 驱逐 MUST NOT 发生（阻断 `CVE-2026-65905` 类窗口上界绕过）。PEP MUST Fail-Closed 并返回 `ERR_ANTIREPLAY_STORE_SATURATED -> AUTHORIZATION_INDETERMINATE`。

## 2. `ClockSkewAndExpiryEnvelope` 与幂等键正交分离（`I-16`）

- **时间序硬约束**：PEP MUST 强制校验 `0 < max_clock_skew_sec <= 300` 秒（`300s` 硬上限；暂定默认基线 `30s` `[TO_VALIDATE]`）、`iat <= nbf < exp`、`exp - iat <= max_token_lifetime_sec` 及受检 `uint64` 时间边界 `iat <= now.checked_add(max_clock_skew_sec)`、`nbf <= now.checked_add(max_clock_skew_sec)` 与 `now < exp.checked_add(max_clock_skew_sec)`；`max_clock_skew_sec == 0`、`> 300`、`uint64` 溢出、不可信时钟回退或任意越界 MUST 按 Fail-Closed 拒收为 `AUTHORIZATION_INDETERMINATE`。在途执行预算 MUST 受 `CLOCK_MONOTONIC` 约束。
- **严格正交（`auth_request_nonce != bmcp_idempotency_key`）**：
  - 两者相等 MUST 立即拒收并返回 `ERR_AUTH_NONCE_CONFLATED_WITH_IDEMPOTENCY_KEY -> AUTHORIZATION_INDETERMINATE`。
  - 合法 `I-16` 重试复用同一 `bmcp_idempotency_key`，且 MUST 铸造全新 `auth_request_nonce` 与 `iat`。

## 3. `N9LinearizationRecheckProtocol`（N9 闭环）

- **Phase 1（单存储 SQLite 原子事务与带围栏披露）**：在同一 `BEGIN IMMEDIATE` `SqliteUnitOfWork` 事务 `COMMIT` 前，PEP MUST 原子复核 `(principal_revoked == false, i_permission_epoch == pinned_epoch, authoritative_forget_fence_generation == pinned_fence)`。读路径与导出路径 MUST 缓冲受保护响应字节，并在单节点串行化披露屏障（持有与并发主体撤销、`PermissionEpoch` 推进及 `ForgetFence` 推进串行化的 SQLite 纪元/围栏读屏障互斥锁）下执行 `N9_POST_READ_EPOCH_CHECK`，将其原子绑定至首字节披露线性化点；任意并发推进或权威源不可达 MUST 中止外发，确保零字节披露。
- **Phase 2+（分布式/拆仓提交与披露线性化）**：
  - **带围栏原子提交**：写路径 MUST 将最终 `(principal_revoked == false, i_permission_epoch == pinned_epoch, authoritative_forget_fence_generation == pinned_fence)` 复核与受保护提交绑定为存储线性化点处的不可分割带围栏比较并提交操作（fencing-token / OCC 条件写）；任意在提交前竞态发生的主体撤销或纪元/围栏推进 MUST 触发存储协调器原子中止，确保零落盘写入。
  - **带围栏披露前屏障**：读路径与导出路径 MUST 缓冲受保护响应字节，直至线性化 `ReadIndex` / 带围栏权威屏障在首字节外发前的披露线性化点确认已钉住的 `(principal_revoked == false, i_permission_epoch == pinned_epoch, authoritative_forget_fence_generation == pinned_fence)` 仍成立；任意并发推进或权威源不可达 MUST 中止外发，确保零字节披露。
- **Fail-Closed 状态迁徙**：任意主体撤销、纪元/围栏漂移或权威源不可达 MUST 将单请求状态机从 `VALIDATED` 转迁为 `REJECTED`（撤销或 `PermissionEpoch` 推进返回 `PERMISSION_EPOCH_STALE`，`ForgetFence` 推进或围栏不可验证返回 `AUTHORIZATION_INDETERMINATE`，权威源不可达返回 `POLICY_UNAVAILABLE`），零提交、零字节披露。

## 4. 可证伪红队验收门禁（`GATE-SEC16-02-01..06`）

- `GATE-SEC16-02-01`：对同一 `(issuer_id, tenant_id, principal_id, nonce_or_jti)` 并发发起 64 路请求，严格仅 1 路成功，其余 63 路重放拒绝。
- `GATE-SEC16-02-02`：防重放存储满载后重放未过期 Nonce，必返 `ERR_ANTIREPLAY_STORE_SATURATED`（0 次 LRU 驱逐放行）。
- `GATE-SEC16-02-03`：注入 `exp - iat > max_token_lifetime_sec`、超 `max_clock_skew_sec` 或窗口上界重放（`CVE-2026-65905` 类），100% 拒绝。
- `GATE-SEC16-02-04`：`auth_request_nonce == bmcp_idempotency_key` 100% 返回 `ERR_AUTH_NONCE_CONFLATED_WITH_IDEMPOTENCY_KEY`；复用 `bmcp_idempotency_key` 配合新 `auth_request_nonce` 按 `I-16` 幂等返回原结果。
- `GATE-SEC16-02-05`：在不削弱原子提交或披露前屏障的前提下，在两类互不矛盾的线性化场景下确定性注入全部四类 N9 故障——(a) 主体撤销（`PERMISSION_EPOCH_STALE`）、(b) `PermissionEpoch` 推进（`PERMISSION_EPOCH_STALE`）、(c) `ForgetFence` 推进（`AUTHORIZATION_INDETERMINATE`）、(d) 权威源不可达（`POLICY_UNAVAILABLE`）：(1) 在初次鉴权与最终复核之间注入，或通过强制竞争更新线性化于受保护原子提交/披露前屏障之前，100% 触发 `VALIDATED -> REJECTED` 并返回精确错误码，零落盘写入、零明文外泄；(2) 在相反的串行化顺序下（受保护原子提交或披露前屏障先于并发主体撤销或纪元/围栏推进赢得线性化竞态），受保护操作严格线性化于后续更新之前并完成，不破坏屏障原子性。
- `GATE-SEC16-02-06`：同变更集双语公式、错误码、RFC 2119 规范词与状态迁移 100% 对等（`I-23`/`I-24`）。

## 5. 一手规范参考

- [IETF RFC 9449 — OAuth 2.0 Demonstrating Proof of Possession (DPoP)](https://datatracker.ietf.org/doc/html/rfc9449)
- [IETF RFC 9421 — HTTP Message Signatures](https://www.rfc-editor.org/info/rfc9421/)
- [IETF RFC 7519 — JSON Web Token (JWT)](https://www.rfc-editor.org/info/rfc7519/)
- [NIST SP 800-63B-4 — Digital Identity Guidelines](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-63B-4.pdf)
- [OWASP — Webhook Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Webhook_Security_Cheat_Sheet.html)
- [NVD — CVE-2026-65905](https://nvd.nist.gov/vuln/detail/cve-2026-65905)
