## 8. Validator unification (option C, modification list, versioned contract)

### 8.1 Measured divergence

The probes establish:

- Both validators use exact-set semantics.
- D, I and C Owner allowlists are inconsistent.
- The same snapshot cannot pass both validators.
- `validate_union()` invokes only local `validate_owner_snapshot()`.
- Validator 1.2.17 does not participate in the composed invocation path.

The two validators MUST NOT continue to be described as merely having different but compatible strictness.

This is structural incompatibility.

### 8.2 Design options

| Option | Design | Advantage | Risk |
|---|---|---|---|
| A | Inline the 1.2.17 eight-key D allowlist in composed runtime | Fewer modifications | Duplicate definitions continue to drift |
| B | Make 1.2.17 the sole snapshot validator and delegate composition to it | Single validation implementation | Schema allowlist may still drift from other modules |
| C | Extract shared allowlist constants into a shared module referenced by both implementations | Resolves both definition drift and invocation inconsistency | Requires refactoring and more comprehensive regression tests |

**Recommended option: C — Shared Owner Snapshot Contract Module.**

Reasons:

1. The measured problem includes both incorrect composition dispatch and inconsistent allowlist definitions.
2. Delegation alone cannot prevent other modules from maintaining independent field sets.
3. A shared module provides one source of truth for the composed runtime and independent validator.
4. Schema field registration must also have a single managed source to prevent another schema/Python divergence.

### 8.3 Modification list

The following are real artifact paths supplied in the evidence package. Line numbers refer to the source excerpts supplied in that package. Unprovided full-file line numbers are not inferred.

| File | Function/region | Line range | Modification |
|---|---|---|---|
| `08-bmcp-protocol/runtime_reference/owner_snapshot_contract.py` | New module | New | Define versioned `OWNER_FIELDS`, field-type classifications and schema contract version |
| `08-bmcp-protocol/runtime_reference/unified_manifest_semantics.py` | `validate_owner_snapshot()` | 41–62 | Remove independent hardcoded allowlist and reference shared constants |
| Same | `validate_owner_snapshot_membership_proof_payload()` | 67–119 | Add D typed namespace, ProducerRegistrationHighWater and Fence proof bindings |
| Same | `validate_union()` | 123–190 | Replace generic admission binding at line 157; add dual-high-water and currentness judgments |
| `08-bmcp-protocol/runtime_reference/owner_snapshot_semantics_1_2_17.py` | `OWNER_FIELDS` | 17–31 | Import from shared module while retaining independent validator responsibility |
| Same | `validate_owner_snapshot_1_2_17()` | 39–91 | Use shared allowlist; retain DECIMAL, HEX64 and digest validation |
| `08-bmcp-protocol/schemas/bmcp.recovery-join-1.0.2.schema.json` | `$defs` | NOT_SUPPLIED | Add typed fields and currentness proof schema |
| `08-bmcp-protocol/tests/conformance/recovery_cutoff/test_recovery_join_1_0_2.py` | RJ102 tests | NOT_SUPPLIED | Add new-version fixtures and all dual-run tests |

### 8.4 Shared module contract

The shared module SHOULD define:

```python
CONTRACT_VERSION = "OWNER-SNAPSHOT-CONTRACT-1.2.18"

OWNER_FIELDS = {
    "I": {
        "receipt_issue_high_water",
        "receipt_consume_high_water",
        "permission_epoch",
        "producer_domain_inventory_epoch_ref",
        "registry_snapshot_digest",
        "relevant_entry_set_root",
    },
    "D": {
        "producer_registration_high_water",
        "work_item_high_water",
        "attempt_high_water",
        "barrier_generation",
        "barrier_root",
        "forget_fence_generation_high_water",
        "dependency_closure_cursor",
        "dependency_closure_root",
    },
    "C": {
        "reservation_high_water",
        "provider_attempt_high_water",
        "provider_outcome_high_water",
        "provider_idempotency_namespace_ref",
        "final_request_boundary_generation",
    },
}
```

`1.2.18` is a proposed new contract version. It is not a released version or a factual extension of existing 1.2.17.

The new version MUST undergo schema, runtime, fixture and test consistency verification before it may be declared effective.

### 8.5 Field-set separation

If composed runtime requires additional fields, it MUST NOT insert those extension fields directly into `OWNER_FIELDS`.

The following separation is recommended:

```python
OWNER_FIELDS
OWNER_SNAPSHOT_BASE_FIELDS
OWNER_SNAPSHOT_COMPOSITION_EXTENSION_FIELDS
```

Validation MUST explicitly distinguish:

- Owner-specific fields.
- Snapshot base fields.
- Composition extension fields.

All three sets MUST be managed by the same versioned contract.

Exact-set semantics MUST be retained.

The implementation MUST NOT replace exact-set validation with unconstrained subset/contains checks merely to make both validators pass.

### 8.6 Existing test impact

The following existing tests require fixture updates. Some old fixtures are expected to turn red.

| Test | Expected impact |
|---|---|
| RJ102-01 schema metadata | Update schema metadata and version assertions |
| RJ102-02 exact owner membership proof | Old proof missing D typed binding fields MUST be INVALID |
| RJ102-03 missing snapshot attestation digest | Retain existing negative case |
| RJ102-04 missing anti-rollback anchor | Retain existing negative case |
| RJ102-05 wrong purpose | Retain existing negative case |
| RJ102-06 admission join | D proof fixture MUST add dual-high-water binding |
| RJ102-07 no participant disposition | Same D proof fixture update |
| RJ102-08 owner proof inventory | Update D proof inventory |
| RJ102-09 missing verifier | Retain UNKNOWN |
| RJ102-10 valid owner verifier | Update to complete typed fixture |
| RJ102-11 entry digest mismatch | Retain INVALID |
| RJ102-12 sequence above highwater | Change to exact ProducerRegistrationHighWater cutoff test |
| RJ102-13 UNKNOWN signature result | Retain UNKNOWN |
| RJ102-14 rejected signature | Retain INVALID |

Additional requirements:

1. Old five-key D fixtures in 1.2.17 tests MUST turn red. The incorrect five-key definition MUST NOT be retained merely for fixture compatibility.
2. The I-domain old field name `inventory_epoch_ref` MUST be consistently migrated to `producer_domain_inventory_epoch_ref`.
3. Old three-key C fixtures MUST be supplemented with the extension fields already required by 1.2.17.
4. Any historical-fixture migration through an explicit legacy decoder requires a separately defined migration strategy. A legacy decoder MUST NOT participate in a new-version RecoveryJoin `VALID` judgment.

### 8.7 Version equality

The following equality MUST hold:

```text
Schema Contract Version
    == Shared Owner Snapshot Contract Version
    == Composed Runtime Contract Version
    == Independent Validator Contract Version
```

If any version differs:

- The implementation MUST NOT return `VALID`.
- An explicit version conflict MUST return `INVALID`.
- Missing authoritative version information MUST return `UNKNOWN`.

Further requirements:

1. Schema extensions MUST be registered in the shared module.
2. Any Owner field change MUST synchronously increase the contract version.
3. Modifying only the schema without modifying runtime is prohibited.
4. Modifying only the independent validator without modifying composed runtime is prohibited.
5. Tests MUST generate expected field sets from shared constants.
6. At least one independently hardcoded expected fixture MUST be retained to prevent shared implementation and tests from reproducing the same error.
7. The composed path MUST use the shared validator implementation and MUST NOT duplicate another copy of the validation logic.

## 9. Permanently forbidden combinations

The following combinations MUST produce `INVALID`, regardless of whether their numeric values are equal.

| Forbidden combination | Judgment | Corresponding D control contract §3 |
|---|---|---|
| ProducerRegistrationHighWater substituted for ForgetFenceGeneration | INVALID | They are not interchangeable |
| ForgetFenceGeneration substituted for ProducerRegistrationHighWater | INVALID | They are not interchangeable |
| ProducerRegistrationHighWater compared with CanonicalCommitCursor | INVALID | They are not interchangeable |
| ForgetFenceGeneration compared with CanonicalCommitCursor | INVALID | They are not interchangeable |
| ProducerRegistrationHighWater compared with or substituted for PermissionEpoch | INVALID | They are not interchangeable |
| ProducerRegistrationHighWater substituted for I ProducerDomainInventoryEpoch | INVALID | They are not interchangeable |
| ForgetFenceGeneration substituted for I ProducerDomainInventoryEpoch | INVALID | They are not interchangeable |
| D ProducerWork namespace mixed with ForgetFence namespace | INVALID | Type and namespace are independent |
| D ProducerWork namespace mixed with I inventory namespace | INVALID | Explicitly prohibited by §3 |
| ProducerRegistration namespaces from different Canonical Memory Authorities mixed | INVALID | Authority scopes differ |
| High-water values from different ledger sources substituted because their numbers match | INVALID | Numeric equality does not establish provenance |
| `owner_high_water` differs from the typed snapshot value | INVALID | Snapshot equality fails |
| `evidence.fence_generation` differs from currentness proof | INVALID | Fence cursor binding fails |
| Fence proofs with different `target_set_digest` values mixed | INVALID | ForgetFenceCursor target set differs |
| `lineage_manifest_digest` substituted for `target_set_digest` | INVALID | Digest semantics differ |
| UNKNOWN currentness treated as CURRENT | INVALID | UNKNOWN does not establish currentness |
| Extra fields deleted to make one of the two validators pass | INVALID | Exact-set contract is violated |

Corresponding D control contract §3:

> ProducerRegistrationHighWater is scoped to the ProducerWork Registration Ledger of that Canonical Memory Authority. CanonicalCommitCursor is an independent per-Brain Authority Commit Order/Audit Cursor. Neither is interchangeable with FenceGeneration, PermissionEpoch or I ProducerDomainInventoryEpoch.

H MUST comply with this provision and MUST NOT independently expand the comparison domain of any counter.

## 10. Conformance test vectors V01–V24

### 10.1 Test status

The following vectors are normative design requirements.

**NOT RUN — These vectors have not been executed as part of this design record.**

Suggested test file:

`08-bmcp-protocol/tests/conformance/recovery_cutoff/test_recovery_join_1_0_2.py`

New tests SHOULD be grouped by contract version.

If the actual schema is upgraded to 1.0.3, the file name and test naming MUST migrate accordingly. An old version number MUST NOT conceal a schema change.

### 10.2 Complete test vector table

| ID | Vector name | Exact input change | Expected result | Basis | Test file |
|---|---|---|---|---|---|
| V01 | D producer cutoff below | `owner_local_sequence="4"`; ProducerRegistrationHighWater=`"5"` | VALID | D §3; 1.2.17:82–88 | recovery_join |
| V02 | D producer cutoff equal | `owner_local_sequence="5"`; ProducerRegistrationHighWater=`"5"` | VALID | D §3; 1.2.17:82–88 | recovery_join |
| V03 | D producer cutoff above | `owner_local_sequence="6"`; ProducerRegistrationHighWater=`"5"` | INVALID | D §3; 1.2.17:86–88 | recovery_join |
| V04 | Fence changes, producer fixed | ProducerRegistrationHighWater=`"5"`` unchanged; FenceGeneration changes from `"3"` to `"4"`, both with corresponding valid Fence proofs | VALID; member cutoff judgment unchanged | D §3; ForgetFenceCursor semantics | recovery_join |
| V05 | Producer changes, fence fixed | FenceGeneration=`"3"` unchanged; ProducerRegistrationHighWater changes from `"5"` to `"4"`; local sequence=`"5"` | INVALID | D §3; 1.2.17:86–88 | recovery_join |
| V06 | Fence substituted as producer cutoff | `owner_high_water="3"`; FenceGeneration=`"3"`; ProducerRegistrationHighWater=`"5"` | INVALID | D §3; 1.2.17:82–88 | recovery_join |
| V07 | Producer substituted as fence generation | `evidence.fence_generation="5"`; `proof.fence_generation="3"` | INVALID | D §3; ForgetFenceCursor semantics | recovery_join |
| V08 | Producer namespace mismatch | `proof.owner_sequence_namespace="namespace-A"`; `snapshot.producer_registration_sequence_namespace_ref="namespace-B"` | INVALID | D §3; namespace binding | recovery_join |
| V09 | Fence namespace mismatch | `evidence.forget_fence_namespace_ref="fence-A"`; `proof.forget_fence_namespace_ref="fence-B"` | INVALID | D §3; ForgetFenceCursor semantics | recovery_join |
| V10 | Producer non-decimal | `snapshot.producer_registration_high_water="NOT_A_NUMBER"` | INVALID | 1.2.17:86–88 | recovery_join |
| V11 | Fence non-decimal | `snapshot.forget_fence_generation_high_water="NOT_A_NUMBER"` | INVALID | 1.2.17 numeric validation principle | recovery_join |
| V12 | Same value, different source | `owner_high_water="5"`; `snapshot.producer_registration_high_water="5"`; namespace points to another ledger | INVALID | D §3 | recovery_join |
| V13 | Generic/specific mismatch | `proof.owner_high_water="6"`; `proof.producer_registration_high_water="5"` | INVALID | D §3; snapshot equality | recovery_join |
| V14 | Missing fence currentness | Remove `forget_fence_currentness_proof_ref` | UNKNOWN | D latest applicable Fence requirement | recovery_join |
| V15 | Stale fence | `currentness_status="STALE"` | STALE | D §3; latest applicable Fence | recovery_join |
| V16 | Dual-validator same fixture | Invoke composed validator and independent validator separately with the same complete D fixture | Both MUST return the same result | 1.2.17:49–91; composed runtime:123–139 | recovery_join + owner_snapshot_semantics |
| V17 | D allowlist exact equality | Delete `dependency_closure_root` | INVALID | 1.2.17:63–65 | owner_snapshot_semantics |
| V18 | I allowlist alignment | Use the complete set containing `producer_domain_inventory_epoch_ref` and `permission_epoch` | Both validators MUST return the same result | 1.2.17:17–21 | recovery_join |
| V19 | C allowlist alignment | Add `provider_idempotency_namespace_ref` and `final_request_boundary_generation` | Both validators MUST return the same result | 1.2.17:27–30 | recovery_join |
| V20 | Fence generation beyond highwater | `forget_fence_generation="6"`; high-water=`"5"` | INVALID | ForgetFence namespace monotonicity | recovery_join |
| V21 | Target digest mismatch | `evidence.target_set_digest` differs from `currentness_proof.target_set_digest` | INVALID | D ForgetFenceCursor tuple | recovery_join |
| V22 | UNKNOWN signature | Fence currentness proof signature verifier returns UNKNOWN | UNKNOWN | Existing RJ102-13 semantics | recovery_join |
| V23 | Missing producer namespace | Delete `snapshot.producer_registration_sequence_namespace_ref` | UNKNOWN | Namespace authority unavailable | recovery_join |
| V24 | Missing producer high-water | Delete `producer_registration_high_water` from D snapshot | UNKNOWN | 1.2.17:60–65 | recovery_join |

### 10.3 V16 dual-validator requirements

V16 MUST NOT merely compare whether both validators return the same Boolean.

It MUST use the same fixture, same version and same verifier inputs, and compare:

```python
result_composed == result_independent
```

For a VALID fixture, both MUST return `VALID`.

For an INVALID fixture, both MUST return `INVALID`.

For a fixture missing authoritative proof, both MUST return `UNKNOWN`.

Surface consistency MUST NOT be manufactured through:

- Different fixtures.
- Different allowlists.
- Different schema versions.
- Different input snapshots.
- Different signature-verification results.

### 10.4 Cross-version negative test

An additional cross-version negative test MUST be added.

An old 1.2.17 snapshot MUST NOT be treated directly as new-version `VALID` when new-version required fields are missing.

## 11. Evidence status: probes, NOT RUN declaration, Storage NOT_SUPPLIED, minimum substitutes

### 11.1 Mechanical probe status

The highest available evidence in this record is:

**18 mechanical probes: ALL PASS (7+3+4+2+2).**

| Probe group | Result |
|---|---|
| A1–A7 | PASS |
| B1–B3 | PASS |
| C1–C4 | PASS |
| D1–D2 | PASS |
| E1–E2 | PASS |

These probes establish the identified defects in the examined source.

They do not prove that repairs have occurred.

### 11.2 Historical CI exclusion

Historical CI evidence:

| Attribute | Value |
|---|---|
| Run | `44215993536` |
| Job | `134505846435` |
| HEAD | `654d4449fd491cdda37d9761fe63a3efca55dc9d` |
| Discovered | 390 |
| Skipped | 22 |
| Executed | 368 |

This CI was executed against a different HEAD from the repaired target.

It proves only that the tests covered by that historical execution passed at that time.

**Historical Run `44215993536` / Job `134505846435` MUST NOT be used to close H-RJ-HW-01.**

### 11.3 Minimum alternative implementation evidence

While the runtime repository has not yet been merged into main, the minimum alternative evidence deliverable is:

1. Exact repaired branch HEAD SHA.
2. Blob SHA for every modified file.
3. Actual new schema contents and version number.
4. Complete source of the shared allowlist module.
5. Complete source of the modified composed runtime.
6. Complete source of the modified independent validator.
7. Complete source of added test functions.
8. Positive and negative fixtures.
9. Local test commands and raw stdout/stderr.
10. Test discovery count, executed count and skipped count.
11. Actual assertion results for every new test.
12. Raw results of dual-validator execution using the same fixture.

These materials may serve only as alternative technical evidence during implementation.

They MUST NOT substitute for exact-head CI.

### 11.4 Condition 5 — Exact-head CI requirements

Condition 5 can be closed only when the following are supplied:

| Item | Requirement |
|---|---|
| Exact Head | Complete repaired commit SHA |
| Workflow | Actual workflow file path and Blob SHA |
| Run | GitHub Actions Run ID |
| Job | Corresponding Job ID |
| Test report | Total, executed, skipped and failed test counts |
| Raw log | Verifiable original log |
| New tests | Actual execution records for V01–V24 |
| Existing tests | RJ102 and 1.2.17 regression results |
| Double validator | Raw same-fixture dual-run results |
| Schema | Schema version and SHA at exact HEAD |

Branch names, PR titles, commit messages and historical Runs MUST NOT substitute for exact HEAD evidence.

**Current condition 5: BLOCKED.**

### 11.5 Mandatory NOT RUN declaration

```text
NOT RUN — GitHub Actions CI was not run on the repaired exact HEAD in this session.
Historical Run 44215993536 / Job 134505846435 belongs to HEAD 654d4449fd491cdda37d9761fe63a3efca55dc9d and does not constitute repair-validation evidence for this Finding.
The 18 mechanical probes in this session establish only the defect state of the examined source. They do not prove repair, integration or CI success.
NOT RUN MUST NOT be converted into PASS.
```

### 11.6 Prohibited claims

While the runtime repository has not been merged into main, this record MUST NOT claim:

- Main contains the repair.
- RecoveryJoin composed validation has been unified.
- ProducerRegistrationHighWater has valid composed-path binding.
- ForgetFenceGeneration has an implemented currentness proof.
- Both validators have passed the new tests.
- Same-version Storage mapping has been completed.
- Production conforms to the protocol.
- D/E/I/Storage Owners have approved the changes.
- Human R3 review has completed.
- Production activation has completed.
- Platform-independent gates have passed.

Human R3 review, production activation and platform-independent gates are `OUT-OF-SCOPE` for this technical closure record.

### 11.7 Storage evidence status

<badge color="danger">BLOCKED / NOT_SUPPLIED</badge>

The same-version Storage JoinProof source was not provided in this evidence package.

Therefore, this contract MUST NOT infer Storage fields or use historical Issue #29 comments as verification evidence.

The following version identifiers MUST be verified together:

| Artifact | Required identifier | Current status |
|---|---|---|
| Storage manifest | Exact version, commit SHA and Blob SHA | NOT_SUPPLIED |
| Storage JoinProof schema | Exact version and Blob SHA | NOT_SUPPLIED |
| Storage JoinProof implementation | Exact path and Blob SHA | NOT_SUPPLIED |
| D control contract source | `03-memory-brain/forget-fence-operation-and-publication-gate-part4.md`, Blob SHA `4da0b61ba3656a768ea56b4a2a24e09da4e21cd5` | SUPPLIED |
| H RecoveryJoin schema | `bmcp.recovery-join-1.0.2.schema.json`, Blob SHA `4b664e3bce465499bcdfd93796349a4ba7074002` | SUPPLIED |
| H composed runtime | `unified_manifest_semantics.py`, Blob SHA `e26379d38825ee13d15f652d3bd019c4091da37d` | SUPPLIED |
| H independent validator | `owner_snapshot_semantics_1_2_17.py`, Blob SHA `17275eebd0013f8ad8765670a7faaa40866d99d8` | SUPPLIED |

Same-version does not mean that different artifacts must use the same numeric version.

It means:

1. The schema version declared by the Storage manifest matches the actual JoinProof schema.
2. Actual Storage JoinProof fields match the manifest fields they reference.
3. The D contract version referenced by Storage-to-H mapping is explicit.
4. D field semantics match H schema field semantics.
5. H schema version matches the contract version used by composed runtime.
6. Every mapping has an exact version, field path and direct evidence.
7. Historical-comment field names MUST NOT substitute for direct reading of current artifacts.

### 11.8 Storage field-level verification table

The following fields MUST be checked. Unknown Storage fields MUST NOT be inferred.

| Storage field | D field | Type | Same-version mapping | Evidence location |
|---|---|---|---|---|
| NOT_SUPPLIED | `producer_registration_high_water` | ProducerRegistrationHighWater | NOT_SUPPLIED | D §3 supplied; Storage not supplied |
| NOT_SUPPLIED | `producer_registration_sequence_namespace_ref` | D ProducerWork Ledger namespace ref | NOT_SUPPLIED | New design field; actual D carrier NOT_SUPPLIED |
| NOT_SUPPLIED | `forget_fence_generation_high_water` | ForgetFenceGeneration | NOT_SUPPLIED | 1.2.17 lines 23–25; Storage not supplied |
| NOT_SUPPLIED | `forget_fence_namespace_ref` | ForgetFence namespace ref | NOT_SUPPLIED | New design field |
| NOT_SUPPLIED | `forget_operation_ref` | ForgetOperation reference | NOT_SUPPLIED | D control contract and evidence schema |
| NOT_SUPPLIED | `target_set_digest` | Digest | NOT_SUPPLIED | D ForgetFenceCursor semantics |
| NOT_SUPPLIED | `lineage_manifest_digest` | Digest | NOT_SUPPLIED | D evidence schema |
| NOT_SUPPLIED | `fence_generation` | ForgetFenceGeneration | NOT_SUPPLIED | H owner evidence schema |
| NOT_SUPPLIED | `owner_snapshot_ref` | Snapshot reference | NOT_SUPPLIED | H membership proof schema |
| NOT_SUPPLIED | `owner_snapshot_digest` | Digest | NOT_SUPPLIED | H membership proof schema |
| NOT_SUPPLIED | `anti_rollback_anchor_ref` | Reference | NOT_SUPPLIED | H membership proof schema |
| NOT_SUPPLIED | `barrier_generation` | D barrier generation | NOT_SUPPLIED | 1.2.17 lines 23–25 |

### 11.9 Storage Owner deliverables

Storage Owner MUST supply:

1. Original Storage manifest and exact path.
2. Exact Storage manifest version and Blob SHA.
3. Original Storage JoinProof schema.
4. Exact Storage JoinProof schema version and Blob SHA.
5. Storage JoinProof producer/admission-related field definitions.
6. Direct mapping definition between Storage JoinProof and D ProducerRegistrationHighWater.
7. Direct mapping definition between Storage JoinProof and ForgetFenceGeneration.
8. Binding definition for ForgetOperation and target-set digest.
9. Storage currentness/anti-rollback proof fields.
10. Same-version implementation or conformance fixture.
11. Type, source and authoritative issuer for each field.
12. Reproducible field-level mapping verification results.

Only after these artifacts are supplied may `NOT_SUPPLIED` be changed into an actual verification result.

**Matching field names, similar types and historical Issue comments MUST NOT be treated as evidence of same-version mapping.**

## 12. Closure conditions mapping, review checkpoints, non-claims

### 12.1 Documentation and implementation carriers

The registered design identifies two suggested carriers:

**Issue #25 comment**

Register the complete design disposition, including:

- Closure conditions 1–6.
- F1–F3 measured conclusions.
- Recommended option C.
- NOT RUN declaration.
- Storage NOT_SUPPLIED status.
- Repair responsibilities and exit conditions.

Issue #25 remains the main tracking carrier for precise-version verification relating to the Phase 3.7/3.8 visibility protocol and RecoveryJoin.

**Independent PR document**

The proposed repository path is:

```text
08-bmcp-protocol/
  phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md
```

This document is the proposed formal versioned carrier for the H-side semantic repair design.

Its scope includes:

1. ProducerRegistrationHighWater semantic contract.
2. ForgetFenceGeneration semantic contract.
3. Namespace binding.
4. Currentness proof.
5. Shared Validator contract.
6. Test vectors.
7. Storage mapping checklist.
8. Version compatibility and migration requirements.

A PR submitting this design or later implementation MUST NOT itself be treated as approval or merge evidence.

The repository bilingual documentation convention is satisfied by this single file. No separate `docs/en/` or `docs/zh-CN/` paired file is required by this document.

The actual bilingual gate remains subject to the final effective rules of GOV-DOC-001 v1.2 under PR #271. This document does not independently modify that governance process.

### 12.2 Suggested child Findings

Three child Findings are recommended without replacing `H-RJ-HW-01`.

| Suggested ID | Title | Severity | Relationship |
|---|---|---|---|
| H-RJ-HW-01A | D ProducerRegistrationHighWater Binding Failure | P1 | Child of H-RJ-HW-01 |
| H-RJ-HW-01B | ForgetFenceGeneration Snapshot and Currentness Binding Failure | P1 | Child of H-RJ-HW-01 |
| H-RJ-HW-01C | Owner Snapshot Validator Contract Divergence | P1 | Child of H-RJ-HW-01 |

F1 and F2 may be grouped under two independent technical assertions within 01C:

- 01C-1: allowlist exact-set divergence.
- 01C-2: composed validator dispatch divergence.

The three problems have different repair paths and verification vectors.

Creating new Finding IDs remains a repository Owner governance decision. This contract only recommends the split. It does not create Issues or change the existing Finding state.

### 12.3 Review disposition

**Recommended disposition: HOLD.**

Reasons:

- 18 probes establish definite defects in the original implementation.
- Conditions 1 and 2 still lack D-authoritative field definitions and proof implementation.
- Conditions 3 and 4 have no repair implementation evidence.
- Condition 5 has no exact-head CI evidence.
- Condition 6 is explicitly NOT_SUPPLIED.

The completion of this design MUST NOT cause Issue #25 to become closable.

### 12.4 Review checkpoints

| Checkpoint | Required deliverables | Exit criterion |
|---|---|---|
| R1 — D dual high-water | D namespace, snapshot and proof originals | Type and equality bindings are verifiable |
| R2 — Fence currentness | Original D Fence Currentness Proof | Operation, target, generation and currentness are verifiable |
| R3 — Validator unification | Shared module and both invocation paths | Same contract version and same allowlist |
| R4 — Behavioral tests | Actual V01–V24 tests and raw output | All positive and negative cases meet expected results |
| R5 — CI | Exact HEAD, Run, Job, workflow and raw log | Tests pass on the exact HEAD |
| R6 — Storage | Same-version manifest, schema and JoinProof | Field-level mapping verified individually |

After R1–R4 are complete, the technical implementation status may be submitted for reassessment.

After R5 is complete, the CI condition may be evaluated.

After R6 is complete, the Storage same-version mapping condition may be evaluated.

Even completion of all technical conditions MUST NOT automatically establish human R3 review, production activation or platform-independent gate completion.

### 12.5 Confirmed findings

The following are confirmed findings in the examined source:

1. The composed runtime D allowlist is incomplete.
2. The composed runtime and independent 1.2.17 validator have structurally incompatible D/I/C allowlists.
3. Composed `validate_union()` does not invoke the independent 1.2.17 validator.
4. The composed path incorrectly binds `owner_high_water` to generic `admission_high_water`.
5. The composed path does not correctly bind typed ProducerRegistrationHighWater.
6. The composed path lacks corresponding DECIMAL type validation.
7. RecoveryJoin 1.0.2 schema does not provide a snapshot carrier for ForgetFenceGeneration high-water.
8. `fence_generation` currently appears only in the evidence Forget branch.
9. Existing RJ102-01..14 tests do not establish the six closure conditions of this Finding.
10. All 18 mechanical probes passed, but no repaired exact-head CI evidence exists.

### 12.6 Explicit non-claims

The following are NOT established:

1. D Owner has approved this design.
2. D has supplied a new namespace canonicalization specification.
3. D has supplied an authoritative Fence Currentness Proof implementation.
4. H has completed schema and runtime modifications.
5. The two Validators have been unified.
6. New tests have been executed successfully.
7. Exact-head CI has passed.
8. Storage same-version mapping has been established.
9. D/E/I/Storage have achieved production conformance.
10. Human R3 review has completed.
11. Production activation has completed.
12. Platform-independent gates have completed.

### 12.7 Final status table

| Item | Current conclusion |
|---|---|
| H-RJ-HW-01 | OPEN |
| Severity | P1 |
| Validation | TO_VALIDATE |
| F1 | CONFIRMED |
| F2 | CONFIRMED |
| F3 | CONFIRMED |
| Condition 1 | ADVANCEABLE |
| Condition 2 | ADVANCEABLE |
| Condition 3 | ADVANCEABLE |
| Condition 4 | ADVANCEABLE |
| Condition 5 | BLOCKED |
| Condition 6 | BLOCKED / NOT_SUPPLIED |
| Recommended repair | Shared Owner Snapshot Contract Module |
| Issue management recommendation | HOLD |
| Production conformance | NOT ASSESSED |
| Human R3 review | OUT-OF-SCOPE |
| Production activation | OUT-OF-SCOPE |
| Platform-independent gate | OUT-OF-SCOPE |

### 12.8 Final disposition

**HOLD — REMEDIATION DESIGN PROVIDED / IMPLEMENTATION NOT VERIFIED.**

This document records the H-side semantic contract repair design. It is not acceptance of repair implementation.

`H-RJ-HW-01` MUST NOT be closed because this document has been published.

`ADVANCEABLE` MUST NOT be converted into `CLOSED`.

`NOT RUN` MUST NOT be converted into `PASS`.

`NOT_SUPPLIED` MUST NOT be represented as verified.

The recommended next execution responsibilities are:

- **H Owner:** Implement the shared contract, dual-high-water binding and currentness-proof integration according to the design.
- **D Owner:** Supply authoritative namespace and Fence Currentness Proof specifications.
- **Storage Owner:** Supply same-version JoinProof artifacts.

After all three parties' required materials are available, complete verification MUST be rerun against the exact repaired HEAD.

---


## 13. Normative Fence state-version and issuer binding (Owner ruling #3324)

Every forgetFenceCurrentnessProof MUST carry three mandatory, independently validated fields: fence_state_version (canonical non-negative decimal string matching ^(0|[1-9][0-9]*)$), issuer_authority_id (stable D-authorized Authority identifier), and issuer_key_id (the actual signing-key identifier). These fields are target normative contract fields for H-RJ-HW-01; their JSON Schema upgrade in `bmcp.recovery-join-1.0.2.schema.json` is deferred to the Rust `bmcp-protocol` implementation phase together with the `bmcp.h-idempotency-receipt-1.0.0.schema.json` (`H_IDEMPOTENCY_RECEIPT`) schema so that the current 22/22 message-type schema inventory remains consistent until implementation. The issuer Authority and Key are separate identities; neither ledger ID nor key ID may substitute for the Authority ID.

D MUST advance fence_state_version monotonically whenever a Fence state change affects proof validity. H MUST compare the proof's version, revocation/replacement state, and issuer authorization against one authoritative D state read at each use. The state version is distinct from forget_fence_generation and its high-water; they MUST NOT be substituted or compared across namespaces. A mismatch or lower/superseded generation without explicit revocation is STALE; malformed or missing fields, explicit binding conflict, explicit Fence revocation, or revoked Authority/Key authorization is INVALID; unavailable or contradictory authoritative state is UNKNOWN. STALE MUST NOT be collapsed into INVALID, and no STALE/UNKNOWN proof authorizes disclosure.

Normal Key rotation does not invalidate historical proofs while their Fence state version remains current and the old Key has not been retroactively revoked. Authority-level revocation invalidates every proof relying on that Authority independently of Key status. Key-level and Authority-level revocation MUST be evaluated separately. These fields provide structural identity/version binding only; schema validation does not authenticate D signatures or establish currentness.
