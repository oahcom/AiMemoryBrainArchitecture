---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Owner I (Primary); Owner F/C/H (Cross-Domain Co-Review)"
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
        - "14-ai-development/work-items/AID-2027-406/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Stage 1 candidate contract for Issue #3484 (SEC16-01); Owner adjudication and runtime verification pending."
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
    canonical_scope: "phase2-decision-cache-12d-and-revocable-lease-contract"
    canonical_scope_id: "security-governance/phase2-decision-cache-12d-and-revocable-lease-contract"
    canonical_scope_keywords:
      - "decision-cache"
      - "dck12-v2"
      - "revocable-decision-lease"
      - "sec16-01"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/phase2-decision-cache-12d-and-revocable-lease-contract.md"
    zh-CN: "docs/zh-CN/09-security-governance/phase2-decision-cache-12d-and-revocable-lease-contract.md"
---

# Phase 2 Decision Cache (`AIMBA-DCK12-v2`) and Revocable Decision Lease Contract

- Source: [Normative source specification](../../../09-security-governance/phase2-decision-cache-12d-and-revocable-lease-contract.md)
- Source revision: 489cf0eb8445a9c369b348e2b1402774ec3c70e7
- Owner: Owner I (Primary, Security/AuthZ); Owner F (Runtime Cache); Owner C (Agent Integration); Owner H (BMCP Protocol)
- Status: **CANDIDATE (Stage 1 Architecture Contract)** — Tracks Issue `#3484` (`SEC16-01`); umbrella `#1872`; invariants `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`.
- Baseline anchors: `09-security-governance/phase1-stateless-authorization-ruling-and-adr.md` (§2.1 L66–67, §2.2 L80–83); coordinated with `SEC16-05` (`#3488`) and `SEC13-02` (`#3381`).

## 1. Scope, Baseline Anchors, and Deferred Upstream Consolidation

This companion contract closes the `SEC16-01` normative gaps for Issue `#3484` (pre-policy parent umbrella `#1872`, invariants `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`). It defines the machine-checkable `Phase-1-Guard` activation firewall, the 12-dimensional deterministic decision cache key (`AIMBA-DCK12-v2`), the DSSE-signed `RevocableDecisionLease` envelope, and the falsifiable red-team gates `GATE-SEC16-01-01` through `GATE-SEC16-01-06`. It strictly preserves the 24 canonical invariants (`I-01`–`I-24`), does not invent any new invariant, and does not modify runtime code (`rust-impl-out-of-scope`).

To preserve zero file collision with concurrent open PRs, direct back-link edits to `09-security-governance/phase1-stateless-authorization-ruling-and-adr.md` (§2.1/§2.2) are explicitly deferred to Stage 2 mechanical folding after overlapping PRs land.

## 2. `Phase-1-Guard` Activation Firewall

1. Whenever runtime mode is `PHASE_1`, or whenever a valid DSSE-signed `Phase2ActivationManifest` issued by `Owner I` is absent, expired, or fails signature verification, every Decision Cache or Revocable Decision Lease initialization, write, or lookup MUST fail closed with `ERR_PHASE1_CACHE_LEASE_FORBIDDEN`.
2. Configuration toggles alone MUST NOT enable Phase 2 caching or offline leases without a verified `Phase2ActivationManifest`.
3. Any downgrade from `PHASE_2` back to `PHASE_1` MUST immediately purge all local Decision Cache entries and invalidate all active `RevocableDecisionLease` instances before serving subsequent requests.

## 3. 12-Dimensional Deterministic Decision Cache Key (`AIMBA-DCK12-v2`)

Every Phase 2 authorization cache key MUST be computed as `SHA-256` over the big-endian `uint32` length-prefixed concatenation of all 12 ordered dimensions below. Omitting or reordering any dimension MUST fail closed with `ERR_DCK12_DIMENSION_MISSING`.

| # | Dimension | Normative Binding Rule |
|---|---|---|
| 1 | `principal_id` | Canonical authenticated subject identifier; MUST NOT be wildcarded. |
| 2 | `actor_ref` | Explicit acting agent or delegate reference (`I-13`). |
| 3 | `tenant_id` | Hard tenant boundary isolation; prevents cross-tenant key aliasing (cf. CVE-2026-50202). |
| 4 | `audience` | Target service or verifier audience identifier. |
| 5 | `action` | Normalized operation verb; MUST belong to the read-only cacheable class. |
| 6 | `scope_digest` | Cryptographic digest of the canonicalized requested scope expression. |
| 7 | `resource_class` | Canonical memory or control-plane resource class identifier. |
| 8 | `policy_version_hash` | Exact digest of the evaluated policy bundle. |
| 9 | `i_permission_epoch` | Authoritative permission epoch; when `SEC16-05` `PartitionedPermissionEpochKey` is active, this slot MUST deterministically bind `(tenant_partition_id, policy_domain_id, partition_epoch, global_security_floor_epoch)` and MUST NOT be conflated with `authoritative_forget_fence_generation` or `barrier_epoch`. |
| 10 | `authoritative_forget_fence_generation` | Owner D authoritative Forget Fence generation (`I-20`). |
| 11 | `delegation_chain_digest` | Canonical digest of the verified delegation chain. |
| 12 | `trust_profile_id` | Active trust and assurance profile identifier. |

### 3.1 High-Risk Action Prohibition and Single-Hop Cache Boundary

1. Only pure `READ` authorization decisions MAY enter the Decision Cache. Caching any `Forget`, `Write`, `Admin`, `Grant`, or `Revoke` decision is strictly forbidden and MUST be rejected with `ERR_CACHE_HIGH_RISK_ACTION_FORBIDDEN`.
2. Any cached decision response MUST carry the header/marker `X-AIMBA-Authz-Source: cache`. Downstream components (Adapters, Runtimes, Proxies) receiving `X-AIMBA-Authz-Source: cache` MUST NOT re-cache the decision and MUST reject multi-hop cache stacking with `ERR_MULTIHOP_CACHE_STACKING_FORBIDDEN`.
3. A `DENY` decision MUST NOT be overridden by a cached `ALLOW` entry; any revocation or fence elevation MUST supersede cached `ALLOW` immediately at the next verification boundary.

## 4. DSSE `RevocableDecisionLease` Envelope and Monotonic Clock Enforcement

Offline or bounded-stale authorization leases MUST be encoded as a DSSE envelope with payload type `application/vnd.aimba.revocable-decision-lease.v2+json` binding the full `AIMBA-DCK12-v2` key digest, issuer key identifier, `issued_at_monotonic_anchor`, `max_lease_ttl_ms`, and revocation stream watermark cursor.

1. **Bounded TTL Ceilings (`I-22` `[TO_VALIDATE]`)**: Standard read tier MUST enforce `max_lease_ttl_ms <= 30_000 ms` `[TO_VALIDATE]`; sensitive read tier MUST enforce `max_lease_ttl_ms <= 5_000 ms` `[TO_VALIDATE]`. When `SEC16-05` partitioned watermark leases are active, verifiers MUST enforce `effective_lease_ttl_ms <= min(decision_lease_ttl_ms, watermark_lease_ttl_ms)`.
2. **Monotonic Clock Anti-Rollback**: Lease expiration MUST be evaluated against `CLOCK_MONOTONIC` (never wall-clock `CLOCK_REALTIME`). Wall-clock rollback MUST NOT extend lease lifetime.
3. **Fail-Closed Expiration and Revocation Push**: Upon lease expiry, revocation watermark lag, or revocation stream disconnect beyond the bounded lease window, the verifier MUST fail closed with `ERR_LEASE_EXPIRED_FAIL_CLOSED`.

## 5. Negative Matrix (`N1`–`N8`) and Fail-Closed Error Codes

| Case | Adversarial / Fault Scenario | Mandatory Error Code | Fail-Closed Outcome |
|---|---|---|---|
| `N1` | Phase 1 activation or missing signed `Phase2ActivationManifest` | `ERR_PHASE1_CACHE_LEASE_FORBIDDEN` | Reject cache/lease initialization and lookup. |
| `N2` | Missing or truncated dimension in `AIMBA-DCK12-v2` | `ERR_DCK12_DIMENSION_MISSING` | Reject key derivation; zero cache hit. |
| `N3` | Attempt to cache `Forget`/`Write`/`Admin`/`Grant`/`Revoke` | `ERR_CACHE_HIGH_RISK_ACTION_FORBIDDEN` | Reject cache insert; require live authority check. |
| `N4` | Downstream attempts to re-cache `X-AIMBA-Authz-Source: cache` | `ERR_MULTIHOP_CACHE_STACKING_FORBIDDEN` | Block secondary caching; prevent stale-window stacking. |
| `N5` | System wall clock rolled back beyond `max_lease_ttl_ms` | `ERR_LEASE_EXPIRED_FAIL_CLOSED` | Expire strictly on `CLOCK_MONOTONIC`. |
| `N6` | Replay or reuse of expired `RevocableDecisionLease` | `ERR_LEASE_EXPIRED_FAIL_CLOSED` | Reject lease; require fresh online authorization. |
| `N7` | Revocation watermark behind `i_permission_epoch` or Forget Fence | `ERR_LEASE_REVOKED_WATERMARK_STALE` | Invalidate cached entry and lease immediately. |
| `N8` | DSSE PAE signature verification failure or key mismatch | `ERR_LEASE_DSSE_SIGNATURE_INVALID` | Reject envelope fail-closed and emit security audit event. |

## 6. Falsifiable Red-Team Acceptance Gates

1. **`GATE-SEC16-01-01` (Phase-1-Guard enforcement)**: Enabling Decision Cache or Lease under `PHASE_1` or without a valid `Owner I` DSSE `Phase2ActivationManifest` MUST return `ERR_PHASE1_CACHE_LEASE_FORBIDDEN` on 100% of attempts.
2. **`GATE-SEC16-01-02` (12-dimensional key isolation)**: Mutating any single field across all 12 dimensions of `AIMBA-DCK12-v2` MUST produce a distinct SHA-256 key with zero cross-dimension cache hits.
3. **`GATE-SEC16-01-03` (High-risk action and multi-hop prohibition)**: Attempting to cache `Forget`, `Write`, `Admin`, `Grant`, or `Revoke`, or re-caching a response carrying `X-AIMBA-Authz-Source: cache`, MUST be rejected 100% of the time.
4. **`GATE-SEC16-01-04` (Monotonic clock anti-rollback)**: Rolling back `CLOCK_REALTIME` beyond `max_lease_ttl_ms` MUST NOT extend lease validity; expiration MUST fire on `CLOCK_MONOTONIC` with `ERR_LEASE_EXPIRED_FAIL_CLOSED`.
5. **`GATE-SEC16-01-05` (Immediate revocation invalidation)**: Elevating `i_permission_epoch`, `global_security_floor_epoch`, or `authoritative_forget_fence_generation` MUST invalidate all dependent cache entries and leases at the next verification boundary.
6. **`GATE-SEC16-01-06` (`I-23`/`I-24` bilingual parity and `I-22` honesty)**: EN and ZH-CN mirrors MUST maintain 1:1 heading, error-code, and 12-dimension order parity, with every unmeasured TTL/latency ceiling explicitly tagged `[TO_VALIDATE]`.

## 7. Normative External Standards and References

- Google Zanzibar (USENIX ATC 2019): consistency token (`zookie`) bounded staleness semantics
- NIST SP 800-207: Zero Trust Architecture continuous verification boundaries
- IETF RFC 9700 (OAuth 2.0 Security BCP) and RFC 7662 (Token Introspection)
- Dead Simple Signing Envelope (DSSE): PAE canonicalization-confusion prevention
- NVD CVE-2026-50202: cross-authority cache key confusion and missing TTL bypass case study
