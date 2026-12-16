---
document_metadata:
  steward: "Architecture Governance"
  domain: "memory-runtime"
  role: "guide"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: "content-hash"
        value: "935f8f1c5c226e4146b25b8c0fdd9a23e6a4d6c5cdc92daeae7413f876aa4cab"
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "provenance: AUTHORED_INDEX"
        - "directory inventory: 05-memory-runtime/"
        - "source branch: session-f-memory-runtime"
        - "source commit: 1908ce4d233b20f7cafd00cb679affd01bd15174"
        - "authoring date: 2026-11-26"
        - "executing operator: user-authorized operator (delegated by account owner)"
        - "no authoritative source; this file is a newly authored index"
      revocation: null
    evidence_verification:
      verification_status: "Verified"
      last_verified_date: "2026-12-09"
      last_verification_note: "05-memory-runtime 目录导航索引中文镜像已于 2026-12-09 按 Pure-Arch #3121 完成验证；元数据已与根 README 同步。"
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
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
    canonical_scope: "现有 Memory Runtime 候选文档的新建导航索引；不是恢复的源规范"
    canonical_scope_id: "memory-runtime/directory-index"
    canonical_scope_keywords:
      - "documentation-index"
      - "source-provenance"
      - "governance"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Informative"
  bilingual_counterpart:
    source: "05-memory-runtime/README.md"
    en: "docs/en/05-memory-runtime/README.md"
    zh-CN: null
---

- 源规范：[05-memory-runtime/README.md](../../../05-memory-runtime/README.md)
- 源版本：f0b4ffbc09a966c324ac1305ff7b5f6902fb483e
# Memory Runtime — 目录索引

> 本页仅为索引。运行时规范根为 runtime-overview.md（AID-2026-113）。

> **AUTHORED_INDEX — 非恢复的规范文件。** 不存在权威源；本文件为新建索引。它仅盘点 2026-11-26 检查时根目录中存在的文档，不建立规范权威，也不代表 Owner 已验收。

## 本目录现有文档

根目录中以下五份规范设计文档的 front matter 均记录 `decision_status: Under-Review`、`approval_applicability: Not-Applicable-To-Current-Version`、`modification_status: Pending-Reapproval`、`normative_status: Normative`、`canonical_status: Canonical`（其 EN/ZH-CN 镜像记录 `canonical_status: Non-Canonical`）和 `verification_status: Unverified`。历史批准记录及 source-blob pins 仅用于溯源，不会恢复当前 Approved 状态。各文档内部仍可将具体策略、阈值或接口标记为 CANDIDATE、TO_VALIDATE 或 OPEN。`runtime-scheduling.md` 与 `working-set-and-cache.md` 已纳入 `SR15-04` 端侧低功耗运行时、三档 CoDel 硬件画像、四态电源/温控/内存 FSM、抗扫描淘汰（`S3-FIFO`/`W-TinyLFU`）、抗击穿协议（`XFetch` + 按 `tenant+key` 隔离的 Single-Flight）及正式 `Cache Fill Publication Gate` 契约。F Owner 对精确版本的验收及双语语义等价审查仍是单独的待办事项。 Phase 3.8.1-R 收敛契约记录为 `Approved / Canonical / Normative / Verified`（英文主文档；中文镜像 `Approved / Non-Canonical / Informative / Verified`，Architecture Governance 2026-12-09，Pure-Arch #3121），下游代码实现与运行时测试验收仍待完成。

| 文档 | 当前处置 | 源证据 | 双语镜像 |
|---|---|---|---|
| [Runtime Overview](runtime-overview.md) | Under-Review；Pending-Reapproval；Unverified；语义等价与 F Owner 验收待完成 | `session-f-memory-runtime@1908ce4d233b20f7cafd00cb679affd01bd15174`；历史源 blob `b7a948f014c3ad882a35a18bfc8ce025b26ab85a` | [EN](../../en/05-memory-runtime/runtime-overview.md) · [ZH-CN](runtime-overview.md) |
| [Activation Policy Engine](activation-policy-engine.md) | Under-Review；Pending-Reapproval；Unverified；F Owner 验收及 watermark 证据待完成 | 历史源 blob `b7f5d85468f5262e472769a1991b812ac4a64f5b` | [EN](../../en/05-memory-runtime/activation-policy-engine.md) · [ZH-CN](activation-policy-engine.md) |
| [Retrieval Engine](retrieval-engine.md) | Under-Review；Pending-Reapproval；Unverified；逐版本语义审查及 F Owner 验收待完成 | 历史源 blob `1fbfc0ff07b66c0ff68c3cea5271261c9d7fc0af` | [EN](../../en/05-memory-runtime/retrieval-engine.md) · [ZH-CN](retrieval-engine.md) |
| [Runtime Scheduling](runtime-scheduling.md) | Under-Review；Pending-Reapproval；Unverified；含 SR15-04 CoDel 画像与四态电源/温控 FSM；F Owner 验收待完成 | 历史源 blob `ca35d8cddd012c1ff067328ee22177f57c40ae36` | [EN](../../en/05-memory-runtime/runtime-scheduling.md) · [ZH-CN](runtime-scheduling.md) |
| [Working Set and Cache](working-set-and-cache.md) | Under-Review；Pending-Reapproval；Unverified；含 SR15-04 S3-FIFO/W-TinyLFU、XFetch/Single-Flight 与正式发布门；F Owner 验收待完成 | 历史源 blob `a934491950c876701e8ac592a0e6aaea983b44e3` | [EN](../../en/05-memory-runtime/working-set-and-cache.md) · [ZH-CN](working-set-and-cache.md) |
| [Phase 3.8.1 R-1.2.17 Fence-Aware Activation and Retrieval Convergence](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.zh-CN.md) | Approved / Verified（Architecture Governance 2026-12-09，Pure-Arch #3121）；架构文档规范已核验（英文 Canonical / Normative，中文 Non-Canonical / Informative）；下游实现与运行时测试验收待完成 | 规范运行时修订（Owner F/R 2026-12-02；Pure-Arch #3121 已核验 2026-12-09） | [EN](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md) · [ZH-CN](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.zh-CN.md) |

## 治理说明

- 本索引仅用于导航，不修改架构决策或 runtime 合约。
- Candidate / Informative 不等于 Approved 或 Normative。
- 源分支 blob 固定只能证明来源，不能证明已验收或符合生产要求。
- 存在双语镜像不等于语义等价已经得到证明。
- 不得仅凭本索引实现尚未解决的 API、schema、预算或跨 Owner 决策。
- 晋级需要 F Owner 对精确版本进行审查，并取得适用的跨 Owner / Governance 验收。

## 缺失来源与剩余工作

- 未找到权威根目录 README 源 blob；本索引为新建文件。
- 10 份历史源分支候选文档（`session-f-memory-runtime@1908ce4d233b20f7cafd00cb679affd01bd15174`）已按 Pure-Arch #3121 完成逐文件审计；其中 9 份仍未恢复（不在当前 `HEAD` 中）并保持 `Non-Normative` Phase 1 双语豁免，`05-memory-runtime/phase-3.5-forget-suppression-and-cursor-consumption.md` 已恢复至 `HEAD` 并纳入下方 Stage-2 索引（残留未收敛规范条款为 0）：

| 历史候选路径（未恢复） | 源 blob（`1908ce4d`） | 规范条款审计结论 | 处置状态 |
|---|---|---|---|
| `05-memory-runtime/module-baseline-and-redlines.md` | `d4756cabda31` | 0 条 RFC 2119 条款；仅基线红线记录 | `Non-Normative` 豁免（`HISTORICAL_PHASE_RECORD`，#3121 已闭合） |
| `05-memory-runtime/phase-3.5-forget-suppression-and-cursor-consumption.md` | `99f950f9fabe` | 已恢复至 `HEAD`（`Canonical` / `Normative`），并纳入下方 Stage-2 索引 | 已恢复至 `HEAD`（原 `#3121` 豁免） |
| `05-memory-runtime/phase-3.5-reprocessing-change-log.md` | `69df00d94cd6` | 0 条 RFC 2119 条款；历史变更日志 | `Non-Normative` 豁免（`HISTORICAL_PHASE_RECORD`，#3121 已闭合） |
| `05-memory-runtime/phase-3.6-anti-resurrection-reference-model-evidence.md` | `15049d448ace` | 0 条 RFC 2119 条款；参考模型说明 | `Non-Normative` 豁免（`HISTORICAL_PHASE_RECORD`，#3121 已闭合） |
| `05-memory-runtime/phase-3.6-runtime-forget-suppression-and-invalidation.md` | `ce59252dbbdc` | 0 条 RFC 2119 条款；历史阶段记录 | `Non-Normative` 豁免（`HISTORICAL_PHASE_RECORD`，#3121 已闭合） |
| `05-memory-runtime/phase-3.6.4-f-prepared-participant-gid-index-boundary-acceptance.md` | `67e77f783a27` | 0 条 RFC 2119 条款；边界验收记录 | `Non-Normative` 豁免（`HISTORICAL_PHASE_RECORD`，#3121 已闭合） |
| `05-memory-runtime/phase-3.6.5-f-restore-reconciliation-consumer-acceptance.md` | `d630933a2aa7` | 0 条 RFC 2119 条款；消费侧验收记录 | `Non-Normative` 豁免（`HISTORICAL_PHASE_RECORD`，#3121 已闭合） |
| `05-memory-runtime/phase-3.7-f-local-lifecycle-producer-derivative-queue-recall-context-restore.md` | `29e9504c75d7` | 4 条 RFC 2119 条款（L93–95、L104），已由 `phase-3.8.1-r` §2.5 / §3 / §4 吸纳 | `Non-Normative` 豁免（`HISTORICAL_PHASE_RECORD`，#3121 已闭合） |
| `05-memory-runtime/phase-3.8.5-f-storage-logical-serialization-topology-impact-review.md` | `9dae404993d3` | 0 条 RFC 2119 条款；影响评审记录 | `Non-Normative` 豁免（`HISTORICAL_PHASE_RECORD`，#3121 已闭合） |
| `05-memory-runtime/phase-3.8.6-f-review-storage-serialization-anchor.md` | `122238146830` | 0 条 RFC 2119 条款；序列化锚点评审 | `Non-Normative` 豁免（`HISTORICAL_PHASE_RECORD`，#3121 已闭合） |
- F watermark / scanned-through 证据及逐版本 Owner 验收仍未完成。

## 实现映射

| Runtime 职责 | 来源 / 实现 | 证据 | 状态 |
|---|---|---|---|
| Runtime 目录索引 | `05-memory-runtime/README.md` | 目录清单 | DOCUMENTED |
| Fence-aware 激活与检索 | [Phase 3.8.1 R-1.2.17 Fence-Aware Activation and Retrieval Convergence](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.zh-CN.md) — 架构规范已批准并核验（#3121）；下游实现与运行时测试仍未验证 | Pillar A 设计提交 `8b85ab6de2`；Pure-Arch #3121 核验 2026-12-09 | DOCUMENTED（仅架构规范，不构成实现证据） |
| Runtime 激活实现 | `crates/memory-runtime/src/activation_policy.rs`；`crates/memory-runtime/src/forget_fence_activation.rs` | 确定性策略评估器和初始 fail-closed Fence 门禁已存在；完整 Runtime 编排/符合性尚未确立 | PARTIAL |
| 检索实现 | `crates/memory-runtime/src/lib.rs`；`crates/memory-runtime/src/verified_read.rs` | Scope 候选过滤、抑制检查点和 verified-read 准入已存在；完整多通道检索/融合尚未确立 | PARTIAL |
| Forget Fence 消费 | `crates/memory-runtime/src/forget_fence_activation.rs`；`crates/memory-runtime/src/verified_read.rs` | Owner-issued Fence Binding/Currentness 门禁及 Read/抑制检查已存在；完整 BMCP 1.2.17 proof/currentness 闭合尚未确立 | PARTIAL |
| Runtime/Compiler 接口 | UNKNOWN | 需要接口与集成证据 | UNKNOWN |

## 偏差登记

| ID | 要求 | 当前证据 | 状态 |
|---|---|---|---|
| MR-DEV-01 | Runtime 激活必须遵守适用的 Forget Fence 状态 | 已有初始 fail-closed Fence 门禁；端到端 Runtime 编排与符合性尚未确立 | NOT ESTABLISHED |
| MR-DEV-02 | 检索必须遵守 Fence-aware Currentness | 已有 Convergence 文档；未提供可执行证据 | NOT ESTABLISHED |
| MR-DEV-03 | Runtime 行为必须符合 Compiler 输出契约 | 未提供 | NOT ESTABLISHED |

## 未实现项

| ID | 项目 | 状态 | 关闭条件 |
|---|---|---|---|
| MR-OPEN-01 | Runtime 模块到源代码的映射 | PARTIAL | 补全剩余 Runtime/Compiler 接口的映射 |
| MR-OPEN-02 | Fence-aware 激活的可执行验证 | UNKNOWN | 正向与负向测试 |
| MR-OPEN-03 | Fence-aware 检索的可执行验证 | UNKNOWN | Currentness 与陈旧数据测试 |
| MR-OPEN-04 | Compiler/Runtime 集成验证 | UNKNOWN | 端到端集成测试 |
| MR-OPEN-05 | 缺失的源规格 | 参见治理说明 | 逐项确定源规格处置 |

## 责任与归属

| 职责 | 建议角色 Owner | 支持角色 | 人员指派 |
|---|---|---|---|
| Runtime 架构 | A — Architecture | E | NEEDS-HUMAN |
| Memory 激活语义 | D — Memory Brain | A | NEEDS-HUMAN |
| Fence-aware Context 交互 | G — Memory Context | I | NEEDS-HUMAN |
| 安全与撤销约束 | I — Security & Governance | A、G | NEEDS-HUMAN |
| Compiler 输出契约 | E — Memory Compiler | B | NEEDS-HUMAN |

## BMCP 协议版本生命周期兼容义务

Runtime 准入、激活与检索 MUST 执行[生命周期状态机](../../../08-bmcp-protocol/version-lifecycle-state-machine.md)，并以[机器登记簿](../../../08-bmcp-protocol/version-release-policy.yaml)为准。必须区分 Phase 1 Baseline 与 Canonical Current；当 Canonical Current 为 NOT_DECLARED 时仍接受有效 Baseline。当前针对 `Deprecated` 版本的所有新请求 MUST 严格 Fail-closed（拒绝）：目前尚无获批的 `legacy_compat_grant` schema、独立 validator 或运行时执行路径。只有在 grant schema、验证规则及运行时执行路径均获正式批准并启用后，方可在受控兼容窗口内按授权放行 `Deprecated` 新请求。Candidate、Superseded、Archived 版本仍禁止运行时执行。本义务不扩展或重新定义 ForgetFence。这是文档义务，不代表实现已经完成。

## Stage-2 折叠与完整伴随契约索引（`#4242` SSOT-1）

- **主规范权威与废弃旧稿清单**：核心根目录规范：`runtime-overview.md`、`retrieval-engine.md`、`runtime-scheduling.md`、`working-set-and-cache.md`、`activation-policy-engine.md`。废弃旧稿清单：`index-healing-authority-refresh-and-cutover-contract.md`（`usage_status: Superseded`，由 `index-healing-authority-refresh-and-bounded-cutover-contract.md` 替代；41 份 Active + 1 份 Superseded = 42/42 全量建索）。
- **本次补全建索的伴随契约（新增 35 份；总计 42/42 全量建索——41 份 Active + 1 份 Superseded）**：
  - `activation-feature-calibration-conflict-preservation-and-sufficiency-signal-contract.md`（`Canonical` / `Normative`）
  - `activation-two-stage-decision-and-conflict-preservation-contract.md`（`Candidate` / `Normative`）
  - `attention-cost-ledger-and-sufficiency-v2-contract.md`（`Candidate` / `Normative`）
  - `cache-publication-gate-reconnect-and-encrypted-spill-contract.md`（`Candidate` / `Normative`）
  - `coalescing-revocation-isolation-ann-degradation-and-phase1-budget-bounds-contract.md`（`Candidate` / `Normative`）
  - `cross-model-embedding-migration-and-shadow-cutover-contract.md`（`Candidate` / `Normative`）
  - `deterministic-query-routing-and-untrusted-rewrite-isolation-contract.md`（`Canonical` / `Normative`）
  - `edge-low-power-hardware-profiles-and-cache-stampede-contract.md`（`Non-Canonical` / `Normative`）
  - `edge-low-power-runtime-budget-and-degradation-contract.md`（`Candidate` / `Normative`）
  - `embedded-vector-index-selection-and-rebuild-isolation-contract.md`（`Candidate` / `Normative`）
  - `embedding-and-reranker-inference-backend-contract.md`（`Candidate` / `Normative`）
  - `embedding-space-migration-tombstone-compaction-and-roadmap-parity-contract.md`（`Non-Canonical` / `Normative`）
  - `end-to-end-dataflow-latency-budget-and-activation-hysteresis-contract.md`（`Candidate` / `Normative`）
  - `fence-aware-retrieval-and-cache-convergence-contract.md`（`Candidate` / `Normative`）
  - `fence-aware-retrieval-convergence-state-machine-and-bypass-prevention-contract.md`（`Candidate` / `Normative`）
  - `fence-aware-six-checkpoint-closure-and-skew-contract.md`（`Candidate` / `Normative`）
  - `hybrid-index-tombstone-compaction-and-zero-leak-vacuum-contract.md`（`Candidate` / `Normative`）
  - `hybrid-index-tombstone-reclamation-and-vector-migration-contract.md`（`Non-Canonical` / `Normative`）
  - `index-healing-authority-refresh-and-bounded-cutover-contract.md`（`Canonical` / `Normative`）
  - `index-healing-authority-refresh-and-cutover-contract.md`（`Superseded` / `Non-Canonical` / `Informative`）
  - `phase-3.5-forget-suppression-and-cursor-consumption.md`（`Canonical` / `Normative`）
  - `post-rag-tiered-adaptive-runtime-and-three-plane-storage-contract.md`（`Candidate` / `Normative`）
  - `pre-fanout-budget-reservation-cancellation-and-local-vram-offload-contract.md`（`Canonical` / `Normative`）
  - `preflight-matrix-and-stage0-transition-gate-contract.md`（`Candidate` / `Normative`）
  - `preflight-recall-risk-taxonomy-and-preactivation-staleness-contract.md`（`Candidate` / `Normative`）
  - `recall-priority-fairness-and-completeness-envelope-contract.md`（`Candidate` / `Normative`）
  - `retrieval-completeness-early-stop-and-untrusted-rewrite-contract.md`（`Candidate` / `Normative`）
  - `retrieval-fanout-graph-budget-and-fusion-calibration-contract.md`（`Candidate` / `Normative`）
  - `retrieval-freshness-wait-and-sync-class-guarantee-contract.md`（`Candidate` / `Normative`）
  - `runtime-cross-owner-freeze-and-hardware-budget-calibration-contract.md`（`Canonical` / `Normative`）
  - `runtime-multi-tenant-quotas-gpu-isolation-and-cancellation-contract.md`（`Candidate` / `Normative`）
  - `scheduler-budget-reservation-fairness-and-vram-offload-contract.md`（`Candidate` / `Normative`）
  - `scheduler-request-coalescing-partial-cancellation-and-reauth-contract.md`（`Candidate` / `Normative`）
  - `scoped-ann-prefilter-and-conflict-preserving-fusion-contract.md`（`Candidate` / `Normative`）
  - `working-set-cache-partitioning-eviction-and-stampede-contract.md`（`Candidate` / `Normative`）
