---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Owner I (global inventory and completion policy) with Owner A (architecture co-signature); local evidence remains with Owners D/E/F/G/H and joint storage execution under G/D/I"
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
        - "Issue #3499 / SEC17-04; implementation contract proposal only"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Architecture contract and executable specification tests; no runtime implementation, Owner ratification or production conformance is claimed."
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
    normative_status: Normative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: "09-security-governance/global-forget-inventory-completeness-and-cross-owner-evidence-contract.md"
    en: "docs/en/09-security-governance/global-forget-inventory-completeness-and-cross-owner-evidence-contract.md"
    zh-CN: null
---

- 源版本：`c95fba4b7909b6747feaeecf99d7e11bb10bec35`
# SEC17-04 — 全局遗忘清单完备性、影子消费者隔离与六域证据契约

- **Issue / 阻断项：** #3499；本契约补齐 `INT-P0-03` 的架构定义，但只有在各 Owner 独立验收并审查实现证据后才能关闭。
- **权威边界：** Owner I 负责全局清单、完备性判定和全局完成决策；Owner A 对清单契约联合签名。Owner D 仍是 `ForgetFence` 的唯一签发与推进者；Owner E/F/G/H 分别提供本地执行证据。规范存储耐久性、压缩和冷/备份执行由 Owner G + D + I 联合提供证据。不存在第十个 Storage Owner。
- **状态：** 候选契约；不宣称运行时实现、Owner 批准或生产符合性。
- **关联：** `global-forget-target-inventory-and-completion-evidence.md`；`../03-memory-brain/forget-fence-operation-and-publication-gate.md`；`forget-anti-rollback-recovery-addendum.md`；不变量 I-05、I-13、I-20、I-23、I-24。不新增 I-25。

## 1. 范围与权威边界

本契约封堵三类假绿路径：(1) D 本地注册表完整，但 I 全局清单遗漏可派生目标；(2) 未注册影子消费者仍可读取、订阅、导出、重放或恢复受保护内容；(3) 缺少六份一致且可归责的域证据载荷却宣称全局完成。

清单必须由 **Owner I 与 Owner A 联合签名**，任一方签名均不能替代另一方。I 负责全局目标枚举、清单版本、对账和完成判定。A 提供架构联合签名，并验证封闭世界范围覆盖所有相关系统边界。D 负责规范 ForgetOperation/Fence 及其本地生产者账本。E、F、G、H 分别负责各自执行边界的证据。物理存储执行只是一个角色而非 Owner：规范耐久性、压缩和冷/备份证据由 G（存储/上下文）、D（规范 Fence 与血缘）和 I（全局保留、Witness 与完成策略）共同负责。

## 2. GlobalProducerAndRecipientInventoryRegistry

该注册表是不可变、带版本的封闭世界声明，列出所有可能创建、转换、保留、复制、服务、应用、恢复或披露可遗忘目标及其派生物的生产者、接收方、消费者、导出器、重放源、恢复源、缓存、派生索引、上下文投影、适配器和持久化层。

必需信封字段：

- `registry_id`、严格递增正整数 `target_inventory_version`、`previous_registry_digest`（仅创世版本可为 null）、`issued_at`、有限的 `expires_at` 和 `registry_status`；
- `inventory_manifest_digest` = 对 RFC 8785 JCS 规范化清单字节计算的 SHA-256；`d_registry_digest` 与 `i_global_inventory_digest` 必须独立从各自权威来源计算，不接受调用方自报值；
- `targets[]`：稳定 `caller_inventory_target_id`、Owner 域、目标类别、生产者/消费者/接收方角色、能力集、Scope 覆盖、生命周期状态、注册证据及明确的血缘/派生边；
- `ReconciliationProof`：两份源快照、两侧源水位、规范化集合摘要、集合差、属性不匹配和联合签名检查结果；
- 两个不同签名均覆盖完全相同的规范载荷摘要：Owner I 和 Owner A。签名身份、密钥状态、算法策略、有效期和撤销状态均按既有授权契约验证。

令 `P_I` 为 I 全局清单中活跃与排空目标 ID 集合，`P_D` 为 D 权威本地注册表中对应的生产者/接收方 ID 集合。对账公式为：

- `delta_missing_in_d = P_I \ P_D`；
- `delta_unattested_in_i = P_D \ P_I`；
- `delta_attribute_mismatch = {id | Owner、角色、Scope、能力、血缘或生命周期属性不一致}`。

仅当三个集合均为空、两份源快照均为最新且可读、两份签名均有效并绑定同一清单摘要、版本严格大于上次接受版本时，注册表才算完备。缺失、陈旧、不可读、格式错误或无法验证的输入绝不等价于空集合。

**失败封闭转换：** 任一集合差非空、签名无效/缺失、源快照陈旧、版本回滚、摘要不匹配或比较结果不确定，都必须同时将 D 发布/准入门禁和 I 全局协调器置为 `BLOCKED_REGISTRY_INCOMPLETE`。已知目标仍须保持抑制；不得从部分对账推导完成或发布许可。恢复必须使用新的联合签名版本、完整重新枚举和成功对账。本地单方修复不能解除全局阻断。

## 3. ShadowConsumerDetectionAndQuarantineRule

每个生产者、消费者、导出器、重放工作器、恢复路径、缓存预热器和快照读取器，在接收受保护字节或可用订阅前必须提供以下三个准入钉选值：

1. `caller_inventory_target_id`，且解析为活跃注册目标；
2. `registry_version_pin`，必须等于当前已接受注册表版本；
3. `registry_manifest_digest_pin`，必须等于已接受清单摘要。

缺失、未知、退役、`DECOMMISSIONED_VERIFIED`、版本过期、摘要错误、Scope 不匹配或能力不匹配的身份，均以 `ERR_UNREGISTERED_FORGET_TARGET` 拒绝。拒绝必须发生在披露载荷、签发租约、队列准入、订阅激活或导出之前。禁止兼容默认值、缓存 ALLOW、推断身份或回退注册表。

运行时发现影子连接或未钉选数据路径时，立即撤销能力租约、终止连接/数据流，并隔离重叠的 `scope_id`。受影响 Forget 操作不得转为 `COMPLETE`；该 Scope 已发出的完成证明必须被取代并重新打开。重新准入要求：(a) 新联合签名版本下完成注册；(b) 完整目标/血缘重扫；(c) 受影响 Scope 的新鲜证据；或者由可独立验证的零残留证明确认该路径已永久移除。发现或隔离本身不构成擦除证明。

## 4. SixOwnerForgetConformanceEvidenceMatrix

六份 DSSE 载荷必须绑定完全相同的四元组 `(forget_operation_id, target_inventory_version, forget_fence_generation, scope_id)`，并绑定同一 `inventory_manifest_digest`。每份载荷还必须包含 `covered_target_ids`、证据 Schema/版本、生产 Owner 身份、签名身份、签发/过期边界、证据引用和载荷摘要。所有 `covered_target_ids` 的并集必须精确等于该操作 Scope 中当前注册表的活跃加排空目标集合；缺失、额外、仅退役覆盖或存在歧义的重复覆盖均不得接受。

| 证据域 | 负责 Owner | 必需机器可验载荷字段 |
|---|---|---|
| D — Memory Brain / Governance / ForgetFence | D | `d_registry_digest`；`fence_publication_seq`；`acked_producer_count`；`dlq_residual_count == 0`；`wal_tombstone_lsn`；D 签发 Fence 回执及精确覆盖 ID |
| E — Memory Compiler | E | `compiler_pipeline_ids[]`；`inflight_compile_fence_gen >= forget_fence_generation`；`candidate_staging_residual_count == 0`；`lineage_tombstone_propagated == true`（I-05） |
| F — Memory Runtime | F | `index_shard_ids[]`；`working_set_cache_invalidation_epoch`；`post_fence_query_probe_hits == 0`；`tombstone_filter_watermark >= forget_fence_generation` |
| G — Storage / Context | G | `context_store_partitions[]`；`replay_buffer_cutoff_generation >= forget_fence_generation`；`derived_context_residual_count == 0`；`policy_boundary_enforcement_digest` |
| H — BMCP Protocol / Integration | H | `notified_adapter_and_recipient_ids[]`；`bmcp_forget_ack_digests[]`；`downstream_export_pause_fence_gen >= forget_fence_generation` |
| Storage 执行证据（不是第七个域或 Owner） | G + D + I 联合负责 | `sanitization_method`（`CRYPTO_ERASE`、`COMPACTION_PURGE` 或 `PHYSICAL_DESTROY`）；适用时提供 `crypto_shred_key_ids[]`；`compaction_watermark_lsn >= wal_tombstone_lsn`；`backup_tier_retention_fence_gen`；`verification_mode`；可归责的 G/D/I 联合证据 |

原有 `G` 行更正为 **Owner G — Storage / Context**，而非治理/策略；治理/策略边界归 Owner I。原有 `Storage Owner` 行废止：Storage 是由 G/D/I 联合治理的物理执行/证据角色，不是第十个 Owner。六域矩阵包含 D/E/F/G/H 五个执行域以及单独标示的 Storage 执行证据载荷；Storage 载荷作为第六份证据域，不增加新的权威主体。

Storage 验证必须标明实际执行的方法及覆盖的 Scope/层级。`CRYPTO_ERASE` 必须提供密钥销毁及密钥到数据覆盖证明；`COMPACTION_PURGE` 必须提供压缩水位和残留扫描；`PHYSICAL_DESTROY` 必须提供可归责的介质保管/销毁证据。`backup_tier_retention_fence_gen` 必须证明每个备份层均已 Fence 或隔离；保留期限未知/无界或层级未验证时保持待处理。不能仅因配置了某种擦除方法就声称其已执行。

## 5. 全局完成谓词与重放防护

仅当同一精确操作/Scope 同时满足以下全部条件时，`GlobalForgetStatus = COMPLETE` 才允许成立：

- 当前注册表已由 I/A 联合签名、版本单调、未过期，且三个对账差集均为空；
- D Fence 当前且有效，D 生产者屏障不存在未解决工作或 DLQ 残留；
- 六份域载荷全部存在，签名有效、Schema 有效，并绑定同一四元组和清单摘要；
- 覆盖目标并集精确等于活跃加排空目标集合；
- 每个数值水位只在自身类型命名空间内比较，并达到对应 Fence/LSN 下界；
- 所有残留计数和查询探测均为零；接收方 ACK、上下文失效、备份层控制和存储验证均有证据；
- 不存在影子消费者、未注册路径、活跃租约、未解决例外或过期 PermissionEpoch 可重新引入或披露目标。

任一域缺失、仅 5/6 回执、Storage 联合证据无效、代次混用、旧清单版本、不同 `scope_id`、重复目标覆盖冲突、摘要不匹配、签名失败、证据陈旧/过期、Schema 必需字段未知、残留非零或检查不确定，都必须保持非 COMPLETE（清单故障通常为 `BLOCKED_REGISTRY_INCOMPLETE`，清理/证据故障为 `TargetCleanupPending`）。绝不允许仅凭回执数量推断 `COMPLETE`。

重放防护要求四元组精确相等，而不是数值接近：来自 `forget_fence_generation - 1`、旧 `target_inventory_version`、其他 operation ID 或其他 Scope 的回执必须拒绝。`ForgetFenceGeneration`、注册表版本、`PermissionEpoch`、LSN 和域内水位是不同的类型命名空间；不得把它们作为可互换整数比较或转换。目标集变化必须产生新清单版本并重新打开操作。

## 6. 对抗性验收门禁

| 门禁 | 对抗性夹具 | 必须结果 |
|---|---|---|
| `GATE-SEC17-04-01` D/I 漂移 | 分别注入非空 `delta_unattested_in_i` 和 `delta_missing_in_d` | D 与 I 两侧门禁均进入 `BLOCKED_REGISTRY_INCOMPLETE`；禁止发布/完成 |
| `GATE-SEC17-04-02` 双签与单调版本 | 删除 I 或 A 任一签名，再重放较低 `target_inventory_version` | 拒绝并保留上次接受版本；两侧失败封闭 |
| `GATE-SEC17-04-03` 影子消费者 | 使用未知 ID、退役 ID、过期/错误摘要钉选尝试准入 | 在读取字节/租约/订阅前拒绝；返回 `ERR_UNREGISTERED_FORGET_TARGET`；告警并隔离 Scope |
| `GATE-SEC17-04-04` 六域完备性 | 逐一省略每个证据域；再省略 G/D/I Storage 联合证据 | `GlobalForgetStatus` 绝不转为 `COMPLETE` |
| `GATE-SEC17-04-05` 重放与 Scope 绑定 | 混入旧 Fence 代次、旧清单版本、其他 operation 或其他 `scope_id` | 所有混合回执均拒绝；维持待处理/阻断态（I-13、I-20） |
| `GATE-SEC17-04-06` Owner 映射与双语对等 | 注入第十个 Owner、将 G 映射为治理，或删除 EN/ZH 对应文件 | 拒绝；仅允许 Owner A–I；I-23/I-24 对等门禁失败 |

`tests/test_sec17_04_global_forget_contract.py` 中的 pytest 套件是可执行结构契约：验证规范文本包含每条门禁、精确 Owner 边界、必需字段和失败封闭谓词。它不模拟密码学，也不宣称生产执行。阻断项关闭前，各 Owner 还必须独立验证真实签名、准入顺序、存储擦除和竞态行为。

## 7. 外部标准对标与非声明

本契约将以下一手框架作为设计参考，不声称获得认证，也不构成法律意见：

- [NIST Privacy Framework 1.1（NIST.CSWP.40）](https://nvlpubs.nist.gov/nistpubs/CSWP/NIST.CSWP.40.pdf)及其 [v1.1 Core](https://www.nist.gov/document/privacy-framework-11-core-pdf)：生态系统/系统/角色清单与可审计治理义务，为封闭世界注册表和对账证明提供设计依据。
- [GDPR 第 17(2) 与第 19 条](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:02016R0679-20160504)、[CJEU C-129/21](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:62021CC0129)及 [英国 ICO 擦除权指南](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/individual-rights/individual-rights/right-to-erasure/)：下游接收方传播，以及备份/派生系统处理证据，为目标覆盖和完成证据提供设计依据。
- [NIST SP 800-88 Rev. 2（2025 年 9 月）](https://csrc.nist.gov/pubs/sp/800/88/r2/final)：清理方法、验证模式和可审计介质清理证据，为联合 Storage 执行载荷提供设计依据。
- [SLSA v1.0 Provenance](https://slsa.dev/spec/v1.0/provenance)与 [in-toto Link Predicate](https://github.com/in-toto/attestation/blob/main/spec/predicates/link.md)：封闭世界证明和失败封闭解析原则，为精确目标覆盖、载荷绑定及拒绝缺失/不确定证据提供设计依据。

这些参考不表示框架强制要求本契约的精确 Schema、不表示仓库已获认证，也不表示某项清理操作已经执行。适用性和法律解释仍须由负责的治理及法律审查确认。

## 8. 跨文档权威关系与关闭边界

本契约细化但不取代 `global-forget-target-inventory-and-completion-evidence.md`（I 全局清单与完成判定）或 `forget-fence-operation-and-publication-gate.md`（D 本地 Fence、注册和发布）。前者原有 G/Storage 签署行由本矩阵更正。后者必须将全局清单不完备和影子消费者发现视为发布阻断，同时保留 D 为唯一 Fence 签发者。`forget-anti-rollback-recovery-addendum.md` 继续规范 I 独立反回滚 Witness 和恢复裁决。

本契约关闭 `INT-P0-03` 的**架构定义缺口**。运行时实现/符合性仍为 **OPEN**，直至 Owner A、D、E、F、G、H、I 分别接受各自义务且所需执行证据完成审查。本文不伪造批准、运行时证据或发布授权。
