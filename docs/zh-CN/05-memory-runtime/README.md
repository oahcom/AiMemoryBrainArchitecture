---
document_metadata:
  steward: "Architecture Governance"
  domain: "memory-runtime"
  role: "guide"
  lifecycle:
    approval:
      decision_status: "Approved"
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

# Memory Runtime — 目录索引

> 本页仅为索引。运行时规范根为 runtime-overview.md（AID-2026-113）。

> **AUTHORED_INDEX — 非恢复的规范文件。** 不存在权威源；本文件为新建索引。它仅盘点 2026-11-26 检查时根目录中存在的文档，不建立规范权威，也不代表 Owner 已验收。

## 本目录现有文档

以下五份源文档均为 Draft / Candidate / Informative。其源 blob 固定于 F Owner 分支，且存在双语镜像。逐版本语义审查及 F Owner 验收仍待完成。

| 文档 | 状态与待审事项 | 源 blob |
|---|---|---|
| [Runtime Overview](runtime-overview.md) | Candidate；语义一致性审查及 F Owner 验收待完成 | `b7a948f014c3ad882a35a18bfc8ce025b26ab85a` |
| [Activation Policy Engine](activation-policy-engine.md) | Candidate；F Owner 验收及 watermark 证明待完成 | `b7f5d85468f5262e472769a1991b812ac4a64f5b` |
| [Retrieval Engine](retrieval-engine.md) | Candidate；逐版本语义审查及 F Owner 验收待完成 | `1fbfc0ff07b66c0ff68c3cea5271261c9d7fc0af` |
| [Runtime Scheduling](runtime-scheduling.md) | Candidate；逐版本语义审查及 F Owner 验收待完成 | `ca35d8cddd012c1ff067328ee22177f57c40ae36` |
| [Working Set and Cache](working-set-and-cache.md) | Candidate；逐版本语义审查及 F Owner 验收待完成 | `a934491950c876701e8ac592a0e6aaea983b44e3` |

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
| Phase 3.8.1 R-1.2.17 Fence-Aware Activation and Retrieval Convergence | 设计阶段已批准 | 尚未验证；§1.3 闭合条件待完成 |

## 实现映射

| Runtime 职责 | 来源 / 实现 | 证据 | 状态 |
|---|---|---|---|
| Runtime 目录索引 | `05-memory-runtime/README.md` | 目录清单 | DOCUMENTED |
| Fence-aware 激活与检索 | `phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md` | Pillar A commit `8b85ab6de2` | DOCUMENTED |
| Runtime 激活实现 | UNKNOWN | 需要源代码映射与测试 | UNKNOWN |
| 检索实现 | UNKNOWN | 需要源代码映射与测试 | UNKNOWN |
| Forget Fence 消费 | UNKNOWN | 需要 Currentness 与 Anti-rollback 测试 | UNKNOWN |
| Runtime/Compiler 接口 | UNKNOWN | 需要接口与集成证据 | UNKNOWN |

## 偏差登记

| ID | 要求 | 当前证据 | 状态 |
|---|---|---|---|
| MR-DEV-01 | Runtime 激活必须遵守适用的 Forget Fence 状态 | 已有 Convergence 文档；未提供代码证据 | NOT ESTABLISHED |
| MR-DEV-02 | 检索必须遵守 Fence-aware Currentness | 已有 Convergence 文档；未提供可执行证据 | NOT ESTABLISHED |
| MR-DEV-03 | Runtime 行为必须符合 Compiler 输出契约 | 未提供 | NOT ESTABLISHED |

## 未实现项

| ID | 项目 | 状态 | 关闭条件 |
|---|---|---|---|
| MR-OPEN-01 | Runtime 模块到源代码的映射 | UNKNOWN | 源代码检查 |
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
