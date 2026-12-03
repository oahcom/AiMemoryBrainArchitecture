use bmcp_server::{
    handle_request_body_with_transport_authenticator_and_memory_port,
    AuthenticatedTransportIdentity, MemoryReadPort, MemoryReadPortError, ReadVerifiedRequest,
    ReadVerifiedResponse, RequestOutcome, SearchCandidatesRequest, SearchCandidatesResponse,
    TransportAuthenticationError, TransportAuthenticator,
};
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
