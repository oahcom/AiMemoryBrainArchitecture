---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-448/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Evidence authoring record. The new PR Head, secret rotation, CI, independent review, merge and Owner acceptance are not yet verified."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-448"
      - "Protection fingerprint"
      - "Branch protection baseline synchronization"
      - "Authorized full-mode workflow verification"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Evidence — AID-2026-448

## 1. Work item and change identity

- Work item: `AID-2026-448`
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `main`
- Base commit: `f21a82040d7162fa4acf20d4343ce0565a41c7cd`
- Implementation branch: `fix/2026-11-30-protection-fingerprint-baseline-sync`
- Implementation commit: `dc9e550c4e178b5677b62170e661be91d7c643ce`
- Pull request: [#1795](https://github.com/oahcom/AiMemoryBrainArchitecture/pull/1795)
- PR base: `main`
- PR head: `dc9e550c4e178b5677b62170e661be91d7c643ce`
- Work item status: `IN_PROGRESS`

The implementation synchronizes the protection fingerprint baseline with a measured schema-v4 root branch-protection response and improves workflow diagnostics when the root endpoint cannot be read. It does not change the fingerprint comparison semantics, the checker exit-code policy, or the existing offline test contract.

## 2. Changed paths

The PR changes exactly these paths:

1. `.github/workflows/protection-fingerprint.yml`
2. `scripts/ci/baselines/protection-fingerprint.json`
3. `14-ai-development/work-items/INDEX.md`
4. `14-ai-development/work-items/AID-2026-448/manifest.yaml`
5. `14-ai-development/work-items/AID-2026-448/evidence.md`
6. `14-ai-development/work-items/AID-2026-448/session-evidence.md`
7. `14-ai-development/work-items/AID-2026-448/prompt-v1.md`

No checker implementation or checker test file was changed.

## 3. Measured protection state

The root endpoint `GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection` was successfully read using an Administration-authorized credential. The measured response was HTTP 200.

The normalized schema-v4 root protection state contains these 12 fields:

| Field | Measured value |
|---|---|
| `allow_deletions` | `false` |
| `allow_force_pushes` | `false` |
| `allow_fork_syncing` | `false` |
| `block_creations` | `false` |
| `contexts` | 19 required status-check contexts, listed below |
| `enforce_admins` | `true` |
| `lock_branch` | `false` |
| `required_conversation_resolution` | `false` |
| `required_linear_history` | `false` |
| `required_pull_request_reviews` | `null` |
| `required_signatures` | `false` |
| `strict` | `true` |

The measured required status-check contexts, in normalized alphabetical order, are:

1. `BMCP conformance suite (hard gate)`
2. `BMCP protocol index (hard gate)`
3. `Bilingual docs coverage (ratchet)`
4. `Branch freshness vs base`
5. `GOV-DOC-001 structural checks`
6. `GOV-DOC-002 metadata checks`
7. `Repository hygiene (hard gate)`
8. `Rust clippy (hard gate)`
9. `Rust doctests (hard gate)`
10. `Rust format (hard gate)`
11. `Schema non-empty audit (hard gate)`
12. `Session Evidence`
13. `Session Evidence self-test (base)`
14. `Session Evidence self-test (head)`
15. `Session identity preflight`
16. `Session identity ratchet`
17. `Work-item claim uniqueness`
18. `audit`
19. `rust-workspace-test`

The summary endpoint independently reported the same 19 contexts, `enabled: true`, `enforcement_level: everyone`, and `protected: true`.

The following sub-endpoint observations were also recorded:

- `GET /branches/main/protection/required_status_checks`: HTTP 200; `strict: true`; 19 contexts.
- `GET /branches/main/protection/enforce_admins`: HTTP 200; `enabled: true`.
- `GET /branches/main/protection/required_pull_request_reviews`: HTTP 200; `dismiss_stale_reviews: false`, `require_code_owner_reviews: false`, `require_last_push_approval: false`, and `required_approving_review_count: 1`.
- The root `/protection` payload did not contain a `required_pull_request_reviews` key. The checker fingerprints the root payload; consequently the normalized root-field value is `null`. This is a statement about the root response shape, not a claim that the repository has no pull-request review requirement.
- `GET /rules/branches/main` returned `[]`. The measured configuration therefore showed legacy branch protection and no branch ruleset in that endpoint response.

## 4. Baseline synchronization

The committed baseline was checked field by field against the measured root protection state.

- `validate_baseline` passed.
- The baseline bytes exactly matched the output of `stable_baseline_bytes()`.
- Serialization used sorted keys, two-space indentation, and a final newline.
- The normalized contexts list contains the 19 measured contexts above.
- The measured `strict` value is `true`.

The old `prot.json` snapshot with `strict: false` was stale and was not treated as evidence of current branch protection.

The previous baseline contained 16 required contexts. The three additional measured contexts are:

- `Session identity ratchet`
- `Work-item claim uniqueness`
- `Session identity preflight`

The old log reporting `enabled: false` came from an earlier observation. The current measured summary endpoint reported `enabled: true`.

## 5. Original workflow failure and diagnosis

The original failing workflow execution was:

- Run: `46373306503`
- Job: `141694932597`
- Head: `e7ecf40dc41850ddec3a853d6a32f17e93056e4a`

In that execution, the workflow credential received HTTP 403 from the root `/protection` endpoint. The checker fell back to the branch summary endpoint, marked the result `INCOMPLETE`, and exited with code 2. Eleven root fields were unverifiable in that summary-only execution.

The summary-only path is intentionally not treated as a successful full fingerprint verification. A successful summary response does not establish the full root protection payload. The checker must remain failing when it cannot obtain the root response.

A local full-mode execution using an Administration-authorized credential showed that the then-current baseline differed in required contexts and returned exit code 0. The checker reported tightened fields as notices; tightening alone does not produce exit code 1. Loosening is the condition that produces exit code 1. The baseline synchronization removes the known drift notice without changing that comparison policy.

## 6. Workflow and credential changes

The workflow was updated to provide explicit error diagnostics when the root endpoint is unavailable and the checker enters summary-only mode. It continues to require a complete root `/protection` response for successful verification.

The repository Actions secret `PROTECTION_FINGERPRINT_TOKEN` was rotated. The secret update request returned HTTP 204.

The replacement credential was independently measured to be able to read:

`GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection`

with HTTP 200.

Using that same credential in a local full checker execution produced:

```text
PROTECTION FINGERPRINT: 0 field(s) changed, 0 loosened, 0 tightened
```

with `rc=0`.

The secret rotation is an external repository configuration action. It is not a file change in PR #1795 and is not a branch-protection setting change.

## 7. PR workflow dispatch evidence

Two workflow dispatches were run against the PR head `dc9e550c4`.

### 7.1 Run 46392033638 — transient API quota failure

- Run: `46392033638`
- Dispatch time: `2026-11-30T09:35:52Z`
- Head: `dc9e550c4`
- Result: failure

The run logged:

```text
DEGRADED: /protection returned HTTP 403; using the branch summary endpoint.
INCOMPLETE: GitHub branch summary API HTTP 403: Forbidden
```

The contemporaneous operator-side REST API activity showed that the API quota had been exhausted by concurrent sessions:

```text
API rate limit exceeded for user ID 81014746
```

The HTTP 403 in this run is therefore attributed to a transient API rate-limit condition. It is not evidence that the rotated credential lacked authorization to read the root endpoint: the same credential subsequently read the root endpoint successfully, and the later workflow dispatch completed in full mode.

This failed run exercised and confirmed the new diagnostic messages. The workflow emitted:

```text
The workflow credential cannot read the root branch-protection endpoint. The checker entered summary-only mode, which is INCOMPLETE and must remain failing. Verify that the PROTECTION_FINGERPRINT_TOKEN repository secret contains a credential authorized to read GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection.
```

and:

```text
Protection fingerprint verification is INCOMPLETE. A successful full /protection response is required.
```

Offline tests succeeded in this run. The run as a whole remained failed because the full root response was unavailable during that execution.

### 7.2 Run 46393575909 — successful full-mode verification

- Run: `46393575909`
- Dispatch time: `2026-11-30T09:45:37Z`
- Head: `dc9e550c4`
- Result: success

All workflow steps succeeded.

The checker reported:

```text
PROTECTION FINGERPRINT: 0 field(s) changed, 0 loosened, 0 tightened
```

There was no runtime `DEGRADED:` message and no runtime `UNVERIFIABLE` result. Any `UNVERIFIABLE` text appearing in the logs was emitted by offline unit-test scenarios, not by the successful live checker execution.

This successful dispatch confirms that the workflow can read the root protection endpoint and complete full-mode fingerprint verification with the rotated secret.

## 8. Local verification results on the PR head

All five local commands below were run against commit `dc9e550c4e178b5677b62170e661be91d7c643ce`.

### 8.1 Protection fingerprint offline tests

Command:

```bash
python scripts/ci/test_check_protection_fingerprint.py
```

Result: `rc=0`.

### 8.2 Incremental document-management check

Command:

```bash
python scripts/check_document_management.py --require-changed origin/main
```

Result: `rc=0`.

Output:

```text
PASS (incremental): no GOV-DOC-002 violations; 1125 classified, 365 unclassified
```

### 8.3 Traceability index check

Command:

```bash
python scripts/check_traceability.py --index-only
```

Result: `rc=0`.

Output:

```text
PASS TRACEABILITY: 0 requirements / 227 work items / 0 errors / 160 warnings
WARN T-05 AID-2026-448 tracking_issue is descriptive/free text; no authoritative requirement mapping can be inferred
```

The T-05 warning is retained as reported. No authoritative requirement mapping is inferred from the descriptive `tracking_issue` value.

### 8.4 Work-item manifest schema and legacy ratchet

Command:

```bash
python scripts/ci/check_work_item_manifest_schema.py --tree HEAD --baseline "14-ai-development/reports/work-item-manifest-ac4-baseline.json"
```

Result: `rc=0`.

Output:

```text
Legacy ratchet new regressions: 0
```

### 8.5 Manifest blob-pin integrity check

Command:

```bash
python scripts/ci/check_manifest_blob_pins.py --commit HEAD
```

Result: `rc=0`.

The measured output was:

```text
main=dc9e550c4e178b5677b62170e661be91d7c643ce manifests=228 pins=671 ok=671 mismatch=0 path_missing=0 incomplete=0 unbound=0 excluded=0 invalid=0 pins_checked=671
ledger_records=2
sixclass: candidate_instances=671 verified=671 mismatch=0 path_missing=0 unresolved=0 non_blob=0 unclassified=0
conservation_classifications=671=671+0+0+0+0+0 pins_total=671 pins_checked=671 candidate_instances_equals_pins_checked=True
conservation_occurrences=NOT_APPLICABLE_PHASE_ONE
integrity: silent=0 unclassified=0 duplicate_classifications=0 duplicate_occurrence_ids=0
ledger_violations=0
```

All 671 checked pins passed. There were zero mismatches, missing paths, incomplete pins, unbound pins, invalid pins, ledger violations, or integrity violations.

## 9. Prompt snapshot and provenance pins

The prompt snapshot is:

`14-ai-development/work-items/AID-2026-448/prompt-v1.md`

Measured prompt snapshot identity:

- Blob SHA: `2bdad21e2c759230311ba58e0192184e2535f17d`
- SHA-256: `ed26c2895c189555b4c0cc3252b8345363b30caef8a1215947e3573040890238`
- Bytes: `9157`

The manifest prompt-pin fields remain placeholders pending the mechanical pin-substitution step:

- `__PROMPT_BLOB_SHA__`
- `__PROMPT_SHA256__`
- `__PROMPT_BYTES__`

The recorded prompt snapshot measurements above do not themselves assert that the manifest placeholders have already been replaced.

## 10. Scope boundaries and non-goals

This change does not:

- Change the protection fingerprint checker's comparison semantics.
- Change the checker's exit-code policy.
- Weaken the summary-only failure behavior.
- Remove the workflow's offline test step.
- Rename the workflow job or required-check context.
- Modify the checker implementation or its tests.
- Change the branch protection configuration.
- Modify the governance source documents to reconcile unrelated stale prose.
- Rewrite or replace the historical #1038 experiment record.

The historical #1038 experiment is preserved. The current measurement is recorded as evidence for this work item rather than overwriting that historical record.

The declared checker inventory has 20 declared contexts, 19 platform-required contexts, and 64 produced contexts. The additional declared `Protection fingerprint` context is not a platform-required context. No change to the PR-GOVERNANCE-001 declaration block is required for this work item.

The PR-GOVERNANCE-001 prose contains stale statements describing 17 platform-required contexts and `strict: false`. Those documentation discrepancies are recorded as out of scope for this PR and are not used to override the measured API response.

## 11. Current disposition

The implementation commit is pushed and PR #1795 is open.

The following evidence is available:

- The measured baseline matches the root protection response.
- The replacement secret can read the root protection endpoint.
- The successful workflow dispatch completed full-mode verification.
- All five listed local verification commands returned `rc=0`.
- The blob-pin integrity check verified all 671 pins with zero mismatches or violations.

The following are not established by this evidence and remain pending:

- Completion of all other required PR checks.
- Independent review.
- Merge.
- Owner acceptance.

Work item status remains `IN_PROGRESS`.
