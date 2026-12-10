---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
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
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3143"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "PR #3244 原子拆包 1/2（Issue #3143）离线防回滚、加密擦除与存储持久性契约中文镜像。"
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "10-storage-consistency/offline-anti-rollback-erasure-and-durability-contract.md"
    en: "docs/en/10-storage-consistency/offline-anti-rollback-erasure-and-durability-contract.md"
    zh-CN: null
---
# 离线防回滚、加密擦除与存储持久性契约

- 源规范：[规范性原文](../../../10-storage-consistency/offline-anti-rollback-erasure-and-durability-contract.md)
- 源版本：52729c3e87e57dfb0d2f963cb21b406f2c0f76af
- 英文镜像：[Offline Anti-Rollback, Cryptographic Erasure, and Storage Durability Contract](../../en/10-storage-consistency/offline-anti-rollback-erasure-and-durability-contract.md)

**权威与范围：** 本纯架构配套规范位于 `10-storage-consistency/`，对应 Issue #3143（上级伞单 #1867、#1872；关联 #3064、#3094、#3096、#3102、#3114、#3128；源自 PR #3244 原子拆包 1/2）。作为 `09-security-governance/forget-anti-rollback-recovery-addendum.md`、`10-storage-consistency/storage-physical-consistency-contract.md` 与 `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md` 的配套规范（不修改前述文件），仅定义规范性契约与可证伪验收标准；具体存储引擎实现归属外部实现仓。

## 1. 权威边界与诚实安全模型

1. **无第十个 Owner：** 依据 `01-system-architecture/system-boundaries.md` §16.3，**Owner D** 仍是 `ForgetOperation`、`ForgetFence` 与单调 `d_fence_generation` 的唯一逻辑权威；**Owner I** 治理防回滚 Witness 控制面、保留策略与恢复裁决；存储执行角色仅执行持久化、加密擦除与证据输出，MUST NOT 签发或推进 D 逻辑代际。
2. **诚实物理孤岛安全边界：** 在完全永久断网且遭受同时回滚整机磁盘、OS Keychain/TPM 状态与内存物理快照的孤岛攻击模型下，不存在纯软件防回滚解。本架构显式将该威胁上限界定为：下次联网与 `CloudExternalWitness` 对账时必检，或在 Phase 2+ 引入多设备本地局域网/蓝牙互证。

## 2. Phase 1 离线 Scenario B 死锁破局与双层防回滚模型

为消除 Phase 1 Local-First 单机节点（主权威存储单元 + 本地硬件信任根）在本地 D 提交（`N+1`）与外部 Witness ACK 之间崩溃所致的永久 `QUARANTINE_FAIL_STOP` 死锁（对应 `forget-anti-rollback-recovery-addendum.md` Scenario B），系统采用 **Dual-HWM 解耦**、**Ariadne 幂等纪元 CAS 前滚**、**跨平台持久化原子发布屏障** 与对齐平台硬件约束的 **双层防回滚模型**：

**离线终态、LocalHardwareWitness 激活与准入围栏关系：** `QUARANTINE_FAIL_STOP` 是 `09-security-governance/forget-anti-rollback-recovery-addendum.md` 中规范 `QUARANTINED` 状态的精确存储层实现；两个名称 1:1 等价，表示同一个 Fail-Stop 隔离状态，而 `RestoreFenced` 是该状态必须同时断言的存储准入围栏，并非另一状态。仅凭本地 `witnessed_hwm` 或本地恢复的 OS Keychain 状态，MUST NEVER 授权激活。根据规范 `LocalHardwareWitness`（Phase 1 Local-first 离线）配置，只有在以下三项条件全部经过独立验证时，本地恢复验证 MAY 授权离线激活：(a) 设备本地单调硬件信任根完整，且位于主存储/备份/恢复域之外；(b) 由 Owner I 治理的离线同步租约有效、有限、为正值且未过期，并使用绑定的不可回滚单调时钟判断到期；(c) 独立取得并验证经过认证的 D 权威检查点/证据，标识权威账本、代际或序号、检查点标识符及摘要，并与待恢复候选及硬件 Witness 绑定关系核验。此许可绝不允许以本地 HWM 或恢复的 Keychain 值替代独立 D 权威证据。任何未经验证、存在回滚歧义或未能满足 (a)–(c) 的恢复，MUST 保持在 `QUARANTINE_FAIL_STOP`（规范 `QUARANTINED`）并断言 `RestoreFenced`，直至在线 Witness 对账以及明确经 Owner D / Owner I 权威指导的恢复成功。以下触发条件 MUST 进入 `QUARANTINE_FAIL_STOP` 并同时断言 `RestoreFenced`：(d) 回滚或分叉（`server_size < N_wit,last` 或 `server_size > N_local`）；(e) 证明无效、身份/日志 origin/连续性不匹配、纪元 CAS 摘要失配或 Witness `422 Unprocessable Entity`；(f) Witness 检查点或确认缺失、过期、回滚、未认证、不可用、不一致或无法绑定；(g) 有界协调重试预算耗尽（`WITNESS_RECONCILIATION_RETRY_EXHAUSTED`）；或 (h) 备份保留上限未知、无界、非正值或缺乏证明。`QUARANTINE_FAIL_STOP` 与 `RestoreFenced` 生效期间，恢复激活、受保护读写、发布、索引重建、投递、同步及导出 MUST 全部被阻断；禁止自动解除围栏。

1. **双层硬件能力对齐模型：** 由于主流桌面/移动平台并未统一暴露通用第三方单调 NV 计数器 API（且 NV 闪存具有写擦寿命上限），防回滚拆分为两个显式层次：
   - **第一层（设备本地纪元与棘轮）：** 绑定硬件的 OS Keychain / 平台封装密钥在每次纪元推进时单向前进棘轮（$K_{\text{seal}, e+1} = \mathrm{KDF}(K_{\text{seal}, e}, \text{epoch}\|\text{digest})$），封装本地纪元检查点与只追加本地 Merkle 哈希链。
   - **第二层（在线云端状态根锚定）：** 由 Owner I 治理的外部 C2SP `tlog-witness` v1.1.0 法定人数（`tlog-policy` $k$-of-$n$ 联合签名）。
2. **Dual-HWM 解耦与严格全局完成规则：** 将 `local_hwm`（$N_{\text{local}}$，本地不可逆穿刺与 Merkle 日志长度）与 `witnessed_hwm`（$N_{\text{wit}}$，外部联合签名检查点长度）解耦。离线运行允许 $N_{\text{local}} \ge N_{\text{wit}}$，本地 Forget MUST NOT 阻塞于网络 I/O。**全局 Forget 完成** MUST 由 Owner D 与所有相关执行 Owner 依据各方认可的完成证据契约共同判定，Owner D 与 Owner I 均不得单方面宣告。Owner D 提供权威 `ForgetOperation` / `ForgetFence` 状态与 D 域完成证据；Owner I 保留全局授权、保留/法务留置、外部副本策略、目标清单及完成评估协调权威；各相关执行 Owner MUST 提供认可的擦除证据。绑定 D 账本身份与检查点的 Witness 确认（$N_{\text{wit}} \ge N_{\text{local}}$）是必要防回滚证据，但不赋予单方面宣告完成的权威。完成判定还 MUST 遵守 Owner I 当前的 `PermissionEpoch`、授权与撤销权威。
   - **全设备离线租约持有者门禁：** 只要任意受治理设备仍持有未过期且未对账的离线同步租约（`max_offline_witness_sync_lease_ms`），Owner I MUST NOT 宣告全局 Forget 完成。在各受影响设备上，租约过期或被撤销 MUST 本地转入 `QUARANTINE_FAIL_STOP` 并同时断言 `RestoreFenced`，阻断全部正常读写、同步、恢复与导出，直至明确经权威指导恢复。租约过期或撤销 MUST NOT 满足或自动推进全局 Forget 完成。
3. **跨平台持久化原子发布屏障：** `DurableIntentRecord`（本契约）与迁移协调记录（Schema 迁移契约）在任何依赖性不可逆变更前均 MUST 执行四步持久性屏障：(a) 写入暂存记录并将数据与元数据刷新至非易失介质；(b) 执行原子可见性切换替换目标记录；(c) 将外层命名空间/目录元数据刷新至非易失介质；(d) 若任意持久性步骤失败或无法保证，必须 Fail-Closed 中止，MUST NOT 继续执行不可逆状态变更。
4. **Ariadne 幂等纪元 CAS 前滚（`DurableIntentRecord`）：** 在变更主权威存储或推进 $K_{\text{seal}}$ 棘轮前，协调器 MUST 通过持久化原子发布屏障在主存储事务日志之外持久化 `Intent(intent_id, epoch+1, target_tags, new_log_leaf, new_pprf_digest)`（稳定 `intent_id = (d_ledger_id, epoch+1, intent_digest)`）。崩溃恢复时，存在未终结的 `DurableIntentRecord` 仅允许**前滚**（回滚为 MUST NOT），受原子纪元 CAS 棘轮规则约束：
   - 若 `current_sealed_epoch == e`：执行棘轮 $K_{\text{seal}, e} \to K_{\text{seal}, e+1}$ 并原子封装 `(e+1, intent_digest)`。
   - 若 `current_sealed_epoch == e+1` 且已存 `intent_digest == intent.digest`：视为密钥棘轮已生效（MUST NOT 重复棘轮），按 `intent_id` 幂等继续完成主存储提交与 `local_hwm` 更新。
   - 若 `current_sealed_epoch > e+1` 或 `intent_digest` 失配：立即进入 `QUARANTINE_FAIL_STOP`。
5. **C2SP `tlog-witness` v1.1.0 在线对账：** 恢复联网后节点提交 `POST /add-checkpoint`：
   - **`200 OK`：** 验签并校验 D 账本/检查点绑定后，推进 `witnessed_hwm = N_local`。
   - **`409 Conflict` 且 $N_{\text{wit,last}} \le \text{server\_size} \le N_{\text{local}}$：** 拉取 Witness 最新签名检查点 $C_{\text{wit}}(\text{server\_size})$，校验签名、日志 origin/身份以及从 $C_{\text{wit}}(N_{\text{wit,last}})$ 至 $C_{\text{wit}}(\text{server\_size})$、再至 $N_{\text{local}}$ 的 Merkle 一致性证明后再提交追赶。任何失配均进入 `QUARANTINE_FAIL_STOP`。
   - **`server_size < N_wit,last`、`server_size > N_local`、`422 Unprocessable Entity` 或无效证明/身份：** 立即进入 `QUARANTINE_FAIL_STOP` 并拒绝全部受保护读写、发布、索引重建与恢复激活。
   - **有界对账重试与终态失败：** Witness 对账 MUST 使用有限预算：总尝试次数最多 5 次（含首次），指数退避单次延迟上限 1 秒，单次对账操作绝对总截止时间 10 秒。预算耗尽后转入 `QUARANTINE_FAIL_STOP`，同时断言并保持 `RestoreFenced`，阻断全部正常读写、同步、恢复与导出，并输出 `WITNESS_RECONCILIATION_RETRY_EXHAUSTED`。仅明确经 Owner D / Owner I 权威指导的验证恢复方可解除状态；禁止自动循环重试、静默降级与自动解除围栏。

## 3. NIST SP 800-88 Rev.2 加密擦除、LinEra 谱系擦除与 Rebound 恢复

1. **NIST SP 800-88 Rev.2（2025-09）加密擦除边界：** 全部持久化记忆载荷 MUST 通过 DEK 信封加密保护。物理擦除结合全副本 DEK 销毁、存储引擎删除安全清零策略以及派生全文/向量索引投影重建。应用层覆写/删除（`BackupPurgeReceipt`）仅记为逻辑/应用层证据，MUST NOT 宣称为物理介质销毁。
2. **LinEra 完备谱系可穿刺 PRF 与扇入上限：** 根密钥状态 $S$ 为由 $K_{\text{seal}, e}$ 封装的 GGM 树可穿刺 PRF（PPRF）。每个派生对象 $d$ 按 $k_d = \mathrm{HKDF}(k_{p_1} \| \dots \| k_{p_m} \| F(S, t_d); \texttt{"lf/lineage"} \| t_d)$ 派生密钥，并满足五项强制不变量：(a) 任何可影响 $d$ 的可见输入 MUST 记入其父集合；(b) 父标签在 HKDF 前 MUST 确定性排序并去重；(c) AEAD 附加认证数据（AD）MUST 同时绑定 $t_d$ 与完整排序父标签集合；(d) **4 轮滑动窗口扇入上限** MUST 约束实际暴露给写入器的可见输入（绝非仅截断记录列表）；(e) 谱系缺失、篡改或不可验证的对象 MUST Fail-Closed。遗忘 $t_s$ 执行 $\mathsf{Puncture}(S, t_s)$ 并推进 $K_{\text{seal}}$ 棘轮，使整个派生闭包在数学上不可解密。
3. **Rebound 单调合并恢复门禁：** 常规备份 MUST NOT 包含 $S_e$ 或 $K_{\text{seal}, e}$。恢复旧备份 $B$ MUST NEVER 回滚 $S_{\text{cur}}$；门禁通过 $S_{\text{cur}}$ 过滤解密 $B$ 以剔除已穿刺闭包。激活前门禁还 MUST：(a) 取得存活于 $B$ 回滚域之外的独立 D 权威提交/检查点证据；(b) 校验账本身份、命名空间与检查点摘要；(c) 校验有限、为正且有目录证据支撑的保留上限并将 D 提交绑定至经核验的 Witness 证据；(d) 追加 `AUTHORIZED_RESTORE`。在 `LocalHardwareWitness` 下，仅当三项本地条件（完整硬件信任根、有效未过期离线租约、经认证的 D 权威检查点证据）全部核验且零活跃 Witness ACK 丢失时，离线激活 MAY 在无在线 `CloudExternalWitness` ACK 下放行；若活跃配置所要求的 Witness 未持久化确认 `d_fence_generation = N+1` 或出现 ACK 丢失，候选恢复 MUST 保持在 `QUARANTINE_FAIL_STOP` 并断言 `RestoreFenced`。仅凭本地 `witnessed_hwm` 或恢复的 Keychain 状态 MUST NEVER 授权激活。
4. **保留期不变量与 `ProjectionOwner::prove_erased` 回执：** 恢复激活前门禁 MUST 校验有限、为正且有目录证据支撑的 `max_backup_retention_ttl`（未知/无界/非正值一律 Fail-Closed），并在 Owner D/I 联合批准后强制 `tombstone_retention_ttl > max_backup_retention_ttl`。每个存储投影（D1、D2 全文、D3 向量、D5 载体）MUST 实现 `ProjectionOwner::prove_erased(target_scope_digest, d_fence_generation) -> ErasureProofReceipt`，返回 `(projection_id, d_fence_generation, verified_watermark, erased_or_punctured_digest, verified_at)`；缺失或过期回执一律 Fail-Closed。

## 4. 存储协议闭环与 `StorageDurabilityProfile-V1` 状态机

### 4.1 已闭环协议分歧

| 协议分歧 | 规范性架构决议 |
|---|---|
| `Storage Durable Commit Receipt` 14 字段与 4 字段缺口 | 拟议 `Storage Durable Commit Receipt`（区别于 `storage-physical-consistency-contract.md` §4.2 中 Owner D 规范逻辑 `CommitReceipt` 的存储层回执；待 Owner D/I 联合批准）规定 14 个必需非空字段：`(1) receipt_id`、`(2) operation_id`、`(3) tenant_id`、`(4) partition_id`、`(5) epoch`、`(6) commit_watermark`、`(7) sub_seq`、`(8) d_fence_generation`、`(9) request_digest`、`(10) payload_digest`、`(11) state_root_digest`、`(12) committed_at_ms`、`(13) issuer_id`、`(14) authority_signature`。4 字段最小结构严格限于内部非权威投影，MUST NOT 跨越外部或恢复边界。 |
| `CommitSequence` 5 元组偏序与标量 `u64` | 拟议跨分区排序（待 Owner D/I 联合批准）采用 5 元组 `(tenant_id, partition_id, epoch, commit_watermark, sub_seq)`；标量 `u64` 仅在单一 `(tenant_id, partition_id, epoch)` 作用域内有效，MUST NOT 跨分区或跨纪元比较。 |
| 跨进程 HWM 载体竞争与锁序 | 禁止裸读-改-写文件 CAS。Phase 1 优先采用统一单存储写事务（无额外外部锁）；若使用外部意图记录互斥锁，MUST 严格在主存储写事务边界之前获取（绝不可逆序），出错/退出时释放，并在对外服务前通过纪元 CAS 前滚恢复。 |
| 单 UoW 豁免收敛 | 新增单 UoW 豁免 MUST NOT 被允许，全部 Phase 1 D1/D2/D4 写入 MUST 收敛至统一单 UoW 提交边界。 |

### 4.2 `StorageDurabilityProfile-V1` 短事务意图/租约状态机

| 当前状态 | 事件 / 触发条件 | 下一状态 | 强制持久性与 Fail-Closed 动作 |
|---|---|---|---|
| `IDLE` | 开始 Forget / 纪元推进 | `INTENT_WRITTEN` | 在任何存储或密钥变更前，通过持久化原子发布屏障写入 `DurableIntentRecord`（`intent_id`、`epoch+1`、摘要）。 |
| `INTENT_WRITTEN` | 纪元 CAS 棘轮 + 原子 D1/D2/D4 提交 | `COMMITTED_LOCAL` | 执行 $K_{\text{seal}}$ 幂等纪元 CAS 棘轮、施加 PPRF 穿刺、以完全持久性提交主存储、按 `intent_id` 推进 `local_hwm`、清理 `DurableIntentRecord`。 |
| `INTENT_WRITTEN` | 进程崩溃 / 掉电 | `ROLL_FORWARD_RECOVERY` | 重启时 MUST 按纪元 CAS 幂等前滚 `DurableIntentRecord`（`e+1` 摘要匹配时不重复棘轮）至 `COMMITTED_LOCAL`；回滚为 MUST NOT。 |
| `COMMITTED_LOCAL` | 在线 `POST /add-checkpoint` 返回 `200 OK` | `WITNESSED` | 校验联合签名与 D 账本/检查点绑定；推进 `witnessed_hwm = N_local`。 |
| `COMMITTED_LOCAL` | `409 Conflict` 且 `N_wit,last <= server_size <= N_local` | `COMMITTED_LOCAL` | 拉取 Witness 最新签名检查点，校验签名/origin 以及 `N_wit,last` 至 `server_size` 与 `server_size` 至 `N_local` 的一致性证明后重试追赶；失配则 Fail-Closed 转入 `QUARANTINE_FAIL_STOP`。 |
| `COMMITTED_LOCAL` / `WITNESSED` | 硬件根缺失/重置；离线租约过期/撤销/不可验证；回滚/分叉；无效证明或 Witness `422`；Witness 检查点或确认缺失/过期/未绑定；重试耗尽（`WITNESS_RECONCILIATION_RETRY_EXHAUSTED`）；或保留上限无效。 | `QUARANTINE_FAIL_STOP` = 规范 `QUARANTINED`（断言 `RestoreFenced`） | 立即 Fail-Closed；阻断恢复激活、受保护读写、发布、索引重建、投递、同步与导出，直至明确经 Owner D / Owner I 权威指导恢复；禁止自动解除围栏；永不满足全局 Forget 完成。 |

### 4.3 可证伪验收标准（`SC-OAR-01`–`SC-OAR-08` 闭环矩阵）

| 检查点 | 故障 / 验证场景 | 可证伪通过标准 | 状态 |
|---|---|---|---|
| `SC-OAR-01` | 双域提交与 14 字段 `CommitReceipt` 边界 | 每次对外存储提交均输出全部 14 个拟议回执字段；恢复/BMCP 边界拒绝 4 字段投影。 | `NOT RUN` |
| `SC-OAR-02` | 跨分区 `CommitSequence` 比较 | 5 元组偏序对跨分区/跨纪元标量 `u64` 比较执行 Fail-Closed 拒绝。 | `NOT RUN` |
| `SC-OAR-03` | 多进程争用下的并发 HWM 推进与锁序 | 严格外锁先于提交边界（或单存储 UoW）实现零更新丢失、零撕裂记录、零 AB-BA 死锁。 | `NOT RUN` |
| `SC-OAR-04` | 写入 `DurableIntentRecord` 后或 $K_{\text{seal}}$ 棘轮后提交前崩溃（离线 Scenario B） | 重启经纪元 CAS 幂等前滚且不重复棘轮，实现零永久死锁、零数据复活。 | `NOT RUN` |
| `SC-OAR-05` | 联网对账：`409` 追赶 vs. Witness 回滚（`server_size < N_wit,last`）vs. `422` 分叉 | 仅 `N_wit,last <= server_size <= N_local` 且证明有效时收敛；Witness 回滚、`server_size > N_local` 或 `422` 一律进入 `QUARANTINE_FAIL_STOP`。 | `NOT RUN` |
| `SC-OAR-06` | 旧备份 $B$ 的 Rebound 恢复 + 独立 D/Witness 与保留 TTL 门禁 | 经 $S_{\text{cur}}$ 过滤的备份 $B$ 剔除已穿刺闭包；缺少独立 D/Witness 证明或 TTL 无效/无界时候选保持 `QUARANTINE_FAIL_STOP`。 | `NOT RUN` |
| `SC-OAR-07` | LinEra 完备谱系 PPRF 穿刺 + D1/D2/D3/D5 `ProjectionOwner::prove_erased` | 被穿刺源及全部派生闭包不可解密；缺失谱系 Fail-Closed；各投影输出可验 `ErasureProofReceipt`。 | `NOT RUN` |
| `SC-OAR-08` | 单 UoW 豁免零增长与 Phase-1 UoW 收敛 | 零新增单 UoW 豁免；全部 Phase-1 D1/D2/D4 变更收敛至统一单 UoW 边界。 | `NOT RUN` |
