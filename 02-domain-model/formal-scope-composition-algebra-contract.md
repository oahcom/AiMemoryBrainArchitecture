---
document_metadata:
  domain: "domain-model"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3539 (CM17-03): FormalScopeLatticeAndHierarchyContract, MultiOwnerSharedScopeCompositionContract, and CrossScopeReferenceAndInheritanceBoundaryContract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3539 (CM17-03); runtime conformance remains OPEN/Unverified."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Candidate"
    canonical_scope: "Bounded narrowing-only meet-semilattice ScopeTuple algebra, intersection-only multi-owner I-20 quarantine, and strict ScopeRef != Grant separation"
    canonical_scope_id: "domain-model/formal-scope-composition-algebra"
    canonical_scope_keywords:
      - "scope-algebra"
      - "meet-semilattice"
      - "shared-scope-quarantine"
      - "cm17-03"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/02-domain-model/formal-scope-composition-algebra-contract.md"
    zh-CN: "docs/zh-CN/02-domain-model/formal-scope-composition-algebra-contract.md"
  steward: "Architecture Governance"
---

# Formal Scope Composition Meet-Semilattice Algebra and Shared-Scope `I-20` Quarantine Contract (`CM17-03`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3539` / `CM17-03`)
> **Authority & Boundaries**: Complements `02-domain-model/scope-and-permission-model.md` (§Scope and Permission Model, §8 Inputs and outputs, §14 Open decisions and interfaces) and `02-domain-model/phase-1-domain-model-freeze.md` (§7 Decision status after this freeze) with Stage-2 bidirectional back-links established in `02-domain-model/scope-and-permission-model.md` §14, while upholding `ScopeRef ≠ Grant` (`phase-2-domain-extension.md` §4 Phase 2 exclusions and ownership boundary). Strictly binds to `I-13`, `I-20`, `I-22`, `I-23`, `I-24`; introduces no new invariants.

## 1. `FormalScopeLatticeAndHierarchyContract` (`I-13`, `I-22`)

- **Bounded Meet-Semilattice (Aligned with `02-domain-model/scope-and-permission-model.md` §3–§4 Multi-Parent Diamond DAG)**: `(S, <=, meet, bottom)` over `ScopeTuple { scope_id, scope_kind, owner_ids, parent_scope_ids (multi-parent DAG authoritative; optional single-parent shorthand alias parent_scope_id), ancestry_dag_refs, environment_scope { environment_kind, environment_identity, tenant_or_project_scope_id, environment_version }, lifecycle_status ∈ {ACTIVE, QUARANTINED, REVOKED, TOMBSTONED} }`. Consistent with `scope-and-permission-model.md` §3–§4: `Tenant` is NOT a separate `ScopeKind` and tenant identity is carried via `environment_scope.tenant_or_project_scope_id`; `Environment` is an open extensible domain (`environment_kind` + `environment_identity`, where `prod`/`staging`/`dev`/`sandbox` are illustrative examples rather than a closed 4-value enum); and `environment_version` is a mandatory non-empty version pin (missing, null, or unversioned values MUST fail closed with `UNVERSIONED_ENVIRONMENT_SCOPE`).
- **Ownership Scope Cardinality (Phase 1 Single-Ownership vs. Phase 2 Multi-Ownership Boundary)**:
  - **Phase 1 (`Candidate` Contract Alignment with Existing Single-Ownership Baseline)**: Anchored to the already-decided asset-level single-ownership baseline in `02-domain-model/scope-and-permission-model.md` §5.1 & §14 (while this formal `ScopeTuple` algebra contract—including `|owner_ids| == 1`, narrowing-only meet-semilattice composition `⊓`, and mandatory `environment_version`—remains `Under-Review` / `Candidate` and `02-domain-model/phase-1-domain-model-freeze.md` §7 remains `Scope algebra: OPEN` until formal freeze and ADR sign-off), every canonical Memory asset MUST designate **exactly one** ownership Scope among its declared Scope references. Separately, `owner_ids` on a `ScopeTuple` identifies the co-owner set bound to that ownership-designated Scope: declaring zero ownership-designated Scope references or an empty `owner_ids` set (`|owner_ids| == 0`) MUST fail closed with `UNRESOLVED_SCOPE`; declaring multiple ownership-designated Scope references (`> 1`) or a Phase 1 multi-owner `ScopeTuple` (`|owner_ids| > 1`) MUST fail closed with `FORBIDDEN_CROSS_SCOPE_REFERENCE`; cross-party collaboration in Phase 1 requires explicit Governance grants (`09-security-governance`).
  - **Phase 2 (`CANDIDATE`, Multi-Ownership Extension Boundary)**: Multi-owner shared scopes (`2 <= |owner_ids| <= max_co_owners_per_shared_scope [TO_VALIDATE]`) are strictly scoped to Phase 2 under §2 (`MultiOwnerSharedScopeCompositionContract`) with intersection-only semantics (`CONST_INTERSECTION_ONLY`), immutable `provenance_origin_owners`, and single-owner `I-20` quarantine.
- **Narrowing-Only Composition (Phase 1 Target `Candidate` Specification; `Scope algebra: OPEN` Until Formal Freeze/ADR Approval)**: Under this `Under-Review` / `Candidate` contract's Phase 1 target specification, scope composition supports meet (`⊓`, narrowing) ONLY; implicit union widening (`⊔`) is strictly forbidden and MUST fail closed. Because this contract has not yet been formally frozen or signed off by an ADR (`decision_status: Under-Review`, `verification_status: Unverified`, `canonical_status: Candidate`), `02-domain-model/phase-1-domain-model-freeze.md` §7 (line 373) remains `Scope algebra: OPEN` for both this Phase 1 target subset and broader Phase 2/generalized scope algebra extensions until formal freeze approval.
- **Layer-02 / Layer-09 Canonical Error Code Alignment (7 Algebra Sub-Codes)**: External wire/gate failures MUST emit the authoritative Layer-02/Layer-09 error codes from `scope-and-permission-model.md` & `09-security-governance`, with the 7 algebra diagnostic sub-codes mapped 1:1 as structured sub-reasons: `SCOPE_INVALID` (`UNRESOLVED_SCOPE`, `INCOMPATIBLE_PARENT`, `MISSING_ENVIRONMENT_SCOPE`, `INVALID_SCOPE_STATUS`), `SCOPE_CYCLE_DETECTED` (`CYCLE_IN_SCOPE_ANCESTRY`), `UNVERSIONED_ENVIRONMENT_SCOPE` (`UNVERSIONED_ENVIRONMENT_SCOPE`), and `SCOPE_DENIED` (`FORBIDDEN_CROSS_SCOPE_REFERENCE`).
- **Bounds (`I-22`)**: `max_co_owners_per_shared_scope [TO_VALIDATE]` and `max_ancestry_depth [TO_VALIDATE]`.

## 2. `MultiOwnerSharedScopeCompositionContract` (`I-20`)

- **Intersection-Only Semantics**: Enforces `CONST_INTERSECTION_ONLY` across co-owners; sticky `provenance_origin_owners` travel immutably with every derived record.
- **Single-Owner Revocation & `I-20` ForgetFence**: Any single co-owner revocation or `I-20` ForgetFence immediately transitions the shared scope and all descendant scopes to `SHARED_SCOPE_QUARANTINED` within `propagation_sla_ms [TO_VALIDATE]`, forbidding any bypass of single-owner `I-20` erasure via shared-scope persistence.

## 3. `CrossScopeReferenceAndInheritanceBoundaryContract` (`I-13`)

- **Explicit Allowlist Edge**: `CrossScopeReferenceAllowlistEdge` enforces `CONST_UNIDIRECTIONAL`, `CONST_EXACT_ENV_MATCH_ONLY`, `transitive_inheritance: CONST_FALSE`, and mandatory all-owner approval.
- **Owner B ↔ Owner I Boundary (`ScopeRef ≠ Grant`)**: `OwnerIAuthzHandoffEnvelope` cleanly separates Owner B domain scope applicability from Owner I policy DSL evaluation, `PermissionEpoch` fencing, and ancestor Deny ceiling (`DAG-TT-07`).

## 4. Falsifiable Acceptance Gates (`GATE-CM17-03-01`..`06`)

- `GATE-CM17-03-01`: Lattice operations satisfy associativity, commutativity, idempotence, and narrowing-only (`⊓`); implicit widening (`⊔`) fails closed.
- `GATE-CM17-03-02`: All 7 fail-closed error codes trigger deterministically with mutually exclusive conditions: `UNRESOLVED_SCOPE` on unknown/missing/unresolvable `scope_id` or missing/zero ownership (`|owner_ids| == 0` or zero ownership-designated Scope references); `INCOMPATIBLE_PARENT` on incompatible `parent_scope_id` or parent-child mismatch on a resolved `ScopeTuple`; `CYCLE_IN_SCOPE_ANCESTRY` on cyclic `ancestry_path` or self-parent cycle; `MISSING_ENVIRONMENT_SCOPE` on missing required `environment_id`; `UNVERSIONED_ENVIRONMENT_SCOPE` on missing/null/empty/unversioned `environment_version`; `FORBIDDEN_CROSS_SCOPE_REFERENCE` on disallowed cross-scope reference (non-allowlisted, transitive, cross-environment, multiple ownership-designated Scope references `> 1`, or Phase 1 multi-owner `|owner_ids| > 1`); and `INVALID_SCOPE_STATUS` on non-`ACTIVE` or unrecognized `lifecycle_status` (`QUARANTINED`, `REVOKED`, `TOMBSTONED`, or unknown) on a resolved `ScopeTuple` (strictly disjoint from `UNRESOLVED_SCOPE`).
- `GATE-CM17-03-03`: Single co-owner revocation or `I-20` ForgetFence transitions shared scope + descendants to `SHARED_SCOPE_QUARANTINED` with zero bypass.
- `GATE-CM17-03-04`: `CrossScopeReferenceAllowlistEdge` rejects transitive hops (`A->B->C`) and cross-environment (`prod <-> staging/dev/sandbox`) references.
- `GATE-CM17-03-05`: `OwnerIAuthzHandoffEnvelope` preserves strict `ScopeRef ≠ Grant` separation and delegates policy/Deny-ceiling enforcement to Owner I (`I-13`).
- `GATE-CM17-03-06`: Bilingual `docs/en/` & `docs/zh-CN/` parity (`I-23`/`I-24`) and `TO_VALIDATE` numeric bounds (`I-22`) pass.
