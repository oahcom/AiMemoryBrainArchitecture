import pathlib, re

root = pathlib.Path(r"D:\code\wt-rt19s4")
p = root / "crates/memory-compiler/src/lib.rs"
s = p.read_text(encoding="utf-8")

# 1. Header
old_header = s[: s.index("#[cfg(feature = \"sqlite\")]")]
new_header = """//! Memory Compiler reference pipeline.
//! Deterministic five-stage reference pipeline. Admission state is reached
//! only through the backend-neutral `AdmissionLedgerPort` from
//! `memory-event-store`; no SQLite adapter is linked by this crate.
//! Production D/Storage authority integrations are provided by the
//! `publication_authority` adapter.

"""
s = new_header + s[len(old_header):]

# 2-4 ungate modules/import
s = s.replace('#[cfg(feature = "sqlite")]\npub mod admission;', "pub mod admission;")
s = s.replace('#[cfg(feature = "sqlite")]\npub mod publication_authority;', "pub mod publication_authority;")
s = s.replace('#[cfg(feature = "sqlite")]\nuse memory_event_store::admission::AdmissionLedgerPort;',
              'use memory_event_store::admission::AdmissionLedgerPort;')

# 6. Remove accepted_event_from doc + fn
start = s.index("/// Build the compiler input from a pending compile intent")
end = s.index("#[derive(Clone, Debug, Eq, PartialEq)]\npub struct IngestedEvent")
s = s[:start] + s[end:]

# 7. Remove outbox adapter tests module and fence module declaration
start = s.index('#[cfg(all(test, feature = "sqlite"))]\nmod outbox_adapter_tests {')
end = s.index("pub mod producer_admission;")
s = s[:start] + s[end:]

# 5. Drop remaining sqlite feature gates
s = s.replace('#[cfg(feature = "sqlite")]\n', "")

# 8-9 ledger substitution
s = s.replace("memory_event_store_sqlite::SqliteAdmissionLedger::in_memory().unwrap()",
              "memory_event_store::testing::InMemoryAdmissionLedger::new()")
s = s.replace("inner: memory_event_store_sqlite::SqliteAdmissionLedger,",
              "inner: memory_event_store::testing::InMemoryAdmissionLedger,")

p.write_text(s, encoding="utf-8", newline="")
print("lib.rs done, remaining sqlite refs:",
      len(re.findall(r"sqlite|Sqlite", s)))
