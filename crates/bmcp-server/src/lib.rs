use std::fmt;
use std::io::{self, Read};
use std::net::{SocketAddr, TcpListener, TcpStream};
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
use std::sync::Arc;
use std::thread::{self, JoinHandle};
use std::time::Duration;

use sha2::{Digest, Sha256};

mod response_writer;

pub const DEFAULT_MAX_CONCURRENCY: usize = 4;
pub const DEFAULT_REQUEST_DEADLINE_MS: u64 = 5_000;

const MAX_REQUEST_BYTES: usize = 1024 * 1024;

#[derive(Clone, Debug)]
pub struct ServerConfig {
    pub bind_addr: String,
    pub max_concurrency: usize,
    pub request_deadline_ms: u64,
}

impl ServerConfig {
    pub fn new(bind_addr: impl Into<String>) -> Self {
        Self {
            bind_addr: bind_addr.into(),
            max_concurrency: DEFAULT_MAX_CONCURRENCY,
            request_deadline_ms: DEFAULT_REQUEST_DEADLINE_MS,
        }
    }

    pub fn with_max_concurrency(mut self, n: usize) -> Self {
        self.max_concurrency = n;
        self
    }

    pub fn with_request_deadline_ms(mut self, ms: u64) -> Self {
        self.request_deadline_ms = ms;
        self
    }
}

#[derive(Debug, PartialEq, Eq)]
pub enum RequestOutcome {
    Responded { body: String },
    Unknown { reason: String },
    Rejected { reason: String },
}

#[derive(Debug)]
pub enum StartError {
    Bind { addr: String, source: io::Error },
    Io(io::Error),
}

impl fmt::Display for StartError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Bind { addr, source } => {
                write!(f, "failed to bind BMCP server to {addr}: {source}")
            }
            Self::Io(source) => write!(f, "BMCP server I/O error: {source}"),
        }
    }
}

impl std::error::Error for StartError {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        match self {
            Self::Bind { source, .. } | Self::Io(source) => Some(source),
        }
    }
}

pub struct RunningServer {
    local_addr: SocketAddr,
    shutdown: Arc<AtomicBool>,
    accept_thread: Option<JoinHandle<()>>,
}

impl RunningServer {
    pub fn start(config: ServerConfig) -> Result<Self, StartError> {
        Self::start_with_tools_list_hash_enforcement(config, false)
    }

    pub fn start_with_tools_list_hash_enforcement(
        config: ServerConfig,
        enforce: bool,
    ) -> Result<Self, StartError> {
        let listener = TcpListener::bind(&config.bind_addr).map_err(|source| StartError::Bind {
            addr: config.bind_addr.clone(),
            source,
        })?;

        let local_addr = listener.local_addr().map_err(StartError::Io)?;
        listener.set_nonblocking(true).map_err(StartError::Io)?;

        let shutdown = Arc::new(AtomicBool::new(false));
        let thread_shutdown = Arc::clone(&shutdown);

        let max_concurrency = config.max_concurrency.max(1);
        let request_deadline_ms = config.request_deadline_ms.max(1);

        let accept_thread = thread::Builder::new()
            .name("bmcp-server-accept".to_owned())
            .spawn(move || {
                accept_loop(
                    listener,
                    thread_shutdown,
                    max_concurrency,
                    request_deadline_ms,
                    enforce,
                );
            })
            .map_err(StartError::Io)?;

        Ok(Self {
            local_addr,
            shutdown,
            accept_thread: Some(accept_thread),
        })
    }

    pub fn local_addr(&self) -> SocketAddr {
        self.local_addr
    }

    pub fn shutdown(mut self) -> Result<(), StartError> {
        self.shutdown.store(true, Ordering::Release);

        if let Some(handle) = self.accept_thread.take() {
            handle.join().map_err(|_| {
                StartError::Io(io::Error::other("BMCP server accept thread panicked"))
            })?;
        }

        Ok(())
    }
}

impl Drop for RunningServer {
    fn drop(&mut self) {
        self.shutdown.store(true, Ordering::Release);

        if let Some(handle) = self.accept_thread.take() {
            let _ = handle.join();
        }
    }
}

fn accept_loop(
    listener: TcpListener,
    shutdown: Arc<AtomicBool>,
    max_concurrency: usize,
    request_deadline_ms: u64,
    enforce_tools_list_hash: bool,
) {
    let active = Arc::new(AtomicUsize::new(0));
    let mut workers: Vec<JoinHandle<()>> = Vec::new();

    while !shutdown.load(Ordering::Acquire) {
        if active.load(Ordering::Acquire) >= max_concurrency {
            thread::sleep(Duration::from_millis(5));
            continue;
        }

        match listener.accept() {
            Ok((stream, _peer_addr)) => {
                if shutdown.load(Ordering::Acquire) {
                    drop(stream);
                    break;
                }

                let stream = match stream.set_nonblocking(false) {
                    Ok(()) => stream,
                    Err(_) => continue,
                };

                active.fetch_add(1, Ordering::AcqRel);

                let worker_active = Arc::clone(&active);
                let worker_deadline_ms = request_deadline_ms;

                match thread::Builder::new()
                    .name("bmcp-server-client".to_owned())
                    .spawn(move || {
                        let _guard = ActiveConnectionGuard(worker_active);
                        handle_connection(stream, worker_deadline_ms, enforce_tools_list_hash);
                    }) {
                    Ok(handle) => workers.push(handle),
                    Err(_) => {
                        active.fetch_sub(1, Ordering::AcqRel);
                    }
                }
            }
            Err(error) if error.kind() == io::ErrorKind::WouldBlock => {
                thread::sleep(Duration::from_millis(5));
            }
            Err(_) => {
                thread::sleep(Duration::from_millis(10));
            }
        }
    }

    for worker in workers {
        let _ = worker.join();
    }
}

struct ActiveConnectionGuard(Arc<AtomicUsize>);

impl Drop for ActiveConnectionGuard {
    fn drop(&mut self) {
        self.0.fetch_sub(1, Ordering::AcqRel);
    }
}

fn handle_connection(
    mut stream: TcpStream,
    request_deadline_ms: u64,
    enforce_tools_list_hash: bool,
) {
    let timeout = Duration::from_millis(request_deadline_ms);
    let deadline = match std::time::Instant::now().checked_add(timeout) {
        Some(deadline) => deadline,
        None => return,
    };

    let mut body = Vec::new();
    let mut buffer = [0_u8; 4096];

    loop {
        let now = std::time::Instant::now();
        let remaining = match deadline.checked_duration_since(now) {
            Some(remaining) if !remaining.is_zero() => remaining,
            _ => return,
        };

        if stream.set_read_timeout(Some(remaining)).is_err() {
            return;
        }

        let read_result = stream.read(&mut buffer);

        if std::time::Instant::now() >= deadline {
            return;
        }

        match read_result {
            Ok(0) => break,
            Ok(count) => {
                if body.len().saturating_add(count) > MAX_REQUEST_BYTES {
                    return;
                }

                body.extend_from_slice(&buffer[..count]);

                if body.contains(&b'\n') {
                    break;
                }
            }
            Err(error) if error.kind() == io::ErrorKind::Interrupted => continue,
            Err(error)
                if error.kind() == io::ErrorKind::WouldBlock
                    || error.kind() == io::ErrorKind::TimedOut =>
            {
                return;
            }
            Err(_) => return,
        }
    }

    if let Some(newline) = body.iter().position(|byte| *byte == b'\n') {
        body.truncate(newline);
    }

    let outcome =
        handle_request_body_with_policy(&body, request_deadline_ms, enforce_tools_list_hash);

    if let RequestOutcome::Responded { body } = outcome {
        let _ = response_writer::write_response_until(
            &mut stream,
            body.as_bytes(),
            deadline,
            std::time::Instant::now,
        );
    }
}

/// Handles a single JSON-RPC request using the default request deadline.
pub fn handle_request_body(body: &[u8]) -> RequestOutcome {
    handle_request_body_with_deadline(body, DEFAULT_REQUEST_DEADLINE_MS)
}

fn handle_request_body_with_deadline(body: &[u8], request_deadline_ms: u64) -> RequestOutcome {
    handle_request_body_with_deadline_and_catalog(body, request_deadline_ms, None)
}

fn handle_request_body_with_policy(
    body: &[u8],
    request_deadline_ms: u64,
    enforce: bool,
) -> RequestOutcome {
    if !enforce {
        return handle_request_body_with_deadline(body, request_deadline_ms);
    }

    let catalog = tools_catalog();
    handle_request_body_with_catalog(body, request_deadline_ms, &catalog)
}

fn handle_request_body_with_catalog(
    body: &[u8],
    request_deadline_ms: u64,
    catalog: &str,
) -> RequestOutcome {
    handle_request_body_with_deadline_and_catalog(body, request_deadline_ms, Some(catalog))
}

fn handle_request_body_with_deadline_and_catalog(
    body: &[u8],
    request_deadline_ms: u64,
    catalog: Option<&str>,
) -> RequestOutcome {
    let request = match parse_request(body) {
        Ok(request) => request,
        Err(reason) => return RequestOutcome::Rejected { reason },
    };

    let method = match request.method {
        Some(method) => method,
        None => {
            return RequestOutcome::Rejected {
                reason: "JSON-RPC request is missing a string method".to_owned(),
            };
        }
    };

    if let Some(probe_ms) = request.deadline_probe_ms {
        if probe_ms > request_deadline_ms {
            return RequestOutcome::Unknown {
                reason: format!(
                    "request deadline probe ({probe_ms} ms) exceeds configured deadline ({request_deadline_ms} ms)"
                ),
            };
        }
    }

    let id = request.id_raw.unwrap_or_else(|| "null".to_owned());

    if let Some(catalog) = catalog {
        let digest = Sha256::digest(catalog.as_bytes());
        let digest_hex = format!("{digest:x}");
        if digest_hex != APPROVED_TOOLS_CATALOG_SHA256 {
            return RequestOutcome::Responded {
                body: format!(
                    "{{\"jsonrpc\":\"2.0\",\"id\":{id},\"error\":{{\"code\":-32000,\"message\":\"Tool list integrity check failed\"}}}}"
                ),
            };
        }
    }

    match method.as_str() {
        "initialize" => RequestOutcome::Responded {
            body: format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":{id},\"result\":{{\"protocolVersion\":\"2024-11-05\",\"capabilities\":{{\"tools\":{{\"listChanged\":false}}}},\"serverInfo\":{{\"name\":\"bmcp-server\",\"version\":\"0.1.0\"}}}}}}"
            ),
        },
        "tools/list" => {
            let catalog = catalog.map(str::to_owned).unwrap_or_else(tools_catalog);
            RequestOutcome::Responded {
                body: format!(
                    "{{\"jsonrpc\":\"2.0\",\"id\":{id},\"result\":{{\"tools\":[{catalog}]}}}}"
                ),
            }
        }
        "tools/call" => {
            handle_tool_call(&id, request.params_range.map(|(s, e)| &body[s..e]))
        }
        _ => RequestOutcome::Responded {
            body: format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":{id},\"error\":{{\"code\":-32601,\"message\":\"Method not found\"}}}}"
            ),
        },
    }
}

const VALIDATE_TOOL: &str = "validate_applied_delivery_evidence";
const DIGEST_TOOL: &str = "digest_applied_delivery_evidence";
const UNIFIED_ENVELOPE_TOOL: &str = "validate_unified_1_2_17_envelope";
const VALIDATE_BMCP_MESSAGE_TOOL: &str = "validate_bmcp_message";

const EVIDENCE_INPUT_SCHEMA: &str =
    r#"{"type":"object","properties":{"evidence":{"type":"object"}},"required":["evidence"]}"#;

const ENVELOPE_INPUT_SCHEMA: &str =
    r#"{"type":"object","properties":{"envelope":{"type":"object"}},"required":["envelope"]}"#;

const BMCP_MESSAGE_INPUT_SCHEMA: &str =
    r#"{"type":"object","properties":{"message":{"type":"object"}},"required":["message"]}"#;

fn tools_catalog() -> String {
    format!(
        concat!(
            r#"{{"name":"{}","description":"Parse and validate an AppliedDeliveryEvidence record; returns validity and its p0 digest.","inputSchema":{}}}"#,
            ",{{\"name\":\"{}\",\"description\":\"Compute the p0 digest of a valid AppliedDeliveryEvidence record.\",\"inputSchema\":{}}}",
            ",{{\"name\":\"{}\",\"description\":\"Validate a unified 1.2.17 protocol envelope.\",\"inputSchema\":{}}}",
            ",{{\"name\":\"{}\",\"description\":\"Strictly parse and dispatch a root-level BMCP message; report its established validation state.\",\"inputSchema\":{}}}"
        ),
        VALIDATE_TOOL,
        EVIDENCE_INPUT_SCHEMA,
        DIGEST_TOOL,
        EVIDENCE_INPUT_SCHEMA,
        UNIFIED_ENVELOPE_TOOL,
        ENVELOPE_INPUT_SCHEMA,
        VALIDATE_BMCP_MESSAGE_TOOL,
        BMCP_MESSAGE_INPUT_SCHEMA
    )
}

const APPROVED_TOOLS_CATALOG_SHA256: &str =
    "e10553b6b128c69656c4cf89bf4f52eb4df53c1c5065c80dccea2eb4fa74e20a";

fn handle_tool_call(id: &str, params: Option<&[u8]>) -> RequestOutcome {
    let params = match params {
        Some(params) => params,
        None => return invalid_params(id, "tools/call requires params"),
    };

    let name = match object_value(params, "name").and_then(json_string) {
        Some(name) => name,
        None => return invalid_params(id, "tools/call requires a string name"),
    };

    if name == UNIFIED_ENVELOPE_TOOL {
        let envelope = match object_value(params, "arguments")
            .and_then(|arguments| object_value(arguments, "envelope"))
        {
            Some(envelope) => envelope,
            None => return invalid_params(id, "tools/call requires arguments.envelope"),
        };

        let value = match bmcp_protocol::strict_json::parse_strict(envelope) {
            Ok(value) => value,
            Err(error) => {
                return invalid_params(
                    id,
                    &format!("tools/call arguments.envelope is invalid JSON: {error:?}"),
                );
            }
        };

        return match bmcp_protocol::unified_1_2_17::validate_unified_1_2_17_envelope_report(
            &value,
        ) {
            Ok(report) => tool_result(
                id,
                &format!(
                    "{{\"valid\":true,\"message_type\":\"{}\",\"conditionals_total\":{},\"conditionals_evaluated\":{}}}",
                    json_escape(report.spec.message_type),
                    report.conditionals_total,
                    report.conditionals_evaluated
                ),
                false,
            ),
            Err(error) => tool_result(
                id,
                &format!(
                    "{{\"valid\":false,\"error\":\"{}\"}}",
                    json_escape(&error.to_string())
                ),
                true,
            ),
        };
    }

    if name == VALIDATE_BMCP_MESSAGE_TOOL {
        let message = object_value(params, "arguments")
            .and_then(|arguments| object_value(arguments, "message"));

        let message = match message {
            Some(message) => message,
            None => return invalid_params(id, "tools/call requires arguments.message"),
        };

        // Preserve the exact message bytes. In particular, do not rebuild the
        // object through serde_json::Value before strict duplicate-key checks.
        let received_message_type = object_value(message, "message_type").and_then(json_string);

        return match bmcp_protocol::parse_dispatch(message) {
            Ok(dispatched) => {
                let validation_state = match dispatched.validation_state() {
                    bmcp_protocol::DispatchValidationState::SemanticallyValidated => {
                        "semantically_validated"
                    }
                    bmcp_protocol::DispatchValidationState::StructurallyParsed => {
                        "structurally_parsed"
                    }
                    bmcp_protocol::DispatchValidationState::RootDiscriminatorOnly => {
                        "root_discriminator_only"
                    }
                };

                tool_result(
                    id,
                    &format!(
                        "{{\"valid\":true,\"message_type\":\"{}\",\"validation_state\":\"{}\"}}",
                        json_escape(dispatched.message_type()),
                        validation_state
                    ),
                    false,
                )
            }
            Err(error) => {
                use bmcp_protocol::DispatchError;

                let message_type = match &error {
                    DispatchError::InvalidJson(_)
                    | DispatchError::RootNotObject
                    | DispatchError::MissingMessageType
                    | DispatchError::MessageTypeNotString => None,
                    DispatchError::UnknownMessageType(message_type) => Some(message_type.as_str()),
                    DispatchError::InvalidEvidence(_)
                    | DispatchError::InvalidStorageReceipt(_)
                    | DispatchError::InvalidUnified1217(_) => received_message_type.as_deref(),
                };

                let message_type_json = message_type.map_or_else(
                    || "null".to_owned(),
                    |value| format!("\"{}\"", json_escape(value)),
                );

                tool_result(
                    id,
                    &format!(
                        "{{\"valid\":false,\"message_type\":{},\"error\":\"{}\"}}",
                        message_type_json,
                        json_escape(&format!("{error:?}"))
                    ),
                    true,
                )
            }
        };
    }

    // Preserve the raw evidence bytes so parse_and_validate can reject
    // duplicate keys rather than silently accepting a reconstructed object.
    let evidence =
        object_value(params, "arguments").and_then(|arguments| object_value(arguments, "evidence"));

    let evidence = match evidence {
        Some(evidence) => evidence,
        None => return invalid_params(id, "tools/call requires arguments.evidence"),
    };

    match name.as_str() {
        VALIDATE_TOOL => match bmcp_protocol::parse_and_validate(evidence) {
            Ok(parsed) => match bmcp_protocol::digest::p0_digest(&parsed) {
                Ok(digest) => tool_result(
                    id,
                    &format!("{{\"valid\":true,\"digest\":\"{digest}\"}}"),
                    false,
                ),
                Err(error) => invalid_evidence_result(id, &error, false),
            },
            Err(error) => invalid_evidence_result(id, &error, false),
        },
        DIGEST_TOOL => match bmcp_protocol::parse_and_validate(evidence) {
            Ok(parsed) => match bmcp_protocol::digest::p0_digest(&parsed) {
                Ok(digest) => tool_result(id, &format!("{{\"digest\":\"{digest}\"}}"), false),
                Err(error) => invalid_evidence_result(id, &error, true),
            },
            Err(error) => invalid_evidence_result(id, &error, true),
        },
        other => invalid_params(id, &format!("unknown tool: {other}")),
    }
}

fn invalid_evidence_result(
    id: &str,
    error: &bmcp_protocol::validate::EvidenceError,
    is_error: bool,
) -> RequestOutcome {
    let description = describe(error);
    let payload = format!(
        "{{\"valid\":false,\"error\":\"{}\"}}",
        json_escape(&description)
    );

    tool_result(id, &payload, is_error)
}

fn tool_result(id: &str, text: &str, is_error: bool) -> RequestOutcome {
    RequestOutcome::Responded {
        body: format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":{id},\"result\":{{\"content\":[{{\"type\":\"text\",\"text\":\"{}\"}}],\"isError\":{is_error}}}}}",
            json_escape(text)
        ),
    }
}

fn invalid_params(id: &str, message: &str) -> RequestOutcome {
    RequestOutcome::Responded {
        body: format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":{id},\"error\":{{\"code\":-32602,\"message\":\"{}\"}}}}",
            json_escape(message)
        ),
    }
}

/// Returns the raw byte slice of `key`'s value inside a JSON object.
fn object_value<'a>(object: &'a [u8], key: &str) -> Option<&'a [u8]> {
    let mut parser = JsonParser::new(object);
    parser.skip_whitespace();

    if parser.peek() != Some(b'{') {
        return None;
    }

    parser.position += 1;
    parser.skip_whitespace();

    if parser.peek() == Some(b'}') {
        return None;
    }

    loop {
        parser.skip_whitespace();
        let current = parser.parse_string().ok()?;
        parser.skip_whitespace();
        parser.expect(b':').ok()?;
        parser.skip_whitespace();

        let start = parser.position;
        parser.skip_value().ok()?;
        let end = parser.position;

        if current == key {
            return Some(&object[start..end]);
        }

        parser.skip_whitespace();

        match parser.peek() {
            Some(b',') => parser.position += 1,
            _ => return None,
        }
    }
}

/// Decodes a raw JSON string slice into a `String`.
fn json_string(raw: &[u8]) -> Option<String> {
    let mut parser = JsonParser::new(raw);
    parser.parse_string().ok()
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

struct ParsedRequest {
    id_raw: Option<String>,
    method: Option<String>,
    deadline_probe_ms: Option<u64>,
    /// Byte range of the raw `params` value inside the request body.
    ///
    /// `tools/call` hands the `evidence` sub-slice straight to
    /// `parse_and_validate`, so duplicate-key rejection still works; rebuilding
    /// the object through a `Value` would silently drop duplicates.
    params_range: Option<(usize, usize)>,
}

fn parse_request(body: &[u8]) -> Result<ParsedRequest, String> {
    let mut parser = JsonParser::new(body);
    parser.skip_whitespace();

    if parser.peek() != Some(b'{') {
        return Err("JSON-RPC request must be a JSON object".to_owned());
    }

    parser.position += 1;

    let mut request = ParsedRequest {
        id_raw: None,
        method: None,
        deadline_probe_ms: None,
        params_range: None,
    };

    parser.skip_whitespace();

    if parser.peek() == Some(b'}') {
        parser.position += 1;
    } else {
        loop {
            parser.skip_whitespace();
            let key = parser.parse_string()?;
            parser.skip_whitespace();
            parser.expect(b':')?;
            parser.skip_whitespace();

            let value_start = parser.position;

            match key.as_str() {
                "id" => {
                    parser.skip_value()?;
                    let value_end = parser.position;
                    let raw = std::str::from_utf8(&body[value_start..value_end])
                        .map_err(|_| "JSON-RPC id is not valid UTF-8".to_owned())?;
                    request.id_raw = Some(raw.to_owned());
                }
                "method" => {
                    request.method = Some(parser.parse_string()?);
                }
                "params" => {
                    parser.skip_value()?;
                    let value_end = parser.position;
                    request.deadline_probe_ms =
                        parse_deadline_probe(&body[value_start..value_end])?;
                    request.params_range = Some((value_start, value_end));
                }
                _ => parser.skip_value()?,
            }

            parser.skip_whitespace();

            match parser.peek() {
                Some(b',') => {
                    parser.position += 1;
                }
                Some(b'}') => {
                    parser.position += 1;
                    break;
                }
                _ => {
                    return Err("expected ',' or '}' in JSON object".to_owned());
                }
            }
        }
    }

    parser.skip_whitespace();

    if parser.position != body.len() {
        return Err("unexpected trailing bytes after JSON-RPC request".to_owned());
    }

    Ok(request)
}

fn parse_deadline_probe(params: &[u8]) -> Result<Option<u64>, String> {
    let mut parser = JsonParser::new(params);
    parser.skip_whitespace();

    if parser.peek() != Some(b'{') {
        return Ok(None);
    }

    parser.position += 1;
    parser.skip_whitespace();

    if parser.peek() == Some(b'}') {
        parser.position += 1;
        parser.skip_whitespace();

        if parser.position != params.len() {
            return Err("invalid trailing data in params".to_owned());
        }

        return Ok(None);
    }

    let mut result = None;

    loop {
        parser.skip_whitespace();
        let key = parser.parse_string()?;
        parser.skip_whitespace();
        parser.expect(b':')?;
        parser.skip_whitespace();

        if key == "deadline_probe_ms" {
            let number = parser.parse_number()?;
            result = number.parse::<u64>().ok();
        } else {
            parser.skip_value()?;
        }

        parser.skip_whitespace();

        match parser.peek() {
            Some(b',') => parser.position += 1,
            Some(b'}') => {
                parser.position += 1;
                break;
            }
            _ => return Err("expected ',' or '}' in params object".to_owned()),
        }
    }

    parser.skip_whitespace();

    if parser.position != params.len() {
        return Err("invalid trailing data in params".to_owned());
    }

    Ok(result)
}

struct JsonParser<'a> {
    bytes: &'a [u8],
    position: usize,
}

impl<'a> JsonParser<'a> {
    fn new(bytes: &'a [u8]) -> Self {
        Self { bytes, position: 0 }
    }

    fn peek(&self) -> Option<u8> {
        self.bytes.get(self.position).copied()
    }

    fn skip_whitespace(&mut self) {
        while matches!(self.peek(), Some(b' ' | b'\n' | b'\r' | b'\t')) {
            self.position += 1;
        }
    }

    fn expect(&mut self, expected: u8) -> Result<(), String> {
        match self.peek() {
            Some(actual) if actual == expected => {
                self.position += 1;
                Ok(())
            }
            _ => Err(format!(
                "expected '{}' at byte {}",
                expected as char, self.position
            )),
        }
    }

    fn parse_string(&mut self) -> Result<String, String> {
        self.expect(b'"')?;
        let mut output = String::new();

        loop {
            let byte = self
                .peek()
                .ok_or_else(|| "unterminated JSON string".to_owned())?;

            match byte {
                b'"' => {
                    self.position += 1;
                    return Ok(output);
                }
                b'\\' => {
                    self.position += 1;
                    let escaped = self
                        .peek()
                        .ok_or_else(|| "unterminated JSON escape".to_owned())?;
                    self.position += 1;

                    match escaped {
                        b'"' => output.push('"'),
                        b'\\' => output.push('\\'),
                        b'/' => output.push('/'),
                        b'b' => output.push('\u{0008}'),
                        b'f' => output.push('\u{000c}'),
                        b'n' => output.push('\n'),
                        b'r' => output.push('\r'),
                        b't' => output.push('\t'),
                        b'u' => {
                            let first = self.parse_hex4()?;

                            let codepoint = if (0xD800..=0xDBFF).contains(&first) {
                                if self.peek() != Some(b'\\')
                                    || self.bytes.get(self.position + 1) != Some(&b'u')
                                {
                                    return Err(
                                        "high surrogate is missing a low surrogate".to_owned()
                                    );
                                }

                                self.position += 2;
                                let second = self.parse_hex4()?;

                                if !(0xDC00..=0xDFFF).contains(&second) {
                                    return Err("invalid low surrogate".to_owned());
                                }

                                0x10000
                                    + (((first as u32 - 0xD800) << 10) | (second as u32 - 0xDC00))
                            } else if (0xDC00..=0xDFFF).contains(&first) {
                                return Err("unexpected low surrogate".to_owned());
                            } else {
                                first as u32
                            };

                            let character = char::from_u32(codepoint)
                                .ok_or_else(|| "invalid Unicode escape".to_owned())?;
                            output.push(character);
                        }
                        _ => return Err("invalid JSON string escape".to_owned()),
                    }
                }
                0x00..=0x1f => {
                    return Err("unescaped control character in JSON string".to_owned());
                }
                _ => {
                    let remaining = std::str::from_utf8(&self.bytes[self.position..])
                        .map_err(|_| "invalid UTF-8 in JSON string".to_owned())?;
                    let character = remaining
                        .chars()
                        .next()
                        .ok_or_else(|| "invalid UTF-8 in JSON string".to_owned())?;
                    self.position += character.len_utf8();
                    output.push(character);
                }
            }
        }
    }

    fn parse_hex4(&mut self) -> Result<u16, String> {
        let mut value = 0_u16;

        for _ in 0..4 {
            let digit = self
                .peek()
                .ok_or_else(|| "incomplete Unicode escape".to_owned())?;

            let nibble = match digit {
                b'0'..=b'9' => digit - b'0',
                b'a'..=b'f' => digit - b'a' + 10,
                b'A'..=b'F' => digit - b'A' + 10,
                _ => return Err("invalid hexadecimal digit in Unicode escape".to_owned()),
            };

            value = (value << 4) | nibble as u16;
            self.position += 1;
        }

        Ok(value)
    }

    fn parse_number(&mut self) -> Result<String, String> {
        let start = self.position;

        if self.peek() == Some(b'-') {
            self.position += 1;
        }

        match self.peek() {
            Some(b'0') => self.position += 1,
            Some(b'1'..=b'9') => {
                self.position += 1;
                while matches!(self.peek(), Some(b'0'..=b'9')) {
                    self.position += 1;
                }
            }
            _ => return Err("invalid JSON number".to_owned()),
        }

        if self.peek() == Some(b'.') {
            self.position += 1;

            if !matches!(self.peek(), Some(b'0'..=b'9')) {
                return Err("invalid fraction in JSON number".to_owned());
            }

            while matches!(self.peek(), Some(b'0'..=b'9')) {
                self.position += 1;
            }
        }

        if matches!(self.peek(), Some(b'e' | b'E')) {
            self.position += 1;

            if matches!(self.peek(), Some(b'+' | b'-')) {
                self.position += 1;
            }

            if !matches!(self.peek(), Some(b'0'..=b'9')) {
                return Err("invalid exponent in JSON number".to_owned());
            }

            while matches!(self.peek(), Some(b'0'..=b'9')) {
                self.position += 1;
            }
        }

        let raw = std::str::from_utf8(&self.bytes[start..self.position])
            .map_err(|_| "invalid UTF-8 in JSON number".to_owned())?;

        Ok(raw.to_owned())
    }

    fn skip_value(&mut self) -> Result<(), String> {
        self.skip_whitespace();

        match self.peek() {
            Some(b'"') => {
                self.parse_string()?;
                Ok(())
            }
            Some(b'{') => {
                self.position += 1;
                self.skip_whitespace();

                if self.peek() == Some(b'}') {
                    self.position += 1;
                    return Ok(());
                }

                loop {
                    self.skip_whitespace();
                    self.parse_string()?;
                    self.skip_whitespace();
                    self.expect(b':')?;
                    self.skip_value()?;
                    self.skip_whitespace();

                    match self.peek() {
                        Some(b',') => self.position += 1,
                        Some(b'}') => {
                            self.position += 1;
                            return Ok(());
                        }
                        _ => {
                            return Err("expected ',' or '}' while parsing JSON object".to_owned());
                        }
                    }
                }
            }
            Some(b'[') => {
                self.position += 1;
                self.skip_whitespace();

                if self.peek() == Some(b']') {
                    self.position += 1;
                    return Ok(());
                }

                loop {
                    self.skip_value()?;
                    self.skip_whitespace();

                    match self.peek() {
                        Some(b',') => self.position += 1,
                        Some(b']') => {
                            self.position += 1;
                            return Ok(());
                        }
                        _ => {
                            return Err("expected ',' or ']' while parsing JSON array".to_owned());
                        }
                    }
                }
            }
            Some(b'-' | b'0'..=b'9') => {
                self.parse_number()?;
                Ok(())
            }
            Some(b't') => self.parse_literal(b"true"),
            Some(b'f') => self.parse_literal(b"false"),
            Some(b'n') => self.parse_literal(b"null"),
            _ => Err(format!("invalid JSON value at byte {}", self.position)),
        }
    }

    fn parse_literal(&mut self, literal: &[u8]) -> Result<(), String> {
        let end = self.position.saturating_add(literal.len());

        if self.bytes.get(self.position..end) == Some(literal) {
            self.position = end;
            Ok(())
        } else {
            Err(format!("invalid JSON literal at byte {}", self.position))
        }
    }
}

// EvidenceError's Display/Error implementations are intentionally not assumed.
fn describe(error: &bmcp_protocol::validate::EvidenceError) -> String {
    format!("{error:?}")
}

#[cfg(test)]
mod tools_list_hash_tests {
    use super::*;

    const DEADLINE_MS: u64 = DEFAULT_REQUEST_DEADLINE_MS;

    fn request(method: &str, id: &str) -> Vec<u8> {
        format!(r#"{{"jsonrpc":"2.0","id":{id},"method":"{method}"}}"#).into_bytes()
    }

    fn response(outcome: RequestOutcome) -> String {
        match outcome {
            RequestOutcome::Responded { body } => body,
            other => panic!("expected response, got {other:?}"),
        }
    }

    #[test]
    fn sha256_empty_string_vector() {
        assert_eq!(
            format!("{:x}", Sha256::digest(b"")),
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        );
    }

    #[test]
    fn sha256_abc_vector() {
        assert_eq!(
            format!("{:x}", Sha256::digest(b"abc")),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
        );
    }

    #[test]
    fn sha256_448_bit_vector() {
        assert_eq!(
            format!(
                "{:x}",
                Sha256::digest(b"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq")
            ),
            "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1"
        );
    }

    #[test]
    fn sha256_million_a_vector() {
        let input = vec![b'a'; 1_000_000];
        assert_eq!(
            format!("{:x}", Sha256::digest(&input)),
            "cdc76e5c9914fb9281a1c7e284d73e67f1809a48a497200e046d39ccc7112cd0"
        );
    }

    #[test]
    fn production_catalog_matches_approved_digest() {
        let digest = format!("{:x}", Sha256::digest(tools_catalog().as_bytes()));
        println!("production_tools_catalog_sha256={digest}");
        assert_eq!(digest, APPROVED_TOOLS_CATALOG_SHA256);
    }

    #[test]
    fn enabled_matching_catalog_preserves_normal_method_responses() {
        for (body, method) in [
            (request("initialize", "1"), "initialize"),
            (request("tools/list", "2"), "tools/list"),
            (
                br#"{"jsonrpc":"2.0","id":3,"method":"tools/call"}"#.to_vec(),
                "tools/call",
            ),
        ] {
            let ordinary = handle_request_body_with_deadline(&body, DEADLINE_MS);
            let enforced = handle_request_body_with_catalog(&body, DEADLINE_MS, &tools_catalog());
            assert_eq!(enforced, ordinary, "method {method}");
        }
    }

    #[test]
    fn disabled_policy_is_exactly_the_original_dispatch_path() {
        let cases: [&[u8]; 13] = [
            br#"{"jsonrpc":"2.0","id":1,"method":"initialize"}"#,
            br#"{"jsonrpc":"2.0","id":2,"method":"tools/list"}"#,
            br#"{"jsonrpc":"2.0","id":7,"method":"tools/call"}"#,
            br#"{"jsonrpc":"2.0","id":8,"method":"tools/call","params":{}}"#,
            br#"{"jsonrpc":"2.0","id":9,"method":"tools/call","params":{"name":"x","arguments":{}}}"#,
            br#"{"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":"nope","arguments":{"evidence":{}}}}"#,
            br#"{"jsonrpc":"2.0","id":6,"method":"tools/call","params":{"name":"validate_applied_delivery_evidence","arguments":{"evidence":{"a":1}}}}"#,
            br#"{"jsonrpc":"2.0","id":10,"method":"not-found"}"#,
            br#"{"jsonrpc":"2.0","id":10}"#,
            b"not-json",
            br#"{"jsonrpc":"2.0","id":11,"method":"initialize","params":{"deadline_probe_ms":999999}}"#,
            br#"{"jsonrpc":"2.0","id":"abc","method":"tools/list"}"#,
            br#"{"jsonrpc":"2.0","id":null,"method":"tools/list"}"#,
        ];

        for body in cases {
            assert_eq!(
                handle_request_body_with_policy(body, DEADLINE_MS, false),
                handle_request_body_with_deadline(body, DEADLINE_MS)
            );
        }
    }

    #[test]
    fn catalog_addition_is_rejected() {
        let catalog = tools_catalog();
        let insertion = catalog.rfind(']').expect("catalog array terminator");
        let changed = format!(
            "{},{{\"name\":\"extra\",\"description\":\"extra\",\"inputSchema\":{{\"type\":\"object\"}}}}{}",
            &catalog[..insertion],
            &catalog[insertion..]
        );
        let body = request("tools/list", "21");
        assert_eq!(
            response(handle_request_body_with_catalog(
                &body,
                DEADLINE_MS,
                &changed
            )),
            r#"{"jsonrpc":"2.0","id":21,"error":{"code":-32000,"message":"Tool list integrity check failed"}}"#
        );
    }

    #[test]
    fn catalog_deletion_is_rejected() {
        let catalog = tools_catalog();
        let deletion = catalog
            .find(r#",{"name":"digest_applied_delivery_evidence""#)
            .expect("second catalog entry");
        let changed = format!("{}]", &catalog[..deletion]);
        let body = request("tools/list", "22");
        assert_eq!(
            response(handle_request_body_with_catalog(
                &body,
                DEADLINE_MS,
                &changed
            )),
            r#"{"jsonrpc":"2.0","id":22,"error":{"code":-32000,"message":"Tool list integrity check failed"}}"#
        );
    }

    #[test]
    fn catalog_modification_is_rejected() {
        let changed =
            tools_catalog().replace("Compute the p0 digest", "Compute the changed digest");
        let body = request("tools/list", "23");
        assert_eq!(
            response(handle_request_body_with_catalog(
                &body,
                DEADLINE_MS,
                &changed
            )),
            r#"{"jsonrpc":"2.0","id":23,"error":{"code":-32000,"message":"Tool list integrity check failed"}}"#
        );
    }

    #[test]
    fn integrity_error_preserves_integer_string_and_null_ids() {
        let changed =
            tools_catalog().replace("Compute the p0 digest", "Compute the changed digest");

        for (id, expected_id) in [
            ("42", "42"),
            (r#""string-id""#, r#""string-id""#),
            ("null", "null"),
        ] {
            let body = request("initialize", id);
            let expected = format!(
                r#"{{"jsonrpc":"2.0","id":{expected_id},"error":{{"code":-32000,"message":"Tool list integrity check failed"}}}}"#
            );
            assert_eq!(
                response(handle_request_body_with_catalog(
                    &body,
                    DEADLINE_MS,
                    &changed
                )),
                expected
            );
        }
    }

    #[test]
    fn integrity_check_applies_to_initialize_and_tools_call_too() {
        let changed =
            tools_catalog().replace("Compute the p0 digest", "Compute the changed digest");

        let cases = [
            (request("initialize", "31"), "31"),
            (
                br#"{"jsonrpc":"2.0","id":32,"method":"tools/call"}"#.to_vec(),
                "32",
            ),
        ];

        for (body, expected_id) in cases {
            let outcome = handle_request_body_with_catalog(&body, DEADLINE_MS, &changed);
            assert_eq!(
                response(outcome),
                format!(
                    r#"{{"jsonrpc":"2.0","id":{},"error":{{"code":-32000,"message":"Tool list integrity check failed"}}}}"#,
                    expected_id
                )
            );
        }
    }

    #[test]
    fn disabled_policy_matches_all_pre_change_literal_outcomes() {
        let cases: Vec<(Vec<u8>, RequestOutcome)> = vec![
            (
                request("initialize", "1"),
                RequestOutcome::Responded {
                    body: r#"{"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"2024-11-05","capabilities":{"tools":{"listChanged":false}},"serverInfo":{"name":"bmcp-server","version":"0.1.0"}}}"#
                        .to_owned(),
                },
            ),
            (
                request("tools/list", "2"),
                RequestOutcome::Responded {
                    body: r#"{"jsonrpc":"2.0","id":2,"result":{"tools":[{"name":"validate_applied_delivery_evidence","description":"Parse and validate an AppliedDeliveryEvidence record; returns validity and its p0 digest.","inputSchema":{"type":"object","properties":{"evidence":{"type":"object"}},"required":["evidence"]}},{"name":"digest_applied_delivery_evidence","description":"Compute the p0 digest of a valid AppliedDeliveryEvidence record.","inputSchema":{"type":"object","properties":{"evidence":{"type":"object"}},"required":["evidence"]}},{"name":"validate_unified_1_2_17_envelope","description":"Validate a unified 1.2.17 protocol envelope.","inputSchema":{"type":"object","properties":{"envelope":{"type":"object"}},"required":["envelope"]}},{"name":"validate_bmcp_message","description":"Strictly parse and dispatch a root-level BMCP message; report its established validation state.","inputSchema":{"type":"object","properties":{"message":{"type":"object"}},"required":["message"]}}]}}"#
                        .to_owned(),
                },
            ),
            (
                tool_call(3, "validate_applied_delivery_evidence", VALID_EVIDENCE)
                    .into_bytes(),
                RequestOutcome::Responded {
                    body: r#"{"jsonrpc":"2.0","id":3,"result":{"content":[{"type":"text","text":"{\"valid\":true,\"digest\":\"1554fe033d057e297281fee1f748b70cd20d2e2bdee7e92d52621bfe7d79a478\"}"}],"isError":false}}"#
                        .to_owned(),
                },
            ),
            (
                tool_call(4, "digest_applied_delivery_evidence", VALID_EVIDENCE)
                    .into_bytes(),
                RequestOutcome::Responded {
                    body: r#"{"jsonrpc":"2.0","id":4,"result":{"content":[{"type":"text","text":"{\"digest\":\"1554fe033d057e297281fee1f748b70cd20d2e2bdee7e92d52621bfe7d79a478\"}"}],"isError":false}}"#
                        .to_owned(),
                },
            ),
            (
                br#"{"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":"nope","arguments":{"evidence":{"a":1}}}}"#
                    .to_vec(),
                RequestOutcome::Responded {
                    body: r#"{"jsonrpc":"2.0","id":5,"error":{"code":-32602,"message":"unknown tool: nope"}}"#
                        .to_owned(),
                },
            ),
            (
                br#"{"jsonrpc":"2.0","id":6,"method":"tools/call","params":{"name":"validate_applied_delivery_evidence","arguments":{"evidence":{"a":1}}}}"#
                    .to_vec(),
                RequestOutcome::Responded {
                    body: r#"{"jsonrpc":"2.0","id":6,"result":{"content":[{"type":"text","text":"{\"valid\":false,\"error\":\"UnknownField(\\\"a\\\")\"}"}],"isError":false}}"#
                        .to_owned(),
                },
            ),
            (
                br#"{"jsonrpc":"2.0","id":7,"method":"tools/call"}"#.to_vec(),
                RequestOutcome::Responded {
                    body: r#"{"jsonrpc":"2.0","id":7,"error":{"code":-32602,"message":"tools/call requires params"}}"#
                        .to_owned(),
                },
            ),
            (
                br#"{"jsonrpc":"2.0","id":8,"method":"tools/call","params":{}}"#.to_vec(),
                RequestOutcome::Responded {
                    body: r#"{"jsonrpc":"2.0","id":8,"error":{"code":-32602,"message":"tools/call requires a string name"}}"#
                        .to_owned(),
                },
            ),
            (
                br#"{"jsonrpc":"2.0","id":9,"method":"tools/call","params":{"name":"validate_applied_delivery_evidence","arguments":{}}}"#
                    .to_vec(),
                RequestOutcome::Responded {
                    body: r#"{"jsonrpc":"2.0","id":9,"error":{"code":-32602,"message":"tools/call requires arguments.evidence"}}"#
                        .to_owned(),
                },
            ),
            (
                request("unknown/method", "10"),
                RequestOutcome::Responded {
                    body: r#"{"jsonrpc":"2.0","id":10,"error":{"code":-32601,"message":"Method not found"}}"#
                        .to_owned(),
                },
            ),
            (
                br#"{"jsonrpc":"2.0","id":12}"#.to_vec(),
                RequestOutcome::Rejected {
                    reason: "JSON-RPC request is missing a string method".to_owned(),
                },
            ),
            (
                b"[]".to_vec(),
                RequestOutcome::Rejected {
                    reason: "JSON-RPC request must be a JSON object".to_owned(),
                },
            ),
            (
                br#"{"jsonrpc":"2.0","id":11,"method":"initialize","params":{"deadline_probe_ms":999999}}"#
                    .to_vec(),
                RequestOutcome::Unknown {
                    reason: "request deadline probe (999999 ms) exceeds configured deadline (5000 ms)"
                        .to_owned(),
                },
            ),
            (
                request("tools/list", r#""abc""#),
                RequestOutcome::Responded {
                    body: r#"{"jsonrpc":"2.0","id":"abc","result":{"tools":[{"name":"validate_applied_delivery_evidence","description":"Parse and validate an AppliedDeliveryEvidence record; returns validity and its p0 digest.","inputSchema":{"type":"object","properties":{"evidence":{"type":"object"}},"required":["evidence"]}},{"name":"digest_applied_delivery_evidence","description":"Compute the p0 digest of a valid AppliedDeliveryEvidence record.","inputSchema":{"type":"object","properties":{"evidence":{"type":"object"}},"required":["evidence"]}},{"name":"validate_unified_1_2_17_envelope","description":"Validate a unified 1.2.17 protocol envelope.","inputSchema":{"type":"object","properties":{"envelope":{"type":"object"}},"required":["envelope"]}},{"name":"validate_bmcp_message","description":"Strictly parse and dispatch a root-level BMCP message; report its established validation state.","inputSchema":{"type":"object","properties":{"message":{"type":"object"}},"required":["message"]}}]}}"#
                        .to_owned(),
                },
            ),
            (
                br#"{"jsonrpc":"2.0","id":null,"method":"tools/list"}"#.to_vec(),
                RequestOutcome::Responded {
                    body: r#"{"jsonrpc":"2.0","id":null,"result":{"tools":[{"name":"validate_applied_delivery_evidence","description":"Parse and validate an AppliedDeliveryEvidence record; returns validity and its p0 digest.","inputSchema":{"type":"object","properties":{"evidence":{"type":"object"}},"required":["evidence"]}},{"name":"digest_applied_delivery_evidence","description":"Compute the p0 digest of a valid AppliedDeliveryEvidence record.","inputSchema":{"type":"object","properties":{"evidence":{"type":"object"}},"required":["evidence"]}},{"name":"validate_unified_1_2_17_envelope","description":"Validate a unified 1.2.17 protocol envelope.","inputSchema":{"type":"object","properties":{"envelope":{"type":"object"}},"required":["envelope"]}},{"name":"validate_bmcp_message","description":"Strictly parse and dispatch a root-level BMCP message; report its established validation state.","inputSchema":{"type":"object","properties":{"message":{"type":"object"}},"required":["message"]}}]}}"#
                        .to_owned(),
                },
            ),
        ];

        // This fixture mirrors the bmcp-protocol valid_value() fixture used by
        // tests/tool_dispatch.rs; it is local test input, not a shared constant.
        const VALID_EVIDENCE: &str = concat!(
            r#"{"schema_artifact_revision":"1.0.0","#,
            r#""message_type":"APPLIED_DELIVERY_EVIDENCE_RECORDED","#,
            r#""issuer_ref":"issuer","sender_authority_ref":"authority","#,
            r#""sender_subject_ref":"subject","audience":"audience","#,
            r#""message_id":"message","message_nonce":"nonce","#,
            r#""signing_sequence_namespace_ref":"namespace","signing_record_sequence":"1","#,
            r#""signature_profile_id":"profile","key_id_ref":"key","key_version":"1","#,
            r#""adapter_instance_ref":"adapter-instance","runtime_session_ref":"runtime-session","#,
            r#""delivery_id":"delivery","delivery_attempt_id":"attempt","#,
            r#""inference_request_id":"inference","final_request_boundary_id":"boundary","#,
            r#""adapter_capability_epoch":"1","evidence_kind":"APPLIED_CONTEXT_OBSERVED","#,
            r#""evidence_tier":"TIER_2","adapter_ref":"adapter","runtime_instance_ref":"runtime","#,
            r#""context_id":"context","context_version":"v1","materialized_context_version":"v1","#,
            r#""final_request_boundary_type":"final","managed_region_id":"region","#,
            r#""managed_region_revision":"1","#,
            r#""managed_region_inventory_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","#,
            r#""managed_region_coverage":"PARTIAL","#,
            r#""managed_region_digest":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","#,
            r#""digest_profile":"p0","evidence_issuer_ref":"evidence-issuer","#,
            r#""evidence_schema_version":"1.0.0","submission_observed_at":"2026-01-01T12:30:45Z","#,
            r#""correlation_ref":"correlation","causation_ref":"causation","audit_ref":"audit","#,
            r#""c_submit_outcome_ref":"submit","c_outcome_record_ref":"record","#,
            r#""c_outcome_record_sequence":"2","#,
            r#""c_outcome_payload_digest":"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc","#,
            r#""payload_digest":"1554fe033d057e297281fee1f748b70cd20d2e2bdee7e92d52621bfe7d79a478","#,
            r#""signature":"signature","integrity_proof_ref":"proof"}"#
        );

        fn tool_call(id: u64, tool: &str, evidence: &str) -> String {
            format!(
                r#"{{"jsonrpc":"2.0","id":{id},"method":"tools/call","params":{{"name":"{tool}","arguments":{{"evidence":{evidence}}}}}}}"#
            )
        }

        for (body, expected) in cases {
            assert_eq!(
                handle_request_body_with_policy(&body, DEFAULT_REQUEST_DEADLINE_MS, false),
                expected,
                "request body: {}",
                String::from_utf8_lossy(&body)
            );
        }
    }
}

#[cfg(test)]
mod validate_bmcp_message_tests {
    use super::*;
    use serde_json::{json, Value};

    const VALID_EVIDENCE: &str = concat!(
        r#"{"schema_artifact_revision":"1.0.0","#,
        r#""message_type":"APPLIED_DELIVERY_EVIDENCE_RECORDED","#,
        r#""issuer_ref":"issuer","sender_authority_ref":"authority","#,
        r#""sender_subject_ref":"subject","audience":"audience","#,
        r#""message_id":"message","message_nonce":"nonce","#,
        r#""signing_sequence_namespace_ref":"namespace","signing_record_sequence":"1","#,
        r#""signature_profile_id":"profile","key_id_ref":"key","key_version":"1","#,
        r#""adapter_instance_ref":"adapter-instance","runtime_session_ref":"runtime-session","#,
        r#""delivery_id":"delivery","delivery_attempt_id":"attempt","#,
        r#""inference_request_id":"inference","final_request_boundary_id":"boundary","#,
        r#""adapter_capability_epoch":"1","evidence_kind":"APPLIED_CONTEXT_OBSERVED","#,
        r#""evidence_tier":"TIER_2","adapter_ref":"adapter","runtime_instance_ref":"runtime","#,
        r#""context_id":"context","context_version":"v1","materialized_context_version":"v1","#,
        r#""final_request_boundary_type":"final","managed_region_id":"region","#,
        r#""managed_region_revision":"1","#,
        r#""managed_region_inventory_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","#,
        r#""managed_region_coverage":"PARTIAL","#,
        r#""managed_region_digest":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","#,
        r#""digest_profile":"p0","evidence_issuer_ref":"evidence-issuer","#,
        r#""evidence_schema_version":"1.0.0","submission_observed_at":"2026-01-01T12:30:45Z","#,
        r#""correlation_ref":"correlation","causation_ref":"causation","audit_ref":"audit","#,
        r#""c_submit_outcome_ref":"submit","c_outcome_record_ref":"record","#,
        r#""c_outcome_record_sequence":"2","#,
        r#""c_outcome_payload_digest":"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc","#,
        r#""payload_digest":"1554fe033d057e297281fee1f748b70cd20d2e2bdee7e92d52621bfe7d79a478","#,
        r#""signature":"signature","integrity_proof_ref":"proof"}"#
    );

    const VALID_UNIFIED: &str = include_str!(
        "../../../08-bmcp-protocol/tests/conformance/unified_1_2_17/fixtures/valid/coc_recovery_cutoff_batch.json"
    );

    fn responded(body: &str) -> String {
        match handle_request_body(body.as_bytes()) {
            RequestOutcome::Responded { body } => body,
            other => panic!("expected response, got {other:?}"),
        }
    }

    fn response_json(body: &str) -> Value {
        serde_json::from_str(body).expect("response must be JSON")
    }

    fn tool_payload(response: &Value) -> Value {
        serde_json::from_str(
            response["result"]["content"][0]["text"]
                .as_str()
                .expect("tool response must contain text"),
        )
        .expect("tool text must contain JSON")
    }

    fn message_call(id: u64, raw_message: &str) -> String {
        format!(
            r#"{{"jsonrpc":"2.0","id":{id},"method":"tools/call","params":{{"name":"validate_bmcp_message","arguments":{{"message":{raw_message}}}}}}}"#
        )
    }

    fn assert_success(raw_message: &str, message_type: &str, state: &str) {
        let body = responded(&message_call(100, raw_message));
        let response = response_json(&body);
        assert!(response.get("error").is_none(), "{response}");
        assert_eq!(response["result"]["isError"], false);
        let payload = tool_payload(&response);
        assert_eq!(
            payload,
            json!({
                "valid": true,
                "message_type": message_type,
                "validation_state": state
            })
        );
    }

    fn assert_failure(raw_message: &str, message_type: Option<&str>, error_name: &str) {
        let body = responded(&message_call(101, raw_message));
        let response = response_json(&body);
        assert!(
            response.get("error").is_none(),
            "must be an MCP tool result, not a JSON-RPC error: {response}"
        );
        assert_eq!(response["result"]["isError"], true);
        let payload = tool_payload(&response);
        assert_eq!(payload["valid"], false);
        match message_type {
            Some(expected) => assert_eq!(payload["message_type"], expected),
            None => assert!(payload["message_type"].is_null()),
        }
        assert_eq!(
            payload.as_object().expect("payload object").len(),
            3,
            "failure envelope must contain exactly valid, message_type, and error"
        );
        assert!(
            payload["error"]
                .as_str()
                .is_some_and(|error| error.contains(error_name)),
            "expected {error_name} in {payload}"
        );
    }

    fn storage_receipt_message() -> String {
        let digest = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
        serde_json::to_string(&json!({
            "schema_id": "bmcp.storage-prepared-participant-proof",
            "schema_version": "1.0.0",
            "message_type": "Storage.PreparedParticipantReceipt",
            "message_id": "message-id",
            "message_nonce": "message-nonce",
            "signature_envelope": {
                "payload_type": "Storage.PreparedParticipantReceipt",
                "schema_version": "1.0.0",
                "issuer_principal_ref": "issuer",
                "subject_ref": "subject",
                "owner_authority_ref": "owner",
                "audience_ref": "audience",
                "target_environment_ref": "environment",
                "purpose": "prepared receipt",
                "key_id": "key",
                "key_version": "1",
                "algorithm_profile_ref": "algorithm",
                "canonicalization_profile_ref": "canonicalization",
                "digest_profile_ref": "digest",
                "issued_at": "2026-01-01T00:00:00Z",
                "trust_status_evidence_ref": "trust",
                "payload_digest": digest,
                "signature": "signature"
            },
            "payload": {
                "prepared_participant_ref": "participant",
                "prepared_transaction_gid": "gid_1",
                "postgresql_native_xid": 0,
                "canonical_authority_db_ref": "database",
                "database_incarnation_ref": "incarnation",
                "postgresql_system_identifier": "12345",
                "postgresql_database_oid": "123",
                "original_prepare_timeline": 1,
                "original_prepare_lsn": "0/1",
                "publication_operation_id": "publication",
                "request_digest": digest,
                "participant_tuple_digest": digest,
                "owner_boundary_ref": "boundary",
                "causal_order_domain_ref": "causal-domain",
                "policy_domain_ref": "policy-domain",
                "coc_prepare_intent_position": "position",
                "coc_prepare_intent_digest": digest,
                "prepare_attempt_ref": "attempt",
                "prepare_attempt_generation": 1,
                "participant_ledger_ref": "ledger",
                "participant_ledger_version": 1,
                "prepared_state": "PREPARED",
                "prepared_observation_source": "AUTHORITATIVE_WRITABLE_PRIMARY_READBACK",
                "prepared_observed_at": "2026-01-01T00:00:00Z"
            }
        }))
        .expect("storage receipt fixture must serialize")
    }

    #[test]
    fn tools_list_contains_validate_bmcp_message() {
        let response = response_json(&responded(
            r#"{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}"#,
        ));
        let tools = response["result"]["tools"]
            .as_array()
            .expect("tools must be an array");
        assert_eq!(tools.len(), 4);

        assert_eq!(tools[0]["name"], VALIDATE_TOOL);
        assert_eq!(tools[0]["description"], "Parse and validate an AppliedDeliveryEvidence record; returns validity and its p0 digest.");
        assert_eq!(
            tools[0]["inputSchema"],
            json!({
                "type":"object",
                "properties":{"evidence":{"type":"object"}},
                "required":["evidence"]
            })
        );

        assert_eq!(tools[1]["name"], DIGEST_TOOL);
        assert_eq!(
            tools[1]["description"],
            "Compute the p0 digest of a valid AppliedDeliveryEvidence record."
        );
        assert_eq!(tools[1]["inputSchema"], tools[0]["inputSchema"]);

        assert_eq!(tools[2]["name"], UNIFIED_ENVELOPE_TOOL);
        assert_eq!(
            tools[2]["description"],
            "Validate a unified 1.2.17 protocol envelope."
        );
        assert_eq!(
            tools[2]["inputSchema"],
            json!({
                "type":"object",
                "properties":{"envelope":{"type":"object"}},
                "required":["envelope"]
            })
        );

        assert_eq!(tools[3]["name"], VALIDATE_BMCP_MESSAGE_TOOL);
        assert_eq!(
            tools[3]["inputSchema"],
            json!({
                "type":"object",
                "properties":{"message":{"type":"object"}},
                "required":["message"]
            })
        );
    }

    #[test]
    fn validate_bmcp_message_reports_semantically_validated_unified_type() {
        assert_success(
            VALID_UNIFIED,
            "COC_RECOVERY_CUTOFF_BATCH",
            "semantically_validated",
        );
    }

    #[test]
    fn validate_bmcp_message_reports_semantically_validated_applied_delivery_evidence() {
        assert_success(
            VALID_EVIDENCE,
            "APPLIED_DELIVERY_EVIDENCE_RECORDED",
            "semantically_validated",
        );
    }

    #[test]
    fn validate_bmcp_message_reports_structurally_parsed_storage_receipt() {
        let message = storage_receipt_message();
        assert_success(
            &message,
            "Storage.PreparedParticipantReceipt",
            "structurally_parsed",
        );
    }

    #[test]
    fn validate_bmcp_message_reports_root_only_coc_participant_manifest() {
        assert_success(
            r#"{"message_type":"COC_PARTICIPANT_MANIFEST"}"#,
            "COC_PARTICIPANT_MANIFEST",
            "root_discriminator_only",
        );
    }

    #[test]
    fn validate_bmcp_message_reports_root_only_i_jf10_terminal_decision_observed() {
        assert_success(
            r#"{"message_type":"I_JF10_TERMINAL_DECISION_OBSERVED"}"#,
            "I_JF10_TERMINAL_DECISION_OBSERVED",
            "root_discriminator_only",
        );
    }

    #[test]
    fn validate_bmcp_message_reports_root_only_owner_admission_entry() {
        assert_success(
            r#"{"message_type":"OWNER_ADMISSION_ENTRY"}"#,
            "OWNER_ADMISSION_ENTRY",
            "root_discriminator_only",
        );
    }

    #[test]
    fn validate_bmcp_message_reports_root_only_owner_admission_snapshot_attestation() {
        assert_success(
            r#"{"message_type":"OWNER_ADMISSION_SNAPSHOT_ATTESTATION"}"#,
            "OWNER_ADMISSION_SNAPSHOT_ATTESTATION",
            "root_discriminator_only",
        );
    }

    #[test]
    fn validate_bmcp_message_reports_root_only_owner_gate_release_attestation() {
        assert_success(
            r#"{"message_type":"OWNER_GATE_RELEASE_ATTESTATION"}"#,
            "OWNER_GATE_RELEASE_ATTESTATION",
            "root_discriminator_only",
        );
    }

    #[test]
    fn validate_bmcp_message_reports_root_only_recovery_cutoff_batch() {
        assert_success(
            r#"{"message_type":"RECOVERY_CUTOFF_BATCH"}"#,
            "RECOVERY_CUTOFF_BATCH",
            "root_discriminator_only",
        );
    }

    #[test]
    fn validate_bmcp_message_reports_root_only_recovery_join_proof() {
        assert_success(
            r#"{"message_type":"RECOVERY_JOIN_PROOF"}"#,
            "RECOVERY_JOIN_PROOF",
            "root_discriminator_only",
        );
    }

    #[test]
    fn validate_bmcp_message_reports_root_only_storage_jf10_participant_resolved() {
        assert_success(
            r#"{"message_type":"STORAGE_JF10_PARTICIPANT_RESOLVED"}"#,
            "STORAGE_JF10_PARTICIPANT_RESOLVED",
            "root_discriminator_only",
        );
    }

    #[test]
    fn validate_bmcp_message_reports_root_only_storage_resolution_proof() {
        assert_success(
            r#"{"message_type":"Storage.StorageResolutionProof"}"#,
            "Storage.StorageResolutionProof",
            "root_discriminator_only",
        );
    }

    #[test]
    fn validate_bmcp_message_rejects_missing_message_type() {
        assert_failure(r#"{"other":true}"#, None, "MissingMessageType");
    }

    #[test]
    fn validate_bmcp_message_rejects_non_string_message_type() {
        assert_failure(r#"{"message_type":7}"#, None, "MessageTypeNotString");
    }

    #[test]
    fn validate_bmcp_message_rejects_unknown_message_type() {
        assert_failure(
            r#"{"message_type":"AIMB_UNKNOWN_TEST_TYPE"}"#,
            Some("AIMB_UNKNOWN_TEST_TYPE"),
            "UnknownMessageType",
        );
    }

    #[test]
    fn validate_bmcp_message_rejects_known_type_with_invalid_body() {
        assert_failure(
            r#"{"message_type":"APPLIED_DELIVERY_EVIDENCE_RECORDED"}"#,
            Some("APPLIED_DELIVERY_EVIDENCE_RECORDED"),
            "InvalidEvidence",
        );
    }

    #[test]
    fn validate_bmcp_message_rejects_invalid_json() {
        // The outer request parser accepts this JSON number lexically, while
        // strict_json rejects its out-of-range integer representation.
        assert_failure(
            r#"{"message_type":"COC_PARTICIPANT_MANIFEST","oversized":18446744073709551616}"#,
            None,
            "InvalidJson",
        );
    }

    #[test]
    fn validate_bmcp_message_rejects_duplicate_message_keys() {
        assert_failure(
            r#"{"message_type":"COC_PARTICIPANT_MANIFEST","message_type":"OWNER_ADMISSION_ENTRY"}"#,
            None,
            "InvalidJson",
        );
    }

    #[test]
    fn validate_bmcp_message_rejects_non_object_root() {
        assert_failure("[]", None, "RootNotObject");
    }
}
