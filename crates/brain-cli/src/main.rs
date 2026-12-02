use agent_integration::{
    ApplyOutcome, ContextDeliveryAdapter, DeliveryPayload, FileContextDeliveryAdapter,
    InMemoryContextDeliveryAdapter,
};
use memory_compiler::admission::{
    rfc3339_utc_now, AdmissionStore, DependencyRegistrationRequest, ProducerRegistrationRequest,
};
use memory_compiler::publication_authority::AdmissionPublicationAuthority;
use memory_compiler::{
    accepted_event_from, canonical_subject_digest, ExtractionStage, Identity, IngestionStage,
    MemoryCompiler, NormalizationStage, ProducerWorkItemId, PublicationAuthority,
    PublicationDisposition, PublicationProof, StagingInput, StagingStage, WorkerLease,
    COMPILER_VERSION,
};
use memory_context::{
    build_context, ContextBudget, ContextCandidate, ContextIdentity, ContextTier,
};
use memory_domain::{
    scope_set_contains_all, CanonicalCommitRef, Claim, Event, IssuerId, Memory, MemoryLifecycle,
    MemoryVersion, OpaqueId, ScopeRef, DEV_BASELINE_ISSUER,
};
use memory_event_store::{EventClassification, EventEnvelope};
use memory_event_store_sqlite::authoritative_fence::{
    AuthoritativeForgetFence, CanonicalFenceTargetKind, D_AUTHORITY_ISSUER,
};
use memory_event_store_sqlite::{PayloadEventStoreExt, SqliteEventStore};
use memory_runtime::activation_policy::{
    ActivationAuditRecord, ActivationCandidate, ActivationFeatures, ActivationGateContext,
    ActivationOutcome, ActivationPolicyConfig, ActivationPolicyEngine,
};
use memory_runtime::{CanonicalCommitCursor, ForgetFenceCursor, PermissionEpoch};
use memory_storage::{MemoryStorage, PrepareRequest};
#[cfg(test)]
use memory_storage_sqlite::AuthoritativeCanonicalFence;
use memory_storage_sqlite::CanonicalFenceTargetKind as StorageCanonicalFenceTargetKind;
use memory_storage_sqlite::SqliteMemoryStorage;
use memory_store::{MemoryStore, RevisionWrite};
use serde::Deserialize;
use sha2::{Digest, Sha256};
use std::collections::BTreeSet;
use std::fs::{self, OpenOptions};
use std::io::Write;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

/// Generation used for the single compiler attempt this binary makes.
const COMPILER_GENERATION: u64 = 1;

const DEFAULT_RECALL_LIMIT: usize = 32;

// ponytail: stage-1-global rebuilds the complete FTS table immediately before
// each Strict query; upgrade: isolated partition indexes with independent
// canonical/lifecycle cursor proofs before enabling concurrent incremental indexing.
const DEFAULT_RECALL_PARTITION: &str = "brain-cli:stage-1-global";

// Lexical fallback operational defaults (RT-02 / NT-05 bounds).
// [寰呭疄娴嬫牎鍑哴 Keep all initial values centralized here; calibration changes
// this constant group, never the collector call site.
// [寰呭疄娴嬫牎鍑哴 Initial scan budget; aligned with ContextBudget.max_rendered_bytes
// (1 MiB), not a measured scan limit.
const DEFAULT_LEXICAL_MAX_SCAN_BYTES: usize = 1_048_576;
// [寰呭疄娴嬫牎鍑哴 Initial distinct-memory current-version scan ceiling.
const DEFAULT_LEXICAL_MAX_VERSIONS: usize = 256;
// [寰呭疄娴嬫牎鍑哴 Initial query-token ceiling.
const DEFAULT_LEXICAL_MAX_TOKENS: usize = 64;
// [寰呭疄娴嬫牎鍑哴 Initial monotonic scan deadline.
const DEFAULT_LEXICAL_TIMEOUT_MS: u64 = 250;
// [寰呭疄娴嬫牎鍑哴 Pagination batch size; historical revisions do not consume
// max_versions, so this is independent of the distinct-memory budget.
const DEFAULT_LEXICAL_PAGE_SIZE: usize = 64;

#[derive(Deserialize)]
struct Input {
    event: Event,
    /// Raw source payload. The domain Event keeps its payload reference separately.
    payload: String,
    memory: MemoryInput,
    claim: Claim,
    context: ContextInput,
}

#[derive(Deserialize)]
struct MemoryInput {
    memory_id: OpaqueId,
    memory_version_id: OpaqueId,
    memory_kind: String,
    lifecycle_state: MemoryLifecycle,
    retention_class: String,
    sensitivity: String,
    created_at: String,
    updated_at: String,
    version_created_at: String,
    author_kind: String,
    change_reason: String,
    schema_version: String,
}

#[derive(Deserialize)]
struct ContextInput {
    context_id: OpaqueId,
    agent_id: OpaqueId,
    agent_instance_id: OpaqueId,
    session_id: OpaqueId,
    task_id: Option<OpaqueId>,
    environment_id: Option<OpaqueId>,
    purpose: String,
    schema_version: String,
}

struct TemporaryDatabase(PathBuf);

impl TemporaryDatabase {
    fn new(label: &str) -> Self {
        // A pid-only name is adopted by the next process that reuses the pid, so
        // an unnamed run could open a leftover store of its own. The nonce keeps
        // every default database a name of its own; `--store` stays the only way
        // to share one.
        static SEQ: AtomicU64 = AtomicU64::new(0);
        let seq = SEQ.fetch_add(1, Ordering::Relaxed);
        let nanos = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap_or_default()
            .as_nanos();
        Self(std::env::temp_dir().join(format!(
            "brain-cli-{label}-{}-{nanos}-{seq}.sqlite",
            std::process::id()
        )))
    }

    fn path(&self) -> &Path {
        &self.0
    }
}

#[cfg(test)]
mod temporary_database_nonce {
    use super::*;

    #[test]
    fn a_reused_pid_cannot_adopt_a_leftover_default_database() {
        // Pollution: the exact file the pid-only naming selected -- a database
        // an earlier process with this pid left behind.
        let leftover =
            std::env::temp_dir().join(format!("brain-cli-storage-{}.sqlite", std::process::id()));
        let body = b"leftover from an earlier process";
        fs::write(&leftover, body).unwrap();

        let first = TemporaryDatabase::new("storage");
        let second = TemporaryDatabase::new("storage");

        assert_ne!(
            first.path(),
            leftover,
            "an unnamed run must never adopt the pid-only path"
        );
        assert_ne!(
            first.path(),
            second.path(),
            "two default databases must not share a name"
        );
        assert_eq!(
            fs::read(&leftover).unwrap(),
            body,
            "a database this process did not create must be left alone"
        );

        let first_path = first.path().to_path_buf();
        drop(first);
        assert!(
            !first_path.exists(),
            "the default database is removed on drop"
        );
        assert!(leftover.exists(), "the leftover is not ours to delete");
        fs::remove_file(&leftover).unwrap();
    }
}

impl Drop for TemporaryDatabase {
    fn drop(&mut self) {
        let _ = fs::remove_file(&self.0);
        let _ = fs::remove_file(self.0.with_extension("sqlite-wal"));
        let _ = fs::remove_file(self.0.with_extension("sqlite-shm"));
    }
}

fn main() {
    if let Err(error) = run() {
        eprintln!("brain: {error}");
        std::process::exit(1);
    }
}

/// Everything the compiler stage needs from the CLI input. The derivative is
/// staged hidden in storage before the gate runs, so the proof can report the
/// durable preparation state instead of guessing it.
struct CompilerStageRequest<'a> {
    /// The row read back out of `compile_outbox`. The compiler input is built
    /// from this and nothing else, so `compile_intent_durable` is a fact about
    /// the database rather than a flag the caller sets.
    intent: &'a memory_event_store_sqlite::PendingCompileIntent,
    event_id: &'a OpaqueId,
    source_ref: &'a OpaqueId,
    scope: &'a [ScopeRef],
    source_version_id: &'a OpaqueId,
    derivative_version: MemoryVersion,
    publication_id: &'a str,
    storage_path: &'a Path,
    admission_path: &'a Path,
    /// Issue a durable dev-baseline canonical commit record for this run's
    /// derivative. Off by default so the ordinary path keeps the legacy pending
    /// reference and the unchanged `blocked` disposition.
    issue_canonical_commit: bool,
}

struct CompilerStageOutcome {
    disposition: PublicationDisposition,
    proof: PublicationProof,
}

impl CompilerStageOutcome {
    /// A single line naming the disposition and, when publication is refused,
    /// the flag that caused it. Three flags have no authoritative issuer yet
    /// (OWNER-DECISION-PUBLICATION-RECORD-001 D3), so `Blocked` is the expected
    /// outcome of a real run.
    fn notice(&self) -> String {
        let false_flags = false_flags(&self.proof);
        let blocking = false_flags.first().copied().unwrap_or("none");
        match self.disposition {
            PublicationDisposition::Published => {
                "compiler stage published: all eight publication flags are true".to_owned()
            }
            PublicationDisposition::Blocked => format!(
                "compiler stage blocked: publication not authorized; blocking flag: {blocking}; false flags: [{}]",
                false_flags.join(", ")
            ),
            PublicationDisposition::Suppressed => format!(
                "compiler stage suppressed: publication not authorized; blocking flag: {blocking}; false flags: [{}]",
                false_flags.join(", ")
            ),
            PublicationDisposition::Failed => {
                "compiler stage failed: storage visibility advancement failed".to_owned()
            }
        }
    }
}

/// The eight proof flags in the order `PublicationGate` evaluates them, so the
/// first `false` entry is exactly the flag that produced the disposition.
fn false_flags(proof: &PublicationProof) -> Vec<&'static str> {
    [
        ("producer_admitted", proof.producer_admitted),
        (
            "dependency_closure_complete",
            proof.dependency_closure_complete,
        ),
        (
            "canonical_commit_confirmed",
            proof.canonical_commit_confirmed,
        ),
        ("storage_prepared_hidden", proof.storage_prepared_hidden),
        (
            "publication_participant_admitted",
            proof.publication_participant_admitted,
        ),
        (
            "protected_visibility_authorized",
            proof.protected_visibility_authorized,
        ),
    ]
    .into_iter()
    .filter(|(_, value)| !value)
    .map(|(name, _)| name)
    .collect()
}

fn event_classification(value: &str) -> EventClassification {
    match value.to_ascii_lowercase().as_str() {
        "observed" => EventClassification::Observed,
        "reported" => EventClassification::Reported,
        "planned" => EventClassification::Planned,
        "predicted" => EventClassification::Predicted,
        "attempted" => EventClassification::Attempted,
        "outcome" => EventClassification::Outcome,
        "administrative" => EventClassification::Administrative,
        _ => EventClassification::Unknown,
    }
}

fn identifier(value: impl Into<String>) -> Result<OpaqueId, String> {
    OpaqueId::new(value).map_err(|error| format!("invalid identifier: {error:?}"))
}

/// Runs the compiler publication stage through the production adapter.
///
/// This seeds the local admission ledger and stages the derivative hidden, then
/// lets `MemoryCompiler::compile` decide. Publication itself is expected to be
/// refused: the adapter may not authorize what no issuer has authorized.
///
/// Storage and admission are process-scoped by default. `storage_path` is the
/// caller's `--store` path when one was given, otherwise a `TemporaryDatabase`
/// file removed in `Drop`; `admission_path` is always temporary. The durable
/// boundary here is event acceptance and outbox delivery, not the compiler's
/// output. An Owner ruling on 2026-11-22 settled that: no cursor table, no
/// `compiled_at` column, and no compile-progress storage flags are required,
/// and the "who owns compile progress" question is not applicable to
/// `brain-cli`. `--store` is not a compile-progress flag; it names where the
/// memory database lives, which is what lets a later process read or forget it
/// (#860).
///
/// `Blocked` is therefore the normal outcome, not an unfinished hook.
fn run_compiler_stage(request: CompilerStageRequest<'_>) -> Result<CompilerStageOutcome, String> {
    let event_id = request.event_id.as_str();
    let work_item_id = ProducerWorkItemId::new(identifier(format!("work:{event_id}"))?);
    let producer_identity = identifier("producer:brain-cli")?;

    let storage = {
        let mut storage = SqliteMemoryStorage::open(request.storage_path)
            .map_err(|error| format!("cannot open SQLite storage: {error:?}"))?;
        storage
            .prepare_version(
                PrepareRequest {
                    memory_id: request.derivative_version.memory_id.clone(),
                    expected_current_version: Some(request.source_version_id.clone()),
                    new_version: request.derivative_version,
                    idempotency_key: format!("prepare:{event_id}"),
                    request_digest: format!("prepare-digest:{event_id}"),
                    publication_id: request.publication_id.to_owned(),
                    generation: COMPILER_GENERATION,
                },
                request.scope,
            )
            .map_err(|error| format!("prepare_version failed: {error:?}"))?;
        storage
    };

    let mut admission = AdmissionStore::open(request.admission_path)
        .map_err(|error| format!("cannot open admission ledger: {error}"))?;
    // Built from the outbox row, not assembled here. Before this the CLI
    // computed its own digest and hard-coded `compile_intent_durable: true`,
    // which meant `IngestionStage::run`'s durable-intent guard could never fire
    // on the production path.
    let accepted = accepted_event_from(request.intent)
        .map_err(|error| format!("invalid pending compile intent: {error:?}"))?;
    let normalized = {
        let ingested = IngestionStage::run(accepted.clone(), COMPILER_GENERATION)
            .map_err(|error| format!("ingestion stage failed: {error:?}"))?;
        let extracted = ExtractionStage::run(ingested, COMPILER_GENERATION)
            .map_err(|error| format!("extraction stage failed: {error:?}"))?;
        NormalizationStage::run(extracted, COMPILER_GENERATION)
            .map_err(|error| format!("normalization stage failed: {error:?}"))?
    };
    let staging = StagingInput {
        normalized,
        derivative_id: Identity(format!("derivative:{event_id}")),
        publication_id: Identity(request.publication_id.to_owned()),
        // Admission booleans and dependency ids are derived from the durable
        // ledger inside `compile`; these placeholders are overwritten there.
        dependency_ids: Vec::new(),
        dependency_closure_complete: false,
        producer_admitted: false,
        canonical_commit_cursor_recorded: false,
    };
    // The dev-baseline issuer writes one durable record for exactly the
    // derivative this run stages. Staging is deterministic, so the preview below
    // produces the same provenance `compile` re-derives; the record commits
    // before the reference is handed to the request. Without the flag the run
    // carries the legacy pending reference, which never validates.
    let (cursor, reference) = if request.issue_canonical_commit {
        let preview = StagingStage::run(
            StagingInput {
                dependency_ids: vec![Identity(request.source_ref.as_str().to_owned())],
                dependency_closure_complete: true,
                producer_admitted: true,
                canonical_commit_cursor_recorded: true,
                ..staging.clone()
            },
            COMPILER_GENERATION,
        )
        .map_err(|error| format!("staging preview failed: {error:?}"))?;
        let subject = canonical_subject_digest(&preview.provenance)
            .map_err(|error| format!("cannot derive canonical subject digest: {error:?}"))?;
        let commit_id = identifier(format!("canonical-commit:{event_id}"))?;
        let issued = admission
            .issue_canonical_commit(
                &commit_id,
                &IssuerId::new(DEV_BASELINE_ISSUER)
                    .map_err(|error| format!("invalid issuer: {error:?}"))?,
                &subject,
                &rfc3339_utc_now(),
            )
            .map_err(|error| format!("issue_canonical_commit failed: {error}"))?;
        (commit_id, issued)
    } else {
        (
            identifier(format!("canonical-commit:{event_id}"))?,
            CanonicalCommitRef::pending_d(),
        )
    };

    admission
        .register_producer(&producer_identity, "brain-cli-registry-digest")
        .map_err(|error| format!("register_producer failed: {error}"))?;
    admission
        .register_producer_work(ProducerRegistrationRequest {
            producer_work_item_id: work_item_id.as_opaque_id().clone(),
            producer_class: "compiler".into(),
            producer_identity: producer_identity.clone(),
            source_refs: vec![request.source_ref.clone()],
            source_lineage_digest: format!("lineage:{event_id}"),
            scope_refs: request.scope.to_vec(),
            operation_id: identifier(format!("operation:{event_id}"))?,
            correlation_id: identifier(format!("correlation:{event_id}"))?,
            causation_id: None,
            admission_canonical_commit_cursor: Some(cursor),
            canonical_commit_ref: reference,
            observed_fence_cursor: identifier("fence:0")?,
            permission_epoch: identifier("permission-epoch:1")?,
            request_digest: format!("producer-request:{event_id}"),
            producer_schema_version: "1".into(),
        })
        .map_err(|error| format!("register_producer_work failed: {error}"))?;
    admission
        .register_dependency(DependencyRegistrationRequest {
            dependency_registration_id: identifier(format!("dependency:{event_id}"))?,
            artifact_ref: identifier(format!("derivative:{event_id}"))?,
            artifact_version: identifier(request.publication_id.to_owned())?,
            producer_work_item_id: work_item_id.as_opaque_id().clone(),
            derivation_run_id: identifier(format!("run:{event_id}"))?,
            source_ref: request.source_ref.clone(),
            source_version: None,
            provenance_ref: identifier(format!("provenance:{event_id}"))?,
            scope_refs: request.scope.to_vec(),
            lineage_digest: format!("lineage:{event_id}"),
            required_dependency_count: 1,
            request_digest: format!("dependency-request:{event_id}"),
        })
        .map_err(|error| format!("register_dependency failed: {error}"))?;

    // The adapter reads committed rows through its own handle; it never writes.
    let authority_admission = AdmissionStore::open(request.admission_path)
        .map_err(|error| format!("cannot open admission ledger: {error}"))?;
    let authority =
        AdmissionPublicationAuthority::new(authority_admission, &storage, work_item_id.clone());

    let lease = WorkerLease {
        operation_id: Identity(format!("operation:{event_id}")),
        worker_id: Identity("brain-cli-worker".into()),
        generation: COMPILER_GENERATION,
    };

    let mut compiler = MemoryCompiler {
        authority,
        admission,
    };
    let outcome = compiler
        .compile(
            accepted,
            staging,
            lease.clone(),
            COMPILER_GENERATION,
            &work_item_id,
        )
        .map_err(|error| format!("compiler stage failed: {error:?}"))?;
    let proof = compiler
        .authority
        .obtain_proof(&outcome.derivative, &lease)
        .map_err(|error| format!("publication proof unavailable: {error:?}"))?;

    Ok(CompilerStageOutcome {
        disposition: outcome.disposition,
        proof,
    })
}

/// Deliver a validated Brain context snapshot to the local Agent adapter.
///
/// Independent of compiler publication authorization: the adapter receives the
/// context snapshot, not the publication decision. The adapter is injected so
/// the caller owns its lifetime and persistence.
fn deliver_snapshot(
    adapter: &mut dyn ContextDeliveryAdapter,
    session_id: &str,
    snapshot: &memory_context::ContextSnapshot,
) -> Result<(u64, ApplyOutcome), String> {
    let payload = DeliveryPayload::from_snapshot(snapshot)
        .map_err(|error| format!("cannot construct delivery payload: {error:?}"))?;

    let expected_version = snapshot.context_version;

    let outcome = adapter
        .apply(session_id, payload)
        .map_err(|error| format!("adapter apply failed: {error:?}"))?;

    let applied = adapter
        .applied_snapshot(session_id)
        .ok_or_else(|| "adapter has no applied snapshot after apply".to_owned())?;

    if applied.version() != expected_version {
        return Err(format!(
            "adapter version mismatch: expected {expected_version}, got {}",
            applied.version()
        ));
    }

    Ok((applied.version(), outcome))
}

/// Select the delivery adapter for this process.
///
/// A `--delivery-root` selects the file-backed adapter, so an applied delivery
/// survives the process; without one the run stays in memory.
fn delivery_adapter(
    delivery_root: Option<&Path>,
) -> Result<Box<dyn ContextDeliveryAdapter>, String> {
    match delivery_root {
        Some(root) => FileContextDeliveryAdapter::open(root)
            .map(|adapter| Box::new(adapter) as Box<dyn ContextDeliveryAdapter>)
            .map_err(|error| format!("cannot open delivery root {}: {error:?}", root.display())),
        None => Ok(Box::new(InMemoryContextDeliveryAdapter::default())),
    }
}

/// The handler a verb dispatches to.
type CommandHandler = fn(std::iter::Skip<std::env::Args>) -> Result<(), String>;

/// Every verb `run` dispatches, paired with the handler that serves it.
///
/// The table is the only place a verb can be added, so it is also the authority
/// for what `usage` has to document: `usage_documents_every_dispatched_command`
/// in `tests/compiler_skip_is_visible.rs` reads the names back out of
/// `brain --commands` and fails when one of them is missing from the usage text.
const COMMANDS: &[(&str, CommandHandler)] = &[
    ("compile", run_compile),
    ("forget", run_forget),
    ("forget-authoritative", run_forget_authoritative),
    ("restore-authoritative", run_restore_authoritative),
];

fn run() -> Result<(), String> {
    let mut args = std::env::args().skip(1);
    let Some(name) = args.next() else {
        return Err(usage());
    };

    // Introspection for the usage-parity test. Dispatch is a lookup in
    // `COMMANDS`, so printing it here cannot disagree with what `run` accepts.
    if name == "--commands" {
        for (command, _) in COMMANDS {
            println!("{command}");
        }

        return Ok(());
    }

    // Dispatch production CLI verbs without shifting claim-carrier line anchors.
    COMMANDS
        .iter()
        .find(|(command, _)| *command == name)
        .map_or_else(|| Err(usage()), |(_, handler)| (*handler)(args))
}

/// The `compile` verb: build a ContextSnapshot from one event envelope.
fn run_compile(mut args: impl Iterator<Item = String>) -> Result<(), String> {
    let mut input_path = None;
    let mut output_path = None;
    let mut event_store_path: Option<PathBuf> = None;
    let mut store_path: Option<PathBuf> = None;
    let mut delivery_root: Option<PathBuf> = None;
    let mut verbose = false;
    let mut issue_canonical_commit = false;
    let mut recall_limit = DEFAULT_RECALL_LIMIT;
    let mut recall_partition = DEFAULT_RECALL_PARTITION.to_owned();
    let mut lexical_max_scan_bytes = DEFAULT_LEXICAL_MAX_SCAN_BYTES;
    let mut lexical_max_versions = DEFAULT_LEXICAL_MAX_VERSIONS;
    let mut lexical_max_tokens = DEFAULT_LEXICAL_MAX_TOKENS;
    let mut lexical_max_candidates: Option<usize> = None;
    let mut lexical_max_timeout_ms = DEFAULT_LEXICAL_TIMEOUT_MS;
    let mut lexical_page_size = DEFAULT_LEXICAL_PAGE_SIZE;

    while let Some(argument) = args.next() {
        match argument.as_str() {
            "--input" => input_path = args.next(),
            "--out" => output_path = args.next(),
            "--event-store" => {
                event_store_path = Some(
                    args.next()
                        .ok_or_else(|| "--event-store requires a path".to_owned())?
                        .into(),
                );
            }
            // Memory storage is process-scoped unless the caller names a path.
            // A named path is durable and is what makes the memory reachable
            // from a later process (`brain forget --store <path>`).
            "--store" => {
                store_path = Some(
                    args.next()
                        .ok_or_else(|| "--store requires a path".to_owned())?
                        .into(),
                );
            }
            "--delivery-root" => {
                delivery_root = Some(
                    args.next()
                        .ok_or_else(|| "--delivery-root requires a path".to_owned())?
                        .into(),
                );
            }
            "--verbose" => verbose = true,
            // Dev-baseline issuance. Without it the run keeps the legacy pending
            // reference and the unchanged `blocked` disposition.
            "--canonical-commit" => issue_canonical_commit = true,
            "--recall-limit" => {
                recall_limit = args
                    .next()
                    .ok_or_else(|| "--recall-limit requires a value".to_owned())?
                    .parse::<usize>()
                    .map_err(|error| format!("invalid --recall-limit: {error}"))?;

                if recall_limit == 0 {
                    return Err("--recall-limit must be greater than zero".to_owned());
                }
            }
            "--recall-partition" => {
                recall_partition = args
                    .next()
                    .ok_or_else(|| "--recall-partition requires a value".to_owned())?;

                if recall_partition.trim().is_empty() {
                    return Err("--recall-partition must not be empty".to_owned());
                }
            }
            "--lexical-max-scan-bytes" => {
                lexical_max_scan_bytes = args
                    .next()
                    .ok_or_else(|| "--lexical-max-scan-bytes requires a value".to_owned())?
                    .parse::<usize>()
                    .map_err(|error| format!("invalid --lexical-max-scan-bytes: {error}"))?;
            }
            "--lexical-max-versions" => {
                lexical_max_versions = args
                    .next()
                    .ok_or_else(|| "--lexical-max-versions requires a value".to_owned())?
                    .parse::<usize>()
                    .map_err(|error| format!("invalid --lexical-max-versions: {error}"))?;
            }
            "--lexical-max-tokens" => {
                lexical_max_tokens = args
                    .next()
                    .ok_or_else(|| "--lexical-max-tokens requires a value".to_owned())?
                    .parse::<usize>()
                    .map_err(|error| format!("invalid --lexical-max-tokens: {error}"))?;
            }
            "--lexical-max-candidates" => {
                lexical_max_candidates = Some(
                    args.next()
                        .ok_or_else(|| "--lexical-max-candidates requires a value".to_owned())?
                        .parse::<usize>()
                        .map_err(|error| format!("invalid --lexical-max-candidates: {error}"))?,
                );
            }
            "--lexical-max-timeout-ms" => {
                lexical_max_timeout_ms = args
                    .next()
                    .ok_or_else(|| "--lexical-max-timeout-ms requires a value".to_owned())?
                    .parse::<u64>()
                    .map_err(|error| format!("invalid --lexical-max-timeout-ms: {error}"))?;
            }
            "--lexical-page-size" => {
                lexical_page_size = args
                    .next()
                    .ok_or_else(|| "--lexical-page-size requires a value".to_owned())?
                    .parse::<usize>()
                    .map_err(|error| format!("invalid --lexical-page-size: {error}"))?;
            }
            _ => return Err(format!("unknown argument: {argument}\n{}", usage())),
        }
    }

    let lexical_config = LexicalFallbackConfig::from_cli(
        recall_limit,
        lexical_max_scan_bytes,
        lexical_max_versions,
        lexical_max_tokens,
        lexical_max_candidates,
        lexical_max_timeout_ms,
        lexical_page_size,
    )?;

    let input_path = input_path.ok_or_else(usage)?;
    let output_path = output_path.ok_or_else(usage)?;
    let input_bytes = fs::read(&input_path)
        .map_err(|error| format!("cannot read input {}: {error}", input_path))?;
    let input: Input = serde_json::from_slice(&input_bytes)
        .map_err(|error| format!("invalid input JSON: {error}"))?;

    // An empty scope must reach EventStore::accept so its own scope
    // validation rejects the attempted acceptance. For non-empty scopes,
    // retain the existing domain validation before persisting anything.
    if !input.event.scope_refs.is_empty() {
        input
            .event
            .validate()
            .map_err(|error| format!("invalid event: {error:?}"))?;
    }
    input
        .claim
        .validate()
        .map_err(|error| format!("invalid claim: {error:?}"))?;

    let idempotency_key = match input.event.idempotency_key.as_deref() {
        Some(key) if !key.trim().is_empty() => key.to_owned(),
        Some(_) => return Err("event.idempotency_key must not be empty".into()),
        None => {
            // A missing key falls back to the stable event identity. This is
            // safe for retries of the same event and does not merge different
            // event IDs under the fixed brain-cli producer identity.
            format!("brain-cli:{}", input.event.event_id.as_str())
        }
    };

    // The default database is process-scoped and cleaned up by RAII.
    // An explicitly supplied path belongs to the caller and is never deleted.
    let temporary_event_database = if event_store_path.is_none() {
        Some(TemporaryDatabase::new("event"))
    } else {
        None
    };

    let event_database_path = event_store_path
        .as_deref()
        .or_else(|| {
            temporary_event_database
                .as_ref()
                .map(TemporaryDatabase::path)
        })
        .expect("one EventStore database path must be selected");

    let mut event_store = SqliteEventStore::open(event_database_path)
        .map_err(|error| format!("cannot open EventStore SQLite database: {error:?}"))?;

    let envelope = EventEnvelope {
        event_kind: input.event.event_kind.clone(),

        // Event has no source_type field. The explicit producer adapter
        // identifies this ingress path rather than inventing source metadata.
        source_type: "brain-cli".into(),

        source_id: input.event.source_id.clone(),

        // Stable producer identity makes idempotency keys comparable across
        // independent CLI processes.
        producer_actor_ref: identifier("producer:brain-cli")?,

        scope_refs: input.event.scope_refs.clone(),
        event_time: input.event.occurred_at.clone(),
        payload_ref: input.event.payload_ref.clone(),
        payload_digest: format!("sha256:{}", sha256_hex(input.payload.as_bytes())),
        classification: event_classification(&input.event.classification),
        idempotency_key: idempotency_key.clone(),
        retention_class: input.event.retention_class.clone(),

        // Event has no correlation_id field. Deriving it from event identity
        // is deterministic, non-empty, and stable across retries.
        correlation_id: identifier(format!("correlation:{}", input.event.event_id.as_str()))?,
    };

    // EventStore is the durable acceptance boundary, not an authorization
    // authority. Its scope argument is the event's declared scope.
    // Payload custody, not bare acceptance: `pending_compile_intents` joins
    // `event_payloads`, so a bare `accept` leaves the outbox row unreachable
    // to the compile read path.
    let accepted_receipt = event_store
        .accept_with_payload(envelope, input.payload.as_bytes(), &input.event.scope_refs)
        .map_err(|error| format!("event-store accept failed: {error:?}"))?;

    // Read the accepted row back through the outbox join. Keeping the receipt
    // in memory would prove acceptance happened but say nothing about whether
    // the compile read path can see it, which is the path the compiler uses.
    let pending = event_store
        .pending_compile_intents()
        .map_err(|error| format!("cannot read compile outbox: {error:?}"))?;
    let pending_intent = pending
        .iter()
        .find(|intent| intent.receipt().receipt_id == accepted_receipt.receipt_id)
        .ok_or_else(|| {
            format!(
                "accepted receipt {} has no pending compile intent",
                accepted_receipt.receipt_id.as_str()
            )
        })?;

    if verbose {
        eprintln!(
            "accepted receipt: {} (outbox row {})",
            accepted_receipt.receipt_id.as_str(),
            pending_intent.outbox_row()
        );
    }

    // EventStore acceptance succeeded. Continue with the existing domain
    // validation and Memory/Version/Context pipeline.
    input
        .event
        .validate()
        .map_err(|error| format!("invalid event: {error:?}"))?;

    let content_digest = sha256_hex(input.payload.as_bytes());
    let scope = input.event.scope_refs.clone();
    let source_version_id = input.memory.memory_version_id.clone();
    let publication_id = format!("publication:{}", input.event.event_id.as_str());
    let derivative_version_id = format!("{}:derivative", source_version_id.as_str());
    let derivative_version = MemoryVersion {
        memory_version_id: OpaqueId::new(derivative_version_id.clone())
            .map_err(|error| format!("invalid derivative version id: {error:?}"))?,
        memory_id: input.memory.memory_id.clone(),
        version_number: 2,
        parent_version_id: Some(source_version_id.clone()),
        created_at: input.memory.version_created_at.clone(),
        author_kind: "compiler".into(),
        change_reason: "compiler derivative".into(),
        claims: vec![input.claim.clone()],
        entity_refs: Vec::new(),
        relation_refs: Vec::new(),
        source_refs: vec![input.event.source_id.clone()],
        provenance_refs: Vec::new(),
        content_digest: format!("{content_digest}:derivative"),
        schema_version: input.memory.schema_version.clone(),
    };
    derivative_version
        .validate()
        .map_err(|error| format!("invalid derivative version: {error:?}"))?;

    let memory = Memory {
        memory_id: input.memory.memory_id.clone(),
        memory_kind: input.memory.memory_kind,
        scope_refs: input.event.scope_refs.clone(),
        current_version_id: None,
        lifecycle_state: input.memory.lifecycle_state.clone(),
        retention_class: input.memory.retention_class,
        sensitivity: input.memory.sensitivity,
        created_at: input.memory.created_at,
        updated_at: input.memory.updated_at,
    };
    memory
        .validate()
        .map_err(|error| format!("invalid memory: {error:?}"))?;

    let revision = MemoryVersion {
        memory_version_id: input.memory.memory_version_id,
        memory_id: memory.memory_id.clone(),
        version_number: 1,
        parent_version_id: None,
        created_at: input.memory.version_created_at,
        author_kind: input.memory.author_kind,
        change_reason: input.memory.change_reason,
        claims: vec![input.claim],
        entity_refs: Vec::new(),
        relation_refs: Vec::new(),
        source_refs: vec![input.event.source_id.clone()],
        provenance_refs: Vec::new(),
        content_digest: content_digest.clone(),
        schema_version: input.memory.schema_version,
    };
    revision
        .validate()
        .map_err(|error| format!("invalid memory version: {error:?}"))?;

    // Memory storage is process-scoped by default, exactly like the event
    // store above: an unnamed run leaves no trace. `--store` names a caller-
    // owned path that this process never deletes, so a later process can open
    // the same memory. Same rule as `--event-store`, same rule as
    // `brain forget --store`.
    let temporary_storage_database = if store_path.is_none() {
        Some(TemporaryDatabase::new("storage"))
    } else {
        None
    };
    let storage_database_path = store_path
        .as_deref()
        .or_else(|| {
            temporary_storage_database
                .as_ref()
                .map(TemporaryDatabase::path)
        })
        .expect("one memory storage database path must be selected");

    let identity = ContextIdentity {
        context_id: input.context.context_id.clone(),
        scope_refs: input.event.scope_refs.clone(),
        agent_id: input.context.agent_id.clone(),
        agent_instance_id: input.context.agent_instance_id.clone(),
        session_id: input.context.session_id.clone(),
        task_id: input.context.task_id.clone(),
        environment_id: input.context.environment_id.clone(),
        purpose: input.context.purpose.clone(),
        schema_version: input.context.schema_version.clone(),
    };

    let sqlite = SqliteMemoryStorage::open(storage_database_path)
        .map_err(|error| format!("cannot open SQLite storage: {error:?}"))?;

    let mut store = MemoryStore::new(sqlite);

    store
        .create_memory(memory.clone(), &input.event.scope_refs)
        .map_err(|error| format!("create_memory failed: {error:?}"))?;

    store
        .write_revision(
            RevisionWrite {
                memory_id: memory.memory_id.clone(),
                expected_current_version: None,
                revision,
                idempotency_key,
                request_digest: content_digest,
            },
            &input.event.scope_refs,
        )
        .map_err(|error| format!("write_revision failed: {error:?}"))?;

    // FTS5 is not a production search path: candidates come from a bounded,
    // deterministic lexical scan over canonical storage only.
    let authority_before = read_cli_authority_snapshot(
        storage_database_path,
        event_database_path,
        &identity,
        &BTreeSet::new(),
    )?;

    if !authority_before.authority_verified {
        return Err(
            "lexical fallback aborted: initial authority snapshot is unverified".to_owned(),
        );
    }

    let deadline = Instant::now() + lexical_config.timeout;

    let (store, collection) = collect_lexical_candidates(
        store,
        &identity,
        &input.payload,
        &recall_partition,
        &lexical_config,
        deadline,
    )?;

    // Keep the storage alive until candidate collection has completed.
    drop(store);

    // Re-read authority for every Memory the scan touched, not only the
    // candidates that survived ranking and truncation.
    let authority_after = read_cli_authority_snapshot(
        storage_database_path,
        event_database_path,
        &identity,
        &collection.scanned_memory_ids,
    )?;

    if !authority_snapshot_unchanged_for_scan(
        &authority_before,
        &authority_after,
        &collection.scanned_memory_ids,
    ) {
        return Err(
            "lexical fallback aborted: authority snapshot changed or a scanned target is fenced"
                .to_owned(),
        );
    }

    let (activation_candidates, activation_audit) = gate_candidates_with_activation_policy(
        &collection.candidates,
        &identity,
        &authority_after,
        collection.completeness != LexicalSearchCompleteness::Complete,
    )?;

    let mut audit_name = std::ffi::OsString::from(&output_path);
    audit_name.push(".activation-audit.jsonl");
    let audit_path = PathBuf::from(audit_name);

    persist_activation_audit(&audit_path, &activation_audit)?;

    if verbose {
        eprintln!(
            "activation_policy: retained={} audited={}",
            activation_candidates.len(),
            activation_audit.len(),
        );
    }

    let snapshot = build_context(
        identity.clone(),
        1,
        ContextBudget {
            max_entries: 64,
            max_rendered_bytes: 1_048_576,
        },
        activation_candidates,
    )
    .map_err(|error| format!("build_context failed: {error:?}"))?;

    // The admission ledger is per-run scratch, not a durable artifact: every
    // row it holds is keyed by this event (`work:{event_id}`,
    // `dependency:{event_id}`, `operation:{event_id}`), and no other verb reads
    // it. Making it durable would make the second compile of the same event
    // fail on a unique key rather than re-decide admission. So it stays
    // temporary; only the memory store is what a later process needs.
    let admission_database = TemporaryDatabase::new("admission");
    let stage = run_compiler_stage(CompilerStageRequest {
        intent: pending_intent,
        event_id: &input.event.event_id,
        source_ref: &input.event.source_id,
        scope: &scope,
        source_version_id: &source_version_id,
        derivative_version,
        publication_id: &publication_id,
        storage_path: storage_database_path,
        admission_path: admission_database.path(),
        issue_canonical_commit,
    })?;
    let notice = stage.notice();

    let mut sidecar_name = std::ffi::OsString::from(&output_path);
    sidecar_name.push(".compiler-status");
    let sidecar_path = PathBuf::from(sidecar_name);
    let sidecar_content = format!("{notice}\n");

    let output = snapshot
        .serialize()
        .map_err(|error| format!("cannot serialize ContextSnapshot: {error:?}"))?;
    fs::write(&output_path, &output)
        .map_err(|error| format!("cannot write output {}: {error}", output_path))?;

    let completeness_label = match collection.completeness {
        LexicalSearchCompleteness::Complete => "complete",
        LexicalSearchCompleteness::Truncated => "truncated",
    };

    if verbose {
        eprintln!(
            "candidate_collection: scanned_versions={} scanned_bytes={} matched_memories={} scope_rejected={} completeness={} candidates={}",
            collection.scanned_versions,
            collection.scanned_bytes,
            collection.matched_memories,
            collection.scope_rejected,
            completeness_label,
            collection.candidates.len(),
        );
    }

    let scope_bytes = serde_json::to_vec(&input.event.scope_refs)
        .map_err(|error| format!("cannot serialize scope fingerprint: {error}"))?;

    let scope_fingerprint = sha256_hex(&scope_bytes);

    let sample = serde_json::json!({
        "event_id": input.event.event_id.as_str(),
        "store": storage_database_path.display().to_string(),
        "scope_fingerprint": scope_fingerprint,
        "query_source": "event.payload",
        "retrieval": "lexical-fallback",
        "completeness": completeness_label,
        "scanned_versions": collection.scanned_versions,
        "scanned_bytes": collection.scanned_bytes,
        "matched_memories": collection.matched_memories,
        "candidate_count": collection.candidates.len(),
        "scope_rejected": collection.scope_rejected,
    });

    let mut samples_name = std::ffi::OsString::from(output_path.as_str());
    samples_name.push(".candidate-samples.jsonl");

    let samples_path = PathBuf::from(samples_name);

    let mut samples_file = std::fs::OpenOptions::new()
        .create(true)
        .append(true)
        .open(&samples_path)
        .map_err(|error| {
            format!(
                "cannot open candidate samples {}: {error}",
                samples_path.display()
            )
        })?;

    writeln!(
        samples_file,
        "{}",
        serde_json::to_string(&sample)
            .map_err(|error| format!("cannot serialize candidate sample: {error}"))?
    )
    .map_err(|error| {
        format!(
            "cannot append candidate sample {}: {error}",
            samples_path.display()
        )
    })?;

    // Context delivery is independent of the compiler publication gate.
    // Delivery failures are observable but must not change CLI success.
    let session_id = snapshot.identity.session_id.as_str();
    let delivery = delivery_adapter(delivery_root.as_deref())
        .and_then(|mut adapter| deliver_snapshot(adapter.as_mut(), session_id, &snapshot));
    match delivery {
        Ok((version, ApplyOutcome::Applied | ApplyOutcome::AlreadyApplied)) => {
            eprintln!("delivery applied remotely: session={session_id} version={version}");
        }
        Ok((
            version,
            ApplyOutcome::MaterializedLocally | ApplyOutcome::AlreadyMaterializedLocally,
        )) => {
            eprintln!("delivery materialized locally: session={session_id} version={version}");
        }
        Err(reason) => {
            eprintln!("delivery failed: {reason}");
        }
    }
    if let Err(error) = fs::write(&sidecar_path, sidecar_content.as_bytes()) {
        let _ = fs::remove_file(&output_path);
        return Err(format!(
            "cannot write compiler status {}: {error}",
            sidecar_path.display()
        ));
    }

    eprintln!("{notice}");

    if verbose {
        eprintln!("memory-domain: Event, Memory, Claim and MemoryVersion validated");
        if store_path.is_some() {
            eprintln!(
                "memory-storage-sqlite: persisted revision to {} (caller-owned, kept)",
                storage_database_path.display()
            );
        } else {
            eprintln!("memory-storage-sqlite: persisted revision to a temporary SQLite database");
        }
        eprintln!(
            "memory-store: create_memory -> write_revision -> FTS5 search -> read_current succeeded"
        );
        eprintln!(
            "memory-context: build_context produced {} entr(y/ies)",
            snapshot.total_entries()
        );
        eprintln!("memory-compiler reference version: {COMPILER_VERSION}");
        eprintln!("output: {} ({} bytes)", output_path, output.len());
    }

    Ok(())
}

/// The `forget` verb: record the canonical forget fence for one Memory, or for
/// one of its versions, in an existing memory database.
///
/// This is the production caller the forget facade was missing: every caller of
/// `MemoryStore::forget_*` used to live inside `#[cfg(test)]`, so no executable
/// path could forget anything. It writes the same `canonical_forget_fences` row
/// the read gate already consults, so a forgotten Memory reads as `Ok(None)`
/// afterwards. It adds no second fence and does not touch the event store's
/// namespace fence, whose reconciliation with the target fence is still an open
/// architecture question (GAP-06 / GAP-11).
fn run_forget(mut args: impl Iterator<Item = String>) -> Result<(), String> {
    let mut store_path: Option<PathBuf> = None;
    let mut scope_path: Option<PathBuf> = None;
    let mut memory_id: Option<String> = None;
    let mut version_id: Option<String> = None;
    let mut reason_digest: Option<String> = None;

    while let Some(argument) = args.next() {
        match argument.as_str() {
            "--store" => {
                store_path = Some(
                    args.next()
                        .ok_or_else(|| "--store requires a path".to_owned())?
                        .into(),
                );
            }
            "--scope" => {
                scope_path = Some(
                    args.next()
                        .ok_or_else(|| "--scope requires a path".to_owned())?
                        .into(),
                );
            }
            "--forget" => memory_id = args.next(),
            "--forget-version" => version_id = args.next(),
            "--forget-reason" => reason_digest = args.next(),
            _ => return Err(format!("unknown argument: {argument}\n{}", usage())),
        }
    }

    let store_path = store_path.ok_or_else(usage)?;
    let scope_path = scope_path.ok_or_else(usage)?;
    let memory_id = identifier(memory_id.ok_or_else(usage)?)?;
    let reason_digest = reason_digest.ok_or_else(usage)?;
    if reason_digest.trim().is_empty() {
        return Err("--forget-reason must not be empty".to_owned());
    }
    let scope_bytes = fs::read(&scope_path)
        .map_err(|error| format!("cannot read scope {}: {error}", scope_path.display()))?;
    let scope: Vec<ScopeRef> = serde_json::from_slice(&scope_bytes)
        .map_err(|error| format!("invalid scope JSON: {error}"))?;

    let sqlite = SqliteMemoryStorage::open(&store_path)
        .map_err(|error| format!("cannot open SQLite storage: {error:?}"))?;
    let mut store = MemoryStore::new(sqlite);

    let (target, detail, fence_sequence) = match version_id {
        Some(version_id) => {
            let version_id = identifier(version_id)?;
            let sequence = store
                .forget_version(&memory_id, &version_id, &reason_digest, &scope)
                .map_err(|error| format!("forget_version failed: {error:?}"))?;
            (
                "Version",
                format!(
                    "memory={} version={}",
                    memory_id.as_str(),
                    version_id.as_str()
                ),
                sequence,
            )
        }
        None => {
            let sequence = store
                .forget_memory(&memory_id, &reason_digest, &scope)
                .map_err(|error| format!("forget_memory failed: {error:?}"))?;
            ("Memory", format!("memory={}", memory_id.as_str()), sequence)
        }
    };

    println!("forget applied: target={target} {detail} fence_sequence={fence_sequence}");
    Ok(())
}

fn run_forget_authoritative(mut args: impl Iterator<Item = String>) -> Result<(), String> {
    use memory_storage_sqlite::{AuthoritativeCanonicalFence, CanonicalFenceTargetKind};
    let mut store_path: Option<PathBuf> = None;
    let mut scope_path: Option<PathBuf> = None;
    let mut memory_id: Option<String> = None;
    let mut version_id: Option<String> = None;
    let mut d_fence_generation: Option<u64> = None;
    let mut d_commit_cursor: Option<u64> = None;
    let mut i_permission_epoch: Option<u64> = None;
    let mut forget_reason: Option<String> = None;

    while let Some(arg) = args.next() {
        let value = || format!("missing value for {arg}");

        match arg.as_str() {
            "--store" => {
                store_path = Some(PathBuf::from(args.next().ok_or_else(value)?));
            }
            "--scope" => {
                scope_path = Some(PathBuf::from(args.next().ok_or_else(value)?));
            }
            "--forget" => {
                memory_id = Some(args.next().ok_or_else(value)?);
            }
            "--forget-version" => {
                version_id = Some(args.next().ok_or_else(value)?);
            }
            "--d-fence-generation" => {
                d_fence_generation = Some(
                    args.next()
                        .ok_or_else(value)?
                        .parse::<u64>()
                        .map_err(|error| format!("invalid --d-fence-generation: {error}"))?,
                );
            }
            "--d-commit-cursor" => {
                d_commit_cursor = Some(
                    args.next()
                        .ok_or_else(value)?
                        .parse::<u64>()
                        .map_err(|error| format!("invalid --d-commit-cursor: {error}"))?,
                );
            }
            "--i-permission-epoch" => {
                i_permission_epoch = Some(
                    args.next()
                        .ok_or_else(value)?
                        .parse::<u64>()
                        .map_err(|error| format!("invalid --i-permission-epoch: {error}"))?,
                );
            }
            "--forget-reason" => {
                forget_reason = Some(args.next().ok_or_else(value)?);
            }
            _ => return Err(usage()),
        }
    }

    let store_path = store_path.ok_or_else(usage)?;
    let scope_path = scope_path.ok_or_else(usage)?;
    let memory_id = identifier(memory_id.ok_or_else(usage)?)?;
    let d_fence_generation = d_fence_generation.ok_or_else(usage)?;
    let d_commit_cursor = d_commit_cursor.ok_or_else(usage)?;
    let i_permission_epoch = i_permission_epoch.ok_or_else(usage)?;

    let reason_digest = forget_reason
        .filter(|reason| !reason.trim().is_empty())
        .ok_or_else(|| "--forget-reason must be non-empty".to_string())?;

    let (target_kind, target_id, target) = if let Some(version_id) = version_id {
        let version_id = identifier(version_id)?;
        (CanonicalFenceTargetKind::Version, version_id, "Version")
    } else {
        (
            CanonicalFenceTargetKind::Memory,
            memory_id.clone(),
            "Memory",
        )
    };

    let scope_bytes =
        fs::read(&scope_path).map_err(|error| format!("failed to read scope file: {error}"))?;

    let scope: Vec<ScopeRef> = serde_json::from_slice(&scope_bytes)
        .map_err(|error| format!("invalid scope JSON: {error}"))?;

    let fence = AuthoritativeCanonicalFence {
        target_kind,
        target_id,
        memory_id,
        d_fence_generation,
        d_commit_cursor,
        i_permission_epoch,
        reason_digest,
    };

    let mut storage = SqliteMemoryStorage::open(&store_path)
        .map_err(|error| format!("failed to open memory store: {error:?}"))?;

    let result = storage
        .apply_authoritative_forget_fence(&fence, &scope)
        .map_err(|error| format!("authoritative forget failed: {error:?}"))?;

    println!(
        "authoritative forget applied: target={target} max_d_fence_generation={} max_i_permission_epoch={}",
        result.max_d_fence_generation,
        result.max_i_permission_epoch,
    );

    Ok(())
}

fn run_restore_authoritative(mut args: impl Iterator<Item = String>) -> Result<(), String> {
    use memory_event_store_sqlite::authoritative_fence::{
        AuthoritativeFenceProjection, AuthoritativeForgetFence, AuthorityRestoreGate,
        D_AUTHORITY_ISSUER,
    };

    let mut fence_path = None;
    let mut backup_path = None;
    let mut live_path = None;
    let mut required_d_generation = None;
    let mut required_i_epoch = None;

    while let Some(arg) = args.next() {
        match arg.as_str() {
            "--fence" => fence_path = args.next(),
            "--backup" => backup_path = args.next(),
            "--live" => live_path = args.next(),
            "--required-d-generation" => {
                required_d_generation = Some(
                    args.next()
                        .ok_or_else(usage)?
                        .parse::<u64>()
                        .map_err(|error| format!("{error:?}"))?,
                );
            }
            "--required-i-epoch" => {
                required_i_epoch = Some(
                    args.next()
                        .ok_or_else(usage)?
                        .parse::<u64>()
                        .map_err(|error| format!("{error:?}"))?,
                );
            }
            _ => return Err(usage()),
        }
    }

    let fence_path = fence_path.ok_or_else(usage)?;
    let backup_path = backup_path.ok_or_else(usage)?;
    let live_path = live_path.ok_or_else(usage)?;
    let required_d_fence_generation = required_d_generation.ok_or_else(usage)?;
    let required_i_permission_epoch = required_i_epoch.ok_or_else(usage)?;

    let fence =
        AuthoritativeForgetFence::open(&fence_path).map_err(|error| format!("{error:?}"))?;

    // The fence is per namespace, so the operator-declared D generation and I
    // epoch are applied to every namespace that carries a projection. Storage
    // supplies the cursor and digest it already holds; it never invents them.
    let required_projections = fence
        .projections()
        .map_err(|error| format!("{error:?}"))?
        .into_iter()
        .map(|stored| AuthoritativeFenceProjection {
            namespace_key: stored.namespace_key,
            issuer: D_AUTHORITY_ISSUER.to_owned(),
            d_fence_generation: required_d_fence_generation,
            d_commit_cursor: stored.d_commit_cursor,
            i_permission_epoch: required_i_permission_epoch,
            reason_digest: stored.reason_digest,
        })
        .collect();

    let purged = fence
        .restore_backup_with_gate(
            &backup_path,
            &live_path,
            &AuthorityRestoreGate {
                required_targets: Vec::new(),
                required_projections,
            },
        )
        .map_err(|error| format!("{error:?}"))?;

    println!(
        "authoritative restore applied: purged={purged} required_d_generation={required_d_fence_generation} required_i_epoch={required_i_permission_epoch}"
    );

    Ok(())
}

/// Bounded lexical fallback configuration (RT-02 / NT-05).
///
/// Every budget is read from this struct; the collector never carries a
/// literal limit at its call site.
#[derive(Clone, Debug)]
struct LexicalFallbackConfig {
    max_scan_bytes: usize,
    max_versions: usize,
    max_tokens: usize,
    max_candidates: usize,
    timeout: Duration,
    page_size: usize,
}

impl LexicalFallbackConfig {
    fn from_cli(
        recall_limit: usize,
        max_scan_bytes: usize,
        max_versions: usize,
        max_tokens: usize,
        max_candidates: Option<usize>,
        timeout_ms: u64,
        page_size: usize,
    ) -> Result<Self, String> {
        let config = Self {
            max_scan_bytes,
            max_versions,
            max_tokens,
            max_candidates: max_candidates.unwrap_or(recall_limit),
            timeout: Duration::from_millis(timeout_ms),
            page_size,
        };

        if config.max_scan_bytes == 0 {
            return Err("--lexical-max-scan-bytes must be greater than zero".to_owned());
        }

        if config.max_versions == 0 {
            return Err("--lexical-max-versions must be greater than zero".to_owned());
        }

        if config.max_tokens == 0 {
            return Err("--lexical-max-tokens must be greater than zero".to_owned());
        }

        if config.max_candidates == 0 {
            return Err("--lexical-max-candidates must be greater than zero".to_owned());
        }

        if config.timeout.is_zero() {
            return Err("--lexical-max-timeout-ms must be greater than zero".to_owned());
        }

        if config.page_size == 0 {
            return Err("--lexical-page-size must be greater than zero".to_owned());
        }

        Ok(config)
    }
}

/// Whether a lexical scan covered everything its budgets allowed.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
enum LexicalSearchCompleteness {
    Complete,
    Truncated,
}

/// Result of one bounded lexical scan.
struct LexicalCandidateCollection {
    candidates: Vec<ContextCandidate>,
    /// Every Memory the scan touched, including scope-rejected and truncated
    /// ones. Final authority revalidation covers this whole set.
    scanned_memory_ids: BTreeSet<OpaqueId>,
    scanned_versions: usize,
    scanned_bytes: usize,
    matched_memories: usize,
    scope_rejected: usize,
    completeness: LexicalSearchCompleteness,
}

impl LexicalCandidateCollection {
    fn truncated() -> Self {
        Self {
            candidates: Vec::new(),
            scanned_memory_ids: BTreeSet::new(),
            scanned_versions: 0,
            scanned_bytes: 0,
            matched_memories: 0,
            scope_rejected: 0,
            completeness: LexicalSearchCompleteness::Truncated,
        }
    }
}

/// Deterministic lexical tokenization: Unicode alphanumeric runs, lowercased.
fn lexical_tokens(text: &str) -> Vec<String> {
    text.split(|character: char| !character.is_alphanumeric())
        .filter(|token| !token.is_empty())
        .map(str::to_lowercase)
        .collect()
}

/// `(distinct matched query tokens, total occurrences)` for one candidate text.
fn lexical_match_score(query_tokens: &[String], text: &str) -> Option<(usize, usize)> {
    let tokens = lexical_tokens(text);

    let mut matched_tokens = 0usize;
    let mut occurrences = 0usize;

    for query_token in query_tokens {
        let count = tokens.iter().filter(|token| *token == query_token).count();
        if count > 0 {
            matched_tokens += 1;
            occurrences += count;
        }
    }

    if matched_tokens == 0 {
        None
    } else {
        Some((matched_tokens, occurrences))
    }
}

/// Collect candidates with a bounded, deterministic scan of canonical storage.
///
/// FTS5 is deliberately absent: ordering and admission come from this scan.
fn collect_lexical_candidates(
    store: MemoryStore<SqliteMemoryStorage>,
    identity: &ContextIdentity,
    query_text: &str,
    partition_id: &str,
    config: &LexicalFallbackConfig,
    deadline: Instant,
) -> Result<(MemoryStore<SqliteMemoryStorage>, LexicalCandidateCollection), String> {
    if identity.scope_refs.is_empty() {
        return Err("lexical fallback requires at least one identity scope".to_owned());
    }

    if query_text.trim().is_empty() {
        return Err("candidate query must not be empty".to_owned());
    }

    let query_tokens = lexical_tokens(query_text);

    if query_tokens.is_empty() {
        return Err("event.payload contains no searchable terms".to_owned());
    }

    let sqlite = store.into_storage();

    if query_tokens.len() > config.max_tokens || Instant::now() >= deadline {
        return Ok((
            MemoryStore::new(sqlite),
            LexicalCandidateCollection::truncated(),
        ));
    }

    let mut after = None;
    let mut scanned_memory_ids = BTreeSet::new();
    let mut scanned_versions = 0usize;
    let mut scanned_bytes = 0usize;
    let mut scope_rejected = 0usize;
    let mut matched_memories = 0usize;
    let mut collected: Vec<(usize, usize, ContextCandidate)> = Vec::new();
    let mut completeness = LexicalSearchCompleteness::Complete;

    'pages: loop {
        if Instant::now() >= deadline {
            completeness = LexicalSearchCompleteness::Truncated;
            break;
        }

        let page = sqlite
            .list_changes(after, &identity.scope_refs, config.page_size)
            .map_err(|error| format!("list_changes failed: {error:?}"))?;

        if page.records.is_empty() {
            break;
        }

        for record in &page.records {
            if Instant::now() >= deadline {
                completeness = LexicalSearchCompleteness::Truncated;
                break 'pages;
            }

            // Historical revisions of one Memory are free: they neither consume
            // max_versions nor trigger another read.
            if scanned_memory_ids.contains(&record.memory_id) {
                continue;
            }

            if scanned_versions >= config.max_versions {
                completeness = LexicalSearchCompleteness::Truncated;
                break 'pages;
            }

            scanned_memory_ids.insert(record.memory_id.clone());
            scanned_versions += 1;

            let memory = sqlite
                .read_memory(&record.memory_id, &identity.scope_refs)
                .map_err(|error| format!("read_memory failed: {error:?}"))?;

            let Some(memory) = memory else {
                continue;
            };

            // Storage intersects scopes; context construction needs full
            // containment, so enforce the stronger rule here.
            if !scope_set_contains_all(&memory.scope_refs, &identity.scope_refs) {
                scope_rejected += 1;
                continue;
            }

            if memory.lifecycle_state != MemoryLifecycle::Active
                && memory.lifecycle_state != MemoryLifecycle::Consolidated
            {
                continue;
            }

            let current = sqlite
                .read_current(&record.memory_id, &identity.scope_refs)
                .map_err(|error| format!("read_current failed: {error:?}"))?;

            let Some(current) = current else {
                continue;
            };

            let Some(claim) = current.claims.first() else {
                continue;
            };

            if !scope_set_contains_all(&claim.scope_refs, &identity.scope_refs) {
                scope_rejected += 1;
                continue;
            }

            // Budget the text before joining it, never after.
            let text_bytes = claim
                .predicate
                .len()
                .saturating_add(claim.object_value.len())
                .saturating_add(
                    claim
                        .qualifiers
                        .iter()
                        .fold(0usize, |total, value| total.saturating_add(value.len())),
                );

            if text_bytes > config.max_scan_bytes.saturating_sub(scanned_bytes) {
                completeness = LexicalSearchCompleteness::Truncated;
                break 'pages;
            }

            scanned_bytes += text_bytes;

            let searchable_text = std::iter::once(claim.predicate.as_str())
                .chain(std::iter::once(claim.object_value.as_str()))
                .chain(claim.qualifiers.iter().map(String::as_str))
                .collect::<Vec<_>>()
                .join(" ");

            let Some((matched_tokens, occurrences)) =
                lexical_match_score(&query_tokens, &searchable_text)
            else {
                continue;
            };

            matched_memories += 1;

            collected.push((
                matched_tokens,
                occurrences,
                candidate_from_revision(
                    &current,
                    &memory.lifecycle_state,
                    format!("Lexical fallback recall for partition {partition_id}"),
                )?,
            ));

            if collected.len() >= config.max_candidates {
                completeness = LexicalSearchCompleteness::Truncated;
                break 'pages;
            }
        }

        after = page.next_cursor;

        if after.is_none() {
            break;
        }
    }

    // Deterministic ordering: score, then stable identity tie-breakers.
    collected.sort_by(
        |(a_matched, a_occurrences, a), (b_matched, b_occurrences, b)| {
            b_matched
                .cmp(a_matched)
                .then_with(|| b_occurrences.cmp(a_occurrences))
                .then_with(|| a.memory_id.as_str().cmp(b.memory_id.as_str()))
                .then_with(|| {
                    a.memory_version_id
                        .as_str()
                        .cmp(b.memory_version_id.as_str())
                })
        },
    );

    if collected.len() > config.max_candidates {
        collected.truncate(config.max_candidates);
        completeness = LexicalSearchCompleteness::Truncated;
    }

    let candidates: Vec<ContextCandidate> = collected
        .into_iter()
        .map(|(_, _, candidate)| candidate)
        .collect();

    Ok((
        MemoryStore::new(sqlite),
        LexicalCandidateCollection {
            candidates,
            scanned_memory_ids,
            scanned_versions,
            scanned_bytes,
            matched_memories,
            scope_rejected,
            completeness,
        },
    ))
}

/// Build one ContextCandidate from the current stored revision.
///
/// A Memory contributes at most one ContextCandidate. The first stored Claim
/// is retained as the entry representation, matching the previous CLI
/// behavior.
fn candidate_from_revision(
    revision: &MemoryVersion,
    memory_lifecycle: &MemoryLifecycle,
    activation_reason: String,
) -> Result<ContextCandidate, String> {
    let claim = revision
        .claims
        .first()
        .ok_or_else(|| "stored revision contains no Claim".to_owned())?;

    let rendered_content =
        serde_json::to_string(claim).map_err(|error| format!("cannot serialize Claim: {error}"))?;

    Ok(ContextCandidate {
        entry_id: claim.claim_id.clone(),
        memory_id: revision.memory_id.clone(),
        memory_version_id: revision.memory_version_id.clone(),
        memory_lifecycle: memory_lifecycle.clone(),
        scope_refs: claim.scope_refs.clone(),
        tier: ContextTier::P0,
        priority: 0,
        activation_reason,
        content_hash: memory_context::content_hash_for(&rendered_content),
        rendered_content,
        source_refs: revision.source_refs.clone(),
        evidence_refs: claim.evidence_refs.clone(),
        epistemic_qualifiers: claim.qualifiers.clone(),
    })
}

/// Produces bare SHA-256 hex for non-content_hash digests such as payload_digest
/// and content_digest. Context entry content_hash values use memory_context::content_hash_for.
fn sha256_hex(bytes: &[u8]) -> String {
    const HEX: &[u8; 16] = b"0123456789abcdef";
    let digest = Sha256::digest(bytes);
    let mut output = String::with_capacity(64);
    for byte in digest {
        output.push(HEX[(byte >> 4) as usize] as char);
        output.push(HEX[(byte & 0x0f) as usize] as char);
    }
    output
}

/// Authority values read from the authoritative Forget Fence projection.
#[derive(Clone)]
struct CliAuthoritySnapshot {
    active_forget_fence_cursor: u64,
    required_commit_cursor: u64,
    required_permission_epoch: u64,
    fenced_memory_ids: BTreeSet<String>,
    authority_verified: bool,
}

/// Read both authoritative fence stores used by the production Forget paths.
///
/// `SqliteMemoryStorage` contains canonical Memory/Version target fences and
/// their D/I watermarks. `AuthoritativeForgetFence` contains EventStore
/// namespace projections and target projections. A successful snapshot
/// requires both stores to open and every requested read to succeed.
fn read_cli_authority_snapshot(
    storage_database_path: &Path,
    event_database_path: &Path,
    identity: &ContextIdentity,
    scanned_memory_ids: &BTreeSet<OpaqueId>,
) -> Result<CliAuthoritySnapshot, String> {
    let storage = SqliteMemoryStorage::open(storage_database_path)
        .map_err(|error| format!("cannot open authoritative memory storage: {error:?}"))?;

    let storage_watermarks = storage
        .canonical_authority_watermarks()
        .map_err(|error| format!("cannot read canonical authority watermarks: {error:?}"))?;

    let storage_commit_cursor = storage
        .max_canonical_commit_cursor()
        .map_err(|error| format!("cannot read canonical target commit cursor: {error:?}"))?;

    let fence_store = AuthoritativeForgetFence::open(event_database_path)
        .map_err(|error| format!("cannot open authoritative Forget Fence: {error}"))?;

    let mut active_forget_fence_cursor = storage_watermarks.max_d_fence_generation;
    let mut required_commit_cursor = storage_commit_cursor;
    let mut required_permission_epoch = storage_watermarks.max_i_permission_epoch;
    let mut fenced_memory_ids = BTreeSet::new();

    for scope in &identity.scope_refs {
        let namespace_key = scope.scope_id.as_str();

        let namespace_fenced = fence_store
            .is_namespace_fenced(namespace_key)
            .map_err(|error| {
                format!(
                    "cannot check namespace Forget Fence {}: {error}",
                    namespace_key
                )
            })?;

        let projection = fence_store.projection_for(namespace_key).map_err(|error| {
            format!(
                "cannot read authoritative projection {}: {error}",
                namespace_key
            )
        })?;

        if let Some(projection) = projection {
            if projection.issuer != D_AUTHORITY_ISSUER {
                return Err(format!(
                    "namespace {} has a non-D-authoritative Forget Fence projection",
                    namespace_key
                ));
            }

            active_forget_fence_cursor =
                active_forget_fence_cursor.max(projection.d_fence_generation);
            required_commit_cursor = required_commit_cursor.max(projection.d_commit_cursor);
            required_permission_epoch =
                required_permission_epoch.max(projection.i_permission_epoch);
        } else if namespace_fenced {
            return Err(format!(
                "namespace {} reports a Forget Fence but has no readable projection",
                namespace_key
            ));
        }

        if namespace_fenced {
            for memory_id in scanned_memory_ids {
                fenced_memory_ids.insert(memory_id.as_str().to_owned());
            }
        }
    }

    for memory_id in scanned_memory_ids {
        let memory_id_str = memory_id.as_str();

        let storage_memory_fenced = storage
            .is_canonical_target_fenced(StorageCanonicalFenceTargetKind::Memory, memory_id_str)
            .map_err(|error| {
                format!("cannot check storage Memory target fence {memory_id_str}: {error:?}")
            })?;

        let event_memory_fenced = fence_store
            .is_target_fenced(CanonicalFenceTargetKind::Memory, memory_id_str)
            .map_err(|error| {
                format!("cannot check EventStore Memory target fence {memory_id_str}: {error}")
            })?;

        if storage_memory_fenced || event_memory_fenced {
            fenced_memory_ids.insert(memory_id_str.to_owned());
            continue;
        }

        let current = storage
            .read_current(memory_id, &identity.scope_refs)
            .map_err(|error| {
                format!(
                    "cannot reread current revision for scanned Memory {memory_id_str}: {error:?}"
                )
            })?;

        let Some(current) = current else {
            // A scanned Memory disappearing before final validation is not a
            // harmless miss: fail closed by recording it as fenced.
            fenced_memory_ids.insert(memory_id_str.to_owned());
            continue;
        };

        let version_id = current.memory_version_id.as_str();

        let storage_version_fenced = storage
            .is_canonical_target_fenced(StorageCanonicalFenceTargetKind::Version, version_id)
            .map_err(|error| {
                format!("cannot check storage Version target fence {version_id}: {error:?}")
            })?;

        let event_version_fenced = fence_store
            .is_target_fenced(CanonicalFenceTargetKind::Version, version_id)
            .map_err(|error| {
                format!("cannot check EventStore Version target fence {version_id}: {error}")
            })?;

        if storage_version_fenced || event_version_fenced {
            fenced_memory_ids.insert(memory_id_str.to_owned());
        }
    }

    Ok(CliAuthoritySnapshot {
        active_forget_fence_cursor,
        required_commit_cursor,
        required_permission_epoch,
        fenced_memory_ids,
        authority_verified: true,
    })
}

/// A scan is only admissible when authority did not move while it ran.
///
/// The scanned set is checked in full: a Memory that was fenced mid-scan must
/// abort the run even when ranking or truncation already dropped it.
fn authority_snapshot_unchanged_for_scan(
    before: &CliAuthoritySnapshot,
    after: &CliAuthoritySnapshot,
    scanned_memory_ids: &BTreeSet<OpaqueId>,
) -> bool {
    if !before.authority_verified || !after.authority_verified {
        return false;
    }

    if before.active_forget_fence_cursor != after.active_forget_fence_cursor {
        return false;
    }

    if before.required_commit_cursor != after.required_commit_cursor {
        return false;
    }

    if before.required_permission_epoch != after.required_permission_epoch {
        return false;
    }

    scanned_memory_ids.iter().all(|memory_id| {
        let id = memory_id.as_str();

        !before.fenced_memory_ids.contains(id) && !after.fenced_memory_ids.contains(id)
    })
}

/// Apply the deterministic activation policy to candidates admitted by the
/// lexical fallback.
///
/// Identity scopes are the sole source of required authorization scopes.
/// Candidate metadata may narrow a candidate to an identity scope, but may
/// never introduce or replace the identity's authorization requirements.
fn gate_candidates_with_activation_policy(
    candidates: &[ContextCandidate],
    identity: &ContextIdentity,
    authority: &CliAuthoritySnapshot,
    verified_index_has_gap: bool,
) -> Result<(Vec<ContextCandidate>, Vec<ActivationAuditRecord>), String> {
    if identity.scope_refs.is_empty() {
        return Err("activation policy requires at least one identity scope".to_owned());
    }

    let required_scopes: BTreeSet<String> = identity
        .scope_refs
        .iter()
        .map(|scope| scope.scope_id.as_str().to_owned())
        .collect();

    let now_unix_secs = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map_err(|error| format!("system clock is before Unix epoch: {error}"))?
        .as_secs();

    let engine = ActivationPolicyEngine::new(ActivationPolicyConfig {
        policy_id: "brain-cli-activation-gate".to_owned(),
        policy_version: "1".to_owned(),
        recommend_now_threshold_milli: 700,
        defer_threshold_milli: 400,
        max_risk_for_auto_inject_milli: 700,
        remaining_token_budget: 1_048_576,
    })
    .map_err(|error| format!("invalid activation policy configuration: {error:?}"))?;

    let gate = ActivationGateContext {
        required_scopes,
        required_permission_epoch: PermissionEpoch::new(authority.required_permission_epoch),
        required_commit_cursor: CanonicalCommitCursor(authority.required_commit_cursor),
        active_forget_fence_cursor: ForgetFenceCursor(authority.active_forget_fence_cursor),
        fenced_memory_ids: authority.fenced_memory_ids.clone(),
        verified_index_has_gap,
        authority_verified: authority.authority_verified,
        require_candidate_fence_proof: true,
        now_unix_secs,
    };

    let activation_candidates: Vec<ActivationCandidate> = candidates
        .iter()
        .map(|candidate| {
            let candidate_scope_id = candidate
                .scope_refs
                .iter()
                .find(|candidate_scope| {
                    identity.scope_refs.iter().any(|identity_scope| {
                        identity_scope.scope_id.as_str() == candidate_scope.scope_id.as_str()
                    })
                })
                .map(|scope| scope.scope_id.as_str().to_owned())
                .ok_or_else(|| {
                    format!(
                        "candidate {} has no scope matching identity scopes",
                        candidate.memory_id.as_str()
                    )
                })?;

            let lifecycle_eligible = candidate.memory_lifecycle == MemoryLifecycle::Active
                || candidate.memory_lifecycle == MemoryLifecycle::Consolidated;

            let has_unresolved_conflict = candidate.epistemic_qualifiers.iter().any(|q| {
                q.eq_ignore_ascii_case("disputed") || q.eq_ignore_ascii_case("conflicting")
            });
            let requires_explicit_recall = candidate.evidence_refs.is_empty();

            let features = ActivationFeatures {
                semantic_relevance_milli: 1_000,
                entity_match_milli: 1_000,
                temporal_relevance_milli: 1_000,
                decision_impact_milli: 1_000,
                risk_sensitivity_milli: 0,
                confidence_milli: 1_000,
                source_trust_milli: 1_000,
                evidence_balance: 1_000,
                estimated_tokens: candidate.rendered_content.len().max(1),
                already_in_context: false,
                has_unresolved_conflict,
                lifecycle_eligible,
                requires_explicit_recall,
            };

            Ok(ActivationCandidate {
                memory_id: candidate.memory_id.as_str().to_owned(),
                version_id: candidate.memory_version_id.as_str().to_owned(),
                scope_id: candidate_scope_id,
                canonical_cursor: CanonicalCommitCursor(authority.required_commit_cursor),
                forget_fence_cursor: Some(ForgetFenceCursor(authority.active_forget_fence_cursor)),
                permission_epoch: PermissionEpoch::new(authority.required_permission_epoch),
                conflict_set_id: None,
                evaluated_at_unix_secs: now_unix_secs,
                expires_at_unix_secs: None,
                features,
            })
        })
        .collect::<Result<Vec<_>, String>>()?;

    let decisions = engine.evaluate_batch(&activation_candidates, &gate);
    let mut retained_candidates = Vec::new();
    let mut audit_records = Vec::with_capacity(decisions.len());

    for (candidate, decision) in candidates.iter().zip(decisions) {
        audit_records.push(decision.to_audit_record());

        if decision.outcome == ActivationOutcome::RecommendNow {
            let mut retained = candidate.clone();
            if let Some(warning) = decision.conflict_warning {
                if !retained.epistemic_qualifiers.contains(&warning) {
                    retained.epistemic_qualifiers.push(warning);
                }
            }
            retained_candidates.push(retained);
        }
    }

    Ok((retained_candidates, audit_records))
}

/// Persist activation audit records as append-only structured JSONL.
fn persist_activation_audit(
    audit_path: &Path,
    records: &[ActivationAuditRecord],
) -> Result<(), String> {
    let mut audit_file = OpenOptions::new()
        .create(true)
        .append(true)
        .open(audit_path)
        .map_err(|error| {
            format!(
                "cannot open activation audit {}: {error}",
                audit_path.display()
            )
        })?;

    for record in records {
        let row = serde_json::json!({
            "policy_id": record.policy_id,
            "policy_version": record.policy_version,
            "memory_id": record.memory_id,
            "version_id": record.version_id,
            "outcome": format!("{:?}", record.outcome),
            "reason_codes": record.reason_codes
                .iter()
                .map(|reason| format!("{reason:?}"))
                .collect::<Vec<_>>(),
            "score_milli": record.score_milli,
            "conflict_warning": record.conflict_warning,
            "estimated_tokens": record.estimated_tokens,
            "permission_epoch": record.permission_epoch.value(),
            "forget_fence_cursor": record.forget_fence_cursor.map(|cursor| cursor.0),
            "evaluated_at_unix_secs": record.evaluated_at_unix_secs,
        });

        writeln!(
            audit_file,
            "{}",
            serde_json::to_string(&row)
                .map_err(|error| format!("cannot serialize activation audit: {error}"))?
        )
        .map_err(|error| {
            format!(
                "cannot write activation audit {}: {error}",
                audit_path.display()
            )
        })?;
    }

    Ok(())
}

fn usage() -> String {
    concat!(
        "usage: brain compile --input <event.json> --out <context.json> [--verbose]\n",
        "       [--store <memory.sqlite>] [--event-store <events.sqlite>]\n",
        "       [--recall-limit <n>] [--recall-partition <name>]\n",
        "         --store             write the memory database to this path and keep it.\n",
        "                             Without it the database is temporary and removed on exit.\n",
        "         --recall-limit      maximum FTS5 hits (default: 32).\n",
        "         --recall-partition  FTS5 watermark partition (default: brain-cli:stage-1-global).\n",
        "usage: brain forget --store <memory.sqlite> --scope <scope.json> ",
        "--forget <memory_id> --forget-reason <digest> [--forget-version <version_id>]\n",
        "usage: brain forget-authoritative --store <memory.sqlite> --scope <scope.json> ",
        "--forget <memory_id> [--forget-version <version_id>] --forget-reason <digest>\n",
        "       --d-fence-generation <n> --d-commit-cursor <n> --i-permission-epoch <n>\n",
        "usage: brain restore-authoritative --fence <fence.json> --backup <path> ",
        "--live <path> --required-d-generation <n> --required-i-epoch <n>"
    )
    .to_owned()
}

#[cfg(test)]
mod tests {
    use super::*;
    use memory_context::{select_within_budget, SelectionDropReason};
    use memory_domain::{EpistemicStatus, ScopeKind};
    use std::collections::HashSet;

    const TEST_PARTITION: &str = "brain-cli:test-global";

    fn test_id(value: &str) -> OpaqueId {
        OpaqueId::new(value).unwrap()
    }

    fn test_scope(name: &str) -> ScopeRef {
        ScopeRef {
            scope_id: test_id(&format!("scope-{name}")),
            scope_kind: ScopeKind::User,
            namespace_key: format!("user:{name}"),
        }
    }

    fn test_identity(scopes: Vec<ScopeRef>) -> ContextIdentity {
        ContextIdentity {
            context_id: test_id("context-test"),
            scope_refs: scopes,
            agent_id: test_id("agent-test"),
            agent_instance_id: test_id("agent-instance-test"),
            session_id: test_id("session-test"),
            task_id: None,
            environment_id: None,
            purpose: "candidate-collection-test".into(),
            schema_version: "1".into(),
        }
    }

    fn activation_test_candidate(scope: &ScopeRef, memory_name: &str) -> ContextCandidate {
        ContextCandidate {
            entry_id: test_id(&format!("entry-{memory_name}")),
            memory_id: test_id(memory_name),
            memory_version_id: test_id(&format!("version-{memory_name}")),
            memory_lifecycle: MemoryLifecycle::Active,
            scope_refs: vec![scope.clone()],
            tier: ContextTier::P0,
            priority: 0,
            activation_reason: "FTS5 test recall".to_owned(),
            rendered_content: "activation policy test content".to_owned(),
            source_refs: vec![test_id(&format!("source-{memory_name}"))],
            evidence_refs: vec![test_id(&format!("evidence-{memory_name}"))],
            epistemic_qualifiers: vec!["observed".to_owned()],
            content_hash: "test-content-hash".to_owned(),
        }
    }

    /// Persist one genuine Memory and one genuine MemoryVersion through
    /// MemoryStore. Returns the stored version ID and serialized index text.
    fn write_test_memory(
        store: &mut MemoryStore<SqliteMemoryStorage>,
        memory_name: &str,
        entry_name: &str,
        scopes: &[ScopeRef],
        sources: &[&str],
    ) -> (String, String) {
        let memory_id = test_id(memory_name);
        let version_id = test_id(&format!("version-{memory_name}"));

        let memory = Memory {
            memory_id: memory_id.clone(),
            memory_kind: "knowledge".into(),
            scope_refs: scopes.to_vec(),
            current_version_id: None,
            lifecycle_state: MemoryLifecycle::Active,
            retention_class: "default".into(),
            sensitivity: "normal".into(),
            created_at: "2026-12-01T00:00:00Z".into(),
            updated_at: "2026-12-01T00:00:00Z".into(),
        };

        let claim = Claim {
            claim_id: test_id(entry_name),
            subject_ref: test_id(&format!("subject-{memory_name}")),
            predicate: "contains".into(),
            object_value: format!("needle searchable content {memory_name}"),
            polarity: "affirm".into(),
            epistemic_status: EpistemicStatus::Observed,
            confidence: None,
            temporal_ref: None,
            asserted_at: "2026-12-01T00:00:00Z".into(),
            scope_refs: scopes.to_vec(),
            qualifiers: vec!["observed".into()],
            evidence_refs: vec![test_id(&format!("evidence-{memory_name}"))],
        };

        let revision = MemoryVersion {
            memory_version_id: version_id.clone(),
            memory_id: memory_id.clone(),
            version_number: 1,
            parent_version_id: None,
            created_at: "2026-12-01T00:00:00Z".into(),
            author_kind: "test".into(),
            change_reason: "initial test revision".into(),
            claims: vec![claim],
            entity_refs: Vec::new(),
            relation_refs: Vec::new(),
            source_refs: sources.iter().map(|source| test_id(source)).collect(),
            provenance_refs: Vec::new(),
            content_digest: format!("digest-{memory_name}"),
            schema_version: "1".into(),
        };

        store.create_memory(memory, scopes).unwrap();

        store
            .write_revision(
                RevisionWrite {
                    memory_id: memory_id.clone(),
                    expected_current_version: None,
                    revision,
                    idempotency_key: format!("test:{memory_name}"),
                    request_digest: format!("digest-{memory_name}"),
                },
                scopes,
            )
            .unwrap();

        (
            memory_id.as_str().to_owned(),
            version_id.as_str().to_owned(),
        )
    }

    /// A lexical scan fixture config: generous budgets unless a test narrows one.
    fn lexical_test_config() -> LexicalFallbackConfig {
        LexicalFallbackConfig::from_cli(
            DEFAULT_RECALL_LIMIT,
            DEFAULT_LEXICAL_MAX_SCAN_BYTES,
            DEFAULT_LEXICAL_MAX_VERSIONS,
            DEFAULT_LEXICAL_MAX_TOKENS,
            None,
            DEFAULT_LEXICAL_TIMEOUT_MS,
            DEFAULT_LEXICAL_PAGE_SIZE,
        )
        .unwrap()
    }

    fn collect_test_candidates(
        store: MemoryStore<SqliteMemoryStorage>,
        identity: &ContextIdentity,
        config: &LexicalFallbackConfig,
    ) -> (MemoryStore<SqliteMemoryStorage>, LexicalCandidateCollection) {
        let deadline = Instant::now() + config.timeout;

        collect_lexical_candidates(store, identity, "needle", TEST_PARTITION, config, deadline)
            .unwrap()
    }

    #[test]
    fn sha256_output_is_stable() {
        assert_eq!(
            sha256_hex(b"abc"),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
        );
    }

    /// Five real SQLite-backed Memories must enter build_context.
    ///
    /// This test additionally verifies marginal coverage selection. The first
    /// four entry IDs have only one shared coverage unit. The lexicographically
    /// last entry has two independent units. A simple first-N truncation would
    /// miss those two units; greedy marginal selection must select z-high.
    #[test]
    fn build_context_with_multiple_candidates() {
        let scope = test_scope("multi");
        let identity = test_identity(vec![scope.clone()]);
        let sqlite = SqliteMemoryStorage::in_memory().unwrap();
        let mut store = MemoryStore::new(sqlite);

        write_test_memory(
            &mut store,
            "memory-low-a",
            "a-low-a",
            std::slice::from_ref(&scope),
            &["shared-source"],
        );

        write_test_memory(
            &mut store,
            "memory-low-b",
            "b-low-b",
            std::slice::from_ref(&scope),
            &["shared-source"],
        );

        write_test_memory(
            &mut store,
            "memory-low-c",
            "m-low-c",
            std::slice::from_ref(&scope),
            &["shared-source"],
        );

        write_test_memory(
            &mut store,
            "memory-low-d",
            "n-low-d",
            std::slice::from_ref(&scope),
            &["shared-source"],
        );

        write_test_memory(
            &mut store,
            "memory-high",
            "z-high",
            std::slice::from_ref(&scope),
            &["independent-source-1", "independent-source-2"],
        );

        let (store, collection) = collect_test_candidates(store, &identity, &lexical_test_config());

        assert_eq!(collection.completeness, LexicalSearchCompleteness::Complete);
        assert_eq!(collection.scanned_versions, 5);
        assert_eq!(collection.matched_memories, 5);
        assert_eq!(collection.candidates.len(), 5);

        let snapshot = build_context(
            identity.clone(),
            1,
            ContextBudget {
                max_entries: 64,
                max_rendered_bytes: 1_048_576,
            },
            collection.candidates.clone(),
        )
        .unwrap();

        assert_eq!(snapshot.total_entries(), 5);

        let selection = select_within_budget(
            &identity,
            &ContextBudget {
                max_entries: 3,
                max_rendered_bytes: 1_048_576,
            },
            collection.candidates,
        )
        .unwrap();

        assert_eq!(selection.selected.len(), 2);
        assert!(!selection.dropped.is_empty());

        let selected_ids: Vec<&str> = selection
            .selected
            .iter()
            .map(|candidate| candidate.entry_id.as_str())
            .collect();

        // The high-gain candidate must defeat the four earlier entry IDs.
        assert!(selected_ids.contains(&"z-high"));

        // The two independent source units plus the shared source unit.
        // Greedy coverage is 3; simple truncation of the first two low-gain
        // candidates would cover only 1.
        assert_eq!(selection.coverage.total_units, 3);
        assert_eq!(selection.coverage.covered_units, 3);
        assert_eq!(selection.coverage.uncovered_units, 0);

        assert!(selection
            .dropped
            .iter()
            .any(|dropped| dropped.reason == SelectionDropReason::ZeroMarginalGain));

        drop(store);
    }

    /// The production collector must return multiple different SQLite-backed
    /// Memories, not repeated Claims from one Memory.
    #[test]
    fn lexical_candidate_collection_is_not_singleton() {
        let scope = test_scope("production");
        let identity = test_identity(vec![scope.clone()]);
        let sqlite = SqliteMemoryStorage::in_memory().unwrap();
        let mut store = MemoryStore::new(sqlite);

        for index in 0..5 {
            write_test_memory(
                &mut store,
                &format!("production-memory-{index}"),
                &format!("production-claim-{index}"),
                std::slice::from_ref(&scope),
                &[&format!("production-source-{index}")],
            );
        }

        let (store, collection) = collect_test_candidates(store, &identity, &lexical_test_config());

        assert!(collection.candidates.len() > 1);
        assert_eq!(collection.scanned_versions, 5);
        assert_eq!(collection.candidates.len(), 5);

        let unique_ids: HashSet<&str> = collection
            .candidates
            .iter()
            .map(|candidate| candidate.memory_id.as_str())
            .collect();

        assert_eq!(unique_ids.len(), collection.candidates.len());

        drop(store);
    }

    /// Storage scope intersection is insufficient for context admission.
    /// A Memory intersecting only one of two requested scopes must be rejected
    /// by the collector's full containment check.
    #[test]
    fn lexical_candidate_collection_respects_scope() {
        let scope_a = test_scope("scope-a");
        let scope_b = test_scope("scope-b");

        let identity = test_identity(vec![scope_a.clone(), scope_b.clone()]);
        let sqlite = SqliteMemoryStorage::in_memory().unwrap();
        let mut store = MemoryStore::new(sqlite);

        write_test_memory(
            &mut store,
            "scope-boundary-memory",
            "scope-boundary-claim",
            std::slice::from_ref(&scope_a),
            &["scope-boundary-source"],
        );

        let (store, collection) = collect_test_candidates(store, &identity, &lexical_test_config());

        // Storage admits the row (intersection is non-empty), but full
        // containment rejects it before ContextCandidate construction.
        assert_eq!(collection.scanned_versions, 1);
        assert_eq!(collection.scope_rejected, 1);
        assert!(collection.candidates.is_empty());

        drop(store);
    }

    /// One genuine Memory with several historical revisions must yield exactly
    /// one candidate, built from the current revision.
    #[test]
    fn lexical_candidate_collection_deduplicates_memory_history() {
        let scope = test_scope("duplicates");
        let identity = test_identity(vec![scope.clone()]);
        let sqlite = SqliteMemoryStorage::in_memory().unwrap();
        let mut store = MemoryStore::new(sqlite);

        let (memory_id, version_id) = write_test_memory(
            &mut store,
            "duplicate-memory",
            "duplicate-claim",
            std::slice::from_ref(&scope),
            &["duplicate-source"],
        );

        let memory_opaque_id = test_id(&memory_id);

        for revision_number in 2..=3 {
            let mut revision = store
                .read_current(&memory_opaque_id, std::slice::from_ref(&scope))
                .unwrap()
                .unwrap();

            let previous_version = revision.memory_version_id.clone();

            revision.memory_version_id =
                test_id(&format!("version-duplicate-memory-{revision_number}"));
            revision.parent_version_id = Some(previous_version.clone());
            revision.version_number = revision_number;
            revision.content_digest = format!("digest-duplicate-memory-{revision_number}");

            store
                .write_revision(
                    RevisionWrite {
                        memory_id: memory_opaque_id.clone(),
                        expected_current_version: Some(previous_version),
                        revision,
                        idempotency_key: format!("test:duplicate-memory:{revision_number}"),
                        request_digest: format!("digest-duplicate-memory-{revision_number}"),
                    },
                    std::slice::from_ref(&scope),
                )
                .unwrap();
        }

        let (store, collection) = collect_test_candidates(store, &identity, &lexical_test_config());

        assert_eq!(collection.candidates.len(), 1);
        assert_eq!(collection.scanned_versions, 1);
        assert_eq!(collection.candidates[0].memory_id.as_str(), memory_id);
        assert_ne!(
            collection.candidates[0].memory_version_id.as_str(),
            version_id
        );

        drop(store);
    }

    /// Empty identity scopes must never degrade into a global scan.
    #[test]
    fn lexical_fallback_rejects_empty_identity_scope() {
        let scope = test_scope("lexical-empty-scopes");
        let mut identity = test_identity(vec![scope.clone()]);
        identity.scope_refs.clear();

        let sqlite = SqliteMemoryStorage::in_memory().unwrap();
        let store = MemoryStore::new(sqlite);

        let config = lexical_test_config();
        let deadline = Instant::now() + config.timeout;

        let error = match collect_lexical_candidates(
            store,
            &identity,
            "needle",
            TEST_PARTITION,
            &config,
            deadline,
        ) {
            Ok(_) => panic!("empty identity scopes must fail closed"),
            Err(error) => error,
        };

        assert_eq!(
            error,
            "lexical fallback requires at least one identity scope"
        );
    }

    /// Only Memories fully contained in the identity scopes may be scanned.
    #[test]
    fn lexical_fallback_respects_scope_isolation() {
        let scope_a = test_scope("lexical-isolation-a");
        let scope_b = test_scope("lexical-isolation-b");
        let identity = test_identity(vec![scope_a.clone()]);

        let sqlite = SqliteMemoryStorage::in_memory().unwrap();
        let mut store = MemoryStore::new(sqlite);

        write_test_memory(
            &mut store,
            "lexical-inside",
            "lexical-inside-claim",
            std::slice::from_ref(&scope_a),
            &["lexical-inside-source"],
        );

        write_test_memory(
            &mut store,
            "lexical-outside",
            "lexical-outside-claim",
            std::slice::from_ref(&scope_b),
            &["lexical-outside-source"],
        );

        let (store, collection) = collect_test_candidates(store, &identity, &lexical_test_config());

        assert_eq!(collection.candidates.len(), 1);
        assert_eq!(
            collection.candidates[0].memory_id.as_str(),
            "lexical-inside"
        );
        assert!(!collection
            .scanned_memory_ids
            .iter()
            .any(|memory_id| memory_id.as_str() == "lexical-outside"));

        drop(store);
    }

    /// An authority epoch change during the scan must fail closed.
    #[test]
    fn lexical_fallback_aborts_when_permission_epoch_changes() {
        let before = CliAuthoritySnapshot {
            active_forget_fence_cursor: 20,
            required_commit_cursor: 100,
            required_permission_epoch: 10,
            fenced_memory_ids: BTreeSet::new(),
            authority_verified: true,
        };

        let after = CliAuthoritySnapshot {
            required_permission_epoch: 11,
            ..before.clone()
        };

        assert!(!authority_snapshot_unchanged_for_scan(
            &before,
            &after,
            &BTreeSet::new()
        ));
    }

    /// A Forget Fence cursor change during the scan must fail closed.
    #[test]
    fn lexical_fallback_aborts_when_forget_fence_cursor_changes() {
        let before = CliAuthoritySnapshot {
            active_forget_fence_cursor: 20,
            required_commit_cursor: 100,
            required_permission_epoch: 10,
            fenced_memory_ids: BTreeSet::new(),
            authority_verified: true,
        };

        let after = CliAuthoritySnapshot {
            active_forget_fence_cursor: 21,
            ..before.clone()
        };

        assert!(!authority_snapshot_unchanged_for_scan(
            &before,
            &after,
            &BTreeSet::new()
        ));
    }

    /// A scanned Memory fenced mid-scan aborts even when it is not a candidate.
    #[test]
    fn lexical_fallback_aborts_when_scanned_memory_becomes_fenced() {
        let before = CliAuthoritySnapshot {
            active_forget_fence_cursor: 20,
            required_commit_cursor: 100,
            required_permission_epoch: 10,
            fenced_memory_ids: BTreeSet::new(),
            authority_verified: true,
        };

        let mut after = before.clone();
        after
            .fenced_memory_ids
            .insert("scanned-but-not-selected".to_owned());

        let mut scanned = BTreeSet::new();
        scanned.insert(test_id("scanned-but-not-selected"));

        assert!(!authority_snapshot_unchanged_for_scan(
            &before, &after, &scanned
        ));
    }

    /// A scan byte budget smaller than one Claim truncates instead of lying.
    #[test]
    fn lexical_fallback_truncates_on_max_scan_bytes() {
        let scope = test_scope("lexical-max-bytes");
        let identity = test_identity(vec![scope.clone()]);
        let sqlite = SqliteMemoryStorage::in_memory().unwrap();
        let mut store = MemoryStore::new(sqlite);

        write_test_memory(
            &mut store,
            "lexical-bytes-memory",
            "lexical-bytes-claim",
            std::slice::from_ref(&scope),
            &["lexical-bytes-source"],
        );

        let mut config = lexical_test_config();
        config.max_scan_bytes = 1;

        let (store, collection) = collect_test_candidates(store, &identity, &config);

        assert_eq!(
            collection.completeness,
            LexicalSearchCompleteness::Truncated
        );
        assert!(collection.candidates.is_empty());
        assert_eq!(collection.scanned_bytes, 0);

        drop(store);
    }

    /// max_versions counts distinct Memories, not historical revisions.
    #[test]
    fn lexical_fallback_truncates_on_max_versions() {
        let scope = test_scope("lexical-max-versions");
        let identity = test_identity(vec![scope.clone()]);
        let sqlite = SqliteMemoryStorage::in_memory().unwrap();
        let mut store = MemoryStore::new(sqlite);

        for index in 0..2 {
            write_test_memory(
                &mut store,
                &format!("lexical-versions-{index}"),
                &format!("lexical-versions-claim-{index}"),
                std::slice::from_ref(&scope),
                &[&format!("lexical-versions-source-{index}")],
            );
        }

        let mut config = lexical_test_config();
        config.max_versions = 1;

        let (store, collection) = collect_test_candidates(store, &identity, &config);

        assert_eq!(
            collection.completeness,
            LexicalSearchCompleteness::Truncated
        );
        assert_eq!(collection.scanned_versions, 1);
        assert_eq!(collection.scanned_memory_ids.len(), 1);

        drop(store);
    }

    /// An over-budget query truncates before any scan starts.
    #[test]
    fn lexical_fallback_truncates_on_max_tokens() {
        let scope = test_scope("lexical-max-tokens");
        let identity = test_identity(vec![scope.clone()]);
        let sqlite = SqliteMemoryStorage::in_memory().unwrap();
        let mut store = MemoryStore::new(sqlite);

        write_test_memory(
            &mut store,
            "lexical-tokens-memory",
            "lexical-tokens-claim",
            std::slice::from_ref(&scope),
            &["lexical-tokens-source"],
        );

        let mut config = lexical_test_config();
        config.max_tokens = 1;

        let deadline = Instant::now() + config.timeout;

        let (store, collection) = collect_lexical_candidates(
            store,
            &identity,
            "needle other",
            TEST_PARTITION,
            &config,
            deadline,
        )
        .unwrap();

        assert_eq!(
            collection.completeness,
            LexicalSearchCompleteness::Truncated
        );
        assert!(collection.candidates.is_empty());
        assert_eq!(collection.scanned_versions, 0);

        drop(store);
    }

    /// The candidate budget caps the result set and reports truncation.
    #[test]
    fn lexical_fallback_truncates_on_max_candidates() {
        let scope = test_scope("lexical-max-candidates");
        let identity = test_identity(vec![scope.clone()]);
        let sqlite = SqliteMemoryStorage::in_memory().unwrap();
        let mut store = MemoryStore::new(sqlite);

        for index in 0..3 {
            write_test_memory(
                &mut store,
                &format!("lexical-candidates-{index}"),
                &format!("lexical-candidates-claim-{index}"),
                std::slice::from_ref(&scope),
                &[&format!("lexical-candidates-source-{index}")],
            );
        }

        let mut config = lexical_test_config();
        config.max_candidates = 2;

        let (store, collection) = collect_test_candidates(store, &identity, &config);

        assert_eq!(
            collection.completeness,
            LexicalSearchCompleteness::Truncated
        );
        assert_eq!(collection.candidates.len(), 2);

        drop(store);
    }

    /// An expired deadline yields a truncated, empty scan without sleeping.
    #[test]
    fn lexical_fallback_truncates_on_timeout() {
        let scope = test_scope("lexical-timeout");
        let identity = test_identity(vec![scope.clone()]);
        let sqlite = SqliteMemoryStorage::in_memory().unwrap();
        let store = MemoryStore::new(sqlite);

        let config = lexical_test_config();
        let deadline = Instant::now() - Duration::from_secs(1);

        let (_store, collection) = collect_lexical_candidates(
            store,
            &identity,
            "needle",
            TEST_PARTITION,
            &config,
            deadline,
        )
        .unwrap();

        assert_eq!(
            collection.completeness,
            LexicalSearchCompleteness::Truncated
        );
        assert!(collection.candidates.is_empty());
        assert_eq!(collection.scanned_versions, 0);
        assert_eq!(collection.scanned_bytes, 0);
    }

    /// Equal scores order by memory_id, independent of write order.
    #[test]
    fn lexical_fallback_order_is_deterministic() {
        let scope = test_scope("lexical-order");
        let identity = test_identity(vec![scope.clone()]);

        let build = |names: [&str; 2]| {
            let sqlite = SqliteMemoryStorage::in_memory().unwrap();
            let mut store = MemoryStore::new(sqlite);

            for name in names {
                write_test_memory(
                    &mut store,
                    name,
                    &format!("{name}-claim"),
                    std::slice::from_ref(&scope),
                    &[&format!("{name}-source")],
                );
            }

            let (_store, collection) =
                collect_test_candidates(store, &identity, &lexical_test_config());

            collection
                .candidates
                .iter()
                .map(|candidate| candidate.memory_id.as_str().to_owned())
                .collect::<Vec<String>>()
        };

        let forward = build(["lexical-order-a", "lexical-order-b"]);
        let reversed = build(["lexical-order-b", "lexical-order-a"]);

        assert_eq!(forward, reversed);
        assert_eq!(forward, vec!["lexical-order-a", "lexical-order-b"]);
    }

    #[test]
    fn empty_identity_scopes_fail_closed() {
        let scope = test_scope("empty-identity-scopes");
        let mut identity = test_identity(Vec::new());
        identity.scope_refs.clear();

        let candidate = activation_test_candidate(&scope, "empty-identity-scopes-memory");

        let authority = CliAuthoritySnapshot {
            active_forget_fence_cursor: 20,
            required_commit_cursor: 100,
            required_permission_epoch: 7,
            fenced_memory_ids: BTreeSet::new(),
            authority_verified: true,
        };

        let error =
            gate_candidates_with_activation_policy(&[candidate], &identity, &authority, false)
                .unwrap_err();

        assert_eq!(
            error,
            "activation policy requires at least one identity scope"
        );
    }

    #[test]
    fn activation_audit_persists_append_only_with_authority_fields() {
        let scope = test_scope("activation-audit-append");
        let identity = test_identity(vec![scope.clone()]);
        let candidate = activation_test_candidate(&scope, "activation-audit-append-memory");

        let authority = CliAuthoritySnapshot {
            active_forget_fence_cursor: 20,
            required_commit_cursor: 100,
            required_permission_epoch: 7,
            fenced_memory_ids: BTreeSet::new(),
            authority_verified: true,
        };

        let (_, records) =
            gate_candidates_with_activation_policy(&[candidate], &identity, &authority, false)
                .unwrap();

        assert_eq!(records.len(), 1);

        let unique = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap()
            .as_nanos();

        let audit_path = std::env::temp_dir().join(format!(
            "brain-cli-activation-audit-{}-{unique}.jsonl",
            std::process::id()
        ));

        persist_activation_audit(&audit_path, &records).unwrap();
        persist_activation_audit(&audit_path, &records).unwrap();

        let content = fs::read_to_string(&audit_path).unwrap();
        let lines: Vec<&str> = content.lines().collect();

        assert_eq!(lines.len(), 2, "both writes must be preserved");

        for line in lines {
            let row: serde_json::Value = serde_json::from_str(line).unwrap();

            assert_eq!(row["permission_epoch"], 7);
            assert_eq!(row["forget_fence_cursor"], 20);

            assert!(
                row["reason_codes"].is_array(),
                "reason_codes must be a JSON array"
            );

            assert!(
                !row["reason_codes"].as_array().unwrap().is_empty(),
                "audit must preserve decision reason codes"
            );
        }

        fs::remove_file(&audit_path).unwrap();
    }

    #[test]
    fn authoritative_storage_forget_fence_is_enforced_by_compile_gate() {
        let scope = test_scope("storage-authoritative-forget");
        let identity = test_identity(vec![scope.clone()]);

        let storage_database = TemporaryDatabase::new("storage-authoritative-forget");
        let event_database = TemporaryDatabase::new("event-authoritative-forget");

        let mut store =
            MemoryStore::new(SqliteMemoryStorage::open(storage_database.path()).unwrap());

        let (memory_id, version_id) = write_test_memory(
            &mut store,
            "storage-authoritative-forget-memory",
            "storage-authoritative-forget-claim",
            std::slice::from_ref(&scope),
            &["storage-authoritative-forget-source"],
        );

        let mut storage = store.into_storage();

        storage
            .apply_authoritative_forget_fence(
                &AuthoritativeCanonicalFence {
                    target_kind: StorageCanonicalFenceTargetKind::Memory,
                    target_id: test_id(&memory_id),
                    memory_id: test_id(&memory_id),
                    d_fence_generation: 31,
                    d_commit_cursor: 131,
                    i_permission_epoch: 9,
                    reason_digest: "storage-authoritative-forget-reason".to_owned(),
                },
                std::slice::from_ref(&scope),
            )
            .unwrap();

        drop(storage);

        let candidate = ContextCandidate {
            entry_id: test_id("entry-storage-authoritative-forget"),
            memory_id: test_id(&memory_id),
            memory_version_id: test_id(&version_id),
            memory_lifecycle: MemoryLifecycle::Active,
            scope_refs: vec![scope],
            tier: ContextTier::P0,
            priority: 0,
            activation_reason: "FTS5 test recall".to_owned(),
            rendered_content: "activation policy test content".to_owned(),
            source_refs: vec![test_id("storage-authoritative-forget-source")],
            evidence_refs: vec![test_id("storage-authoritative-forget-evidence")],
            epistemic_qualifiers: vec!["observed".to_owned()],
            content_hash: "test-content-hash".to_owned(),
        };

        let mut scanned_memory_ids = BTreeSet::new();
        scanned_memory_ids.insert(test_id(&memory_id));

        let authority = read_cli_authority_snapshot(
            storage_database.path(),
            event_database.path(),
            &identity,
            &scanned_memory_ids,
        )
        .unwrap();

        assert!(authority.authority_verified);
        assert_eq!(authority.active_forget_fence_cursor, 31);
        assert_eq!(authority.required_commit_cursor, 131);
        assert_eq!(authority.required_permission_epoch, 9);
        assert!(authority.fenced_memory_ids.contains(&memory_id));

        let (retained, audit) =
            gate_candidates_with_activation_policy(&[candidate], &identity, &authority, false)
                .unwrap();

        assert!(retained.is_empty());
        assert_eq!(audit.len(), 1);
        assert_eq!(audit[0].outcome, ActivationOutcome::Exclude);
        assert!(
            audit[0]
                .reason_codes
                .contains(&memory_runtime::activation_policy::ActivationReasonCode::ForgetFenced),
            "the storage-authoritative fence must be the exclusion reason"
        );
    }

    #[test]
    fn activation_policy_excludes_fenced_memory_ids() {
        let scope = test_scope("activation-fence");
        let identity = test_identity(vec![scope.clone()]);
        let candidate = activation_test_candidate(&scope, "activation-fenced-memory");
        let fenced = BTreeSet::from(["activation-fenced-memory".to_owned()]);

        let (retained, audit) = gate_candidates_with_activation_policy(
            &[candidate],
            &identity,
            &CliAuthoritySnapshot {
                active_forget_fence_cursor: 20,
                required_commit_cursor: 100,
                required_permission_epoch: 7,
                fenced_memory_ids: fenced,
                authority_verified: true,
            },
            false,
        )
        .unwrap();

        assert!(retained.is_empty());
        assert_eq!(audit.len(), 1);
        assert_eq!(audit[0].outcome, ActivationOutcome::Exclude);
        assert!(audit[0]
            .reason_codes
            .contains(&memory_runtime::activation_policy::ActivationReasonCode::ForgetFenced));
    }

    #[test]
    fn activation_policy_fails_closed_when_verified_index_has_gap() {
        let scope = test_scope("activation-index-gap");
        let identity = test_identity(vec![scope.clone()]);
        let candidates = vec![
            activation_test_candidate(&scope, "activation-gap-memory-a"),
            activation_test_candidate(&scope, "activation-gap-memory-b"),
        ];

        let (retained, audit) = gate_candidates_with_activation_policy(
            &candidates,
            &identity,
            &CliAuthoritySnapshot {
                active_forget_fence_cursor: 20,
                required_commit_cursor: 100,
                required_permission_epoch: 7,
                fenced_memory_ids: BTreeSet::new(),
                authority_verified: true,
            },
            true,
        )
        .unwrap();

        assert!(retained.is_empty());
        assert_eq!(audit.len(), 2);
        assert!(audit.iter().all(|record| {
            record.outcome == ActivationOutcome::Exclude
                && record.reason_codes.contains(
                    &memory_runtime::activation_policy::ActivationReasonCode::IndexGapOrUnverified,
                )
        }));
    }

    #[test]
    fn activation_adapter_rejects_unverified_authority() {
        let scope = test_scope("activation-authority");
        let identity = test_identity(vec![scope.clone()]);
        let candidate = activation_test_candidate(&scope, "activation-authority");

        let (retained, audit) = gate_candidates_with_activation_policy(
            &[candidate],
            &identity,
            &CliAuthoritySnapshot {
                active_forget_fence_cursor: 20,
                required_commit_cursor: 100,
                required_permission_epoch: 7,
                fenced_memory_ids: BTreeSet::new(),
                authority_verified: false,
            },
            false,
        )
        .unwrap();

        assert!(retained.is_empty());
        assert_eq!(audit.len(), 1);
        assert_eq!(audit[0].outcome, ActivationOutcome::Exclude);
        assert!(audit[0]
            .reason_codes
            .iter()
            .any(|reason| format!("{reason:?}") == "AuthorityUnknown"));
    }

    #[test]
    fn disputed_qualifier_preserves_conflict_and_warning() {
        let scope = test_scope("activation-disputed");
        let identity = test_identity(vec![scope.clone()]);
        let mut candidate = activation_test_candidate(&scope, "activation-disputed");
        candidate.epistemic_qualifiers.push("Disputed".to_owned());

        let (retained, audit) = gate_candidates_with_activation_policy(
            &[candidate],
            &identity,
            &CliAuthoritySnapshot {
                active_forget_fence_cursor: 20,
                required_commit_cursor: 100,
                required_permission_epoch: 7,
                fenced_memory_ids: BTreeSet::new(),
                authority_verified: true,
            },
            false,
        )
        .unwrap();

        assert_eq!(audit.len(), 1);
        assert!(audit[0]
            .reason_codes
            .iter()
            .any(|reason| format!("{reason:?}") == "UnresolvedConflictPreserved"));

        assert_eq!(retained.len(), 1);
        assert!(
            retained[0]
                .epistemic_qualifiers
                .iter()
                .any(|q| q.to_ascii_lowercase().contains("unresolved conflict")),
            "conflict warning must be retained as an epistemic qualifier"
        );
    }

    #[test]
    fn empty_evidence_refs_require_explicit_recall() {
        let scope = test_scope("activation-no-evidence");
        let identity = test_identity(vec![scope.clone()]);
        let mut candidate = activation_test_candidate(&scope, "activation-no-evidence");
        candidate.evidence_refs.clear();

        let (retained, audit) = gate_candidates_with_activation_policy(
            &[candidate],
            &identity,
            &CliAuthoritySnapshot {
                active_forget_fence_cursor: 20,
                required_commit_cursor: 100,
                required_permission_epoch: 7,
                fenced_memory_ids: BTreeSet::new(),
                authority_verified: true,
            },
            false,
        )
        .unwrap();

        assert!(retained.is_empty());
        assert_eq!(audit.len(), 1);
        assert_eq!(audit[0].outcome, ActivationOutcome::RequireExplicitRecall);
        assert!(audit[0]
            .reason_codes
            .iter()
            .any(|reason| format!("{reason:?}") == "ExplicitRecallRequired"));
    }

    #[test]
    fn disputed_without_evidence_requires_explicit_recall_and_preserves_conflict() {
        let scope = test_scope("activation-disputed-no-evidence");
        let identity = test_identity(vec![scope.clone()]);
        let mut candidate = activation_test_candidate(&scope, "activation-disputed-no-evidence");
        candidate
            .epistemic_qualifiers
            .push("conflicting".to_owned());
        candidate.evidence_refs.clear();

        let (retained, audit) = gate_candidates_with_activation_policy(
            &[candidate],
            &identity,
            &CliAuthoritySnapshot {
                active_forget_fence_cursor: 20,
                required_commit_cursor: 100,
                required_permission_epoch: 7,
                fenced_memory_ids: BTreeSet::new(),
                authority_verified: true,
            },
            false,
        )
        .unwrap();

        assert!(retained.is_empty());
        assert_eq!(audit[0].outcome, ActivationOutcome::RequireExplicitRecall);
        assert!(audit[0]
            .reason_codes
            .iter()
            .any(|reason| format!("{reason:?}") == "ExplicitRecallRequired"));
        assert!(audit[0]
            .reason_codes
            .iter()
            .any(|reason| format!("{reason:?}") == "UnresolvedConflictPreserved"));
    }
}
