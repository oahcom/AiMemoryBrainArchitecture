# AID-2026-970 — Evidence

## 1. The debt, as measured

`check_manifest_blob_pins.py` reports `UNLEDGERED_TRANSITION` when a declared pin changed at a
commit and no ledger row claims that transition. The two prompt files below currently match
their declared pins, so the checker's transition loop treats the identities as clean unless a
row exists. Walking the first-parent history of the two manifests since the ledger baseline
`695040001604bc7555a4cb763b1fe370b021b740` shows two pin-changing commits, `64331fca80`
(#2386) and `e6fa679b8e` (#2463), and no others.

## 2. The rows, replayed against git

Every appended row was replayed with the checker's own `pin_value_at()`: the value in the
repin commit's first parent, the value in the repin commit, the chain continuity and the target
declaration were all compared.

```
records 16
ok AID-2026-101 ... 2ab66153db
ok AID-2026-102 ... 2ab66153db
ok AID-2026-707 prompt.top_level.prompt_file sha256 484e56c9 -> fa5ac1fc 64331fca80
ok AID-2026-707 prompt.top_level.prompt_file sha256 fa5ac1fc -> 484e56c9 e6fa679b8e
ok AID-2026-707 session_evidence[0].executed_prompt_snapshot_file sha256 484e56c9 -> fa5ac1fc 64331fca80
ok AID-2026-707 session_evidence[0].executed_prompt_snapshot_file sha256 fa5ac1fc -> 484e56c9 e6fa679b8e
ok AID-2026-707 session_evidence[0].executed_prompt_snapshot_file bytes 14856 -> 15586 64331fca80
ok AID-2026-707 session_evidence[0].executed_prompt_snapshot_file bytes 15586 -> 14856 e6fa679b8e
ok AID-2026-822 prompt.top_level.prompt_file sha256 e38abc9e -> 3cbbb630 64331fca80
ok AID-2026-822 prompt.top_level.prompt_file sha256 3cbbb630 -> e38abc9e e6fa679b8e
ok AID-2026-822 prompt.top_level.prompt_file bytes 3982 -> 3977 64331fca80
ok AID-2026-822 prompt.top_level.prompt_file bytes 3977 -> 3982 e6fa679b8e
ok AID-2026-822 session_evidence[0].executed_prompt_snapshot_file sha256 e38abc9e -> 3cbbb630 64331fca80
ok AID-2026-822 session_evidence[0].executed_prompt_snapshot_file sha256 3cbbb630 -> e38abc9e e6fa679b8e
ok AID-2026-822 session_evidence[0].executed_prompt_snapshot_file bytes 3982 -> 3977 64331fca80
ok AID-2026-822 session_evidence[0].executed_prompt_snapshot_file bytes 3977 -> 3982 e6fa679b8e
ALL-OK
```

## 3. Why no pin was touched

`AID-2026-707/prompt-v1.md` is 14856 bytes with SHA-256 `484e56c9…4581`; `AID-2026-822/prompt-v1.md`
is 3982 bytes with SHA-256 `e38abc9e…6cbb`. Both equal the pins declared in the target tree, so
the debt is a missing record, not a wrong pin. Changing a pin here would move a correct
declaration away from the committed bytes.

## 4. What this record does not claim

Exact-Head CI, independent review and Owner acceptance are not asserted. The evidence above was
measured in this session against the local clone at `9b97a0a77c`.
