---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
  role: guide
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: USER-PRINCIPAL-DELEGATED
      decision_date: "2026-12-03"
      approved_version:
        scheme: content-hash
        value: "4bc5e1891bed49886e0667978c374a217aa2d31e9ac36bcd534dcb5579fb7ef9"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - 14-ai-development/governance-register/GOV-REAPPROVAL-2026-12-03-memory-compiler-context-reapproval.md
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "R53 已 supersede Issue #564 comment 7074302216 对 Memory Compiler 阅读指南范围的相反分类。根 README 的结构化 frontmatter 声明 normative_status: Normative；依治理优先级，本文 Non-Canonical 简体中文镜像也标记为 Normative。根 README 第 23 行和第 74 行既有的 Informative 验证说明/正文保持不变，因为根文件不在本 PR 范围内。镜像分类遵循根 frontmatter，而非这些范围外的正文表述。历史 Issue #564 评论保持不变。内容验收、独立语义审查和 CI 仍待完成。"
    usage_status: Active
    modification_status: Pending-Reapproval
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Memory Compiler reading guide: architecture document navigation and source specification index"
    canonical_scope_id: memory-compiler/reading-guide
    canonical_scope_keywords:
      - reading-guide
      - document-navigation
      - source-specification-index
      - bilingual-documentation
      - architecture-reading-order
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/README.md"
    en: "docs/en/04-memory-compiler/README.md"
---

# Memory Compiler — 阅读指南

- 文档 ID：E-READING-GUIDE-001
- 版本：1.2
- Stage A 冻结快照基线：`c58878fce24528a0842b4f8887c93ddbf465b566`；来源 Blob：`1ce0146bfd4acfccc7c2747a5b1eaf6440002725`。
- Canonical（Normative）根目录阅读指南源文件：[`04-memory-compiler/README.md`](../../../04-memory-compiler/README.md)；来源 Blob：`87f0ad2499635b8860642719b5ed5cc3b508ba20`；本文为其 Non-Canonical 简体中文镜像。

## 已完成双语配对的源规范

1. [Compiler 总览](compiler-overview.md) — Pipeline、职责边界、确定性/模型辅助阶段和安全不变量。
2. [Accepted Receipt 与幂等契约](accepted-receipt-and-idempotency-contract.md) — 可靠接收、独立 Receipt、Retry/Replay 和 Evidence 边界。
3. [Compiler 状态机与 D Producer Admission](compiler-state-and-producer-admission.md) — WorkItem/Attempt/Lease 身份、D Registration、Barrier 和 Terminal Disposition。
4. [Compiler Stage Contract](compiler-stage-contract.md) — 五阶段 Rust 参考流水线；Provenance 是横切关注点，不是第六阶段。
   - 冻结基线双语来源 Pin：英文 Blob `6d733294232a93aa59123009d2a2801d9b83f459`；简体中文 Blob `ad386cac5636b4ba3eaf8b93ad93afcb444e8b46`（main `c58878fce24528a0842b4f8887c93ddbf465b566`）。

## 尚待双语化的核心源规范

E 分支清单还包含 Event Ingestion、Extraction/Normalization、Consolidation/Conflict Resolution、Evidence/Provenance，以及 Forget Fence/Derived Registration 规范。它们的完整双语伴随文档仍待完成，进度见[双语迁移状态](../../governance/translation-status.md)。

## 架构完成契约

当前 [Compiler 总览](compiler-overview.md) §§20–28 记录 Candidate IR / Canonical Schema 边界、五阶段拓扑、横切 Provenance、D/I 权威分工，以及 #459 执行生命周期覆盖层和其内存恢复能力限制。Option A + I1 已 DECIDED；B Schema Freeze/Consumer Acceptance、D Transaction/Currentness/Compatibility、I Attestor/Retention/Forget Mapping，以及所有跨 Owner Consumer Contract 仍为 OPEN。Runtime 验收矩阵仍是计划；Rust 参考 Crate 单元测试不构成矩阵或生产集成证据。

## 权威与状态

E 拥有来源接收/编译编排、Candidate 生成、Stage Lineage、Retry/Replay 和 Producer-side Derivative Evidence。D 拥有 Canonical Identity/Version/Lifecycle 和 D 侧 Forget Fence 语义。I 拥有 Authorization/PermissionEpoch、Revocation、Retention 和 Global Forget Policy/Completion。D/I 权威检查共同约束受保护发布。Storage/Consistency 默认不拥有领域语义；必须明确指定其实现责任 Owner。

CANDIDATE 描述不是已批准 Schema。E 仅输出中立 CandidateProposition/ExtractionIR；不得签发 ClaimRef/ClaimRevisionRef/FactRef/FactRevisionRef，也不得根据 Confidence 推断 Fact。D 拥有 Canonical Identity/Revision/Currentness/Lifecycle 和 D ForgetFence；I 拥有 Authorization/PermissionEpoch、Attestor Authorization、Retention 和 Global Forget Policy/Completion。精确 B/D/I/H/Storage Consumer Contract、Transaction 和 Compatibility Evidence 仍为 OPEN。未授权 Schema、DDL、Public API、Wire 或 Runtime Freeze。

**源文件/镜像状态：**本文是根目录 Canonical / Normative 阅读指南 `04-memory-compiler/README.md` 的 Non-Canonical / Normative 简体中文镜像；英文文件是其 Non-Canonical / Normative 配对语言镜像。根文件结构化 frontmatter 声明 `normative_status: Normative`；依治理优先级，镜像分类遵循该 frontmatter。根 README 第 23 行和第 74 行既有的 Informative 验证说明/正文保持不变，因为根文件不在本 PR 授权范围内。本次 follow-up 仅对齐镜像，不声称已编辑或协调根文件正文。R53 已针对阅读指南范围 supersede Issue #564 comment 7074302216 中相反的分类；该历史评论保持不变。规范规格各自拥有独立的根目录规范源文件。

## 实现映射

| 实现位置 | 证据 | 状态 |
|---|---|---|
| `04-memory-compiler/README.md` | E — Memory Compiler 模块的 Canonical / Normative 阅读指南。 | ASSET PRESENT |
| `docs/en/04-memory-compiler/README.md` | 根阅读指南的 Non-Canonical / Normative 英文语言镜像。 | ASSET PRESENT |
| `docs/zh-CN/04-memory-compiler/README.md` | 根阅读指南的 Non-Canonical / Normative 简体中文语言镜像。 | ASSET PRESENT |
| `crates/memory-compiler/src/lib.rs` | 定义编译器核心类型与契约，包括 `StageName`、`StageExecution`、`IngestedEvent`、`ExtractionIR`、`NormalizedIR`、`StagingInput`、`StagedDerivative`、`PublishedDerivative`、`PublicationDisposition`、`WorkerLease`、`PublicationProof`、`PublicationGate`、`MemoryCompiler`、`Provenance` 和 `Identity`；同时提供 `canonical_subject_digest` 和 `accepted_event_from`。 | ASSET PRESENT |
| `crates/memory-compiler/src/admission.rs` | 实现 WorkItem / Attempt / Lease 准入状态机以及 Retry / Replay 决策。 | ASSET PRESENT |
| `crates/memory-compiler/src/pipeline.rs` | 实现 `deduplicate`、`invalidate_superseded`、`trim_to_budget` 和 `run_minimal_pipeline` 等参考流水线操作。 | ASSET PRESENT |
| `crates/memory-compiler/src/producer_admission.rs` | 实现 producer 侧准入决策 `decide_producer_admission`。 | ASSET PRESENT |
| `crates/memory-compiler/src/publication_authority.rs` | 实现 `PublicationAuthority` 及发布门检查。 | ASSET PRESENT |
| `crates/memory-compiler/src/authoritative_fence.rs` | 实现由权威 Forget Fence 执行的 producer 侧抑制。 | ASSET PRESENT |
| `crates/memory-compiler/src/evidence.rs` | 实现 Evidence 记录和 scope 校验。 | ASSET PRESENT |
| `crates/memory-compiler/tests/minimal_pipeline.rs` | 包含 22 个覆盖最小参考流水线的测试。 | ASSET PRESENT |
| `crates/memory-compiler/tests/feature_matrix.rs` | 包含 10 个测试，其中包括 `all_five_stages_run_end_to_end_without_an_admission_ledger` 和 `a_stale_generation_is_suppressed_and_never_reaches_visible`。 | ASSET PRESENT |
| `crates/memory-compiler/tests/evidence.rs` | 包含 40 个覆盖 Evidence 行为的测试。 | ASSET PRESENT |
| `crates/memory-compiler/tests/authorization_authority.rs` | 包含 7 个覆盖授权权威行为的测试。 | ASSET PRESENT |
| `crates/memory-compiler/tests/authoritative_fence_suppression.rs` | 包含 15 个覆盖权威 Fence 抑制行为的测试。 | ASSET PRESENT |
| `crates/memory-compiler/tests/event_store_digest_compat.rs` | 包含 2 个覆盖 event-store digest 兼容性的测试。 | ASSET PRESENT |
| `04-memory-compiler/compiler-overview.md` | 记录编译器概览及其架构范围。 | DOCUMENTED |
| `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` | 记录 accepted receipt 和幂等性要求。 | DOCUMENTED |
| `04-memory-compiler/compiler-state-and-producer-admission.md` | 记录编译器状态和 producer 准入契约。 | DOCUMENTED |
| `04-memory-compiler/extraction-and-normalization.md` | 记录提取与规范化要求。 | DOCUMENTED |
| `04-memory-compiler/consolidation-and-conflict-resolution.md` | 记录 consolidation 和冲突解决要求；尚未确立对应实现。 | DOCUMENTED |
| `04-memory-compiler/forget-fence-and-derived-registration.md` | 记录 Forget Fence 和派生注册要求。 | DOCUMENTED |
| `04-memory-compiler/module-baseline-and-redlines.md` | 记录模块基线和架构红线。 | DOCUMENTED |
| `04-memory-compiler/` phase-3.x 验收文档 | 提供 phase-3.x 验收文档；这些文档不能证明生产集成或 Runtime 验收已经完成。 | DOCUMENTED |
| `docs/en/04-memory-compiler/compiler-stage-contract.md` | 英文阶段契约文档仅存在于语言镜像中；根目录 `04-memory-compiler/` 下不存在对应的 canonical 源文件。 | DOCUMENTED |
| `docs/zh-CN/04-memory-compiler/compiler-stage-contract.md` | 简体中文阶段契约文档仅存在于语言镜像中；根目录 `04-memory-compiler/` 下不存在对应的 canonical 源文件。 | DOCUMENTED |
| `docs/governance/translation-status.md` | 记录 8 份核心规范中有 7 份已完成双语配对，Forget Fence and Derived Registration 仍为 IN PROGRESS。 | DOCUMENTED |
| Runtime acceptance matrix | Runtime 验收矩阵仍处于计划阶段，尚未确立完整的验收证据。 | NOT ESTABLISHED |
| Production integration | 尚未确立参考编译器 crate 的生产集成证据。 | NOT ESTABLISHED |
| Schema / DDL / public API / wire / Runtime freeze authorization | 尚未确立将这些接口认定为已冻结或已批准接口的授权。 | NOT ESTABLISHED |

## 偏差登记

| ID | 要求 | 证据 | 状态 |
|---|---|---|---|
| E-DEV-01 | 每个已文档化的编译阶段都必须具有可识别的实现，或者明确登记实现缺口。 | `04-memory-compiler/consolidation-and-conflict-resolution.md` 规定了 consolidation 和冲突解决，但 crate 中没有对应的 consolidation 阶段实现；源码检索 `consolidat` 命中数为零。 | NOT ESTABLISHED |
| E-DEV-02 | 五阶段参考流水线与准入账本必须具有集成式端到端验证路径。 | `crates/memory-compiler/tests/feature_matrix.rs` 明确包含 `all_five_stages_run_end_to_end_without_an_admission_ledger`；测试尚未证明五阶段流水线与准入账本能够联动运行。 | NOT ESTABLISHED |
| E-DEV-03 | Schema、DDL、public API、wire 契约和 Runtime 接口，在获得明确授权前不得被视为已授权或已冻结。 | 尚未确立相应授权。Runtime 验收矩阵仍处于计划阶段，Rust 参考 crate 测试不能证明生产集成。 | NOT ESTABLISHED |
| E-DEV-04 | 在跨 Owner 消费者契约建立之前，全局 Forget 完成语义必须继续由 I 所有，而 E 的责任仅限于 producer 侧抑制。 | `crates/memory-compiler/src/authoritative_fence.rs` 实现了 producer 侧抑制。涉及 B/D/I/H/Storage 的跨 Owner 消费者契约仍为 OPEN。 | NOT ESTABLISHED |
| E-DEV-05 | 根级 canonical 文档必须包含根阅读指南所链接的每份阶段契约的源文档。 | `compiler-stage-contract.md` 存在于 `docs/en/04-memory-compiler/` 和 `docs/zh-CN/04-memory-compiler/`，但 `04-memory-compiler/` 下不存在对应根源文件。根 README 目前直接链接英文镜像。 | NOT ESTABLISHED |
| E-DEV-06 | 在认定翻译状态完成之前，8 份核心规范必须全部完成双语配对。 | `docs/governance/translation-status.md` 记录 8 份规范中有 7 份完成配对；Forget Fence and Derived Registration 仍为 IN PROGRESS。 | DOCUMENTED |
| E-DEV-07 | Runtime 验收和生产集成声明必须由各自的验收证据支持，不得从参考 crate 测试推断得出。 | 现有 Rust 参考 crate 测试仅能证明 crate 级行为。Runtime 验收矩阵仍处于计划阶段，生产集成证据缺失。 | NOT ESTABLISHED |

## 未实现事项

| ID | 事项 | 关闭条件 |
|---|---|---|
| E-OPEN-01 | `crates/memory-compiler` 中缺少 consolidation 和冲突解决阶段实现。 | 按照 `04-memory-compiler/consolidation-and-conflict-resolution.md` 实现 consolidation 和冲突解决行为，并提供对应的验证证据。 |
| E-OPEN-02 | 缺少五阶段流水线与准入账本集成运行的端到端测试。 | 增加同时运行全部五个阶段与准入账本的端到端验证路径，并证明二者的集成行为。 |
| E-OPEN-03 | 缺少经过授权的 schema / DDL / public API / wire / Runtime freeze 决策。 | 对每个适用接口取得明确授权，并记录其范围、所有权和冻结契约。 |
| E-OPEN-04 | 缺少 Runtime 验收矩阵完成证据。 | 完成计划中的 Runtime 验收矩阵，并记录可验证的验收结果。 |
| E-OPEN-05 | 缺少编译器参考 crate 的生产集成证据。 | 建立并记录生产集成，提供证据证明集成行为满足适用的验收要求。 |
| E-OPEN-06 | 缺少涉及 B/D/I/H/Storage 的跨 Owner Forget 消费者契约。 | 建立并批准消费者侧契约、所有权边界和验证证据；继续保持 I 对全局 Forget 完成语义的所有权，以及 E 对 producer 侧抑制的所有权。 |
| E-OPEN-07 | 缺少 canonical 根源文件 `04-memory-compiler/compiler-stage-contract.md`。 | 创建根级 canonical 源文件，协调其英文和简体中文镜像，并更新根阅读指南，使其引用 canonical 源文件。 |
| E-OPEN-08 | 规范根源文件 `04-memory-compiler/forget-fence-and-derived-registration.md` 已存在，但其英文和简体中文镜像文件均不存在（HTTP 404）；详细规范的双语配对仍为 7/8，且本文件对是唯一剩余的一对。 | 补齐英文和简体中文镜像，使其与规范根源文件一致，并完成双语语义验收及规范对应关系批准；由负责该登记的工作流更新 translation-status。 |
| E-OPEN-09 | E 模块及其跨模块责任边界缺少人类 Owner 指派。 | 为每一条责任行取得明确的人类 Owner 指派，并将指派记录在权威所有权文档中。 |

## 责任与所有权

| 责任 | 角色 | 人员指派 |
|---|---|---|
| Memory Compiler 所消费的上游架构要求和输入契约边界。 | A — Architecture | NEEDS-HUMAN |
| 准入与 Brain 侧契约边界，包括准入决策与编译器执行之间的交互。 | B — Domain Model | NEEDS-HUMAN |
| D 侧派生数据及其消费者契约边界，负责编译器产出派生数据的相关责任。 | D — Memory Brain | NEEDS-HUMAN |
| 编译器流水线、提取与规范化、准入状态机、producer 准入、发布权威、Evidence 记录以及 producer 侧 Forget Fence 抑制。 | E — Compiler | NEEDS-HUMAN |
| Memory Compiler 所产出派生数据在 Context/ContextVersion 侧的消费边界。 | G — Context | NEEDS-HUMAN |
| 派生记忆与 Forget 相关行为在 BMCP wire/protocol 侧的契约边界。 | H — BMCP | NEEDS-HUMAN |
| 全局 Forget 完成语义及权威 Forget 所有权；E 不拥有全局完成语义。 | I — Security Governance | NEEDS-HUMAN |
| 编译器消费者所需的持久化契约、存储集成及跨 Owner 存储行为。 | Storage — Storage/Consistency | NEEDS-HUMAN |
| 跨 Owner 一致性、生命周期协调，以及涵盖准入、发布、Forget 和存储的整体一致性保证。 | Storage — Storage/Consistency | NEEDS-HUMAN |

## BMCP 协议版本生命周期兼容义务

BMCP producer 准入与发布必须遵循[生命周期状态机](../../../08-bmcp-protocol/version-lifecycle-state-machine.md)及[机器登记簿](../../../08-bmcp-protocol/version-release-policy.yaml)。新请求只能使用 Phase 1 Baseline 或正式声明的 Canonical Current；当 Canonical Current 为 NOT_DECLARED 时，仍允许有效的 Phase 1 Baseline。当前针对 `Deprecated` 版本的所有新请求 MUST 严格 Fail-closed（拒绝）：目前尚无获批的 `legacy_compat_grant` schema、独立 validator 或运行时执行路径。只有在 grant schema、验证规则及运行时执行路径均获正式批准并启用后，方可在受控兼容窗口内按授权放行 `Deprecated` 新请求。Candidate、Superseded、Archived 及已正式废止的版本仍必须 fail-closed。不得依据版本号顺序推断替代关系。本段是文档义务，不代表实现已经完成。
