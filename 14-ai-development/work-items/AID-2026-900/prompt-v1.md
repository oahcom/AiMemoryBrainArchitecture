---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

Author one new Rust module `crates/memory-storage-sqlite/src/fts5.rs` in `oahcom/AiMemoryBrainArchitecture`: an FTS5 external-content full-text index over `versions.version_json`, created as `CREATE VIRTUAL TABLE IF NOT EXISTS versions_fts USING fts5(version_json, content='versions', content_rowid='rowid', tokenize='unicode61')` with the three official `AI`/`AD`/`AU` synchronization triggers (`delete` command for old values; `AU` = delete then insert), plus `ensure_schema`, `rebuild`, and `verify_consistency` returning `IndexConsistency`. Wire it into `lib.rs` with at most 10 added lines and add `#[cfg(test)] mod tests` coverage for insert, update, delete, induced drift repaired by `rebuild`, non-ASCII (CJK/emoji), empty and >10KB text.

Environment facts supplied to the authoring session: `rusqlite` 0.43 with the `bundled` feature exposes FTS5; `versions` is an ordinary rowid table; `memory_storage::StorageError` has no SQL variant, so every `rusqlite::Error` maps to `StorageError::TransactionUnavailable`; the crate must stay rustfmt- and clippy-clean with no new dependencies.

Operator-verified corrections folded into the authoring session (each backed by an executed SQLite probe or a `cargo test` run, not by memory):

- `SELECT count(*) FROM versions_fts` reads the external content table, so it always equals `SELECT count(*) FROM versions` and cannot detect drift. The delivered verifier therefore takes true index membership from the documented FTS5 shadow table `versions_fts_docsize` (`id` = document `rowid`) and keeps the content-backed count as `content_visible_rows`, explicitly documented as non-diagnostic.
- `INSERT INTO versions_fts(versions_fts) VALUES('integrity-check')` returns OK in every drifted state observed, including a fully emptied index, so it is not used as the drift detector.
- `unicode61` treats a contiguous CJK run as a single token: `MATCH '记忆大脑'` matches only when the indexed token is exactly that string, and emoji are separators rather than searchable tokens. The non-ASCII test was corrected accordingly.

Verification required before merge: `python -X utf8 D:\code\opencode-supervisor\oc_tools.py cargo-check --test -p memory-storage-sqlite`, `cargo test -p memory-storage-sqlite`, `cargo clippy -p memory-storage-sqlite -- -D warnings`, `cargo fmt --check`, and a diff at or below 400 lines.
