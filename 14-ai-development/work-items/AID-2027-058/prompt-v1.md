# AID-2027-058 Prompt v1

## Objective

Rebuild the P0-2857-A2 Work Item evidence chain on a replacement pull request for oahcom/AiMemoryBrainArchitecture, Issue #2857. The prior PR #2884 cannot satisfy the Session Evidence temporal invariant because the Issue body was edited at 2026-12-06T09:57:06Z, after #2884 first cross-referenced it at 2026-12-06T09:01:00Z. The replacement PR must be created only after that Issue declaration is stable and must use a newly allocated Work Item ID.

## Mandatory evidence and execution requirements

1. Independently inspect the current base/head trees, all relevant remote A claim refs, the authoritative B work-item-claims ledger, and every open PR Work Item ID declaration. Select the first unused ID at or above AID-2027-048. A missing local tracking ref is not proof of absence; query the remote authoritative refs.
2. Create the replacement PR from feat/2857-pure-arch-guard to release/2026-12-06 only after Issue #2857 is already stable. Preserve the Related issue(s), AI-assisted work, Session evidence references, three-column Issue mapping, and R15 orphan disposition. Put the Work Item ID in the PR field block.
3. Once the new PR number exists, run the repository's official scripts/ci/claim_work_item.py --id <AID> --pull-request <new PR> --repository oahcom/AiMemoryBrainArchitecture --source-branch feat/2857-pure-arch-guard command. Treat only create-only A ref HTTP 201 followed by successful B projection and read-back as allocation success. Never reuse an ID whose A ref exists or whose A/B binding belongs to another PR.
4. Add manifest.yaml, prompt-v1.md, and session-evidence.md under the selected ID. Record the actual base SHA, new PR number, new A ref SHA, B ledger row and commit, actual session reference, and issue_refs: ["#2857"]. Calculate prompt SHA-256, byte count, and Git blob SHA from the exact prompt bytes, then verify them again from the committed/GitHub file.
5. Remove the superseded AID-2027-047 directory from the replacement branch; do not alter or transfer its immutable claim. Regenerate 14-ai-development/work-items/INDEX.md with scripts/render_work_item_index.py.
6. Preserve the exact AID-2027-020 orphan SHA entry in scripts/ci/baselines/aid-claim-orphan-refs.txt. Preserve all already-validated pure-architecture implementation changes and do not rewrite those code paths merely to rebuild the evidence PR.
7. Do not edit Issue #2857 title or body. Do not merge either PR. Do not modify crates/**, benchmarks/**, scripts/ci/release_train_integration.py, scripts/ci/check_release_train_drift.py, 00-governance/**, .github/**, or scripts/ci/config/main-required-contexts.json.
8. Run targeted local validation and pytest on a remote node with adequate disk space; report actual commands, exit codes, CI run IDs, blob SHAs, A/B claim evidence, diff statistics, and the six-question engineering self-review. Never report pending checks as passed.

## Acceptance conditions

- The new AID is absent from the base tree, replacement head tree before allocation, all A refs, the B ledger, and all open PR declarations before it is claimed.
- The official create-only claim writer returns CLAIMED (exit 0), with an immutable A ref bound to the new PR and source branch.
- The B ledger projection matches the A ref SHA and PR binding.
- The new manifest, prompt integrity pins, Session Evidence file, and generated index pass their repository validators.
- The new PR's first cross-reference to #2857 occurs after the Issue's latest body edit.
- Session Evidence and Work-item claim uniqueness both pass on the final PR head.
- The old PR #2884 remains closed with a truthful closure explanation; Issue #2857 is never edited in this workflow.
