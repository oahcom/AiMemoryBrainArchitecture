---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version:
        scheme: content-hash
        value: "d33b02ec43d13132cd9c9f4f625e4e36770a0b4e26cf49628bf8f1acfb2af6bd"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2027-520/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "语言镜像已绑定根规范 Blob 12668e36160f44ee73b7b14a95a922231b45855d；为 Issue #3250（AID-2027-520）创建。"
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
    canonical_scope: "Compiler Deduplication SSOT and Partition Isolation Contract"
    canonical_scope_id: "memory-compiler/compiler-deduplication-ssot-partition-isolation"
    canonical_scope_keywords:
      - "memory-compiler"
      - "deduplication"
      - "partition-isolation"
      - "ssot"
      - "issue-3250"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/compiler-deduplication-ssot-and-partition-isolation-contract.md"
    en: "docs/en/04-memory-compiler/compiler-deduplication-ssot-and-partition-isolation-contract.md"
    zh-CN: null
---
# Compiler 去重 SSOT 与分区隔离契约

- 源规范：[规范性原文](../../../04-memory-compiler/compiler-deduplication-ssot-and-partition-isolation-contract.md)
- 源版本: 12668e36160f44ee73b7b14a95a922231b45855d
- 英文对照：[Compiler Deduplication SSOT and Partition Isolation Contract](../../en/04-memory-compiler/compiler-deduplication-ssot-and-partition-isolation-contract.md)
- 状态：Under-Review（Issue #3250 的 Core-Arch P1 修复；严格保持 I-01 至 I-24 共 24 条架构不变量）。
- 责任方：Session E — Memory Compiler。

## 1. SSOT 冲突消除

`04-memory-compiler/decision-change-log.md` 此前声明“不推断全局内容去重规则”，而 `crates/memory-compiler/src/pipeline.rs` 却在缺少 `tenant_id`、`policy_domain` 与 `scope_id` 的条件下实现了基于 `(same_content || same_identity_revision)` 的全局 Union-Find 去重，仅保留 `*group.first()`，从而在 `trim_to_budget` 之前静默丢弃 `required: true` 或更高版本条目。

1. **禁止**跨分区全局去重。编译器**不得 (MUST NOT)** 跨越不同的 `(tenant_id, policy_domain, scope_id)` 边界合并或去重条目。
2. 任何编译期去重流程**必须 (MUST)** 严格在显式 `PartitionKey { tenant_id, policy_domain, scope_id }` 内执行，且每个候选条目在进入去重前**必须 (MUST)** 携带非空的 `PartitionKey`。
3. 本契约取代 `decision-change-log.md` 中的非正式推断，并将编译器流水线规范绑定为分区隔离的确定性去重。

## 2. 分区级等价判定与禁止传递闭包

1. 在单个 `PartitionKey` 内，等价性**必须 (MUST)** 仅依据作用域限定在该分区内的显式非传递谓词（`exact_content_digest` 或 `canonical_identity_revision`）进行评估。
2. 编译器**不得 (MUST NOT)** 构造传递闭包等价链（例如通过 Union-Find 跨不相关条目桥接 `same_content || same_identity_revision`）。
3. 具有不同 `tenant_id`、`policy_domain` 或 `scope_id` 的条目**必须 (MUST)** 保持隔离，即使其规范化内容哈希或身份字符串相同。

## 3. 确定性代表选择与必保留约束

1. 在有效的分区级等价类内，编译器**必须 (MUST)** 按全序 `(required == true DESC, authority_revision DESC, trust_tier DESC, canonical_entry_id ASC)` 确定性地选择保留代表条目。
2. 编译器**不得 (MUST NOT)** 使用插入顺序 `*group.first()` 或任意哈希表迭代顺序来选择保留代表条目。
3. 每个标记为 `required: true` 的条目**必须 (MUST)** 在去重过程中被完整保留，且**不得 (MUST NOT)** 在 `trim_to_budget` 之前被静默驱逐。
4. 若同一 `PartitionKey` 内存在多个共享等价键的 `required: true` 条目，编译器**可以 (MAY)** 发出结构化诊断告警（`compiler.dedup.multiple_required_in_partition`），同时保留全部 `required: true` 条目供下游预算统计。

## 4. 谱系可审计性与不变量保持（I-07、I-08）

1. 每当同一 `PartitionKey` 内两个或以上非必需条目被合并为单一代表条目时，编译器**必须 (MUST)** 在编译回执的 `merged_lineage_refs` 中记录所有被合并条目的标识符。
2. 去重操作**不得 (MUST NOT)** 修改 Canonical Memory（I-07），且**不得 (MUST NOT)** 绕过或削弱 `ForgetFence` 谱系可见性（I-08）。
3. 本契约严格保持现有 24 条架构不变量（I-01 至 I-24），不引入任何新增不变量。
