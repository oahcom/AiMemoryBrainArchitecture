---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: "09-security-governance/global-forget-inventory-completeness-and-cross-owner-evidence-contract.md"
    en: "docs/en/09-security-governance/global-forget-inventory-completeness-and-cross-owner-evidence-contract.md"
    zh-CN: null
---

# 全局遗忘清单完备性、影子消费者隔离与六域跨 Owner 符合性证据契约（SEC17-04）

- 源规范：[规范性原文](../../../09-security-governance/global-forget-inventory-completeness-and-cross-owner-evidence-contract.md)
- 源版本：c6f75968e2781393eb4f44fc2c8ca92f463f23e7
- 对应英文：[Global Forget Inventory Completeness, Shadow Consumer Isolation, and Six-Owner Conformance Evidence Contract](../../en/09-security-governance/global-forget-inventory-completeness-and-cross-owner-evidence-contract.md)

- **范围与非声明**：针对 Issue `#3499`（`SEC17-04`，闭合 `INT-P0-03` 与六域 `Cross-Module Interface Mapping & Sign-off Matrix` 证据缺口，基线 `release/2026-12-10`）的候选纯架构规范（`Draft`）。严格锚定既有不变量 `I-05`、`I-13`、`I-20`、`I-23` 与 `I-24`，不得（MUST NOT）在 `I-24` 之外引入新不变量编号。本规范不修改 `crates/**` 或 CI 脚本，亦不宣称已获 Owner 批准或已部署运行期强制实现。
- **权威 Owner 边界（严格限定 A–I）**：主责 `Owner I`（Security Governance），联合签名 `Owner A`（System Architecture），协审 `Owner C`（Agent Integration，`FGT_FAM_05`）、`Owner D`（Memory Brain）、`Owner E`（Memory Compiler）、`Owner F`（Memory Runtime）、`Owner G`（Storage/Context，`FGT_FAM_09`）与 `Owner H`（BMCP Protocol）。与 `SEC20-05` 对齐，实现与治理记录不得（MUST NOT）虚构第 10 个独立 `Storage` Owner；持久化/备份/冷备清理（`FGT_FAM_09`）统一归属 `Owner G` 并由 `Owner I` 治理。
- **零重叠边界**：不重复 `SR20-01`（`Owner D` 本地 10 态 `ProducerWork` DLQ）或 PR `#3465`（外层 7 域 DSSE 信封）。本契约定义 D/I 封闭世界清单对账、影子消费者准入隔离及填充在 DSSE 信封内的六域符合性证据载荷。

## 1. 标准对标与审计锚点

- **审计锚点**：闭合 `09-security-governance/global-forget-target-inventory-and-completion-evidence.md` 中的 `CANDIDATE` / `INT-P0-03 OPEN` 及 `Cross-Module Interface Mapping & Sign-off Matrix`（`PENDING | REQUIRED`，同时勘误 `G` 与 `Storage` 行的权威 Owner 归属漂移），并为 `03-memory-brain/forget-fence-operation-and-publication-gate.md`（§3.3 InstallForgetFence、§8 E / Storage / I interface mapping、§10 Decision status and unresolved owners、§7 D / E / Storage OPEN Decision Register）的 `BLOCKED_REGISTRY_INCOMPLETE` 建立确定性集合对账公式。本 PR 已同步补齐对上述两份既有文件的最小 Stage-2 回链。
- **外部一手标准**：对齐 NIST Privacy Framework 1.1（`ID.IM-P1..P8` 数据生态全量清单、`GV.DE-P4` 可验证审计）、GDPR Art. 17(2) & Art. 19（CJEU C-129/21）与 UK ICO Right to Erasure（向下游接收方传播擦除并留存备份/派生证据）、NIST SP 800-88 Rev. 2（2025 年 9 月密码学擦除与验证）及 SLSA v1.0 Provenance / in-toto Attestation（封闭世界完备性与单调失败封闭解析）。

## 2. 封闭世界清单注册表（`GlobalProducerAndRecipientInventoryRegistry`）

- **双签权威**：每份清单快照必须（MUST）同时携带 `Owner I` 与 `Owner A` 的有效签名。单方签名、缺失签名或非单调的 `target_inventory_version` 必须（MUST）失败封闭拒绝，且不得（MUST NOT）激活。
- **必填字段**：`target_inventory_version`（严格单调 `u64`）、`inventory_manifest_digest`（RFC 8785 JCS SHA-256）、`d_registry_digest`、`i_global_inventory_digest`、`targets[]`（绑定 `target_id`、`target_role in {PRODUCER, DERIVED_STORE, EXTERNAL_RECIPIENT}`、`owner_id in {A..I}`、`state in {ACTIVE, DRAINING, DECOMMISSIONED_VERIFIED}`、`scope_capability`）及 `ReconciliationProof`。
- **确定性集合差对账**：令 $P_I = \{t \in \text{Owner I 活跃/排空目标} \mid t.\text{target\_role} = \text{PRODUCER}\}$ 为 `Owner I` 全局清单中的生产者子集（显式排除由 `Owner H` 向下游传播擦除的 `EXTERNAL_RECIPIENT` 合法外部接收方），$P_D$ 为 `Owner D` 注册的生产者集。计算 $\Delta_{\text{missing\_in\_d}} = P_I \setminus P_D$ 与 $\Delta_{\text{unattested\_in\_i}} = P_D \setminus P_I$。若任一集合差非空或目标属性失配，`Owner D` 发布门禁与 `Owner I` 全局协调器必须（MUST）立即同时转入失败封闭状态 `BLOCKED_REGISTRY_INCOMPLETE`。缺失字段绝不可（MUST NOT）将 `DENY` 放宽为 `ALLOW`。

## 3. 影子消费者准入与隔离规则（`ShadowConsumerDetectionAndQuarantineRule`）

- **强制准入钉选**：每个订阅规范流或读取快照的生产者、派生索引、消费者或导出器必须（MUST）携带 `caller_inventory_target_id`、`registry_version_pin` 与 `registry_manifest_digest_pin`。
- **失败封闭拒绝**：未注册、处于 `DECOMMISSIONED_VERIFIED` 状态或版本/摘要钉选失配的调用方，准入层必须（MUST）以 `ERR_UNREGISTERED_FORGET_TARGET` 失败封闭拒绝，并触发影子消费者安全告警。
- **运行期隔离**：运行期检测到未授权影子消费者时，控制面必须（MUST）立即吊销其能力租约，并冻结所有重叠 `scope_id` 的 `GlobalForgetStatus` 完成态，直至目标补登重扫或完成零残留密码学认证。

## 4. 六域跨 Owner 符合性证据矩阵（`SixOwnerForgetConformanceEvidenceMatrix`）

全部 6 份 DSSE 证据载荷必须（MUST）绑定同一四元组 `(forget_operation_id, target_inventory_version, forget_fence_generation, scope_id)`，且 6 份载荷的 `covered_target_ids` 并集必须（MUST）精确等于当前 `target_inventory_version` 中的活跃与排空目标集。缺失任一域载荷或联合签名必须（MUST）阻止 `GlobalForgetStatus` 转为 `COMPLETE`。

| 域（Domain） | 权威 Owner 归属 | 机器可验强制证据字段 |
|---|---|---|
| **D（Memory Brain / ForgetFence）** | `Owner D` | `d_registry_digest`、`fence_publication_seq`、`acked_producer_count`、`dlq_residual_count == 0`、`tombstone_commit_watermark` |
| **E（Memory Compiler）** | `Owner E` | `compiler_pipeline_ids[]`、`inflight_compile_fence_gen >= forget_fence_generation`、`candidate_staging_residual_count == 0`、`lineage_tombstone_propagated == true`（`I-05`） |
| **F（Memory Runtime）** | `Owner F` | `index_shard_ids[]`、`working_set_cache_invalidation_epoch`、`post_fence_query_probe_hits == 0`、`tombstone_filter_watermark >= forget_fence_generation` |
| **C（Agent Integration — `FGT_FAM_05`）** | `Owner C` | `agent_runtime_session_ids[]`、`managed_region_fence_gen >= forget_fence_generation`、`staged_context_residual_count == 0`、`adapter_delivery_cancel_digest` |
| **G（Storage / Context / 持久化 — `FGT_FAM_09`）** | `Owner G`（与 `Owner I` 协同治理；独立 `Storage` 行按 `SEC20-05` 退役） | `context_store_partitions[]`、`replay_buffer_cutoff_generation >= forget_fence_generation`、`derived_context_residual_count == 0`、`policy_boundary_enforcement_digest`、`sanitization_method`（`CRYPTO_ERASE \| COMPACTION_PURGE \| PHYSICAL_DESTROY`，对齐 NIST SP 800-88r2）、`crypto_shred_key_ids[]`、`compaction_purge_watermark >= tombstone_commit_watermark`、`backup_tier_retention_fence_gen`、`verification_mode` |
| **H（BMCP Protocol / Integration）** | `Owner H` | `notified_adapter_and_recipient_ids[]`、`bmcp_forget_ack_digests[]`、`downstream_export_pause_fence_gen >= forget_fence_generation` |

## 5. 六条可证伪红队 CI 与符合性门禁

1. **`GATE-SEC17-04-01`（D/I 清单漂移阻断）**：分别注入 $\Delta_{\text{unattested\_in\_i}} \neq \emptyset$ 与 $\Delta_{\text{missing\_in\_d}} \neq \emptyset$，`Owner D` 与 `Owner I` 门禁必须（MUST）在 100% 用例中转入 `BLOCKED_REGISTRY_INCOMPLETE`。
2. **`GATE-SEC17-04-02`（双签与单调版本校验）**：提交单 Owner 签名清单或回滚 `target_inventory_version`，准入层必须（MUST）100% 失败封闭拒绝。
3. **`GATE-SEC17-04-03`（影子消费者零放行）**：以未注册 ID、`DECOMMISSIONED_VERIFIED` ID 或过期 `registry_version_pin` 尝试读快照/订阅流，准入层必须（MUST）拒绝并返回 `ERR_UNREGISTERED_FORGET_TARGET` 且触发影子告警。
4. **`GATE-SEC17-04-04`（6/6 Owner 域回执完备性）**：提交 5/6 活跃 Owner 域回执（按 `SEC20-05` 为 `C, D, E, F, G, H`，缺任一 Owner 域或缺失 `Owner G` 与 `Owner I` 治理的 `FGT_FAM_09` 持久化/清理证据），`GlobalForgetStatus` 不得（MUST NOT）转为 `COMPLETE`。
5. **`GATE-SEC17-04-05`（跨代次与跨 Scope 回执重放拦截）**：在回执中混入 `forget_fence_generation - 1`、旧 `target_inventory_version` 或不同 `scope_id`，校验必须（MUST）拒绝并维持未完成态（`I-13`/`I-20`）。
6. **`GATE-SEC17-04-06`（权威 Owner A–I 合规与双语对等）**：校验所有 Owner 引用严格落在 `{A..I}`（零第 10 Owner），且主文档与 `docs/{en,zh-CN}/` 保持 1-to-1 结构与 RFC 2119 对等（`I-23`/`I-24`）。
