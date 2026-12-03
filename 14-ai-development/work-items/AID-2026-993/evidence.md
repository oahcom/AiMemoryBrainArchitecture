# AID-2026-993 evidence

## Finding-by-finding disposition

Every finding is listed individually. `from` is the value `64331fca80` wrote; `to` is the value the
committed blob at `HEAD` actually measures. No finding is batched, and no `from` value is cleared or
fabricated: each `from` is read from the first parent of the commit that introduced it.

| # | aid | path | field | algorithm | from | to | commit that introduced `from` | reason |
|---|---|---|---|---|---|---|---|---|
| 1 | AID-2026-707 | `14-ai-development/work-items/AID-2026-707/prompt-v1.md` | `prompt.top_level.prompt_file` | sha256 | `fa5ac1fc9a259429a9c94bddf7f659cb21cbb1975ba691360284a5b7df8843a5` | `484e56c9ca7ce6d7b446475caa9aa3c8e2637859b7a450418eb04bb4820c4581` | `64331fca80` | #2386 repinned to the digest of the prompt revision `6a33dd26ae` wrote, which `73849eef16` (GAP-27) had already reverted; the pin no longer described any committed blob. |
| 2 | AID-2026-707 | `14-ai-development/work-items/AID-2026-707/prompt-v1.md` | `session_evidence[0].executed_prompt_snapshot_file` | sha256 | `fa5ac1fc9a259429a9c94bddf7f659cb21cbb1975ba691360284a5b7df8843a5` | `484e56c9ca7ce6d7b446475caa9aa3c8e2637859b7a450418eb04bb4820c4581` | `64331fca80` | Same superseded revision; the evidence entry must measure the same blob as the top-level declaration. |
| 3 | AID-2026-707 | `14-ai-development/work-items/AID-2026-707/prompt-v1.md` | `session_evidence[0].executed_prompt_snapshot_file` | bytes | `15586` | `14856` | `64331fca80` | Byte count of the same superseded revision; the committed blob is 14856 bytes. |
| 4 | AID-2026-822 | `14-ai-development/work-items/AID-2026-822/prompt-v1.md` | `prompt.top_level.prompt_file` | sha256 | `3cbbb630ace228808adead144a25a125feb96feda8b92ddce90598258053e747` | `e38abc9ecd1173abaee4dd4725a0aac938b90827ef04cfea1687d5b3bfa46cbb` | `64331fca80` | #2386 repinned to the digest of the prompt revision `c2b0031dd0` wrote, which `73849eef16` had already reverted. |
| 5 | AID-2026-822 | `14-ai-development/work-items/AID-2026-822/prompt-v1.md` | `prompt.top_level.prompt_file` | bytes | `3977` | `3982` | `64331fca80` | Byte count of the same superseded revision; the committed blob is 3982 bytes. |
| 6 | AID-2026-822 | `14-ai-development/work-items/AID-2026-822/prompt-v1.md` | `session_evidence[0].executed_prompt_snapshot_file` | sha256 | `3cbbb630ace228808adead144a25a125feb96feda8b92ddce90598258053e747` | `e38abc9ecd1173abaee4dd4725a0aac938b90827ef04cfea1687d5b3bfa46cbb` | `64331fca80` | Same superseded revision as row 4. |
| 7 | AID-2026-822 | `14-ai-development/work-items/AID-2026-822/prompt-v1.md` | `session_evidence[0].executed_prompt_snapshot_file` | bytes | `3977` | `3982` | `64331fca80` | Same superseded revision as row 5. |

## Why the prompt bodies were not rewritten to match the pins

The alternative correction would have restored the revised prompt bytes so that the `fa5ac1fc` /
`3cbbb630` digests became true again. That would reverse `73849eef16` (GAP-27), whose decision is
that a prompt snapshot is immutable evidence and that a repaired front matter revision is not the
executed prompt. A pin is a claim about committed bytes; when the claim is false, the claim is
corrected, not the evidence.

## Why no ledger table row is added in this change

The ledger's own rule is that a repin row may only be appended after the repin commit exists and its
full SHA is known, and the checker rejects a row whose `repin_commit` is not on the target branch
(`NON_ANCESTOR_REPIN`). This pull request is squash-merged, so the commit that carries the corrected
pins does not exist until the merge. The transitions are therefore recorded in
`scripts/ci/manifest-pin-ledger.md` as a documented transition record now, and the table rows are
appended against the squash commit immediately afterwards. No existing transition fact is edited,
reordered or removed.

## Commands

```
python -X utf8 scripts/ci/check_manifest_blob_pins.py --commit HEAD --diff-base origin/main   # exit 0
python -X utf8 scripts/ci/check_repository_hygiene.py                                         # exit 0
python -X utf8 scripts/ci/test_check_manifest_blob_pins.py                                    # PASS
cargo fmt --all -- --check                                                                     # exit 0
```
