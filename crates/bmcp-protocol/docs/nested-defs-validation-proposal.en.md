# Nested `$defs` Validation Capability Extension Proposal

**File:** `crates/bmcp-protocol/docs/nested-defs-validation-proposal.en.md`

## 1. Status and scope

- **Status:** Draft proposal.
- **Target schema revision:** `bmcp.coc-jf10-unified-1.2.17.schema.json`.
- **Authoritative schema:** `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json`.
- **Canonical current version:** NOT DECLARED. `08-bmcp-protocol/protocol-index.md:122` records the Latest observed artifact as 1.2.17 and explicitly records the canonical current version as `NOT DECLARED`. This proposal does not declare it.
- **Repository state:** `oahcom/AiMemoryBrainArchitecture`, branch `docs(bmcp-protocol)/nested-defs-validation-proposal`, HEAD `cf80fd99f4`, based on `9c97bcc4ba`; `origin/main` is `113b3885ac`.
- **Deliverable scope:** Two new Markdown documents under `crates/bmcp-protocol/docs/`.
- **Change type:** Doc-only. No code, no tests, no schema edits, and no PR.

This proposal addresses the lack of recursive validation outside the root object in the current 1.2.17 validator. It establishes an implementation direction, capability boundaries, and decidable acceptance criteria.

The goal is not to redefine the schema or declare 1.2.17 canonical current. The goal is to make the generated table and runtime validator capable of representing and enforcing the nested constraints in the authoritative schema's reachable `$defs`.

## 2. Current facts

### 2.1 The engine accepts a table-minimal instance for all 11 branches, 10 schema-valid baselines, and 9 schema-invalid inputs

The authoritative schema contains:

- 11 `oneOf` branches.
- 14 `$defs`.
- Root key `x-normative-status: "NORMATIVE"`. This key carries no validation semantics.

The current validator is:

`crates/bmcp-protocol/src/unified_1_2_17.rs`

The generated table is:

`crates/bmcp-protocol/src/unified_1_2_17_specs.rs`

The generator is:

`crates/bmcp-protocol/tools/gen_branch_specs.py`

Measurement environment:

- Windows
- `cargo 1.100.0`
- `jsonschema 4.26` (Draft 2020-12)
- `python 3.12.3`

Measurement procedure:

1. Build a table-minimal instance for each of the 11 branches (`envelope_required ∪ branch_required`, first enum value, condition fixed point) and assert that the engine accepts all 11.
2. Build a schema-valid baseline for 10 branches (branch 10 excluded) and validate it with `jsonschema`.
3. Generation computes the required-field closure of the branch's `allOf` / `$ref` graph, selects the first enum value, pads `minItems`, and pads 64-hex patterns.
4. Feed the same JSON to the real Rust validator, `validate_unified_1_2_17_envelope_report`.

Observed engine output:

```text
baseline branch  0 COC_RECOVERY_CUTOFF_BATCH accepted
baseline branch  1 PARTICIPANT_SET_RECONCILIATION accepted
baseline branch  2 OWNER_LOCAL_PENDING_GATE accepted
baseline branch  3 OWNER_LOCAL_GATE_RELEASE accepted
baseline branch  4 RECOVERY_EPOCH_COMPLETED accepted
baseline branch  5 JF10_PREPARE_INTENT_REGISTERED accepted
baseline branch  6 JF10_PREPARED_PARTICIPANT_REGISTERED accepted
baseline branch  7 JF10_I_TERMINAL_DECISION_OBSERVED accepted
baseline branch  8 JF10_STORAGE_PARTICIPANT_RESOLVED accepted
baseline branch  9 JF10_BRIDGE_RECONCILIATION_RECORDED accepted
ACCEPTED  owner_snapshots_empty                      branch=COC_RECOVERY_CUTOFF_BATCH schema_error=required at /owner_snapshots
ACCEPTED  owner_snapshot_I_empty                     branch=COC_RECOVERY_CUTOFF_BATCH schema_error=required at /owner_snapshots/I
ACCEPTED  owner_snapshot_owner_invalid_enum          branch=COC_RECOVERY_CUTOFF_BATCH schema_error=enum at /owner_snapshots/I/owner
ACCEPTED  owner_snapshot_owner_const_D_depth2        branch=COC_RECOVERY_CUTOFF_BATCH schema_error=required at /owner_snapshots/I/owner_specific_high_waters
ACCEPTED  owner_specific_high_waters_missing_depth3  branch=COC_RECOVERY_CUTOFF_BATCH schema_error=required at /owner_snapshots/I/owner_specific_high_waters
ACCEPTED  owner_snapshot_roots_empty                 branch=PARTICIPANT_SET_RECONCILIATION schema_error=required at /owner_snapshot_roots
ACCEPTED  owner_release_refs_empty                   branch=RECOVERY_EPOCH_COMPLETED schema_error=minItems at /owner_release_refs
ACCEPTED  manifest_content_digest_pattern            branch=COC_RECOVERY_CUTOFF_BATCH schema_error=pattern at /manifest_content_digest
ACCEPTED  manifest_members_item_empty                branch=PARTICIPANT_SET_RECONCILIATION schema_error=oneOf at /manifest_members/0
test result: ok. 4 passed; 0 failed
```

Branch 10, `C_PROVIDER_OUTCOME_RECORDED`, is excluded from the baseline cross-check: `jsonschema` 4.26 raises `unevaluatedProperties` for that branch even for a schema-valid instance. This is a harness limitation, not a schema finding.

Reproduction command:

```powershell
$env:CARGO_TARGET_DIR='<private target dir>'
cargo test -p bmcp-protocol --test m09o_scratch nested_plane_counterexamples -- --nocapture
```

The harness is a temporary test file and is deleted before the commit.

Conclusion:

The current engine accepts the measured schema-valid minimal instances for 10 branches, but also accepts 9 schema-invalid inputs. Passing root-object validation does not mean that nested schema constraints have been enforced.

### 2.2 `{"owner_snapshots": {}}` passes validation today

Take the schema-valid branch-0 instance and set:

```json
"owner_snapshots": {}
```

Results:

- The schema reports three `required` errors at `/owner_snapshots`: missing `I`, `D`, and `C`.
- The engine returns `Ok(...)`.
- `validate_unified_1_2_17_envelope_report` returns the branch spec and reports `conditionals_evaluated = conditionals_total`.

`jsonschema` also reports one `unevaluatedProperties` error at `/`. This is a secondary artefact: when a subschema fails, `jsonschema` drops its annotations, causing `unevaluatedProperties` to re-report root keys. This must not be counted as a separate defect.

The same problem occurs one level deeper:

```json
"owner_snapshots": {
  "I": {}
}
```

The schema produces 18 `required` errors at `/owner_snapshots/I` (that object has 18 required fields) plus one root-level `unevaluatedProperties` artefact, 19 errors in total, and the engine still accepts the instance.

This demonstrates that the current implementation does not recursively enforce nested-object required constraints.

### 2.3 `$defs` census and the 94 / 37 drift correction

The 1.2.17 schema contains 14 `$defs`.

The `$defs` closure reachable from `oneOf` contains 12 definitions.

The following two definitions have zero inbound `$ref`:

- `prefix`
- `participant`

They are marked:

`UNREACHABLE-IN-1.2.17`

The `prefix` shape is duplicated inline in branches 0, 1, and 4.

Per-definition `required` counts:

| `$defs` | Required count |
|---|---:|
| `commonEnvelope` | 25 |
| `opaqueRef` | 0 |
| `sha256` | 0 |
| `prefix` | 4 |
| `ownerSnapshot` | 18 |
| `participant` | 0 |
| `ownerAdmissionBinding` | 18 |
| `ownerLocalAdmissionMember` | 25 |
| `ownerSnapshotRoot` | 13 |
| `ownerSnapshotRoots` | 3 |
| `cocParticipantMember` | 9 |
| `ownerSpecificHighWatersI` | 6 |
| `ownerSpecificHighWatersD` | 8 |
| `ownerSpecificHighWatersC` | 5 |

The 12 reachable definitions contain 94 distinct `required` field names.

Thirty-seven of those names never appear as quoted string literals in `unified_1_2_17_specs.rs`:

```text
admission_count
admission_high_water
admission_state
attempt_high_water
barrier_generation
barrier_root
dependency_closure_cursor
dependency_closure_root
effect_boundary
final_request_boundary_generation
forget_fence_generation_high_water
member_kind
operation_digest
operation_identity_ref
owner
owner_admission_bindings
owner_entry_digest
owner_entry_kind
owner_entry_ref
owner_snapshot_membership_proof_digest
owner_snapshot_membership_proof_ref
participant_owner
permission_epoch
producer_domain_inventory_epoch_ref
producer_registration_high_water
provider_attempt_high_water
provider_idempotency_namespace_ref
provider_outcome_high_water
receipt_consume_high_water
receipt_issue_high_water
registry_snapshot_digest
relevant_entry_set_root
request_count
request_high_water
reservation_high_water
scope_binding_digest
work_item_high_water
```

**Historical count drift:**

An earlier lane reported and pinned `95 / 38` in a boundary test on branch `test(bmcp-protocol)/defs-plane-truth-gate`, commit `673167ac8e`.

That commit is based on `35c65930b9`, before `b5c4eb5420` (#1999). The latter renamed the field in:

`$defs/ownerSnapshot/allOf/0/then/properties/owner_specific_high_waters/required`

from:

`inventory_epoch_ref`

to:

`producer_domain_inventory_epoch_ref`

Therefore, the correct counts at the current measured HEAD `cf80fd99f4` are:

- 94 distinct required field names.
- 37 names absent from the generated table.

The `673167ac8e` projection still contains `inventory_epoch_ref`, a name that no longer exists in the schema. That boundary-test constant must be corrected when the gate branch is rebased.

This proposal treats **94 / 37** as the current fact and does not repeat 95 / 38 as a current measurement.

### 2.4 Root dispatch state: 11 is not 11

In `crates/bmcp-protocol/src/lib.rs`:

- `DispatchMessage` has 23 variants.
- They cover 22 `message_type` strings.
- There is also a `Unified1217Validated` variant.

`validation_state()` is at 1786–1800:

| Lines | Variant | State |
|---|---|---|
| 1788–1791 | `AppliedDeliveryEvidenceRecorded` | `SemanticallyValidated` |
| 1792 | `Unified1217Validated` | `SemanticallyValidated` |
| 1794–1796 | `StoragePreparedParticipantReceipt` | `StructurallyParsed` |
| 1798 | `_` | `RootDiscriminatorOnly` |

The remaining 20 variants fall through to `_ => RootDiscriminatorOnly`.

Consequently, the claim that “11 types remain `RootDiscriminatorOnly`” is wrong for two independent reasons:

1. The 11 unified 1.2.17 families are already routed to `Unified1217Validated` and are no longer `RootDiscriminatorOnly`.
2. Of the 11 legacy (non-unified) types, only 9 are `RootDiscriminatorOnly`, because `APPLIED_DELIVERY_EVIDENCE_RECORDED` and `Storage.PreparedParticipantReceipt` have their own paths.

The 11 legacy types are:

1. `APPLIED_DELIVERY_EVIDENCE_RECORDED`
2. `COC_PARTICIPANT_MANIFEST`
3. `I_JF10_TERMINAL_DECISION_OBSERVED`
4. `OWNER_ADMISSION_ENTRY`
5. `OWNER_ADMISSION_SNAPSHOT_ATTESTATION`
6. `OWNER_GATE_RELEASE_ATTESTATION`
7. `RECOVERY_CUTOFF_BATCH`
8. `RECOVERY_JOIN_PROOF`
9. `STORAGE_JF10_PARTICIPANT_RESOLVED`
10. `Storage.PreparedParticipantReceipt`
11. `Storage.StorageResolutionProof`

### 2.5 Of the 9 legacy root-dispatch gaps, only 3 are exactly expressible by the current engine

Criterion:

> “Expressible” means that the authoritative subschema pinned in `protocol-index.md` contains no root-level construct outside the current engine vocabulary and no root-level enum/const field outside the root `required` set.

The current engine's expressible root-level vocabulary is limited to:

- `required` collected over the `allOf` / `$ref` closure.
- `additionalProperties: false`.
- `enum`.
- `const` on a required root field.
- `if/then.required`.
- `then.not.required`.
- `then.properties.X.const`.

This is an envelope-plane-only assessment. The nested plane is the subject of this proposal.

**Three expressible types:**

| Type | Pinned authoritative subschema | Root required count |
|---|---|---:|
| `OWNER_GATE_RELEASE_ATTESTATION` | `bmcp.recovery-cutoff-1.0.5.schema.json#/$defs/gateRelease` | 26 |
| `RECOVERY_CUTOFF_BATCH` | `bmcp.recovery-cutoff-1.0.5.schema.json#/$defs/recoveryBatch` | 18 |
| `RECOVERY_JOIN_PROOF` | `bmcp.recovery-join-1.0.2.schema.json#/` | 29 |

All three use `additionalProperties: false`.

**The other six non-expressible types and their exact blockers:**

| Type | Pinned authoritative subschema | Blocker (relative pointer / keyword) |
|---|---|---|
| `COC_PARTICIPANT_MANIFEST` | `bmcp.recovery-cutoff-1.0.5.schema.json#/$defs/participantManifest` | `/allOf/0/then/properties/participant_entries/maxItems`; `/allOf/0/then/properties/participant_count/const` (numeric); `/allOf/1/then/properties/participant_entries/minItems` |
| `I_JF10_TERMINAL_DECISION_OBSERVED` | `bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json#/oneOf/2` | `/allOf/0/else`; `additionalProperties: true`; 11 top-level enum fields not in `required` |
| `OWNER_ADMISSION_ENTRY` | `bmcp.recovery-cutoff-1.0.5.schema.json#/$defs/admissionEntry` | `/allOf/1/then/not/anyOf` (plus `/allOf/0/then/not/required`) |
| `OWNER_ADMISSION_SNAPSHOT_ATTESTATION` | `bmcp.recovery-cutoff-1.0.5.schema.json#/$defs/ownerSnapshot` | `/allOf/0/then/properties/request_members/maxItems`; `/allOf/0/then/properties/request_member_count/const`; `/allOf/1/then/properties/request_members/minItems`; `/allOf/2…`; `/allOf/3…`; plus `/properties/request_members/items/allOf/1/properties/owner_entry_kind/const` (depth ≥ 2) |
| `STORAGE_JF10_PARTICIPANT_RESOLVED` | `bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json#/oneOf/3` | `/allOf/0/else`; `additionalProperties: true`; 10 top-level enum fields not in `required` |
| `Storage.StorageResolutionProof` | `bmcp.storage-prepared-participant-proof-1.0.0.schema.json#/$defs/storageResolutionMessage` | `/allOf/0/then/properties/signature_envelope/properties/payload_type/const` (depth ≥ 2) |

## 3. Schema-selection pin rule

Schema selection MUST use the pin in `08-bmcp-protocol/protocol-index.md` as its sole authoritative entry point. It MUST NOT infer authority from filename ordering or version numbers.

### Three-step rule

1. Locate the row for the `message_type` in the `## Message types` table of `08-bmcp-protocol/protocol-index.md`. The table has 22 rows, one per type.

2. Read the backticked `schemas/<file>.json` and the JSON pointer following `—`.

   - If the pointer ends with `/properties/message_type/const`, strip that suffix to obtain the definition subschema.
   - If it does not end with that suffix, such as `#/oneOf/2`, use the pointer as-is.
   - If a second pointer follows `;` in the same cell, it is a repeated conditional guard inside the same file, not a second version.

3. Assert that the subschema at that pointer actually contains:

   `properties.message_type.const`

   and that its value equals the target `message_type`.

   If the assertion fails, fail closed. Never fall back to filename ordering or the highest version number.

### Four measured counterexamples

**Counterexample 1: Lexicographic selection is wrong for `COC_RECOVERY_CUTOFF_BATCH`**

- The type appears in 18 files.
- It has 3 distinct root `required` sets, of lengths 12, 15, and 18.
- Sorting filenames ascending and selecting the last file selects `bmcp.coc-jf10-unified-1.2.9.schema.json`, which belongs to the length-15 family.
- The authoritative pin is `bmcp.coc-jf10-unified-1.2.17.schema.json#/oneOf/0`.

Therefore, the lexicographically last file is not authoritative.

**Counterexample 2: Newest-file selection fails for `COC_PARTICIPANT_MANIFEST`**

- The type appears in 6 files.
- It has 3 distinct root `required` sets, of lengths 15, 15, and 18.
- The authoritative pin is `bmcp.recovery-cutoff-1.0.5.schema.json#/$defs/participantManifest`.
- `bmcp.coc-jf10-unified-1.2.17.schema.json` does not define this type at all.

Therefore, selecting the newest file yields no definition.

**Counterexample 3: Required-field count cannot distinguish `RECOVERY_CUTOFF_BATCH` schemas**

- The type appears in 6 files.
- It has 2 distinct root `required` sets.
- Both sets have length 18.
- The authoritative pin is `bmcp.recovery-cutoff-1.0.5.schema.json#/$defs/recoveryBatch`.

Therefore, comparing required-field counts alone cannot identify the correct schema.

**Counterexample 4: Equal counts also occur for `I_JF10_TERMINAL_DECISION_OBSERVED`**

- The type appears in 2 files.
- It has 2 distinct root `required` sets.
- Both sets have length 40.

Therefore, equal field counts do not establish schema equivalence.

**Decision:** The generator MUST follow the protocol-index pin and verify consistency between the pointer and `message_type.const`. Invalid pins MUST stop generation. No heuristic fallback is permitted.

## 4. Engine capability matrix

This matrix evaluates only the current `unified_1_2_17` engine's support for the listed constructs.

| JSON Schema construct | Real usage in this repository (file + JSON pointer) | Supported by the current engine (yes/no) | Implementation site (`unified_1_2_17.rs` line range) when supported | Evidence / counterexample |
|---|---|---|---|---|
| `else` | 1.2.17: No usage in the current schema. Other artifacts: `bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json#/oneOf/2/allOf/0/else`; `…/oneOf/3/allOf/0/else`; `bmcp.recovery-join-1.0.2.schema.json#/$defs/ownerSnapshot/allOf/0/else` and `/allOf/1/else` | no | None | `gen_branch_specs.py:48-77` does not read `else`, so it is silently dropped. Do not invent a current-1.2.17 counterexample. |
| `then.not.anyOf` | 1.2.17: No usage in the current schema; all 5 `not` nodes are `not.required`. Other artifact: `bmcp.recovery-cutoff-1.0.5.schema.json#/$defs/admissionEntry/allOf/1/then/not/anyOf` | partially | `unified_1_2_17.rs:163-167`; generator `gen_branch_specs.py:68` | Only `then.not.required` is supported. `then.not.anyOf` is not read and is silently dropped. Do not invent a current-1.2.17 counterexample. |
| Nested `properties.X.required` | 1.2.17: `#/oneOf/0/allOf/1/properties/prefix/required`; `#/oneOf/0/allOf/1/properties/owner_snapshots/required`; `#/oneOf/1/allOf/1/properties/prefix/required`; `#/oneOf/4/allOf/1/properties/prefix/required`; `#/$defs/ownerSnapshot/allOf/0/then/properties/owner_specific_high_waters/required`; `#/$defs/ownerSnapshot/allOf/1/then/properties/owner_specific_high_waters/required`; `#/$defs/ownerSnapshot/allOf/2/then/properties/owner_specific_high_waters/required` | no | None; the current root-only check is `129–133` | `owner_snapshots: {}` is rejected by the schema because `I`, `D`, and `C` are missing at `/owner_snapshots`, but accepted by the engine. `owner_snapshots: {"I": {}}` produces 18 required errors at `/owner_snapshots/I` (plus one root-level artefact), but is accepted by the engine. |
| Numeric `const` / `maxItems` | 1.2.17: No usage in the current schema. Numeric `const` = 0; `maxItems` = 0. Other artifacts: `bmcp.recovery-cutoff-1.0.5.schema.json#/$defs/participantManifest/allOf/0/then`; `#/$defs/ownerSnapshot/allOf/0/then` | no | None; `Trigger::Const(&'static str)` is in `unified_1_2_17_specs.rs:12-17` | `Trigger::Const` can carry strings only; there is no `maxItems` representation. No current-1.2.17 counterexample. |
| Depth-2 `const` | 1.2.17: No syntactic depth-2 const; instance-level depth 2 occurs through `#/$defs/ownerSnapshot/allOf/{0,1,2}/if/properties/owner/const`, evaluated at `/owner_snapshots/<key>/owner` | no | None; `trigger_matches` reads only the root object at `97–107`, with its call site at `154–157` | Set `/owner_snapshots/I/owner` to `D`. The schema then requires the D-shaped fields at `/owner_snapshots/I/owner_specific_high_waters` (including `producer_registration_high_water`), while the engine accepts the instance. |
| `allOf`-nested `if` / `then` | 1.2.17: 20 sites, including `#/oneOf/10/allOf/1/allOf/0/if` | yes | `unified_1_2_17.rs:154-181`; generator recursion at `gen_branch_specs.py:39-45` | Set `provider_outcome = HANDOFF_ACCEPTED` and remove `provider_outcome_evidence_ref`. The engine reports `C_PROVIDER_OUTCOME_RECORDED: missing required field provider_outcome_evidence_ref`. |
| `$defs` ↔ `$defs` `$ref` | 1.2.17: For example, `#/$defs/ownerSnapshotRoots/properties/I/$ref` → `#/$defs/ownerSnapshotRoot`; see the `$defs` reference census in section 2.6 | no | None; the table has no `$defs` concept and the runtime does not resolve `$ref` | `owner_snapshot_roots: {}` is rejected by the schema because `I`, `D`, and `C` are missing, but accepted by the engine. Removing `/owner_snapshots/I/owner_specific_high_waters/receipt_issue_high_water` causes a schema `required` error at that location, but the engine accepts. |

### Capability evidence

Current runtime behavior:

- 118: requires the root to be a JSON object.
- 119–123: reads root `message_type`.
- 124–127: performs exact lookup in `specs::BRANCHES`.
- 129–133: checks the presence of `envelope_required ∪ branch_required` only on the root object.
- 135–144: checks root-field enums.
- 146–152: rejects root fields not in `spec.declared`.
- 154–181: evaluates conditionals triggered by root fields and checks `then_required`, `then_forbidden`, and `then_consts`.
- 183–187: unconditionally reports `conditionals_total = conditionals_evaluated = spec.conditions.len()`.

`trigger_matches` at 97–107 supports exactly:

- `Const(&str)`
- `Enum(&[&str])`
- `IsNull`
- `IsString`

Generated-table declarations:

- `Trigger`: `unified_1_2_17_specs.rs:12`
- `ConditionSpec`: `unified_1_2_17_specs.rs:20`
- `BranchSpec`: `unified_1_2_17_specs.rs:31`
- `BRANCHES`: `unified_1_2_17_specs.rs:40`

The structures contain:

- `ConditionSpec`: only `path`, `field`, `trigger`, `then_required`, `then_forbidden`, and `then_consts`.
- `BranchSpec`: only `message_type`, `envelope_required`, `branch_required`, `declared`, `enums`, and `conditions`.

Consequently, the existing table structure cannot express nested `$defs` nodes or reference relationships.

### 1.2.17 keyword census

The following are the permitted measured keyword-usage facts for 1.2.17:

| Construct | Measured count and location |
|---|---|
| `if` | 20 |
| `then` | 20 |
| `else` | 0 |
| `not` | 5, all of shape `{"required": [...]}` |
| `const` | 34, all strings |
| Numeric `const` | 0 |
| `maxItems` | 0 |
| `minItems` | 2 |
| `pattern` | 72 |
| Nested `properties.X.required` | 7 |
| `allOf` items carrying `if` / `then` | 20 |
| Syntactic depth ≥ 2 `const` | 0 |

The five `not` nodes are:

```text
#/oneOf/8/allOf/2/then/not
#/oneOf/8/allOf/3/then/not
#/oneOf/10/allOf/1/allOf/2/then/not
#/oneOf/10/allOf/7/then/not
#/$defs/participant/oneOf/1/allOf/1/then/not
```

The two `minItems` occurrences are:

```text
#/oneOf/4/allOf/1/properties/owner_release_refs/minItems = 3
#/$defs/cocParticipantMember/properties/owner_admission_bindings/minItems = 0
```

The seven nested `required` locations are:

```text
#/oneOf/0/allOf/1/properties/prefix/required
  [coordinator_epoch, coordinator_index, entry_digest, committed_configuration_epoch]

#/oneOf/0/allOf/1/properties/owner_snapshots/required
  [I, D, C]

#/oneOf/1/allOf/1/properties/prefix/required
  [coordinator_epoch, coordinator_index, entry_digest, committed_configuration_epoch]

#/oneOf/4/allOf/1/properties/prefix/required
  [coordinator_epoch, coordinator_index, entry_digest, committed_configuration_epoch]

#/$defs/ownerSnapshot/allOf/0/then/properties/owner_specific_high_waters/required
  [receipt_issue_high_water, receipt_consume_high_water, producer_domain_inventory_epoch_ref, registry_snapshot_digest, relevant_entry_set_root]

#/$defs/ownerSnapshot/allOf/1/then/properties/owner_specific_high_waters/required
  [producer_registration_high_water, work_item_high_water, attempt_high_water, barrier_generation, barrier_root]

#/$defs/ownerSnapshot/allOf/2/then/properties/owner_specific_high_waters/required
  [reservation_high_water, provider_attempt_high_water, provider_outcome_high_water]
```

The 20 `allOf`-nested conditional locations are:

```text
#/oneOf/7/allOf/2/if
#/oneOf/8/allOf/2/if
#/oneOf/8/allOf/3/if
#/oneOf/10/allOf/1/allOf/0/if
#/oneOf/10/allOf/1/allOf/1/if
#/oneOf/10/allOf/1/allOf/2/if
#/oneOf/10/allOf/1/allOf/3/if
#/oneOf/10/allOf/2/if
#/oneOf/10/allOf/3/if
#/oneOf/10/allOf/4/if
#/oneOf/10/allOf/5/if
#/oneOf/10/allOf/6/if
#/oneOf/10/allOf/7/if
#/oneOf/10/allOf/8/if
#/oneOf/10/allOf/9/if
#/$defs/ownerSnapshot/allOf/0/if
#/$defs/ownerSnapshot/allOf/1/if
#/$defs/ownerSnapshot/allOf/2/if
#/$defs/participant/oneOf/1/allOf/0/if
#/$defs/participant/oneOf/1/allOf/1/if
```

The dominant value among the 72 `pattern` occurrences is:

```text
^[0-9a-f]{64}$
```

Instance-level depth-2 owner consts occur through `$ref` at:

```text
#/$defs/ownerSnapshot/allOf/0/if/properties/owner/const
#/$defs/ownerSnapshot/allOf/1/if/properties/owner/const
#/$defs/ownerSnapshot/allOf/2/if/properties/owner/const
```

Their values are `I`, `D`, and `C`, evaluated at:

```text
/owner_snapshots/<key>/owner
```

`$defs`-to-`$defs` references:

- `commonEnvelope` → `sha256` (2 occurrences).
- `ownerSnapshot` → `ownerSpecificHighWatersI`, `ownerSpecificHighWatersD`, and `ownerSpecificHighWatersC` (one per `oneOf` arm), and → `sha256` (1 occurrence).
- `ownerSnapshotRoots` → `ownerSnapshotRoot` (3 occurrences).
- `cocParticipantMember` → `ownerAdmissionBinding` (1 occurrence).
- `ownerAdmissionBinding` and `ownerLocalAdmissionMember` → `opaqueRef` / `sha256` on ref/digest fields.
- `ownerSnapshotRoot` → `opaqueRef` / `sha256`.
- `ownerSpecificHighWaters*` → none.

Drift usages in other artifacts are limited to:

- `else`: `bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json#/oneOf/2/allOf/0/else`, `#/oneOf/3/allOf/0/else`; `bmcp.recovery-join-1.0.2.schema.json#/$defs/ownerSnapshot/allOf/0/else`, `/allOf/1/else`.
- `then.not.anyOf`: `bmcp.recovery-cutoff-1.0.5.schema.json#/$defs/admissionEntry/allOf/1/then/not/anyOf`.
- Numeric `const` and `maxItems`: `bmcp.recovery-cutoff-1.0.5.schema.json#/$defs/participantManifest/allOf/0/then` and `#/$defs/ownerSnapshot/allOf/0/then`.
- Depth ≥ 2 `const`: `bmcp.recovery-cutoff-1.0.5.schema.json#/$defs/ownerSnapshot/properties/request_members/items/allOf/1/properties/owner_entry_kind/const`; `bmcp.storage-prepared-participant-proof-1.0.0.schema.json#/$defs/preparedReceiptMessage/allOf/0/then/properties/signature_envelope/properties/payload_type/const`.

These other-artifact usages are for drift assessment only and must not be represented as current 1.2.17 usage.

## 5. Evidence harness

### 5.1 Harness structure

Use a temporary Rust integration test:

```text
crates/bmcp-protocol/tests/m09o_scratch.rs
```

Test entry point:

```text
nested_plane_counterexamples
```

Reproduction command:

```powershell
$env:CARGO_TARGET_DIR='<private target dir>'
cargo test -p bmcp-protocol --test m09o_scratch nested_plane_counterexamples -- --nocapture
```

Each counterexample in the harness follows the same pattern:

1. Construct a schema-valid minimal baseline for the relevant branch.
2. Validate the baseline with Draft 2020-12 `jsonschema`.
3. Apply exactly one mutation targeting the construct under test.
4. Validate the mutation with `jsonschema` and confirm that it fails because of the target constraint.
5. Feed the same mutation to the real Rust validator.
6. For known current defects, assert that the engine accepts the schema-invalid input; for supported conditionals, assert that the engine rejects an input missing the conditionally required field.

The harness file is deleted before the commit. This proposal therefore reproduces the assertion text and counterexample structures directly. The temporary test file is not a deliverable.

### 5.2 Matrix counterexample construction

| Matrix construct | Baseline and mutation | Schema assertion | Engine assertion |
|---|---|---|---|
| `else` | No current 1.2.17 usage | No current-schema counterexample is constructed | Not applicable; the generator does not read `else` |
| `then.not.anyOf` | No current 1.2.17 usage | No current-schema counterexample is constructed | Not applicable; only `then.not.required` has a representation |
| Nested `required` | Branch-0 baseline; set `owner_snapshots` to `{}` | Missing `I`, `D`, and `C` at `/owner_snapshots` | `validate_unified_1_2_17_envelope_report(...)` returns `Ok(...)` |
| Nested `required`, one level deeper | Branch-0 baseline; set `owner_snapshots` to `{"I": {}}` | 18 required errors at `/owner_snapshots/I` (plus one root-level artefact) | Returns `Ok(...)` |
| Numeric `const` / `maxItems` | No current 1.2.17 usage | No current-schema counterexample is constructed | Not applicable |
| Depth-2 `const` | Branch-0 baseline; set `/owner_snapshots/I/owner` to `D` | D-shaped fields are required at `/owner_snapshots/I/owner_specific_high_waters` | Returns `Ok(...)` |
| `allOf`-nested `if/then` | Set `provider_outcome = HANDOFF_ACCEPTED`; remove `provider_outcome_evidence_ref` | Conditional requires a field that is missing | Engine returns a rejection identifying missing `provider_outcome_evidence_ref` |
| `$defs` `$ref` | Branch-1 baseline; set `owner_snapshot_roots` to `{}` | Missing `I`, `D`, and `C` at `/owner_snapshot_roots` | Returns `Ok(...)` |
| `$defs` `$ref`, nested field | Branch-0 baseline; remove `/owner_snapshots/I/owner_specific_high_waters/receipt_issue_high_water` | Required constraint fails at the corresponding object | Returns `Ok(...)` |

Unified engine counterexample assertion semantics:

```rust
assert!(validate_unified_1_2_17_envelope_report(&mutated).is_ok());
```

This assertion is used for the confirmed schema-invalid / engine-accepted counterexamples.

For the supported `allOf`-nested conditional path, the assertion semantics are:

```rust
assert!(validate_unified_1_2_17_envelope_report(&mutated).is_err());
```

The error must identify:

```text
C_PROVIDER_OUTCOME_RECORDED: missing required field provider_outcome_evidence_ref
```

These are documented assertion semantics, not claims that the assertions exist in a committed test.

## 6. Recommendation

**Single recommendation: Expand the reachable `$defs` plane into explicit nested nodes at generation time, and make the runtime recursively evaluate those nodes.**

This should be implemented as a natural extension of the envelope-plane generator → generated table → runtime pipeline.

### 6.1 Target structure

At generation time:

1. Read the authoritative pin from `protocol-index.md`.
2. Resolve the corresponding authoritative subschema.
3. Expand reachable schema through `allOf`, `$ref`, and nested `properties`.
4. Encode nested objects, array elements, reference targets, and their constraints as explicit generated nodes.
5. Preserve source pointers for auditability, diagnostics, and tests.
6. Fail closed on keywords that cannot be represented.

The generated table must be able to express:

- Root and nested objects.
- Arrays and item schemas.
- Nested `required`.
- Nested enum and const.
- Nested conditionals and their trigger paths.
- `minItems` and `maxItems`.
- String `pattern`.
- Constraint nodes produced by expanding `$ref`.

At runtime:

1. Start validation at the root object.
2. Traverse nested objects and arrays according to generated nodes.
3. Enforce the constraints declared on each node.
4. Evaluate `if/then` according to the trigger path.
5. Report errors using concrete instance paths.
6. Reject unsupported generated nodes rather than silently ignoring them.

### 6.2 Why not a runtime generic JSON-Schema engine?

The proposal does not select a generic JSON-Schema engine as the runtime replacement.

Reasons:

- The project already has a dedicated generated table and dedicated validator.
- The measured gaps have been localized to concrete `$defs`, nested required fields, conditionals, patterns, and `$ref` paths.
- Generation-time expansion converts the authoritative schema into an auditable, testable project-specific representation.
- This approach preserves an explicit relationship between pin provenance and the generated table.
- In the current measurement, `jsonschema` 4.26 has a harness limitation involving `unevaluatedProperties` for branch 10. That cross-check therefore does not provide a basis for treating it as a proven universal runtime replacement.

This is not a claim that generic JSON-Schema engines lack capability. It is the implementation boundary selected by this proposal.

### 6.3 Why not required-only validation of `$defs`?

The proposal does not select a design that expands only `$defs` required fields.

Reasons:

- The measured defects are not limited to `required`.
- The current schema contains 72 `pattern` occurrences.
- The current schema contains 2 `minItems` occurrences.
- Nested owner fields have enum constraints and depth-2 const behavior instantiated through `$ref`.
- Required-only validation cannot enforce nested enum, const, pattern, array-length, and conditional constraints.
- It cannot provide complete, decidable validation of the schema's nested plane.

Required-only validation could serve as a limited transitional measure, but it is not the target implementation.

### 6.4 Explicitly unfixed items

The recommended design does not automatically fix:

- `format: date-time` semantics.
- Cross-field semantics.
- Authority or authenticity verification.
- Transport behavior.
- Canonical current version declaration.
- Consolidation or elimination of duplicate schema definitions.
- Activation of the two unreachable definitions, `prefix` and `participant`.

## 7. Boundary and non-goals

This proposal is strictly limited to a schema-driven structural-validation extension.

The following are out of scope:

1. **`format: date-time` semantics.** No new time-format parsing, timezone semantics, or temporal-validity checks.

2. **Additional cross-field semantics.** Only conditional constraints declared by the schema itself are enforced. No cross-field rules outside the schema are introduced.

3. **Owner object-key consistency semantics.** The statement that “the nested owner field must equal its object key” remains a semantic obligation. Recursive structural validation does not automatically establish it.

4. **Authority / authenticity.** No signature-authenticity, authoritative-principal, or source-authenticity verification.

5. **Transport.** No message-transport or transport-layer changes.

6. **Canonical version.** No declaration that 1.2.17 is canonical current.

7. **Duplicate-definition governance.** Duplicate schema definitions across artifacts are not merged or eliminated. The authoritative subschema is selected through the pin only.

8. **Unreachable-definition activation.** `prefix` and `participant` are not activated. They remain definitions marked `UNREACHABLE-IN-1.2.17`.

9. **Automatic registration of legacy types.** This proposal does not claim that complete validation has already been implemented for the six non-expressible legacy types.

10. **Full generic JSON-Schema implementation.** The proposal covers the explicitly measured schema usage surface and does not claim to implement every Draft 2020-12 keyword.

## 8. Owner decisions still open

The following decisions are not determined by the supplied facts. Each has an explicit default that can be used to proceed.

### 1. Should the nested plane land in the same change as the envelope extension?

- Option A: Yes. Extend envelope and nested-plane support in one generator change.
- Option B: No. Land the envelope extension first and implement the nested plane separately.
- **Default: A.**

Reason: The current generator, generated table, and runtime form one validation pipeline. Splitting the work would leave the measured nested-validation gap in place.

### 2. Must generation fail when a future artifact contains an unsupported keyword?

- Option A: Yes. Fail closed immediately on an unsupported keyword.
- Option B: No. Ignore unsupported keywords and continue generation.
- **Default: A.**

Reason: The current `else` and `then.not.anyOf` cases demonstrate that silent dropping creates capability drift between the generated table and the schema.

### 3. Should the two unreachable definitions remain in the generated inventory?

- Option A: Keep them and mark them explicitly as `UNREACHABLE`.
- Option B: Remove them from the generated inventory.
- **Default: A.**

Reason: Keeping them visible prevents the distinction between a nonexistent definition and an unreachable definition from being lost, without activating their validation.

### 4. Should the six non-expressible legacy types be registered as `UNVALIDATED` first?

- Option A: Yes. Explicitly register the validation gaps.
- Option B: No. Wait until the engine extension is complete before registering them.
- **Default: A.**

Reason: Explicit registration keeps uncovered types visible instead of allowing missing registration to be mistaken for completed validation.

These defaults are the implementation defaults of this proposal. The Owner may explicitly override any default with a binary decision.

## 9. Acceptance criteria

Every criterion below must produce a decidable true/false result through a test.

### AC-01: Required-field completeness for reachable `$defs`

For every `$defs` definition reachable from `oneOf` that contains `required`:

- Construct an instance satisfying the other constraints.
- Remove one required field at a time.
- Assert that the validator rejects the instance.
- Assert that the error contains the name of the removed field.

The two unreachable definitions are excluded from this reachable-definition assertion.

### AC-02: `owner_snapshots` depth-1 required

Input:

```json
"owner_snapshots": {}
```

Assert:

- The instance is schema-invalid.
- The engine rejects it.
- Diagnostics identify missing `I`, `D`, and `C`.

### AC-03: `owner_snapshots.I` depth-2 required

Input:

```json
"owner_snapshots": {
  "I": {}
}
```

Assert:

- The instance is schema-invalid.
- The engine rejects it.
- Diagnostics contain the missing field names.
- The required constraints at this location are covered.

### AC-04: `owner_snapshot_roots` depth-1 required

Input:

```json
"owner_snapshot_roots": {}
```

Assert:

- The instance is schema-invalid.
- The engine rejects it.
- Diagnostics identify missing `I`, `D`, and `C`.

### AC-05: Depth-2 owner const / enum

Construct an invalid enum value for `owner_snapshots.I.owner` and an owner-specific high-waters instance with `owner = D`.

Assert:

- An invalid owner value is rejected.
- When `owner = D`, the D-branch conditional constraints are enforced.
- Removing a D-branch required field causes rejection.
- The error identifies the relevant instance path and field name.

### AC-06: `minItems` for `owner_release_refs`

Set `owner_release_refs` to an empty array:

```json
"owner_release_refs": []
```

Assert:

- The instance is schema-invalid.
- The engine rejects it.
- The error identifies the `minItems` constraint.

The schema's `minItems` value for this field is 3.

### AC-07: Scalar `pattern`

Set `manifest_content_digest` to a string that does not satisfy:

```text
^[0-9a-f]{64}$
```

Assert:

- The instance is schema-invalid.
- The engine rejects it.
- The error identifies `manifest_content_digest`.

### AC-08: Array item schema

Construct `manifest_members` so that its first element violates the item schema.

Assert:

- The instance is schema-invalid.
- The engine rejects it.
- The error is located at `/manifest_members/0`.

### AC-09: Preserve existing `allOf`-nested conditional support

Set:

```text
provider_outcome = HANDOFF_ACCEPTED
```

Remove:

```text
provider_outcome_evidence_ref
```

Assert:

- The engine rejects the instance.
- The error contains:

```text
C_PROVIDER_OUTCOME_RECORDED: missing required field provider_outcome_evidence_ref
```

### AC-10: Schema pin consistency

The generated table must:

1. Obtain the pin for the message type from `protocol-index.md`.
2. Resolve the subschema at the pinned pointer.
3. Assert that its `properties.message_type.const` equals the target type.
4. Generate the corresponding branch from that subschema.

When constructing an input containing a conflicting duplicate, assert:

- The pinned subschema wins.
- Filename ordering does not change the result.
- The highest version number does not change the result.
- Generation fails if the pinned subschema does not contain the correct `message_type.const`.

### AC-11: Reachable `$ref` closure

For every reference to a reachable `$defs` definition:

- Construct a valid instance of the referenced target schema.
- Remove one required field from the target schema.
- Assert that the engine rejects the instance.
- Assert that the error contains the target field name and instance path.

### AC-12: Fail closed on unknown keywords

Inject a schema construct unsupported by the current generator.

Assert:

- Generation fails.
- The failure identifies the source pointer.
- No apparently successful generated table is produced with the constraint omitted.

### AC-13: Unreachable-definition state

Assert:

- `prefix` exists in the inventory.
- `participant` exists in the inventory.
- Both have status `UNREACHABLE`.
- Neither is activated as a reachable 1.2.17 validation node.

### AC-14: Conditional-count accuracy

Construct inputs containing both triggered and untriggered conditions.

Assert:

- `conditionals_total` equals the total number of generated condition nodes.
- `conditionals_evaluated` counts only condition nodes actually evaluated.
- `evaluated` is not unconditionally set to `total` merely because the branch contains condition nodes.

---

**Proposal conclusion**

Approve a recursive validation capability extension based on generation-time `$defs` expansion, governed by the `protocol-index.md` pin. Preserve the unreachable status of `prefix` and `participant`, fail closed on unsupported future schema constructs, and explicitly register uncovered legacy types as `UNVALIDATED`.

This proposal does not modify the schema, declare a canonical current version, or claim that the runtime implementation has been completed.
