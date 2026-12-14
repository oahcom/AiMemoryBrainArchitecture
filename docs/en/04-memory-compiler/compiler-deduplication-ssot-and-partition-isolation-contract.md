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
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2027-520/session-evidence.md"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Language mirror pinned to root blob fedd176ffb79949b7f3f03c5ee47537d9ed0d02f; created for Issue #3250 under AID-2027-520."
    usage_status: Superseded
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Compiler Deduplication SSOT and Partition Isolation Contract"
    canonical_scope_id: "memory-compiler/compiler-deduplication-ssot-partition-isolation"
    canonical_scope_keywords:
      - "memory-compiler"
      - "deduplication"
      - "partition-isolation"
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: "04-memory-compiler/compiler-deduplication-ssot-and-partition-isolation-contract.md"
    en: null
    zh-CN: "docs/zh-CN/04-memory-compiler/compiler-deduplication-ssot-and-partition-isolation-contract.md"
---
# Compiler Deduplication SSOT and Partition Isolation Contract

> **SUPERSEDED (Layer-04 Deduplication SSOT Unification, 2026-12-12):** This Issue `#3250` candidate draft is **Superseded / Non-Canonical / Informative**. The sole Canonical SSOT for Layer-04 compile-time candidate deduplication is [`04-memory-compiler/compilation-deduplication-and-required-preservation-contract.md`](compilation-deduplication-and-required-preservation-contract.md) (`MC-DEDUP-001`).
- Source: [Normative source specification](../../../04-memory-compiler/compiler-deduplication-ssot-and-partition-isolation-contract.md)
- Source revision: fedd176ffb79949b7f3f03c5ee47537d9ed0d02f
- Chinese counterpart: [Compiler Deduplication SSOT and Partition Isolation Contract](../../zh-CN/04-memory-compiler/compiler-deduplication-ssot-and-partition-isolation-contract.md)
- Status: Under-Review (Core-Arch P1 remediation for Issue #3250; preserves 24 architecture invariants I-01 through I-24).; Owner: Session E — Memory Compiler.
## 1. SSOT Conflict Resolution
- `04-memory-compiler/decision-change-log.md` previously stated that no global content-deduplication rule is inferred, whereas `crates/memory-compiler/src/pipeline.rs` implemented an unscoped global Union-Find pass over `(same_content || same_identity_revision)` without `tenant_id`, `policy_domain`, or `scope_id`, retaining `*group.first()` and silently dropping `required: true` or higher-revision entries before `trim_to_budget`.; Global cross-partition deduplication is **FORBIDDEN**. The compiler MUST NOT merge or deduplicate entries across distinct `(tenant_id, policy_domain, scope_id)` boundaries.; Any compile-time deduplication pass MUST operate strictly within an explicit `PartitionKey { tenant_id, policy_domain, scope_id }`, and every candidate entry MUST carry a non-empty `PartitionKey` before entering deduplication.; This contract supersedes any informal inference in `decision-change-log.md` and binds the compiler pipeline specification to partition-scoped deterministic deduplication.
## 2. Partition-Scoped Equivalence and No Transitive Closure
- Within a single `PartitionKey`, equivalence MUST be evaluated only on explicit, non-transitive predicates (`exact_content_digest` or `canonical_identity_revision`) scoped to that partition.; The compiler MUST NOT construct transitive closure equivalence chains (such as Union-Find bridging `same_content || same_identity_revision` across unrelated entries).; Entries with differing `tenant_id`, `policy_domain`, or `scope_id` MUST remain isolated even when their normalized content hashes or identity strings match.
## 3. Deterministic Representative Selection and Required Preservation / Lineage Auditability and Invariant Preservation (I-07, I-08)
- Within a valid partition-scoped equivalence class, the compiler MUST select the surviving representative deterministically using the total order: `(required == true DESC, authority_revision DESC, trust_tier DESC, canonical_entry_id ASC)`.; The compiler MUST NOT use insertion-order `*group.first()` selection or arbitrary hash-map iteration order to choose a surviving representative.; Every entry marked `required: true` MUST be preserved through deduplication and MUST NOT be silently evicted before `trim_to_budget`.; If multiple `required: true` entries share an equivalence key inside the same `PartitionKey`, the compiler MAY emit a structured diagnostic warning (`compiler.dedup.multiple_required_in_partition`) while retaining all `required: true` entries for downstream budget accounting.; Whenever two or more non-required entries within the same `PartitionKey` are consolidated into a single representative, the compiler MUST record all consolidated entry identifiers in `merged_lineage_refs` on the compilation receipt.; Deduplication MUST NOT mutate Canonical Memory (I-07) and MUST NOT bypass or weaken `ForgetFence` lineage visibility (I-08).; This contract strictly preserves the 24 existing architecture invariants (I-01 through I-24) and introduces zero new invariants.
