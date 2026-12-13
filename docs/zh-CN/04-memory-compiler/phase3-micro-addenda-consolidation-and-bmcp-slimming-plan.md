---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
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
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "对照根规范（blob 7370f7daffc23976d1990cdfc3ee284e7a469c80）核验双语结构与 RFC 2119 模态词 1:1:1 守恒，覆盖 Issue #3092 纯架构收敛范围。"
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/phase3-micro-addenda-consolidation-and-bmcp-slimming-plan.md"
    en: "docs/en/04-memory-compiler/phase3-micro-addenda-consolidation-and-bmcp-slimming-plan.md"
    zh-CN: null
---
- 源规范: [04-memory-compiler/phase3-micro-addenda-consolidation-and-bmcp-slimming-plan.md](../../../04-memory-compiler/phase3-micro-addenda-consolidation-and-bmcp-slimming-plan.md)
- 源版本: 5da20ba0bd9f54d1c2754d8b4d40eb4face3a92b
# `phase-3.*` 微型增补收敛与 `08-bmcp-protocol` 规范瘦身契约（#3092）
## 1. 范围与审计基线清单
- **范围**：定义收口 `#3092` 的跨层规范收敛、退役与瘦身规则，覆盖 `04-memory-compiler/`、`05-memory-runtime/`、`06-memory-context/` 与 `08-bmcp-protocol/` 四层。
- **已核实基线体量**： `04-memory-compiler/`：26 个根/英文文档中含 16 个 `phase-3.*` 微型增补（`6,067` 行，占比 `61.5%`）。; `06-memory-context/`：23 个根/英文文档中含 12 个 `phase-3.*` 微型增补（`4,694` 行，占比 `52.2%`）。; `05-memory-runtime/`：`phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md`。; `08-bmcp-protocol/`：16 个根/英文文档共 `12,051` 行（超过 `02`+`03`+`05`+`07`+`09`+`10` 六层总和 `10,889` 行），主要膨胀源为 `phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md`（`2,827` 行）及机器审计台账 `schema-nonempty-audit*.md`（中英合计 `11,560` 行）。
- **不变量与阶段二延后**：强制满足 `I-01`（单一权威事实源）与 `I-23`/`I-24`（双语一致性）；对热点主规范的物理合并与归档延后至在途 PR 合入后的阶段二执行以避免冲突。
## 2. 收敛与退役规则（`04`/`05`/`06`）
1. **禁止以索引替代收敛**：仅新增目录索引（如 `#3068`）MUST NOT 替代将有效规范条款并入各层主规范（`compiler-overview.md`、`context-architecture.md`、`context-versioning.md`）。
2. **有效条款并入**：所有仍生效的 `phase-3.*` 规范不变量与字段契约 MUST 携带明确来源标签并入所属层主规范。
3. **历史过程文档退役**：历史阶段验收说明与被替代微型增补 MUST 统一标记 `Superseded` 或移出活跃规范根目录，并禁止继续新增 `phase-3.x.y-*` 碎片补丁。
## 3. `08-bmcp-protocol` 规范瘦身规则
1. **审计台账解耦**：纯机器生成审计台账（`schema-nonempty-audit.md` 与 `.zh-CN.md`，`11,560` 行）MUST 从活跃协议规范根目录降级移至生成/归档台账存储。
2. **巨型增补拆分**：`phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md`（`release/2026-12-11` 基线 `2,826` 行；议题快照 `2,827` 行）MUST 拆分为可独立审查的最小契约条款或直接并入 BMCP 核心协议契约（跨 Owner 的 Applied 证据条款并入 `07-agent-integration/applied-evidence-contract.md`（Canonical），BMCP 协议线级类型化水位、`ForgetFenceGeneration`、Owner Snapshot Validator 与 RecoveryJoin 条款并入 `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md`（当前 `Draft / Non-Canonical / Normative`）与 `08-bmcp-protocol/reconciliation-attestation-and-reconnect-contract.md`（当前 `Draft / Non-Canonical / Informative`）——上述两份拟定 BMCP 目标文档均须先经 Owner 批准并晋升为 `Canonical / Normative` 状态，方可承接并入的规范条款；同理注：`08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-contract.md` 当前处于 `Non-Canonical / Under-Review`，`08-bmcp-protocol/h-c-g-cross-authority-joinproof-and-applied-contract.md` 目前仍为 `Draft / Non-Canonical` 且待 `#3367` 经 Owner H/C/G/D/B 批准，两者在批准晋升为 `Canonical` 前均严禁视作权威主规范），并同步收敛 `phase-3.8.25-h-*` 与 `phase-3.8.26-h-*`。
3. **阶段二可审计退役映射**：每个阶段二物理收敛 PR MUST 显式引用第 4 节逐文件处置台账中的行号（`#1..#32`），在退役任何活跃文件前记录源文件 blob SHA、目标主规范章节锚点（适用于并入/拆分并入项）或 `Superseded`/归档指针（适用于归档/替代项）。
## 4. 逐文件 `phase-3.*` 清单与阶段二处置台账（共 32 篇）
下表完整列出 `release/2026-12-11` 上 `04-memory-compiler/`（`16` 篇，`2,584` 行）、`05-memory-runtime/`（`1` 篇，`584` 行）、`06-memory-context/`（`12` 篇，`1,873` 行）与 `08-bmcp-protocol/`（`3` 篇，`2,909` 行）合计 `32` 篇根/英文 `phase-3.*` 增补（总计 `7,950` 行）的 `100%` 清单。所有阶段二收敛动作 MUST 同步更新对应行状态，确保 `GATE-ARCH-SLIM-01` 可机械审计核验。

| # | 所属层 | 根/英文文件 | 基线行数 | 阶段二处置方式 | 目标主规范 / 退役路径 |
| --- | --- | --- | ---: | --- | --- |
| 1 | `04-memory-compiler/` | `phase-3.6-bih-identity-consumer-acceptance.md` | 116 | 归档 / 标记 Superseded | `04-memory-compiler/compiler-overview.md` |
| 2 | `04-memory-compiler/` | `phase-3.6-joint-producer-publication-decision.md` | 115 | 归档 / 标记 Superseded | `04-memory-compiler/compiler-overview.md` |
| 3 | `04-memory-compiler/` | `phase-3.6-producer-publication-conformance.md` | 154 | 并入主规范（Fold-In） | `04-memory-compiler/compiler-overview.md` |
| 4 | `04-memory-compiler/` | `phase-3.6.1-joint-defect-closure-e-addendum.md` | 132 | 归档 / 标记 Superseded | `04-memory-compiler/compiler-overview.md` |
| 5 | `04-memory-compiler/` | `phase-3.6.2-e-jf10-coc-bridge-producer-acceptance.md` | 98 | 归档 / 标记 Superseded | `04-memory-compiler/compiler-overview.md` |
| 6 | `04-memory-compiler/` | `phase-3.6.2-jf10-cross-authority-recovery-protocol.md` | 461 | 并入主规范（Fold-In） | `04-memory-compiler/compiler-overview.md` |
| 7 | `04-memory-compiler/` | `phase-3.6.2-jf10-reference-model-consumption.md` | 67 | 归档 / 标记 Superseded | `04-memory-compiler/compiler-overview.md` |
| 8 | `04-memory-compiler/` | `phase-3.6.3-e-coc-durable-protocol-acceptance.md` | 66 | 归档 / 标记 Superseded | `04-memory-compiler/compiler-overview.md` |
| 9 | `04-memory-compiler/` | `phase-3.6.4-e-prepared-participant-gid-producer-acceptance.md` | 68 | 归档 / 标记 Superseded | `04-memory-compiler/compiler-overview.md` |
| 10 | `04-memory-compiler/` | `phase-3.6.5-e-restore-reconciliation-consumer-acceptance.md` | 61 | 归档 / 标记 Superseded | `04-memory-compiler/compiler-overview.md` |
| 11 | `04-memory-compiler/` | `phase-3.7-e-local-lifecycle-producer-derivative-queue-recall-context-restore.md` | 286 | 并入主规范（Fold-In） | `04-memory-compiler/compiler-overview.md` |
| 12 | `04-memory-compiler/` | `phase-3.8-e-publication-orchestration-retry-recovery-contract.md` | 208 | 并入主规范（Fold-In） | `04-memory-compiler/compiler-overview.md` |
| 13 | `04-memory-compiler/` | `phase-3.8.2-e-recovery-join-orchestration-exact-review.md` | 131 | 归档 / 标记 Superseded | `04-memory-compiler/compiler-overview.md` |
| 14 | `04-memory-compiler/` | `phase-3.8.5-e-storage-logical-serialization-topology-review.md` | 93 | 归档 / 标记 Superseded | `04-memory-compiler/compiler-overview.md` |
| 15 | `04-memory-compiler/` | `phase-3.8.6-e-review-storage-serialization-anchor.md` | 69 | 归档 / 标记 Superseded | `04-memory-compiler/compiler-overview.md` |
| 16 | `04-memory-compiler/` | `phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.md` | 459 | 并入主规范（Fold-In） | `04-memory-compiler/compiler-overview.md` |
| 17 | `05-memory-runtime/` | `phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md` | 584 | 并入主规范（Fold-In） | `05-memory-runtime/runtime-overview.md` |
| 18 | `06-memory-context/` | `phase-3.6-applied-forget-reconciliation-contract.md` | 313 | 并入主规范（Fold-In） | `06-memory-context/context-versioning.md` |
| 19 | `06-memory-context/` | `phase-3.6.2-g-jf10-coc-bridge-applied-evidence-acceptance.md` | 84 | 归档 / 标记 Superseded | `06-memory-context/context-architecture.md` |
| 20 | `06-memory-context/` | `phase-3.6.3-g-coc-durable-protocol-applied-boundary-acceptance.md` | 59 | 归档 / 标记 Superseded | `06-memory-context/context-architecture.md` |
| 21 | `06-memory-context/` | `phase-3.6.4-g-prepared-participant-gid-applied-acceptance.md` | 61 | 归档 / 标记 Superseded | `06-memory-context/context-architecture.md` |
| 22 | `06-memory-context/` | `phase-3.6.5-g-restore-reconciliation-consumer-acceptance.md` | 55 | 归档 / 标记 Superseded | `06-memory-context/context-architecture.md` |
| 23 | `06-memory-context/` | `phase-3.7-g-local-lifecycle-producer-derivative-queue-recall-context-restore.md` | 133 | 并入主规范（Fold-In） | `06-memory-context/context-architecture.md` |
| 24 | `06-memory-context/` | `phase-3.8.18-g-exact-review-h-unified-1.2.14-csubmitoutcome-1.0.1-fullpath.md` | 165 | 归档 / 标记 Superseded | `06-memory-context/context-architecture.md` |
| 25 | `06-memory-context/` | `phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md` | 386 | 并入主规范（Fold-In） | `06-memory-context/context-versioning.md` |
| 26 | `06-memory-context/` | `phase-3.8.23-g-1.2.17-forget-fence-currentness-consumer-convergence.md` | 490 | 并入主规范（Fold-In） | `06-memory-context/context-versioning.md` |
| 27 | `06-memory-context/` | `phase-3.8.4-g-c-provider-outcome-consumer-review.md` | 66 | 归档 / 标记 Superseded | `06-memory-context/context-architecture.md` |
| 28 | `06-memory-context/` | `phase-3.8.5-g-storage-logical-serialization-topology-impact-review.md` | 42 | 归档 / 标记 Superseded | `06-memory-context/context-architecture.md` |
| 29 | `06-memory-context/` | `phase-3.8.6-g-review-storage-serialization-anchor.md` | 19 | 归档 / 标记 Superseded | `06-memory-context/context-architecture.md` |
| 30 | `08-bmcp-protocol/` | `phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md` | 2826 | 拆分并入主规范（Decompose & Fold-In） | Applied 证据条款 -> `07-agent-integration/applied-evidence-contract.md`（Canonical）；BMCP 线级水位/栅栏/RecoveryJoin 条款 -> `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md` 与 `08-bmcp-protocol/reconciliation-attestation-and-reconnect-contract.md`（两者均须先经 Owner 批准并晋升为 `Canonical / Normative` 方可作为规范并入目标；`08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-contract.md` 当前处于 `Non-Canonical / Under-Review`，仅在批准晋升为 `Canonical` 后方可作为并入目标） |
| 31 | `08-bmcp-protocol/` | `phase-3.8.25-h-applied-delivery-evidence-hardening-addendum.md` | 45 | 并入主规范（Fold-In） | `07-agent-integration/applied-evidence-contract.md`（Canonical；仅当 `#3367` 批准 `08-bmcp-protocol/h-c-g-cross-authority-joinproof-and-applied-contract.md` 晋升为 `Canonical` 后方可作为并入目标） |
| 32 | `08-bmcp-protocol/` | `phase-3.8.26-h-applied-delivery-evidence-csubmitoutcome-join-addendum.md` | 38 | 并入主规范（Fold-In） | `07-agent-integration/applied-evidence-contract.md`（Canonical；仅当 `#3367` 批准 `08-bmcp-protocol/h-c-g-cross-authority-joinproof-and-applied-contract.md` 晋升为 `Canonical` 后方可作为并入目标） |

## 5. 可证伪验证门禁（`GATE-ARCH-SLIM-01..04`）

| 门禁编号 | 验证目标 | 通过判据 |
| --- | --- | --- |
| `GATE-ARCH-SLIM-01` | `phase-3.*` 退役台账（`04`/`05`/`06`/`08`） | 第 4 节逐文件台账 `32/32`（`100%`）具备可审计阶段二映射，且全部落地为“已并入目标主规范”或 `Superseded`/已归档。 |
| `GATE-ARCH-SLIM-02` | `08-bmcp-protocol` 台账解耦 | `schema-nonempty-audit*.md` 迁出活跃规范根，零机器台账混置规范正文。 |
| `GATE-ARCH-SLIM-03` | 量化减熵目标（文件数与行数分母独立核算） | **文件数分母（根/英文活跃规范文档数）**：各层严格低于基线（`04`：`27` 总数 / `16` 篇 `phase-3.*`；`05`：`7` / `1`；`06`：`23` / `12`；`08`：`18` / `3` + 审计台账）。**行数分母（根/英文活跃规范行数）**：各层严格低于基线（`04`：`6,542` 行 / `2,584` 行 `phase-3.*` [议题快照 `6,067`]；`05`：`1,658` / `584`；`06`：`4,702` / `1,873` [议题快照 `4,694`]；`08`：`12,208` / `2,909` [议题快照 `12,051`]），与文件数分母分开计量，防止并入行数与退役文件数混算。 |
| `GATE-ARCH-SLIM-04` | 双语一致性（`I-23`/`I-24`） | `docs/en/` 与 `docs/zh-CN/` 结构与状态 `100%` 对齐。 |
