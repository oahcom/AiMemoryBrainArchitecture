---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-runtime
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
      last_verification_note: "Issue #3415（SR17-06）的 Draft/Candidate 规范性架构契约；尚未证明运行时实现或混沌门禁执行。"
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
    canonical_scope: "Cache linearizable publication gate (anti-T1->T2->T3 poisoning), 6-step safe reconnect state machine, and encrypted disk spill cryptographic shredding contract (Issue #3415 / SR17-06)"
    canonical_scope_id: "memory-runtime/cache-publication-gate-reconnect-encrypted-spill"
    canonical_scope_keywords:
      - cache-publication-gate
      - reconnect-safety
      - encrypted-disk-spill
      - crypto-shredding
      - sr17-06
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/cache-publication-gate-reconnect-and-encrypted-spill-contract.md"
    en: "docs/en/05-memory-runtime/cache-publication-gate-reconnect-and-encrypted-spill-contract.md"
    zh-CN: null
---

# 缓存线性化发布门禁、6 步安全重连与加密磁盘溢出碎纸契约

- 版本：1.0.0-draft
- 状态：**Draft / Candidate**（Issue #3415 / `SR17-06` 拟议规范性架构目标；合入并通过 Owner 批准前非最终 SSOT）
- 源规范：[规范性原文](../../../05-memory-runtime/cache-publication-gate-reconnect-and-encrypted-spill-contract.md)
- 源版本：055bf866b7cdaa4377cbe7da5ea3aa1fac8d8949
- 范围：`05-memory-runtime` 阶段 1 零碰撞规范性设计契约与可证伪验收门禁（`GATE-SR-CAC-01..06`）；阶段 2 对 `05-memory-runtime/working-set-and-cache.md`（缓存发布章节）与 `10-storage-consistency/storage-physical-consistency-contract.md`（物理一致性章节）的交叉引用更新滞后于 `#3386`/`#3336`/`#3337` 合入后单开小 PR。与 `SR15-04`（`#3338`）及 `#3386` 严格正交；零 `crates/**`、CI、`INDEX.md` 或超出 24 条规范不变量 `I-01`–`I-24` 的改动。

## 1. 权威边界、不变量与外部基线

1. **不变量对齐**：严格遵守 `I-13`（经 `permission_epoch` CAS 与分区独立 DEK+AAD 实现显式 Scope 与权限隔离）、`I-16`（重连/碎纸重试幂等，权威不可达时 Fail-Closed）、`I-20`（Forget 覆盖全部派生缓存与加密溢出段）及 `I-23`/`I-24`（双语对等；严格限于 24 条规范不变量 `I-01`–`I-24`）。运行时（F）消费 D 的 `ForgetFence` 与 I 的 `PermissionEpoch`，严禁（MUST NOT）自行铸造、降低或绕过任一权威。具体存储布局、并发原语与线程模型由实现自行定义。
2. **外部权威对标**：租约与缓存一致性对标 Nishtala et al.（USENIX NSDI '13）、Bronson et al.（USENIX ATC '13）、Meta Polaris（2022）、WriteGuards（USENIX OSDI '26）、Gray & Cheriton（SOSP '89）与 MITRE CWE-367；加密溢出与碎纸对标 IETF RFC 8452（`AEAD_AES_256_GCM_SIV`）与 NIST SP 800-88 Rev. 2（2025 年 9 月）。

## 2. 缓存线性化发布门禁（`LinearizableCacheFillGate`）

1. **分片级常驻不可驱逐栅栏**：每个分片/租户控制面必须（MUST）维护不可驱逐且绑定作用域的 `FenceTuple = (permission_epoch_binding: { permission_epoch_ref, perm_issuer, policy_domain, auth_scope }, forget_fence_identity: { forget_fence_ref, forget_fence_generation, forget_fence_cursor, fence_target_scope })` 与 `active_lease_watermark`，将 `PermissionEpoch` 绑定至其权威 Owner I 签发者（issuer）、策略域（policy domain）及授权作用域（authorization scope），并将 `ForgetFence` 绑定至完整的权威 Owner D 栅栏身份。单键缓存驱逐严禁（MUST NOT）清除或重置栅栏状态（彻底消除驱逐失忆）。
2. **两阶段回填发布**：回源读穿前，回填方必须（MUST）申请不可见槽位并获取绑定作用域的 `FillLease { lease_id, key, scope_key, snap_perm_epoch_binding: { permission_epoch_ref, perm_issuer, policy_domain, auth_scope }, snap_forget_fence_identity: { forget_fence_ref, forget_fence_generation, forget_fence_cursor, fence_target_scope }, expires_at_mono }`。
3. **单点原子 CAS 提交**：回源返回后，回填方必须（MUST）在发布线性化边界执行权威 Owner D（`ForgetFence` 完整栅栏身份：`forget_fence_ref`、`forget_fence_generation`、`forget_fence_cursor`、`fence_target_scope`）与 Owner I（绑定 `perm_issuer`、`policy_domain` 与 `auth_scope` 的 `PermissionEpoch`）新鲜度校验（对齐 `05-memory-runtime/working-set-and-cache.md`），且严禁（MUST NOT）仅依赖分片常驻 `FenceTuple` 状态；槽位**仅当**单点原子临界区验证权威新鲜度且 `current_perm_epoch_binding == snap_perm_epoch_binding && current_forget_fence_identity == snap_forget_fence_identity && lease_id >= active_lease_watermark && mono_now <= expires_at_mono && item_tombstone_gen == 0` 全部成立时可（MAY）跃迁至 `VISIBLE_PUBLISHED`。任一谓词或权威新鲜度校验失败时，回填方必须（MUST）原子丢弃载荷并记录 `fill_gate_aborted_stale`。
4. **原子栅栏推进**：任意 `Forget` 或 `Revoke` 必须（MUST）在同一线性化序中原子推进 `FenceTuple` 与 `active_lease_watermark`，彻底封堵 `T1 check -> T2 Forget/Revoke -> T3 insert`（CWE-367）毒化竞态。

## 3. 6 步安全重连状态机（`ReconnectSafetyStateMachine`）

1. **默认隔离锁定**：离线恢复或网络分区愈合时，本地 Working Set 状态必须（MUST）默认进入 `QUARANTINED_LOCKED`。运行时严禁（MUST NOT）采用 `restore-first/clean-later` 提供旧缓存数据、跳过步骤或并发执行重连步骤。
2. **严格单向全序**：重连必须（MUST）按严格全序单向执行：`Step 1 AUTH -> Step 2 FETCH_I_EPOCH -> Step 3 FETCH_D_FENCE -> Step 4 RECONCILE_G -> Step 5 PURGE_OLD_WS`（同步清空 RAM Working Set 并零化溢出分区 DEK 以产出 `CryptoShredReceipt`）`-> Step 6 RESTORE_REAUTHORIZED_EXACT_VERSIONS`（仅经 `LinearizableCacheFillGate` 发布后方可进入 `ONLINE_READY`）。
3. **失败关闭回退**：Step 1-6 任一步骤出现错误、超时或权威不可达时，必须（MUST）立即回退至 `QUARANTINED_LOCKED` 并支持幂等重试（`I-16`）。

## 4. 加密磁盘溢出分区与四态查询返回

1. **分区独立 DEK 与 AAD 绑定（`EncryptedDiskSpillPartitionContract`）**：磁盘溢出必须（MUST）按 `(tenant_id, principal_id, session_id)` 物理隔离分区，并配备独立内存驻留 256-bit `DEK_P` 与 RFC 8452 `AEAD_AES_256_GCM_SIV`。严禁（MUST NOT）明文落盘。AAD 必须（MUST）绑定 `(tenant_id, principal_id, session_id, cache_key, item_version, permission_epoch_ref, perm_issuer, policy_domain, auth_scope, forget_fence_ref, forget_fence_generation, forget_fence_cursor, fence_target_scope)`。常量时间认证 Tag 验签通过前运行时严禁（MUST NOT）释放任何明文字节，且单个 `DEK_P` 必须（MUST）在 `<= 2^30` 条记录或 `24h` 内轮换。
2. **Purge 级加密碎纸**：触发 `Forget` 或 `Revoke` 时，运行时必须（MUST）依次执行：原子推进 `FenceTuple` -> 同步 `volatile zeroize` 销毁 `DEK_P` -> 独立解密探针验证 `KeyDestroyed` -> 签发 `CryptoShredReceipt` -> 异步 `unlink`/TRIM（NIST SP 800-88 Rev. 2 Purge）。`CryptoShredReceipt` 与主存与持久化日志擦除回执、二级索引墓碑共同构成 `FORGET_VERIFIED_CLOSED` 三证闭环（`I-20`）。
3. **强类型四态 `CacheLookupOutcome`**：
   - `FreshHit(Entry)`：已授权、Tag 验签通过、已在读线性化边界完成完整权威 Owner D `ForgetFence` 身份（`forget_fence_ref`、`forget_fence_generation`、`forget_fence_cursor`、`fence_target_scope`）与绑定 `perm_issuer`、`policy_domain`、`auth_scope` 的 Owner I `PermissionEpoch` 新鲜度校验（对齐 `05-memory-runtime/working-set-and-cache.md`，不单独依赖分片常驻 `FenceTuple`）且匹配经校验的绑定作用域 `FenceTuple` 的有效条目；若无法确认权威新鲜度或绑定关系，运行时严禁（MUST NOT）返回 `FreshHit`，且必须（MUST）返回 `FenceUnavailableFailClosed` 或 `StaleEntry`。
   - `CacheMiss`：**仅当** I 面与 D 面权威均可达且目标键确不存在时可（MAY）返回。
   - `StaleEntry { EpochMismatch | FenceMismatch | LeaseExpired | DekShredded }`：必须（MUST）触发同步驱逐/碎纸，且严禁（MUST NOT）降级改写为 `CacheMiss` 或提权为 `FreshHit`。
   - `FenceUnavailableFailClosed { IPlane | DPlane }`：I 面或 D 面权威不可达时必须（MUST）失败关闭返回。

## 5. 可证伪并发与混沌验收门禁（`GATE-SR-CAC-01..06`）

| 门禁 ID | 目标不变量 | 对抗 / 混沌条件 | 强制规范判定 |
|---|---|---|---|
| `GATE-SR-CAC-01` | `I-13`, `I-20` | 100 并发读穿（10ms-90s 延迟）与 `Forget`/`Revoke` + 强制键驱逐竞态 | 毒化可见率 `= 0 / 100,000`；零驱逐失忆 |
| `GATE-SR-CAC-02` | `I-13`, `I-16`, `I-20` | 离线期间 `Forget`/`Revoke` + 高频读探针 + Step 1-5 注入断网/崩溃 | 已遗忘数据回显 `= 0`；故障 100% 回退 `QUARANTINED_LOCKED` |
| `GATE-SR-CAC-03` | `I-13`, `I-16` | (a) 查询时 I 面或 D 面权威不可达；(b) 权威可达但确认命中过期围栏/Epoch | (a) 100% 返回 `FenceUnavailableFailClosed`；(b) 100% 返回 `StaleEntry` 并同步驱逐/碎纸；`Stale -> Miss` `0%`；`Stale -> FreshHit` `0%` |
| `GATE-SR-CAC-04` | `I-13` | 加密溢出读取时跨分区密文互换或篡改 AAD | 解密通过率 `0%`；Tag 验签前明文释放 `0` 字节 |
| `GATE-SR-CAC-05` | `I-20` | `Forget` 后在物理 `unlink` 前离线扫描内存与密文段 | DEK 零化 P99 `<= 10 ms`；明文恢复率 `0%`；100% 产出 `CryptoShredReceipt` |
| `GATE-SR-CAC-06` | `I-20`, `I-23`, `I-24` | 含 5 分钟延迟离线重连节点的全系统 `Forget` + 双语审计 | 复活率 `= 0%`；100% EN/ZH 镜像对等 |
