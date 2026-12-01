---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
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
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-602 — Authorization Prompt Record

## 1. Work item identity

- Work Item ID: AID-2026-602
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `main`
- Exact base SHA: `d448fd6f657c70e6748870745848e81989e65983`
- Authorized branch: `fix/fence-issuer-authoritative-a1`
- Class: CODE/ARCH
- Risk: R2
- Date: 2026-12-01

## 2. Objective

Correct the SQLite authoritative Forget Fence implementation so that
storage persists and validates logical authority values issued by D,
without creating or maintaining an independent local authority sequence.

The normative source is:

`10-storage-consistency/storage-physical-consistency-contract.md`

The implementation must conform to that document. This work item
does not authorize a normative contract amendment.

## 3. Strict implementation boundary

The only authorized production file is:

`crates/memory-event-store-sqlite/src/authoritative_fence.rs`

The implementation scope is restricted to that file.

- Do not modify another crate.
- Do not modify another production or test file.
- Do not modify architecture or normative documentation.
- Do not modify CI workflows, governance scripts, branch protection,
  required contexts, or repository policy.
- Do not introduce unrelated refactoring or dependency changes.
- Do not expand the change into another storage backend or adapter.

The Work Item carrier files are governance records, not additional
production implementation authorization.

## 4. Required authority semantics

- D is the only issuer of logical ForgetFence generation and commit cursor.
- Introduce explicit issuer identity on authoritative projections.
- Reject every projection whose issuer is not D.
- Reject stored projections whose issuer is not verified as D.
- Storage may persist and validate D-issued values.
- Storage MUST NOT generate, increment, reconstruct, or substitute
  logical authority sequence numbers.
- I permission epoch is persisted and checked as an externally
  supplied authority value, not independently minted by storage.
- Remove the global scalar `AuthorityWatermarks` authority model.
- Remove `authority_watermarks()`, `read_watermarks()`, and the
  `authority_watermarks` table.

## 5. Required projection behavior

- Preserve validation of nonempty namespace and reason digest.
- Preserve positive, SQLite-representable authority values.
- Identical projections remain idempotent.
- Same-generation projections with different contents fail with
  `AuthorityConflict`.
- Generation regression fails with `AuthorityRegression`.
- Cursor regression fails with `AuthorityRegression`.
- Permission epoch regression fails with `AuthorityRegression`.
- A same-namespace D-issued projection may advance when its generation
  strictly increases and none of its authority dimensions regress.
- Different namespaces maintain independent authority sequences.
- `recorded_at` is metadata and MUST NOT determine authority ordering.
- Apply the read/validate/write sequence transactionally.

## 6. Legacy migration requirements

Existing projection rows without a verified issuer must not become
D-authoritative through migration.

- Add an issuer column when migrating the existing table.
- Mark existing rows `LEGACY_UNVERIFIED`.
- Reject legacy-unverified rows as authoritative inputs.
- Do not infer D issuance from generation, cursor, epoch, timestamps,
  local transaction counters, or other storage-generated metadata.
- Remove the obsolete global watermark table.

## 7. Restore requirements

Replace scalar restore watermarks with explicit required projections.

- Each requirement identifies a namespace and its D issuer.
- Each requirement includes generation, cursor, permission epoch,
  and reason digest.
- Reject an empty requirement set.
- Reject malformed or non-D requirements.
- Verify every required namespace independently.
- Reject missing namespace projections.
- Reject issuer mismatch.
- Reject insufficient generation, cursor, or permission epoch.
- Reject a same-generation projection whose cursor or digest differs
  from the required snapshot.
- Complete all coverage checks before copying the backup or replacing
  the live database.
- Preserve fail-closed restore behavior.

Namespace coverage is not proof of typed target identity, source
identity, ScopeRefs, or transitive lineage coverage.

## 8. Normative references

Implementation must satisfy the existing storage contract, including:

- L85, L89, L95, L175, L183.
- L194-L198, L202, L204.
- L208-L214, L222, L249.
- L288-L289, L292, L297, L309, L319.
- L325-L329.

The storage contract itself is not in scope for modification.

## 9. Verification requirements

Run the following commands against the implementation:
