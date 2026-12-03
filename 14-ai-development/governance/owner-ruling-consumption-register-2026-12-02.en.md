---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: reference
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
---

# Owner Ruling Consumption Register — 2026-12-02

## Purpose and authority boundary

This register records bounded, already-existing consumption of four Owner
rulings by repository work and evidence. It is a traceability reference only.

This register does not approve, ratify, or amend any ruling. It does not claim
that any ruling has been implemented in full. A recorded consumption means
only that the identified work or evidence used the specified portion of the
ruling within the stated boundary.

The evidence paths below identify the repository artifacts supporting each
record. Where an artifact records a plan, candidate basis, or test rather than
a merged implementation, this register preserves that limitation.

## 1. BMCP 1.2.17 status ruling

- decision_stem:
  `OWNER-RULING-bmcp-1217-status-2026-12-01`

- applied_scope:
  - §2.3 — the status correction target and its distinction from an already
    published `DECIDED` assertion.
  - §3.4 — BMCP 1.2.17 may be used as a Phase 1 comparison baseline only;
    this does not make it an approved or normative baseline.

- applied_result:
  `AID-2026-908` session evidence records the ruling as a candidate basis and
  explicitly distinguishes the published ruling from a merged or independently
  accepted authority. The work uses the ruling's bounded status distinction:
  BMCP 1.2.17 is treated as a Phase 1 comparison baseline only, not as proof
  that the disputed `DECIDED` assertion is valid.

- evidence:
  - `14-ai-development/work-items/AID-2026-908/session-evidence.md`
  - `14-ai-development/work-items/AID-2026-908/authority-status-register.md`

- not_covered:
  - This record does not establish that the ruling has been merged into `main`.
  - It does not establish Owner approval of BMCP 1.2.17.
  - It does not claim that all downstream documents or consumers have been
    migrated to the ruling.
  - It does not claim that the entire ADR has been implemented.

## 2. BMCP conformance claims ruling

- decision_stem:
  `OWNER-RULING-bmcp-conformance-claims-2026-12-01`

- applied_scope:
  - §1.5 and §3.4, limited to the generated-specification source-binding
    boundary: the generated Rust specification table must remain tied to the
    authoritative BMCP 1.2.17 JSON Schema, and the generated message-type
    sequence must remain consistent with its declared constant.

- applied_result:
  `AID-2026-921` restores schema-drift regression coverage. Its test compares
  the embedded schema with the authoritative source schema and checks the
  generated branch message-type sequence against the public message-type
  constant. This is consumption of the ruling's narrow source-binding and
  generated-table consistency boundary; it is not a general conformance
  certification.

- evidence:
  - `14-ai-development/work-items/AID-2026-921/manifest.yaml`
  - `crates/bmcp-protocol/tests/unified_1_2_17_schema_drift.rs`
  - `crates/bmcp-protocol/src/unified_1_2_17_specs.rs`
  - `crates/bmcp-protocol/tools/gen_branch_specs.py`

- not_covered:
  - This does not establish full recursive JSON Schema validation at runtime.
  - It does not establish that every BMCP conformance claim or fixture has
    been independently validated.
  - It does not claim independent review or Owner acceptance of AID-2026-921.
  - It does not claim that the entire ADR has been implemented.

## 3. BMCP storage contract gaps ruling

- decision_stem:
  `OWNER-RULING-bmcp-storage-contract-gaps-2026-12-01`

- applied_scope:
  - §1, item 2 — PostgreSQL-native evidence must be represented explicitly;
    SQLite-internal values must not be substituted for PostgreSQL-native
    evidence.
  - §2.2 — the corresponding storage-plan dependency and implementation
    ordering.
  - §1, item 10 — the SC-18 failover, backup, and recovery responsibility
    boundary.

- applied_result:
  `AID-2026-908` session evidence records these ruling constraints in the
  storage patch plan. In particular, the previously blocked plan row is
  recorded as executable under the explicit `NOT_APPLICABLE` treatment for
  PostgreSQL-native evidence and the stated dependency. This is evidence of
  constraint consumption in the plan; it is not, by itself, proof that every
  resulting storage behavior has shipped or passed acceptance.

- evidence:
  - `14-ai-development/work-items/AID-2026-908/session-evidence.md`
  - `14-ai-development/work-items/AID-2026-908/implementation-patch-plan.md`

- not_covered:
  - This does not claim that all PostgreSQL-native evidence paths are
    implemented.
  - It does not claim that SC-18 has complete end-to-end failover and recovery
    acceptance evidence.
  - It does not claim that all storage contract gaps are closed.
  - It does not claim that the entire ADR has been implemented.

## 4. Gate deadlocks ruling

- decision_stem:
  `OWNER-RULING-gate-deadlocks-2026-12-01`

- applied_scope:
  - §1(A) and §1.3 — the historical failure-debt ledger boundary: historical
    failures are represented in a separate ledger, keyed by the specified
    event identity, while the existing shrink-only baseline remains unchanged
    and CI reads rather than mutates the ledger.

- applied_result:
  `AID-2026-926` implements the separate historical RED_REQUIRED_MERGE debt
  ledger and the corresponding read-only subtraction behavior. The existing
  shrink-only baseline is retained unchanged. This is consumption of the
  ledger-specific portion of the ruling, not evidence that every gate-deadlock
  remedy or every section of the ruling has been implemented.

- evidence:
  - `14-ai-development/work-items/AID-2026-926/manifest.yaml`
  - `14-ai-development/work-items/AID-2026-926/session-evidence.md`
  - `scripts/ci/baselines/red-required-merges-debt.json`
  - `scripts/ci/check_red_required_merges.py`
  - `scripts/ci/test_red_required_merges_debt.py`

- not_covered:
  - This does not claim that sections or workstreams outside §1(A) and §1.3
    have been implemented.
  - It does not claim that all gate deadlocks have been eliminated.
  - It does not claim that the debt ledger changes the original baseline.
  - It does not claim that the entire ADR has been implemented.

## 5. V3 architecture freeze contract

- decision_stem:
  `architecture-freeze-v3-contract`

- applied_scope:
  - Section 1: the contract is the normative basis for the subsequent
    `#2180`-`#2186` execution and the `RT-01`-`RT-20` acceptance criteria. Only
    its source-binding role as the in-repository verifiable carrier is consumed.

- applied_result:
  `AID-2026-952` cites `BR-01` and `NT-06` of the V3 freeze contract (external
  source `ARCH_FREEZE_2180_2186_V3`, repository carrier
  `13-engineering-decisions/architecture-freeze-v3-contract.md`) as the
  normative basis for its requirements. This is consumption of the contract as
  a normative source, not evidence that any of its clauses has passed
  acceptance.

- evidence:
  - `14-ai-development/work-items/AID-2026-952/manifest.yaml`
  - `13-engineering-decisions/architecture-freeze-v3-contract.md`
  - `13-engineering-decisions/architecture-freeze-v3-contract.en.md`
  - `scripts/ci/rt_gates.json`

- not_covered:
  - This does not claim that any of `RT-01`-`RT-20` has passed.
  - This does not claim that any of `#2180`-`#2186` has been executed.
  - This does not claim that the contract has been independently reviewed or
    ratified by the Owner.
  - This does not claim that any clause of the contract has been implemented.

## 6. V3 Phase 1 Owner Approval Ruling

- decision_stem:
  `OWNER-RULING-2026-12-02-V3-APPROVED`

- applied_scope:
  - This ruling confirms the Owner-approved status of BMCP Unified 1.2.17 as the Phase 1 protocol baseline.
  - It consumes only the explicit Phase 1 baseline approval and the corresponding evidence-source boundaries.
  - It does not extend that approval to approval of the current schema version, full conformance certification, or release authorization.

- applied_result:
  The repository document
  `14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md`
  preserves the V3 Owner ruling's source fingerprint, approval scope, and evidence boundaries.
  This register explicitly records that ruling's Phase 1 baseline approval status
  and distinguishes it from subsequent independent conformance verification
  and implementation acceptance.
  This record does not claim that the entire BMCP Unified implementation is complete,
  nor does it claim that any unverified runtime behavior has passed acceptance.

- evidence:
  - `14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md`
  - `ARCHITECTURE_ROADMAP.md`
  - `08-bmcp-protocol/protocol-index.md`

- not_covered:
  - This does not claim that any schema version beyond BMCP 1.2.17 has been approved.
  - This does not claim that complete recursive JSON Schema runtime validation has been implemented.
  - This does not claim that all protocol conformance claims have been independently verified.
  - This does not claim that any release has thereby been authorized.
  - This does not claim that all contents of the V3 ruling have been implemented.

## Register limitation

The six entries above record bounded consumption facts and their evidence
locations. They do not change the approval status, lifecycle status, steward,
or authority of any referenced ADR. They do not create Owner approval,
independent review, or acceptance evidence where none is recorded.
