# Session Evidence: AID-2026-836

## Session role / use case

This session was a local operator session: it took the eight width fixes from the abandoned
PR #2682, re-applied them on a clean branch cut from `main`, allocated the free three-digit
work item `AID-2026-836`, wrote the manifest, the executed-prompt snapshot and this evidence
file, and opened PR #2721. It did not claim review, acceptance, merge or Issue closure.

The session transcript was not captured. `implementing_ai_session: NOT_RECORDED` and
`session_reference_status: NOT_RECORDED` are recorded as "content was obtainable but was not
recorded at the time", not as "not available": the interface existed, no log was kept.

## Actual AI input

- The task book executed for this work item, committed verbatim as
  `14-ai-development/work-items/AID-2026-836/prompt-v1.md`
  (SHA-256 `0dfc5e2958f688904e970f192aa84b7ac5d6e16da91a701e6def5cd374bf59b8`, 3069 bytes,
  blob `73eeea3060ccd7530dc9445cf8a5717357500ea6`).
- The repository contracts read while doing the work: the session-evidence validator and its
  tests, the traceability checker, repository hygiene, the work-item uniqueness gate, the
  claim writer and probe, the AID claim schema, and the document-management gate.
- The owner ruling of 2026-12-04 (Q1=A / Q2=A1 / Q4=C): keep the code work moving, open the
  PR for evidence, do not skip the INDEX row, do not ask for a merge, record a DM-14 clash
  honestly as `BLOCKED_ON_DM14`.

## AI-visible output

- Widened eight live parsers from exactly three suffix digits to `{3,4}`:
  `scripts/check_traceability.py` (`AID_LINK_RE`, T-03), `scripts/ci/aid-claims/schema.yaml`,
  `scripts/ci/check_repository_hygiene.py` (D19, D20),
  `scripts/ci/check_work_item_uniqueness.py` (event scoping),
  `scripts/measure_attention_context_cost.py`, and
  `00-governance/registry-adjudications/schema.json`.
- Added width regression coverage in `scripts/ci/test_work_item_id_width.py`: the traceability
  id/link regexes, D19/D20 path rules, `999 < 1000 < 1001` numeric ordering, and rejection of
  `AID-2026-10` and `AID-2026-10000x`.
- Wrote this work item: `manifest.yaml`, `prompt-v1.md`, `session-evidence.md`, and the
  `INDEX.md` row.
- Gate results are recorded in the manifest `implementation.tests` block and in the PR body.

## Work Item

- Work item: `AID-2026-836`
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `main`
- Base commit: `e71f89de11239c79d0e002896a125bc581fbad48`
- Claim reference: `refs/heads/aid-claims/AID-2026-836`
- Supersedes: PR #2682 (`AID-2026-1010`)

## Provenance

`9fa35e08f1` is a merge commit whose first parent is `cceffe0a48`.
`git merge-base --is-ancestor cceffe0a48 9fa35e08f1` returned 0, so the
`cceffe0a48` commits are ancestors of the external head, not overwritten.
`git diff cceffe0a48 9fa35e08f1 -- <the changed parser files>` produced no
output; the external commit merged `main` (`a325731f1e`) and added only
unrelated files. The old PR was abandoned because the branch went
`CONFLICTING`/`DIRTY` against later `main`, not because the fixes were lost.

## Identifier Choice

The four-digit work item `AID-2026-1010` could not pass the Session Evidence
gate: the gate runs its validator from the trusted base, which still rejected
four-digit `Work Item ID` declarations. Per the task's degradation rule this
work item uses the free three-digit id `AID-2026-836`.

Selection evidence: full `git ls-remote origin "refs/heads/aid-claims/*"`
extracted 323 claimed AIDs; `git grep -h -o "AID-2026-[0-9]\{3\}" origin/main --
14-ai-development/work-items/INDEX.md` extracted 406 rendered ids. The
candidates in `836-839, 900-989` absent from both sets were
`AID-2026-836`, `AID-2026-925`, `AID-2026-929`; the smallest was chosen.
`AID-2026-909` was already claimed, so it was not reused.

Admission self-check: a temporary commit created `AID-2026-836` with a minimal
manifest and ran
`check_repository_hygiene.py --base 2f8b785e76a62ee03e3250e1c24677a50b76465e --head 407f5fbaeb49e28915d39e82e1605b272b2e5c86`
with exit 0 and `Repository new-file admission passed: 1 new path(s) checked.`
The temporary content was then removed with `git reset --hard` before the
formal manifest was written.

## Fix

Eight live parsers were still three-digit-only on the new base. They were
widened to the canonical `{3,4}` width with anchors and full-match checks
kept. Four of the twelve findings from #2682 were already fixed on the new
`main` (manifest admission, bind tool, and both session-evidence parsers) and
were verified rather than re-edited.

## Prompt Snapshot

- Executed prompt: `14-ai-development/work-items/AID-2026-836/prompt-v1.md`
- Prompt SHA-256: `0dfc5e2958f688904e970f192aa84b7ac5d6e16da91a701e6def5cd374bf59b8`
- Prompt bytes: `3069`
- Prompt blob: `73eeea3060ccd7530dc9445cf8a5717357500ea6`

## Verification and non-claims

- `check_traceability.py --index-only`: exit 0, 403 work items, 0 errors.
- `render_work_item_index.py --check`: exit 0.
- `check_repository_hygiene.py --base e71f89de... --head <head>`: exit 0, `violations=0`.
- `check_work_item_uniqueness.py` over the PR range with the authoritative ledger: exit 0
  after the A claim was projected into the `work-item-claims` ledger.
- `test_work_item_id_width.py`: 9 tests OK.
- `check_document_management.py --require-changed e71f89de`: exit 1, single cause
  `DM-14 historical-archive content is frozen: 14-ai-development/work-items/INDEX.md has Git status M`.
  Recorded as `BLOCKED_ON_DM14`; the INDEX row was written and kept, not skipped.

Not claimed: independent review, acceptance, merge, or Issue closure.
