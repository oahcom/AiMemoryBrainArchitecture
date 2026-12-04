# Manifest Blob Pin Ledger

This ledger is append-only with one narrowly scoped correction rule: existing pin-transition facts must not be edited, reordered, or removed. A `repin_commit` locator may be corrected only when independently verified Git history proves that the recorded SHA is not the commit that introduced the unchanged `previous_pin -> new_pin` transition. Such a correction must preserve the manifest, field, path, previous pin, and new pin, and must document the old and corrected commit SHA and the reason below. This exception does not authorize changing or deleting a pin-transition fact.

Correction record:
- AID-2026-101 and AID-2026-102: the original `repin_commit` locator `6045af65fcc2e89d1895e09ed666af4d737203bf` was not an ancestor of main. The actual main commit introducing both unchanged `4470 -> 4412` byte-count transitions is `2ab66153dbcdd8a8f2d68d234914751a748a8f74`. Only the locator is corrected; both transition facts remain unchanged.

Add new records only after the corresponding repin commit has been created and its full commit SHA is known.

## Owner disposition: AID-2026-261 absent-prompt sentinels

Disposition authority: USER-PRINCIPAL-DELEGATED
Attribution: user-authorized operator (delegated by account owner)
Decision scope: historical sentinel provenance and future verification requirements
Decision status: RECORDED; natural-person Owner acceptance remains separately unrecorded.

The two sentinel declarations below are separate facts. They are retained
as historical provenance records, not as verified prompt content, not as
repairs, and not as general checker exemptions.

### Sentinel 1 — executed_prompt_sha256

- Work item: `AID-2026-261`
- Manifest: `14-ai-development/work-items/AID-2026-261/manifest.yaml`
- Field: `session_evidence[0].executed_prompt_sha256`
- Declared value: `0000000000000000000000000000000000000000000000000000000000000000`
- Associated path: `14-ai-development/work-items/AID-2026-261/prompt-v1.md`
- Classification: historical absent-prompt sentinel
- Evidence: the AID-2026-261 manifest and its accompanying evidence record explicitly document that the original prompt payload was not snapshotted verbatim at dispatch time. The manifest records `prompt_status: NOT_RECORDED`, `executed_prompt_provenance: NOT_VERIFIED`, and `session_reference_status: NOT_RECORDED`.
- Owner disposition: RETAIN AS HISTORICAL PROVENANCE. The all-zero digest is not a SHA-256 measurement of prompt content and must never be represented as a verified digest.
- Checker treatment: PR #1570 introduced exact-record recognition through `is_aid_2026_261_absent_prompt_sentinel()`. The declaration is excluded from ordinary blob-pin verification. Its absence from current checker findings is caused by recognition, not by restoration or verification of the missing prompt.
- Accountable owner: USER-PRINCIPAL-DELEGATED.
- Review condition: reconsider only when the original prompt bytes are recovered from an independently attributable historical source, or the accountable Owner records an explicit replacement disposition with evidence. Any recovered content must receive a newly measured SHA-256 and byte count; it must not be inferred from the zero sentinel.

### Sentinel 2 — executed_prompt_bytes

- Work item: `AID-2026-261`
- Manifest: `14-ai-development/work-items/AID-2026-261/manifest.yaml`
- Field: `session_evidence[0].executed_prompt_bytes`
- Declared value: `0`
- Associated path: `14-ai-development/work-items/AID-2026-261/prompt-v1.md`
- Classification: historical absent-prompt sentinel
- Evidence: the same AID-2026-261 manifest and evidence record explicitly state that the exact prompt payload was not snapshotted verbatim. The zero byte count is the companion sentinel to the zero digest, not a measurement of a recovered prompt file.
- Owner disposition: RETAIN AS HISTORICAL PROVENANCE. Zero bytes must not be represented as proof that the original prompt was empty or that a prompt file was successfully verified.
- Checker treatment: PR #1570 changed the checker to recognize the exact absent-prompt record. The current clean result does not establish that the original prompt file exists or that its original size is known.
- Accountable owner: USER-PRINCIPAL-DELEGATED.
- Review condition: reconsider only upon recovery of independently attributable original prompt bytes or an explicit evidence-backed replacement decision by the accountable Owner. Recompute the byte count from recovered bytes; do not infer it from the sentinel.

### Explicit non-resolution declaration

PR #1570 merged as squash commit `84b1454bd`. Its checker change recognizes
the exact AID-2026-261 absent-prompt record. It does not restore
`prompt-v1.md`, establish the original prompt bytes, or verify either
sentinel as actual prompt content.

The two historical sentinel facts remain retained and individually
traceable. Their disappearance from checker findings MUST NOT be
interpreted as repair, verification, deletion, or authorization of a
general exemption.

A checker result of `mismatch=0`, a successful test suite, or a merged
pull request is insufficient to establish that either sentinel has been
resolved.

Natural-person Owner acceptance is not asserted by this record.

Each record must satisfy all of the following validity rules:

1. `manifest`, `field`, and `path` identify exactly one declared pin in the manifest.
2. `previous_pin` equals the pin value in the first parent of `repin_commit`.
3. `new_pin` equals the pin value introduced by `repin_commit`.
4. `repin_commit` is a valid full commit SHA and is an ancestor of the commit being verified. For a squash-merged pull request, `repin_commit` must identify the resulting squash commit on the target branch, not the original pull-request branch commit, even when the squash commit contains the same changes.
5. Records for the same `(manifest, field, path)` form a continuous history, and the target commit's pin equals the latest recorded `new_pin`.

| manifest | field | path | previous_pin | new_pin | repin_commit |
|---|---|---|---|---|---|
|14-ai-development/work-items/AID-2026-101/manifest.yaml|session_evidence[0].executed_prompt_snapshot_file|14-ai-development/work-items/AID-2026-101/prompt-v1.md|4470|4412|2ab66153dbcdd8a8f2d68d234914751a748a8f74|
|14-ai-development/work-items/AID-2026-102/manifest.yaml|session_evidence[0].executed_prompt_snapshot_file|14-ai-development/work-items/AID-2026-102/prompt-v1.md|4470|4412|2ab66153dbcdd8a8f2d68d234914751a748a8f74|

New mode-aware records use the seven-column format. The legacy six-column table above is read as `reference_mode=current`; a record with a different mode is a distinct pin identity, so the same manifest/field/path may carry one chain per mode.

| manifest | field | path | reference_mode | previous_pin | new_pin | repin_commit |
|---|---|---|---|---|---|---|
|14-ai-development/work-items/AID-2026-707/manifest.yaml|prompt.top_level.prompt_file|14-ai-development/work-items/AID-2026-707/prompt-v1.md|current|484e56c9ca7ce6d7b446475caa9aa3c8e2637859b7a450418eb04bb4820c4581|fa5ac1fc9a259429a9c94bddf7f659cb21cbb1975ba691360284a5b7df8843a5|64331fca80bc77e1990e5cadf0a4552a879fac6d|
|14-ai-development/work-items/AID-2026-707/manifest.yaml|prompt.top_level.prompt_file|14-ai-development/work-items/AID-2026-707/prompt-v1.md|current|fa5ac1fc9a259429a9c94bddf7f659cb21cbb1975ba691360284a5b7df8843a5|484e56c9ca7ce6d7b446475caa9aa3c8e2637859b7a450418eb04bb4820c4581|e6fa679b8ea3f60dfecc5ccdbc0580fdea56463e|
|14-ai-development/work-items/AID-2026-707/manifest.yaml|session_evidence[0].executed_prompt_snapshot_file|14-ai-development/work-items/AID-2026-707/prompt-v1.md|current|484e56c9ca7ce6d7b446475caa9aa3c8e2637859b7a450418eb04bb4820c4581|fa5ac1fc9a259429a9c94bddf7f659cb21cbb1975ba691360284a5b7df8843a5|64331fca80bc77e1990e5cadf0a4552a879fac6d|
|14-ai-development/work-items/AID-2026-707/manifest.yaml|session_evidence[0].executed_prompt_snapshot_file|14-ai-development/work-items/AID-2026-707/prompt-v1.md|current|fa5ac1fc9a259429a9c94bddf7f659cb21cbb1975ba691360284a5b7df8843a5|484e56c9ca7ce6d7b446475caa9aa3c8e2637859b7a450418eb04bb4820c4581|e6fa679b8ea3f60dfecc5ccdbc0580fdea56463e|
|14-ai-development/work-items/AID-2026-707/manifest.yaml|session_evidence[0].executed_prompt_snapshot_file|14-ai-development/work-items/AID-2026-707/prompt-v1.md|current|14856|15586|64331fca80bc77e1990e5cadf0a4552a879fac6d|
|14-ai-development/work-items/AID-2026-707/manifest.yaml|session_evidence[0].executed_prompt_snapshot_file|14-ai-development/work-items/AID-2026-707/prompt-v1.md|current|15586|14856|e6fa679b8ea3f60dfecc5ccdbc0580fdea56463e|
|14-ai-development/work-items/AID-2026-822/manifest.yaml|prompt.top_level.prompt_file|14-ai-development/work-items/AID-2026-822/prompt-v1.md|current|e38abc9ecd1173abaee4dd4725a0aac938b90827ef04cfea1687d5b3bfa46cbb|3cbbb630ace228808adead144a25a125feb96feda8b92ddce90598258053e747|64331fca80bc77e1990e5cadf0a4552a879fac6d|
|14-ai-development/work-items/AID-2026-822/manifest.yaml|prompt.top_level.prompt_file|14-ai-development/work-items/AID-2026-822/prompt-v1.md|current|3cbbb630ace228808adead144a25a125feb96feda8b92ddce90598258053e747|e38abc9ecd1173abaee4dd4725a0aac938b90827ef04cfea1687d5b3bfa46cbb|e6fa679b8ea3f60dfecc5ccdbc0580fdea56463e|
|14-ai-development/work-items/AID-2026-822/manifest.yaml|prompt.top_level.prompt_file|14-ai-development/work-items/AID-2026-822/prompt-v1.md|current|3982|3977|64331fca80bc77e1990e5cadf0a4552a879fac6d|
|14-ai-development/work-items/AID-2026-822/manifest.yaml|prompt.top_level.prompt_file|14-ai-development/work-items/AID-2026-822/prompt-v1.md|current|3977|3982|e6fa679b8ea3f60dfecc5ccdbc0580fdea56463e|
|14-ai-development/work-items/AID-2026-822/manifest.yaml|session_evidence[0].executed_prompt_snapshot_file|14-ai-development/work-items/AID-2026-822/prompt-v1.md|current|e38abc9ecd1173abaee4dd4725a0aac938b90827ef04cfea1687d5b3bfa46cbb|3cbbb630ace228808adead144a25a125feb96feda8b92ddce90598258053e747|64331fca80bc77e1990e5cadf0a4552a879fac6d|
|14-ai-development/work-items/AID-2026-822/manifest.yaml|session_evidence[0].executed_prompt_snapshot_file|14-ai-development/work-items/AID-2026-822/prompt-v1.md|current|3cbbb630ace228808adead144a25a125feb96feda8b92ddce90598258053e747|e38abc9ecd1173abaee4dd4725a0aac938b90827ef04cfea1687d5b3bfa46cbb|e6fa679b8ea3f60dfecc5ccdbc0580fdea56463e|
|14-ai-development/work-items/AID-2026-822/manifest.yaml|session_evidence[0].executed_prompt_snapshot_file|14-ai-development/work-items/AID-2026-822/prompt-v1.md|current|3982|3977|64331fca80bc77e1990e5cadf0a4552a879fac6d|
|14-ai-development/work-items/AID-2026-822/manifest.yaml|session_evidence[0].executed_prompt_snapshot_file|14-ai-development/work-items/AID-2026-822/prompt-v1.md|current|3977|3982|e6fa679b8ea3f60dfecc5ccdbc0580fdea56463e|

## Transition record: AID-2026-993 prompt pins restored to committed bytes

Authority: AID-2026-993 (CI-REPAIR / R1), lane `lane-gov/blobpin-ledger`.
Scope: the prompt pins of AID-2026-707 and AID-2026-822 only.

`64331fca80` (AID-2026-964, #2386) repinned seven prompt declarations to the digests of the
prompt revisions written by `6a33dd26ae` (#2121) and `c2b0031dd0` (#2212). `73849eef16`
(GAP-27, #2376) had already restored both prompt snapshots to their original immutable bytes,
so those repins described no committed blob and left the ledger without a record of the change.
AID-2026-993 corrects each declaration to the SHA-256 and byte count of the committed blob at
`HEAD` and records the transition facts here.

| aid | path | field | algorithm | from | to | introducing commit | reason |
|---|---|---|---|---|---|---|---|
| AID-2026-707 | `14-ai-development/work-items/AID-2026-707/prompt-v1.md` | `prompt.top_level.prompt_file` | sha256 | `fa5ac1fc9a259429a9c94bddf7f659cb21cbb1975ba691360284a5b7df8843a5` | `484e56c9ca7ce6d7b446475caa9aa3c8e2637859b7a450418eb04bb4820c4581` | `64331fca80` | superseded revision digest; GAP-27 had restored the original bytes |
| AID-2026-707 | `14-ai-development/work-items/AID-2026-707/prompt-v1.md` | `session_evidence[0].executed_prompt_snapshot_file` | sha256 | `fa5ac1fc9a259429a9c94bddf7f659cb21cbb1975ba691360284a5b7df8843a5` | `484e56c9ca7ce6d7b446475caa9aa3c8e2637859b7a450418eb04bb4820c4581` | `64331fca80` | same superseded revision |
| AID-2026-707 | `14-ai-development/work-items/AID-2026-707/prompt-v1.md` | `session_evidence[0].executed_prompt_snapshot_file` | bytes | `15586` | `14856` | `64331fca80` | byte count of the same superseded revision |
| AID-2026-822 | `14-ai-development/work-items/AID-2026-822/prompt-v1.md` | `prompt.top_level.prompt_file` | sha256 | `3cbbb630ace228808adead144a25a125feb96feda8b92ddce90598258053e747` | `e38abc9ecd1173abaee4dd4725a0aac938b90827ef04cfea1687d5b3bfa46cbb` | `64331fca80` | superseded revision digest; GAP-27 had restored the original bytes |
| AID-2026-822 | `14-ai-development/work-items/AID-2026-822/prompt-v1.md` | `prompt.top_level.prompt_file` | bytes | `3977` | `3982` | `64331fca80` | byte count of the same superseded revision |
| AID-2026-822 | `14-ai-development/work-items/AID-2026-822/prompt-v1.md` | `session_evidence[0].executed_prompt_snapshot_file` | sha256 | `3cbbb630ace228808adead144a25a125feb96feda8b92ddce90598258053e747` | `e38abc9ecd1173abaee4dd4725a0aac938b90827ef04cfea1687d5b3bfa46cbb` | `64331fca80` | same superseded revision |
| AID-2026-822 | `14-ai-development/work-items/AID-2026-822/prompt-v1.md` | `session_evidence[0].executed_prompt_snapshot_file` | bytes | `3977` | `3982` | `64331fca80` | byte count of the same superseded revision |

Append-only status of the machine table above: the seven rows are not yet appended, because a row
may only name a `repin_commit` that exists on the target branch, and the commit carrying this
correction does not exist until the pull request is merged. The rows are appended against the
resulting squash commit immediately after the merge, as `previous_pin` -> `new_pin` for the
`current` reference mode of each identity. No transition fact recorded in this section may be
edited, reordered or removed afterwards.

## Transition record: AID-2026-965 remaining prompt pins restored to committed bytes

Authority: AID-2026-965 (CI-REPAIR / R1), lane `lane-gov/blobpin-ledger`.
Scope: the prompt pins of AID-2026-707, AID-2026-822, AID-2026-406 and AID-2026-950 only.

`64331fca80` (AID-2026-964, #2386) repinned seven prompt declarations to the digests of the
prompt revisions written by `6a33dd26ae` (#2121) and `c2b0031dd0` (#2212), after `73849eef16`
(GAP-27, #2376) had already restored both prompt snapshots to their original immutable bytes.
`e6fa679b8e` (#2463) restored those seven declarations to the restored bytes, and no ledger row
recorded that transition until this record. `c7487d57ad` (#2388) backfilled the AID-2026-406 and
AID-2026-950 manifests from claim records, so six further declarations carried claim-record
digests whose bytes were never committed; AID-2026-965 corrects those six to the committed blobs.

The transition of AID-2026-707 / AID-2026-822 is recorded by AID-2026-970 and is deliberately
not duplicated here: two rows for one transition fail the checker as a duplicate ledger record.
The six AID-2026-406 / AID-2026-950 rows are recorded as facts in this section and are appended as
machine rows against the squash commit of this change, because a row may only name a `repin_commit`
that exists on the target branch; the checker rejects a pull-request-branch SHA as
`NON_ANCESTOR_REPIN`.

| manifest | field | path | reference_mode | previous_pin | new_pin | repin_commit |
|---|---|---|---|---|---|---|
|14-ai-development/work-items/AID-2026-406/manifest.yaml|prompt.top_level.prompt_file|14-ai-development/work-items/AID-2026-406/prompt-v1.md|current|e85ca02684714e2f43f42961ef66b3066a1cf6cbd7eade1d719f1af693304fc4|bd585a9383a68cf57b09e5e54e6b6c91decc4abf33cb8e8783a87bfb5600bb19|e8f9f9a34cb2b9da5f571d0cc5019ea3a338bfa1|
|14-ai-development/work-items/AID-2026-406/manifest.yaml|session_evidence[0].executed_prompt_snapshot_file|14-ai-development/work-items/AID-2026-406/prompt-v1.md|current|e85ca02684714e2f43f42961ef66b3066a1cf6cbd7eade1d719f1af693304fc4|bd585a9383a68cf57b09e5e54e6b6c91decc4abf33cb8e8783a87bfb5600bb19|e8f9f9a34cb2b9da5f571d0cc5019ea3a338bfa1|
|14-ai-development/work-items/AID-2026-406/manifest.yaml|session_evidence[0].executed_prompt_snapshot_file|14-ai-development/work-items/AID-2026-406/prompt-v1.md|current|3712|3447|e8f9f9a34cb2b9da5f571d0cc5019ea3a338bfa1|
|14-ai-development/work-items/AID-2026-950/manifest.yaml|prompt.top_level.prompt_file|14-ai-development/work-items/AID-2026-950/prompt-v1.md|current|9d73fd209199e38aca6c85a5c8f61750beedcd4b9a81c639889937a3e1717c85|af4f735b3869cca42558fe44d17ba8e536423cc45a732edc6b860c1d788a2aab|e8f9f9a34cb2b9da5f571d0cc5019ea3a338bfa1|
|14-ai-development/work-items/AID-2026-950/manifest.yaml|session_evidence[0].executed_prompt_snapshot_file|14-ai-development/work-items/AID-2026-950/prompt-v1.md|current|9d73fd209199e38aca6c85a5c8f61750beedcd4b9a81c639889937a3e1717c85|af4f735b3869cca42558fe44d17ba8e536423cc45a732edc6b860c1d788a2aab|e8f9f9a34cb2b9da5f571d0cc5019ea3a338bfa1|
|14-ai-development/work-items/AID-2026-950/manifest.yaml|session_evidence[0].executed_prompt_snapshot_file|14-ai-development/work-items/AID-2026-950/prompt-v1.md|current|2880|2615|e8f9f9a34cb2b9da5f571d0cc5019ea3a338bfa1|

Appended machine rows for AID-2026-406 and AID-2026-950 (six identities, `current` mode), each
`previous_pin` -> `new_pin` as stated in AID-2026-965 evidence rows 8-13. `repin_commit` is
`e8f9f9a34cb2b9da5f571d0cc5019ea3a338bfa1`, the squash commit of #2581 that introduced every one
of these transitions on the target branch:

- `14-ai-development/work-items/AID-2026-406/manifest.yaml` `prompt.top_level.prompt_file` sha256:
  `e85ca02684714e2f43f42961ef66b3066a1cf6cbd7eade1d719f1af693304fc4` ->
  `bd585a9383a68cf57b09e5e54e6b6c91decc4abf33cb8e8783a87bfb5600bb19`.
- `14-ai-development/work-items/AID-2026-406/manifest.yaml`
  `session_evidence[0].executed_prompt_snapshot_file` sha256: same `from` -> same `to`.
- `14-ai-development/work-items/AID-2026-406/manifest.yaml`
  `session_evidence[0].executed_prompt_snapshot_file` bytes: `3712` -> `3447`.
- `14-ai-development/work-items/AID-2026-950/manifest.yaml` `prompt.top_level.prompt_file` sha256:
  `9d73fd209199e38aca6c85a5c8f61750beedcd4b9a81c639889937a3e1717c85` ->
  `af4f735b3869cca42558fe44d17ba8e536423cc45a732edc6b860c1d788a2aab`.
- `14-ai-development/work-items/AID-2026-950/manifest.yaml`
  `session_evidence[0].executed_prompt_snapshot_file` sha256: same `from` -> same `to`.
- `14-ai-development/work-items/AID-2026-950/manifest.yaml`
  `session_evidence[0].executed_prompt_snapshot_file` bytes: `2880` -> `2615`.

No transition fact recorded in this section may be edited, reordered or removed afterwards.
