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
- 源版本：b67716ff07f8a490e6fa0bf68d673ab184584a06
- 英文镜像：[Offline Anti-Rollback, Cryptographic Erasure, and SQLite Durability Contract](../../en/10-storage-consistency/offline-anti-rollback-erasure-and-durability-contract.md)

**权威与范围：** 本纯架构配套规范位于 `10-storage-consistency/`，关闭 Issue #3143（上级伞单 #1867、#1872；关联 #3064、#3094、#3096、#3102、#3114、#3128）。作为 `09-security-governance/forget-anti-rollback-recovery-addendum.md`、`10-storage-consistency/storage-physical-consistency-contract.md` 与 `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md` 的配套规范（不修改前述文件），仅定义规范性契约与可证伪验收标准，不声明运行期实现或测试已执行通过。

## 1. 权威边界与诚实安全模型

1. **无第十个 Owner：** 依据 `01-system-architecture/system-boundaries.md` §16.3，**Owner D** 仍是 `ForgetOperation`、`ForgetFence` 与单调 `d_fence_generation` 的唯一逻辑权威；**Owner I** 治理防回滚 Witness 控制面、保留策略与恢复裁决；存储执行角色仅执行持久化、加密擦除与证据输出，MUST NOT 签发或推进 D 逻辑代际。
2. **诚实物理孤岛安全边界：** 在完全永久断网且遭受同时回滚整机磁盘、OS Keychain/TPM 状态与内存物理快照的孤岛攻击模型下，不存在纯软件防回滚解。本架构显式将该威胁上限界定为：下次联网与 `CloudExternalWitness` 对账时必检，或在 Phase 2+ 引入多设备本地局域网/蓝牙互证。

## 2. Phase 1 离线 Scenario B 死锁破局与双层防回滚模型

为消除 Phase 1 Local-First 单机节点（`brain.sqlite` + 本地硬件根）在本地 D 提交（`N+1`）与外部 Witness ACK 之间崩溃所致的永久 `QUARANTINED` 死锁（对应 `forget-anti-rollback-recovery-addendum.md` Scenario B），系统采用 **Dual-HWM 解耦**、**Ariadne 确定性前滚** 与对齐 2026 OS 硬件现实的 **双层防回滚模型**：

1. **OS 硬件能力对齐（双层模型）：** 鉴于 Windows 未向第三方应用开放通用 TPM 2.0 NV 单调计数器生命周期 API（且 NV 擦写受寿命限制），Apple Secure Enclave 亦未开放通用第三方单调计数器 API，防回滚拆分为显式双层：
   - **Layer 1（设备本地纪元与密钥棘轮）：** 每次推进纪元时单向棘轮化硬件绑定的 OS Keychain / DPAPI / Secure Enclave 密封密钥（$K_{\text{seal}, e+1} = \mathrm{KDF}(K_{\text{seal}, e}, \text{epoch}\|\text{digest})$），用于封装本地纪元检查点与只追加本地 Merkle 哈希链。
   - **Layer 2（联网云端状态根锚定）：** 由 Owner I 治理的外部 C2SP `tlog-witness` v1.1.0 仲裁共签（`tlog-policy` $k$-of-$n$）。
2. **Dual-HWM 解耦：** 严格分离 `local_hwm`（$N_{\text{local}}$，本地不可逆穿刺与 Merkle 日志长度）与 `witnessed_hwm`（$N_{\text{wit}}$，外部共签检查点长度）。离线期间允许 $N_{\text{local}} \ge N_{\text{wit}}$；本地遗忘 MUST NOT 阻塞于网络 I/O，而全局遗忘完成（Global Forget Completion）仍 MUST 等待 $N_{\text{wit}} \ge N_{\text{local}}$（或依据 Owner I 策略等待离线租约过期/撤销）。
3. **Ariadne 确定性前滚（`intent.wal`）：** 在修改 `brain.sqlite` 或棘轮化 $K_{\text{seal}}$ 前，协调器 MUST 通过 `write -> fsync -> atomic rename` 将 `Intent(epoch+1, target_tags, new_log_leaf, new_pprf_digest)` 持久化至 SQLite 回滚日志之外的 `intent.wal`。崩溃重启若发现未终结的 `intent.wal`，**仅允许幂等前滚（Roll-Forward ONLY）**（重放穿刺、推进 $K_{\text{seal}}$、提交 `local_hwm` 后删除 `intent.wal`）。严禁回滚已落盘的 `intent.wal`（MUST NOT），从而彻底消除 Scenario B 离线自死锁并保持单调不可复活。
4. **C2SP `tlog-witness` v1.1.0 联网对账（`409` 追平 vs. `422` 熔断）：** 重连后节点提交 `POST /add-checkpoint`：
   - **`200 OK`：** 推进 `witnessed_hwm = N_local`。
   - **`409 Conflict` 且返回 `server_size`（$\le N_{\text{local}}$）：** 表明此前仅丢失 ACK；客户端 MUST 以 `server_size` 至 $N_{\text{local}}$ 重算 Merkle 一致性证明并重提交自动追平。
   - **`422 Unprocessable Entity`、`server_size > N_local` 或一致性证明无效：** 确认发生主机回滚或日志分叉；节点 MUST 立即进入 `QUARANTINE_FAIL_STOP`，拒绝全部受保护读、写、发布、索引与恢复激活。

## 3. NIST SP 800-88 Rev.2 加密擦除、LinEra 血缘擦除与 Rebound 恢复门禁

1. **NIST SP 800-88 Rev.2（2025-09）加密擦除边界：** 所有持久化记忆载荷 MUST 采用 DEK 信封加密。物理擦除结合全副本 DEK 销毁、`PRAGMA secure_delete = ON` 与派生索引（FTS5 / 向量）重建。应用层覆写/解链回执（`BackupPurgeReceipt`）仅作逻辑/应用层证据，MUST NOT 宣称为物理介质级擦除保证。
2. **LinEra 血缘完备可穿刺 PRF 与扇入控制：** 为防止衍生记忆（摘要/事实/画像）泄露，根密钥状态 $S$ 采用由 $K_{\text{seal}, e}$ 密封的 GGM 树形可穿刺 PRF（PPRF）。任一衍生对象 $d$ 按全部可见父密钥 $k_{p_1}, \dots, k_{p_m}$ 派生 $k_d = \mathrm{HKDF}(k_{p_1} \| \dots \| k_{p_m} \| F(S, t_d); \texttt{"lf/lineage"} \| t_d)$ 并绑定至 AEAD 关联数据（AD）。遗忘源对象 $t_s$ 时执行 $\mathsf{Puncture}(S, t_s)$ 并棘轮化 $K_{\text{seal}, e} \to K_{\text{seal}, e+1}$，使整棵衍生闭包（含历史备份与 SQLite 空闲页）数学不可解。编译层 MUST 强制 **4-turn 滑窗血缘扇入上限**以约束连带擦除半径。
3. **Rebound 单调合并恢复门禁：** 常规备份 MUST NOT 包含 $S_e$ 或 $K_{\text{seal}, e}$。恢复旧备份 $B$ 时 MUST NEVER 回退 $S_{\text{cur}}$；恢复门禁 MUST 以 $S_{\text{cur}}$ 过滤解密 $B$（静默丢弃已穿刺闭包），校验 `witnessed_hwm` 与保留期限边界，并在激活前追加 `AUTHORIZED_RESTORE` 审计记录。
4. **保留期不变量与 `ProjectionOwner::prove_erased` 回执：** 恢复激活前 MUST 校验有限、正值且具目录证据的 `max_backup_retention_ttl`（未知/无界/非正值 Fail-Closed），并在 Owner D/I 联合批准后强制 `tombstone_retention_ttl > max_backup_retention_ttl`。全部存储投影（D1、D2 FTS5、D3 向量、D5 外部载体）MUST 实现 `ProjectionOwner::prove_erased(target_scope_digest, d_fence_generation) -> ErasureProofReceipt`，返回 `(projection_id, d_fence_generation, verified_watermark, erased_or_punctured_digest, verified_at)`；缺失或过期回执一律 Fail-Closed。

## 4. 存储协议断层收口与 `SQLiteDurabilityProfile-V1` 状态机

### 4.1 协议断层收口矩阵

| 协议断层 | 规范性架构收口方案 |
|---|---|
| `CommitReceipt` 14 字段 vs. 4 字段断层 | 规范 `CommitReceipt` 冻结 14 字段（身份、作用域、`d_fence_generation`、`commit_watermark`、摘要、时间戳、权威签名）；4 字段精简结构仅限非权威内部投影，MUST NOT 跨越外部或恢复边界。 |
| `CommitSequence` 5 元组偏序 vs. 标量 `u64` | 跨分区排序统一采用 5 元组 `(tenant_id, partition_id, epoch, commit_watermark, sub_seq)`；标量 `u64` 仅在单一 `(tenant_id, partition_id, epoch)` 作用域内有效，MUST NOT 跨分区或跨纪元比较。 |
| `FileCasHwmCarrier` 跨进程竞态 | 禁止裸文件读-改-写 CAS；HWM 推进 MUST 使用经独占建议文件锁（`flock`）或单库 `brain.sqlite` `BEGIN IMMEDIATE` 事务串行化的原子 `intent.wal`（`write -> fsync -> rename`）。 |
| `single_uow_allowlist.txt` 5 处生产写豁免 | 现有 5 处生产写事务豁免归类为 Phase-1 解冻后外部实现债；严禁新增豁免（MAY NOT），全部 Phase-1 D1/D2/D4 写入 MUST 收敛至统一 `SqliteUnitOfWork`。 |

### 4.2 `SQLiteDurabilityProfile-V1` 短事务 Intent/Lease 状态转移表

| 当前状态 | 事件 / 触发条件 | 目标状态 | 强制持久性与 Fail-Closed 动作 |
|---|---|---|---|
| `IDLE` | 发起遗忘 / 纪元推进 | `INTENT_WRITTEN` | 在任何数据库或密钥变更前先落盘 `intent.wal`（`write -> fsync -> atomic rename`）。 |
| `INTENT_WRITTEN` | 获取 `BEGIN IMMEDIATE` 并执行穿刺与 D1/D2/D4 提交 | `COMMITTED_LOCAL` | 执行 PPRF 穿刺、棘轮化 $K_{\text{seal}}$、提交 `brain.sqlite`（`WAL`、`synchronous=FULL`）、推进 `local_hwm` 后解链 `intent.wal`。 |
| `INTENT_WRITTEN` | 进程崩溃 / 掉电 | `ROLL_FORWARD_RECOVERY` | 重启时 MUST 幂等前滚 `intent.wal` 至 `COMMITTED_LOCAL`；严禁回滚（MUST NOT）。 |
| `COMMITTED_LOCAL` | 联网 `POST /add-checkpoint` 返回 `200 OK` | `WITNESSED` | 持久化共签检查点并推进 `witnessed_hwm = N_local`。 |
| `COMMITTED_LOCAL` | `409 Conflict` 且 `server_size <= N_local` | `COMMITTED_LOCAL` | 基于 `server_size` 重算 Merkle 一致性证明并重试提交。 |
| `COMMITTED_LOCAL` / `WITNESSED` | `422 Unprocessable Entity`、`server_size > N_local`、无效证明或离线租约过期 | `QUARANTINE_FAIL_STOP` | 立即 Fail-Closed；拒绝全部受保护读、写、发布、重建与恢复激活。 |

### 4.3 可执行验收判据（`SC-04`–`SC-18` 闭环矩阵）

| 检查项 | 故障 / 验证场景 | 可证伪通过判据 | 状态 |
|---|---|---|---|
| `SC-04` | 双域提交与 14 字段 `CommitReceipt` 边界 | 每次外部化提交输出完整 14 规范字段；4 字段投影在恢复/BMCP 边界被拒绝。 | `NOT RUN` |
| `SC-05` | 跨分区 `CommitSequence` 比较 | 5 元组偏序对跨分区/跨纪元标量 `u64` 比较 Fail-Closed 拒绝。 | `NOT RUN` |
| `SC-06` | 多进程并发推进 HWM | 串行化 `intent.wal` / `BEGIN IMMEDIATE` 零丢失更新、零撕裂 HWM 文件。 | `NOT RUN` |
| `SC-10` | 写入 `intent.wal` 后、提交 `brain.sqlite` 前崩溃（离线 Scenario B） | 重启确定性前滚至 `COMMITTED_LOCAL`，零永久死锁、零已遗忘数据复活。 | `NOT RUN` |
| `SC-12` | Witness ACK 丢失（`409`）vs. 回滚分叉（`422`）联网重连 | `409` 且 `server_size <= N_local` 经一致性证明自动追平；`422` 或 `server_size > N_local` 进入 `QUARANTINE_FAIL_STOP`。 | `NOT RUN` |
| `SC-13` | Rebound 旧备份 $B$ 恢复与保留期 TTL 门禁 | 经 $S_{\text{cur}}$ 过滤丢弃已穿刺闭包；无效/无界 TTL 或批准后 `tombstone_retention_ttl <= max_backup_retention_ttl` Fail-Closed。 | `NOT RUN` |
| `SC-17` | LinEra PPRF 穿刺与 D1/D2/D3/D5 `ProjectionOwner::prove_erased` | 已穿刺源对象及衍生闭包不可解密；全部投影输出可验证 `ErasureProofReceipt`，否则 Fail-Closed。 | `NOT RUN` |
| `SC-18` | `single_uow_allowlist.txt` 零新增与 Phase-1 UoW 收敛 | 严禁新增豁免条目；既有 5 处豁免登记为外部 Rust 实现债。 | `NOT RUN` |
