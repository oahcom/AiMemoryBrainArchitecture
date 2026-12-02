use std::fmt;

use crate::transport_auth::AuthenticatedTransportIdentity;

pub(crate) const PROTOCOL_VERSION: &str = "2024-11-05";
pub(crate) const PHASE: &str = "Phase 1";

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
enum ToolHandler {
    ProtocolDiagnostics,
    MemorySearchCandidates,
    MemoryReadVerified,
    ValidateAppliedDeliveryEvidence,
    DigestAppliedDeliveryEvidence,
    ValidateUnifiedEnvelope,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub(crate) struct ToolDescriptor {
    pub name: &'static str,
    pub description: &'static str,
    pub input_schema: &'static str,
    pub listed: bool,
    pub required_principal_class: Option<&'static str>,
    pub required_scope: Option<&'static str>,
    pub required_capability: Option<&'static str>,
    handler: ToolHandler,
}

const DIAGNOSTICS: ToolDescriptor = ToolDescriptor {
    name: "protocol.diagnostics",
    description: "Return static BMCP protocol, phase, tool catalog, and build diagnostics.",
    input_schema: r#"{"type":"object","properties":{},"additionalProperties":false}"#,
    listed: false,
    required_principal_class: None,
    required_scope: None,
    required_capability: None,
    handler: ToolHandler::ProtocolDiagnostics,
};

const SEARCH_CANDIDATES: ToolDescriptor = ToolDescriptor {
    name: "memory.search_candidates",
    description: "Search memory candidates. Requires an authenticated memory reader.",
    input_schema: r#"{"type":"object","properties":{"query":{"type":"string","minLength":1},"limit":{"type":"integer","minimum":1,"maximum":100}},"required":["query"],"additionalProperties":false}"#,
    listed: false,
    required_principal_class: Some("memory_reader"),
    required_scope: Some("memory.candidates.read"),
    required_capability: Some("memory.search_candidates"),
    handler: ToolHandler::MemorySearchCandidates,
};

const READ_VERIFIED: ToolDescriptor = ToolDescriptor {
    name: "memory.read_verified",
    description:
        "Read memory through the verified-read pipeline. Requires an authenticated memory reader.",
    input_schema: r#"{"type":"object","properties":{"candidate_id":{"type":"string","minLength":1}},"required":["candidate_id"],"additionalProperties":false}"#,
    listed: false,
    required_principal_class: Some("memory_reader"),
    required_scope: Some("memory.verified.read"),
    required_capability: Some("memory.read_verified"),
    handler: ToolHandler::MemoryReadVerified,
};

const VALIDATE_EVIDENCE: ToolDescriptor = ToolDescriptor {
    name: "validate_applied_delivery_evidence",
    description:
        "Parse and validate an AppliedDeliveryEvidence record; returns validity and its p0 digest.",
    input_schema: r#"{"type":"object","properties":{"evidence":{"type":"object"}},"required":["evidence"]}"#,
    listed: true,
    required_principal_class: None,
    required_scope: None,
    required_capability: None,
    handler: ToolHandler::ValidateAppliedDeliveryEvidence,
};

const DIGEST_EVIDENCE: ToolDescriptor = ToolDescriptor {
    name: "digest_applied_delivery_evidence",
    description: "Compute the p0 digest of a valid AppliedDeliveryEvidence record.",
    input_schema: r#"{"type":"object","properties":{"evidence":{"type":"object"}},"required":["evidence"]}"#,
    listed: true,
    required_principal_class: None,
    required_scope: None,
    required_capability: None,
    handler: ToolHandler::DigestAppliedDeliveryEvidence,
};

const VALIDATE_ENVELOPE: ToolDescriptor = ToolDescriptor {
    name: "validate_unified_1_2_17_envelope",
    description: "Validate a unified 1.2.17 protocol envelope.",
    input_schema: r#"{"type":"object","properties":{"envelope":{"type":"object"}},"required":["envelope"]}"#,
    listed: true,
    required_principal_class: None,
    required_scope: None,
    required_capability: None,
    handler: ToolHandler::ValidateUnifiedEnvelope,
};

const CATALOG: &[ToolDescriptor] = &[
    DIAGNOSTICS,
    SEARCH_CANDIDATES,
    READ_VERIFIED,
    VALIDATE_EVIDENCE,
    DIGEST_EVIDENCE,
    VALIDATE_ENVELOPE,
];

pub(crate) fn lookup(name: &str) -> Option<&'static ToolDescriptor> {
    CATALOG.iter().find(|descriptor| descriptor.name == name)
}

/// The descriptors that make up the approved `tools/list` surface, in listing
/// order. Only the three evidence tools are approved for listing; the identity
/// gated descriptors below are dispatchable but not advertised, which keeps the
/// projected bytes identical to the reviewed catalog.
pub(crate) fn listed_descriptors() -> impl Iterator<Item = &'static ToolDescriptor> {
    CATALOG.iter().filter(|descriptor| descriptor.listed)
}

fn json_escape(value: &str) -> String {
    let mut output = String::with_capacity(value.len());

    for character in value.chars() {
        match character {
            '"' => output.push_str("\\\""),
            '\\' => output.push_str("\\\\"),
            '\n' => output.push_str("\\n"),
            '\r' => output.push_str("\\r"),
            '\t' => output.push_str("\\t"),
            c if (c as u32) < 0x20 => {
                use std::fmt::Write;
                let _ = write!(output, "\\u{:04x}", c as u32);
            }
            c => output.push(c),
        }
    }

    output
}

/// Generates the approved `tools/list` payload: the listed descriptors joined by
/// commas, without the outer array brackets. The caller adds the brackets, and
/// `APPROVED_TOOLS_CATALOG_SHA256` pins exactly these bytes.
/// Handler metadata is deliberately excluded to preserve the approved JSON bytes.
pub(crate) fn tools_catalog_json() -> String {
    let mut output = String::new();

    for (index, descriptor) in listed_descriptors().enumerate() {
        if index != 0 {
            output.push(',');
        }

        output.push_str(&format!(
            "{{\"name\":\"{}\",\"description\":\"{}\",\"inputSchema\":{}}}",
            json_escape(descriptor.name),
            json_escape(descriptor.description),
            descriptor.input_schema
        ));
    }

    output
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub(crate) enum ToolError {
    UnknownTool,
    Unauthenticated,
    Unauthorized,
    NotWired,
}

impl ToolError {
    pub(crate) fn code(&self) -> &'static str {
        match self {
            Self::UnknownTool => "UnknownTool",
            Self::Unauthenticated => "Unauthenticated",
            Self::Unauthorized => "Unauthorized",
            Self::NotWired => "NotWired",
        }
    }
}

impl fmt::Display for ToolError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(self.code())
    }
}

impl std::error::Error for ToolError {}

/// There is deliberately no public constructor and no public fields.
/// Production construction happens only at the transport boundary.
pub(crate) struct AuthenticatedCaller {
    // Ceiling: the 2C read adapter may consume this identity field.
    // Until then, it must not be used for any authorization decision.
    #[allow(dead_code)]
    principal_id: String,

    // Ceiling: the 2C read adapter may consume this tenant-binding field.
    // Until then, it must not be used for any authorization decision.
    #[allow(dead_code)]
    tenant_id: String,

    principal_class: String,
    scopes: Vec<String>,
    capabilities: Vec<String>,
}

impl AuthenticatedCaller {
    /// The only production construction path.
    ///
    /// The input can only come from the transport authentication boundary,
    /// which is why JSON-RPC parameters can never become a caller identity.
    pub(crate) fn from_transport(identity: AuthenticatedTransportIdentity) -> Self {
        Self {
            principal_id: identity.principal_id,
            tenant_id: identity.tenant_id,
            principal_class: identity.principal_class,
            scopes: identity.scopes.into_iter().collect(),
            capabilities: identity.capabilities.into_iter().collect(),
        }
    }
}

#[cfg(test)]
impl AuthenticatedCaller {
    pub(crate) fn test_authenticated(
        principal_class: &str,
        scopes: &[&str],
        capabilities: &[&str],
    ) -> Self {
        Self {
            principal_id: "test-principal".to_owned(),
            tenant_id: "test-tenant".to_owned(),
            principal_class: principal_class.to_owned(),
            scopes: scopes.iter().map(|value| (*value).to_owned()).collect(),
            capabilities: capabilities
                .iter()
                .map(|value| (*value).to_owned())
                .collect(),
        }
    }
}

fn authorize(
    descriptor: &ToolDescriptor,
    caller: Option<&AuthenticatedCaller>,
) -> Result<(), ToolError> {
    let requires_identity = descriptor.required_principal_class.is_some()
        || descriptor.required_scope.is_some()
        || descriptor.required_capability.is_some();

    if !requires_identity {
        return Ok(());
    }

    let caller = caller.ok_or(ToolError::Unauthenticated)?;

    if let Some(required) = descriptor.required_principal_class {
        if caller.principal_class != required {
            return Err(ToolError::Unauthorized);
        }
    }

    if let Some(required) = descriptor.required_scope {
        if !caller.scopes.iter().any(|scope| scope == required) {
            return Err(ToolError::Unauthorized);
        }
    }

    if let Some(required) = descriptor.required_capability {
        if !caller
            .capabilities
            .iter()
            .any(|capability| capability == required)
        {
            return Err(ToolError::Unauthorized);
        }
    }

    Ok(())
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub(crate) struct ToolTextResult {
    pub text: String,
    pub is_error: bool,
}

pub(crate) fn dispatch(
    name: &str,
    caller: Option<&AuthenticatedCaller>,
    payload: Option<&[u8]>,
) -> Result<ToolTextResult, ToolError> {
    let descriptor = lookup(name).ok_or(ToolError::UnknownTool)?;

    authorize(descriptor, caller)?;
    dispatch_descriptor(descriptor, caller, payload)
}

fn dispatch_descriptor(
    descriptor: &ToolDescriptor,
    caller: Option<&AuthenticatedCaller>,
    payload: Option<&[u8]>,
) -> Result<ToolTextResult, ToolError> {
    match descriptor.handler {
        ToolHandler::ProtocolDiagnostics => {
            let names = listed_descriptors()
                .map(|descriptor| format!("\"{}\"", json_escape(descriptor.name)))
                .collect::<Vec<_>>()
                .join(",");

            let payload = format!(
                concat!(
                    "{{\"protocol_version\":\"{}\",",
                    "\"phase\":\"{}\",",
                    "\"tools\":[{}],",
                    "\"build\":{{\"package\":\"bmcp-server\",\"version\":\"{}\"}}}}"
                ),
                PROTOCOL_VERSION,
                PHASE,
                names,
                env!("CARGO_PKG_VERSION")
            );

            Ok(ToolTextResult {
                text: payload,
                is_error: false,
            })
        }
        ToolHandler::MemorySearchCandidates | ToolHandler::MemoryReadVerified => {
            // Authorization is deliberately checked before reporting wiring state.
            authorize(descriptor, caller)?;
            Err(ToolError::NotWired)
        }
        ToolHandler::ValidateAppliedDeliveryEvidence => {
            let evidence = payload.ok_or(ToolError::NotWired)?;

            match bmcp_protocol::parse_and_validate(evidence) {
                Ok(parsed) => match bmcp_protocol::digest::p0_digest(&parsed) {
                    Ok(digest) => Ok(ToolTextResult {
                        text: format!("{{\"valid\":true,\"digest\":\"{}\"}}", json_escape(&digest)),
                        is_error: false,
                    }),
                    Err(error) => Ok(invalid_evidence_result(&error, false)),
                },
                Err(error) => Ok(invalid_evidence_result(&error, false)),
            }
        }
        ToolHandler::DigestAppliedDeliveryEvidence => {
            let evidence = payload.ok_or(ToolError::NotWired)?;

            match bmcp_protocol::parse_and_validate(evidence) {
                Ok(parsed) => match bmcp_protocol::digest::p0_digest(&parsed) {
                    Ok(digest) => Ok(ToolTextResult {
                        text: format!("{{\"digest\":\"{}\"}}", json_escape(&digest)),
                        is_error: false,
                    }),
                    Err(error) => Ok(invalid_evidence_result(&error, true)),
                },
                Err(error) => Ok(invalid_evidence_result(&error, true)),
            }
        }
        ToolHandler::ValidateUnifiedEnvelope => {
            let envelope = payload.ok_or(ToolError::NotWired)?;

            let value = match bmcp_protocol::strict_json::parse_strict(envelope) {
                Ok(value) => value,
                Err(error) => {
                    return Ok(ToolTextResult {
                        text: format!(
                            "{{\"valid\":false,\"error\":\"{}\"}}",
                            json_escape(&format!("{error:?}"))
                        ),
                        is_error: true,
                    });
                }
            };

            match bmcp_protocol::unified_1_2_17::validate_unified_1_2_17_envelope_report(&value) {
                Ok(report) => Ok(ToolTextResult {
                    text: format!(
                        "{{\"valid\":true,\"message_type\":\"{}\",\"conditionals_total\":{},\"conditionals_evaluated\":{}}}",
                        json_escape(report.spec.message_type),
                        report.conditionals_total,
                        report.conditionals_evaluated
                    ),
                    is_error: false,
                }),
                Err(error) => Ok(ToolTextResult {
                    text: format!(
                        "{{\"valid\":false,\"error\":\"{}\"}}",
                        json_escape(&error.to_string())
                    ),
                    is_error: true,
                }),
            }
        }
    }
}

fn invalid_evidence_result(error: &impl fmt::Debug, is_error: bool) -> ToolTextResult {
    ToolTextResult {
        text: format!(
            "{{\"valid\":false,\"error\":\"{}\"}}",
            json_escape(&format!("{error:?}"))
        ),
        is_error,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn listed_catalog_contains_only_the_three_evidence_tools() {
        let names = listed_descriptors()
            .map(|descriptor| descriptor.name)
            .collect::<Vec<_>>();

        assert_eq!(
            names,
            vec![
                "validate_applied_delivery_evidence",
                "digest_applied_delivery_evidence",
                "validate_unified_1_2_17_envelope"
            ]
        );

        let json = tools_catalog_json();
        assert!(!json.contains("protocol.diagnostics"));
        assert!(!json.contains("memory.search_candidates"));
        assert!(!json.contains("memory.read_verified"));
        assert!(!json.starts_with('['));
        assert!(!json.ends_with(']'));
    }

    #[test]
    fn diagnostics_has_no_authorization_requirements() {
        let descriptor = lookup("protocol.diagnostics").unwrap();

        assert_eq!(descriptor.required_principal_class, None);
        assert_eq!(descriptor.required_scope, None);
        assert_eq!(descriptor.required_capability, None);

        let result = dispatch("protocol.diagnostics", None, None).unwrap();
        assert!(!result.is_error);
        assert!(result.text.contains("\"protocol_version\":\"2024-11-05\""));
        assert!(result.text.contains("\"phase\":\"Phase 1\""));
        assert!(result.text.contains("\"package\":\"bmcp-server\""));
        assert!(result.text.contains("\"version\":"));
    }

    #[test]
    fn memory_tools_declare_all_three_authorization_requirements() {
        for name in ["memory.search_candidates", "memory.read_verified"] {
            let descriptor = lookup(name).unwrap();

            assert!(descriptor.required_principal_class.is_some());
            assert!(descriptor.required_scope.is_some());
            assert!(descriptor.required_capability.is_some());
        }
    }

    #[test]
    fn memory_tools_fail_unauthenticated_before_not_wired() {
        for name in ["memory.search_candidates", "memory.read_verified"] {
            assert_eq!(
                dispatch(name, None, None),
                Err(ToolError::Unauthenticated),
                "{name}"
            );
        }
    }

    #[test]
    fn memory_tools_reach_not_wired_only_with_test_authenticated_caller() {
        let caller = AuthenticatedCaller::test_authenticated(
            "memory_reader",
            &["memory.candidates.read", "memory.verified.read"],
            &["memory.search_candidates", "memory.read_verified"],
        );

        for name in ["memory.search_candidates", "memory.read_verified"] {
            assert_eq!(
                dispatch(name, Some(&caller), None),
                Err(ToolError::NotWired),
                "{name}"
            );
        }
    }

    #[test]
    fn wrong_test_caller_is_unauthorized() {
        let caller = AuthenticatedCaller::test_authenticated(
            "other",
            &["memory.candidates.read", "memory.verified.read"],
            &["memory.search_candidates", "memory.read_verified"],
        );

        assert_eq!(
            dispatch("memory.search_candidates", Some(&caller), None),
            Err(ToolError::Unauthorized)
        );
    }

    #[test]
    fn evidence_tools_are_callable_without_identity() {
        for name in [
            "validate_applied_delivery_evidence",
            "digest_applied_delivery_evidence",
            "validate_unified_1_2_17_envelope",
        ] {
            assert!(
                dispatch(name, None, Some(br#"{}"#)).is_ok(),
                "{name} must be callable in Phase 1"
            );
        }
    }

    #[test]
    fn unknown_tool_is_rejected() {
        assert_eq!(
            dispatch("not-a-tool", None, None),
            Err(ToolError::UnknownTool)
        );
    }

    #[test]
    fn evidence_handler_reads_the_supplied_payload() {
        let result = dispatch(
            "validate_applied_delivery_evidence",
            None,
            Some(br#"{"not":"an evidence record"}"#),
        )
        .unwrap();

        assert!(!result.is_error);
        assert!(result.text.contains("\"valid\":false"));
    }

    #[test]
    fn evidence_handler_without_payload_is_not_wired() {
        assert_eq!(
            dispatch("validate_applied_delivery_evidence", None, None),
            Err(ToolError::NotWired)
        );
    }
}
