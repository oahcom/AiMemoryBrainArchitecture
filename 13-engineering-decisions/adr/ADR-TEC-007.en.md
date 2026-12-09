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

- **Status**: `PROPOSED` (Candidate 2026 selection baseline pending independent Owner review and freeze sign-off; authoring this record does not constitute approval or runtime implementation)
- **Related Issue**: `#3142` (Refs `#1865`, `13-engineering-decisions/decision-register.en.md` §6)

## Context

MCP 2026-07-28 and later no longer require the `initialize` / `notifications/initialized` handshake as a prerequisite for request processing; these versions also remove protocol-level sessions and the `Mcp-Session-Id` header from Streamable HTTP and use stateless request processing; explicit server-issued Handles carry any required cross-request state. `Mcp-Session-Id` applies only to legacy stateful Streamable HTTP sessions through `2025-11-25`. Cross-Agent delegation also carries `contextId` confusion and privilege-escalation risks.

## Decision

Align with MCP's versioned initialization semantics: for versions `2025-11-25` and earlier, the initialization handshake sequence MUST be completable within the same continuing logical session; for versions `2026-07-28` and later, request processing MUST NOT require a preceding `initialize` request or `notifications/initialized` notification. Only legacy Streamable HTTP revisions through `2025-11-25` use stateful protocol sessions, and those sessions MUST use `Mcp-Session-Id` to associate successive HTTP requests with the same logical session; that legacy logical session MUST NOT be equated with or depend on one continuously open physical TCP connection. Streamable HTTP in MCP `2026-07-28` and later removes protocol-level sessions and `Mcp-Session-Id`, processing requests statelessly; explicit server-issued Handles carry any required cross-request state. Also align with `server/discover`, `io.modelcontextprotocol/tasks`, and A2A v1.0.0 cross-Agent security boundaries.

## Considered Options

- **Selected:** JSON/Streamable HTTP aligned to MCP 2026-07-28 (`server/discover`, `CacheableResult`, `io.modelcontextprotocol/tasks`, CIMD, server-issued explicit Handles) + A2A v1.0.0 cross-Agent boundaries (prohibiting `contextId` as tenant/auth key; enforcing gateway OAuth/mTLS and multi-hop OBO chains).
- **Rejected:** Misrepresenting stateless Streamable HTTP in MCP `2026-07-28` and later as retaining legacy protocol-level sessions; trusting bare payload `contextId` as an authorization boundary.

## Consequences

The protocol permits self-contained request processing while retaining logical-session continuity when the legacy session mechanism is used, without depending on one physical TCP connection; this supports horizontal scaling and stateless re-entry. Wire-level freezes remain governed by Owner H contracts.

## Assumptions

JSON remains the default canonical encoding with a versioned extension slot for future binary codecs; legacy stateful clients are isolated under explicit compatibility rules.
