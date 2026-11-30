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
        - "14-ai-development/work-items/AID-2026-386/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Session identity and executed-prompt provenance have not been independently established; the recorded input and output are limited to the supplied task material and implementation description."
    usage_status: Active
    modification_status: Active-Modified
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
    canonical_scope: "Session input/output record and evidence boundary for the AID-2026-386 implementation and subsequent exact-scope corrective work."
    canonical_scope_id: "ai-development/aid-2026-386-session-evidence"
    canonical_scope_keywords:
      - "AID-2026-386"
      - "implementation session"
      - "session input and output"
      - "exact-scope sentinel correction"
      - "four-argument predicate"
      - "execution evidence boundary"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# Session role / use case

Implementation session for AID-2026-386: correct the manifest blob-pin
checker so that recognition of a legitimate absent-prompt sentinel is
path-independent, while an absent prompt path with a nonzero digest
continues to fail closed.

# Actual AI input

The session received the task specification and implementation context
supplied for AID-2026-386. The supplied material described:

- The path-specific AID-2026-261 manifest and snapshot exemptions in
  the merged checker.
- The defect whereby an equivalent absent-prompt record in another
  work item remains a `PATH_MISSING` result.
- The required path-independent sentinel predicate and its two
  checker call sites.
- The requirement to remove the `manifest_path` parameter.
- The required cross-work-item positive regression and nonzero-digest
  negative regression.
- The measured validation requirements and evidence boundaries.

The task specification is preserved in `prompt-v1.md`. The implementing
AI session identity is `NOT_RECORDED`. The authenticity and completeness
of the original platform input are not independently established.

# AI-visible output

The implementation output described by the supplied diff:

- Replaces the path-specific exemption with one path-independent
  absent-prompt sentinel predicate.
- Uses that predicate at `walk_declarations` and
  `extract_manifest_pins`.
- Drops the `manifest_path` parameter.
- Adds the cross-work-item absent-prompt sentinel regression test.
- Retains the existing AID-2026-261 sentinel test without modification.
- Adds the negative regression test proving that an absent prompt path
  with a nonzero digest still fails.
- Does not add a counting helper or a `prompt_sentinels_skipped`
  summary field.

The described test suite contains 35 tests.

# Execution evidence

The operator reports the following measurements on
`84b1454bdd31914417c4ded3a46dab4a4396fc19` with the diff applied:

Full checker test suite:

```text
python -X utf8 -m unittest scripts.ci.test_check_manifest_blob_pins -v
Ran 35 tests in 35.348s
OK
```

Whole-main checker gate:

```text
python -X utf8 scripts/ci/check_manifest_blob_pins.py --commit HEAD
rc=0
main=84b1454bdd31914417c4ded3a46dab4a4396fc19 manifests=180 pins=330 ok=330 mismatch=0 path_missing=0 incomplete=0 unbound=0
ledger_records=2
```

The cross-work-item regression's red-before condition is established
against the merged whitelist implementation: the AID-2026-901 sentinel
is not exempt, so the gate exits 1 and reports `PATH_MISSING` for that
path. The test assertions check the exit code and the absence of
`PATH_MISSING`, `UNBOUND_BLOB_SHA256`, and `prompt-v1.md` from the
output. No uncaptured output transcript is reproduced.

# Evidence boundary

`implementing_ai_session` is `NOT_RECORDED`.
`executed_prompt_provenance` is `NOT_VERIFIED`.
`session_reference_status` is `NOT_RECORDED`.

This document records the supplied session role, input description,
implementation output description, and operator-reported execution
measurements. It does not independently authenticate the AI session,
the original platform input, or executed-prompt provenance.

This document does not claim independent reproduction, independent
review, Owner acceptance, or authenticated model-session provenance.

## Subsequent corrective session — exact sentinel scope

### Session role

Subsequent corrective work for AID-2026-386: restore the exact
AID-2026-261 manifest-path and prompt-snapshot-path boundary of the
absent-prompt sentinel exception after the path-independent generalization
introduced by PR #1645.

This section records a later corrective task and its reported implementation
and verification. It does not replace or rewrite the original implementation
session record above.

### Corrective task input

The corrective task supplied the following decision:

- The path-independent sentinel rule is broader than the exact historical
  exception established by PR #1570.
- The exception must require the exact AID-2026-261 manifest path.
- The exception must require the exact AID-2026-261 `prompt-v1.md` snapshot
  path.
- The SHA-256 value must be exactly 64 zeroes.
- The byte count must be integer `0`; boolean `false` is not accepted.
- Both checker call sites must use the same predicate and supply the
  manifest path.
- An equivalent all-zero/zero-byte declaration in another work item must
  remain a `PATH_MISSING` failure when its referenced file is absent.
- An altered snapshot path under the AID-2026-261 manifest must also remain
  a `PATH_MISSING` failure when absent.
- The AID-2026-261 retired digest/byte-count declarations, prompt snapshot,
  ledger, and baseline must not be modified merely to implement this
  correction.

The corrective task did not request a new prompt snapshot or a new
session-evidence manifest entry.

### Corrective output described

The operator reports that the corrective implementation:

- Restores the exact manifest-path and snapshot-path conditions in
  `is_absent_prompt_snapshot_sentinel`.
- Retains the exact all-zero SHA-256 and integer-zero byte-count checks.
- Passes `manifest_path` through `walk_declarations`.
- Supplies `manifest_path` at the `walk_declarations` sentinel call.
- Supplies `manifest_path` at the `extract_manifest_pins` sentinel call.
- Changes the cross-AID regression to require `PATH_MISSING`.
- Adds a same-AID altered-snapshot-path regression requiring
  `PATH_MISSING`.
- Leaves the original `prompt-v1.md` snapshot and its existing blob pin
  unchanged.
- Does not add a new `session_evidence` entry or a new prompt snapshot.
- Does not modify the AID-2026-261 manifest, ledger, or baseline.

### Corrective commit and reported execution

The operator reports the corrective local commit and branch as:

```text
branch=fix/aid-2026-386-exact-absent-prompt-sentinel
base=9ff0221f1efe1058898e8c37412b6156217d1048
commit=07ca51b167198aefd0201b8ef04b5cfc1716c7ff
push_status=NOT_PUSHED
merge_status=NOT_MERGED
```

The operator reports the following checker test result:

```text
python scripts/ci/test_check_manifest_blob_pins.py
Ran 61 tests
OK
```

The operator reports the following whole-tree checker result:

```text
python scripts/ci/check_manifest_blob_pins.py --commit 07ca51b16
manifests=195 pins=552 ok=552 mismatch=0 path_missing=0 incomplete=0 unbound=0
ledger_records=2
rc=0
```

The operator additionally reports a workflow-equivalent ratchet PASS
with `base=0 candidate=0 added=0 removed=0`, and successful parse,
schema, registry, traceability, repository-hygiene, documentation-
management, and Markdown-link gates. The schema result reportedly has
zero new regressions; traceability reports zero errors; repository
hygiene reports zero violations.

These measurements are operator-reported and have not been independently
reproduced by the author of this record.

### Identity and provenance boundary

This section is a subsequent corrective-session record, not an
authenticated platform-session export.

No new implementing AI session identifier is asserted here.
The original manifest fields remain unchanged:

- `implementing_ai_session: NOT_RECORDED`
- `executed_prompt_provenance: NOT_VERIFIED`
- `session_reference_status: NOT_RECORDED`

The original `prompt-v1.md` remains the snapshot associated with the
original implementation session. It is not represented as the prompt
for this subsequent corrective session.

### Review and acceptance boundary

The corrective implementation has not been independently reviewed in
this record. The local commit is not represented as a merged revision.
No Owner acceptance is claimed.

The historical independent review that returned `FAIL` on
`bb759e89869af8114c70322ea9dfdb021b1ead1c` remains bound to that exact
review SHA. A new independent review must inspect the exact integrated
acceptance revision.

This record does not close AID-2026-386 or Issue #1350.

## Corrective implementation detail — BF-01 candidate-tree absence

### Predicate conditions

The corrective implementation's absent-prompt sentinel predicate requires all of the following declaration conditions:

1. Exact manifest path: `14-ai-development/work-items/AID-2026-261/manifest.yaml`.
2. Exact snapshot path: `14-ai-development/work-items/AID-2026-261/prompt-v1.md`.
3. Exact SHA-256 sentinel: 64 zero characters.
4. Exact byte-count sentinel: a Python integer equal to zero, checked with `type(value) is int` and `value == 0`.

The implementation also requires BF-01: the exact snapshot path must be absent from the candidate commit tree.

### Git context and target-commit semantics

The predicate receives the manifest path, declaration container, Git context, and target commit. It checks candidate-tree presence using:

```python
git.has_path(commit, snapshot_path)
```

The predicate returns the sentinel exception result only when this check reports that the exact snapshot path is absent:

```python
return not git.has_path(commit, snapshot_path)
```

This is a committed-tree check against the supplied target commit. It is not a filesystem existence check against the current checkout or working directory.

A present path fails BF-01 even if the file is empty. A local deletion, untracked-file state, or absence from a different commit does not establish that the path is absent from the target commit under review.

### Relationship between BF-01 and the four declaration conditions

BF-01 is an additional necessary condition, not a replacement for any of the four declaration conditions.

The complete predicate is:

```text
exact manifest path
AND exact snapshot path
AND exact 64-zero SHA-256
AND actual integer-zero byte count
AND snapshot path absent from the supplied target commit tree
```

If any one condition is false, the declaration does not qualify for the exception and remains subject to ordinary blob-pin validation.

### Evidence and review boundary

This section records the semantics of the corrective implementation merged by PR #1678. It does not claim that the original path-independent implementation session implemented BF-01, and it does not authenticate a new AI session identity or executed-prompt provenance.

The independent post-merge review bound to `ef47699acf11782a677050aec3183234a44dc971` returned `FAIL` with findings F-01 through F-10. This documentation addition does not supersede that review, mark its findings resolved, or assert Owner acceptance.

No claim is made here that a post-merge review passed, that Owner acceptance occurred, or that AID-2026-386 or Issue #1350 is closed.
