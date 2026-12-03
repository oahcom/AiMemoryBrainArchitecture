---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-03"
      last_verification_note: "Local measurements are coordinator-reported. The implementing platform session identifier was not supplied to this lane, and original platform-transmitted prompt bytes are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-998 Session Evidence

## Session role / use case

IMPLEMENTER 鈥?synchronize the recorded required-context set with the platform-observed set on
`main`, clearing `Protection fingerprint` and `Required context drift baseline` at
`fee7bfbdb9`. Both gates read the same platform observation and disagreed with it on one
context.

The implementing platform session identifier was not supplied to this lane; the manifest
records `implementing_ai_session: NOT_RECORDED` and `session_reference_status: NOT_RECORDED`.
No session identity is asserted here.

## Actual AI input

The task snapshot is recorded at `14-ai-development/work-items/AID-2026-998/prompt-v1.md`
(SHA-256 `d271cef167766742c1ba15f9d3904a5cf64a709c41ef918f84c8c2e3332ff965`, Git blob
`24ad933d781d149642af1301b98d11896cd94125`, 4218 bytes).

The authorized task, verbatim from that snapshot, was: fetch `origin/main`, read the **current**
failure text of the two checks through the Actions job log endpoint (following the 302 and
dropping the `Authorization` header), reproduce both locally with the exact workflow
arguments, decide between real bit drift, REST quota exhaustion, and a stale run, and open at
most one pull request. The adjudication rule given was: real drift is fixed from the live
observation with a from鈫抰o table and **no** relaxation of `REQUIRED_POLICY_BOOLEANS`; quota
exhaustion changes only the token usage path; a local exit 0 on both means no pull request.

## AI-visible output

- `scripts/ci/baselines/protection-fingerprint.json`: `fingerprint.contexts` and
  `summary_fingerprint.contexts` gain `Test reachability`.
- `scripts/ci/config/base-health-allowlist.yaml`: the `Test reachability` exemption entry is
  deleted, with the rationale retained in the header comment block. A required context may not
  be exempted, and the context is green on every main commit observed after #2436.
- `scripts/ci/test_check_protection_fingerprint.py`:
  `test_current_23_context_inventory_matches_full_baseline` becomes
  `test_current_required_context_inventory_matches_full_baseline` and pins 4 instead of 3.
- `REQUIRED_POLICY_BOOLEANS` is not touched. The required-context inventory and the section 7
  declaration are not touched either: #2550 already recorded the context in both.

## 1. Trigger

Two push-triggered gates were red on `main` at `fee7bfbdb9`:

| Check | Run job id | Verdict line |
| --- | --- | --- |
| `Protection fingerprint` | `144131934202` | `POLICY_VIOLATION: live contexts mismatch; missing=[], extra=['Test reachability']` |
| `Required context drift baseline` | `144131934884` | `UNDECLARED_BASELINE_DEBT: missing_from_snapshot: Test reachability` |

Both were reproduced locally with the exact workflow arguments before any edit:

```text
python -X utf8 scripts\ci\check_protection_fingerprint.py --repo oahcom/AiMemoryBrainArchitecture \
  --branch main --required-contexts scripts/ci/config/main-required-contexts.json   -> exit 1
  POLICY_VIOLATION: live contexts mismatch; missing=[], extra=['Test reachability']
python -X utf8 scripts\ci\check_required_context_drift.py --require-clean           -> exit 1
  missing_from_snapshot: Test reachability
  UNDECLARED_BASELINE_DEBT: missing_from_snapshot: Test reachability
```

The first local run without `--required-contexts` exited 0, which is why the flag matters: the
inventory argument is what turns the live/recorded comparison into a set equality.

## 1a. What #2550 already landed, and what it left

While this lane was working, #2550 merged the inventory and §7 declaration half of the same
drift: `scripts/ci/config/main-required-contexts.json` and `14-ai-development/PR-GOVERNANCE-001.md`
on `main` now name `Test reachability`. It did not touch the protection fingerprint baseline,
the base-health register, or the coherence test. The first pull request from this lane, #2575,
was closed as a duplicate of #2550 at `2026-12-03T10:44:54Z`, correctly: its inventory and
documentation hunks duplicated merged work.

Rebuilt on `origin/main` at `52022c361c`, the drift gate is green
(`REQUIRED CONTEXT DRIFT: PASS`) and the fingerprint gate is still red:

```text
python -X utf8 scripts\ci\check_protection_fingerprint.py ... --required-contexts ...  -> exit 1
  PROTECTION FINGERPRINT: 1 field(s) changed, 0 loosened, 1 tightened
  POLICY_VIOLATION: recorded contexts mismatch; missing=['Test reachability'], extra=[]
```

So this work item carries only the remaining half.

## 2. Classification

Real bit drift, one field, not quota. `GET /repos/.../branches/main/protection` returned
`required_status_checks.contexts` with four entries; every recorded copy held three. The fourth
context `Test reachability` is the standalone job added by #2436 (commit `0aac829172`, merged
`2026-12-03T04:24:04Z`) in `.github/workflows/repository-hygiene.yml`, which is scheduled on
`pull_request`, `merge_group` and pushes to `main`. It is a real, schedulable required context,
not a phantom: the platform tightened by one context and the records were not synchronized in
the same change.

The query path was not rate limited: `source=protection` in every local run, no `429`, no
`HTTP 403`, and no `DEGRADED:` line. The `github_api` 1s/4s/16s retry ladder and the GraphQL
fallback from #2375 were never reached, so no transport change is part of this work item.

## 3. from -> to

| File | Field | from | to |
| --- | --- | --- | --- |
| `scripts/ci/baselines/protection-fingerprint.json` | `fingerprint.contexts`, `summary_fingerprint.contexts` | 3 contexts | 4 contexts with `Test reachability` |
| `scripts/ci/config/base-health-allowlist.yaml` | entry `Test reachability` | active exemption | deleted, rationale kept in the header comment block |
| `scripts/ci/test_check_protection_fingerprint.py` | `test_current_23_context_inventory_matches_full_baseline` | asserts 3 | renamed `test_current_required_context_inventory_matches_full_baseline`, asserts 4 |

`REQUIRED_POLICY_BOOLEANS` is untouched: `strict` stays out of it and `enforce_admins: true`
remains the only required boolean. No invariant was loosened.

The exemption is deleted rather than reworded because the register's own rules forbid two
things at once here: exempting a required context (which would exempt the gate itself) and
keeping an entry whose context is green.

## 4. Verification

On this branch, rebuilt from `origin/main` at `52022c361c`:

```text
python -X utf8 scripts\ci\check_protection_fingerprint.py --repo oahcom/AiMemoryBrainArchitecture \
  --branch main --required-contexts scripts/ci/config/main-required-contexts.json   -> exit 0
  PROTECTION FINGERPRINT: 0 field(s) changed, 0 loosened, 0 tightened
python -X utf8 scripts\ci\check_required_context_drift.py --require-clean           -> exit 0
  REQUIRED CONTEXT DRIFT: PASS
python -X utf8 scripts\check_document_management.py --require-changed origin/main   -> exit 0
  PASS (incremental): no GOV-DOC-002 violations
```

Self-tests:

```text
scripts/ci python -m unittest test_check_protection_fingerprint   -> 85 tests, OK
scripts/ci python -m unittest test_check_base_branch_health       -> 29 tests, OK
scripts/ci python -m unittest test_check_required_context_drift   -> 45 tests, OK
```

`cargo fmt --all -- --check` exits 0; this work item touches no Rust file.
