use crate::{
    handle_request_body, handle_request_body_with_transport_authenticator,
    AuthenticatedTransportIdentity, RequestOutcome, TransportAuthenticationError,
    TransportAuthenticator,
};
use serde_json::Value;

struct TestAuthenticator;

impl TransportAuthenticator for TestAuthenticator {
    fn authenticate(
        &self,
        credential: &[u8],
    ) -> Result<AuthenticatedTransportIdentity, TransportAuthenticationError> {
        if credential != b"trusted-test-credential" {
            return Err(TransportAuthenticationError::InvalidCredential);
        }

        AuthenticatedTransportIdentity::from_verified_claims(
            "transport-principal",
            "transport-tenant",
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

fn response(body: &str) -> Value {
    let RequestOutcome::Responded { body } = handle_request_body(body.as_bytes()) else {
        panic!("expected JSON-RPC response");
    };

    serde_json::from_str(&body).unwrap()
}

fn authenticated_response(body: &str, credential: &[u8]) -> Value {
    let RequestOutcome::Responded { body } = handle_request_body_with_transport_authenticator(
        body.as_bytes(),
        credential,
        &TestAuthenticator,
    ) else {
        panic!("expected JSON-RPC response");
    };

    serde_json::from_str(&body).unwrap()
}

#[test]
fn anonymous_compatibility_ingress_remains_unauthenticated() {
    let response = response(
        r#"{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"memory.search_candidates","arguments":{"query":"test"}}}"#,
    );

    assert_eq!(response["result"]["isError"], true);

    let text = response["result"]["content"][0]["text"].as_str().unwrap();

    let inner: Value = serde_json::from_str(text).unwrap();
    assert_eq!(inner["error"], "Unauthenticated");
}

#[test]
fn invalid_transport_credential_fails_closed() {
    let response = authenticated_response(
        r#"{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"memory.search_candidates","arguments":{"query":"test"}}}"#,
        b"invalid",
    );

    assert_eq!(response["result"]["isError"], true);

    let text = response["result"]["content"][0]["text"].as_str().unwrap();

    let inner: Value = serde_json::from_str(text).unwrap();
    assert_eq!(inner["error"], "Unauthenticated");
}

#[test]
fn verified_transport_identity_reaches_authorization_but_not_wired_handler() {
    let response = authenticated_response(
        r#"{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"memory.search_candidates","arguments":{"query":"test"}}}"#,
        b"trusted-test-credential",
    );

    assert_eq!(response["result"]["isError"], true);

    let text = response["result"]["content"][0]["text"].as_str().unwrap();

    let inner: Value = serde_json::from_str(text).unwrap();
    assert_eq!(inner["error"], "NotWired");
}
