# AID-2026-965 evidence

## Finding-by-finding disposition

Every finding is listed individually. `from` is the value the manifest declared before the correction;
`to` is the value the committed blob at `HEAD` measures. No finding is batched, and no `from` value is
cleared or fabricated: each `from` is read from the commit that introduced it.

Rows 1-7 (AID-2026-707 / AID-2026-822) were corrected upstream by `e6fa679b8e` (#2463); that
transition is recorded in the ledger by AID-2026-970 and is deliberately not duplicated here, because
two rows for one transition fail the checker as a duplicate ledger record. Rows 8-13 (AID-2026-406 /
AID-2026-950) are corrected by this change.

| # | aid | path | field | algorithm | from | to | introducing commit | reason |
|---|---|---|---|---|---|---|---|---|
| 1 | AID-2026-707 | `14-ai-development/work-items/AID-2026-707/prompt-v1.md` | `prompt.top_level.prompt_file` | sha256 | `fa5ac1fc9a259429a9c94bddf7f659cb21cbb1975ba691360284a5b7df8843a5` | `484e56c9ca7ce6d7b446475caa9aa3c8e2637859b7a450418eb04bb4820c4581` | `64331fca80` | #2386 repinned to the digest of the prompt revision `6a33dd26ae` wrote, which `73849eef16` (GAP-27) had already reverted; the pin no longer described any committed blob. |
| 2 | AID-2026-707 | `14-ai-development/work-items/AID-2026-707/prompt-v1.md` | `session_evidence[0].executed_prompt_snapshot_file` | sha256 | `fa5ac1fc9a259429a9c94bddf7f659cb21cbb1975ba691360284a5b7df8843a5` | `484e56c9ca7ce6d7b446475caa9aa3c8e2637859b7a450418eb04bb4820c4581` | `64331fca80` | Same superseded revision; the evidence entry must measure the same blob as the top-level declaration. |
| 3 | AID-2026-707 | `14-ai-development/work-items/AID-2026-707/prompt-v1.md` | `session_evidence[0].executed_prompt_snapshot_file` | bytes | `15586` | `14856` | `64331fca80` | Byte count of the same superseded revision; the committed blob is 14856 bytes. |
| 4 | AID-2026-822 | `14-ai-development/work-items/AID-2026-822/prompt-v1.md` | `prompt.top_level.prompt_file` | sha256 | `3cbbb630ace228808adead144a25a125feb96feda8b92ddce90598258053e747` | `e38abc9ecd1173abaee4dd4725a0aac938b90827ef04cfea1687d5b3bfa46cbb` | `64331fca80` | #2386 repinned to the digest of the prompt revision `c2b0031dd0` wrote, which `73849eef16` had already reverted. |
| 5 | AID-2026-822 | `14-ai-development/work-items/AID-2026-822/prompt-v1.md` | `prompt.top_level.prompt_file` | bytes | `3977` | `3982` | `64331fca80` | Byte count of the same superseded revision; the committed blob is 3982 bytes. |
| 6 | AID-2026-822 | `14-ai-development/work-items/AID-2026-822/prompt-v1.md` | `session_evidence[0].executed_prompt_snapshot_file` | sha256 | `3cbbb630ace228808adead144a25a125feb96feda8b92ddce90598258053e747` | `e38abc9ecd1173abaee4dd4725a0aac938b90827ef04cfea1687d5b3bfa46cbb` | `64331fca80` | Same superseded revision as row 4. |
| 7 | AID-2026-822 | `14-ai-development/work-items/AID-2026-822/prompt-v1.md` | `session_evidence[0].executed_prompt_snapshot_file` | bytes | `3977` | `3982` | `64331fca80` | Same superseded revision as row 5. |
| 8 | AID-2026-406 | `14-ai-development/work-items/AID-2026-406/prompt-v1.md` | `prompt.top_level.prompt_file` | sha256 | `e85ca02684714e2f43f42961ef66b3066a1cf6cbd7eade1d719f1af693304fc4` | `bd585a9383a68cf57b09e5e54e6b6c91decc4abf33cb8e8783a87bfb5600bb19` | `c7487d57ad` | #2388 backfilled the manifest from the claim record; the declared digest describes the original dispatched prompt, whose bytes are not in the repository. |
| 9 | AID-2026-406 | `14-ai-development/work-items/AID-2026-406/prompt-v1.md` | `session_evidence[0].executed_prompt_snapshot_file` | sha256 | `e85ca02684714e2f43f42961ef66b3066a1cf6cbd7eade1d719f1af693304fc4` | `bd585a9383a68cf57b09e5e54e6b6c91decc4abf33cb8e8783a87bfb5600bb19` | `c7487d57ad` | Same declaration as row 8. |
| 10 | AID-2026-406 | `14-ai-development/work-items/AID-2026-406/prompt-v1.md` | `session_evidence[0].executed_prompt_snapshot_file` | bytes | `3712` | `3447` | `c7487d57ad` | Byte count of the uncommitted original; the committed snapshot is 3447 bytes. |
| 11 | AID-2026-950 | `14-ai-development/work-items/AID-2026-950/prompt-v1.md` | `prompt.top_level.prompt_file` | sha256 | `9d73fd209199e38aca6c85a5c8f61750beedcd4b9a81c639889937a3e1717c85` | `af4f735b3869cca42558fe44d17ba8e536423cc45a732edc6b860c1d788a2aab` | `c7487d57ad` | Same backfill defect: the declared digest is the claim-record digest, not the committed blob. |
| 12 | AID-2026-950 | `14-ai-development/work-items/AID-2026-950/prompt-v1.md` | `session_evidence[0].executed_prompt_snapshot_file` | sha256 | `9d73fd209199e38aca6c85a5c8f61750beedcd4b9a81c639889937a3e1717c85` | `af4f735b3869cca42558fe44d17ba8e536423cc45a732edc6b860c1d788a2aab` | `c7487d57ad` | Same declaration as row 11. |
| 13 | AID-2026-950 | `14-ai-development/work-items/AID-2026-950/prompt-v1.md` | `session_evidence[0].executed_prompt_snapshot_file` | bytes | `2880` | `2615` | `c7487d57ad` | Byte count of the uncommitted original; the committed snapshot is 2615 bytes. |

## Why the prompt bodies were not rewritten to match the pins

For AID-2026-707 and AID-2026-822 the alternative correction would have restored the revised prompt
bytes so that the `fa5ac1fc` / `3cbbb630` digests became true again. That would reverse
`73849eef16` (GAP-27), whose decision is that a prompt snapshot is immutable evidence and that a
repaired front-matter revision is not the executed prompt. A pin is a claim about committed bytes;
when the claim is false, the claim is corrected, not the evidence.

For AID-2026-406 and AID-2026-950 the original bytes are not recoverable at all: `c7487d57ad`
reconstructed the manifests from claim records after the pull requests merged, and the prompt files
it added are not byte-identical to whatever was dispatched. There is no historical blob to restore,
so only the measurement can be honest.

## Why the ledger table rows were added after merge

The ledger's own rule is that a repin row may only be appended after the repin commit exists and its
full SHA is known, and the checker rejects a row whose `repin_commit` is not on the target branch
(`NON_ANCESTOR_REPIN`). #2581 was squash-merged, so the commit that carries the corrected pins did not
exist until the merge. The six AID-2026-406 / AID-2026-950 table rows therefore name
`e8f9f9a34cb2b9da5f571d0cc5019ea3a338bfa1`, the squash commit of #2581, which the checker resolves as
an ancestor of the target branch. The transition facts in
`scripts/ci/manifest-pin-ledger.md` are unchanged; only the table rows are appended. No existing
transition fact is edited, reordered or removed.

## Commands

```
python -X utf8 scripts/ci/check_manifest_blob_pins.py --commit HEAD --diff-base origin/main   # exit 0
python -X utf8 scripts/ci/check_repository_hygiene.py                                         # exit 0
python -X utf8 scripts/ci/test_check_manifest_blob_pins.py                                    # PASS
cargo fmt --all -- --check                                                                     # exit 0
```
