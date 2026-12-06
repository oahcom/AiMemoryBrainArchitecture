# Evidence Index

**Document:** `TECH-REALITY-001-C`  
**Purpose:** Define how evidence references in this directory are classified, recorded, and consumed.

## 1. Directory scope

`evidence/` is a **reference-oriented evidence index**. It identifies source material, captured observations, and verifiable handles so reviewers can locate and independently inspect the underlying material.

It is not an immutable audit store. Immutable security and audit authority belongs to Owner I and its governed systems. A file in this directory, a copied log, or a trace excerpt MUST NOT be represented as the authoritative audit record.

## 2. Evidence classifications

- `HISTORICAL_ONLY` — Evidence captured for a past state, version, or time window. It may explain prior decisions but MUST NOT be presented as proof of current behavior without a fresh check.
- `REPOSITORY_OBSERVED` — Bytes, metadata, or repository state directly inspected at a stated revision or time. This establishes what was observed in that scope, not whether the content is correct or approved.
- `NOT_VERIFIED` — A claim or source has been identified, but the required inspection or independent verification has not been completed.
- `NOT YET MEASURED` — A required runtime, CI, performance, integration, or other measurement has not been performed. Do not replace this status with an estimate or expected result.

Classification describes evidence maturity and scope; it does not grant authority or imply approval.

## 3. What this directory proves

When the reference is complete and its handle remains accessible, an entry can establish:

- Which source type was consulted.
- How the source was collected or inspected.
- The `as-of` time or revision to which the observation applies.
- Which specific bytes, revision, or run can be independently checked.

An entry does **not**, by itself, establish:

- Factual truth, correctness, completeness, or runtime behavior beyond the observed scope.
- Approval by any Owner, including cross-owner approval.
- Authorization, immutable audit admissibility, or production readiness.
- That a historical observation remains true at the present time.

## 4. Required evidence reference format

Every evidence entry MUST include all four fields:

| Required field | Meaning |
|---|---|
| Source type | Repository file, commit, blob, CI run, official specification, runtime observation, or other explicit source category |
| Collection method | How it was obtained: direct repository fetch, pinned source inspection, CI log inspection, controlled execution, etc. |
| `as-of` | Timestamp, revision, version, or explicitly bounded observation time |
| Verifiable handle | Exact commit, blob, or run ID that allows the observation to be checked |

If any field is absent, mark the entry `INCOMPLETE`. A URL or descriptive filename alone is not a substitute for a required verifiable handle where a commit, blob, or run ID is applicable. Never invent, abbreviate, or infer an identifier.

For a source that has no commit/blob/run handle, state that limitation explicitly and mark the reference `INCOMPLETE` until an acceptable independently verifiable handle is available. For work not performed, use `NOT YET MEASURED`; do not fabricate a run.

## 5. Relationship to files in this directory

This README defines the index conventions only. Other files under `evidence/` contain source inventories, pinned references, captured observations, or evidence-specific notes. They remain responsible for their own scope, dates, limitations, and handles.

Do not duplicate another file's substantive analysis here. Link to the relevant evidence entry and preserve its classification and limitations when citing it elsewhere.

## 6. Normative requirements

- **TR1C-E-001:** `evidence/` MUST be treated as a reference index, not as the immutable audit authority; I retains audit authority.
- **TR1C-E-002:** Each evidence entry MUST state its evidence classification and scope.
- **TR1C-E-003:** Each evidence reference MUST contain source type, collection method, `as-of`, and a verifiable handle; otherwise it MUST be marked `INCOMPLETE`.
- **TR1C-E-004:** Historical or repository-observed evidence MUST NOT be represented as proof of present truth, Owner approval, or production readiness.
- **TR1C-E-005:** Unperformed measurements MUST be marked `NOT YET MEASURED`; expected outcomes MUST NOT be reported as observed results.
- **TR1C-E-006:** Referencing evidence MUST preserve the source's limitations and MUST NOT upgrade its authority or classification.

---
