---
document_metadata:
  domain: memory-brain
  role: index
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "8b4588c74312420a9f50a97c67e21db8c6da58c85b406d9b596857fe7c387c2d"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "03-memory-brain/README.md"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: null
      last_verification_note: "Bilingual mirror of a candidate root restored by AID-2026-100; content acceptance and semantic parity review remain pending."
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
    canonical_scope: "Bilingual mirror of 03-memory-brain/README.md"
    canonical_scope_id: "mirror/03-memory-brain/README"
    canonical_scope_keywords:
      - mirror
      - candidate
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "03-memory-brain/README.md"
    en: null
    zh-CN: "docs/zh-CN/03-memory-brain/README.md"
---

> Source revision: `2bde43ec7395caf16c6e8ed59d9526e38dac23eb`

# Memory Brain — Reading Guide

- Document ID: D-READING-GUIDE-001
- Version: 1.0
- Chinese counterpart: [Memory Brain 阅读指南](../../zh-CN/03-memory-brain/README.md)

## Recommended reading order

1. [Memory Brain Overview](memory-brain-overview.md) — authority, scope and A–I boundaries.
2. [Canonical Memory Store](canonical-memory-store.md) — immutable versions, commit and outbox.
3. [Memory Lifecycle Manager](memory-lifecycle-manager.md) — lifecycle versus epistemic status and Forget operation.
4. [Entity and Relationship Manager](entity-and-relationship-manager.md) — identity, typed relations and merge/split history.
5. [Memory Versioning](memory-versioning.md) — revisions, temporal queries and concurrency.
6. [Canonical Commit and Cursor Semantics](commit-cursor-semantics.md) — distinct cursor namespaces.
7. [Forget Fence and Completion Contract](../01-system-architecture/forget-fence-and-completion-contract.md) — D-owned suppression and proof boundary.
8. [Forget Fence Operation and Publication Gate](forget-fence-operation-and-publication-gate.md) — operation-level linearization, race and JF-10/COC decisions.
9. [Memory Brain Guide](memory-brain-guide.md) — informative companion guide to the D-owned source specifications.

## Authority and status

D owns canonical memory identities/versions, lifecycle semantics, canonical cursor semantics, canonical Forget operation/fence and dependency/barrier evidence. D does not own global authorization, PermissionEpoch, global Forget completion, external-copy policy, physical erasure, BMCP wire, ContextVersion or Agent execution.

DECIDED statements in these guides are limited to D's domain authority. Cross-module implementation, Storage atomicity, I policy and runtime conformance remain OPEN unless explicit evidence says otherwise.

## Source revision discipline

Each document records the exact Owner branch and source blob SHA. Re-query the D branch before using these companions as an implementation baseline. A translated document does not merge or approve the source branch.

## Implementation Mapping

| Implementation location | Evidence | Status |
|---|---|---|
| `03-memory-brain/` | The canonical source index identifies source assets and pinned Blob SHAs. | ASSET PRESENT |
| `crates/` | This reading guide does not establish implementation of indexed requirements. | UNKNOWN |
| D-owned lifecycle and Forget behavior | The guide identifies D's authority boundary but does not provide complete runtime conformance evidence. | DOCUMENTED |

## Deviation Register

| ID | Requirement | Evidence | Status |
|---|---|---|---|
| D-DEV-01 | Reading-guide authority statements must remain traceable to canonical source requirements and implementation evidence. | Source references exist; a complete implementation crosswalk is not established. | NOT ESTABLISHED |
| D-DEV-02 | A reading companion must not imply canonical approval or implementation acceptance. | The existing source revision discipline explicitly rejects that implication. | DOCUMENTED |

## Unimplemented Items

| ID | Item | Closure condition |
|---|---|---|
| D-OPEN-01 | Mapping from indexed D source requirements to implementation. | Identify exact implementation artifacts and independently reviewed evidence. |
| D-OPEN-02 | Lifecycle and cursor conformance. | Supply commit-pinned implementation and test evidence. |
| D-OPEN-03 | Forget operation and fence conformance. | Demonstrate required behavior and dependency/barrier evidence under independent review. |
| D-OPEN-04 | Cross-module runtime boundaries. | Obtain separate acceptance from dependency Owners and Governance. |

## Responsibility and Ownership

| Responsibility | Role | Human assignment |
|---|---|---|
| Canonical memory and lifecycle | D — Memory Brain | NEEDS-HUMAN |
| Domain model | B — Domain Model | NEEDS-HUMAN |
| Architecture | A — Architecture | NEEDS-HUMAN |
| Compiler | E — Compiler | NEEDS-HUMAN |
| Context | G — Context | NEEDS-HUMAN |
| BMCP | H — BMCP | NEEDS-HUMAN |
| Security Governance | I — Security Governance | NEEDS-HUMAN |

## Stage-2 Folding & Complete Companion Contract Index (`#4242` SSOT-1)

- **Authority & Retired Drafts**: Primary Root Specs: `memory-lifecycle-manager.md`, `commit-cursor-semantics.md`, `forget-fence-operation-and-publication-gate.md`, `canonical-memory-store.md`, `memory-brain-overview.md`, `memory-brain-guide.md`. Cross-domain Stage-2 back-pointers apply to `04-memory-compiler/`, `05-memory-runtime/`, and `10-storage-consistency/`. Superseded/deprecated root stubs: none active (all 24 root specs active; `#1869`/`#1870` closed umbrella `DEFERRED` clauses tracked in Stage-2 backlog).
- **Newly Indexed Active Companion Contracts (18 added; 24/24 total indexed)**:
  - `archived-restore-evidence-expiry-and-suppression-traversal-contract.md` (`Candidate` / `Normative`)
  - `canonical-delta-api-and-snapshot-replay-contract.md` (`Candidate` / `Normative`)
  - `canonical-read-snapshot-and-bounded-suppression-traversal-contract.md` (`Candidate` / `Normative`)
  - `canonical-sequence-partitioning-and-transactional-outbox-contract.md` (`Candidate` / `Normative`)
  - `canonical-version-layout-cas-contention-and-asof-pagination-contract.md` (`Candidate` / `Normative`)
  - `commit-cursor-contiguity-and-consumer-conformance-contract.md` (`Candidate` / `Normative`)
  - `compile-outbox-forget-race-and-crash-window-contract.md` (`Candidate` / `Normative`)
  - `conflict-set-forget-propagation-and-t1-idempotency-contract.md` (`Candidate` / `Normative`)
  - `event-payload-custody-and-compile-intent-dispatch-contract.md` (`Candidate` / `Normative`)
  - `forget-barrier-dlq-convergence-and-state-machine-unification-addendum.md` (`Candidate` / `Normative`)
  - `forget-fence-producer-admission-and-gate-contract-addendum.md` (`Candidate` / `Normative`)
  - `index-watermark-contiguity-and-consumer-conformance-contract.md` (`Candidate` / `Normative`)
  - `memory-lifecycle-state-and-suppression-addendum.md` (`Non-Canonical` / `Informative`)
  - `multi-policy-domain-forget-coordination-and-jf10-conformance-contract.md` (`Candidate` / `Normative`)
  - `multi-policy-domain-jf10-atomicity-and-xid-recovery-contract.md` (`Candidate` / `Normative`)
  - `producer-barrier-registry-dlq-and-late-derivative-contract.md` (`Candidate` / `Normative`)
  - `proposition-envelope-and-claim-revision-storage-contract.md` (`Non-Canonical` / `Normative`)
  - `snapshot-cadence-offline-replica-forget-and-tombstone-ttl-contract.md` (`Non-Canonical` / `Normative`)
