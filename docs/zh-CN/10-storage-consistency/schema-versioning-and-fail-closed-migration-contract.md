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
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3225"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Issue #3225（PR #3587）中文镜像；已锁定 Root blob 184e2b1abe9e7ad85dc65013af8843f3ac60fa12。"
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
    source: "10-storage-consistency/schema-versioning-and-fail-closed-migration-contract.md"
    en: "docs/en/10-storage-consistency/schema-versioning-and-fail-closed-migration-contract.md"
    zh-CN: null
---
# 存储 Schema 显式版本演进与防自愈 Fail-Closed 迁移契约
- 源规范：[规范性原文](../../../10-storage-consistency/schema-versioning-and-fail-closed-migration-contract.md)
- 源版本：c4b13aeece463cf62b62a12686d06cc57558c5a5
- 英文镜像：[Storage Schema Versioning and Fail-Closed Migration Contract](../../en/10-storage-consistency/schema-versioning-and-fail-closed-migration-contract.md)
**权威与范围：** 本纯架构规范性契约位于 `10-storage-consistency/`，对应 Issue #3225（替代已关闭旧单 #3133；源自 PR #3244 原子拆包 2/2），锚定 `origin/release/2026-12-10`。与 A1（#3220）密码学签名边界保持正交：Schema Manifest SHA-256 指纹仅校验结构完整性，MUST NOT 替代密码学签名。具体存储引擎实现归属外部实现仓。
## 1. 规范 Schema Manifest、指纹与九逻辑入口拓扑矩阵
1. **规范化 JSON Schema 清单与 SHA-256 指纹：** 针对每个逻辑存储单元，Schema 清单枚举全部显式结构对象（`entity`、`index`、`trigger`、`view`），排除引擎内部自管元数据，将模式定义中未加引号的连续 ASCII 空白归一化为单个空格并去除首尾空白（保留引号内标识符与字面量），结合按 `(ordinal, name)` 排序的列/属性元数据，按 `(object_type, name)` 字典序序列化为 RFC 8785（JCS）键排序规范化 JSON，并计算 64 位小写十六进制 SHA-256 摘要（`sha256_canonical_schema_manifest`）。各目标 `schema_version` 冻结规范化模式形态；结构指纹仅用于校验结构完整性，MUST NOT 替代 A1 密码学签名。
2. **`restore_anchor_binding` 唯一归属：** `restore_anchor_binding` 唯一归属于主 `MemoryStorage` 逻辑单元（`primary-store`），非独立第 10 逻辑存储单元（恢复 Staging 副本仅临时存在）。
3. **九逻辑入口 × Phase 1 合库布局矩阵（`target_version = 1`）：** 锚定 `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md` 与 V3 OD-01，Phase 1 将逻辑入口 #1–#8 合置至 `primary-store`（D1+D2+D4），#9 独立部署于 `vector-shard`（D3）：
| # | 逻辑存储入口 | 必需逻辑实体清单 | Phase 1 逻辑单元 | Schema Manifest ID | 声明 `schema_version` |
|---|---|---|---|---|---|
| 1 | `PrimaryMemoryStorage` | `memories`, `versions`, `version_content_trust`, `publication_preparations`, `idempotency`, `commit_log`, `canonical_forget_fences`, `canonical_authority_watermarks`, `canonical_commit_authority`, `authoritative_canonical_fences`, `fulltext_documents`, `memories_fulltext`, `fulltext_index_watermarks`, `fulltext_partition_authority`, `forget_cleanup_tasks`, `memory_transport_identities`, `memory_authorization_epochs`, `memory_authorization_grants`, `memory_forget_nonces`, `restore_anchor_binding` | `primary-store`（D1+D2+D4） | `manifest.primary.v1` | 共享 `schema_version = 1` |
| 2 | `EventStore` | `accepted_events`, `event_payloads`, `compile_outbox` | `primary-store`（D4；Phase 2+ `event-store`） | `manifest.primary.v1`（或 `manifest.event_store.v1`） | 共享 `1`（独立 `1`） |
| 3 | `AuthoritativeForgetFence` | `authoritative_forget_projections`, `authoritative_target_fences` | `primary-store`（D4；独立 `authoritative-fence`） | `manifest.primary.v1`（或 `manifest.authoritative_fence.v1`） | 共享 `1`（独立 `1`） |
| 4 | `AdmissionLedger` | `admission_meta`, `producer_registry`, `producer_work`, `dependency_edges`, `publication_receipts`, `canonical_commits`, `authorization_decisions`, `i_attestations` | `primary-store`（D4；独立 `admission-ledger`） | `manifest.primary.v1`（或 `manifest.admission_ledger.v1`） | 共享 `1`（独立 `1`） |
| 5 | `LegacyForgetFence` | `forget_fence`, `fence_meta` | `primary-store`（D4；独立 `forget-fence`） | `manifest.primary.v1`（或 `manifest.forget_fence.v1`） | 共享 `1`（独立 `1`） |
| 6 | `ConflictStore` | `conflict_sets`, `typed_supersedes` | `primary-store`（D1；独立 `conflict-store`） | `manifest.primary.v1`（或 `manifest.conflict_store.v1`） | 共享 `1`（独立 `1`） |
| 7 | `ContextVersionStore` | `context_versions`, `context_forget_fences` | `primary-store`（D1；独立 `context-version-store`） | `manifest.primary.v1`（或 `manifest.context_version_store.v1`） | 共享 `1`（独立 `1`） |
| 8 | `CasRecoveryCoordinator` | `cas_operation_ledger` | `primary-store`（Phase 1 MUST NOT 拆分；共享统一单 UoW 提交边界） | `manifest.primary.v1` | 共享 `schema_version = 1` |
| 9 | `VectorIndex` | `vector_documents`, `vector_watermarks` | 独立 `vector-shard`（D3） | `manifest.vector_index.v1` | 独立 `schema_version = 1` |
## 2. 确定性启动门禁、Gate-Before-DDL 与 V0 静态白名单
**`RestoreFenced` 准入状态：** `RestoreFenced` 是当存储或迁移作用域的模式、V0 白名单、完整性或恢复结果缺失、无效或未经验证时的 Fail-Closed 准入状态。生效期间，受影响作用域 MUST NOT 提供受保护读写、发布数据或激活恢复。它是准入/围栏状态，而非 `schema_version` 数值或迁移日志阶段，MUST NOT 由自动模式修复清除；解除必须依赖另行授权的恢复裁决以及对适用 Schema 清单与存储完整性的核验成功。本契约不向存储执行器转移解除围栏的权威。当离线防回滚/持久性契约进入 `QUARANTINE_FAIL_STOP` 时同样断言 `RestoreFenced`；经 Owner D / Owner I 权威指导恢复解除该终态是解除本准入围栏的前置条件。
**强制引用完整性执行与校验：** 每个存储会话（迁移与运行期）在打开后 MUST 立即建立并核验严格引用完整性强制，连接/会话池在每个新建或复用会话执行任何事务或语句前均 MUST 强制该策略。每个 Schema 迁移步骤在提交前 MUST 执行全量引用完整性检查且要求零违规，并在迁移后校验阶段（`MigrationCommitted` 或激活前）MUST 再次执行。实体重建期间的延迟约束检查不豁免此要求：在强制持续生效的前提下，提交前 MUST 零违规通过引用完整性检查。任何违规或无法建立强制均 MUST Fail-Closed 中止并回滚迁移、保持 `RestoreFenced`/未激活状态，并禁止受保护读写或恢复激活；禁止自动修复或自动解除围栏。
1. **启动门禁优先级（`target_version = 1`）：**
   - **优先级 1（未来版本拒绝）：** `schema_version > target_version` -> MUST 立即 Fail-Closed 并拒绝打开。
   - **优先级 2（全新空库初始化）：** `schema_version == 0` 且业务实体数 `== 0` -> 先通过空库门禁，执行引导模式创建，再标记 `schema_version = 1`。
   - **优先级 3（受控 V0 遗留准入）：** `schema_version == 0` 且业务实体数 `> 0` -> MUST NOT 执行盲目幂等模式自动创建。仅当存储完整规范 Schema Manifest SHA-256 精确命中静态 V0 白名单中的已注册条目时，方可进入受控 V0->V1 迁移；任何半迁移残留、未知实体/列/索引或损坏均 MUST Fail-Closed。
2. **九入口统一 Gate-Before-DDL：** 全部 9 个逻辑入口在执行任何模式变更（`CREATE`/`DROP`/`ALTER`）前均 MUST 通过 `schema_version` + 规范 Manifest SHA-256 核验。显式禁止任何入口（含围栏存储）在打开时绕过门禁自动建表。
3. **防自愈 Fail-Closed 规则：** 对已初始化存储（`schema_version == target_version`），任何必需实体缺失、规范 Manifest SHA-256 失配或结构损坏均 MUST 立即 Fail-Closed；静默自愈重建实体为 MUST NOT。
4. **V0 静态白名单治理与 7 条目矩阵：** 仓库唯一 JSON 目标路径冻结为 `10-storage-consistency/v0-v1-schema-fingerprint-whitelist.json`（落盘为独立 `.json` 资产须在独立治理 PR 中经仓库卫生白名单显式准入；运行期动态绕过、环境变量覆盖或手工注入均为 MUST NOT）。白名单条目由基线 V0 模式定义确定性导出，一经注册不可变更：
| # | `source_store_id` | `schema_version` | 逻辑源入口 | 精确实体集合 | 指纹字段 |
|---|---|---|---|---|---|
| 1 | `legacy.event_store.v0` | `0` | `EventStore` | `accepted_events`, `event_payloads`, `compile_outbox` (3) | `sha256_canonical_schema_manifest` |
| 2 | `legacy.admission_ledger.v0` | `0` | `AdmissionLedger` | `admission_meta`, `producer_registry`, `producer_work`, `dependency_edges`, `publication_receipts`, `canonical_commits`, `authorization_decisions`, `i_attestations` (8) | `sha256_canonical_schema_manifest` |
| 3 | `legacy.authoritative_forget_fence.v0` | `0` | `AuthoritativeForgetFence` | `authoritative_forget_projections`, `authoritative_target_fences` (2) | `sha256_canonical_schema_manifest` |
| 4 | `legacy.forget_fence.v0` | `0` | `LegacyForgetFence` | `forget_fence`, `fence_meta` (2) | `sha256_canonical_schema_manifest` |
| 5 | `legacy.conflict_store.v0` | `0` | `ConflictStore` | `conflict_sets`, `typed_supersedes` (2) | `sha256_canonical_schema_manifest` |
| 6 | `legacy.context_version_store.v0` | `0` | `ContextVersionStore` | `context_versions`, `context_forget_fences` (2) | `sha256_canonical_schema_manifest` |
| 7 | `legacy.primary_colocated.v0` | `0` | 合置遗留 `primary-store` | 主实体 + 合置遗留实体 | `sha256_canonical_schema_manifest` |
5. **不可互换与两阶段核验：** `legacy.primary_colocated.v0` 与 6 个单源 ID（`#1`–`#6`）MUST NOT 相互替代。读取或迁移任何遗留独立存储前，各源存储 MUST 逐一通过 V0 白名单校验 + 全量结构完整性核验（任意失配 -> 立即 Fail-Closed 并保持 `RestoreFenced`）。19 个实体合并完成后，目标 `primary-store` MUST 通过复合 `manifest.primary.v1` 校验方可标记 `MigrationCommitted`。
## 3. 跨存储迁移日志、静默快照一致性与六类 19 实体合并
1. **静默快照一致性（禁止裸拷贝日志旁路文件）：** 迁移前快照 MUST 在独占写静默并完成全部持久性日志落盘且零残留未落盘帧的条件下生成，或通过引擎原生一致性在线备份协议生成自包含单一快照。裸拷贝未静默写日志旁路文件为 MUST NOT。SHA-256 摘要仅针对静默/一致性自包含快照计算；回滚时 MUST 重新校验全量结构完整性与 SHA-256。
2. **原子协调日志（`migration-state` 记录）：** 通过跨平台持久化原子发布屏障持久化（写暂存记录并刷盘 -> 原子可见性切换 -> 外层命名空间/目录刷盘；持久性无法保证则 Fail-Closed），记录 `MigrationPrepared -> MigrationSnapshotsVerified -> MigrationCommitted / MigrationRolledBack` 及各存储快照位置、快照 SHA-256、目标 `schema_version` 与提交状态。重启发现未终结迁移状态记录时，恢复流程 MUST 核验每个存储的 `schema_version` 与 SHA-256；`MigrationCommitted` 之前的任何中途崩溃均 MUST 从已验快照原子回滚至 `MigrationRolledBack`，MUST NOT 静默覆盖已提交存储或忽略失配。
3. **同物理存储跳过保护：** 跨存储拷贝前比对源存储与 `primary-store` 的规范存储身份；指向同一物理存储时跳过拷贝，仅执行原地 `V0 -> V1` 门禁/升级。
4. **锁序与引用拓扑序（`D4 -> D1 -> D2 -> D3 -> D5`）及 19 实体映射：** 先迁 `D4` 后迁 `D1`，严格遵循引用依赖序（`accepted_events` 先于 `event_payloads` 与 `compile_outbox`），完整保留主键、外键、`UNIQUE` 约束及单调序列高水位：
| 类别 | 存储域 | 实体清单（共 19 个） | 关键约束与特殊不变量 |
|---|---|---|---|
| `EventStore` | `D4` | `accepted_events`, `event_payloads`, `compile_outbox` (3) | 保留单调 `event_row`/`outbox_row` 序列高水位；`UNIQUE(producer_actor_ref, idempotency_key)`；外键 `event_row -> accepted_events(event_row) ON DELETE RESTRICT`。 |
| `AdmissionLedger` | `D4` | `admission_meta`, `producer_registry`, `producer_work`, `dependency_edges`, `publication_receipts`, `canonical_commits`, `authorization_decisions`, `i_attestations` (8) | `admission_meta` `CHECK(singleton=1)`；保留单调 `producer_work`/`dependency_edges` 序列高水位；完整保留 `UNIQUE` 与签名列。 |
| `AuthoritativeForgetFence` | `D4` | `authoritative_forget_projections`, `authoritative_target_fences` (2) | 主键 `namespace_key` 与 `(target_kind, target_id)`；保留单调 `d_fence_generation`、`d_commit_cursor`、`i_permission_epoch`。 |
| `LegacyForgetFence` | `D4` | `forget_fence`, `fence_meta` (2) | `UNIQUE(fence_seq)`、`CHECK(singleton=1)`。本地 `fence_seq`/`next_seq` MUST NOT 提升或伪装为 D 签发的 `d_fence_generation`。 |
| `ConflictStore` | `D1` | `conflict_sets`, `typed_supersedes` (2) | 主键 `conflict_set_id`、`supersedes_id`；`UNIQUE(predecessor_id, successor_id)`。 |
| `ContextVersionStore` | `D1` | `context_versions`, `context_forget_fences` (2) | `UNIQUE(context_id, sequence)`；主键 `(ref_kind, ref_id)`。 |
5. **幂等性、冲突 Fail-Closed 与迁移前后摘要证明：** 任何主键/唯一键冲突载荷、外键断裂、代际/水位/序列回退、矛盾围栏行或缺失属性均 MUST 中止迁移并保持 `RestoreFenced`。`MigrationCommitted` 之前，全部 19 个实体 MUST 100% 通过迁移前后行数一致、按主键排序规范行 SHA-256 一致以及单调序列高水位一致校验。
## 4. 可机检负向迁移验证矩阵
| 向量 ID | 输入前置条件与违规情形 | 预期 Fail-Closed 结果与状态 | 状态 |
|---|---|---|---|
| `MIG-NEG-01` | `schema_version == 0` 非空存储含未注册模式/半迁移残留 | 拒绝打开（`SchemaVersionMismatch` / `WhitelistMiss`）；零模式变更执行；保持 `RestoreFenced`。 | `NOT RUN` |
| `MIG-NEG-02` | `schema_version > 1`（未来模式版本） | 优先级 1 立即 Fail-Closed；零模式变更或降级。 | `NOT RUN` |
| `MIG-NEG-03` | `schema_version == 1` 已初始化存储缺失必需实体或索引漂移 | 防自愈 Fail-Closed（`SchemaIntegrityViolation`）；零静默自动重建恢复。 | `NOT RUN` |
| `MIG-NEG-04` | 6 个单源 V0 存储（`legacy.event_store.v0` .. `legacy.context_version_store.v0`）任一未通过 V0 SHA-256 白名单 | 迁移前拒绝源存储；保持 `RestoreFenced`。 | `NOT RUN` |
| `MIG-NEG-05` | 跨存储指纹冒充（以 `legacy.primary_colocated.v0` 冒充单源存储，或反之） | 违反不可互换性；Fail-Closed；保持 `RestoreFenced`。 | `NOT RUN` |
| `MIG-NEG-06` | `MigrationSnapshotsVerified` 之后、`MigrationCommitted` 之前崩溃 | 重启读取迁移状态记录，从已验自包含快照回滚至 `MigrationRolledBack`，复验 SHA-256 与结构完整性。 | `NOT RUN` |
| `MIG-NEG-07` | 合并缺失行、主键排序行摘要失配或 `d_fence_generation`/序列高水位回退 | `MigrationCommitted` 前中止；保持 `RestoreFenced`；禁止流量激活。 | `NOT RUN` |
| `MIG-NEG-08` | 企图将遗留 `LegacyForgetFence.fence_seq`/`next_seq` 提升为 `AuthoritativeForgetFence.d_fence_generation` | Fail-Closed 权威违规；保持 `RestoreFenced`；禁止激活。 | `NOT RUN` |
