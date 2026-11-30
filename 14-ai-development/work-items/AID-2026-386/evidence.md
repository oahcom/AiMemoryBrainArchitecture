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
      last_verification_note: "Measurements are operator-supplied execution results; independent reproduction and review are not claimed."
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
    canonical_scope: "Implementation and corrective execution evidence for AID-2026-386, including the original path-independent implementation record and the subsequent exact-path AID-2026-261 sentinel correction."
    canonical_scope_id: "ai-development/aid-2026-386-execution-evidence"
    canonical_scope_keywords:
      - "AID-2026-386"
      - "manifest blob pins"
      - "original path-independent implementation"
      - "exact-path absent-prompt sentinel correction"
      - "four-argument sentinel predicate"
      - "sentinel regression tests"
      - "checker validation"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# AID-2026-386 — implementation evidence

## Finding

PR #1570 made the manifest blob-pin gate green on main by exempting one
literal manifest path and one literal snapshot path. That exemption is
path-specific: an equivalent legitimate absent-prompt record in another
work item is still reported as `PATH_MISSING`. The checker also contains
no path-independent explanation for why AID-2026-261 alone receives the
exemption.

The defect is therefore the whitelist-based interpretation of an
unrecorded prompt snapshot, rather than the historical AID-2026-261 record.

## Implementation

The production change replaces the path-specific exemption with one
path-independent predicate recognizing the complete absent-prompt
sentinel tuple.

The predicate is used at two call sites:

- `walk_declarations`
- `extract_manifest_pins`

The `manifest_path` parameter is dropped because recognition no longer
depends on the identity or location of a manifest.

The change does not add a counting helper or a
`prompt_sentinels_skipped` summary field.

## Regression tests

The three sentinel tests establish the following properties:

| Test | Property pinned |
|---|---|
| `test_aid_2026_261_absent_prompt_sentinel_is_not_a_pin` | The pre-existing AID-2026-261 absent-prompt sentinel remains recognized as not being a content-integrity pin. |
| `test_different_aid_absent_prompt_sentinel_is_not_a_pin` | An equivalent absent-prompt sentinel in a different work item is recognized without a path-specific whitelist exemption. |
| `test_absent_prompt_path_with_nonzero_digest_still_fails` | An absent prompt path with a nonzero digest is not treated as an exempt sentinel and still fails closed. |

The first test predates this change and is unmodified. The latter two
are new.

## Red-before / green-after

### New cross-work-item regression test red-before

The new test `test_different_aid_absent_prompt_sentinel_is_not_a_pin`
was evaluated against the merged whitelist implementation. The
AID-2026-901 sentinel is not covered by the AID-2026-261 path exemption,
so the checker exits 1 and reports `PATH_MISSING` for that path.

The test assertions check the exit code and the absence of
`PATH_MISSING`, `UNBOUND_BLOB_SHA256`, and `prompt-v1.md` from the
output. No uncaptured command-output transcript is asserted here.

### Full test suite green-after

Measured on `84b1454bdd31914417c4ded3a46dab4a4396fc19` with the diff
applied:

```text
python -X utf8 -m unittest scripts.ci.test_check_manifest_blob_pins -v
Ran 35 tests in 35.348s
OK
```

### Whole-main gate green-after

Measured on the same commit with the diff applied:

```text
python -X utf8 scripts/ci/check_manifest_blob_pins.py --commit HEAD
rc=0
main=84b1454bdd31914417c4ded3a46dab4a4396fc19 manifests=180 pins=330 ok=330 mismatch=0 path_missing=0 incomplete=0 unbound=0
ledger_records=2
```

## Scope and non-claims

- The historical AID-2026-261 manifest is not modified.
- No historical prompt snapshot is fabricated.
- The exemption is based on the complete sentinel predicate, not a
  work-item or manifest path whitelist.
- An absent prompt path with a nonzero digest remains a failure.
- No counting helper or `prompt_sentinels_skipped` summary field is
  introduced.
- The measured test suite contains 35 tests.
- The measured whole-main gate is green; no red gate on main is claimed.
- Prompt provenance remains `NOT_VERIFIED`.
- The measurements are operator-supplied execution results. Independent
  reproduction, independent review, and Owner acceptance are not claimed.
- These measurements do not establish that GitHub CI has run on a future
  pull-request head.

## Corrective record — restore exact sentinel scope

### Decision and reason

The original path-independent objective recorded above is superseded by the
corrective decision for AID-2026-386.

PR #1645 generalized the absent-prompt sentinel predicate beyond the exact
historical AID-2026-261 exception. The generalized predicate accepted any
nonempty snapshot path accompanied by an all-zero SHA-256 value and an
integer byte count of zero. This permits unrelated work-item declarations
to bypass missing-path validation.

The corrective decision is to restore the exact scope established by
PR #1570. The exception applies only when all four conditions hold:

1. The manifest path is exactly
   `14-ai-development/work-items/AID-2026-261/manifest.yaml`.
2. The snapshot path is exactly
   `14-ai-development/work-items/AID-2026-261/prompt-v1.md`.
3. The declared SHA-256 value is exactly 64 zeroes.
4. The declared byte count is integer `0`; boolean `false` is not accepted.

The same predicate must be used at both `walk_declarations` and
`extract_manifest_pins`, with the manifest path supplied to each call.

This correction does not recognize equivalent declarations in other
work items. It does not exempt a different snapshot path under the
AID-2026-261 manifest. Those cases remain subject to ordinary checker
validation and must report a missing-path finding when the referenced
path is absent.

### Relationship to the original implementation record

The original implementation description above records what was implemented
for the path-independent behavior. It is retained as historical evidence
and is not rewritten to suggest that the original session implemented the
corrective behavior.

The corrective implementation is a subsequent change. It narrows the
predicate and changes the cross-work-item regression from an exemption
test to a negative test requiring `PATH_MISSING`.

The original implementation prompt snapshot `prompt-v1.md` is unchanged.
Its existing manifest pin remains unchanged. No new session-evidence entry
or prompt snapshot is introduced by this corrective record.

### Corrective implementation and local commit

The operator reports that the exact-scope corrective implementation and
regression tests were committed locally as:

- Branch: `fix/aid-2026-386-exact-absent-prompt-sentinel`
- Base at branch creation: `9ff0221f1efe1058898e8c37412b6156217d1048`
- Local commit: `07ca51b167198aefd0201b8ef04b5cfc1716c7ff`
- Push status at the time of this record: not pushed
- Merge status at the time of this record: not merged

The corrective code restores the manifest-path and snapshot-path checks,
passes the manifest path to both predicate call sites, changes the
cross-AID test to require `PATH_MISSING`, and adds a same-AID altered-path
negative test.

### Operator-reported verification

The operator reports the following results on local commit
`07ca51b167198aefd0201b8ef04b5cfc1716c7ff`:

```text
python scripts/ci/test_check_manifest_blob_pins.py
Ran 61 tests
OK
```

```text
python scripts/ci/check_manifest_blob_pins.py --commit 07ca51b16
manifests=195 pins=552 ok=552 mismatch=0 path_missing=0 incomplete=0 unbound=0
ledger_records=2
rc=0
```

The operator also reports:

- Workflow-equivalent manifest-blob-pins ratchet: `base=0 candidate=0 added=0 removed=0`, PASS.
- Manifest parse gate: exit 0.
- Manifest schema gate: exit 0, zero new regressions.
- Work-item registry gate: PASS.
- Traceability gate: exit 0, zero errors.
- Repository hygiene gate: exit 0, zero violations.
- Documentation-management gate: exit 0.
- Markdown-link gate: exit 0.

These are operator-supplied measurements. They have not been independently
reproduced in this record. They are bound to the stated local commit and
must not be represented as GitHub PR checks, merged-main results, or
independent-review results.

### Historical independent review

An independent read-only review of
`bb759e89869af8114c70322ea9dfdb021b1ead1c` returned `FAIL` because the
sentinel predicate on that review revision did not enforce the exact
manifest and snapshot paths.

That review remains a historical finding bound to its reported SHA.
Its conclusion is not rewritten by this corrective implementation.
A new independent review is required against the exact acceptance
revision after the corrective change is integrated.

### Acceptance and non-claims

The original path-independent objective is not treated as an
Owner-accepted policy change. The generalized behavior introduced by
PR #1645 is not retrospectively approved by this record.

`acceptance_authority` remains `Owner acceptance not recorded`.

This corrective record does not claim:

- that the corrective commit has been pushed or merged;
- that the local verification results are GitHub CI results;
- that independent review has passed;
- that the AID-2026-261 prompt bytes have been recovered;
- that the retired AID-2026-261 digest and byte-count declarations have
  been restored;
- that the historical `prompt-v1.md` file has been recreated;
- that Issue #1350 or AID-2026-386 has been accepted or closed.

PR #1678 was merged into main at
`ef47699acf11782a677050aec3183234a44dc971`. The implementation is
integrated. The post-merge review of that merge commit returned `FAIL`,
and the corrective follow-up merged by PR #1773 does not change that
verdict. An independent review of an exact acceptance revision and the
applicable Owner acceptance decision remain outstanding.

## Corrective boundary — candidate-tree absence (BF-01)

### Required predicate contract

The AID-2026-386 corrective sentinel predicate is valid only when all four declaration conditions hold:

1. `manifest_path` is exactly `14-ai-development/work-items/AID-2026-261/manifest.yaml`.
2. `executed_prompt_snapshot_file` is exactly `14-ai-development/work-items/AID-2026-261/prompt-v1.md`.
3. `executed_prompt_sha256` is exactly 64 zero characters.
4. `executed_prompt_bytes` is an actual Python integer zero: `type(value) is int` and `value == 0`.

These four conditions are necessary but not sufficient.

### BF-01 — candidate commit tree must not contain the snapshot

A fifth condition is required: the exact snapshot path must be absent from the candidate commit tree being checked.

The implementation evaluates this condition using the Git context and target commit supplied to the predicate:

```python
return not git.has_path(commit, snapshot_path)
```

`Git.has_path(commit, snapshot_path)` is evaluated against the committed tree identified by `commit`. It is not a check of whether a file happens to be absent from the operator's current working directory.

Consequently:

- If the exact snapshot path is absent from the target commit tree, BF-01 is satisfied.
- If the exact snapshot path exists in the target commit tree, BF-01 is not satisfied.
- A real zero-byte file at that path is still an existing path and must not qualify.
- A file's absence from the working tree, an untracked state, or a local deletion is not a substitute for absence from the specified candidate commit tree.

The sentinel exception therefore requires the conjunction of all four exact declaration conditions **and** BF-01. No single zero-like declaration value is sufficient.

### Scope and evidence boundary

The candidate-tree condition is part of the existing corrective implementation merged by PR #1678; this section records its intended semantics and evidence boundary. It does not claim that the original path-independent implementation had this condition.

The post-merge independent review of merge commit `ef47699acf11782a677050aec3183234a44dc971` returned `FAIL` with findings F-01 through F-10. This record addition does not change that verdict, resolve the outstanding findings, or constitute Owner acceptance.

The implementation's source and tests remain the authority for executable behavior. This section is explanatory evidence and does not alter the historical AID-2026-261 manifest, snapshot, ledger, or baseline.
