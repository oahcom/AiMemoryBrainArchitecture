# NO_SCOPE Independent Ledger

Status: ACTIVE
Governance issue: #1350
Classification: NO_SCOPE
Ledger owner: USER-PRINCIPAL-DELEGATED

## Purpose

This ledger records objects explicitly determined to be outside a
defined verification scope.

NO_SCOPE is a scope classification. It does not mean that evidence is
missing, unverifiable, valid, repaired, or exempt from all future review.

Every object must have its own record. An empty ledger means that no
individual NO_SCOPE disposition has yet been recorded.

## Field definitions

| Field | Required meaning |
|---|---|
| record_id | Stable unique ledger record identifier |
| manifest_path | Repository-relative manifest path |
| work_item_id | Work-item identity |
| object_identity | Exact manifest field, object, or artifact identity |
| scope_boundary | Verification scope against which exclusion is asserted |
| classification_basis | Specific factual reason the object is outside scope |
| evidence_ref | Repository-relative evidence path or historical source |
| evidence_detail | Reproducible evidence supporting the classification |
| accountable_owner | Responsible Owner or explicitly delegated authority |
| disposition_status | OPEN, OWNER_REVIEW, or RETIRED |
| recorded_at | Date the disposition was recorded |
| review_condition | Concrete condition that triggers re-evaluation |
| review_evidence_ref | Evidence required for the next review |

## Classification constraints

- NO_SCOPE and UNVERIFIABLE are separate classifications.
- An entry must not claim UNVERIFIABLE as its classification.
- An entry must never be counted as VERIFIED.
- A NO_SCOPE classification does not suppress unrelated checker failures.
- Every exclusion requires an object-specific scope boundary and evidence.
- No general-purpose allowlist is authorized by this ledger.

## Records

| record_id | manifest_path | work_item_id | object_identity | scope_boundary | classification_basis | evidence_ref | evidence_detail | accountable_owner | disposition_status | recorded_at | review_condition | review_evidence_ref |
|---|---|---|---|---|---|---|---|---|---|---|---|---|

No individual NO_SCOPE records have been established as of the initial
creation of this ledger. This is an empty record set, not a blanket
NO_SCOPE authorization.
