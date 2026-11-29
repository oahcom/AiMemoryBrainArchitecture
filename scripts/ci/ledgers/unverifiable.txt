# UNVERIFIABLE Independent Ledger

Status: ACTIVE
Governance issue: #1350
Classification: UNVERIFIABLE
Ledger owner: USER-PRINCIPAL-DELEGATED

## Purpose

This ledger records individual objects for which the required verification
cannot currently be completed.

UNVERIFIABLE is an evidence-verification state. It does not imply that
an object is outside scope, that it is valid, or that a verification
failure may be ignored.

Every object must have its own record. An empty ledger means that no
individual UNVERIFIABLE disposition has yet been recorded.

## Field definitions

| Field | Required meaning |
|---|---|
| record_id | Stable unique ledger record identifier |
| manifest_path | Repository-relative manifest path |
| work_item_id | Work-item identity |
| object_identity | Exact manifest field, object, or artifact identity |
| verification_requirement | The specific verification that must be performed |
| unverifiable_reason | Concrete reason verification cannot currently complete |
| evidence_ref | Repository-relative evidence path or historical source |
| evidence_detail | Reproducible evidence of the verification limitation |
| accountable_owner | Responsible Owner or explicitly delegated authority |
| disposition_status | NOT_VERIFIED, EVIDENCE_PENDING, OWNER_DISPOSITION_REQUIRED, or RESOLVED_WITH_EVIDENCE |
| recorded_at | Date the disposition was recorded |
| recheck_condition | Concrete event or condition enabling re-verification |
| recheck_procedure | Exact command or reproducible verification procedure |
| recheck_evidence_ref | Evidence required to close the record |

## Classification constraints

- UNVERIFIABLE and NO_SCOPE are separate classifications.
- An entry must not claim NO_SCOPE as its classification.
- UNVERIFIABLE is never equivalent to VERIFIED.
- A failed or unavailable verification must not be silently converted
  into a successful result.
- Resolution requires new evidence and a recorded verification result.
- An Owner decision alone does not establish that an artifact was verified.
- No general-purpose allowlist is authorized by this ledger.

## Records

| record_id | manifest_path | work_item_id | object_identity | verification_requirement | unverifiable_reason | evidence_ref | evidence_detail | accountable_owner | disposition_status | recorded_at | recheck_condition | recheck_procedure | recheck_evidence_ref |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|

No individual UNVERIFIABLE records have been established as of the
initial creation of this ledger. This is an empty record set, not a
blanket UNVERIFIABLE authorization.
