# AID-2026-993 session evidence

## Session identity

- Role: repair authoring and local verification for the `lane-gov/blobpin-ledger` lane.
- Implementing AI session: `NOT_RECORDED`.
- Prompt snapshot: `14-ai-development/work-items/AID-2026-993/prompt-v1.md`
  (SHA-256 `684a6ae57b24da1d483851171d4c71b545bef39e1680dbe089607b91792fe072`, 2614 bytes).
- Prompt provenance: `NOT_VERIFIED`. The snapshot is the task text this session received; no
  independent dispatch-time capture exists.
- Session reference status: `NOT_RECORDED` (no parseable session identifier is available).

## Reproduction

Command:

```
python -X utf8 scripts/ci/check_manifest_blob_pins.py --commit HEAD --diff-base origin/main
```

Result before the change: non-zero, with findings on the prompt pins of `AID-2026-707` and
`AID-2026-822`. The declared digests are the revised prompt digests, not the digests of the
committed blobs at `HEAD`.

## Established history

| work item | prompt blob digest at HEAD | declared digest before the change |
|---|---|---|
| AID-2026-707 | `484e56c9ca7ce6d7b446475caa9aa3c8e2637859b7a450418eb04bb4820c4581` (14856 bytes) | `fa5ac1fc9a259429a9c94bddf7f659cb21cbb1975ba691360284a5b7df8843a5` (15586 bytes) |
| AID-2026-822 | `e38abc9ecd1173abaee4dd4725a0aac938b90827ef04cfea1687d5b3bfa46cbb` (3982 bytes) | `3cbbb630ace228808adead144a25a125feb96feda8b92ddce90598258053e747` (3977 bytes) |

- `6a33dd26ae` (#2121) rewrote the AID-2026-707 prompt body and its pins to the revised digest.
- `c2b0031dd0` (#2212) did the same for AID-2026-822.
- `73849eef16` (#2376, GAP-27) restored both prompt snapshots to their original immutable bytes
  while leaving the manifests untouched.
- `64331fca80` (#2386, AID-2026-964) repinned the manifests to the superseded revised digests.

## Verification

- `check_manifest_blob_pins.py --commit HEAD --diff-base origin/main`: exit 0.
- `check_repository_hygiene.py`: exit 0.
- `scripts/ci/test_check_manifest_blob_pins.py`: PASS.
- `cargo fmt --all -- --check`: exit 0.

Exact-Head CI, independent review and Owner acceptance are not asserted by this file.
