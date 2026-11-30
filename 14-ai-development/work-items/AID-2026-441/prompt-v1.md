# AID-2026-441 — Pass candidate identity to the Work-item claim uniqueness gate

## Task

Repair the workflow integration for `scripts/ci/check_work_item_uniqueness.py` so the `work-item-uniqueness` job supplies the candidate pull request identity and authoritative claim-ledger reference when checking a pull request or merge-group candidate.

The checker already supports `--pull-request` and `--repository`, and its own-claim exemption depends on those identity arguments. The workflow currently invokes it without them. As a result, the checker cannot recognize the candidate PR's own valid claim and can report that PR's AID as an existing conflicting claim.

## Repository and baseline

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `main`
- Base commit: `e7ecf40dc41850ddec3a853d6a32f17e93056e4a`
- Tracking Issue: #1702
- Work Item: AID-2026-441
- Implementation branch: `fix/work-item-uniqueness-claim-identity-20261130`

## Observed failure

On PR #1733, the `Work-item claim uniqueness` job reported:

```text
VIOLATION: AID-2026-439 is already CLAIMED in the claim ledger by pull request 1733 (oahcom/AiMemoryBrainArchitecture)
WORK-ITEM UNIQUENESS: VIOLATION
```

The measured job was a `pull_request` run. Its executed checker invocation was:

```bash
python3 scripts/ci/check_work_item_uniqueness.py \
  --base "$base" \
  --head "$head" \
  --registry-ref refs/remotes/origin/work-item-claims \
  --remote origin
```

The invocation omitted both `--pull-request` and `--repository`.

The checker has an own-claim exemption that requires the candidate pull request number and repository identity. The workflow omission prevents that exemption from identifying the candidate's own claim. This is a workflow wiring defect; the observed failure does not establish that the checker’s own-claim comparison is defective.

## Required changes

### A. Workflow

Modify `.github/workflows/document-management.yml`, replacing the complete `work-item-uniqueness` job with the supplied corrected job definition.

The corrected job must:

1. Fetch the authoritative `work-item-claims` ledger into `refs/remotes/origin/work-item-claims` before invoking the checker.
2. Preserve the existing base/head candidate selection for each event.
3. Define a shared `run_checker` helper that supplies the supported CLI options:

```bash
python3 scripts/ci/check_work_item_uniqueness.py \
  --base "$base" \
  --head "$head" \
  --registry-ref refs/remotes/origin/work-item-claims \
  --pull-request "$pull_request" \
  --repository "$repository"
```
4. For `pull_request`, pass the event's actual PR number and repository identity.
5. For `merge_group`, resolve the candidate PR identity using the workflow's implemented head-ref lookup. Require exactly one open candidate PR. If identity cannot be resolved or multiple candidate PRs are returned, fail closed as `INCOMPLETE`; do not invoke the checker with guessed identity.
6. For `push`, retain the tree-level uniqueness check without inventing a pull-request identity or claiming an own-claim exemption.
7. Preserve the existing workflow triggers, job identity, and unrelated checks.

### B. Regression tests

Modify `scripts/ci/test_work_item_uniqueness.py`.

Add tests that establish:

- The `work-item-uniqueness` workflow job fetches the authoritative claim ledger.
- The pull-request path supplies `PR_NUMBER` and `REPOSITORY` to the checker.
- The checker invocation includes the registry reference and remote.
- The merge-group path refuses to proceed when candidate PR identity cannot be resolved.
- The merge-group path refuses to proceed when more than one candidate PR is returned.
- The push path remains a tree-level check and does not claim a PR identity.

The workflow extraction in the tests must isolate the complete job without matching the job's nested four-space-indented keys as a following job boundary. Use:

```python
job = workflow.split(marker, 1)[1]
next_job = re.search(r"\n  [a-z][a-z0-9-]*:\n", job)
if next_job is not None:
    job = job[: next_job.start()]
```

Use the same extraction rule in both added tests.

## Scope boundary

In scope:

- `.github/workflows/document-management.yml`
- `scripts/ci/test_work_item_uniqueness.py`
- AID-2026-441 work-item records

Out of scope:

- Changing the claim checker's own-claim semantics.
- Changing claim-ledger format or claim ownership policy.
- Changing claim creation or release behavior.
- Changing work-item uniqueness rules.
- Changing required contexts or branch protection.
- Changing unrelated workflow jobs.
- Weakening any fail-closed behavior.
- Treating unresolved or ambiguous merge-group identity as success.

## Acceptance criteria

1. The pull-request invocation passes the actual PR number and repository identity to the checker.
2. The authoritative claim ledger is fetched and passed to the checker.
3. The existing own-claim exemption can evaluate the candidate PR using the identity supplied by the workflow.
4. Merge-group identity resolution is explicit and fail-closed.
5. An unresolved or ambiguous merge-group candidate cannot be checked as though its identity were known.
6. Push events retain tree-level checking without a fabricated PR identity.
7. Regression tests cover the workflow arguments and identity-resolution failure cases.
8. Existing checker behavior and unrelated workflow behavior remain unchanged.
9. The work does not claim that a PR or merge-group run has passed unless an actual run provides that evidence.

## Verification reported by the applying operator

The applying operator reports:

- YAML parsing with `yaml.safe_load`: PASS.
- Parsed jobs: `document-management`, `work-item-uniqueness`.
- `work-item-uniqueness` steps: 4.
- `git diff --check`: clean.
- `python scripts/ci/test_work_item_uniqueness.py`: 30 tests, OK, exit code 0.

These are operator-reported local results. They are not a claim of successful CI, independent review, merge, or Owner acceptance.

## Deliverables

- Corrected `work-item-uniqueness` job in `.github/workflows/document-management.yml`.
- Workflow regression tests in `scripts/ci/test_work_item_uniqueness.py`.
- `14-ai-development/work-items/AID-2026-441/prompt-v1.md`.
- `14-ai-development/work-items/AID-2026-441/session-evidence.md`.
- `14-ai-development/work-items/AID-2026-441/manifest.yaml`.
- An AID-2026-441 row in `14-ai-development/work-items/INDEX.md`.

## Attribution and authority

- Accountable owner: `USER-PRINCIPAL-DELEGATED`.
- Implementation application: coordinator, acting under the user's stated delegation.
- Implementing AI session identifier: `NOT_RECORDED`.
- Independent reviewer: `NOT_ASSIGNED`.
- Acceptance authority: `NOT_ASSIGNED`.

The claim for AID-2026-441 was reported by the operator as successfully created through `scripts/ci/claim_work_item_id.py claim`. The recorded claim identifies Issue #1702 and the implementation branch above. Its claim commit is `575287bb67b5af7ff9f7d20479e67743b4a4f799`.
