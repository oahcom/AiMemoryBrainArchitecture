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

The following inventory reflects the files verified in the locked baseline. It does not include proposed or planned documents.

1. [English physical consistency contract](../docs/en/10-storage-consistency/storage-physical-consistency-contract.md)

   The maintained English contract describing transaction boundaries, durability, visibility, recovery, authority separation and anti-rollback obligations.

2. [Chinese physical consistency contract](../docs/zh-CN/10-storage-consistency/storage-physical-consistency-contract.md)

   The Chinese-language counterpart of the maintained English contract.

3. [Root-level physical consistency contract copy](storage-physical-consistency-contract.md)

   The existing root-level compatibility copy. Its body explicitly marks it as superseded and directs readers to the maintained English contract. It must not be treated as the current authoritative maintained contract.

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
