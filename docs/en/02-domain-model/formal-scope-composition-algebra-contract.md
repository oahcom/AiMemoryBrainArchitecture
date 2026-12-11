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
        - "Issue #3539 (CM17-03): English mirror of formal scope composition meet-semilattice algebra and shared-scope I-20 quarantine contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3539 (CM17-03); runtime verification remains OPEN/Unverified."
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
    canonical_status: "Non-Canonical"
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
    source: "02-domain-model/formal-scope-composition-algebra-contract.md"
    en: null
    zh-CN: "docs/zh-CN/02-domain-model/formal-scope-composition-algebra-contract.md"
  steward: "Owner B (Primary: Domain Model), Owner I, Owner D, Owner E, Owner F, Owner G, Owner H"
---

# Formal Scope Composition Meet-Semilattice Algebra and Shared-Scope `I-20` Quarantine Contract (`CM17-03`)

- Source specification: [Canonical root contract](../../../02-domain-model/formal-scope-composition-algebra-contract.md)
- Source: [02-domain-model/formal-scope-composition-algebra-contract.md](../../../02-domain-model/formal-scope-composition-algebra-contract.md)
- Source revision: 82b9a642bb712987d4313d47e143898cf5a668ed
- Chinese counterpart: [形式化 Scope 组合半格代数与共享作用域 I-20 隔离契约](../../zh-CN/02-domain-model/formal-scope-composition-algebra-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3539` / `CM17-03`; binds to `I-13`, `I-20`, `I-22`, `I-23`, `I-24`; introduces no new invariants).

## 1. Meet-Semilattice Scope Algebra & Multi-Owner `I-20` Quarantine

- Bounded meet-semilattice over `ScopeTuple` (`environment_id ∈ {prod, staging, dev, sandbox}`, `lifecycle_status ∈ {ACTIVE, QUARANTINED, REVOKED, TOMBSTONED}`): narrowing-only meet (`⊓`), union widening (`⊔`) is forbidden and MUST fail closed, 6 fail-closed error codes (`UNRESOLVED_SCOPE`, `INCOMPATIBLE_PARENT`, `CYCLE_IN_SCOPE_ANCESTRY`, `MISSING_ENVIRONMENT_SCOPE`, `FORBIDDEN_CROSS_SCOPE_REFERENCE`, `INVALID_SCOPE_STATUS`), bounds `TO_VALIDATE` (`I-22`).
- `CONST_INTERSECTION_ONLY` across co-owners with sticky `provenance_origin_owners`; any single-owner revocation or `I-20` ForgetFence transitions shared scope + descendants to `SHARED_SCOPE_QUARANTINED` within `propagation_sla_ms [TO_VALIDATE]`.

## 2. Cross-Scope Allowlist, `ScopeRef ≠ Grant` & Gates (`GATE-CM17-03-01`..`06`)

- `CrossScopeReferenceAllowlistEdge`: `CONST_UNIDIRECTIONAL`, `CONST_EXACT_ENV_MATCH_ONLY`, `transitive_inheritance: CONST_FALSE`, all-owner approval; `OwnerIAuthzHandoffEnvelope` enforces `ScopeRef ≠ Grant` (`DAG-TT-07`).
- `GATE-CM17-03-01..06` verify lattice laws/narrowing-only, 6 error codes, `SHARED_SCOPE_QUARANTINED`, non-transitive exact-env allowlist, `ScopeRef ≠ Grant` handoff, and `I-23`/`I-24` + `TO_VALIDATE`.
