use crate::Input;
use agent_integration::{ContextDeliveryAdapter, FileContextDeliveryAdapter};
use memory_event_store_sqlite::{PayloadEventStoreExt, SqliteEventStore};
use memory_storage_sqlite::SqliteMemoryStorage;
use memory_store::MemoryStore;
use serde_json::{json, Value};
use std::{
    fs,
    path::{Path, PathBuf},
    time::{SystemTime, UNIX_EPOCH},
};

const FIXTURE: &str = include_str!("../fixtures/event.json");

fn unique(label: &str) -> PathBuf {
    let n = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap()
        .as_nanos();
    std::env::temp_dir().join(format!("brain-e2e-{label}-{}-{n}", std::process::id()))
}

fn remove(path: &Path) {
    let _ = fs::remove_file(path);
    let _ = fs::remove_file(path.with_extension("sqlite-wal"));
    let _ = fs::remove_file(path.with_extension("sqlite-shm"));
}

pub(super) fn run(mut args: impl Iterator<Item = String>) -> Result<(), String> {
    let mut budget = 65_536usize;
    while let Some(arg) = args.next() {
        let value = if arg == "--max-rendered-bytes" {
            Some(args.next().ok_or_else(|| {
                "argument error: --max-rendered-bytes requires a value".to_owned()
            })?)
        } else if let Some(value) = arg.strip_prefix("--max-rendered-bytes=") {
            Some(value.to_owned())
        } else {
            return Err(format!("argument error: unknown argument {arg}"));
        };
        if let Some(value) = value {
            budget = value
                .parse()
                .map_err(|e| format!("argument error: invalid --max-rendered-bytes: {e}"))?;
        }
    }
    if budget == 0 {
        return Err("argument error: --max-rendered-bytes must be greater than zero".into());
    }

    let input: Input =
        serde_json::from_str(FIXTURE).map_err(|e| format!("hop domain: fixture: {e}"))?;
    input
        .event
        .validate()
        .map_err(|e| format!("hop domain: event: {e:?}"))?;
    input
        .claim
        .validate()
        .map_err(|e| format!("hop domain: claim: {e:?}"))?;
    println!(
        "{}",
        json!({"hop":"domain","event_id":input.event.event_id.as_str()})
    );

    let input_path = unique("input.json");
    let output_path = unique("context.json");
    let store_path = unique("store.sqlite");
    let event_path = unique("event.sqlite");
    let delivery_root = unique("delivery");
    fs::write(&input_path, FIXTURE).map_err(|e| format!("hop store: fixture write: {e}"))?;

    let compile = crate::run_compile(
        [
            "--input",
            input_path.to_str().unwrap(),
            "--out",
            output_path.to_str().unwrap(),
            "--store",
            store_path.to_str().unwrap(),
            "--event-store",
            event_path.to_str().unwrap(),
            "--delivery-root",
            delivery_root.to_str().unwrap(),
        ]
        .into_iter()
        .map(str::to_owned),
    );

    let event_store = SqliteEventStore::open(&event_path)
        .map_err(|e| format!("hop store: open EventStore: {e:?}"))?;
    let pending = event_store
        .pending_compile_intents()
        .map_err(|e| format!("hop store: read pending intents: {e:?}"))?;
    if pending.len() != 1 {
        return Err(format!(
            "hop store: expected one pending intent, got {}",
            pending.len()
        ));
    }

    let sqlite = SqliteMemoryStorage::open(&store_path)
        .map_err(|e| format!("hop store: open memory storage: {e:?}"))?;
    let current = MemoryStore::new(sqlite)
        .read_current(&input.memory.memory_id, &input.event.scope_refs)
        .map_err(|e| format!("hop store: read_current: {e:?}"))?
        .ok_or_else(|| "hop store: read_current returned no revision".to_owned())?;
    if current.memory_version_id != input.memory.memory_version_id {
        return Err("hop store: current memory version does not match fixture".into());
    }
    println!(
        "{}",
        json!({"hop":"store","memory_id":current.memory_id.as_str(),
        "memory_version_id":current.memory_version_id.as_str()})
    );

    let sidecar = PathBuf::from(format!("{}.compiler-status", output_path.display()));
    let status = fs::read_to_string(&sidecar)
        .map_err(|e| format!("hop compiler: missing compiler status: {e}"))?;
    if !status.starts_with("compiler stage blocked:") {
        return Err(format!(
            "hop compiler: unexpected status: {}",
            status.trim()
        ));
    }
    println!("{}", json!({"hop":"compiler","disposition":"blocked"}));

    let bytes =
        fs::read(&output_path).map_err(|e| format!("hop context: missing snapshot: {e}"))?;
    let snapshot: Value = serde_json::from_slice(&bytes)
        .map_err(|e| format!("hop context: invalid snapshot JSON: {e}"))?;
    let entries = snapshot["entries"]
        .as_array()
        .ok_or_else(|| "hop context: snapshot entries are missing".to_owned())?;
    if snapshot["context_version"] != 1
        || entries.len() != 1
        || entries[0]["memory_id"] != "memory-demo-001"
    {
        return Err("hop context: snapshot content does not match expected fixture".into());
    }
    let rendered = snapshot["rendered_bytes"]
        .as_u64()
        .ok_or_else(|| "hop context: rendered_bytes is missing".to_owned())?;

    // The context hop is emitted only after the slice-level budget gate passes.
    // `compile` uses a fixed 1 MiB memory-context budget; this gate is post-build.
    if rendered > budget as u64 {
        return Err(format!(
            "hop context: rendered byte budget exceeded: {rendered} > {budget}"
        ));
    }
    println!(
        "{}",
        json!({"hop":"context","context_version":1,
        "entries":entries.len(),"rendered_bytes":rendered})
    );

    let adapter = FileContextDeliveryAdapter::open(&delivery_root)
        .map_err(|e| format!("hop cli: open delivery read-back: {e:?}"))?;
    let applied = adapter
        .applied_snapshot("session-demo-001")
        .ok_or_else(|| "hop cli: delivery read-back has no applied snapshot".to_owned())?;
    if applied.version() != 1 {
        return Err(format!(
            "hop cli: expected applied version 1, got {}",
            applied.version()
        ));
    }
    println!(
        "{}",
        json!({"hop":"cli","delivery":"applied","context_version":1})
    );

    compile.map_err(|error| format!("hop compile: {error}"))?;
    println!("{}", json!({"hop":"result","ok":true}));

    remove(&input_path);
    remove(&output_path);
    remove(&sidecar);
    remove(&store_path);
    remove(&event_path);
    let _ = fs::remove_dir_all(&delivery_root);
    Ok(())
}
