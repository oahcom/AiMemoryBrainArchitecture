# Session Evidence: AID-2026-836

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
unrelated files. The old PR was abandoned because the branch then went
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
`check_repository_hygiene.py --base e71f89de11239c79d0e002896a125bc581fbad48 --head 407f5fbaeb49e28915d39e82e1605b272b2e5c86`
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
