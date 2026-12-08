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

MCP 2026-07-28 removes legacy protocol-level stateful sessions and `initialize` handshakes in favor of stateless explicit Handles; cross-Agent delegation also carries `contextId` confusion and privilege-escalation risks.

## Decision

Aligns with the MCP 2026-07-28 stateless specification (Streamable HTTP + `server/discover` + `io.modelcontextprotocol/tasks` + explicit Handles) and A2A v1.0.0 cross-Agent security boundaries.

## Considered Options

- **Selected:** JSON/Streamable HTTP aligned to MCP 2026-07-28 (`server/discover`, `CacheableResult`, `io.modelcontextprotocol/tasks`, CIMD, server-issued explicit Handles) + A2A v1.0.0 cross-Agent boundaries (prohibiting `contextId` as tenant/auth key; enforcing gateway OAuth/mTLS and multi-hop OBO chains).
- **Rejected:** New stateful `Mcp-Session-Id` extensions; trusting bare payload `contextId` as an authorization boundary.

## Consequences

Transport cleanly decouples physical connections from logical state for horizontal scaling and stateless re-entry; wire-level freezes remain governed by Owner H contracts.

## Assumptions

JSON remains the default canonical encoding with a versioned extension slot for future binary codecs; legacy stateful clients are isolated under explicit compatibility rules.
