---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "Implementation behavior and local test measurements are coordinator-reported. The implementing AI session identity and original platform-transmitted prompt provenance are not recorded or independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-530 Session Evidence

## Session role / use case

IMPLEMENTER — distinguish merged historical AID claims from active claim conflicts without weakening the Work Item ID claim gate. The coordinator performed local execution and evidence collection. The implementing AI session identity was not recorded.

## Actual AI input

The task snapshot is recorded at
`14-ai-development/work-items/AID-2026-530/prompt-v1.md`.

The snapshot specifies the mandatory two-fact historical exemption: the AID directory must exist in the base tree AND the pull request owning the claim must be confirmed merged. It also requires fail-closed PR-state resolution, offline injectable regression fixtures, preservation of `verify-all`, and no changes to ruleset 28372909, immutable claim references, or claim record format.

The prompt snapshot's SHA-256 and Git blob pin remain `PENDING_PIN` until the coordinator runs the repository's prompt repinning procedure. The original platform-transmitted prompt bytes and provenance are not independently verified.

## AI-visible output

The coordinator reports the following implementation changes:

- `scripts/ci/check_work_item_claims.py`: added `pr_state`, `pr_for_branch`, and `claim_pull_request`; updated `_check()` to distinguish verified merged historical claims from active or unverifiable claims.
- `scripts/ci/test_claim_work_item_id.py`: added seven `HistoricalClaimTests` and updated the existing base-manifest regression assertion to reflect the merged-history rule.
- `.github/workflows/work-item-id-claim.yml`: supplied `GH_TOKEN: ${{ github.token }}` to the verification step while retaining read-only permissions.
- Offline test injection is supported through `checker.check(..., pr_states={42: "MERGED"}, branch_prs={"work/x": 1778})`.
- The full local test suite completed with `Ran 59 tests in 172.269s` and `OK`.
- The seven new historical-claim tests all passed.

## Execution evidence

### Pre-fix remote reproduction

Command:

```text
python scripts/ci/check_work_item_claims.py --base 043e245fa5aa2d116077ebd95bafc66070ce9d13 --head d6155603fc7fb26297a035ab47739eedcefd1d35 --pull-request 1830
```

Observed output:

```text
VIOLATION: CLAIM_TREE_MISMATCH AID-2026-442 ... the id is already present in the base tree at ['14-ai-development/work-items/AID-2026-442/manifest.yaml']; a claim cannot authorise an id the tree already owns
WORK ITEM ID CLAIM: VIOLATION (... violations=1 mode=changed)
```

### Post-fix remote reproduction

The same command was run against the same base, head, and pull-request number:

```text
python scripts/ci/check_work_item_claims.py --base 043e245fa5aa2d116077ebd95bafc66070ce9d13 --head d6155603fc7fb26297a035ab47739eedcefd1d35 --pull-request 1830
```

Observed output:

```text
NOTE: HISTORICAL_CLAIM 1 merged claim(s) accepted as evidence
WORK ITEM ID CLAIM: PASS (base=043e245... head=d615560... claim_refs=90 checked=0 historical=1 violations=0 mode=changed)
```

### Claim ownership evidence

The immutable ref `refs/heads/aid-claims/AID-2026-442` contains a record with:

- `claim.pull_request_number: null`
- `claim.source_branch: fix/1753-check-input-sha-binding`

The source branch resolves to PR #1778, merged at `2026-11-30T10:10:18Z`. PR #1830 was recording merge facts and was incorrectly rejected before this correction because the checker did not distinguish the merged historical claim from an active claim.

### Local regression test evidence

Command:

```text
python scripts/ci/test_claim_work_item_id.py
```

Observed result:

```text
Ran 59 tests in 172.269s

OK
```

The seven added `HistoricalClaimTests` passed:

1. `test_merged_claim_on_a_base_owned_id_is_history` — merged owning PR; historical count is one; exit 0.
2. `test_legacy_record_without_a_pr_number_resolves_its_source_branch` — legacy null PR number resolves source branch to merged PR #1778; exit 0.
3. `test_claim_still_held_by_another_open_pull_request_is_rejected` — another open PR retains the claim; `CLAIM_TREE_MISMATCH`; exit 1.
4. `test_this_pull_request_cannot_reclaim_a_base_owned_id` — current open PR retains its own claim; `CLAIM_TREE_MISMATCH`; exit 1.
5. `test_id_absent_from_the_base_tree_has_no_historical_exemption` — merged claim does not exempt an AID absent from the base tree; `CLAIM_INVALID`; exit 1.
6. `test_one_id_declared_by_the_current_and_another_open_pull_request` — competing open claim is rejected; the same fixture succeeds when the owning PR is current and there is no competing claim.
7. `test_unreadable_claim_pull_request_fails_closed` — unresolved source-branch lookup produces `CLAIM_UNVERIFIED`; exit 1.

## Execution boundary

The change is limited to the claim checker, its regression tests, and the claim verification workflow's read-only token environment.

The historical exemption is conditional on both base-tree ownership and confirmed PR merge state. Base-tree presence alone is never sufficient. PR lookup or state-read failures remain blocking.

No changes were made to:

- Ruleset `28372909`.
- Immutable AID claim references or their deletion policy.
- Claim record fields, schema, or serialized format.
- `verify-all` behavior.
- The AID-absent-from-base validation path.
- Branch protection or required contexts.
- Unrelated claim-ledger behavior.

The local test results and remote reproduction are coordinator-reported measurements. GitHub Actions verification on the corrected PR head, independent exact-Head review, and Owner acceptance are not recorded here.
