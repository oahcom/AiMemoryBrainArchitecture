---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Owner I（主责，Security/Auth/Isolation）；Owner A/C/D/E/F/G/H（跨域联审）"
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
        - "14-ai-development/work-items/AID-2027-469/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Issue #3772（SEC20-05）候选架构契约；跨 Owner 签收与运行时一致性验证待完成。"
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
    canonical_scope: "global-forget-shared-envelope-owner-alignment-and-signoff-contract"
    canonical_scope_id: "security-governance/global-forget-shared-envelope-owner-alignment-and-signoff-contract"
    canonical_scope_keywords:
      - "sec20-05"
      - "forget-shared-envelope"
      - "owner-alignment"
      - "signoff-receipt"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/global-forget-shared-envelope-owner-alignment-and-signoff-contract.md"
    en: "docs/en/09-security-governance/global-forget-shared-envelope-owner-alignment-and-signoff-contract.md"
---
- 源规范：[09-security-governance/global-forget-shared-envelope-owner-alignment-and-signoff-contract.md](../../../09-security-governance/global-forget-shared-envelope-owner-alignment-and-signoff-contract.md)
- 源版本：111dd53ab64395497ac7e83ec6b9566d2ade3fd2
# 全局遗忘共享信封、十族规范 Owner 对齐与精确版本签核凭据契约
- **Owner / 状态 / 基线锚点**：Owner I（主责，安全、身份与治理）+ Owner A、C、D、E、F、G、H（必需跨域签核方）。**CANDIDATE（纯架构契约）**，闭环 Issue `#3772`（`SEC20-05`），严格锚定规范不变量 `I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`、`09-security-governance/global-forget-target-inventory-and-completion-evidence.md`（L357–394；Bug-07、`DG-OPEN-04`、`DG-OPEN-05`）与 `09-security-governance/forget-retention-backup-and-erasure-policy.md`。零 `crates/**` 修改。
## 1. 范围、非重叠边界与已闭环基线矛盾
治理三个正交面（不与 `SEC12-02` 7 类派生清单及 `GlobalCompletionEnvelope_v2` 重叠）：（1）基于 `(TenantId, PartitionId, ForgetTargetScopeDigest)` 的强类型五命名空间水位区分与单调围栏令牌协调（`CanonicalForgetSharedEnvelopeV1`）；（2）Bug-07 十族遗忘记录（`FGT_FAM_01`..`FGT_FAM_10`，其中 `10` 拆分为 `10A -> Owner H`、`10B -> Owner I`）向规范 `Owner A–I` 对齐，显式纳入 `Owner C` 并将独立 `Storage` 收编至 `Owner G`（`TenFamilyOwnerAlignmentMatrixV1`）；（3）基于 in-toto Statement v1 + DSSE Envelope v1 的精确版本 8 方密码学签核凭据（`ExactVersionCrossOwnerSignoffReceiptV1`）。
- **已闭环基线矛盾（L357–394）**：（1）角色漂移（L361–366 误标 `G` 为治理/策略、引入非规范独立 `Storage` 且遗漏 `Owner C`/`Owner A`，与 L375–386 矛盾）；（2）五水位无强类型区分且缺单调围栏令牌接管状态机；（3）`PENDING` 签核未绑定精确版本（`spec_git_sha` + `doc_blob_sha256`）失效机制。
## 2. 防范的生产失效模式
- **FM-01（跨命名空间裸 `uint64` 水位比较）**：将 `ForgetFenceCursor`、`PermissionEpoch`、`IndexWatermark`、`ProducerRegistrationHighWater` 或 `ProducerDomainInventoryEpoch` 当作裸整数比较导致屏障提前释放（违反 `I-20`）。**FM-02（过期围栏令牌僵尸覆盖）**：延迟或分区执行器在租约过期后未校验单调围栏令牌即提交终态，复活已抑制状态（违反 `I-16`、`I-20`）。**FM-03（Owner 漂移与遗漏 `Owner C` 盲区）**：非规范独立 `Storage` 与遗漏 `Owner C` 使 Agent Integration 暂存/缓存脱离问责（`DG-OPEN-04`、`I-13`、`I-20`）。**FM-04（浮动版本签核）**：缺少 40 位 `spec_git_sha` + 64 位 `doc_blob_sha256` 的签核在规范修改后仍误判有效（`DG-OPEN-05`）。**FM-05（控制面不可达或 `< 8` 方仲裁时 fail-open）**：将不可达的 `Owner I` 防回滚控制面或残缺仲裁视为 `Confirmed` 违反 Fail-Closed 安全原则（`I-20`）。
## 3. `CanonicalForgetSharedEnvelopeV1`
全部十族域内遗忘记录均 MUST 携带同一强类型共享信封。域特有字段 MAY 增量扩展，但 MUST NOT 重定义、削弱或抵触任何权威字段。
### 3.1 五个互斥水位命名空间（`WatermarkNamespaceTag`）
五个水位命名空间 MUST 由封闭互斥枚举 `WatermarkNamespaceTag` 表示；跨命名空间裸 `uint64` 比较、隐式转换或算术运算 MUST NOT 发生：
| `namespace_tag` | 规范水位名称 | 唯一签发权威 | 作用域与禁止替代规则 |
|---|---|---|---|
| `WM_NS_PRODUCER_DOMAIN_INVENTORY_EPOCH` | `ProducerDomainInventoryEpoch` | `Owner I` | 全局封闭世界生产者/接收者注册表纪元；MUST NOT 替代 D 屏障或围栏 |
| `WM_NS_PRODUCER_REGISTRATION_HIGH_WATER` | `ProducerRegistrationHighWater` / `WorkItemBarrier` | `Owner D`（`Owner E` 消费） | 单次操作已准入生产者工作项屏障；MUST NOT 替代全局清单纪元或围栏 |
| `WM_NS_FORGET_FENCE_CURSOR` | `ForgetFenceCursor` / `ForgetFenceGeneration` | `Owner D` | 规范目标/血缘抑制围栏代际；MUST NOT 由 `Owner I` 签发或被其他标签替代 |
| `WM_NS_PERMISSION_EPOCH` | `PermissionEpoch` | `Owner I` | 策略/授权域纪元（`I-13`）；MUST NOT 替代 `ForgetFenceCursor` |
| `WM_NS_INDEX_WATERMARK` | `IndexWatermark` | `Owner F` | 分区派生索引/FTS5 水位（可丢弃视图）；MUST NOT 证明规范遗忘完成 |
每个水位引用均 MUST 使用 `TypedWatermarkRef { namespace_tag: WatermarkNamespaceTag, authority_owner: CanonicalOwnerId, scope_binding_digest: HexSha256 (64位小写), monotonic_value_u64: uint64, issuer_signature_ref: string }`。**严格比较律**：除非 `a.namespace_tag == b.namespace_tag`、`a.authority_owner == b.authority_owner` 且 `a.scope_binding_digest == b.scope_binding_digest`，否则 `a` 与 `b` 的排序/相等性比较 MUST 以 `ERR_SEC20_05_NAMESPACE_MISMATCH` fail-closed 拒绝。
### 3.2 规范字段模式（`CanonicalForgetSharedEnvelopeV1`）
- **标识与归属（REQUIRED）**：`envelope_schema_version`（MUST 等于 `"CanonicalForgetSharedEnvelopeV1"`）、`forget_operation_id`（仅由 `Owner D` 签发）、`target_family_id`（`FGT_FAM_01`..`FGT_FAM_10B`，匹配第 4 节）、`accountable_owner`（`Owner C`..`Owner I`；`FGT_FAM_09` 时 MUST 等于 `Owner G`；独立 `"Storage"` MUST 被拒绝）、`governance_owner_opt`（CONDITIONAL：`target_family_id == FGT_FAM_09` 时 MUST 等于 `Owner I`；单 Owner 族 MUST 为 `null`）、`target_id`（`ProducerDomainInventoryEpoch` 内不回收唯一 ID）。
- **作用域、锁与围栏（REQUIRED）**：`scope_ref`（`{tenant_id, partition_id, target_scope_canonical}`，`I-13`）、`forget_target_scope_digest`（`HexSha256` = `SHA256(JCS({tenant_id, partition_id, target_scope_canonical, target_set_digest}))`）、`shared_lock_key`（`(TenantId, PartitionId, ForgetTargetScopeDigest)`）、`fencing_token`（严格单调 `uint64 >= 1`，每次获取租约/接管递增）、`forget_fence_cursor`（`WM_NS_FORGET_FENCE_CURSOR` 且 `Owner D` 的 `TypedWatermarkRef`）、`target_set_digest`（封存枚举的 `HexSha256`）、`source_lineage_refs`（非空 `string[]`）。
- **动作、重试、水位与证明**：`domain_action`（`SUPPRESS | BARRIER_DRAIN | PURGE_PROJECTION | RECONCILE_CONTEXT | CLEAR_CACHE | ERASE_MEDIA | RECALL_EXTERNAL`）、`attempt_id`（REQUIRED 每次尝试新 ID；重试 MUST 关联 `prior_attempt_id`，`I-16`）、`prior_attempt_id`（CONDITIONAL 重试/接管非空）、`lifecycle_disposition`（`Pending | Confirmed | Failed | Unknown | PolicyException`）、`optional_watermarks`（CONDITIONAL 域适用 `TypedWatermarkRef[]`，同标签禁止重复）、`evidence_refs`（REQUIRED 非空 `string[]`）、`emitted_at_utc`（REQUIRED RFC 3339 UTC）、`issuer_principal_ref`（REQUIRED 绑定 `accountable_owner` 的已验身份）。
### 3.3 共享锁键与单调围栏令牌接管状态机
全部遗忘执行、追平与终态处置写入 MUST 在 `shared_lock_key = (TenantId, PartitionId, ForgetTargetScopeDigest)` 上串行化：`UNLOCKED --[acquire_lease: T=T_prev+1]--> LEASED(T) --[校验 D 围栏 + I 锚点 + 追平证明]--> CATCHUP_VERIFYING(T) --[零未决且摘要匹配且 token==T]--> TERMINAL_COMMITTED(T)`；`LEASED(T)` 或 `CATCHUP_VERIFYING(T)` 遇 `lease_expired | holder_crash` -> `TAKEOVER_PENDING(min_next=T+1) --[新持有者: T_new>=T+1，废止 T]--> LEASED(T_new)`；`CATCHUP_VERIFYING(T)` 遇 `I 控制面不可达 | 摘要不匹配` -> `UNKNOWN_BLOCKED(deny_barrier=ACTIVE)`。
- **强制规则**：（1）任何携带 `fencing_token < active_fencing_token` 的写入/提交 MUST 以 `ERR_SEC20_05_STALE_FENCING_TOKEN` 100% 拒绝并记录审计事件（`I-16`、`I-20`）。（2）租约过期/崩溃 MUST 保持拒绝屏障激活；接管执行器 MUST 获取严格更高 `fencing_token`、废止旧持有者、重读 `Owner D`（`ForgetFenceCursor`）与 `Owner I`（防回滚锚点），并在覆盖同一 `target_set_digest` 且零未决目标的 `CatchUpProof` 生成后才允许进入 `TERMINAL_COMMITTED`。（3）`Owner I` 控制面不可达/不可验证时目标 MUST 保持 `Unknown`（`ERR_SEC20_05_CONTROL_PLANE_UNREACHABLE`）；读取/重建/恢复 MUST fail-closed。（4）租约 TTL、心跳间隔与接管宽限超时 MUST 保持 `[TO_VALIDATE]`（`I-22`）。
## 4. `TenFamilyOwnerAlignmentMatrixV1`
全部十族 Bug-07 记录 MUST 排他映射至规范 `Owner C–I` 执行角色（`Owner A` 负责规范一致性与 8 方签核；独立 `Storage` 收编至 `Owner G`；`Owner C` 归属 `FGT_FAM_05`；`FGT_FAM_10` 拆分为 `10A -> Owner H`、`10B -> Owner I`）：
| 族 ID | 规范记录族 | 主责 Owner（`C–I`） | 旧 Bug-07 行对照与必需增量证据 |
|---|---|---|---|
| `FGT_FAM_01` | 规范遗忘操作与围栏 | `Owner D`（Memory Brain） | 旧 Row #1（`D`）：不可变 `ForgetOperationId`/`ForgetFenceCursor`、代际、抑制线性化回执、血缘 |
| `FGT_FAM_02` | 生产者注册与已准入工作屏障 | `Owner E`（Memory Compiler，消费 `Owner D`） | 旧 Row #2（`E`）：生产者类/实例、注册回执、`WM_NS_PRODUCER_REGISTRATION_HIGH_WATER`、`WorkItemBarrier`、终态处置 |
| `FGT_FAM_03` | 派生索引与检索投影 | `Owner F`（Memory Runtime / Retrieval） | 旧 Row #3（`F`）：投影身份/代际、`WM_NS_INDEX_WATERMARK`、清除/重建结果、血缘；FTS5/索引保持可丢弃 |
| `FGT_FAM_04` | 上下文成员、快照/增量与投递 | `Owner G`（Memory Context & Storage/Context） | 旧 Row #4（`G`）：上下文修订/快照/增量、投递意图/回执、陈旧投递取消、对账水位 |
| `FGT_FAM_05` | Agent Integration 缓存、暂存与推理装配 | `Owner C`（Agent Integration） | 原遗漏缺口（补齐 `Owner C`）：已认证运行时身份、本地暂存/缓存清除 ACK、推理装配边界失效证明（`I-11`、`I-12`） |
| `FGT_FAM_06` | 生产者/接收者域注册表与清单封存 | `Owner I`（安全、身份与治理） | 旧 Row #6（`I`）：`WM_NS_PRODUCER_DOMAIN_INVENTORY_EPOCH`、注册表版本、完整成员枚举、`TargetInventorySeal` |
| `FGT_FAM_07` | 独立防回滚控制面锚点 | `Owner I`（安全、身份与治理） | 旧 Row #7（`I`）：控制面高水位、见证检查点、外部锚点回执、D 锚点引用、完整性校验 |
| `FGT_FAM_08` | 物理存储、副本、WAL 与介质擦除 | `Owner G`（收编独立 `Storage`） | 旧 Row #8（`Storage` -> `Owner G`）：主库/副本/WAL/缓存/对象/介质处置、NIST SP 800-88 Rev. 2 回执或保留豁免引用 |
| `FGT_FAM_09` | 备份目录、恢复隔离与恢复后追平 | `Owner G`（`accountable_owner`）；`governance_owner_opt = Owner I` | 旧 Row #10（`Storage + I` -> `Owner G + Owner I`）：备份集/对象版本身份、隔离/过期/删除证据、恢复路径绑定、追平证明 |
| `FGT_FAM_10A` | 适配器托管区、BMCP 线缆会话与协议撤回 | `Owner H`（BMCP 协议与适配器层） | 旧 Row #5（`H`）+ Row #9 协议部分：适配器/区域身份、能力声明、清除/隔离 ACK、BMCP 会话/队列与协议撤回 |
| `FGT_FAM_10B` | 外部接收者转授治理、安全审计与凭证吊销 | `Owner I`（安全审计与凭证层） | 旧 Row #9 治理/审计部分（`I`）：转授接收者/回执、供应商限制豁免记录、不可重构审计墓碑、凭证/密钥吊销证明 |
**非规范角色拒绝规则**：任何使用 `"Storage"`、`"Storage Owner"`、`"Owner J"` 或 `Owner A–I` 之外角色的记录 MUST 以 `ERR_SEC20_05_NON_CANONICAL_OWNER_ROLE` fail-closed 拒绝。
## 5. `ExactVersionCrossOwnerSignoffReceiptV1`
跨 Owner 签核 MUST NOT 仅依赖可变文本表格（`DG-OPEN-05`）。每位签核方均 MUST 签发不可变 **in-toto Statement v1**（`_type: "https://in-toto.io/Statement/v1"`、`predicateType: "https://aimba.oahcom.dev/attestations/global-forget-signoff/v1"`、`subject` 绑定 `09-security-governance/global-forget-shared-envelope-owner-alignment-and-signoff-contract.md` 的 `gitCommit` 与 `sha256`）并封装于 **DSSE Envelope v1**（`payloadType: "application/vnd.in-toto+json"`，非空 `signatures` 由 `Owner I` 白名单校验）。
- **规范谓词字段（全部 REQUIRED）**：`receipt_schema_version`（MUST 等于 `"ExactVersionCrossOwnerSignoffReceiptV1"`）、`signoff_scope_id`（MUST 等于 `"security-governance/global-forget-shared-envelope-owner-alignment-and-signoff-contract"`）、`signatory_owner`（`Owner A | C | D | E | F | G | H | I`）、`signatory_principal_ref`（绑定授权密钥/签发者）、`disposition`（`APPROVED | REJECTED | DEFERRED`）、`spec_git_sha`（`^[0-9a-f]{40}$`）、`doc_blob_sha256`（`^[0-9a-f]{64}$`）、`bilingual_en_blob_sha256`（`^[0-9a-f]{64}$`，`I-23`/`I-24`）、`bilingual_zh_blob_sha256`（`^[0-9a-f]{64}$`，`I-23`/`I-24`）、`covered_families`（`FGT_FAM_*` 或 `Owner A` 的 `GOVERNANCE_PARITY`）、`evidence_refs`（非空 `string[]`）、`signed_at_utc`（RFC 3339 UTC 且在 `[TO_VALIDATE]` 新鲜度内）。
- **8 方仲裁与版本漂移自动失效**：（1）闭环需全部 8 方（`Owner I` 主责 + `Owner A、C、D、E、F、G、H`）有效 `APPROVED` 凭据；缺失任一方 MUST 判为 `INCOMPLETE`（`ERR_SEC20_05_SIGNOFF_QUORUM_INCOMPLETE`）。（2）`spec_git_sha`、`doc_blob_sha256`、`bilingual_en_blob_sha256` 或 `bilingual_zh_blob_sha256` 任一失配时，该凭据 MUST 自动转为 `INVALIDATED_VERSION_DRIFT`（`ERR_SEC20_05_SIGNOFF_VERSION_DRIFT`）且 MUST NOT 计入仲裁。（3）`DEC-12`：`QUORUM_VERIFIED` 仅证明精确版本规范签核，MUST NOT 被解释为运行时实现或擦除完成。
## 6. Fail-Closed 错误码、可证伪门禁与 `[TO_VALIDATE]` 登记表
- **Fail-Closed 错误码**：`ERR_SEC20_05_NAMESPACE_MISMATCH`（跨命名空间比较/转换 -> 拒绝，目标 `Unknown`，`I-13`/`I-20`）；`ERR_SEC20_05_STALE_FENCING_TOKEN`（`fencing_token < active_fencing_token` -> 100% 拒绝并审计，`I-16`/`I-20`）；`ERR_SEC20_05_CONTROL_PLANE_UNREACHABLE`（`Owner I` 锚点不可达 -> 目标 `Unknown`、拒绝屏障保持激活，`I-20`）；`ERR_SEC20_05_NON_CANONICAL_OWNER_ROLE`（独立 `"Storage"`/非 `A–I` -> 拒绝，`I-13`/`I-20`）；`ERR_SEC20_05_SIGNOFF_VERSION_DRIFT`（`spec_git_sha`/blob SHA-256 失配 -> 自动失效、阻断仲裁，`I-22`/`I-23`/`I-24`）；`ERR_SEC20_05_SIGNOFF_QUORUM_INCOMPLETE`（有效 `APPROVED` 凭据 `< 8` -> `PENDING`/`INCOMPLETE`，`I-20`/`I-22`）。
- **可证伪验收门禁（`GATE-SEC20-05-01`..`06`）**：`01` 跨命名空间比较对（如 `WM_NS_FORGET_FENCE_CURSOR(42)` 对比 `WM_NS_PERMISSION_EPOCH(42)`/`WM_NS_INDEX_WATERMARK(42)`）MUST 以 `ERR_SEC20_05_NAMESPACE_MISMATCH` 100% 拒绝，同命名空间 MUST 确定性求值；`02` 接管 `T -> T+1` 后延迟提交 `T` MUST 以 `ERR_SEC20_05_STALE_FENCING_TOKEN` 100% 拒绝；`03` `FGT_FAM_01`..`10B` MUST 达成 100% `Owner C–I` 归属、`Owner C` 覆盖 `FGT_FAM_05`、0 独立 `Storage` 残留；`04` 缺任一签核方或 1 字节 SHA 变更 MUST 以 `QUORUM_INCOMPLETE` / `VERSION_DRIFT` 100% 失败；`05` 基线 L357–394 MUST 消除独立 `Storage` 并补齐 `Owner C`/`Owner A` 零矛盾；`06` 根/EN/ZH MUST 达成 100% 标题、表格、错误码、RFC 2119、`Source revision` 与 `[TO_VALIDATE]` 一致（`I-23`、`I-24`）。
- **`[TO_VALIDATE]` 参数登记表（`I-22`）**：`shared_lock_lease_ttl_ms`（Phase 2 混沌/故障转移）、`takeover_grace_timeout_ms`（Phase 2 围栏套件）、`control_plane_probe_timeout_ms`（Phase 2 分区注入）、`signoff_receipt_max_age_days`（治理新鲜度校准）。
## 7. 外部权威参考
- [GDPR Article 17 (EUR-Lex)](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:02016R0679-20160504) | [EDPB Coordinated Enforcement Action](https://www.edpb.europa.eu/documents/coordinated-enforcement-framework/coordinated-enforcement-action-implementation-of-the-0_en) | [NIST SP 800-88 Rev. 2](https://csrc.nist.gov/pubs/sp/800/88/r2/final) | [in-toto Statement v1](https://github.com/in-toto/attestation/blob/main/spec/v1/statement.md) | [in-toto DSSE Envelope v1](https://github.com/in-toto/attestation/blob/main/spec/v1/envelope.md)
