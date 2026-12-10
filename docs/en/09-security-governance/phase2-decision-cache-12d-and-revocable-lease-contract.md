---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance (candidate SEC16-01 contract; Owner adjudication pending; no runtime implementation asserted)"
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
        - "AID-2027-410; candidate only; no normative approval asserted"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "Candidate SEC16-01 contract for Issue #3484; Owner approval and implementation verification are pending."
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
      - "authorization"
      - "decision-cache"
      - "revocable-lease"
      - "phase-2"
      - "sec16-01"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/phase2-decision-cache-12d-and-revocable-lease-contract.md"
---

- Source: [Normative source specification](../../../09-security-governance/phase2-decision-cache-12d-and-revocable-lease-contract.md)
- Source revision: 0af00263c317482293c4a52f744f9145367dff39

# Phase 2 Decision Cache (12D Key) and Revocable Decision Lease Contract

> **Decision record status:** Candidate architecture contract (`SEC16-01`, Issue `#3484`) targeting `release/2026-12-10`. This document is `Draft`, `Unverified`, `Non-Canonical`, and `Informative` pending Owner adjudication. No Rust implementation or runtime conformance is asserted (`rust-impl-out-of-scope`).

## 1. Scope, Invariants, and Anchors

This contract closes the Phase 2 `CANDIDATE` boundary for `Decision Cache` and `Decision Lease / bounded-stale offline mode` left open in `09-security-governance/phase1-stateless-authorization-ruling-and-adr.md` (§2.1 and §2.2).

- **Track / Owner**: `SEC16-01` — `Owner I` (primary: security, authorization, isolation), `Owner F` (runtime cache), `Owner C` (agent integration), `Owner H` (BMCP protocol).
- **Bound Invariants (strictly within `I-01..I-24`)**: `I-13` (explicit Scope and tenant/authority isolation), `I-16` (idempotent retry and revocation replay), `I-20` (forget and revocation override derived caches), `I-22` (latency and TTL bounds marked `TO_VALIDATE` until hardware-baseline measurement), `I-23` / `I-24` (1:1 bilingual parity).
- **Deduplication Boundary**: Orthogonal to `SEC13-02` (`#3381` `JointEpochVector`) and `SEC16-05` (`#3488` partitioned `PermissionEpoch` and high-fanout revocation).

## 2. Phase-1-Guard Activation Firewall

1. Any runtime operating in `PHASE_1` MUST NOT initialize, populate, or read any authorization decision cache or revocable decision lease.
2. Phase 2 activation MUST require a valid DSSE-signed `Phase2ActivationManifest` issued by `Owner I` and verified against a trusted key before cache or lease admission.
3. If the runtime is in `PHASE_1` or `Phase2ActivationManifest` verification fails, any cache or lease read/write MUST fail closed with `ERR_PHASE1_CACHE_LEASE_FORBIDDEN`.

## 3. Deterministic 12-Dimensional Decision Cache Key (`AIMBA-DCK12-v2`)

1. Every cache entry MUST be keyed by `SHA-256` over the big-endian `uint32` length-prefixed concatenation of the exact 12-dimensional tuple:
   `(principal_id, actor_ref, tenant_id, audience, action, scope_digest, resource_class, policy_version_hash, i_permission_epoch, authoritative_forget_fence_generation, delegation_chain_digest, trust_profile_id)`.
2. **Cross-Contract Alignment (`SEC16-05`)**: When Phase 2 `PartitionedPermissionEpochKey` is active, the `i_permission_epoch` slot MUST deterministically bind `(tenant_partition_id, policy_domain_id, partition_epoch, global_security_floor_epoch)` and MUST NOT be conflated with `authoritative_forget_fence_generation` or `barrier_epoch`.
3. **High-Risk Action & Multi-Tier Prohibition**:
   - Only pure `READ` authorization decisions MAY be cached.
   - `Forget`, `Write`, `Admin`, `Grant`, and `Revoke` actions MUST NOT be cached.
   - Responses carrying `X-AIMBA-Authz-Source: cache` MUST NOT be re-cached by downstream proxies or adapters.
   - Any `DENY` decision MUST NOT be overridden by a cached `ALLOW`.

## 4. DSSE RevocableDecisionLease and Monotonic Expiry

1. Offline or bounded-stale leases MUST use DSSE payload type `application/vnd.aimba.revocable-decision-lease.v2+json` with PAE canonicalization.
2. Lease TTL ceilings (`I-22` `TO_VALIDATE` until hardware-baseline measurement):
   - Standard read tier: `max_lease_ttl_ms <= 30_000` (`TO_VALIDATE`).
   - Sensitive read tier: `max_lease_ttl_ms <= 5_000` (`TO_VALIDATE`).
   - When `SEC16-05` watermark leases are active, `effective_lease_ttl_ms <= min(decision_lease_ttl_ms, watermark_lease_ttl_ms)` MUST hold.
3. Lease expiry MUST be evaluated exclusively against `CLOCK_MONOTONIC` (never wall-clock time) to prevent clock-rollback extension.
4. Lease holders MUST subscribe to push revocation watermark streams; upon expiry, watermark lag, or DSSE verification failure, evaluation MUST fail closed with `ERR_LEASE_EXPIRED_FAIL_CLOSED`.

## 5. Negative Matrix (`N1`–`N8`) and Red-Team Acceptance Gates

| Case / Gate | Condition | Mandatory Fail-Closed Behavior |
|---|---|---|
| `N1` / `GATE-SEC16-01-01` | `PHASE_1` active or missing `Owner I` DSSE `Phase2ActivationManifest` | MUST return `ERR_PHASE1_CACHE_LEASE_FORBIDDEN` |
| `N2` / `GATE-SEC16-01-02` | Any single dimension mutated in 12D tuple | MUST yield distinct `AIMBA-DCK12-v2` key with 0 cross-hit |
| `N3`–`N4` / `GATE-SEC16-01-03` | `Forget`/`Write`/`Admin`/`Grant`/`Revoke` or `X-AIMBA-Authz-Source: cache` | MUST reject cache insertion 100% |
| `N5`–`N6` / `GATE-SEC16-01-04` | Wall-clock rollback beyond `max_lease_ttl_ms` or expired lease | MUST expire via `CLOCK_MONOTONIC` and return `ERR_LEASE_EXPIRED_FAIL_CLOSED` |
| `N7` / `GATE-SEC16-01-05` | `i_permission_epoch`, `global_security_floor_epoch`, or `authoritative_forget_fence_generation` advances | MUST invalidate bound cache/lease before next check |
| `N8` / `GATE-SEC16-01-06` | DSSE signature invalid or `I-23`/`I-24`/`I-22` drift | MUST reject lease; all TTL figures remain `TO_VALIDATE` |
