---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance"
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
        - "14-ai-development/work-items/AID-2027-152/manifest.yaml"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Issue #3330（SEC12-02，Root blob 6ff717009a6847689493c9378ace2f334035e865）的 Stage 1 候选安全契约；待 Owner 裁决与运行时核验。"
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Candidate
    canonical_scope: "global-forget-legal-hold-and-completion-envelope-v2-contract"
    canonical_scope_id: "security-governance/global-forget-legal-hold-and-completion-envelope-v2-contract"
    canonical_scope_keywords:
      - "global-forget"
      - "legal-hold"
      - "completion-envelope-v2"
      - "sec12-02"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/global-forget-legal-hold-and-completion-envelope-v2-contract.md"
    en: "docs/en/09-security-governance/global-forget-legal-hold-and-completion-envelope-v2-contract.md"
---
# 全局遗忘衍生目标清单、Legal Hold 部分完成语义与 `GlobalCompletionEnvelope_v2` 契约
- 源规范：[规范性原文](../../../09-security-governance/global-forget-legal-hold-and-completion-envelope-v2-contract.md)
- 源版本：66dee50d0f10a5bf0248f78d28e4bc9d4b95b116
- 责任人：Owner I（主责）；Owner C（Agent 集成暂存/缓存）；Owner D（Event/规范 `compile_outbox`）；Owner E/F/G/H（编译/索引/上下文与存储/适配器回执）；状态：**CANDIDATE（Stage 1 架构契约）** — 追踪 Issue `#3330`（`SEC12-02`）；同域政策前伞单 `#1872`；不变量 `I-05`、`I-20`、`I-23`、`I-24`；关联决策 `B-DEC-010`、`C-DEC-010`、`C-DEC-011`、`CR-P1-05`、`INT-P0-03`。；基线锚点：`09-security-governance/global-forget-target-inventory-and-completion-evidence.md`、`09-security-governance/forget-retention-backup-and-erasure-policy.md`。
## 1. 范围、基线锚点与延后上游合入清单
- 本配套契约收口 Issue `#3330`（`SEC12-02`，同域政策前伞单 `#1872`，关联不变量 `I-05`、`I-20`、`I-23`、`I-24`，关联决策 `B-DEC-010`、`C-DEC-010`、`C-DEC-011`、`CR-P1-05`、`INT-P0-03`）的全部规范层缺口。本契约定义衍生副本遗忘全覆盖、`GlobalCompletionEnvelope_v2`、Legal Hold 部分完成语义、法定 SLA、双人独立签名 `PolicyException` 授权、规范模块权责矩阵以及完整 Bug-07 防回滚规则的纯架构义务。本契约严格保留 24 条核心架构不变量（`I-01`–`I-24`），不修改任何运行时代码（`rust-impl-out-of-scope`）。`forget-retention-backup-and-erasure-policy.md`（§8/§10/§17）中的密码学擦除 `KeyDestructionReceipt` 义务由 `SEC12-05` 协同落盘。；为保证与当前并发打开的 PR（含 PR `#3054` 及活跃的 `decision-register.md` 更新）保持 100% 零文件碰撞，对下列上游文件的直接修改明确延后至前述 PR 合并后再机械折入：；`09-security-governance/global-forget-target-inventory-and-completion-evidence.md`（及 `docs/{en,zh-CN}/` 镜像）：修复 E/F/G/I 权责倒挂（L361–L366）、衍生目标盲区（§3.1）及完成举证信封防伪造规则。；`09-security-governance/forget-retention-backup-and-erasure-policy.md`（及 `docs/{en,zh-CN}/` 镜像）：修复 §12 重复节号（L223/L239）、补齐 Legal Hold 部分完成语义（§7）与法定 SLA（§11），并在 `docs/zh-CN`（L461–L466）完整还原被漏译的 4 条 Bug-07 防回滚规则及 frontmatter/正文 `Normative` 状态对齐。；`13-engineering-decisions/decision-register.md`（及 `.en.md`）：更新 `B-DEC-010` 全局完成与物理证明状态。
## 2. 衍生副本全覆盖目标清单扩展
- 每份全局遗忘目标清单必须（MUST）显式枚举并追踪下列全部七类强制衍生副本与保留目标。任何遗漏其中任一类别的清单均必须（MUST）Fail-Closed 阻断，且严禁（MUST NOT）签发已封存完成信封。
- 1 | 目标类别=`compile_outbox` | 强制字段 / 回执=`compile_outbox_disposition`（`PURGED \ | 责任 Owner=CRYPTO_SHREDDED \ | Fail-Closed 义务=NOT_APPLICABLE`） | C6=Owner D + Owner E | C7=未对账的 outbox 条目必须（MUST）阻断完成并维持逻辑抑制。；2 | 目标类别=`vector_index` | 强制字段 / 回执=`vector_index_compaction_receipt`（索引代次、压缩纪元、墓碑回收证明） | 责任 Owner=Owner F | Fail-Closed 义务=仅逻辑掩码严禁（MUST NOT）上报为物理向量压缩完成。；3 | 目标类别=`fts5` | 强制字段 / 回执=`fts5_reclamation_receipt`（`rebuild` 或 `VACUUM` `tx_id`、一次性投影确认） | 责任 Owner=Owner F | Fail-Closed 义务=FTS5 必须（MUST）保持单向一次性派生视图，严禁（MUST NOT）裁定规范存在性。；4 | 目标类别=`kv_cache` | 强制字段 / 回执=`kv_cache_flush_receipt`（`inference_epoch`、`prefix_cache_generation`） | 责任 Owner=Owner H（适配器 / 推理边界） | Fail-Closed 义务=过期前缀/KV 缓存在暴露遗忘后推理结果前必须（MUST）完成刷新。；5 | 目标类别=`telemetry` | 强制字段 / 回执=`telemetry_sanitization_attested`（布尔值、脱敏策略版本、净化摘要） | 责任 Owner=Owner I + 遥测责任人 | Fail-Closed 义务=仍保留目标载荷的未脱敏日志或链路必须（MUST）阻断封存完成。；6 | 目标类别=`offline_replicas` | 强制字段 / 回执=`max_offline_grace_window_ms`（有界重连宽限窗口） | 责任 Owner=Owner H + Owner I | Fail-Closed 义务=超过 `max_offline_grace_window_ms` 仍未重连的离线设备必须（MUST）吊销凭证并转入有界异常闭环。；7 | 目标类别=`worm_backups` | 强制字段 / 回执=备份集/对象版本隔离、保留例外绑定与恢复路径防回滚证明 | 责任 Owner=Owner G（Storage/Context 执行；依 A4-2 与 SEC20-05 收编孤立 Storage）+ Owner I（治理） | Fail-Closed 义务=保留中的 WORM 备份必须（MUST）持续处于恢复路径抑制之下，并依 ISO/IEC 27701:2025 A.3.24 与 UK ICO "Beyond Use" 对账。
## 3. `GlobalCompletionEnvelope_v2` 防伪造与非重构举证契约
- `GlobalCompletionEnvelope_v2` 必须（MUST）嵌套于 Layer A `AIMBA-TRUST-CHAIN`（`v: 1`）的 RFC 8785 JSON 规范化方案（JCS）签名信封内，采用唯一二进制长度前缀签名输入帧 `AIMBA-SIGNED-PAYLOAD || 0x00 || u32_be(len(hdr)) || hdr || u64_be(len(payload)) || payload`（零隐式 Unicode 规范化；与 `SEC13-04` 的 Layer B DSSE PAE 遗忘回执严格正交隔离），严格支持 `{Ed25519, ECDSA-P256-SHA256}`（原 `EcdsaP256Fixed` 别名依 Issue `#4243` SSOT-2 仲裁标记为 **SUPERSEDED**；与 `#3326` 及 `SEC12-05` 统一单一运行时签名根；验签器严禁（MUST NOT）仅限于接受 `Ed25519`）。
- `schema_version` | 类型 / 枚举=`"aimba.forget.completion.v2"` | 规范规则=固定字面量；未知版本必须（MUST）Fail-Closed 拒绝。；`forget_operation_id` | 类型 / 枚举=字符串 | 规范规则=Owner D 签发的不可变遗忘操作标识。；`regulatory_sla_profile` | 类型 / 枚举=`GDPR_30D \ | 规范规则=CCPA_45D_EXT90D \ | C4=INTERNAL_7D` | C5=必须（MUST）匹配适用的法定或内部 SLA 档位。；`regulatory_sla_deadline_at` | 类型 / 枚举=RFC 3339 UTC 时间戳 | 规范规则=由受理时间戳与 `regulatory_sla_profile` 确定性计算得出。；`i_inventory_epoch_ref` | 类型 / 枚举=字符串 | 规范规则=覆盖全部已注册目标的 Owner I `ProducerDomainInventoryEpoch`。；`d_forget_fence_ref` | 类型 / 枚举=字符串 | 规范规则=权威 Owner D `ForgetFenceCursor` / 代次引用。；`i_anti_rollback_checkpoint_ref` | 类型 / 枚举=字符串 | 规范规则=经外部独立见证的 Owner I 防回滚检查点引用。
- `total_target_set_digest` | 类型 / 枚举=加盐 HMAC 字符串 | 规范规则=必须（MUST）采用按操作随机盐 HMAC；严禁（MUST NOT）接受无盐明文内容哈希（如无盐 SHA-256），以防彩虹表反查重构。；`erased_subset_digest` | 类型 / 枚举=加盐 HMAC 字符串 | 规范规则=覆盖具备已核验物理擦除证据的目标子集。；`held_subset_digest` | 类型 / 枚举=加盐 HMAC 字符串 | 规范规则=覆盖处于有效 Legal Hold 或法定保留下的目标子集。；`backup_pending_subset_digest` | 类型 / 枚举=加盐 HMAC 字符串 | 规范规则=覆盖在恢复路径抑制下等待 WORM/备份到期的目标子集。；`nist_800_88_r2_method` | 类型 / 枚举=`CLEAR \ | 规范规则=PURGE \ | C4=CRYPTO_ERASE \ | C5=DESTROY \ | C6=NONE` | C7=对齐 NIST SP 800-88 Rev. 2 的介质净化方式。；`evidence_nonce` | 类型 / 枚举=字符串（唯一） | 规范规则=绑定至外部透明日志锚点的单次防重放 nonce。；`signing_key_id` | 类型 / 枚举=字符串 | 规范规则=活动信任链中绑定的签名密钥标识。
- `signing_key_epoch` | 类型 / 枚举=无符号整数 | 规范规则=单调递增签名密钥纪元；已吊销或错配纪元必须（MUST）Fail-Closed 拒绝。
- 任何包含非 JCS 编码、重复 `evidence_nonce`、无盐明文摘要或无效/已吊销 `signing_key_epoch` 的信封，验签器均必须（MUST）Fail-Closed 拒绝。
## 4. Legal Hold 优先级、部分完成语义、法定 SLA 与双人独立 `PolicyException`
### 4.1 确定性优先级矩阵与保全可见性
- 冲突裁决必须（MUST）遵循严格确定性优先级顺序：；`Sealed Legal Hold / FRCP 37(e) > Statutory Tax/Audit Retention > GDPR Art. 17 / CCPA § 1798.105 Erasure`；治理层必须（MUST）区分**可披露保全（Disclosable Hold）**（可向请求人告知存在性与法律依据）与**禁言保全（Sealed Hold）**（不可披露司法令或禁言令）。对于**禁言保全（Sealed Hold）**，面向常规用户的 API 严禁（MUST NOT）泄露保全存在性、保险库标识或司法命令元数据。
### 4.2 部分完成语义与独立 Legal KMS Vault 隔离
- 当同一遗忘请求同时包含受保全目标与非保全目标时，系统必须（MUST）确定性拆分执行：；1. **受保全子集隔离**：命中有效 Legal Hold 或法定保留的每个目标必须（MUST）对所有常规查询、检索、上下文装配与投递保持逻辑抑制，必须（MUST）迁移或密码学隔离至独立 **Legal KMS Vault**，并必须（MUST）计入 `held_subset_digest`。；2. **非保全子集擦除**：其余全部非保全目标必须（MUST）无延迟继续执行逻辑抑制、衍生索引清理与物理擦除，并必须（MUST）计入 `erased_subset_digest`。；3. **互斥结果语义**：部分完成必须（MUST）输出 `CompletedWithPolicyException`（受保全项记为 `ApprovedRetentionException`），且严禁（MUST NOT）宣称 `PhysicalErasureComplete`。
### 4.3 法定 SLA 档位与双人独立 `PolicyException`
- **`GDPR_30D`**：依 GDPR 第 17 条与第 12(3) 条规定的 30 天法定完成期限。；**`CCPA_45D_EXT90D`**：依 CCPA/CPRA § 1798.105 与 11 CCR § 7022 规定的 45 天基线加最多一次 45 天延期（最长 90 天）。；**`INTERNAL_7D`**：适用于非法定遗忘请求的 7 天内部运维 SLA。；每份授权保留残留或 Legal Hold 延期的 `PolicyException` 必须（MUST）强制校验 `approver_principal_ref != operator_principal_ref`，并具备对 JCS 规范化例外记录的双人独立签名。任何单人或自批 `PolicyException` 均必须（MUST）Fail-Closed 拒绝。
## 5. 规范模块权责矩阵与 Bug-07 六条防回滚并发规则
### 5.1 规范 Owner C/D/E/F/G/H/I 权责矩阵（对齐 `A4-2`、`SEC20-05` 与 Issue `#4247`）
- 下表与 `global-forget-target-inventory-and-completion-evidence.md`（L357–L391）及 `SEC20-05`（`TenFamilyOwnerAlignmentMatrixV1`）单源对齐：孤立 `"Storage"` 已收编至 `Owner G`（任何孤立 `"Storage"` 回执 MUST 以 `ERR_SEC20_05_NON_CANONICAL_OWNER_ROLE` Fail-Closed 拒收），显式纳入 `Owner C`（`FGT_FAM_05`；`Owner A` 负责八方签收治理对等）：
- Owner C | 权威遗忘职责=Agent 集成暂存缓冲、本地缓存与推理边界失效（`FGT_FAM_05`） | 强制完成证据=Agent 缓存/暂存清理 ACK 与推理边界失效证明；Owner D | 权威遗忘职责=权威 `ForgetOperationId` 与单调 `ForgetFenceCursor` 的唯一签发/推进方（`FGT_FAM_01`） | 强制完成证据=不可变围栏引用、代次、抑制线性化回执、`compile_outbox` 交接记录；Owner E | 权威遗忘职责=编译器生产者注册、已准入作业屏障与 `compile_outbox` 处置（`FGT_FAM_02`） | 强制完成证据=`ProducerRegistrationHighWater`、`WorkItemBarrier`、`compile_outbox_disposition`；Owner F | 权威遗忘职责=衍生索引与检索投影清理（`vector_index`、`fts5`，`FGT_FAM_03`） | 强制完成证据=`IndexWatermark`、`vector_index_compaction_receipt`、`fts5_reclamation_receipt`；Owner G | 权威遗忘职责=上下文成员失效、过期投递取消（`FGT_FAM_04`），并承接主库/副本/WAL/缓存/对象/WORM 备份物理擦除与恢复路径对账（`FGT_FAM_08`、`FGT_FAM_09` 执行；收编原孤立 `Storage`） | 强制完成证据=上下文版本/快照/增量失效回执、分介质删除回执、NIST SP 800-88 Rev. 2 处置结果与恢复追平证明；Owner H | 权威遗忘职责=适配器托管区清空/隔离、推理 `kv_cache` 刷新与离线设备宽限窗口（`FGT_FAM_10A`） | 强制完成证据=`kv_cache_flush_receipt`、适配器 ACK、`max_offline_grace_window_ms` 合规/吊销证明；Owner I | 权威遗忘职责=治理、`ProducerDomainInventoryEpoch`、`PolicyException` 双签、备份治理（`FGT_FAM_09` `governance_owner_opt`）、外部审计/吊销（`FGT_FAM_10B`）与独立防回滚控制面（`FGT_FAM_06`/`07`） | 强制完成证据=清单封存、独立见证防回滚检查点、`GlobalCompletionEnvelope_v2` 审计
### 5.2 完整 Bug-07 六条防回滚并发规则
- 下列全部六条 Bug-07 并发规则在中英文版本中 1:1 规范生效（完整补齐 `docs/zh-CN/09-security-governance/forget-retention-backup-and-erasure-policy.md` 此前漏译的 4 条安全条款）：；1. **权责拆分与 D→I 持久锚定确认顺序**：仅 Owner D 可签发并推进单调 `ForgetFence` 代次/游标；Owner I 严禁（MUST NOT）签发、推进、修复或重签 D 的围栏。D 必须先持久提交拒绝围栏，随后必须（MUST）向 I 提交精确的 D 围栏引用、已认证签发者/血缘、租户、分区、目标作用域与目标集摘要。I 在受保护数据库及备份/恢复集之外持久落盘该锚点并返回可归责确认回执；在确认回执核验前，围栏仅作为拒绝指令，严禁（MUST NOT）被任何组件视作允许暴露数据的许可。；2. **统一暴露屏障**：读取、发布、衍生索引重建/物化、上下文/投递与恢复激活在暴露任何受影响数据前，均必须（MUST）校验当前 D 围栏、匹配的 I 持久确认回执以及 I 当前防回滚检查点。；3. **确定性锁键与字典序加锁/逆序释放**：遗忘推进与冲突恢复必须（MUST）按 `(TenantId, PartitionId, ForgetTargetScopeDigest)` 串行化。多目标操作必须（MUST）将规范化元组按字典序排序、严格按升序加锁，并严格按逆序释放已获取锁（包括部分加锁失败时）。；4. **单调 Fencing Token 租约接管**：租约过期或进程崩溃绝不等于完成或安全释放。租约必须（MUST）携带单调递增的 fencing token；发生过期或持有者失联时，旧持有者立即禁止提交或暴露数据，继任者必须（MUST）获取更新的 fencing token、重读 D 与 I 双权威并完成在途作业对账后，方可解除拒绝屏障。；5. **崩溃与恢复后追平证明**：崩溃或恢复后，系统必须（MUST）重放至已核验 D 高水位的全部有效遗忘指令、对账 I 锚点及所有受影响投影，并生成绑定租户/分区/作用域、D 高水位、I 锚点/高水位、已应用操作范围、目标集摘要、投影覆盖、零未决目标、校验者与时间戳的可审计追平证明。；6. **含 I 控制面自身防回滚的 Fail-Closed**：Owner I 必须（MUST）对照独立于 I 控制面数据库及受保护备份集之外的外部独立见证单调检查点核验自身状态。I 本地计数器严禁（MUST NOT）充当独立见证。若无法证明 I 高水位、外部锚点回执、单调连续性或 D→I 确认回执，必须（MUST）拒绝恢复激活，并必须（MUST）保持受影响读取、发布、索引重建与投递处于拒绝状态。
## 6. 可证伪红队与 CI 验收门禁
- 1. **`SEC12-02-G1`（衍生目标完备性门禁）**：CI 校验必须（MUST）断言目标清单显式涵盖全部 7 类强制目标（`compile_outbox`、`kv_cache`、`vector_index`、`fts5`、`offline_replicas`、`telemetry`、`worm_backups`）；缺任一类必须（MUST）FAIL。；2. **`SEC12-02-G2`（Legal Hold 部分完成负向测试）**：给定 100 条遗忘目标且其中 3 条命中有效 Legal Hold，其余 97 条必须（MUST）进入 `erased_subset_digest`，3 条受保全目标必须（MUST）进入 Legal KMS Vault 并计入 `held_subset_digest` 且对常规查询不可见，同时任何单人自批 `PolicyException` 必须（MUST）Fail-Closed 拒绝。；3. **`SEC12-02-G3`（防伪造与非重构审计校验）**：向 `GlobalCompletionEnvelope_v2` 注入无盐 SHA-256 明文摘要、重复 `evidence_nonce` 或非 JCS 规范化编码时，验签器必须（MUST）Fail-Closed 拒绝。；4. **`SEC12-02-G4`（双语 Bug-07 零漏译与权责一致性门禁）**：校验必须（MUST）确认全部 6 条 Bug-07 防回滚并发规则在中英文版本中完整存在、中文镜像零未译英文正文残留、frontmatter `Normative` 与正文状态一致，且全仓 E/F/G/I 权责矩阵统一。
## 7. 规范性外部标准与法规参考
- 欧盟 GDPR 条例 (EU) 2016/679 第 17 条（被遗忘权/擦除权）与第 12(3) 条；英国 ICO 被遗忘权指南（"Beyond Use"）；NIST SP 800-88 Rev. 2（2025-09），介质净化指南；ISO/IEC 27701:2025 控制项 A.3.24（信息备份与擦除对账）；加州 CCPA / CPRA 法案（§ 1798.105）与 11 CCR § 7022；美国联邦民事诉讼规则（FRCP）Rule 37(e)（Legal Hold）
