---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance (Owner I primary; Owner F, Owner C, Owner H co-sign; candidate contract pending Owner ratification)"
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
        - "AID-2027-419; Issue #3484 (SEC16-01); candidate only; no normative approval asserted"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate contract only; Owner approval and runtime implementation verification remain pending. Mirror synchronized to root blob fb19673ebfcb048da64e2372038e3fafd9beb77c."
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
    canonical_scope: "phase2-decision-cache-12d-and-revocable-lease-contract"
    canonical_scope_id: "security-governance/phase2-decision-cache-12d-and-revocable-lease-contract"
    canonical_scope_keywords:
      - "decision-cache"
      - "AIMBA-DCK12-v2"
      - "revocable-decision-lease"
      - "phase-1-guard"
      - "SEC16-01"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/phase2-decision-cache-12d-and-revocable-lease-contract.md"
---

# Phase 2 Decision Cache (12D Key) and Revocable Decision Lease Contract (SEC16-01)

> **Contract status:** Candidate / pending Owner ratification (`Draft`, `Unverified`, `Non-Canonical`, `Informative`). This specification defines the Phase 2 Decision Cache and Revocable Decision Lease security contract for Issue #3484 (`SEC16-01`) under the Pure-Arch boundary. It asserts zero runtime implementation and strictly preserves the canonical invariant set `I-01`–`I-24`.

- Source: [Normative source specification](../../../09-security-governance/phase2-decision-cache-12d-and-revocable-lease-contract.md)
- Source revision: fb19673ebfcb048da64e2372038e3fafd9beb77c

## 1. Scope, Anchor Alignment, and Deduplication Boundary

This contract closes the Phase 2 candidate items deferred in `09-security-governance/phase1-stateless-authorization-ruling-and-adr.md` (§2.1 lines 66–67 and §2.2 lines 80–83), where `Decision Cache` and `Decision Lease / bounded-stale offline mode` are marked `CANDIDATE (Phase 2)` and strictly forbidden in Phase 1.

- **Stage 1 (this PR, zero-collision additive-only):** Introduces this standalone specification and its 1:1 `docs/en/` and `docs/zh-CN/` mirrors without modifying existing files.
- **Stage 2 (deferred follow-up after overlapping PRs merge):** Minimal pointer back-link in `09-security-governance/phase1-stateless-authorization-ruling-and-adr.md` §2.1/§2.2.
- **Deduplication boundary:** Zero overlap with `SEC13-02` (`#3381` JointEpochVector) and `SEC16-05` (`#3488` Phase 2 `PermissionEpoch` partitioning & high-fanout propagation).
- **Bound canonical invariants:** `I-13` (explicit scope & permission isolation), `I-16` (retry idempotency), `I-20` (forget & revocation coverage over derived caches), `I-22` (latency/TTL ceilings marked `TO_VALIDATE` until bound to hardware measurements), `I-23` / `I-24` (bilingual parity).

## 2. `Phase-1-Guard` Activation Firewall

Phase 1 remains strictly per-request stateless (`phase1-stateless-authorization-ruling-and-adr.md` §2). Any Phase 2 Decision Cache or Revocable Decision Lease activation MUST pass the machine-verifiable `Phase-1-Guard`:

1. **Mandatory Activation Manifest:** Cache or lease initialization and reads require both runtime mode `PHASE_2_ACTIVATED` AND a cryptographically verified DSSE `Phase2ActivationManifest` signed by `Owner I`.
2. **Fail-Closed Rejection:** When operating in `PHASE_1` or when a valid `Owner I`-signed `Phase2ActivationManifest` is absent, expired, or fails signature verification, any Decision Cache or Lease initialization, write, or lookup MUST fail closed with `ERR_PHASE1_CACHE_LEASE_FORBIDDEN`.
3. **Zero Silent Fallback:** No implicit caching, degraded allow, or offline grace period is permitted when the guard rejects.

## 3. 12-Dimensional Deterministic Decision Cache Key (`AIMBA-DCK12-v2`)

To prevent cross-tenant, cross-authority, and cross-policy cache confusion (as exemplified by CVE-2026-50202 where unisolated key dimensions caused cross-IdP key reuse), every cache key MUST be computed as:

$$\text{key} = \text{SHA-256}\Big(\text{"AIMBA-DCK12-v2"} \parallel \parallel_{i=1}^{12} \big(\text{uint32\_be}(\text{len}(f_i)) \parallel f_i\big)\Big)$$

where the 12 ordered canonical fields $f_1 \dots f_{12}$ are:

| # | Field Name | Isolation Purpose |
|---|---|---|
| 1 | `principal_id` | Subject identity binding |
| 2 | `actor_ref` | Delegated / acting entity binding |
| 3 | `tenant_id` | Hard tenant boundary (`I-13`) |
| 4 | `audience` | Target service / authority boundary |
| 5 | `action` | Strictly restricted to pure `READ` actions |
| 6 | `scope_digest` | Canonical digest of authorized scope |
| 7 | `resource_class` | Resource sensitivity / tier classification |
| 8 | `policy_version_hash` | Exact policy bundle version digest |
| 9 | `i_permission_epoch` | Owner I permission revocation epoch (see Phase 2 partitioned binding below) |
| 10 | `authoritative_forget_fence_generation` | Owner D logical forget fence generation (`I-20`) |
| 11 | `delegation_chain_digest` | Full delegation chain cryptographic digest |
| 12 | `trust_profile_id` | Trust profile / assurance tier binding |

### 3.1 Cross-Contract Alignment with `SEC16-05`

When Phase 2 `PartitionedPermissionEpochKey` (`SEC16-05`) is active, field #9 (`i_permission_epoch`) MUST deterministically encode the length-prefixed tuple `(tenant_partition_id, policy_domain_id, partition_epoch, global_security_floor_epoch)`. It MUST NEVER be conflated with `authoritative_forget_fence_generation` (Owner D) or `barrier_epoch` (Owner G).

### 3.2 High-Risk Action Prohibition and Multi-Tier Cache Stacking Ban

- **Read-Only Cacheability:** Only pure `READ` authorization decisions may enter the Decision Cache. Caching `Forget`, `Write`, `Admin`, `Grant`, or `Revoke` decisions is strictly prohibited and MUST fail closed (`ERR_UNCACHEABLE_HIGH_RISK_ACTION`).
- **Single-Tier Anti-Stacking (`X-AIMBA-Authz-Source: cache`):** Any response or authorization evaluation served from cache MUST emit `X-AIMBA-Authz-Source: cache`. Downstream components (Adapter, Runtime, Proxy) MUST reject caching any decision already carrying `X-AIMBA-Authz-Source: cache` (`ERR_MULTI_TIER_CACHE_STACKING_FORBIDDEN`), preventing additive staleness windows that violate `I-20`.
- **Deny Dominance:** Any authoritative `DENY` decision MUST NOT be overridden by a cached `ALLOW`, and MUST trigger immediate local eviction of matching entries.

## 4. DSSE `RevocableDecisionLease` Contract

- **Payload Media Type:** `application/vnd.aimba.revocable-decision-lease.v2+json` wrapped in a DSSE PAE envelope to prevent canonicalization confusion.
- **TTL Ceilings (`I-22` `TO_VALIDATE`):**
  - Standard read tier: `max_lease_ttl_ms <= 30_000 ms` (`TO_VALIDATE` pending hardware/topology baseline measurement).
  - Sensitive read tier: `max_lease_ttl_ms <= 5_000 ms` (`TO_VALIDATE` pending hardware/topology baseline measurement).
  - **Cross-Contract Cap (`SEC16-05`):** When `SEC16-05` partitioned watermark leases are active, the effective lease TTL MUST satisfy:
    $$\text{effective\_lease\_ttl\_ms} \le \min(\text{decision\_lease\_ttl\_ms}, \text{watermark\_lease\_ttl\_ms})$$
- **Monotonic Clock Enforcement:** Lease expiry MUST be evaluated strictly against a monotonic clock (`CLOCK_MONOTONIC`), never wall-clock time (`CLOCK_REALTIME`), neutralizing NTP/system clock rollback attacks.
- **Push Revocation Watermark & Fail-Closed Expiry:** Verifiers MUST subscribe to the revocation watermark stream. Upon monotonic expiry, revocation watermark advance, or stream loss beyond the bounded lease window, the verifier MUST fail closed with `ERR_LEASE_EXPIRED_FAIL_CLOSED`.

## 5. Negative Boundary Matrix (`N1`–`N8`)

| Case | Adversarial / Fault Condition | Required Fail-Closed Outcome |
|---|---|---|
| `N1` | Decision Cache or Lease enabled in `PHASE_1` or without signed `Phase2ActivationManifest` | Reject with `ERR_PHASE1_CACHE_LEASE_FORBIDDEN` |
| `N2` | Any of the 12 key dimensions is omitted, empty, or truncated | Reject key construction; zero cache lookup or write |
| `N3` | Attempt to cache `Forget`, `Write`, `Admin`, `Grant`, or `Revoke` decision | Reject with `ERR_UNCACHEABLE_HIGH_RISK_ACTION` |
| `N4` | Downstream tier attempts to cache a decision carrying `X-AIMBA-Authz-Source: cache` | Reject with `ERR_MULTI_TIER_CACHE_STACKING_FORBIDDEN` |
| `N5` | System wall clock rolled backward beyond `max_lease_ttl_ms` | Monotonic clock (`CLOCK_MONOTONIC`) still expires lease on time -> `ERR_LEASE_EXPIRED_FAIL_CLOSED` |
| `N6` | Caller attempts to reuse an expired `RevocableDecisionLease` offline | Fail-closed `ERR_LEASE_EXPIRED_FAIL_CLOSED`; zero allow |
| `N7` | `i_permission_epoch`, `global_security_floor_epoch`, or `authoritative_forget_fence_generation` advances | Bound cache entries and leases invalidated at next check boundary |
| `N7b` | The verifier's observed revocation watermark is behind the authoritative watermark, or the verifier cannot prove it has caught up | MUST fail closed immediately with `ERR_LEASE_EXPIRED_FAIL_CLOSED`; zero lease use and zero cached ALLOW |
| `N8` | DSSE signature, PAE framing, or `Owner I` trust root verification fails | Reject lease fail-closed; zero cache insertion |

## 6. Falsifiable Red-Team Acceptance Gates (Pure-Arch Specification Level)

- **`GATE-SEC16-01-01` (Phase-1-Guard):** Enabling cache/lease under `PHASE_1` or without a valid signed `Phase2ActivationManifest` returns `ERR_PHASE1_CACHE_LEASE_FORBIDDEN` 100% of the time.
- **`GATE-SEC16-01-02` (12D Key Isolation):** Mutating any single field among the 12 dimensions (`tenant_id`, `audience`, `i_permission_epoch`, `authoritative_forget_fence_generation`, `delegation_chain_digest`, etc.) yields a distinct SHA-256 key with 0 cross-dimension hits.
- **`GATE-SEC16-01-03` (High-Risk & Stacking Ban):** Attempting to cache `Forget`/`Write`/`Admin`/`Grant`/`Revoke` or responses bearing `X-AIMBA-Authz-Source: cache` is rejected 100%.
- **`GATE-SEC16-01-04` (Monotonic Clock & Fail-Closed Expiry):** Rolling system wall clock backward past `max_lease_ttl_ms` still expires the lease on time via `CLOCK_MONOTONIC` and returns `ERR_LEASE_EXPIRED_FAIL_CLOSED`.
- **`GATE-SEC16-01-05` (Revocation Watermark Lag & Epoch Invalidation):** If the verifier's observed revocation watermark is behind the authoritative watermark, or catch-up cannot be proven, every lease/cache use MUST fail closed immediately with `ERR_LEASE_EXPIRED_FAIL_CLOSED` and zero cached ALLOW; advancing `i_permission_epoch`, `global_security_floor_epoch`, or `authoritative_forget_fence_generation` MUST invalidate bound leases and cache entries 100% at the next check boundary.
- **`GATE-SEC16-01-06` (`I-23`/`I-24` Parity & `I-22` Honesty):** EN/ZH mirrors match 100% in sections, error codes, and 12D field order, and all TTL/latency bounds remain explicitly tagged `TO_VALIDATE` until hardware baseline measurement.

## 7. Primary References

- Google Zanzibar (USENIX ATC 2019): *Zanzibar: Google's Consistent, Global Authorization System* (`https://www.usenix.org/system/files/atc19-pang.pdf`)
- NIST SP 800-207: *Zero Trust Architecture* (`https://nvlpubs.nist.gov/nistpubs/specialpublications/NIST.SP.800-207.pdf`)
- IETF RFC 9700: *OAuth 2.0 Security Best Current Practice* (`https://www.rfc-editor.org/info/rfc9700/`) & RFC 7662: *OAuth 2.0 Token Introspection* (`https://www.rfc-editor.org/info/rfc7662/`)
- DSSE (Dead Simple Signing Envelope): `https://github.com/secure-systems-lab/dsse`
- CVE-2026-50202 (NVD): `https://nvd.nist.gov/vuln/detail/CVE-2026-50202`
