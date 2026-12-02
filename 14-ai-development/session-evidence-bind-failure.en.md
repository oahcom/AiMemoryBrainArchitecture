---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-12-02"
      last_verification_note: "The failing step's stderr text was read from the job log of GitHub Actions run 46857498518; line numbers come from an origin/main 5958ff0382 worktree; check run conclusions and output.summary come from the GitHub REST API. Every figure was measured in this session; nothing is carried over from another session."
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope_keywords:
      - session-evidence
      - check-run-binding
      - ci-diagnosis
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Diagnosis: the Session Evidence input-binding step fails on every PR (M20-EVIDENCE-BIND)

**Status:** CANDIDATE
**Base:** `oahcom/AiMemoryBrainArchitecture` `origin/main@5958ff0382` (2026-12-02 19:04 +0800)
**Subject:** the `Bind Session Evidence input to Check Run` step inside the `validate` job of `.github/workflows/session-evidence.yml`
**Blast radius:** PR #2236 / #2240 / #2241 / #2242 / #2245 — the same job fails on all of them
**Method:** read-only audit plus a local worktree reproduction; `.github/` and every script were left untouched

---

## 0. One-line conclusion

This is not a permissions problem and not a PR-body problem. When reading the current job's Check Run, `scripts/ci/bind_session_evidence_input.py` treats GitHub's `output.summary = null` as an illegal type and raises `BindingError` — and that field is **necessarily null** before the marker is PATCHed in. The step therefore cannot turn green on any PR, regardless of content.

---

## 1. The actual error text (not an inference)

Failing run: `46857498518` / job `143377750125` (PR #2245, head `8eeb5543c033`, event `pull_request`, attempt 1).

Token permissions for that job, verbatim from the log header:

```
##[group]GITHUB_TOKEN Permissions
Checks: write
Contents: read
Issues: read
Metadata: read
PullRequests: read
##[endgroup]
```

Step conclusions:

| # | Step | Conclusion |
|---|---|---|
| 5 | `Validate session evidence` | failure (that PR body is itself invalid; unrelated to this diagnosis) |
| 6 | `Bind the verdict to the body it judged` | success (the capture snapshot was written) |
| 7 | `Ensure job summary contains a verdict` | success |
| 8 | `Bind Session Evidence input to Check Run` | failure |

Verbatim stderr of the failing step:

```
Session Evidence input binding: Check Run output.summary is not a string
##[error]Process completed with exit code 1.
```

That message can only be raised at one place in the script (`scripts/ci/bind_session_evidence_input.py:262`). Reaching that line means two API rounds already succeeded (`/actions/runs/{id}/attempts/{n}/jobs` and `/commits/{sha}/check-runs`). Therefore:

- it is not a 403, not rate limiting, not "check run not found";
- it is not caused by the missing `actions: read` — that failure would stop at L207 with `GitHub API GET failed: HTTP Error 403`.

---

## 2. Code path and the exact failing branch

`scripts/ci/bind_session_evidence_input.py` (382 lines):

| Lines | Purpose | Result in this run |
|---|---|---|
| L198-217 | list the current attempt's jobs, find the single `name == "Session Evidence"` job, parse `check_run_url` | success |
| L236-257 | fetch check runs with `check_name=Session Evidence`, match uniquely on id+name+head_sha | success |
| **L258-263** | read `output.summary` and enforce `isinstance(str)` | **the failure** |
| L266-274 | PATCH the check run with `AI-GATE-INPUT-SHA256: <digest>` | never ran |
| L300-313 | poll the summary 6 × 2s to confirm the marker | never ran |
| L316-363 | `finalize`: read snapshot → find check run → idempotence → PATCH → verify → recompute PR-body digest | exited at step 2 |

The failing code:

```python
output = found[0].get("output")
if not isinstance(output, dict):
    raise BindingError("Check Run output is invalid")
summary = output.get("summary", "")
if not isinstance(summary, str):
    raise BindingError("Check Run output.summary is not a string")
```

`dict.get(key, default)` returns the default only when the key is **absent**. For an Actions job check run whose summary has never been PATCHed, GitHub returns `{"summary": null}`, so `summary is None` and `isinstance(None, str)` is False — a deterministic raise.

Corroboration: the ten reruns on PR #2245's head produced ten `Session Evidence` check runs, and all ten have `output.summary` null / length 0.

---

## 3. Why the step is structurally incapable of being green

1. Neither the workflow-level `permissions` (L27-30) nor the `validate` job-level block (L113-117) declares `actions: read`; `checks: write` is present.
2. The step runs unconditionally (`if: always()`, L493-494).
3. On push / workflow_dispatch the step exits early inside the shell block (L506-510, `NOT_APPLICABLE`) and **never calls the script**; that is why `Session Evidence` is green on main (measured: success at `main@5958ff0382`) even though that run bound nothing.
4. On pull_request / merge_group the script always reaches L258-263, always reads `summary = null`, and always fails.
5. Timeline: the finalize step and `checks: write` arrived in `d7fa32c04d` (2026-12-01, PR #2082); `4ea14b1938` (2026-12-02 13:07 +0800, PR #2160) restored the pull_request/merge_group triggers and added the push early-exit branch to finalize. `git log -S 'actions: read'` on this workflow returns nothing — the file never declared it. Once the triggers were restored, every PR went red immediately (#2150 05:12Z, #2200 06:24Z, #2236 09:24Z, #2245 ten runs from 10:07Z).

Conclusion: this is not "some PR's flake". Under the real API response shape the script cannot succeed; any pull_request event turns it red.

---

## 4. Permissions: `actions: read` is missing, but it is not the root cause

- Workflow level (L27-30): `contents: read` / `pull-requests: read` / `issues: read`.
- `validate` job level (L113-117): `contents: read` / `pull-requests: read` / `issues: read` / `checks: write` (a job-level block **replaces** the workflow-level one; it does not merge).
- The log's `GITHUB_TOKEN Permissions` matches: no Actions read.
- Yet the jobs listing returned 200 in this run (otherwise the error would read `HTTP Error 403`). Adding `actions: read` is therefore a no-op for this failure.

It is a defence-in-depth gap, not the root cause. Shipping it as "the fix" produces a fix that leaves CI red.

---

## 5. Three candidate fixes, cheapest first

### Fix A — grant `actions: read`

- Where: `.github/workflows/session-evidence.yml` L113-117, one added line.
- Cost: 1 file, 1 line; no script change.
- Effect on the current error: **none** (no-op). Both GETs already succeeded; the failure is a local type check.
- Value: removes future 403 risk if the jobs API tightens, and aligns the permission surface with the sibling workflow `bilingual-docs.yml` L15-19.

### Fix B — downgrade the step

- B1 `continue-on-error: true` (one line at L493): the red step no longer fails the job; `Session Evidence` turns green.
- B2 move binding out of the required context: the required context is the job name `Session Evidence`, not the step, so this requires restructuring the job or the ruleset.
- B3 split into its own workflow: at least two workflow files, new triggers, required-check reconfiguration, and cross-workflow ordering validation.

Effect on the current error: B1 only changes how the error propagates and binds nothing; B2/B3 still fail if the script is unfixed — they merely stop blocking merges.

### Fix C — fix the script

- C1 (mandatory): normalise null at L258-263:

  ```python
  output = found[0].get("output")
  if not isinstance(output, dict):
      output = {}
  summary = output.get("summary")
  if summary is None:
      summary = ""
  if not isinstance(summary, str):
      raise BindingError("Check Run output.summary is not a string")
  ```

  This matches the sibling implementation already in `bind_gov_doc_001_input.py` L413-421. Add fixtures for `summary=null`, `output=null`, and a missing `output`, while `summary=123` and `summary=[]` must still fail.
- C2: add bounded exponential backoff for 403/429 in `request()` (L170-196), mirroring `bind_gov_doc_001_input.py` L30 and L281-311. No direct effect here; robustness only.
- C3: drop the server-side `check_name` filter (L236-240) in favour of fetching everything, following `Link` pagination, and filtering locally on head_sha+name. Also not the root cause; the sibling script made exactly this change in `6ab7210d17` (PR #2241, 2026-12-02 17:56) because "some GitHub token types/permission configurations return 403 for that query parameter".

Cost ordering: A (1 line) < C1 (~5 lines + 3 fixtures) < C2/C3 (~30-60 lines each + fixture sets) < B2/B3 (multiple files + gate reconfiguration).

---

## 6. Masking risk per fix

| Fix | Masking risk | Verdict |
|---|---|---|
| A permissions | Low. It invites the belief that "adding the permission will turn it green"; it will not, so the belief is exposed quickly | Acceptable, never as the sole fix |
| B1 `continue-on-error` | **High.** The job goes green while the marker is never written; the #1074 "old green dies when the body changes" protection silently disappears and nobody notices | Not acceptable as a landing state |
| B2/B3 split/move | Medium-high. Once binding is asynchronous, a PR can enter merge judgement while validation is green and binding is unfinished — the required check's synchronous meaning is broken | Only with an independent compensating mechanism |
| C1 null normalisation | Low. Writing `str(output.get("summary") or "")` would also swallow `0`, `False` and `[]`, widening the accepted type set and hiding genuine API anomalies | Use an explicit `is None` branch |
| C2 retries | Medium. Retries can hide permission misconfiguration or quota exhaustion; a hard cap with failure on exhaustion is mandatory, and a 403/429 must never be converted into success | Acceptable |
| C3 local filtering | Medium. Turning "multiple matches" into "take the newest / largest id" would bind a historical attempt's check run, then PATCH and verify would both "succeed" while the binding is void | Must stay fail-closed; the only valid identity anchor remains the current attempt's `check_run_url` from the jobs API |

---

## 7. Recommendation

**Minimum sufficient fix = C1 (root cause) plus three null-shaped fixtures.** **C2/C3 and `actions: read` may ride in the same PR as hardening, but the commit message must separate "root cause fix" from "resilience hardening".**

Explicitly rejected: `continue-on-error`, moving binding out of the required context, and "take the newest" for multiple matches.

Acceptance (all required):

1. Unit: `summary=null`, `output=null`, and a missing `output` no longer raise a type error; `summary=123` still fails.
2. Real PR: `Session Evidence` is green **and** the check run summary on that head contains `AI-GATE-INPUT-SHA256: <64 hex>`, equal to the SHA-256 of the current PR body.
3. Body change: edit the PR body without changing the head; after a rerun the marker must carry the new body's digest, and the old digest must no longer represent the new body.
4. Rerun attempts: rerun the same head at least twice; the marker must land on the current attempt's check run and must not overwrite a historical one.

---

## 8. Open items / must be measured

- Whether `PATCH /check-runs/{id}` is fully permitted by `checks: write` on a check run created by an Actions job: existing evidence only proves GET works; PATCH has never executed. **Must be measured.**
- Whether the 6 × 2s verify window covers post-PATCH read-after-write latency. **Must be measured** (record visibility at 0/2/4/8/12s).
- The complete `merge_group` path (`HEAD_SHA` semantics, members manifest, check run matching). **Must be measured.**
- `Ensure job summary contains a verdict` (#7) writes the job summary, not the Checks API `output.summary`. Measurement already shows a job summary with a verdict does not make `output.summary` non-null; they are different data sources, so C1 must handle null on its own.

---

## 9. Evidence index (reproducible)

| Evidence | How it was obtained |
|---|---|
| Verbatim stderr of the failing step | `GET /repos/oahcom/AiMemoryBrainArchitecture/actions/runs/46857498518/logs` (`2_Session Evidence.txt` inside the zip) |
| Token permission list | Same log, the `GITHUB_TOKEN Permissions` group at the top |
| Ten reruns all failure, all `output.summary` null | `GET /repos/.../commits/8eeb5543c033/check-runs?check_name=Session%20Evidence` |
| Same check on main is success | `GET /repos/.../commits/5958ff0382/check-runs` |
| Permission blocks and step definition | `.github/workflows/session-evidence.yml` L27-30, L109-117, L493-511 |
| Failing branch and call chain | `scripts/ci/bind_session_evidence_input.py` L198-263, L266-313 |
| Introduction timeline | `git log -- .github/workflows/session-evidence.yml scripts/ci/bind_session_evidence_input.py` |
| Prior fix in the sibling script | `git show 6ab7210d17 -- .github/workflows/bilingual-docs.yml scripts/ci/bind_gov_doc_001_input.py` |
