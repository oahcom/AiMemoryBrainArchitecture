use std::fmt;

pub(crate) const PROTOCOL_VERSION: &str = "2024-11-05";
pub(crate) const PHASE: &str = "Phase 1";

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub(crate) enum ToolPhase {
    Phase1,
    Phase2,
}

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
    pub phase: ToolPhase,
    pub required_principal_class: Option<&'static str>,
    pub required_scope: Option<&'static str>,
    pub required_capability: Option<&'static str>,
    handler: ToolHandler,
}

const DIAGNOSTICS: ToolDescriptor = ToolDescriptor {
    name: "protocol.diagnostics",
    description: "Return static BMCP protocol, phase, tool catalog, and build diagnostics.",
    input_schema: r#"{"type":"object","properties":{},"additionalProperties":false}"#,
    phase: ToolPhase::Phase1,
    required_principal_class: None,
    required_scope: None,
    required_capability: None,
    handler: ToolHandler::ProtocolDiagnostics,
};

const SEARCH_CANDIDATES: ToolDescriptor = ToolDescriptor {
    name: "memory.search_candidates",
    description: "Search memory candidates. Requires an authenticated memory reader.",
    input_schema: r#"{"type":"object","properties":{"query":{"type":"string","minLength":1},"limit":{"type":"integer","minimum":1,"maximum":100}},"required":["query"],"additionalProperties":false}"#,
    phase: ToolPhase::Phase1,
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
    phase: ToolPhase::Phase1,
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
    phase: ToolPhase::Phase2,
    required_principal_class: None,
    required_scope: None,
    required_capability: None,
    handler: ToolHandler::ValidateAppliedDeliveryEvidence,
};

const DIGEST_EVIDENCE: ToolDescriptor = ToolDescriptor {
    name: "digest_applied_delivery_evidence",
    description: "Compute the p0 digest of a valid AppliedDeliveryEvidence record.",
    input_schema: r#"{"type":"object","properties":{"evidence":{"type":"object"}},"required":["evidence"]}"#,
    phase: ToolPhase::Phase2,
    required_principal_class: None,
    required_scope: None,
    required_capability: None,
    handler: ToolHandler::DigestAppliedDeliveryEvidence,
};

const VALIDATE_ENVELOPE: ToolDescriptor = ToolDescriptor {
    name: "validate_unified_1_2_17_envelope",
    description: "Validate a unified 1.2.17 protocol envelope.",
    input_schema: r#"{"type":"object","properties":{"envelope":{"type":"object"}},"required":["envelope"]}"#,
    phase: ToolPhase::Phase2,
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

pub(crate) fn phase1_descriptors() -> impl Iterator<Item = &'static ToolDescriptor> {
    CATALOG
        .iter()
        .filter(|descriptor| descriptor.phase == ToolPhase::Phase1)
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

/// Generates the only Phase 1 tools/list representation.
/// Handler metadata is deliberately excluded to preserve the approved JSON bytes.
pub(crate) fn phase1_tools_json() -> String {
    let mut output = String::from("[");

    for (index, descriptor) in phase1_descriptors().enumerate() {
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

    output.push(']');
    output
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub(crate) enum ToolError {
    UnknownTool,
    UnavailableInPhase,
    Unauthenticated,
    Unauthorized,
    InvalidArguments,
    NotWired,
}

impl ToolError {
    pub(crate) fn code(&self) -> &'static str {
        match self {
            Self::UnknownTool => "UnknownTool",
            Self::UnavailableInPhase => "UnavailableInPhase",
            Self::Unauthenticated => "Unauthenticated",
            Self::Unauthorized => "Unauthorized",
            Self::InvalidArguments => "InvalidArguments",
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

/// There is deliberately no production constructor and no public fields.
/// The only constructor is compiled into test builds.
pub(crate) struct AuthenticatedCaller {
    principal_class: String,
    scopes: Vec<String>,
    capabilities: Vec<String>,
}

#[cfg(test)]
impl AuthenticatedCaller {
    pub(crate) fn test_authenticated(
        principal_class: &str,
        scopes: &[&str],
        capabilities: &[&str],
    ) -> Self {
        Self {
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

/// Extracts the raw JSON bytes required by a handler without reconstructing
/// the member through a JSON value.
fn handler_payload<'a>(
    descriptor: &ToolDescriptor,
    arguments: Option<&'a [u8]>,
) -> Option<&'a [u8]> {
    let arguments = arguments?;

    match descriptor.handler {
        ToolHandler::ValidateAppliedDeliveryEvidence
        | ToolHandler::DigestAppliedDeliveryEvidence => {
            crate::object_value(arguments, "evidence")
        }
        ToolHandler::ValidateUnifiedEnvelope => {
            crate::object_value(arguments, "envelope")
        }
        _ => None,
    }
}

pub(crate) fn dispatch(
    name: &str,
    caller: Option<&AuthenticatedCaller>,
    arguments: Option<&[u8]>,
) -> Result<ToolTextResult, ToolError> {
    let descriptor = lookup(name).ok_or(ToolError::UnknownTool)?;

    // Production dispatch never invokes Phase 2 handlers.
    // Keep this gate before argument parsing and authorization.
    if descriptor.phase != ToolPhase::Phase1 {
        return Err(ToolError::UnavailableInPhase);
    }

    // Missing arguments are equivalent to an empty object.
    // Supplied arguments must be valid strict JSON objects.
    if let Some(arguments) = arguments {
        let value = bmcp_protocol::strict_json::parse_strict(arguments)
            .map_err(|_| ToolError::InvalidArguments)?;

        if !value.is_object() {
            return Err(ToolError::InvalidArguments);
        }
    }

    authorize(descriptor, caller)?;

    let payload = handler_payload(descriptor, arguments);
    dispatch_descriptor(descriptor, caller, payload)
}

fn dispatch_descriptor(
    descriptor: &ToolDescriptor,
    caller: Option<&AuthenticatedCaller>,
    payload: Option<&[u8]>,
) -> Result<ToolTextResult, ToolError> {
    match descriptor.handler {
        ToolHandler::ProtocolDiagnostics => {
            let names = phase1_descriptors()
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

/// Test-only Phase 2 dispatch. It bypasses only the phase gate; it uses the
/// exact descriptor and handler used by production dispatch.
#[cfg(test)]
pub(crate) fn dispatch_phase2_for_test(
    name: &str,
    payload: &[u8],
) -> Result<ToolTextResult, ToolError> {
    let descriptor = lookup(name).ok_or(ToolError::UnknownTool)?;

    if descriptor.phase != ToolPhase::Phase2 {
        return Err(ToolError::UnavailableInPhase);
    }

    dispatch_descriptor(descriptor, None, Some(payload))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn phase1_catalog_contains_only_the_three_frozen_tools() {
        let names = phase1_descriptors()
            .map(|descriptor| descriptor.name)
            .collect::<Vec<_>>();

        assert_eq!(
            names,
            vec![
                "protocol.diagnostics",
                "memory.search_candidates",
                "memory.read_verified"
            ]
        );

        let json = phase1_tools_json();
        assert!(!json.contains("validate_applied_delivery_evidence"));
        assert!(!json.contains("digest_applied_delivery_evidence"));
        assert!(!json.contains("validate_unified_1_2_17_envelope"));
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
    fn phase2_tools_are_not_callable_in_phase1() {
        for name in [
            "validate_applied_delivery_evidence",
            "digest_applied_delivery_evidence",
            "validate_unified_1_2_17_envelope",
        ] {
            assert_eq!(
                dispatch(name, None, None),
                Err(ToolError::UnavailableInPhase),
                "{name}"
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
    fn phase2_test_dispatch_uses_catalog_handler() {
        let result = dispatch_phase2_for_test(
            "validate_applied_delivery_evidence",
            br#"{"not":"an evidence record"}"#,
        )
        .unwrap();

        assert!(!result.is_error);
        assert!(result.text.contains("\"valid\":false"));
    }

    #[test]
    fn arguments_must_be_a_json_object() {
        assert_eq!(
            dispatch("protocol.diagnostics", None, Some(b"[1,2]")),
            Err(ToolError::InvalidArguments)
        );

        assert_eq!(
            ToolError::InvalidArguments.code(),
            "InvalidArguments"
        );

        assert!(dispatch("protocol.diagnostics", None, Some(br#"{}"#)).is_ok());
        assert!(dispatch("protocol.diagnostics", None, None).is_ok());
    }

    #[test]
    fn phase2_arguments_member_is_extracted() {
        assert_eq!(
            handler_payload(
                &VALIDATE_EVIDENCE,
                Some(br#"{"evidence":{"a":1}}"#)
            ),
            Some(&br#"{"a":1}"#[..])
        );

        assert_eq!(
            handler_payload(&VALIDATE_EVIDENCE, Some(br#"{}"#)),
            None
        );

        assert_eq!(
            handler_payload(
                &VALIDATE_ENVELOPE,
                Some(br#"{"envelope":{"type":"test"}}"#)
            ),
            Some(&br#"{"type":"test"}"#[..])
        );

        assert_eq!(
            handler_payload(&VALIDATE_ENVELOPE, Some(br#"{"evidence":{}}"#)),
            None
        );
    }
}
