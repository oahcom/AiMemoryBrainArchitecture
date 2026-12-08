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
        - "AID-2027-061；仅为信息性伴生文件，不声明已获规范批准"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "仅为契约提案；尚未证明独立见证已部署或恢复测试已执行。"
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

本文是规范 Forget、Retention、Backup and Physical Erasure Policy 的信息性伴生文件，记录 #1125 / #1872 收敛所提出的防回滚见证与恢复校验要求。本文不替代规范策略，也不建立 Owner 批准、实现或运行时符合性。

## 第 3.6 阶段——D Fence 权威、目标粒度与 Storage 投影

D 是 Forget Fence 状态、generation 以及 cursor/snapshot 语义的唯一逻辑权威。Storage 本地行、索引、tombstone、水位或抑制标记仅是 D 权威状态的可重建派生投影。它们 MUST NOT 成为独立权威，不得在无法查询 D 时允许读取，也不得覆盖更新的 D 决策。

目标模型区分 namespace、规范 Memory、规范 MemoryVersion 及传递派生 lineage。目标标识符 MUST 具有类型和作用域；较宽目标覆盖其受治理后代，而较窄目标 MUST NOT 被静默扩大。

| 目标或条件 | 必需解释 / 协议 | 规范结果 |
|---|---|---|
| Namespace 目标 | 标识精确 namespace 及其受治理 Memory、版本和派生后代 | Fence 适用于该 namespace 中所有受治理对象；namespace 内 Storage 标记不具有权威性 |
| Memory 目标 | 在所属 namespace 中标识一个规范 Memory，包括其所有规范版本和受治理派生物 | 覆盖该 Memory 的所有版本及传递派生物 |
| MemoryVersion 目标 | 在规范 Memory 身份下标识一个规范 MemoryVersion | 覆盖选定版本及其全部派生物；不得隐式选中兄弟版本 |
| 传递 lineage 目标 | 从选定 namespace、Memory 或 Version 沿所有受治理派生边追踪依赖工件、引用、索引、缓存和物化副本 | lineage 不完整、成环、有歧义或不可用时，完成/读取资格必须 FAIL-CLOSED |
| D Fence 状态、generation 或 cursor/snapshot | 读取当前 D 权威状态，并将决策/游标绑定到其 namespace、目标、generation 和 snapshot 位置 | 只有 D 决定逻辑抑制与游标资格；Storage 投影可重建、可丢弃 |
| D snapshot 不可用、过期、损坏、不完整或与请求目标不一致 | 不得从本地 Storage 行、缓存、副本或旧 snapshot 推断当前状态 | DENY 受保护读取和游标推进；从 D 刷新/协调后方可恢复 |
| Restore 或 replay 遇到先前已 Forget 内容 | 隔离恢复数据；加载当前独立 D Forget ledger 和当前授权/撤销状态；在服务、索引、交付或推理前重新应用抑制并协调所有派生目标 | Restore MUST NOT 复活或披露已 Forget 内容；存在不确定性时数据持续隔离 |

Storage 投影只有从 D 的权威、当前且可验证状态重建，才符合可重建要求。重建 MUST 保留 D 目标身份、generation、namespace 和 lineage 覆盖范围。投影丢失或损坏可以降低可用性，但 MUST NOT 削弱抑制；除非 D 证明旧 snapshot 仍为当前状态，否则禁止从旧 snapshot 重建。

### 独立防回滚见证与恢复校验

D 仍是 ForgetOperation 身份、ForgetFence 状态、generation、cursor/snapshot 语义及规范抑制的唯一逻辑权威。本节定义的独立防回滚见证仅用于证明状态新鲜度和检测回滚。它 MUST NOT 签发、解释、推进、替代或覆盖任何 D ForgetOperation 或 ForgetFence，也 MUST NOT 成为第二个逻辑 Fence 权威。

依据 `01-system-architecture/system-boundaries.md` §16.3，Owner A–I 之外不存在第十 Owner（`Storage/Consistency Owner`）。**Owner I** 治理并审计独立防回滚见证控制面及恢复防回滚裁决；物理存储执行角色仅在对应领域 Owner 契约下执行持久化与备份/恢复机制（Owner D 负责逻辑 Fence 与规范记录；Owner I 负责 Witness 保管策略与恢复防回滚策略）。Owner I MUST 通过以下两种明确部署配置档，确保在 D Fence 数据库之外、且在所有能够回滚该数据库的备份、恢复、管理和故障域之外，维护可信、经过认证且单调推进的防回滚见证：

- **`LocalHardwareWitness`（Phase 1 Local-first 离线配置档）：** 将单调 high-water mark 锚定于设备本地硬件信任根（TPM 2.0 NV 单调计数器、Secure Enclave 或具备硬件级防回滚保护的 OS Keychain），严格独立于 SQLite 数据库文件及其备份/快照/恢复域。支持断网时本地 Forget 代次推进与本地恢复校验，避免云端依赖死锁。启用云同步时，Owner I MUST 绑定显式有限正整数 `max_offline_witness_sync_lease_ms`（`> 0`；缺失/零/负/无界值 fail closed），自最近一次已验证 `CloudExternalWitness` 同步检查点起算，并基于绑定于硬件信任根的不可回滚单调时钟/硬件 tick 计数器度量（墙上时钟调整 MUST NOT 延长租约；重启导致单调时间不可验证时租约即失效；签发、续期与吊销均须经 Owner I 认证的 `CloudExternalWitness` 对账）。若 OS Keychain 不具备单调防回滚能力、硬件信任根被重置/不可用，或离线同步租约过期/不可验证且未完成云端对账，则恢复激活、受影响/受保护读取、写入、发布、索引重建与投递 MUST 全部 fail closed（保持 `QUARANTINED`）。
- **`CloudExternalWitness`（在线/多设备配置档）：** 由 Owner I 治理、独立于本地主机及备份/恢复域的外部独立 Witness 服务，用于跨设备校验与全局 Forget 完成确认。硬件 Witness 与云端 Witness MUST NOT 互相冒充。 在跨设备云同步场景下，只要仍有受治理设备持有尚未过期且未对账的离线同步租约（`max_offline_witness_sync_lease_ms`），Owner I MUST NOT 宣告全局 Forget 完成（Global Forget Completion）：全局完成 MUST 等待全部活跃租约持有方完成 Forget Fence 对账确认，或等待其有界租约过期/被吊销（租约到期后本地受影响路径自动 fail closed）。

两种配置档下，该见证均 MUST 将不可递减的 high-water mark 绑定到 D authority/ledger 身份、namespace 或 partition 身份、最高已提交 Fence generation 或 sequence、checkpoint 标识符、Witness Profile 身份，以及对应 D 权威 checkpoint 的密码学摘要。仅存储在 D Fence 数据库、该数据库的 snapshot、同一备份集，或由同一回滚权限控制的恢复域中的值，均 NOT 构成独立见证。

D MUST 生成经过认证的 checkpoint，标识权威 ledger、已提交 generation 或 sequence、checkpoint 标识符及 checkpoint digest。物理存储执行角色在 Owner I 见证策略下 MUST 独立保管该见证，并在激活任何恢复候选数据之前，使用独立取得的当前见证校验该候选数据。拟议的 D/I 联合防复活保留期不变量 `tombstone_retention_ttl > max_backup_retention_ttl` 依据 `14-ai-development/work-items/AID-2026-001/owner-d-i-forget-authority-matrix.md` §4 当前处于**待 D/I 联合验收（Pending Joint D/I Ratification）**状态（未经 D/I 双方明确同意，Owner D 与 Owner I 任一方均不得单方面将 D/I 联合契约发布为规范性内容）；待 Owner D 与 Owner I 联合批准后，恢复激活校验亦须强制执行该不变量。在该拟议联合不变量下，**`max_backup_retention_ttl`** 由 **Owner I** 权威保留策略定义，指租户/分区下所有受治理备份、快照、归档及法定保留类别的显式有限正数最大保留上限（`max(...)`），并须由可验证的备份目录实际保留期限证据背书；凡最大保留期限未知、无上界或缺少可验证目录证据的备份类别，MUST NOT 视为满足该防复活不变量，并 MUST fail closed（保持 `QUARANTINED`，拒绝恢复激活）。见证用于证明新鲜度并检测回滚；它不决定 ForgetOperation 或 ForgetFence 的逻辑含义或有效性。D 仍是唯一逻辑权威。

D 仍是 `ForgetFence` generation/cursor 的唯一签发者和推进者，并保留逻辑权威。Owner I 拥有 Witness 治理、完整性裁决与审计权威；物理存储执行角色仅提供执行与证据，不具有独立治理、完整性裁决或审计权限。上述声明与规范策略组合适用，不取代或修改规范策略。本信息性伴生文件不声明 Owner 批准、实现完成或运行时符合性。规范 Forget/Fence 契约仍将 D 公开 snapshot/read API 和跨 owner 执行顺序列为未决项；本伴生文件既不定义也不假设这些内容。在该契约仍处于未决状态期间，任何无法获得当前且精确目标的 D snapshot 或 cursor 的消费者 MUST FAIL-CLOSED，且 MUST NOT 将 Storage 本地行、缓存、副本或旧 snapshot 视为权威。

恢复后的 Fence 数据库或 snapshot 在被激活、提供受保护读取、授权发布或推进 cursor 之前，恢复流程 MUST 先将其隔离，并验证其经过认证的 checkpoint 是否为独立见证所代表的当前 checkpoint。校验 MUST 确认 ledger 身份和 namespace 匹配、checkpoint digest 有效，并且恢复 generation 不低于见证的 high-water mark。校验还 MUST 确认 checkpoint 当前有效，而不只是内部自洽。D MUST NOT 仅通过声明恢复数据库当前有效，或依赖从同一回滚域恢复的状态，来证明当前性；见证必须独立证明候选数据没有回滚到最新已提交 D 状态之前。

如果见证缺失、陈旧、已回滚、未认证、不可用、不一致，或无法绑定到恢复的 ledger 和 checkpoint，恢复激活及所有受影响的受保护操作 MUST FAIL-CLOSED。恢复后的数据库 MUST 持续隔离。对受影响数据的受保护读取、发布、cursor 推进、索引、交付和推理 MUST 被拒绝，直到当前 D 权威状态已得到独立验证，并且恢复存储已与其完成协调。本地完整性检查、snapshot 时间戳、本地存储的 generation，或从同一回滚域恢复出来的见证副本，均 MUST NOT 替代独立的新鲜度证明。

Forget generation 的 D 提交本身并不表示操作已对外完成。对于从 generation N 到 N+1 的每次转换，D MUST 先持久化提交 Forget 记录及其经过认证的 checkpoint；随后独立见证 MUST 将水位持久化推进至 N+1，并返回与该 D ledger 身份及 checkpoint 绑定的持久化确认。在收到该确认之前，Forget 操作 MUST 保持待确认状态，MUST NOT 对外报告完成；受影响数据的受保护读取以及恢复/重启激活 MUST 保持 FAIL-CLOSED。只有收到独立持久化确认后，操作才可对外标记为完成，并可依据当前 D 状态重新评估受影响的受保护操作。

如果进程在 D 提交成功、但见证推进尚未获得持久化确认之前崩溃，恢复或重启 MUST 将该 generation 视为尚未确认：隔离受影响数据，恢复并协调 D 权威已提交记录/checkpoint 与独立取得的见证，并在差异解决前拒绝受保护读取和恢复激活。如果无法从仍然存续的 D 权威证据中确立 N+1 的 D 提交，恢复 MUST 持续隔离并 fail closed。恢复候选数据 MUST NOT 仅因 restored_generation >= witness_high_water_mark 就被激活；两者相等时，仍可能放行尚未反映到见证中的 N+1 D 提交之前的 generation N。恢复路径 MUST 将候选数据与最新可恢复的 D 权威提交/checkpoint 对账，并在释放前取得相应的独立见证确认。 恢复流程 MUST NOT 将恢复候选数据本身，或与候选数据来自同一回滚域的 D ledger/checkpoint，视为不存在后续 D 提交的独立证明。恢复流程 MUST 取得能够在候选数据回滚域之外存续的当前 D 权威提交/checkpoint 证据；如果该证据不可用，或无法确立 N+1 是否已提交，候选数据 MUST 持续隔离。

可复现的故障注入验收测试 MUST 将以下两个场景作为彼此独立的测试用例执行，MUST NOT 将其合并为同一条状态序列：

**场景 A — 见证已持久推进后恢复旧快照：** 保留已知有效的 generation N Fence snapshot；D 提交 generation N+1 的 Forget 记录及其经过认证的 checkpoint，随后独立见证持久推进至 N+1 并确认该 checkpoint。之后，在隔离恢复环境中尝试恢复较旧但内部自洽的 generation N snapshot。恢复校验 MUST 拒绝该 snapshot 的激活，并保持受影响数据隔离；任何受保护读取、发布、cursor 推进、索引、交付、推理或对已 Forget 目标的披露均不得成功。

**场景 B — D 已提交但见证尚未推进/确认时崩溃：** 保留已知有效的 generation N Fence snapshot；D 提交 generation N+1 的 Forget 记录及其经过认证的 checkpoint后，在独立见证推进或返回持久化确认之前注入崩溃。随后，在隔离恢复环境中尝试恢复 generation N snapshot。恢复流程 MUST 将该候选数据保持隔离，直到取得候选数据回滚域之外仍然存续的权威 D 提交/checkpoint 证据，并完成与独立见证的协调和所需确认；如果该证据不可用或无法确定 N+1 是否已提交，候选数据 MUST 持续隔离，且 MUST NOT 激活。任何受保护读取、发布、cursor 推进、索引、交付、推理或对已 Forget 目标的披露均不得成功。

每个场景均 MUST 记录 snapshot 和 fixture 标识符及 digest、D ledger 身份、见证身份及 high-water mark、预期与实际校验结果、进程退出状态、隔离状态和相关日志。负向测试 MUST 覆盖见证缺失或不可用、见证陈旧或已回滚、checkpoint 未认证或被重放、ledger 或 namespace 身份不匹配，以及 checkpoint digest 不匹配。

本伴生文件规定必需契约和验收测试。它并未声称独立见证已经实现或部署、恢复校验器目前已经执行该契约，或故障注入测试已经实现或通过。
## 实现差距映射（`restore_gate.rs` 与 `forget_fence.rs`）

以下映射以 `release/2026-12-08` 源码基线
（`b8a19a0b06ae1704bb2fb061dcde3bf07daa7159`）为依据。行号用于定位已核验实现，
不表示缺失的运行时控制已经存在。

| 实现边界 | 已核验实现 | 差距 / 必须采用的解释 |
|---|---|---|
| **本地文件 HMAC Anchor 校验 ≠ 独立故障域 Witness 新鲜性证明** | `crates/memory-storage-sqlite/src/restore_gate.rs`：`AnchorAuthKey`（L70–78）；`AuthenticatedAnchorEnvelope` 与长度前缀 HMAC payload（L105–155）；constant-time MAC 比较（L331–340）；Anchor binding 与候选水位校验（L318–489）。 | `restore_gate.rs` 仅使用调用方传入的 `AnchorAuthKey` 对文件型 Anchor 执行 HMAC 完整性校验。代码本身既不强制也不证明 Anchor 文件与密钥由独立故障域保管。因此，HMAC Anchor 校验通过不等价于独立故障域 Witness（`LocalHardwareWitness` / `CloudExternalWitness`）新鲜性证明，也 MUST NOT 替代该契约。 |
| **Live Authority 本地比对 ≠ 外部单调控制平面** | `validate_live_authority_for_restore()` 将候选 D generation、I permission epoch、D commit cursor 与本地 canonical watermarks 比较，并检查 Anchor ID/binding；检测到回退或失配时返回 `StaleVersion` 或 `IdempotencyConflict`（`restore_gate.rs` L623–673）。 | 如果整机/整盘快照同时回滚候选数据与本地 Live Authority，该比对没有独立的当前 high-water mark 来检测全局回滚。它只是本地恢复门禁，不是外部单调控制平面，也不是 Witness 新鲜性证明。 |
| **逻辑 Forget 与应用层 purge ≠ 存储介质物理擦除** | D Fence 提供逻辑抑制。`physically_purge_backup_file()` 预检主文件及 `-wal`、`-shm`、`-journal`，拒绝 symlink/非普通文件，以零字节覆写，调用 `sync_all()`，unlink 文件并返回 `BackupPurgeReceipt`（`restore_gate.rs` L862–943）。 | Receipt 仅记录应用层覆写/unlink 结果，不能证明 remapped media blocks、存储控制器副本、快照或其他底层副本已擦除。逻辑 Forget 与该应用层操作均不构成介质级擦除保证。 |
| **尚未实装 `tombstone_retention_ttl` 强校验** | 拟议的 D/I 联合保留期不变量 `tombstone_retention_ttl > max_backup_retention_ttl` 当前处于**待 D/I 联合验收（Pending Joint D/I Ratification）**状态（依据 `14-ai-development/work-items/AID-2026-001/owner-d-i-forget-authority-matrix.md` §4，Owner D 与 Owner I 任一方均不得单方面将其发布为已接受的规范性联合契约要求）。已检查的 `restore_gate.rs` 不包含运行时 `tombstone_retention_ttl` 强校验，也没有有限正数备份保留上限检查。 | 这仍属于**待 D/I 联合验收（Pending Joint D/I Ratification）**的拟议规范层要求，尚未成为已批准的规范性联合契约或已交付运行时控制。待 Owner D 与 Owner I 联合批准后，运行时实现必须拒绝未知、无界、非正数或缺少证据的备份保留上限，并在恢复激活前强制校验严格不等式；本文不声称已完成联合批准或实现已经存在。 |
| **已禁用的旧 Event Store Fence 基线与激活清理边界** | `crates/memory-event-store-sqlite/src/forget_fence.rs`：`open()` 保留历史 schema（L55–82），`open_existing()` 保持可读（L84–117）；`record_forget()` 禁止本地签发（L126–136）；旧 `restore_backup()` 禁用并要求使用 `AuthoritativeForgetFence::restore_backup_with_gate`（L138–151）。`restore_gate.rs` 的早期 staging 清理为 best-effort（例如 L724–737、L763–816），最终清理则保存结果并传播错误（L848–854）。 | 历史可读性是兼容性，不代表本地拥有 D 权威。禁用方法用于防止本地序列或旧恢复路径伪造权威。清理行为并不统一：部分失败分支忽略清理错误，最终清理错误则会返回。不得声称所有失败路径均已完成清理。 |

这些控制是有意分层的：D 仍是逻辑 Fence 权威；Owner I 治理独立 Witness
证据与恢复防回滚裁决。本地 Anchor、本地水位比对和应用层 purge 增加纵深防御，
但既不会创建另一套权威，也不会形成独立故障域。

## 可重复测试的恢复验收矩阵（失败态禁止进入 Active）

本矩阵细化上文既有 Scenario A 与 Scenario B。每类失败态均须作为独立、可重复的
故障注入测试，具有独立 setup 与证据；不得将两个场景合并为一条状态序列，也不得
定义第三套 Witness 权威。下表每一项已确立的 Witness 失败行均禁止状态转入 `Active`；`TTL 越界` 行依据 `14-ai-development/work-items/AID-2026-001/owner-d-i-forget-authority-matrix.md` §4 当前处于**待 D/I 联合验收（Pending Joint D/I Ratification）**状态，待 Owner D 与 Owner I 联合批准后成为可强制执行的 `Active` 禁令。

| 独立失败场景 | 触发条件 | 必须满足的 fail-closed 结果 |
|---|---|---|
| **Witness ACK 丢失** | Witness 持久 ACK 缺失、超时、不可达或验签/校验失败。 | MUST NOT 进入 `Active`；必须保持 `QUARANTINED` 或拒绝激活，并保留 ACK 缺失/无效证据。 |
| **提交后崩溃（Scenario B）** | D 已提交 generation N+1，但进程崩溃时 Witness 尚未持久确认 N+1。 | MUST NOT 进入 `Active`；隔离候选数据，并要求来自候选回滚域之外、仍然存续的独立 D ledger commit/checkpoint 对账证据后方可裁决。 |
| **旧备份恢复（Scenario A）** | Witness 或 D 权威已持久推进至 N+1，随后恢复 generation N；包括整机回滚导致本地 Live Authority 陈旧的情形。 | MUST NOT 进入 `Active`；以 `StaleVersion` / 回滚隔离拒绝激活，并要求当前独立权威证据。 |
| **TTL 越界**（**待 D/I 联合验收（Pending Joint D/I Ratification）**） | `tombstone_retention_ttl <= max_backup_retention_ttl`，或备份 TTL 未知、无界、非正数或缺少备份目录证据。 | 在拟议的 D/I 联合不变量（**待 D/I 联合验收（Pending Joint D/I Ratification）**）下，MUST NOT 进入 `Active`；必须保持 `QUARANTINED` 或拒绝激活，直至有限、正数且有证据的边界满足严格不等式。 |

每个用例均 MUST 独立记录 fixture/snapshot ID 与 digest、D ledger 身份、
Witness 身份与 high-water mark、适用时的 TTL 参数及备份目录证据、校验裁决及原因、
进程退出/错误状态和隔离状态。证据 MUST 区分实际收到的 ACK 与仅尝试发送的 ACK，
并区分独立 D 证据与从候选数据自身回滚域中恢复的数据。

在外部 Witness 校验和 TTL 强制执行实现并通过测试之前，上述四项均属于拟议契约级
验收标准（其中 D/I 联合不变量 `tombstone_retention_ttl > max_backup_retention_ttl` 依据
`14-ai-development/work-items/AID-2026-001/owner-d-i-forget-authority-matrix.md` §4 仍处于
**待 D/I 联合验收（Pending Joint D/I Ratification）**状态）；它们不表示相关运行时控制或故障注入测试已经交付或通过。

- **Witness ACK 丢失 fixture：** 在持久确认前注入 ACK 丢失，并分别注入超时、
  不可达和签名无效；不得将成功发送尝试推定为已经收到持久 ACK。
- **提交后崩溃 fixture：** 持久化 D 的 N+1 提交，在 Witness 持久化前崩溃；
  随后分别查询独立 D 证据与 Witness 状态，不得从同一恢复快照重建两侧证据。
- **旧备份恢复 fixture：** 保留 N snapshot，并在尝试恢复前独立记录 N+1；
  同时覆盖整台本地主机镜像被回滚的测试用例。
- **TTL fixture：** 测试相等、小于、缺失、无界、零值及负数备份保留参数，
  并测试缺少备份目录证据的情况；所有无效输入均必须拒绝激活。
- **证据完整性：** 保留不可变测试输入和输出，使重新执行能够复现相同 fixture、
  校验裁决和失败分类。
- **Active 状态 oracle：** 任何失败项尚未解决时，断言受保护读取、发布、索引、
  交付、推理或披露均不得发生。
- **权威分离：** D ledger 证明 D 提交；独立 Witness 证明其自身持久 high-water mark；
  两侧证据均不得从候选备份或共享回滚域中合成。
- **Purge 解释：** 将 `BackupPurgeReceipt` 仅记录为应用层操作证据；
  不得将其转换为存储介质已完成安全擦除的声明。

- **复现性：** 重跑测试 MUST 使用已记录的源码 revision 和不可变 fixture digest。
  每次执行 MUST 保留独立结果，且 MUST NOT 覆盖前一次失败记录。
- **隔离验证：** 在裁决完成前，候选数据 MUST 保持不可服务状态；
  MUST NOT 因进程重启、重试或本地水位相等而自动解除隔离。
- **裁决边界：** 只有经验证的 D 权威证据与独立 Witness 证据完成对账，
  且适用 TTL 边界（依据 `14-ai-development/work-items/AID-2026-001/owner-d-i-forget-authority-matrix.md` §4 当前处于**待 D/I 联合验收（Pending Joint D/I Ratification）**状态）已获 D/I 联合批准并通过强校验后，才允许进入后续 Active 裁决。
