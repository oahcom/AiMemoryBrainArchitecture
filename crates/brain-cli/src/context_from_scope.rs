use crate::Input;
use agent_integration::{ContextDeliveryAdapter, FileContextDeliveryAdapter};
use memory_context::{
    build_context, content_hash_for, select_within_budget, ContextBudget, ContextCandidate,
    ContextIdentity, ContextSnapshot, ContextTier,
};
use serde_json::{json, Value};
use std::{
    fs,
    path::{Path, PathBuf},
    time::{SystemTime, UNIX_EPOCH},
};

const FIXTURE: &str = include_str!("../fixtures/event.json");

/// Local retrieval boundary. Production implementations must return only
/// published, scope-authorized revisions; an empty result is never success.
trait ScopedCandidatePort {
    fn candidates(&self, input: &Input) -> Result<Vec<ContextCandidate>, String>;
}

/// Fixture-backed implementation for exercising the complete CLI boundary.
/// Replace this implementation with a publication-aware storage adapter
/// when the underlying storage exposes scope-based enumeration.
struct FixtureCandidatePort;

impl ScopedCandidatePort for FixtureCandidatePort {
    fn candidates(&self, input: &Input) -> Result<Vec<ContextCandidate>, String> {
        let rendered_content = input.payload.clone();
        let content_hash = content_hash_for(&rendered_content);

        Ok(vec![ContextCandidate {
            entry_id: input.event.event_id.clone(),
            memory_id: input.memory.memory_id.clone(),
            memory_version_id: input.memory.memory_version_id.clone(),
            memory_lifecycle: input.memory.lifecycle_state.clone(),
            scope_refs: input.event.scope_refs.clone(),
            tier: ContextTier::P0,
            priority: 1,
            activation_reason: "scope-match".to_owned(),
            rendered_content,
            source_refs: vec![input.event.source_id.clone()],
            evidence_refs: input.claim.evidence_refs.clone(),
            epistemic_qualifiers: input.claim.qualifiers.clone(),
            content_hash,
        }])
    }
}

fn unique(label: &str) -> PathBuf {
    let n = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap()
        .as_nanos();
    std::env::temp_dir().join(format!("brain-scope-{label}-{}-{n}", std::process::id()))
}

fn remove(path: &Path) {
    let _ = fs::remove_file(path);
    let _ = fs::remove_file(path.with_extension("sqlite-wal"));
    let _ = fs::remove_file(path.with_extension("sqlite-shm"));
}

fn persist_receipt(path: &Path, candidates: &[ContextCandidate]) -> Result<(), String> {
    let receipt = json!({
        "candidate_count": candidates.len(),
        "memory_ids": candidates.iter()
            .map(|candidate| candidate.memory_id.as_str())
            .collect::<Vec<_>>(),
        "content_hashes": candidates.iter()
            .map(|candidate| candidate.content_hash.as_str())
            .collect::<Vec<_>>()
    });
    fs::write(
        path,
        serde_json::to_vec(&receipt).map_err(|e| format!("hop port: serialize receipt: {e}"))?,
    )
    .map_err(|e| format!("hop port: write receipt: {e}"))
}

pub(super) fn run(mut args: impl Iterator<Item = String>) -> Result<(), String> {
    let mut max_rendered_bytes = 65_536usize;

    while let Some(arg) = args.next() {
        let value = if arg == "--max-rendered-bytes" {
            args.next()
                .ok_or_else(|| "argument error: --max-rendered-bytes requires a value".to_owned())?
        } else if let Some(value) = arg.strip_prefix("--max-rendered-bytes=") {
            value.to_owned()
        } else {
            return Err(format!("argument error: unknown argument {arg}"));
        };

        max_rendered_bytes = value
            .parse()
            .map_err(|e| format!("argument error: invalid --max-rendered-bytes: {e}"))?;
    }

    if max_rendered_bytes == 0 {
        return Err("argument error: --max-rendered-bytes must be greater than zero".into());
    }

    let input_path = unique("input.json");
    let receipt_path = unique("receipt.json");
    let snapshot_path = unique("snapshot.json");
    let delivery_root = unique("delivery");

    fs::write(&input_path, FIXTURE).map_err(|e| format!("hop domain: write fixture: {e}"))?;

    // Domain success is established by reopening and validating the fixture.
    let bytes = fs::read(&input_path).map_err(|e| format!("hop domain: read fixture: {e}"))?;
    let input: Input = serde_json::from_slice(&bytes)
        .map_err(|e| format!("hop domain: deserialize fixture: {e}"))?;
    input
        .event
        .validate()
        .map_err(|e| format!("hop domain: event: {e:?}"))?;
    input
        .claim
        .validate()
        .map_err(|e| format!("hop domain: claim: {e:?}"))?;

    let domain_id = input.event.event_id.as_str().to_owned();
    println!(
        "{}",
        json!({
            "hop": "domain",
            "event_id": domain_id
        })
    );

    // The port boundary is deliberately local to brain-cli.
    let port = FixtureCandidatePort;
    let candidates = port
        .candidates(&input)
        .map_err(|e| format!("hop port: {e}"))?;

    if candidates.is_empty() {
        return Err("hop port: no scope-matched candidates".into());
    }

    persist_receipt(&receipt_path, &candidates)?;

    // A port hop is successful only after reading its receipt back.
    let receipt_bytes =
        fs::read(&receipt_path).map_err(|e| format!("hop port: receipt read-back: {e}"))?;
    let receipt: Value = serde_json::from_slice(&receipt_bytes)
        .map_err(|e| format!("hop port: invalid receipt: {e}"))?;

    if receipt["candidate_count"] != candidates.len()
        || receipt["memory_ids"][0] != input.memory.memory_id.as_str()
        || receipt["content_hashes"][0] != candidates[0].content_hash
    {
        return Err("hop port: receipt does not match candidate output".into());
    }

    println!(
        "{}",
        json!({
            "hop": "port",
            "candidate_count": receipt["candidate_count"],
            "memory_id": receipt["memory_ids"][0]
        })
    );

    let identity = ContextIdentity {
        context_id: input.context.context_id,
        scope_refs: input.event.scope_refs,
        agent_id: input.context.agent_id,
        agent_instance_id: input.context.agent_instance_id,
        session_id: input.context.session_id,
        task_id: input.context.task_id,
        environment_id: input.context.environment_id,
        purpose: input.context.purpose,
        schema_version: input.context.schema_version,
    };

    let budget = ContextBudget {
        max_entries: 32,
        max_rendered_bytes,
    };
    budget
        .validate()
        .map_err(|e| format!("hop select: invalid budget: {e:?}"))?;

    let selected = select_within_budget(&identity, &budget, candidates)
        .map_err(|e| format!("hop select: selection failed: {e:?}"))?;

    if selected.selected.is_empty() {
        return Err("hop select: no candidates fit budget".into());
    }

    let snapshot = build_context(identity, 1, budget, selected.selected)
        .map_err(|e| format!("hop context: build failed: {e:?}"))?;

    let serialized = snapshot
        .serialize()
        .map_err(|e| format!("hop context: serialize: {e:?}"))?;

    fs::write(&snapshot_path, serialized)
        .map_err(|e| format!("hop context: write snapshot: {e}"))?;

    // Never use the in-memory build result as evidence of context success.
    let snapshot_bytes =
        fs::read(&snapshot_path).map_err(|e| format!("hop context: read snapshot: {e}"))?;
    let persisted: ContextSnapshot = serde_json::from_slice(&snapshot_bytes)
        .map_err(|e| format!("hop context: invalid snapshot: {e}"))?;

    if persisted.context_version != 1
        || persisted.total_entries() == 0
        || persisted.rendered_bytes > max_rendered_bytes
    {
        return Err("hop context: persisted snapshot violates budget or content contract".into());
    }

    println!(
        "{}",
        json!({
            "hop": "context",
            "context_version": persisted.context_version,
            "entries": persisted.total_entries(),
            "rendered_bytes": persisted.rendered_bytes
        })
    );

    let session_id = persisted.identity.session_id.as_str().to_owned();

    {
        let mut adapter = FileContextDeliveryAdapter::open(&delivery_root)
            .map_err(|e| format!("hop cli: open delivery: {e:?}"))?;

        crate::deliver_snapshot(&mut adapter, &session_id, &persisted)
            .map_err(|e| format!("hop cli: delivery failed: {e}"))?;
    }

    // Reopen the adapter so delivery success comes from durable state.
    let adapter = FileContextDeliveryAdapter::open(&delivery_root)
        .map_err(|e| format!("hop cli: reopen delivery: {e:?}"))?;

    let applied = adapter
        .applied_snapshot(&session_id)
        .ok_or_else(|| "hop cli: delivery read-back missing".to_owned())?;

    if applied.version() != persisted.context_version {
        return Err(format!(
            "hop cli: persisted delivery version mismatch: expected {}, got {}",
            persisted.context_version,
            applied.version()
        ));
    }

    println!(
        "{}",
        json!({
            "hop": "cli",
            "delivery": "applied",
            "context_version": applied.version()
        })
    );

    // Final result is emitted only after all durable read-backs succeeded.
    remove(&input_path);
    remove(&receipt_path);
    remove(&snapshot_path);
    let _ = fs::remove_dir_all(&delivery_root);

    println!("{}", json!({"hop": "result", "ok": true}));
    Ok(())
}
