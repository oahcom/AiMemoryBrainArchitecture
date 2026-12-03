//! Controlled placeholder implementations for memory-read tools.
//!
//! Until `BR-02` is implemented, these handlers must not connect to
//! `MemoryStore`, `MemoryStorage`, or any other real memory-reading path.
//! They enforce tenant scope using the tenant identity established by the
//! trusted caller authenticator, then fail closed with an explicit
//! not-implemented error.

use crate::caller_auth::AuthenticatedCaller;
use crate::protocol_diagnostics::ToolExecutionError;

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct MemorySearchCandidatesInput {
    pub tenant_id: String,
    pub query: String,
    pub limit: u32,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct MemorySearchCandidatesOutput {
    pub candidates: Vec<String>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct MemoryReadVerifiedInput {
    pub tenant_id: String,
    pub reference_id: String,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct MemoryReadVerifiedOutput {
    pub content: String,
}

/// Searches for memory candidates within the authenticated caller's tenant.
///
/// Tenant scope is checked before input validation. Even valid same-tenant
/// requests fail closed until the authoritative `BR-02` read path exists.
pub fn search_candidates(
    caller: &AuthenticatedCaller,
    input: MemorySearchCandidatesInput,
) -> Result<MemorySearchCandidatesOutput, ToolExecutionError> {
    if input.tenant_id != caller.tenant_id().as_str() {
        return Err(ToolExecutionError::TenantScopeViolation {
            reason_code: "CROSS_TENANT_DENIED",
        });
    }

    if input.limit == 0 || input.limit > 100 {
        return Err(ToolExecutionError::InvalidInput {
            message: "limit must be between 1 and 100".to_owned(),
        });
    }

    if input.query.trim().is_empty() {
        return Err(ToolExecutionError::InvalidInput {
            message: "query must not be empty".to_owned(),
        });
    }

    Err(ToolExecutionError::NotImplemented {
        reason_code: "MEMORY_READ_AUTHORITY_UNAVAILABLE",
    })
}

/// Reads verified memory content within the authenticated caller's tenant.
///
/// Tenant scope is checked before input validation. Even valid same-tenant
/// requests fail closed until the authoritative `BR-02` read path exists.
pub fn read_verified(
    caller: &AuthenticatedCaller,
    input: MemoryReadVerifiedInput,
) -> Result<MemoryReadVerifiedOutput, ToolExecutionError> {
    if input.tenant_id != caller.tenant_id().as_str() {
        return Err(ToolExecutionError::TenantScopeViolation {
            reason_code: "CROSS_TENANT_DENIED",
        });
    }

    if input.reference_id.trim().is_empty() {
        return Err(ToolExecutionError::InvalidInput {
            message: "reference_id must not be empty".to_owned(),
        });
    }

    Err(ToolExecutionError::NotImplemented {
        reason_code: "MEMORY_READ_AUTHORITY_UNAVAILABLE",
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::caller_auth::CallerAuthenticator;
    use crate::caller_auth::{
        StartupIdentity, TrustedStartupAuthenticator,
    };
    use crate::tool_catalog::{
        RequiredCapability, RequiredPrincipalClass, RequiredScope,
    };
    use crate::transport_context::{
        TransportContext, TrustedProcessIdentity,
    };

    fn authenticated_caller() -> AuthenticatedCaller {
        let identity = StartupIdentity {
            principal_id: "memory-test-process".to_owned(),
            tenant_id: "tenant-a".to_owned(),
            principal_class: RequiredPrincipalClass::AuthorizedMemoryReader,
            capabilities: vec![RequiredCapability::MemoryRead],
            scopes: vec![RequiredScope::MemoryRead],
        };
        let authenticator = TrustedStartupAuthenticator::new(identity);
        let transport = TransportContext::ControlledStdio {
            process_identity: TrustedProcessIdentity::new("memory-test-process"),
        };

        authenticator
            .authenticate(&transport)
            .expect("test startup identity should authenticate")
    }

    fn assert_reason(
        result: Result<(), ToolExecutionError>,
        expected_reason: &str,
    ) {
        let error = result.expect_err("operation should fail closed");
        assert_eq!(error.reason_code(), expected_reason);
    }

    #[test]
    fn same_tenant_search_fails_closed_without_memory_authority() {
        let caller = authenticated_caller();
        let result = search_candidates(
            &caller,
            MemorySearchCandidatesInput {
                tenant_id: "tenant-a".to_owned(),
                query: "some memory".to_owned(),
                limit: 10,
            },
        );

        assert_reason(
            result.map(|_| ()),
            "MEMORY_READ_AUTHORITY_UNAVAILABLE",
        );
    }

    #[test]
    fn same_tenant_read_fails_closed_without_memory_authority() {
        let caller = authenticated_caller();
        let result = read_verified(
            &caller,
            MemoryReadVerifiedInput {
                tenant_id: "tenant-a".to_owned(),
                reference_id: "reference-1".to_owned(),
            },
        );

        assert_reason(
            result.map(|_| ()),
            "MEMORY_READ_AUTHORITY_UNAVAILABLE",
        );
    }

    #[test]
    fn cross_tenant_search_is_denied() {
        let caller = authenticated_caller();
        let result = search_candidates(
            &caller,
            MemorySearchCandidatesInput {
                tenant_id: "tenant-b".to_owned(),
                query: "some memory".to_owned(),
                limit: 10,
            },
        );

        assert_reason(result.map(|_| ()), "CROSS_TENANT_DENIED");
    }

    #[test]
    fn cross_tenant_read_is_denied() {
        let caller = authenticated_caller();
        let result = read_verified(
            &caller,
            MemoryReadVerifiedInput {
                tenant_id: "tenant-b".to_owned(),
                reference_id: "reference-1".to_owned(),
            },
        );

        assert_reason(result.map(|_| ()), "CROSS_TENANT_DENIED");
    }

    #[test]
    fn empty_query_is_invalid_input() {
        let caller = authenticated_caller();
        let result = search_candidates(
            &caller,
            MemorySearchCandidatesInput {
                tenant_id: "tenant-a".to_owned(),
                query: "   ".to_owned(),
                limit: 10,
            },
        );

        assert_reason(result.map(|_| ()), "INVALID_INPUT");
    }

    #[test]
    fn empty_reference_is_invalid_input() {
        let caller = authenticated_caller();
        let result = read_verified(
            &caller,
            MemoryReadVerifiedInput {
                tenant_id: "tenant-a".to_owned(),
                reference_id: String::new(),
            },
        );

        assert_reason(result.map(|_| ()), "INVALID_INPUT");
    }

    #[test]
    fn invalid_limit_is_invalid_input() {
        let caller = authenticated_caller();

        for limit in [0, 101] {
            let result = search_candidates(
                &caller,
                MemorySearchCandidatesInput {
                    tenant_id: "tenant-a".to_owned(),
                    query: "some memory".to_owned(),
                    limit,
                },
            );

            assert_reason(result.map(|_| ()), "INVALID_INPUT");
        }
    }
}
