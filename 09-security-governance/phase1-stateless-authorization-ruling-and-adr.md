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
        - "AID-2027-105; candidate only; no normative approval asserted"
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

This record consolidates the Phase 1 authorization decision requested by Issue #3229, with prerequisite alignment to A1 (Issue #3220) and A3 (Issue #3223). It is deliberately marked `Draft`, `Unverified`, `Non-Canonical`, and `Informative`. Owner confirmation is pending; until then, existing canonical documents retain their authority and any conflict is resolved fail-closed.

## 2. ADR — the single Phase 1 ruling

**Ruling (candidate): Phase 1 is strictly stateless per request.** Each protected operation independently validates current issuer trust, principal, tenant, audience, action, scope, policy availability, D Fence freshness, and I permission epoch. The state machine is `UNBOUND -> VALIDATED | REJECTED`. A successful decision is scoped to the current request and is not an authorization credential for a later request.

The ruling preserves the strict no-cross-request-authorization-cache principle at `02-domain-model/scope-and-permission-model.md:218,280`. It does not permit reuse of a prior allow decision, signed decision lease, offline authorization result, stale replica, or locally inferred authorization state. The caller must obtain a fresh decision for every protected request.

### 2.1 Candidate constructs explicitly deferred to Phase 2

| Existing construct | Phase 1 disposition | Phase 2 candidate boundary |
|---|---|---|
| Decision Cache at `principal-actor-and-authorization-contract.md:215` | `CANDIDATE (Phase 2)`; prohibited in Phase 1 | May be reconsidered only with explicit Owner I approval, revocation-freshness proof, bounded lifetime, tenant/scope binding, and independent threat review |
| Decision Lease / bounded-stale offline mode at `scope-and-revocation-policy.md:141` | `CANDIDATE (Phase 2)`; prohibited in Phase 1 | May be reconsidered only as an explicit protocol with monotonic freshness, revocation fencing, and fail-closed expiry |
| Implicit cache, stale fallback, offline grace, or degraded allow | Prohibited | No implied Phase 2 approval; each requires a separate reviewed decision |

Phase 1 MUST NOT silently cache an authorization result across requests. Phase 1 MUST NOT convert `POLICY_UNAVAILABLE`, stale epoch, network loss, or an indeterminate verifier result into an allow. Phase 1 MUST NOT issue or accept an offline lease for a new protected request.

### 2.2 Cross-document conflict matrix, interim fail-closed precedence, and `#3149` R1 boundary

The current `release/2026-12-09` (`3bb398e6f0df16377dda100061e5544ecfb274d5`) checkout contains an active hard conflict between `02-domain-model` (strictly stateless Phase 1) and legacy cache/lease phrasing in `09-security-governance`:

| Canonical anchor | Current position in `release/2026-12-09` | Phase 1 disposition & interim fail-closed precedence |
|---|---|---|
| `02-domain-model/scope-and-permission-model.md` §11 (`line 218`) & §16 (`line 280`) | Strictly prohibits any cross-request authorization cache in Phase 1; mandates `UNBOUND -> VALIDATED \| REJECTED` per request | **Controlling strictest baseline** in Phase 1 |
| `09-security-governance/scope-and-revocation-policy.md` §4.1 (`line 135`), §4.2 (`line 141`), §14–§15 (`lines 275-282`) | Describes Decision Lease, bounded-staleness offline mode, and cache read/write epoch checks | Demoted to `CANDIDATE (Phase 2)`; MUST NOT be interpreted as permitting Phase 1 Decision Lease, offline bounded-stale authorization, or cross-request authorization caching |
| `09-security-governance/principal-actor-and-authorization-contract.md` §4 (`line 215`) & §4.2 (`lines 234, 239`) | References Decision Cache dimensions and short revocable leases | Demoted to `CANDIDATE (Phase 2)`; MUST NOT be interpreted as authorizing cross-request reuse of prior `ALLOW` decisions or leases in Phase 1 |

Until the blocking synchronization in Section 6 completes, any conflict between `02-domain-model` and `09-security-governance` MUST resolve **fail-closed** in favor of strict per-request stateless authorization: Decision Cache, Decision Lease, and offline bounded-stale authorization are uniformly `CANDIDATE (Phase 2)` and strictly forbidden in Phase 1.

**Explicit boundary with `#3149` R1 (`RequestCoalescingKey`):** In-flight retrieval deduplication defined in `09-security-governance/zero-trust-memory-write-and-retrieval-side-channel-contract.md` (§3 R1 and §4.2) merges only concurrent in-flight retrieval execution. Every coalesced waiter MUST independently complete real-time per-request stateless authorization under this `#3229` ruling; retrieval deduplication MUST NOT persist, serialize, or reuse authorization decisions across requests and does not constitute a Decision Cache or Decision Lease.

## 3. Per-request state machine

| State / input | Required checks | Transition | Observable result |
|---|---|---|---|
| `UNBOUND` + new request | Parse a complete request envelope; bind principal, tenant, audience, action, target scope, nonce, and request identifier | Continue only if all fields are present and well-formed | No authority is implied by parsing |
| `UNBOUND` + malformed or missing binding | Reject missing identity, ambiguous scope, mismatched tenant/audience, or malformed proof | `REJECTED` | `SCOPE_MISMATCH` or `AUTHORIZATION_INDETERMINATE` |
| Fresh trust and policy available | Verify issuer signature, current trust root, time window, D Fence state, current I permission epoch, and exact scope/action | `VALIDATED` for this request only | Permit only the bound operation; discard decision after request completion |
| Trust/policy/authority unavailable | Do not consult an earlier allow, local cache, stale replica, or offline lease | `REJECTED` | `POLICY_UNAVAILABLE` |
| Current permission epoch differs from proof | Require fresh evidence bound to current `i_permission_epoch` | `REJECTED` | `PERMISSION_EPOCH_STALE` |
| D Fence generation/cursor cannot be proven current | Do not infer authority from storage-local watermarks | `REJECTED` | `AUTHORIZATION_INDETERMINATE` |
| Request completes | Destroy request-scoped decision material and release request-local references | Terminal | No reusable authorization artifact remains |

A `VALIDATED` result is not serializable into a general-purpose cache key and MUST NOT be replayed for another request, even when principal and action strings are identical. Idempotency of an operation does not imply reusability of its authorization decision.

## 4. Fail-closed error semantics

- `PERMISSION_EPOCH_STALE`: proof epoch is lower than, higher than, absent from, or otherwise not exactly bound to the current I permission epoch; no numeric coercion or fallback is allowed.
- `POLICY_UNAVAILABLE`: the authoritative policy or current revocation state cannot be consulted and verified.
- `AUTHORIZATION_INDETERMINATE`: proof verification, issuer freshness, D Fence freshness, or request binding cannot produce a determinate result.
- `SCOPE_MISMATCH`: principal, tenant, audience, action, target, namespace, or scope digest does not exactly match the request's authorized binding.

Errors are deny outcomes, not retry-as-allow signals. A retry is a new request and must repeat all checks against current authority.

## 5. Negative boundary matrix

| Case | Invalid condition | Expected transition | Required fail-closed result |
|---|---|---|---|
| N1 | Reuse a previous request's allow decision | `UNBOUND -> REJECTED` | `AUTHORIZATION_INDETERMINATE`; no cache read |
| N2 | Decision Cache or Decision Lease is enabled in Phase 1 | `UNBOUND -> REJECTED` | Configuration rejected; no implicit fallback |
| N3 | I permission epoch advanced after proof issuance | `UNBOUND -> REJECTED` | `PERMISSION_EPOCH_STALE` |
| N4 | D Fence snapshot is missing, stale, or unverifiable | `UNBOUND -> REJECTED` | `AUTHORIZATION_INDETERMINATE` |
| N5 | Policy service unavailable or network partitioned | `UNBOUND -> REJECTED` | `POLICY_UNAVAILABLE`; offline lease forbidden |
| N6 | Principal, tenant, audience, action, or scope differs | `UNBOUND -> REJECTED` | `SCOPE_MISMATCH` |
| N7 | Signature, nonce, or proof schema cannot be verified | `UNBOUND -> REJECTED` | `AUTHORIZATION_INDETERMINATE` |
| N8 | A previous `VALIDATED` result is presented for a new request | `UNBOUND -> REJECTED` | No cross-request decision reuse |

## 6. Cross-document alignment and prerequisite wiring

This proposal is intentionally non-overlapping with the open prerequisite PRs. After those PRs merge, the following minimum synchronization edits are required in a separate authorized follow-up; this PR does not modify any listed existing file.

| Prerequisite | Exact post-merge anchor | Minimum follow-up wiring |
|---|---|---|
| #3237 | `02-domain-model/scope-and-permission-model.md:218,280` | Retain strict stateless wording and add a reference to this Owner-confirmed Phase 1 ruling only after approval |
| #3237 | `09-security-governance/scope-and-revocation-policy.md` §4.1 (`line 135`), §4.2 (`line 141`), §14–§15 (`lines 275-282`) | Mark Decision Lease, offline bounded-stale authorization, and authorization-cache text `CANDIDATE (Phase 2)`; remove any Phase 1 implication |
| #3054 | `09-security-governance/principal-actor-and-authorization-contract.md` §4 (`line 215`) & §4.2 (`lines 234, 239`) | Mark Decision Cache and short revocable leases `CANDIDATE (Phase 2)` and cross-reference the approved Phase 1 stateless ruling |
| #3054 | `09-security-governance/principal-actor-and-authorization-contract.md` authorization evidence section | Align proof binding, request-local lifecycle, and error names with A1 / Issue #3220 |

**Blocking synchronization gate:** The above anchors are mandatory follow-up synchronization points, not a claim that the predecessor PRs have already merged. Promotion of this proposal from `Draft` / `Non-Canonical` to Owner-ratified `Canonical` / `Normative` status is **blocked** until `#3237` and `#3054` merge and an authorized follow-up PR updates all listed `09-security-governance` anchors (re-resolving headings and line numbers on the merge commit).

## 7. Verification boundary

| Verification | Expected evidence | Status |
|---|---|---|
| Stateless state-machine conformance | Independent per-request transition tests for N1–N8 | `NOT RUN` — architecture acceptance specification only |
| A1 proof and epoch binding | Cross-reference to Issue #3220 contract and its vectors | `NOT RUN` — `rust-impl-out-of-scope` |
| A3 scope / revocation binding | Cross-reference to Issue #3223 contract | `NOT RUN` — `rust-impl-out-of-scope` |
| Runtime cache / lease absence | Runtime instrumentation and configuration audit | `NOT RUN` — no runtime claim |

No Rust implementation, cache removal, lease enforcement, or runtime conformance is asserted. This proposal becomes normative only after explicit Owner adjudication and the required canonical-document synchronization.
