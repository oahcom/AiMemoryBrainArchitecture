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

# ADR-TEC-007: BMCP Encoding, Transport, and Cross-Agent Boundary

- **Status**: `PROPOSED` (candidate only; pending independent Owner review and freeze sign-off; authoring implies neither approval nor implementation)
- **Related Issue**: `#3142`, `#1865`; register §6

## Context

MCP version changes affect initialization and Streamable HTTP session semantics; legacy compatibility and Cross-Agent delegation require explicit identity, session, and authorization boundaries.

## Decision

Protocol rules are versioned: versions through `2025-11-25` MUST complete initialization within one continuing logical session; `2026-07-28` and later MUST NOT require a prior `initialize` or `notifications/initialized`. Only legacy Streamable HTTP uses `Mcp-Session-Id` across HTTP requests, and its logical session MUST NOT depend on a continuously open TCP connection. Newer Streamable HTTP is stateless; cross-request state uses only explicit server-issued Handles. Aligns with `server/discover`, `CacheableResult`, `io.modelcontextprotocol/tasks`, CIMD, and A2A v1.0.0: `contextId` is not a tenant/auth key, and delegation requires gateway OAuth/mTLS plus multi-hop OBO chains.

## Considered Options

- **Rejected:** Misrepresenting stateless Streamable HTTP in MCP `2026-07-28` and later as retaining legacy protocol-level sessions; trusting bare payload `contextId` as an authorization boundary.

## Consequences

The protocol permits self-contained request processing while retaining logical-session continuity when the legacy session mechanism is used, without depending on one physical TCP connection; this supports horizontal scaling and stateless re-entry. Wire-level freezes remain governed by Owner H contracts.

## Assumptions

JSON remains the default canonical encoding with a versioned extension slot for future binary codecs; legacy stateful clients are isolated under explicit compatibility rules.
