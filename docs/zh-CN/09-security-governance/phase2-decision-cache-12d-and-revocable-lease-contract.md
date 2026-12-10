---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Owner I（主责）；Owner F/C/H（跨域联审）"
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
        - "14-ai-development/work-items/AID-2027-406/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Issue #3484（SEC16-01）的 Stage 1 候选架构契约；待 Owner 裁决与运行时核验。"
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
    canonical_scope: "phase2-decision-cache-12d-and-revocable-lease-contract"
    canonical_scope_id: "security-governance/phase2-decision-cache-12d-and-revocable-lease-contract"
    canonical_scope_keywords:
      - "decision-cache"
      - "dck12-v2"
      - "revocable-decision-lease"
      - "sec16-01"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/phase2-decision-cache-12d-and-revocable-lease-contract.md"
    en: "docs/en/09-security-governance/phase2-decision-cache-12d-and-revocable-lease-contract.md"
---

# Phase 2 决策缓存（`AIMBA-DCK12-v2`）与可撤销决策租约契约

- 源规范：[规范性原文](../../../09-security-governance/phase2-decision-cache-12d-and-revocable-lease-contract.md)
- 源版本：489cf0eb8445a9c369b348e2b1402774ec3c70e7
- 责任人：Owner I（主责，安全/鉴权）；Owner F（运行时缓存）；Owner C（Agent 集成）；Owner H（BMCP 协议）
- 状态：**CANDIDATE（Stage 1 架构契约）** — 追踪 Issue `#3484`（`SEC16-01`）；同域政策前伞单 `#1872`；不变量 `I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`。
- 基线锚点：`09-security-governance/phase1-stateless-authorization-ruling-and-adr.md`（§2.1 L66–67、§2.2 L80–83）；与 `SEC16-05`（`#3488`）及 `SEC13-02`（`#3381`）协同。

## 1. 范围、基线锚点与延后上游合入清单

本配套契约收口 Issue `#3484`（`SEC16-01`，同域政策前伞单 `#1872`，不变量 `I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`）的规范缺口。本契约定义机器可检的 `Phase-1-Guard` 激活防火墙、12 维确定性决策缓存键（`AIMBA-DCK12-v2`）、DSSE 签名 `RevocableDecisionLease` 信封以及可证伪红队验收门禁 `GATE-SEC16-01-01` 至 `GATE-SEC16-01-06`。本契约严格保留 24 条核心架构不变量（`I-01`–`I-24`），不新增任何不变量，且不修改运行时代码（`rust-impl-out-of-scope`）。

为保证与当前并发打开的 PR 保持 100% 零文件碰撞，对 `09-security-governance/phase1-stateless-authorization-ruling-and-adr.md`（§2.1/§2.2）的直接回链修改明确延后至 Stage 2 机械折入。

## 2. `Phase-1-Guard` 激活防火墙

1. 当运行态处于 `PHASE_1`，或缺失由 `Owner I` 签发的有效 DSSE `Phase2ActivationManifest`（含缺失、过期或验签失败）时，任何决策缓存或可撤销决策租约的初始化、写入或查询必须（MUST）失败封闭并返回 `ERR_PHASE1_CACHE_LEASE_FORBIDDEN`。
2. 仅靠配置开关严禁（MUST NOT）在缺少已验签 `Phase2ActivationManifest` 的情况下启用 Phase 2 缓存或离线租约。
3. 任何从 `PHASE_2` 回退至 `PHASE_1` 的降级切换必须（MUST）在服务后续请求前立即清空全部本地决策缓存条目并作废全部活跃 `RevocableDecisionLease`。

## 3. 12 维确定性决策缓存键（`AIMBA-DCK12-v2`）

每个 Phase 2 授权缓存键必须（MUST）按下列 12 个严格有序维度执行大端 `uint32` 长度前缀拼接后计算 `SHA-256`。缺失或乱序任一维度必须（MUST）失败封闭并返回 `ERR_DCK12_DIMENSION_MISSING`。

| # | 维度 | 规范性绑定规则 |
|---|---|---|
| 1 | `principal_id` | 规范认证主体标识；严禁（MUST NOT）使用通配符。 |
| 2 | `actor_ref` | 显式执行代理或受托方引用（`I-13`）。 |
| 3 | `tenant_id` | 强租户边界隔离；防止跨租户键混淆（参见 CVE-2026-50202）。 |
| 4 | `audience` | 目标服务或验证器受众标识。 |
| 5 | `action` | 归一化操作动词；必须（MUST）属于纯读可缓存类别。 |
| 6 | `scope_digest` | 规范化请求 Scope 表达式的密码学摘要。 |
| 7 | `resource_class` | 规范记忆或控制面资源类别标识。 |
| 8 | `policy_version_hash` | 被求值策略包的精确摘要。 |
| 9 | `i_permission_epoch` | 权威权限纪元；当 `SEC16-05` 的 `PartitionedPermissionEpochKey` 激活时，该槽位必须（MUST）确定性绑定 `(tenant_partition_id, policy_domain_id, partition_epoch, global_security_floor_epoch)`，严禁（MUST NOT）与 `authoritative_forget_fence_generation` 或 `barrier_epoch` 混用。 |
| 10 | `authoritative_forget_fence_generation` | Owner D 权威遗忘围栏代次（`I-20`）。 |
| 11 | `delegation_chain_digest` | 已验证委托链的规范摘要。 |
| 12 | `trust_profile_id` | 活跃信任与保障配置档标识。 |

### 3.1 高危操作禁令与单跳缓存边界

1. 仅纯 `READ` 类授权决策允许（MAY）进入决策缓存。严禁缓存任何 `Forget`、`Write`、`Admin`、`Grant` 或 `Revoke` 决策，触发时必须（MUST）拒绝并返回 `ERR_CACHE_HIGH_RISK_ACTION_FORBIDDEN`。
2. 任何命中缓存的决策响应必须（MUST）携带头/标记 `X-AIMBA-Authz-Source: cache`。下游组件（适配器、运行时、代理）收到 `X-AIMBA-Authz-Source: cache` 后严禁（MUST NOT）二次缓存，且必须（MUST）拒绝多级缓存叠加并返回 `ERR_MULTIHOP_CACHE_STACKING_FORBIDDEN`。
3. 任何 `DENY` 决策严禁（MUST NOT）被缓存中的 `ALLOW` 覆盖；任何撤销或围栏抬升必须（MUST）在下一校验边界立即使缓存 `ALLOW` 失效。

## 4. DSSE `RevocableDecisionLease` 信封与单调时钟强制约束

离线或有界陈旧授权租约必须（MUST）封装为载荷类型为 `application/vnd.aimba.revocable-decision-lease.v2+json` 的 DSSE 信封，严格绑定完整 `AIMBA-DCK12-v2` 键摘要、签发密钥标识、`issued_at_monotonic_anchor`、`max_lease_ttl_ms` 以及撤销流水位游标。

1. **有界 TTL 封顶（`I-22` `[TO_VALIDATE]`）**：常规读层必须（MUST）强制 `max_lease_ttl_ms <= 30_000 ms` `[TO_VALIDATE]`；敏感读层必须（MUST）强制 `max_lease_ttl_ms <= 5_000 ms` `[TO_VALIDATE]`。当 `SEC16-05` 分片水位租约启用时，验证器必须（MUST）满足 `effective_lease_ttl_ms <= min(decision_lease_ttl_ms, watermark_lease_ttl_ms)`。
2. **单调时钟抗回拨**：租约过期判定必须（MUST）绑定 `CLOCK_MONOTONIC`（严禁依赖壁钟 `CLOCK_REALTIME`）。系统壁钟回拨严禁（MUST NOT）延长租约有效期。
3. **到期与失联失败封闭**：一旦租约到期、撤销水位落后或撤销流断连超出有界租约窗口，验证器必须（MUST）失败封闭并返回 `ERR_LEASE_EXPIRED_FAIL_CLOSED`。

## 5. 负面矩阵（`N1`–`N8`）与失败封闭错误码

| 编号 | 对抗/故障场景 | 强制错误码 | 失败封闭处置 |
|---|---|---|---|
| `N1` | Phase 1 误启或缺失签名 `Phase2ActivationManifest` | `ERR_PHASE1_CACHE_LEASE_FORBIDDEN` | 拒绝缓存/租约初始化与查询。 |
| `N2` | `AIMBA-DCK12-v2` 缺失或截断任一维度 | `ERR_DCK12_DIMENSION_MISSING` | 拒绝键派生；零缓存命中。 |
| `N3` | 企图缓存 `Forget`/`Write`/`Admin`/`Grant`/`Revoke` | `ERR_CACHE_HIGH_RISK_ACTION_FORBIDDEN` | 拒绝写入缓存；强制在线权威鉴权。 |
| `N4` | 下游企图二次缓存 `X-AIMBA-Authz-Source: cache` | `ERR_MULTIHOP_CACHE_STACKING_FORBIDDEN` | 阻断二次缓存；防止陈旧窗口线性叠加。 |
| `N5` | 系统壁钟回拨超过 `max_lease_ttl_ms` | `ERR_LEASE_EXPIRED_FAIL_CLOSED` | 严格按 `CLOCK_MONOTONIC` 准时过期。 |
| `N6` | 重放或续用已过期 `RevocableDecisionLease` | `ERR_LEASE_EXPIRED_FAIL_CLOSED` | 拒绝租约；要求重新在线鉴权。 |
| `N7` | 撤销水位落后于 `i_permission_epoch` 或遗忘围栏 | `ERR_LEASE_REVOKED_WATERMARK_STALE` | 立即作废缓存条目与租约。 |
| `N8` | DSSE PAE 验签失败或密钥不匹配 | `ERR_LEASE_DSSE_SIGNATURE_INVALID` | 失败封闭拒收信封并写入安全审计事件。 |

## 6. 可证伪红队验收门禁

1. **`GATE-SEC16-01-01`（Phase-1-Guard 阻断）**：在 `PHASE_1` 配置或缺失有效 `Owner I` DSSE `Phase2ActivationManifest` 时启用缓存或租约，100% 请求必须（MUST）返回 `ERR_PHASE1_CACHE_LEASE_FORBIDDEN`。
2. **`GATE-SEC16-01-02`（12 维缓存键隔离）**：变更 `AIMBA-DCK12-v2` 全部 12 维中任一字段必须（MUST）产生不同 SHA-256 键且保持 0 跨维命中。
3. **`GATE-SEC16-01-03`（高危动作与多级缓存禁令）**：对 `Forget`、`Write`、`Admin`、`Grant`、`Revoke` 或携带 `X-AIMBA-Authz-Source: cache` 的响应尝试写入缓存，100% 必须（MUST）拒绝。
4. **`GATE-SEC16-01-04`（单调时钟抗回拨）**：将 `CLOCK_REALTIME` 回拨超过 `max_lease_ttl_ms` 严禁（MUST NOT）延长租约；过期判定必须（MUST）按 `CLOCK_MONOTONIC` 准时触发并返回 `ERR_LEASE_EXPIRED_FAIL_CLOSED`。
5. **`GATE-SEC16-01-05`（推送撤销即时失效）**：当 `i_permission_epoch`、`global_security_floor_epoch` 或 `authoritative_forget_fence_generation` 抬升时，关联缓存条目与租约必须（MUST）在下一校验边界 100% 失效。
6. **`GATE-SEC16-01-06`（`I-23`/`I-24` 双语对等与 `I-22` 诚实性）**：EN 与 ZH-CN 镜像必须（MUST）保持 1:1 标题、错误码与 12 维顺序对等，所有未实测 TTL/延迟封顶显式标注 `[TO_VALIDATE]`。

## 7. 规范性外部标准与参考资料

- Google Zanzibar（USENIX ATC 2019）：一致性令牌（`zookie`）有界陈旧度语义
- NIST SP 800-207：零信任架构持续验证边界
- IETF RFC 9700（OAuth 2.0 安全最佳实践）与 RFC 7662（令牌内省）
- Dead Simple Signing Envelope（DSSE）：PAE 防规范化混淆签名信封
- NVD CVE-2026-50202：多源缓存键跨权威混淆与缺失 TTL 绕过实战案例
