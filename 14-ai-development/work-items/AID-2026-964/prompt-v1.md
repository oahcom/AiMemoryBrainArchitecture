# AID-2026-964 — Work item prompt snapshot

Role: coordination-assigned repair lane `lane-gov/manifests` (subagent session).

## Assignment

Repair, on a single branch named `lane-gov/manifests`, the two repository gates that were
failing on `main`, without touching `crates/**` and without modifying any other lane's files.

### Gate 1 — Work Item manifest schema (read-only baseline)

`python -X utf8 scripts/ci/check_work_item_manifest_schema.py` reported AC4 violations whose
`documentation[*].path` pointed at files that commit `30b1ef5fbf` (#2274) and commit
`c43013cf76` (#2326) had already deleted from the tree:

- `AID-2026-044` → `crates/bmcp-server/tests/protocol_parity.rs`
- `AID-2026-388` → `crates/memory-context/tests/e2e_negative_paths.rs`
- `AID-2026-802` → `crates/memory-context/tests/authoritative_fence_context_suppression.rs`

Hard requirement: repoint each declaration at a path that still exists in the committed tree and
is semantically the same artefact. Emptying the array, writing `TBD`, or pointing at a path that
does not exist is not acceptable.

### Gate 2 — Manifest blob pins

`python -X utf8 scripts/ci/check_manifest_blob_pins.py --commit HEAD` reported
`mismatch=11 incomplete=4`. Four manifests declared prompt digests that no longer matched the
committed prompt bytes, and `AID-2026-828` declared `NOT_AVAILABLE` in four pin fields, which the
checker rejects as an invalid declaration.

Hard requirement: recompute every reported pin from the committed bytes (`git show <commit>:<path>`),
not from the working tree; where the prompt bytes were genuinely revised, record the revising
commit as `prompt_revised_by` instead of silently moving the pin. `NOT_AVAILABLE` must be replaced
by a declaration the checker accepts.

### Also in scope

- Restore the nested `evidence` entries in `AID-2026-823` and `AID-2026-946` that commit
  `f9daafeb8b` (#2306) had dropped, keeping every restored path verified against the committed tree.

### Out of scope

- `crates/**`.
- `scripts/ci/baselines/claim-authority-drift.txt` and the `lane-gov/claims` lane.
- `scripts/ci/crate_layers.json`.
- Any second pull request.

### Verification criteria

- `check_repository_hygiene.py` exit 0 with `review_contract_violation_count=0`.
- `check_work_item_manifest_schema.py` exit 0 with `AC4 violations: 0` and `regressions: 0`.
- `check_manifest_blob_pins.py --commit HEAD` with `mismatch=0 invalid=0`.
- The three self-tests for the two gates exit 0.
