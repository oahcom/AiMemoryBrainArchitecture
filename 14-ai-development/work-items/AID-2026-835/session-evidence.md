# AID-2026-835 — session evidence

## Session identity

- Role: IMPLEMENTER (subagent session spawned by a coordinating session).
- Host: Windows, PowerShell only; WSL was not used.
- Repository: `D:\code\AiMemoryBrainArchitecture`, isolated worktree, base
  `origin/main` at `aaf032fe32c813d3573de0463eec730141798399`.
- `session_reference_status: NOT_RECORDED` — no durable session identifier was
  recorded by the harness, so none is asserted. The ChatGPT original ruling
  request is `NOT_AVAILABLE` in this session; the Owner ruling is consumed as
  the excerpt quoted inside `prompt-v1.md`.

## What was measured before the change

- `crates/brain-cli/src/main.rs` on the base commit no longer calls
  `search_fts5`: #2289 replaced it with `MemoryStore::list_changes` recall and
  captures the authority snapshot before collection.
- `crates/memory-storage-sqlite/src/fts5.rs` still exposes only `search_fts5`;
  there is no adapter-level lexical search anywhere in the crate.
- `git grep search_lexical` over `crates/` returned nothing.

## Scope correction forced by the base moving

The task book branched from `18c16d8d07`, where `collect_production_candidates`
called `search_fts5(Strict)` unconditionally and read before any authority
check. While this work item was in progress, #2289
(`fix(brain-cli): lexical recall by default, authority snapshot before recall`)
landed on `main` and fixed both problems by a different route: recall walks the
canonical commit log through the `MemoryStore` facade, and the authority
snapshot is taken before candidate collection.

That leaves two options, and the second is the honest one:

1. re-implement the CLI switch on top of #2289 — it would duplicate the same
   behaviour and reverse the layering #2289 established (CLI must not touch the
   SQLite adapter directly);
2. deliver the part that is still missing — the adapter-level
   `search_lexical` contract the ruling specified — and leave brain-cli alone.

This work item takes option 2 and says so in the manifest and the pull request.

## What the change does

`crates/memory-storage-sqlite/src/fts5.rs` gains `search_lexical`, beside
`search_fts5`, sharing `Fts5SearchRequest`, `Fts5SearchResponse`,
`Fts5SearchHit`, `Fts5SearchCompleteness` and `StorageError`. Canonical-only
read of `memories` joined to the current `versions` row; lifecycle `Forgotten`,
D-authority Memory/Version fences and scope intersection are filtered with the
same helpers `search_fts5` uses; query terms are split on non-alphanumeric
characters, lowercased with `str::to_lowercase` and matched as substrings; hits
sort by `(memory_id, version_id)` and truncate to the requested limit; the
response is always `Complete`.

## Verification actually run

```
python -X utf8 D:\code\opencode-supervisor\oc_tools.py cargo-check --worktree <worktree> --test -p memory-storage-sqlite
cargo test -p memory-storage-sqlite
cargo clippy -p memory-storage-sqlite --all-targets -- -D warnings
cargo fmt -p memory-storage-sqlite -- --check
```

All exited 0. Counts are recorded in `manifest.yaml`.

## Explicitly not claimed

- No complete FTS5 Port was implemented.
- No 7 Port split was performed.
- No RT gate is asserted to pass; nothing here claims Owner acceptance.
- brain-cli behaviour is unchanged by this pull request.
