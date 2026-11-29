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
        - "14-ai-development/work-items/AID-2026-381/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "This record transcribes command output produced in the implementing workspace. The output was not re-executed by an independent party."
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
    canonical_scope: "Command results for the registry migration inventory re-pin."
    canonical_scope_id: "ai-development/aid-2026-381-evidence"
    canonical_scope_keywords:
      - "AID-2026-381"
      - "registry-migration"
      - "source_tree"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# Evidence — AID-2026-381

## 1. The failure that motivated the change

Against the unmodified base tree, the assessor refused to run:

```text
python tools/migrate_work_item_registry.py --source-tree <current main> \
  --inventory 00-governance/registry-migration/inventory.yaml \
  --output 00-governance/registry/migration-report.json --dry-run --report json
```

```text
CONFIGURATION ERROR: inventory source_tree does not identify the selected
source commit: efbdebfa != <current main>
exit 4
```

The declaration is `inventory.yaml:2` `source_tree: efbdebfa`. The comparison is
`tools/migrate_work_item_registry.py:439-443`, a prefix test of the resolved
commit against the declared value.

## 2. Why the pin and the scale are one decision

The pinned tree contained 140 manifest paths, and the assessor asserted that
scale four times: 140 inventory entries, 139 AID plus 1 FIX, 140 resolvable
manifests, and 1680 field cells. The current main tree contains 175 manifest
paths. Re-pinning without extending the inventory therefore still fails closed,
and extending the inventory without removing the constants fails closed one
step later. Both were changed in the same unit.

## 3. Dry run before the change (pin `efbdebfa`, for comparison only)

```text
items=140  field_cells=1680  prompt_sha256_pass=8  prompt_sha256_fail=69
summary = {KNOWN: 846, UNCONFIRMED: 184, UNKNOWN: 650}
schema = NOT_PRESENT/DEFERRED
```

The 69 failures were: 60 with a registered digest but no complete
`prompt_file` plus `prompt_file_commit_sha` pair, 8 whose declared digest is not
64 hexadecimal characters, and 1 whose `prompt_file_commit_sha` is not a
40-character commit SHA. The 63 items without any registered digest were
counted as UNKNOWN and are not part of the 69.

## 4. Dry run after the change (pin `3b2456d2`)

```text
python tools/migrate_work_item_registry.py \
  --source-tree 3b2456d288cffcea04328e6f8736b2032ff38579 \
  --inventory 00-governance/registry-migration/inventory.yaml \
  --output 00-governance/registry/migration-report.json --dry-run --report json
```

```text
migration dry-run completed: items=175 field_cells=2100
prompt_sha256_pass=14 prompt_sha256_fail=83 schema=PRESENT/STRUCTURE_CHECKED
exit 0
```

```text
summary: items=175, fields_per_item=12, field_cells=2100
field_state_counts: {KNOWN: 1062, UNCONFIRMED: 212, UNKNOWN: 826}
prompt_sha256_validation_passed: 14
prompt_sha256_validation_failed: 83
truncation_affected_field_count: 7
schema: PRESENT / STRUCTURE_CHECKED
source_tree: 3b2456d288cffcea04328e6f8736b2032ff38579
```

`00-governance/registry/` does not exist after the run and the working tree
contains only the intended modifications.

## 5. Registry validator

Before the inventory extension, `check_work_item_registry.py --tree HEAD
--strict-inventory` reported 35 INVENTORY_ENTRY_MISSING events, because the
140-entry inventory did not cover the 175 manifest paths in the candidate tree.
After the extension the same command reports one remaining event, for
`AID-2026-381` itself.

That remainder is structural, not an omission. The inventory is a snapshot of
the pinned tree, and `AID-2026-381` is the work item that records the re-pin, so
it cannot exist inside the tree it pins. Adding it to the inventory would make
the assessor fail closed with "inventory source_manifest is absent from the
selected source tree and is not an authorized exclusion", which is the correct
verdict for an entry naming a manifest the pinned tree does not contain. The CI
registry job runs without `--strict-inventory`
(`.github/workflows/gates.yml:403`), so this is reported rather than gated; the
item enters the inventory the next time the pin is advanced.

## 6. Tests

```text
python -m unittest scripts.ci.test_check_work_item_registry -v
Ran 64 tests
FAILED (errors=1)
```

The single error is `TestRegistryEndToEnd.test_undeclared_property_rejected`,
which fails with `AttributeError: 'NoneType' object has no attribute
'splitlines'` at `scripts/ci/test_check_work_item_registry.py:598`. The same
test errors identically in a clean checkout of the unmodified base commit, so
the error is pre-existing and is not attributed to this change.

```text
python scripts/ci/check_repository_hygiene.py --base 3b2456d2 --head HEAD
PASS   (directories=184 linked=184 violations=0)

python scripts/check_bilingual_docs.py     # BASE_SHA=3b2456d2 PR_BODY="BILINGUAL-MANIFEST: COMPLETE"
PASS   (9 changed paths inspected)

python scripts/ci/check_document_management.py --require-changed 3b2456d2
PASS   (incremental)

python scripts/ci/check_manifest_parse.py
Manifest parse: 175 manifests found, 175 parsed, 0 failed.
```

## 7. What this record does not claim

- No registry record was created or validated; the migration has not run.
- No pre-existing manifest was rewritten.
- No independent review or Owner acceptance exists.
- Prompt provenance is `NOT_VERIFIED`; the recorded digest is the SHA-256 of
  the committed `prompt-v1.md` bytes, not an authenticated copy of a
  transmission.
