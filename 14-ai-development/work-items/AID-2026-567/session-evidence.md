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

# Session evidence — AID-2026-567

## 1. What this session did

Rebuilt the withdrawn `#1840` judgment change on top of the current `main`
(`038d9ea500`, merged to `42a488f636`), as `MERGE-TRAIN.md §13/§14 R1` and
`CLOSED-WORK-AUDIT.md §11 R1` require. `#1840` was **not** reopened: its branch
is the pre-GraphQL 610-line version and `git merge-tree` conflicts on the very
file being repaired, so resolving from the branch side would delete `main`'s
GraphQL fallback.

The whole task was executed mechanically from the prompt in `prompt-v1.md`
delivered by the owner session. No design decision was taken in this session
beyond choosing to port `report_context_drift` together with the two call-site
edits, because two of the ported tests assert on its output.

## 2. Precondition — the baseline must equal the live payload

Both reads were taken on 2026-12-01 before any edit:

```
GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection
HTTP=200   required_status_checks.contexts = 23   strict = true

origin/main:scripts/ci/baselines/protection-fingerprint.json
fingerprint.contexts          = 23
summary_fingerprint.contexts  = 22      (summary mode always exits 2; not a gate)
```

The 23 names are identical on both sides. `summary_fingerprint` lagging by one
name (`Merge group payload dependencies`) is invisible to the decision, because
the summary endpoint returns `2` (INCOMPLETE) regardless.

A typed probe ran the **unmodified** `origin/main` checker with the real payload
injected — no network, no credential — and printed
`0 field(s) changed, 0 loosened, 0 tightened`, `EXIT=0` on both the REST path and
the GraphQL-fallback path. That is the evidence that tightening cannot redden
`main` at merge time.

## 3. What changed

`scripts/ci/check_protection_fingerprint.py`

- `main()`: both full-endpoint call sites now bind `changed`
  (`changed, _, _ = compare(...)`), and the decision is
  `return 1 if changed else 0`. Line 849 is the GraphQL branch, line 853 the
  REST branch; the original `#1840` patch had only the REST branch because the
  fallback did not exist then.
- `compare()`: unchanged classification; it now calls `report_context_drift()`
  before returning, so the drift that caused a failure names the contexts.
- New `report_context_drift()`: prints `PROTECTION_CONTEXT_DRIFT`, `ONLY_BASE`,
  `ONLY_LIVE`, `BASE_COUNT`, `LIVE_COUNT`, `RESULT: FAIL`. Print-only.

`scripts/ci/test_check_protection_fingerprint.py`: the seven tests from `#1840`,
verbatim, same insertion point.

Nothing else. `classify_*`, the GraphQL fallback, `fetch_*`, `--write`, and the
summary/degraded `exit 2` contract are byte-identical to `main`.

## 4. Verification output (verbatim, from the run)

```
python -m unittest test_check_protection_fingerprint
Ran 75 tests in 0.067s
OK
```

```
case TIGHTENED-only   EXIT = 1   (expect 1) OK
    FIELD required_signatures: recorded=false live=true DIRECTION=TIGHTENED
    NOTICE: required_signatures tightened; review and synchronize the fingerprint baseline.
    PROTECTION FINGERPRINT: 1 field(s) changed, 0 loosened, 1 tightened

case LOOSENED-only    EXIT = 1   (expect 1) OK
    FIELD strict: recorded=true live=false DIRECTION=LOOSENED
    PROTECTION FINGERPRINT: 1 field(s) changed, 1 loosened, 0 tightened

case CHANGED=0(real)  EXIT = 0   (expect 0) OK
    PROTECTION FINGERPRINT: 0 field(s) changed, 0 loosened, 0 tightened

case TIGHT-ctx-only   EXIT = 1   (expect 1) OK
    FIELD contexts: … DIRECTION=TIGHTENED
    PROTECTION FINGERPRINT: 1 field(s) changed, 0 loosened, 1 tightened
    PROTECTION_CONTEXT_DRIFT
    ONLY_BASE:
    ONLY_LIVE:
      - New required check
    BASE_COUNT: 23
    LIVE_COUNT: 24
    RESULT: FAIL
```

Before the change the same TIGHTENED-only input printed `EXIT=0`; that is the
hole this PR closes.

## 5. Limits of this evidence

- CI has not been run. Every conclusion above is local, offline, and reproduced
  with an injected fetcher.
- `Protection fingerprint` is declared but not platform-required, so merging
  this PR does not by itself arm the ratchet on `main` pushes.
- The exit criterion is now strict in the other direction too: any legitimate
  branch-protection change must land together with its baseline in the same PR.
  That is the intended invariant, not a defect.
