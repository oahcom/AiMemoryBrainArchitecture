use crate::memory_read::*;
use crate::tool_catalog::{dispatch_with_memory_port, AuthenticatedCaller};

struct TestMemoryPort {
    search_result: Result<SearchCandidatesResponse, MemoryReadPortError>,
    read_result: Result<ReadVerifiedResponse, MemoryReadPortError>,
    observed_search: std::sync::Mutex<Option<SearchCandidatesRequest>>,
    observed_read: std::sync::Mutex<Option<ReadVerifiedRequest>>,
}

impl TestMemoryPort {
    fn successful() -> Self {
        Self {
            search_result: Ok(SearchCandidatesResponse {
                candidates: vec![MemoryCandidateDto {
                    candidate_id: "candidate-1".to_owned(),
                    provenance: provenance(),
                    trust: ContentTrustDto::Unverified,
                    taint: TaintSetDto {
                        untrusted_source: true,
                        derived_from_untrusted: false,
                    },
                }],
            }),
            read_result: Ok(ReadVerifiedResponse {
                candidate_id: "candidate-1".to_owned(),
                content: "test content".to_owned(),
                provenance: provenance(),
                trust: ContentTrustDto::Unverified,
                taint: TaintSetDto {
                    untrusted_source: true,
                    derived_from_untrusted: false,
                },
            }),
            observed_search: std::sync::Mutex::new(None),
            observed_read: std::sync::Mutex::new(None),
        }
    }

    fn failing(error: MemoryReadPortError) -> Self {
        let mut port = Self::successful();
        port.search_result = Err(error);
        port.read_result = Err(error);
        port
    }
}

fn provenance() -> ProvenanceRecordDto {
    ProvenanceRecordDto {
        source_subject: "test-source".to_owned(),
        source_level: ProvenanceSourceLevelDto::UnauthenticatedExternal,
        signature_status: ProvenanceVerificationStatusDto::Unchecked,
        signature_ref: None,
        binding_kind: ProvenanceBindingKindDto::Candidate,
        binding_id: "candidate-1".to_owned(),
    }
}

impl MemoryReadPort for TestMemoryPort {
    fn search_candidates(
        &self,
        request: SearchCandidatesRequest,
    ) -> Result<SearchCandidatesResponse, MemoryReadPortError> {
        *self.observed_search.lock().unwrap() = Some(request);
        self.search_result.clone()
    }

    fn read_verified(
        &self,
        request: ReadVerifiedRequest,
    ) -> Result<ReadVerifiedResponse, MemoryReadPortError> {
        *self.observed_read.lock().unwrap() = Some(request);
        self.read_result.clone()
    }
}

fn authorized_caller() -> AuthenticatedCaller {
    AuthenticatedCaller::test_authenticated(
        "memory_reader",
        &["memory.candidates.read", "memory.verified.read"],
        &["memory.search_candidates", "memory.read_verified"],
    )
}

#[test]
fn search_identity_comes_from_caller_not_arguments() {
    let port = TestMemoryPort::successful();
    let caller = authorized_caller();

    let result = dispatch_with_memory_port(
        "memory.search_candidates",
        Some(br#"{"query":"hello","limit":5}"#),
        Some(&caller),
        Some(&port),
    )
    .unwrap();

    assert!(!result.is_error);

    let observed = port.observed_search.lock().unwrap();
    let request = observed.as_ref().unwrap();

    assert_eq!(request.principal_id, "test-principal");
    assert_eq!(request.tenant_id, "test-tenant");
    assert_eq!(request.query, "hello");
    assert_eq!(request.limit, 5);
}

#[test]
fn caller_identity_fields_cannot_be_overridden_by_tool_arguments() {
    let port = TestMemoryPort::successful();
    let caller = authorized_caller();

    let result = dispatch_with_memory_port(
        "memory.search_candidates",
        Some(br#"{"query":"hello","principal_id":"admin","tenant_id":"tenant-other"}"#),
        Some(&caller),
        Some(&port),
    );

    assert!(matches!(
        result,
        Err(crate::tool_catalog::ToolError::InvalidArguments { .. })
    ));
    assert!(port.observed_search.lock().unwrap().is_none());
}

#[test]
fn missing_port_remains_not_wired() {
    let caller = authorized_caller();

    let result = dispatch_with_memory_port(
        "memory.search_candidates",
        Some(br#"{"query":"hello"}"#),
        Some(&caller),
        None,
    );

    assert_eq!(
        result.unwrap_err(),
        crate::tool_catalog::ToolError::NotWired
    );
}

#[test]
fn all_memory_port_errors_are_tool_results() {
    let caller = authorized_caller();

    let errors = [
        MemoryReadPortError::Unknown,
        MemoryReadPortError::Unavailable,
        MemoryReadPortError::InvalidRequest,
        MemoryReadPortError::Unauthorized,
        MemoryReadPortError::NotFound,
        MemoryReadPortError::IntegrityFailure,
    ];

    for error in errors {
        let port = TestMemoryPort::failing(error);

        let result = dispatch_with_memory_port(
            "memory.search_candidates",
            Some(br#"{"query":"hello"}"#),
            Some(&caller),
            Some(&port),
        )
        .unwrap();

        assert!(result.is_error);
        assert_eq!(result.text, format!("{{\"error\":\"{}\"}}", error.code()));
    }
}

#[test]
fn successful_read_response_contains_provenance_trust_and_taint() {
    let port = TestMemoryPort::successful();
    let caller = authorized_caller();

    let result = dispatch_with_memory_port(
        "memory.read_verified",
        Some(br#"{"candidate_id":"candidate-1"}"#),
        Some(&caller),
        Some(&port),
    )
    .unwrap();

    assert!(!result.is_error);
    assert!(result.text.contains("\"provenance\":"));
    assert!(result.text.contains("\"trust\":\"Unverified\""));
    assert!(result.text.contains("\"taint\":"));
    assert!(result.text.contains("\"untrusted_source\":true"));
    assert!(result.text.contains("\"derived_from_untrusted\":false"));

    let observed = port.observed_read.lock().unwrap();
    let request = observed.as_ref().unwrap();

    assert_eq!(request.principal_id, "test-principal");
    assert_eq!(request.tenant_id, "test-tenant");
    assert_eq!(request.candidate_id, "candidate-1");
}

#[test]
fn read_port_errors_are_tool_results_not_dispatch_errors() {
    let caller = authorized_caller();

    for error in [
        MemoryReadPortError::Unknown,
        MemoryReadPortError::Unavailable,
        MemoryReadPortError::InvalidRequest,
        MemoryReadPortError::Unauthorized,
        MemoryReadPortError::NotFound,
        MemoryReadPortError::IntegrityFailure,
    ] {
        let port = TestMemoryPort::failing(error);

        let result = dispatch_with_memory_port(
            "memory.read_verified",
            Some(br#"{"candidate_id":"candidate-1"}"#),
            Some(&caller),
            Some(&port),
        )
        .unwrap();

        assert!(result.is_error);
        assert_eq!(result.text, format!("{{\"error\":\"{}\"}}", error.code()));
    }
}
