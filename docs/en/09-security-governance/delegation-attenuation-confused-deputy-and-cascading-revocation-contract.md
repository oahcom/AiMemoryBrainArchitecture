---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance (candidate Pure-Arch companion contract; Owner adjudication pending; no runtime implementation asserted)"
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
        - "AID-2027-205; candidate Pure-Arch companion contract; no normative Owner approval asserted"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate Pure-Arch companion contract for Issue #3447 (SEC15-02); Owner approval and implementation verification are pending."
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
    canonical_scope: "SEC15-02 bounded delegation chain depth/fanout, 7-dimensional monotonic attenuation lattice, dual-identity confused-deputy gate, and cascading revocation storm circuit-breaker contract"
    canonical_scope_id: "security-governance/delegation-attenuation-confused-deputy-and-cascading-revocation-contract"
    canonical_scope_keywords:
      - "delegation-chain"
      - "attenuation-lattice"
      - "confused-deputy"
      - "cascading-revocation"
      - "sec15-02"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/delegation-attenuation-confused-deputy-and-cascading-revocation-contract.md"
---

# Bounded Delegation Chain, 7D Attenuation Lattice, Dual-Identity Confused-Deputy Gate, and Cascading Revocation Storm Contract (SEC15-02)

- Source: [Normative source specification](../../../09-security-governance/delegation-attenuation-confused-deputy-and-cascading-revocation-contract.md)
- Source revision: 94b884574ccb1ac0ecbc753c28e50b56f4604520

> **Candidate Pure-Arch Companion Contract**: Pending Owner adjudication. Strictly preserves frozen invariants `I-01`–`I-24`; modifies zero `crates/**` or CI scripts.

## 1. Scope, Baseline Anchors, and Zero-Collision Boundary

This Pure-Arch companion contract closes Issue `#3447` (`SEC15-02`, Parent Umbrella `#1872`) by formalizing hard depth/fanout and canonical cycle limits for AIMBA internal delegation chains, a 7-dimensional monotonic attenuation lattice with zero silent truncation, a dual-identity confused-deputy enforcement gate across Agent/Compiler/Runtime/Storage boundaries, and a fail-closed cascading revocation storm circuit breaker.

- **Anchored upstream baselines (Stage 2 back-link targets, untouched in Stage 1)**:
  - `09-security-governance/principal-actor-and-authorization-contract.md` (L146–170, L224, L236, L288–296)
  - `09-security-governance/scope-and-revocation-policy.md` (L116, L233)
- **Zero-overlap boundary**: Does not duplicate `#3381` (`JointEpochVector` and Reinstatement), `#3382` (Phase 2 external federation), or `#3231` (BMCP transport-layer AEAD handle).
- **Mapped invariants (`I-01`–`I-24`)**: `I-13` (explicit independent scope/permission enforcement, prohibiting ambient authority escalation), `I-16` (idempotent revocation and re-verification), `I-20` (non-delegated system-level Forget control-plane exemption and isolation), `I-23`/`I-24` (bilingual semantic and structural parity).
- **Owners**: Primary Owner `Owner I` (Security / Auth / Isolation); Co-Owners `Owner C` (Agent Integration), `Owner E` (Memory Compiler), `Owner F` (Memory Runtime), `Owner D` (Memory Brain), `Owner G` (Storage / Context).

## 2. `DelegationGrant` and `DelegationChain` Hard Bounds

Every internal delegation hop MUST carry a signed `DelegationGrant` containing: `grant_id`, `root_grant_id` (enabling `O(1)` root-revocation lookup), `parent_grant_id`, `grantor_principal_id`, `grantee_principal_id` (normalized `CanonicalPrincipalId`), `chain_depth`, `re_delegation_allowed` (monotonically non-increasing `true -> false` only; MUST be `false` at max depth), `attenuation_vector`, `caller_context_binding` (`{ source_tenant_id, source_workspace_id, invoking_agent_ref, session_or_run_id, expected_audience }`), and `epoch_watermark`.

| Bound Parameter | Hard Ceiling | Default / Profile | Rejection Code |
|---|---|---|---|
| `max_delegation_depth` | `<= 4` | Default `3`; interactive tool chains `1` | `ERR_DELEGATION_DEPTH_EXCEEDED` |
| `max_fanout_descendants` | `<= 64` active descendants per `root_grant_id` | Default `32`; direct children per hop `<= 16` | `ERR_DELEGATION_FANOUT_EXCEEDED` |
| `cycle_detection_set` | Cardinality MUST equal `k + 2` over canonical principal IDs | Exact alias-normalized set across chain length `k` | `ERR_DELEGATION_CYCLE_DETECTED` |
| `re_delegation_allowed` | Monotonic `true -> false` only | Forced `false` when `chain_depth == max_delegation_depth` | `ERR_ATTENUATION_VIOLATION` |

## 3. 7-Dimensional Monotonic Attenuation Lattice

Every grant binds a 7-tuple attenuation vector:

`A = (actions, resource_classes, ownership_scope, applicability_scopes, audience, purpose, [t_nbf, t_exp])`

- **Zero-escalation issuance rule**: At issuance, every child hop `g_i` MUST satisfy `g_i.A <= g_{i-1}.A` across all 7 dimensions (subset inclusion for discrete sets, interval containment `[t_nbf, t_exp]` for validity). Violations MUST be rejected immediately with `ERR_ATTENUATION_VIOLATION`; silent truncation is STRICTLY FORBIDDEN.
- **No wildcard audience on delegated hops**: Any grant with `chain_depth >= 1` MUST NOT specify wildcard `audience = *`; any such grant MUST be rejected with `ERR_ATTENUATION_VIOLATION`.
- **Bottom-element collapse (`BOT`)**: If any single dimension intersects to empty or `t_nbf > t_exp`, the effective vector collapses to bottom (`BOT`), resulting in unconditional `DENY`.
- **Inductive verification intersection**: At PEP evaluation time, effective delegated authority MUST be computed inductively across the entire chain: `A_eff(C) = A_root /\ (/\_{i=0..k} g_i.A)`.

## 4. Dual-Identity Confused-Deputy Gate

To prevent a low-privilege Agent A from inducing a high-privilege Agent B or Memory Compiler E to exercise ambient authority over a sensitive Scope `S`, every cross-boundary request traversing Agent (`C`), Compiler (`E`), Runtime (`F`), and Storage (`G`) MUST carry a triple identity context:

- `acting_principal`: The workload executing the request.
- `on_behalf_of_principal`: The originating subject/user principal (mandatory on all delegated operations; missing value MUST fail closed with `ERR_CONFUSED_DEPUTY_MISSING_OBO`).
- `invoking_agent_ref` + `caller_context_binding`: Cryptographically bound caller tenant, workspace, session/run ID, and `expected_audience` (mismatch MUST fail closed with `ERR_CALLER_CONTEXT_MISMATCH`).
- **Effective permission iron rule**: `A_permitted = A_acting /\ A_eff(C_obo) /\ A_caller_binding`. Ambient authority of `acting_principal` MUST NEVER expand permissions beyond the intersection with `on_behalf_of_principal` and `caller_context_binding`.

## 5. Cascading Revocation Storm and Fail-Closed Circuit Breaker

- **Propagation SLA and stale-cache invalidation**: Standard `revocation_propagation_sla_ms = 5000 ms` (cross-region hard ceiling `<= 15000 ms`; high-sensitivity and Forget domains `<= 1000 ms`). Any PEP whose local epoch watermark lags beyond the SLA MUST automatically invalidate its delegation cache and fail closed with `ERR_REVOCATION_EPOCH_STALE`.
- **Fanout throttling and coarse-grained coalescing**: Per-tenant `max_epoch_bumps_per_sec = 100`. Bursts exceeding this ceiling MUST coalesce into a tenant-level or root-grant-level coarse-grained `PermissionEpoch` bump; dropping revocation events or unbounded queue growth is STRICTLY FORBIDDEN.
- **Overload circuit breaker (`REVOCATION_STORM_QUARANTINE`)**: Activated automatically when revocation propagation latency exceeds SLA, the fanout queue exceeds high watermark, or `> 5%` of PEPs lose synchronization heartbeat. While active, ALL `chain_depth >= 1` delegated writes/exports and all new delegation issuances MUST fail closed with `ERR_REVOCATION_STORM_QUARANTINE`. Only the non-delegated system-level emergency Forget and revocation administration channel (`I-20`) remains exempt and operational.

## 6. Falsifiable Red-Team Acceptance Gates (`GATE-SEC15-DEL-01..06`)

| Gate ID | Verification Target | Fail-Closed Verification Requirement |
|---|---|---|
| `GATE-SEC15-DEL-01` | Depth, fanout, monotonicity & cycle detection | Verify `max_delegation_depth <= 4`, `max_fanout_descendants <= 64`, monotonic `re_delegation_allowed`, and alias cycle (`A -> B -> A_alias`) deterministically returning `ERR_DELEGATION_CYCLE_DETECTED`. |
| `GATE-SEC15-DEL-02` | 7D attenuation lattice counterexample matrix | Attempt escalation on each of the 7 dimensions and `audience = *` at `chain_depth >= 1`; 100% MUST return `ERR_ATTENUATION_VIOLATION` with zero silent truncation. |
| `GATE-SEC15-DEL-03` | Cross-Agent & Compiler E confused-deputy test | Low-privilege Agent A induces high-privilege Agent B / Compiler E to read/compile sensitive Scope `S`; intersection gate MUST block 100% of attempts. |
| `GATE-SEC15-DEL-04` | Cross-audience / cross-purpose replay test | Replaying a token scoped to `aud_1` / `memory.summarize` against `aud_2` / `memory.export` MUST return `ERR_CALLER_CONTEXT_MISMATCH` or `ERR_ATTENUATION_VIOLATION`. |
| `GATE-SEC15-DEL-05` | Revocation storm & stale-cache TOCTOU test | Inject epoch sync lag and revocation storm overload; verify 100% fail-closed transition to `REVOCATION_STORM_QUARANTINE` with zero fail-open delegated allows. |
| `GATE-SEC15-DEL-06` | Zero-overlap, invariants & bilingual parity | Confirm zero overlap with `#3381`/`#3382`/`#3231`, strict `I-01`–`I-24` compliance, and 100% root/`docs/en/`/`docs/zh-CN/` parity (`I-23`/`I-24`). |

## 7. Primary Normative References

- IETF RFC 8693: *OAuth 2.0 Token Exchange* (`act` / `may_act`)
- IETF RFC 9396: *OAuth 2.0 Rich Authorization Requests*
- IETF RFC 8707: *Resource Indicators for OAuth 2.0*
- Birgisson et al. (NDSS '14): *Macaroons: Cookies with Contextual Caveats*
- Eclipse Biscuit: *Biscuit Authorization Token Specifications*
- AWS IAM: *The Confused Deputy Problem*
- OWASP: *OWASP Top 10 for Agentic Applications 2026*
- NIST SP 800-207: *Zero Trust Architecture*
