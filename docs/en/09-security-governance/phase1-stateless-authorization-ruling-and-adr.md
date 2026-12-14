---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance (candidate security contract; Owner adjudication pending; no runtime implementation asserted)"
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
        - "AID-2027-110; candidate only; no normative approval asserted"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate architecture contract only; Owner approval and implementation verification are pending."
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
    canonical_scope: "phase1-stateless-authorization-ruling-and-adr"
    canonical_scope_id: "security-governance/phase1-stateless-authorization-ruling-and-adr"
    canonical_scope_keywords:
      - "authorization"
      - "stateless"
      - "phase-1"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/phase1-stateless-authorization-ruling-and-adr.md"
---

# Phase 1 Stateless Authorization Ruling and ADR

- Source: [Normative source specification](../../../09-security-governance/phase1-stateless-authorization-ruling-and-adr.md)
- Source revision: 30d32dcc7b26a75f25150a442730a62a9a69f06e

> **Decision record status:** Candidate / pending Owner confirmation. This is an informative, non-canonical proposal under the C22 review boundary. It does not supersede a canonical contract, grant authority, or assert implementation.

## 1. Scope, status, and decision authority

This record isolates and resolves the Phase 1 authorization conflict tracked by Issue #3229, serving as the prerequisite baseline for A1 (Issue #3220) and A3 (Issue #3223). It is deliberately marked `Draft`, `Unverified`, `Non-Canonical`, and `Informative`. Owner confirmation is pending; until then, existing canonical documents retain their authority and any cross-document conflict resolves fail-closed.

## 2. ADR — the single Phase 1 ruling

**Ruling (candidate): Phase 1 is strictly stateless per request.** Each protected operation independently validates current issuer trust, principal, tenant, audience, action, scope, expiry window, atomic first-use nonce/request-ID anti-replay state, policy availability, D Fence freshness, and I `PermissionEpoch`. The per-request state machine is `UNBOUND -> VALIDATED | REJECTED` with a mandatory final authorization recheck immediately before protected commit or disclosure linearization (`VALIDATED -> REJECTED` on revocation or `PermissionEpoch` advance, with zero commit or disclosure). A `VALIDATED` decision applies strictly to the current request and MUST NOT be reused as an authorization credential for any subsequent request. Phase 1 explicitly inherits the full Owner I authorization binding tuple defined in `09-security-governance/principal-actor-and-authorization-contract.md` (§2 `ScopeBinding = (tenant, user, project, agent, agent_instance, task, session, environment)`, §4, and Element 2 Identity-to-Authorization Binding: authenticated issuer and subject, resolved `Principal` / `ActorRef`, Producer/Adapter identity, `action`, `resource`, `audience`, distinct `ownership_scope_ref` and `applicability_scope_refs[]`, `requested_purpose`, optional `delegation_chain_ref?` and `forget_fence_ref?` where applicable, credential/delegation provenance, and monotonic `PermissionEpoch`); missing, ambiguous, undeclared, or unauthenticated required dimensions MUST fail closed.

This ruling enforces the `Phase 1 Stateless Authorization Gate (DECIDED)` in `09-security-governance/scope-and-revocation-policy.md` (§14) and aligns with the domain-boundary delegation in `02-domain-model/scope-and-permission-model.md` (§11 & §16). It prohibits reusing a prior allow decision, signed decision lease, offline bounded-stale authorization result, stale replica, or locally inferred authorization state.

### 2.1 Candidate constructs explicitly deferred to Phase 2

| Existing construct | Phase 1 disposition | Phase 2 candidate boundary |
|---|---|---|
| Decision Cache at `09-security-governance/principal-actor-and-authorization-contract.md` (§4 & §4.2) | `CANDIDATE (Phase 2)`; prohibited in Phase 1 | May be reconsidered only with explicit Owner I approval, twelve-dimension binding, revocation-freshness proof, bounded lifetime, and independent threat review |
| Decision Lease / bounded-stale offline mode at `09-security-governance/scope-and-revocation-policy.md` (§4.1, §4.2, §12, §14, §15) | `CANDIDATE (Phase 2)`; prohibited in Phase 1 | May be reconsidered only as an explicit protocol with monotonic freshness, revocation fencing, and fail-closed expiry |
| Implicit cache, stale fallback, offline grace, or degraded allow | Prohibited | No implied Phase 2 approval; each construct requires a separate reviewed decision |

Phase 1 MUST NOT silently cache an authorization result across requests. Phase 1 MUST NOT convert `POLICY_UNAVAILABLE`, stale epoch, network partition, or an indeterminate verifier result into an allow. Phase 1 MUST NOT issue or accept an offline lease for a new protected request.

### 2.2 Cross-document conflict matrix and interim fail-closed precedence

On the historical `release/2026-12-10` line-anchor snapshot (`e479371c0e43739b67888350b859726e9da7cef6`, distinct from PR #3353's merge-base `dee449a0c0aa676ce77725ca1186e21c4ae57a5d`), residual cache/lease clauses in `09-security-governance` lacked explicit `CANDIDATE (Phase 2)` qualifiers. On `release/2026-12-13` / `release/2026-12-14` (PR #4084 / `AID-2027-1242`, tracking Issue #4129 / #3229), those clauses have been synchronized as follows:

| Canonical anchor | Historical position (`release/2026-12-10`) | Synchronized Phase 1 disposition (`release/2026-12-13` / `release/2026-12-14`) |
|---|---|---|
| `02-domain-model/scope-and-permission-model.md` §11 & §16 (post-PR #3237) | Delegates cross-request authorization-decision caching and decision-lease adjudication exclusively to Owner I (`09-security-governance`) | Confirms Owner I single-authority boundary; no implicit domain-layer caching |
| `09-security-governance/scope-and-revocation-policy.md` §14 | Explicitly freezes `Phase 1 Stateless Authorization Gate (DECIDED)` prohibiting cross-request authorization decision caching and decision leases | **Controlling strictest baseline** in Phase 1 |
| `09-security-governance/scope-and-revocation-policy.md` §4.2 (and §4.1, §12, §14, §15 cross-references) | Retained Decision Lease and bounded-staleness offline mode wording without per-clause `CANDIDATE (Phase 2)` tags | Synchronized in PR #4084 with explicit `CANDIDATE (Phase 2)` qualifier and Phase 1 prohibition; MUST NOT be interpreted as permitting Phase 1 Decision Lease, offline bounded-stale authorization, or cross-request authorization caching |
| `09-security-governance/principal-actor-and-authorization-contract.md` §4 & §4.2 | Referenced Decision Cache dimensions and short revocable leases without Phase 1 prohibition | Synchronized in PR #4084 with explicit `CANDIDATE (Phase 2)` tags and Phase 1 prohibition; MUST NOT be interpreted as authorizing cross-request reuse of prior `ALLOW` decisions or leases in Phase 1 |

Any residual conflict between `02-domain-model` and `09-security-governance` (or within `09-security-governance`) MUST resolve **fail-closed** in favor of strict per-request stateless authorization: Decision Cache, Decision Lease, and offline bounded-stale authorization are uniformly `CANDIDATE (Phase 2)` and strictly forbidden in Phase 1.

## 3. Per-request state machine

| State / input | Required checks | Transition | Observable result |
|---|---|---|---|
| `UNBOUND` + new request | Parse a complete request envelope; bind the full Owner I authorization binding tuple (`ScopeBinding = (tenant, user, project, agent, agent_instance, task, session, environment)`, resolved `Principal`/`ActorRef`, `resource`, `audience`, `action`, distinct `ownership_scope_ref` and `applicability_scope_refs[]`, `requested_purpose`, applicable `delegation_chain_ref?` and `forget_fence_ref?`, authenticated issuer/credential provenance), plus nonce and request identifier | Continue only if all required fields are present and well-formed | No authority is implied by parsing |
| `UNBOUND` + malformed, expired, or replayed binding | Reject missing identity, ambiguous scope, mismatched tenant/audience/issuer/action, expired window, malformed proof, or duplicate/reused nonce | `REJECTED` | `SCOPE_MISMATCH` or `AUTHORIZATION_INDETERMINATE` |
| Fresh trust, policy, and first-use nonce available | Verify issuer signature, current trust root, expiry window, atomic first-use nonce/request-ID acceptance, D Fence state, current I `PermissionEpoch`, and exact scope/action | `VALIDATED` for this request only | Permit entry to bound execution only; subject to mandatory pre-commit/pre-disclosure recheck |
| `VALIDATED` at protected commit/disclosure linearization | Mandatory final authorization recheck against current revocation state, D Fence freshness, and I `PermissionEpoch` immediately before commit or disclosure | Keep `VALIDATED` only if still current; else `VALIDATED -> REJECTED` | On recheck failure, abort with `PERMISSION_EPOCH_STALE` or `POLICY_UNAVAILABLE`; zero protected commit or disclosure |
| Trust/policy/authority unavailable | Do not consult an earlier allow, local cache, stale replica, or offline lease | `REJECTED` | `POLICY_UNAVAILABLE` |
| Current permission epoch differs from proof | Require fresh evidence bound to current `i_permission_epoch` | `REJECTED` | `PERMISSION_EPOCH_STALE` |
| D Fence generation/cursor cannot be proven current | Do not infer authority from storage-local watermarks | `REJECTED` | `AUTHORIZATION_INDETERMINATE` |
| Request completes | Destroy request-scoped decision material and release request-local references | Terminal | No reusable authorization artifact remains |

A `VALIDATED` result is not serializable into a general-purpose cache key and MUST NOT be replayed for another request, even when principal and action strings are identical. Idempotency of an operation does not imply reusability of its authorization decision. A validly signed, correctly scoped request MUST still be rejected if its nonce/request-ID fails atomic first-use acceptance or its expiry window has elapsed.

## 4. Fail-closed error semantics

- `PERMISSION_EPOCH_STALE`: proof epoch is lower than, higher than, absent from, or otherwise not exactly bound to the current I `PermissionEpoch`; no numeric coercion or fallback is allowed.
- `POLICY_UNAVAILABLE`: the authoritative policy or current revocation state cannot be consulted and verified.
- `AUTHORIZATION_INDETERMINATE`: proof verification, issuer freshness, expiry window, atomic first-use nonce/request-ID anti-replay verification, D Fence freshness, or request binding cannot produce a determinate, fresh first-use result (including duplicate or reused nonces).
- `SCOPE_MISMATCH`: principal, tenant, audience, action, target, namespace, or scope digest does not exactly match the request's authorized binding.

Errors are deny outcomes, not retry-as-allow signals. A retry is a new request and must repeat all checks against current authority.

## 5. Negative boundary matrix

| Case | Input precondition | Violation condition | Expected transition | Required fail-closed result |
|---|---|---|---|---|
| N1 | Prior request succeeded (`VALIDATED`) | New request attempts to reuse the previous allow decision | `UNBOUND -> REJECTED` | `AUTHORIZATION_INDETERMINATE`; no cache read |
| N2 | Phase 1 runtime initialization or request | Decision Cache or Decision Lease is enabled in Phase 1 | `UNBOUND -> REJECTED` | Configuration rejected; no implicit fallback |
| N3 | Proof carries an older or mismatched epoch | I `PermissionEpoch` advanced after proof issuance | `UNBOUND -> REJECTED` | `PERMISSION_EPOCH_STALE` |
| N4 | Request enters authorization evaluation | D Fence snapshot is missing, stale, or unverifiable | `UNBOUND -> REJECTED` | `AUTHORIZATION_INDETERMINATE` |
| N5 | Policy service unreachable or partitioned | Caller relies on offline lease or bounded-stale mode | `UNBOUND -> REJECTED` | `POLICY_UNAVAILABLE`; offline lease forbidden |
| N6 | Valid proof for another tuple | Principal, tenant, audience, action, or scope differs | `UNBOUND -> REJECTED` | `SCOPE_MISMATCH` |
| N7 | Request carries proof envelope | Signature, expiry window, nonce, or proof schema cannot be verified, or nonce/request-ID is duplicate/reused (fails atomic first-use acceptance) | `UNBOUND -> REJECTED` | `AUTHORIZATION_INDETERMINATE`; replay rejected |
| N8 | Identical principal/action retry | Previous `VALIDATED` result is presented for a new request | `UNBOUND -> REJECTED` | `AUTHORIZATION_INDETERMINATE`; no cross-request decision reuse |
| N9 | Request passed initial check (`VALIDATED`) | Permission is revoked or I `PermissionEpoch` advances before protected commit/disclosure linearization | `VALIDATED -> REJECTED` | `PERMISSION_EPOCH_STALE` or `POLICY_UNAVAILABLE`; zero protected commit or disclosure |

## 6. Cross-document alignment and prerequisite wiring

Historical PR `#3054` is `closed` (`merged=false`) and only modified `security-and-identity-overview.md` mirrors and `AID-2027-075`; it is not a dependency for this ADR. PR `#3237` was merged onto `release/2026-12-09` (`2026-12-09T16:01:30Z`, merge commit `031ffbe8eef3fea8a19d94fbb8be7f249b9c6f13`), whose history has propagated into subsequent release baselines including `release/2026-12-13` and `release/2026-12-14`. The authorized canonical synchronization tracked under Issue `#4129` (follow-up to Issue `#3229`; sync PR `#4084`) across `09-security-governance/scope-and-revocation-policy.md`, `09-security-governance/principal-actor-and-authorization-contract.md`, and `09-security-governance/README.md` (and their `docs/en/` and `docs/zh-CN/` mirrors) is now applied and machine-verified by `scripts/ci/test_phase1_stateless_auth_conflict_matrix.py`, while `02-domain-model/scope-and-permission-model.md` (§11 & §16) Owner I delegation alignment is verified against this ruling:

| Synchronization item (Issue #4129 / #3229) | Canonical section anchor | Applied status (`release/2026-12-13` / `release/2026-12-14`, PR #4084) |
|---|---|---|
| `scope-and-revocation-policy.md` (root, `docs/en/`, `docs/zh-CN/`) | `### 4.2 Leases` & `### 14. Decision cache and lease validity` (plus §4.1, §12, §15 cross-references) | **APPLIED**: tagged `CANDIDATE (Phase 2)` — prohibited in Phase 1, cross-referencing this ruling (superseding historical unmerged PR `#3054`) |
| `principal-actor-and-authorization-contract.md` (root, `docs/en/`, `docs/zh-CN/`) | `## 4.` Decision cache & `### 4.2` fail-closed lease rule | **APPLIED**: tagged `CANDIDATE (Phase 2)` — cross-request decision reuse and leases prohibited in Phase 1, cross-referencing this ruling |
| `02-domain-model/scope-and-permission-model.md` (root, `docs/en/`, `docs/zh-CN/`) | §11 & §16 Owner I delegation | **VERIFIED**: delegates cross-request authorization-decision caching and decision-lease adjudication exclusively to Owner I (`09-security-governance`), aligned with this Phase 1 stateless ruling |
| `09-security-governance/README.md` (root, `docs/en/`, `docs/zh-CN/`) | Document index | **APPLIED**: added index entry pointing to `phase1-stateless-authorization-ruling-and-adr.md` |

**Promotion boundary:** All required cross-document synchronization edits tracked by Issue `#4129` / `#3229` are applied in PR #4084 and verified by `scripts/ci/test_phase1_stateless_auth_conflict_matrix.py`. Promotion of this ADR from `Draft` / `Non-Canonical` to `Canonical` / `Normative` remains gated on explicit Owner I / Architecture Governance ratification during release-train promotion.

## 7. Verification boundary

| Verification | Expected evidence | Status |
|---|---|---|
| Stateless state-machine conformance | Independent per-request transition tests for N1–N9 | `NOT RUN` — architecture acceptance specification only |
| A1 proof and epoch binding | Cross-reference to Issue #3220 contract | `NOT RUN` — `rust-impl-out-of-scope` |
| A3 scope / revocation binding | Cross-reference to Issue #3223 contract | `NOT RUN` — `rust-impl-out-of-scope` |
| Runtime cache / lease absence | Runtime instrumentation and configuration audit | `NOT RUN` — no runtime claim |

No Rust implementation, cache removal, lease enforcement, or runtime conformance is asserted in this repository (`rust-impl-out-of-scope`). This proposal becomes normative only after explicit Owner adjudication and the required canonical-document synchronization.
