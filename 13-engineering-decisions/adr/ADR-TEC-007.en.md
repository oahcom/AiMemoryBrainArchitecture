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

MCP 2026-07-28 and later no longer require the `initialize` / `notifications/initialized` handshake as a prerequisite for request processing; this change does not remove the legacy stateful Streamable HTTP session mechanism. When that legacy session mechanism is used, `Mcp-Session-Id` continues to associate successive HTTP requests with the same logical session. Cross-Agent delegation also carries `contextId` confusion and privilege-escalation risks.

## Decision

Align with MCP's versioned initialization semantics: for versions `2025-11-25` and earlier, the initialization handshake sequence MUST be completable within the same continuing logical session; for versions `2026-07-28` and later, request processing MUST NOT require a preceding `initialize` request or `notifications/initialized` notification. A stateful Streamable HTTP session using the legacy session mechanism MUST use `Mcp-Session-Id` to associate successive HTTP requests with the same logical session; that logical session MUST NOT be equated with or depend on one continuously open physical TCP connection. Also align with Streamable HTTP, `server/discover`, `io.modelcontextprotocol/tasks`, explicit Handles, and A2A v1.0.0 cross-Agent security boundaries.

## Considered Options

- **Selected:** JSON/Streamable HTTP aligned to MCP 2026-07-28 (`server/discover`, `CacheableResult`, `io.modelcontextprotocol/tasks`, CIMD, server-issued explicit Handles) + A2A v1.0.0 cross-Agent boundaries (prohibiting `contextId` as tenant/auth key; enforcing gateway OAuth/mTLS and multi-hop OBO chains).
- **Rejected:** Treating the absence of a mandatory initialization handshake as removal of the legacy stateful Streamable HTTP session mechanism; trusting bare payload `contextId` as an authorization boundary.

## Consequences

The protocol permits self-contained request processing while retaining logical-session continuity when the legacy session mechanism is used, without depending on one physical TCP connection; this supports horizontal scaling and stateless re-entry. Wire-level freezes remain governed by Owner H contracts.

## Assumptions

JSON remains the default canonical encoding with a versioned extension slot for future binary codecs; legacy stateful clients are isolated under explicit compatibility rules.
