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
        - "14-ai-development/work-items/AID-2026-451/manifest.yaml"
        - "#1782"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "本记录中的 API 响应、上下文差分、测试和离线及在线验证结果来自实施工作树提供的实测事实；GitHub Actions CI 未运行，独立评审和 Owner 验收未取得。"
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
    canonical_scope: "本文件记录 AID-2026-451 的 required-context 漂移缺陷、设计判据、API 响应形状修正、实测快照差分和本地验证结果。"
    canonical_scope_id: "ai-development/aid-2026-444-required-context-drift-evidence"
    canonical_scope_keywords:
      - "AID-2026-451"
      - "required-context"
      - "drift"
      - "snapshot"
      - "verification"
      - "API-fallback"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

# Evidence — AID-2026-451

## 1. Problem statement

The main-branch required status-check context set was maintained through three manually synchronized representations:

1. `scripts/ci/config/main-required-contexts.json`, the effective observational inventory consumed by `check_red_required_merges.py`.
2. The fenced declaration following the `<!-- declared-check-contexts -->` marker in `14-ai-development/PR-GOVERNANCE-001.md`.
3. Job-name strings distributed across GitHub Actions workflow files.

There was no independent detector ensuring that the platform-required context set, the JSON snapshot, and the governance declaration remained aligned.

On 2026-11-29, `Session identity preflight` was added to the platform-required set, but the snapshot and declaration were not synchronized. PR #1666 consequently encountered two related failures:

- `Repository hygiene` reported `DECLARED CHECK CONTEXTS: VIOLATION`.
- The required `Session identity preflight` context was missing from the relevant declaration and repository inventory.

The defect was not merely a stale inventory. It was the absence of an independent check connecting the platform's actual required-context set to the repository-maintained representations.

## 2. Existing checker boundary

The existing `scripts/check_declared_check_contexts.py` performs an inclusion check:

`required ⊆ declared ⊆ produced`

Its responsibilities are:

- Obtain the platform-required contexts through the existing branch-summary API path.
- Parse the governance declaration.
- Parse workflow job IDs and job names to determine produced contexts.
- Check the required-to-declared-to-produced inclusion relationship.

It does not:

- Read `scripts/ci/config/main-required-contexts.json`.
- Compare the platform-required set against the JSON snapshot.
- Provide an offline mode for snapshot-to-declaration validation.
- Run as an independent required-context drift workflow.

It runs through `Repository hygiene`.

The new `scripts/ci/check_required_context_drift.py` deliberately does not duplicate workflow parsing or rewrite the existing API client. Its additional responsibilities are:

- `required ↔ snapshot`: strict set equality.
- `snapshot ⊆ declared`: declaration coverage.
- Offline snapshot-to-declaration validation.
- Independent CI scheduling on both `pull_request` and `merge_group`.

The two detectors therefore enforce complementary relationships rather than duplicate the same check.

## 3. Platform observation and actual drift

At approximately 2026-11-30T08:39:00Z, the implementation operator observed the response from:

`GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection`

The request returned HTTP 200. The response's top-level `required_status_checks.contexts` contained 19 entries.

The pre-update repository snapshot contained 16 entries.

The three entries present in the platform-required set but absent from the old snapshot were:

- `Session identity ratchet`
- `Work-item claim uniqueness`
- `Session identity preflight`

The governance declaration contained 20 entries. Its additional `Protection fingerprint` entry was a documented declaration-only registration, not a platform-required context.

The detector's intended comparison behavior is:

| Relationship | Required behavior |
|---|---|
| Platform required versus snapshot | Exact set equality |
| Required context absent from snapshot | `missing_from_snapshot` violation |
| Snapshot context absent from platform required set | `extra_in_snapshot` violation |
| Snapshot context absent from declaration | `missing_from_declaration` violation |
| Declaration context absent from snapshot | `declared_only` notice; not a violation |
| Duplicate declaration entries | Violation |

Before the snapshot update, the old 16-context inventory compared against the observed 19-context platform set produced three `missing_from_snapshot` findings and `VIOLATION` (exit 1).

This was the actual drift that the new detector was designed to detect.

## 4. Defect D1 — protection endpoint response shape

The initial implementation assumed that the protection endpoint returned:

`protection.required_status_checks.contexts`

The actual HTTP 200 response from:

`GET /repos/{repo}/branches/{branch}/protection`

places the required-check object directly at the top level:

`required_status_checks.contexts`

The initial parser consequently reported:

`incomplete: Protection endpoint does not contain protection.required_status_checks.contexts`

and ended with:

`REQUIRED CONTEXT DRIFT: INCOMPLETE`

This was a parser defect, not evidence that the platform had no required contexts.

The parser was corrected to accept both API response shapes:

- Protection endpoint: top-level `required_status_checks.contexts`.
- Branch-summary endpoint: nested `protection.required_status_checks.contexts`.

The caller explicitly identifies the expected response shape. Successful source reporting remains:

- `source=protection`
- `source=branch-summary-fallback`

The regression suite added two tests:

- `test_protection_top_level_payload_shape`: verifies that a top-level protection payload can produce PASS and reports `source=protection`.
- `test_protection_null_required_status_checks_returns_incomplete`: verifies that a null top-level required-check object and a null nested fallback required-check object produce INCOMPLETE.

Missing, null, empty, or malformed context data is not interpreted as an empty set.

## 5. Defect D2 — actual 16-versus-19 snapshot drift

The platform observation contained 19 required contexts, while the existing effective inventory contained only 16.

The detector reported the three missing entries as `missing_from_snapshot` and returned VIOLATION.

The inventory was subsequently updated using the observed platform-returned order.

The updated effective inventory has:

- `effective_from`: `2026-11-30T00:00:00Z`
- `effective_until`: `null`
- 19 context entries.
- A source description recording the observation at `2026-11-30T08:39:00Z` for AID-2026-451.
- An explicit note preserving the distinction between an observational snapshot and an authoritative branch-protection or ruleset declaration.

`Protection fingerprint` was deliberately excluded because it existed only in the governance declaration and was not part of the platform-required set.

## 6. Fail-closed behavior

The detector distinguishes three outcomes:

| Outcome | Exit code | Meaning |
|---|---:|---|
| PASS | 0 | Available evidence was parsed and all applicable comparisons passed |
| VIOLATION | 1 | Evidence was complete, but one or more required comparisons failed |
| INCOMPLETE | 2 | Evidence could not be safely obtained or interpreted |

The online API path first attempts the protection endpoint. HTTP 401, 403, and 404 permit a branch-summary fallback.

If both API paths fail, the result is INCOMPLETE.

The implementation also fails closed for:

- HTTP 401, 403, 429, and 5xx failures that cannot be resolved through the permitted fallback.
- Network failures and timeouts.
- Non-JSON responses.
- Non-object API payloads.
- Missing, null, empty, or malformed required-context values.
- Missing or malformed snapshot files.
- Zero or multiple effective inventory entries.
- Missing or empty declaration blocks.
- Duplicate declaration entries.

The implementation does not add retries. Retry policy remains outside this synchronization detector.

Offline mode does not access the GitHub API. It validates the snapshot against the declaration and still distinguishes missing declaration coverage from declaration-only notices.

## 7. Local verification

The following results were supplied from the implementation worktree.

### 7.1 Unit tests

Command:

`python scripts/ci/test_check_required_context_drift.py`

Result:

```text
Ran 12 tests in 0.026s

OK
```

The suite uses `unittest`, temporary snapshot and declaration fixtures, injected API responses, and offline mode. It does not make network requests or mock `urllib`.

### 7.2 Offline verification

Command:

`python scripts/ci/check_required_context_drift.py --offline`

Result:

```text
declared_only=Protection fingerprint
REQUIRED CONTEXT DRIFT: PASS
```

Exit code: `0`.

### 7.3 Online verification with PAT

The protection endpoint returned HTTP 200.

Result:

```text
source=protection
REQUIRED CONTEXT DRIFT: PASS
```

Exit code: `0`.

### 7.4 Online verification without token

The protection endpoint returned HTTP 403.

The detector automatically used the branch-summary fallback.

Result:

```text
source=branch-summary-fallback
REQUIRED CONTEXT DRIFT: PASS
```

This confirms the fallback path against the observed repository configuration.

### 7.5 Pre-update drift reproduction

The old 16-context snapshot was compared with the observed 19-context platform set.

The detector reported:

```text
missing_from_snapshot: Session identity ratchet
missing_from_snapshot: Work-item claim uniqueness
missing_from_snapshot: Session identity preflight
REQUIRED CONTEXT DRIFT: VIOLATION
```

The three missing entries represent the observed discrepancy, not speculative findings.

## 8. Change boundary and outstanding acceptance

The implementation changes are limited to:

- `scripts/ci/check_required_context_drift.py`
- `scripts/ci/test_check_required_context_drift.py`
- `.github/workflows/required-context-drift.yml`
- `scripts/ci/config/main-required-contexts.json`
- The four work-item records and one `INDEX.md` entry.

This work does not:

- Modify GitHub branch protection or repository rulesets.
- Add `Required context drift` as a platform-required context.
- Modify `14-ai-development/PR-GOVERNANCE-001.md`.
- Modify `scripts/ci/check_repository_hygiene.py`.
- Modify `scripts/check_declared_check_contexts.py`.
- Modify any existing workflow.

The new workflow declares both `pull_request` and `merge_group` triggers. This avoids a missing check in merge-queue candidates caused by a workflow that listens only to pull-request events.

Outstanding items:

- GitHub Actions CI has not been run.
- Independent review has not been obtained.
- Owner acceptance has not been obtained.

Local test and API results do not establish GitHub Actions CI success, independent approval, Owner acceptance, or merge completion.
