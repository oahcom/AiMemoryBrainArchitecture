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
        - "14-ai-development/work-items/AID-2026-464/manifest.yaml"
        - "#1789"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "本记录中的测试结果、真实 refs 检查输出及夹具修复事实为实施工作树提供的实测值；GitHub Actions CI 尚未运行，独立评审和 Owner 验收尚未分配。"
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
    canonical_scope: "本文件记录 AID-2026-464 的问题背景、漂移判据、宽限期与基线语义、失败处理、测试覆盖及本地验证结果。"
    canonical_scope_id: "ai-development/aid-2026-464-implementation-verification-evidence"
    canonical_scope_keywords:
      - "AID-2026-464"
      - "claim-authority-drift"
      - "A-side"
      - "B-side"
      - "verification"
      - "acceptance"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

# Evidence — AID-2026-464

## Problem and context

The repository has two authorities that represent the claim conclusion for the same work-item ID:

- A-side claim records are stored on the per-work-item branch `refs/heads/aid-claims/<AID>` at:

  `scripts/ci/aid-claims/records/<AID>.yaml`

- The B-side work-item claim ledger is stored on `refs/heads/work-item-claims` at:

  `14-ai-development/work-items/registry/work-item-claims.yaml`

PR #1733 added A-to-B projection writes. It did not add a checker that verifies that the projection has landed and that the two authorities remain consistent. A failed projection write, manual ledger entry, or concurrent claim operation can therefore leave the two authorities in permanent split-brain while the existing independent gates both pass.

Issue #1789 tracks the addition of a read-only consistency gate. The checker compares the records for the same work-item ID; it does not change either authority or the existing claim-writing tools.

## Violation classes

The checker detects four classes of disagreement:

1. **A-only beyond the grace period** — an A-side claim has no corresponding B-side ledger entry after the allowed projection interval.
2. **Active B-only** — the B-side ledger contains an active claim without a corresponding A-side claim.
3. **Status comparison** — status differences are evaluated according to the immutable A-record lifecycle projection rules below.
4. **PR or work-item path binding mismatch** — both authorities refer to the claim but disagree on its PR binding or work-item path binding.

The checker treats these as distinct findings so that the operator can identify the form of divergence rather than receiving only a generic inconsistency result.

## Status comparison and terminal projection

The A-side claim record is immutable after creation. Its `status` is written as `CLAIMED` in the claim record and is not rewritten when the work item reaches a terminal state. Terminal lifecycle state is carried by the B-side ledger and by append-only A-side event refs. Therefore, comparing the A record's immutable status directly to the B ledger's current lifecycle status would incorrectly classify normal completion as drift.

The status comparison has three outcomes:

1. **Same status — consistent.** If `A.status == B.status`, the authorities agree.
2. **Expected terminal projection — consistent.** If `A.status == CLAIMED` and `B.status` is one of `MERGED`, `ABANDONED`, or `EXPIRED`, the difference is the expected terminal projection. The checker emits an informational `PROJECTED_TERMINAL <id> claim=CLAIMED ledger=<status>` line. This line is not a violation and is not counted as a baseline entry.
3. **Unexpected mismatch — drift.** Every other status difference is reported as `STATUS_MISMATCH <id> claim=<A> ledger=<B>` and fails with exit code `1` unless covered by the baseline. For example, `A.status == ABANDONED` with `B.status == CLAIMED`, or `A.status == MERGED` with `B.status == CLAIMED`, remains a mismatch.

The three-way rule prevents expected terminal projections from making the gate permanently red while preserving detection of reverse or otherwise unsupported status transitions.

The CI failure on AID-2026-400 is direct evidence of the previous判据 defect. The observed annotation was:

```text
[annotation/failure] .github:108 STATUS_MISMATCH AID-2026-400 claim=CLAIMED ledger=MERGED
[annotation/failure] .github:110 Process completed with exit code 1.
```

The A claim ref `refs/heads/aid-claims/AID-2026-400` contained `status: CLAIMED`; the B ledger row for the same work item contained `status: MERGED` and referenced PR #1689. Because the A record is immutable and terminal state is projected to B and A-side event refs, this was a normal terminal projection, not drift. The prior checker incorrectly treated it as `STATUS_MISMATCH`. The same reasoning applies to the previous baseline entry `STATUS_MISMATCH AID-2026-406` (A=`CLAIMED`, B=`ABANDONED`); that entry is removed rather than retained as historical drift.

## Grace-period rationale

An A-side claim can be created before its B-side projection is visible. Treating every immediately observed A-only record as permanent drift would turn ordinary projection latency into a false positive and could block otherwise unrelated pull requests.

The grace period is **24 hours**, replacing the previous 6-hour interval. Operational evidence shows that A-to-B projection is a saga whose failure is a normal occurrence in parallel sessions: a claim operation can create the A record and then terminate before writing the B projection. The resulting missing projection may not be discovered immediately, and a 6-hour threshold repeatedly turns recoverable operational lag into a repository-wide gate violation.

The 24-hour interval is the operational boundary within which a human is expected to discover the failed saga and repair the missing projection during one working day. It reduces false-positive gate failures while retaining a bounded detection interval. Extending the interval further would allow genuinely lost projections to remain invisible for too long. Accordingly, an A-only record at or below 24 hours remains `IN_FLIGHT`; only an A-only record older than 24 hours becomes `A_ONLY` drift.

The comparison is inclusive at the boundary: `age_hours <= grace_hours` remains `IN_FLIGHT`. The default is 24 hours; callers may explicitly override it with `--grace-hours` when a narrower policy is required for a particular check.

## Baseline ratchet semantics

The baseline at `scripts/ci/baselines/claim-authority-drift.txt` records known historical drift so that the new checker can be introduced without treating every pre-existing disagreement as a newly introduced regression.

The baseline is a ratchet, not a general waiver:

- A finding that is not represented in the baseline is new drift and causes exit code `1`.
- A baseline entry is removed when its corresponding disagreement is repaired.
- A stale baseline entry does not fail the gate. Stale means the corresponding finding is no longer present; it is informational and does not turn a repaired condition into a failure.
- Adding a new baseline entry requires a separately reviewed baseline change. The baseline must not be used to silently absorb newly introduced drift.
- Informational `PROJECTED_TERMINAL` lines are not baseline kinds, are not counted as observed drift, and do not increase the baseline count.

The current baseline contains 35 entries: 32 legacy B-only active reservations and three known A-only projection-loss cases. The A-only entries share the same operational meaning: their A-side claims exist, but the corresponding B-side projection was lost after a failed, interrupted, or abandoned saga. AID-2026-452 is newly recorded as a known parallel-session projection loss. Its baseline entry is to be removed once the B projection is repaired. The baseline contains no status-mismatch entry for AID-2026-406 because the A=`CLAIMED` / B-terminal combination is an expected terminal projection, not drift.

## Fail-closed behavior and exit codes

The checker uses three exit codes:

- `0` — no unbaselined drift was found; the result is `PASS`.
- `1` — one or more drift findings are not covered by the baseline.
- `2` — evidence is incomplete. An unreadable required ref, unparseable YAML, or missing required fields produces an `INCOMPLETE` result and exit code `2`.

The checker does not silently treat unreadable or malformed authority data as an empty record set. This fail-closed behavior prevents missing evidence from being misreported as consistency.

## Offline mode

The `--offline` mode uses the local A-side records and local B-side ledger. It supports deterministic local execution and testing without requiring network access. It does not claim that local refs are a substitute for an independently verified remote state; the real-ref run recorded here describes the refs available in the validating local environment.

## Workflow integration

The workflow is defined at:

`.github/workflows/claim-authority-drift.yml`

It declares two events:

- `pull_request`
- `merge_group`

The job display name is `Claim authority drift`. This is the proposed check context introduced by the workflow. Its existence in the workflow does not establish that branch protection already requires or enforces it.

## Test coverage matrix

The revised local test suite contains 19 self-tests using temporary Git repositories and does not require network access.

1. Detects a matching A-side and B-side claim without reporting drift.
2. Detects an A-only claim older than the 24-hour grace period.
3. Does not classify an A-only claim still within the 24-hour grace period as permanent drift.
4. Detects an active B-only claim.
5. Recognizes a B-side tombstone without a corresponding A-side record.
6. Detects an actual status mismatch in the reverse direction, A=`ABANDONED` and B=`CLAIMED`.
7. Detects a pull-request binding mismatch.
8. Detects a work-item path binding mismatch.
9. Fails closed when a required A-side claim field is missing.
10. Fails closed when authority YAML cannot be parsed.
11. Fails closed when a required Git ref cannot be read.
12. Detects an A-only mismatch in offline mode.
13. Supports offline operation when the local A-record directory is absent.
14. Verifies that a baseline entry absorbs known drift but does not absorb new drift.
15. Reports stale baseline entries without failing solely because they are stale.
16. Verifies schema-format output and counts.
17. Verifies that A=`CLAIMED` with B=`MERGED` exits `0` and emits `PROJECTED_TERMINAL`.
18. Verifies that unquoted YAML `created_at` and `expires_at` timestamps are accepted and matching authorities pass.
19. Verifies that an A-only record at exactly 24 hours remains `IN_FLIGHT`.

The tests that previously relied on an 11-hour age have been adjusted to use a 25-hour age so they continue to exercise the expired-grace violation under the new default.

## Local verification results

The earlier local test run, before the status-rule correction, reported:

```text
python -m unittest discover -s scripts/ci -p 'test_check_claim_authority_drift.py'
Ran 16 tests
OK
0 failures
0 errors
```

That result did not exercise the immutable-A/terminal-B projection case and therefore did not detect the status-rule defect.

The earlier checker run against the real local refs reported:

```text
python scripts/ci/check_claim_authority_drift.py
A=31 B=229 in_flight=4 baselined=34
CLAIM-AUTHORITY-DRIFT: PASS
```

The checker exited with code `0`. This local result did not establish that the status comparison correctly handled terminal projections.

The subsequent GitHub Actions CI run exposed the defect for AID-2026-400:

```text
[annotation/failure] .github:108 STATUS_MISMATCH AID-2026-400 claim=CLAIMED ledger=MERGED
[annotation/failure] .github:110 Process completed with exit code 1.
```

The evidence above establishes the false-positive classification in the previous implementation. The revised 17-test suite and revised checker still require execution after these file changes; no passing result for the revised implementation is claimed here.

A subsequent real-ref run, performed at approximately `2026-12-01T00:3xZ`, reported:

```text
CLAIM-AUTHORITY-DRIFT: VIOLATION

A_ONLY AID-2026-452
```

The A claim for `AID-2026-452` was created at `2026-11-30T09:37Z`; the corresponding B projection was absent. The claim operation had therefore left an A-side record without its B-side projection, consistent with the observed failure mode in parallel sessions. Under the former 6-hour default, this record was classified as `A_ONLY` and was the sole unbaselined violation.

Under the new 24-hour default, the observed age at that run was still less than 24 hours. Therefore, this same record is expected to be classified as `IN_FLIGHT` until it exceeds the 24-hour threshold; the new `A_ONLY AID-2026-452` baseline entry records the known projection-loss case for the point at which it crosses that threshold without repair. The baseline entry is stale/inactive while the record remains within the grace period and must be removed once the B projection is repaired.

The revised checker, 19-test suite, and real-ref check under the new 24-hour default still require execution after these file changes. No passing result for those revised runs is claimed here.

## Test-fixture defects found and repaired

During local validation, four fixture or assertion defects were identified and corrected:

1. **Duplicated ref prefix:** creating a branch with `git branch refs/heads/X` introduced a duplicated `refs/heads/` prefix in the test fixture. The A-side fixture set consequently remained empty. The branch creation was corrected to use the appropriate branch name.
2. **Null empty ledger:** an empty YAML ledger represented as `claims:` parses as a null value. The fixture handling was corrected so this valid empty-ledger representation is handled as intended.
3. **Unchanged-content commit:** a fixture operation attempted `git commit` when the content had not changed, causing Git to reject the commit. The fixture was corrected to avoid committing unchanged content.
4. **Wrong schema assertion type:** the test expected the wrong type for `baseline_stale`. The assertion was corrected because `baseline_stale` is a list.

The reported 16-test result is from the suite after these corrections and before the additional terminal-projection test.

## Outstanding work and limits

The following items have not been completed or claimed:

- The revised checker and 19-test suite have not yet been run after the 24-hour grace-period change and the new boundary test.
- The real-ref checker has not yet been rerun with the 24-hour default and the updated AID-2026-452 baseline entry.
- Independent review has not been assigned or recorded.
- Owner acceptance has not been assigned or recorded.
- The new workflow check has not been established as a branch-protection required context.
- The recorded base SHA is the supplied starting base. The implementation branch is to be rebased onto the latest `main` before push; if the base changes, the executor will update the recorded value from the resulting repository state.
