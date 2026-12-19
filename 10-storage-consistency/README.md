---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
  role: index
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
      last_verification_note: "Informative navigation index only; no backend conformance, crash-recovery, power-loss safety, restore correctness or production durability is established."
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
    canonical_scope: "Storage consistency layer navigation and document inventory"
    canonical_scope_id: "consistency-recovery/storage-consistency-layer-index"
    canonical_scope_keywords:
      - storage-atomicity
      - physical-durability
      - transaction-visibility
      - crash-recovery
      - anti-rollback
      - evidence-contract
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: "docs/en/10-storage-consistency/README.md"
    zh-CN: "docs/zh-CN/10-storage-consistency/README.md"
---

# Storage Consistency Layer Index

## Purpose and authority

This document is the authoritative navigation index for the Storage Consistency layer.

The English text in this root document is the source for its two language mirrors. The mirrors provide equivalent reader-facing content and do not establish independent architectural authority.

This index identifies the existing documents, their reading order, their intended responsibilities and the evidence boundaries of this layer.

It is an informative navigation document. It does not supersede, approve or independently modify the authority of any indexed contract.

## Scope

The Storage Consistency layer describes physical obligations required to preserve consistency across storage operations, including:

- Physical transaction atomicity and transaction boundaries.
- Durability, persistence ordering and durable commit receipts.
- Visibility, isolation and prevention of premature exposure of prepared data.
- Crash recovery, checkpointing, log replay and partial-write handling.
- Restore integrity, authority alignment and anti-rollback obligations.
- The evidence contract required to demonstrate physical storage behavior and distinguish verified outcomes from unverified claims.

The layer separates logical Owner authority from physical Storage responsibilities. Storage mechanisms must not be treated as substitutes for independently issued domain authority.

**Explicit non-claims:** The existence of these documents and this index does not establish backend conformance, crash-recovery correctness, power-loss safety, restore correctness, physical erasure or production durability. Those claims require implementation-specific, reproducible evidence and independent verification.

## Document inventory and reading order

This inventory contains only regular files present in the release baseline. Root documents under `10-storage-consistency/` are the maintained specification sources; language mirrors under `docs/en/` and `docs/zh-CN/` are reader-facing counterparts, not independent authorities.

1. [Storage physical consistency contract](storage-physical-consistency-contract.md) — normative candidate contract for transaction boundaries, physical durability, visibility, recovery and authority separation. Its Candidate / Pending-Reapproval status means its requirements are not an approved implementation-conformance claim.
2. [Five-domain physical consistency and global lock order](five-domain-physical-consistency-and-lock-order.md) — Draft normative architecture specification for five storage domains, crash-recovery boundaries and lock ordering.
3. [Unified Forget, RESTORE_FENCED and independent anti-rollback witness contract](unified-forget-restore-fenced-witness-contract.md) — Draft normative architecture target for Forget/restore coordination and independent D/I anti-rollback evidence.
4. [Storage row ownership, physical atomicity, SC-13 restore and profile promotion contract](storage-ownership-atomicity-sc13-and-profile-promotion-contract.md) — Draft normative companion contract converging D/Storage row ownership, physical atomicity boundaries, SC-13 dual-anchor restore/failover alignment, and Phase 1 vs. Phase 2+ L4 architecture promotion gates (`CF-007`, `CF-014`, `#3102`).
5. [This index](README.md) — informative inventory and navigation only; it does not approve, supersede or amend any indexed contract.

The root physical-consistency document is the source for its English and Chinese mirrors. Each companion specification likewise declares its own mirror pair in front matter. Mirror text MUST preserve the root source's meaning and MUST NOT create a second authority.

## Assurance and authority status

The L1–L4 terms are physical Forget-assurance levels, not approval states for this document set:

| Level | Defined assurance | Architecture status in this baseline |
|---|---|---|
| L1 — Logical Suppression | Affected content is denied through logical read/publication gates. | Contractually specified; runtime conformance is not established by this index. |
| L2 — Index Erasure | Applicable derived-index representations are erased or rendered unrecoverable under their contract. | No independent implementation evidence is asserted here. |
| L3 — Storage Artifact Purge | Controlled primary store, durable commit-log, and auxiliary persistence artifacts are purged within the declared scope. | No physical purge evidence is asserted here. |
| L4 — Media-Level Irrecoverability | Verified encryption plus destruction of the relevant keys makes the media contents irrecoverable. | NOT ESTABLISHED. Unencrypted storage artifacts and file deletion MUST NOT claim L4. |

Phase 1 is the single-node Local-first embedded profile described by the consistency contract. A Phase 2+ multi-node or server-backed profile is not implicitly selected by the existence of a document; it requires the explicit profile-promotion gates in the consistency contract. Owner D retains logical CanonicalCommitCursor and ForgetFence authority; Owner I retains authorization and PermissionEpoch authority; Storage is limited to durable persistence, atomicity, visibility and evidence.

## Historical material and authority precedence

Historical review directories (including `reviews/storage-consistency/` and other archived `reviews/` materials), issue descriptions, PR discussions, review notes, archived research and implementation observations outside the maintained root specifications are non-normative evidence or context only. They MUST NOT override a current normative source, create a second state machine, transfer an Owner's authority, or establish implementation conformance. A historical artifact becomes normative only through the repository's explicit governance and bilingual source-update process.

## Indexing convention

This index MUST list only documents that actually exist as regular repository files.

A proposed, planned, discussed, reserved or otherwise nonexistent document MUST NOT be listed as an existing document.

Each inventory entry MUST include:

- Its exact repository-relative destination, expressed as a relative Markdown link.
- Its language or source relationship where applicable.
- One concise statement describing its actual responsibility.

When a document is added, renamed, moved or removed, the root index and both language mirrors MUST be updated together.

An index entry is not evidence that the indexed document's requirements have been implemented or verified.

## Evidence and conformance boundary

The indexed contract describes obligations and the evidence needed to assess them. It does not itself supply implementation evidence.

Evidence used to establish a physical property must identify the relevant backend profile, transaction boundary, test or recovery scenario, observed result and applicable artifact identity.

In particular:

- A successful logical operation does not independently prove physical durability.
- A successful process restart does not independently prove power-loss safety.
- A valid document or metadata record does not prove backend conformance.
- A local sequence or recovered projection does not independently prove anti-rollback correctness.
- A declared recovery procedure does not prove deterministic crash recovery.

Unverified properties MUST remain explicitly unverified until supported by appropriate reproducible evidence.

## Maintenance

This root document is the English source of the bilingual index group.

The English and Chinese mirrors MUST preserve the same heading structure, document inventory, relative-link destinations, scope boundaries and non-claim statements.

The `bilingual_counterpart` declarations MUST remain closed and consistent:

- The root source declares `source: null` and explicitly lists both language mirrors.
- The English mirror identifies this root document as its source, declares `en: null` and lists the Chinese mirror.
- The Chinese mirror identifies this root document as its source, declares `zh-CN: null` and lists the English mirror.

Changes to the inventory or its authority boundaries require corresponding updates to all three index files.

## Stage-2 Folding & Complete Companion Contract Index (`#4242` SSOT-1)

- **Authority & Retired Drafts**: Primary Root Specs: `storage-physical-consistency-contract.md`, `five-domain-physical-consistency-and-lock-order.md`, `storage-ownership-atomicity-sc13-and-profile-promotion-contract.md`, `unified-forget-restore-fenced-witness-contract.md` (Canonical companions: `fts5-physical-erasure-tokenization-and-conformance-contract.md`, `global-admission-barrier-cas-linearizability-and-failover-contract.md`; `phase1-sqlite-intent-lease-short-txn-and-prepared-hidden-contract.md` is a `Non-Canonical` / `Informative` alignment shim pointing to `sqlite-durability-profile-v1-intent-lease-fencing-contract.md` per Issue `#4245`). Superseded/deprecated root stubs: none active (all 24 root specs active).
- **Newly Indexed Active Companion Contracts (20 added; 24/24 total indexed)**:
  - `authoritative-four-axis-watermark-and-version-fence-contract.md` (`Non-Canonical` / `Normative`)
  - `content-addressed-blob-gc-and-schema-migration-contract.md` (`Candidate` / `Normative`)
  - `forget-t2-streaming-and-vector-binary-encoding-contract.md` (`Non-Canonical` / `Normative`)
  - `fts5-physical-erasure-tokenization-and-conformance-contract.md` (`Canonical` / `Normative`)
  - `global-admission-barrier-cas-linearizability-and-failover-contract.md` (`Canonical` / `Normative`)
  - `local-monolith-lifecycle-graceful-drain-and-upgrade-contract.md` (`Candidate` / `Normative`)
  - `offline-anti-rollback-erasure-and-durability-contract.md` (`Non-Canonical` / `Normative`)
  - `phase-1-eventstore-outbox-and-watermark-contract.md` (`Candidate` / `Informative`)
  - `phase-1-forget-projection-and-recovery-contract.md` (`Candidate` / `Informative`)
  - `phase-1-storage-authority-and-boundary-contract.md` (`Candidate` / `Informative`)
  - `phase1-sqlite-intent-lease-short-txn-and-prepared-hidden-contract.md` (`Non-Canonical` / `Informative` alignment shim -> `sqlite-durability-profile-v1-intent-lease-fencing-contract.md`)
  - `physical-consistency-acceptance-fts5-promotion-and-df05-budget-contract.md` (`Candidate` / `Normative`)
  - `schema-versioning-and-fail-closed-migration-contract.md` (`Non-Canonical` / `Normative`)
  - `split-commit-fencing-epoch-and-compensation-recovery-contract.md` (`Candidate` / `Informative`)
  - `sqlite-durability-profile-v1-crash-recovery-and-wal-bound-contract.md` (`Non-Canonical` / `Informative`)
  - `sqlite-durability-profile-v1-intent-lease-fencing-contract.md` (`Non-Canonical` / `Informative`)
  - `storage-connection-local-restore-fence-contract.md` (`Candidate` / `Normative`)
  - `storage-corruption-detection-quarantine-and-shadow-rebuild-contract.md` (`Candidate` / `Normative`)
  - `storage-error-taxonomy-and-retry-budget-contract.md` (`Candidate` / `Normative`)
  - `storage-l1-to-l4-graduation-and-production-realization-contract.md` (`Non-Canonical` / `Normative`)
