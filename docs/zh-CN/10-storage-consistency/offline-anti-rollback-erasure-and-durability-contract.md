---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-09"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3143"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-09"
      last_verification_note: "离线防回滚、加密擦除与 SQLite 持久性契约中文镜像（#3143）。"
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
    source: "10-storage-consistency/offline-anti-rollback-erasure-and-durability-contract.md"
    en: "docs/en/10-storage-consistency/offline-anti-rollback-erasure-and-durability-contract.md"
    zh-CN: null
---
# 离线防回滚、加密擦除与 SQLite 持久性契约

- 源规范：[规范性原文](../../../10-storage-consistency/offline-anti-rollback-erasure-and-durability-contract.md)
- 源版本：a23078c875446e95a3983726f1449d695b524210
- 英文镜像：[Offline Anti-Rollback, Cryptographic Erasure, and SQLite Durability Contract](../../en/10-storage-consistency/offline-anti-rollback-erasure-and-durability-contract.md)

**权威与范围：** 本纯架构配套规范位于 `10-storage-consistency/`，关闭 Issue #3143（上级伞单 #1867、#1872；关联 #3064、#3094、#3096、#3102、#3114、#3128）。作为 `09-security-governance/forget-anti-rollback-recovery-addendum.md`、`10-storage-consistency/storage-physical-consistency-contract.md` 与 `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md` 的配套规范（不修改前述文件），仅定义规范性契约与可证伪验收标准，不声明运行期实现或测试已执行通过。

## 1. 权威边界与诚实安全模型

1. **无第十个 Owner：** 依据 `01-system-architecture/system-boundaries.md` §16.3，**Owner D** 仍是 `ForgetOperation`、`ForgetFence` 与单调 `d_fence_generation` 的唯一逻辑权威；**Owner I** 治理防回滚 Witness 控制面、保留策略与恢复裁决；存储执行角色仅执行持久化、加密擦除与证据输出，MUST NOT 签发或推进 D 逻辑代际。
2. **诚实物理孤岛安全边界：** 在完全永久断网且遭受同时回滚整机磁盘、OS Keychain/TPM 状态与内存物理快照的孤岛攻击模型下，不存在纯软件防回滚解。本架构显式将该威胁上限界定为：下次联网与 `CloudExternalWitness` 对账时必检，或在 Phase 2+ 引入多设备本地局域网/蓝牙互证。

## 2. Phase 1 离线 Scenario B 死锁破局与双层防回滚模型

为消除 Phase 1 Local-First 单机节点（`brain.sqlite` + 本地硬件根）在本地 D 提交（`N+1`）与外部 Witness ACK 之间崩溃所致的永久 `QUARANTINE_FAIL_STOP` 死锁（对应 `forget-anti-rollback-recovery-addendum.md` Scenario B），系统采用 **Dual-HWM 解耦**、**Ariadne 幂等纪元 CAS 前滚**、**跨平台持久化原子重命名** 与对齐 2026 OS 硬件现实的 **双层防回滚模型**：

**离线终态、LocalHardwareWitness 激活与准入围栏关系：** `QUARANTINE_FAIL_STOP` 是 `09-security-governance/forget-anti-rollback-recovery-addendum.md` 中规范 `QUARANTINED` 状态（第 79、84、134、137 行的 LocalHardwareWitness、保留期与隔离规定）的精确存储层实现；两个名称 1:1 等价，表示同一个 Fail-Stop 隔离状态，而 `RestoreFenced` 是该状态必须同时断言的存储准入围栏，并非另一状态。仅凭本地 `witnessed_hwm` 或本地恢复的 OS Keychain 状态，MUST NEVER 授权激活。根据规范 `LocalHardwareWitness`（Phase 1 Local-first 离线）配置，只有在以下条件全部经过独立验证时，本地恢复验证 MAY 授权离线激活：(a) 设备本地单调硬件信任根完整，且位于 SQLite/备份/恢复域之外；(b) 由 Owner I 治理的离线同步租约有效、有限、为正值且未过期，并使用绑定的不可回滚单调时钟判断到期；(c) 独立取得并验证经过认证的 D 权威检查点/证据，其中标识权威账本、代际或序号、检查点标识符及摘要，并将其与待恢复候选及硬件 Witness 绑定关系核验。为避免云端死锁，此 `LocalHardwareWitness` 许可本身不要求仅为离线激活而取得在线 `CloudExternalWitness` ACK；但绝不允许以本地 HWM 或恢复的 Keychain 值替代独立 D 权威证据。任何未经验证或存在回滚歧义的恢复，或任何无法验证硬件信任根完整性、有效且未过期的离线租约、独立 D 权威检查点/证据的恢复，MUST 保持在 `QUARANTINE_FAIL_STOP`（规范 `QUARANTINED`）并断言 `RestoreFenced`，直至在线 Witness 对账以及明确经 Owner D / Owner I 权威指导的验证、协调与恢复成功。两个状态名称具有完全相同的 Owner D / Owner I 权威指导恢复语义。以下情况也 MUST 进入 `QUARANTINE_FAIL_STOP` 并同时断言 `RestoreFenced`：(d) 发生回滚或分叉，包括 Witness `server_size < N_wit,last` 或 `server_size > N_local`；(e) 证明无效、身份/日志 origin/连续性不匹配、纪元 CAS 摘要失配，或 Witness `422 Unprocessable Entity`；(f) Witness 检查点缺失、过期、回滚、未认证、不可用、不一致或无法绑定，或 Witness 确认缺失、超时、不可达、未认证或无法验证；(g) 有界协调重试预算耗尽（`WITNESS_RECONCILIATION_RETRY_EXHAUSTED`）；或 (h) 备份保留上限未知、无界、非正值或缺乏证明。`QUARANTINE_FAIL_STOP`（规范 `QUARANTINED`）与 `RestoreFenced` 生效期间，恢复激活、受保护读写、发布、索引重建、投递、同步及导出 MUST 全部被阻断。只有经 Owner D / Owner I 权威明确指导的验证、协调与恢复，方可解除这一个隔离状态并解除 `RestoreFenced`；禁止自动解除围栏。此等价关系不转移或改变 Owner D 对 `ForgetOperation`、`ForgetFence`、`d_fence_generation` 的权威，也不转移或改变 Owner I 对 `PermissionEpoch`、Witness 控制面、授权及撤销的权威。

1. **OS 硬件能力对齐（双层模型）：** 鉴于 Windows 未向第三方应用开放通用 TPM 2.0 NV 单调计数器生命周期 API（且 NV 擦写受寿命限制），Apple Secure Enclave 亦未开放通用第三方单调计数器 API，防回滚拆分为显式双层：
   - **Layer 1（设备本地纪元与密钥棘轮）：** 每次推进纪元时单向棘轮化硬件绑定的 OS Keychain / DPAPI / Secure Enclave 密封密钥（$K_{\text{seal}, e+1} = \mathrm{KDF}(K_{\text{seal}, e}, \text{epoch}\|\text{digest})$），用于封装本地纪元检查点与只追加本地 Merkle 哈希链。
   - **Layer 2（联网云端状态根锚定）：** 由 Owner I 治理的外部 C2SP `tlog-witness` v1.1.0 仲裁共签（`tlog-policy` $k$-of-$n$）。
2. **Dual-HWM 解耦与严格全局完成规则：** 严格分离 `local_hwm`（$N_{\text{local}}$，本地不可逆穿刺与 Merkle 日志长度）与 `witnessed_hwm`（$N_{\text{wit}}$，外部共签检查点长度）。离线期间允许 $N_{\text{local}} \ge N_{\text{wit}}$，本地遗忘 MUST NOT 阻塞于网络 I/O。**全局遗忘完成（Global Forget Completion）** MUST 由 Owner D 与每一相关执行 Owner 按照所有受影响 Owner 均已接受的完成证据契约共同决定；Owner D 与 Owner I 均不得单方面宣告全局遗忘完成。Owner D 提供权威的 `ForgetOperation` / `ForgetFence` 状态，以及 D 域完成谓词与证据。Owner I 保留全局授权、保留策略/法律保全、外部副本策略、全局 Forget 目标清单、全局完成标准及完成评估协调权。每一相关执行 Owner MUST 提供其必需且已被接受的完成/擦除证据。绑定 D 账本身份与检查点的独立 Witness 确认（$N_{\text{wit}} \ge N_{\text{local}}$）是必要的防回滚证据，但不赋予 Witness 独立宣告 Global Forget Completion 的权力。完成还 MUST 遵守 Owner I 当前的 `PermissionEpoch`、授权与撤销权威。

**全设备离线租约持有者门禁：** 只要任何受治理设备仍持有未过期且未协调的离线同步租约（`max_offline_witness_sync_lease_ms`），Owner I MUST NOT 宣告 Global Forget Completion。完成 MUST 等待每一持有有效离线租约的受治理设备完成 Forget fence 协调并作出证明，或其有界离线租约已过期或被撤销。在每一受影响设备上，租约过期或撤销 MUST 在本地转入 `QUARANTINE_FAIL_STOP` 并同时断言 `RestoreFenced`，阻断所有普通读、写、同步、恢复与导出操作，直至经权威明确指导的恢复完成。租约过期或撤销绝不是 Forget 确认或完成证明，且 MUST NOT 满足或自动推进 Global Forget Completion。
3. **跨平台持久化原子重命名契约（Durable Rename）：** `intent.wal`（本规范）与 `.migration_state.json`（SQLite 迁移规范）在执行任何依赖该日志的不可逆变更前，MUST 完成 4 步持久化重命名屏障：(a) 写入临时文件并刷盘数据与元数据（Linux `fsync(2)`、macOS `fcntl(F_FULLFSYNC)`、Windows `FlushFileBuffers`）；(b) 原子重命名（POSIX `rename(2)`、Windows `MoveFileExW(MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH)`）；(c) 持久化父目录项（Linux `fsync(dir_fd)`、macOS `fcntl(dir_fd, F_FULLFSYNC)` 或经验证的 Windows `MOVEFILE_WRITE_THROUGH` / 目录句柄刷盘）；(d) 任一持久化步骤失败或无法保证时，立即 Fail-Closed 中止，MUST NOT 继续执行不可逆状态变更。
4. **Ariadne 幂等纪元 CAS 前滚（`intent.wal`）：** 在修改 `brain.sqlite` 或棘轮化 $K_{\text{seal}}$ 前，协调器 MUST 按跨平台持久化原子重命名契约将携带稳定 `intent_id = (d_ledger_id, epoch+1, intent_digest)` 的 `Intent(intent_id, epoch+1, target_tags, new_log_leaf, new_pprf_digest)` 落盘至 SQLite 回滚日志之外的 `intent.wal`。崩溃重启若发现未终结 `intent.wal`，**仅允许前滚（Roll-Forward ONLY）**（严禁回滚，MUST NOT），并受原子纪元 CAS 棘轮规则约束：
   - 若 `current_sealed_epoch == e`：执行棘轮 $K_{\text{seal}, e} \to K_{\text{seal}, e+1}$ 并原子密封 `(e+1, intent_digest)`。
   - 若 `current_sealed_epoch == e+1` 且已存 `intent_digest == intent.digest`：视为密钥棘轮已完成（MUST NOT 重复棘轮），直接幂等继续由 `intent_id` 绑定的 `brain.sqlite` 提交与 `local_hwm` 更新。
   - 若 `current_sealed_epoch > e+1` 或 `intent_digest` 失配：立即进入 `QUARANTINE_FAIL_STOP`。
5. **C2SP `tlog-witness` v1.1.0 联网对账（单调下界 `409` 追平 vs. `422` 熔断）：** 重连后节点提交 `POST /add-checkpoint`：
   - **`200 OK`：** 校验共签及 D 账本/检查点绑定后推进 `witnessed_hwm = N_local`。
   - **`409 Conflict` 且满足 $N_{\text{wit,last}} \le \text{server\_size} \le N_{\text{local}}$：** 必须先拉取 Witness 最新签名检查点 $C_{\text{wit}}(\text{server\_size})$，核验其密码学签名、精确日志 origin/身份，以及从既有可信检查点 $C_{\text{wit}}(N_{\text{wit,last}})$ 到 $C_{\text{wit}}(\text{server\_size})$ 的 Merkle 一致性证明；再核验 `server_size` 到 $N_{\text{local}}$ 的一致性证明后方可重试追平提交；任何签名、身份或连续性不匹配立即进入 `QUARANTINE_FAIL_STOP`。
   - **`server_size < N_wit,last`（Witness 自身回滚）、`server_size > N_local`、`422 Unprocessable Entity` 或证明/身份无效：** 立即进入 `QUARANTINE_FAIL_STOP`，拒绝全部受保护读、写、发布、索引与恢复激活。
   - **有界协调重试与终态失败：** Witness 协调/防回滚验证 MUST 使用有限预算：最多 5 次总尝试（含首次尝试），指数退避且每次延迟最多 1 秒，每次协调操作的绝对总期限最多 10 秒。任何重试均不得延长总期限或重置尝试预算。预算耗尽时，转入 `QUARANTINE_FAIL_STOP` 并同时断言且保持 `RestoreFenced`；阻断所有普通读、写、同步、恢复与导出操作，并发出稳定终态审计/错误码 `WITNESS_RECONCILIATION_RETRY_EXHAUSTED`。只有经 Owner D / Owner I 权威明确指导的协调与恢复且验证成功后，方可清除 `QUARANTINE_FAIL_STOP` 并解除 `RestoreFenced`；禁止无界重试、静默降级或自动解除围栏。

## 3. NIST SP 800-88 Rev.2 加密擦除、LinEra 血缘擦除与 Rebound 恢复门禁

1. **NIST SP 800-88 Rev.2（2025-09）加密擦除边界：** 所有持久化记忆载荷 MUST 采用 DEK 信封加密。物理擦除结合全副本 DEK 销毁、`PRAGMA secure_delete = ON` 与派生索引（FTS5 / 向量）重建。应用层覆写/解链回执（`BackupPurgeReceipt`）仅作逻辑/应用层证据，MUST NOT 宣称为物理介质级擦除保证。
2. **LinEra 完备血缘可穿刺 PRF 与扇入控制：** 根密钥状态 $S$ 采用由 $K_{\text{seal}, e}$ 密封的 GGM 树形可穿刺 PRF（PPRF）。任一衍生对象 $d$ 按 $k_d = \mathrm{HKDF}(k_{p_1} \| \dots \| k_{p_m} \| F(S, t_d); \texttt{"lf/lineage"} \| t_d)$ 派生密钥，并强制 5 项完备血缘不变量：(a) 所有可影响 $d$ 生成结果的可见输入 MUST 登记为父节点；(b) 父节点 tag 在 HKDF 前 MUST 确定性排序并去重；(c) AEAD 关联数据（AD）MUST 同时绑定对象 tag $t_d$ 与完整已排序父节点 tag 集合；(d) **4-turn 滑窗扇入上限** MUST 限制写入器实际可见的输入范围（绝非仅截断登记列表）；(e) 缺失、篡改或无法验证血缘的对象 MUST Fail-Closed。遗忘 $t_s$ 时执行 $\mathsf{Puncture}(S, t_s)$ 并棘轮化 $K_{\text{seal}}$，使整棵衍生闭包数学不可解。
3. **Rebound 单调合并恢复门禁（独立 D 与 Witness 前置条件）：** 常规备份 MUST NOT 包含 $S_e$ 或 $K_{\text{seal}, e}$。恢复旧备份 $B$ 时 MUST NEVER 回退 $S_{\text{cur}}$，而是以 $S_{\text{cur}}$ 过滤解密 $B$ 丢弃已穿刺闭包。激活前门禁 MUST 同时满足：(a) 获取脱离 $B$ 回滚域的独立 D 权威提交/检查点证据；(b) 校验账本身份、命名空间与检查点摘要；(c) 校验有限、正值且具目录证据的保留期边界，并将 D 提交绑定到适用且经独立验证的 Witness 证据；(d) 追加 `AUTHORIZED_RESTORE`。在规范 `LocalHardwareWitness` 配置下，只有在以下三个本地条件全部经过独立验证时，恢复 MAY 在无需在线 `CloudExternalWitness` ACK 的情况下离线激活：设备本地单调硬件信任根完整、离线租约有效且有限/为正值/未过期，以及经过独立认证和验证并绑定待恢复候选与硬件 Witness 的 D 权威检查点证据。任何未经验证、存在回滚歧义、租约过期或无法验证租约、或其他无效的恢复，MUST 保持在 `QUARANTINE_FAIL_STOP`（规范 `QUARANTINED`）并断言 `RestoreFenced`。依赖 `CloudExternalWitness` 的恢复，或任何缺少有效 `LocalHardwareWitness` 证据的恢复，MUST 保持在 `QUARANTINE_FAIL_STOP` 并断言 `RestoreFenced`，直至在线 Witness 对账以及明确经 Owner D / Owner I 权威指导的恢复成功。仅凭本地 `witnessed_hwm` 或本地恢复后的 Keychain 状态 MUST NEVER 授权激活。 此 `LocalHardwareWitness` 配置严格遵循且 MUST NOT 覆盖规范文件 `09-security-governance/forget-anti-rollback-recovery-addendum.md`（第 134–135 行，Witness ACK 丢失与场景 B）：如果当前配置所要求的 Witness 本身（无论是 `LocalHardwareWitness` 还是 `CloudExternalWitness`）尚未持久确认 `d_fence_generation = N+1` 或发生 ACK 丢失，则恢复候选 MUST NOT 进入 `Active`，并 MUST 保持在 `QUARANTINE_FAIL_STOP`（规范状态 `QUARANTINED`）且断言 `RestoreFenced`；符合条件的 `LocalHardwareWitness` 离线激活要求本地硬件 Witness 对绑定检查点作出持久确认，且不存在任何活动 Witness ACK 丢失。
4. **保留期不变量与 `ProjectionOwner::prove_erased` 回执：** 恢复激活前 MUST 校验有限、正值且具目录证据的 `max_backup_retention_ttl`（未知/无界/非正值 Fail-Closed），并在 Owner D/I 联合批准后强制 `tombstone_retention_ttl > max_backup_retention_ttl`。全部存储投影（D1、D2 FTS5、D3 向量、D5 外部载体）MUST 实现 `ProjectionOwner::prove_erased(target_scope_digest, d_fence_generation) -> ErasureProofReceipt`，返回 `(projection_id, d_fence_generation, verified_watermark, erased_or_punctured_digest, verified_at)`；缺失或过期回执一律 Fail-Closed。

## 4. 存储协议断层收口与 `SQLiteDurabilityProfile-V1` 状态机

### 4.1 协议断层收口矩阵

| 协议断层 | 规范性架构收口方案 |
|---|---|
| `CommitReceipt` 14 字段 vs. 4 字段断层 | 规范 `CommitReceipt` 冻结 14 项必填非空字段：`(1) receipt_id`、`(2) operation_id`、`(3) tenant_id`、`(4) partition_id`、`(5) epoch`、`(6) commit_watermark`、`(7) sub_seq`、`(8) d_fence_generation`、`(9) request_digest`、`(10) payload_digest`、`(11) state_root_digest`、`(12) committed_at_ms`、`(13) issuer_id`、`(14) authority_signature`。4 字段精简结构仅限非权威内部投影，MUST NOT 跨越外部或恢复边界。 |
| `CommitSequence` 5 元组偏序 vs. 标量 `u64` | 跨分区排序统一采用 5 元组 `(tenant_id, partition_id, epoch, commit_watermark, sub_seq)`；标量 `u64` 仅在单一 `(tenant_id, partition_id, epoch)` 作用域内有效，MUST NOT 跨分区或跨纪元比较。 |
| `FileCasHwmCarrier` 跨进程竞态与锁序 | 禁止裸文件读-改-写 CAS。Phase 1 优先使用单库 `brain.sqlite` `BEGIN IMMEDIATE`（零独立文件锁）；若使用外部 `flock(intent.wal.lock)`，MUST 严格先于 `brain.sqlite BEGIN IMMEDIATE` 获取（严禁反向获取），出错/退出即释放，开放流量前经纪元 CAS 前滚恢复。 |
| `scripts/ci/single_uow_allowlist.txt` 5 处生产豁免 | 登记于 `scripts/ci/single_uow_allowlist.txt` 的 5 处历史豁免归类为 Phase-1 解冻后外部实现债；严禁新增豁免（MAY NOT），全部 Phase-1 D1/D2/D4 写入 MUST 收敛至统一 `SqliteUnitOfWork`。 |

### 4.2 `SQLiteDurabilityProfile-V1` 短事务 Intent/Lease 状态转移表

| 当前状态 | 事件 / 触发条件 | 目标状态 | 强制持久性与 Fail-Closed 动作 |
|---|---|---|---|
| `IDLE` | 发起遗忘 / 纪元推进 | `INTENT_WRITTEN` | 在任何数据库或密钥变更前经跨平台持久化原子重命名落盘 `intent.wal`（`intent_id`、`epoch+1`、摘要）。 |
| `INTENT_WRITTEN` | 纪元 CAS 棘轮 + `BEGIN IMMEDIATE` D1/D2/D4 提交 | `COMMITTED_LOCAL` | 执行 $K_{\text{seal}}$ 幂等纪元 CAS 棘轮、PPRF 穿刺、提交 `brain.sqlite`（`WAL`、`synchronous=FULL`）、按 `intent_id` 推进 `local_hwm` 后解链 `intent.wal`。 |
| `INTENT_WRITTEN` | 进程崩溃 / 掉电 | `ROLL_FORWARD_RECOVERY` | 重启时 MUST 经纪元 CAS 幂等前滚 `intent.wal` 至 `COMMITTED_LOCAL`（`e+1` 摘要一致时禁止重复棘轮）；严禁回滚（MUST NOT）。 |
| `COMMITTED_LOCAL` | 联网 `POST /add-checkpoint` 返回 `200 OK` | `WITNESSED` | 校验共签及 D 账本/检查点绑定后推进 `witnessed_hwm = N_local`。 |
| `COMMITTED_LOCAL` | `409 Conflict` 且 `N_wit,last <= server_size <= N_local` | `COMMITTED_LOCAL` | 先拉取并验签 Witness 最新检查点，核验 `N_wit,last -> server_size` 与 `server_size -> N_local` 连续性证明后再重试追平；任意不匹配转入 `QUARANTINE_FAIL_STOP`。 |
| `COMMITTED_LOCAL` / `WITNESSED` | 以下任一情况：OS Keychain 不具备单调防回滚能力；硬件信任根被重置/不可用；离线租约过期/撤销/无法在认证云端对账前验证；发生回滚/分叉（`server_size < N_wit,last` 或 `server_size > N_local`）；证明无效或身份/日志 origin/连续性不匹配；纪元 CAS 摘要失配；Witness `422`；Witness 检查点缺失/过期/回滚/未认证/不可用/不一致/无法绑定，或 Witness 确认缺失/超时/不可达/无效；有界重试耗尽（`WITNESS_RECONCILIATION_RETRY_EXHAUSTED`）；或备份保留上限未知/无界/非正值/缺乏证明。 | `QUARANTINE_FAIL_STOP` = 规范 `QUARANTINED`（同一个 1:1 等价状态；同时断言 `RestoreFenced`） | 立即 Fail-Closed；阻断恢复激活、受保护读写、发布、索引重建、投递、同步及导出，直至经 Owner D / Owner I 权威明确指导的验证与恢复解除这一个隔离状态并解除 `RestoreFenced`；禁止自动解除围栏；永不视作 Global Forget Completion。 |

### 4.3 可执行验收判据（`SC-04`–`SC-18` 闭环矩阵）

| 检查项 | 故障 / 验证场景 | 可证伪通过判据 | 状态 |
|---|---|---|---|
| `SC-04` | 双域提交与 14 字段 `CommitReceipt` 边界 | 每次外部化提交输出全部 14 冻结字段；4 字段投影在恢复/BMCP 边界被拒绝。 | `NOT RUN` |
| `SC-05` | 跨分区 `CommitSequence` 比较 | 5 元组偏序对跨分区/跨纪元标量 `u64` 比较 Fail-Closed 拒绝。 | `NOT RUN` |
| `SC-06` | 多进程并发推进 HWM 与锁序 | 严格 `flock -> BEGIN IMMEDIATE`（或单库 UoW）零丢失更新、零撕裂文件、零 AB-BA 死锁。 | `NOT RUN` |
| `SC-10` | 写入 `intent.wal` 后或 $K_{\text{seal}}$ 棘轮后、SQLite 提交前崩溃（离线 Scenario B） | 重启经纪元 CAS 幂等前滚且不重复棘轮，零永久死锁、零已遗忘数据复活。 | `NOT RUN` |
| `SC-12` | 联网重连：`409` 追平 vs. Witness 回滚（`server_size < N_wit,last`）vs. `422` 分叉 | 仅 `N_wit,last <= server_size <= N_local` 且证明有效时追平；Witness 回滚、`server_size > N_local` 或 `422` 进入 `QUARANTINE_FAIL_STOP`。 | `NOT RUN` |
| `SC-13` | Rebound 旧备份 $B$ 恢复 + 独立 D/Witness 与保留期 TTL 门禁 | 经 $S_{\text{cur}}$ 过滤丢弃已穿刺闭包；缺少独立 D/Witness 证据或无效/无界 TTL 时保持 `QUARANTINE_FAIL_STOP`。 | `NOT RUN` |
| `SC-17` | LinEra 完备血缘 PPRF 穿刺与 D1/D2/D3/D5 `ProjectionOwner::prove_erased` | 已穿刺源对象及全部衍生闭包不可解密；缺失血缘 Fail-Closed；全部投影输出可验证 `ErasureProofReceipt`。 | `NOT RUN` |
| `SC-18` | `scripts/ci/single_uow_allowlist.txt` 零新增与 Phase-1 UoW 收敛 | 严禁新增豁免条目；既有 5 处豁免登记为外部 Rust 实现债。 | `NOT RUN` |
