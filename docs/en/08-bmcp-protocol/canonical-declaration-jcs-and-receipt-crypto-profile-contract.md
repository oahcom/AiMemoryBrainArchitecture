---
document_metadata:
  domain: "protocol"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3630 (PG6-03): English mirror of canonical declaration JCS/I-JSON profile, 128-bit idempotency key entropy, and Ed25519 domain-separated receipt contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3630 (PG6-03); runtime verification remains OPEN/Unverified."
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
    canonical_status: "Non-Canonical"
    canonical_scope: "RFC 7493 I-JSON / RFC 8785 JCS canonicalization, 128-bit CSPRNG idempotency key floor, Ed25519 domain-separated receipts, and single-path C/H replay adjudication"
    canonical_scope_id: "protocol/canonical-declaration-jcs-receipt-crypto-profile"
    canonical_scope_keywords:
      - "jcs-canonicalization"
      - "idempotency-entropy"
      - "ed25519-receipt"
      - "pg6-03"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "08-bmcp-protocol/canonical-declaration-jcs-and-receipt-crypto-profile-contract.md"
    en: null
    zh-CN: "docs/zh-CN/08-bmcp-protocol/canonical-declaration-jcs-and-receipt-crypto-profile-contract.md"
  steward: "Owner H (Primary: BMCP Protocol), Owner A, Owner C, Owner D, Owner G, Owner I"
---

# Canonical Declaration JCS/I-JSON Profile, 128-Bit Idempotency Entropy, and Ed25519 Domain-Separated Receipt Contract (`PG6-03`)

- Source specification: [Canonical root contract](../../../08-bmcp-protocol/canonical-declaration-jcs-and-receipt-crypto-profile-contract.md)
- Source revision: ff415358dd213a45e71d7772f816df5244ab0cad
- Chinese counterpart: [Canonical Declaration JCS/I-JSON 规范化、128-bit 幂等键熵值与 Ed25519 域分离回执契约](../../zh-CN/08-bmcp-protocol/canonical-declaration-jcs-and-receipt-crypto-profile-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3630` / `PG6-03`; binds to `I-10`, `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`; no `I-25`).

## 1. JCS/I-JSON Canonicalization & 128-Bit Entropy / Ed25519 Receipts

- Enforces RFC 7493 I-JSON + RFC 8785 JCS (reject duplicate keys, non-NFC, lone surrogates, `-0.0`, outside `±(2^53 - 1)`), excludes 6 transport/audit fields, and computes `SHA-256("AIMBA:CANON_DECL:V1\x00" || JCS_BYTES)`.
- Requires `min_csprng_entropy_bits: 128` (rejects raw UUIDv4/UUIDv7) and Ed25519 domain-separated receipts (`<= 255 bytes`).

## 2. Single-Path Replay Adjudication & Gates (`GATE-PG6-03-01`..`06`)

- Single authoritative C/H `NEW | DUPLICATE | CONFLICT` pipeline (`forbid_h_side_bypass_branch: true`, `idempotency_key != message_id`), 9 `ERR_CANON_REPLAY_*` codes, and `GATE-PG6-03-01..06`.
