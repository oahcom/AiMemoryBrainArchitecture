# AID-2026-923 session evidence

## Session identity

- Role: RT-08 test authoring and local verification; memory-context gate lane.
- Implementing AI session: `NOT_AVAILABLE` (no parseable session identifier is exposed to this lane).
- Prompt snapshot: `14-ai-development/work-items/AID-2026-923/prompt-v1.md`
  (SHA-256 `454f2ccf980b96aad382276699e4e1d5a0134d4b294f3ec149ea9af7a7a6ff95`, 6145 bytes).
- Prompt provenance: `NOT_VERIFIED`. The snapshot is the task text this lane received; there is no
  independent dispatch-time capture.
- Session reference status: `NOT_AVAILABLE`.

## Gate decisions

| gate | decision | basis |
|---|---|---|
| `RT-08` | writable, delivered | `RegionProjection` / `classify_region` / `global_stage` and `ProjectionStage` exist in `crates/memory-context/src/orthogonal/memory_projection.rs`; `ConversationTurn`, `UserMessage` and `AssistantMessage` exist in `crates/memory-domain/src/conversation/turn.rs`. |
| `RT-09` | blocked, no test written | `crates/memory-context/src/orthogonal/thinking_view.rs` has `ThinkingView`/`ThinkingWindow` but no read-back entry point; `ViewId`, `ViewRef`, `ViewLifecycle`, `ReferenceResolvable`, `BodyRecoverable`, `BodyAuthoritative` and `BodyForgotten` are absent from the crate. `RegionDigest` exists only in `agent-integration`, which is not a `memory-context` dependency. |
| `RT-10` | not written, already landed | `origin/main` at `7ad8baa137` contains `crates/memory-context/tests/rt_10_cache_policy_equivalence.rs` from #2551 with five passing cases, and its `registered_pending` row is already gone. |

## Overlap check

- `git fetch origin feat/rt-harness` fails: the remote ref `feat/rt-harness` does not exist.
- `git ls-tree -r --name-only origin/feat/rt-harness` therefore returns nothing.
- A later `origin/main` update carried `rt_10_cache_policy_equivalence.rs` (#2551); this work item
  dropped its own RT-10 draft instead of duplicating it.

## Reproduction of the missing RT-09 surface

```
git grep -n -E "ViewId|ViewRef|ViewLifecycle|BodyRecoverable|BodyAuthoritative|BodyForgotten|ReferenceResolvable|read_back|readback" -- crates/memory-context/src
# no matches
git grep -n "RegionDigest" -- crates/memory-context/src
# no matches; RegionDigest is defined in crates/agent-integration/src/lib.rs
```

## Verification

- `cargo test -p memory-context --test rt_08_history_ordering`: 6 passed; 0 failed.
- `cargo test -p memory-context`: all targets passed (139 unit tests plus every integration target,
  including the pre-existing RT-10 file with 5 passed).
- `cargo clippy -p memory-context --all-targets -- -D warnings`: exit 0.
- `cargo fmt --all -- --check`: exit 0.
- `python -X utf8 scripts/ci/check_rt_gates.py --run --report rt0810.json`: recorded run; the tree
  still exits non-zero because `RT-09`, `RT-11` and `RT-16` remain registered `PATH_MISSING` /
  `NOT_RUNNABLE` entries, exactly as on `origin/main`.

Exact-Head CI, independent review and Owner acceptance are not asserted by this file.
