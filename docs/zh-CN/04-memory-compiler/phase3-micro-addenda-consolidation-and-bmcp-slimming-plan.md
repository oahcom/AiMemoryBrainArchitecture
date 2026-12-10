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
      last_verification_note: "对照根规范（blob 8be6f5c427aa6c72f1332206a7725bdf86440585）核验双语结构与 RFC 2119 模态词 1:1:1 守恒，覆盖 Issue #3092 纯架构收敛范围。"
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
- 源版本: 8be6f5c427aa6c72f1332206a7725bdf86440585

# `phase-3.*` 微型增补收敛与 `08-bmcp-protocol` 规范瘦身契约（#3092）

## 1. 范围与审计基线清单
- **范围**：定义收口 `#3092` 的跨层规范收敛、退役与瘦身规则，覆盖 `04-memory-compiler/`、`05-memory-runtime/`、`06-memory-context/` 与 `08-bmcp-protocol/` 四层。
- **已核实基线体量**：
  - `04-memory-compiler/`：26 个根/英文文档中含 16 个 `phase-3.*` 微型增补（`6,067` 行，占比 `61.5%`）。
  - `06-memory-context/`：23 个根/英文文档中含 12 个 `phase-3.*` 微型增补（`4,694` 行，占比 `52.2%`）。
  - `05-memory-runtime/`：`phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md`。
  - `08-bmcp-protocol/`：16 个根/英文文档共 `12,051` 行（超过 `02`+`03`+`05`+`07`+`09`+`10` 六层总和 `10,889` 行），主要膨胀源为 `phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md`（`2,827` 行）及机器审计台账 `schema-nonempty-audit*.md`（中英合计 `11,560` 行）。
- **不变量与阶段二延后**：强制满足 `I-01`（单一权威事实源）与 `I-23`/`I-24`（双语一致性）；对热点主规范的物理合并与归档延后至在途 PR 合入后的阶段二执行以避免冲突。

## 2. 收敛与退役规则（`04`/`05`/`06`）
1. **禁止以索引替代收敛**：仅新增目录索引（如 `#3068`）MUST NOT 替代将有效规范条款并入各层主规范（`compiler-overview.md`、`context-architecture.md`、`context-versioning.md`）。
2. **有效条款并入**：所有仍生效的 `phase-3.*` 规范不变量与字段契约 MUST 携带明确来源标签并入所属层主规范。
3. **历史过程文档退役**：历史阶段验收说明与被替代微型增补 MUST 统一标记 `Superseded` 或移出活跃规范根目录，并禁止继续新增 `phase-3.x.y-*` 碎片补丁。

## 3. `08-bmcp-protocol` 规范瘦身规则
1. **审计台账解耦**：纯机器生成审计台账（`schema-nonempty-audit.md` 与 `.zh-CN.md`，`11,560` 行）MUST 从活跃协议规范根目录降级移至生成/归档台账存储。
2. **巨型增补拆分**：`phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md`（`2,827` 行）MUST 拆分为可独立审查的最小契约条款或直接并入 BMCP 核心协议规范。

## 4. 可证伪验证门禁（`GATE-ARCH-SLIM-01..04`）
| 门禁编号 | 验证目标 | 通过判据 |
| --- | --- | --- |
| `GATE-ARCH-SLIM-01` | `phase-3.*` 退役台账（`04`/`05`/`06`） | 32+ 篇 `phase-3.*` 增补 `100%` 归类为“已并入主规范”或 `Superseded`/已归档。 |
| `GATE-ARCH-SLIM-02` | `08-bmcp-protocol` 台账解耦 | `schema-nonempty-audit*.md` 迁出活跃规范根，零机器台账混置规范正文。 |
| `GATE-ARCH-SLIM-03` | 量化减熵目标 | `04`/`06`/`08` 活跃规范文件数与行数较基线（`6,067`/`4,694`/`12,051`）严格净减少。 |
| `GATE-ARCH-SLIM-04` | 双语一致性（`I-23`/`I-24`） | `docs/en/` 与 `docs/zh-CN/` 结构与状态 `100%` 对齐。 |
