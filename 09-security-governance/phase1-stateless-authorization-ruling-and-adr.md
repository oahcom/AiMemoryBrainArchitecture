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
    en: "docs/en/09-security-governance/phase1-stateless-authorization-ruling-and-adr.md"
    zh-CN: "docs/zh-CN/09-security-governance/phase1-stateless-authorization-ruling-and-adr.md"
---

# Phase 1 Stateless Authorization Ruling and ADR

> **Decision record status:** Candidate / pending Owner confirmation. This is an informative, non-canonical proposal under the C22 review boundary. It does not supersede a canonical contract, grant authority, or assert implementation.

## 1. Scope, status, and decision authority

This record isolates and resolves the Phase 1 authorization conflict tracked by Issue #3229, serving as the prerequisite baseline for A1 (Issue #3220) and A3 (Issue #3223). It is deliberately marked `Draft`, `Unverified`, `Non-Canonical`, and `Informative`. Owner confirmation is pending; until then, existing canonical documents retain their authority and any cross-document conflict resolves fail-closed.

## 2. ADR — the single Phase 1 ruling

**Ruling (candidate): Phase 1 is strictly stateless per request.** Each protected operation independently validates current issuer trust, principal, tenant, audience, action, scope, expiry window, atomic first-use nonce/request-ID anti-replay state, policy availability, D Fence freshness, and I `PermissionEpoch`. The per-request state machine is `UNBOUND -> VALIDATED | REJECTED` with a mandatory final authorization recheck immediately before protected commit or disclosure linearization (`VALIDATED -> REJECTED` on revocation or `PermissionEpoch` advance, with zero commit or disclosure). A `VALIDATED` decision applies strictly to the current request and MUST NOT be reused as an authorization credential for any subsequent request. Phase 1 explicitly inherits the full Owner I authorization binding tuple defined in `09-security-governance/principal-actor-and-authorization-contract.md` (§2 `ScopeBinding = (tenant, user, project, agent, agent_instance, task, session, environment)`, §4, and Element 2 Identity-to-Authorization Binding: authenticated issuer and subject, resolved `Principal` / `ActorRef`, Producer/Adapter identity, `action`, `resource`, `audience`, distinct `ownership_scope_ref` and `applicability_scope_refs[]`, `requested_purpose`, optional `delegation_chain_ref?` and `forget_fence_ref?` where applicable, credential/delegation provenance, and monotonic `PermissionEpoch`); missing, ambiguous, undeclared, or unauthenticated required dimensions MUST fail closed.

This ruling enforces the `Phase 1 Stateless Authorization Gate (DECIDED)` in `09-security-governance/scope-and-revocation-policy.md` (§14, line 291) and aligns with the domain-boundary delegation in `02-domain-model/scope-and-permission-model.md` (§11, line 214; §16, line 271 — following the merge of PR #3237 from the historical `#3229` baseline anchors `:218, 280`). It prohibits reusing a prior allow decision, signed decision lease, offline bounded-stale authorization result, stale replica, or locally inferred authorization state.

### 2.1 Candidate constructs explicitly deferred to Phase 2

| Existing construct | Phase 1 disposition | Phase 2 candidate boundary |
|---|---|---|
| Decision Cache at `09-security-governance/principal-actor-and-authorization-contract.md` (§4, line 215; §4.2, lines 234, 239) | `CANDIDATE (Phase 2)`; prohibited in Phase 1 | May be reconsidered only with explicit Owner I approval, twelve-dimension binding, revocation-freshness proof, bounded lifetime, and independent threat review |
| Decision Lease / bounded-stale offline mode at `09-security-governance/scope-and-revocation-policy.md` (§4.1, lines 134–137; §4.2, line 141; §12, lines 279–281; §14, lines 293–297; §15, line 301) | `CANDIDATE (Phase 2)`; prohibited in Phase 1 | May be reconsidered only as an explicit protocol with monotonic freshness, revocation fencing, and fail-closed expiry |
| Implicit cache, stale fallback, offline grace, or degraded allow | Prohibited | No implied Phase 2 approval; each construct requires a separate reviewed decision |

Phase 1 MUST NOT silently cache an authorization result across requests. Phase 1 MUST NOT convert `POLICY_UNAVAILABLE`, stale epoch, network partition, or an indeterminate verifier result into an allow. Phase 1 MUST NOT issue or accept an offline lease for a new protected request.

### 2.2 Cross-document conflict matrix and interim fail-closed precedence

On the historical `release/2026-12-10` line-anchor snapshot (`e479371c0e43739b67888350b859726e9da7cef6`, where the line numbers below were measured; distinct from PR #3353's merge-base `dee449a0c0aa676ce77725ca1186e21c4ae57a5d`), residual cache/lease clauses in `09-security-governance` lacked explicit `CANDIDATE (Phase 2)` qualifiers. Exact line numbers MUST be re-resolved against the active release branch during canonical synchronization:

| Canonical anchor | Historical `release/2026-12-10` (`e479371c`) position | Phase 1 disposition & interim fail-closed precedence |
|---|---|---|
| `02-domain-model/scope-and-permission-model.md` §11 (`line 214`) & §16 (`line 271`) (post-PR #3237; historical baseline `:218, 280`) | Delegates cross-request authorization-decision caching and decision-lease adjudication exclusively to Owner I (`09-security-governance`) | Confirms Owner I single-authority boundary; no implicit domain-layer caching |
| `09-security-governance/scope-and-revocation-policy.md` §14 (`line 291`) | Explicitly freezes `Phase 1 Stateless Authorization Gate (DECIDED)` prohibiting cross-request authorization decision caching and decision leases | **Controlling strictest baseline** in Phase 1 |
| `09-security-governance/scope-and-revocation-policy.md` §4.1 (`lines 134–137`), §4.2 (`line 141`), §12 (`lines 279–281`), §14 (`lines 293–297`), §15 (`line 301`) | Retains Decision Lease, bounded-staleness offline mode, and cache read/write wording without per-clause `CANDIDATE (Phase 2)` tags | Demoted to `CANDIDATE (Phase 2)`; MUST NOT be interpreted as permitting Phase 1 Decision Lease, offline bounded-stale authorization, or cross-request authorization caching |
| `09-security-governance/principal-actor-and-authorization-contract.md` §4 (`line 215`) & §4.2 (`lines 234, 239`) | References Decision Cache dimensions and short revocable leases | Demoted to `CANDIDATE (Phase 2)`; MUST NOT be interpreted as authorizing cross-request reuse of prior `ALLOW` decisions or leases in Phase 1 |

Until the blocking synchronization in Section 6 completes, any conflict between `02-domain-model` and `09-security-governance` (or within `09-security-governance`) MUST resolve **fail-closed** in favor of strict per-request stateless authorization: Decision Cache, Decision Lease, and offline bounded-stale authorization are uniformly `CANDIDATE (Phase 2)` and strictly forbidden in Phase 1.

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

This ADR intentionally remains `Draft / Unverified / Non-Canonical / Informative` and does not directly modify existing canonical documents under `02-domain-model/` or `09-security-governance/`. Historical PR #3054 is `closed` (`merged=false`) and only modified `security-and-identity-overview.md` mirrors and `AID-2027-075`; it is not a dependency for this ADR. PR #3237 is already merged. Authorized follow-up canonical synchronization is tracked under Issue #4129 (follow-up to Issue #3229; active sync PR #4084):

| Tracking ref | Historical `e479371c` anchor (re-resolve on merge commit) | Minimum follow-up wiring |
|---|---|---|
| #4129 / #3229 | `09-security-governance/scope-and-revocation-policy.md` (and `docs/en/`, `docs/zh-CN/` mirrors) §4.1 (`lines 134–137`), §4.2 (`line 141`), §12 (`lines 279–281`), §14 (`lines 293–297`), §15 (`line 301`) | Tag residual Decision Lease, bounded-staleness offline mode, and cache read/write clauses as `CANDIDATE (Phase 2)`; cross-reference this candidate Phase 1 ruling, subject to explicit Owner I confirmation |
| #4129 / #3229 | `09-security-governance/principal-actor-and-authorization-contract.md` (and `docs/en/`, `docs/zh-CN/` mirrors) §4 (`line 215`) & §4.2 (`lines 234, 239`) | Mark Decision Cache and short revocable leases as `CANDIDATE (Phase 2)` and cross-reference this Phase 1 stateless ruling |
| #4129 / #3229 | `02-domain-model/scope-and-permission-model.md` (and `docs/en/`, `docs/zh-CN/` mirrors) §11 (`line 214`) & §16 (`line 271`) | Verify and synchronize Owner I delegation cross-references with this Phase 1 stateless ruling prior to ADR promotion |
| #4129 / #3229 | `09-security-governance/README.md` (and `docs/en/`, `docs/zh-CN/` mirrors) | Add index entry pointing to `09-security-governance/phase1-stateless-authorization-ruling-and-adr.md` |

**Blocking synchronization gate:** Promotion of this proposal from `Draft` / `Non-Canonical` to Owner-ratified `Canonical` / `Normative` status is **blocked** until the authorized canonical synchronization tracked by Issue #4129 (and Issue #3229) merges and updates all listed `09-security-governance` and `02-domain-model` anchors plus bilingual mirrors (re-resolving headings and line numbers on the active merge commit).

## 7. Verification boundary

| Verification | Expected evidence | Status |
|---|---|---|
| Stateless state-machine conformance | Independent per-request transition tests for N1–N9 | `NOT RUN` — architecture acceptance specification only |
| A1 proof and epoch binding | Cross-reference to Issue #3220 contract | `NOT RUN` — `rust-impl-out-of-scope` |
| A3 scope / revocation binding | Cross-reference to Issue #3223 contract | `NOT RUN` — `rust-impl-out-of-scope` |
| Runtime cache / lease absence | Runtime instrumentation and configuration audit | `NOT RUN` — no runtime claim |

No Rust implementation, cache removal, lease enforcement, or runtime conformance is asserted in this repository (`rust-impl-out-of-scope`). This proposal becomes normative only after explicit Owner adjudication and the required canonical-document synchronization.
