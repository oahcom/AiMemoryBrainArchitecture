---
document_metadata:
  domain: architecture
  role: decision-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# ADR-TEC-010: Policy Engine, Backup Encryption, Anti-Rollback, and Key Management

- **Status**: `PROPOSED` (candidate only; pending independent Owner review and freeze sign-off; authoring implies neither approval nor implementation)
- **Related Issue**: `#3142`, `#1865`; register §6

## Context

Security governance requires unified fine-grained authorization, deterministic signature canonicalization, auditable cryptographic erasure, and whole-host snapshot rollback defense.

## Decision

Adopts Cedar (CNCF/Rust), RFC 8785 JCS/Ed25519, NIST SP 800-88 Rev.2 DEK crypto-shredding, and two-tier anti-rollback (local validation plus an independent-fault-domain external Witness); it does not assume universal app-level NV Counter APIs on Windows/Apple.

## Considered Options

- **Rejected:** Assuming universal app-level TPM NV Counter APIs on Windows/macOS (non-viable in practice); claiming physical erasure via logical delete or app-level file overwrite alone.

## Consequences

D/I authority separation and restore gates follow `10-storage-consistency/storage-physical-consistency-contract.md` §§6.1–6.3 and its Bug-07 closure; crypto-shredding takes effect only after independent proof of key custody/destruction, and local HMAC never substitutes for the external Witness.

## Assumptions

Key custody uses vetted OS Key Stores or external KMS where available; policy evaluation and revocation checks remain strictly fail-closed. Detailed backup/restore procedures and recovery acceptance criteria remain an Owner-owned open item and MUST be resolved before freeze.
