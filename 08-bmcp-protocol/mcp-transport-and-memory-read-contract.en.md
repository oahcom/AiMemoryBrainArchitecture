---
document_metadata:
  domain: protocol
  role: normative-standard
  steward: "user-authorized operator (delegated by account owner)"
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
        - "Issue #1873"
        - "Issue #874"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Proposed normative text. No Owner approval or independent conformance verdict is asserted."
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
    normative_status: Informative
---

# BMCP MCP Transport, JSON-RPC Error and MemoryReadPort Authenticated Read Contract

## 1. Scope and Effect

This document defines BMCP protocol obligations for standard MCP sessions, JSON-RPC 2.0 error handling, and authenticated MemoryReadPort reads.

The following areas remain OPEN and are OUT OF SCOPE for this document: multi-Agent sharing; Provider capability profiles; cross-Agent provenance and delegation; portable export/import; and migration compatibility matrices. This document does not define, settle, or claim convergence on any of these areas. Their requirements and disposition remain open for separate specification and review.

This document does not prescribe Rust implementations, specific functions, thread models, locking strategies, database implementations, or networking libraries.

MUST, MUST NOT, SHALL, and SHALL NOT in this document express proposed normative requirements.

This document is currently Draft, Non-Canonical, and Unverified. It does not assert Owner approval of these requirements.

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
- A JSON string newline MUST be represented using JSON escaping and MUST NOT create a literal physical newline inside a message.

For Streamable HTTP transport:

- Each HTTP `POST` request body MUST contain exactly one JSON-RPC message permitted by the negotiated MCP protocol version; a JSON-RPC batch (array) MUST NOT be used as a valid Streamable HTTP `POST` message set. For MCP `2025-11-25`, that single message MAY be a request, notification, or response. For MCP `2026-07-28` and later, a client-originated `POST` body MUST contain exactly one request or notification, and MUST NOT contain a response or JSON-RPC batch. HTTP response boundaries MUST be respected independently.
- For a stateful Streamable HTTP session using the legacy session mechanism, `Mcp-Session-Id` MUST be used to associate successive HTTP requests with the same logical session.
- The logical session identified by `Mcp-Session-Id` MUST NOT be equated with, or made dependent on, one continuously open physical TCP connection. Separate HTTP requests MAY use separate underlying connections while referring to the same logical session.
- A stateless Streamable HTTP exchange MUST be handled according to its request/response boundaries without inventing a persistent connection requirement.

Each transport binding MUST define its own message boundaries, ordering, and applicable session lifecycle. A receiver MUST NOT impose stdio newline framing on HTTP messages or impose a cross-transport requirement for one persistent physical connection.

### 2.3 Initialization Notifications and Version Scope

For MCP protocol versions `2025-11-25` and earlier, after a successful `initialize` exchange, `notifications/initialized` is a JSON-RPC notification used to signal completion of initialization.

The server MUST NOT return a JSON-RPC response to it.

The server MUST NOT return a JSON-RPC error response to it.

The server MUST NOT interpret it as an ordinary request or synthesize a response with `id: null`.

The no-response requirement above applies to all JSON-RPC notifications, not only `notifications/initialized`.

After successfully receiving this notification, the server MUST keep the logical session available for subsequent `tools/list` and `tools/call` messages.

MCP protocol version `2026-07-28` and later does not require the `initialize` / `notifications/initialized` handshake. A server implementing those versions MUST NOT reject an otherwise valid self-contained request solely because either handshake message was not sent. If `notifications/initialized` is received as a notification, it remains subject to JSON-RPC notification semantics and MUST NOT produce a response.

## 3. JSON-RPC Parsing and Error Classification

### 3.1 Mandatory Decision Order

JSON-RPC error classification MUST follow this order:

1. Message-frame recognition and JSON-text parsing.
2. JSON-RPC request-envelope validation.
3. Method-name resolution.
4. Method-parameter validation.
5. Method execution and server-side runtime-error handling.

A later stage MUST NOT override an error category already established by an earlier stage.

### 3.2 Error-Code Responsibilities

| Error code | Name | Trigger condition | Response requirement |
|---|---|---|---|
| `-32700` | Parse error | JSON text cannot be parsed, including an empty message frame | `id` MUST be `null`; JSON parsing failed, so the request ID cannot be extracted |
| `-32600` | Invalid Request | JSON is valid, but the message does not conform to the JSON-RPC 2.0 Request Object envelope structure | Echo a reliably identifiable valid request `id` as required by JSON-RPC 2.0 Section 5; otherwise the response `id` MUST be `null` |
| `-32601` | Method not found | The request envelope is valid but the method does not exist | Return Method not found |
| `-32602` | Invalid params | The method exists but its parameters violate the method contract | Return Invalid params |
| `-32000` | Server error | Server execution fails after protocol and parameter validation | Return a server error |

For a request that produces a JSON-RPC error response, the response object's `id` MUST follow JSON-RPC 2.0 Section 5: the server MUST echo the exact value (String, Number, or Null), without changing its type or value, only when a valid `id` member can be reliably identified in the original request's top-level object; if a valid request `id` cannot be reliably identified, the response `id` MUST be JSON `null`. The server MUST NOT infer an ID from nested fields, non-object values, or ambiguous/duplicate `id` members. This response-ID rule is independent of error-code classification and MUST NOT change the classification result. Notifications MUST follow no-response semantics and MUST NOT receive a response.

### 3.3 Mandatory Parse-Error Semantics

When a message cannot be parsed as valid JSON text, the server MUST return a JSON-RPC 2.0 error response:

- `code` MUST be `-32700`.
- `message` MUST be `Parse error`.
- `id` MUST always be `null`, because the request ID cannot be determined from input that failed JSON parsing.

The `-32700` response MUST use `id: null` regardless of whether any fragment of the unparseable input appears to contain an ID.

The server MUST NOT silently discard the message, close the connection without a response, or substitute an unresponsive EOF for this error response.

An empty message frame MUST follow the same parse-failure semantics.

### 3.4 Distinguishing Valid JSON from Invalid Protocol Structure

Successful JSON parsing and a valid JSON-RPC request are two independent determinations.

Any valid JSON message that does not conform to the JSON-RPC 2.0 Request Object envelope structure MUST uniformly be classified as `-32600`, not `-32700`, `-32601`, `-32602`, or `-32000`. This includes, but is not limited to: a top-level value that is not an object; a missing or incorrect `jsonrpc: "2.0"`; a missing `method` or a `method` whose type is not String; and a present `params` whose type is neither Object nor Array. This classification is wholly independent of whether an `id` is present, valid, or reliably extractable; even when a valid `id` can be reliably identified, the classification MUST remain `-32600`. The response object's `id` MUST follow the single authoritative definition in Section 3.2.

Error-code classification MUST be determined solely by the decision stages and Request Object envelope structure specified in Section 3.1; the presence, validity, or extractability of an `id` MUST NOT change the error-code classification. Echoing the `id` or using `null` in an error response MUST follow strictly the JSON-RPC 2.0 Section 5 rule stated in Section 3.2.

A `-32700` Parse error response MUST use `id: null`, as specified in Section 3.3.

An unknown method in a valid JSON-RPC envelope MUST be classified as `-32601`.

Parameters that do not satisfy an existing method's contract MUST be classified as `-32602`.

Errors occurring during server execution MUST NOT be disguised as JSON parse errors or method-parameter errors.

### 3.5 Non-Interchangeability of Error Codes

The five error codes above MUST retain their independent protocol semantics.

The server MUST NOT:

- Classify valid JSON with an invalid request structure as `-32700`.
- Classify an unknown method as `-32602`.
- Classify invalid parameters as `-32601`.
- Classify a JSON parsing failure as `-32600`.
- Disguise server execution failures as `-32602`.
- Use `-32000` in place of an identifiable parsing, envelope, method, or parameter error.

For notifications, regardless of whether the method exists, the server MUST follow notification no-response semantics and MUST NOT generate a JSON-RPC response.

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

## 5. Protocol-Visible Mapping of the Six MemoryReadPort Errors

### 5.1 Uniform Rule

The following six errors returned by MemoryReadPort belong to the tool-execution layer:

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

### 5.2 Error-Mapping Table

| Error | Protocol-visible result | Terminate current read | Additional requirement |
|---|---|---|---|
| `Unknown` | Tool result `Unknown` | Yes | MUST NOT be inferred as `NotFound` or success |
| `Unavailable` | Tool result `Unavailable` | Yes | MUST NOT be disguised as success or authoritative absence |
| `InvalidRequest` | Tool result `InvalidRequest` | Yes | MUST NOT continue processing the invalid read request |
| `Unauthorized` | Tool result `Unauthorized` | Yes | MUST NOT continue reading or disclose protected data |
| `NotFound` | Tool result `NotFound` | Yes | MUST NOT fabricate nonexistent content |
| `IntegrityFailure` | Tool result `IntegrityFailure` | Yes | MUST fail closed and MUST NOT return incomplete or unverified content |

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
