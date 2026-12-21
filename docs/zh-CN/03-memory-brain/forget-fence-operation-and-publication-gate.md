---
document_metadata:
  domain: "memory-brain"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: "USER-PRINCIPAL-DELEGATED"
      decision_date: "2026-12-02"
      approved_version:
        scheme: "content-hash"
        value: "4d93b7336dc5734a536658eff75e7194cf2ffce4d6c9f623f7ba7f5faf5fa69d"
      approval_scope:
        type: "Full-document"
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-150/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "源正文与根级完整源文件一致；拆分的四个双语 Part 文档是阅读派生件。责任归属已按 system-boundaries.md §16.3 对齐至 Owner D（规范 Fence/Cursor 与发布门控）与 Owner I（防回滚 Witness），Owner A–I 之外无第十 Owner；SEC12-01 + SEC13-01 纯架构规范已收敛（统一状态机、增补 PublicationGateCommitProof、Phase 1 SQLiteDurabilityProfile-V1 与 PHASE2_DEFERRED XA/COC 解耦）；运行时实现与故障注入验证仍为 NOT RUN/Unverified。"
    usage_status: "Active"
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
    canonical_status: "Non-Canonical"
    canonical_scope: "D ForgetFence, producer admission, barrier and publication eligibility semantics"
    canonical_scope_id: "memory-brain/forget-fence-publication-gate"
    canonical_scope_keywords:
      - "memory-brain"
      - "forget-fence"
      - "producer-admission"
      - "publication-gate"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "03-memory-brain/forget-fence-operation-and-publication-gate.md"
    en: "docs/en/03-memory-brain/forget-fence-operation-and-publication-gate.md"
    zh-CN: null
  steward: "Owner D（规范 Fence/Cursor 与发布门控）与 Owner I（防回滚 Witness 与全局 Forget）；Owner A–I 之外无第十 Owner"
---

> 源版本：`fad6fd70915f35656ad8ac8c14fa6e2410eed470`

# Forget Fence Operation 与 Publication Gate（遗忘栅栏操作与发布门）

- 文档 ID：D-FORGET-GATE-001
- 版本：1.0（拆分式双语伴随文档）
- 源分支：session-d-memory-brain-2026-11-16
- 源文件版本：fad6fd70915f35656ad8ac8c14fa6e2410eed470
- 源规范：[完整的根级源文件](../../../03-memory-brain/forget-fence-operation-and-publication-gate.md)
- 英文对应：[Forget Fence Operation and Publication Gate](../../en/03-memory-brain/forget-fence-operation-and-publication-gate.md)
- 状态：Phase 1 纯架构规范契约已收敛（`SQLiteDurabilityProfile-V1`、统一状态机与 `PublicationGateCommitProof`）；多域 XA/COC 显式标记为 `PHASE2_DEFERRED`；运行时实现与故障注入执行仍为 `NOT RUN / RUNTIME_UNVERIFIED`。

## 文档权威性与阅读结构

完整的原始源文件位于：

`03-memory-brain/forget-fence-operation-and-publication-gate.md`

在历史源文件版本 `f333d17d520658ec07ad95c85f99fbdaef384a66`（提交 `bb79adc92cf186bbd3acc7c081b1dff6561b1422`）下，该根级 canonical source artifact 曾为 80,203 字节、626 行（`wc -l`）。这是历史快照，并非当前源文件版本；当前源文件版本为 `fad6fd70915f35656ad8ac8c14fa6e2410eed470`（见上方“源文件版本”）。在早期审查基线提交 `40afc35eb83761aa0f64dac893198bb064542a49` 中，Blob `807b9f4c9e5656ce767c5c55f0e5945e48ff159f` 曾为 77,668 字节、626 行。其 metadata 声明 `canonical_status: Canonical`、`normative_status: Informative`。它包含完整且未拆分的源正文，包括原始操作契约、Phase 3.6 线性化与证明材料，以及 Phase 3.6.2 JF-10 / COC Owner 决议。

下方链接的四份文档是该完整 canonical source artifact 的双语拆分阅读派生件。它们将源材料组织为并行阅读的四个部分，不替代根级 canonical source artifact，也不独立建立新的 canonical authority。

本页是非规范导航索引，提供四份拆分阅读文档及其实际章节锚点。本页不声称根级源文件不存在、已删除或已被拆分文档取代。

## 拆分阅读文档

### 第 1 部分 — 规范性不变量、类型化证据与操作契约

[阅读第 1 部分](forget-fence-operation-and-publication-gate-part1.md#forget-fence-原子性producer-admission-与-publication-gate--第-1-部分)

第 1 部分包括：

1. [规范性不变量](forget-fence-operation-and-publication-gate-part1.md#1-规范性不变量)
2. [类型化身份与证据词汇](forget-fence-operation-and-publication-gate-part1.md#2-类型化身份与证据词汇)
3. [操作契约](forget-fence-operation-and-publication-gate-part1.md#3-操作契约)
   - [3.1 RegisterProducerClass](forget-fence-operation-and-publication-gate-part1.md#31-registerproducerclass)
   - [3.2 RegisterProducerWork](forget-fence-operation-and-publication-gate-part1.md#32-registerproducerwork)
   - [3.3 InstallForgetFence](forget-fence-operation-and-publication-gate-part1.md#33-installforgetfence)
   - [3.4 CaptureProducerRegistrationHighWater](forget-fence-operation-and-publication-gate-part1.md#34-captureproducerregistrationhighwater)
   - [3.5 RegisterDerivedDependency](forget-fence-operation-and-publication-gate-part1.md#35-registerderiveddependency)
   - [3.6 PublishDerivedIfFenceCurrent](forget-fence-operation-and-publication-gate-part1.md#36-publishderivediffencecurrent)
   - [3.7 CompleteProducerWork](forget-fence-operation-and-publication-gate-part1.md#37-completeproducerwork)
   - [3.8 ResolveProducerWork](forget-fence-operation-and-publication-gate-part1.md#38-resolveproducerwork)
   - [3.9 ReconcileForgetBarrier](forget-fence-operation-and-publication-gate-part1.md#39-reconcileforgetbarrier)
4. [Registration/Fence/Publish 状态转换](forget-fence-operation-and-publication-gate-part1.md#4-registrationfencepublish-状态转换)
5. [Registration/Fence 竞争：只有两种合法结果](forget-fence-operation-and-publication-gate-part1.md#5-registrationfence-竞争只有两种合法结果)

### 第 2 部分 — 可见性边界、Evidence、故障矩阵与 Owner 决议

[阅读第 2 部分](forget-fence-operation-and-publication-gate-part2.md#forget-fence-原子性producer-admission-与-publication-gate--第-2-部分)

第 2 部分包括：

6. [派生物可见性的原子边界](forget-fence-operation-and-publication-gate-part2.md#6-派生物可见性的原子边界)
7. [Publish Gate Evidence — 最低不可变绑定](forget-fence-operation-and-publication-gate-part2.md#7-publish-gate-evidence--最低不可变绑定)
8. [E / Storage / I 接口映射](forget-fence-operation-and-publication-gate-part2.md#8-e--storage--i-接口映射)
   - [8.1 物理存储执行验收要求 — 由 Owner D/I 治理；implementation OPEN](forget-fence-operation-and-publication-gate-part2.md#81-物理存储执行验收要求--由-owner-di-治理implementation-open)
9. [Fault/Race Conformance Matrix — 设计预期，NOT RUN](forget-fence-operation-and-publication-gate-part2.md#9-faultrace-conformance-matrix--设计预期not-run)
10. [决议状态与未解决 Owner](forget-fence-operation-and-publication-gate-part2.md#10-决议状态与未解决-owner)
11. [D-local 验收与非声明](forget-fence-operation-and-publication-gate-part2.md#11-d-local-验收与非声明)

**§8.1 要求强度说明 — 第 2 部分：**

依据 `01-system-architecture/system-boundaries.md` §16.3 与 Issue #3009，Owner A–I 之外不存在第十 Owner（`Storage/Consistency Owner` / `Storage & Persistence Owner`）。英文与中文 Part 2 §8.1 现已统一将职责归口 **Owner D**（规范事务/Fence/Cursor 串行化与发布门控）与 **Owner I**（防回滚 Witness 治理与恢复防回滚裁决），并保持 `implementation OPEN`。

本索引不表示实现或符合性已经得到验证。

### 第 3 部分 — Phase 3.6 线性化、状态机与证明矩阵

[阅读第 3 部分](forget-fence-operation-and-publication-gate-part3.md#forget-fence-原子性--第-3-部分phase-36-线性化与证明矩阵)

第 3 部分包括：

[Phase 3.6 — Forget Fence Linearization & Atomicity Semantics](forget-fence-operation-and-publication-gate-part3.md#phase-36--forget-fence-linearization--atomicity-semantics)

1. [Forget 原子性不变量](forget-fence-operation-and-publication-gate-part3.md#1-forget-原子性不变量)
   - [1.1 唯一安全不变量](forget-fence-operation-and-publication-gate-part3.md#11-唯一安全不变量)
   - [1.2 不同的持久化阶段](forget-fence-operation-and-publication-gate-part3.md#12-不同的持久化阶段)
   - [1.3 Barrier 与 Visibility 规则](forget-fence-operation-and-publication-gate-part3.md#13-barrier-与-visibility-规则)
2. [Operation Linearization Table](forget-fence-operation-and-publication-gate-part3.md#2-operation-linearization-table)
3. [Producer Work 状态机](forget-fence-operation-and-publication-gate-part3.md#3-producer-work-状态机)
   - [3.1 状态](forget-fence-operation-and-publication-gate-part3.md#31-状态)
   - [3.2 允许转换与 Guard](forget-fence-operation-and-publication-gate-part3.md#32-允许转换与-guard)
   - [3.3 Retry、Lease 与 Replay Identity](forget-fence-operation-and-publication-gate-part3.md#33-retrylease-与-replay-identity)
4. [Fence / Permission 双重校验契约](forget-fence-operation-and-publication-gate-part3.md#4-fence--permission-双重校验契约)
5. [Storage 语义要求（与实现无关）](forget-fence-operation-and-publication-gate-part3.md#5-storage-语义要求与实现无关)
   - [5.1 明确拒绝条件](forget-fence-operation-and-publication-gate-part3.md#51-明确拒绝条件)
6. [Fault / Race Proof Matrix](forget-fence-operation-and-publication-gate-part3.md#6-fault--race-proof-matrix)
7. [D / E / Storage OPEN Decision Register](forget-fence-operation-and-publication-gate-part3.md#7-d--e--storage-open-decision-register)
8. [基线与证据边界](forget-fence-operation-and-publication-gate-part3.md#8-基线与证据边界)
9. [精确源基线清单（编辑前发现快照）](forget-fence-operation-and-publication-gate-part3.md#9-精确源基线清单编辑前发现快照)

### 第 4 部分 — Phase 3.6.2 JF-10 / COC 精确版本 Owner 决议

[阅读第 4 部分](forget-fence-operation-and-publication-gate-part4.md#forget-fence-原子性--第-4-部分jf-10--coc-owner-决议)

第 4 部分包括：

- [Phase 3.6.2 — D Owner 接受修订版 JF-10 v2](forget-fence-operation-and-publication-gate-part4.md#phase-362--d-owner-接受修订版-jf-10-v2)
  - [D36 §9 第 11–13 行 — 离线重入、Inventory Epoch 变化与陈旧 Task 恢复](forget-fence-operation-and-publication-gate-part4.md#d36-9-第-1113-行--离线重入inventory-epoch-变化与陈旧-task-恢复)
- [Phase 3.6.2 — D 确认 Applied Submission Boundary 上的 Forget 排序](forget-fence-operation-and-publication-gate-part4.md#phase-362--d-确认-applied-submission-boundary-上的-forget-排序)
- [Phase 3.6.2 — D 对 JF-10 Prepared Participant ↔ COC Bridge 的精确版本接受](forget-fence-operation-and-publication-gate-part4.md#phase-362--d-对-jf-10-prepared-participant--coc-bridge-的精确版本接受)
- [Phase 3.6.2 — D 对完整 JF-10 ↔ COC 决议包的精确接受](forget-fence-operation-and-publication-gate-part4.md#phase-362--d-对完整-jf-10--coc-决议包的精确接受)
  - [审查的准确决议包](forget-fence-operation-and-publication-gate-part4.md#审查的准确决议包)
  - [D-owned 接受的语义](forget-fence-operation-and-publication-gate-part4.md#d-owned-接受的语义)
  - [明确例外 / 关闭条件](forget-fence-operation-and-publication-gate-part4.md#明确例外--关闭条件)

## 状态与批准边界

**重要说明：** DECIDED 仅指 D 拥有的领域语义。它不表示 Storage 原子性已实现、E/F/G/H/I 执行已完成、JF-10 已可用于生产，或 Forget 已在全局/物理层面完成。

> **设计阶段批准边界（2026-12-10 Pure-Arch Convergence）：** 本规范仅确立已收敛的 Phase 1 架构契约与 Owners A–I 权责边界（严格遵循规范不变量 `I-01`–`I-24`；零新增 `I-01`–`I-24` 之外的不变量），不声称实现一致性、运行时验证、存储事务/CAS 证明、授权新鲜度或全局擦除已完成。`CR-P1-01` 与 `JF-10` 在获得负责 Owner 独立举证与验收前仍保持运行时实现未验证状态。

## SEC12-01 / SEC13-01 纯架构收敛增量（Refs #3329, #3380）

根级完整规范源文件（`03-memory-brain/forget-fence-operation-and-publication-gate.md`，源文件版本 `fad6fd70915f35656ad8ac8c14fa6e2410eed470`）已完成以下 Phase 1 纯架构收敛更新（严格保持 24 条规范架构不变量 `I-01`–`I-24`，严禁新增 `I-01`–`I-24` 之外的不变量，且 `Owner A–I 之外无第十 Owner`）：

1. **统一状态机（§4 与 Phase 3.6 §3.1，Refs #3094）：** 冻结唯一规范的 8 态 `ForgetOperation` 枚举（6 个正向推进阶段 `Requested -> FenceEstablished -> InventoryOpen -> BarrierDraining -> TargetReconciliation -> CanonicalSuppressionComplete`，外加可重开 `Blocked` 与终态失败处置 `Failed`）与 10 态 `ProducerWork` 枚举（`Registered`..`Terminal`，以 Phase 3.6 §3.1 为单一权威表并定义自 `04-memory-compiler/compiler-state-and-producer-admission.md` §2 的确定性多对一投影），补齐 `PublishEligible -> Suppressed | Rejected | RetryPending` 撤销回退边，并补充受活跃 `ForgetFence` 覆盖时的 `DLQ_PARKED` 自动收敛路径（`DLQ_PARKED -> SUPPRESSED_QUARANTINED`，提交 `CompleteProducerWork`，在取得 `ProducerWorkTerminalReceipt` 后进入 `TERMINAL`）以消除 `BARRIER_OPEN` 永久死锁。
2. **`PublicationGateCommitProof`（§7.1）：** 显式分离 `fence_cursor: ForgetFenceCursor` 与 `permission_attestation`，并在 `AIMBA-TRUST-CHAIN` 下绑定 Phase 1 短事务持久化 Intent 字段（`intent_id`、`fencing_lease_epoch`、`intent_state: PREPARED_HIDDEN | COMMITTED_VISIBLE | ABORTED_HIDDEN`）。
3. **Phase 1 与 `PHASE2_DEFERRED` 解耦（Phase 3.6.2）：** 将 Phase 1 `SQLiteDurabilityProfile-V1` 与分布式 XA `prepared-XID` / COC 法定人数 / 多策略域原子性（`PHASE2_DEFERRED`）彻底解耦，解除 Phase 1 `JF-10` 规范收口死锁，同时如实保持运行时执行套件为 `NOT RUN / RUNTIME_UNVERIFIED`。
## 阶段 2 — JF-10 多 PolicyDomain 反向指针（Refs #3410）

阶段 1 规范 [《多 PolicyDomain JF-10 非阻塞确定性原子协议与 Storage Prepared-XID 崩溃恢复契约》](../../../03-memory-brain/multi-policy-domain-jf10-atomicity-and-xid-recovery-contract.md) 定义了延期的五阶段协议、恢复账本、fail-closed 断言及 `GATE-SR-MPD-01`..`06`。

此指针保留既有边界：多 PolicyDomain 原子性仍为 **`PHASE2_DEFERRED` / `BLOCKED / NOT ACCEPTED`**；单 PolicyDomain 的 D 决议不构成多域验收。未来状态转换须满足 Owner D 与 Owner I 联合接受，并具备独立举证的 Storage 执行/符合性证据。运行时门禁仍为 **`SPECIFIED / NOT RUN`**；本索引不授权实现或生产启用。

<!-- Aimba-Supersedes-Reconciliation: #3918 (077af476a51a7694ba823cc90ae14c69aeaf7672) -->
