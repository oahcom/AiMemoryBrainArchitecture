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
  steward: "Owner B (Primary: Domain Model), Owner I, Owner D, Owner E, Owner F, Owner G, Owner H"
---

# Formal Scope Composition Meet-Semilattice Algebra and Shared-Scope `I-20` Quarantine Contract (`CM17-03`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3539` / `CM17-03`)
> **Authority & Boundaries**: Complements `02-domain-model/scope-and-permission-model.md` (§Scope and Permission Model, §8 Inputs and outputs, §14 Open decisions and interfaces) and `02-domain-model/phase-1-domain-model-freeze.md` (§7 Decision status after this freeze) via deferred Stage-2 back-links for zero file collision, while upholding `ScopeRef ≠ Grant` (`phase-2-domain-extension.md` §4 Phase 2 exclusions and ownership boundary). Strictly binds to `I-13`, `I-20`, `I-22`, `I-23`, `I-24`; does **not** introduce `I-25`.

## 1. `FormalScopeLatticeAndHierarchyContract` (`I-13`, `I-22`)

- **Bounded Meet-Semilattice**: `(S, <=, meet, bottom)` over `ScopeTuple { scope_id, tenant_id, owner_ids, parent_scope_id, ancestry_path, environment_id ∈ {prod, staging, dev, sandbox}, lifecycle_status ∈ {ACTIVE, QUARANTINED, REVOKED, TOMBSTONED} }`.
- **Narrowing-Only Composition**: Scope composition supports meet (`⊓`, narrowing) ONLY; implicit union widening (`⊔`) is strictly forbidden and MUST fail closed.
- **6 Fail-Closed Error Codes**: `UNRESOLVED_SCOPE`, `INCOMPATIBLE_PARENT`, `CYCLE_IN_SCOPE_ANCESTRY`, `MISSING_ENVIRONMENT_SCOPE`, `FORBIDDEN_CROSS_SCOPE_REFERENCE`, `INVALID_SCOPE_STATUS`.
- **Bounds (`I-22`)**: `max_co_owners_per_shared_scope [TO_VALIDATE]` and `max_ancestry_depth [TO_VALIDATE]`.

## 2. `MultiOwnerSharedScopeCompositionContract` (`I-20`)

- **Intersection-Only Semantics**: Enforces `CONST_INTERSECTION_ONLY` across co-owners; sticky `provenance_origin_owners` travel immutably with every derived record.
- **Single-Owner Revocation & `I-20` ForgetFence**: Any single co-owner revocation or `I-20` ForgetFence immediately transitions the shared scope and all descendant scopes to `SHARED_SCOPE_QUARANTINED` within `propagation_sla_ms [TO_VALIDATE]`, forbidding any bypass of single-owner `I-20` erasure via shared-scope persistence.

## 3. `CrossScopeReferenceAndInheritanceBoundaryContract` (`I-13`)

- **Explicit Allowlist Edge**: `CrossScopeReferenceAllowlistEdge` enforces `CONST_UNIDIRECTIONAL`, `CONST_EXACT_ENV_MATCH_ONLY`, `transitive_inheritance: CONST_FALSE`, and mandatory all-owner approval.
- **Owner B ↔ Owner I Boundary (`ScopeRef ≠ Grant`)**: `OwnerIAuthzHandoffEnvelope` cleanly separates Owner B domain scope applicability from Owner I policy DSL evaluation, `PermissionEpoch` fencing, and ancestor Deny ceiling (`DAG-TT-07`).

## 4. Falsifiable Acceptance Gates (`GATE-CM17-03-01`..`06`)

- `GATE-CM17-03-01`: Lattice operations satisfy associativity, commutativity, idempotence, and narrowing-only (`⊓`); implicit widening (`⊔`) fails closed.
- `GATE-CM17-03-02`: All 6 fail-closed error codes trigger deterministically on cyclic ancestry, missing environment, or incompatible parent scopes.
- `GATE-CM17-03-03`: Single co-owner revocation or `I-20` ForgetFence transitions shared scope + descendants to `SHARED_SCOPE_QUARANTINED` with zero bypass.
- `GATE-CM17-03-04`: `CrossScopeReferenceAllowlistEdge` rejects transitive hops (`A->B->C`) and cross-environment (`prod <-> staging/dev/sandbox`) references.
- `GATE-CM17-03-05`: `OwnerIAuthzHandoffEnvelope` preserves strict `ScopeRef ≠ Grant` separation and delegates policy/Deny-ceiling enforcement to Owner I (`I-13`).
- `GATE-CM17-03-06`: Bilingual `docs/en/` & `docs/zh-CN/` parity (`I-23`/`I-24`) and `TO_VALIDATE` numeric bounds (`I-22`) pass.
