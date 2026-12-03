# AID-2026-970 — Work item prompt snapshot

Role: coordination-assigned repair lane `lane-gov/blobpin2` (subagent session).

## Assignment

Close the manifest blob-pin ledger debt for the two work items whose prompt pins were
repinned twice on `main`, on a single branch named `lane-gov/blobpin2`, without touching
`crates/**` and without modifying any other lane's files.

### Reproduction

`python -X utf8 scripts/ci/check_manifest_blob_pins.py --commit HEAD --diff-base origin/main`
reported `UNLEDGERED_TRANSITION` findings for `AID-2026-707` and `AID-2026-822`, with the
evidence pointing at commit `64331fca80`.

### Ruling

`UNLEDGERED_TRANSITION` means the declared pin changed but no ledger row records the
transition. The accepted repair is to record the transition, never to move the pin back so
the checker stops reporting, and never to add an allowlist or baseline entry.

### Required history

Every declared transition since the ledger baseline `695040001604bc7555a4cb763b1fe370b021b740`
must be recorded with its real `previous_pin`, `new_pin` and `repin_commit`:

- `64331fca80` repinned the prompt digests to the bytes that briefly carried document front
  matter (`AID-2026-707` prompt 14856 -> 15586 bytes, `AID-2026-822` prompt 3982 -> 3977 bytes).
- `e6fa679b8e` restored the original prompt bytes and repinned each digest back, so each
  identity has a two-step chain that ends at the value the target tree declares.

### Prohibitions

- No pin may be changed to make the checker quiet; the pins already equal the committed bytes.
- No allowlist, baseline entry or `from_sha256` placeholder may be introduced.
- No `LEGACY_REMOVED` row: both prompt files still exist and both byte strings are reachable.

### Verification

- `check_manifest_blob_pins.py --commit HEAD --diff-base origin/main` exits 0.
- `check_repository_hygiene.py` reports no blob-pin finding.
- The checker and hygiene self-tests pass.
- `cargo fmt --all -- --check` exits 0.
