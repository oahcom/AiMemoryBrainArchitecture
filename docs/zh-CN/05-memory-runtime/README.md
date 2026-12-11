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
        value: "5aed6b3797ee0b660c756d6e6765e7c36c8dd91eae1907dcc114cbbe24cb1ee7"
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
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "AUTHORED_INDEX; no authoritative source exists; this file is a newly authored navigation index. Owner review pending."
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
    canonical_status: "Candidate"
    canonical_scope: "现有 Memory Runtime 候选文档的新建导航索引；不是恢复的源规范"
    canonical_scope_id: "memory-runtime/directory-index"
    canonical_scope_keywords:
      - "documentation-index"
      - "source-provenance"
      - "governance"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "05-memory-runtime/README.md"
    en: "docs/en/05-memory-runtime/README.md"
    zh-CN: null
---

- 源规范：[05-memory-runtime/README.md](../../../05-memory-runtime/README.md)
- 源版本：c93da9d02517e3c09bbbf5bb77e18e6f7bae46fe
# Memory Runtime — 目录索引

> 本页仅为索引。运行时规范根为 runtime-overview.md（AID-2026-113）。

> **AUTHORED_INDEX — 非恢复的规范文件。** 不存在权威源；本文件为新建索引。它仅盘点 2026-11-26 检查时根目录中存在的文档，不建立规范权威，也不代表 Owner 已验收。

## 本目录现有文档

根目录中以下五份规范设计文档的 front matter 均记录 `decision_status: Under-Review`、`approval_applicability: Not-Applicable-To-Current-Version`、`modification_status: Pending-Reapproval`、`normative_status: Normative`、`canonical_status: Canonical`（其 EN/ZH-CN 镜像记录 `canonical_status: Non-Canonical`）和 `verification_status: Unverified`。历史批准记录及 source-blob pins 仅用于溯源，不会恢复当前 Approved 状态。各文档内部仍可将具体策略、阈值或接口标记为 CANDIDATE、TO_VALIDATE 或 OPEN。`runtime-scheduling.md` 与 `working-set-and-cache.md` 已纳入 `SR15-04` 端侧低功耗运行时、三档 CoDel 硬件画像、四态电源/温控/内存 FSM、抗扫描淘汰（`S3-FIFO`/`W-TinyLFU`）、抗击穿协议（`XFetch` + 按 `tenant+key` 隔离的 Single-Flight）及正式 `Cache Fill Publication Gate` 契约。F Owner 对精确版本的验收及双语语义等价审查仍是单独的待办事项。

| 文档 | 当前处置 | 源证据 | 双语镜像 |
|---|---|---|---|
| [Runtime Overview](runtime-overview.md) | Under-Review；Pending-Reapproval；Unverified；语义等价与 F Owner 验收待完成 | `session-f-memory-runtime@1908ce4d233b20f7cafd00cb679affd01bd15174`；历史源 blob `b7a948f014c3ad882a35a18bfc8ce025b26ab85a` | [EN](../../en/05-memory-runtime/runtime-overview.md) · [ZH-CN](runtime-overview.md) |
| [Activation Policy Engine](activation-policy-engine.md) | Under-Review；Pending-Reapproval；Unverified；F Owner 验收及 watermark 证据待完成 | 历史源 blob `b7f5d85468f5262e472769a1991b812ac4a64f5b` | [EN](../../en/05-memory-runtime/activation-policy-engine.md) · [ZH-CN](activation-policy-engine.md) |
| [Retrieval Engine](retrieval-engine.md) | Under-Review；Pending-Reapproval；Unverified；逐版本语义审查及 F Owner 验收待完成 | 历史源 blob `1fbfc0ff07b66c0ff68c3cea5271261c9d7fc0af` | [EN](../../en/05-memory-runtime/retrieval-engine.md) · [ZH-CN](retrieval-engine.md) |
| [Runtime Scheduling](runtime-scheduling.md) | Under-Review；Pending-Reapproval；Unverified；含 SR15-04 CoDel 画像与四态电源/温控 FSM；F Owner 验收待完成 | 历史源 blob `ca35d8cddd012c1ff067328ee22177f57c40ae36` | [EN](../../en/05-memory-runtime/runtime-scheduling.md) · [ZH-CN](runtime-scheduling.md) |
| [Working Set and Cache](working-set-and-cache.md) | Under-Review；Pending-Reapproval；Unverified；含 SR15-04 S3-FIFO/W-TinyLFU、XFetch/Single-Flight 与正式发布门；F Owner 验收待完成 | 历史源 blob `a934491950c876701e8ac592a0e6aaea983b44e3` | [EN](../../en/05-memory-runtime/working-set-and-cache.md) · [ZH-CN](working-set-and-cache.md) |
| [Phase 3.8.1 R-1.2.17 Fence-Aware Activation and Retrieval Convergence](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.zh-CN.md) | Approved（仅设计）/ Unverified；§1.3 闭合条件待完成 | 规范运行时修订（Owner F/R 2026-12-02） | [EN](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md) · [ZH-CN](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.zh-CN.md) |

## 治理说明

- 本索引仅用于导航，不修改架构决策或 runtime 合约。
- Candidate / Informative 不等于 Approved 或 Normative。
- 源分支 blob 固定只能证明来源，不能证明已验收或符合生产要求。
- 存在双语镜像不等于语义等价已经得到证明。
- 不得仅凭本索引实现尚未解决的 API、schema、预算或跨 Owner 决策。
- 晋级需要 F Owner 对精确版本进行审查，并取得适用的跨 Owner / Governance 验收。

## 缺失来源与剩余工作

- 未找到权威根目录 README 源 blob；本索引为新建文件。
- F 清单 15 项中仍有 10 项缺少现存 EN/ZH-CN 配对，继续阻塞。
- F watermark / scanned-through 证据及逐版本 Owner 验收仍未完成。

## 实现映射

| Runtime 职责 | 来源 / 实现 | 证据 | 状态 |
|---|---|---|---|
| Runtime 目录索引 | `05-memory-runtime/README.md` | 目录清单 | DOCUMENTED |
| Fence-aware 激活与检索 | [Phase 3.8.1 R-1.2.17 Fence-Aware Activation and Retrieval Convergence](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.zh-CN.md) — 仅设计；§1.3 闭合条件与实现仍未验证 | Pillar A 设计提交 `8b85ab6de2` | DOCUMENTED（仅设计，不构成实现证据） |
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
