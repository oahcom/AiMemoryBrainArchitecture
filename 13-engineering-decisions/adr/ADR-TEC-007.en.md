---
document_metadata:
  domain: architecture
  role: decision-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Under-Review
      evidence_reference:
        - "Issue #3366"
      revocation: null
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# ADR-TEC-007: BMCP Encoding, Transport, and Cross-Agent Boundary

- **Status**: `Under-Review` (all Issue `#3366` / `OWNER_RULING_20261202#16` technical ruling clauses — Phase 1 `JSON + RFC 8785 JCS`, Phase 2+ `Deterministic CBOR` / Protobuf canonical-hash ban, `DSSE-v1`+PAE+JCS+TUF outer envelope, and `Streamable HTTP` vs. local IPC boundary — are complete; per GOV-DOC-002 `check_approved_status_provenance.py`, frontmatter `decision_status: Under-Review` is retained until formal Owner H and Architecture Owner human sign-off and approval provenance are recorded rather than machine-stamping `Approved`; cleanly decoupled from post-`#3184` `version-release-policy.yaml` activation and PR `#3597` ownership of `owner-snapshot-namespace-and-fence-currentness-contract.md`; strictly zero new invariants beyond `I-01..I-24`)
- **Related Issue**: `#3366`, `#3145`, `#3142`, `#1865`; register §6; invariants: `I-01`, `I-18`, `I-20`
- **Chinese counterpart / 中文原文**: [ADR-TEC-007.md](ADR-TEC-007.md)

## Context

MCP version changes affect initialization and Streamable HTTP session semantics; legacy compatibility, Cross-Agent delegation, and the repository-wide BMCP artifact cryptographic verification baseline (`PG2-03`) require final decisions on canonical encoding, signable binary codecs, outer signing envelopes, and dual transport abstraction boundaries.

## Decision

1. **Phase 1 Canonical Encoding (`JSON + RFC 8785 JCS`)**: All BMCP Phase 1 canonical hashes, digest bindings, and outer-envelope signed payloads MUST use `JSON + RFC 8785 JCS` (JSON Canonicalization Scheme) for deterministic byte-level canonicalization.
2. **Phase 2+ Signable Binary Encoding (`Deterministic CBOR` Only; Protobuf Prohibited for Canonical Hashing)**: The sole permitted candidate for Phase 2+ signable binary encoding is `Deterministic CBOR` (`RFC 8949 §4.2` / Core Deterministic Encoding, CDE). **Protobuf is explicitly prohibited as canonical hash or cryptographic signature input** because Protobuf serialization is not canonical across implementations (unknown fields, field reordering, map iteration order, and default-value encoding ambiguity).
3. **Repository-Wide Outer Signing Envelope (`DSSE-v1 + PAE + JCS` + TUF Dual-Role)**: Protocol artifacts and governance metadata standardize on the `DSSE-v1` + `DSSEv1-PAE` + `RFC 8785 JCS` outer signing envelope anchored to `TUF-ROOT-METADATA-V1` dual-role quorum (`H_OWNER` + `ARCHITECTURE_OWNER`). Allowed algorithms are `Ed25519` (RFC 8032, preferred) and `ECDSA-P256-SHA256`; `none`, `RSA-PKCS1v1.5`, `SHA-1`, and `Ed25519ph` are explicitly prohibited. `AUTHORITY_SCOPE` and `KEY_SCOPE` are revoked independently, key rotation uses a 30-day overlap window, maximum clock skew is `300s`, offline verification bundles align with Sigstore Bundle semantics, and any verification failure, indeterminate result, unavailable verification service, or missing metadata fails closed (`DENY`). Boundaries with `PG2-04` (SCITT transparency log receipts), `PG2-05` (runtime delegation trust chain), and `PG2-06` (in-toto Statement v1 reusing this DSSE outer envelope) are strictly layered with zero circular dependencies.
4. **Dual Transport Abstraction (`Streamable HTTP` vs Local IPC)**: Remote transport is locked to `Streamable HTTP`, and local inter-process transport is locked to local IPC (`UDS` / `Named Pipe` / `stdio`). Protocol rules are versioned: versions through `2025-11-25` MUST complete initialization within one continuing logical session; `2026-07-28` and later MUST NOT require a prior `initialize` or `notifications/initialized`. Only legacy Streamable HTTP uses `Mcp-Session-Id` across HTTP requests, and its logical session MUST NOT depend on a continuously open TCP connection. Newer Streamable HTTP is stateless; cross-request state uses only explicit server-issued Handles.
5. **Cross-Agent Delegation and Identity Boundary**: Aligns with `server/discover`, `CacheableResult`, `io.modelcontextprotocol/tasks`, CIMD, and A2A v1.0.0: `contextId` is not a tenant/auth key, and delegation requires gateway OAuth/mTLS plus multi-hop OBO chains.

## Considered Options

- **Rejected:** Misrepresenting stateless Streamable HTTP in MCP `2026-07-28` and later as retaining legacy protocol-level sessions; trusting bare payload `contextId` as an authorization boundary.
- **Rejected:** Using Protobuf as canonical hash or cryptographic signature input (violates deterministic byte representation); verifying artifacts without `DSSE-v1` PAE domain separation or weak-algorithm prohibitions (`none`, `RSA-PKCS1v1.5`, `SHA-1`, `Ed25519ph`); conflating remote `Streamable HTTP` with local IPC (`UDS` / `Named Pipe` / `stdio`) authentication and session semantics.

## Consequences

The protocol permits self-contained request processing while retaining logical-session continuity when the legacy session mechanism is used, without depending on one physical TCP connection; this supports horizontal scaling and stateless re-entry. Repository-wide protocol artifacts and downstream `PG2-06` (in-toto Statement v1) share one verifiable `DSSE-v1 + PAE + RFC 8785 JCS` signing foundation. Wire-level freezes and version progression remain governed by Owner H contracts and `version-release-policy.yaml`.

## Assumptions

Phase 1 default canonical encoding is locked to `JSON + RFC 8785 JCS`, and the Phase 2+ signable binary extension slot is restricted solely to `Deterministic CBOR` (RFC 8949 §4.2 / CDE); legacy stateful clients are isolated under explicit compatibility rules.
