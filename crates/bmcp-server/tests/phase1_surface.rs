use bmcp_server::{
    authorize_tool, handle_request_body_with_context, render_tools_list, resolve_handler,
    AllowedPhase, AuthenticatedCaller, CallerAuthenticator, CatalogError, RequestOutcome,
    RequiredCapability, RequiredPrincipalClass, RequiredScope, StartupIdentity, ToolDescriptor,
    TransportContext, TrustedPeerIdentity, TrustedProcessIdentity, TrustedStartupAuthenticator,
    TOOL_CATALOG,
};
use serde_json::Value;

fn outcome_body(outcome: RequestOutcome) -> String {
    match outcome {
        RequestOutcome::Responded { body } => body,
        RequestOutcome::Unknown { reason } => panic!("unexpected unknown outcome: {reason}"),
        RequestOutcome::Rejected { reason } => panic!("unexpected rejected outcome: {reason}"),
    }
}

fn call(id: u64, tool: &str, arguments_json: &str) -> Vec<u8> {
    format!(
        r#"{{"jsonrpc":"2.0","id":{id},"method":"tools/call","params":{{"name":{},"arguments":{arguments_json}}}}}"#,
        serde_json::to_string(tool).expect("tool name serialization should succeed")
    )
    .into_bytes()
}

fn call_without_arguments(id: u64, tool: &str) -> Vec<u8> {
    format!(
        r#"{{"jsonrpc":"2.0","id":{id},"method":"tools/call","params":{{"name":{}}}}}"#,
        serde_json::to_string(tool).expect("tool name serialization should succeed")
    )
    .into_bytes()
}

fn text_of(body: &str) -> (String, bool) {
    let value: Value = serde_json::from_str(body).expect("response must be valid JSON");
    let text = value["result"]["content"][0]["text"]
        .as_str()
        .expect("tool response must contain text content")
        .to_owned();
    let is_error = value["result"]["isError"]
        .as_bool()
        .expect("tool response must contain isError");
    (text, is_error)
}

fn controlled_stdio(subject: &str) -> TransportContext {
    TransportContext::ControlledStdio {
        process_identity: TrustedProcessIdentity::new(subject),
    }
}

fn system_identity() -> StartupIdentity {
    StartupIdentity {
        principal_id: "system".to_owned(),
        tenant_id: "default".to_owned(),
        principal_class: RequiredPrincipalClass::System,
        capabilities: vec![
            RequiredCapability::ProtocolDiagnostics,
            RequiredCapability::MemoryRead,
        ],
        scopes: vec![RequiredScope::Protocol, RequiredScope::MemoryRead],
    }
}

fn ordinary_user_identity() -> StartupIdentity {
    StartupIdentity {
        principal_id: "ordinary-user".to_owned(),
        tenant_id: "tenant-a".to_owned(),
        principal_class: RequiredPrincipalClass::OrdinaryUser,
        capabilities: vec![],
        scopes: vec![],
    }
}

fn memory_reader_identity() -> StartupIdentity {
    StartupIdentity {
        principal_id: "reader-a".to_owned(),
        tenant_id: "tenant-a".to_owned(),
        principal_class: RequiredPrincipalClass::AuthorizedMemoryReader,
        capabilities: vec![RequiredCapability::MemoryRead],
        scopes: vec![RequiredScope::MemoryRead],
    }
}

fn authenticated_caller(
    identity: StartupIdentity,
    transport: &TransportContext,
) -> AuthenticatedCaller {
    TrustedStartupAuthenticator::new(identity)
        .authenticate(transport)
        .expect("trusted startup identity should authenticate")
}

fn response_json(body: &str) -> Value {
    serde_json::from_str(body).expect("response must be valid JSON")
}

fn rpc_error(body: &str) -> (i64, String) {
    let value = response_json(body);
    (
        value["error"]["code"]
            .as_i64()
            .expect("JSON-RPC error must contain an integer code"),
        value["error"]["message"]
            .as_str()
            .expect("JSON-RPC error must contain a message")
            .to_owned(),
    )
}

#[test]
fn rt15_principal_id_in_request_never_establishes_identity() {
    let identity = ordinary_user_identity();
    let authenticator = TrustedStartupAuthenticator::new(identity);
    let transport = controlled_stdio("ordinary-user");

    let with_spoofed_identity = call(
        15,
        "memory.search_candidates",
        r#"{"tenant_id":"tenant-a","query":"q","limit":5,"principal_id":"admin","namespace":"admin-ns"}"#,
    );
    let without_spoofed_identity = call(
        15,
        "memory.search_candidates",
        r#"{"tenant_id":"tenant-a","query":"q","limit":5}"#,
    );

    let first = outcome_body(handle_request_body_with_context(
        &with_spoofed_identity,
        &transport,
        &authenticator,
    ));
    let second = outcome_body(handle_request_body_with_context(
        &without_spoofed_identity,
        &transport,
        &authenticator,
    ));

    let (text, is_error) = text_of(&first);
    assert!(is_error);
    assert_eq!(text, "AUTHZ_DENIED:PRINCIPAL_CLASS_NOT_ALLOWED");
    assert_eq!(
        first, second,
        "request-supplied principal_id and namespace must not change caller identity"
    );
    assert!(!text.starts_with("AUTHENTICATION_FAILED:"));

    let caller = authenticator
        .authenticate(&transport)
        .expect("ordinary user startup identity should authenticate");
    assert_eq!(caller.principal_id().as_str(), "ordinary-user");
    assert_eq!(caller.tenant_id().as_str(), "tenant-a");
}

#[test]
fn rt16_cross_tenant_search_candidates_is_denied() {
    let identity = memory_reader_identity();
    let authenticator = TrustedStartupAuthenticator::new(identity);
    let transport = controlled_stdio("reader-a");

    let cross_tenant_search = call(
        160,
        "memory.search_candidates",
        r#"{"tenant_id":"tenant-b","query":"q","limit":5}"#,
    );
    let cross_tenant_body = outcome_body(handle_request_body_with_context(
        &cross_tenant_search,
        &transport,
        &authenticator,
    ));
    let (cross_tenant_text, cross_tenant_is_error) = text_of(&cross_tenant_body);
    assert!(cross_tenant_is_error);
    assert_eq!(cross_tenant_text, "CROSS_TENANT_DENIED");

    let same_tenant_search = call(
        161,
        "memory.search_candidates",
        r#"{"tenant_id":"tenant-a","query":"q","limit":5}"#,
    );
    let same_tenant_body = outcome_body(handle_request_body_with_context(
        &same_tenant_search,
        &transport,
        &authenticator,
    ));
    let (same_tenant_text, same_tenant_is_error) = text_of(&same_tenant_body);
    assert!(same_tenant_is_error);
    assert_eq!(same_tenant_text, "MEMORY_READ_AUTHORITY_UNAVAILABLE");

    let cross_tenant_read = call(
        162,
        "memory.read_verified",
        r#"{"tenant_id":"tenant-b","reference_id":"r1"}"#,
    );
    let cross_tenant_read_body = outcome_body(handle_request_body_with_context(
        &cross_tenant_read,
        &transport,
        &authenticator,
    ));
    let (cross_tenant_read_text, cross_tenant_read_is_error) =
        text_of(&cross_tenant_read_body);
    assert!(cross_tenant_read_is_error);
    assert_eq!(cross_tenant_read_text, "CROSS_TENANT_DENIED");
}

#[test]
fn rt18_schema_dispatch_parity() {
    for descriptor in TOOL_CATALOG.iter() {
        let resolved = resolve_handler(descriptor.name).unwrap_or_else(|error| {
            panic!(
                "catalog tool {} did not resolve: {error:?}",
                descriptor.name
            )
        });
        assert_eq!(
            resolved.input_schema, descriptor.input_schema,
            "resolved schema differs from catalog schema for {}",
            descriptor.name
        );
    }

    for descriptor in TOOL_CATALOG.iter() {
        let (transport, authenticator) = match descriptor.name {
            "memory.search_candidates" | "memory.read_verified" => (
                controlled_stdio("reader-a"),
                TrustedStartupAuthenticator::new(memory_reader_identity()),
            ),
            _ => (
                controlled_stdio("system"),
                TrustedStartupAuthenticator::new(system_identity()),
            ),
        };

        let request = call_without_arguments(180, descriptor.name);
        let body = outcome_body(handle_request_body_with_context(
            &request,
            &transport,
            &authenticator,
        ));

        match descriptor.name {
            "protocol_diagnostics" => {
                let (text, is_error) = text_of(&body);
                assert!(
                    !is_error,
                    "protocol_diagnostics must work without arguments: {body}"
                );

                let diagnostics: Value = serde_json::from_str(&text)
                    .expect("protocol diagnostics text must be JSON");
                assert!(diagnostics.get("protocol_version").is_some());
                assert!(diagnostics.get("server_name").is_some());
                assert!(diagnostics.get("server_version").is_some());
                assert!(diagnostics.get("schema_artifact_revision").is_some());
                assert!(diagnostics.get("wire_schema_version").is_some());
                assert!(diagnostics.get("tool_count").is_some());
                assert!(diagnostics.get("phase").is_some());
                assert!(diagnostics.get("table_count").is_none());
            }
            "memory.search_candidates" => {
                let (code, message) = rpc_error(&body);
                assert_eq!(code, -32602);
                assert!(
                    message.contains("tools/call requires arguments")
                        || message.contains("arguments.tenant_id"),
                    "missing-arguments error must identify arguments or arguments.tenant_id: {message}"
                );
            }
            "memory.read_verified" => {
                let (code, message) = rpc_error(&body);
                assert_eq!(code, -32602);
                assert!(
                    message.contains("tools/call requires arguments")
                        || message.contains("arguments.tenant_id"),
                    "missing-arguments error must identify arguments or arguments.tenant_id: {message}"
                );
            }

            "validate_applied_delivery_evidence" => {
                let (code, message) = rpc_error(&body);
                assert_eq!(code, -32602);
                assert!(
                    message.contains("arguments.evidence"),
                    "missing-arguments error must identify arguments.evidence: {message}"
                );
            }
            "digest_applied_delivery_evidence" => {
                let (code, message) = rpc_error(&body);
                assert_eq!(code, -32602);
                assert!(
                    message.contains("arguments.evidence"),
                    "missing-arguments error must identify arguments.evidence: {message}"
                );
            }
            "validate_unified_1_2_17_envelope" => {
                let (code, message) = rpc_error(&body);
                assert_eq!(code, -32602);
                assert!(
                    message.contains("arguments.envelope"),
                    "missing-arguments error must identify arguments.envelope: {message}"
                );
            }
            other => panic!("unexpected catalog tool: {other}"),
        }
    }
}

#[test]
fn rt18_catalog_authz_parity() {
    let transport = controlled_stdio("authz-parity-test");

    for descriptor in TOOL_CATALOG.iter() {
        let wrong_principal_class = match descriptor.required_principal_class {
            RequiredPrincipalClass::System => RequiredPrincipalClass::AuthorizedMemoryReader,
            RequiredPrincipalClass::AuthorizedMemoryReader => RequiredPrincipalClass::System,
            RequiredPrincipalClass::OrdinaryUser => RequiredPrincipalClass::System,
        };

        let wrong_class_identity = StartupIdentity {
            principal_id: "authz-parity-test".to_owned(),
            tenant_id: "default".to_owned(),
            principal_class: wrong_principal_class,
            capabilities: vec![
                RequiredCapability::ProtocolDiagnostics,
                RequiredCapability::MemoryRead,
            ],
            scopes: vec![RequiredScope::Protocol, RequiredScope::MemoryRead],
        };
        let wrong_class_caller =
            authenticated_caller(wrong_class_identity, &transport);
        let wrong_class_error =
            authorize_tool(descriptor, &wrong_class_caller)
                .expect_err("wrong principal class must be denied");
        assert_eq!(
            wrong_class_error.reason_code(),
            "PRINCIPAL_CLASS_NOT_ALLOWED",
            "wrong-class authorization mismatch for {}",
            descriptor.name
        );

        let missing_capability = match descriptor.required_capability {
            RequiredCapability::ProtocolDiagnostics => RequiredCapability::MemoryRead,
            RequiredCapability::MemoryRead => RequiredCapability::ProtocolDiagnostics,
        };
        let missing_capability_identity = StartupIdentity {
            principal_id: "authz-parity-test".to_owned(),
            tenant_id: "default".to_owned(),
            principal_class: descriptor.required_principal_class,
            capabilities: vec![missing_capability],
            scopes: vec![RequiredScope::Protocol, RequiredScope::MemoryRead],
        };
        let missing_capability_caller =
            authenticated_caller(missing_capability_identity, &transport);
        let missing_capability_error =
            authorize_tool(descriptor, &missing_capability_caller)
                .expect_err("missing capability must be denied");
        assert_eq!(
            missing_capability_error.reason_code(),
            "CAPABILITY_MISSING",
            "missing-capability authorization mismatch for {}",
            descriptor.name
        );

        let missing_scope = match descriptor.required_scope {
            RequiredScope::Protocol => RequiredScope::MemoryRead,
            RequiredScope::MemoryRead => RequiredScope::Protocol,
        };
        let missing_scope_identity = StartupIdentity {
            principal_id: "authz-parity-test".to_owned(),
            tenant_id: "default".to_owned(),
            principal_class: descriptor.required_principal_class,
            capabilities: vec![
                RequiredCapability::ProtocolDiagnostics,
                RequiredCapability::MemoryRead,
            ],
            scopes: vec![missing_scope],
        };
        let missing_scope_caller =
            authenticated_caller(missing_scope_identity, &transport);
        let missing_scope_error =
            authorize_tool(descriptor, &missing_scope_caller)
                .expect_err("missing scope must be denied");
        assert_eq!(
            missing_scope_error.reason_code(),
            "SCOPE_MISSING",
            "missing-scope authorization mismatch for {}",
            descriptor.name
        );
    }
}

#[test]
fn rt18_phase_parity_rejects_phase_two_tools() {
    let transport = controlled_stdio("system");
    let caller = authenticated_caller(system_identity(), &transport);

    let phase_two_descriptor = ToolDescriptor {
        allowed_phase: AllowedPhase::Phase2,
        ..TOOL_CATALOG[0]
    };
    let phase_error = authorize_tool(&phase_two_descriptor, &caller)
        .expect_err("Phase-2 descriptor must be rejected in Phase-1");
    assert_eq!(phase_error.reason_code(), "PHASE_NOT_ALLOWED");

    for name in ["memory.publish", "memory.forget", "admin.memory"] {
        assert!(
            matches!(resolve_handler(name), Err(CatalogError::UnknownTool { name: _ })),
            "{name} must not resolve in the Phase-1 catalog"
        );
    }

    let rendered = render_tools_list().expect("tool catalog should render");
    for name in ["memory.publish", "memory.forget", "admin.memory"] {
        assert!(
            !rendered.contains(name),
            "{name} must not be visible in the Phase-1 tools/list"
        );
    }
}

#[test]
fn rt18_identity_parity_unknown_tool_fails_closed() {
    let request = call(186, "memory.publish", "{}");
    let body = outcome_body(handle_request_body_with_context(
        &request,
        &controlled_stdio("system"),
        &TrustedStartupAuthenticator::new(system_identity()),
    ));

    let (code, message) = rpc_error(&body);
    assert_eq!(code, -32602);
    assert_eq!(message, "unknown tool: memory.publish");
}

#[test]
fn tools_list_visibility_is_not_authorization() {
    let rendered = render_tools_list().expect("tool catalog should render");
    assert!(rendered.contains("memory.search_candidates"));

    let authenticator = TrustedStartupAuthenticator::new(ordinary_user_identity());
    let transport = controlled_stdio("ordinary-user");
    let request = call(
        187,
        "memory.search_candidates",
        r#"{"tenant_id":"tenant-a","query":"q","limit":5}"#,
    );
    let body = outcome_body(handle_request_body_with_context(
        &request,
        &transport,
        &authenticator,
    ));

    let (text, is_error) = text_of(&body);
    assert!(is_error);
    assert_eq!(text, "AUTHZ_DENIED:PRINCIPAL_CLASS_NOT_ALLOWED");
}

#[test]
fn phase1_memory_read_is_fail_closed_placeholder() {
    let authenticator = TrustedStartupAuthenticator::new(memory_reader_identity());
    let transport = controlled_stdio("reader-a");

    let search_request = call(
        188,
        "memory.search_candidates",
        r#"{"tenant_id":"tenant-a","query":"q","limit":5}"#,
    );
    let search_body = outcome_body(handle_request_body_with_context(
        &search_request,
        &transport,
        &authenticator,
    ));
    let (search_text, search_is_error) = text_of(&search_body);
    assert!(search_is_error);
    assert_eq!(search_text, "MEMORY_READ_AUTHORITY_UNAVAILABLE");
    assert!(!search_body.contains(r#""candidates":[]""#));

    let read_request = call(
        189,
        "memory.read_verified",
        r#"{"tenant_id":"tenant-a","reference_id":"r1"}"#,
    );
    let read_body = outcome_body(handle_request_body_with_context(
        &read_request,
        &transport,
        &authenticator,
    ));
    let (read_text, read_is_error) = text_of(&read_body);
    assert!(read_is_error);
    assert_eq!(read_text, "MEMORY_READ_AUTHORITY_UNAVAILABLE");
    assert!(!read_body.contains(r#""candidates":[]""#));
}

#[test]
fn loopback_without_authenticated_peer_is_rejected() {
    let transport = TransportContext::Loopback {
        peer_identity: TrustedPeerIdentity::unauthenticated(),
    };
    let authenticator = TrustedStartupAuthenticator::new(system_identity());
    let request = call(190, "protocol_diagnostics", "{}");

    let body = outcome_body(handle_request_body_with_context(
        &request,
        &transport,
        &authenticator,
    ));
    let (text, is_error) = text_of(&body);
    assert!(is_error);
    assert_eq!(text, "AUTHENTICATION_FAILED:MISSING_PEER_IDENTITY");
}
