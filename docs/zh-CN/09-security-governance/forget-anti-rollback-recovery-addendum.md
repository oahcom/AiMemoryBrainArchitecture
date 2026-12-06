---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance（信息性伴生文件；D Owner 保留 Fence 逻辑权威；Storage/Consistency Owner 负责物理持久化及备份/恢复）"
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

目标模型区分 namespace、规范 Memory、规范 MemoryVersion 及传递派生 lineage。目标标识符 MUST 具有类型和作用域；较宽目标覆盖其受治理后代，而较窄目标不得被静默扩大。

| 目标或条件 | 必需解释 / 协议 | 规范结果 |
|---|---|---|
| Namespace 目标 | 标识精确 namespace 及其受治理 Memory、版本和派生后代 | Fence 适用于该 namespace 中所有受治理对象；namespace 内 Storage 标记不具有权威性 |
| Memory 目标 | 在所属 namespace 中标识一个规范 Memory，包括其所有规范版本和受治理派生物 | 覆盖该 Memory 的所有版本及传递派生物 |
| MemoryVersion 目标 | 在规范 Memory 身份下标识一个规范 MemoryVersion | 覆盖选定版本及其全部派生物；不得隐式选中兄弟版本 |
| 传递 lineage 目标 | 从选定 namespace、Memory 或 Version 沿所有受治理派生边追踪依赖工件、引用、索引、缓存和物化副本 | lineage 不完整、成环、有歧义或不可用时，完成/读取资格必须 FAIL-CLOSED |
| D Fence 状态、generation 或 cursor/snapshot | 读取当前 D 权威状态，并将决策/游标绑定到其 namespace、目标、generation 和 snapshot 位置 | 只有 D 决定逻辑抑制与游标资格；Storage 投影可重建、可丢弃 |
| D snapshot 不可用、过期、损坏、不完整或与请求目标不一致 | 不得从本地 Storage 行、缓存、副本或旧 snapshot 推断当前状态 | DENY 受保护读取和游标推进；从 D 刷新/协调后方可恢复 |
| 跨 owner 执行 | 先持久化建立 D fence；向每个 owner 传播目标/generation；各 owner 在确认前抑制读取并使受治理派生物失效；协调缺口和迟到目标 | 协议顺序必须先建立 fence；缺失、过期或矛盾的 owner 证据阻止完成 |
| Restore 或 replay 遇到先前已 Forget 内容 | 隔离恢复数据；加载当前独立 D Forget ledger 和当前授权/撤销状态；在服务、索引、交付或推理前重新应用抑制并协调所有派生目标 | Restore MUST NOT 复活或披露已 Forget 内容；存在不确定性时数据持续隔离 |

Storage 投影只有从 D 的权威、当前且可验证状态重建，才符合可重建要求。重建 MUST 保留 D 目标身份、generation、namespace 和 lineage 覆盖范围。投影丢失或损坏可以降低可用性，但 MUST NOT 削弱抑制；除非 D 证明旧 snapshot 仍为当前状态，否则禁止从旧 snapshot 重建。

### 独立防回滚见证与恢复校验

D 仍是 ForgetOperation 身份、ForgetFence 状态、generation、cursor/snapshot 语义及规范抑制的唯一逻辑权威。本节定义的独立防回滚见证仅用于证明状态新鲜度和检测回滚。它 MUST NOT 签发、解释、推进、替代或覆盖任何 D ForgetOperation 或 ForgetFence，也 MUST NOT 成为第二个逻辑 Fence 权威。

Storage/Consistency 对物理持久化和备份/恢复保管负责。Storage/Consistency Owner MUST 确保在 D Fence 数据库之外、并且在所有能够回滚该数据库的备份、恢复、管理和故障域之外，维护可信、经过认证且单调推进的防回滚见证。该见证 MUST 将不可递减的 high-water mark 绑定到 D authority/ledger 身份、namespace 或 partition 身份、最高已提交 Fence generation 或 sequence、checkpoint 标识符，以及对应 D 权威 checkpoint 的密码学摘要。仅存储在 D Fence 数据库、该数据库的 snapshot、同一备份集，或由同一回滚权限控制的恢复域中的值，均 NOT 构成独立见证。

D MUST 生成经过认证的 checkpoint，标识权威 ledger、已提交 generation 或 sequence、checkpoint 标识符及 checkpoint digest。Storage/Consistency MUST 独立保管该见证，并在激活任何恢复候选数据之前，使用独立取得的当前见证校验该候选数据。见证用于证明新鲜度并检测回滚；它不决定 ForgetOperation 或 ForgetFence 的逻辑含义或有效性。D 仍是唯一逻辑权威。

恢复后的 Fence 数据库或 snapshot 在被激活、提供受保护读取、授权发布或推进 cursor 之前，恢复流程 MUST 先将其隔离，并验证其经过认证的 checkpoint 是否为独立见证所代表的当前 checkpoint。校验 MUST 确认 ledger 身份和 namespace 匹配、checkpoint digest 有效，并且恢复 generation 不低于见证的 high-water mark。校验还 MUST 确认 checkpoint 当前有效，而不只是内部自洽。D MUST NOT 仅通过声明恢复数据库当前有效，或依赖从同一回滚域恢复的状态，来证明当前性；见证必须独立证明候选数据没有回滚到最新已提交 D 状态之前。

如果见证缺失、陈旧、已回滚、未认证、不可用、不一致，或无法绑定到恢复的 ledger 和 checkpoint，恢复激活及所有受影响的受保护操作 MUST FAIL-CLOSED。恢复后的数据库 MUST 持续隔离。对受影响数据的受保护读取、发布、cursor 推进、索引、交付和推理 MUST 被拒绝，直到当前 D 权威状态已得到独立验证，并且恢复存储已与其完成协调。本地完整性检查、snapshot 时间戳、本地存储的 generation，或从同一回滚域恢复出来的见证副本，均 MUST NOT 替代独立的新鲜度证明。

可复现的故障注入验收测试 MUST 创建并保留 generation N 的已知有效 Fence snapshot，提交一个更新的 generation N+1 Forget，将独立见证推进至 N+1，然后在隔离恢复环境中尝试恢复较旧但内部自洽的 generation N snapshot。测试 MUST 证明恢复校验器在激活前拒绝该 snapshot，并证明任何受保护读取、发布、cursor 推进、索引、交付、推理或对已 Forget 目标的披露均不能成功。测试 MUST 记录 snapshot 和 fixture 标识符及 digest、D ledger 身份、见证身份及 high-water mark、预期与实际校验结果、进程退出状态、隔离状态和相关日志。负向测试 MUST 覆盖见证缺失或不可用、见证陈旧或已回滚、checkpoint 未认证或被重放、ledger 或 namespace 身份不匹配，以及 checkpoint digest 不匹配。

本伴生文件规定必需契约和验收测试。它 NOT 声称独立见证已经实现或部署、恢复校验器目前已经执行该契约，或故障注入测试已经实现或通过。
