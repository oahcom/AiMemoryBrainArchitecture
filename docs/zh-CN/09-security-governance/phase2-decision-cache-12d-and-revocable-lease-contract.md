---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance（Owner I 主责；Owner F、Owner C、Owner H 会签；候选契约待 Owner 裁决）"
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
        - "AID-2027-419；Issue #3484 (SEC16-01)；仅为候选提案，不声明已获规范批准"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "仅为候选契约；Owner 批准与运行时实现核验仍待完成。本镜像同步至规范性原文 blob fb19673ebfcb048da64e2372038e3fafd9beb77c。"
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
    canonical_scope: "Phase 2 12 维决策缓存与可撤销决策租约候选契约"
    canonical_scope_id: "security-governance/phase2-decision-cache-12d-and-revocable-lease-contract"
    canonical_scope_keywords:
      - "decision-cache"
      - "AIMBA-DCK12-v2"
      - "revocable-decision-lease"
      - "phase-1-guard"
      - "SEC16-01"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/phase2-decision-cache-12d-and-revocable-lease-contract.md"
---

# Phase 2 决策缓存（12 维键）与可撤销决策租约契约（SEC16-01）

> **契约状态：** 候选 / 待 Owner 裁决（`Draft`、`Unverified`、`Non-Canonical`、`Informative`）。本规范在 Pure-Arch 边界下定义 Issue #3484（`SEC16-01`）的 Phase 2 决策缓存与可撤销决策租约安全契约，不声称任何运行时实现，且严守既有规范不变量集合 `I-01`–`I-24`。

- 源规范：[规范性原文](../../../09-security-governance/phase2-decision-cache-12d-and-revocable-lease-contract.md)
- 源版本: fb19673ebfcb048da64e2372038e3fafd9beb77c

## 1. 范围、锚点对齐与去重边界

本契约收口 `09-security-governance/phase1-stateless-authorization-ruling-and-adr.md`（§2.1 第 66–67 行、§2.2 第 80–83 行）中延期至 Phase 2 的候选构造，其中 `Decision Cache` 与 `Decision Lease / bounded-stale offline mode` 被标记为 `CANDIDATE (Phase 2)` 并在 Phase 1 严格禁止。

- **Stage 1（本 PR，零碰撞纯增补）：** 新建本独立规范及其 1:1 `docs/en/` 与 `docs/zh-CN/` 双语镜像，不修改既有文件。
- **Stage 2（既有重叠 OPEN PR 合入后最小回链）：** 在 `09-security-governance/phase1-stateless-authorization-ruling-and-adr.md` §2.1/§2.2 补指向本契约的最小指针。
- **去重边界：** 与 `SEC13-02`（`#3381` JointEpochVector）及 `SEC16-05`（`#3488` Phase 2 `PermissionEpoch` 分片与高扇出传播）零重叠。
- **关联规范不变量：** `I-13`（显式 Scope 与权限隔离）、`I-16`（重试幂等）、`I-20`（遗忘与撤销覆盖派生缓存）、`I-22`（延迟/TTL 上限在绑定实测前显式标注 `TO_VALIDATE`）、`I-23` / `I-24`（双语对等）。

## 2. `Phase-1-Guard` 激活防火墙

Phase 1 保持严格逐请求无状态（`phase1-stateless-authorization-ruling-and-adr.md` §2）。任何 Phase 2 决策缓存或可撤销决策租约激活 MUST 通过机器可检的 `Phase-1-Guard`：

1. **强制激活清单：** 缓存或租约初始化与读取 MUST 同时满足运行态为 `PHASE_2_ACTIVATED` 且具备经加密验签的 `Owner I` 签名 DSSE `Phase2ActivationManifest`。
2. **Fail-Closed 拒绝：** 运行态处于 `PHASE_1`，或缺失/过期/验签失败的 `Owner I` 签名 `Phase2ActivationManifest` 时，任何决策缓存或租约的初始化、写入或查询 MUST Fail-Closed 拒绝并返回 `ERR_PHASE1_CACHE_LEASE_FORBIDDEN`。
3. **零静默降级：** 守卫拒绝时严禁隐式缓存、降级放行或离线宽限。

## 3. 12 维确定性决策缓存键（`AIMBA-DCK12-v2`）

为防止跨租户、跨权威、跨策略缓存混淆（参见实战漏洞 CVE-2026-50202：缺失权威隔离维度与 TTL 导致跨 IdP 密钥串用与撤销后持续信任），每个缓存键 MUST 按以下方式计算：

$$\text{key} = \text{SHA-256}\Big(\text{"AIMBA-DCK12-v2"} \parallel \parallel_{i=1}^{12} \big(\text{uint32\_be}(\text{len}(f_i)) \parallel f_i\big)\Big)$$

其中 12 个有序规范字段 $f_1 \dots f_{12}$ 为：

| # | 字段名 | 隔离目的 |
|---|---|---|
| 1 | `principal_id` | 主体身份绑定 |
| 2 | `actor_ref` | 委托/执行实体绑定 |
| 3 | `tenant_id` | 硬租户隔离边界（`I-13`） |
| 4 | `audience` | 目标服务/权威边界 |
| 5 | `action` | 严格限定纯 `READ` 动作 |
| 6 | `scope_digest` | 授权作用域规范摘要 |
| 7 | `resource_class` | 资源敏感度/分级分类 |
| 8 | `policy_version_hash` | 精确策略包版本摘要 |
| 9 | `i_permission_epoch` | Owner I 权限撤销纪元（见下文 Phase 2 分片绑定） |
| 10 | `authoritative_forget_fence_generation` | Owner D 逻辑遗忘围栏代次（`I-20`） |
| 11 | `delegation_chain_digest` | 完整委托链加密摘要 |
| 12 | `trust_profile_id` | 信任配置/保证等级绑定 |

### 3.1 与 `SEC16-05` 的跨契约衔接

当 Phase 2 `PartitionedPermissionEpochKey`（`SEC16-05`）激活时，第 9 维 `i_permission_epoch` 槽位 MUST 确定性编码带长度前缀的元组 `(tenant_partition_id, policy_domain_id, partition_epoch, global_security_floor_epoch)`，严禁与 `authoritative_forget_fence_generation`（Owner D）或 `barrier_epoch`（Owner G）混用。

### 3.2 高危动作禁令与多级缓存叠加禁令

- **仅纯读可缓存：** 仅允许缓存纯 `READ` 类授权决策；硬禁止缓存 `Forget`、`Write`、`Admin`、`Grant` 或 `Revoke` 决策，违规尝试 MUST Fail-Closed 返回 `ERR_UNCACHEABLE_HIGH_RISK_ACTION`。
- **单级防叠加（`X-AIMBA-Authz-Source: cache`）：** 任何命中缓存返回的决策 MUST 携带 `X-AIMBA-Authz-Source: cache` 标记；下游组件（Adapter、Runtime、Proxy）MUST 拒绝二次缓存携带该标记的决策（`ERR_MULTI_TIER_CACHE_STACKING_FORBIDDEN`），防止多级陈旧窗口线性叠加突破 `I-20` 撤销上限。
- **拒绝优先：** 任何权威 `DENY` 决策 MUST NOT 被缓存 `ALLOW` 覆盖，且 MUST 立即驱逐本地匹配条目。

## 4. DSSE `RevocableDecisionLease` 契约

- **载荷媒体类型：** `application/vnd.aimba.revocable-decision-lease.v2+json`，封装于 DSSE PAE 签名信封以防规范化混淆。
- **TTL 封顶（`I-22` `TO_VALIDATE`）：**
  - 常规读层：`max_lease_ttl_ms <= 30_000 ms`（`TO_VALIDATE`，待硬件/拓扑基线实测校准）。
  - 敏感读层：`max_lease_ttl_ms <= 5_000 ms`（`TO_VALIDATE`，待硬件/拓扑基线实测校准）。
  - **跨契约联合封顶（`SEC16-05`）：** 当 `SEC16-05` 分片水位租约启用时，MUST 满足：
    $$\text{effective\_lease\_ttl\_ms} \le \min(\text{decision\_lease\_ttl\_ms}, \text{watermark\_lease\_ttl\_ms})$$
- **单调时钟强制约束：** 租约到期判定 MUST 严格绑定单调时钟（`CLOCK_MONOTONIC`），严禁依赖系统壁钟（`CLOCK_REALTIME`），抵御 NTP/系统时钟回拨攻击。
- **推送撤销水位与 Fail-Closed 过期：** 验证器 MUST 订阅推送撤销水位流；一旦单调时钟到期、撤销水位抬升或失联超出有界租约窗口，MUST Fail-Closed 返回 `ERR_LEASE_EXPIRED_FAIL_CLOSED`。

## 5. 负面边界矩阵（`N1`–`N8`）

| 编号 | 对抗 / 故障条件 | 强制 Fail-Closed 结果 |
|---|---|---|
| `N1` | 在 `PHASE_1` 或缺失签名 `Phase2ActivationManifest` 时启用决策缓存或租约 | 返回 `ERR_PHASE1_CACHE_LEASE_FORBIDDEN` |
| `N2` | 12 维键中任一字段缺失、为空或截断 | 拒绝构键；零缓存查询或写入 |
| `N3` | 尝试将 `Forget`、`Write`、`Admin`、`Grant` 或 `Revoke` 决策写入缓存 | 返回 `ERR_UNCACHEABLE_HIGH_RISK_ACTION` |
| `N4` | 下游层级尝试缓存已带 `X-AIMBA-Authz-Source: cache` 的决策 | 返回 `ERR_MULTI_TIER_CACHE_STACKING_FORBIDDEN` |
| `N5` | 系统壁钟向后回拨超过 `max_lease_ttl_ms` | 单调时钟（`CLOCK_MONOTONIC`）仍准时过期 -> `ERR_LEASE_EXPIRED_FAIL_CLOSED` |
| `N6` | 调用方在离线状态尝试续用已过期 `RevocableDecisionLease` | Fail-Closed 返回 `ERR_LEASE_EXPIRED_FAIL_CLOSED`；零放行 |
| `N7` | `i_permission_epoch`、`global_security_floor_epoch` 或 `authoritative_forget_fence_generation` 抬升 | 关联租约与缓存项在下一校验边界 100% 失效 |
| `N7b` | 验证器观测到的撤销水位落后于权威水位，或无法证明已追平权威水位 | MUST 立即 Fail-Closed 返回 `ERR_LEASE_EXPIRED_FAIL_CLOSED`；禁止使用租约且零缓存 ALLOW |
| `N8` | DSSE 签名、PAE 封装或 `Owner I` 信任根校验失败 | Fail-Closed 拒绝租约；零缓存写入 |

## 6. 可证伪红队验收门禁（纯架构规范级）

- **`GATE-SEC16-01-01`（Phase-1-Guard 阻断）：** 在 `PHASE_1` 配置或缺失签名 `Phase2ActivationManifest` 时启用缓存/租约，100% 返回 `ERR_PHASE1_CACHE_LEASE_FORBIDDEN`。
- **`GATE-SEC16-01-02`（12 维缓存键隔离）：** 变更 12 维中任一字段（如 `tenant_id`、`audience`、`i_permission_epoch`、`authoritative_forget_fence_generation`、`delegation_chain_digest`）必须产生不同 SHA-256 键且 0 跨维命中。
- **`GATE-SEC16-01-03`（高危动作与多级缓存禁令）：** 对 `Forget`/`Write`/`Admin`/`Grant`/`Revoke` 请求或已带 `X-AIMBA-Authz-Source: cache` 的响应尝试写入缓存，100% 拒绝。
- **`GATE-SEC16-01-04`（单调时钟抗回拨与 Fail-Closed 过期）：** 将系统壁钟回拨超过 `max_lease_ttl_ms` 后，租约仍按 `CLOCK_MONOTONIC` 准时过期并返回 `ERR_LEASE_EXPIRED_FAIL_CLOSED`。
- **`GATE-SEC16-01-05`（撤销水位落后与纪元失效）：** 当验证器观测到的撤销水位落后于权威水位，或无法证明已追平时，每次租约/缓存使用 MUST 立即 Fail-Closed 返回 `ERR_LEASE_EXPIRED_FAIL_CLOSED` 且零缓存 ALLOW；当 `i_permission_epoch`、`global_security_floor_epoch` 或 `authoritative_forget_fence_generation` 抬升时，关联租约与缓存项 MUST 在下一校验边界 100% 失效。
- **`GATE-SEC16-01-06`（`I-23`/`I-24` 双语对等与 `I-22` 诚实性）：** EN/ZH 双语镜像章节、错误码、12 维字段顺序 100% 对齐，所有延迟/TTL 数值显式标注 `TO_VALIDATE` 直到绑定硬件基线实测。

## 7. 一手参考资料

- Google Zanzibar (USENIX ATC 2019): *Zanzibar: Google's Consistent, Global Authorization System*（`https://www.usenix.org/system/files/atc19-pang.pdf`）
- NIST SP 800-207: *Zero Trust Architecture*（`https://nvlpubs.nist.gov/nistpubs/specialpublications/NIST.SP.800-207.pdf`）
- IETF RFC 9700: *OAuth 2.0 Security Best Current Practice*（`https://www.rfc-editor.org/info/rfc9700/`）与 RFC 7662: *OAuth 2.0 Token Introspection*（`https://www.rfc-editor.org/info/rfc7662/`）
- DSSE (Dead Simple Signing Envelope)（`https://github.com/secure-systems-lab/dsse`）
- CVE-2026-50202 (NVD)（`https://nvd.nist.gov/vuln/detail/CVE-2026-50202`）
