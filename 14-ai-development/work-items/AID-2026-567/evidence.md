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

# Evidence — AID-2026-567

## 1. The hole, as measured on `main` before the change

`CLOSED-WORK-AUDIT` ran the real `origin/main` checker offline with an injected
fetcher (no network, no credential):

```
case LOOSENED-only   EXIT = 1   … 1 field(s) changed, 1 loosened, 0 tightened
case TIGHTENED-only  EXIT = 0   … 1 field(s) changed, 0 loosened, 1 tightened
```

`TIGHTENED=1 → exit 0`. The fuse protects one direction only.

## 2. Where the decision actually is

```
git log -S "return 1 if loosened else 0" --oneline origin/main \
  -- scripts/ci/check_protection_fingerprint.py
→ 2dc3d17e1 feat(gov): fingerprint the full branch-protection payload
```

No later commit touched the decision. The file is now 875 lines (`#1860`,
`5e6c7d0bb`, added the GraphQL fallback), and the decision has **two** call
sites:

```
849:                _, loosened, _ = compare(
850:                    baseline["fingerprint"], live_full, unverifiable
851:                )
852:            else:
853:                _, loosened, _ = compare(baseline["fingerprint"], live_full)
854:            return 1 if loosened else 0
```

Both discard `changed`. That is worse than the original state recorded in
`MERGE-TRAIN.md §11`, where only one site existed.

## 3. Why this was rebuilt rather than reopened

`CLOSED-WORK-AUDIT §10`:

```
git ls-remote --heads origin fpdrift/authority-convergence  → 96e379fb3
git merge-tree --write-tree origin/main <branch>            → rc=1 CONFLICT
    scripts/ci/check_protection_fingerprint.py
#1840 branch version of that file: 610 lines, fetch_graphql_payload: 0 hits
origin/main version:               875 lines, GraphQL fallback present
```

Resolving the conflict from the branch side deletes `main`'s GraphQL fallback.
Rebuild was the only correct path.

## 4. Precondition — baseline equals live

```
GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection
HTTP=200   required_status_checks.contexts = 23   strict = true

origin/main:scripts/ci/baselines/protection-fingerprint.json
fingerprint.contexts         = 23
summary_fingerprint.contexts = 22
```

Set difference on the 23 names: empty. Typed probe on the unmodified checker
with the real payload injected: `0 field(s) changed`, `EXIT=0`, on both the REST
and the GraphQL-fallback path.

## 5. The patch

```diff
@@ compare()
     print(
         f"PROTECTION FINGERPRINT: {changed} field(s) changed, "
         f"{loosened} loosened, {tightened} tightened"
     )
+    report_context_drift(recorded["contexts"], live["contexts"])
     return changed, loosened, tightened

+def report_context_drift(recorded: list[str], live: list[str]) -> None:
+    ...prints PROTECTION_CONTEXT_DRIFT / ONLY_BASE / ONLY_LIVE / BASE_COUNT /
+       LIVE_COUNT / RESULT: FAIL; returns early when the sets are equal...

@@ main() / full endpoint
-                _, loosened, _ = compare(
-                    baseline["fingerprint"], live_full, unverifiable
-                )
+                changed, _, _ = compare(
+                    baseline["fingerprint"], live_full, unverifiable
+                )
             else:
-                _, loosened, _ = compare(baseline["fingerprint"], live_full)
-            return 1 if loosened else 0
+                changed, _, _ = compare(baseline["fingerprint"], live_full)
+            # Any difference from the recorded baseline is unauthorized here:
+            # authorization means the baseline was updated in the same merged PR.
+            return 1 if changed else 0
```

## 6. Verification

See `session-evidence.md §4` for the verbatim output. Summary:

| Case | Before | After |
|---|---|---|
| `TIGHTENED` only | exit 0 | **exit 1** |
| `LOOSENED` only | exit 1 | exit 1 |
| `CHANGED = 0` (real baseline vs real live) | exit 0 | exit 0 |
| one added context | exit 0 | **exit 1** + drift block |

`python -m unittest test_check_protection_fingerprint` → 75 tests, `OK`.

## 7. Claim allocation history (recorded, not hidden)

The work item id moved three times before the claim succeeded. Every move is
committed, so the trail is readable:

| Step | Id | Outcome |
|---|---|---|
| first registration | `AID-2026-562` | `CLAIM REFUSED: AID-2026-562 is already held by A` — a parallel package claimed it between registration and the claim call |
| second | `AID-2026-565` | A ref exists but `belongs to pull request None`; claimed by another package without a PR binding |
| third | `AID-2026-567` | `CLAIMED AID-2026-567; A authority; B projection updated` |

Two failures were infrastructure, not policy: the REST core quota hit
`X-RateLimit-Remaining: 0` twice (the claim tool's first call is `GET /user`, so
it exits 2 before allocating), and one attempt died on
`http.client.IncompleteRead` while reading the recursive base tree. The
`IncompleteRead` attempt left no A ref behind (verified: `refs/heads/aid-claims/AID-2026-566`
does not exist), so no id was burned by it.

## 8. What this does not do
- It does not change branch protection, required contexts, the workflow, or the
  baseline JSON.
- It does not make `Protection fingerprint` a required check; that stays blocked
  on the credential 403 repair and the `pull_request`/`merge_group` wiring.
- It does not correct the stale "case4 已修" sentence in `MERGE-TRAIN.md §11`
  (`§13` already corrects it); that is a bookkeeping change.
