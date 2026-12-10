---
title: MCP Streamable HTTP Security & Multi-Agent MemoryReadPort Isolation Contract
status: Active
owner: Owner H
version: 1.0.0
last_updated: 2026-12-10
domain: protocol
role: normative-standard
lifecycle:
  archival:
    archived_date: null
    archival_reason: null
    archival_reference: null
authority:
  canonical_status: Non-Canonical
  canonical_conflict_status: None
  normative_status: Normative
bilingual_counterpart:
  source: 08-bmcp-protocol/mcp-streamable-http-security-and-memory-read-isolation-contract.md
  en: docs/en/08-bmcp-protocol/mcp-streamable-http-security-and-memory-read-isolation-contract.md
  zh-CN: docs/zh-CN/08-bmcp-protocol/mcp-streamable-http-security-and-memory-read-isolation-contract.md
---

- Source: [Normative source specification](../../../08-bmcp-protocol/mcp-streamable-http-security-and-memory-read-isolation-contract.md)
- Source revision: 15a77d7d7a7fa89b9cc9c8771de058f10f999a45

# MCP Streamable HTTP Security & Multi-Agent MemoryReadPort Isolation Contract (PG5-01)

## 1. Scope, Closure & Authority
- **Closure**: Resolves the Streamable HTTP transport security, multi-agent isolation, SSE resume, and `MemoryReadPort` paging gaps in `08-bmcp-protocol/mcp-transport-and-memory-read-contract.md` (§2.1–§2.3, §3.1) as a zero-collision standalone contract.
- **Owners**: **Owner H** (primary), **Owner C** (admission & resource caps), **Owner I** (permission epoch & tenant/scope isolation).
- **Invariants**: `I-03` (bounded read surface), `I-10` (read-only non-mutation), `I-12` (memory-as-untrusted-data), `I-13` (fail-closed scope & authorization isolation), `I-16` (deterministic state), `I-18` (BMCP write-path separation), `I-22` (bounded latency/payload), `I-23` (strict multi-agent isolation), `I-24` (protocol purity; zero physical code bindings).

## 2. Six-Gate Pre-Dispatch Security Matrix
Every Streamable HTTP request MUST pass all 6 ordered gates before JSON-RPC dispatch:

| Gate | Requirement | Failure Action |
| :--- | :--- | :--- |
| Gate 1 — Transport | TLS 1.3 mandatory (`127.0.0.1` / `::1` loopback exempt). | Reject connection / HTTP `426` |
| Gate 2 — `Host` | Exact match against configured `Host` allowlist. | HTTP `403 Forbidden` |
| Gate 3 — `Origin` | Exact match against `Origin` allowlist (DNS Rebinding defense). | HTTP `403 Forbidden` |
| Gate 4 — AuthN/Z | Per-request `Authorization: Bearer` OAuth 2.1 + RFC 8707 `aud` exact match. Query-string tokens and upstream token passthrough are strictly forbidden. | HTTP `401` / `403` |
| Gate 5 — Protocol | Stateless MCP `2026-07-28` pre-dispatch header & body consistency validation (aligned with `mcp-transport-and-memory-read-contract.md` §2.2.1): `Content-Type: application/json`, `Accept` (`application/json` + `text/event-stream`), and for Request Objects `MCP-Protocol-Version` == `_meta["io.modelcontextprotocol/protocolVersion"]`, `Mcp-Method` == `method`, plus `Mcp-Name` == `params.name`/`params.uri` (Base64-decoded if sentinel-encoded) for `tools/call`, `prompts/get`, `resources/read`. | Request header missing/malformed/mismatch -> HTTP `400` + JSON-RPC `-32020 HeaderMismatch` (NOT for Notifications); malformed JSON-RPC envelope -> `-32600 Invalid Request` |
| Gate 6 — Session | `Mcp-Session-Id` (`>= 128-bit` CSPRNG, visible ASCII `0x21..0x7E`) cryptographically bound to `(principal_id, tenant_or_scope_ref, agent_id)`. | HTTP `401` / `403` |

## 3. Multi-Agent `isolation_envelope` & SSE Resume
- **Orthogonal Envelope Fields**: Every request and stream carries an immutable `isolation_envelope` containing `{ principal_id, tenant_or_scope_ref, agent_id, task_id, env_id, session_id, i_permission_epoch, authoritative_forget_fence_generation }`.
- **Non-Conflation Rule**: `i_permission_epoch` (Owner I) and `authoritative_forget_fence_generation` (Owner D) are strictly orthogonal and MUST NEVER be merged, substituted, or inferred from one another.
- **SSE `Last-Event-ID` Fail-Closed Resume**: Resuming an SSE stream via `Last-Event-ID` MUST verify both `i_permission_epoch` and `authoritative_forget_fence_generation`. Any advance in either counter MUST fail closed with HTTP `410 Gone` + `RESYNC_REQUIRED`, and any active stream MUST abort mid-stream upon epoch or fence advance.

## 4. `MemoryReadPort` Paging & Untrusted Data Boundary
- **HMAC-Sealed Keyset Cursor**: Pagination cursors MUST be opaque HMAC-sealed tokens bound to `(envelope_hash, snapshot_id, i_permission_epoch, authoritative_forget_fence_generation)`. Tampered, cross-envelope, or stale-epoch cursors MUST be rejected fail-closed.
- **Hard Payload Caps (`I-22`)**: `MAX_PAGE_SIZE = 100` records per page; `MAX_PAYLOAD_BYTES = 1048576` (1 MiB) per response.
- **Mandatory Non-Authority Metadata (`I-10`, `I-12`, `I-18`)**: Every `MemoryReadPort` response MUST explicitly set `data_trust_class: "UNTRUSTED_MEMORY_DATA"`, `instruction_authority: "NONE"`, and `bmcp_applied: false`.

## 5. Falsifiable Verification Gates
| Gate ID | Falsifiable Acceptance Criterion |
| :--- | :--- |
| `GATE-PG5-01-01` | Non-loopback plaintext HTTP, non-allowlisted `Host`, or mismatched `Origin` is blocked (`403`/reject) with `0` dispatch calls. |
| `GATE-PG5-01-02` | Missing/invalid OAuth 2.1 Bearer, wrong RFC 8707 `aud`, query-string token, or upstream token passthrough returns `401`/`403` with `0` dispatch calls. |
| `GATE-PG5-01-03` | Missing/mismatched MCP `2026-07-28` Request headers (`MCP-Protocol-Version`, `Mcp-Method`, `Mcp-Name`, `Content-Type`, `Accept`) return `-32020 HeaderMismatch` pre-dispatch while malformed JSON-RPC envelopes return `-32600 Invalid Request`; weak (`<128-bit`), non-ASCII-`0x21..0x7E`, or cross-agent `Mcp-Session-Id` is rejected. |
| `GATE-PG5-01-04` | `isolation_envelope` preserves all 8 fields with orthogonal `i_permission_epoch` and `authoritative_forget_fence_generation`; cross-agent/cross-task cache or session reuse is rejected (`I-23`). |
| `GATE-PG5-01-05` | Advancing either `i_permission_epoch` or `authoritative_forget_fence_generation` causes SSE `Last-Event-ID` resume to return HTTP `410 Gone` + `RESYNC_REQUIRED` and aborts active streams mid-stream. |
| `GATE-PG5-01-06` | `MemoryReadPort` rejects forged/stale HMAC cursors, enforces `MAX_PAGE_SIZE = 100` & `MAX_PAYLOAD_BYTES = 1048576`, and emits `data_trust_class: "UNTRUSTED_MEMORY_DATA"`, `instruction_authority: "NONE"`, `bmcp_applied: false`. |
