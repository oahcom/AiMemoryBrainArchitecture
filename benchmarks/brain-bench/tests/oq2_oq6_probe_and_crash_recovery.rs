//! Integration tests for Issue #2699 OQ-2 (rusqlite probe) and OQ-6 (SIGKILL process-crash).

#[path = "../benches/calibration/mod.rs"]
mod calibration;

#[test]
fn oq2_rusqlite_probe_reads_version_compile_options_and_pragmas() {
    let fp = calibration::capture();
    assert_eq!(fp.sqlite_version.as_deref(), Some(rusqlite::version()));
    let mem = fp.sqlite_probe.expect("in-memory probe");
    assert_eq!(mem.version, rusqlite::version());
    assert!(!mem.compile_options.is_empty());

    let db = calibration::TemporaryDatabase::new("oq2-probe");
    let mut store = db.open_store().expect("open_store");
    calibration::write_fixture(&mut store, "oq2-probe-mem", &calibration::benchmark_scope())
        .expect("fixture");
    drop(store);

    let p = calibration::probe_sqlite(Some(db.path())).expect("file probe");
    assert_eq!(p.version, rusqlite::version());
    assert!(!p.compile_options.is_empty());
    assert_eq!(
        p.journal_mode
            .as_deref()
            .map(str::to_ascii_lowercase)
            .as_deref(),
        Some("wal")
    );
    assert!(p.synchronous.is_some() && p.foreign_keys.is_some() && p.busy_timeout.is_some());
    assert!(p.secure_delete.is_some() && p.wal_autocheckpoint.is_some());
}

#[test]
fn oq6_nt10_process_crash_recovery_sigkill_fixture() {
    if let Some(code) = calibration::maybe_run_crash_child() {
        std::process::exit(code);
    }
    let elapsed = calibration::run_process_crash_recovery_with_args(&[
        "--exact",
        "oq6_nt10_process_crash_recovery_sigkill_fixture",
        "--nocapture",
    ])
    .expect("SIGKILL process-crash recovery");
    assert!(!elapsed.is_zero());
}
