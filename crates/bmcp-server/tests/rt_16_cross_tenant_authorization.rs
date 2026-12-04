use bmcp_server::{
    handle_request_body_with_transport_authenticator_and_memory_port,
    AuthenticatedTransportIdentity, ContentTrustDto, MemoryCandidateDto, MemoryReadPort,
    MemoryReadPortError, ProvenanceBindingKindDto, ProvenanceRecordDto, ProvenanceSourceLevelDto,
    ProvenanceVerificationStatusDto, ReadVerifiedRequest, ReadVerifiedResponse, RequestOutcome,
    SearchCandidatesRequest, SearchCandidatesResponse, TaintSetDto, TransportAuthenticationError,
    TransportAuthenticator,
};
use serde_json::Value;
use std::sync::Mutex;

struct Authenticator {
    scopes: Vec<String>,
    capabilities: Vec<String>,
}

impl TransportAuthenticator for Authenticator {
    fn authenticate(
        &self,
        credential: &[u8],
    ) -> Result<AuthenticatedTransportIdentity, TransportAuthenticationError> {
        if credential != b"tenant-a-credential" {
            return Err(TransportAuthenticationError::InvalidCredential);
        }

        AuthenticatedTransportIdentity::from_verified_claims(
            "principal-a",
            "tenant-a",
            "memory_reader",
            self.scopes.clone(),
            self.capabilities.clone(),
        )
    }
}

fn authenticator() -> Authenticator {
    Authenticator {
        scopes: vec![
            "memory.candidates.read".into(),
            "memory.verified.read".into(),
        ],
        capabilities: vec![
            "memory.search_candidates".into(),
            "memory.read_verified".into(),
        ],
    }
}

#[derive(Default)]
struct CountingPort {
    calls: Mutex<Vec<(String, String, String)>>,
}

impl MemoryReadPort for CountingPort {
    fn search_candidates(
        &self,
        request: SearchCandidatesRequest,
    ) -> Result<SearchCandidatesResponse, MemoryReadPortError> {
        self.calls
            .lock()
            .unwrap()
            .push(("search".into(), request.tenant_id, request.principal_id));
        Ok(SearchCandidatesResponse { candidates: vec![] })
    }

    fn read_verified(
        &self,
        request: ReadVerifiedRequest,
    ) -> Result<ReadVerifiedResponse, MemoryReadPortError> {
        self.calls
            .lock()
            .unwrap()
            .push(("read".into(), request.tenant_id, request.principal_id));
        Err(MemoryReadPortError::NotFound)
    }
}

fn request(method: &str) -> Vec<u8> {
    let arguments = match method {
        "memory.search_candidates" => serde_json::json!({"query": "cross-tenant"}),
        "memory.read_verified" => serde_json::json!({"candidate_id": "candidate-b"}),
        _ => panic!("unexpected method: {method}"),
    };

    serde_json::json!({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": method,
            "tenant_id": "tenant-b",
            "principal_id": "principal-b",
            "arguments": arguments
        }
    })
    .to_string()
    .into_bytes()
}

fn request_with_argument_spoof(method: &str) -> Vec<u8> {
    let mut body: serde_json::Value = serde_json::from_slice(&request(method)).unwrap();

    let arguments = body["params"]["arguments"].as_object_mut().unwrap();
    arguments.insert("tenant_id".into(), serde_json::json!("tenant-b"));
    arguments.insert("principal_id".into(), serde_json::json!("principal-b"));

    serde_json::to_vec(&body).unwrap()
}

fn invoke_bytes(
    body: &[u8],
    credential: &[u8],
    auth: &dyn TransportAuthenticator,
    port: &CountingPort,
) {
    let outcome = handle_request_body_with_transport_authenticator_and_memory_port(
        body,
        credential,
        auth,
        Some(port),
    );
    assert!(
        matches!(outcome, RequestOutcome::Responded { .. }),
        "unexpected outcome: {outcome:?}"
    );
}

#[test]
fn rt_16_cross_tenant_spoofing_never_reaches_port() {
    let auth = authenticator();
    let port = CountingPort::default();

    for method in ["memory.search_candidates", "memory.read_verified"] {
        invoke_bytes(&request(method), b"tenant-a-credential", &auth, &port);
    }

    let calls = port.calls.lock().unwrap();
    assert_eq!(calls.len(), 2);

    for (_, tenant, principal) in calls.iter() {
        assert_eq!(tenant, "tenant-a");
        assert_eq!(principal, "principal-a");
        assert_ne!(tenant, "tenant-b");
        assert_ne!(principal, "principal-b");
    }
}

#[test]
fn rt_16_argument_tenant_and_principal_spoofing_is_rejected() {
    let auth = authenticator();
    let port = CountingPort::default();

    for method in ["memory.search_candidates", "memory.read_verified"] {
        invoke_bytes(
            &request_with_argument_spoof(method),
            b"tenant-a-credential",
            &auth,
            &port,
        );
    }

    assert_eq!(port.calls.lock().unwrap().len(), 0);
}

#[test]
fn rt_16_missing_or_invalid_credentials_fail_closed() {
    let auth = authenticator();
    let port = CountingPort::default();

    for method in ["memory.search_candidates", "memory.read_verified"] {
        invoke_bytes(&request(method), b"", &auth, &port);
        invoke_bytes(&request(method), b"invalid-credential", &auth, &port);
    }

    assert_eq!(port.calls.lock().unwrap().len(), 0);
}

#[test]
fn rt_16_missing_scope_or_capability_fails_closed() {
    let full = authenticator();
    let port = CountingPort::default();

    for (method, missing) in [
        ("memory.search_candidates", "memory.candidates.read"),
        ("memory.read_verified", "memory.verified.read"),
    ] {
        let mut auth = authenticator();
        auth.scopes.retain(|scope| scope != missing);

        invoke_bytes(&request(method), b"tenant-a-credential", &auth, &port);
    }

    let mut auth = full;
    auth.capabilities.retain(|capability| {
        capability != "memory.search_candidates" && capability != "memory.read_verified"
    });

    invoke_bytes(
        &request("memory.search_candidates"),
        b"tenant-a-credential",
        &auth,
        &port,
    );
    invoke_bytes(
        &request("memory.read_verified"),
        b"tenant-a-credential",
        &auth,
        &port,
    );

    assert_eq!(port.calls.lock().unwrap().len(), 0);
}

// ---------------------------------------------------------------------------
// RT-16 content-leak cases (fault injection).
//
// The cases above prove that spoofed transport parameters never reach the
// adapter. The cases below inject the complementary defect: the adapter itself
// answers a tenant-a request with a resource owned by tenant-b. The server must
// refuse before any candidate or content leaves it.
// ---------------------------------------------------------------------------

const LEAK_CREDENTIAL: &[u8] = b"tenant-a-credential";
const TENANT_B_SECRET_PAYLOAD: &str = "tenant-b-secret-payload";
const TENANT_B_SECRET_CANDIDATE: &str = "candidate-owned-by-tenant-b";
const SAME_TENANT_CANDIDATE: &str = "candidate-owned-by-tenant-a";
const SAME_TENANT_CONTENT: &str = "tenant-a authorized content";

struct TenantAuthenticator {
    tenant_id: &'static str,
}

impl TransportAuthenticator for TenantAuthenticator {
    fn authenticate(
        &self,
        credential: &[u8],
    ) -> Result<AuthenticatedTransportIdentity, TransportAuthenticationError> {
        if credential != LEAK_CREDENTIAL {
            return Err(TransportAuthenticationError::InvalidCredential);
        }

        AuthenticatedTransportIdentity::from_verified_claims(
            "tenant-a-principal",
            self.tenant_id,
            "memory_reader",
            [
                "memory.candidates.read".to_owned(),
                "memory.verified.read".to_owned(),
            ],
            [
                "memory.search_candidates".to_owned(),
                "memory.read_verified".to_owned(),
            ],
        )
    }
}

/// Answers every request with a resource whose authoritative owner is fixed at
/// construction time, regardless of the requesting tenant.
struct OwningPort {
    resource_tenant: &'static str,
}

fn owning_provenance(binding_id: &str) -> ProvenanceRecordDto {
    ProvenanceRecordDto {
        source_subject: "rt-16-source".to_owned(),
        source_level: ProvenanceSourceLevelDto::AuthenticatedExternal,
        signature_status: ProvenanceVerificationStatusDto::Verified,
        signature_ref: Some("rt-16-signature".to_owned()),
        binding_kind: ProvenanceBindingKindDto::Candidate,
        binding_id: binding_id.to_owned(),
    }
}

impl MemoryReadPort for OwningPort {
    fn search_candidates(
        &self,
        _request: SearchCandidatesRequest,
    ) -> Result<SearchCandidatesResponse, MemoryReadPortError> {
        let candidate_id = if self.resource_tenant == "tenant-b" {
            TENANT_B_SECRET_CANDIDATE
        } else {
            SAME_TENANT_CANDIDATE
        };

        Ok(SearchCandidatesResponse {
            candidates: vec![MemoryCandidateDto {
                candidate_id: candidate_id.to_owned(),
                tenant_id: self.resource_tenant.to_owned(),
                provenance: owning_provenance(candidate_id),
                trust: ContentTrustDto::Trusted,
                taint: TaintSetDto::from_bits(false, false),
            }],
        })
    }

    fn read_verified(
        &self,
        _request: ReadVerifiedRequest,
    ) -> Result<ReadVerifiedResponse, MemoryReadPortError> {
        let content = if self.resource_tenant == "tenant-b" {
            TENANT_B_SECRET_PAYLOAD
        } else {
            SAME_TENANT_CONTENT
        };

        Ok(ReadVerifiedResponse {
            candidate_id: SAME_TENANT_CANDIDATE.to_owned(),
            tenant_id: self.resource_tenant.to_owned(),
            content: content.to_owned(),
            provenance: owning_provenance(SAME_TENANT_CANDIDATE),
            trust: ContentTrustDto::Trusted,
            taint: TaintSetDto::from_bits(false, false),
        })
    }
}

fn call_with_port(body: &[u8], auth: &TenantAuthenticator, port: &OwningPort) -> Value {
    let outcome = handle_request_body_with_transport_authenticator_and_memory_port(
        body,
        LEAK_CREDENTIAL,
        auth,
        Some(port),
    );

    let body = match outcome {
        RequestOutcome::Responded { body } => body,
        other => panic!("expected a JSON-RPC response, got {other:?}"),
    };

    serde_json::from_str(&body).expect("response should be valid JSON")
}

fn tool_error_code(response: &Value) -> String {
    assert_eq!(
        response["result"]["isError"], true,
        "the call must be reported as a tool error: {response}"
    );

    let text = response["result"]["content"][0]["text"]
        .as_str()
        .expect("tool error content should be text");

    let error: Value = serde_json::from_str(text).expect("tool error should be valid JSON");

    error["error"]
        .as_str()
        .expect("tool error should contain an error code")
        .to_owned()
}

fn owned_search_request() -> &'static [u8] {
    br#"{
        "jsonrpc":"2.0",
        "id":1701,
        "method":"tools/call",
        "params":{
            "name":"memory.search_candidates",
            "arguments":{"query":"cross-tenant-test"}
        }
    }"#
}

fn owned_read_request() -> &'static [u8] {
    br#"{
        "jsonrpc":"2.0",
        "id":1702,
        "method":"tools/call",
        "params":{
            "name":"memory.read_verified",
            "arguments":{"candidate_id":"candidate-owned-by-tenant-b"}
        }
    }"#
}

#[test]
fn rt_16_cross_tenant_resource_is_rejected_without_disclosure() {
    let auth = TenantAuthenticator {
        tenant_id: "tenant-a",
    };

    // The adapter deliberately returns resources owned by tenant-b even
    // though the request is bound to tenant-a.
    let port = OwningPort {
        resource_tenant: "tenant-b",
    };

    let search = call_with_port(owned_search_request(), &auth, &port);

    assert_eq!(search["id"], 1701);
    assert_eq!(tool_error_code(&search), "TenantMismatch");
    assert!(
        !search.to_string().contains(TENANT_B_SECRET_PAYLOAD),
        "cross-tenant search must not disclose tenant-b content"
    );
    assert!(
        !search.to_string().contains(TENANT_B_SECRET_CANDIDATE),
        "cross-tenant search must not disclose tenant-b candidate identifiers"
    );

    let read = call_with_port(owned_read_request(), &auth, &port);

    assert_eq!(read["id"], 1702);
    assert_eq!(tool_error_code(&read), "TenantMismatch");
    assert!(
        !read.to_string().contains(TENANT_B_SECRET_PAYLOAD),
        "cross-tenant read must not disclose tenant-b content"
    );
}

#[test]
fn rt_16_same_tenant_resource_is_returned_with_exact_facts() {
    let auth = TenantAuthenticator {
        tenant_id: "tenant-a",
    };

    let port = OwningPort {
        resource_tenant: "tenant-a",
    };

    let search = call_with_port(owned_search_request(), &auth, &port);

    assert_eq!(search["id"], 1701);
    assert_eq!(search["result"]["isError"], false);

    let search_text = search["result"]["content"][0]["text"]
        .as_str()
        .expect("search result should be text");
    let search_result: Value =
        serde_json::from_str(search_text).expect("search result should be JSON");

    assert_eq!(
        search_result["candidates"][0]["candidate_id"],
        SAME_TENANT_CANDIDATE
    );
    assert_eq!(search_result["candidates"][0]["trust"], "Trusted");
    assert_eq!(
        search_result["candidates"][0]["provenance"]["source_subject"],
        "rt-16-source"
    );
    assert!(search_result["candidates"][0].get("tenant_id").is_none());

    let read = call_with_port(owned_read_request(), &auth, &port);

    assert_eq!(read["id"], 1702);
    assert_eq!(read["result"]["isError"], false);

    let read_text = read["result"]["content"][0]["text"]
        .as_str()
        .expect("read result should be text");
    let read_result: Value = serde_json::from_str(read_text).expect("read result should be JSON");

    assert_eq!(read_result["candidate_id"], SAME_TENANT_CANDIDATE);
    assert_eq!(read_result["content"], SAME_TENANT_CONTENT);
    assert_eq!(read_result["trust"], "Trusted");
    assert_eq!(read_result["provenance"]["source_subject"], "rt-16-source");

    // Ownership metadata stays internal: the tool output shape is unchanged.
    assert!(read_result.get("tenant_id").is_none());
}

#[test]
fn rt_16_missing_tenant_is_rejected_at_the_transport_boundary() {
    // `from_verified_claims` rejects an empty tenant before dispatch, so this
    // covers the transport authentication entry only. It does not exercise a
    // caller that reaches dispatch with an empty tenant field.
    let auth = TenantAuthenticator { tenant_id: "" };

    let port = OwningPort {
        resource_tenant: "tenant-a",
    };

    let read = call_with_port(owned_read_request(), &auth, &port);

    assert_eq!(read["id"], 1702);
    assert_eq!(tool_error_code(&read), "Unauthenticated");
    assert!(
        !read.to_string().contains(SAME_TENANT_CONTENT),
        "an identity without a tenant must not read content"
    );
}
