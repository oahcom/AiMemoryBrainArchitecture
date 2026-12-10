---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance（候选 SEC16-01 契约；待 Owner 裁决；不声称运行时实现）"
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
        - "AID-2027-410；仅为候选提案，不声明已获规范批准"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "Issue #3484 的候选 SEC16-01 契约；Owner 批准与实现核验尚待完成。"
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
    canonical_scope: "phase2-decision-cache-12d-and-revocable-lease-contract"
    canonical_scope_id: "security-governance/phase2-decision-cache-12d-and-revocable-lease-contract"
    canonical_scope_keywords:
      - "authorization"
      - "decision-cache"
      - "revocable-lease"
      - "phase-2"
      - "sec16-01"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/phase2-decision-cache-12d-and-revocable-lease-contract.md"
---

- 源规范：[规范性原文](../../../09-security-governance/phase2-decision-cache-12d-and-revocable-lease-contract.md)
- 源版本：0af00263c317482293c4a52f744f9145367dff39

# Phase 2 决策缓存（12 维键）与可撤销决策租约契约

> **决策记录状态：** 候选架构契约（`SEC16-01`，Issue `#3484`），目标分支 `release/2026-12-10`。本文档处于 `Draft`、`Unverified`、`Non-Canonical`、`Informative` 状态，待 Owner 裁决。不声称任何 Rust 实现或运行时符合性（`rust-impl-out-of-scope`）。

## 1. 范围、不变量与锚点

本契约关闭 `09-security-governance/phase1-stateless-authorization-ruling-and-adr.md`（§2.1 与 §2.2）中留作 Phase 2 `CANDIDATE` 的 `Decision Cache` 与 `Decision Lease / bounded-stale offline mode` 边界。

- **专题 / Owner**：`SEC16-01` — `Owner I`（主责：安全、鉴权、隔离）、`Owner F`（运行时缓存）、`Owner C`（Agent 集成）、`Owner H`（BMCP 协议）。
- **绑定不变量（严格限定在 `I-01..I-24`）**：`I-13`（显式 Scope 与租户/权限隔离）、`I-16`（重试幂等与撤销重放）、`I-20`（遗忘与撤销覆盖派生缓存）、`I-22`（延迟与 TTL 上界在完成硬件基线实测前标记 `TO_VALIDATE`）、`I-23` / `I-24`（1:1 双语对等）。
- **去重边界**：与 `SEC13-02`（`#3381` `JointEpochVector`）及 `SEC16-05`（`#3488` 分片 `PermissionEpoch` 与高扇出撤销）正交无重叠。

## 2. Phase-1-Guard 激活防火墙

1. 运行态处于 `PHASE_1` 时 MUST NOT 初始化、填充或读取任何鉴权决策缓存或可撤销决策租约。
2. Phase 2 激活 MUST 要求存在由 `Owner I` 签名的有效 DSSE `Phase2ActivationManifest`，并在准入缓存或租约前通过可信密钥验签。
3. 若运行态为 `PHASE_1` 或 `Phase2ActivationManifest` 验签失败，任何缓存或租约读写 MUST Fail-Closed 拒绝并返回 `ERR_PHASE1_CACHE_LEASE_FORBIDDEN`。

## 3. 12 维确定性决策缓存键（`AIMBA-DCK12-v2`）

1. 每条缓存项 MUST 使用对精确 12 维元组执行大端 `uint32` 长度前缀拼接后的 `SHA-256` 作为键：
   `(principal_id, actor_ref, tenant_id, audience, action, scope_digest, resource_class, policy_version_hash, i_permission_epoch, authoritative_forget_fence_generation, delegation_chain_digest, trust_profile_id)`。
2. **跨契约对齐（`SEC16-05`）**：当 Phase 2 `PartitionedPermissionEpochKey` 激活时，`i_permission_epoch` 槽位 MUST 确定性绑定 `(tenant_partition_id, policy_domain_id, partition_epoch, global_security_floor_epoch)`，且 MUST NOT 与 `authoritative_forget_fence_generation` 或 `barrier_epoch` 混用。
3. **高危动作与多级缓存禁令**：
   - 仅纯 `READ` 类鉴权决策 MAY 被缓存。
   - `Forget`、`Write`、`Admin`、`Grant` 与 `Revoke` 动作 MUST NOT 被缓存。
   - 携带 `X-AIMBA-Authz-Source: cache` 标记的响应 MUST NOT 被下游代理或适配器二次缓存。
   - 任何 `DENY` 决策 MUST NOT 被缓存中的 `ALLOW` 覆盖。

## 4. DSSE 可撤销决策租约与单调过期

1. 离线或有界陈旧租约 MUST 使用 DSSE 载荷类型 `application/vnd.aimba.revocable-decision-lease.v2+json` 及 PAE 规范化编码。
2. 租约 TTL 上界（遵循 `I-22`，硬件基线实测前标记 `TO_VALIDATE`）：
   - 常规读层：`max_lease_ttl_ms <= 30_000`（`TO_VALIDATE`）。
   - 敏感读层：`max_lease_ttl_ms <= 5_000`（`TO_VALIDATE`）。
   - 当 `SEC16-05` 水位租约启用时，MUST 满足 `effective_lease_ttl_ms <= min(decision_lease_ttl_ms, watermark_lease_ttl_ms)`。
3. 租约到期判定 MUST 仅基于 `CLOCK_MONOTONIC`（严禁使用壁钟时间），以防时钟回拨延长租约。
4. 租约持有方 MUST 订阅推送撤销水位流；一旦到期、水位落后或 DSSE 验签失败，评估 MUST Fail-Closed 返回 `ERR_LEASE_EXPIRED_FAIL_CLOSED`。

## 5. 负面矩阵（`N1`–`N8`）与红队验收门禁

| 用例 / 门禁 | 触发条件 | 强制 Fail-Closed 行为 |
|---|---|---|
| `N1` / `GATE-SEC16-01-01` | `PHASE_1` 激活或缺失 `Owner I` DSSE `Phase2ActivationManifest` | MUST 返回 `ERR_PHASE1_CACHE_LEASE_FORBIDDEN` |
| `N2` / `GATE-SEC16-01-02` | 12 维元组中任一字段发生变更 | MUST 生成不同 `AIMBA-DCK12-v2` 键且零跨维命中 |
| `N3`–`N4` / `GATE-SEC16-01-03` | `Forget`/`Write`/`Admin`/`Grant`/`Revoke` 或 `X-AIMBA-Authz-Source: cache` | MUST 100% 拒绝写入缓存 |
| `N5`–`N6` / `GATE-SEC16-01-04` | 壁钟回拨超过 `max_lease_ttl_ms` 或租约过期 | MUST 按 `CLOCK_MONOTONIC` 过期并返回 `ERR_LEASE_EXPIRED_FAIL_CLOSED` |
| `N7` / `GATE-SEC16-01-05` | `i_permission_epoch`、`global_security_floor_epoch` 或 `authoritative_forget_fence_generation` 抬升 | MUST 在下一次校验前失效绑定缓存与租约 |
| `N8` / `GATE-SEC16-01-06` | DSSE 验签失败或 `I-23`/`I-24`/`I-22` 漂移 | MUST 拒绝租约；所有 TTL 数值保持 `TO_VALIDATE` |
