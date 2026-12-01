# Nested `$defs` Validation and BranchSpec Expressiveness Extension

## 1. Status and scope

**Status:** Draft — decided implementation proposal; not yet implemented.

**Target artifact:** `bmcp.coc-jf10-unified-1.2.17.schema.json`, schema revision 1.2.17.

**Scope:** One unified proposal covering both:

1. Nested-plane validation: validation of nested objects, arrays, referenced `$defs`, and their constraints.
2. Validation-engine expressiveness: extending the generated `BranchSpec` representation and validator so that the schema constraints can actually be expressed and evaluated.

These are two faces of the same defect. Adding recursive traversal without representing the required constraints is insufficient. Adding more constraint variants without traversing nested values is equally insufficient.

The proposal targets the existing 1.2.17 artifact and its authoritative message-type selection mechanism.

**Canonical-current is NOT DECLARED.** `08-bmcp-protocol/protocol-index.md:122` does not declare the artifact canonical-current. This proposal does not declare it canonical-current, change its authority status, or imply that implementation approval constitutes such a declaration.

Deliverables are documentation only at this stage:

- `crates/bmcp-protocol/docs/nested-defs-validation.md`
- `crates/bmcp-protocol/docs/nested-defs-validation.zh-CN.md`

No Rust implementation, generated-table modification, schema modification, or test modification is included in this proposal branch.

## 2. Evidence

### 2.1 Current validator boundary

The implementation in `crates/bmcp-protocol/src/unified_1_2_17.rs` exposes `validate_unified_1_2_17_envelope_report(value)`.

Its actual behavior is:

1. Requires a root JSON object.
2. Reads the root-level `message_type` and finds the corresponding `BranchSpec` through exact string matching in `specs::BRANCHES`.
3. Checks `envelope_required ∩ branch_required` against the root object's keys.
4. Checks enum values through root-level `object.get(field).and_then(Value::as_str)`.
5. Rejects root-level keys not present in `spec.declared`.
6. Evaluates conditions using root-level fields and enforces `then_required`, `then_forbidden`, and `then_consts`.
7. Returns `conditionals_total = conditionals_evaluated = spec.conditions.len()` unconditionally. This is not a count of conditionals whose triggers actually matched.

The available engine structures are:

- `Trigger`: `Const(&str)`, `Enum(&[&str])`, `IsNull`, `IsString`.
- `ConditionSpec`: `path`, `field`, `trigger`, `then_required`, `then_forbidden`, `then_consts`.
- `BranchSpec`: `message_type`, `envelope_required`, `branch_required`, `declared`, `enums`, `conditions`.

Neither the validator nor these structures provide recursive nested validation.

In particular, the implementation does not enforce nested `$ref`, nested `required`, `pattern`, `minLength`, `maxLength`, `minItems`, `maxItems`, `type`, `additionalProperties`, `format`, numeric `const`, `else`, `if.not`, or `not.anyOf`.

The generated representation is maintained in:

- `crates/bmcp-protocol/src/unified_1_2_17_specs.rs`
- Generator: `crates/bmcp-protocol/tools/gen_branch_specs.py`

### 2.2 Cross-validation proof

The gap is demonstrated by executable counterexamples, not merely by a comparison of source-code capabilities.

**Reproduction method:** The repository's `minimal_object()` in `crates/bmcp-protocol/tests/unified_1_2_17_conformance.rs` was used to dump fixtures for all 11 branches. Each fixture was passed to the actual Rust validator through `validate_unified_1_2_17_envelope()`, using Rust tests and `cargo test`. The same fixtures were then independently validated against the corresponding real schema branches using `jsonschema` 4.26 with Draft 2020-12. The resulting comparison was 11/11 accepted by the Rust validator and 5/11 rejected by JSON Schema validation.

The five affected branches were:

| Message type | Schema errors | Representative failure |
|---|---:|---|
| `COC_RECOVERY_CUTOFF_BATCH` | 9 | `/owner_snapshots` missing `I`, `D`, `C`; invalid digest patterns |
| `PARTICIPANT_SET_RECONCILIATION` | 7 | `/owner_snapshot_roots` has the wrong type; `/prefix` lacks required fields |
| `RECOVERY_EPOCH_COMPLETED` | 6 | `/prefix` lacks `coordinator_epoch`; `/owner_release_refs` violates `minItems: 3` |
| `OWNER_LOCAL_GATE_RELEASE` | 6 | SHA-256 pattern violations |
| `C_PROVIDER_OUTCOME_RECORDED` | 2 | Invalid `origin_*_digest` patterns |

The other six fixtures were schema-clean. Their missing nested validation remains a demonstrated capability gap, but not a demonstrated failure of those particular generated fixtures.

### 2.3 Why the existing conformance test misses the gap

`minimal_object()` uses `value_for()` to populate required properties. Its behavior for composite values is:

- `type: object` → `{}`
- `type: array` → `[]`

Consequently, the generated fixtures contain structurally empty nested objects and arrays.

The test `minimum_schema_fixtures_validate_and_report_all_conditionals` checks that the table validator accepts its generated fixture. It does not independently require that fixture to pass a JSON Schema implementation.

Furthermore, the schema-walking collectors `collect_required`, `collect_refs`, and `properties_for` do not follow `$ref`. Their assertions therefore cannot see the constraints contained in `$defs`.

The result is a self-consistency test of the generated table, not a complete schema-conformance test.

### 2.4 Minimal counterexamples

The following inputs have been independently verified twice: the schema rejects them and the current Rust validator accepts them.

| # | Counterexample | Schema pointer | Keyword |
|---|---|---|---|
| 1 | `owner_snapshots: {}` | `/owner_snapshots` | `required` — missing `I`, `D`, `C` |
| 2 | `prefix: {}` | `/prefix` | `required` — missing required prefix fields |
| 3 | `owner_snapshots: {"I":{},"D":{},"C":{}}` | `/C` | `required` — 54 errors overall |
| 4 | `owner_snapshot_roots: {}` | `/` | `required` — `$defs/ownerSnapshotRoots` |
| 5 | `owner_release_refs: []` | `/owner_release_refs` | `minItems` — minimum 3 |
| 6 | `manifest_content_digest: "x"` | `/manifest_content_digest` | `pattern` — `^[0-9a-f]{64}$` |

These counterexamples establish that the missing behavior is reachable in actual 1.2.17 branches.

### 2.5 `$defs` inventory

The authoritative schema contains 14 definitions.

Feeding `{}` to each definition's own subschema produces a schema rejection in 14/14 cases.

| Definition | Required count | Constraints beyond required | Inbound `$ref` sites |
|---|---:|---|---:|
| `commonEnvelope` | 25 | None | 11 |
| `opaqueRef` | 0 | None | 27 |
| `sha256` | 0 | `pattern` | 32 |
| `prefix` | 4 | `additionalProperties` | 0 |
| `ownerSnapshot` | 18 | `allOf`, `additionalProperties` | 3 |
| `participant` | 0 | `oneOf` | 0 |
| `ownerAdmissionBinding` | 18 | `additionalProperties` | 1 |
| `ownerLocalAdmissionMember` | 25 | `additionalProperties` | 1 |
| `ownerSnapshotRoot` | 13 | `additionalProperties` | 3 |
| `ownerSnapshotRoots` | 3 | `additionalProperties` | 1 |
| `cocParticipantMember` | 9 | `additionalProperties` | 1 |
| `ownerSpecificHighWatersI` | 6 | `additionalProperties` | 2 |
| `ownerSpecificHighWatersD` | 8 | `additionalProperties` | 2 |
| `ownerSpecificHighWatersC` | 5 | `additionalProperties` | 2 |

Important reachability qualification:

- `prefix` has zero inbound `$ref` sites in 1.2.17. Its shape is duplicated inline in branches 0, 1, and 4.
- `participant` has zero inbound `$ref` sites in 1.2.17 and is unused.
- Both definitions are live in older recovery-cutoff and recovery-join schema artifacts.

They must be classified as `UNREACHABLE-IN-1.2.17`, not as successfully handled by the validator.

### 2.6 Schema-selection hazard

`08-bmcp-protocol/schemas/` contains 32 schema artifacts.

There are 18 `message_type` values defined in more than one file with different required sets. Two have the same required-field count but different field names.

Examples include:

| Message type | Files | Distinct required sets | Required-set lengths |
|---|---:|---:|---|
| `COC_PARTICIPANT_MANIFEST` | 6 | 3 | 15, 18 |
| `COC_RECOVERY_CUTOFF_BATCH` | 18 | 3 | 12, 15, 18 |
| `C_PROVIDER_OUTCOME_RECORDED` | 18 | 4 | 14, 18, 24, 25 |
| `I_JF10_TERMINAL_DECISION_OBSERVED` | 2 | 2 | 40, 40 |
| `JF10_BRIDGE_RECONCILIATION_RECORDED` | 20 | 4 | 7, 11, 39 |
| `OWNER_LOCAL_GATE_RELEASE` | 18 | 5 | 13, 17, 26, 35 |
| `PARTICIPANT_SET_RECONCILIATION` | 18 | 3 | 13, 17, 21 |
| `RECOVERY_EPOCH_COMPLETED` | 24 | 6 | 10, 13, 14, 18 |

The complete measured inventory is the 18-message-type inventory supplied in the task context.

`08-bmcp-protocol/protocol-index.md` already pins the authoritative schema pointer for each message type.

**Hard rule:** Any schema-driven generation of the validation table MUST select the schema through the `protocol-index.md` authoritative pin. Filename sorting, highest-version-number selection, and silent selection of a conflicting duplicate are prohibited.

### 2.7 Engine expressiveness evidence

The 1.2.17 artifact uses the following capabilities:

- `if/then.required`: 20 `if` nodes.
- `if/then.not.required`: present.
- `if/then.properties.X.const`: exactly one use, for `owner_authority = C`.
- Nested `properties.X.required`: present in `owner_snapshots`, `prefix`, and `owner_specific_high_waters`.
- `minItems`: present on `owner_release_refs`, with minimum 3.
- Scalar shape constraints: used throughout the artifact.

The following capabilities are not used in 1.2.17:

- `then.not.anyOf`
- `else`
- Numeric `const` and `maxItems`
- Depth-2 `const`

Their absence is not evidence that the engine should never support them. They are future-drift risks with demonstrated usage in older schema artifacts.

## 3. Gap register

The table distinguishes constraints defined by a `$defs` entry from constraints that the current validator actually enforces.

For reachable definitions, the counterexample column identifies a concrete nested input or subschema probe. A subschema probe is an input evaluated at the named JSON Schema pointer, not a claim that `{}` is a complete valid envelope.

| `$defs` definition | Constraint keywords | Enforced today? | Concrete illegal input accepted today |
|---|---|---|---|
| `commonEnvelope` | `required` | No `$ref` evaluation | `{}` at `/$defs/commonEnvelope` — schema rejects for missing `schema_id`. Full-envelope Rust acceptance of this isolated probe: UNKNOWN. |
| `opaqueRef` | None | No `$ref` evaluation | No definition-level illegal input exists because this definition imposes no constraints. Parent-property violations: UNKNOWN. |
| `sha256` | `pattern` | No | `"x"` at `/manifest_content_digest` — schema rejects the non-64-character hexadecimal value; Rust accepts it in the verified branch counterexample. |
| `prefix` | `required`, `additionalProperties` | No nested evaluation; definition unreachable | `UNREACHABLE-IN-1.2.17`. `{}` at `/$defs/prefix` is rejected by the schema, but this definition has no inbound `$ref` in 1.2.17. |
| `ownerSnapshot` | `required`, `allOf`, `additionalProperties` | No | `owner_snapshots: {}` — schema rejects at `/owner_snapshots`, missing `I`, `D`, `C`. |
| `participant` | `oneOf` | No nested evaluation; definition unreachable | `UNREACHABLE-IN-1.2.17`. `{}` at `/$defs/participant` is rejected by the schema, but this definition has no inbound `$ref` in 1.2.17. |
| `ownerAdmissionBinding` | `required`, `additionalProperties` | No | `{}` at `/$defs/ownerAdmissionBinding` — schema rejects for missing `owner_kind`. Reachable through the nested participant admission-binding structure. |
| `ownerLocalAdmissionMember` | `required`, `additionalProperties` | No | `manifest_members` containing `{}` at the owner-local admission member position — schema rejects for missing `member_kind`. |
| `ownerSnapshotRoot` | `required`, `additionalProperties` | No | `{}` at `/$defs/ownerSnapshotRoot` — schema rejects for missing `owner_snapshot_ref`. |
| `ownerSnapshotRoots` | `required`, `additionalProperties` | No | `owner_snapshot_roots: {}` — schema rejects at `/`, missing `I`, `D`, `C`. |
| `cocParticipantMember` | `required`, `additionalProperties` | No | `manifest_members` containing `{}` at the COC participant member position — schema rejects for missing `participant_intent_ref`. |
| `ownerSpecificHighWatersI` | `required`, `additionalProperties` | No | `{}` at `/$defs/ownerSpecificHighWatersI` — schema rejects for missing `receipt_issue_high_water`. |
| `ownerSpecificHighWatersD` | `required`, `additionalProperties` | No | `{}` at `/$defs/ownerSpecificHighWatersD` — schema rejects for missing `producer_registration_high_water`. |
| `ownerSpecificHighWatersC` | `required`, `additionalProperties` | No | `{}` at `/$defs/ownerSpecificHighWatersC` — schema rejects for missing `reservation_high_water`. |

### Gap interpretation

The 14 definitions fall into four practical categories:

1. **Reachable required-bearing definitions:** These need nested required-field enforcement.
2. **Reachable scalar constraints:** `sha256` needs pattern enforcement.
3. **Reachable composite guards:** `ownerSnapshot` and the participant-member definitions require nested conditionals, alternatives, and closed-object enforcement.
4. **Unreachable definitions:** `prefix` and `participant` must remain visible in the generated inventory or explicitly classified as unreachable. They must not be silently omitted and reported as validated.

`opaqueRef` is a separate case: its current definition has no constraints. Supporting `$ref` traversal must not be confused with inventing validation requirements for an unconstrained definition.

The absence of recursive validation also means that `additionalProperties: false` is not enforced inside these nested objects.

## 4. Engine capability matrix

The current `BranchSpec` implementation is a root-level constraint table. The following matrix distinguishes capabilities it can represent from capabilities that require a structural extension.

| capability | expressible in current `BranchSpec` (yes-no) | minimum-cost implementation if added | minimum counterexample that passes today (schema rejects, validator accepts) | status note |
|---|---|---|---|---|
| `if/then.required` | yes | Retain `then_required`; extend evaluation only if nested paths are introduced | UNKNOWN — top-level required-condition behavior is already represented; the demonstrated nested gap is covered by nested `properties.X.required` below. | Implemented at root-field level only. |
| `if/then.not.required` | yes | Retain `then_forbidden`; add path-aware evaluation when nested conditions are supported | UNKNOWN — no separate minimal 1.2.17 counterexample established for this already-representable root-level capability. | Implemented at root-field level only. |
| `if/then.properties.X.const` | yes | Retain `then_consts`; make the target path explicit when nested conditions are added | UNKNOWN — the existing single 1.2.17 use is root-level `owner_authority = C`. | Implemented at root-field level only. |
| `then.not.anyOf` | no | Add a negative-combination constraint node, represented as a list of forbidden required-field sets | No usage in 1.2.17; real usage lives in `bmcp.recovery-cutoff-1.0.5.schema.json` `/$defs/member/allOf/1/then/not/anyOf`; risk = future drift, not current exposure. | Not present in the authoritative 1.2.17 artifact. |
| `else` | no | Add an optional `else` constraint list to conditional specifications | No usage in 1.2.17; real usage lives in `bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` `/oneOf/2/allOf/0/else`; risk = future drift, not current exposure. | Not present in the authoritative 1.2.17 artifact. |
| Nested `properties.X.required` | no | Add nested object nodes with path-aware required-field evaluation | `owner_snapshots: {}` at `/owner_snapshots`; schema rejects for missing `I`, `D`, `C`. | Directly demonstrated current exposure. |
| Numeric `const` / `maxItems` | no | Add typed JSON constants and array cardinality constraints | No usage in 1.2.17; real usage lives in `bmcp.recovery-cutoff-1.0.5.schema.json` `/$defs/ownerSnapshot/allOf/0/then`; risk = future drift, not current exposure. | Neither capability is used in 1.2.17. |
| Depth-2 `const` | no | Add path-addressed constraints supporting branch → property → property traversal | No usage in 1.2.17; real usage lives in `bmcp.storage-prepared-participant-proof-1.0.0.schema.json` `/$defs/preparedReceiptMessage/allOf/0/then/properties/signature_envelope/properties/payload_type`; risk = future drift, not current exposure. | Not present in the authoritative 1.2.17 artifact. |
| Array cardinality (`minItems`) | no | Add minimum/maximum array-length constraints to the nested node representation | `owner_release_refs: []` at `/owner_release_refs`; schema rejects because the minimum is 3. | Directly demonstrated current exposure. |
| Scalar shape (`pattern`, `minLength`, `maxLength`, `type`) | no | Add typed scalar constraints, initially supporting the keywords used by the pinned artifact | `manifest_content_digest: "x"` at `/manifest_content_digest`; schema rejects the pattern violation. | Widely used in 1.2.17 and currently unenforced by the table validator. |

### Required design interpretation

The `yes` entries do not mean full JSON Schema support.

They mean the current table can express the corresponding construct at its existing root-level evaluation boundary.

Likewise, adding path-aware nested evaluation does not automatically provide the expressiveness for `else`, `not.anyOf`, numeric constants, or arbitrary depth-2 conditions. Those capabilities must be explicitly represented and tested if they are added.

The minimum 1.2.17 scope is therefore:

- Nested object traversal.
- `$ref` resolution within the pinned artifact.
- Nested required fields.
- Nested `additionalProperties`.
- Nested `allOf` and `oneOf` where required by reachable definitions.
- The scalar and array constraints actually used by reachable 1.2.17 definitions.
- Existing root-level conditional behavior without regression.

Future-only capabilities should not be implemented merely because older artifacts use them. They remain explicit extension points.

## 5. Three implementation routes

### Route ① — Generation-time expansion

**Approach**

Extend `crates/bmcp-protocol/tools/gen_branch_specs.py` to resolve the authoritative schema's `$ref` graph and emit nested validation structures into `unified_1_2_17_specs.rs`.

The generated representation should preserve:

- Object properties and nested required fields.
- Scalar constraints.
- Array constraints.
- Nested object closure through `additionalProperties`.
- `allOf` and `oneOf` structures.
- Conditional structures needed by the reachable 1.2.17 definitions.

The runtime validator then recursively evaluates the generated structures against the JSON value.

The generated table remains self-contained. No runtime JSON Schema dependency is introduced.

**Changes**

- Extend the schema-to-table generator.
- Add recursive generated constraint structures.
- Extend the validator to evaluate nested objects and arrays.
- Resolve `$ref` during generation.
- Preserve enough path information to report the failing field and schema location.
- Add conformance tests that independently compare generated-table validation against the pinned JSON Schema.

**Cost**

Medium implementation cost.

The generator must understand the subset of JSON Schema used by the selected artifact. The runtime engine needs a recursive evaluator, but does not need to parse arbitrary schemas at runtime.

**Risks**

- Generator bugs can systematically produce incorrect tables.
- Incorrect `$ref` resolution can omit or duplicate constraints.
- `allOf`, `oneOf`, and conditionals require careful evaluation semantics.
- Generated output can become larger.
- Error reporting must remain deterministic and useful.

**Explicitly does not fix**

- Unsupported JSON Schema keywords outside the implemented subset.
- Semantic invariants not expressed in the schema.
- Authority or authenticity verification.
- Canonical-current status.
- Duplicate schema selection unless the protocol-index pin is made mandatory in the generator.

**Assessment**

This route aligns with the existing generated-table architecture and makes the schema-to-validator relationship reproducible.

### Route ② — Runtime generic JSON-Schema-subset engine

**Approach**

Introduce a runtime evaluator that consumes schema structures directly and supports at least:

- `$ref`
- `allOf`
- `anyOf`
- `items`

The engine would interpret schema keywords at runtime instead of relying primarily on a generated branch-specific constraint table.

**Changes**

- Add a runtime schema representation or schema-loading path.
- Implement reference resolution.
- Implement composition and array traversal.
- Implement the supported scalar and object constraints.
- Integrate branch selection with the authoritative schema pin.
- Add conformance tests against the real schema.

**Cost**

High implementation cost.

The implementation is effectively a JSON Schema subset engine, even if its scope is restricted to the repository's artifacts.

**Risks**

The principal risk is building a half-baked JSON Schema implementation.

Incomplete behavior around composition, reference cycles, conditional semantics, keyword interactions, and error reporting can create a second validator whose behavior differs from the actual schema standard.

A runtime dependency also increases the operational and compatibility surface.

**Explicitly does not fix**

- Semantic constraints absent from the schema.
- Authentication or authority verification.
- Canonical-current declaration.
- Conflicting schema selection unless protocol-index pinning is explicitly enforced.
- Future keywords that remain outside the implemented subset.

**Assessment**

Technically viable, but disproportionate to the present requirement. It creates a broader runtime responsibility than the current generated-table design requires.

### Route ③ — Targeted validation of `$defs` carrying `required`

**Approach**

Implement only the required-field checks for reachable `$defs` that carry `required`.

The initial implementation would cover the nested required structures without attempting to reproduce the entire supported schema subset.

**Changes**

- Identify reachable definitions with `required`.
- Generate or encode their required-field lists.
- Traverse the corresponding nested paths.
- Reject missing nested required properties.
- Report the missing field and location.

**Cost**

Low initial implementation cost.

It is the smallest patch capable of closing a substantial portion of the demonstrated nested-object gap.

**Risks**

It leaves other schema violations undetected.

In particular:

- Invalid SHA-256 values remain accepted.
- Array cardinality remains unchecked.
- Nested `additionalProperties` remains unchecked.
- `oneOf` and `allOf` semantics remain incomplete.
- Conditional nested requirements remain incomplete.
- A validator can pass required-field tests while still accepting schema-invalid values.

It also risks becoming a permanent collection of exceptions rather than a coherent validation model.

**Explicitly does not fix**

- Scalar shape constraints.
- Array cardinality.
- Closed-object validation.
- Full nested composition semantics.
- Unsupported conditional constructs.
- Schema-selection hazards.

**Assessment**

Useful as an emergency partial fix, but insufficient as the target architecture.

## 6. Recommendation and rationale

**Recommended: Route ①**

Adopt **generation-time expansion with recursive runtime evaluation**.

This is the only route that addresses the root cause while preserving the existing architecture's fundamental division of responsibility:

1. The authoritative schema describes the contract.
2. The generator translates that contract into a checked-in validation representation.
3. The Rust runtime evaluates that representation without requiring a runtime JSON Schema implementation.

The engine extension and nested-plane validation must land as one implementation. Neither should be treated as a separately complete proposal.

### Why not Route ②?

A generic runtime JSON Schema subset engine introduces substantially more runtime complexity than necessary.

The repository already has an authoritative schema artifact, a generator, a generated table, and a protocol-index pin. Moving schema interpretation into runtime would duplicate responsibilities and create another implementation of schema semantics.

### Why not Route ③?

Required-only validation would catch important failures such as `owner_snapshots: {}`, but it would not catch the verified SHA-256 and `minItems` counterexamples.

It would therefore leave demonstrated schema-invalid inputs accepted.

### Does this need to be redone after the 1.2.17 baseline (#1999/#2062) lands?

**Yes.**

The implementation must be rebased and regenerated against the post-baseline repository state.

The concrete reason is that Route ① changes the generated-table representation: the current flat branch-oriented table will gain nested constraint structures, resolved definition content, and recursive validation metadata. The generated table and its generator must be reconciled with the baseline's resulting source state.

The distinction is:

| Item | Expected treatment after baseline |
|---|---|
| Nested constraint representation | Newly introduced by this proposal |
| Recursive validator behavior | Newly introduced by this proposal |
| Generator's schema-to-table expansion | Newly introduced by this proposal |
| Existing 1.2.17 `$defs` inventory | Retained unless the authoritative schema changes |
| Existing measured counterexamples | Retained as regression inputs |
| Protocol-index authority rule | Retained |
| Exact baseline-dependent generated diff | UNKNOWN |

This is not a reason to abandon the proposal or restart its design. It is a required integration and regeneration step.

If the authoritative schema itself changes during the baseline work, the evidence and acceptance inputs must be revalidated against the new pinned artifact before implementation acceptance.

## 7. Acceptance criteria

All criteria below are programmatically decidable. The implementation is not accepted merely because the existing conformance fixtures continue to pass.

### A. Reachable `$defs` required-field coverage

For every reachable definition with `required`, construct an otherwise suitable input with one required property omitted.

The validator must reject the input, and its error must name the missing property.

The minimum coverage set is:

| Definition | Required count | Missing-field test |
|---|---:|---|
| `commonEnvelope` | 25 | Omit `schema_id`; error names `schema_id`. |
| `ownerSnapshot` | 18 | Omit `owner`; error names `owner`. |
| `ownerAdmissionBinding` | 18 | Omit `owner_kind`; error names `owner_kind`. |
| `ownerLocalAdmissionMember` | 25 | Omit `member_kind`; error names `member_kind`. |
| `ownerSnapshotRoot` | 13 | Omit `owner_snapshot_ref`; error names `owner_snapshot_ref`. |
| `ownerSnapshotRoots` | 3 | Omit `I`; error names `I`. |
| `cocParticipantMember` | 9 | Omit `participant_intent_ref`; error names `participant_intent_ref`. |
| `ownerSpecificHighWatersI` | 6 | Omit `receipt_issue_high_water`; error names `receipt_issue_high_water`. |
| `ownerSpecificHighWatersD` | 8 | Omit `producer_registration_high_water`; error names `producer_registration_high_water`. |
| `ownerSpecificHighWatersC` | 5 | Omit `reservation_high_water`; error names `reservation_high_water`. |

The tests must exercise reachable schema paths rather than treating standalone definition probes as complete envelopes.

### B. Unreachable-definition classification

A generated inventory test must assert:

- `prefix` is classified `UNREACHABLE-IN-1.2.17`.
- `participant` is classified `UNREACHABLE-IN-1.2.17`.

The test must not report either definition as successfully runtime-validated merely because it appears in `$defs`.

### C. SHA-256 validation

Given a valid branch input with:

`manifest_content_digest = "x"`

the validator must reject it and identify the digest field and pattern violation.

A valid 64-character lowercase hexadecimal digest must pass this particular constraint.

### D. Nested owner snapshot validation

Given an otherwise valid `COC_RECOVERY_CUTOFF_BATCH` input:

- `owner_snapshots: {}` must be rejected.
- `owner_snapshots: {"I":{},"D":{},"C":{}}` must be rejected.
- The error must identify at least one missing required field.

### E. Nested owner snapshot roots validation

Given an otherwise valid `PARTICIPANT_SET_RECONCILIATION` input:

`owner_snapshot_roots: {}` must be rejected, and the error must identify the missing `I`, `D`, or `C` property.

### F. Nested array cardinality

Given an otherwise valid `RECOVERY_EPOCH_COMPLETED` input:

`owner_release_refs: []` must be rejected because the schema requires at least 3 entries.

An input containing 3 valid entries must pass this particular cardinality constraint.

### G. Closed nested objects

For each reachable definition containing `additionalProperties: false`, an otherwise valid instance containing one undeclared nested property must be rejected.

This criterion must be evaluated at the nested object path, not only at the root.

### H. Conditional and composition preservation

For every conditional and composition construct in the reachable 1.2.17 schema subset, generated validation must agree with the authoritative schema for the tested matching and non-matching cases.

At minimum, the test corpus must exercise:

- `allOf`
- `oneOf`
- `if/then.required`
- `if/then.not.required`
- The `ownerSnapshot` owner-specific high-water requirements.

The validator must not report every conditional as evaluated merely because it exists in the table. Its report must distinguish actual trigger evaluation from unconditional table counting.

### I. Independent schema-conformance regression

Every existing minimal fixture must be validated by both:

1. The generated Rust validator.
2. An independent Draft 2020-12 JSON Schema validator.

A fixture accepted by Rust but rejected by the pinned schema is a test failure.

The six previously schema-clean fixtures must remain covered as regression controls.

### J. Authoritative schema-selection rule

The generator must select the schema for every `message_type` through the authoritative pointer pinned in `08-bmcp-protocol/protocol-index.md`.

A test must introduce or select a conflicting duplicate schema definition and assert that:

- The generated table still matches the protocol-index pin.
- The conflicting duplicate does not silently win.
- Filename order and highest-version-number heuristics do not affect selection.

### K. Reproducible generation

Running `crates/bmcp-protocol/tools/gen_branch_specs.py` against the same pinned schema inputs must produce an identical generated table.

A second generation must produce no diff.

### L. Existing behavior regression

All existing unified conformance tests must continue to pass.

Existing root-level branch discrimination, declared-field rejection, enum handling, and supported root-level conditionals must not regress.

## 8. Non-goals

This proposal deliberately excludes the following responsibilities.

1. **Date-time semantics:** No implementation of `format: date-time` semantics. A timestamp's RFC3339 validity is outside this proposal.
2. **Additional cross-field semantics:** No semantic constraints beyond those explicitly represented by the schema's own conditionals. In particular, the description that the nested owner field inside `owner_snapshots` must equal its object key remains a documented semantic obligation, not a shape-validation requirement.
3. **Authority and authenticity:** No verification of signatures, identities, authority references, attestations, cryptographic proofs, or trust chains.
4. **Transport:** No transport protocol, message delivery, retry, or network behavior.
5. **Canonical-current declaration:** No canonical-current status declaration. `protocol-index.md:122` remains authoritative for the current declaration state.
6. **Duplicate-schema redesign:** No re-litigation or consolidation of the 18 message types with conflicting schema definitions. This proposal requires authoritative pinning during generation but does not redesign the schema inventory.
7. **General-purpose JSON Schema compliance:** The target is the explicitly supported subset required by the pinned artifact, not an assertion of complete Draft 2020-12 implementation.
8. **Historical schema migration:** No automatic conversion of older recovery-cutoff, recovery-join, or other schema artifacts into 1.2.17.
9. **Unreachable-definition activation:** No attempt to make `prefix` or `participant` reachable merely to increase coverage. Their classification must remain explicit.

## 9. Rollout / sequencing

### Phase 1 — Documentation first

This proposal branch contains only the two Markdown documents:

- `crates/bmcp-protocol/docs/nested-defs-validation.md`
- `crates/bmcp-protocol/docs/nested-defs-validation.zh-CN.md`

No implementation files, tests, generated files, or schema artifacts are changed.

The branch does not open a PR.

### Phase 2 — Baseline integration

Wait for the 1.2.17 baseline work associated with #1999/#2062 to land.

Then rebase the implementation work on the resulting repository state and recheck:

- The authoritative schema pointer.
- The generator's input selection.
- The existing generated branch table.
- The existing conformance test structure.

No assumption is made here about the exact post-baseline generated diff.

### Phase 3 — Generator extension

Implement Route ① in `gen_branch_specs.py`.

The generator must:

1. Read the protocol-index authority pin.
2. Select the exact schema artifact pinned for each message type.
3. Resolve reachable `$ref` definitions.
4. Preserve nested constraint structure.
5. Reject unsupported constructs rather than silently dropping them.
6. Explicitly classify unreachable definitions.

### Phase 4 — Recursive runtime evaluation

Extend the Rust validation representation and evaluator.

Implement the minimum 1.2.17 constraint subset required by the reachable definitions and existing branches.

Error reporting must identify the relevant field and missing or invalid constraint.

### Phase 5 — Conformance and regression

Add independent JSON Schema cross-validation and the acceptance tests in Section 7.

The original 11-branch fixture corpus remains part of the regression suite.

The six previously clean fixtures must remain clean; the five previously failing fixtures must no longer produce Rust/schema disagreement.

### Phase 6 — Review and implementation acceptance

Accept implementation only when:

- Generator output is deterministic.
- Schema selection follows protocol-index pins.
- All reachable required-bearing definitions are tested.
- Nested scalar, array, object, and composition constraints are covered.
- The independent schema cross-check passes.
- Existing root-level behavior remains intact.

**Current branch disposition:** Documentation-only proposal. No code is carried, no tests are changed, and no PR is opened by this branch.
