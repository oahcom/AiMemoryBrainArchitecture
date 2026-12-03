import pathlib

root = pathlib.Path(r"D:\code\wt-rt19s4")

p = root / "crates/memory-compiler/src/admission.rs"
s = p.read_text(encoding="utf-8")
anchor = """    #[test]
    fn publication_gate_pending_cannot_be_suppressed() {
        assert!(
            !legal_transition(
                WorkState::PublicationGatePending,
                WorkState::SuppressedQuarantined
            ),
            "an unresolved publication decision must not become suppressed"
        );
    }
}
"""
assert anchor in s
new_tests = """    #[test]
    fn publication_gate_pending_cannot_be_suppressed() {
        assert!(
            !legal_transition(
                WorkState::PublicationGatePending,
                WorkState::SuppressedQuarantined
            ),
            "an unresolved publication decision must not become suppressed"
        );
    }

    #[test]
    fn install_fence_advances_both_counters_and_persists_them() {
        let mut db = ledger();
        let observed = db.observe_fence().unwrap();
        let installed = db.install_fence(observed.protocol_sequence).unwrap();
        assert_eq!(installed.fence_generation, observed.fence_generation + 1);
        assert_eq!(installed.protocol_sequence, observed.protocol_sequence + 1);
        assert_eq!(db.observe_fence().unwrap(), installed);
    }

    #[test]
    fn install_fence_rejects_a_stale_observed_sequence() {
        let mut db = ledger();
        let observed = db.observe_fence().unwrap();
        db.install_fence(observed.protocol_sequence).unwrap();
        assert!(matches!(
            db.install_fence(observed.protocol_sequence),
            Err(AdmissionError::StaleProtocol { expected, actual })
                if expected == observed.protocol_sequence
                    && actual == observed.protocol_sequence + 1
        ));
    }

    #[test]
    fn final_gate_rejects_a_receipt_set_that_differs_from_stored_edges() {
        let mut db = ledger();
        register_work(&mut db, producer()).unwrap();
        let first = db
            .register_dependency(dependency("dep-1", "source-1"))
            .unwrap();
        db.register_dependency(dependency("dep-2", "source-2"))
            .unwrap();
        let observed = db.observe_fence().unwrap();
        assert!(matches!(
            db.final_publication_gate(gate(observed, vec![first.receipt_id])),
            Err(AdmissionError::ReceiptMismatch)
        ));
        assert!(!db
            .is_artifact_visible(&id("artifact-1"), &id("artifact-version-1"))
            .unwrap());
    }

    #[test]
    fn final_gate_consumes_the_protocol_sequence_exactly_once() {
        let mut db = ledger();
        register_work(&mut db, producer()).unwrap();
        let first = db
            .register_dependency(dependency("dep-1", "source-1"))
            .unwrap();
        let second = db
            .register_dependency(dependency("dep-2", "source-2"))
            .unwrap();
        let observed = db.observe_fence().unwrap();
        let request = gate(observed, vec![first.receipt_id, second.receipt_id]);
        let receipt = db.final_publication_gate(request.clone()).unwrap();
        assert_eq!(db.final_publication_gate(request.clone()).unwrap(), receipt);

        let mut next = request;
        next.publication_operation_id = id("publication-op-2");
        next.request_digest = "publication-digest-2".into();
        assert!(matches!(
            db.final_publication_gate(next),
            Err(AdmissionError::StaleProtocol { .. })
        ));
    }

    #[test]
    fn final_gate_replay_with_a_changed_digest_is_an_idempotency_conflict() {
        let mut db = ledger();
        register_work(&mut db, producer()).unwrap();
        let first = db
            .register_dependency(dependency("dep-1", "source-1"))
            .unwrap();
        let second = db
            .register_dependency(dependency("dep-2", "source-2"))
            .unwrap();
        let observed = db.observe_fence().unwrap();
        let request = gate(observed, vec![first.receipt_id, second.receipt_id]);
        db.final_publication_gate(request.clone()).unwrap();

        let mut replay = request;
        replay.request_digest = "publication-digest-changed".into();
        assert!(matches!(
            db.final_publication_gate(replay),
            Err(AdmissionError::IdempotencyConflict)
        ));
    }

    #[test]
    fn dependency_registration_rejects_an_unknown_work_item() {
        let mut db = ledger();
        let mut request = dependency("dep-1", "source-1");
        request.producer_work_item_id = id("work-missing");
        assert!(matches!(
            db.register_dependency(request),
            Err(AdmissionError::NotFound)
        ));
        assert_eq!(db.dependency_ledger_count().unwrap(), 0);
    }
}
"""
s = s.replace(anchor, new_tests)
p.write_text(s, encoding="utf-8", newline="")

p = root / "crates/memory-compiler/src/lib.rs"
s = p.read_text(encoding="utf-8")
anchor = """    #[test]
    fn failed_variant_exists_but_is_unreachable_here() {"""
assert anchor in s
new_tests = """    #[test]
    fn map_admission_error_treats_a_missing_producer_row_as_missing_admission() {
        assert_eq!(
            map_admission_error(admission::AdmissionError::NotFound),
            CompilerError::MissingProducerAdmission
        );
    }

    #[test]
    fn map_admission_error_treats_a_missing_port_row_as_missing_admission() {
        assert_eq!(
            map_admission_error(admission::AdmissionError::Port(
                memory_event_store::admission::AdmissionPortError::MissingRecord
            )),
            CompilerError::MissingProducerAdmission
        );
    }

    #[test]
    fn map_admission_error_treats_other_ledger_failures_as_ledger_failure() {
        assert_eq!(
            map_admission_error(admission::AdmissionError::IdempotencyConflict),
            CompilerError::AdmissionLedgerFailure
        );
        assert_eq!(
            map_admission_error(admission::AdmissionError::Port(
                memory_event_store::admission::AdmissionPortError::StorageUnavailable
            )),
            CompilerError::AdmissionLedgerFailure
        );
    }

    #[test]
    fn compile_replay_of_the_same_publication_operation_returns_the_same_receipt() {
        let mut store = admission::AdmissionLedger::new(
            memory_event_store::testing::InMemoryAdmissionLedger::new(),
        );
        let work_id = register_compile_inputs(&mut store);
        let mut compiler = MemoryCompiler {
            authority: TestAuthority {
                publication_admitted: true,
                visibility_authorized: true,
            },
            admission: store,
        };
        let first = compiler
            .compile(event(), staging_input(pipeline().2), lease(), 1, &work_id)
            .unwrap();
        let replay = compiler
            .compile(event(), staging_input(pipeline().2), lease(), 1, &work_id)
            .unwrap();
        assert_eq!(first, replay);
        assert_eq!(compiler.admission.publication_receipt_count().unwrap(), 1);
    }

    #[test]
    fn failed_variant_exists_but_is_unreachable_here() {"""
s = s.replace(anchor, new_tests, 1)
p.write_text(s, encoding="utf-8", newline="")
print("added")
