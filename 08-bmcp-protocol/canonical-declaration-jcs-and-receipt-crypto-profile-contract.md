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
        - "Issue #3630 (PG6-03): CanonicalDeclarationJcsProfileV1, IdempotencyKeyProfileAndReceiptCryptoV1, and SinglePathReplayDispositionAdjudicationV1"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3630 (PG6-03); runtime conformance remains OPEN/Unverified."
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
    canonical_status: "Canonical"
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
    source: null
    en: "docs/en/08-bmcp-protocol/canonical-declaration-jcs-and-receipt-crypto-profile-contract.md"
    zh-CN: "docs/zh-CN/08-bmcp-protocol/canonical-declaration-jcs-and-receipt-crypto-profile-contract.md"
  steward: "Owner H (Primary: BMCP Protocol), Owner A, Owner C, Owner D, Owner G, Owner I"
---

# Canonical Declaration JCS/I-JSON Profile, 128-Bit Idempotency Entropy, and Ed25519 Domain-Separated Receipt Contract (`PG6-03`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3630` / `PG6-03`)
> **Authority & Boundaries**: Complements `08-bmcp-protocol/delivery-replay-and-currentness.md`, `08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md`, and `07-agent-integration/adapter-capability-tiers.md` via deferred Stage-2 back-links. Non-overlapping delegation: 5D `IdempotencyNamespace` (`PG4-02`), Compiler `CandidateEnvelope` (`CM17-04`). Strictly binds to `I-10`, `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`; does **not** introduce `I-25`.

## 1. `CanonicalDeclarationJcsProfileV1`

- **Strict I-JSON & JCS Parsing**: Lexer-level duplicate-key rejection (RFC 7493), UTF-8 without BOM, mandatory NFC normalization, reject lone surrogates, reject `-0.0`, enforce IEEE-754 safe integer range `±(2^53 - 1)`, and RFC 8785 JCS UTF-16 code-unit key ordering.
- **Digest Scope & Algorithm**: Explicit allowlisted payload fields ONLY; strictly excludes `["correlation_id", "traceparent", "message_id", "attempt_number", "transport_sent_at", "receipt"]`. Digest: `SHA-256("AIMBA:CANON_DECL:V1\x00" || JCS_BYTES)` (FIPS 180-4).

## 2. `IdempotencyKeyProfileAndReceiptCryptoV1` & `SinglePathReplayDispositionAdjudicationV1`

- **128-Bit CSPRNG Entropy Floor**: `min_csprng_entropy_bits: 128` — explicitly rejects raw UUIDv4 (122-bit random) and raw UUIDv7 (<=74-bit random, RFC 9562); permits only `b64url_csprng_128_plus`, `hex_csprng_128_plus`, and `time_ordered_prefixed_csprng`.
- **Ed25519 Domain-Separated Receipts**: `ed25519-domsep-v1` (optional `ed25519ctx-v1`) with `domain_separation_context: "AIMBA:BMCP:RECEIPT:V1|<env_id>|<namespace_5d_digest>|<operation_kind>"` (strictly `<= 255 bytes`); verification failure fails closed.
- **Single-Path Replay Adjudication**: C and H share ONE authoritative `NEW | DUPLICATE | CONFLICT` pipeline (`forbid_h_side_bypass_branch: true`, `idempotency_key != message_id`).
- **9 Fail-Closed Error Codes**: `ERR_CANON_REPLAY_DUPLICATE_KEY`, `ERR_CANON_REPLAY_UNICODE_INVALID`, `ERR_CANON_REPLAY_NUMBER_INVALID`, `ERR_CANON_REPLAY_SCHEMA_VIOLATION`, `ERR_CANON_REPLAY_KEY_ENTROPY_LOW`, `ERR_CANON_REPLAY_MESSAGE_ID_AS_KEY`, `ERR_CANON_REPLAY_DIGEST_CONFLICT`, `ERR_CANON_REPLAY_IN_FLIGHT_RETRYABLE`, `ERR_CANON_REPLAY_RECEIPT_SIG_INVALID`.

## 3. Falsifiable Acceptance Gates (`GATE-PG6-03-01`..`06`)

- `GATE-PG6-03-01`: Duplicate keys, non-NFC Unicode, lone surrogates, `-0.0`, or `2^53` overflow trigger `ERR_CANON_REPLAY_DUPLICATE_KEY` / `UNICODE_INVALID` / `NUMBER_INVALID`.
- `GATE-PG6-03-02`: Mutating only excluded fields preserves byte-identical `SHA-256`; mutating any allowlisted field triggers `ERR_CANON_REPLAY_DIGEST_CONFLICT`.
- `GATE-PG6-03-03`: Raw UUIDv4/UUIDv7 or `idempotency_key == message_id` triggers `ERR_CANON_REPLAY_KEY_ENTROPY_LOW` / `MESSAGE_ID_AS_KEY`.
- `GATE-PG6-03-04`: Cross-`env_id`/namespace receipt replay or `>255`-byte domain context triggers `ERR_CANON_REPLAY_RECEIPT_SIG_INVALID`.
- `GATE-PG6-03-05`: Static check verifies C and H share `SinglePathReplayDispositionAdjudicationV1` with zero H-side bypass branches.
- `GATE-PG6-03-06`: Bilingual `docs/en/` & `docs/zh-CN/` parity and golden test vector declarations match 100% (`I-23`/`I-24`).
