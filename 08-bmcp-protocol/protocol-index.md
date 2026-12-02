---
document_metadata:
  domain: protocol
  role: index
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Approved
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "edd80a3d90651d4e3a9387c6782c9ba48587971b84dbbe521268c1678958bb21"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "BMCP 1.2.17"
        - "D:\\code\\opencode-supervisor\\OWNER_RULING_20261201.md §1 + §2"
        - "08-bmcp-protocol/protocol-index.md §Dual approval record — Unified 1.2.17"
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Pending-Reapproval
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: "docs/en/08-bmcp-protocol/protocol-index.md"
    zh-CN: "docs/zh-CN/08-bmcp-protocol/protocol-index.md"
---

# BMCP Protocol Message Index

- Scope: `08-bmcp-protocol/`
- Audited base: `2f8c00d835b04c75e71f1a6ba33e1e465445dec0`
- Purpose: inventory actual `message_type` constraints by schema source and artifact presence. This index does not certify semantic correctness or production conformance.
- Checker: `python3 08-bmcp-protocol/scripts/check_protocol_index.py`
- Regression tests: `python3 -m unittest discover -s 08-bmcp-protocol/tests -p 'test_protocol_index_consistency.py' -v`

## Inventory method and measured result

The inventory walks only `08-bmcp-protocol/schemas/*.json` and only counts finite string constraints attached to a property named `message_type` (`const`, `enum`, including nested `oneOf`/`anyOf`/`allOf` and conditional branches). It does not count unrelated enums, status values, event names, prose, fixtures, or a generic `message_type: { "type": "string" }` declaration without a finite value.

| Measurement | Audited base result |
|---|---:|
| JSON Schema files in `schemas/` | 32 |
| Files with finite `message_type` constraints | 31 |
| Files without a finite `message_type` constraint | 1 |
| Unique message types | 22 |
| Message-type rows in this index | 22 |
| Missing / extra / duplicate / invalid index rows | 0 / 0 / 0 / 0 |

The one schema without a finite message type is `schemas/bmcp.i-owner-snapshot-attestation-1.0.0.schema.json`. Its presence is counted in the Schema total, not treated as an unindexed message.

## Message types

JSON Pointers below identify the exact `const` constraint (or the enclosing property where stated). For repeated version families, the index records representative observed artifacts; it does not declare those versions canonical/current.

| Message type | Definition source | Schema and JSON Pointer | Validator | Conformance test | Status |
|---|---|---|---|---|---|
| `APPLIED_DELIVERY_EVIDENCE_RECORDED` | `phase-3.8.25-h-applied-delivery-evidence-hardening-addendum.md`; `phase-3.8.26-h-applied-delivery-evidence-csubmitoutcome-join-addendum.md` | `schemas/bmcp.applied-delivery-evidence-1.0.0.schema.json` — `/properties/message_type/const` | `validators/applied_delivery_evidence_validator.py` | `tests/conformance/applied_delivery_evidence/test_applied_delivery_evidence.py` | **IMPLEMENTED (artifact presence)** — schema, validator and test files exist. Not a production-conformance claim. |
| `COC_PARTICIPANT_MANIFEST` | Schema-local definition; `runtime_reference/recovery_cutoff_semantics.py` is reference code, not an authority source | `schemas/bmcp.recovery-cutoff-1.0.5.schema.json` — `/$defs/participantManifest/properties/message_type/const` | — (no dedicated validator located) | `tests/conformance/recovery_cutoff/test_two_phase_recovery.py` (fixture/reference coverage) | **SCHEMA PRESENT** — test/reference presence does not establish authoritative conformance. |
| `COC_RECOVERY_CUTOFF_BATCH` | Schema-local definition; `runtime_reference/unified_manifest_semantics.py` is reference code, not an authority source | `schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` — `/oneOf/0/allOf/1/properties/message_type/const` | — (reference semantics are not a production validator) | `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_15.py`; `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_17.py` | **SCHEMA + REFERENCE TESTS PRESENT** — no production or authority-backed conformance claim. |
| `C_PROVIDER_OUTCOME_RECORDED` | C-owned CSubmitOutcome 1.0.1 source schema fixture; H Phase 3.8.26 join addendum; C outcome semantics remain C-owned | `schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` — `/oneOf/10/allOf/1/properties/message_type/const`; repeated conditional guard at `/oneOf/10/allOf/9/if/properties/message_type/const` | `validators/provider_outcome_validator.py`; `validators/provider_outcome_validator_1_2_15.py`; `validators/envelope_auth_validator.py`; `validators/gateway_attestation_validator.py` | `tests/conformance/provider_outcome/test_provider_outcome.py`; `tests/conformance/provider_outcome/test_provider_outcome_validator.py`; `tests/conformance/provider_outcome/test_envelope_auth_validator.py`; `tests/conformance/provider_outcome/test_gateway_attestation_validator.py` | **PARTIAL** — BMCP structure/reference validation exists; C-owned issuer, ledger, gate, provider-side-effect and final-request authority checks remain external/UNKNOWN when unavailable. |
| `I_JF10_TERMINAL_DECISION_OBSERVED` | `docs/en/07-agent-integration/phase-3.6-c-submit-cross-authority-causal-order-contract.md` (source reference); exact message spelling is preserved | `schemas/bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` — `/oneOf/2/properties/message_type/const` | — (no dedicated validator located) | — (no message-specific test located) | **SCHEMA PRESENT** — no conformance verdict. |
| `JF10_BRIDGE_RECONCILIATION_RECORDED` | Schema-local definition; no separate normative source mapped in this scoped audit | `schemas/bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` — `/oneOf/4/properties/message_type/const`; also Unified 1.2.17 `/oneOf/9/allOf/1/properties/message_type/const` | — (no dedicated validator located) | `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_15.py` (message-family coverage) | **SCHEMA + LIMITED TEST REFERENCE** — no dedicated validator or production conformance claim. |
| `JF10_I_TERMINAL_DECISION_OBSERVED` | Schema-local definition; do not conflate with `I_JF10_TERMINAL_DECISION_OBSERVED` | `schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` — `/oneOf/7/allOf/1/properties/message_type/const` | — (no dedicated validator located) | `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_15.py`; `tests/conformance/recovery_cutoff/test_i_crypto_profile.py` | **SCHEMA + REFERENCE TESTS PRESENT** — no production authority claim. |
| `JF10_PREPARED_PARTICIPANT_REGISTERED` | `docs/en/07-agent-integration/phase-3.6-c-submit-cross-authority-causal-order-contract.md` | `schemas/bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` — `/oneOf/1/properties/message_type/const`; also Unified 1.2.17 `/oneOf/6/allOf/1/properties/message_type/const` | — (no dedicated validator located) | `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_15.py` (message-family coverage) | **SCHEMA + LIMITED TEST REFERENCE** — no dedicated validator or production conformance claim. |
| `JF10_PREPARE_INTENT_REGISTERED` | `docs/en/03-memory-brain/forget-fence-operation-and-publication-gate-part4.md`; `docs/en/07-agent-integration/phase-3.6-c-submit-cross-authority-causal-order-contract.md` | `schemas/bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` — `/oneOf/0/properties/message_type/const`; also Unified 1.2.17 `/oneOf/5/allOf/1/properties/message_type/const` | — (no dedicated validator located) | `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_15.py` (message-family coverage) | **SCHEMA + LIMITED TEST REFERENCE** — no dedicated validator or production conformance claim. |
| `JF10_STORAGE_PARTICIPANT_RESOLVED` | Schema-local definition; do not conflate with `STORAGE_JF10_PARTICIPANT_RESOLVED` | `schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` — `/oneOf/8/allOf/1/properties/message_type/const` | — (no dedicated validator located) | `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_15.py` (message-family coverage) | **SCHEMA + LIMITED TEST REFERENCE** — no dedicated validator or production conformance claim. |
| `OWNER_ADMISSION_ENTRY` | Schema-local definition; no separate normative source mapped in this scoped audit | `schemas/bmcp.recovery-cutoff-1.0.5.schema.json` — `/$defs/admissionEntry/properties/message_type/const` | — (no dedicated validator located) | — (no message-specific test located) | **SCHEMA PRESENT** — no conformance verdict. |
| `OWNER_ADMISSION_SNAPSHOT_ATTESTATION` | Schema-local definition; no separate normative source mapped in this scoped audit | `schemas/bmcp.recovery-cutoff-1.0.5.schema.json` — `/$defs/ownerSnapshot/properties/message_type/const` | — (no dedicated validator located) | — (no message-specific test located) | **SCHEMA PRESENT** — no conformance verdict. |
| `OWNER_GATE_RELEASE_ATTESTATION` | Schema-local definition; no separate normative source mapped in this scoped audit | `schemas/bmcp.recovery-cutoff-1.0.5.schema.json` — `/$defs/gateRelease/properties/message_type/const` | — (no dedicated validator located) | — (no message-specific test located) | **SCHEMA PRESENT** — no conformance verdict. |
| `OWNER_LOCAL_GATE_RELEASE` | `runtime_reference/owner_gate_release_semantics_1_2_17.py` (reference semantics only) | `schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` — `/oneOf/3/allOf/1/properties/message_type/const` | — (reference code is not an authority-backed production validator) | `tests/conformance/recovery_cutoff/test_owner_gate_release_1_2_17.py`; `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_17.py` | **SCHEMA + REFERENCE TESTS PRESENT** — authority-dependent checks remain UNKNOWN without owner verifiers. |
| `OWNER_LOCAL_PENDING_GATE` | `runtime_reference/unified_manifest_semantics.py` (reference semantics only) | `schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` — `/oneOf/2/allOf/1/properties/message_type/const` | — (reference code is not an authority-backed production validator) | `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_15.py`; `tests/conformance/recovery_cutoff/test_i_crypto_profile.py` | **SCHEMA + REFERENCE TESTS PRESENT** — authority-dependent checks remain UNKNOWN without owner verifiers. |
| `PARTICIPANT_SET_RECONCILIATION` | `runtime_reference/unified_manifest_semantics.py` (reference semantics only) | `schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` — `/oneOf/1/allOf/1/properties/message_type/const` | — (reference code is not an authority-backed production validator) | `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_15.py`; `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_17.py` | **SCHEMA + REFERENCE TESTS PRESENT** — authority-dependent checks remain UNKNOWN without owner verifiers. |
| `RECOVERY_CUTOFF_BATCH` | `runtime_reference/recovery_cutoff_semantics.py` (reference semantics only) | `schemas/bmcp.recovery-cutoff-1.0.5.schema.json` — `/$defs/recoveryBatch/properties/message_type/const` | — (no dedicated authority-backed validator located) | `tests/conformance/recovery_cutoff/test_two_phase_recovery.py`; `tests/conformance/recovery_cutoff/test_hrc_semantics.py` | **SCHEMA + REFERENCE TESTS PRESENT** — no production or authority-backed conformance claim. |
| `RECOVERY_EPOCH_COMPLETED` | Schema-local definition; present in both Recovery Cutoff and Unified families | `schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` — `/oneOf/4/allOf/1/properties/message_type/const`; and `schemas/bmcp.recovery-cutoff-1.0.5.schema.json` — `/$defs/epochCompleted/properties/message_type/const` | — (no dedicated validator located) | `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_15.py`; `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_17.py`; `tests/conformance/recovery_cutoff/test_two_phase_recovery.py` | **SCHEMA + REFERENCE TESTS PRESENT** — no production conformance claim. |
| `RECOVERY_JOIN_PROOF` | Phase 3.8 H-RJ-HW-01 §§5–7; message-type spelling is inherited from pinned source Schema Blob `4b664e3bce465499bcdfd93796349a4ba7074002` | `schemas/bmcp.recovery-join-1.0.2.schema.json` — `/properties/message_type/const` | `validators/recovery_join_validator.py` | `tests/conformance/recovery_cutoff/test_recovery_join_schema_artifact.py`; `tests/conformance/recovery_cutoff/test_recovery_join_1_0_2.py` | **IMPLEMENTED (artifact presence)** — not a claim of D proof adoption, production conformance or authority-backed currentness; absent D callbacks remain UNKNOWN. |
| `STORAGE_JF10_PARTICIPANT_RESOLVED` | `docs/en/07-agent-integration/phase-3.6-c-submit-cross-authority-causal-order-contract.md`; exact spelling differs from Unified `JF10_STORAGE_PARTICIPANT_RESOLVED` | `schemas/bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` — `/oneOf/3/properties/message_type/const` | — (no dedicated validator located) | — (no message-specific test located) | **SCHEMA PRESENT** — no conformance verdict. |
| `Storage.PreparedParticipantReceipt` | Schema-local definition; no separate normative source mapped in this scoped audit | `schemas/bmcp.storage-prepared-participant-proof-1.0.0.schema.json` — `/$defs/preparedReceiptMessage/properties/message_type/const; repeated conditional guard at /$defs/preparedReceiptMessage/allOf/0/if/properties/message_type/const` | — (no dedicated validator located) | — (no message-specific test located) | **SCHEMA PRESENT** — no conformance verdict. |
| `Storage.StorageResolutionProof` | Schema-local definition; no separate normative source mapped in this scoped audit | `schemas/bmcp.storage-prepared-participant-proof-1.0.0.schema.json` — `/$defs/storageResolutionMessage/properties/message_type/const; repeated conditional guard at /$defs/storageResolutionMessage/allOf/0/if/properties/message_type/const` | — (no dedicated validator located) | — (no message-specific test located) | **SCHEMA PRESENT** — no conformance verdict. |

## Complete Schema inventory

All 32 JSON Schema files in the audited `schemas/` directory:

- `bmcp.applied-ack-1.1.0-jf10-bridge.schema.json`
- `bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json`
- `bmcp.applied-delivery-evidence-1.0.0.schema.json`
- `bmcp.coc-jf10-unified-1.2.0.schema.json`
- `bmcp.coc-jf10-unified-1.2.1.schema.json`
- `bmcp.coc-jf10-unified-1.2.2.schema.json`
- `bmcp.coc-jf10-unified-1.2.3.schema.json`
- `bmcp.coc-jf10-unified-1.2.4.schema.json`
- `bmcp.coc-jf10-unified-1.2.5.schema.json`
- `bmcp.coc-jf10-unified-1.2.6.schema.json`
- `bmcp.coc-jf10-unified-1.2.7.schema.json`
- `bmcp.coc-jf10-unified-1.2.8.schema.json`
- `bmcp.coc-jf10-unified-1.2.9.schema.json`
- `bmcp.coc-jf10-unified-1.2.10.schema.json`
- `bmcp.coc-jf10-unified-1.2.11.schema.json`
- `bmcp.coc-jf10-unified-1.2.12.schema.json`
- `bmcp.coc-jf10-unified-1.2.13.schema.json`
- `bmcp.coc-jf10-unified-1.2.14.schema.json`
- `bmcp.coc-jf10-unified-1.2.15.schema.json`
- `bmcp.coc-jf10-unified-1.2.16.schema.json`
- `bmcp.coc-jf10-unified-1.2.17.schema.json`
- `bmcp.i-owner-snapshot-attestation-1.0.0.schema.json`
- `bmcp.recovery-cutoff-1.0.0.schema.json`
- `bmcp.recovery-cutoff-1.0.1.schema.json`
- `bmcp.recovery-cutoff-1.0.2.schema.json`
- `bmcp.recovery-cutoff-1.0.3.schema.json`
- `bmcp.recovery-cutoff-1.0.4.schema.json`
- `bmcp.recovery-cutoff-1.0.5.schema.json`
- `bmcp.recovery-join-1.0.0.schema.json`
- `bmcp.recovery-join-1.0.1.schema.json`
- `bmcp.recovery-join-1.0.2.schema.json`
- `bmcp.storage-prepared-participant-proof-1.0.0.schema.json`

## Unified Schema version declaration

**Latest observed artifact:** `bmcp.coc-jf10-unified-1.2.17.schema.json`; **canonical current version: NOT DECLARED**.

Evidence:
- The audited directory contains the 18 distinct Unified artifacts numbered 1.2.0 through 1.2.17.
- 1.2.17 has the highest observed semantic version and its own description identifies it as artifact revision 1.2.17. That does not declare it the canonical current version.
- No release/supersession rule or authoritative current-version declaration was found in the Unified schemas or this index.
- Conformance material still explicitly references earlier versions, including 1.2.8, 1.2.10, 1.2.11, 1.2.12, 1.2.14, 1.2.15 and 1.2.16. The 1.2.10 test has a local skip annotation saying its semantics are superseded by 1.2.11/1.2.12; that test annotation is not a repository-wide release policy.
- Therefore this index still MUST NOT say `Current unified schema: ...1.2.17...`: the Owner Architecture Ruling dated `2026-12-01` (Ruling 2) decided the Phase 1 baseline, not the canonical current version.

**Recorded authority decision:** The Owner Architecture Ruling dated `2026-12-01` (Ruling 2) locks the Phase 1 protocol baseline to `BMCP 1.2.17` and classifies every version and feature beyond it as Phase 2 evolution. That ruling decides the Phase 1 baseline only. It is not a canonical-current declaration: `canonical current version` remains `NOT DECLARED` for both axes. Still absent are the BMCP Protocol Owner (Owner H) version-release/supersession rule and an Architecture Owner canonical-current declaration naming a version axis. Neither role is silently substituted by filename ordering, by the observed highest artifact revision, or by the Phase 1 baseline ruling recorded here.

## Type definitions (not message types)

These are not counted among the 22 message types:

| Type | Definition source | Classification |
|---|---|---|
| `ProducerRegistrationHighWater` | Phase 3.8 H-RJ-HW-01 §3 | Typed high-water value; not a message envelope. |
| `ForgetFenceGeneration` | Phase 3.8 H-RJ-HW-01 §5 | Typed fence generation; not a message envelope. |

## Evidence-boundary declaration

This index records schema constraints and the presence or absence of named validator/test artifacts. It does **not** determine whether semantics are correct, complete, secure, interoperable, or accepted by an Owner.

- `IMPLEMENTED (artifact presence)` does not mean production conformance, runtime integration, owner adoption, or authority-backed currentness.
- `PARTIAL` does not mean DONE. It identifies an incomplete boundary and missing external authority.
- BMCP-local Schema/structural validation does not equal C semantic validation.
- A reference implementation or fixture test is not automatically an authoritative validator.
- `UNKNOWN` remains UNKNOWN when the required authority or evidence is unavailable.

Without C authority, BMCP cannot establish issuer/profile/key authenticity, C ledger inclusion or high-water currentness, gate linearization, provider evidence authenticity, actual provider side-effect truth, COC transaction joins, or the binding between `RequestDigest` and bytes observed at the final provider request boundary. Those checks must be delegated to the C-owned verifier; unavailable authority or evidence must remain `UNKNOWN`.

The same boundary applies to I/D/Storage-owned trust, membership, fence, and prepared-participant authority. Local shape or deterministic binding checks do not establish those external facts.

## Index consistency gate

The checker enforces:
1. Every finite message type found in a Schema is indexed exactly once.
2. Every indexed message type exists in at least one Schema.
3. Duplicate index rows fail.
4. Each row names an existing Schema that actually constrains that exact message type.
5. A newly added Schema message type fails until the index is updated.
6. Removed/renamed Schema message types leave a stale index row and fail.
7. Enums unrelated to the `message_type` property are not counted.

Run from the repository root:

```sh
python3 08-bmcp-protocol/scripts/check_protocol_index.py
python3 -m unittest discover -s 08-bmcp-protocol/tests -p 'test_protocol_index_consistency.py' -v
```

The checker is an index-consistency gate only. It does not validate the message semantics, transport, framing, session, handshake, production runtime, or C/D/I/Storage authority.

## Conformance test runners

The conformance tests are organized under `08-bmcp-protocol/tests/conformance/`.

| Scope | Run command or setup | Coverage |
|---|---|---|
| `applied_delivery_evidence/` | `python -m unittest discover -s 08-bmcp-protocol/tests/conformance/applied_delivery_evidence -p 'test_*.py' -v` | All tests in this directory. |
| `recovery_cutoff/` — RecoveryJoin | `python -m unittest discover -s 08-bmcp-protocol/tests/conformance/recovery_cutoff -p 'test_recovery_join*.py' -v` | RecoveryJoin tests matching the filename pattern. |
| `provider_outcome/` — C crypto profile | `python -m unittest discover -s provider_outcome -p 'test_c_crypto_profile*interop.py' -v` (run from `08-bmcp-protocol/tests/conformance/`) | C crypto profile interoperability tests; 6 tests. |
| `recovery_cutoff/` — I crypto profile | `python -m unittest discover -s recovery_cutoff -p 'test_i_crypto_profile.py' -v` (run from `08-bmcp-protocol/tests/conformance/`) | I crypto profile interoperability tests; 7 tests. |
| `recovery_cutoff/` — HRC semantics | `python -m unittest discover -s recovery_cutoff -p 'test_hrc_semantics.py' -v` (run from `08-bmcp-protocol/tests/conformance/`) | HRC semantic tests; 44 tests. |
| Conformance Node dependencies | Run `npm ci` from `08-bmcp-protocol/tests/conformance/`. | Installs the locked `canonicalize@5.1.0` dependency from `package-lock.json`. The three `.mjs` reference implementations import `canonicalize`. |

The workflow `.github/workflows/h-applied-delivery-evidence-conformance.yml` runs the five Python discovery commands above. The Node dependency is required by the three crypto profile interoperability test files: without the installed dependency, their Node subprocesses fail rather than skip. Locally, the three test files passed with the dependency installed (13 tests total). The HRC semantic test file passed with both `python -m unittest` and `python -m pytest` (44 tests). These local results do not state that the workflow has passed.

## CSubmitOutcome conformance boundary

The provider_outcome suite checks the pinned C-owned Draft 2020-12 schema and deterministic structure. It is not C's semantic validator. CPO-02, CPO-04, CPO-05, CPO-09 and CPO-10 remain dependent on C-owned outcome semantics, ledger/high-water authority, gate evidence and final-request-boundary proof.

A BMCP-local validator may check schema validity, required fields, types, enums, unknown members, duplicate JSON member rejection and deterministic relationships between fields present in the supplied object. It cannot convert unavailable C evidence into success.

## RecoveryJoin 1.0.2 conformance boundary

The RecoveryJoin schema, validator and conformance tests are present. The validator checks JSON/schema structure and deterministic D typed-watermark/Fence tuple bindings. It returns `UNKNOWN` when D-authoritative membership-proof authentication or Fence currentness verification is not supplied. This does not mean D adopted the proposed proof format or that production/runtime conformance exists.

## BMCP Schema Consolidation & Canonical Baseline

**Status: DECIDED.** BMCP 1.2.17 is the sole authoritative Phase 1 protocol baseline. This decision establishes the Phase 1 protocol baseline and does not claim production readiness.

The document frontmatter remains authoritative: `decision_status: Approved`, `verification_status: Unverified`, and `normative_status: Normative`. This section's DECIDED Phase 1 baseline statement is consistent with the recorded approval status and does not override or upgrade these metadata values, declare a canonical current version, or change `canonical_status: Non-Canonical` or `approval_applicability: Not-Applicable-To-Current-Version`.

### Phase 1 DECIDED Baseline

`bmcp.coc-jf10-unified-1.2.17.schema.json`: DECIDED; sole authoritative Phase 1 BMCP protocol baseline. Versions and features beyond BMCP 1.2.17 are `CANDIDATE (Phase-2)` evolution items and are not Phase 1 blocking requirements.

### Proposed Lifecycle Dispositions

- `bmcp.coc-jf10-unified-1.2.0` through `bmcp.coc-jf10-unified-1.2.16`: **PROPOSED SUPERSESSION**. These versions MUST NOT be marked `SUPERSEDED` until formal approval by both the H Owner and Architecture Owner is recorded.
- `bmcp.applied-ack-1.1.0-jf10-bridge.schema.json`: **PROPOSED ARCHIVAL**. It MUST NOT be marked `ARCHIVED` until formal approval by both the H Owner and Architecture Owner is recorded.
- `bmcp.coc-jf10-unified-1.2.17.schema.json`: DECIDED; sole authoritative Phase 1 BMCP protocol baseline.

### Equivalence Requirements

Recovery Cutoff, Recovery Join, attestation, and related schemas remain `EQUIVALENCE-REQUIRED`. No automatic supersession or archival is permitted based solely on version ordering or filename chronology.

Equivalence MUST include field-level and semantic mapping of message types, required/optional fields, constraints, lifecycle meaning, producer/consumer responsibilities, and authority boundaries. Unresolved mappings MUST remain `OPEN` and MUST NOT be represented as equivalent.

### Ratification Gate

The H Owner MUST review the version-release policy, schema compatibility, and proposed lifecycle dispositions. The Architecture Owner MUST independently ratify the canonical baseline and lifecycle transitions. Both approvals MUST identify the exact reviewed revision and provide auditable evidence.

Until both approvals are recorded, all dispositions remain proposals. No implementation, index entry, or test result independently converts a proposed status into a terminal lifecycle state.

## Unified 1.2.17 Baseline Convergence Ledger (DECIDED PHASE 1 BASELINE; EVIDENCE RECORD)

### Status and authority boundary

**Status: RECORDED — the Phase 1 baseline is DECIDED; the canonical current version is NOT DECLARED; the validator gaps below are still OPEN.**

Owner Architecture Ruling 2 (`2026-12-01`) decided exactly one of the three questions this ledger used to carry as open, and this ledger now records that split instead of a blanket pending ratification:

- **DECIDED:** the Phase 1 protocol baseline is `BMCP 1.2.17` (`bmcp.coc-jf10-unified-1.2.17.schema.json`). Versions and features beyond it are `CANDIDATE (Phase-2)` evolution items and are not Phase 1 blocking requirements.
- **NOT DECLARED:** `canonical current version` remains `NOT DECLARED`. The Phase 1 baseline ruling decides no version axis as current.
- **STILL OPEN:** the Divergence 1 nested-field-name validator gap (recorded here and in §Ratification and decision record) remains OPEN as an implementation-side item owned by the CRATES/BMCP lane. The architecture review freeze keeps it out of this documentation change, and the Phase 1 baseline ruling does not close it.

This ledger records measured schema artifacts, structural deltas, audit coverage, provenance conflicts, and unresolved candidate-baseline risks. It does not elevate the existing document metadata: `decision_status: Approved`, `verification_status: Unverified`, `normative_status: Normative`, and `canonical_status: Non-Canonical` remain unchanged (`08-bmcp-protocol/protocol-index.md` §document_metadata).

The existing declaration remains exactly: **canonical current version: NOT DECLARED** (`08-bmcp-protocol/protocol-index.md:114`). The observed highest artifact revision, 1.2.17, and the Phase 1 baseline decided by Ruling 2 are not declarations of a canonical current version (`08-bmcp-protocol/protocol-index.md` §Unified Schema version declaration; `08-bmcp-protocol/protocol-index.md` §BMCP Schema Consolidation & Canonical Baseline).

This ledger records the Phase 1 baseline decision without deciding anything of its own: it is not itself a ratification, a canonical-current declaration, a supersession, or an archival. Earlier artifact revisions retain their recorded identities and evidence; any proposed replacement disposition below remains a proposal, not a terminal lifecycle transition (`08-bmcp-protocol/protocol-index.md` §BMCP Schema Consolidation & Canonical Baseline).

The existing `## Message types` section and its 22-row, six-column table remain outside this ledger. This ledger is an appended section and does not modify that table (`08-bmcp-protocol/protocol-index.md` §Message types; `08-bmcp-protocol/scripts/check_protocol_index.py`).

### Two version axes (measured)

The Unified schema exposes two distinct version axes:

| Axis | Measured declaration | Meaning | Provenance |
|---|---|---|---|
| Artifact revision | `schema_artifact_revision = 1.2.17` | Identifies the individual schema artifact revision. | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2278-2280` |
| Wire family version | `schema_version = 1.3.0` | Identifies the protocol-family wire version. This value has remained 1.3.0 from artifact revision 1.2.9 onward. | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2113-2115`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.9.schema.json:2025-2027` |

A future canonical-current declaration must explicitly identify which axis it names. The unqualified expression `current 1.2.17` is ambiguous because 1.2.17 is the artifact revision while the measured wire family version is 1.3.0 (`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2113-2115`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2278-2280`).

The top-level `description` text in artifact revisions 1.2.13 through 1.2.17 has the same first 120 characters, despite measured structural changes between those revisions. Consequently, that description is not evidence of the actual version-to-version structural delta. Pointer measurements, rather than copied description text, are the provenance basis for the recorded structural changes (`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.13.schema.json:5`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.14.schema.json:5`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.15.schema.json:5`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.16.schema.json:5`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:5`).

### Convergence ledger 1.2.0 → 1.2.16

The following ledger contains 16 predecessor-relative entries, from artifact revision 1.2.1 through 1.2.16. Artifact revision 1.2.0 is the measured starting artifact for this sequence; no predecessor delta for 1.2.0 is supplied. The 1.2.5-to-1.2.6 entry is retained separately because its measured pointer additions and removals are both zero (`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.0.schema.json`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.6.schema.json`).

| Artifact revision | Measured delta vs predecessor | Field families introduced or renamed | Provenance | Disposition toward 1.2.17 |
|---|---|---|---|---|
| 1.2.1 | `+348 / -3 / ~3` pointers; `minLength=211`, `required=270`, `pattern=46`, `enum=13`. | COC commit-proof and record references; provider outcome and storage-resolution fields; owner-signature and no-handoff proof references. | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.1.schema.json` | CANDIDATE-REPLACED (proposal only) |
| 1.2.2 | `+184 / -83 / ~3` pointers; `minLength=217`, `required=292`, `pattern=53`, `enum=15`. | Admission state; participant intent and attempt references; owner admission, boundary, ledger, high-water, and local-sequence fields. | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.2.schema.json` | CANDIDATE-REPLACED (proposal only) |
| 1.2.3 | `+64 / -0 / ~10` pointers; `minLength=224`, `required=303`, `pattern=55`, `enum=15`. | Owner-admission and participant-intent requirements; owner-local sequence and high-water conditional requirements. | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.3.schema.json` | CANDIDATE-REPLACED (proposal only) |
| 1.2.4 | `+12 / -1 / ~17` pointers; `minLength=224`, `required=304`, `pattern=55`, `enum=16`. | Provider-outcome conditional fields and reordered owner-admission requirement references. | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.4.schema.json` | CANDIDATE-REPLACED (proposal only) |
| 1.2.5 | `+261 / -52 / ~4` pointers; `minLength=232`, `required=352`, `pattern=71`, `enum=16`. | Admission ledger, admission set, batch-entry, barrier, attempt, and owner-snapshot structures; `owner_snapshots` changes from array to object. | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.5.schema.json` | CANDIDATE-REPLACED (proposal only) |
| 1.2.6 | `+0 / -0 / ~4` pointers; `minLength=232`, `required=352`, `pattern=71`, `enum=16`. | No pointer additions or removals; four value changes, including `$id`, `description`, `title`, and one description value. | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.6.schema.json` | STRUCTURALLY-EQUAL (measured) |
| 1.2.7 | `+6 / -0 / ~6` pointers; `minLength=233`, `required=352`, `pattern=71`, `enum=16`. | Common-envelope signature profile, key-reference descriptions, key-version description, and related signature metadata. | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.7.schema.json` | CANDIDATE-REPLACED (proposal only) |
| 1.2.8 | `+4 / -0 / ~4` pointers; `minLength=233`, `required=352`, `pattern=72`, `enum=16`. | Owner-snapshot attestation digest and associated pattern/type declarations. | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.8.schema.json` | CANDIDATE-REPLACED (proposal only) |
| 1.2.9 | `+394 / -107 / ~54` pointers; `minLength=234`, `required=421`, `pattern=70`, `enum=21`. | Common-envelope wire version changes to `1.3.0`; expanded COC manifest, participant, quorum, and commit-proof structures. | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.9.schema.json:2025-2027`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.9.schema.json` | CANDIDATE-REPLACED (proposal only) |
| 1.2.10 | `+1 / -0 / ~4` pointers; `minLength=234`, `required=421`, `pattern=70`, `enum=21`. | Outage-admission release type changes to `OUTAGE_ADMISSION_RELEASE_ONLY`. | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.10.schema.json` | CANDIDATE-REPLACED (proposal only) |
| 1.2.11 | `+4 / -0 / ~27` pointers; `minLength=234`, `required=422`, `pattern=70`, `enum=21`. | Common-envelope `schema_artifact_revision` and expanded subject, owner-authority, causal-order, integrity, and channel-binding requirements. | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.11.schema.json` | CANDIDATE-REPLACED (proposal only) |
| 1.2.12 | `+85 / -52 / ~6` pointers; `minLength=234`, `required=435`, `pattern=70`, `enum=21`. | Owner-specific high-water structures and inventory-epoch, producer-registration, provider-attempt, receipt, reservation, and work-item high-water fields. | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.12.schema.json` | CANDIDATE-REPLACED (proposal only) |
| 1.2.13 | `+3 / -6 / ~9` pointers; `minLength=233`, `required=434`, `pattern=70`, `enum=21`. | Provider request and provider outcome evidence references in conditional requirements; removal of the earlier participant-intent reference. | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.13.schema.json` | CANDIDATE-REPLACED (proposal only) |
| 1.2.14 | `+6 / -0 / ~6` pointers; `minLength=234`, `required=435`, `pattern=70`, `enum=21`. | `forget_fence_generation_high_water` and related typed declarations. | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.14.schema.json` | CANDIDATE-REPLACED (proposal only) |
| 1.2.15 | `+73 / -0 / ~7` pointers; `minLength=241`, `required=448`, `pattern=71`, `enum=21`. | Origin-authentication and transport-context envelope family, including issuer, channel-binding, received-at, sender-authority, sender-subject, and transport-context references and digests. | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.15.schema.json` | CANDIDATE-REPLACED (proposal only) |
| 1.2.16 | `+46 / -4 / ~31` pointers; `minLength=247`, `required=455`, `pattern=72`, `enum=21`. | `permission_epoch`, `scope_generation_ref`, `provider_idempotency_namespace_ref`, dependency-closure cursor/root, final-request-boundary generation; I-branch inventory field renamed to `producer_domain_inventory_epoch_ref`. | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.16.schema.json:2499`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.16.schema.json:3258`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.16.schema.json:3269` | CANDIDATE-REPLACED (proposal only) |

### The 1.2.17 delta and its divergences

Artifact revision 1.2.17 has a measured delta of `+45 / -0 / ~7` pointers relative to 1.2.16. Its measured non-empty constraint declarations include `required=464`, increased from 455, and `minLength=251`, increased from 247. The new or expanded field families include `owner_snapshot_ref`, `owner_snapshot_digest`, `owner_snapshot_attestation_ref`, `owner_snapshot_attestation_digest`, `owner_ledger_root`, `scope_generation_ref`, `anti_rollback_anchor_ref`, `owner_specific_high_waters`, and `owner_specific_high_waters_digest` (`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2557`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3290-3330`).

**Divergence 1 — I-branch inventory field name**

The 1.2.17 conditional requirement names `producer_domain_inventory_epoch_ref` in the third item of `$defs/ownerSnapshot/allOf[0]/then/properties/owner_specific_high_waters/required` (`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2557`). The I-branch object has `additionalProperties: false` (`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3290`), defines `producer_domain_inventory_epoch_ref` (`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3316`), and requires the same field in its own required list (`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3327`). The conditional requirement and the I-branch object therefore name the same field, and the previously recorded artifact-level conflict no longer exists. This divergence is CLOSED on the basis of #1999 (`7eba3c63e`), merged into `main` at `21e71a403d`. The fixture `neg_i_snapshot_legacy_inventory_alias.json` remains the regression anchor: the current Rust validator still accepts this legacy alias because nested field-name checks are not implemented. The artifact-level divergence is closed; the implementation-side gap remains tracked outside this ledger by the CRATES/BMCP lane. The corresponding 1.2.16 conditional requirement also uses `producer_domain_inventory_epoch_ref` (`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.16.schema.json:2499`).

Disposition: **CLOSED (artifact-level)**. The conditional requirement and the I-branch object now consistently use `producer_domain_inventory_epoch_ref`. The former schema-structure mismatch was corrected by #1999 (`7eba3c63e`), merged into `main` at `21e71a403d`. The fixture `neg_i_snapshot_legacy_inventory_alias.json` remains the regression anchor, but the current Rust validator still accepts the legacy alias because nested field-name checks are not implemented. Implementation-side closure is owned by the CRATES/BMCP lane and is tracked outside this ledger. This closure applies only to the artifact-level divergence; it does not assert Rust validator conformance.

**Divergence 2 — copied top-level description**

The first 120 characters of the top-level `description` are identical across artifact revisions 1.2.13, 1.2.14, 1.2.15, 1.2.16, and 1.2.17, beginning with `Schema artifact revision 1.2.x. Corrects C Provider Outcome HANDOFF_REJECTED structural requirements ...`. This repeated text does not describe the measured pointer deltas between those artifacts (`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.13.schema.json:5`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.14.schema.json:5`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.15.schema.json:5`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.16.schema.json:5`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:5`).

Disposition: **DIVERGENT (recorded, OPEN)**. The description is retained as artifact text but is not used as evidence of version-to-version structural changes. Pointer measurements remain the provenance basis. Any description correction is a separate schema/documentation change requiring Owner adjudication.

**Divergence 3 — applied-delivery-evidence description**

The description of `bmcp.applied-delivery-evidence-1.0.0.schema.json` refers specifically to Unified 1.2.15 Gateway C Provider Outcome messages (`08-bmcp-protocol/schemas/bmcp.applied-delivery-evidence-1.0.0.schema.json:5`).

Disposition: **DIVERGENT (recorded, OPEN)**. This description is treated as a 1.2.15-specific textual reference, not as evidence that the Unified artifact revision 1.2.17 has the same version scope. Whether the description requires a separate update remains OPEN and belongs to a separate schema change with Owner adjudication.

### Conflict register and resolutions

| ID | Conflicting statements and provenance | Which source governs and why | Treatment of the other source | Residual risk / OPEN |
|---|---|---|---|---|
| C-a | `canonical current version: NOT DECLARED` (`08-bmcp-protocol/protocol-index.md:114`) versus the proposed 1.2.17 candidate baseline (`08-bmcp-protocol/protocol-index.md:195-199`). | The explicit NOT DECLARED statement governs canonical-current status. Owner Architecture Ruling 2 (`2026-12-01`) decided the Phase 1 protocol baseline as BMCP 1.2.17, so the later 1.2.17 text governs the Phase 1 baseline only; its candidate-baseline wording is citable as candidate evidence and does not declare a canonical current version. | The 1.2.17 text governs the Phase 1 baseline only and cannot override or replace NOT DECLARED. Its candidate-baseline passages remain citable as candidate evidence. | The Phase 1 baseline question in this row is DECIDED by Owner Ruling 2 (`2026-12-01`); the canonical-current question the row protects is still undeclared, so an Architecture Owner canonical-current declaration remains OPEN. |
| C-b | Artifact revision 1.2.17 versus wire family version 1.3.0 (`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2113-2115`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2278-2280`). | Both declarations govern their distinct axes: `schema_artifact_revision` identifies 1.2.17; `schema_version` identifies 1.3.0. The schema's named properties and constants establish the distinction. | Neither value overrides the other. Any unqualified `current 1.2.17` wording is downgraded to an ambiguous, non-authoritative reference. | A canonical-current declaration must name its axis; no such declaration is supplied (`08-bmcp-protocol/protocol-index.md:114`). |
| C-c | The conditional requirement and the closed I-branch object both use `producer_domain_inventory_epoch_ref` (`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2557`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3290`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3316`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3327`). | The conditional requirement and branch-local property definition and required list identify the same I-branch field vocabulary under `additionalProperties: false`. The former artifact-level mismatch was corrected by #1999 (`7eba3c63e`), merged into `main` at `21e71a403d`. | The artifact-level divergence is CLOSED. The fixture `neg_i_snapshot_legacy_inventory_alias.json` remains the regression anchor; the current Rust validator still accepts the legacy alias because nested field-name checks are not implemented. | Artifact-level correction is complete. Implementation-side nested field-name validation remains an outstanding gap owned by the CRATES/BMCP lane and is not closed by this ledger. |
| C-d | Summary and A-section declarations report 93 and 5599 constraints (`08-bmcp-protocol/schema-nonempty-audit.md:22-25`; `08-bmcp-protocol/schema-nonempty-audit.md:53`), while measured section data rows total 5613 and A contains 107 rows. A includes 1.0.2 rows; F states that 1.0.2 was already audited in A and is not repeated (`08-bmcp-protocol/schema-nonempty-audit.md:5629-5631`). | The measured section-row count governs the count of rows physically present in the audit: A=107 and A-through-G=5613. The section-title declaration sum remains 5599 and is a separate, conflicting declared count. A's 1.0.2 rows govern the location of those rows; F's no-repeat statement governs the stated intent not to repeat them. | The 93 and 5599 values are retained as historical declarations but downgraded as aggregate counts of the measured current section rows. F's no-repeat statement does not remove the 1.0.2 rows physically present in A. | The 14-row difference between 5613 measured rows and 5599 declared rows, and the difference between A's 107 measured rows and 93 declared constraints, remain count-reconciliation evidence. No table rows are silently removed or recomputed. |
| C-e | The audit contains an `88bf4875` baseline section and references `#500` and `f3ddeb76`; the protocol index identifies `2f8c00d8` as its audited base (`08-bmcp-protocol/schema-nonempty-audit.md:53`; `08-bmcp-protocol/protocol-index.md:23`). The current lane base is `d448fd6f657c70e6748870745848e81989e65983`. | The supplied current lane base `d448fd6f657c70e6748870745848e81989e65983` governs the identity of this candidate-baseline lane. None of the older audit anchors is demonstrated to equal that base. | `88bf4875`, `#500`, `f3ddeb76`, and `2f8c00d8` remain historical audit references, not the current candidate-lane audit anchor. | A verified audit run or explicit audit-anchor mapping to `d448fd6f657c70e6748870745848e81989e65983` is OPEN. The exact relationship among `88bf4875`, `#500`, `f3ddeb76`, and `2f8c00d8` is not supplied. |
| C-f | The shared contract proposes `OWNER-SNAPSHOT-CONTRACT-1.2.18` (`08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md:779`), while the candidate schema artifact is 1.2.17 (`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2278-2280`). | The schema's `schema_artifact_revision` governs the schema artifact axis; the phase contract's explicitly named `OWNER-SNAPSHOT-CONTRACT` governs a shared contract version. These are differently named version subjects. | `OWNER-SNAPSHOT-CONTRACT-1.2.18` is not interpreted as a replacement schema revision or as evidence that schema 1.2.17 has been replaced. It remains citable as a shared-contract proposal. | The relationship between the shared contract and the candidate schema's detailed field requirements remains subject to the contract's Owner process. The contract states the RecoveryJoin 1.0.2 identifier remains and that a future 1.0.3 upgrade requires synchronized filename and test naming (`08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md:781-783`). |

### Ratification and decision record

Owner Architecture Ruling 2 (`2026-12-01`) settles the Phase 1 baseline question and nothing else. The questions this section used to list as uniformly open now have different states, and this section records them separately:

| Question | State | Basis |
|---|---|---|
| Phase 1 protocol baseline | **DECIDED** — `BMCP 1.2.17` | Owner Architecture Ruling 2 (`2026-12-01`); `#2062`, `#1999` |
| `canonical current version` | **NOT DECLARED** | No authoritative declaration names a version axis; the Phase 1 baseline ruling is not such a declaration (`08-bmcp-protocol/protocol-index.md` §Unified Schema version declaration) |
| H Owner version-release/supersession rule | **OPEN** | No release/supersession rule is recorded, and Ruling 2 does not supply one; the supersession and archival dispositions above remain proposals |
| 1.2.17 I-branch nested-field-name validator gap | **OPEN** — implementation side | Owned by the CRATES/BMCP lane; the architecture review freeze keeps it out of this documentation change |

The following inputs remain necessary before the remaining lifecycle dispositions can be considered for a change of status:

1. **H Owner version publication and replacement rules.** The version-publication and lifecycle rules needed to determine how a candidate artifact revision is proposed as a replacement remain OPEN (`08-bmcp-protocol/protocol-index.md:195-205`).
2. **Architecture Owner's independent canonical-current ruling.** A separate Architecture Owner input identifying whether a canonical current version is to be declared, and which version axis it names, remains OPEN (`08-bmcp-protocol/protocol-index.md:114-121`; `08-bmcp-protocol/protocol-index.md:215`).
3. **The 1.2.17 I-branch field-name divergence ruling.** The conditional requirement and the I-branch object now consistently use `producer_domain_inventory_epoch_ref`; the artifact-level conflict is CLOSED on the basis of #1999 (`7eba3c63e`), merged into `main` at `21e71a403d` (`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2557`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3290-3327`). The fixture `neg_i_snapshot_legacy_inventory_alias.json` remains the regression anchor, but the Rust validator still accepts the legacy alias because nested field-name checks are not implemented. Implementation-side closure remains owned by CRATES/BMCP outside this ledger.

This ledger substitutes for none of these inputs. It records one decision taken outside it — Owner Ruling 2's Phase 1 baseline — and claims no completion of any other ratification gate (`08-bmcp-protocol/protocol-index.md` §BMCP Schema Consolidation & Canonical Baseline).

### Non-claims

This ledger does not claim:

- Production consistency or production runtime conformance; the recorded evidence concerns schema artifacts and their measured structural and non-empty-constraint data (`08-bmcp-protocol/schema-nonempty-audit.md:22-26`).
- C, D, I, or Storage authority beyond the explicitly identified schema and contract evidence (`08-bmcp-protocol/protocol-index.md:193-215`).
- That D has adopted any proof or proof profile; **OPEN — evidence not supplied**.
- That the 1.2.17 I-branch nested-field-name validator gap is closed; the artifact-level divergence is CLOSED, but the Rust validator still accepts the legacy alias, and that gap remains OPEN on the implementation side under the CRATES/BMCP lane.
- That Unified schema artifact revision 1.2.17 has passed a complete safety audit; the available evidence establishes non-empty-constraint audit coverage, not a general safety-audit result (`08-bmcp-protocol/schema-nonempty-audit.md:22-26`).
- That `canonical current version` has been declared; the existing declaration remains `NOT DECLARED` (`08-bmcp-protocol/protocol-index.md:114`).

## Dual approval record — Unified 1.2.17

| Approving role | Decision | Basis | Recorded at | Reference |
|---|---|---|---|---|
| H Owner | APPROVED | §2: “Phase 1 唯一 DECIDED 协议基线锁定为 BMCP 1.2.17”; “1.3.0 特性，统一降标/归类为 Phase 2 演进项” | 2026-12-01 | `D:\code\opencode-supervisor\OWNER_RULING_20261201.md` §2 |
| Architecture Owner | APPROVED | §1: “保留现有 Cargo.toml 中的 13 个物理 Crate 不做破坏性合并”; §2: “Phase 1 唯一 DECIDED 协议基线锁定为 BMCP 1.2.17” | 2026-12-01 | `D:\code\opencode-supervisor\OWNER_RULING_20261201.md` §1 + §2 |

Current-ness is established by this two-role approval record, not by the highest version number present in `schemas/`. Version 1.3.0 characteristics are Phase 2 and do not supersede this baseline.

This dual approval establishes Unified schema artifact revision `1.2.17` as the approved Phase 1 canonical baseline. It supersedes the earlier pending-ratification statements and the `canonical current version: NOT DECLARED` conclusion only with respect to the selection of this Phase 1 baseline. The original inventory, measured evidence, version-axis distinctions, and historical candidate records remain unchanged.

This approval does not automatically approve predecessor supersession, archival of `bmcp.applied-ack-1.1.0-jf10-bridge.schema.json`, schema equivalence, production conformance, or any unresolved structural correction. The three recorded divergences, unresolved audit-anchor reconciliation, and other explicitly OPEN matters retain their existing status. The convergence ledger remains an evidence record, not a claim that every proposed lifecycle transition has been completed.

The approval record is the authoritative evidence for the Phase 1 baseline decision. It does not imply additional approvals, test results, or implementation changes.

## Implementation mapping

This section maps the protocol inventory and validation controls to verified crate and repository entry points.

| Spec concern | Crate(s) | Entry point | Status |
|---|---|---|---|
| Unified schema versions 1.2.0–1.2.17 and envelope validation | bmcp-protocol | crates/bmcp-protocol/src/unified_1_2_17.rs: validate_unified_1_2_17_envelope | PARTIAL |
| Protocol message-type and envelope field definitions | bmcp-protocol | crates/bmcp-protocol/src/lib.rs: message_type | IMPLEMENTED |
| 1.2.17 candidate validation report | bmcp-protocol | crates/bmcp-protocol/src/unified_1_2_17.rs: Unified1217ValidationReport | IMPLEMENTED |
| Index consistency gate and schema inventory | UNMAPPED | 08-bmcp-protocol/scripts/check_protocol_index.py: check_protocol_index.py | IMPLEMENTED |
| Index consistency regression tests | UNMAPPED | 08-bmcp-protocol/tests/test_protocol_index_consistency.py: test_protocol_index_consistency.py | IMPLEMENTED |
| Server request handling | bmcp-server | crates/bmcp-server/src/lib.rs: handle_request_body | PARTIAL |

## Deviations

This section records evidence-bounded differences without asserting semantic conformance from inventory evidence.

| Spec statement | Observed implementation | Deviation class (NONE / PARTIAL / DIVERGENT) | Basis |
|---|---|---|---|
| The index inventories message types and schema artifacts without certifying semantic correctness. | Protocol envelope fields and message-type identifiers are exposed in bmcp-protocol. | NONE | crates/bmcp-protocol/src/lib.rs: message_type |
| BMCP 1.2.17 is the DECIDED Phase 1 protocol baseline (Owner Architecture Ruling 2, `2026-12-01`). The Phase 1 baseline decision does not declare `canonical current version`, which remains NOT DECLARED (see the next row), while the 1.2.17 I-branch validator gap and the version-release rule remain OPEN on the implementation side. | A dedicated 1.2.17 envelope validator and validation report exist; the nested field-name gap outside their coverage is tracked by the CRATES/BMCP lane. | NONE | crates/bmcp-protocol/src/unified_1_2_17.rs: validate_unified_1_2_17_envelope_report |
| Canonical current unified schema remains NOT DECLARED. | Implementation evidence establishes validation capability, not canonical-current authority. | NONE | crates/bmcp-protocol/src/unified_1_2_17.rs: Unified1217ValidatedMessage |
| CSubmitOutcome conformance boundary requires independent verification. | No corresponding implementation symbol is established by the supplied evidence. | PARTIAL | NOT VERIFIED |
| RecoveryJoin 1.0.2 conformance boundary requires independent verification. | No corresponding implementation symbol is established by the supplied evidence. | PARTIAL | NOT VERIFIED |
| Index consistency is enforced by a dedicated checker and regression test. | Checker and test artifacts exist; their runtime enforcement in CI is not established. | PARTIAL | NOT VERIFIED |

## Unimplemented items

This section identifies unresolved implementation or verification gaps and their blocking milestones.

| Item | Why not implemented | Owner of the gap | Blocking milestone |
|---|---|---|---|
| Formal 1.2.17 canonical-current declaration | Candidate ratification remains pending H Owner and Architecture Owner decisions. | H Owner | MO-4 |
| CSubmitOutcome semantic conformance verification | Supplied crate evidence does not establish the required conformance implementation. | CRATES/A | MO-4 |
| RecoveryJoin 1.0.2 semantic conformance verification | Supplied crate evidence does not establish the required conformance implementation. | CRATES/A | MO-4 |
| Index consistency gate CI enforcement | Checker and test existence do not prove CI integration. | ARCH_DOC | MO-5 |

## Responsible Owner

This section assigns accountability according to the recorded Owner Ruling.

| Area | Responsible Owner | Evidence of ownership |
|---|---|---|
| BMCP protocol versioning and release ratification | H Owner | Owner Ruling 2026-12-01 |
| Canonical schema baseline and architecture compatibility | Architecture Owner | Owner Ruling 2026-12-01 |
| BMCP protocol crate implementation | CRATES/A | Owner Ruling 2026-12-01 |
| Protocol index and inventory documentation | ARCH_DOC | Owner Ruling 2026-12-01 |
| Cross-pillar governance and milestone control | META_GOV | Owner Ruling 2026-12-01 |
