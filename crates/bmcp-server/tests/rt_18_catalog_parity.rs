//! RT-18: BMCP `Schema <-> Dispatch <-> Authz`, `OutputSchema <-> Return`,
//! and unknown-tool rejection stay in parity with the published catalog.
//!
//! The catalog pin below is deliberately external to `tool_catalog.rs`: it is
//! the contract the transport boundary publishes to clients. If a tool is
//! added, renamed, re-scoped, or made dispatchable without appearing in
//! `tools/list`, this harness fails instead of drifting silently.

use bmcp_server::{
    handle_request_body, handle_request_body_with_transport_authenticator_and_memory_port,
    AuthenticatedTransportIdentity, MemoryReadPort, MemoryReadPortError, ReadVerifiedRequest,
    ReadVerifiedResponse, SearchCandidatesRequest, SearchCandidatesResponse,
    TransportAuthenticationError, TransportAuthenticator,
};
use serde_json::Value;

/// The published Phase 1 contract: name -> authority and one schema-valid
/// argument object. `None` authority means the tool requires no transport
/// identity; the argument object is what the published `inputSchema` accepts.
struct ToolPin {
    name: &'static str,
    authority: Option<(&'static str, &'static str, &'static str)>,
    valid_arguments: &'static str,
}

const PINNED_CATALOG: &[ToolPin] = &[
    ToolPin {
        name: "protocol.diagnostics",
        authority: None,
        valid_arguments: "{}",
    },
    ToolPin {
        name: "memory.search_candidates",
        authority: Some((
            "memory_reader",
            "memory.candidates.read",
            "memory.search_candidates",
        )),
        valid_arguments: r#"{"query":"parity"}"#,
    },
    ToolPin {
        name: "memory.read_verified",
        authority: Some((
            "memory_reader",
            "memory.verified.read",
            "memory.read_verified",
        )),
        valid_arguments: r#"{"candidate_id":"c-1"}"#,
    },
    ToolPin {
        name: "validate_bmcp_message",
        authority: None,
        valid_arguments: r#"{"message":{}}"#,
    },
];

/// Phase 2 handlers exist in the crate but must never be listed or dispatched
/// in production. Their absence from `tools/list` is part of the parity.
const PHASE2_ONLY: &[&str] = &[
    "validate_applied_delivery_evidence",
    "digest_applied_delivery_evidence",
    "validate_unified_1_2_17_envelope",
];

struct TestAuthenticator {
    principal_class: &'static str,
    scopes: Vec<String>,
    capabilities: Vec<String>,
}

impl TestAuthenticator {
    fn full() -> Self {
        Self {
            principal_class: "memory_reader",
            scopes: vec![
                "memory.candidates.read".to_owned(),
                "memory.verified.read".to_owned(),
            ],
            capabilities: vec![
                "memory.search_candidates".to_owned(),
                "memory.read_verified".to_owned(),
            ],
        }
    }

    fn without_scope() -> Self {
        Self {
            principal_class: "memory_reader",
            scopes: Vec::new(),
            capabilities: vec!["memory.search_candidates".to_owned()],
        }
    }

    fn without_capability() -> Self {
        Self {
            principal_class: "memory_reader",
            scopes: vec!["memory.candidates.read".to_owned()],
            capabilities: Vec::new(),
        }
    }

    fn wrong_class() -> Self {
        Self {
            principal_class: "auditor",
            scopes: vec!["memory.candidates.read".to_owned()],
            capabilities: vec!["memory.search_candidates".to_owned()],
        }
    }
}

impl TransportAuthenticator for TestAuthenticator {
    fn authenticate(
        &self,
        credential: &[u8],
    ) -> Result<AuthenticatedTransportIdentity, TransportAuthenticationError> {
        if credential != b"rt-18-credential" {
            return Err(TransportAuthenticationError::InvalidCredential);
        }

        AuthenticatedTransportIdentity::from_verified_claims(
            "rt18-principal",
            "rt18-tenant",
            self.principal_class,
            self.scopes.clone(),
            self.capabilities.clone(),
        )
    }
}

#[derive(Default)]
struct CountingMemoryPort;

impl MemoryReadPort for CountingMemoryPort {
    fn search_candidates(
        &self,
        _request: SearchCandidatesRequest,
    ) -> Result<SearchCandidatesResponse, MemoryReadPortError> {
        Ok(SearchCandidatesResponse {
            candidates: Vec::new(),
        })
    }

    fn read_verified(
        &self,
        _request: ReadVerifiedRequest,
    ) -> Result<ReadVerifiedResponse, MemoryReadPortError> {
        Err(MemoryReadPortError::Unavailable)
    }
}

fn responded(outcome: bmcp_server::RequestOutcome) -> Value {
    match outcome {
        bmcp_server::RequestOutcome::Responded { body } => {
            serde_json::from_str(&body).expect("server response must be valid JSON")
        }
        other => panic!("expected a response, got {other:?}"),
    }
}

fn call_unauthenticated(id: u64, name: &str, arguments: &str) -> Value {
    let body = serde_json::json!({
        "jsonrpc": "2.0",
        "id": id,
        "method": "tools/call",
        "params": {
            "name": name,
            "arguments": serde_json::from_str::<Value>(arguments)
                .expect("arguments must be valid JSON"),
        },
    })
    .to_string();
    responded(handle_request_body(body.as_bytes()))
}

fn call_authenticated(
    id: u64,
    authenticator: &TestAuthenticator,
    name: &str,
    arguments: &str,
) -> Value {
    let body = serde_json::json!({
        "jsonrpc": "2.0",
        "id": id,
        "method": "tools/call",
        "params": {
            "name": name,
            "arguments": serde_json::from_str::<Value>(arguments)
                .expect("arguments must be valid JSON"),
        },
    })
    .to_string();
    let port = CountingMemoryPort;
    responded(
        handle_request_body_with_transport_authenticator_and_memory_port(
            body.as_bytes(),
            b"rt-18-credential",
            authenticator,
            Some(&port),
        ),
    )
}

fn listed_tools() -> Vec<Value> {
    let body = br#"{"jsonrpc":"2.0","id":1,"method":"tools/list"}"#;
    let response = responded(handle_request_body(body));
    response["result"]["tools"]
        .as_array()
        .expect("tools/list must return an array")
        .clone()
}

fn tool_error_code(response: &Value) -> String {
    response["result"]["content"][0]["text"]
        .as_str()
        .expect("tool errors are delivered as text content")
        .to_owned()
}

#[test]
fn rt_18_published_catalog_matches_the_pinned_contract() {
    let tools = listed_tools();
    let mut listed: Vec<String> = tools
        .iter()
        .map(|tool| {
            tool["name"]
                .as_str()
                .expect("every catalog entry has a name")
                .to_owned()
        })
        .collect();
    listed.sort();

    let mut pinned: Vec<String> = PINNED_CATALOG
        .iter()
        .map(|pin| pin.name.to_owned())
        .collect();
    pinned.sort();

    assert_eq!(
        listed, pinned,
        "tools/list drifted from the pinned contract"
    );

    for tool in &tools {
        let schema = &tool["inputSchema"];
        assert_eq!(
            schema["type"], "object",
            "{} must publish an object input schema",
            tool["name"]
        );
        assert!(
            tool.get("handler").is_none(),
            "{} leaked dispatch metadata into the published catalog",
            tool["name"]
        );
        assert!(
            tool["description"].as_str().is_some_and(|d| !d.is_empty()),
            "{} must publish a description",
            tool["name"]
        );
    }

    for phase2 in PHASE2_ONLY {
        assert!(
            !listed.iter().any(|name| name == phase2),
            "{phase2} is Phase 2 and must not be advertised"
        );
    }
}

fn rt18_probe_with_unexpected_member(arguments: &str) -> String {
    let mut probe: Value =
        serde_json::from_str(arguments).expect("pinned arguments must be valid JSON");
    probe
        .as_object_mut()
        .expect("pinned arguments must be a JSON object")
        .insert(
            "__rt18_unexpected".to_owned(),
            Value::String("probe".to_owned()),
        );
    probe.to_string()
}

#[test]
fn rt_18_schema_dispatch_parity_rejects_arguments_the_schema_forbids() {
    // Every published tool declares `additionalProperties: false`, so the
    // dispatcher must reject an unexpected member before reaching a handler.
    for pin in PINNED_CATALOG {
        // Start from a schema-valid object so the only violation is the
        // unexpected member; a missing required member would mask it.
        let probe = rt18_probe_with_unexpected_member(pin.valid_arguments);

        let response = call_authenticated(1801, &TestAuthenticator::full(), pin.name, &probe);
        assert_eq!(response["error"]["code"], -32602, "{}", pin.name);
        let message = response["error"]["message"]
            .as_str()
            .expect("error message is a string");
        assert!(
            message.contains("unexpected argument: __rt18_unexpected"),
            "{} accepted an argument its schema forbids: {message}",
            pin.name
        );
    }

    // Explicit regression coverage: an empty nested object must remain intact
    // when the unexpected member is inserted into the outer argument object.
    let nested_probe = rt18_probe_with_unexpected_member(r#"{"message":{}}"#);
    let response = call_authenticated(
        1804,
        &TestAuthenticator::full(),
        "validate_bmcp_message",
        &nested_probe,
    );
    assert_eq!(response["error"]["code"], -32602);
    let message = response["error"]["message"]
        .as_str()
        .expect("error message is a string");
    assert!(
        message.contains("unexpected argument: __rt18_unexpected"),
        "validate_bmcp_message accepted an unexpected argument with an empty nested object: {message}"
    );

    // Missing required members fail closed with the member named.
    let response = call_authenticated(
        1802,
        &TestAuthenticator::full(),
        "memory.search_candidates",
        "{}",
    );
    assert_eq!(response["error"]["code"], -32602);
    assert!(
        response["error"]["message"]
            .as_str()
            .is_some_and(|m| m.contains("missing required argument: query")),
        "schema-declared required member was not enforced"
    );

    // A schema-valid argument reaches the handler instead of being rejected.
    let response = call_authenticated(
        1803,
        &TestAuthenticator::full(),
        "memory.search_candidates",
        r#"{"query":"parity"}"#,
    );
    assert_eq!(
        response["result"]["isError"], false,
        "schema-valid arguments must dispatch: {response}"
    );
}

#[test]
fn rt_18_authz_parity_gates_every_identity_tool_fail_closed() {
    for pin in PINNED_CATALOG {
        let Some((class, scope, capability)) = pin.authority else {
            continue;
        };

        // No transport identity at all.
        let response = call_unauthenticated(1810, pin.name, r#"{}"#);
        assert_eq!(
            tool_error_code(&response),
            r#"{"error":"Unauthenticated"}"#,
            "{} must fail closed without a transport identity",
            pin.name
        );

        // Identity without the pinned scope.
        let response =
            call_authenticated(1811, &TestAuthenticator::without_scope(), pin.name, r#"{}"#);
        assert_eq!(
            tool_error_code(&response),
            r#"{"error":"Unauthorized"}"#,
            "{} accepted a caller without scope {scope}",
            pin.name
        );

        // Identity without the pinned capability.
        let response = call_authenticated(
            1812,
            &TestAuthenticator::without_capability(),
            pin.name,
            r#"{}"#,
        );
        assert_eq!(
            tool_error_code(&response),
            r#"{"error":"Unauthorized"}"#,
            "{} accepted a caller without capability {capability}",
            pin.name
        );

        // Identity with the wrong principal class.
        let response =
            call_authenticated(1813, &TestAuthenticator::wrong_class(), pin.name, r#"{}"#);
        assert_eq!(
            tool_error_code(&response),
            r#"{"error":"Unauthorized"}"#,
            "{} accepted a caller whose class is not {class}",
            pin.name
        );
    }

    // The identity-free tool stays callable without a transport identity.
    let response = call_unauthenticated(1814, "protocol.diagnostics", "{}");
    assert_eq!(
        response["result"]["isError"], false,
        "protocol.diagnostics must not require identity: {response}"
    );
}

#[test]
fn rt_18_unknown_and_phase2_tools_are_rejected_not_silently_dispatched() {
    let response = call_unauthenticated(1820, "memory.does_not_exist", "{}");
    assert_eq!(response["error"]["code"], -32602);
    assert!(
        response["error"]["message"]
            .as_str()
            .is_some_and(|m| m == "unknown tool: memory.does_not_exist"),
        "unknown tools must be named in the rejection"
    );

    for phase2 in PHASE2_ONLY {
        let response = call_unauthenticated(1821, phase2, "{}");
        assert_eq!(
            tool_error_code(&response),
            r#"{"error":"UnavailableInPhase"}"#,
            "{phase2} is not in tools/list and must not be dispatchable"
        );
    }
}

#[test]
fn rt_18_return_shape_matches_the_published_output_envelope() {
    let mut responses = vec![
        call_unauthenticated(1830, "protocol.diagnostics", "{}"),
        call_authenticated(
            1831,
            &TestAuthenticator::full(),
            "memory.search_candidates",
            r#"{"query":"shape"}"#,
        ),
        call_authenticated(
            1832,
            &TestAuthenticator::full(),
            "memory.read_verified",
            r#"{"candidate_id":"c-1"}"#,
        ),
    ];

    for response in responses.drain(..) {
        assert_eq!(response["jsonrpc"], "2.0");
        assert!(
            response.get("error").is_none(),
            "unexpected error: {response}"
        );

        let result = response["result"]
            .as_object()
            .expect("every successful call returns a result object");

        let mut keys: Vec<&str> = result.keys().map(String::as_str).collect();
        keys.sort();
        assert_eq!(
            keys,
            vec!["content", "isError"],
            "return shape drifted from the published envelope"
        );

        let content = result["content"]
            .as_array()
            .expect("content is an array of text parts");
        assert_eq!(content.len(), 1, "exactly one text part is published");
        assert_eq!(content[0]["type"], "text");
        assert!(
            content[0]["text"].as_str().is_some_and(|t| !t.is_empty()),
            "every call returns a non-empty text part"
        );
        assert!(
            result["isError"].is_boolean(),
            "isError is always a boolean"
        );
    }
}
