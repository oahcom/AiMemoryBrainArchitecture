---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Executed prompt snapshot

One request produced this work item. Its binding constraints:

- `rt-gates` is still red on `main` after `#2483` merged, which had installed
  the pinned pytest runner but nothing else. Read the current failure before
  changing anything.
- Observed on `main` at `ca5d965a91`, run `47053100228`, job `144069809685`:

  ```text
  RT SUMMARY: passed=9 failed=0 not_runnable=0 path_missing=0 registered_pending=11
  ERRORS
  1. E_BASELINE_STALE: RT-02 ...
  2. E_BASELINE_STALE: RT-05 ...
  3. E_BASELINE_STALE: RT-07 ...
  4. E_BASELINE_STALE: RT-15 ...
  5. E_BASELINE_STALE: RT-19 ...
  6. E_BASELINE_STALE: RT-20 ...
  ```

  Every remaining red is a stale `registered_pending` entry: those RT items now
  PASS, and the checker's shrink-only rule makes a stale entry an error.
- Fix: delete exactly those six entries from `scripts/ci/rt_gates.json`. Add
  nothing. Do not touch any assertion, `scripts/ci/check_rt_gates.py`, any
  `continue-on-error`, or any other job.
- Also observed while auditing `#2483`: `RT-19` reported FAILED on a pull
  request head while passing on `main`, because
  `scripts/ci/test_rt_19_crate_layering.py` reads the base branch with
  `git show origin/main:<path>` and the `rt-gates` job's default checkout is
  shallow. Give that job's checkout `fetch-depth: 0` so the same job stops
  producing a false red on pull requests.
- Verification: `python -X utf8 scripts/ci/check_rt_gates.py --run` exits 0 with
  no stale-entry error; the workflow still parses; `cargo fmt --all -- --check`
  exits 0.
- Delivery: register the work as an AID with a create-only claim, push only
  this branch, open one pull request, and squash-merge it once the required
  checks are green.
