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

- The required check `rt-gates` fails on `main`. Reproduce it before changing
  anything: `python -X utf8 scripts/ci/check_rt_gates.py`.
- Fix only that red. Open exactly one pull request from the branch
  `lane-rt/gate-baseline`. Touch no other pull request and no other branch.
- A `PATH_MISSING` gate must never be reported as `PASS`. Two things must stay
  distinct:
  - an approved plan item that is not implemented yet may be *registered*
    explicitly, and every registration must carry `path`, `reason`,
    `owner_track` (the RT id) and `expires_on` (a hard expiry date);
  - a gate that is not registered and is missing must still fail with exit 5.
- A registered entry whose `expires_on` has passed must fail. No silent
  renewal.
- A registered entry whose gate now passes must fail: the baseline is
  shrink-only, and a stale entry hides that the work is done.
- Only additions are allowed. No existing baseline entry may be deleted and no
  exit-code semantic may be changed.
- Two tests are required: a registered, unexpired entry yields exit 0; a
  registered, expired entry yields a non-zero exit.
- Verification: `python -X utf8 scripts/ci/check_rt_gates.py` exits 0, the
  checker's own tests are green, and `cargo fmt --all -- --check` exits 0.
- Record the work as an AID (four pieces plus a create-only claim), push only
  `lane-rt/gate-baseline`, and open one pull request.
