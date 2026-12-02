# AID-2026-835 — session evidence

## Session identity

- Role: IMPLEMENTER (subagent session spawned by a coordinating session).
- Host: Windows, PowerShell only; WSL was not used.
- Repository: `D:\code\AiMemoryBrainArchitecture`; isolated worktree for this
  work item; base `origin/main` at `4511b527453ea776beb8a1bce2c3f14975709044`.
- `session_reference_status: NOT_RECORDED` — this session has no durable
  session identifier recorded by the harness, so none is asserted. The ChatGPT
  original ruling request is `NOT_AVAILABLE` in this session; the Owner ruling
  was consumed as the quoted excerpt inside `prompt-v1.md`.

## What was measured before the change

- `crates/brain-cli/src/main.rs` called `search_fts5(..., Fts5ConsistencyMode::Strict)`
  unconditionally from the only production candidate collector.
- `git grep` over `crates/` found no `search_lexical`, no lexical fallback and
  no feature or environment switch around the FTS5 call.
- The same collector read `search_fts5` results before any read-authority
  check, so the read path bypassed authorization.

## What the change does

- `crates/memory-storage-sqlite/src/fts5.rs`: new `search_lexical` beside
  `search_fts5`, same `Fts5SearchRequest` / `Fts5SearchResponse` /
  `StorageError` contract. Canonical-only read of `memories` joined to the
  current `versions` row; lifecycle `Forgotten`, canonical and authoritative
  fences, and scope intersection are filtered; query terms are split on
  non-alphanumeric characters, lowercased with `str::to_lowercase` and matched
  as substrings; hits sort by `(memory_id, version_id)` and truncate to the
  requested limit; the response is always `Complete`.
- `crates/brain-cli/src/main.rs`: `SearchBackend` resolves to `Lexical` unless
  `AIMB_SEARCH_BACKEND=fts5`; the FTS5 index rebuild now runs only on that
  opt-in path; `collect_production_candidates_authorized` reads the CLI
  authority snapshot before any retrieval and fails closed with
  `ReadAuthorityUnavailable`.

## Verification actually run

```
python -X utf8 D:\code\opencode-supervisor\oc_tools.py cargo-check --worktree <worktree> --test -p memory-storage-sqlite
cargo test -p memory-storage-sqlite
cargo test -p brain-cli
cargo clippy -p memory-storage-sqlite -p brain-cli --all-targets -- -D warnings
cargo fmt -p memory-storage-sqlite -p brain-cli -- --check
```

All five exited 0. Test counts are recorded in `manifest.yaml` under
`evidence.test_result` and `implementation.tests`.

## Explicitly not claimed

- No complete FTS5 Port was implemented.
- No 7 Port split was performed.
- No RT gate is asserted to pass; nothing here claims Owner acceptance.
