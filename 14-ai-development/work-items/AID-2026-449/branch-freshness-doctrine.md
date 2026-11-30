---
document_metadata:
  steward: "user-authorized operator (delegated by account owner)"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-449/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "Informative doctrine and audit record transcribed from the supplied PR document; historical remote-side confirmation remains explicitly limited."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Informative branch freshness doctrine and published-history deviation record associated with PR #1751."
    canonical_scope_id: "ai-development/aid-2026-446-branch-freshness-doctrine"
    canonical_scope_keywords:
      - branch freshness
      - merge-first
      - published history
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Branch freshness - what the gate decides, and one published-history deviation

Status: record, non-canonical. Written by a delegated operator; not a
natural-person signature. Adjudication: ChatGPT conversation
`6b0d14ce-bb0c-83ec-95a6-b01a89c24da5` (account acct1, 2026-11-30).

## 1. What `check_branch_freshness.py` actually decides

The only condition that returns `fresh` is:

```text
git merge-base --is-ancestor BASE HEAD   ->  0
```

This is the predicate at line 79 of
`scripts/ci/check_branch_freshness.py`.

Nothing else is consulted. The gate never compares `merge_base` with `BASE`,
and it never requires a linear history: `merge_base` at line 92 only sizes
the `merge_base...head` increment. There is no `--allow-merge` switch and no
argv parsing at all; the gate reads `BASE_SHA` and `HEAD_SHA` and nothing else.

Two states therefore both pass, and they pass for the same reason:

| history shape | how it is produced | gate result |
|---|---|---|
| linear | rebase / cherry-pick onto the base tip | `fresh:` exit 0 |
| non-linear | `git merge --no-ff <latest base>` | `fresh:` exit 0 |

One state that looks like the second does not pass: merging a base tip that has
already moved on. `pull_request.base.sha` is the base branch's tip when the
event fires, so merging a stale local `origin/main` leaves the base tip outside
the branch's ancestry and the gate stays red. Measured on 2026-11-30 with base
`733d7ab72`: stale branch plus guarded-path edit -> exit 1; `merge --no-ff`
of the then-current `origin/main` -> exit 0; `merge --no-ff` of `origin/main~1`
-> still exit 1.

`guarded path` (lines 41-65) is the thirteen normative roots, `docs/en`,
`docs/zh-CN`, and `crates/*/src/**`. A stale branch that touches none of them
only warns and exits 0, because a stale typo is tolerable and a stale issuer
allowlist is not.

## 2. Doctrine

Merge-first, no rebase, no force-push, no amend of pushed commits. The rule does
not vary with review status: there is no "my branch is unreviewed, so force is
fine" exception.

When a branch is behind:

```bash
git fetch origin
git merge-base --is-ancestor origin/main HEAD    # 0 -> already fresh; 1 -> merge
git merge --no-ff origin/main
git merge-base --is-ancestor origin/main HEAD    # must now be 0
git push
```

`origin/main` must be a reference just fetched. A previous green result is not
evidence about the PR event's `base.sha`, which is what the gate is given.

## 3. Published branch history deviation - `fix/session-evidence-issue-refs-empty`

Classified a process violation. It changed the published reference of a branch;
it did not touch another branch or a merged commit, and no review-history damage
is established by available evidence. The correct action at the time was
`git merge --no-ff` of the fetched base, not a rewritten history.

### Published branch history deviation

- Operation: `git push --force-with-lease`
- Branch: `fix/session-evidence-issue-refs-empty`
- Previous published HEAD: `015b0f3ab`
- New published HEAD: `70859a1d2a15aa1a966d4e543faf7273202348ac`
- Actor: execution agent for AID-2026-432 (delegated operator)
- Review status at operation time: unreviewed
- Other branches modified: no
- Merged commits modified: no
- Review-history damage: not established by available evidence
- Policy classification: process violation
- Corrective action: no additional force-push; retain available execution and CI evidence
- Future rule: merge the latest base branch; do not rebase or force-push published branches

### Second occurrence on the same branch

- Operation: `git push --force-with-lease`
- Branch: `fix/session-evidence-issue-refs-empty`
- Previous published HEAD: `add11eb96`
- New published HEAD: `ae9813de1`
- Actor: execution agent for AID-2026-432 (delegated operator)
- Review status at operation time: unreviewed
- Other branches modified: no
- Merged commits modified: no
- Review-history damage: not established by available evidence
- Policy classification: process violation
- Corrective action: no additional force-push; retain available execution and CI evidence
- Future rule: merge the latest base branch; do not rebase or force-push published branches

Both entries are derived from the local reflog of the worktree that held the
branch: `015b0f3ab` and `add11eb96` are the commit tips the two `rebase`
operations started from. GitHub's API does not expose past force-pushes, so the
remote-side confirmation of which of the two was itself pushed and then
replaced is not established here; the operation and the branch are, and both
rebases rewrote a branch named in an open pull request.

No rollback is required or attempted. Rewriting the reference back would be a
second rewrite of published history.
