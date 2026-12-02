---
document_metadata:
  domain: consistency-recovery
  role: design-specification
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-02"
      last_verification_note: "Static evidence captured at origin/main @ 7ecd1d5955; only source code, call relationships, script presence and an offline run of the matrix script were checked. No runtime, signature, D service or database migration evidence is claimed."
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
    canonical_status: Candidate
    canonical_scope: "Increment work-item scope for the four remaining local Fence issue/advance surfaces, plus the scope for upgrading D issuer from string comparison to verifiable binding"
    canonical_scope_id: "consistency-recovery/fence-increment-work-item-scope"
    canonical_scope_keywords:
      - forget-fence
      - fence-generation
      - protocol-sequence
      - issuer-binding
      - regression-gate
      - migration
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Fence Remaining Over-Issuance and Issuer Binding: Increment Work-Item Scope

- Document ID: STORAGE-FENCE-INCREMENT-SCOPE-001
- Work item: M20-FENCE-INCREMENT
- Baseline: `origin/main @ 7ecd1d5955` (static evidence captured 2026-12-02)
- Chinese counterpart: [Fence 剩余越权与 Issuer 绑定：增量工作项范围说明](fence-increment-work-item-scope.md)
- **Status: CANDIDATE**
- Audience: implementers, reviewers, governance-gate maintainers
- Boundary: defines scope, remediation contracts and acceptance criteria only. It contains no paste-ready Rust implementation and makes no claim that any implementation is complete, verified or approved.

## §1 Increment Work-Item Scope

### 1.1 Title and Objective

**Objective: eliminate the remaining four surfaces where a local component issues or advances a logical Fence value, and establish a verifiable issuer identity binding for authoritative Fence projections. Clearing the matrix is a supporting audit result, not the objective of this work item itself.**

This work item uses `origin/main @ 7ecd1d5955` (evidence captured 2026-12-02) as its only baseline. `#2129` is already merged into main (`9e9aa5312f`), but its fail-closed change to `record_forget` does not mean the production Fence issuance chain has converged. That function has no production caller, so it cannot be treated as a resolution of the remaining production over-issuance surfaces.

This work item follows the authority boundary in `AID-2026-707/prompt-v1.md` §4 and `storage-physical-consistency-contract.md`: D is the sole issuer of logical Fence/Cursor values; Storage may persist, verify and enforce exact D values, but must not independently create, increment, reconstruct or substitute logical authority sequences.

### 1.2 In-scope

| ID | Component | Current problem | Deliverable |
|---|---|---|---|
| FENCE-01 | `memory-compiler/src/admission.rs`: `AdmissionStore::install_fence` | Locally computes `fence_generation + 1` and `protocol_sequence + 1` | Remove local issuance of Fence/Protocol authority values; consume a verifiable D authority receipt instead |
| FENCE-02 | `memory-compiler/src/admission.rs`: `final_publication_gate` | Locally increments `protocol_sequence` and writes it to `admission_meta` | Remove local logical Protocol-sequence advancement from the production publication path |
| FENCE-03 | `memory-storage-sqlite/src/lib.rs`: `next_fence_sequence`, `forget_memory`, `forget_version` | Allocates a local Fence sequence via `MAX(fence_sequence)+1` | Separate the local sequence from the D-issued logical Fence value while preserving target-level idempotency and the original receipt semantics |
| FENCE-04 | `memory-storage-sqlite/src/projection_gate.rs`: `rebuild_projection_from_authority` | Allocates a local projection generation via `MAX(generation)+1` | Establish the local-version nature of the physical projection generation; forbid interpreting it as a D authority watermark; evaluate whether a separate physical-version allocator is needed |
| ISSUER-01 | `memory-event-store-sqlite/src/authoritative_fence.rs` | issuer is the caller-supplied string `"D"` | Add an issuer credential verification entry point; reject D authority established only by a self-declared string |
| ISSUER-02 | `brain-cli/src/main.rs`: `restore-authoritative` | Re-stamps existing local projection rows as `D_AUTHORITY_ISSUER` | The restore flow must verify the original credential or a D service receipt; it must not raise trust by local re-stamping |
| ISSUER-03 | Production read and write boundaries of the three `authoritative_fence.rs` files | The write side checks the issuer string, but the read side `projection_for` does not verify issuer | Establish one consistent verification entry covering projection reads, restore, replay and authoritative consumption |

**Boundary decision for FENCE-01 and FENCE-02: include both in the same increment work item, but keep them as two separate deliverables and acceptance items.**

`install_fence` currently has zero production callers; only two tests in the same file call it. Its `FenceInstallReceipt` has production consumers in the read-only `observe_fence` and in `final_publication_gate` request construction. It is not a BMCP wire receipt and not an idempotency key.

However, `final_publication_gate` is a real production publication path: `memory-compiler/src/lib.rs:788-822` first calls `observe_fence()`, then builds a `PublicationGateRequest` and calls `final_publication_gate`. The `let next_sequence = meta.protocol_sequence + 1` at `admission.rs:1018` is not matched by the current matrix rules, but like `:932` in `install_fence` it advances a local logical Protocol authority value.

Therefore **`:1018` must be included in FENCE-02 and must not be excluded because the matrix misses it.** Fixing only `install_fence` would leave the same over-issuance in the real production publication chain; clearing only the two matrix-reported admission hits would not prove that Protocol advancement authority has returned to D.

FENCE-04 is classified differently: `storage_projections.generation` is a local physical version number scoped to a `projection_key`; the actual D authority watermark is `d_fence_generation` and the D commit position is `d_commit_cursor`. The physical version must not be deleted merely to clear the matrix; its naming, persistence, comparison and external visibility boundaries must be made explicit.

### 1.3 Out-of-scope

1. Do not modify BMCP wire formats, message types, field layout or protocol compatibility.
2. Do not modify BMCP schemas, and do not repackage a local receipt as a D authority receipt.
3. Do not restructure the overall crate layering of `memory-compiler`, `memory-event-store-sqlite` or `memory-storage-sqlite`.
4. Do not treat merging the three `authoritative_fence.rs` files into one as a precondition of this work item.
5. Do not rewrite test doubles or generic test frameworks unrelated to the production implementation.
6. Do not delete, truncate or rebuild existing canonical Fence history.
7. Do not make historical local sequence values look like D-issued values by editing historical data.
8. Do not continue development on the old `#2129` head or on any unmerged branch.
9. Do not treat the unmerged script on `origin/docs/m20-fence-authority-matrix` as a CI gate that already exists in main.
10. Do not achieve a cosmetic matrix clear by deleting rules, narrowing scan scope or adding ignore lists.
11. Do not conflate `storage_projections.generation` with D's logical `d_fence_generation`.
12. Do not change the target-level idempotent identity of forget, and do not make the Fence sequence an idempotency key.
13. Do not change the `publication_id` idempotency semantics of publication.
14. Do not change the existing contract that a mismatched `request_digest` returns `IdempotencyConflict`.
15. Do not redefine the Forget, Publication or Restore business lifecycles in this work item.
16. Do not claim that any signature verification, D service wiring or CI required check not yet implemented is complete.

### 1.4 Organization Options for the Three authoritative_fence.rs Files

The three files are not copies of one another; they are implementations with different responsibilities:

| File | Actual responsibility | issuer status |
|---|---|---|
| `memory-compiler/src/authoritative_fence.rs` | Adapter: `AuthoritativeCompilerFenceGate::evaluate_scopes`, `AuthoritativeFencePublicationAuthority`; delegates to event-store | No issuer logic |
| `memory-event-store-sqlite/src/authoritative_fence.rs` | The only authoritative projection store: projections, restore gate, writes and reads | Has D issuer string checks |
| `memory-storage-sqlite/src/authoritative_fence.rs` | A separate canonical Fence writer and watermark reader | No issuer field and no issuer column |

Three organization options:

**A. Keep three files.**

- Pros: preserves current crate boundaries and responsibility ownership; smallest change surface.
- Cons: a unified verification entry and call contract must still be defined explicitly, or each module will interpret authority differently.
- Risk: unifying only the interface while leaving the actual verification logic split still produces divergent trust semantics.

**B. Extract a shared verification module.**

- Pros: centralizes credential verification, issuer identity decisions and key-rotation rules; each file keeps its business responsibility.
- Cons: must handle crate dependency direction, public type exposure, test dependencies and compile boundaries.
- Risk: placing the shared module in too high a crate may introduce reverse dependencies or broaden a foundational crate's responsibility.

**C. Fully merge.**

- Pros: an opportunity to reduce duplicated data types and scattered verification entries.
- Cons: the three components have different persistence duties and business semantics; a full merge may expand dependencies and migration complexity.
- Risk: fewer files do not automatically remove multiple write paths, nor guarantee that every read path performs verification.

**This work item does not decide among A/B/C.** The review criterion is: can it be proven that creation, restore, replay and consumption of all authoritative data pass through a single, non-bypassable verification boundary?

It must be stated explicitly: **merging files is not the same as unifying the verification entry point.** Even if three files are kept, the governance objective may be met as long as the verification entry and its mandatory call relationships can be proven; conversely, even after a full merge, any call path that bypasses verification fails the requirement.

---

## §2 Per-Site Remediation Contract

### 2.1 FENCE-01: Returning Admission Fence Installation Authority

**Current semantics**

`crates/memory-compiler/src/admission.rs:916-940`, `AdmissionStore::install_fence` opens an Immediate transaction, reads `admission_meta`, compares `expected_protocol_sequence`, then locally computes `fence_generation + 1` and `protocol_sequence + 1`, writes them back and returns a `FenceInstallReceipt`.

The function has zero production callers; only two tests in the same file call it.

**Target semantics**

Candidates for review:

- Candidate A: D supplies a verified fence-installation receipt; AdmissionStore verifies the preceding state and persists exact values.
- Candidate B: D supplies a non-forgeable installation authorization; Storage verifies the authorization against current state inside the transaction.
- Candidate C: an independent Authority Adapter performs request and verification; AdmissionStore never talks to the D service directly.

All candidates must forbid local derivation of the next logical Fence/Protocol values.

**Symbols to add or change**

- `FenceInstallReceipt`: make its authority source and verifiability explicit.
- `AdmissionStore::install_fence`: accept an authoritative installation result or authorization.
- `AdmissionError::StaleFence`: express a Fence watermark conflict.
- `AdmissionError::StaleProtocol`: independently express a Protocol watermark conflict.

**Caller impact list**

- `crates/memory-compiler/src/admission.rs`: `AdmissionStore::install_fence`; adjust parameters and persistence contract.
- `crates/memory-compiler/src/admission.rs`: two test call sites; adjust test inputs and receipt assertions.
- `crates/memory-compiler/src/lib.rs`: `observe_fence` and `final_publication_gate` request construction; consume only trusted authority values and never derive new values from a local installation receipt.

`StaleFence` and `StaleProtocol` must not be collapsed into one undifferentiated error.

**Acceptance commands**

```bash
cargo test -p memory-compiler admission
rg -n 'fence_generation\s*[:=].*\+\s*1|protocol_sequence\s*[:=].*\+\s*1' crates/memory-compiler/src/admission.rs
```

Acceptance must also exercise the new authority-receipt verification and stale branches; an empty rg result alone is not proof of passing.

### 2.2 FENCE-02: Returning Protocol Advancement Authority in Final Publication Gate

**Current semantics**

`crates/memory-compiler/src/admission.rs:952-1043`, `final_publication_gate` validates the observed Fence and Protocol watermarks, work existence and equality of the dependency receipt set, then locally performs `meta.protocol_sequence + 1` at `:1018`, updates `admission_meta` and returns a `PublicationReceipt`.

This path has a real production caller: `crates/memory-compiler/src/lib.rs:788-822`.

**Target semantics**

Candidates for review:

- Candidate A: D issues the exact Protocol sequence during publication authorization; Storage verifies and persists it.
- Candidate B: D supplies a publication authorization credential; the Admission Gate verifies it and ensures the sequence is bound to the request.
- Candidate C: wrap authoritative sequence allocation in an independent Publication Authority; the Gate only performs a conditional commit.

No candidate may keep the local logical-sequence advancement at `:1018`.

**Symbols to add or change**

- `PublicationGateRequest`: make the authoritative receipt or authorization input explicit.
- `PublicationReceipt`: preserve publication identity, the exact Protocol value and its authority source.
- `final_publication_gate`: verify the authoritative advancement result instead of allocating it.
- `PublicationIdempotencyRecord`: reuse the existing equivalent record if present; do not introduce a second identity mechanism.

**Caller impact list**

- `crates/memory-compiler/src/admission.rs`: `final_publication_gate`; change sequence acquisition and persistence semantics.
- `crates/memory-compiler/src/lib.rs`: the production compiler-publication path; pass authoritative authorization and consume the receipt.
- The corresponding admission/publication tests in `crates/memory-compiler`: adjust success, conflict, retry and duplicate-submission cases.

Must preserve:

1. `publication_id` remains the publication idempotency identity.
2. A retry with the same `publication_id` and same request must return the original idempotent result.
3. The same `publication_id` with a different `request_digest` must return `IdempotencyConflict`.
4. `StaleProtocol` and `StaleFence` must express their respective watermark conflicts separately.
5. A retry must not mask a conflict by issuing another logical sequence.

**Acceptance commands**

```bash
cargo test -p memory-compiler publication
cargo test -p memory-compiler admission
rg -n 'protocol_sequence\s*\+\s*1|next_sequence' crates/memory-compiler/src/admission.rs
```

Acceptance must prove that a repeated publication does not change the original receipt, and that digest conflicts do not degrade into silent overwrites.

### 2.3 FENCE-03: Separating Forget Fence Sequence from D Authority Values

**Current semantics**

`crates/memory-storage-sqlite/src/lib.rs:216-231`, `next_fence_sequence` allocates a sequence locally via `MAX(fence_sequence)+1`.

`forget_memory` (`:1058-1129`) and `forget_version` (`:1131-1216`) perform target checks, the idempotency lookup, state updates and the fence-row insert inside an Immediate transaction. A repeated call for the same target returns the existing `fence_sequence`.

The return value passes through the `MemoryStorage` trait (`memory-storage/src/lib.rs:151/159`) and `MemoryStore::forget_memory/forget_version` (`memory-store/src/lib.rs:190/203`) to `brain-cli/src/main.rs:1111-1135`, where it becomes the user-visible receipt.

**Target semantics**

Candidates for review:

- Candidate A: introduce a D-issued logical Fence value and keep a separate local physical record ID used only for local ordering.
- Candidate B: D supplies the exact canonical Fence sequence; the local transaction only persists that value.
- Candidate C: separate canonical target identity from local append position; forbid interpreting the local position as a D logical sequence.

Candidates must state whether the cross-crate trait return value still represents an authoritative Fence value; renaming a variable while keeping the old semantics is not acceptable.

**Symbols to add or change**

- `next_fence_sequence`: remove its local logical-sequence allocation duty.
- `AuthoritativeCanonicalFence`: make its authority source and verifiability explicit.
- `ForgetReceipt`: evaluate whether it should distinguish an authoritative receipt from a physical storage position.
- `MemoryStorage::forget_memory`, `MemoryStorage::forget_version`: define the return contract explicitly.
- `MemoryStore::forget_memory`, `MemoryStore::forget_version`: keep facade semantics consistent.

**Caller impact list**

- `crates/memory-storage-sqlite/src/lib.rs`: `next_fence_sequence`, `forget_memory`, `forget_version`.
- `crates/memory-storage/src/lib.rs`: `MemoryStorage::forget_memory`, `MemoryStorage::forget_version`, two trait methods.
- `crates/memory-store/src/lib.rs`: the corresponding two facade methods.
- `crates/brain-cli/src/main.rs`: the two production call sites; change the field semantics of the user-visible receipt.
- About 12 test files across `memory-context`, `memory-store/tests`, `memory-storage-sqlite/tests` and `brain-cli/tests`; identify and adjust each assertion.

Must preserve: a repeated forget returns the original receipt and must not create another fence because the D authorization changed; the idempotent identity remains the target itself plus the existing canonical row, not `fence_sequence`.

**Acceptance commands**

```bash
cargo test -p memory-storage-sqlite forget
cargo test -p memory-store forget
cargo test -p brain-cli forget
rg -n 'MAX\s*\(\s*fence_sequence\s*\)|next_fence_sequence' crates/memory-storage-sqlite/src
```

Add an assertion that repeated forget returns an equal receipt, and verify that no local logical Fence sequence allocation remains.

### 2.4 FENCE-04: Classifying Projection Generation and Tightening Its Boundary

**Current semantics**

`crates/memory-storage-sqlite/src/projection_gate.rs:204-267`, `rebuild_projection_from_authority` first reads canonical authority watermarks, computes the required cursor from `commit_log` and `authoritative_canonical_fences`, validates the D watermarks and cursor, then computes the local projection generation via `MAX(generation)+1`.

`record_projection` enforces strict generation increase and requires the D cursor and D Fence watermarks not to move backwards.

The function has zero production callers; only `tests/sc12_projection_fail_closed.rs` calls it, three times. `record_projection` is called only by it.

**Target semantics**

Candidates for review:

- Candidate A: keep `generation` as an explicitly labelled projection-local physical version.
- Candidate B: let the storage engine maintain the physical version number, but never expose it as logical authority.
- Candidate C: if a separate physical version is no longer needed later, replace it with projection snapshot identity plus D watermarks.

Prefer reviewing A/B over deleting the field outright. D's `d_fence_generation` and `d_commit_cursor` must remain independent and must not be replaced by `generation`.

**Symbols to add or change**

- `rebuild_projection_from_authority`: make the physical nature of the local generation explicit.
- `record_projection`: restrict the generation's purpose and visibility.
- `ProjectionGeneration`: evaluate a distinct type to prevent conflation with the D logical generation.
- `CanonicalAuthorityWatermarks`: keep D authority watermarks expressed independently.

**Caller impact list**

- `crates/memory-storage-sqlite/src/projection_gate.rs`: `rebuild_projection_from_authority`, `record_projection`.
- `crates/memory-storage-sqlite/tests/sc12_projection_fail_closed.rs`: three call sites; adjust physical-generation versus D-watermark assertions.

This item must not delete `generation` merely to clear the matrix, and must not relax the existing cursor or watermark monotonicity checks.

**Acceptance commands**

```bash
cargo test -p memory-storage-sqlite sc12_projection_fail_closed
rg -n 'MAX\s*\(\s*generation\s*\)' crates/memory-storage-sqlite/src/projection_gate.rs
```

The rg result requires manual classification: a local physical version may remain, but no logic may treat it as a D authority watermark.

---

## §3 Minimal Form of Issuer Binding

### 3.1 Basic Contract

`memory-event-store-sqlite/src/authoritative_fence.rs:58` currently defines `D_AUTHORITY_ISSUER = "D"`; `AuthoritativeFenceProjection.issuer` and `AuthoritativeTargetFenceProjection.issuer` are plain string fields.

The current check compares `projection.issuer != D_AUTHORITY_ISSUER`. That proves string equality only; it does not prove the projection was issued by D.

More seriously, the only production path that writes issuer is `brain-cli/src/main.rs:1300-1312` (`restore-authoritative`): it walks existing local projection rows, writes `"D"` directly, then calls `restore_backup_with_gate`. A local operator can therefore re-stamp rows, and a bare string comparison cannot constitute identity verification.

This work item requires upgrading issuer from a caller-declared field to **a verifiable credential and its verification result**. A caller must not obtain authority by setting the issuer field itself.

### 3.2 Three Candidate Forms

**Candidate A: trusted key table plus digital signatures.**

- D signs the Fence projection or the full authority receipt with a controlled private key.
- The local verifier holds a trusted public-key table and selects the verification key by `kid`.
- The signed scope must bind issuer, target identity, Fence generation, commit cursor, relevant version and necessary request context.
- Pros: offline verification, persistable verification material, cross-process recovery.
- Cons: requires key management, signature format, rotation and secure storage.

**Candidate B: in-process capability/token.**

- A D authorization component creates a credential that ordinary callers cannot forge.
- Storage accepts only capabilities created or verified by a trusted Authority Adapter.
- Pros: smaller implementation boundary; suitable for in-process calls.
- Cons: cross-process persistence and backup restore need an extra trusted mechanism; an in-process token alone cannot verify offline historical projections.

**Candidate C: external D service receipt.**

- The D service returns a verifiable receipt for each issuance, restore or authorization operation.
- Storage binds the receipt to the target, version and request digest.
- Pros: issuance responsibility is explicit and authorization/revocation can be centralized.
- Cons: depends on D service availability, network protocol and retry; offline restore must define how receipts are verified.

### 3.3 Minimal Viable Boundary

A minimal viable delivery must meet at least the following:

1. An ordinary business caller cannot obtain authority merely by writing `"D"`.
2. Issuer identity is bound to the actual Fence content; copying a valid issuer string while replacing target or watermark must fail.
3. `apply_projection`, `apply_target_projection`, `restore_backup_with_gate` and authoritative read paths use the same verification contract.
4. `projection_for` must not fetch a row by namespace and hand it directly to authoritative consumption logic.
5. Unverifiable projections must fail closed and must not be downgraded to ordinary trusted data.
6. `LEGACY_UNVERIFIED` must not be upgraded to a verified D projection by the restore flow.

### 3.4 Shared Verification Entry and Crate Dependencies

The option to review is extracting a stable verification contract, not immediately merging the three files.

Prefer evaluating placement of the pure verification types and interface in a lower-level crate that does not depend on the three business implementations, or in an independent Authority Adapter crate.

Dependency direction must satisfy:

- `memory-event-store-sqlite` may consume the verification interface but must not interpret a caller-supplied string as a credential by itself.
- The `memory-compiler` adapter continues to delegate to event-store and does not reimplement issuer identity decisions.
- The `memory-storage-sqlite` canonical Fence writer must be able to verify the authority credential it accepts; a missing issuer field is not a licence to bypass the authority boundary.
- `brain-cli` may only pass a verified credential or D service receipt; it must not create a trusted issuer identity itself.

Do not assume `crates/memory-authorization/src/authoritative_fence.rs` exists in the repository. That path does not currently exist.

Whether to reuse existing issuer-trust capability must be decided after inspecting the actual interfaces, key lifecycle and whether they support signing projection content; a similar name alone is not evidence of reuse.

### 3.5 Key Rotation and Test Fixtures

If the signature option is chosen, at least define:

- `kid`: uniquely identifies the signing key.
- `epoch`: key version or trust period.
- Dual-key window: old and new public keys both verify during an agreed window.
- Old-key policy: old keys verify only; they never sign new credentials.
- Revocation policy: how historical projections signed by a revoked key are verified; historical validity must be distinguished from current issuance authority.
- Persistence policy: signature material and the projection content it binds must be recoverable together.

Test fixtures should use fixed test keys; generating an unstable key at test time must not be the only coverage. At minimum include:

1. Correct signature with correct target binding passes.
2. Changing issuer fails verification.
3. Changing target identity fails verification.
4. Changing generation, cursor or request digest fails verification.
5. An unknown `kid` fails.
6. Signing with an expired or revoked key fails.
7. An old-key historical signature still verifies under the dual-key rule.
8. `LEGACY_UNVERIFIED` cannot become a verified projection through a simple restore operation.

---

## §4 Wiring check_fence_authority_matrix.py into CI

### 4.1 Blocking Required Check

The blocking option makes the matrix script a required CI check. The script scans production Rust and fails when it finds forbidden local logical Fence/Cursor issuance or advancement patterns.

Precondition: the script exists only on the unmerged branch `origin/docs/m20-fence-authority-matrix` (tip `b8f23cb939`), not on `origin/main @ 7ecd1d5955`. A reviewed version of the script and its rules must first land in main before it can be considered as a required check.

Failure semantics should distinguish:

- Confirmed local issuance of logical authority: block.
- Physical projection-local generation: do not block automatically just because it matches the generic `MAX(generation)` rule; classify by semantics.
- Test code, historical migration code and explicitly isolated compatibility logic: exempt only after rules and review define the exemption.
- Rule parsing failure or incomplete scanning: must not silently succeed.

Impact on existing PRs: a PR that introduces new local issuance logic will be blocked; existing violations need an agreed baseline and exemption policy first, otherwise the repository may face a global block with no clear remediation path.

The migration path should first settle the script's rule contract, test fixtures and false-positive handling, then move to a required check.

### 4.2 Advisory Check

The advisory option wires the matrix into CI as an advisory check that reports hit locations, classification, rule and a diff report without blocking merges.

It can attach to an existing architecture/governance workflow, emit an artifact and retain each PR's scan result. Failure semantics include scan execution failure, rule parsing failure and actual rule hits, but the three must be reported separately and must not collapse into one success state.

Impact on existing PRs is small: the four current hits appear in the report and new hits are recorded, but merge eligibility is unchanged for now.

The migration path is: collect false positives, false negatives and semantic classification issues; establish a stable baseline and explicit exception rules; then let governance review decide whether to move to blocking.

### 4.3 Recommended Order and Items Awaiting Approval

Recommended: **advisory first, blocking later**:

1. Review and land the script on main from the unmerged branch.
2. Add rule tests, especially for `final_publication_gate` `:1018` and the classification of projection-local generation.
3. Collect real CI results in advisory mode.
4. Define the boundary between logical-authority violations and physical version numbers.
5. Draft the required-check migration proposal and let the governance process decide whether to block.

This order is a recommendation in this scope document, not an approved decision. A matrix hit count of zero also does not replace independent review of the call graph, persistence semantics and issuer verification.

---

## §5 Compatibility Strategy for Already-Persisted Legacy Values

Historical values must retain their true provenance and must not be reinterpreted as D-issued values when the new contract is established. The compatibility strategy is append-only: it does not overwrite old rows, delete old records or rebuild forged history to obtain the new format.

| Legacy data | Compatibility handling | Forbidden | Restore and replay rules |
|---|---|---|---|
| `canonical_forget_fences.fence_sequence` | Keep the existing sequence; label it explicitly as a historical local issuance sequence; add provenance classification if needed | Do not backfill D signatures; do not reinterpret the old sequence as a D logical sequence | Old records may be used for historical existence, target idempotency and local ordering; they must not alone constitute a D authority watermark |
| `admission_meta.fence_generation` / `protocol_sequence` | Keep existing watermarks and their historical provenance; distinguish old local advancement from new D-authorized values | Do not treat a larger value as proof of D authorization; do not overwrite historical facts with new values | New authorization must verify provenance; old values remain compatibility state and must not be auto-promoted to verified watermarks |
| `storage_projections.generation` | Keep it as a local physical version scoped to the projection key | Do not convert it into `d_fence_generation`; do not use it in D authority watermark comparisons | Rebuild maintains physical version and D watermarks independently; the two are compared separately |
| `authoritative_*` rows marked `LEGACY_UNVERIFIED` | Keep the old rows and their `LEGACY_UNVERIFIED` provenance marker | Do not bulk-stamp them as `"D"`; do not auto-fill new credentials during restore, import or replay | Unverified rows must not enter authoritative consumption; only rows that can present a verifiable original credential or obtain a fresh formal D authorization may enter the trusted path under the new contract |

### 5.1 Canonical Fence Historical Compatibility

`canonical_forget_fences.fence_sequence` already serves as ordering key, local persistence sequence, cross-crate trait return value and CLI-visible receipt.

The change must distinguish:

- the target identity and lifecycle facts of historical records;
- the storage and ordering use of the historical local sequence;
- the D-issued logical Fence value under the new contract.

Do not reallocate sequences to make historical records fit the new field semantics, and do not delete old records and rebuild them in D's name.

A repeated forget must still return the original receipt; it must not re-issue or re-insert because the historical record lacks the new credential.

### 5.2 Admission Watermark Compatibility

Old `admission_meta` Fence/Protocol values must not be treated as authoritative merely because they are monotonic.

Migration must define comparison rules between old watermarks and new D watermarks. In particular, "take the maximum of the two" must not be used to promote an old local watermark to a D authority watermark.

Without a trusted D authorization, the system should refuse operations requiring authoritative advancement instead of manufacturing continuity by auto-filling or backfilling.

### 5.3 Projection Physical Version Compatibility

`storage_projections.generation` and D's `d_fence_generation` and `d_commit_cursor` are different dimensions.

The physical version may continue to order local projection updates, but it must be excluded from D authority watermark comparison, authorization decisions and restore-authorization computation.

Restore may rebuild projections from trusted D watermarks, but it must not treat the local generation as evidence that D has issued anything.

### 5.4 Trust Boundary of LEGACY_UNVERIFIED

The legacy-row migration at `memory-event-store-sqlite/src/authoritative_fence.rs:147-159` currently defaults to `LEGACY_UNVERIFIED`, and reads reject any issuer other than `"D"`. That fail-closed direction should be preserved.

After the new credential mechanism ships, old records must not gain a trusted identity through a simple string update. Re-establishing an authority relationship requires an independent, verifiable D authorization source, and the original audit chain must be preserved.

The append-only boundary is: new authorization records, verification results or migration metadata may be appended; old records must not be silently overwritten to change their historical trust state. Unverifiable historical records may remain as historical facts but must not serve as new authority issuance evidence.

---

## §6 Effort and Calibration Pending

These estimates are based on the files, functions and caller counts captured by the current static evidence; they do not represent a completed code assessment or a confirmed implementation path. All ranges are initial planning values and must be recalibrated after the target contract is chosen, the full call graph is inspected and the test matrix is defined.

| ID | Main scope | Estimated files | Estimated functions | Person-days |
|---|---|---:|---:|---:|
| FENCE-01 | Admission fence installation authority, receipt verification and stale separation | 3-5 | 5-9 | 2-4 [pending measurement] |
| FENCE-02 | Final Publication Gate protocol authorization, idempotency and digest conflict | 3-6 | 6-11 | 3-5 [pending measurement] |
| FENCE-03 | Forget Fence authority value versus physical sequence separation; cross-crate interface changes | 7-14 | 8-16 | 4-8 [pending measurement] |
| FENCE-04 | Projection generation classification, type and boundary constraints | 2-4 | 3-6 | 1-3 [pending measurement] |
| ISSUER-01 | Credential model, signature or token verification, key trust management | 3-7 | 6-12 | 4-8 [pending measurement] |
| ISSUER-02 | Remove local re-stamping from the CLI restore path; wire trusted authorization | 1-3 | 2-5 | 2-4 [pending measurement] |
| ISSUER-03 | Shared verification entry across the three files and coverage of read, write, restore and replay | 4-8 | 7-14 | 3-7 [pending measurement] |

**Initial total effort: 19-39 person-days [pending measurement].**

This range excludes independent D service development, external security assessment and large-scale historical data repair. If the D service currently has no usable issuance and verification interface, or new key-management infrastructure is required, actual effort may exceed this range.

Largest sources of uncertainty:

1. **Choice of minimal issuer form.** Trusted key table with signatures, in-process capability or external D service receipt directly changes cross-process recovery, persistence format, key management and test scope.
2. **D service availability.** The current material can prove local issuance logic and an issuer-string trust gap, but cannot prove a callable D issuance service, a stable interface or an offline-verifiable credential format. If D service capability must be built, it must be costed separately.
3. **Legacy value migration tests.** Historical data in `canonical_forget_fences`, `admission_meta`, `storage_projections` and `authoritative_*` have different semantics. Migration tests must cover old databases, partial migration, backup restore, repeated replay, mixed old values and new credentials, and failure rollback; a fresh empty database is not a substitute.
4. **Real production call graph.** `install_fence` and `rebuild_projection_from_authority` currently have zero production callers, but `final_publication_gate`, the forget facade and CLI paths have real production calls. Indirect cross-crate calls, restore entries and test fixtures must still be fully re-checked before implementation.
5. **Choice of organization option.** Keeping three files, extracting a shared verification module or fully merging changes dependency direction and interface scope; no final option is presupposed, and estimates must be recalibrated after architecture review.

All person-days cover contract design, production code changes, necessary migration, targeted tests and code review; they do not include unconfirmed external D service construction.
