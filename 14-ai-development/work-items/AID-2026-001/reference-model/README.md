---
document_metadata:
  steward: "D — Memory Brain Architect"
  domain: ai-development
  role: guide
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "No approval record exists in this repository; recorded as NOT_RECORDED rather than inferred."
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---
# Forget Contract Reference Model (Non-Production)

This directory contains a small executable reference model for the AID-2026-001 Forget contract proposal.

It is intentionally isolated from production architecture and runtime code. The repository baseline inspected for this work contains architecture documents and no src/, tests/, package or service implementation tree. These tests validate only the consistency of this abstract model; they do not establish that any production component implements the contract.

## Run

```
python -m unittest discover -s 14-ai-development/work-items/AID-2026-001/reference-model -v
```

The model uses only the Python standard library. Historical baseline: 14/14 model-level tests passed under Python 3.13.5 (2026-11-18), before the expanded regression cases below. This historical result is not the current suite count and does not imply production conformance.

## Covered invariants

- Suppression linearization and terminal Forgotten identity
- No cancellation/rollback after suppression
- Separate D-domain completion and I governance assessment
- Unknown targets and generic ACKs do not count as erasure
- Bounded, expiring exceptions produce only a derived public projection
- Inventory expansion invalidates previous completion evaluation
- Stale lease fencing and request idempotency
- Backup restore applies the latest fence before serving
- Context Remove does not mutate canonical lifecycle
- Authorization denial does not install suppression

## Explicit non-guarantees

No concurrency scheduler, database transaction, WAL, distributed replica, Adapter, index, queue, real authorization provider, backup medium or production service is implemented here. DFI-001…DFI-022 still require implementation-specific fixtures and fault-injection tests. This model is a review aid, not a test substitute.


## Expanded regression suite

The current standard-library suite contains 24 model-level unit tests. A dedicated GitHub Actions workflow checks out the exact pull-request head SHA (or the pushed commit SHA on main) and runs this suite when the reference-model files change.

This CI is deliberately scoped to the in-memory reference model. A green run proves only that this abstract model's tests passed. It does not prove production authentication, authorization, persistence, concurrency, replica, index, cache, queue, adapter, context, backup or restore behavior. DFI-001…DFI-022 remain NOT EVIDENCED against production components until the authoritative runtime repository and accountable implementation owners are identified and tested.

The 24 model-level cases are not a substitute for Owner D/Owner I approvals, independent specialist review, independent integration review, full Manifest/schema validation or architecture acceptance.


### Model review correction

The regression suite now also rejects vacuous D-domain completion when the sealed canonical target inventory is empty. Without this guard, Python's `all([])` semantics would allow a zero-target operation to appear D-domain complete. This is a reference-model correction only; production inventory completeness still requires implementation-level proof.

## R3 contract reference model (dev baseline)

A second, non-production reference model was integrated for the R3 atomic
suppression contract: `r3_contract_model.py` (model) and `test_r3_contract.py`
(79 R3 contract tests). It is an in-memory model of the atomic-commit tuple,
authorization/credential binding, idempotent retry audit, and staged/published
validation — it is not production code.

### Run

```
python -m unittest discover -s 14-ai-development/work-items/AID-2026-001/reference-model -v
```

Current suite: 103 tests (79 R3 contract + 24 Forget model), CPython 3.13.5,
standard library only. The execution runbook and the per-ID evidence table are
in `R3-RUNBOOK.md` and `r3-evidence/`.

### Evidence level and non-guarantees

Three owners accepted this dev baseline: Owner D
(`OD-D-FORGET-DELTA-20261119-009`), Owner I (ACCEPT, reference-model layer
only) and Storage (`DEC-AID-2026-001-STOR-20261119-08`). A green run proves
only that this abstract model's tests passed.

Not covered: real cryptographic receipt signature verification; a production
issuer minting a fresh credential per retry; an enforced production verifier;
concurrent linearization (DFI-013); WAL / crash durability (DFI-021).
DFI-001…DFI-022 remain NOT EVIDENCED against production components, and
production activation is NOT AUTHORIZED.
