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
        - "14-ai-development/work-items/AID-2026-495/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "This prompt specifies a proposed legacy-finding migration pilot. Repository application, local validation, CI, independent review, merge, and Owner acceptance are not verified by this prompt."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-495"
      - "Issue #1521"
      - "Issue #1529"
      - "legacy finding disposition migration pilot"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---
# AID-2026-495 — Legacy manifest findings migration pilot

You are implementing AID-2026-495 in `oahcom/AiMemoryBrainArchitecture`.

## Authority and baseline

- Branch: `feat/2026-11-30-legacy-findings-migration-pilot`
- Baseline branch: `main`
- Baseline commit: `4e6e90c8fb028c8669f1f425d442bf65b96a4f10`
- Related issues: #1521 and #1529
- This work item is the sole authorization for the implementation described below.
- Do not infer authorization to change schema, validator, workflow, branch-protection, required-context, or architecture files.

## Objective

Create an offline, deterministic migration tool and regression suite for exactly two legacy manifest findings:

1. `top_level.repository.required`
2. `top_level.work_item_id.required`

The tool must require an explicit AID allowlist, default to dry-run, preflight every selected target before writing, and roll back all already-written files if a write fails.

The pilot carrier changes ten manifests, one finding per manifest:

| AID | Rule | Pointer |
|---|---|---|
| AID-2026-005 | top_level.repository.required | /repository |
| AID-2026-006 | top_level.repository.required | /repository |
| AID-2026-008 | top_level.repository.required | /repository |
| AID-2026-009 | top_level.repository.required | /repository |
| AID-2026-029 | top_level.repository.required | /repository |
| AID-2026-061 | top_level.repository.required | /repository |
| AID-2026-062 | top_level.repository.required | /repository |
| AID-2026-063 | top_level.repository.required | /repository |
| AID-2026-066 | top_level.repository.required | /repository |
| AID-2026-067 | top_level.repository.required | /repository |

Do not replace these targets with other candidates without a separately authorized change to this prompt and its acceptance evidence.

## Required files

Create:

- `scripts/ci/migrate_legacy_findings.py`
- `tests/session_evidence/test_migrate_legacy_findings.py`

Modify only the ten manifest files listed above and their matching entries in:

- `14-ai-development/reports/work-item-legacy-disposition.json`

The carrier may also add the AID-2026-495 registration files and append one row to `14-ai-development/work-items/INDEX.md`.

Do not modify any other legacy manifest, report, schema, checker, workflow, or documentation file.

## Migration tool contract

### CLI

The script must support:

- `--root`: repository root; default to the repository root derived from the script location.
- `--ledger`: ledger path; default to `14-ai-development/reports/work-item-legacy-disposition.json`.
- `--aid`: required explicit AID allowlist. Accept repeated arguments and comma-delimited values.
- `--only`: optional restriction to one or more allowed rule IDs. Accept repeated arguments and comma-delimited values.
- `--dry-run`: explicit dry-run mode.
- `--apply`: opt-in write mode. No write may occur unless this flag is supplied.
- `--resolution-commit`: required with `--apply`; exactly 40 hexadecimal characters.

The default mode must be dry-run. Invalid arguments, malformed data, unsupported findings, failed preflight, and write failures return exit code 2.

### Rule allowlist

Only these two rule IDs are supported:

- `top_level.repository.required`
- `top_level.work_item_id.required`

A selected finding with any other rule ID must be rejected with a diagnostic that identifies its finding ID, manifest path, and rule ID. Do not silently migrate, reinterpret, or skip an unsupported selected finding.

### Repository field

For `top_level.repository.required`:

- Require the finding pointer to be exactly `/repository`.
- Require the manifest not to contain a root `repository` key.
- Insert the scalar value `oahcom/AiMemoryBrainArchitecture`.
- Do not create a nested repository mapping.
- Do not modify any other manifest field.

### Work-item identifier

For `top_level.work_item_id.required`:

- Require the finding pointer to be exactly `/work_item_id`.
- Derive the value from the immediate work-item directory name.
- Require that directory name to match `^AID-\d{4}-\d{3,}$`.
- Derivation is permitted only when the manifest contains neither `work_item_id` nor `aid`.
- Reject AID-2026-025. Its `work_item.proposed_id` is not a canonical `work_item_id`, and its known Issue #1750 `CLAIM_TREE_MISMATCH` defect is outside this pilot.
- Do not copy `aid`, `work_item.proposed_id`, or another similarly named field into `work_item_id`.

### Ledger contract

Use the existing legacy disposition ledger. Preserve its exact top-level key set:

- `schema_version`
- `baseline_commit`
- `cohort`
- `generated_by`
- `entries`

Preserve the exact entry key set:

- `finding_id`
- `manifest_path`
- `rule_id`
- `pointer`
- `disposition`
- `rationale`
- `accountable_owner`
- `migration_plan`
- `resolution_commit`
- `resolution_evidence`

Validate the canonical finding identity:

`sha256(manifest_path + "|" + rule_id + "|" + pointer)`

The digest is the full lowercase SHA-256 hex string.

Only selected `OPEN` entries can be migrated. A migrated entry must:

- change `disposition` to `MIGRATED`;
- set `resolution_commit` to the supplied 40-character commit;
- set `resolution_evidence` to a non-empty, repository-relative description identifying the manifest and field populated.

Do not replace rationale, accountable_owner, or migration_plan with placeholders. Reject an entry if any of those fields is empty or is one of the existing TODO placeholders.

An already migrated entry is skipped only when its resolution commit and resolution evidence are both non-empty and the corresponding field is absent from the manifest. A repeat application must not alter either file and must report zero newly planned migrations.

Do not change entries for findings outside the explicit AID and rule selection.

### Preflight and write safety

Before the first write:

1. Parse the ledger and reject duplicate JSON keys.
2. Validate exact ledger top-level and entry key sets.
3. Validate all selected finding IDs and pointers.
4. Read and parse every selected manifest.
5. Validate every selected rule against its actual manifest state.
6. Calculate all updated manifest documents and the updated ledger in memory.
7. Reject the entire operation if any selected target fails validation.

Do not partially migrate a batch.

For `--apply`:

- Require `--resolution-commit`.
- Preserve YAML mapping order.
- Serialize YAML with `safe_dump(sort_keys=False, allow_unicode=True, default_flow_style=False, width=100)`.
- Serialize JSON with `ensure_ascii=False`, `indent=2`, and a final newline.
- Back up all target files before writing any target.
- If any write fails, restore every file already written to its original bytes.
- Do not write temporary artifacts into the repository.
- Do not invoke Git, access the network, or execute external commands.
- Do not modify files outside the selected manifests and ledger.

## Regression tests

Use `unittest`, temporary directories, and offline fixtures. The suite must cover:

1. Default dry-run leaves every target byte-identical.
2. `--apply` without `--resolution-commit` exits 2 and writes nothing.
3. Missing `--aid` exits 2.
4. A selected unsupported rule exits 2 and writes nothing.
5. Repository insertion uses the exact canonical scalar.
6. `work_item_id` is derived from the directory name when neither `work_item_id` nor `aid` exists.
7. A manifest containing `aid` is rejected for identifier derivation.
8. AID-2026-025 is explicitly rejected.
9. Repeating an already successful apply is idempotent.
10. An injected write failure restores all files already written.
11. Finding identity is stable and path-sensitive.
12. Comma-delimited AID allowlists are parsed correctly.

Tests must not require network access, GitHub access, Git commands, or repository credentials. The tests must not weaken or replace existing tests.

## Pilot execution and verification

The execution agent must:

1. Pin the actual branch baseline to the exact commit above.
2. Apply only the ten listed manifest replacements and matching ledger entries.
3. Run the new unittest suite.
4. Run the migration tool in dry-run mode against the ten-AID allowlist and `top_level.repository.required`.
5. Run the repository's applicable legacy-ledger and manifest validation checks.
6. Verify that exactly ten selected findings changed from OPEN to MIGRATED.
7. Verify that no unselected ledger entry changed.
8. Verify that exactly ten manifests gained the root repository scalar and no other manifest key changed.
9. Verify that AID-2026-025 and the three `work_item_id` candidates containing `aid` were not changed.
10. Report exact commands, exit codes, file list, commit SHAs, and test results in the PR.

Do not claim that the remaining 767 OPEN findings are migrated or resolved. The 10-item pilot is 10 of 777 OPEN findings, not 10 of the 925 historical Issue #1521 text count.

## Acceptance criteria

- The migration script is offline and defaults to dry-run.
- Explicit AID allowlisting is mandatory.
- Only the two named rule IDs can be migrated.
- Both rule transformations are exact and mechanically justified.
- AID-2026-025 is excluded.
- All targets are preflighted before any write.
- Write failures roll back the batch.
- Repeated apply is idempotent.
- The test suite covers all twelve cases above.
- The pilot changes exactly ten repository-field findings and no other legacy findings.
- The PR reports the 10/777 pilot scope and the remaining work without implying Issue closure or Owner acceptance.
