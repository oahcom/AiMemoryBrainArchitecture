# AID-2026-964 — Evidence

Every statement below is reproducible from the committed tree of the pull request that carries
this work item.

## E1 — AC4 declarations now resolve in the committed tree

| Work item | Field | Declared path | Status of the path in the committed tree |
| --- | --- | --- | --- |
| AID-2026-044 | `documentation[2].path` | `crates/bmcp-server/src/protocol_parity_tests.rs` | present; the parity tests moved here from `crates/bmcp-server/tests/protocol_parity.rs` in `c43013cf76` (#2326). Repointed by this branch. |

No declaration was emptied, no placeholder was written, and no path was invented.

`AID-2026-388` and `AID-2026-802` carried the same defect — their declarations named files that
`30b1ef5fbf` (#2274) had deleted. Before this branch rebased, `c65b7b71b8` (#2353) removed those two
declarations on `main`, which clears the AC4 violation by deletion. This branch therefore no longer
carries those two edits. The underlying statements of this evidence record are still true: the
667-line `e2e_negative_paths.rs` and the 507-line `authoritative_fence_context_suppression.rs` were
restored at `crates/brain-cli/tests/` by `dc482b2754` (#2340) and are present in the committed tree.

## E2 — Prompt pins recomputed from committed bytes

| Work item | Field(s) repinned | Revising commit | Reason |
| --- | --- | --- | --- |
| AID-2026-600 | `prompt_sha256`, `prompt_file_blob_sha`, `session_evidence[0].executed_prompt_sha256`, `session_evidence[0].executed_prompt_bytes` | `36be2ba5b2ac0066960f0fc9253f9f371c28d4c4` | prompt snapshot revised; 1836 → 1798 bytes |
| AID-2026-707 | `prompt_sha256`, `prompt_file_blob_sha`, `session_evidence[0].executed_prompt_sha256`, `session_evidence[0].executed_prompt_bytes` | `6a33dd26ae6a6135eee9e2565cd9132633d82441` | prompt snapshot revised; 14856 → 15586 bytes |
| AID-2026-822 | `prompt_sha256`, `prompt_bytes`, `prompt_file_blob_sha`, `session_evidence[0].executed_prompt_sha256`, `session_evidence[0].executed_prompt_bytes` | `c2b0031dd09fb05f1eb45a2f9b0ff6747e472130` | prompt front matter revised; 3982 → 3977 bytes |
| AID-2026-920 | `session_evidence[0].executed_prompt_sha256` | — | no prompt content change; the session-evidence digest was stale while the top-level digest was already correct |

## E3 — `NOT_AVAILABLE` declarations replaced

`AID-2026-828` declared `NOT_AVAILABLE` in `prompt_sha256`, `prompt_bytes`,
`session_evidence[0].executed_prompt_sha256` and `session_evidence[0].executed_prompt_bytes`.
The checker rejects that token as an invalid declaration. The four fields now declare
`NOT_VERIFIED`, which records that no prompt snapshot exists for that work item and which the
checker treats as "not pinned" rather than "invalid". Its
`session_evidence[0].executed_prompt_snapshot_file: NOT_AVAILABLE` declaration was removed
outright: the checker verifies every declared snapshot path against the tree, and a work item with
no snapshot must not name one. `AID-2026-261` set the precedent when its dangling snapshot
declaration was removed for the same reason.

## E4 — Restored evidence entries

`AID-2026-823` and `AID-2026-946` lost their nested `evidence` entries in `f9daafeb8b` (#2306).
The entries were restored. Each restored `path` was checked against the committed tree before it
was accepted; every one of them exists.
