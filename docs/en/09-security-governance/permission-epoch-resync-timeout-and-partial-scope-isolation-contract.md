---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance (Issue #3101 pure-architecture companion contract; affected domain Owners retain implementation responsibility)"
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
        - "AID-2027-276; Issue #3101 pure-architecture companion contract; no Owner approval asserted"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "Pure-architecture companion contract for Issue #3101; implementation and runtime test conformance are tracked separately."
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
    canonical_scope: "Pure-architecture companion contract for Issue #3101 covering PermissionEpoch resync timeout, #1191 Option C derivation, Runtime cache-key isolation, and MemoryReadPort partial-Scope discrimination"
    canonical_scope_id: "security-governance/permission-epoch-resync-timeout-and-partial-scope-isolation-contract"
    canonical_scope_keywords:
      - permission-epoch
      - revocation
      - partial-scope
      - projection
      - cache-isolation
      - memory-read-port
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/permission-epoch-resync-timeout-and-partial-scope-isolation-contract.md"
---

- Source: [Normative source specification](../../../09-security-governance/permission-epoch-resync-timeout-and-partial-scope-isolation-contract.md)
- Source revision: 2cb603b2aa1521216b896970bedb1d52c3dbc578

# PermissionEpoch Revocation-Stream Resync Timeout and Partial-Scope Isolation Contract

This companion specification closes the pure-architecture contract gaps tracked under Issue `#3101` (Parent Umbrella `#1872`) across Layer-09 (`09-security-governance`), Layer-05 (`05-memory-runtime`), and Layer-08 (`08-bmcp-protocol`). It preserves the 24 frozen architectural invariants (`I-01` through `I-24`; no `I-25` is introduced) and anchors directly to [Scope and Revocation Policy](../../../09-security-governance/scope-and-revocation-policy.md) (§4.1, §6, §11), [Partial-Scope Projection Addendum](../../../09-security-governance/partial-scope-projection-addendum.md), [Working Set and Cache](../../../05-memory-runtime/working-set-and-cache.md), and [MCP Transport and Memory Read Contract](../../../08-bmcp-protocol/mcp-transport-and-memory-read-contract.md).

## 1. Scope and Invariant Traceability

- **Linked invariants:** `I-04`, `I-12`, `I-13`, `I-14`, `I-15`, `I-17`, `I-22` (within the 24-invariant baseline `I-01`..`I-24`).
- **Contract boundary:** Pure-architecture normative specification only. Executable Rust crate wiring (`crates/**`) and CI harness implementation remain out of scope for this milestone (`CONTRACT_FROZEN / IMPLEMENTATION_PENDING`).
- **Non-supersession:** This companion contract codifies bounded resync, `#1191` Option C derivation, Runtime cache-key isolation, and `MemoryReadPort` partial-Scope discrimination without altering existing canonical file ownership or introducing new top-level invariants.

## 2. PermissionEpoch Revocation-Stream Gap Resynchronization and Domain Isolation

When a policy consumer observes a sequence gap, dropped frame, or stale watermark in the `PermissionEpoch` revocation stream, it **MUST** execute bounded resynchronization scoped strictly to the affected `(policy_domain, issuer)` tuple:

| Parameter / Rule | Normative Requirement |
| --- | --- |
| Monotonic resync deadline | Hard ceiling of **5 seconds (`5000 ms`)** measured on a monotonic clock from gap detection. |
| Retry bound | Maximum **3 resync attempts** within the 5-second monotonic deadline. |
| Backoff schedule | Exponential backoff between attempts **capped at 1 second (`1000 ms`)** per interval. |
| Isolation unit | Strictly **`(policy_domain, issuer)`**; a global circuit breaker across unrelated domains is **PROHIBITED**. |
| Failure mode | On deadline expiry or retry exhaustion, transition only the affected `(policy_domain, issuer)` to `DEGRADED_FAIL_CLOSED` and return deterministic error code **`PERMISSION_EPOCH_RESYNC_FAILED`**. |
| Multi-domain operations | Any read, write, or projection spanning multiple `(policy_domain, issuer)` tuples **MUST** fail closed with `PERMISSION_EPOCH_RESYNC_FAILED` if **any** required domain is degraded. |
| Healthy domain continuity | Unaffected `(policy_domain, issuer)` domains whose `PermissionEpoch` stream remains contiguous **MUST** continue serving normally without cross-domain collateral blocking. |
| Recovery condition | Exit `DEGRADED_FAIL_CLOSED` only after a verified authoritative snapshot/stream catches up to a contiguous, monotonically non-decreasing `PermissionEpoch` for that `(policy_domain, issuer)`. |

## 3. Normative Incorporation of #1191 Option C into Partial-Scope Projection

To eliminate the dangling `NOT_RECORDED` / `NOT_ESTABLISHED` dependency noted in `partial-scope-projection-addendum.md`, this contract normatively incorporates **#1191 Option C** together with **#1128 Option B** (convergence path 3):

1. **Authoritative membership:** `claim_revision_refs` is the sole authoritative membership set of a `MemoryVersion`.
2. **Deterministic derived projections:** `entity_refs`, `relation_refs`, `source_refs`, and `provenance_refs` (along with counts and aggregate summaries) are deterministic derived projections computed exclusively from the I-authorized visible subset of `claim_revision_refs`.
3. **Zero hidden-scope leakage:** Implementations **MUST NOT** copy canonical aggregate reference arrays, counts, summaries, or canonical `content_digest` into a partial-Scope projection. Any reference whose binding to an independently authorized `ClaimRevision` and target cannot be proven **MUST** be suppressed (`DENY`).
4. **Canonical immutability:** The canonical `MemoryVersion` and its canonical `content_digest` remain immutable and strictly hidden from partial-Scope readers.

## 4. Cross-Layer Runtime Cache-Key Isolation and MemoryReadPort Discrimination

### 4.1 Layer-05 Runtime Cache-Key Isolation (`05-memory-runtime`)

Every cache entry storing a `MemoryVersion` or partial-Scope projection **MUST** be keyed by the complete 6-tuple isolation key:

~~~text
CacheKey = (
  projection_kind,              // CANONICAL_FULL_SCOPE | PARTIAL_SCOPE_PROJECTION
  authorized_scope_fingerprint, // Canonical digest of the reader's authorized Scope set
  permission_epoch,             // Verified monotonic PermissionEpoch for all required domains
  forget_fence_cursor,          // Verified D/I ForgetFenceCursor watermark
  principal_id,                 // Authenticated reader principal identifier
  environment_scope             // Trusted ingress environment boundary
)
~~~

- **Namespace separation:** `CANONICAL_FULL_SCOPE` and `PARTIAL_SCOPE_PROJECTION` entries **MUST** reside in disjoint cache partitions; a partial-Scope read **MUST NEVER** hit or borrow from a `CANONICAL_FULL_SCOPE` entry or from another principal's `authorized_scope_fingerprint`.
- **Epoch and fence invalidation:** Any advance in `permission_epoch` or `forget_fence_cursor` invalidates prior cache keys immediately; stale cache reuse fails closed.

### 4.2 Layer-08 MemoryReadPort Response Discrimination (`08-bmcp-protocol`)

When `MemoryReadPort` serves a partial-Scope reader, the response envelope **MUST** enforce explicit structural discrimination:

| Field | Partial-Scope Normative Requirement |
| --- | --- |
| `is_canonical_memory_version` | **MUST** be `false` (explicit boolean discriminator). |
| `projection_id` | **MUST** be a distinct Scope-specific projection identifier; **MUST NOT** equal or embed the canonical `MemoryVersion` ID. |
| `projection_digest` | **MUST** be recomputed deterministically over the filtered `claim_revision_refs` subset and its derived projections; **MUST NOT** equal or leak the canonical `content_digest`. |
| `canonical_memory_version_id` / `content_digest` | **MUST** be omitted/suppressed for partial-Scope readers. |

## 5. Falsifiable Acceptance Gates and Negative Test Vectors

**Gate Status:** `CONTRACT_FROZEN / IMPLEMENTATION_PENDING`

- **`SP-NEG-06` — Domain-isolated PermissionEpoch resync timeout:** Inject a revocation-stream gap for `(domain_A, issuer_1)` while keeping `(domain_B, issuer_2)` healthy. Verify that resync halts within the 5-second monotonic deadline and at most 3 attempts (backoff capped at 1s), returns `PERMISSION_EPOCH_RESYNC_FAILED` for `domain_A` and for any multi-domain operation requiring `domain_A + domain_B`, while single-domain operations on `domain_B` continue succeeding (`I-12, I-13, I-15`).
- **`SP-NEG-07` — Partial-Scope cache confusion and canonical digest-leak rejection:** Issue a full-Scope read followed by a partial-Scope read for the same underlying `MemoryVersion` (and cross-principal / cross-`permission_epoch` / cross-`forget_fence_cursor` reads). Verify zero cache hit across mismatched 6-tuple keys, `is_canonical_memory_version == false`, recomputed derived `entity_refs`/`relation_refs`/`source_refs`/`provenance_refs` matching only authorized `claim_revision_refs`, and zero presence of canonical `MemoryVersion` ID or canonical `content_digest` in wire payloads (`I-04, I-14, I-17, I-22`).
