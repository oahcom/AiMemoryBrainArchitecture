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
        - "14-ai-development/work-items/AID-2026-449/manifest.yaml"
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
    canonical_scope: "本文件记录 AID-2026-449 的问题背景、漂移判据、宽限期与基线语义、失败处理、测试覆盖及本地验证结果。"
    canonical_scope_id: "ai-development/aid-2026-449-implementation-verification-evidence"
    canonical_scope_keywords:
      - "AID-2026-449"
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

# Evidence — AID-2026-449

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
3. **Status mismatch** — both authorities contain the work-item claim but disagree on its status.
4. **PR or work-item path binding mismatch** — both authorities refer to the claim but disagree on its PR binding or work-item path binding.

The checker treats these as distinct findings so that the operator can identify the form of divergence rather than receiving only a generic inconsistency result.

## Grace-period rationale

An A-side claim can be created before its B-side projection is visible. Treating every immediately observed A-only record as permanent drift would turn ordinary projection latency into a false positive and could block otherwise unrelated pull requests.

The checker therefore applies a bounded grace period before classifying an A-only record as drift. The grace period is intended to cover an in-flight projection, not to excuse a projection that has been lost. Once the interval expires, an unresolved A-only claim is reported. A grace period that is too long would conceal real loss; this is why the interval is bounded and why the resulting drift is still subject to the gate.

## Baseline ratchet semantics

The baseline at `scripts/ci/baselines/claim-authority-drift.txt` records known historical drift so that the new checker can be introduced without treating every pre-existing disagreement as a newly introduced regression.

The baseline is a ratchet, not a general waiver:

- A finding that is not represented in the baseline is new drift and causes exit code `1`.
- A baseline entry is removed when its corresponding disagreement is repaired.
- A stale baseline entry does not fail the gate. Stale means the corresponding finding is no longer present; it is informational and does not turn a repaired condition into a failure.
- Adding a new baseline entry requires a separately reviewed baseline change. The baseline must not be used to silently absorb newly introduced drift.

The current baseline contains 34 historical entries. This count is also reflected in the real-ref checker output recorded below.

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

The local test suite contains 16 self-tests using temporary Git repositories and does not require network access.

1. Detects a matching A-side and B-side claim without reporting drift.
2. Detects an A-only claim after the grace period.
3. Does not classify an A-only claim still within the grace period as permanent drift.
4. Detects an active B-only claim.
5. Detects a status disagreement between the two authorities.
6. Detects a pull-request binding mismatch.
7. Detects a work-item path binding mismatch.
8. Recognizes a finding already recorded in the ratchet baseline.
9. Reports a new, unbaselined finding as drift.
10. Reports stale baseline entries without failing solely because they are stale.
11. Fails closed when a required Git ref cannot be read.
12. Fails closed when authority YAML cannot be parsed.
13. Fails closed when required claim fields are missing.
14. Supports an empty B-side ledger represented by a null `claims:` value.
15. Exercises local/offline operation against temporary repository refs.
16. Verifies the documented result and exit behavior for the checker.

## Local verification results

The unit test command was run on the local Windows environment:

```text
python -m unittest discover -s scripts/ci -p 'test_check_claim_authority_drift.py'
Ran 16 tests
OK
0 failures
0 errors
```

The checker was also run against the real local refs:

```text
python scripts/ci/check_claim_authority_drift.py
A=31 B=229 in_flight=4 baselined=34
CLAIM-AUTHORITY-DRIFT: PASS
```

The checker exited with code `0`.

## Test-fixture defects found and repaired

During local validation, four fixture or assertion defects were identified and corrected:

1. **Duplicated ref prefix:** creating a branch with `git branch refs/heads/X` introduced a duplicated `refs/heads/` prefix in the test fixture. The A-side fixture set consequently remained empty. The branch creation was corrected to use the appropriate branch name.
2. **Null empty ledger:** an empty YAML ledger represented as `claims:` parses as a null value. The fixture handling was corrected so this valid empty-ledger representation is handled as intended.
3. **Unchanged-content commit:** a fixture operation attempted `git commit` when the content had not changed, causing Git to reject the commit. The fixture was corrected to avoid committing unchanged content.
4. **Wrong schema assertion type:** the test expected the wrong type for `baseline_stale`. The assertion was corrected because `baseline_stale` is a list.

The reported 16-test result is from the suite after these corrections.

## Outstanding work and limits

The following items have not been completed or claimed:

- GitHub Actions CI has not yet run on the pushed pull request.
- Independent review has not been assigned or recorded.
- Owner acceptance has not been assigned or recorded.
- The new workflow check has not been established as a branch-protection required context.
- The recorded base SHA is the supplied starting base. The implementation branch is to be rebased onto the latest `main` before push; if the base changes, the executor will update the recorded value from the resulting repository state.
