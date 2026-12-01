//! OPEN-RECOMPILE-01 closure: explicit recompile identity and work registration.
//!
//! Recompile mints a new DerivationRunId linked to the original source, compile
//! intent and root ProducerWorkItemId. It creates no second AcceptedReceipt and
//! no independent child ProducerWorkItemId: the root work item stays the unique
//! barrier identity.

#![cfg(feature = "sqlite")]

use memory_compiler::{
    admission::{
        AdmissionStore, DependencyRegistrationRequest, ProducerRegistrationRequest,
        RegistrationDisposition,
    },
    AcceptedEvent, ExtractionStage, Identity, IngestionStage, MemoryCompiler, NormalizationStage,
    NormalizedIR, ProducerWorkItemId, PublicationAuthority, PublicationProof, RecompileOutcome,
    RecompileRequest, StagingInput, WorkerLease,
};
use memory_domain::{
    AuthorizationDecisionKind, CanonicalCommitRef, IssuerId, OpaqueId, ScopeKind, ScopeRef,
    I_DEV_BASELINE_ISSUER,
};
use sha2::{Digest, Sha256};

fn oid(value: &str) -> OpaqueId {
    OpaqueId::new(value).unwrap()
}

fn id(value: &str) -> Identity {
    Identity::new(value).unwrap()
}

fn digest(payload: &str) -> String {
    format!("sha256:{:x}", Sha256::digest(payload.as_bytes()))
}

fn scope() -> ScopeRef {
    ScopeRef {
        scope_id: oid("scope-1"),
        scope_kind: ScopeKind::User,
        namespace_key: "user:scope-1".into(),
    }
}

fn payload() -> String {
    "I plan to move to Tokyo. I tried to deploy.".into()
}

fn accepted_event(receipt_id: &OpaqueId) -> AcceptedEvent {
    let payload = payload();

    AcceptedEvent {
        event_id: id("event-1"),
        receipt_id: id(receipt_id.as_str()),
        payload_digest: digest(&payload),
        payload,
        compile_intent_durable: true,
    }
}

fn normalized() -> NormalizedIR {
    let payload = payload();

    let event = AcceptedEvent {
        event_id: id("event-1"),
        receipt_id: id("receipt-normalization-fixture"),
        payload_digest: digest(&payload),
        payload,
        compile_intent_durable: true,
    };

    let ingested = IngestionStage::run(event, 0).unwrap();
    let extracted = ExtractionStage::run(ingested, 0).unwrap();

    NormalizationStage::run(extracted, 0).unwrap()
}

fn staging(run: &str) -> StagingInput {
    StagingInput {
        normalized: normalized(),
        derivative_id: id(&format!("derivative-{run}")),
        publication_id: id(&format!("publication-{run}")),
        dependency_ids: vec![],
        dependency_closure_complete: false,
        producer_admitted: false,
        canonical_commit_cursor_recorded: false,
    }
}

fn register_dependencies(store: &mut AdmissionStore, root: &ProducerWorkItemId, run: &str) {
    let artifact_ref = oid(&format!("derivative-{run}"));
    let artifact_version = oid(&format!("publication-{run}"));

    for (index, source) in ["source-1", "source-2"].iter().enumerate() {
        let dependency_id = format!("dependency-{run}-{}", index + 1);

        store
            .register_dependency(DependencyRegistrationRequest {
                dependency_registration_id: oid(&dependency_id),
                artifact_ref: artifact_ref.clone(),
                artifact_version: artifact_version.clone(),
                producer_work_item_id: root.as_opaque_id().clone(),
                derivation_run_id: oid(run),
                source_ref: oid(source),
                source_version: None,
                provenance_ref: oid(&format!("provenance-{run}")),
                scope_refs: vec![scope()],
                lineage_digest: format!("lineage-{run}"),
                required_dependency_count: 2,
                request_digest: format!("digest-{dependency_id}"),
            })
            .unwrap();
    }
}

fn setup() -> (
    MemoryCompiler<TestAuthority>,
    ProducerWorkItemId,
    OpaqueId,
    memory_domain::AuthorizationDecisionRef,
) {
    let mut admission = AdmissionStore::in_memory().unwrap();

    let producer_id = oid("producer-identity");

    admission
        .register_producer(&producer_id, "registry-digest-1")
        .unwrap();

    let root_id = oid("work-1");

    let receipt = admission
        .register_producer_work(ProducerRegistrationRequest {
            producer_work_item_id: root_id.clone(),
            producer_class: "compiler".into(),
            producer_identity: producer_id,
            source_refs: vec![oid("event-1")],
            source_lineage_digest: "source-lineage-1".into(),
            scope_refs: vec![scope()],
            operation_id: oid("operation-1"),
            correlation_id: oid("correlation-1"),
            causation_id: Some(oid("cause-1")),
            admission_canonical_commit_cursor: Some(oid("canonical-cursor-1")),
            canonical_commit_ref: CanonicalCommitRef::pending_d(),
            observed_fence_cursor: oid("fence-observation-0"),
            permission_epoch: oid("permission-epoch-1"),
            request_digest: "producer-request-1".into(),
            producer_schema_version: "v1".into(),
        })
        .unwrap();

    assert_eq!(receipt.disposition, RegistrationDisposition::Accepted);
    assert_eq!(receipt.producer_work_item_id, root_id);

    let issuer = IssuerId::new(I_DEV_BASELINE_ISSUER).unwrap();
    let subject = oid(&"a".repeat(64));
    let authorization = admission
        .issue_authorization_decision(
            &oid("authorization-approved-1"),
            &issuer,
            &subject,
            "2026-11-22T00:00:00Z",
            AuthorizationDecisionKind::Approved,
        )
        .unwrap();

    let root = ProducerWorkItemId::new(root_id);

    (
        MemoryCompiler {
            authority: TestAuthority,
            admission,
        },
        root,
        receipt.receipt_id,
        authorization,
    )
}

struct TestAuthority;

impl PublicationAuthority for TestAuthority {
    fn obtain_proof(
        &mut self,
        staged: &memory_compiler::StagedDerivative,
        lease: &WorkerLease,
    ) -> Result<PublicationProof, memory_compiler::CompilerError> {
        Ok(PublicationProof {
            publication_id: staged.publication_id.clone(),
            generation: lease.generation,
            producer_admitted: true,
            dependency_closure_complete: true,
            canonical_commit_confirmed: true,
            storage_prepared_hidden: true,
            publication_participant_admitted: true,
            protected_visibility_authorized: true,
        })
    }
}

fn request(
    receipt_id: &OpaqueId,
    root: &ProducerWorkItemId,
    run: &str,
    authorization: &memory_domain::AuthorizationDecisionRef,
) -> RecompileRequest {
    RecompileRequest {
        event: accepted_event(receipt_id),
        staging: staging(run),
        lease: WorkerLease {
            operation_id: id("operation-1"),
            worker_id: id("worker-1"),
            generation: 0,
        },
        current_generation: 0,
        root_work_item: root.clone(),
        derivation_run_id: oid(run),
        current_permission_epoch: oid("permission-epoch-2"),
        authorization: authorization.clone(),
    }
}

fn execute(
    compiler: &mut MemoryCompiler<TestAuthority>,
    root: &ProducerWorkItemId,
    receipt_id: &OpaqueId,
    run: &str,
    authorization: &memory_domain::AuthorizationDecisionRef,
) -> RecompileOutcome {
    register_dependencies(&mut compiler.admission, root, run);

    compiler
        .recompile(request(receipt_id, root, run, authorization))
        .unwrap()
}

#[test]
fn t1_new_run_links_original_work_source_and_compile_intent() {
    let (mut compiler, root, receipt_id, authorization) = setup();

    let outcome = execute(
        &mut compiler,
        &root,
        &receipt_id,
        "run-2",
        &authorization,
    );

    assert_eq!(outcome.lineage.root_work_item, root.as_opaque_id().clone());

    assert_eq!(
        outcome.lineage.original_compile_intent_id,
        oid("operation-1")
    );

    assert_eq!(outcome.lineage.original_source_refs, vec![oid("event-1")]);

    assert_eq!(outcome.lineage.original_scope_refs, vec![scope()]);

    assert_eq!(outcome.lineage.derivation_run_id, oid("run-2"));

    assert_eq!(outcome.lineage.artifact_ref, oid("derivative-run-2"));

    assert_eq!(
        outcome.lineage.artifact_version,
        oid("publication-run-2")
    );

    assert!(!outcome.lineage.linkage_digest.is_empty());
    assert!(!outcome.lineage.recorded_at.is_empty());

    assert_eq!(
        outcome.published.derivative.derivative_id,
        id("derivative-run-2")
    );

    assert_eq!(
        outcome.published.derivative.publication_id,
        id("publication-run-2")
    );

    let publication = compiler
        .admission
        .publication_receipt(&oid("compiler-publication:publication-run-2"))
        .unwrap();

    assert_eq!(publication.permission_epoch, oid("permission-epoch-2"));

    assert_eq!(compiler.admission.recompile_lineage_count().unwrap(), 1);
}

#[test]
fn t2_recompile_does_not_create_another_accepted_receipt() {
    let (mut compiler, root, original_receipt_id, authorization) = setup();

    let original_receipt = compiler
        .admission
        .producer_receipt(root.as_opaque_id())
        .unwrap();

    let ledger_count_before = compiler.admission.producer_ledger_count().unwrap();

    let outcome = execute(
        &mut compiler,
        &root,
        &original_receipt_id,
        "run-2",
        &authorization,
    );

    let receipt_after = compiler
        .admission
        .producer_receipt(root.as_opaque_id())
        .unwrap();

    assert_eq!(receipt_after.receipt_id, original_receipt.receipt_id);

    assert_eq!(
        outcome.lineage.root_work_item,
        original_receipt.producer_work_item_id
    );

    assert_eq!(
        compiler.admission.producer_ledger_count().unwrap(),
        ledger_count_before
    );

    assert_eq!(receipt_after.receipt_id, original_receipt_id);
}

#[test]
fn t3_stale_fence_rejects_recompile_without_publication() {
    let (mut compiler, root, receipt_id, authorization) = setup();

    register_dependencies(&mut compiler.admission, &root, "run-2");

    let observed = compiler.admission.observe_fence().unwrap();

    let installed = compiler
        .admission
        .install_fence(observed.protocol_sequence)
        .unwrap();

    assert_eq!(installed.fence_generation, observed.fence_generation + 1);

    let publication_count_before = compiler.admission.publication_receipt_count().unwrap();

    let result = compiler.recompile(request(
        &receipt_id,
        &root,
        "run-2",
        &authorization,
    ));

    assert!(matches!(
        result,
        Err(memory_compiler::CompilerError::StaleAuthorizationOrFence {
            expected: 0,
            actual: 1,
        })
    ));

    assert_eq!(
        compiler.admission.publication_receipt_count().unwrap(),
        publication_count_before
    );

    assert_eq!(compiler.admission.recompile_lineage_count().unwrap(), 0);
    assert_eq!(compiler.admission.producer_ledger_count().unwrap(), 1);
}

#[test]
fn t4_root_work_item_remains_the_only_barrier_identity() {
    let (mut compiler, root, receipt_id, authorization) = setup();

    let outcome = execute(
        &mut compiler,
        &root,
        &receipt_id,
        "run-2",
        &authorization,
    );

    assert_eq!(compiler.admission.producer_ledger_count().unwrap(), 1);

    assert!(outcome.child_work_item.is_none());

    assert_eq!(outcome.lineage.root_work_item, root.as_opaque_id().clone());

    assert_eq!(
        compiler
            .admission
            .producer_receipt(root.as_opaque_id())
            .unwrap()
            .producer_work_item_id,
        root.as_opaque_id().clone()
    );

    assert_eq!(compiler.admission.recompile_lineage_count().unwrap(), 1);
}

#[test]
fn t5_multiple_runs_share_root_and_identical_replay_is_idempotent() {
    let (mut compiler, root, receipt_id, authorization) = setup();

    let first = execute(
        &mut compiler,
        &root,
        &receipt_id,
        "run-2",
        &authorization,
    );

    let second = execute(
        &mut compiler,
        &root,
        &receipt_id,
        "run-3",
        &authorization,
    );

    assert_eq!(first.lineage.derivation_run_id, oid("run-2"));

    assert_eq!(second.lineage.derivation_run_id, oid("run-3"));

    assert_eq!(first.lineage.root_work_item, root.as_opaque_id().clone());

    assert_eq!(second.lineage.root_work_item, root.as_opaque_id().clone());

    assert_ne!(
        first.lineage.artifact_ref,
        second.lineage.artifact_ref
    );

    assert_ne!(
        first.lineage.artifact_version,
        second.lineage.artifact_version
    );

    assert_eq!(compiler.admission.recompile_lineage_count().unwrap(), 2);

    // Replay the exact same run, artifact and lineage identity.
    let replay = compiler
        .recompile(request(
            &receipt_id,
            &root,
            "run-3",
            &authorization,
        ))
        .unwrap();

    assert_eq!(replay.lineage, second.lineage);

    assert_eq!(compiler.admission.recompile_lineage_count().unwrap(), 2);

    assert_eq!(compiler.admission.producer_ledger_count().unwrap(), 1);

    assert!(replay.child_work_item.is_none());

    assert_eq!(
        compiler
            .admission
            .producer_receipt(root.as_opaque_id())
            .unwrap()
            .receipt_id,
        receipt_id
    );
}

#[test]
fn t6_orphan_lineage_absent_when_fence_is_stale() {
    let (mut compiler, root, receipt_id, authorization) = setup();

    register_dependencies(&mut compiler.admission, &root, "run-2");

    let observed = compiler.admission.observe_fence().unwrap();

    compiler
        .admission
        .install_fence(observed.protocol_sequence)
        .unwrap();

    let result = compiler.recompile(request(
        &receipt_id,
        &root,
        "run-2",
        &authorization,
    ));

    assert!(matches!(
        result,
        Err(memory_compiler::CompilerError::StaleAuthorizationOrFence {
            expected: 0,
            actual: 1,
        })
    ));

    assert_eq!(compiler.admission.recompile_lineage_count().unwrap(), 0);
    assert_eq!(compiler.admission.publication_receipt_count().unwrap(), 0);
}

#[test]
fn t7_stale_publication_id_is_rejected() {
    let (mut compiler, root, receipt_id, authorization) = setup();

    let first = execute(
        &mut compiler,
        &root,
        &receipt_id,
        "run-2",
        &authorization,
    );

    assert_eq!(first.lineage.derivation_run_id, oid("run-2"));
    assert_eq!(compiler.admission.recompile_lineage_count().unwrap(), 1);

    // Reuse the already published artifact/version but claim a different run.
    register_dependencies(&mut compiler.admission, &root, "run-3");

    let mut stale = request(
        &receipt_id,
        &root,
        "run-3",
        &authorization,
    );
    stale.staging.derivative_id = id("derivative-run-2");
    stale.staging.publication_id = id("publication-run-2");

    let result = compiler.recompile(stale);

    assert!(matches!(
        result,
        Err(memory_compiler::CompilerError::RecompileArtifactAlreadyPublished)
    ));

    assert_eq!(compiler.admission.recompile_lineage_count().unwrap(), 1);
    assert_eq!(compiler.admission.publication_receipt_count().unwrap(), 1);
}

#[test]
fn t8_recompile_rechecks_permission() {
    let (mut compiler, root, receipt_id, _approved_authorization) = setup();

    register_dependencies(&mut compiler.admission, &root, "run-2");

    let issuer = IssuerId::new(I_DEV_BASELINE_ISSUER).unwrap();
    let subject = oid(&"a".repeat(64));
    let denied_authorization = compiler
        .admission
        .issue_authorization_decision(
            &oid("authorization-denied-1"),
            &issuer,
            &subject,
            "2026-11-22T00:00:00Z",
            AuthorizationDecisionKind::Denied,
        )
        .unwrap();

    let publication_count_before = compiler.admission.publication_receipt_count().unwrap();

    let result = compiler.recompile(request(
        &receipt_id,
        &root,
        "run-2",
        &denied_authorization,
    ));

    assert!(matches!(
        result,
        Err(memory_compiler::CompilerError::RecompileAuthorizationRevoked)
    ));

    assert_eq!(compiler.admission.recompile_lineage_count().unwrap(), 0);
    assert_eq!(
        compiler.admission.publication_receipt_count().unwrap(),
        publication_count_before
    );
}
