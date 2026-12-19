---
document_metadata:
  domain: protocol
  role: normative-standard
  steward: "NOT_ASSERTED — no Owner act or delegated authorization"
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #1873"
        - "Issue #874"
        - "Issue #3122"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Promoted to Normative SSOT under Issue #3122 (Under-Review). No Owner approval or independent runtime conformance verdict is asserted."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "MCP transport interoperability"
      - "JSON-RPC error classification"
      - "MemoryReadPort authentication"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
---

# BMCP MCP Transport, JSON-RPC Error and MemoryReadPort Authenticated Read Contract

## 1. Scope and Effect

This document defines MCP server obligations for standard MCP sessions, JSON-RPC 2.0 error handling, and the MCP tool-call boundary for authenticated MemoryReadPort reads. MCP and BMCP are different layers: MCP provides standardized interaction between an Agent Host/Client and a tool or resource server, and owns MCP server lifecycle, methods, tool/resource exposure, MCP requests/responses, and protocol errors. BMCP operates between Agent Adapters/Runtimes and Memory Brain and owns memory-control message semantics and the versioned BMCP contract.

Agent Integration (C) owns Agent-facing compatibility, MCP dispatch mapping, request correlation, validation, and response mapping; it does not own H wire contracts. MCP Server Runtime owns listener/process lifecycle and Model Context Protocol handling; it does not own canonical memory semantics. Protocol Gateway / BMCP (H) owns the authenticated protocol envelope, version/capability negotiation, wire schemas, transport, ACK encoding, and validation; it does not interpret semantic truth or own memory. An MCP tool call may map to an internal typed operation, but it is not itself a BMCP message. Only operations explicitly crossing the accepted BMCP adapter boundary use H-defined BMCP wire/transport. MCP success does not mean BMCP acceptance, delivery, ACK, or Applied. BMCP does not replace I authorization, D lifecycle/Forget, or G Context authority.

The following areas remain OPEN and are OUT OF SCOPE for this document: multi-Agent sharing; Provider capability profiles; full cross-Agent provenance and delegation protocols (e.g., delegation-token issuance, agent discovery, and provenance graph semantics); portable export/import; and migration compatibility matrices. This document does not define, settle, or claim convergence on any of these areas, whose requirements and disposition remain open for separate specification and review. Within this document's MCP/gateway security boundary, Section 4.4 defines only the minimum fail-closed ingress guardrails when a cross-agent request reaches this gateway.

This document does not prescribe Rust implementations, specific functions, thread models, locking strategies, database implementations, or networking libraries.

MUST, MUST NOT, SHALL, and SHALL NOT in this document express normative requirements per RFC 2119.

This document is promoted to `Normative` under Issue #3122 (currently `decision_status: Under-Review`, `Non-Canonical`, and `Unverified`); it does not assert signed Owner approval or verified runtime implementation.

### 1.1 Logical `bmcp://` URI Syntax and MCP Streamable HTTP Transport SSOT Boundary

`08-bmcp-protocol/` is the sole Normative SSOT for logical `bmcp://` URI syntax and the MCP Streamable HTTP transport boundary:

- **Logical URI Syntax:** Logical BMCP resource identifiers follow `bmcp://<authority>/<namespace>/<resource_path>[?<query>]` solely for cross-layer logical resource addressing and protocol referencing; implementations MUST NOT infer an undeclared default port, TLS profile, binary wire framing, or underlying transport handler from a logical `bmcp://` URI.
- **MCP Streamable HTTP Transport Boundary:** Phase 1 external standard transport is strictly bounded to the MCP Streamable HTTP / JSON-RPC 2.0 boundary defined in this document; binary wire framing and dedicated `bmcp://` client/server transport handlers are explicitly deferred to Phase 2 and remain fully compatible with `#3117`.

## 2. MCP Transport and Session Boundaries

### 2.1 Multi-Message Sessions and Versioned Initialization

For MCP protocol versions `2025-11-25` and earlier, an MCP session MUST support the sequential exchange of multiple independent JSON-RPC messages within the same logical session. A server MUST NOT treat one transport connection as equivalent to one JSON-RPC message.

For MCP protocol versions `2025-11-25` and earlier, the following initialization handshake and tool-call sequence MUST be completable within the same continuing logical session:

1. `initialize`
2. `notifications/initialized`
3. `tools/list`
4. `tools/call`

This handshake sequence is specific to MCP protocol versions `2025-11-25` and earlier. It MUST NOT be imposed as a prerequisite on MCP protocol version `2026-07-28` or later. For protocol version `2026-07-28` and later, each request MUST be processable as a self-contained protocol request; request processing MUST NOT require a preceding `initialize` request or a `notifications/initialized` notification. A client MAY issue an otherwise valid `tools/list` or `tools/call` request without either handshake message, subject to that request's own authentication, authorization, and method-level validation.

Each message MUST independently undergo frame recognition, JSON parsing, JSON-RPC classification, and corresponding response handling.

For protocol versions that define a continuing logical session, the end of one message MUST NOT be interpreted as the end of the entire session. Logical session continuity MUST be determined by the applicable transport and protocol version, not assumed from the lifetime of one physical TCP connection.

### 2.2 Frame Delimitation

For stdio transport:

- One stdio transport connection MUST carry the sequential message stream; each message is delimited by its terminating LF newline.
- Each message MUST be one complete UTF-8 JSON-RPC JSON text.
- Each message MUST terminate with an LF newline delimiter.
- One newline-delimited frame MUST correspond to one JSON-RPC message.
- The same input stream MUST support consecutive messages.
- The receiver MUST parse each frame independently and MUST NOT treat the entire connection as one JSON document.
- An empty frame MUST be processed as an independent parse failure, not silently discarded as normal EOF.
- For MCP `2025-03-26`, one stdio frame MAY contain a single JSON-RPC Request, Notification, or Response; it MAY also contain a JSON-RPC batch consisting of one or more Requests and/or Notifications. The receiver MUST process that array as one batch message according to the JSON-RPC batch semantics applicable to that version; it MUST generate corresponding responses for its Requests and MUST NOT generate responses for its Notifications.
- Beginning with MCP `2025-06-18`, each stdio frame MUST contain exactly one JSON-RPC Request, Notification, or Response; it MUST NOT contain a JSON-RPC batch array.
- A JSON string newline MUST be represented using JSON escaping and MUST NOT create a literal physical newline inside a message.

For Streamable HTTP transport:

- For MCP `2025-03-26`, an HTTP `POST` request body MAY contain one JSON-RPC request, notification, or response; it MAY also contain an array of one or more requests and/or notifications, or an array of one or more responses. The receiver MUST process each permitted array according to the JSON-RPC batch semantics applicable to that protocol version.
- For MCP `2025-03-26`, a valid array containing only Response Objects, or a valid array containing no Request Object and containing Notification Objects and/or Response Objects, MUST receive HTTP `202 Accepted` with an empty response body after acceptance; the server MUST NOT generate a JSON-RPC response for any Response Object or Notification Object in that array. If the server cannot accept the array, it MUST return an HTTP error status rather than indicate successful acceptance. A valid array containing one or more Request Objects MUST be processed according to the JSON-RPC batch semantics applicable to that version; the server MUST generate corresponding responses only for its Request Objects, MUST NOT generate responses for its Notification Objects, and MUST return those responses using a response mode permitted for that HTTP exchange.
- Beginning with MCP `2025-06-18`, each HTTP `POST` request body MUST contain exactly one JSON-RPC message permitted by the negotiated MCP protocol version; a JSON-RPC batch (array) MUST NOT be used as a valid Streamable HTTP `POST` message set. For MCP `2025-11-25`, that single message MAY be a request, notification, or response. For MCP `2026-07-28` and later, a client-originated `POST` body MUST contain exactly one request or notification, and MUST NOT contain a response or JSON-RPC batch. HTTP response boundaries MUST be respected independently.
- For a stateful Streamable HTTP session using the legacy session mechanism, `Mcp-Session-Id` MUST be used to associate successive HTTP requests with the same logical session.
- The logical session identified by `Mcp-Session-Id` MUST NOT be equated with, or made dependent on, one continuously open physical TCP connection. Separate HTTP requests MAY use separate underlying connections while referring to the same logical session.
- A stateless Streamable HTTP exchange MUST be handled according to its request/response boundaries without inventing a persistent connection requirement.

### 2.2.1 Modern Streamable HTTP Request Metadata (MCP `2026-07-28` and Later)

For MCP `2026-07-28` and later, the presence and request-body consistency requirements for the following standard request metadata apply only to client-originated Streamable HTTP `POST` Request Objects:

- `MCP-Protocol-Version` MUST be present, and its value MUST exactly match `io.modelcontextprotocol/protocolVersion` in the request body's `_meta`.
- `Mcp-Method` MUST be present, and its value MUST exactly match the top-level `method` of the JSON-RPC Request Object.
- For `tools/call`, `prompts/get`, and `resources/read` Request Objects, `Mcp-Name` MUST be present; its value MUST match the applicable `params.name` or `params.uri` value in the request body. Other methods MUST NOT be treated as missing a method-inapplicable `Mcp-Name` header.

An HTTP `POST` request MUST use `Content-Type: application/json`, and `Accept` MUST list both `application/json` and `text/event-stream`. These HTTP content-negotiation requirements apply to both Request Objects and Notification Objects.

HTTP header field-name comparisons MUST be case-insensitive; comparisons of applicable standard request-metadata header values MUST be case-sensitive. If a Request Object's `Mcp-Name` uses the protocol-defined Base64 sentinel encoding, the server MUST decode it before comparing it with the corresponding request-body value.

Before method dispatch or operation execution for a Request Object, the server MUST validate all applicable required standard request-metadata headers and their corresponding request-body values. If any applicable required standard request-metadata header is missing, malformed, or inconsistent with its corresponding request-body value, the server MUST reject that Request Object and MUST NOT continue dispatch based on either inconsistent value.

For the foregoing Request-Object header-validation failures, the server MUST return HTTP `400 Bad Request` and MUST include a JSON-RPC error response whose error code MUST be `-32020`, named `HeaderMismatch`. The error response's `id` MUST follow the request-ID rule in Section 3.2. `-32020` is the modern Streamable HTTP Request-Object metadata-validation error and MUST NOT replace JSON-RPC parsing, request-envelope, method, parameter, or server-execution errors.

For a Notification Object, the Streamable HTTP specification for this version does not define requirements for the presence of `MCP-Protocol-Version`, `Mcp-Method`, or `Mcp-Name`, or for header/body consistency validation of those headers. A server MUST NOT classify a notification as `HeaderMismatch`, or require a `-32020` response, solely because a Notification Object omits any of those standard request-metadata headers or because the corresponding header/body comparison is not performed. If the server accepts the notification POST, it MUST return HTTP `202 Accepted` with no response body. If the server cannot accept the notification POST, it MUST return an HTTP error status; the response body MAY be empty or MAY contain a JSON-RPC error object without an `id`. This optional error object is a transport-level error payload for rejection of the HTTP notification POST, not a JSON-RPC response to the notification. The server MUST NOT require `-32020` as the response to such a notification rejection.

Each transport binding MUST define its own message boundaries, ordering, and applicable session lifecycle. A receiver MUST NOT impose stdio newline framing on HTTP messages or impose a cross-transport requirement for one persistent physical connection.

### 2.2.2 MCP `2026-07-28` Stateless Handles, `tasks`, CIMD, and OTel `_meta` (Issue #3145)

Building on the self-contained request metadata (§2.2.1) and handshake-free execution (§2.3) rules for MCP `2026-07-28` and later (SEP-2567 / SEP-2575 / SEP-2663 / SEP-414), servers and gateways MUST enforce a stateless request model:

1. **Stateless Discovery & No Session Headers**: Servers MUST NOT require `Mcp-Session-Id` or connection-bound session state; capability discovery MUST be served via stateless `server/discover`.
2. **Opaque Handles & `CacheableResult`**: Cross-turn cursors (`commit_watermark`, `context_cursor`, `working_set_handle`) and pagination tokens MUST be server-issued, integrity-protected opaque handles. Cacheable read responses MUST use `CacheableResult` with non-negative finite integer `ttlMs` (`0` means immediate expiry / do not cache) and `cacheScope` (`private` / `public`, defaulting to `private` for authenticated memory reads).
3. **Async Long-Running Tasks (`io.modelcontextprotocol/tasks`, SEP-2663)**: For task-augmented `tools/call` requests (servers MUST NOT emit `CreateTaskResult` for request types that do not support task augmentation), offline consolidation, batch replay, and long-running orchestration MUST negotiate `io.modelcontextprotocol/tasks` via per-request capabilities (failing closed without emitting an unnegotiated task handle if the client does not declare support), return a `CreateTaskResult` discriminated by `resultType: "task"` carrying a high-entropy server-generated `taskId`, enforce caller authentication and authorization on every `tasks/get`, `tasks/update`, and `tasks/cancel` request rather than treating `taskId` as a bearer capability, and MUST NOT hold open HTTP/TCP connections.
4. **CIMD Authentication**: External client registration and auth discovery MUST use Client ID Metadata Document (CIMD) in place of deprecated DCR; unverified metadata, TLS, or signature failures MUST fail closed.
5. **OpenTelemetry `_meta` (SEP-414)**: W3C `traceparent` and `tracestate` in `_meta` MUST propagate to audit logs and MUST NOT influence authorization or tenant routing.

### 2.2.3 Streamable HTTP Origin/Host Validation, stdio Allowlist, and OAuth/Config Drift Hardening (SEC12-06 / Issue #3334)

1. **Origin/Host & DNS Rebinding Defense (`CVE-2025-49596`)**:
   - **Endpoint Bind & `Host` Allowlist**: Local Streamable HTTP endpoints MUST bind strictly to loopback interfaces (`127.0.0.1` / `::1`) and enforce an exact loopback `Host` allowlist (`127.0.0.1`, `[::1]`, `localhost`, with explicit or normalized default port). Gateway Streamable HTTP endpoints MUST enforce an explicit deployment-configured exact `Host` allowlist. Wildcard entries (`*`), suffix/subdomain matching, empty/missing `Host`, and duplicate `Host` headers are prohibited.
   - **`Origin` Allowlist**: When an `Origin` header is present, endpoints MUST match the canonical `(scheme, host, port)` tuple against an explicit exact `Origin` allowlist (wildcards `*`, `null` origin, and prefix/suffix matching are prohibited). Requests without an `Origin` header MAY be admitted only for non-browser clients when explicitly permitted by endpoint policy; otherwise they MUST be rejected fail-closed.
   - **Streamable HTTP Failure Semantics**: Missing, malformed, or duplicate `Host` headers MUST fail closed with HTTP `400 Bad Request`; allowlist mismatches (cross-origin, unauthorized `Host`, or DNS rebinding attempts) MUST fail closed with HTTP `403 Forbidden`. Rejected requests MUST NOT execute MCP handlers, establish sessions, or leak allowlist configuration, and MUST emit a security audit event.
   - **stdio Transport Command Allowlist & Failure Semantics**: stdio transport MUST restrict child-process launch to an explicit allowlist of canonicalized absolute executable paths (resolved after symlink canonicalization) with explicit argument-vector (`argv`) validation and MUST NOT invoke a shell wrapper (`sh -c`, `cmd.exe /c`, or equivalent). Any unlisted executable, symlink escape, or invalid argument vector MUST fail closed with zero child-process spawn, returning a structured rejection error and emitting a security audit event.
2. **External OAuth Metadata & CIMD URL Constraints (`CVE-2025-6514`)**:
   - **Scheme, RFC 3986 Syntax & No-Shell Execution**: CIMD and external OAuth metadata discovery URLs MUST use `https://` only and MUST parse strictly as valid RFC 3986 absolute URIs with a non-empty host. Valid RFC 3986 query/path syntax (including `?`, `&`, `=`, `%XX` percent-encoding, and unreserved/sub-delim characters) MUST be accepted rather than rejected by blanket shell-metacharacter filters. Control characters (`0x00–0x1F`, `0x7F`), ASCII whitespace (`CR`/`LF`/`TAB`/space), embedded NUL bytes, malformed percent-encoding, and `userinfo` (`user:pass@`) components MUST be rejected. Discovery and auth flows MUST pass parsed URLs directly to structured HTTP client APIs and MUST NEVER pass or interpolate URLs through a command shell.
   - **Allowlist, Anti-SSRF & Failure Semantics**: Resolved target hosts MUST match the configured OAuth/CIMD issuer host allowlist (exact host or explicitly configured domain policy; no `*` wildcard) and MUST NOT resolve to loopback, link-local, RFC 1918/ULA private, or unspecified IP ranges (including across HTTP redirects). Any URL validation failure, non-allowlisted host, SSRF hit, TLS/signature failure, or disallowed redirect MUST fail closed immediately—aborting metadata discovery and token issuance without caching unverified metadata—and emit a security audit event.
3. **Workspace Config Drift Blocking (`CVE-2025-54135` / `54136` / `61590`)**:
   - **Manifest Digest Verification & Failure Semantics**: Prior to tool/server registration or reload, the runtime MUST compute the SHA-256 digest of `.mcp.json` and managed workspace tool configuration files and verify exact equality against the signed/approved manifest. Any missing approved manifest, unreadable/malformed config file, or SHA-256 mismatch MUST fail closed—blocking tool/server loading without falling back to unverified or stale configuration—and emit a security audit event.

   > **Validation Boundary (Contract Pre-Gate)**: This repository does not yet contain a BMCP Rust/production transport runtime implementation (no `crates/` implementation exists); `scripts/ci/test_bmcp_transport_security_controls.py` is strictly a `SPEC-DEFINED` contract reference guard and bilingual parity unit test, not a substitute for a production runtime, and actual production endpoint enforcement depends on subsequent Rust/runtime implementation.

### 2.3 Initialization Notifications and Version Scope

For MCP protocol versions `2025-11-25` and earlier, after a successful `initialize` exchange, `notifications/initialized` is a JSON-RPC notification used to signal completion of initialization.

The server MUST NOT return a JSON-RPC response to it.

The server MUST NOT return a JSON-RPC error response as a response to this notification; however, if a modern Streamable HTTP notification POST cannot be accepted, the server MAY provide a JSON-RPC error object without an `id` in the HTTP error response body as specified in Section 2.2.1.

The server MUST NOT interpret it as an ordinary request or synthesize a response with `id: null`.

The notification no-response semantics above apply to all JSON-RPC notifications, not only `notifications/initialized`; the no-`id` HTTP error payload permitted by Section 2.2.1 when a modern Streamable HTTP notification POST is rejected does not constitute a JSON-RPC response to the notification.

After successfully receiving this notification, the server MUST keep the logical session available for subsequent `tools/list` and `tools/call` messages.

Per Section 2.1, MCP `2026-07-28`+ requests are self-contained without handshake; if `notifications/initialized` is still received as a notification, it remains subject to JSON-RPC notification semantics and MUST NOT produce a response.

## 3. JSON-RPC Parsing and Error Classification

### 3.1 Mandatory Decision Order

JSON-RPC message handling MUST follow this order:

1. Message-frame recognition and JSON-text parsing.
2. Classification of the parsed value as a JSON-RPC Request Object, Notification Object, or Response Object under the negotiated MCP version and transport.
3. Structural validation and enforcement of the message types permitted on that transport.
4. Method-name resolution for a valid Request Object or Notification Object.
5. Method-parameter validation.
6. Method execution and server-side runtime-error handling.

A Request Object has a valid JSON-RPC 2.0 request envelope and an `id`; a Notification Object has a valid request envelope without an `id`; and a Response Object has a valid JSON-RPC 2.0 response envelope with an `id` and exactly one of `result` or `error`. These classes MUST be distinguished before Request-Object validation or method dispatch.

A JSON-RPC batch array permitted in MCP `2025-03-26` Streamable HTTP MUST be processed as a batch under the JSON-RPC rules applicable to that version; the receiver MUST NOT misclassify the entire array as one Request Object, Notification Object, or Response Object. Beginning with MCP `2025-06-18`, a JSON-RPC batch array in a Streamable HTTP `POST` is disallowed and MUST be rejected as `-32600 Invalid Request`.

For MCP `2025-03-26` Streamable HTTP, a valid Response-Object-only array, and a valid array containing no Request Object and containing Notification Objects and/or Response Objects, MUST receive HTTP `202 Accepted` with an empty response body after acceptance; the server MUST NOT generate a JSON-RPC response for any Response Object or Notification Object in that array. If the server cannot accept the array, it MUST return an HTTP error status. A valid array containing Request Objects MUST be processed according to JSON-RPC batch semantics, with responses generated only for its Request Objects; Notification Objects MUST retain notification no-response semantics.

For MCP `2025-11-25` Streamable HTTP, a valid client-originated Response Object in an HTTP `POST` body is permitted. The server MUST accept and correlate it with the corresponding server-initiated request and return HTTP `202 Accepted`; it MUST NOT process it as a new request or generate a JSON-RPC response to it. A valid Notification Object in an HTTP `POST` MUST also receive HTTP `202 Accepted` and MUST NOT receive a JSON-RPC response. HTTP `202 Accepted` is a transport acknowledgement, not a JSON-RPC message.

For MCP `2026-07-28` and later, a client-originated Streamable HTTP `POST` MUST NOT contain a Response Object; such a disallowed message MUST be rejected as specified in Section 3.4. A valid Request Object proceeds through method resolution, parameter validation, and execution. A valid Notification Object proceeds through notification handling and MUST NOT produce a JSON-RPC response to that notification; if a modern Streamable HTTP notification POST is rejected, it may receive only the HTTP error status specified in Section 2.2.1, optionally accompanied by the no-`id` error payload permitted by that section.

Malformed JSON-RPC structures and message types disallowed by the negotiated version or transport MUST be classified as `-32600 Invalid Request`. Notification no-response semantics MUST be preserved when the input is validly identifiable as a notification. A later stage MUST NOT override an error category already established by an earlier stage.

### 3.2 Error-Code Responsibilities

| Error code | Name | Trigger condition | Response requirement |
|---|---|---|---|
| `-32700` | Parse error | JSON text cannot be parsed, including an empty message frame | `id` MUST be `null`; JSON parsing failed, so the request ID cannot be extracted |
| `-32600` | Invalid Request | JSON is valid, but the message is structurally invalid as a JSON-RPC message or its message type is disallowed by the negotiated protocol version or transport, including a Response Object disallowed in a modern Streamable HTTP `POST` | Echo a reliably identifiable valid request `id` as required by JSON-RPC 2.0 Section 5; otherwise the response `id` MUST be `null` |
| `-32601` | Method not found | The request envelope is valid but the method does not exist | Return Method not found |
| `-32602` | Invalid params | The method exists but its parameters violate the method contract | Return Invalid params |
| `-32000` | Server error | Server execution fails after protocol and parameter validation | Return a server error |
| `-32020` | HeaderMismatch | An applicable required standard header in a modern Streamable HTTP Request Object is missing, malformed, or inconsistent with its corresponding request-body value | MUST return HTTP `400 Bad Request` and a JSON-RPC error response; the response `id` follows the request-ID rule in this section |

For response-ID handling, before envelope validation, the server MUST deterministically classify the original top-level JSON value, independently of the `jsonrpc` version field, the type of `method`, the type of `params`, and the validity of any other envelope member: a top-level value that is not a JSON Object (including an Array, String, Number, Boolean, or `null`) is not a purported Request Object; a JSON Object containing a `result` member or an `error` member is a Response Object and its `id` MUST NOT be treated as a request `id`; otherwise, a JSON Object containing a `method` member or an `id` member is a purported Request Object; any other JSON Object is not a purported Request Object. For a `-32600` response to a purported Request Object, the server MUST echo the original top-level `id` exactly, preserving its type and value, if and only if the original object contains exactly one top-level `id` member and its value is a JSON String, Number, or `null`; otherwise, the response `id` MUST be JSON `null`. Failure of subsequent envelope validation, including a missing or incorrect `jsonrpc` version field, a non-String `method`, or a `params` value that is neither an Object nor an Array, MUST NOT change the purported-Request-Object identification or the response-ID obligation: an extractable valid `id` and `-32600 Invalid Request` MUST therefore coexist. A top-level Response Object, or any non-object top-level value, MUST NOT have its `id` reinterpreted as a request `id`.

For a JSON-RPC error response produced for a purported Request Object identified by the rule above, the response object's `id` MUST follow JSON-RPC 2.0 Section 5: the server MUST echo the exact value (String, Number, or Null), without changing its type or value, only when a valid `id` member can be reliably identified in the original request's top-level object; if a valid request `id` cannot be reliably identified, the response `id` MUST be JSON `null`. The server MUST NOT infer an ID from nested fields, non-object values, or ambiguous/duplicate `id` members. This response-ID rule is independent of error-code classification and MUST NOT change the classification result. A Notification Object MUST follow notification no-response semantics and MUST NOT produce a JSON-RPC response to that notification; however, the optional HTTP error payload without an `id` expressly permitted by Section 2.2.1 when a modern Streamable HTTP notification POST is rejected is not a JSON-RPC response to the notification.

### 3.3 Mandatory Parse-Error Semantics

When a message cannot be parsed as valid JSON text, the server MUST return a JSON-RPC 2.0 error response:

- `code` MUST be `-32700`.
- `message` MUST be `Parse error`.
- `id` MUST always be `null`, because the request ID cannot be determined from input that failed JSON parsing.

The `-32700` response MUST use `id: null` regardless of whether any fragment of the unparseable input appears to contain an ID.

The server MUST NOT silently discard the message, close the connection without a response, or substitute an unresponsive EOF for this error response.

An empty message frame MUST follow the same parse-failure semantics.

### 3.4 Distinguishing Valid JSON from Invalid Protocol Structure

Successful JSON parsing does not by itself establish that the parsed value is a valid JSON-RPC Request Object. The receiver MUST first distinguish Request Objects, Notification Objects, and Response Objects, then apply the negotiated MCP version and transport rules before request-envelope validation or method dispatch.

For MCP `2025-11-25` Streamable HTTP, a structurally valid Response Object in a client-originated `POST` body is permitted and is not an invalid Request Object. The server MUST accept and correlate it with the corresponding server-initiated request and return HTTP `202 Accepted`, without generating a JSON-RPC response. A structurally valid Notification Object is also accepted with HTTP `202 Accepted` and MUST NOT receive a JSON-RPC response. These HTTP acknowledgements do not change JSON-RPC message semantics. For MCP `2026-07-28` and later, a Response Object in a client-originated Streamable HTTP `POST` is disallowed and MUST be rejected as `-32600 Invalid Request`.

Any valid JSON value that is malformed as a JSON-RPC message, or is a message type disallowed by the negotiated version or transport, MUST be classified as `-32600`, not `-32700`, `-32601`, `-32602`, or `-32000`. Examples include a non-object top-level value; a missing or incorrect `jsonrpc: "2.0"`; a missing or non-String `method` in a purported Request Object or Notification Object; a present `params` that is neither Object nor Array; and a purported Response Object lacking a valid `id` or not containing exactly one of `result` or `error`. A valid, permitted Response Object MUST NOT be rejected merely because it is not a Request Object. A valid Notification Object MUST retain notification no-response semantics; the optional HTTP error payload without an `id` permitted by Section 2.2.1 when a modern Streamable HTTP notification POST is rejected does not constitute a JSON-RPC response to the notification. malformed or disallowed messages MUST NOT be routed as method calls. Whenever a JSON-RPC error response is applicable, its `id` MUST follow the authoritative definition in Section 3.2.

Error-code classification MUST be determined solely by the message-classification, transport/version-permission, and structural-validation stages specified in Section 3.1; the presence, validity, or extractability of an `id` MUST NOT change the error-code classification. Echoing the `id` or using `null` in an error response MUST follow strictly the JSON-RPC 2.0 Section 5 rule stated in Section 3.2.

A `-32700` Parse error response MUST use `id: null`, as specified in Section 3.3.

An unknown method in a valid JSON-RPC envelope MUST be classified as `-32601`.

Parameters that do not satisfy an existing method's contract MUST be classified as `-32602`.

Errors occurring during server execution MUST NOT be disguised as JSON parse errors or method-parameter errors.

### 3.5 Non-Interchangeability of Error Codes

The five JSON-RPC core error codes above MUST retain their independent protocol semantics. `-32020` is a separate modern Streamable HTTP request-metadata validation error and is not one of these five JSON-RPC core errors.

The server MUST NOT:

- Classify valid JSON with an invalid request structure as `-32700`.
- Classify an unknown method as `-32602`.
- Classify invalid parameters as `-32601`.
- Classify a JSON parsing failure as `-32600`.
- Disguise server execution failures as `-32602`.
- Use `-32000` in place of an identifiable parsing, envelope, method, or parameter error.
- Classify a modern Streamable HTTP header/body metadata mismatch as `-32000` or `-32600` instead of `-32020`.
- Use `-32020` for errors other than modern Streamable HTTP request-metadata mismatches.
- Classify a modern Streamable HTTP Notification Object as `HeaderMismatch`, or require `-32020`, solely because `MCP-Protocol-Version`, `Mcp-Method`, or `Mcp-Name` is absent or because header/body consistency comparison for those headers is not performed.
- Require a modern Streamable HTTP notification POST rejection to include a JSON-RPC error response; such a rejection MUST follow the HTTP error-status and optional no-`id` error-payload semantics specified in Section 2.2.1.

A valid Notification Object MUST retain notification no-response semantics; the optional HTTP error payload without an `id` permitted by Section 2.2.1 when a modern Streamable HTTP notification POST is rejected does not constitute a JSON-RPC response to the notification.

## 3.6 `UnsupportedProtocolVersionError` Protocol-Version Negotiation Contract

Version negotiation MUST keep the three independent version axes defined in `08-bmcp-protocol/protocol-index.md` (`BMCP-1.2.17-BASELINE-STATUS-01`) and `08-bmcp-protocol/version-release-policy.yaml` strictly separate:

1. **MCP Wire `protocol_version` (`MCP-Protocol-Version`)**: Negotiated on the northbound MCP transport (`2026-07-28` / `2025-11-25` per Section 2.2.1). Unsupported MCP wire versions MUST fail closed (`-32022` `UnsupportedProtocolVersionError` on MCP `2026-07-28`; `initialize` / `-32602` on MCP `2025-11-25`).
2. **BMCP Schema Artifact Revision (`schema_artifact_revision`)**: Governed by `08-bmcp-protocol/version-release-policy.yaml`. Only `DECIDED` artifacts in `ACTIVE` lifecycle state that accept new requests (the sole Phase-1 `DECIDED` baseline `bmcp.coc-jf10-unified-1.2.17`, `schema_artifact_revision = "1.2.17"`, `lifecycle_state: ACTIVE`) are eligible; `DRAFT`, `CANDIDATE` (including Phase-2 `1.3.0` feature candidates), `DEPRECATED` without an approved grant, `RETIRED`, and `SUPERSEDED` artifact revisions MUST fail closed and return `UnsupportedProtocolVersionError`. `canonical_current_declaration.status = UNDECLARED` (`NOT DECLARED`) MUST NOT be treated as invalidating the `ACTIVE` Phase-1 baseline `"1.2.17"`.
3. **BMCP Envelope Wire-Family Grammar (`schema_version`)**: `schema_version = "1.3.0"` (`WIRE_SCHEMA_VERSION = "1.3.0"` in `08-bmcp-protocol/validators/canonical_validator.py`) identifies the envelope wire-family grammar version only and MUST NOT be conflated with Phase-2 `1.3.0` `CANDIDATE` protocol features or rejected when paired with `schema_artifact_revision = "1.2.17"`.

When a client requests an unsupported version on the negotiated axis (or an ineligible BMCP artifact revision in a non-active lifecycle state), the gateway and server MUST fail closed and return a structured `UnsupportedProtocolVersionError` payload:

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "additionalProperties": false,
  "required": ["error_code", "requested_version", "supported_versions", "negotiation_hint"],
  "properties": {
    "error_code": { "const": "UNSUPPORTED_PROTOCOL_VERSION" },
    "requested_version": { "type": "string", "minLength": 1 },
    "supported_versions": {
      "type": "array",
      "minItems": 1,
      "items": { "type": "string", "minLength": 1 }
    },
    "negotiation_hint": { "type": "string", "minLength": 1 }
  }
}
```

- `error_code` MUST be `"UNSUPPORTED_PROTOCOL_VERSION"`.
- `requested_version` MUST echo the exact version identifier requested by the client on the negotiated axis.
- `supported_versions` MUST list only versions currently accepting new requests on that same negotiated axis (supported MCP wire versions for MCP transport negotiation, or `ACTIVE` BMCP `schema_artifact_revision` values such as `"1.2.17"` for BMCP artifact negotiation—never mixing axes, never including `CANDIDATE` / Phase-2 `1.3.0` / `DEPRECATED` / `RETIRED` / `SUPERSEDED` entries, and without claiming `canonical_current_declaration` is declared).
- `negotiation_hint` MUST provide a non-empty negotiation hint and MUST NOT disclose unapproved internal topology or key status.

## 4. MemoryReadPort Authenticated-Read Boundary

### 4.1 Identity Source

The identity of a MemoryReadPort caller MUST originate from the trusted transport-layer authentication context.

The trusted identity MUST include at least:

- authenticated principal;
- authenticated tenant;
- authorization context associated with that principal.

This identity MUST be established by a trusted transport-authentication boundary.

JSON-RPC parameters MUST NOT be used as the source of caller identity.

JSON-RPC parameters MUST NOT override, replace, or elevate the principal or tenant established by transport authentication.

Even if request parameters contain `principal_id`, `tenant_id`, `user_id`, or similar fields, these fields MUST NOT be interpreted as trusted caller identity.

MemoryReadPort MUST accept identity context only from the trusted authentication boundary.

### 4.2 Unauthenticated Callers

An unauthenticated caller MUST be rejected before MemoryReadPort is invoked.

An unauthenticated caller MUST NOT trigger any MemoryReadPort read.

An unauthenticated caller MUST NOT obtain read access by supplying identity fields in request parameters.

The protocol-visible layer MUST return a non-success tool result:

- `isError: true`
- Error type: `Unauthenticated`

Unauthenticated and authenticated-but-unauthorized are distinct states.

Unauthenticated MUST NOT be converted into anonymous read access or disguised as `NotFound`.

### 4.3 Authenticated but Unauthorized Callers

An authenticated caller that does not satisfy the required principal class, scope, or capability MUST be rejected.

Such rejection MUST return a non-success tool result:

- `isError: true`
- Error type: `Unauthorized`

The rejection MUST occur before protected data is read.

The protocol MUST NOT disclose protected content, resource existence, or internal storage diagnostics to an unauthorized caller.

### 4.4 A2A v1.0.0 Cross-Agent Security Red Lines (`contextId` & Multi-Hop OBO)

Strictly as fail-closed gateway/MCP ingress guardrails (without settling full A2A delegation or provenance protocols, which remain OPEN/OUT OF SCOPE per Section 1), servers and gateways receiving cross-agent requests (`A2ABreak` mitigations) MUST enforce:

1. **`contextId` Isolation Ban**: `contextId` is a conversational-context grouping and correlation identifier (per A2A v1.0.0) and MUST NOT substitute for principal authentication, tenant isolation, resource ownership, or Scope authorization; requests relying on `contextId` alone MUST be rejected fail-closed at the gateway before storage/runtime access.
2. **Gateway OAuth / mTLS Ownership Check**: Every cross-agent request MUST verify caller OAuth/mTLS ownership over the target resource, tenant, and `contextId` at the gateway linearization point; unavailable or indeterminate verification MUST default-deny.
3. **Fail-Closed Delegated-Call Ingress Check**: Any cross-agent request claiming delegated or multi-hop authority MUST be rejected fail-closed at ingress unless externally governed, verifiable delegation evidence proving non-escalating effective scope is present and validated; this document does NOT define delegation-token schemas, issuance, or provenance-graph semantics (which remain OPEN/OUT OF SCOPE per Section 1).
   - **PG1-04 Delegation-Token Cryptographic Anchor**: When verifying an externally governed delegation token at ingress, the gateway MUST accept only `Ed25519` or `EcdsaP256Fixed` signatures over payloads canonicalized with `RFC 8785` (JSON Canonicalization Scheme, JCS), and MUST fail closed on undeclared algorithms, algorithm downgrades, or JCS canonicalization mismatches.

### 4.5 MemoryReadPort Non-Canonical Partial-Scope Projection Response Isolation (#1191 Option C / Issue #3101)

Per `09-security-governance/scope-and-revocation-policy.md` §15.1 and `09-security-governance/partial-scope-projection-cache-and-read-port-isolation-contract.md`, whenever `MemoryReadPort` returns a partial-scope projection (`#1128` Option B / `#1191` Option C), the response contract MUST explicitly discriminate the non-canonical projection from a canonical `MemoryVersion`:

1. **Mandatory discrimination fields**: Every `MemoryReadPort` response carrying a partial-scope projection MUST explicitly set `projection_mode: "PARTIAL_SCOPE_PROJECTION"`, `is_canonical_memory_version: false`, and `aggregate_derivation_policy: "DERIVED_FROM_AUTHORIZED_CLAIMS_ONLY"`.
2. **Authoritative membership and derivation boundary (`#1191` Option C)**: `claim_revision_refs` is the sole authoritative membership set; `entity_refs`, `relation_refs`, `source_refs`, and `provenance_refs` MUST be deterministically derived strictly from the I-authorized visible `ClaimRevision` subset, and MUST NOT copy canonical `MemoryVersion` reference arrays or precomputed aggregate summaries.
3. **No canonical reuse**: Clients and downstream context assemblers MUST NOT treat a response with `is_canonical_memory_version: false` as a complete canonical `MemoryVersion` or reuse its identifier as a canonical cache key.
4. **Fail-closed rejection and deterministic protocol mapping**: Missing or contradictory projection metadata on a partial-scope response MUST fail closed with `NON_CANONICAL_PROJECTION_CONTRACT_VIOLATION` (mapped per §5.2 to MCP tool result `IntegrityFailure` with `structured_reason: "NON_CANONICAL_PROJECTION_CONTRACT_VIOLATION"`); if the authorized `ClaimRevision` subset is empty or authorization state is `Unknown` / `RevocationPending`, the boundary MUST fail closed with zero partial payload by preserving the deterministic anti-oracle decision selected by the security governance boundary (I) per `09-security-governance/scope-and-revocation-policy.md` §15.1 and mapping it deterministically per §5.1–§5.2 to an MCP tool result (`isError: true`, never a JSON-RPC `error`): `RESOURCE_NOT_FOUND` maps to `NotFound` (`structured_reason: "RESOURCE_NOT_FOUND"`), and `SCOPE_PROJECTION_DENIED` maps to `Unauthorized` (`structured_reason: "SCOPE_PROJECTION_DENIED"`). Protocol layers MUST NOT override an anti-oracle `RESOURCE_NOT_FOUND` with `Unauthorized` or `SCOPE_PROJECTION_DENIED`.

## 5. Protocol-Visible Mapping of the Six MemoryReadPort Errors

### 5.1 Uniform Rule

The following six typed errors returned by MemoryReadPort to the MCP-facing adapter have their protocol-visible mapping owned by the MCP tool-execution boundary, specifically MCP Server Runtime / Agent Integration (C). These errors are not BMCP messages or H-owned wire-contract errors:

- `Unknown`
- `Unavailable`
- `InvalidRequest`
- `Unauthorized`
- `NotFound`
- `IntegrityFailure`

All six errors MUST be represented as MCP tool results.

All six errors MUST use `isError: true`.

All six errors MUST retain their own stable, machine-identifiable error types.

All six errors MUST NOT be converted into a JSON-RPC `error` object.

Every error MUST terminate the current read operation. Protected data MUST NOT continue to be read after an error occurs.

Partial-scope projection fail-closed verdicts from the security governance boundary (Layer-09 `scope-and-revocation-policy.md` §15.1: `RESOURCE_NOT_FOUND`, `SCOPE_PROJECTION_DENIED`, `NON_CANONICAL_PROJECTION_CONTRACT_VIOLATION`) MUST map deterministically per §5.2 onto these MCP tool-result error types (`isError: true`, never JSON-RPC `error`) while propagating the machine-identifiable `structured_reason` verbatim, without disclosing inaccessible resource existence or overriding anti-oracle decisions.

### 5.2 MCP Tool-Result Error-Mapping Table

| Error | Protocol-visible result (including `structured_reason` mapping) | Terminate current read | Additional requirement |
|---|---|---|---|
| `Unknown` | Tool result `Unknown` | Yes | MUST NOT be inferred as `NotFound` or success |
| `Unavailable` | Tool result `Unavailable` | Yes | MUST NOT be disguised as success or authoritative absence |
| `InvalidRequest` | Tool result `InvalidRequest` | Yes | MUST NOT continue processing the invalid read request |
| `Unauthorized` | Tool result `Unauthorized` (carries explicit projection denial `structured_reason: "SCOPE_PROJECTION_DENIED"`) | Yes | MUST NOT continue reading or disclose protected data; carries `SCOPE_PROJECTION_DENIED` ONLY when Layer-09 §15.1 explicitly selects explicit projection denial, and MUST NOT disclose inaccessible resource existence |
| `NotFound` | Tool result `NotFound` (carries anti-oracle denial `structured_reason: "RESOURCE_NOT_FOUND"`) | Yes | MUST NOT fabricate nonexistent content; when carrying Layer-09 §15.1 anti-oracle `RESOURCE_NOT_FOUND`, MUST return zero partial payload and MUST NOT be overridden with `Unauthorized` / `SCOPE_PROJECTION_DENIED` |
| `IntegrityFailure` | Tool result `IntegrityFailure` (carries non-canonical projection contract violation `structured_reason: "NON_CANONICAL_PROJECTION_CONTRACT_VIOLATION"`) | Yes | MUST fail closed and MUST NOT return incomplete, metadata-missing/conflicting, or unverified content |

### 5.3 Error-Layer Separation

A `MemoryReadPort` `InvalidRequest` and JSON-RPC `-32602 Invalid params` belong to different error layers.

If JSON-RPC parameters are invalid before tool execution, `-32602` applies.

If a valid JSON-RPC request has entered tool execution and the read port returns `InvalidRequest`, the server MUST return the tool result `InvalidRequest`.

Similarly, `Unauthorized` returned by MemoryReadPort MUST NOT be converted into JSON-RPC `-32602`.

The server MUST distinguish:

1. JSON-RPC request-envelope errors;
2. tool-argument validation errors;
3. transport-authentication failures;
4. tool-authorization failures;
5. MemoryReadPort execution errors.

These error layers MUST NOT override one another.

### 5.4 Data Protection on Failure

Any non-success read result MUST NOT contain unverified memory content.

`Unknown` MUST NOT be interpreted as authoritative absence.

`Unavailable` MUST NOT be interpreted as a successful authoritative read.

`NotFound` MUST NOT be fabricated into a successful record.

`IntegrityFailure` MUST NOT be downgraded into an ordinary successful result.

`Unauthorized` MUST NOT disclose whether a protected resource exists.

The server MUST NOT continue disclosing data through an unauthorized fallback read path after a read error occurs.

## 6. NON-NORMATIVE EVIDENCE

The following evidence explains the relationship between this contract and the current implementation. It does not create additional normative obligations.

Evidence baseline: `40afc35eb83761aa0f64dac893198bb064542a49`.

- `crates/bmcp-server/src/lib.rs:296-362`: Current connection handling reads one newline-delimited message and processes one response. It does not yet satisfy the single-connection multi-message session requirement.
- `crates/bmcp-server/src/lib.rs:412-419`: Read identity is established through transport authentication context.
- `crates/bmcp-server/src/lib.rs:462-486, 667-755`: At the evidence baseline, `parse_request` returns `Rejected` on parser or request-envelope errors before constructing a JSON-RPC error response. When it parses an object, it stores the raw `id` token without validating the permitted JSON-RPC ID types; a repeated `id` member overwrites the previous value. The `-32600` response `id: null` rule in Section 3.4 is therefore a proposed normative target, not implemented response behavior. Conformance requires duplicate-aware ID extraction, ID-type filtering, and explicit `-32600` / `-32700` response construction.
- `crates/bmcp-server/src/memory_read.rs:179-203`: The six MemoryReadPort errors and their stable error text.
- `crates/bmcp-server/src/tool_catalog.rs:287-324`: Authentication identity and read-authorization boundary.
- `crates/bmcp-server/src/tool_catalog.rs:607-608` and `651-652`: The six read-port errors are mapped to tool error results.
- `crates/bmcp-server/src/memory_read_tests.rs:142-207`: Regression tests establishing all six errors as tool results.
- `crates/bmcp-server/tests/rt_15_transport_identity.rs:67-168`: Transport identity cannot be overridden by JSON-RPC parameters, and failed authentication does not invoke the read port.

This evidence does not establish that M05-E, P7, or P8 has passed independent protocol-conformance verification.
