---
document_metadata:
  steward: "user-authorized operator (delegated by account owner)"
  domain: ai-development
  role: research
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-400/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "Documents the frontmatter fragment digest contract gap and the manifest blob-pin checker's current recognition limitations. No repository-wide verification, remediation, merge, or independent review is claimed."
    usage_status: Active
    modification_status: Modified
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
    canonical_scope: "Analysis of frontmatter fragment digest declarations and manifest blob-pin checker coverage limitations for AID-2026-400"
    canonical_scope_id: "ai-development/aid-2026-400-defect-1-frontmatter-blob-sha"
    canonical_scope_keywords:
      - "frontmatter"
      - "fragment-digest"
      - "blob-pin"
      - "checker-coverage"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# DEFECT-1 — Frontmatter fragment digests are not recognized by the manifest blob-pin checker

## Status

OPEN — latent contract-definition and checker-coverage gap.

This record documents a reproducible mismatch between the meaning of the
`frontmatter_blob_sha` declarations and the object model currently understood
by the manifest blob-pin checker.

The evidence establishes that the declarations are fragment digests rather
than whole-file Git blob identifiers, and that the checker does not currently
recognize or validate this declaration family.

No repository-wide conformance, acceptance, or remediation is claimed.

## Classification

`contract-definition-gap`

The unresolved issue has two related parts:

1. The repository has not established a canonical contract for a digest that
   identifies a frontmatter fragment embedded within a file, rather than a
   complete repository blob.
2. The current checker does not recognize `frontmatter_blob_sha` as a
   declaration family. Simply broadening its key-name matcher would cause the
   existing whole-file locator logic to compare fragment digests against
   complete-file content and report false mismatches.

This record does not prescribe a particular fragment-addressing or storage
format.

## Current in-tree trigger

`NOT_OBSERVED_BY_CURRENT_CHECKER`

The five `frontmatter_blob_sha` values in
`work-items/AID-2026-109/manifest.yaml` remain present in the reviewed tree,
but the current checker does not enumerate them as declarations.

The repository also contains a descriptive inventory occurrence in
`work-items/AID-2026-330/blob-declaration-inventory.md`. That occurrence
describes the declaration family; it is not a sixth manifest declaration.

The absence of checker findings for this field must not be interpreted as
validation or conformance. The field is currently outside the checker's
recognized declaration set.

## Reproduction status

`REPRODUCED_WITH_MANIFEST_AND_CHECKER_INSPECTION`

The mechanism was reproduced against the reviewed tree identified below:

- All five `frontmatter_blob_sha` values in AID-2026-109 were recomputed
  from the corresponding frontmatter fragments, including the opening and
  closing `---` delimiters.
- All five recomputed fragment Git-blob SHA-1 values matched their
  declarations.
- None of the five digest values was present as a Git object in the reviewed
  repository object database. `git cat-file -t` returned exit code 128 for
  each lookup, with `could not get object info`.
- The same manifest's `restored_blob_sha` identifies an existing whole-file
  Git object. Its whole-file SHA-1 differs from all five
  `frontmatter_blob_sha` values.

These results establish that the five declarations identify frontmatter
fragments, not the complete manifest file and not independently stored Git
objects in the reviewed repository.

## Reviewed checker tree

`9d60851c`

This is the exact abbreviated commit identifier used for the read-only
reproduction and checker inspection reported for this record.

**It is the reviewed evidence baseline, not a claim that the latest
`origin/main` has been inspected or verified.**

The checker behavior, repository inventory, and reproduction results below
are limited to that reviewed tree. They must be rechecked against the exact
stable main commit selected for any future continuation.

## Summary

The defect is not that the five fragment digests fail to reproduce. They
reproduce exactly when the input is the corresponding frontmatter fragment.

The defect is that the repository has no established checker contract for
this fragment-digest declaration family, and the current checker does not
recognize it.

The existing key matcher is:

```python
BLOB_SHA256_KEY = re.compile(
    r"^(?P<base>(?:.*_)?)blob_sha256(?:_[a-z0-9]+)*$"
)
```

The reported matcher results are:

| Key | Recognized by matcher |
|---|---:|
| `frontmatter_blob_sha` | No |
| `prompt_sha256` | No |
| `x_blob_sha256` | Yes |
| `x_blob_sha256_hex` | Yes |

The current declaration walker therefore returns zero declarations for
AID-2026-109's `frontmatter_blob_sha` fields.

On the reviewed tree, the checker invocation:

```text
check_manifest_blob_pins.py --commit 9d60851c
```

reported:

```text
manifests=180 pins=330 ok=328 mismatch=0 path_missing=2 incomplete=0 unbound=0
```

There were zero output lines concerning `frontmatter_blob_sha`.

The five fragment digests are not included in the reported `pins=330`
count. Their absence from the output reflects non-recognition, not successful
validation.

## Current observability

The reviewed tree contains the literal string `frontmatter_blob_sha` in two
files, with six textual occurrences:

| File | Occurrences | Interpretation |
|---|---:|---|
| `work-items/AID-2026-109/manifest.yaml` | 5 | Manifest declarations identifying frontmatter fragments |
| `work-items/AID-2026-330/blob-declaration-inventory.md` | 1 | Descriptive inventory text referring to the five declarations |
| **Total** | **6** | **Two files; five manifest declarations** |

The inventory occurrence must not be counted as another manifest declaration.

The reported reference count in `scripts/ci/` is zero, and the reported
reference count in `tests/` is zero. Thus, the reviewed tree contains no
reported checker or test references specifically naming this declaration
family in those locations.

The following historical statement is not a current-main checker result and
must not be used as evidence of current behavior:

> `UNCLASSIFIED … source declaration has no blob_pins registration`

That wording is not present in the reviewed main code according to the
reported repository search. The `UNCLASSIFIED` classification belonged to a
different historical checker variant associated with the #1426 branch. The
current main checker has no corresponding `UNCLASSIFIED` finding category.

Likewise, the earlier statement that the object lookup returned exit code
`1` is superseded. The reproduced `git cat-file -t` lookups returned exit
code `128`.

These corrections do not invalidate the fragment-digest reproduction or the
finding that the current checker silently omits this declaration family.

## Evidence

### 1. Fragment digest reproduction

For each of the five AID-2026-109 declarations:

- The declared digest matches the Git-blob SHA-1 computed from the
  corresponding frontmatter fragment, including its opening and closing
  `---` delimiters.
- The digest is not an object identifier resolvable in the reviewed
  repository's object database.
- The same manifest's `restored_blob_sha` resolves to a real whole-file
  object and does not equal any of the five fragment digest values.

This distinguishes the fragment-digest semantics from the existing
whole-file blob semantics.

### 2. Checker key recognition

The reviewed key matcher does not recognize `frontmatter_blob_sha`.

The reported matcher results also show that `prompt_sha256` is not recognized
by this particular expression, while `x_blob_sha256` and
`x_blob_sha256_hex` are recognized.

The declaration walker returns zero declarations for AID-2026-109's
`frontmatter_blob_sha` fields. The checker output consequently contains no
findings for those fields.

### 3. Whole-file matching is not a safe implicit interpretation

A counterfactual experiment was performed without modifying the repository:
the key matcher was broadened to recognize `*_blob_sha`.

Under that experiment, AID-2026-109 produced 15 declarations. The existing
locator behavior associated the declarations with the sibling `path` and
compared their values against whole-file content.

That interpretation produced five false `MISMATCH` results for the
frontmatter fragment digests.

This is an experiment demonstrating why a simple matcher expansion is not a
valid remediation. It is not a result from the unmodified checker and must
not be represented as one.

The experiment does not establish that all 15 declarations have the same
semantics or that a particular alternative locator design is correct.

### 4. Historical checker output is not current evidence

An earlier record attributed an `UNCLASSIFIED` result on commit
`9a2063ae` to the main checker.

That attribution is not reproducible from the reviewed main checker source.
The wording came from a different checker variant associated with the #1426
branch.

This record therefore does not use that historical output to establish the
current defect. The current evidence is the direct manifest reproduction,
the current key-matcher behavior, the declaration-walker result, and the
checker output from the reviewed tree.

## Impact and boundaries

The demonstrated impact is limited to the recognition and validation of the
`frontmatter_blob_sha` declaration family.

Established:

- Five AID-2026-109 values reproduce as frontmatter-fragment Git-blob
  SHA-1 digests.
- Those values do not resolve as Git objects in the reviewed repository.
- The current checker does not enumerate or validate those five declarations.
- A naive extension of the existing whole-file matching path produces
  false mismatches in the reported counterfactual experiment.
- The reviewed `scripts/ci/` and `tests/` trees contain zero reported
  references to `frontmatter_blob_sha`.

Not established:

- That the five declarations are corrupt, forged, or intentionally
  misleading.
- That fragment digests must be removed or converted to whole-file digests.
- That frontmatter fragments must be stored as independent Git objects.
- That the repository has already adopted a canonical fragment locator.
- That every field containing `blob_sha` should be interpreted as a
  repository-object identifier.
- That the reviewed checker behavior is unchanged on a later main commit.
- That the absence of checker findings constitutes acceptance or
  verification.

## Unresolved contract questions

The following questions remain open and require an explicit repository
contract decision:

1. **Contract inclusion:** Are frontmatter-fragment digests an in-scope
   declaration type for the manifest blob-pin contract, or are they a
   separate evidence type governed by another contract?

2. **Fragment locator:** If they are in scope, how must a declaration
   identify the exact fragment within its containing file, including
   unambiguous fragment boundaries and the bytes covered by the digest?

3. **Non-object representation:** If a fragment digest is not expected to
   resolve to an independent Git object, how must the contract explicitly
   distinguish it from a repository blob identifier so that validation does
   not incorrectly require object-database membership?

No answer to these questions is implied by this defect record.

## Follow-up required for closure

This record may be closed only after the repository has made and documented
the relevant contract decision and the implementation and tests enforce that
decision.

At minimum, closure evidence must establish:

1. Whether frontmatter-fragment digests are in scope and what their
   normative semantics are.
2. The canonical locator and byte-boundary rules, if the declaration type
   remains in scope.
3. Whether the digest is expected to identify a repository object or a
   fragment computed from a containing file.
4. Checker behavior that validates the chosen contract without silently
   skipping declarations or treating fragment digests as whole-file digests.
5. Tests covering valid fragment declarations, invalid fragment boundaries,
   digest mismatch, missing locator information, and the distinction
   between fragment digests and whole-file blob identifiers.
6. A fresh exact-head checker and test result on the target commit.

Until those conditions are met, the defect remains OPEN. A zero-finding
checker result alone is not closure evidence.

## Evidence references

The evidence for this record is scoped to the read-only review of
`9d60851c` and the reported experiments against that tree:

- AID-2026-109 `manifest.yaml`: five `frontmatter_blob_sha` declarations
  and the sibling `restored_blob_sha` declaration.
- AID-2026-330 `blob-declaration-inventory.md`: descriptive inventory
  occurrence at line 293.
- `scripts/ci/check_manifest_blob_pins.py`: `BLOB_SHA256_KEY`, declaration
  walking, locator handling, and checker output for the reviewed tree.
- Git object-database lookups for the five fragment digest values and the
  `restored_blob_sha` whole-file object.
- The read-only counterfactual matcher experiment demonstrating false
  whole-file mismatches.
- Repository searches reporting zero `frontmatter_blob_sha` references in
  `scripts/ci/` and `tests/`.

These references describe evidence gathered at `9d60851c`; they are not
claims that the corresponding files or behavior have been independently
rechecked at a later main commit.

## Scope

Audit and defect documentation only.

This record does not authorize or perform:

- Changes to the manifest blob-pin checker.
- Changes to manifest schemas or declaration formats.
- Changes to manifests or existing digest values.
- Changes to baselines, ratchets, or historical ledgers.
- Changes to tests or CI workflows.
- Any push, pull-request creation, merge, or branch operation.

Any implementation or contract change must be separately specified,
authorized, tested, and reviewed against the exact target main commit.
