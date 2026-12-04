---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-04"
      last_verification_note: null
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Session Evidence - AID-2026-924 / protection fingerprint required contexts

## Session role

Implementation session for work item `AID-2026-924` in repository `oahcom/AiMemoryBrainArchitecture`.

The session role was to reproduce the red `Protection fingerprint` context on `main`, decide
whether the two reported missing contexts exist in branch protection, and, only if they do, record
them in the committed baseline without touching the checker.

Tracking issue: `#2599`.

The implementing session identifier is not exposed by the platform to this lane; the manifest
records `implementing_ai_session: NOT_RECORDED` with `session_reference_status: NOT_RECORDED`
rather than inventing an identifier.

## Actual AI input

The task specified:

- Probe `GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection` first and stop with
  `INFRA_BLOCKED` if the credential cannot read it.
- Reproduce with the workflow's own arguments and report the exit code and the baseline path.
- Judge `crate-layering` and `rt-gates` separately: present in protection and absent from the
  snapshot means record them; absent from protection means report a missing required check and
  leave the snapshot alone.
- Do not change checker logic or thresholds, do not delete a context from the expected set, and do
  not use `continue-on-error` or a baseline suppression.
- Re-run after the fix and report the exit codes before and after.

## AI-visible output

1. `GET .../branches/main/protection` returned HTTP 200 with six contexts including `rt-gates` and
   `crate-layering`; `GET .../branches/main` reported the same six.
2. Pre-fix run, workflow arguments: exit 1 with
   `POLICY_VIOLATION: recorded contexts mismatch; missing=['crate-layering', 'rt-gates'], extra=[]`.
3. Pre-fix offline unit test step on unmodified `origin/main`: one failure,
   `AssertionError: 6 != 4` in `test_current_required_context_inventory_matches_full_baseline`.
4. Both sections of `scripts/ci/baselines/protection-fingerprint.json` were written through
   `write_baseline`, which reconciles the contexts against
   `scripts/ci/config/main-required-contexts.json` and across the two sections.
5. The stale `len(active) == 4` pin in the offline test became `6`, with a comment naming the cause.
6. Post-fix: checker exit 0; unit tests `Ran 95 tests ... OK`, exit 0.

## Verification performed

### `/protection` probe

```text
HTTP 200
required_status_checks.contexts = [
  "rust-workspace-test",
  "BMCP conformance suite (hard gate)",
  "GOV-DOC-001 structural checks",
  "Test reachability",
  "rt-gates",
  "crate-layering"
]
required_status_checks.strict = true
required_status_checks.checks = 6 entries
```

`GET /branches/main` summary: the same six contexts, `enforcement_level = everyone`,
`protection.enabled = true`.

### Pre-fix

```text
python scripts/ci/check_protection_fingerprint.py \
  --repo oahcom/AiMemoryBrainArchitecture --branch main \
  --required-contexts scripts/ci/config/main-required-contexts.json
exit 1
FIELD contexts: recorded=[4 contexts] live=[6 contexts] DIRECTION=TIGHTENED
POLICY_VIOLATION: recorded contexts mismatch; missing=['crate-layering', 'rt-gates'], extra=[]
```

```text
cd scripts/ci && python -m unittest test_check_protection_fingerprint
FAIL: test_current_required_context_inventory_matches_full_baseline
AssertionError: 6 != 4
```

### Post-fix

```text
python scripts/ci/check_protection_fingerprint.py ... (same arguments)
exit 0
PROTECTION FINGERPRINT: 1 field(s) changed, 0 loosened, 1 tightened
```

The single changed field in that run was `strict` (`recorded=false live=true`, TIGHTENED). It is
direction-safe and deliberately left out of this repair; the two contexts were already `UNCHANGED`.

### Re-read after merging origin/main

The platform state moved while this branch was open: a later
`GET .../branches/main/protection` returned `required_status_checks.strict = false` with the same
six contexts. Re-running the checker after merging `origin/main` (`48d6d0c4`) now reports
`PROTECTION FINGERPRINT: 0 field(s) changed, 0 loosened, 0 tightened`, exit 0. The baseline's
`strict: false` therefore matches the platform again and nothing about it was changed here.

```text
cd scripts/ci && python -m unittest test_check_protection_fingerprint
Ran 95 tests in 0.181s
OK
exit 0
```

### Changed files

| File | Diff |
|---|---:|
| `scripts/ci/baselines/protection-fingerprint.json` | +4 / -0 |
| `scripts/ci/test_check_protection_fingerprint.py` | +3 / -1 |
| `14-ai-development/work-items/AID-2026-924/*` | new |
| `14-ai-development/work-items/INDEX.md` | +1 row |

### Not touched

- `scripts/ci/check_protection_fingerprint.py` (no logic, threshold or exit-code change).
- `scripts/ci/config/main-required-contexts.json` (already six contexts on `main`).
- `.github/workflows/protection-fingerprint.yml`.
- Branch protection, rulesets and the required-context list itself.
