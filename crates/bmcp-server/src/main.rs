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
    let mut memory_db: Option<String> = None;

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
            "--memory-db" => {
                let value = args.next().ok_or("--memory-db requires a database path")?;
                if value.trim().is_empty() {
                    return Err("--memory-db requires a non-empty database path".into());
                }
                memory_db = Some(value);
            }
            "--help" | "-h" => {
                println!(
                    "Usage: bmcp-server [--bind ADDRESS] \
                     [--max-concurrency N] [--request-deadline-ms MS] [--memory-db PATH]"
                );
                return Ok(());
            }
            other => {
                return Err(format!("unknown argument: {other}").into());
            }
        }
    }

    if let Some(db_path) = memory_db {
        return Err(format!(
            "refusing to start with --memory-db {db_path}: CLI has no configured production \
             TransportAuthenticator or dual-partition VerifiedIndexAuthority (fail-closed)"
        )
        .into());
    }

    let mut config = ServerConfig::new(bind);

    if let Some(value) = max_concurrency {
        config = config.with_max_concurrency(value);
    }

    if let Some(value) = request_deadline_ms {
        config = config.with_request_deadline_ms(value);
    }

    // Only the exact value "1" enables the catalog integrity policy.
    let enforce_tools_list_hash = env::var("BMCP_TOOLS_LIST_HASH_ENFORCE")
        .map(|value| value == "1")
        .unwrap_or(false);

    // Do not print readiness until start() has successfully bound the socket
    // and started the accept loop.
    let server =
        RunningServer::start_with_tools_list_hash_enforcement(config, enforce_tools_list_hash)?;
    println!("listening on {}", server.local_addr());

    // Keep the server alive until the process receives termination.
    // The OS closes the listener and process-owned sockets on process exit.
    loop {
        std::thread::park();
    }
}
