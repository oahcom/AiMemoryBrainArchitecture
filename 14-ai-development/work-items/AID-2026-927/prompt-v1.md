# 角色

你是仓库 `oahcom/AiMemoryBrainArchitecture` 的架构裁决与实现产出会话（AIMB 收敛项目，Lane H「R12 MCP 安全切片」）。执行方（操作员）只做机械落盘、编译、跑测试；**不自行改写你的产出**。你给的设计和代码就是最终版本；你给错了，操作员回投让你改。

# 本轮目标（只做裁决，不写实现代码）

R12 研究卡（§3.5 威胁表、§5.5 切片表，原文附在本提示词末尾）列出 6 条「契约冻结期可做切片」，全部是行为改变、各带开关。总则：**「不改 API 形状」不等于「可以无条件合入」**；凡行为改变项必须有默认安全的开关、开关关闭时行为与今日逐字一致、以及一条可验证的回滚演练。

任务：从这 6 条里判定**哪 1~2 条可以最先做**。判据（硬性，按优先级）：

1. 不触 `crates/` 公共 API 签名（允许：加 wrapper 函数、加二进制 CLI 参数、加 crate 内部函数/模块；不允许：改既有 `pub fn`/`pub struct`/`pub enum` 的签名或字段）。
2. 可被单测证明：**开关关闭 = 行为与改动前逐字一致**；**开关开启 = 拦得住**（负例）。
3. 不引入新依赖（`Cargo.toml` 不得加任何 crate；dev-dependencies 现只有 `serde_json`）。
4. 默认关闭时行为与今日逐字一致，且你能写出可执行的证明方式（不是断言）。

# 硬约束（违反即作废）

- 不得凭研究卡措辞设计；**每一条判断都要引你实际读到的代码位置（`文件:行`）**。研究卡的引用行号可能与 HEAD 有偏差，以本提示词附的原文为准。
- 不得声称整体安全。必须逐条写明「本条不覆盖哪些威胁向量（V1~V6）」。
- 不得改 `crates/` 既有公共 API 签名；不得新增依赖；不得改 CI/工作流；不得动 baseline。
- 不许提「建议先做调研/需要更多信息」；缺信息就用本提示词给的代码事实推断，或明确写出你的假设。

# 仓库与执行环境事实（你输出时按此对齐）

- `crates/bmcp-server` 是**手写极简 MCP 服务器**：裸 TCP accept loop → 单行 JSON-RPC → 字符串拼接响应。没有 serde 依赖（只有 dev-dependency `serde_json`），没有日志框架，没有 `env` 读取（除 `main.rs` 的 `env::args`），没有 auth/principal/scope 任何代码。
- 现有测试直接用 `bmcp_server::handle_request_body(&[u8]) -> RequestOutcome` 做黑盒断言，用 `serde_json::Value` 解析响应；`RequestOutcome` 有 `Responded{body} / Unknown{reason} / Rejected{reason}` 三种。
- 编译命令（Windows PowerShell，WinLibs 前置已由操作员设置）：
  `cargo test -p bmcp-server`、`cargo fmt --all -- --check`、`cargo clippy -p bmcp-server --all-targets -- -D warnings`。
- edition 2021，无 `rust-toolchain.toml`，无 `rustfmt.toml`/`clippy.toml`。仓库代码风格：注释解释「为什么」，不解释「是什么」；禁止无意义防御性代码；`ponytail:` 前缀标注刻意的简化及其上限。
- 证据目录：`14-ai-development/work-items/AID-2026-927/`（本任务不认领该 ID，故 `id_status` 必须写 `UNCLAIMED`）。仓库既有 AID 目录的结构是 `manifest.yaml` + `prompt-v1.md` + `session-evidence.md`。
- `crates/memory-compiler`、`crates/memory-context` 的事实（供你判断另外 4 条的落点可行性）：
  - `memory-compiler/src/lib.rs:68-80`：`Provenance` 是**纯结构体**，字段全是 `source_event_id/source_payload_digest/.../stage_name/attempt_generation`，没有任何内容可信度或签名主体字段。
  - `memory-compiler/src/admission.rs:222-239`：`PublicationGateRequest` 已含 `permission_epoch`、`scope_refs`、`request_digest`，是发布闸口的唯一入口结构。
  - `memory-context/src/lib.rs:118-132`：`ContextEntry` 只有 `epistemic_qualifiers: Vec<String>`（自由字符串），没有 tenant/namespace 字段；全文件生产代码里 **`namespace` 零命中**，`namespace_key` 只出现在 `ScopeRef` 的测试夹具里（`:2484`、`:2772`、`:3705`、`:4079`、`:4341`）。
  - `rg -n "audit" crates/bmcp-server/src` → 零命中（只有 `bmcp-protocol` 的 evidence 字段叫 `audit_ref`，与本切片无关）。

# 输出格式（严格执行；缺一节即视为失败）

## 1. 裁决
一行：选中的切片编号与开关名（1~2 条）。

## 2. 判据对照表
Markdown 表，列：切片 | 是否触公共 API 签名（引 `文件:行` 证据）| 关闭时行为等价性如何证明（可执行的测试断言）| 开启时拦截如何证明（负例输入→期望输出）| 是否需新依赖。

## 3. 未选中的切片：为什么
逐条一段（每条 ≤3 句），必须基于代码事实（`文件:行`），不是复述研究卡。

## 4. 选中项设计（每条一节）
- 开关名与读取点：环境变量还是 CLI flag；在哪一行读取；非法值/空值如何处理（必须默认关闭且不报错，保持今日行为）。
- 代码落点：新增/修改的函数名与精确插入位置（相对现有函数，例如「在 `handle_request_body_with_deadline` 内、`match method.as_str()` 之前」）；新增函数是否 `pub`（若 `pub`，说明为什么必须 `pub`——例如集成测试无法触达私有函数）。
- 开关开启时的确切响应：完整 JSON-RPC 字符串（含 `id` 占位、错误 code、message 文本）；说明这是 `Responded` 还是 `Rejected`，以及为什么这样选。
- 逐字等价性的**机制**说明：为什么关闭时代码路径与今天完全一致（不是「逻辑上应该一样」，而是「关闭时走的是同一条语句/同一个函数，没有新增任何写操作、没有新增分配影响输出」）。
- 测试清单：测试文件名 + 每个 `#[test]` 函数名 + 该测试断言什么（关闭等价性 ≥1 条，开启拦截 ≥1 条；若涉及进程级 CLI flag，说明如何在不 spawn 进程的前提下测试，或明确必须 spawn 并说明为什么可接受）。
- 本条**不覆盖**的威胁向量：逐条列 V1~V6 中相关项，一句话说明为什么覆盖不到。
- 回归/回滚演练：一条可执行命令或一组步骤，证明关掉开关后行为回到今天。

## 5. 证据文件大纲
`manifest.yaml` 的字段取值（对齐 AID-2026-907 的既有字段集合，`status`、`id_status`、`risk`、`scope.in_scope`、`scope.out_of_scope`、`evidence[]`），以及 `session-evidence.md` 的章节骨架（只给标题与每节要写什么，不写正文）。

## 6. 下一步请求
明确列出你下一轮需要的材料（例如：Cargo.lock 片段、某文件的完整内容、某测试的完整内容），一次列全，不要分多轮要。

---

# 附：代码事实原文

## A. `crates/bmcp-server/src/lib.rs`（全文，940 行）

```rust
use std::fmt;
use std::io::{self, Read};
use std::net::{SocketAddr, TcpListener, TcpStream};
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
use std::sync::Arc;
use std::thread::{self, JoinHandle};
use std::time::Duration;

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
        let listener = TcpListener::bind(&config.bind_addr).map_err(|source| StartError::Bind {
            addr: config.bind_addr.clone(),
            source,
        })?;

        let local_addr = listener.local_addr().map_err(StartError::Io)?;
        listener.set_nonblocking(true).map_err(StartError::Io)?;

        let shutdown = Arc::new(AtomicBool::new(false));
        let thread_shutdown = Arc::clone(&shutdown);

        // A zero concurrency limit would otherwise prevent every connection
        // from being accepted. Treat it as a single worker.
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
                );
            })
            .map_err(StartError::Io)?;

        // The listener has been bound and the accept loop has been started.
        // Callers may safely use local_addr() after this point.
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

                // Windows accepted sockets inherit the listener's nonblocking
                // mode. The listener must stay nonblocking for this accept
                // loop, but client sockets must be blocking or the configured
                // read/write timeouts below never take effect.
                //
                // ponytail: Linux does not inherit O_NONBLOCK on accept, so
                // this is a no-op there; it is unconditional to keep the two
                // platforms on one code path.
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
                        handle_connection(stream, worker_deadline_ms);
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

    // Shutdown drains all accepted connections before the accept thread exits.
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

fn handle_connection(mut stream: TcpStream, request_deadline_ms: u64) {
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

        // A socket read timeout does not guarantee that read returns before
        // the absolute deadline: the thread may be descheduled after data
        // becomes available. Recheck here so a complete buffered request
        // cannot be dispatched after the connection deadline.
        //
        // This is a real race, not defensive filler, but it has no stable
        // black-box trigger: it needs the thread to be descheduled between
        // set_read_timeout and read. Verified by mutation that no test covers
        // it; documented rather than papered over with a flaky sleep test.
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

    let outcome = handle_request_body_with_deadline(&body, request_deadline_ms);

    if let RequestOutcome::Responded { body } = outcome {
        // Response writing uses the same absolute connection deadline as
        // accept/read and request processing. Every underlying write and
        // flush recomputes its remaining budget inside the write helper.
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

    match method.as_str() {
        "initialize" => RequestOutcome::Responded {
            body: format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":{id},\"result\":{{\"protocolVersion\":\"2024-11-05\",\"capabilities\":{{\"tools\":{{\"listChanged\":false}}}},\"serverInfo\":{{\"name\":\"bmcp-server\",\"version\":\"0.1.0\"}}}}}}"
            ),
        },
        "tools/list" => RequestOutcome::Responded {
            body: format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":{id},\"result\":{{\"tools\":[{}]}}}}",
                tools_catalog()
            ),
        },
        "tools/call" => handle_tool_call(&id, request.params_range.map(|(s, e)| &body[s..e])),
        _ => RequestOutcome::Responded {
            body: format!(
                "{{\"jsonrpc\":\"2.0\",\"id\":{id},\"error\":{{\"code\":-32601,\"message\":\"Method not found\"}}}}"
            ),
        },
    }
}

const VALIDATE_TOOL: &str = "validate_applied_delivery_evidence";
const DIGEST_TOOL: &str = "digest_applied_delivery_evidence";

const EVIDENCE_INPUT_SCHEMA: &str =
    r#"{"type":"object","properties":{"evidence":{"type":"object"}},"required":["evidence"]}"#;

fn tools_catalog() -> String {
    format!(
        concat!(
            r#"{{"name":"{}","description":"Parse and validate an AppliedDeliveryEvidence record; returns validity and its p0 digest.","inputSchema":{}}}"#,
            ",{{\"name\":\"{}\",\"description\":\"Compute the p0 digest of a valid AppliedDeliveryEvidence record.\",\"inputSchema\":{}}}"
        ),
        VALIDATE_TOOL, EVIDENCE_INPUT_SCHEMA, DIGEST_TOOL, EVIDENCE_INPUT_SCHEMA
    )
}

fn handle_tool_call(id: &str, params: Option<&[u8]>) -> RequestOutcome {
    let params = match params {
        Some(params) => params,
        None => return invalid_params(id, "tools/call requires params"),
    };

    let name = match object_value(params, "name").and_then(json_string) {
        Some(name) => name,
        None => return invalid_params(id, "tools/call requires a string name"),
    };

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

    // tool_result performs the separate outer-envelope escaping for the text
    // content block. The description above is escaped only for the inner JSON.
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

```

## B. `crates/bmcp-server/src/main.rs`（全文）

```rust
use bmcp_server::{RunningServer, ServerConfig};
use std::env;
use std::process;

fn main() {
    if let Err(error) = run() {
        eprintln!("bmcp-server: {error}");
        process::exit(1);
    }
}

fn run() -> Result<(), Box<dyn std::error::Error>> {
    let mut bind = "127.0.0.1:0".to_owned();
    let mut max_concurrency = None;
    let mut request_deadline_ms = None;

    let mut args = env::args().skip(1);

    while let Some(argument) = args.next() {
        match argument.as_str() {
            "--bind" => {
                bind = args.next().ok_or("--bind requires an address")?;
            }
            "--max-concurrency" => {
                let value = args.next().ok_or("--max-concurrency requires an integer")?;
                max_concurrency = Some(value.parse::<usize>()?);
            }
            "--request-deadline-ms" => {
                let value = args
                    .next()
                    .ok_or("--request-deadline-ms requires an integer")?;
                request_deadline_ms = Some(value.parse::<u64>()?);
            }
            "--help" | "-h" => {
                println!(
                    "Usage: bmcp-server [--bind ADDRESS] \
                     [--max-concurrency N] [--request-deadline-ms MS]"
                );
                return Ok(());
            }
            other => {
                return Err(format!("unknown argument: {other}").into());
            }
        }
    }

    let mut config = ServerConfig::new(bind);

    if let Some(value) = max_concurrency {
        config = config.with_max_concurrency(value);
    }

    if let Some(value) = request_deadline_ms {
        config = config.with_request_deadline_ms(value);
    }

    // Do not print readiness until start() has successfully bound the socket
    // and started the accept loop.
    let server = RunningServer::start(config)?;
    println!("listening on {}", server.local_addr());

    // Keep the server alive until the process receives termination.
    // The OS closes the listener and process-owned sockets on process exit.
    loop {
        std::thread::park();
    }
}

```

## C. `crates/bmcp-server/Cargo.toml`

```toml
[package]
name = "bmcp-server"
version = "0.1.0"
edition = "2021"
license = "UNLICENSED"
publish = false

[dependencies]
bmcp-protocol = { path = "../bmcp-protocol" }

[dev-dependencies]
serde_json = "1"

```

## D. `crates/bmcp-server/tests/tool_dispatch.rs`（前 122 行，测试风格基线）

```rust
use bmcp_server::{handle_request_body, RequestOutcome};
use serde_json::Value;

/// A semantically valid `AppliedDeliveryEvidence` record, taken from
/// `bmcp-protocol`'s `valid_value()` fixture with `payload_digest` filled in.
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

fn is_hex64(value: &str) -> bool {
    value.len() == 64
        && value
            .bytes()
            .all(|byte| byte.is_ascii_digit() || (b'a'..=b'f').contains(&byte))
}

fn responded(body: &str) -> String {
    match handle_request_body(body.as_bytes()) {
        RequestOutcome::Responded { body } => body,
        other => panic!("expected Responded, got: {other:?}"),
    }
}

fn tool_call(id: u64, tool: &str, evidence: &str) -> String {
    format!(
        r#"{{"jsonrpc":"2.0","id":{id},"method":"tools/call","params":{{"name":"{tool}","arguments":{{"evidence":{evidence}}}}}}}"#
    )
}

fn response_json(body: &str) -> Value {
    serde_json::from_str(body)
        .unwrap_or_else(|error| panic!("response is not valid JSON ({error}): {body}"))
}

fn tool_result_json(body: &str) -> Value {
    let response = response_json(body);

    assert!(
        response.get("error").is_none(),
        "expected a tool result, got a JSON-RPC error: {response}"
    );

    assert_eq!(
        response["result"]["content"][0]["type"], "text",
        "tool result must contain a text content block: {response}"
    );

    assert!(
        response["result"]["isError"].is_boolean(),
        "result.isError must be a JSON boolean: {response}"
    );

    response
}

fn tool_payload(response: &Value) -> Value {
    let text = response["result"]["content"][0]["text"]
        .as_str()
        .expect("content[0].text must be a string");

    serde_json::from_str(text)
        .unwrap_or_else(|error| panic!("tool text is not valid inner JSON ({error}): {text:?}"))
}

#[test]
fn tools_list_exposes_validate_and_digest() {
    let body = responded(r#"{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}"#);

    assert!(body.contains("\"name\":\"validate_applied_delivery_evidence\""));
    assert!(body.contains("\"name\":\"digest_applied_delivery_evidence\""));
    assert!(body.contains("\"inputSchema\":{\"type\":\"object\",\"properties\":{\"evidence\":{\"type\":\"object\"}},\"required\":[\"evidence\"]}"));
    assert_eq!(
        body.matches("\"name\":\"").count(),
        2,
        "tools/list should describe exactly two tools: {body}"
    );
}

#[test]
fn validate_tool_accepts_valid_evidence() {
    let body = responded(&tool_call(
        2,
        "validate_applied_delivery_evidence",
        VALID_EVIDENCE,
    ));
    let response = tool_result_json(&body);
    let payload = tool_payload(&response);

    assert_eq!(response["result"]["isError"], false);
    assert_eq!(payload["valid"], true);

    let digest = payload["digest"]
        .as_str()
        .expect("valid validate payload must contain a string digest");

    assert!(is_hex64(digest), "digest is not 64 hex chars: {digest}");
}
```

## E. R12 研究卡 §3.5 威胁模型表（原文）

## 3.5 威胁模型表

| 攻击向量 | 触发面（函数:行） | 当前控制（有/无） | 缺口 | 建议控制（落到具体字段/消息/校验点） | 依赖哪条未决问题 |
|---|---|---|---|---|---|
| V1 无认证直调 `tools/call` | `handle_tool_call:370-412` | 无 | 本地任意进程可调用 | 传输层绑定 `principal`、`audience`；调用前校验身份 | U1 |
| V2 伪造 provenance 的合法写入 | `validate_edit_entry:819-844`；`parse_and_validate:1572-1579` | 有结构校验；无真实性校验 | 字段合法不代表来源真实 | provenance 增加签名主体、来源证明；写入校验签名及信任级别 | U3 |
| V3 工具结果/文档/URL 入记忆后回灌 | `assert_region_isolation:353-373` | 有区域隔离 | 区域隔离不等于指令语义隔离 | 标记 `untrusted_content`；编译时剥离指令能力，不得进入可信 context | U4 |
| V4 `tools/list` 漂移使按名审批失效 | 工具清单定义及 `lib.rs:360-368` | 有固定工具暴露 | 无清单完整性绑定 | 对规范化 `tools/list` 清单计算哈希；审批绑定哈希而非工具名 | U1 |
| V5 跨 namespace 聚合检索 | `validate_capability:645-733`；`assert_region_isolation:353-373` | 有 capability/区域校验 | 未证明检索聚合强制绑定 tenant/namespace | capability 绑定 `tenant_id`、`namespace_id`；聚合前逐项校验 | U2 |
| V6 重放/幂等键伪造 | `message_nonce` 字段定义（P9）；幂等/回放检查点 HIR-01..15（DOCUMENTED_ONLY，P12） | 有幂等/回放契约记录 | 检查点仅文档化，未证明所有入口执行唯一性约束 | `message_nonce` 唯一约束；绑定 principal、operation、namespace，拒绝重复消费 | U2 |

注：U1~U4 对应第 6 节第 1~4 条。



## F. R12 研究卡 §5.5 契约冻结期可做的切片（原文）

## 5.5 契约冻结期可做的切片（不动公共契约）

| 切片 | 落点（层/文件） | API 形状（不变/变） | 行为（不变/变） | 是否需要开关与回滚路径（是/否 + 开关名） | 前置条件 | 验证方式 |
|---|---|---|---|---|---|---|
| 传输层 principal 绑定 | bmcp-server transport wrapper | 形状不变 | 行为变 | 是：`BMCP_BIND_PRINCIPAL`；关：与今日逐字一致 | 明确本地进程身份来源 | 无身份请求被拒；有效身份可调用；关闭开关后行为逐字比对 |
| 审计日志（只记不拦） | bmcp-server 日志层 | 形状不变 | 行为变（新增日志） | 是：`BMCP_AUDIT_LOG`；关：与今日逐字一致 | 定义事件字段及脱敏规则 | 检查调用、拒绝及 principal 关联日志；关闭后比对原日志行为 |
| 只读开关默认关 | bmcp-server 二进制参数 | 形状不变 | 行为变（默认值变化，既有调用方可能失败） | 是：`--bmcp-readonly`；关：与今日逐字一致 | 明确默认值及参数优先级 | 默认拒绝写入；关闭开关后对既有调用回归 |
| `tools/list` 清单哈希固定 | bmcp-server 工具注册层 | 形状不变 | 行为变（清单变更时拒绝未审批版本） | 是：`BMCP_TOOLS_LIST_HASH_ENFORCE`；关：与今日逐字一致 | 定义规范化排序及哈希算法 | 工具增删改导致哈希变化；关闭后清单行为逐字比对 |
| 写入拒绝无 provenance 记录 | memory-compiler admission | 形状不变 | 行为变（拒绝策略变化，拦住既有合法路径） | 是：`BMCP_REQUIRE_PROVENANCE`；关：与今日逐字一致 | 现有写入入口可统一调用 admission | 缺 provenance 样本被拒；合法样本通过；关闭后旧路径回归 |
| 拒绝跨 namespace 聚合的读侧过滤 | memory-context 检索 wrapper | 形状不变 | 行为变（结果集变化，调用方可能依赖原行为） | 是：`BMCP_STRICT_NAMESPACE_FILTER`；关：与今日逐字一致 | 调用侧可取得授权 namespace | 构造跨 namespace 结果并验证被过滤；关闭后结果集逐字比对 |

**「不改 API 形状」不等于「可以无条件合入」；凡行为改变项，必须先有默认安全的开关、开关关闭时行为与今日逐字一致、以及一条可验证的回滚演练。**


