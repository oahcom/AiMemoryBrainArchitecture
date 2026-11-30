---
document_metadata:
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
        - "14-ai-development/work-items/AID-2026-387/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Every number below was produced in this working tree by the quoted command; no CI result or merge SHA is claimed."
    usage_status: Active
    modification_status: Active-Modified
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
    canonical_scope: "Execution and audit evidence for AID-2026-387 tree-aware work-item ID occupancy."
    canonical_scope_id: "ai-development/aid-2026-387-execution-evidence"
    canonical_scope_keywords:
      - "AID-2026-387"
      - "aid-claims"
      - "tree occupancy"
      - "CLAIM_TREE_MISMATCH"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# The accident this work item answers

On this branch the first round claimed `AID-2026-382` (HTTP 201) while
`origin/main` already carried
`14-ai-development/work-items/AID-2026-382/manifest.yaml` with
`scope.issue: "#1517"`. Nothing in the writer looked at the tree: a create-only
ref is atomic only against other refs, never against a path that already exists
in the base commit. The claim was legal by the rule that was written and wrong by
the rule that was meant.

Two defects, one cause:

| # | Defect | Before | After |
|---:|---|---|---|
| 1 | Writer | asked only whether the claim ref existed | reads the authoritative base tree after `base_sha` and before publishing anything; exits 4 with zero side effects |
| 2 | Checker | validated claim records; never compared them to the tree | invariants A/B/C plus `CLAIM_TREE_MISMATCH`, in both directions |

# Writer: occupancy is a preflight, not a cleanup

`check_id_absent_from_tree` runs between `resolve_base_commit` and
`publish_candidate`. Three independent signals, any one of which refuses the id:

1. the canonical path `<work-item-root>/<ID>/manifest.yaml` is a blob in the base tree;
2. some `*/manifest.yaml` in the base tree declares `work_item_id: <ID>`, wherever it lives;
3. `14-ai-development/work-items/INDEX.md` already links the id.

`base_tree_entries` raises `ApiError` on a non-200, on an unreadable commit, and
on `truncated: true`. A truncated listing is not a partial answer: it is an
unreadable tree, and no occupancy verdict is guessed from it. Blob reads are
fanned out over a small thread pool; an undecodable blob is an error, not an
empty manifest.

A refusal returns `EXIT_ID_ALREADY_PRESENT_IN_TREE = 4` and
`{"result": "ID_ALREADY_PRESENT_IN_BASE_TREE", ...}` before any blob, tree,
commit, candidate ref or claim ref exists. The CLI prints the base SHA, the
reason, and the sentence that no candidate ref, claim ref or claim commit was
created.

# Checker: the claim and the tree must agree in both directions

`manifest_map_at` returns `id -> paths` plus the directory/declaration
disagreements for a tree. The candidate set is the union of introduced paths, ids
declared by more than one path, ids added to `INDEX.md`, and the id implied by
each changed path's directory. `CLAIM_TREE_MISMATCH` (exit 1) covers:

- **A**: an id the base tree already owns receives a claim;
- **B**: a claim exists and the candidate tree carries no manifest for it, or more than one;
- **C**: the directory, the declared `work_item_id` and the claim's `target.manifest_path` disagree.

`UNCLAIMED_ID` (a manifest with no claim) and `CLAIM_INVALID` (an unreadable or
unauthorised record) keep their own verdicts; the exit codes stay 0/1/2.

# The ten required cases, and the one this pull request hit

| # | Test | Input | Expected | Actual |
|---:|---|---|---|---|
| 1 | `test_claim_rejected_when_manifest_exists_in_base_tree` | base tree carries `AID-2026-382/manifest.yaml` and its INDEX row, no claim ref | exit 4, `ID_ALREADY_PRESENT_IN_BASE_TREE`, zero create calls, no claim ref | pass |
| 2 | `test_claim_rejected_when_index_already_registers_id` | only the INDEX row exists | exit 4, reason names `INDEX.md`, zero create calls | pass |
| 3 | `test_claim_rejected_when_manifest_declares_id_under_wrong_directory` | `AID-2026-999/manifest.yaml` declares `AID-2026-382` | exit 4, reason names the declaring path | pass |
| 4 | `test_claim_rejected_when_tree_response_is_truncated` | `truncated: true` | `ApiError`, zero create calls | pass |
| 5 | `test_checker_rejects_claim_for_existing_base_manifest` | base owns 382, claim exists, PR registers it again | exit 1, `CLAIM_TREE_MISMATCH` | pass |
| 6 | `test_checker_rejects_claim_without_candidate_manifest` | claim exists, candidate deleted the manifest | exit 1, `CLAIM_TREE_MISMATCH` | pass |
| 7 | `test_checker_rejects_manifest_without_claim` | new manifest, no claim | exit 1, `UNCLAIMED_ID` | pass |
| 8 | `test_checker_rejects_manifest_directory_id_mismatch` | directory 999, declared 381 | exit 1, `CLAIM_TREE_MISMATCH` | pass |
| 9 | `test_checker_rejects_claim_target_path_mismatch` | claim target points at another path | exit 1, `CLAIM_TREE_MISMATCH` | pass |
| 10 | `test_checker_accepts_one_new_manifest_with_matching_claim` | one new manifest, matching claim | exit 0, `PASS` | pass |
| 11 | `test_checker_ignores_base_edits_to_an_untouched_manifest` | branch behind base; base edited `AID-2026-381` after the fork | exit 0, `PASS` (no false `CLAIM_TREE_MISMATCH`) | pass |
| 12 | `test_checker_ignores_manifests_inherited_from_base` | base added `AID-2026-382` after the fork; the branch carries it unchanged | exit 0, `PASS` (the inherited id is not this change's registration) | pass |

Cases 1 and 5 are the real accident: base already owns the id, a claim exists,
the PR registers it again. Cases 11 and 12 are two extra cases beyond the ten,
because this change's own pull request hit both: a branch that lags main looks,
to a plain `git diff base head`, as if it had edited every manifest main changed
and reverted every path main added. The checker now compares blob identities
against both the base tip and the merge base, so only content this change really
altered counts as touched, and an INDEX row counts only when the candidate's
text differs from both.

# Test output

```
python scripts/ci/test_claim_work_item_id.py
...
Ran 29 tests in 75.252s

OK
```

The 17 pre-existing cases stay green; the twelve above are additive.

# 改号记录：382 → 383 → 387

This line has now been renumbered twice, both times because the id was already
taken somewhere the earlier check could not see:

| Step | Id | Why it did not hold |
|---:|---|---|
| 1 | `AID-2026-382` | already on main as the merge-group candidate item (issue #1517); the ref claim was legal because nothing read the tree |
| 2 | `AID-2026-383` | p77 ordered it, and `refs/heads/aid-claims/AID-2026-383` was created at 06:34:04Z, but main merged PR #1537's file ledger, where PR #1617 had already registered 383 at 06:59:58Z; the required `GOV-DOC-002 metadata checks` job reads that ledger and refused this pull request |
| 3 | `AID-2026-387` | first free number in both mechanisms (ledger max was 386); claimed here |

p78 (`reply-6b0b9c69-153050.md`) ruled: keep 383 for PR #1617, renumber this
line to 387, claim 387 in both mechanisms before using it, and treat 382 and 383
as already-conflicting ids that this work item must not reuse. The ruling also
names the structural cause: a create-only ref and a file ledger are two
authorities for one number, so they must share one atomic allocation point. That
redesign is a separate follow-up; this round only renumbers and claims.

`refs/heads/aid-claims/AID-2026-383` stays where it is as a historical
occupancy record: never deleted, never moved, never forced. 383 is not reissued
by this line. 382 is not reissued either.

# Claim ref

Both mechanisms had to agree before 387 counted:

```
CLAIMED AID-2026-387 for PR 1599 at 165d7011ba48ed427f5b3ebd163e996a0d9e03f8   # file ledger
CLAIMED AID-2026-387
claim_ref: refs/heads/aid-claims/AID-2026-387
create_status: 201
claim_commit: d6154dc83177698fbdd30a60a94ffe366f236054
expires_at: 2026-12-13T07:33:15Z
```

`refs/heads/aid-claims/AID-2026-382` was `aca8d9991f1a26f744563cfc149bbb3196453cd3`
before and after every claim in this round; it is a tombstone and is never
moved, rewritten or deleted. `refs/heads/aid-claims/AID-2026-383` is
`8539298179a1263793b2f8c19a3f414855b5976b`, also untouched.

# Validation run in this working tree

| Command | Result |
|---|---|
| `python scripts/ci/check_work_item_claims.py --base-ref origin/main --head-ref HEAD --pull-request 1599 --repository oahcom/AiMemoryBrainArchitecture` | `PASS`, `claim_refs=2 checked=1 violations=0 mode=changed` |
| `python scripts/ci/check_work_item_uniqueness.py --base origin/main --head HEAD` | `PASS`, `introduced=1 duplicate_declarations=0` |
| `python scripts/ci/check_repository_hygiene.py --base <origin/main sha> --head <head sha>` | exit 0; `directories=191 linked=191`; `manifests=180 violations=0`; 11 new paths admitted |
| `python scripts/ci/check_line_endings.py` | 2224 files, 0 violations |
| `python scripts/ci/check_manifest_blob_pins.py` | `pins=332 ok=332 mismatch=0 path_missing=0` |
| `python scripts/ci/check_work_item_manifest_schema.py --all-manifests` | exit 0 (diagnostic); no finding mentions AID-2026-387 |
| `python scripts/ci/check_session_identity.py` | 90 violations, 89 baselined, 1 new — the new one is `AID-2026-268`, main's own `FIX-268-IDENTITY` line, not this change |

`check_repository_hygiene.py` refuses `--base origin/main` and `--head HEAD`: it
demands full 40-character SHAs. The command was therefore run with both SHAs
resolved. The verdict is the same one the workflow reaches.

# INDEX

The row this branch added for `AID-2026-382` is deleted; main's own row is not
touched. The union merge driver in `.gitattributes` keeps both variants of an
edited row, so the last main sync resurrected the deleted row; it was removed
again in the same round, and the checker caught it before the push. Until this
pull request merges, every sync can resurrect it once more.

# Merge note: migrate_work_item_claims.py

This branch originally rewrote `scripts/ci/migrate_work_item_claims.py`. While
the pull request was open, main merged PR #1537's own tool at the same path. The
conflict is resolved by keeping main's file: this change no longer touches it,
and the historical import of existing ids into claim refs stays a follow-up.

# Not claimed

No CI result, merge SHA, Owner acceptance or independent review is asserted.
`implementing_ai_session` is `NOT_RECORDED`. Branch protection, required
contexts, the merge queue and the legacy `work-item-claims` file ledger are
untouched. AID-2026-382 is never reissued; `refs/heads/aid-claims/AID-2026-382`
stays exactly where it is.
