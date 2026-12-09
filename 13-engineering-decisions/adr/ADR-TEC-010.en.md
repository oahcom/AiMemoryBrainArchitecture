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

- **Status**: `PROPOSED` (Candidate 2026 selection baseline pending independent Owner review and freeze sign-off; authoring this record does not constitute approval or runtime implementation)
- **Related Issue**: `#3142` (Refs `#1865`, `13-engineering-decisions/decision-register.en.md` §6)

## Context

Security governance requires unified fine-grained authorization, deterministic signature canonicalization, auditable cryptographic erasure, and whole-host rollback defense without assuming universal app-level hardware NV Counter APIs on consumer desktop OSes.

## Decision

Adopts Cedar (CNCF/Rust) policy engine + RFC 8785 JCS/Ed25519 + NIST SP 800-88 Rev.2 DEK crypto-shredding + two-tier anti-rollback (respecting the absence of universal app-level NV Counter APIs on Windows/Apple).

## Considered Options

- **Selected:** `Cedar` (CNCF/Rust) policy engine + `RFC 8785 JCS` / `Ed25519` canonical signing + `NIST SP 800-88 Rev.2` DEK crypto-shredding + two-tier anti-rollback (local gate + independent-fault-domain external Witness, honestly documenting the lack of universal desktop app-level NV Counter APIs).
- **Rejected:** Assuming universal app-level TPM NV Counter APIs on Windows/macOS (non-viable in practice); claiming physical erasure via logical delete or app-level file overwrite alone.

## Consequences

Fully aligns with Owner I authorization and anti-rollback contracts; crypto-shredding is effective only when key custody and destruction are independently verified, and local HMAC anchors never substitute for an external Witness.

## Assumptions

Key custody uses vetted OS Key Stores or external KMS where available; policy evaluation and revocation checks remain strictly fail-closed. Detailed backup/restore procedures and recovery acceptance criteria remain an Owner-owned open item and MUST be resolved before freeze.
