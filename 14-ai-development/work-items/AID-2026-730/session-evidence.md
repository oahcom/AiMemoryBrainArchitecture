---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-02"
      last_verification_note: "Implementation behavior and local execution measurements are reported by the coordinating party and have not been independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-730 — BMCP Unified 1.2.17 D-owner High-Water Rust Mirror Reconstruction

## Session role / use case

This session records the reconstruction of the BMCP Unified 1.2.17 D-owner high-water structure in the Rust protocol model, together with two conformance tests establishing schema/model/spec-table consistency and serialization behavior.

This delta is a reconstruction, not a continuation of the original working-tree modifications.

The original working tree `D:\code\_lcs\bmcp-fence` disappeared, and its original modifications could not be recovered. During the reconstruction period, `origin/main` advanced from `de079d0a2c` to `d971e9396ae8e29259d83e5229b1252494e36cda` (five commits). The reconstruction therefore took place on the newer `origin/main` baseline, in the clean worktree `D:\code\_lcs\bmcp-fence2`.

The reconstruction baseline is:

- Branch: `feat/bmcp-1-2-17-forget-fence-mirror`
- Base: `origin/main`
- Exact base commit: `d971e9396ae8e29259d83e5229b1252494e36cda`
- Short SHA: `d971e9396a`

The reconstruction was based on the following evidence:

1. Schema source: `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json`.
2. Schema definition: `$defs.ownerSpecificHighWatersD`.
3. Its `properties` and `required` sets contain the same eight fields.
4. `additionalProperties` is `false`.
5. The required field names and schema order are:

   - `producer_registration_high_water`
   - `work_item_high_water`
   - `attempt_high_water`
   - `barrier_generation`
   - `barrier_root`
   - `forget_fence_generation_high_water`
   - `dependency_closure_cursor`
   - `dependency_closure_root`

6. The original `origin/main` Rust tree lacked the `OwnerSpecificHighWaters` and `forget_fence` mirror.
7. During baseline advancement, commit `cd896d5eef feat(bmcp-protocol): enforce the 1.2.17 unified schema tree (#2127)` added the generated schema tree to `crates/bmcp-protocol/src/unified_1_2_17_specs.rs`, including `SchemaNode`, `PropertySpec`, `AdditionalProperties`, and static `DEF_*` definitions.
8. The generated tree now contains `pub static DEF_OWNERSPECIFICHIGHWATERSD: SchemaNode`. Its `required` and `properties` sets contain the same eight fields, and its `additional_properties` is `AdditionalProperties::Bool(false)`.

## Actual AI input

The original prompt snapshot requested reconstruction of the missing Rust representation from the repository schema and two conformance tests.

The snapshot describes the first implementation, in which the schema file was the source for the schema-side comparison. It has not been rewritten after reconstruction.

The reconstruction on the newer baseline incorporates the generated schema specification table as an additional comparison source. Consequently, the first conformance test now verifies genuine three-way equality:

- Rust serialization key set.
- Schema-file `$defs.ownerSpecificHighWatersD` `properties` and `required` sets.
- `specs::DEF_OWNERSPECIFICHIGHWATERSD` `properties` and `required` sets.

It also independently asserts both strict additional-property declarations:

- Schema-file `additionalProperties == false`.
- Spec-table `additional_properties == AdditionalProperties::Bool(false)`.

The second conformance test remains unchanged in purpose: round-trip equality, rejection when `forget_fence_generation_high_water` is missing, and rejection when an unknown key is added.

## AI-visible output

The reconstructed delta changes exactly two code files.

### 1. `crates/bmcp-protocol/src/unified_1_2_17.rs`

Adds `OwnerSpecificHighWatersD` with:

- `#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]`
- `#[serde(deny_unknown_fields)]`
- Eight `String` fields in schema order:
  1. `producer_registration_high_water`
  2. `work_item_high_water`
  3. `attempt_high_water`
  4. `barrier_generation`
  5. `barrier_root`
  6. `forget_fence_generation_high_water`
  7. `dependency_closure_cursor`
  8. `dependency_closure_root`

The `forget_fence_generation_high_water` field retains its exact snake_case spelling.

### 2. `crates/bmcp-protocol/tests/unified_1_2_17_conformance.rs`

Adds two conformance tests.

**`forget_fence_field_matches_schema_in_model_and_spec_table`**

- Parses the schema-file property set and required set.
- Obtains the Rust serialization key set.
- Obtains the generated spec-table property set and required set from `specs::DEF_OWNERSPECIFICHIGHWATERSD`.
- Asserts equality across the Rust model, schema file, and generated specification table.
- Asserts schema-file `additionalProperties == false`.
- Asserts spec-table `additional_properties == AdditionalProperties::Bool(false)`.

**`owner_specific_high_waters_d_round_trips_and_requires_forget_field`**

- Verifies serialization/deserialization round-trip equality.
- Removes `forget_fence_generation_high_water` and verifies deserialization fails.
- Adds an unknown field and verifies deserialization fails.

The schema is read through the existing `schema_path()` helper. No network access or external fixture is introduced.

### Change size

Reported hand-written line changes from `git diff --numstat`:

- `crates/bmcp-protocol/src/unified_1_2_17.rs`: +21 / −0
- `crates/bmcp-protocol/tests/unified_1_2_17_conformance.rs`: +136 / −1

No generated artifacts were added. The schema was not modified, the generator was not modified, and the specs were not regenerated.

### Prompt snapshot

`14-ai-development/work-items/AID-2026-730/prompt-v1.md` remains the historical snapshot of the prompt submitted for the first implementation.

It remains unchanged at 6320 bytes.

- SHA-256: `0e0f0f57324d7c30a14c2d7f0f86fae57b1261af5cf059cceb77a55cb744ab85`
- Git blob: `a5938fdd399b8af5931e7946085e2b90ab8ab969`

The snapshot describes the initial schema-file comparison. The reconstructed implementation adds the generated spec-table comparison as the third leg. The snapshot has not been rewritten and its pins have not been recalculated.

## Local execution evidence

Reported clean-worktree execution environment:

- Worktree: `D:\code\_lcs\bmcp-fence2`
- `CARGO_TARGET_DIR=D:\code\_lcs\target-bmcp2`

| Verification | Reported result |
|---|---|
| `cargo fmt --all -- --check` | exit 0 |
| `cargo test -p bmcp-protocol --test unified_1_2_17_conformance` | exit 0; 24 passed / 0 failed |
| `cargo clippy -p bmcp-protocol --all-targets -- -D warnings` | exit 0 |
| `cargo test -p bmcp-protocol` | exit 0 |
| Full crate test targets | 86 / 9 / 9 / 16 / 1 / 4 / 24 / 0; all OK |

Both newly added conformance tests were reported as passing.

These results are local execution evidence reported by the coordinating party, not independently reproduced verification.

The branch is `feat/bmcp-1-2-17-forget-fence-mirror`, based on `d971e9396ae8e29259d83e5229b1252494e36cda`. The branch has been committed and pushed.

## Not verified

The following items remain explicitly unverified or incomplete:

1. The branch has been committed and pushed.
2. No pull request has been opened.
3. No exact-Head CI verification has been completed.
4. No independent review has been completed.
5. No Owner acceptance has been obtained or asserted.
6. The decision whether to open a separate PR remains pending assessment of related changes. Related schema-tree changes have entered `main` through commits including `#2127`; the individual merge status of PR #2124 has not been verified.
7. The prompt snapshot provenance remains `NOT_VERIFIED`, notwithstanding the supplied SHA-256 and Git blob pins.

The original working tree `D:\code\_lcs\bmcp-fence` remains unavailable, and its original modifications remain unrecoverable. The current implementation is the reconstruction in `D:\code\_lcs\bmcp-fence2`.

The evidence verification status therefore remains `Unverified`, and the approval decision status remains `Draft`.

No exact-Head CI, independent review, or Owner acceptance completion is claimed by this record.
