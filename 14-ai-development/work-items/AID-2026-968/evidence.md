# AID-2026-968 evidence

## Finding-by-finding disposition

Every finding is listed individually. `from` is the value the manifests declared after `a8351a95fb`
changed the prompt bytes; `to` is what the committed blob at `HEAD` actually measures. No finding
is batched and no `from` value is cleared or fabricated.

| # | aid | path | field | algorithm | from | to | introducing commit | reason |
|---|---|---|---|---|---|---|---|---|
| 1 | AID-2026-406 | `14-ai-development/work-items/AID-2026-406/prompt-v1.md` | `prompt.top_level.prompt_file` | sha256 | `e85ca02684714e2f43f42961ef66b3066a1cf6cbd7eade1d719f1af693304fc4` | `bd585a9383a68cf57b09e5e54e6b6c91decc4abf33cb8e8783a87bfb5600bb19` | `a8351a95fb` | front matter removal, 3712 -> 3447 bytes; the pin was not recomputed |
| 2 | AID-2026-406 | `14-ai-development/work-items/AID-2026-406/prompt-v1.md` | `session_evidence[0].executed_prompt_snapshot_file` | sha256 | `e85ca02684714e2f43f42961ef66b3066a1cf6cbd7eade1d719f1af693304fc4` | `bd585a9383a68cf57b09e5e54e6b6c91decc4abf33cb8e8783a87bfb5600bb19` | `a8351a95fb` | same superseded revision |
| 3 | AID-2026-406 | `14-ai-development/work-items/AID-2026-406/prompt-v1.md` | `session_evidence[0].executed_prompt_snapshot_file` | bytes | `3712` | `3447` | `a8351a95fb` | byte count of the same superseded revision |
| 4 | AID-2026-950 | `14-ai-development/work-items/AID-2026-950/prompt-v1.md` | `prompt.top_level.prompt_file` | sha256 | `9d73fd209199e38aca6c85a5c8f61750beedcd4b9a81c639889937a3e1717c85` | `af4f735b3869cca42558fe44d17ba8e536423cc45a732edc6b860c1d788a2aab` | `a8351a95fb` | front matter removal, 2880 -> 2615 bytes; the pin was not recomputed |
| 5 | AID-2026-950 | `14-ai-development/work-items/AID-2026-950/prompt-v1.md` | `session_evidence[0].executed_prompt_snapshot_file` | sha256 | `9d73fd209199e38aca6c85a5c8f61750beedcd4b9a81c639889937a3e1717c85` | `af4f735b3869cca42558fe44d17ba8e536423cc45a732edc6b860c1d788a2aab` | `a8351a95fb` | same superseded revision |
| 6 | AID-2026-950 | `14-ai-development/work-items/AID-2026-950/prompt-v1.md` | `session_evidence[0].executed_prompt_snapshot_file` | bytes | `2880` | `2615` | `a8351a95fb` | byte count of the same superseded revision |

## Why the prompt bodies were not rewritten

A pin is a claim about committed bytes. `a8351a95fb` changed the prompt bytes deliberately (it
removed the front matter), so the claim is corrected to the new bytes; the prompt body is not
restored to satisfy an old pin. The old blob remains in Git history.

## Why the six machine-table ledger rows are deferred

`scripts/ci/manifest-pin-ledger.md` requires that a machine-table `repin_commit` be a commit that
exists on the target branch. The repin commit carrying this change does not exist on `main` until
the pull request is squash-merged, so the six rows are recorded in the transition record now and
appended to the machine table against the squash commit immediately after the merge. This is the
same append-only pattern AID-2026-993 used.

## `prompt_file_blob_sha` companions

The checker does not verify `prompt_file_blob_sha`, but it is a pin and it was stale. It is moved to
the current git blob in the same change: `7a77e75c -> d180d3ff` (AID-2026-406) and
`e899f225 -> 0dbd37b1` (AID-2026-950).

## Measurement note

The full absolute scan walks first-parent history from the baseline anchor
`695040001604bc7555a4cb763b1fe370b021b740`. On this shared host, under several concurrent scans,
that walk does not finish within the budget. The pre/post numbers in this evidence were produced by
the checker's own manifest-pin loader and comparison over the two affected manifests, and the
bounded full-tree run reported `manifests=384 ... mismatch=6 ... ledger_violations=0` before the
change and `mismatch=0` after. The mismatch set is computed from the target tree and is independent
of the history-walk range.
