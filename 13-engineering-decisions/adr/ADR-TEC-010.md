---
document_metadata:
  domain: architecture
  role: decision-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# ADR-TEC-010：策略引擎、备份加密、防回滚与密钥管理

- **Status**：`PROPOSED`（候选记录；待对应 Owner 独立评审与冻结签批，创建不代表批准或实现）
- **Related Issue**：`#3142`、`#1865`；登记表 §6

## Context

安全治理需在端侧与云端统一细粒度授权、可验证签名规范化、可审计加密擦除与防全机快照回滚。

## Decision

采用 Cedar（CNCF/Rust）策略引擎、RFC 8785 JCS/Ed25519、NIST SP 800-88 Rev.2 DEK Crypto-shredding，以及本地校验 + 独立故障域外部 Witness 的双层防回滚；不假设 Windows/Apple 提供通用应用级 NV Counter API。

Phase 1 定义两个不可互相替代、由 Owner I 治理的部署 profile：`LocalHardwareWitness` 是设备本地硬件信任根，位于 `brain.sqlite` 及其备份/恢复域之外，支持 Local-first 离线模式；`CloudExternalWitness` 是独立运营、位于本地主机及其备份/恢复域之外的服务，支持在线/多设备模式。启用云同步的离线运行 MUST 强制执行与 `#3970` / `#3582`（`I-22`）及 Layer 09 对齐的四级 `max_offline_witness_sync_lease_ms` 上限（`TIER_1_HW_MONOTONIC_NV = [TO_VALIDATE]` [待 Owner I 于 `#3582` 校准并签批的暂定上限]、`TIER_2_HW_KEY_ATTESTED_NO_NV = [TO_VALIDATE]` [经 Owner I 于 `#3582` 校准签批后须严格短于 Tier 1]、`TIER_3_OS_KEYCHAIN_ONLY = 0` ms、`TIER_4_UNTRUSTED_SOFTWARE = 0` ms；在 Owner I 于 `#3582` 完成版本化签批前，任何未校准的 Tier 1–2 数值上限均不具有规范效力；校准后 Tier 1–2 须满足 `0 < lease <= policy_upper_bound_ms(tier)` 且以绑定硬件信任根的不可回滚单调时钟计量，Tier 3–4 严禁离线租约并强制 `== 0`，缺失/未校准 `[TO_VALIDATE]`/越界/无界值一律 fail-closed）；租约仅由 `CloudExternalWitness` 认证对账签发、续期与撤销。活动 Witness 不可用、损坏、回滚、不完整或不可验证，或租约过期/不可验证时，恢复激活、全局 Forget 完成证明及受影响发布、索引重建和投递 MUST 隔离并 fail-closed（`DEGRADED_FENCED`）；Phase 1 端侧桌面在无 pending restore 的已挂载活库上按 `10-storage-consistency/unified-forget-restore-fenced-witness-contract.md` §7.2 与 `sqlite-durability-profile-v1-intent-lease-fencing-contract.md` §2 允许进入有界 `LOCAL_OFFLINE_WORKING_DEGRADED`（仅限本地读写与本地 deny-only Forget 排队，严禁挂载恢复或离线签发 `GLOBAL_FORGET_COMPLETE`）。全局 Forget 完成须等待租约持有设备完成对账，或租约到期/撤销。

## Considered Options

- **否决**：假设 Windows/macOS 普遍可用应用级 TPM NV Counter（现实不可落地）；仅依赖逻辑删除或应用层覆写宣称满足物理擦除。

## Consequences

D/I 权威分离、双 Witness profile、offline lease 的签发/计时/续期/撤销及 fail-closed 隔离边界，均以 `10-storage-consistency/storage-physical-consistency-contract.md` §6.3、`10-storage-consistency/unified-forget-restore-fenced-witness-contract.md` §7.2、`10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md` §2 和 Bug-07 closure 为唯一规范；本 ADR 不复制协议细节。加密粉碎仅在密钥托管与销毁获独立实证后生效，本地 HMAC 不得替代外部 Witness。

## Assumptions

密钥托管优先接入受审 OS Key Store 或独立 KMS；策略评估与撤销检查保持 Fail-Closed。详细的备份/恢复操作规程及恢复验收标准仍是 Owner 负责的开放事项，冻结前 MUST 完成裁定。
