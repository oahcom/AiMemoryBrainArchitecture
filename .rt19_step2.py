import pathlib

root = pathlib.Path(r"D:\code\wt-rt19s4")
p = root / "crates/memory-compiler/src/admission.rs"
s = p.read_text(encoding="utf-8")

s = s.replace("use memory_event_store_sqlite::SqliteAdmissionLedger;",
              "use memory_event_store::testing::InMemoryAdmissionLedger;")
s = s.replace("""    fn ledger() -> AdmissionLedger<SqliteAdmissionLedger> {
        AdmissionLedger::new(SqliteAdmissionLedger::in_memory().unwrap())
    }

    fn open_ledger(path: &std::path::Path) -> AdmissionLedger<SqliteAdmissionLedger> {
        AdmissionLedger::new(SqliteAdmissionLedger::open(path).unwrap())
    }
""", """    fn ledger() -> AdmissionLedger<InMemoryAdmissionLedger> {
        AdmissionLedger::new(InMemoryAdmissionLedger::new())
    }
""")
s = s.replace("""    /// Read-side record override used to reproduce corrupt durable rows without
    /// naming SQL. All writes and transactions still go to SQLite.""",
              """    /// Read-side record override used to reproduce corrupt durable rows without
    /// naming storage internals.""")
s = s.replace("        inner: SqliteAdmissionLedger,", "        inner: InMemoryAdmissionLedger,")
s = s.replace("AdmissionLedger<SqliteAdmissionLedger>", "AdmissionLedger<InMemoryAdmissionLedger>")

# Cut the cross-handle race test (migrated to brain-cli/tests).
start = s.index("    #[test]\n    fn fence_and_gate_compete_on_one_protocol_sequence_exactly_one_wins()")
end = s.index("    // ---- canonical commit record and validator")
s = s[:start] + s[end:]

s = s.replace("    use std::sync::{Arc, Barrier};\n    use std::thread;\n\n", "")

p.write_text(s, encoding="utf-8", newline="")
print("remaining:", len([l for l in s.splitlines() if "Sqlite" in l or "sqlite" in l]))
