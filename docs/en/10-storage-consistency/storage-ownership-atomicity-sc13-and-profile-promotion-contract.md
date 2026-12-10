---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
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
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3102"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "English mirror of companion architecture contract for Issue #3102 (CF-005/CF-007/CF-014, #1867); pending independent review and Owner ratification."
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
    canonical_scope: "Storage row ownership, physical atomicity boundaries, SC-13 restore authority alignment, and Phase 1 vs Phase 2+ profile promotion gates"
    canonical_scope_id: "consistency-recovery/storage-ownership-atomicity-sc13-and-profile-promotion-contract"
    canonical_scope_keywords:
      - row-ownership
      - physical-atomicity
      - sc-13-restore
      - forget-fence
      - profile-promotion
      - l4-assurance
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "10-storage-consistency/storage-ownership-atomicity-sc13-and-profile-promotion-contract.md"
    en: null
    zh-CN: "docs/zh-CN/10-storage-consistency/storage-ownership-atomicity-sc13-and-profile-promotion-contract.md"
---

# Storage Row Ownership, Physical Atomicity, SC-13 Restore, and Profile Promotion Contract

- Source: [Normative source specification](../../../10-storage-consistency/storage-ownership-atomicity-sc13-and-profile-promotion-contract.md)
- Source revision: c0f615ebd34200be1372536ea1b3109430f29ff3
- Chinese counterpart: [存储行所有权、物理原子性、SC-13 恢复与配置晋升契约](../../zh-CN/10-storage-consistency/storage-ownership-atomicity-sc13-and-profile-promotion-contract.md)

**Authority & Scope:** Companion normative architecture specification under `10-storage-consistency/` closing the architectural definition boundary of Issue `#3102` (`CF-005`, `CF-007`, `CF-014`, `#1867`). This document complements `storage-physical-consistency-contract.md` without modifying or superseding it (Stage-2 back-link is deferred to avoid concurrent edit overlap with open PR `#3867`). It operates strictly within existing invariants `I-01`–`I-24`, introduces no new invariant, and binds no implementation crates or engine-specific physical file artifacts. It does not promote any Candidate or Draft contract to Approved, close implementation evidence, or claim backend conformance.

## 1. Logical Row Ownership and Physical Atomicity (CF-007)

The logical owner of a row or state transition is determined by the domain fact represented, not by the database file, table name, adapter, or transaction that persists it. The following ownership split is mandatory:

| Record or fact | Sole logical authority | Storage responsibility | Prohibited interpretation |
|---|---|---|---|
| Canonical identity, lifecycle, `CanonicalCommitCursor`, `ForgetFence`, target-set lineage, Producer Admission ledger, and Producer Registration receipt | Owner D | Persist the D-issued values atomically with the relevant physical write set; expose only after durable commit. | Storage MUST NOT mint, increment, repair, reinterpret, or independently advance D identity, cursor, producer-admission, or fence values. |
| Authorization, revocation, and `PermissionEpoch` | Owner I | Persist or validate the exact I-issued epoch/reference required by the operation and bind it to the durable receipt. | A Storage-local flag, D cursor, or backup metadata MUST NOT substitute for I authorization. |
| Compiler execution state/evidence and durable ingress `AcceptedReceipt` | Owner E | Persist only the E-owned compiler state and agreed physical intent/ingress-receipt records. | A physical receipt MUST NOT promote compiler, canonical, producer-admission, or publication state. |
| Context and delivery projection | Owner G | Persist the agreed G-owned physical records and preserve their transaction boundary. | Storage success MUST NOT be interpreted as Delivered or Applied. |
| Atomic transaction, durable commit-log position, checkpoint, visibility pointer, and storage receipt | Storage execution role | Enforce atomicity, durability ordering, hidden-before-commit visibility, and deterministic recovery evidence. | Storage metadata MUST NOT become a domain authority or a substitute for Owner-issued proof. |

A transaction MUST contain every physical record required by its owning domain's accepted write-set contract, including the immutable payload, guarded head/pointer update, owner-issued identity references, idempotency result, durable receipt, and required outbox/intent rows. All such records MUST commit atomically within the declared resource boundary. If a write set crosses resources, it is not a single ACID transaction: a separately accepted coordinator protocol, durable participant decisions, idempotent replay, and a hidden-until-terminal visibility gate are required. Without them, the operation MUST remain `UNKNOWN` and hidden.

The Storage adapter MUST NOT claim ownership merely because it stores a row. Table placement and adapter boundaries are physical implementation choices; they cannot transfer D/E/G/I domain authority. A missing or ambiguous authority proof, failed CAS, partial write, or uncertain commit MUST leave the affected operation unpublished and fail closed.

## 2. SC-13 Restore Forget Authority Alignment and Crash/Failover Boundary (CF-007, #1867)

SC-13 restore validation MUST use two independent current authority anchors before activation: (1) Owner D's authoritative `ForgetFence` generation, target-set digest, and lineage/high-water proof; and (2) Owner I's independent `PermissionEpoch`/revocation anchor and lineage proof. Backup-embedded values are comparison evidence only. Neither anchor may be derived from the backup, a Storage-local sequence, the other Owner's value, or a locally reconstructed maximum.

The restore manifest, artifact digest, tenant/namespace, target scope, schema generation, D anchor, I anchor, and resolved activation path MUST identify the exact same restore artifact. Missing, stale, ahead-of-authority, conflicting, unverifiable, or cross-lineage values; path substitution; or partial activation MUST reject or quarantine the restore. Activation is atomic with the validated path/metadata binding. Before and after activation, ordinary reads, retrieval, indexing, compilation, publication, delivery, and canonical mutation remain blocked until both authority lineages and all required projections are reconciled and a catch-up proof binds the exact artifact, scope, D/I high-waters, applied range, and zero unresolved targets.

After process crash, host restart, or coordinator failover, the successor MUST retain the deny/visibility barrier, fence the stale lease holder, resolve the original operation identity and durable terminal decision, re-read both D and I anchors, reconcile every affected projection, and verify the catch-up proof before releasing the barrier. A timeout, missing acknowledgement, lease expiry, absent local row, or partial participant success is not proof of `ABORT` or `COMMIT`. If either authority or the recovery cut is unavailable or ambiguous, the system MUST remain `UNKNOWN`, inactive/hidden, and fail closed. Recovery MUST NOT mint a replacement operation identity or lower an authority high-water.

## 3. Phase 1 Local-First vs. Phase 2+ Server Profile and L4 Architecture Promotion Gates (CF-014)

| Dimension | Phase 1 Local-first embedded profile | Phase 2+ server-backed profile (candidate boundary) |
|---|---|---|
| Persistence topology | Single-node embedded transactional store baseline (SQLite-class local-first profile), durable commit log, and one serialized writer unit-of-work boundary without binding engine-specific file or pragma artifacts here. | Multi-node or server-backed relational engine profile (PostgreSQL-class server profile candidate boundary only); defining promotion gates here does NOT select, ratify, or approve any server engine in advance. |
| Atomicity | One short local transaction per declared single-resource write set; persistent intent/lease records and later visibility flip where reconciliation is needed. | Must prove the candidate engine's transaction scope, isolation, durability, failover, and recovery semantics against the same Owner contracts. |
| Forbidden assumption | No network or coordinator wait while a local write transaction is open; no cross-resource ACID claim. | No claim that adopting a server-backed relational engine alone supplies distributed consensus, cross-store atomicity, global authority, or pre-approved engine selection. |
| Promotion gate | Phase 1 embedded profile remains the frozen baseline design target; runtime conformance requires separate reproducible evidence. | Requires an explicit Owner-ratified ADR for L4 architecture promotion, Owner D/E/G/I boundary review, migration/rollback plan, crash/failover and SC-13 restore evidence, and independent acceptance before production use. |

**Phase 2+ server-profile candidate boundary & L4 architecture promotion prerequisites (CF-014):** Any Phase 2+ server-backed profile (including a PostgreSQL-class server profile candidate) is strictly bounded as an unratified architecture candidate. Promoting a Phase 2+ server profile to L4 architecture acceptance MUST satisfy all five prerequisites:

1. An explicit Owner-ratified Architecture Decision Record (ADR) scoping deployment topology, tenant isolation, and non-goals;
2. Owner D, E, G, and I boundary review confirming zero transfer of domain authority or `ForgetFence`/`PermissionEpoch` issuance to Storage;
3. Reproducible transactional isolation, durable commit-log persistence, crash/failover, and SC-13 dual-anchor restore conformance evidence against the same Owner contracts;
4. A verified migration and rollback runbook preserving hidden-before-commit visibility;
5. Where L4 Media-Level Irrecoverability is claimed, a verified encryption and irreversible key-destruction design with independent evidence.

Storage Forget assurance remains a separate four-level ladder: L1 Logical Suppression, L2 Index Erasure, L3 Storage Artifact Purge, and L4 Media-Level Irrecoverability. Unencrypted storage artifacts MUST NOT claim L4. L4 requires a verified encryption design and evidence that all relevant keys have been irreversibly destroyed; deleting primary store, durable commit-log, auxiliary persistence artifacts, backups, or index files alone is insufficient. A profile or document declaration is not evidence that any assurance level has been achieved.

## 4. Acceptance Boundary and Non-Claims

This Stage-1 companion contract closes the architecture-definition scope of Issue `#3102` (`CF-005` navigation alignment via `10-storage-consistency/README.md`, `CF-007` D/Storage ownership & SC-13 restore/failover boundary, and `CF-014` Phase 1 vs. Phase 2+ L4 architecture promotion gates) with zero concurrent edit overlap against open PR `#3867`. Integration with `storage-physical-consistency-contract.md` is anchored immediately through the authoritative layer index `10-storage-consistency/README.md`; a non-substantive Stage-2 back-link inside `storage-physical-consistency-contract.md` is explicitly deferred until PR `#3867` merges. Backend conformance, crash/power-loss tests, restore execution, physical artifact purge, and L4 key-destruction evidence remain separate verification gates and MUST remain unverified until independently demonstrated.
