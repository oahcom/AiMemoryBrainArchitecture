---
document_metadata:
  domain: protocol
  role: normative-standard
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "08-bmcp-protocol/mcp-streamable-http-security-and-memory-read-isolation-contract.md"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #3475"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Proposed normative text pending owner ratification."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
---

- Source: [Normative source specification](../../../08-bmcp-protocol/mcp-streamable-http-security-and-memory-read-isolation-contract.md)
- Source revision: 970522f9abd7031c6e821cddb554edcefa295c4b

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
| Gate 5 — Protocol | Aligned with `08-bmcp-protocol/mcp-transport-and-memory-read-contract.en.md` §2.2.1: **(a) HTTP Content Negotiation (both Request & Notification Objects)**: `Content-Type: application/json` and `Accept` listing both `application/json` and `text/event-stream`; **(b) JSON-RPC Classification & Structural Check**: parse JSON (`-32700`) and classify Request vs Notification vs disallowed Response/batch (`-32600 Invalid Request`) BEFORE metadata checks; **(c) 3 Request-Object Standard Metadata Headers (Request Objects only)**: `MCP-Protocol-Version` == `_meta["io.modelcontextprotocol/protocolVersion"]`, `Mcp-Method` == `method`, and `Mcp-Name` == `params.name`/`params.uri` (Base64-decoded if sentinel-encoded) for `tools/call`, `prompts/get`, `resources/read`. | Parse/structural errors take precedence (`-32700` / `-32600 Invalid Request`); HTTP content-negotiation failure -> HTTP error status (`415`/`406`/`400`, Notification POST may return empty body or no-`id` JSON-RPC error object, NEVER `-32020`); missing/malformed/mismatched Request-Object metadata headers -> HTTP `400` + JSON-RPC `-32020 HeaderMismatch` (Notification omitting these 3 headers MUST NOT trigger `-32020`; accepted -> HTTP `202 Accepted`) |
| Gate 6 — Session (Version-Branched, `#4246`) | **Legacy stateful MCP `<= 2025-11-25` ONLY**: `Mcp-Session-Id` (`>= 128-bit` CSPRNG, visible ASCII `0x21..0x7E`) cryptographically bound to `(principal_id, tenant_or_scope_ref, agent_id)`. **Stateless MCP `>= 2026-07-28` (`SEP-2575`, per `mcp-transport-and-memory-read-contract.en.md` §2.2.2)**: `Mcp-Session-Id` MUST NOT be required; isolation binds per-request via Gate 4 OAuth 2.1 + stateless `server/discover` & opaque handles. | Legacy `<= 2025-11-25`: HTTP `401` / `403`; `>= 2026-07-28`: omit session requirement (reject forged/spoofed identity at Gate 4) |

## 3. Multi-Agent `isolation_envelope` & SSE Resume
- **Orthogonal Envelope Fields & Trusted Auth Binding (`I-13`)**: Every request and stream carries an immutable `isolation_envelope` containing `{ principal_id, tenant_or_scope_ref, agent_id, task_id, env_id, session_id, i_permission_epoch, authoritative_forget_fence_generation }`. All identity and scope fields in `isolation_envelope` MUST be derived exclusively from the authenticated transport/OAuth 2.1/session context (Gates 4 & 6); JSON-RPC `params`/`_meta` MUST NOT spoof or override principal, tenant, or scope, and any inconsistency with the authoritative authorization context MUST fail closed pre-dispatch (`I-13`). **Session Field Separation (`#4246`)**: `isolation_envelope.session_id` represents the local logical `AgentSessionId` / request-scoped correlation context—on legacy stateful MCP `<= 2025-11-25` it MUST bind to the Gate 6 `Mcp-Session-Id` + Gate 4 identity, whereas on stateless MCP `>= 2026-07-28` (`SEP-2575`) it MUST be derived strictly from Gate 4 OAuth 2.1 claims and/or signed opaque handles without requiring transport `Mcp-Session-Id` or reintroducing implicit server-side transport session state.
- **Non-Conflation Rule**: `i_permission_epoch` (Owner I) and `authoritative_forget_fence_generation` (Owner D) are strictly orthogonal and MUST NOT be merged, substituted, or inferred from one another.
- **Version-Branched Disconnect / SSE Resume (`#4246`)**: **(a) Legacy stateful MCP `<= 2025-11-25` ONLY**: Resuming an SSE stream via `Last-Event-ID` MUST verify both `i_permission_epoch` and `authoritative_forget_fence_generation`; any advance in either counter MUST fail closed with HTTP `410 Gone` + `RESYNC_REQUIRED`, and any active stream MUST abort mid-stream upon epoch or fence advance. **(b) Stateless MCP `>= 2026-07-28` (`SEP-2575`, `mcp-transport-and-memory-read-contract.en.md` §2.2.2)**: `Last-Event-ID` MUST NOT be required; on stream disconnect or indeterminate response, callers MUST reconcile via explicit opaque handles / idempotent retry (`-32036` `BMCP_OUTCOME_INDETERMINATE` / `RECONCILE_FIRST`), and active streams still abort fail-closed on epoch or fence advance.

## 4. `MemoryReadPort` Paging & Untrusted Data Boundary
- **HMAC-Sealed Keyset Cursor**: Pagination cursors MUST be opaque HMAC-sealed tokens bound to `(envelope_hash, snapshot_id, i_permission_epoch, authoritative_forget_fence_generation)`. Tampered, cross-envelope, or stale-epoch cursors MUST be rejected fail-closed.
- **Hard Payload Caps (`I-22`)**: `MAX_PAGE_SIZE = 100` records per page; `MAX_PAYLOAD_BYTES = 1048576` (1 MiB) per response.
- **Mandatory Non-Authority Metadata (`I-10`, `I-12`, `I-18`)**: Every `MemoryReadPort` response MUST explicitly set `data_trust_class: "UNTRUSTED_MEMORY_DATA"`, `instruction_authority: "NONE"`, and `bmcp_applied: false`.

## 5. Falsifiable Verification Gates
| Gate ID | Falsifiable Acceptance Criterion |
| :--- | :--- |
| `GATE-PG5-01-01` | Non-loopback plaintext HTTP, non-allowlisted `Host`, or mismatched `Origin` is blocked (`403`/reject) with `0` dispatch calls. |
| `GATE-PG5-01-02` | Missing/invalid OAuth 2.1 Bearer, wrong RFC 8707 `aud`, query-string token, or upstream token passthrough returns `401`/`403` with `0` dispatch calls. |
| `GATE-PG5-01-03` | Content-negotiation failures (`Content-Type`, `Accept`) reject both Requests and Notifications at HTTP transport level (never `-32020` for Notifications); JSON-RPC `-32700`/`-32600` take precedence over header checks; missing/mismatched Request-Object metadata headers (`MCP-Protocol-Version`, `Mcp-Method`, `Mcp-Name`) return HTTP `400` + `-32020 HeaderMismatch` pre-dispatch while Notifications omitting them never trigger `-32020`; on legacy `<= 2025-11-25`, weak (`<128-bit`), non-ASCII-`0x21..0x7E`, or cross-agent `Mcp-Session-Id` is rejected, while on `>= 2026-07-28` (`SEP-2575`) stateless requests omitting `Mcp-Session-Id` MUST NOT be rejected at Gate 6. |
| `GATE-PG5-01-04` | `isolation_envelope` preserves all 8 fields with orthogonal `i_permission_epoch` and `authoritative_forget_fence_generation`; cross-agent/cross-task cache or session reuse is rejected (`I-23`). |
| `GATE-PG5-01-05` | On legacy `<= 2025-11-25`, advancing either `i_permission_epoch` or `authoritative_forget_fence_generation` causes SSE `Last-Event-ID` resume to return HTTP `410 Gone` + `RESYNC_REQUIRED` and aborts active streams mid-stream; on `>= 2026-07-28` (`SEP-2575`), `Last-Event-ID` is not required and disconnect/epoch/fence transitions abort active streams and enforce `-32036` `RECONCILE_FIRST` via opaque handles. |
| `GATE-PG5-01-06` | `MemoryReadPort` rejects forged/stale HMAC cursors, enforces `MAX_PAGE_SIZE = 100` & `MAX_PAYLOAD_BYTES = 1048576`, and emits `data_trust_class: "UNTRUSTED_MEMORY_DATA"`, `instruction_authority: "NONE"`, `bmcp_applied: false`. |
