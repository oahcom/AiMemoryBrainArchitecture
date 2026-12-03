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

One request produced this work item. Its binding constraints, verbatim:

- Repository `oahcom/AiMemoryBrainArchitecture`, worktree `D:\code\_aimb_py2`.
- Goal: make `rt-gates` on `main` green. Deduplicate first; act only if nobody
  else is doing it.
- Deduplication: list every open pull request and inspect
  `.github/workflows/arch-gates.yml` in each one via
  `GET /pulls/<n>/files`. If an open pull request already adds a `pytest`
  install step to that file, do not open another one: advance that pull
  request to merge instead. Pay particular attention to `#2450`
  (`feat/rt-harness`) and to `#2445` / `#2455` if they exist.
- `main` failure text:

  ```text
  FAIL: test_real_passing_test_is_passed (test_check_rt_gates.RunReportTest...)
  AssertionError: 'FAILED' != 'PASSED'   scripts/ci/test_check_rt_gates.py:471
  ```

- Root cause: the `rt-gates` job installs the Rust toolchain but not `pytest`,
  while that test shells out to `sys.executable -m pytest` to grade a
  generated test case.
- Fix: inside the `rt-gates` job, before the self-tests run, add

  ```yaml
        - name: Install pytest for rt-gates self-tests
          run: python -m pip install --quiet --disable-pip-version-check pytest==8.3.5
  ```

  The version is not chosen freely: it must match the version already pinned
  in `.github/workflows/gates.yml`, verified with
  `Select-String -Path .github\workflows\gates.yml -Pattern "pytest"`.
- Boundary: no assertion may be changed, `scripts/ci/check_rt_gates.py` may not
  be touched, no `continue-on-error` may be added, and no other job may be
  changed.
- Verification: the YAML must parse; a clean virtual environment without
  `pytest` must reproduce `'FAILED' != 'PASSED'` from
  `python -X utf8 scripts\ci\test_check_rt_gates.py`, and the same command must
  exit 0 after installing the pinned `pytest`; `cargo fmt --all -- --check`
  must exit 0.
- Delivery: register the work as an AID with a create-only claim, push only
  `lane-ci/rt-pytest2`, open one pull request, and squash-merge it once the
  required checks are green.
- Acceptance: after the merge, the next `rt-gates` run on `main` must report
  `conclusion=success`, and its run id must be recorded.
