# AID-2026-405 session evidence

## Session role / use case

Authoring and adjudication session for a CI checker repair. The session was asked to decide whether the merge-group wiring failure should be repaired in the workflow trigger or in the checker, and to produce the exact patches, the work-item registration decision and the PR framing.

## Actual AI input

The prompt is recorded verbatim at `14-ai-development/work-items/AID-2026-405/prompt-v1.md`. It supplied:

- The measured failure on `main`: `required_not_declared=['Session identity ratchet']` from `check_declared_check_contexts.py`, reproduced on every pull request.
- The measured second failure after adding the declaration alone: `.github/workflows/session-identity-ratchet.yml:10: produces platform-required context 'Session identity ratchet' ... but its merge_group entry does not request checks_requested`.
- The actual workflow text, which uses a block-style `types:` list, and the contrasting inline form used by `repository-hygiene.yml`.
- The Session Evidence gate constraints that force one work item per pull request.
- The constraint that no administrator bypass exists (`enforce_admins.enabled=true`, no repository ruleset).

## AI-visible output

The session returned three decisions and the patches that implement them:

1. Repair the checker rather than the workflow: block-style `types:` lists are valid workflow YAML, so a parser that only reads the inline flow form is incomplete. The patch adds block-list parsing to `merge_group_subscription()` in `scripts/check_required_contexts_merge_group.py` and adds a positive and a negative regression test.
2. Register the work as a new `AID-2026-405`, not under AID-2026-401 or AID-2026-402, with the PR title `fix(ci): parse block-style merge_group subscriptions`.
3. Keep the AID-2026-401 merge backfill in its own pull request, with `pull_request: 1596`, `merge_commit_sha` and `implementation_commit_sha` both set to `d7f1a5a52810645ae2acadfbda1416564c0c7aab`, `ci_status: SUCCESS`, and the two obsolete `merge_commit` / `implementation_commit` keys removed.

The session also required that the declaration block gain `Session identity ratchet`, that the two current-state counts move from 16/17 to 17/18 in both language sections, that historical `2026-11-25` measurement figures stay unchanged, that no baseline entry be added, and that no required context be removed.

The session declined to certify that the bilingual gate passes without the real `BASE_SHA`, `HEAD_SHA` and `PR_BODY`, so no bilingual PASS is claimed here.

## Verification boundary

The patches in this work item were applied by the operator, not by the model. The recorded unit-test result and the recorded declared-context comparison were produced by the operator on the exact commit recorded in the manifest. This record does not assert independent review, Owner acceptance, or a green CI run before it happened.
