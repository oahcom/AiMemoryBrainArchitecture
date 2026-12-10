---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Owner I (Primary, Security/Auth/Isolation); Owner A/B/D/F (Cross-Domain Co-Review)"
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
        - "14-ai-development/work-items/AID-2027-465/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3768 pinned to root blob e2e57dd7fb56c74fadb0bcd704cdcbfff165009a; Owner adjudication and runtime verification pending."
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
    canonical_status: Candidate
    canonical_scope: "phase1-stateless-authorization-enforcement-and-conformance-contract"
    canonical_scope_id: "security-governance/phase1-stateless-authorization-enforcement-and-conformance-contract"
    canonical_scope_keywords:
      - "sec20-01"
      - "stateless-authorization"
      - "n9-recheck"
      - "phase-2-isolation"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/phase1-stateless-authorization-enforcement-and-conformance-contract.md"
    zh-CN: "docs/zh-CN/09-security-governance/phase1-stateless-authorization-enforcement-and-conformance-contract.md"
---

# Phase 1 Stateless Request Authorization Envelope, N9 Pre-Commit Recheck, and Phase-2 Clause Isolation Contract

- Source: [Normative source specification](../../../09-security-governance/phase1-stateless-authorization-enforcement-and-conformance-contract.md)
- Source revision: e2e57dd7fb56c74fadb0bcd704cdcbfff165009a
- Owner: Owner I (Primary, Security/Auth/Isolation); Owner A/B/D/F (Cross-Domain Co-Review)
- Status: **CANDIDATE (Stage 1 Architecture Contract)** — Tracks Issue `#3768` (`SEC20-01`); invariants `I-13`, `I-16`, `I-22`, `I-23`, `I-24`.
- Baseline anchors: `09-security-governance/phase1-stateless-authorization-ruling-and-adr.md`, `09-security-governance/scope-and-revocation-policy.md`, `09-security-governance/principal-actor-and-authorization-contract.md`.

## 1. Scope, Non-Overlap Boundary, and Baseline Anchors

This Stage 1 pure-architecture contract closes the `SEC20-01` normative gaps for Issue `#3768` on baseline `origin/release/2026-12-11 @ 88ec0983d` (originally tracked from `origin/release/2026-12-10 @ acf223d17`; invariants `I-13`, `I-16`, `I-22`, `I-23`, `I-24`). It strictly preserves the 24 canonical invariants (`I-01`–`I-24`) and does not modify runtime code (`rust-impl-out-of-scope`) or contested upstream files touched by concurrent open PRs.

- **Non-overlap boundary**: Does not duplicate SEC16-01 (Phase 2 12D decision cache & revocable lease). Focuses exclusively on Phase 1 request-scoped stateless authorization envelope enforcement, N9 pre-disclosure strong-consistency recheck, and explicit `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` isolation of residual stateful/cache clauses.

### 1.1 Exact Baseline Gap Anchors

- `09-security-governance/phase1-stateless-authorization-ruling-and-adr.md` (L54–140, `#3229`): rules Phase 1 uses stateless request-level authorization, but `N1–N9` gates are `NOT RUN` and lack an executable contract pinning the request-level envelope state machine and `N9` pre-disclosure recheck.
- `09-security-governance/scope-and-revocation-policy.md` (current `release/2026-12-11`: §4.1 L144/L151, §4.2 L154, §12 L307/L309, §14 L321–325, §15 L329; historical `#3768`/`#3229` anchors: L134–137, L141, L279–281, L293–297, L301) and `09-security-governance/principal-actor-and-authorization-contract.md` (§4 L215, §4.2 L234/L239, `#3054`): retain unmarked stateful session/cache authorization clauses risking cross-request auth cache or stale group membership reuse (cf. CVE-2026-130838, CVE-2026-133851).

## 2. Production Failure Modes Prevented

1. **FM-01 (Cross-request auth state leakage on pooled connections)**: Reusing `principal_id`, `actor_claims`, or `scope_grants` from thread-local storage, connection pool context, or in-memory cache across requests (violates `I-13`).
2. **FM-02 (N9 TOCTOU disclosure after mid-flight revocation)**: Sensitive fragments retrieved before revocation are disclosed in final response assembly without live recheck (violates `I-13`/`N9`).
3. **FM-03 (Fail-open fallback on unreachable policy store)**: Returning cached or partial unverified fragments when authoritative policy/revocation store times out (violates `I-13`/`I-16`).
4. **FM-04 (Phase-2 stateful cache clauses implemented in Phase 1)**: Unmarked stateful session/cache rules in baseline docs mislead Phase 1 implementers into introducing positive auth caching (violates `I-13`).

## 3. Normative Field-Level Contracts

### 3.1 `Phase1StatelessRequestAuthEnvelopeV1`

The request-scoped authorization envelope MUST follow a strictly unidirectional irreversible state machine: `UNBOUND -> VALIDATED | REJECTED`; cross-request reuse or state regression MUST NOT occur.

Mandatory field invariants: `forbid_serialization: true`, `destroy_on_request_terminal: true`, and `positive_auth_cache_ttl_ms: 0` (positive authorization caching MUST NOT be used in Phase 1).

Inheriting `principal_id`, `actor_claims`, or `scope_grants` from prior-request thread-local storage, connection-pool context, or in-memory caches MUST NOT occur (`I-13`).

### 3.2 `PreCommitDisclosureRecheckGuardV1` (`N9` Guard)

Before any sensitive memory fragment is disclosed or committed, the runtime MUST execute a final live `consistency_mode: STRONG_AUTHORITATIVE_LIVE` authorization recheck atomically bound to the disclosure/commit linearization point (i.e., after response assembly and immediately prior to protected emission/commit, with no unguarded post-check/pre-commit gap), verifying all three independent authoritative signals per `09-security-governance/phase1-stateless-authorization-ruling-and-adr.md` §3: (1) current revocation state, (2) authoritative **D Fence (`ForgetFence`) freshness**, and (3) current **I `PermissionEpoch`**.

`epoch_delta_tolerance` MUST be `0`; any revocation, Forget Fence (`D Fence`) advancement or unverifiable/stale D Fence freshness, `PermissionEpoch` change (`delta != 0`), or unreachable/timed-out authoritative store occurring up to and including the disclosure/commit linearization point MUST trigger `FAIL_CLOSED_DENY` (degraded pass-through or returning partial unverified fragments MUST NOT occur; latency budget thresholds marked `[TO_VALIDATE]` per `I-22`).

### 3.3 `ResidualPhase2ClauseProhibitionRuleV1`

All eight residual stateful session, decision-cache, and decision-lease clauses enumerated below MUST carry the `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` disposition and MUST NOT be implemented or invoked in Phase 1. Edits to `09-security-governance/scope-and-revocation-policy.md` and `09-security-governance/principal-actor-and-authorization-contract.md` remain deferred to Stage 2 post-merge folding (after `#3054`); until Stage 2 completes, any cross-document conflict MUST resolve fail-closed to strict per-request stateless Phase 1 enforcement (`ERR_SEC20_01_PHASE2_CLAUSE_FORBIDDEN_IN_PHASE1`).

| Clause ID | Baseline Source Anchor (`release/2026-12-11`; historical `#3768`/`#3229`) | Residual Clause Summary | Phase 1 Disposition | Prohibited Phase-1 Behavior | `N1–N9` Gate Mapping |
|---|---|---|---|---|---|
| `R2C-01` | `scope-and-revocation-policy.md` §4.1 (L144, L151; hist. L134–137) | Local decision/cache/lease invalidation and TTL non-proof wording during epoch propagation | `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` | Maintaining or consulting local authorization decision caches/leases or relying on unexpired TTL | `N1`, `N2`, `N3` |
| `R2C-02` | `scope-and-revocation-policy.md` §4.2 (L154; hist. L141) | Decision lease bindings and bounded-staleness offline mode | `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` | Issuing/accepting decision leases or serving protected operations under bounded-stale offline mode | `N2`, `N5` |
| `R2C-03` | `scope-and-revocation-policy.md` §12 (L307, L309; hist. L279–281) | High-water mark recheck points for cache read/write and lease reuse | `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` | Reading cached `ALLOW` decisions, publishing authorization cache entries, or reusing leases across requests | `N1`, `N2`, `N5`, `N8` |
| `R2C-04` | `scope-and-revocation-policy.md` §14 (L321–325; hist. L293–297) | 12-dimension decision cache key, 8 invalidation events, and cache read/write TTL bounds | `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` | Enabling 12D decision cache or lease storage/lookup in Phase 1 (deferred to Phase 2 / SEC16-01) | `N1`, `N2`, `N3`, `N4`, `N8` |
| `R2C-05` | `scope-and-revocation-policy.md` §15 (L329; hist. L301) | Capability propagation invalidation of prior-epoch decisions/leases and cache entries | `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` | Retaining cross-request decision/lease/cache entries across capability or epoch propagation | `N2`, `N3`, `N4`, `N9` |
| `R2C-06` | `principal-actor-and-authorization-contract.md` §4 (L215; hist. L215) | Decision cache entries using all bound dimensions and expiry bounds | `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` | Caching authorization responses or reusing bound decision entries for subsequent requests | `N1`, `N2`, `N6`, `N8` |
| `R2C-07` | `principal-actor-and-authorization-contract.md` §4.2 (L234; hist. L234) | Stale epoch rule referencing cached `ALLOW` refresh | `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` | Holding or refreshing any cached `ALLOW` entry when epoch is stale or unverifiable | `N1`, `N3`, `N5` |
| `R2C-08` | `principal-actor-and-authorization-contract.md` §4.2 (L239; hist. L239) | Short revocable leases for prior `ALLOW` decisions | `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` | Issuing, holding, or replaying short revocable authorization leases in Phase 1 | `N2`, `N7`, `N8` |

## 4. Fail-Closed Error Codes and Falsifiable Acceptance Gates

- **Canonical error codes**: `FAIL_CLOSED_DENY`, `ERR_SEC20_01_ENVELOPE_REUSE_FORBIDDEN`, `ERR_SEC20_01_SERIALIZATION_FORBIDDEN`, `ERR_SEC20_01_POSITIVE_CACHE_FORBIDDEN`, `ERR_SEC20_01_N9_RECHECK_EPOCH_MISMATCH`, `ERR_SEC20_01_PHASE2_CLAUSE_FORBIDDEN_IN_PHASE1`

1. **`GATE-SEC20-01-01`**: Phase1StatelessRequestAuthEnvelopeV1 exhibits 0% state leakage when two consecutive requests from different principals reuse the same connection (maps N1–N4).
2. **`GATE-SEC20-01-02`**: Serialization or cross-request persistence attempts are explicitly flagged as violations by normative gate (forbid_serialization: true).
3. **`GATE-SEC20-01-03`**: N9 pre-disclosure recheck 100% denies output across both adversarial race windows—after retrieval/assembly and after an earlier guard pass before the disclosure/commit linearization point—for mid-flight permission revocation, `PermissionEpoch` advancement, or Forget Fence (`D Fence`) advancement (`epoch_delta_tolerance: 0`, zero unguarded post-check/pre-commit disclosure).
4. **`GATE-SEC20-01-04`**: Authoritative policy store unreachable or timeout strictly triggers FAIL_CLOSED_DENY with zero stale-snapshot fallback.
5. **`GATE-SEC20-01-05`**: All eight enumerated residual clauses (`R2C-01`–`R2C-08`) in `scope-and-revocation-policy.md` and `principal-actor-and-authorization-contract.md` 100% achieve `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` isolation annotation and `N1–N9` index alignment.
6. **`GATE-SEC20-01-06`**: EN/ZH-CN sections, field names, error codes, and [TO_VALIDATE] markers achieve 100% parity (I-23/I-24).

## 5. External Authoritative References

- [NIST SP 800-207: Zero Trust Architecture](https://nvlpubs.nist.gov/nistpubs/specialpublications/NIST.SP.800-207.pdf)
- [RFC 9700: Best Current Practice for OAuth 2.0 Security](https://www.rfc-editor.org/info/rfc9700/)
- [Zanzibar: Google's Consistent, Global Authorization System (USENIX ATC '19)](https://www.usenix.org/system/files/atc19-pang.pdf)
- [AuthZed: Consistency Is the Key to Performance and Safety](https://authzed.com/blog/consistency-is-the-key-to-performance-and-safety)
- [NVD CVE-2026-130838: Radicale Authorization Bypass](https://nvd.nist.gov/vuln/detail/CVE-2026-130838)
- [NVD CVE-2026-133851: FlowIntel Alerting Authorization Bypass](https://nvd.nist.gov/vuln/detail/CVE-2026-133851)
