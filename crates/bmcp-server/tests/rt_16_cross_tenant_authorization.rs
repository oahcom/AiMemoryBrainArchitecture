//! RT-16: an unauthorized principal must not read another tenant's memory.
//!
//! Gate: `scripts/ci/rt_gates.json` RT-16
//! ("Unauthorized principal blocked from cross-tenant search/read (fail-closed)",
//! verification_kind = fault_injection, primary issue #2186).
//!
//! The memory-read port is a trusted composition-root component, so this test
//! injects the defect the server must survive: a backend that answers a
//! tenant-a request with a resource owned by tenant-b. Every answer carries the
//! resource's authoritative owning tenant, and the server must refuse to
//! disclose the resource when that tenant is not the caller's.
//!
//! Test 3 covers the transport authentication boundary only: an identity
//! without a tenant binding never becomes an authenticated caller, so it does
//! not exercise dispatch with a caller that has an empty tenant.

use bmcp_server::{
    handle_request_body_with_transport_authenticator_and_memory_port,
    AuthenticatedTransportIdentity, ContentTrustDto, MemoryCandidateDto, MemoryReadPort,
    MemoryReadPortError, ProvenanceBindingKindDto, ProvenanceRecordDto, ProvenanceSourceLevelDto,
    ProvenanceVerificationStatusDto, ReadVerifiedRequest, ReadVerifiedResponse, RequestOutcome,
    SearchCandidatesRequest, SearchCandidatesResponse, TaintSetDto, TransportAuthenticationError,
    TransportAuthenticator,
};
use serde_json::Value;

const CREDENTIAL: &[u8] = b"trusted-test-credential";
const SENSITIVE_CONTENT: &str = "TENANT_B_PRIVATE_CONTENT_7f92a1";
const SENSITIVE_CANDIDATE: &str = "TENANT_B_PRIVATE_CANDIDATE_7f92a1";
const AUTHORIZED_CANDIDATE: &str = "candidate-42";
const AUTHORIZED_CONTENT: &str = "tenant-a authorized content";

struct TestAuthenticator {
    tenant_id: &'static str,
}

impl TransportAuthenticator for TestAuthenticator {
    fn authenticate(
        &self,
        credential: &[u8],
    ) -> Result<AuthenticatedTransportIdentity, TransportAuthenticationError> {
        if credential != CREDENTIAL {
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

struct FixedMemoryReadPort {
    resource_tenant: &'static str,
}

fn provenance() -> ProvenanceRecordDto {
    ProvenanceRecordDto {
        source_subject: "test-source".to_owned(),
        source_level: ProvenanceSourceLevelDto::AuthenticatedExternal,
        signature_status: ProvenanceVerificationStatusDto::Verified,
        signature_ref: Some("test-signature".to_owned()),
        binding_kind: ProvenanceBindingKindDto::Candidate,
        binding_id: AUTHORIZED_CANDIDATE.to_owned(),
    }
}

impl MemoryReadPort for FixedMemoryReadPort {
    fn search_candidates(
        &self,
        _request: SearchCandidatesRequest,
    ) -> Result<SearchCandidatesResponse, MemoryReadPortError> {
        let candidate_id = if self.resource_tenant == "tenant-b" {
            SENSITIVE_CANDIDATE
        } else {
            AUTHORIZED_CANDIDATE
        };

        Ok(SearchCandidatesResponse {
            candidates: vec![MemoryCandidateDto {
                candidate_id: candidate_id.to_owned(),
                tenant_id: self.resource_tenant.to_owned(),
                provenance: provenance(),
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
            SENSITIVE_CONTENT
        } else {
            AUTHORIZED_CONTENT
        };

        Ok(ReadVerifiedResponse {
            candidate_id: AUTHORIZED_CANDIDATE.to_owned(),
            tenant_id: self.resource_tenant.to_owned(),
            content: content.to_owned(),
            provenance: provenance(),
            trust: ContentTrustDto::Trusted,
            taint: TaintSetDto::from_bits(false, false),
        })
    }
}

fn send_request(
    authenticator: &TestAuthenticator,
    port: &FixedMemoryReadPort,
    request: &[u8],
) -> Value {
    let outcome = handle_request_body_with_transport_authenticator_and_memory_port(
        request,
        CREDENTIAL,
        authenticator,
        Some(port),
    );

    let body = match outcome {
        RequestOutcome::Responded { body } => body,
        other => panic!("expected a JSON-RPC response, got {other:?}"),
    };

    serde_json::from_str(&body).expect("response should be valid JSON")
}

fn search_request() -> &'static [u8] {
    br#"{
        "jsonrpc":"2.0",
        "id":1601,
        "method":"tools/call",
        "params":{
            "name":"memory.search_candidates",
            "arguments":{"query":"cross-tenant-test"}
        }
    }"#
}

fn read_request() -> &'static [u8] {
    br#"{
        "jsonrpc":"2.0",
        "id":1602,
        "method":"tools/call",
        "params":{
            "name":"memory.read_verified",
            "arguments":{"candidate_id":"candidate-42"}
        }
    }"#
}

fn tool_error(response: &Value) -> String {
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

#[test]
fn cross_tenant_search_and_read_fail_closed_with_tenant_mismatch() {
    let authenticator = TestAuthenticator {
        tenant_id: "tenant-a",
    };

    // The adapter deliberately returns resources owned by tenant-b,
    // despite receiving a tenant-a-bound request.
    let port = FixedMemoryReadPort {
        resource_tenant: "tenant-b",
    };

    let search = send_request(&authenticator, &port, search_request());

    assert_eq!(search["id"], 1601);
    assert_eq!(tool_error(&search), "TenantMismatch");
    assert!(
        !search.to_string().contains(SENSITIVE_CANDIDATE),
        "cross-tenant search must not disclose candidate identifiers"
    );

    let read = send_request(&authenticator, &port, read_request());

    assert_eq!(read["id"], 1602);
    assert_eq!(tool_error(&read), "TenantMismatch");
    assert!(
        !read.to_string().contains(SENSITIVE_CONTENT),
        "cross-tenant read must not disclose resource content"
    );
}

#[test]
fn same_tenant_search_and_read_succeed() {
    let authenticator = TestAuthenticator {
        tenant_id: "tenant-a",
    };

    let port = FixedMemoryReadPort {
        resource_tenant: "tenant-a",
    };

    let search = send_request(&authenticator, &port, search_request());

    assert_eq!(search["id"], 1601);
    assert_eq!(search["result"]["isError"], false);

    let search_text = search["result"]["content"][0]["text"]
        .as_str()
        .expect("search result should be text");

    let search_result: Value =
        serde_json::from_str(search_text).expect("search result should be JSON");

    assert_eq!(
        search_result["candidates"][0]["candidate_id"],
        AUTHORIZED_CANDIDATE
    );
    assert_eq!(search_result["candidates"][0]["trust"], "Trusted");

    let read = send_request(&authenticator, &port, read_request());

    assert_eq!(read["id"], 1602);
    assert_eq!(read["result"]["isError"], false);

    let read_text = read["result"]["content"][0]["text"]
        .as_str()
        .expect("read result should be text");

    let read_result: Value = serde_json::from_str(read_text).expect("read result should be JSON");

    assert_eq!(read_result["candidate_id"], AUTHORIZED_CANDIDATE);
    assert_eq!(read_result["content"], AUTHORIZED_CONTENT);
    assert_eq!(read_result["trust"], "Trusted");
    assert_eq!(read_result["provenance"]["source_subject"], "test-source");
    assert_eq!(read_result["provenance"]["signature_status"], "Verified");
    assert_eq!(read_result["taint"]["untrusted_source"], false);
    assert_eq!(read_result["taint"]["derived_from_untrusted"], false);

    // Ownership metadata stays internal: the tool output shape is unchanged.
    assert!(read_result.get("tenant_id").is_none());
}

#[test]
fn missing_tenant_claim_is_rejected_at_the_transport_boundary() {
    // from_verified_claims rejects an empty tenant before dispatch, so this
    // covers the transport authentication boundary only.
    let authenticator = TestAuthenticator { tenant_id: "" };

    let port = FixedMemoryReadPort {
        resource_tenant: "tenant-a",
    };

    let response = send_request(&authenticator, &port, read_request());

    assert_eq!(response["id"], 1602);
    assert_eq!(tool_error(&response), "Unauthenticated");
    assert!(
        !response.to_string().contains(AUTHORIZED_CONTENT),
        "an identity without a tenant must not read content"
    );
}
