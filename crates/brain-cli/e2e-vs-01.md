# E2E-VS-01 session evidence

Evidence for the `brain e2e-vs-01` vertical-slice command added in
`crates/brain-cli/src/e2e_vs_01.rs` and its integration test
`crates/brain-cli/tests/e2e_vs_01.rs`.

## Provenance

- Authoring session: ChatGPT conversation `6b0ea9a3-4aec-83ec-b4f7-8ec2e678d30c`, account `acct5`.
- The whole design and every line of the two files were produced by that session over four
  review rounds (design, first code, defect list, line-budget reduction). The executor only
  landed the bytes, ran `cargo fmt`, and opened the pull request.
- Final round rejected three defects before landing: a flag-form mismatch between module and
  test (`--max-rendered-bytes <n>` vs `--max-rendered-bytes=<n>`), a hop-record ordering bug
  that let a failed budget gate still emit `{"hop":"context"}`, and a `clippy::ptr_arg`
  violation in the cleanup helper.

## Hop contract recorded

| Hop | Assertion read back from disk | Crate exercised |
|---|---|---|
| `domain` | `Event::validate()` and `Claim::validate()` on the embedded fixture | `memory-domain` |
| `store` | one pending compile intent in the reopened event store; `read_current` returns `memory-version-demo-001` | `memory-event-store-sqlite`, `memory-store`, `memory-storage-sqlite` |
| `compiler` | `<out>.compiler-status` starts with `compiler stage blocked:` | `memory-compiler` |
| `context` | snapshot JSON has `context_version == 1`, one entry, `memory_id == memory-demo-001`, `rendered_bytes <= budget` | `memory-context` |
| `cli` | reopening the file delivery root yields an applied payload at version 1 for `session-demo-001` | `agent-integration` |

## Reproduce

```powershell
cargo test -p brain-cli
cargo fmt --all --check
cargo clippy -p brain-cli --all-targets -- -D warnings
```

## Blocking surface left open

The command consumes the existing pipeline and issues no fence or cursor. `D` Authority
issuance does not exist yet; the three local numbering sites
(`memory-storage-sqlite/src/lib.rs`, `memory-event-store-sqlite/src/forget_fence.rs`,
`memory-store/src/lib.rs` `FakeStorage`) and the `brain-cli` forget verbs remain unchanged.
`MemoryStorage` has no enumeration method, so this slice reads back only by identity.
