//! Production `PublicationAuthority` for the compiler publication gate.
//!
//! This type is an adapter, not a decider. `OWNER-DECISION-PUBLICATION-RECORD-001`
//! designates two durable records as *the* publication record (D1):
//!
//! 1. the admission ledger row written by `AdmissionStore`, and
//! 2. the storage `publication_preparations` row for the same publication.
//!
//! The adapter reads the durable admission and storage records and reports
//! only facts established by those records.
//!
//! Publication participant admission and protected visibility authorization
//! remain fail-closed. The local admission ledger has authorization-decision
//! issuance and validation operations, but the compiler contract has not yet
//! defined the decision subject binding required for this publication.
//! Therefore these proof fields remain `false`; the adapter must not invent
//! a subject digest or reinterpret an unrelated authorization decision.

use memory_domain::OpaqueId;
use memory_storage::{MemoryStorage, PublicationState};

use crate::admission::AdmissionStore;
use crate::{
    map_admission_error, CompilerError, ProducerWorkItemId, PublicationAuthority, PublicationProof,
    StagedDerivative, WorkerLease,
};

/// Adapts the durable admission ledger and the storage preparation row into a
/// `PublicationProof`.
///
/// The admission store is owned rather than borrowed so this value can be moved
/// into `MemoryCompiler`, which owns its own handle to the same database. Both
/// handles read committed rows only; the adapter never writes.
pub struct AdmissionPublicationAuthority<'a> {
    admission: AdmissionStore,
    storage: &'a dyn MemoryStorage,
    producer_work_item_id: OpaqueId,
}

impl<'a> AdmissionPublicationAuthority<'a> {
    pub fn new(
        admission: AdmissionStore,
        storage: &'a dyn MemoryStorage,
        producer_work_item_id: ProducerWorkItemId,
    ) -> Self {
        Self {
            admission,
            storage,
            producer_work_item_id: producer_work_item_id.as_opaque_id().clone(),
        }
    }

    /// Resolve `canonical_commit_confirmed` from the durable record (§4.3).
    ///
    /// The cursor is only a lookup selector and the reference is only a
    /// candidate; the durable row decides. A reference that is still pending
    /// makes no commit claim at all, so the adapter answers `false` rather than
    /// asking the validator to adjudicate a non-claim. Any validator failure is
    /// an authority failure and is propagated unchanged.
    fn canonical_commit_confirmed(
        &self,
        staged: &StagedDerivative,
        producer_request: &crate::admission::ProducerRegistrationRequest,
    ) -> Result<bool, CompilerError> {
        let reference = &producer_request.canonical_commit_ref;
        if reference.is_pending() {
            return Ok(false);
        }
        let cursor = producer_request
            .admission_canonical_commit_cursor
            .as_ref()
            .ok_or(CompilerError::MissingCanonicalCommit)?;
        let expected = crate::canonical_subject_digest(&staged.provenance)?;
        self.admission
            .validate_canonical_commit(cursor, reference, &expected)
            .map_err(CompilerError::CanonicalCommitNotEstablished)
    }
}

impl PublicationAuthority for AdmissionPublicationAuthority<'_> {
    fn obtain_proof(
        &mut self,
        staged: &StagedDerivative,
        lease: &WorkerLease,
    ) -> Result<PublicationProof, CompilerError> {
        // The producer identity and the scope boundary come from the durable
        // admission request, never from a caller-supplied boolean or enum.
        let producer_request = self
            .admission
            .producer_request(&self.producer_work_item_id)
            .map_err(map_admission_error)?;

        // Lease fencing is judged against the generation staging recorded, never
        // against the caller's own claim. Echoing `lease.generation` into the
        // proof would make the gate's `proof.generation != lease.generation`
        // comparison vacuous.
        if lease.operation_id.0 != producer_request.operation_id.as_str()
            || lease.generation != staged.provenance.attempt_generation
        {
            return Err(CompilerError::StaleWorker);
        }

        let producer_admitted = self
            .admission
            .is_producer_registered(&producer_request.producer_identity)
            .map_err(map_admission_error)?;

        // The same artifact identity mapping the compiler applies before it
        // calls the gate: derivative id -> artifact ref, publication id ->
        // artifact version.
        let artifact_ref = OpaqueId::new(staged.derivative_id.0.clone())
            .map_err(|_| CompilerError::InvalidIdentity)?;
        let artifact_version = OpaqueId::new(staged.publication_id.0.clone())
            .map_err(|_| CompilerError::InvalidIdentity)?;
        let dependency_entries = self
            .admission
            .dependency_entries_for(
                &artifact_ref,
                &artifact_version,
                &self.producer_work_item_id,
            )
            .map_err(|error| match error {
                crate::admission::AdmissionError::ReceiptMismatch
                | crate::admission::AdmissionError::DependencySetIncomplete => {
                    CompilerError::IncompleteDependencyClosure
                }
                _ => CompilerError::AdmissionStoreFailure,
            })?;

        // The staged closure is a set, not a count.
        let staged_dependencies: std::collections::BTreeSet<_> = staged
            .dependency_ids
            .iter()
            .map(|id| id.0.as_str())
            .collect();

        if staged_dependencies.len() != staged.dependency_ids.len()
            || dependency_entries.len() != staged_dependencies.len()
        {
            return Err(CompilerError::IncompleteDependencyClosure);
        }

        let mut registered_dependencies = std::collections::BTreeSet::new();

        for (request, _receipt) in &dependency_entries {
            // Each edge must belong to the requested producer work item.
            if request.producer_work_item_id != self.producer_work_item_id {
                return Err(CompilerError::IncompleteDependencyClosure);
            }

            // Scope must be identical, not merely non-empty.
            if request.scope_refs != producer_request.scope_refs {
                return Err(CompilerError::IncompleteDependencyClosure);
            }

            // The edge must belong to the staged dependency closure.
            if !staged_dependencies.contains(request.source_ref.as_str()) {
                return Err(CompilerError::IncompleteDependencyClosure);
            }

            // The edge must belong to the producer's declared source inventory.
            if !producer_request.source_refs.contains(&request.source_ref) {
                return Err(CompilerError::IncompleteDependencyClosure);
            }

            // Provenance lineage must match the admitted producer request.
            if request.lineage_digest != producer_request.source_lineage_digest {
                return Err(CompilerError::IncompleteDependencyClosure);
            }

            if request.required_dependency_count as usize != staged_dependencies.len() {
                return Err(CompilerError::IncompleteDependencyClosure);
            }

            if !registered_dependencies.insert(request.source_ref.as_str()) {
                return Err(CompilerError::IncompleteDependencyClosure);
            }
        }

        if registered_dependencies != staged_dependencies {
            return Err(CompilerError::IncompleteDependencyClosure);
        }

        let dependency_closure_complete = true;

        // D4: the hidden state is durable already, so it is read rather than
        // withheld. Any failure to read the designated record is an authority
        // failure, which `PublicationGate` propagates as an error.
        let storage_prepared_hidden = self
            .storage
            .publication_state(
                staged.publication_id.0.as_str(),
                &producer_request.scope_refs,
            )
            .map_err(|_| CompilerError::AdmissionStoreFailure)?
            == Some(PublicationState::PreparedHidden);

        // D-OWNER-DECISION-CANONICAL-COMMIT-001 §4.3: the only permitted source of
        // `canonical_commit_confirmed`. `Ok(true)` confirms; `Ok(false)` is a
        // subject-content mismatch and leaves the flag false; `Err` is an
        // authority failure and is propagated unchanged, never converted to
        // `false` or to a publication disposition.
        let canonical_commit_confirmed =
            self.canonical_commit_confirmed(staged, &producer_request)?;

        Ok(PublicationProof {
            publication_id: staged.publication_id.clone(),
            generation: staged.provenance.attempt_generation,
            producer_admitted,
            dependency_closure_complete,
            storage_prepared_hidden,
            canonical_commit_confirmed,
            // OWNER-DECISION-PUBLICATION-RECORD-001:
            // The local ledger exposes I authorization-decision writers and validators.
            // However, the compiler publication contract has not defined the authoritative
            // subject binding for this publication.
            // Do not derive or invent that subject here.
            // Until the binding contract is closed, both fields remain fail-closed.
            publication_participant_admitted: false,
            protected_visibility_authorized: false,
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::admission::{
        DependencyRegistrationRequest, ProducerRegistrationRequest, RegistrationDisposition,
    };
    use crate::{
        CompilerError, Identity, NormalizedIR, Provenance, PublicationDisposition, PublicationGate,
        StageName, StagingInput, StagingStage, Visibility,
    };
    use memory_domain::{Memory, MemoryLifecycle, MemoryVersion, ScopeKind, ScopeRef};
    use memory_storage::PrepareRequest;
    use memory_storage_sqlite::SqliteMemoryStorage;

    fn id(value: &str) -> OpaqueId {
        OpaqueId::new(value).unwrap()
    }

    fn identity(value: &str) -> Identity {
        Identity(value.into())
    }

    fn scope() -> ScopeRef {
        ScopeRef {
            scope_id: id("scope-1"),
            scope_kind: ScopeKind::User,
            namespace_key: "user:scope-1".into(),
        }
    }

    fn memory() -> Memory {
        Memory {
            memory_id: id("memory-1"),
            memory_kind: "knowledge".into(),
            scope_refs: vec![scope()],
            current_version_id: None,
            lifecycle_state: MemoryLifecycle::Candidate,
            retention_class: "default".into(),
            sensitivity: "normal".into(),
            created_at: "now".into(),
            updated_at: "now".into(),
        }
    }

    fn version() -> MemoryVersion {
        MemoryVersion {
            memory_version_id: id("version-1"),
            memory_id: id("memory-1"),
            version_number: 1,
            parent_version_id: None,
            created_at: "now".into(),
            author_kind: "test".into(),
            change_reason: "test".into(),
            claims: vec![],
            entity_refs: vec![],
            relation_refs: vec![],
            source_refs: vec![],
            provenance_refs: vec![],
            content_digest: "digest-version-1".into(),
            schema_version: "1".into(),
        }
    }

    fn producer_request() -> ProducerRegistrationRequest {
        ProducerRegistrationRequest {
            producer_work_item_id: id("work-1"),
            producer_class: "compiler".into(),
            producer_identity: id("producer-identity"),
            source_refs: vec![id("event-1")],
            source_lineage_digest: "lineage-1".into(),
            scope_refs: vec![scope()],
            operation_id: id("operation-1"),
            correlation_id: id("correlation-1"),
            causation_id: None,
            admission_canonical_commit_cursor: Some(id("commit-cursor-1")),
            canonical_commit_ref: memory_domain::CanonicalCommitRef::pending_d(),
            observed_fence_cursor: id("fence-observation-0"),
            permission_epoch: id("permission-epoch-1"),
            request_digest: "producer-request-digest-1".into(),
            producer_schema_version: "v1".into(),
        }
    }

    fn dependency_request() -> DependencyRegistrationRequest {
        DependencyRegistrationRequest {
            dependency_registration_id: id("dependency-1"),
            artifact_ref: id("derivative-1"),
            artifact_version: id("publication-1"),
            producer_work_item_id: id("work-1"),
            derivation_run_id: id("run-1"),
            source_ref: id("event-1"),
            source_version: None,
            provenance_ref: id("provenance-1"),
            scope_refs: vec![scope()],
            lineage_digest: "lineage-1".into(),
            required_dependency_count: 1,
            request_digest: "dependency-request-digest-1".into(),
        }
    }

    fn lease() -> WorkerLease {
        WorkerLease {
            operation_id: identity("operation-1"),
            worker_id: identity("worker-1"),
            generation: 1,
        }
    }

    fn staged() -> StagedDerivative {
        StagedDerivative {
            derivative_id: identity("derivative-1"),
            publication_id: identity("publication-1"),
            event_id: identity("event-1"),
            values: vec!["value".into()],
            dependency_ids: vec![identity("event-1")],
            dependency_closure_digest: "event-1".into(),
            visibility: Visibility::Hidden,
            provenance: Provenance {
                source_event_id: identity("event-1"),
                source_payload_digest: "sha256:test".into(),
                payload_digest_algorithm: "sha256".into(),
                canonicalization_version: "raw-v1".into(),
                stage_output_id: identity("derivative-1"),
                upstream_outputs: vec![],
                compiler_version: crate::COMPILER_VERSION.into(),
                parameter_digest: "dependency-closure:event-1".into(),
                stage_name: StageName::Staging,
                attempt_generation: 1,
            },
        }
    }

    fn admitted_store() -> AdmissionStore {
        admitted_store_with(
            Some(id("commit-cursor-1")),
            memory_domain::CanonicalCommitRef::pending_d(),
        )
    }

    fn admitted_store_with(
        cursor: Option<OpaqueId>,
        reference: memory_domain::CanonicalCommitRef,
    ) -> AdmissionStore {
        let mut admission = AdmissionStore::in_memory().unwrap();
        admission
            .register_producer(&id("producer-identity"), "registry-digest-1")
            .unwrap();
        let mut request = producer_request();
        request.admission_canonical_commit_cursor = cursor;
        request.canonical_commit_ref = reference;
        let receipt = admission.register_producer_work(request).unwrap();
        assert_eq!(receipt.disposition, RegistrationDisposition::Accepted);
        admission.register_dependency(dependency_request()).unwrap();
        admission
    }

    /// A fully admitted store whose request carries a reference backed by a real
    /// `canonical_commits` row for exactly the derivative `staged()` describes.
    fn admitted_store_with_issued_record(issued_at: &str) -> AdmissionStore {
        let subject = crate::canonical_subject_digest(&staged().provenance).unwrap();
        let mut admission = AdmissionStore::in_memory().unwrap();
        admission
            .register_producer(&id("producer-identity"), "registry-digest-1")
            .unwrap();
        let commit_id = id("commit-1");
        let reference = admission
            .issue_canonical_commit(
                &commit_id,
                &memory_domain::IssuerId::new(memory_domain::DEV_BASELINE_ISSUER).unwrap(),
                &subject,
                issued_at,
            )
            .unwrap();
        let mut request = producer_request();
        request.admission_canonical_commit_cursor = Some(commit_id);
        request.canonical_commit_ref = reference;
        let receipt = admission.register_producer_work(request).unwrap();
        assert_eq!(receipt.disposition, RegistrationDisposition::Accepted);
        admission.register_dependency(dependency_request()).unwrap();
        admission
    }

    fn storage_with_prepared_hidden() -> SqliteMemoryStorage {
        let mut storage = SqliteMemoryStorage::in_memory().unwrap();
        storage.create_memory(memory(), &[scope()]).unwrap();
        storage
            .prepare_version(
                PrepareRequest {
                    memory_id: id("memory-1"),
                    expected_current_version: None,
                    new_version: version(),
                    idempotency_key: "prepare-op-1".into(),
                    request_digest: "prepare-digest-1".into(),
                    publication_id: "publication-1".into(),
                    generation: 1,
                },
                &[scope()],
            )
            .unwrap();
        storage
    }

    #[test]
    fn adapter_reports_sourced_flags_and_leaves_unsourced_flags_false() {
        let admission = admitted_store();
        let storage = storage_with_prepared_hidden();
        let mut authority = AdmissionPublicationAuthority::new(
            admission,
            &storage,
            ProducerWorkItemId::new(id("work-1")),
        );

        let proof = authority.obtain_proof(&staged(), &lease()).unwrap();

        assert!(
            proof.producer_admitted,
            "ledger holds a producer_registry row"
        );
        assert!(
            proof.dependency_closure_complete,
            "ledger holds the complete dependency set"
        );
        assert!(
            proof.storage_prepared_hidden,
            "storage holds a PreparedHidden row for this publication"
        );

        // OWNER-DECISION-PUBLICATION-RECORD-001 D3. These three carry no
        // authoritative issuer, so the adapter may only report `false`.
        assert!(!proof.canonical_commit_confirmed);
        assert!(!proof.publication_participant_admitted);
        assert!(!proof.protected_visibility_authorized);
        assert_eq!(proof.publication_id, identity("publication-1"));
        assert_eq!(proof.generation, 1);
    }

    /// GAP-12 closure criterion 3: a caller-supplied cursor alone must not be able
    /// to produce `canonical_commit_confirmed == true` in any `PublicationProof`.
    ///
    /// The two facts are deliberately separated. Staging accepts the run because a
    /// cursor was recorded (D6.2 renamed that precondition to say so); the
    /// production adapter still refuses to call the commit confirmed (D6.1).
    #[test]
    fn caller_supplied_cursor_does_not_confirm_canonical_commit() {
        let admission = admitted_store();

        let recorded_cursor = admission
            .producer_request(&id("work-1"))
            .unwrap()
            .admission_canonical_commit_cursor;
        assert!(
            recorded_cursor.is_some(),
            "the fixture must actually persist a caller-supplied cursor"
        );

        let storage = storage_with_prepared_hidden();
        let mut authority = AdmissionPublicationAuthority::new(
            admission,
            &storage,
            ProducerWorkItemId::new(id("work-1")),
        );

        let proof = authority.obtain_proof(&staged(), &lease()).unwrap();

        assert!(
            !proof.canonical_commit_confirmed,
            "a caller-supplied cursor is not evidence of a confirmed canonical commit (D6.3)"
        );
    }

    #[test]
    fn staging_accepts_a_recorded_cursor_without_calling_the_commit_confirmed() {
        let staged = StagingStage::run(
            StagingInput {
                normalized: NormalizedIR {
                    event_id: identity("event-1"),
                    values: vec!["value".into()],
                    provenance: Provenance {
                        source_event_id: identity("event-1"),
                        source_payload_digest: "sha256:test".into(),
                        payload_digest_algorithm: "sha256".into(),
                        canonicalization_version: "raw-v1".into(),
                        stage_output_id: identity("derivative-1"),
                        upstream_outputs: vec![],
                        compiler_version: crate::COMPILER_VERSION.into(),
                        parameter_digest: "dependency-closure:event-1".into(),
                        stage_name: StageName::Normalization,
                        attempt_generation: 1,
                    },
                },
                derivative_id: identity("derivative-1"),
                publication_id: identity("publication-1"),
                dependency_ids: vec![identity("event-1")],
                dependency_closure_complete: true,
                producer_admitted: true,
                canonical_commit_cursor_recorded: true,
            },
            1,
        )
        .expect("a recorded cursor satisfies the renamed staging precondition");

        assert_eq!(staged.derivative_id, identity("derivative-1"));
        assert_eq!(
            staged.visibility,
            Visibility::Hidden,
            "staging yields a hidden derivative; it never publishes"
        );
    }

    #[test]
    fn staging_rejects_a_run_with_no_recorded_cursor() {
        let error = StagingStage::run(
            StagingInput {
                normalized: NormalizedIR {
                    event_id: identity("event-1"),
                    values: vec!["value".into()],
                    provenance: Provenance {
                        source_event_id: identity("event-1"),
                        source_payload_digest: "sha256:test".into(),
                        payload_digest_algorithm: "sha256".into(),
                        canonicalization_version: "raw-v1".into(),
                        stage_output_id: identity("derivative-1"),
                        upstream_outputs: vec![],
                        compiler_version: crate::COMPILER_VERSION.into(),
                        parameter_digest: "dependency-closure:event-1".into(),
                        stage_name: StageName::Normalization,
                        attempt_generation: 1,
                    },
                },
                derivative_id: identity("derivative-1"),
                publication_id: identity("publication-1"),
                dependency_ids: vec![identity("event-1")],
                dependency_closure_complete: true,
                producer_admitted: true,
                canonical_commit_cursor_recorded: false,
            },
            1,
        )
        .expect_err("staging must still refuse when no cursor was recorded");

        assert_eq!(error, CompilerError::MissingCanonicalCommit);
    }

    #[test]
    fn gate_returns_blocked_not_published_for_the_production_adapter() {
        let admission = admitted_store();
        let storage = storage_with_prepared_hidden();
        let mut authority = AdmissionPublicationAuthority::new(
            admission,
            &storage,
            ProducerWorkItemId::new(id("work-1")),
        );

        let outcome = PublicationGate::run(staged(), &lease(), 1, &mut authority).unwrap();

        assert_eq!(
            outcome.disposition,
            PublicationDisposition::Blocked,
            "a missing authoritative issuer blocks publication; it must not publish"
        );
        assert_eq!(outcome.derivative.visibility, Visibility::Hidden);
    }

    #[test]
    fn adapter_fails_rather_than_defaults_when_the_ledger_has_no_record() {
        let admission = AdmissionStore::in_memory().unwrap();
        let storage = SqliteMemoryStorage::in_memory().unwrap();
        let mut authority = AdmissionPublicationAuthority::new(
            admission,
            &storage,
            ProducerWorkItemId::new(id("work-1")),
        );

        // An absent ledger row is not "not admitted"; it is an authority that
        // cannot answer, and the adapter reports it as an error.
        assert_eq!(
            authority.obtain_proof(&staged(), &lease()),
            Err(CompilerError::MissingProducerAdmission)
        );
    }

    #[test]
    fn adapter_reports_storage_prepared_hidden_false_without_a_preparation_row() {
        let admission = admitted_store();
        let mut storage = SqliteMemoryStorage::in_memory().unwrap();
        storage.create_memory(memory(), &[scope()]).unwrap();
        let mut authority = AdmissionPublicationAuthority::new(
            admission,
            &storage,
            ProducerWorkItemId::new(id("work-1")),
        );

        let proof = authority.obtain_proof(&staged(), &lease()).unwrap();

        assert!(proof.producer_admitted);
        assert!(proof.dependency_closure_complete);
        assert!(
            !proof.storage_prepared_hidden,
            "no preparation row exists for this publication id"
        );
    }

    /// §4.3 + §8 criteria 9 and 11: a validated record confirms the commit, and
    /// because `publication_participant_admitted` and
    /// `protected_visibility_authorized` still have no issuer (GAP-13) the gate
    /// reports `Suppressed`, not `Published`.
    #[test]
    fn a_validated_record_confirms_the_commit_and_the_gate_still_suppresses() {
        let admission = admitted_store_with_issued_record("2026-11-22T00:00:00Z");
        let storage = storage_with_prepared_hidden();
        let mut authority = AdmissionPublicationAuthority::new(
            admission,
            &storage,
            ProducerWorkItemId::new(id("work-1")),
        );

        let proof = authority.obtain_proof(&staged(), &lease()).unwrap();
        assert!(
            proof.canonical_commit_confirmed,
            "only a validated Ok(true) may set the flag"
        );
        assert!(!proof.publication_participant_admitted);
        assert!(!proof.protected_visibility_authorized);

        let outcome = PublicationGate::run(staged(), &lease(), 1, &mut authority).unwrap();
        assert_eq!(outcome.disposition, PublicationDisposition::Suppressed);
        assert_eq!(
            outcome.derivative.visibility,
            Visibility::Hidden,
            "Suppressed never publishes"
        );
    }

    /// A reference that names a real row but a subject digest that does not match
    /// the derivative is `Ok(false)`: the flag stays false and the gate blocks.
    #[test]
    fn a_subject_mismatch_leaves_the_flag_false_and_blocks() {
        let mut admission = admission_ledger();
        // Issue a commit under a different commit id and point the request at it, so
        // the row exists and matches the reference but not this derivative's subject.
        let other_subject = OpaqueId::new("f".repeat(64)).unwrap();
        let other = admission
            .issue_canonical_commit(
                &id("commit-2"),
                &memory_domain::IssuerId::new(memory_domain::DEV_BASELINE_ISSUER).unwrap(),
                &other_subject,
                "2026-11-22T00:00:00Z",
            )
            .unwrap();
        let mut request = producer_request();
        request.producer_work_item_id = id("work-2");
        request.request_digest = "producer-request-digest-2".into();
        request.admission_canonical_commit_cursor = Some(id("commit-2"));
        request.canonical_commit_ref = other;
        admission.register_producer_work(request).unwrap();
        // This work item publishes its own artifact, so it registers its own edge.
        register_staged_dependency(&mut admission, "work-2", "2");

        let storage = storage_with_prepared_hidden();
        let mut authority = AdmissionPublicationAuthority::new(
            admission,
            &storage,
            ProducerWorkItemId::new(id("work-2")),
        );

        let proof = authority.obtain_proof(&staged(), &lease()).unwrap();
        assert!(
            !proof.canonical_commit_confirmed,
            "a subject mismatch is Ok(false), not confirmation"
        );
        let outcome = PublicationGate::run(staged(), &lease(), 1, &mut authority).unwrap();
        assert_eq!(outcome.disposition, PublicationDisposition::Blocked);
    }

    /// A reference naming no row at all is an authority failure: it must surface
    /// as an error, never as `false` and never as a disposition.
    #[test]
    fn a_missing_record_surfaces_as_an_error_from_the_adapter() {
        let mut admission = admission_ledger();
        let orphan = memory_domain::CanonicalCommitRef::from_issued_data(
            memory_domain::CanonicalCommitData {
                commit_id: id("commit-never-issued"),
                issuer: memory_domain::IssuerId::new(memory_domain::DEV_BASELINE_ISSUER).unwrap(),
                subject_digest: crate::canonical_subject_digest(&staged().provenance).unwrap(),
                issued_at: "2026-11-22T00:00:00Z".into(),
            },
        )
        .unwrap();
        let mut request = producer_request();
        request.producer_work_item_id = id("work-3");
        request.request_digest = "producer-request-digest-3".into();
        request.admission_canonical_commit_cursor = Some(id("commit-never-issued"));
        request.canonical_commit_ref = orphan;
        admission.register_producer_work(request).unwrap();
        // This work item publishes its own artifact, so it registers its own edge.
        register_staged_dependency(&mut admission, "work-3", "3");

        let storage = storage_with_prepared_hidden();
        let mut authority = AdmissionPublicationAuthority::new(
            admission,
            &storage,
            ProducerWorkItemId::new(id("work-3")),
        );

        assert_eq!(
            authority.obtain_proof(&staged(), &lease()),
            Err(CompilerError::CanonicalCommitNotEstablished(
                crate::admission::CanonicalCommitValidationError::RecordMissing
            ))
        );
    }

    /// A ledger holding only the producer-class registration: no work item and no
    /// dependency edges, so a test can describe exactly one work item from scratch.
    fn admission_ledger() -> AdmissionStore {
        let mut admission = AdmissionStore::in_memory().unwrap();
        admission
            .register_producer(&id("producer-identity"), "registry-digest-1")
            .unwrap();
        admission
    }

    /// Register the one dependency edge `staged()` declares, under `work_item`.
    ///
    /// Fixtures that publish as a work item other than `work-1` need their own
    /// edge: since `dependency_closure_complete` is work-item scoped, an edge
    /// registered by `work-1` no longer closes another work item's closure.
    fn register_staged_dependency(admission: &mut AdmissionStore, work_item: &str, suffix: &str) {
        let mut edge = dependency_request();
        edge.dependency_registration_id = id(&format!("dependency-{suffix}"));
        edge.producer_work_item_id = id(work_item);
        edge.request_digest = format!("dependency-request-digest-{suffix}");
        admission.register_dependency(edge).unwrap();
    }

    /// Build a proof for `work-1` from `admission`, with storage already holding a
    /// `PreparedHidden` row for `publication-1`.
    fn proof_from(
        admission: AdmissionStore,
        lease: &WorkerLease,
    ) -> Result<PublicationProof, CompilerError> {
        let storage = storage_with_prepared_hidden();
        let mut authority = AdmissionPublicationAuthority::new(
            admission,
            &storage,
            ProducerWorkItemId::new(id("work-1")),
        );
        authority.obtain_proof(&staged(), lease)
    }

    /// A registered store whose `work-1` request is accepted but which carries no
    /// dependency edges at all: each negative test registers its own edge.
    fn admitted_store_without_dependencies() -> AdmissionStore {
        let mut admission = AdmissionStore::in_memory().unwrap();
        admission
            .register_producer(&id("producer-identity"), "registry-digest-1")
            .unwrap();
        let receipt = admission
            .register_producer_work(producer_request())
            .unwrap();
        assert_eq!(receipt.disposition, RegistrationDisposition::Accepted);
        admission
    }

    /// Register one extra work item so a test can prove that edges registered
    /// under a *different* work item do not satisfy this one's closure.
    fn register_second_work_item(admission: &mut AdmissionStore) {
        let mut other = producer_request();
        other.producer_work_item_id = id("work-2");
        other.request_digest = "producer-request-digest-2".into();
        admission.register_producer_work(other).unwrap();
    }

    /// The dependency ledger is keyed by artifact, not by work item, so a bare
    /// count let another producer's edges complete this publication's closure.
    /// §3.3 of the joint decision requires one durable completeness unit per
    /// submission; a foreign edge is not part of this unit.
    #[test]
    fn foreign_work_item_dependencies_cannot_complete_publication_closure() {
        let mut admission = admitted_store_without_dependencies();
        register_second_work_item(&mut admission);
        let mut edge = dependency_request();
        edge.producer_work_item_id = id("work-2");
        edge.dependency_registration_id = id("dependency-2");
        edge.request_digest = "dependency-request-digest-2".into();
        admission.register_dependency(edge).unwrap();

        assert_eq!(
            proof_from(admission, &lease()),
            Err(CompilerError::IncompleteDependencyClosure),
            "an edge registered by work-2 must not complete work-1's closure"
        );
    }

    /// The registered edge set must equal the staged closure, not merely match its
    /// size. `phase-3.8-e` §5 requires every direct source edge and the
    /// complete-set digest, not a count.
    #[test]
    fn dependency_source_set_must_match_staged_closure() {
        let mut admission = admitted_store_without_dependencies();
        let mut edge = dependency_request();
        edge.source_ref = id("event-9");
        admission.register_dependency(edge).unwrap();

        assert_eq!(
            proof_from(admission, &lease()),
            Err(CompilerError::IncompleteDependencyClosure),
            "an edge for event-9 cannot stand in for the staged event-1 closure"
        );
    }

    /// §5 of `phase-3.8-e`: a changed Scope yields no publication capability.
    #[test]
    fn dependency_scope_must_match_producer_scope() {
        let mut admission = admitted_store_without_dependencies();
        let mut edge = dependency_request();
        edge.scope_refs = vec![ScopeRef {
            scope_id: id("scope-2"),
            scope_kind: ScopeKind::User,
            namespace_key: "user:scope-2".into(),
        }];
        admission.register_dependency(edge).unwrap();

        assert_eq!(
            proof_from(admission, &lease()),
            Err(CompilerError::IncompleteDependencyClosure),
            "an edge registered under another scope must not close this closure"
        );
    }

    /// §5 of `phase-3.8-e`: an edge carries the lineage it was registered with;
    /// an edge whose lineage digest differs from the admitted request is not part
    /// of the same immutable set.
    #[test]
    fn dependency_lineage_must_match_producer_lineage() {
        let mut admission = admitted_store_without_dependencies();
        let mut edge = dependency_request();
        edge.lineage_digest = "lineage-9".into();
        admission.register_dependency(edge).unwrap();

        assert_eq!(
            proof_from(admission, &lease()),
            Err(CompilerError::IncompleteDependencyClosure),
            "a divergent lineage digest is a different dependency set"
        );
    }

    /// E36-05: an old worker resuming after its lease was superseded must not
    /// publish. The proof generation comes from the staging record, and a lease
    /// that disagrees with it is stale rather than merely mislabelled.
    #[test]
    fn stale_lease_generation_is_rejected_before_proof_creation() {
        let admission = admitted_store();
        let stale_lease = WorkerLease {
            operation_id: identity("operation-1"),
            worker_id: identity("worker-1"),
            generation: 99,
        };

        assert_eq!(
            proof_from(admission, &stale_lease),
            Err(CompilerError::StaleWorker),
            "a lease generation the staged attempt never recorded is stale"
        );
    }

    /// A lease with a current-looking generation still belongs to exactly one
    /// operation; it cannot be replayed against another admitted work item.
    #[test]
    fn lease_operation_must_match_admitted_work_operation() {
        let admission = admitted_store();
        let foreign_operation = WorkerLease {
            operation_id: identity("operation-2"),
            worker_id: identity("worker-1"),
            generation: 1,
        };

        assert_eq!(
            proof_from(admission, &foreign_operation),
            Err(CompilerError::StaleWorker),
            "the lease must name the admitted work item's operation"
        );
    }
}
