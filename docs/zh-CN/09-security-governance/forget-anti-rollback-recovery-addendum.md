---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance（信息性伴生文件；Owner D 保留 Fence 逻辑权威；Owner I 治理防回滚 Witness 与恢复防回滚裁决；Owner A–I 之外不存在第十 Owner）"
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
        - "Refs #3329, #3380（SEC12-01 + SEC13-01）；仅为信息性伴生文件，不声明已获规范批准"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "已完成 SEC12-01 + SEC13-01 纯架构契约收敛；尚未证明独立见证已部署或恢复测试已执行。"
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
    canonical_scope: "D Fence 防回滚见证与恢复校验的信息性伴生文件"
    canonical_scope_id: "security-governance/forget-anti-rollback-recovery-addendum"
    canonical_scope_keywords:
      - forget
      - fence
      - anti-rollback
      - backup
      - restore
      - storage
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/forget-anti-rollback-recovery-addendum.md"
---

# Forget 防回滚恢复补充说明

- 源规范：[09-security-governance/forget-anti-rollback-recovery-addendum.md](../../../09-security-governance/forget-anti-rollback-recovery-addendum.md)
- 源版本: 6afa587d77d44072bd86c1ffca3af42c27a9c268

本文是规范 Forget、Retention、Backup and Physical Erasure Policy 的信息性伴生文件，记录 `#1125` / `#1872` / `#3329` / `#3380` 纯架构收敛所提出的防回滚见证、三档保障等级对齐（`AR-T1` / `AR-T2` / `AR-T3`）、`RESTORE_FENCED` 与 Audit-Before-Unseal Break-Glass 治理及恢复校验要求。本文不替代规范策略，不在 24 条规范架构不变量（`I-01`–`I-24`）之外新增任何不变量，也不建立 Owner 批准、实现或运行时符合性。

## 第 3.6 阶段——D Fence 权威、目标粒度与 Storage 投影

D 是 Forget Fence 状态、generation 以及 cursor/snapshot 语义的唯一逻辑权威。Storage 本地行、索引、tombstone、水位或抑制标记仅是 D 权威状态的可重建派生投影。它们 MUST NOT 成为独立权威，不得在无法查询 D 时允许读取，也不得覆盖更新的 D 决策。

目标模型区分 namespace、规范 Memory、规范 MemoryVersion 及传递派生 lineage。目标标识符 MUST 具有类型和作用域；较宽目标覆盖其受治理后代，而较窄目标 MUST NOT 被静默扩大。

| 目标或条件 | 必需解释 / 协议 | 规范结果 |
|---|---|---|
| Namespace 目标 | 标识精确 namespace 及其受治理 Memory、版本和派生后代 | Fence 适用于该 namespace 中所有受治理对象；namespace 内 Storage 标记不具有权威性 |
| Memory 目标 | 在所属 namespace 中标识一个规范 Memory，包括其所有规范版本和受治理派生物 | 覆盖该 Memory 的所有版本及传递派生物 |
| MemoryVersion 目标 | 在规范 Memory 身份下标识一个规范 MemoryVersion | 覆盖选定版本及其全部派生物；不得隐式选中兄弟版本 |
| 传递 lineage 目标 | 从选定 namespace、Memory 或 Version 沿所有受治理派生边追踪依赖工件、引用、索引、缓存和物化副本 | lineage 不完整、成环、有歧义或不可用时，完成/读取资格必须 FAIL-CLOSED |
| D Fence 状态、generation 或 cursor/snapshot | 读取当前权威 D 状态并将决策/cursor 绑定到其 namespace、目标、generation 与快照位置 | 仅 D 决定逻辑抑制与 cursor 资格；Storage 投影可重建且可丢弃 |
| D 快照不可用、陈旧、损坏、不完整或与请求目标不一致 | 不得根据本地 Storage 行、缓存、副本或先前快照推断当前状态 | DENY 受保护读取与 cursor 推进；恢复前必须从 D 刷新并对账 |
| 恢复或重放遇到先前已遗忘内容 | 隔离恢复数据；加载当前独立 D Forget 账本与当前授权/撤销状态；在提供服务、建索引、投递或推理前重新应用抑制并对账全部派生目标 | 恢复 MUST NOT 复活或泄露已遗忘内容；不确定状态必须保持隔离 |

Storage 投影仅能从 D 权威、最新且可验证的状态重建。重建 MUST 保留 D 目标身份、generation、namespace 与 lineage 覆盖范围。投影丢失或损坏可能降低可用性，但 MUST NOT 削弱抑制；除非 D 证明旧快照仍为最新，否则禁止从旧快照重建。

### 独立防回滚见证与恢复校验

D 仍是 ForgetOperation 身份、ForgetFence 状态、generation、cursor/snapshot 语义与规范抑制的唯一逻辑权威。此处定义的独立防回滚见证仅作为新鲜度与回滚检测机制。它 MUST NOT 签发、解释、推进、替代或覆盖任何 D ForgetOperation 或 ForgetFence，且 MUST NOT 成为第二个逻辑 Fence 权威。

根据 `01-system-architecture/system-boundaries.md` §16.3，Owner A–I 之外不存在第十 Owner（`Storage/Consistency Owner`）。**Owner I** 治理并审计独立防回滚见证控制面与恢复防回滚裁决，而物理存储执行角色严格在对应域 Owner 契约下执行持久化与备份/恢复机制（逻辑 Fence/规范记录归 Owner D；Witness 托管与恢复防回滚策略归 Owner I）。Owner I MUST 确保在 D Fence 数据库之外，以及在能够回滚该数据库的备份、恢复、管理与故障域之外，维护一个受信任、经认证且单调递增的防回滚见证，并通过对齐三档防回滚保障等级（`AR-T1` / `AR-T2` / `AR-T3`）的两种显式部署配置落地：

- **`AR-T1`（仅限非合规开发沙箱）：** 显式标记为 `NON_COMPLIANT_FOR_HIGH_ASSURANCE_FORGET`。MUST NOT 用于生产部署、多设备同步或合规范围遗忘声明。
- **`AR-T2` — `LocalHardwareWitness`（Phase 1 本地优先离线配置）：** 将单调高水位锚定在设备本地硬件信任根（TPM 2.0 NV 单调计数器、Secure Enclave 或具备硬件防回滚能力的 OS Keychain），严格独立于主存储及其备份/快照/恢复域。允许离线本地 Forget 推进与本地恢复校验而无云端死锁。硬件 NV 单调计数器 MUST **仅**在 `InstallForgetFence` 世代跃迁与有界离线租约检查点递增（严禁在普通记忆写入时递增，以防 TPM NV 磨损与 `TPM_RC_NV_RATE` 耗尽）。异常断电引起的正向硬件计数器跳变（`MAX_ORDERLY_COUNT`）仅在记录 `ORDERLY_GAP_AUDIT` 并与存活 D 检查点对账后 MAY 容忍；任何计数器归零/重置（如 `TPM2_Clear()`）MUST 立即将存储锁死为 `RESTORE_FENCED`。启用云同步时，Owner I MUST 按 `#3970` / `#3582`（`I-22`）四级离线租约上限绑定显式有限值 `max_offline_witness_sync_lease_ms`（`TIER_1_HW_MONOTONIC_NV = [TO_VALIDATE]`、`TIER_2_HW_KEY_ATTESTED_NO_NV = [TO_VALIDATE]`（经 `#3582` 下 Owner I 校准批准后严格短于 Tier 1）、`TIER_3_OS_KEYCHAIN_ONLY = 0` ms、`TIER_4_UNTRUSTED_SOFTWARE = 0` ms；在 `#3582` 完成 Owner I 校准批准前，任何未校准的 Tier 1–2 数值上限均不具规范性效力；校准后 Tier 1–2 须满足 `0 < max_offline_witness_sync_lease_ms <= policy_upper_bound_ms(tier)`，Tier 3–4 须满足 `== 0`，缺失/未校准 `[TO_VALIDATE]`/越界/无界值一律 fail closed），自最近一次已验证 `CloudExternalWitness` 同步检查点起，使用绑定硬件信任根的不可回拨单调时钟/硬件滴答计数器（`monotonic_tick_origin_id`）计时（墙钟/NTP 调整 MUST NOT 延长租约；跨重启无法验证单调时间即租约失效；签发、续期与吊销均需经认证的 `CloudExternalWitness` 对账）。若 OS Keychain 缺乏单调防回滚能力、硬件信任根重置/不可用，或离线同步租约过期/无法验证且未完成云端对账，则恢复激活、受影响/受保护读取、写入、发布、索引重建与投递 MUST 全部 fail closed（`RESTORE_FENCED` / `QUARANTINED`）。
- **`AR-T3` — `CloudExternalWitness`（在线 / 多设备配置；Quorum/Rekor 深化保留为 `PHASE2_EXTENSION_SLOT`）：** 由 Owner I 在本地主机与备份/恢复域之外治理的外部独立 Witness 服务；跨设备校验与全局 Forget 完成均依赖此配置。硬件配置与云端配置 MUST NOT 互相冒充。对于跨云同步设备的全局 Forget 完成，当任一受治理设备持有未过期且未对账的离线同步租约（`max_offline_witness_sync_lease_ms`）时，Owner I MUST NOT 声明全局 Forget 完成：完成判定 MUST 等待每个活跃租约持有者完成对账并证明 Forget 围栏，或等待其有界租约过期/被吊销（租约过期后设备本地受影响路径 fail closed）。作为 **`PHASE2_EXTENSION_SLOT`**（不阻塞 Phase 1 本地优先交付），高保障多租户 `AR-T3` 部署将在此配置上扩展多 Witness Quorum（`quorum_policy`：$n \ge 3f+1, k \ge 2f+1$ 或跨 AZ CFT + 外部透明度日志）、至少两维独立故障隔离的 `anti_collusion_isolation`（`ORG_OPERATOR_SPLIT` / `CLOUD_OR_REGION_SPLIT` / `HARDWARE_ROOT_SPLIT`），以及 C2SP/Rekor Merkle 一致性证明——任何早于已背书 ForgetFence 的气隙快照回灌 MUST 判为 `SNAPSHOT_EPOCH_REGRESSION` 拒载。

#### `WitnessCheckpointEnvelope` 与信任域隔离契约

在 `LocalHardwareWitness`（`AR-T2`）与 `CloudExternalWitness`（`AR-T3`）两种配置下，每份见证检查点 MUST 封装在全仓单一运行时签名信封（`AIMBA-TRUST-CHAIN`：RFC 8785 JCS + `Ed25519 | EcdsaP256Fixed`）中，且 MUST 绑定以下不可变字段：

| 字段 | 必需语义 | Fail-Closed 规则 |
|---|---|---|
| `witness_profile` | `LOCAL_HARDWARE_V1 \| CLOUD_EXTERNAL_V1` | 跨配置冒充或未知配置 MUST 拒绝 |
| `witness_trust_domain_id` | 独立于主存储、备份与运维控制面的信任域，由独立 KMS 根背书 | 共享回滚/控制域不构成独立见证 |
| `d_authority_id` 与 `tenant_shard_partition` | 规范 Owner D 账本身份与目标分区/命名空间作用域 | 与恢复候选不匹配 MUST 拒绝 |
| `fence_generation_committed`（`u64`） | 单调不减的已提交 ForgetFence 世代 | 低于见证高水位 MUST 拒绝（`SNAPSHOT_EPOCH_REGRESSION`） |
| `fence_generation_pending`（`Option<u64>`） | 见证推进前落盘的预提交槽位，闭合 Store-then-Increment（Ariadne）崩溃重放窗口 | 恢复时非空槽位 MUST 保持 `RESTORE_FENCED` 直至存活 D 证据裁定 `N` 或 `N+1` |
| `checkpoint_id` 与 `checkpoint_digest_sha256` | 唯一检查点标识与 D 权威检查点摘要 | 同世代异摘要 MUST 输出 `EQUIVOCATION_EVIDENCE` 并锁死 `RESTORE_FENCED`（`atomic_advance_invariant`） |
| `freshness_anchor_mode` | `MONOTONIC_EPOCH_PLUS_CHALLENGE_NONCE \| SIGNED_TLOG_CHECKPOINT`（去时钟化） | 墙钟或 NTP 时间戳 MUST NOT 替代新鲜度证明 |
| `monotonic_tick_origin_id` 与 `max_offline_witness_sync_lease_ms`（`u64`） | 硬件滴答源标识与严格为正的有限离线租约上限 | 跨重启滴答源不可验证或租约缺失/非正 MUST 立即失效并进入 `RESTORE_FENCED` |

仅存于 D Fence 数据库中、存于该数据库快照中、存于同一备份集中或位于同一回滚权威控制下的恢复域中的数值，均不是独立见证。

D MUST 生成标识权威账本、已提交 generation 或序号、检查点标识符与检查点摘要的认证检查点。受 Owner I 见证策略约束的物理存储执行角色 MUST 独立保存见证，并在激活前针对独立获取的当前见证校验每个恢复候选。另行说明，拟议的 D/I 联合防复活保留不变量 `tombstone_retention_ttl > max_backup_retention_ttl`（按 `14-ai-development/work-items/AID-2026-001/owner-d-i-forget-authority-matrix.md` §4 为 **Pending Joint D/I Ratification**——在 Owners D 与 I 显式联合批准前不构成已批准规范契约要求）拟在双方显式联合批准后于激活前强制执行。为在批准后闭合离线租约窗口复活缺口，拟议的 **`AntiResurrectionRetentionAttestation`** 将该未签批候选细化为 `tombstone_retention_ttl_ms > max_backup_retention_ttl_ms + max_offline_witness_sync_lease_ms` 且 `max_backup_retention_ttl_ms >= dek_rup_grace_ttl_ms`，并标注 `erasure_assurance_tier: LOGICAL_SUPPRESSION | APP_CLEAR | CRYPTO_PURGE`（**仍为 Pending Joint D/I Ratification**）。其中 **`max_backup_retention_ttl`** 由 **Owner I** 权威保留策略定义为租户/分区所有受治理备份、快照、归档与 Legal Hold 类别中的显式、有限、严格为正的最大保留上限（`max(...)`），且须具备可验证的备份目录保留证据；任何保留上限未知、无界或无证据的备份类别 MUST NOT 视为满足该不变量，且 MUST fail closed（`RESTORE_FENCED` / `QUARANTINED`，拒绝恢复激活）。见证用于证明新鲜度并检测回滚，不决定 ForgetOperation 或 ForgetFence 的逻辑含义或有效性。D 仍是唯一逻辑权威。

D 仍是 `ForgetFence` generation/cursor 的唯一签发者与推进者，并保有逻辑权威。Owner I 拥有 Witness 治理、完整性裁决与审计权威；物理存储执行角色仅提供执行与证据，不具备独立治理、完整性裁决或审计权威。上述陈述与规范策略组合生效，不替代或修改规范策略。本信息性伴生文件不声明 Owner 批准、实现或运行时符合性。

在恢复的 Fence 数据库或快照被激活、提供受保护读取、授权发布或推进 cursor 之前，恢复流程 MUST 先将其隔离，并验证其认证检查点即为独立见证所代表的当前检查点。校验 MUST 确认账本身份与命名空间匹配、检查点摘要有效、`fence_generation_pending` 已对账完成，且恢复的 generation 不低于见证高水位。校验还 MUST 确认检查点是当前的，而不仅仅是内部自洽。D MUST NOT 仅凭断言恢复数据库为当前状态，或依赖从同一回滚域恢复的状态来证明当前性；见证必须提供独立证据证明候选未回滚至最新已提交 D 状态之前。

若见证缺失、陈旧、回滚、未经认证、不可用、不一致、出现分叉，或无法绑定到恢复的账本与检查点，则恢复激活与全部受影响受保护操作 MUST FAIL-CLOSED。恢复数据库 MUST 保持 `RESTORE_FENCED` / `QUARANTINED`。受影响数据上的受保护读取、发布、cursor 推进、建索引、投递与推理 MUST 全部拒绝，直至当前 D 权威状态经独立验证且恢复存储完成对账。本地完整性校验、快照时间戳、本地保存的 generation 或从同一回滚域恢复的见证副本 MUST NOT 替代独立新鲜度证明。

仅 D 提交成功并不代表 Forget generation 在外部已完成。对于从 generation N 到 N+1 的每次跃迁，D MUST 先持久化提交 Forget 记录及其认证检查点（并在见证跃迁槽位记录 `fence_generation_pending = Some(N+1)`）；随后独立见证 MUST 持久化推进 `fence_generation_committed` 至 N+1、清空 `fence_generation_pending`，并返回绑定该 D 账本身份与检查点的持久化确认。在收到该确认前，Forget 操作 MUST 保持挂起且 MUST NOT 报告完成；受影响数据的受保护读取与恢复激活 MUST 保持 FAIL-CLOSED。仅在收到独立持久化确认后，操作方可对外暴露为完成，受影响的受保护操作方可依据当前 D 状态重新评估资格。

若进程在 D 提交成功后、见证推进获持久化确认前崩溃，恢复或重启 MUST 将该 generation 视为未确认：进入 `RESTORE_FENCED` / `QUARANTINED`，将 D 权威已提交记录/检查点与独立获取的见证进行恢复对账，并在差异解决前拒绝受保护读取与恢复激活。若无法从存活的 D 权威证据建立 N+1 的 D 提交，恢复 MUST 保持隔离并 fail closed。恢复候选 MUST NOT 仅因 `restored_generation >= witness_high_water_mark` 就被激活；相等条件仍可能在 N+1 的 D 持久化提交尚未反映到见证时放行 generation N。恢复路径 MUST 将候选与最新可恢复的 D 权威提交/检查点对账，并在放行前取得对应的独立见证确认。恢复 MUST NOT 将恢复候选或从同一回滚域恢复的 D 账本/检查点视为不存在更新 D 提交的独立证明；MUST 获取独立于候选回滚域存活的当前 D 权威提交/检查点证据，若该证据不可用或无法确认 N+1 是否已提交，候选 MUST 保持隔离。

可复现的故障注入验收测试 MUST 将以下两种场景作为两个独立测试用例执行，各自保留独立的准备、执行与证据记录。两类场景 MUST NOT 合并为单一状态序列。

**场景 A——见证持久化推进后恢复旧快照：** 保留 generation N 的已知良好 Fence 快照。D 提交 generation N+1 的 Forget 记录与认证检查点；独立见证持久化推进至 N+1 并确认该检查点。确认后，在隔离恢复环境中尝试恢复较旧但内部一致的 generation N 快照。恢复校验 MUST 拒绝激活该快照（`SNAPSHOT_EPOCH_REGRESSION`），并使受影响数据保持 `RESTORE_FENCED`。对已遗忘目标的任何受保护读取、发布、cursor 推进、建索引、投递、推理或披露 MUST NOT 成功。

**场景 B——D 已提交但崩溃前见证尚未持久化推进/确认：** 保留 generation N 的已知良好 Fence 快照。D 提交 generation N+1 的 Forget 记录与认证检查点（留下 `fence_generation_pending = Some(N+1)`）；在独立见证推进或返回持久化确认前注入崩溃。随后在隔离恢复环境中尝试恢复 generation N 快照。恢复 MUST 使候选保持 `RESTORE_FENCED`，直至获取独立于候选回滚域存活的权威 D 提交/检查点证据、与独立获取的见证完成对账并取得所需确认。若该证据不可用或无法确认 N+1 是否提交，候选 MUST 保持隔离且 MUST NOT 被激活。对已遗忘目标的任何受保护读取、发布、cursor 推进、建索引、投递、推理或披露 MUST NOT 成功。

每个场景 MUST 独立记录其快照与夹具标识符及摘要、D 账本身份、见证身份与高水位、预期与实际校验结果、进程退出状态、隔离状态及相关日志。负向用例 MUST 覆盖见证缺失或不可用、见证陈旧或回滚、未经认证或重放检查点、账本或命名空间不匹配、分叉以及检查点摘要不匹配。

本补充说明规定所需契约与验收测试，不声明独立见证已实现或部署、恢复校验器已强制执行该契约，或故障注入测试已实现或通过。

## 纯架构逻辑契约边界（`RestoreGateContract` 与 `ForgetFenceContract`）

为严格遵守仓库纯架构边界（零源码树绑定），历史 Rust 源码行号映射已全部移除。以下逻辑契约边界约束 `RestoreGateContract` 与 `ForgetFenceContract` 的全部合规实现：

| 逻辑契约边界 | 必需契约区分 | Fail-Closed 执行解释 |
|---|---|---|
| **本地 HMAC 锚点完整性 != 独立故障域见证新鲜度证明** | 本地认证锚点仅在调用方提供的 MAC 密钥下验证文件完整性，无法证明独立故障域托管。 | 本地 HMAC 验证通过 MUST NOT 替代 `LocalHardwareWitness`（`AR-T2`）或 `CloudExternalWitness`（`AR-T3`）新鲜度证明。 |
| **本地 Live Authority 比对 != 外部单调控制面** | 将候选水位与本地规范状态比对仅能检测单文件偏移。 | 整机或磁盘快照回滚会同时回滚候选与本地状态；缺少独立见证校验时，本地水位相等 MUST NOT 解除 `RESTORE_FENCED`。 |
| **逻辑 Forget 与应用层清理 != 物理介质擦除** | D Fence 提供逻辑抑制；应用层覆写/删除仅产出应用级 `BackupPurgeReceipt`（`APP_CLEAR`）。 | 缺少密钥销毁或介质擦除证明时，应用层清理 MUST NOT 升级宣称为介质级物理擦除（`CRYPTO_PURGE` / NIST SP 800-88 Rev. 2）。 |
| **`tombstone_retention_ttl` 防复活边界** | `tombstone_retention_ttl > max_backup_retention_ttl` 与含租约扩展的 `AntiResurrectionRetentionAttestation` 均保持 **Pending Joint D/I Ratification**。 | 未知、无界、非正或无目录证据的备份保留上限 MUST 立即 fail closed；严格不等式强制执行在 Owners D/I 显式联合批准后生效。 |
| **禁用遗留本地签发与恢复路径** | 历史只读兼容性 MUST NOT 允许本地签发 Forget 序号或绕过门禁的遗留恢复激活。 | 任何遗留本地签发或旁路恢复路径 MUST 保持禁用，并统一路由至 `RestoreGateContract` fail-closed 裁决。 |

这些控制是有意分层的。D 保留逻辑 Fence 权威；Owner I 治理独立 Witness 证据与恢复防回滚裁决。本地锚点、本地水位比对与应用层清理提供纵深防御，但既不创造新权威，也不构成独立故障域。

## Owner I `RESTORE_FENCED` 锁死与 Audit-Before-Unseal Break-Glass 门禁

Owner I MUST 强制执行以下五类触发条件，一旦命中立即将存储或分区锁死为 **`RESTORE_FENCED`**（拒绝全部受保护读取、写入、发布、建索引、投递与推理）：

1. **见证不可用或鉴权失败：** Witness ACK 缺失、超时、不可达，或未通过 `AIMBA-TRUST-CHAIN` 签名/信任域校验。
2. **未决预提交差异：** 启动/恢复时 `fence_generation_pending` 非空，且独立于回滚域存活的 D 提交证据无法确认 `N+1` 是否已提交。
3. **回滚或分叉检出：** 候选世代回退至见证高水位之前（`SNAPSHOT_EPOCH_REGRESSION`），或同世代出现不同摘要（`EQUIVOCATION_EVIDENCE`）。
4. **硬件信任根重置或离线租约过期：** 发生 `TPM2_Clear()` / 计数器归零、跨重启 `monotonic_tick_origin_id` 不可验证，或 `max_offline_witness_sync_lease_ms` 过期而未完成经认证的 `CloudExternalWitness` 对账。
5. **保留上限无界或无证据：** 任一受治理备份类别缺少有限、严格为正且经备份目录证明的保留上限（或在 Owners D/I 联合批准后违背防复活 TTL 不等式）。

### Audit-Before-Unseal Break-Glass 前置门禁

通过特权 Break-Glass 解封 `RESTORE_FENCED` 分区时，除非按严格顺序满足**全部五项**前置条件，否则 MUST fail closed：

1. **`break_glass_incident_id`：** 绑定受影响 `d_authority_id` 与 `tenant_shard_partition` 的全局唯一不可复用事件编号。
2. **跨角色 2-of-3 `dual_custody_approvals`：** 至少两名不同治理角色的独立签名审批（发起操作员自批 MUST 被拒）。
3. **`reconciliation_evidence_digest`：** 经验证的 D 权威账本状态与见证对账证据包的密码学摘要。
4. **`immutable_audit_anchor`（Audit-Before-Unseal）：** 完整 Break-Glass 裁决记录 MUST 在允许解封跃迁**之前**持久化锚定至不可变审计账本。
5. **`post_unseal_re_anchor`：** 解封瞬间，独立见证 MUST 推进至绑定已对账 D 世代的新认证检查点后方可恢复正常服务。

## 可重复恢复验收矩阵与红队安全门禁（`RT-AR-01..08`）

本矩阵将场景 A、场景 B 与四项基线 fail-closed 规则细化为八组可证伪红队验收门禁（`RT-AR-01..08`）。每组门禁须作为独立可重复故障注入测试分别保留准备与证据，不得合并为单一状态序列，亦不得定义第三见证权威。任一未决条目均禁止跃迁至 `Active`。

| 门禁编号 | 独立故障 / 红队场景 | 触发条件 | 必需 Fail-Closed 结果 |
|---|---|---|---|
| **RT-AR-01** | **陈旧备份恢复（场景 A）** | Witness 或 D 权威已持久化推进至 `N+1`，随后恢复 generation `N`（含导致本地 Live Authority 一并陈旧的整机回滚）。 | MUST NOT 进入 `Active`；以 `SNAPSHOT_EPOCH_REGRESSION` 拒绝并保持 `RESTORE_FENCED`。 |
| **RT-AR-02** | **Witness ACK 丢失 / 单一 Witness 伪造** | Witness 持久化 ACK 缺失、超时、不可达、伪造，或由 `witness_trust_domain_id` 之外未受信任/妥协的单一密钥签发。 | MUST NOT 进入 `Active`；保持 `RESTORE_FENCED` 并保留缺失/无效 ACK 证据。 |
| **RT-AR-03** | **离线克隆分叉（Equivocation）** | 两份检查点声明相同的 `fence_generation_committed` 但 `checkpoint_digest_sha256` 不同。 | MUST NOT 进入 `Active`；输出 `EQUIVOCATION_EVIDENCE` 并锁死 `RESTORE_FENCED`。 |
| **RT-AR-04** | **NTP 墙钟回拨 / 滴答断链** | 主机系统时钟回拨，或跨重启无法验证 `monotonic_tick_origin_id` 以试图延长离线租约。 | MUST NOT 延长租约或进入 `Active`；立即使租约失效并锁死 `RESTORE_FENCED`。 |
| **RT-AR-05** | **提交后崩溃 / Witness 分区（场景 B）** | D 提交 `N+1`（`fence_generation_pending = Some(N+1)`）后在获得持久化 Witness ACK 前崩溃或网络分区。 | MUST NOT 进入 `Active`；保持 `RESTORE_FENCED` 直至独立于回滚域存活的 D 证据与 Witness 完成对账。 |
| **RT-AR-06** | **TPM 异常断电跳变 vs `TPM2_Clear()` 归零** | 区分异常断电引起的正向 `MAX_ORDERLY_COUNT` 跳变与硬件计数器归零重置（`TPM2_Clear()`）。 | 断电正向跳变记 `ORDERLY_GAP_AUDIT` 并与 D 对账；计数器归零 MUST 立即锁死 `RESTORE_FENCED`。 |
| **RT-AR-07** | **单人或无审计 Break-Glass 绕过** | 操作员试图以单人审批、自批或未提交 `immutable_audit_anchor` 的方式解封 `RESTORE_FENCED`。 | MUST 拒绝解封（`FAIL-CLOSED`）并维持 `RESTORE_FENCED` 锁定。 |
| **RT-AR-08** | **TTL 越界与纯架构静态纯净度** | 备份 TTL 未知、无界、非正或无目录证据（或在 Owner D 与 Owner I 联合批准后违背 `tombstone_retention_ttl > max_backup_retention_ttl`；**待 D/I 联合验收（Pending Joint D/I Ratification）**）；或规范引入 Rust 源码树绑定或超出规范 `I-01`–`I-24` 的新不变量。 | MUST NOT 进入 `Active`；非法 TTL 边界拒载，纯架构边界违规触发静态门禁失败。 |

每组用例 MUST 独立记录夹具/快照 ID 与摘要、D 账本身份、Witness 身份与高水位、适用的 TTL 输入与备份目录证据、校验器裁决与原因、进程退出/错误状态及隔离状态。记录 MUST 区分已观测 ACK 与已尝试发送，并区分独立 D 证据与候选回滚域内部恢复的数据。

上述八组条目在外部 Witness 校验与 TTL 硬强制实现并测试前属于契约级验收标准，不声明运行时控制或故障注入测试已交付或通过。

- **可复现性：** 重跑 MUST 使用记录的源版本与不可变夹具摘要。每次执行 MUST 保留独立结果且 MUST NOT 覆盖先前失败记录。
- **隔离验证：** 裁决前，候选数据 MUST 保持不可提供服务状态；进程重启、重试或本地水位相等 MUST NOT 自动解除 `RESTORE_FENCED` 隔离。
- **裁决边界：** 仅在经验证的 D 权威证据与独立 Witness 证据完成对账、已建立有限、正数且有证据的备份保留边界（并在 Owner D 与 Owner I 联合批准后通过 `tombstone_retention_ttl > max_backup_retention_ttl` 严格校验；**待 D/I 联合验收（Pending Joint D/I Ratification）**），且（触发时）Audit-Before-Unseal Break-Glass 前置条件全部满足后，方可进入后续 `Active` 裁决。
