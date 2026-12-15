---
document_metadata:
  steward: "Architecture Governance"
  domain: security-governance
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Verified 1:1 parity against 09-security-governance/partial-scope-projection-cache-and-read-port-isolation-contract.md@624c927aba128d4afcffba1d50b9b108ed675b0b."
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
    canonical_scope: "Partial-Scope Projection (#1191 Option C) Runtime cache-key and MemoryReadPort non-canonical isolation contract complementing PR #3259 (Issue #3101)"
    canonical_scope_id: "security-governance/partial-scope-projection-cache-and-read-port-isolation"
    canonical_scope_keywords:
      - permission-epoch
      - partial-scope-projection
      - issue-1191-option-c
      - runtime-cache-key
      - memory-read-port
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/partial-scope-projection-cache-and-read-port-isolation-contract.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/partial-scope-projection-cache-and-read-port-isolation-contract.md"
---

# Partial-Scope Projection (`#1191` Option C) Runtime Cache-Key & `MemoryReadPort` Isolation Contract

- Version: 1.0.0-draft
- Status: **Draft / Normative architecture target**
- Source: [Normative source specification](../../../09-security-governance/partial-scope-projection-cache-and-read-port-isolation-contract.md)
- Source revision: f4a66f53d542b47fa26ba0f364afdee85e76e6da
- Scope: pure architecture specification closing the residual cross-layer gap of Issue `#3101` on top of merged PR `#3259` (`dee449a0c0`); zero edits to `crates/**`, hotspot security docs, or `INDEX.md`.

## 1. Baseline Verification Anchor (`PermissionEpoch` Bounded Resync)

1. Merged PR `#3259` (`dee449a0c0aa676ce77725ca1186e21c4ae57a5d`) already closed Issue `#3101` AC 1 in `09-security-governance/scope-and-revocation-policy.md` §4.1 and §6.2: a 5-second monotonic resynchronization deadline, at most 3 authoritative attempts, exponential backoff capped at 1 second, independent `(policy_domain, issuer)` isolation, deterministic `PERMISSION_EPOCH_RESYNC_FAILED`, and negative vectors `SP-NEG-06`/`SP-NEG-07`.
2. This contract closes the residual Issue `#3101` AC 2 gap without colliding with in-flight PR `#3123`: normatively binding `#1191` Option C across Runtime cache keys (`05-memory-runtime`) and `MemoryReadPort` responses (`08-bmcp-protocol`).

## 2. Normative `#1191` Option C Membership and Derived Projection Binding

1. Within any `PARTIAL_SCOPE_PROJECTION` MemoryVersion disclosure, `claim_revision_refs` MUST be the sole authoritative membership set.
2. Under `#1128` Option B partial-scope projection, `entity_refs`, `relation_refs`, `source_refs`, and `provenance_refs` MUST be deterministically derived strictly from the I-authorized visible `ClaimRevision` subset.
3. Implementations MUST NOT copy canonical `MemoryVersion` reference arrays or precomputed aggregate summaries into a partial-scope projection.
4. If the authorized `ClaimRevision` subset is empty or authorization state is `Unknown` / `RevocationPending`, the security governance boundary (I) MUST fail closed with zero partial payload and deterministically select the error code per `09-security-governance/scope-and-revocation-policy.md` §15.1: unconditionally returning anti-oracle `RESOURCE_NOT_FOUND` for callers without existence-probing authority or in resource-level anti-enumeration contexts, and returning `SCOPE_PROJECTION_DENIED` ONLY when the caller already operates within an authenticated, authorized context boundary AND policy explicitly enables explicit projection denial (with zero existence or sensitive-detail leakage in either branch). Protocol layers (including Layer-08 `MemoryReadPort`, per `08-bmcp-protocol/mcp-transport-and-memory-read-contract.md` §4.5 and §5.1–§5.2) MUST deterministically map `RESOURCE_NOT_FOUND` to MCP tool result `NotFound` (`structured_reason: "RESOURCE_NOT_FOUND"`) and `SCOPE_PROJECTION_DENIED` to `Unauthorized` (`structured_reason: "SCOPE_PROJECTION_DENIED"`), and MUST NOT override an anti-oracle `RESOURCE_NOT_FOUND` with `Unauthorized` or `SCOPE_PROJECTION_DENIED`.

## 3. Runtime Cache-Key Isolation (`05-memory-runtime`)

| Key Field | Required Value | Normative Rule |
|---|---|---|
| `projection_kind` | `CANONICAL` or `PARTIAL_SCOPE_PROJECTION` | MUST partition canonical `MemoryVersion` entries from non-canonical partial-scope projections. |
| `authorized_scope_fingerprint` | Canonical digest of validated authorization context covering at least authenticated `Principal`/`tenant`, resolved `Scope` (ownership/applicability), `action`, `audience`, `purpose`, `policy version`, and `(policy_domain, issuer, PermissionEpoch)` | MUST be present for `PARTIAL_SCOPE_PROJECTION`; MUST cover every dimension that affects authorized visible membership per `scope-and-revocation-policy.md` §1/§4.2; cross-principal, cross-scope, cross-`action`, cross-`audience`, or cross-`purpose` hits MUST NOT occur. |
| `permission_epoch` | `(policy_domain, issuer, epoch)` | MUST match current verified high-water mark; stale TTL hits MUST NOT be served. |
| `forget_fence_cursor` | Authoritative D fence cursor | MUST be revalidated before serving any cached projection. |

1. A `PARTIAL_SCOPE_PROJECTION` entry MUST NOT populate, overwrite, or alias a `CANONICAL` cache slot.
2. On any `(policy_domain, issuer)` epoch advancement or resynchronization expiry (`PERMISSION_EPOCH_RESYNC_FAILED`), all affected `PARTIAL_SCOPE_PROJECTION` cache entries MUST be invalidated immediately.
3. Because authorization and decision leases bind `Principal`/`tenant`, `Scope`, `action`, `audience`, `purpose`, `policy version`, and `(policy_domain, issuer, PermissionEpoch)` (`09-security-governance/scope-and-revocation-policy.md` §1 and §4.2), a cached `PARTIAL_SCOPE_PROJECTION` entry MUST NOT be reused across any differing `action`, `audience`, or `purpose` (even when `Principal` and `Scope` are identical); mismatched requests MUST miss/reject with `CACHE_KEY_AUTHORIZATION_DIMENSION_MISMATCH`.

## 4. `MemoryReadPort` Response Discrimination (`08-bmcp-protocol`)

1. Every `MemoryReadPort` response carrying a partial-scope projection MUST explicitly set:
   - `projection_mode: "PARTIAL_SCOPE_PROJECTION"`
   - `is_canonical_memory_version: false`
   - `aggregate_derivation_policy: "DERIVED_FROM_AUTHORIZED_CLAIMS_ONLY"`
2. Clients and downstream context assemblers MUST NOT treat a response with `is_canonical_memory_version: false` as a complete canonical `MemoryVersion` or reuse its identifier as a canonical cache key.
3. Missing or contradictory projection metadata on a partial-scope response MUST fail closed with `NON_CANONICAL_PROJECTION_CONTRACT_VIOLATION`.

## 5. Falsifiable Negative Vectors

| Vector ID | Trigger | Expected Outcome |
|---|---|---|
| `PSP-NEG-01` | Partial-scope projection inserted under `CANONICAL` cache key | `REJECTED` (`CACHE_KEY_PROJECTION_ALIASING`) |
| `PSP-NEG-02` | Partial-scope `entity_refs` copies canonical array containing unauthorized entity | `REJECTED` (`CANONICAL_ARRAY_LEAKAGE`) |
| `PSP-NEG-03` | Cached partial-scope entry served after `PermissionEpoch` resync expiry | `REJECTED` (`PERMISSION_EPOCH_RESYNC_FAILED`) |
| `PSP-NEG-04` | `MemoryReadPort` returns partial-scope payload without `is_canonical_memory_version: false` | `REJECTED` (`NON_CANONICAL_PROJECTION_CONTRACT_VIOLATION`, MCP tool result `IntegrityFailure`) |
| `PSP-NEG-05` | `MemoryReadPort` returns partial-scope payload with missing or contradictory `projection_mode` (not `"PARTIAL_SCOPE_PROJECTION"`) | `REJECTED` (`NON_CANONICAL_PROJECTION_CONTRACT_VIOLATION`, MCP tool result `IntegrityFailure` with `structured_reason: "NON_CANONICAL_PROJECTION_CONTRACT_VIOLATION"`) |
| `PSP-NEG-06` | `MemoryReadPort` returns partial-scope payload with missing or contradictory `aggregate_derivation_policy` (not `"DERIVED_FROM_AUTHORIZED_CLAIMS_ONLY"`) | `REJECTED` (`NON_CANONICAL_PROJECTION_CONTRACT_VIOLATION`, MCP tool result `IntegrityFailure` with `structured_reason: "NON_CANONICAL_PROJECTION_CONTRACT_VIOLATION"`) |
| `PSP-NEG-07` | Anti-oracle boundary (I) selects `RESOURCE_NOT_FOUND` on empty/unauthorized partial-scope read, or protocol layer attempts to override it with `SCOPE_PROJECTION_DENIED` / `Unauthorized` | `REJECTED` (`RESOURCE_NOT_FOUND`, MCP tool result `NotFound` with `structured_reason: "RESOURCE_NOT_FOUND"`, zero partial payload, no existence-dependent error-code switching) |
| `PSP-NEG-08` | Cached `PARTIAL_SCOPE_PROJECTION` entry is looked up under the same `Principal`/`Scope` but a different `action`, `audience`, or `purpose` | `REJECTED` (`CACHE_KEY_AUTHORIZATION_DIMENSION_MISMATCH`, zero cross-`action`/`audience`/`purpose` cache hit) |
