---
document_metadata:
  domain: protocol
  role: normative-standard
  steward: "H Owner / Architecture Governance (delegated authoring)"
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #1873"
        - "Issue #3122"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Active core normative invariants extracted zero-loss from frozen DM-14 historical archive phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md (2,826L, preserved verbatim in-place) under Issue #3122; derivation, validator unification, V01-V24 vectors, and closure evidence live in h-rj-hw-01-typed-watermark-and-fence-binding-derivation-appendix.md."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: "08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-contract.md"
    zh-CN: "docs/zh-CN/08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-contract.md"
---

# Phase 3.8 H-RJ-HW-01 — Typed Watermark and Fence Binding Contract
# Phase 3.8 H-RJ-HW-01 — 类型化高水位与 Fence 绑定契约

- **Document ID:** `PHASE-3.8-H-RJ-HW-01-TYPED-WATERMARK-AND-FENCE-BINDING-CONTRACT`
- **Status:** `CANDIDATE DESIGN RECORD; IMPLEMENTATION NOT VERIFIED; EXACT-HEAD CI NOT RUN`
- **Scope:** H-RJ-HW-01, ProducerRegistrationHighWater, ForgetFenceGeneration, Owner Snapshot Validator Contract, RecoveryJoin schema and runtime conformance.
- **Upstream authority:** Issue #25, registered remediation design comment `7006145800`, originating from dispatch `REMEDIATE-HRJHW01-001` (session `6afecafc`).
- **Basis pins:**
  - Main baseline HEAD: `4c38ae25b71383d661e4179622cafa04b66a046a`
  - H implementation branch: `session-h-bmcp-protocol` (not merged into main).
  - Schema Blob: `4b664e3bce465499bcdfd93796349a4ba7074002`
  - RJ102 tests Blob: `3c61cc8c9d973a27f890e1452305e3fb0ad09f1a`
  - Composed runtime Blob: `e26379d38825ee13d15f652d3bd019c4091da37d`
  - Validator 1.2.17 Blob: `17275eebd0013f8ad8765670a7faaa40866d99d8`
  - D control contract Blob: `4da0b61ba3656a768ea56b4a2a24e09da4e21cd5`
- **Non-claims:** This document does not claim Owner approval, implementation completion, schema deployment, validator unification, test execution, exact-head CI success, Storage conformance, production conformance, human R3 approval, production activation, or platform-independent gate completion.

## 1. Document identity and status

### 1.1 Normative identity

This document defines the candidate typed-watermark and fence-binding contract for Finding `H-RJ-HW-01`.

The Finding remains:

| Attribute | Value |
|---|---|
| Finding | `H-RJ-HW-01` |
| Severity | `P1` |
| Status | `OPEN` |
| Validation | `TO_VALIDATE` |
| Disposition | `HOLD` |
| Implementation status | `NOT VERIFIED` |
| Exact-head CI | `NOT RUN` |

The document is a versioned, single-file bilingual contract record. Its English and Chinese sections express the same requirements.

The recommended shared contract version is:

`OWNER-SNAPSHOT-CONTRACT-1.2.18`

This is a proposed version number, not a released or adopted version.

### 1.2 Normative interpretation

The following result values have distinct meanings:

- `VALID`: All required authoritative, type, namespace, equality, signature and currentness checks have succeeded.
- `INVALID`: A definite contradiction, malformed value, invalid signature, prohibited substitution or failed normative binding has been established.
- `UNKNOWN`: Required authoritative evidence is unavailable, incomplete or cannot be verified.

`UNKNOWN` MUST NOT be treated as `VALID`.

`NOT RUN` MUST NOT be treated as `PASS`.

`NOT_SUPPLIED` MUST NOT be treated as verified.

`ADVANCEABLE` MUST NOT be represented as `CLOSED`.

### 1.3 Closure conditions

| Condition | Current state | Coverage of this contract | Remaining gap | Blocking responsibility |
|---|---|---|---|---|
| 1. Exact ProducerRegistrationHighWater type, namespace and snapshot equality | ADVANCEABLE | Typed binding, fields, unique equality, sequence comparison and judgment rules | D-authoritative naming of `producer_registration_sequence_namespace_ref` and its actual snapshot/proof implementation have not been supplied | D Owner + H Owner |
| 2. Independent ForgetFenceGeneration type, ForgetOperation/target-set binding and currentness proof | ADVANCEABLE | Schema additions, currentness proof, judgment order and INVALID/UNKNOWN rules | Authoritative D Fence Currentness Proof format, signature and query interface have not been supplied | D Owner + H Owner |
| 3. Validator allowlist divergence and unique composition path | ADVANCEABLE | Shared allowlist recommendation, files, functions, modification regions and versioning rules | Actual modifications, imports, regression tests and composition-path implementation have not occurred | H Owner |
| 4. Four categories of new tests and dual-validator composition tests | ADVANCEABLE | Executable test vectors V01–V24 and ownership recommendations | Test code, fixtures, assertions and execution results have not been supplied | H Owner |
| 5. Exact-head CI Run, Job and test report | BLOCKED | Minimum evidence requirements and alternative local evidence checklist | No repaired exact HEAD, workflow, Run, Job or raw log is available | H Owner / CI responsibility role |
| 6. Same-version Storage field mapping verification | BLOCKED / NOT_SUPPLIED | Same-version criteria and field-level verification table | Storage JoinProof same-version schema, manifest, field mapping and direct verification materials have not been supplied | Storage Owner + H Owner |

State interpretation:

- `ADVANCEABLE`: Technical design may proceed to implementation. It does not mean the condition is satisfied.
- `BLOCKED`: Required evidence is missing and cannot be inferred. Design text cannot substitute for that evidence.
- `CLOSED`: No closure condition has reached `CLOSED` in this record.

Condition 5 MUST NOT become CLOSED because of historical CI success.

Condition 6 MUST NOT become CLOSED because of historical Issue #29 comments or similarly named fields in other versions.

## 2. Problem statement (F1/F2/F3 with measured evidence)

### 2.1 Finding and measured conclusions

Finding `H-RJ-HW-01` concerns D/E/I/Storage atomic producer admission and derivative visibility gating.

The three independently evidenced defects are:

| Defect | Measured conclusion | Required technical treatment |
|---|---|---|
| F1 — Validator allowlist divergence | The three Owner-domain field sets have mutually incompatible exact-set semantics and cannot simultaneously pass | Establish a shared versioned allowlist |
| F2 — Incorrect composed validation path | `validate_union()` invokes only the local validator; validator 1.2.17 does not participate in composed validation | Unify through a shared implementation and a unique composition entry point |
| F3 — D dual-high-water binding failure | Generic high-water is bound to `admission_high_water`, not the D Producer Registration high-water; Fence Generation lacks a snapshot carrier | Add type, namespace, snapshot equality and currentness bindings |

F1, F2 and F3 are independently supported by source and behavioral probes in the supplied evidence package. They are not conclusions inferred solely from the original Finding description.

### 2.2 Measured probe evidence

All 18 mechanical probes passed (A1-A7, B1-B3, C1-C4, D1-D2, E1-E2):

| Probe group | Probes | Measured scope |
|---|---|---|
| A | A1–A7 | Allowlist divergence |
| B | B1–B3 | Composed validator dispatch path |
| C | C1–C4 | ProducerRegistrationHighWater binding |
| D | D1–D2 | Type-validation differences |
| E | E1–E2 | Behavioral positive and negative cases |

Important measured result:

**E1 demonstrated that the composed path accepts a non-decimal `producer_registration_high_water` value and returns `VALID`.**

These probes establish defects in the examined source. They do not establish that a repair has been implemented.

### 2.3 Core design principles

1. `ProducerRegistrationHighWater` and `ForgetFenceGeneration` MUST be two different nominal types.
2. They MUST have different ledgers, namespaces, semantics and comparison domains.
3. Equal decimal strings MUST NOT establish equal types or equal provenance.
4. Only typed values supported by the corresponding Owner-authoritative proof MAY participate in cutoff judgments.
5. `UNKNOWN` MUST NOT be converted into `VALID`.
6. H schema extensions MUST NOT weaken the non-interchangeability requirement in D control contract §3.

## 3. Normative type: ProducerRegistrationHighWater

### 3.1 Definition

`ProducerRegistrationHighWater` is defined as:

> A D-owner-specific decimal counter representing the frozen admission cutoff of the ProducerWork Registration Ledger for one Canonical Memory Authority and one ForgetOperation context.

Its normative attributes are:

| Attribute | Required meaning |
|---|---|
| Owner | D |
| Ledger | ProducerWork Registration Ledger |
| Semantics | ProducerWork registration ordering |
| Purpose | ProducerWork cutoff for a specific ForgetOperation |
| Scope | Corresponding Canonical Memory Authority |
| Type | D-specific monotonic decimal counter |

It MUST NOT be interpreted as any of the following:

- Generic Admission HighWater.
- CanonicalCommitCursor.
- ForgetFenceGeneration.
- PermissionEpoch.
- I ProducerDomainInventoryEpoch.
- Storage Commit Position.

### 3.2 Namespace field

The snapshot MUST introduce:

`producer_registration_sequence_namespace_ref`

Type:

`$defs/ref`

This field represents the D Owner-authoritatively registered ProducerWork Registration Ledger sequence namespace.

Normative requirements:

1. Every Canonical Memory Authority MUST have a unique and stable D ProducerWork Registration Ledger namespace reference.
2. The namespace reference MUST be supplied by D Owner. H MUST NOT derive it from another counter.
3. The namespace reference MUST be bound to ledger identity and authority identity.
4. I inventory namespace, Storage namespace, ForgetFence namespace and generic admission namespace MUST NOT substitute for it.
5. The namespace reference MUST remain equal across snapshot, membership proof and admission row.

### 3.3 Relationship to `owner_sequence_namespace`

The only legal binding is:

```python
proof["owner_sequence_namespace"] \
    == row["owner_sequence_namespace"] \
    == snapshot["producer_registration_sequence_namespace_ref"]
```

Additionally:

```python
proof["owner_kind"] == "D"
row["owner_kind"] == "D"
snapshot["owner"] == "D"
```

Any inequality MUST produce `INVALID`.

The actual D-authoritative namespace URI/identifier encoding syntax is `NOT_SUPPLIED` in this package.

This contract therefore specifies the unique reference field and its equality relationship. It does not fabricate an existing D namespace string.

D Owner MUST supply the formal namespace identifier format, authority binding and canonicalization rules before implementation.

### 3.4 Snapshot and membership proof fields

The D snapshot MUST retain:

```json
{
  "producer_registration_high_water": "123"
}
```

The snapshot MUST add:

```json
{
  "producer_registration_sequence_namespace_ref": "d-producer-registration-ledger-namespace-ref"
}
```

The membership proof MUST add:

```json
{
  "producer_registration_sequence_namespace_ref": "d-producer-registration-ledger-namespace-ref",
  "producer_registration_high_water": "123"
}
```

These strings are structural examples only. They do not represent an existing real D namespace reference.

### 3.5 Unique equality

For a D admission row:

```python
proof["owner_high_water"] \
    == proof["producer_registration_high_water"] \
    == snapshot["owner_specific_high_waters"][
        "producer_registration_high_water"
    ]
```

Additionally:

```python
row["owner_high_water"] == proof["owner_high_water"]
```

The complete binding is:

```python
row["owner_high_water"] \
    == proof["owner_high_water"] \
    == proof["producer_registration_high_water"] \
    == snapshot["owner_specific_high_waters"][
        "producer_registration_high_water"
    ]
```

This is the only permitted conversion entry point from the generic D counter to the typed counter.

The following MUST NOT substitute for this equality:

```python
proof["owner_high_water"] == snapshot["admission_high_water"]
```

The following MUST NOT substitute either:

```python
proof["owner_high_water"] == snapshot["work_item_high_water"]
```

Equal numeric strings in two fields MUST NOT establish that those fields belong to the same ledger.

### 3.6 ProducerRegistrationHighWater judgment table

| Condition | Result | Reason |
|---|---|---|
| Snapshot explicitly exists, but `producer_registration_high_water` differs from proof | INVALID | An authoritative value conflicts |
| `owner_high_water` differs from the typed value | INVALID | Unique binding equality is violated |
| Namespace references differ | INVALID | Explicit cross-ledger or cross-domain binding |
| Owner is not D | INVALID | Type-domain violation |
| Counter is a non-decimal string | INVALID | Type does not satisfy DECIMAL |
| Counter is negative or non-canonical decimal form | INVALID | Counter format violation |
| Snapshot is missing | UNKNOWN | Authoritative material is unavailable |
| Snapshot currentness cannot be proven | UNKNOWN | Current authoritative state cannot be confirmed |
| Proof is missing | UNKNOWN | Membership evidence is missing |
| Verifier returns UNKNOWN | UNKNOWN | Verification result is undetermined |
| Verifier explicitly rejects the signature | INVALID | Authoritative proof is invalid |

**A definite conflict between present fields MUST produce INVALID. It MUST NOT be concealed by returning UNKNOWN.**

### 3.7 Sequence cutoff

The existing membership proof comparison:

```python
owner_local_sequence <= owner_high_water
```

MUST retain its behavior while its D-domain semantics converge to:

```python
owner_local_sequence \
    <= producer_registration_high_water
```

Within the D domain:

```python
owner_local_sequence <= snapshot[
    "owner_specific_high_waters"
]["producer_registration_high_water"]
```

There MUST NOT be a second independent cutoff truth.

`owner_high_water` is only a generic proof-envelope field. Its D-domain meaning is established by the unique equality above.

A generic cutoff and a separate D cutoff MUST NOT be maintained as independently acceptable values.

## 4. Namespace binding and unique equality

### 4.1 Required namespace identity

`producer_registration_sequence_namespace_ref` identifies the D ProducerWork Registration Ledger namespace.

The following identities MUST remain distinct:

- D ProducerWork Registration Ledger namespace.
- ForgetFence namespace.
- I ProducerDomainInventory namespace.
- Storage namespace.
- Generic admission namespace.

A namespace reference MUST be validated as an identity binding, not merely as a non-empty string.

### 4.2 Snapshot, proof and row binding

The required three-party namespace equality is:

```python
proof["owner_sequence_namespace"] \
    == row["owner_sequence_namespace"] \
    == snapshot["producer_registration_sequence_namespace_ref"]
```

The required Owner identity is:

```python
proof["owner_kind"] == "D"
row["owner_kind"] == "D"
snapshot["owner"] == "D"
```

The required high-water equality is:

```python
row["owner_high_water"] \
    == proof["owner_high_water"] \
    == proof["producer_registration_high_water"] \
    == snapshot["owner_specific_high_waters"][
        "producer_registration_high_water"
    ]
```

All equalities are mandatory.

### 4.3 Judgment order

The normative D producer-admission judgment order is:

1. Validate that owner is D.
2. Validate snapshot completeness and currentness.
3. Validate namespace identity.
4. Validate typed counter format.
5. Validate generic counter format.
6. Validate unique equality.
7. Validate `owner_local_sequence <= producer_registration_high_water`.
8. Validate membership proof signature.
9. Validate other admission-row, proof and snapshot bindings.

Any definite conflict MUST produce `INVALID` before a successful signature result can establish validity.

### 4.4 Missing authoritative namespace material

The actual D namespace identifier format and canonicalization are `NOT_SUPPLIED`.

A proposed example namespace string MUST NOT be represented as an authoritative identifier.

Until D Owner supplies the required namespace authority material, the corresponding authority-dependent verification remains unavailable.

## 5. Normative type: ForgetFenceGeneration

### 5.1 Definition

The independent nominal type is:

`ForgetFenceGeneration`

Its normative definition is:

> A D-owner-issued monotonic generation counter in the ForgetFence namespace, scoped to the authoritative ForgetFence ordering and bound to one ForgetOperation and one immutable target-set digest.

`ForgetFenceGeneration` is not `ProducerRegistrationHighWater`.

Even when their numeric values are equal, they MUST NOT substitute for each other.

D control contract §3 defines:

```text
ForgetFenceCursor =
(fence_scope_key, forget_operation_id, fence_generation, target_set_digest)
```

Therefore, FenceGeneration MUST be validated together with its canonical `fence_scope_key`, ForgetOperation, and target set; `forget_fence_namespace_ref` MUST NOT substitute for `fence_scope_key`.

### 5.2 Existing schema deficiency

The RecoveryJoin 1.0.2 schema has the following deficiencies:

- `ownerSnapshot` does not contain ForgetFenceGeneration high-water.
- Membership proof does not contain the corresponding typed field.
- `fence_generation` exists only in the owner-evidence Forget branch.
- Validator 1.2.17's `forget_fence_generation_high_water` has no corresponding snapshot carrier in the schema.

### 5.3 Schema addition A — `forgetFenceGeneration`

The schema `$defs` MUST add:

```json
{
  "forgetFenceGeneration": {
    "type": "string",
    "pattern": "^(0|[1-9][0-9]*)$"
  }
}
```

This primitive schema validates numeric format only.

The nominal type is established jointly by field location, owner, namespace and operation binding.

JSON Schema alone MUST NOT be claimed to implement the complete strong type.

### 5.4 Schema addition B — `forgetFenceCurrentnessProof`

The schema `$defs` MUST add:

```json
{
  "forgetFenceCurrentnessProof": {
    "type": "object",
    "additionalProperties": false,
    "properties": {
      "proof_ref": {
        "$ref": "#/$defs/ref"
      },
      "proof_digest": {
        "$ref": "#/$defs/digest"
      },
      "owner_kind": {
        "const": "D"
      },
      "fence_scope_key": {
        "$ref": "#/$defs/ref"
      },
      "forget_operation_ref": {
        "$ref": "#/$defs/ref"
      },
      "target_set_digest": {
        "$ref": "#/$defs/digest"
      },
      "forget_fence_namespace_ref": {
        "$ref": "#/$defs/ref"
      },
      "forget_fence_generation": {
        "$ref": "#/$defs/forgetFenceGeneration"
      },
      "forget_fence_generation_high_water": {
        "$ref": "#/$defs/forgetFenceGeneration"
      },
      "producer_registration_high_water": {
        "$ref": "#/$defs/counter"
      },
      "owner_snapshot_ref": {
        "$ref": "#/$defs/ref"
      },
      "owner_snapshot_digest": {
        "$ref": "#/$defs/digest"
      },
      "owner_gate_generation": {
        "$ref": "#/$defs/counter"
      },
      "anti_rollback_anchor_ref": {
        "$ref": "#/$defs/ref"
      },
      "currentness_status": {
        "enum": [
          "CURRENT",
          "STALE",
          "UNKNOWN"
        ]
      },
      "signature_ref": {
        "$ref": "#/$defs/ref"
      }
    },
    "required": [
      "proof_ref",
      "proof_digest",
      "owner_kind",
      "fence_scope_key",
      "forget_operation_ref",
      "target_set_digest",
      "forget_fence_namespace_ref",
      "forget_fence_generation",
      "forget_fence_generation_high_water",
      "producer_registration_high_water",
      "owner_snapshot_ref",
      "owner_snapshot_digest",
      "owner_gate_generation",
      "anti_rollback_anchor_ref",
      "currentness_status",
      "signature_ref"
    ]
  }
}
```

This structure is an H-side design proposal. It MUST NOT be represented as a proof already issued by D.

D Owner MUST confirm its authenticity, field sources, signature and query semantics.

### 5.5 Schema addition C — `ownerSnapshot`

The following fields MUST be added:

```json
{
  "forget_fence_namespace_ref": {
    "$ref": "#/$defs/ref"
  },
  "forget_fence_generation_high_water": {
    "$ref": "#/$defs/forgetFenceGeneration"
  },
  "forget_fence_currentness_proof_ref": {
    "$ref": "#/$defs/ref"
  },
  "forget_fence_currentness_proof_digest": {
    "$ref": "#/$defs/digest"
  }
}
```

These fields MUST be required for a D owner snapshot.

I/C snapshots MUST NOT be forced to provide these D-specific fields.

The D Owner snapshot MUST also retain:

```json
{
  "producer_registration_high_water": "123"
}
```

Both high-water values MUST coexist in the same D snapshot. They MUST NOT be merged into one field.

### 5.6 Schema addition D — `ownerSnapshotMembershipProof`

The following fields MUST be added:

```json
{
  "forget_fence_namespace_ref": {
    "$ref": "#/$defs/ref"
  },
  "forget_fence_generation_high_water": {
    "$ref": "#/$defs/forgetFenceGeneration"
  },
  "forget_fence_currentness_proof_ref": {
    "$ref": "#/$defs/ref"
  },
  "forget_fence_currentness_proof_digest": {
    "$ref": "#/$defs/digest"
  }
}
```

For `owner_kind == "D"`, these fields MUST be conditionally required.

Other Owners MUST NOT use these fields to establish a D Fence proof.

### 5.7 Schema addition E — owner evidence Forget branch

The existing fields MUST be retained:

```json
{
  "forget_operation_ref": "...",
  "fence_generation": "..."
}
```

The following fields MUST be added:

```json
{
  "fence_scope_key": {
    "$ref": "#/$defs/ref"
  },
  "target_set_digest": {
    "$ref": "#/$defs/digest"
  },
  "forget_fence_namespace_ref": {
    "$ref": "#/$defs/ref"
  }
}
```

For D `LINEAGE` and `BARRIER_MEMBERSHIP` evidence, all three fields SHOULD be conditionally required. `fence_scope_key` MUST remain independent of `forget_fence_namespace_ref` and MUST NOT be substituted by it.

### 5.8 Target-set digest and lineage manifest digest

These two digests MUST NOT be assumed equal.

Definitions:

- `target_set_digest`: Immutable target-set digest established when the Fence is installed.
- `lineage_manifest_digest`: Digest of the Lineage Manifest content.

They have different semantics.

The proposed binding is:

```python
evidence["target_set_digest"] \
    == currentness_proof["target_set_digest"]
```

```python
evidence["lineage_manifest_digest"] \
    == currentness_proof["lineage_manifest_digest"]
```

The second equality requires `lineage_manifest_digest` to be added to the currentness proof. This field is part of the proposed formal implementation.

The content relationship between the target set and Lineage Manifest is:

```text
LineageManifest.TargetSetDigest
    == ForgetFenceCursor.target_set_digest
```

This relationship MAY be accepted only when the D-authoritative Lineage Manifest explicitly declares the binding.

The following MUST NOT be used as a default rule:

```python
target_set_digest == lineage_manifest_digest
```

The complete D Lineage Manifest schema was not supplied. Its canonicalization and digest domain are therefore `NOT_SUPPLIED`.

### 5.9 Unique Fence binding

The only legal relationships are:

```python
evidence["fence_generation"] \
    == currentness_proof["forget_fence_generation"]
```

```python
evidence["fence_scope_key"] \
    == currentness_proof["fence_scope_key"]
```

```python
evidence["forget_operation_ref"] \
    == currentness_proof["forget_operation_ref"]
```

```python
evidence["target_set_digest"] \
    == currentness_proof["target_set_digest"]
```

```python
evidence["forget_fence_namespace_ref"] \
    == currentness_proof["forget_fence_namespace_ref"]
```

Additionally:

```python
currentness_proof["forget_fence_generation"] \
    <= currentness_proof["forget_fence_generation_high_water"]
```

The high-water MUST belong to the ForgetFence namespace. It MUST NOT be sourced from the ProducerWork Registration Ledger. Both evidence and currentness proof MUST bind to the same authoritative D `fence_scope_key`; missing or mismatched `fence_scope_key` MUST fail closed (`INVALID` or `UNKNOWN`, never `VALID`).

## 6. Fence currentness proof and judgment order

### 6.1 Required verification order

Execution MUST follow this order:

1. Verify D Owner identity.
2. Verify canonical `fence_scope_key` (non-substitutable by `forget_fence_namespace_ref`).
3. Verify ForgetOperation reference.
4. Verify target-set digest.
5. Verify Fence namespace reference.
6. Verify decimal formats of FenceGeneration and FenceGenerationHighWater.
7. Verify equality between `evidence.fence_generation` and `proof.forget_fence_generation`.
8. Verify FenceGeneration does not exceed the high-water of its corresponding namespace.
9. Verify Owner snapshot reference and digest.
10. Verify anti-rollback anchor.
11. Verify proof signature.
12. Verify D Owner ledger currentness.
13. Verify `currentness_status`.

### 6.2 Judgment table

| Condition | Result |
|---|---|
| Generation exceeds corresponding high-water | INVALID |
| `fence_scope_key` differs | INVALID |
| `fence_scope_key` is missing | UNKNOWN |
| Operation reference differs | INVALID |
| `target_set_digest` differs | INVALID |
| Namespace differs | INVALID |
| Proof generation differs from evidence generation | INVALID |
| Explicitly returns STALE | INVALID |
| Signature explicitly rejected | INVALID |
| Currentness proof is missing | UNKNOWN |
| Currentness query is unavailable | UNKNOWN |
| `currentness_status` is UNKNOWN | UNKNOWN |
| Anti-rollback cannot be verified | UNKNOWN |
| All checks pass and currentness is CURRENT | VALID |

### 6.3 Currentness requirement

**Merely proving that FenceGeneration is numerically below some high-water MUST NOT be considered proof that it is the latest applicable Fence.**

Currentness MUST be established by a D-authoritative currentness proof.

H MUST NOT infer currentness by independently comparing several counters.

The currentness proof structure in §5 is a proposed H-side design. Its authoritative D issuance, signature and query implementation remain unverified.

## 7. Schema additions (field name, type, requiredness, `$defs` location)

### 7.1 Schema contract additions

The proposed RecoveryJoin schema additions are summarized below.

| Schema location | Field | Type | Requiredness |
|---|---|---|---|
| `$defs/forgetFenceGeneration` | Primitive definition | String, `^(0|[1-9][0-9]*)$` | Used by typed Fence fields |
| `$defs/forgetFenceCurrentnessProof` | Proof object | Object, `additionalProperties: false` | All listed fields required |
| `ownerSnapshot` | `forget_fence_namespace_ref` | `$defs/ref` | Required for D |
| `ownerSnapshot` | `forget_fence_generation_high_water` | `$defs/forgetFenceGeneration` | Required for D |
| `ownerSnapshot` | `forget_fence_currentness_proof_ref` | `$defs/ref` | Required for D |
| `ownerSnapshot` | `forget_fence_currentness_proof_digest` | `$defs/digest` | Required for D |
| `ownerSnapshotMembershipProof` | `forget_fence_namespace_ref` | `$defs/ref` | Conditionally required for D |
| `ownerSnapshotMembershipProof` | `forget_fence_generation_high_water` | `$defs/forgetFenceGeneration` | Conditionally required for D |
| `ownerSnapshotMembershipProof` | `forget_fence_currentness_proof_ref` | `$defs/ref` | Conditionally required for D |
| `ownerSnapshotMembershipProof` | `forget_fence_currentness_proof_digest` | `$defs/digest` | Conditionally required for D |
| owner evidence Forget branch | `target_set_digest` | `$defs/digest` | Conditionally required for D LINEAGE and BARRIER_MEMBERSHIP |
| owner evidence Forget branch | `forget_fence_namespace_ref` | `$defs/ref` | Conditionally required for D LINEAGE and BARRIER_MEMBERSHIP |
| D snapshot | `producer_registration_sequence_namespace_ref` | `$defs/ref` | Required for D |
| D snapshot | `producer_registration_high_water` | Existing typed decimal field | Required for D producer cutoff binding |
| Membership proof | `producer_registration_sequence_namespace_ref` | `$defs/ref` | Required for D |
| Membership proof | `producer_registration_high_water` | `$defs/counter` | Required for D |

### 7.2 Nominal-type requirements

JSON Schema primitive validation alone MUST NOT be represented as complete nominal-type validation.

The complete type binding requires:

- Correct field position.
- Correct Owner.
- Correct namespace.
- Correct operation binding where applicable.
- Correct snapshot equality.
- Correct authoritative proof.
- Correct decimal format.
- Correct currentness where applicable.

### 7.3 Version compatibility

The proposed schema and runtime changes MUST be versioned together.

The proposed shared contract version is `OWNER-SNAPSHOT-CONTRACT-1.2.18`.

The existing RecoveryJoin schema identifier remains `bmcp.recovery-join-1.0.2.schema.json` in the supplied design.

If the actual schema is upgraded to 1.0.3, the file name and test naming MUST migrate accordingly. The old version number MUST NOT conceal a schema change.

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


## 13. 1-to-1 Clause Traceability Ledger (Issue #3122 Zero-Loss Split)

This active normative contract pair and its companion derivation appendix were extracted zero-loss from the frozen DM-14 historical archive [`phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md`](../../../08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md) (2,826 lines, preserved verbatim in-place) into four `< 1,000`-line files (EN and zh-CN). Every normative clause and derivation section is preserved 1-to-1:

| Original Monolith Section (EN / zh-CN) | Original Lines | Destination File | Preserved Clauses |
|---|---|---|---|
| Header + §1–§7 (`ProducerRegistrationHighWater`, Namespace, `ForgetFenceGeneration`, Fence Proof, Schema Additions) | EN 1–784 / ZH 1415–2197 | `h-rj-hw-01-typed-watermark-and-fence-binding-contract.md` / `.zh-CN.md` | 100% verbatim |
| §8 (Validator Unification Option C) | EN 785–951 / ZH 2198–2364 | [`h-rj-hw-01-typed-watermark-and-fence-binding-derivation-appendix.md`](h-rj-hw-01-typed-watermark-and-fence-binding-derivation-appendix.md) / `.zh-CN.md` | 100% verbatim |
| §9 (Permanently Forbidden Combinations) | EN 952–981 / ZH 2365–2394 | `h-rj-hw-01-typed-watermark-and-fence-binding-contract.md` / `.zh-CN.md` | 100% verbatim |
| §10–§12 (Test Vectors V01–V24, Probe Evidence, Closure Conditions & Non-Claims) | EN 982–1414 / ZH 2395–2826 | [`h-rj-hw-01-typed-watermark-and-fence-binding-derivation-appendix.md`](h-rj-hw-01-typed-watermark-and-fence-binding-derivation-appendix.md) / `.zh-CN.md` | 100% verbatim |
