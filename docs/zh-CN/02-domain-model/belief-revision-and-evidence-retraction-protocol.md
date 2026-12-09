---
document_metadata:
  domain: domain-model
  role: design-specification
  steward: NOT_ASSIGNED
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
      last_verified_date: "2026-12-09"
      last_verification_note: "Issue #3148 Phase 2+ 纯架构中文镜像初稿，待 Owner B/D 审查。"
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
    canonical_scope: "Phase 2+ 形式化信仰修正（AGM/ATMS）与证据撤回三段式零泄漏协议中文镜像。"
    canonical_scope_id: "domain-model/belief-revision-and-evidence-retraction-protocol-zh-cn"
    canonical_scope_keywords:
      - belief-revision
      - evidence-retraction
      - provenance-semirings
      - grade-evidence-levels
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/belief-revision-and-evidence-retraction-protocol.md"
    en: "docs/en/02-domain-model/belief-revision-and-evidence-retraction-protocol.md"
    zh-CN: null
---
# 形式化信仰修正与证据撤回三段式零泄漏协议

- 文档 ID：DOMAIN-BELIEF-REVISION-001
- 版本：0.1
- 源规范：[规范性原文](../../../02-domain-model/belief-revision-and-evidence-retraction-protocol.md)
- 源版本：e8105b76c9d27fb17b1e915648c9d9efa8bf1e5f
- 对应英文：[Belief Revision and Evidence Retraction Protocol](../../en/02-domain-model/belief-revision-and-evidence-retraction-protocol.md)
- 状态：Draft（Phase 2+ / 研究储备；Issue #3148）
- Owner：Memory Domain Model（Owner B），协同 Memory Brain（Owner D）

## 1. 目的、范围与阶段边界
本规范解决 `#3141` 暴露的 `phase-1-domain-model-freeze.md`（要求原子撤回提交）与 `core-entities.md` §8（单事务不级联）之间的根本张力。跨分区强同步长锁会引发死锁风险，而普通异步队列会在传播窗口期泄漏过期推论（分布式 Zanzibar New Enemy Problem）。
本协议严格定性为 **Phase 2+ / 研究储备**，不纳入 Phase 1 Local-first 必选收口范围。任何实现不得将本领域契约绑定至具体运行时 crate（`crates/**`）、`turmoil` 或 FUSE 机制。`03-memory-brain` 的跨层运行时执行引用这些不变量，且不改变 Phase 1 契约。

## 2. 理论基线与 GRADE 证据等级
- **MemTX（`arXiv:2607.23929`）**：`Causally-stable-read` 隔离级与全局不变量 G3（不存在祖先已撤销但自身仍处于 `committed` 或 `action-safe` 的可达状态）。
- **ATMS + Provenance Semirings + StateGraph/DASR（`arXiv:2611.02912`）**：析取最小根支撑环境 `(e1 ⊗ e2) ⊕ e3` 保护由存活替代路径支撑的结论免于过度坍塌。
- **Nous（`arXiv:2606.22030`）+ MemLineage（`arXiv:2605.14421`）**：来源封顶贝叶斯更新 `r_eff = min(provenance_cap(channel), content_epistemic(text))` 与污点上限传递，防止低信源洪水覆盖与摘要洗白。
- **TOKI（`arXiv:2606.06240`）+ DCM（`arXiv:2611.40585`）**：时序先于权威，同级冲突强制置 `QUARANTINED`（排除静默 LWW）并写双行审计，只读派生证书探针用于检测外部世界静默漂移。
- **GRADE 证据等级（Owner B 拍板）**：每条证据记录与派生节点均携带封闭四级枚举 `HIGH | MODERATE | LOW | INSUFFICIENT` 中的 GRADE 等级。撤回重算必须将派生节点的 GRADE 等级下调至存活 `support_envs` 与 `effective_trust_cap` 所能支撑的最高等级。

## 3. 三段式零泄漏撤回协议
1. **阶段一 — 源提交（单分区 O(1) 短事务）**：封口 `E.tx_end = now` 并将 `E.status` 迁移至 `REVOKED` 或 `SUPERSEDED`；该提交必须原子递增租户 `global_revocation_epoch`、写入 `RevocationRegistry` 并产出事务 Outbox `RetractEvent`。阶段一不得物理删除 `E`、在事务内遍历下游派生图或调用 LLM。
2. **阶段二 — 读时血缘围栏（零过期推论泄漏）**：每次读请求必须锚定 `read_epoch = max(client_zookie_epoch, global_revocation_epoch)`。对于任意满足 `verified_at_epoch < read_epoch` 的派生节点，读路径必须在内存中以 O(1) 校验 `support_envs ∩ RevocationRegistry`：若全部析取环境均失效则硬抑制（`SUPPRESSED`）；若部分支撑存活则懒惰重算后验信念、`effective_trust_cap` 与 GRADE 等级（`HIGH | MODERATE | LOW | INSUFFICIENT`）。在任何不可逆外部工具调用前，调用方必须同时通过 MemTX Action Gate 与 DCM 蕴涵守卫。
3. **阶段三 — 后台异步收缩（单调格序幂等收敛）**：工作进程按节点类型消费 `RetractEvent`——对 Fact 执行核收缩，将 Summary 与 Profile 置为 `QUARANTINED` 等待重建，对已执行动作触发补偿或写入泄漏审计日志。收敛过程必须单调推进 `verified_at_epoch`，且在同级冲突时不得应用静默 LWW。

**Phase 2+ 契约映射说明**：阶段一源证据撤回显式锚定至 `core-entities.md` 中的 `Evidence.availability_state = RETRACTED`，其中 `REVOKED` 与 `SUPERSEDED` 为区分撤销/替代语义的协议逻辑别名。`SUPPRESSED` 与 `QUARANTINED` 属于 Phase 2+ 读时抑制与异步重建隔离态，不得替代 `phase-1-domain-model-freeze.md` 中已冻结的 Fact 聚合四态（`ACTIVE | UNSUPPORTED | REASSESSMENT_REQUIRED | INVALIDATED`）。

## 4. 六条可机检核心不变量
| 编号 | 不变量 | 规范性要求 |
|---|---|---|
| INV-BR-01 | 零过期推论可见性（MemTX G3） | `committed` 或 `action-safe` 读取状态不得暴露所有根支撑环境均含已撤销祖先的节点。 |
| INV-BR-02 | 双时态非破坏性 | 撤回必须封口 `tx_end` 并保留 `valid_from`/`valid_to` 审计历史；不得物理删除已撤回记录。 |
| INV-BR-03 | Hansson 替代支撑存活 | 撤回 `(e1 ⊗ e2) ⊕ e3` 中的冗余分支不得导致由独立存活环境支撑的结论坍塌。 |
| INV-BR-04 | 来源封顶反洗白传递 | 派生权重必须遵守 `r_eff = min(provenance_cap(channel), content_epistemic(text))`，传递最小 `effective_trust_cap` 并重定级至 `HIGH | MODERATE | LOW | INSUFFICIENT`。 |
| INV-BR-05 | 单调格序幂等收敛 | 异步收缩必须在重复或乱序投递下保持幂等，同级冲突强制置 `QUARANTINED` 并记录双行审计。 |
| INV-BR-06 | 不可逆动作前置门禁 | 不可逆外部工具执行在派发前必须通过 MemTX Action Gate 与 DCM 只读派生证书探针。 |

## 5. 关联单据
- 上级伞单：`#1865`、`#1866`、`#1867`。
- 强关联单据：`#3141`、`#3103`。
