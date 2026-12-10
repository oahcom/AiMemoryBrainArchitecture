---
document_metadata:
  domain: "agent-integration"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3725 (PG7-02): ContextPublicationContract, S3NotificationAndCoolingContract, and OD03CacheEconomicsContract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3725 (PG7-02); runtime conformance remains OPEN/Unverified."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Canonical"
    canonical_scope: "CAS-guarded context_version publication with JCS SnapshotEquivalenceDigest, UAX #15 NFC S3 dedup canonicalization, and provider-agnostic OD-03 cache economics"
    canonical_scope_id: "agent-integration/context-staging-atomic-publication-cache-economics"
    canonical_scope_keywords:
      - "context-staging"
      - "atomic-publication"
      - "s3-dedup"
      - "od-03"
      - "pg7-02"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/07-agent-integration/context-staging-atomic-publication-and-cache-economics-contract.md"
    zh-CN: "docs/zh-CN/07-agent-integration/context-staging-atomic-publication-and-cache-economics-contract.md"
  steward: "Owner C (Primary: Agent Integration), Owner G, Owner D, Owner F"
---

# Context Staging Atomic `context_version` Publication, S3 Notification Dedup Canonicalization, and `OD-03` Cache Economics Contract (`PG7-02`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3725` / `PG7-02`)
> **Authority & Boundaries**: Complements `07-agent-integration/context-staging-and-cache-policy.md`, `07-agent-integration/delivery-replay-and-currentness.md`, and `13-engineering-decisions/architecture-freeze-v3-contract.md` (`OD-03`, `#2184`) via deferred Stage-2 back-links. Zero-overlap delegation: `PG3 #3400` (prefix stability & general cache isolation), `PG5 #3476` (provider Prompt Cache invalidation propagation & base cooling). Strictly binds to `I-07`, `I-08`, `I-09`, `I-17`, `I-19`, `I-20`, `I-22`, `I-23`, `I-24`; does **not** introduce `I-25`.

## 1. `ContextPublicationContract` (`I-09`, `I-20`)

- **Optimistic CAS Publication**: Every publication MUST pass `(expected_prior_context_version, writer_lease_epoch)` CAS verification to eliminate concurrent overwrite races.
- **Pre-Publish Ordering & `SnapshotEquivalenceDigest`**: `build_context` strictly verifies `tier asc -> priority desc -> entry_id asc` (rejecting any out-of-order staging). `SnapshotEquivalenceDigest` computes RFC 8785 JCS SHA-256 over semantic payload while excluding metadata timestamp/diagnostic jitter.
- **Atomic Owner D `ForgetFence` Freshness Check** (verbatim parity with `PG7-01`): `forget_fence_currentness_proof_ref`, `forget_fence_currentness_proof_digest`, `forget_fence_namespace_ref`, `target_set_digest`, `forget_fence_generation_high_water`; failure strictly blocks `context_version` advancement.

## 2. `S3NotificationAndCoolingContract` & `OD03CacheEconomicsContract` (`I-08`, `I-20`, `I-22`)

- **S3 Dedup Canonicalization**: `UAX #15 NFC -> Unicode casefold -> trim -> UTF-16 code-unit ascending sort on tags`; empty tag sets carry `tags_empty_sentinel: true`; JCS serialization yields SHA-256 `dedup_key_digest`.
- **5 Retrieval Result Classes & Security Iron Law**: Enumerates `HIT_NEW_CONTENT`, `HIT_EQUIVALENT_DIGEST`, `EMPTY_RESULT`, `DEGRADED_PARTIAL`, `ERROR_FAIL_CLOSED` with explicit cooling timer effects. Cooling MUST NEVER suppress explicit user retrieval or any `ForgetFence` / permission-revocation invalidation (`I-08`/`I-20`).
- **Provider-Agnostic `OD-03` Formula**: `C/B = H * r + (1 - H) * w + S_amortized / B` where `H = H_token(W)` is rolling token-weighted hit rate, `r` hit cost factor, `w` write cost factor, `S_amortized` amortized storage cost. Security/forget invalidations are recorded in `security_invalidation_excluded_tokens` and excluded from economic penalties. Schmitt-trigger hysteresis thresholds (`enable_threshold`, `disable_threshold`, `min_dwell_window_seconds`) are `[TO_VALIDATE]` (`I-22`, pre-closure gate for `#2184`).

## 3. Falsifiable Acceptance Gates (`GATE-PG7-02-01`..`06`)

- `GATE-PG7-02-01`: Concurrent CAS and stale `writer_lease_epoch` conflicts reject stale writers with zero ghost overwrites.
- `GATE-PG7-02-02`: `build_context` ordering violations reject publication; pure metadata jitter preserves identical JCS `SnapshotEquivalenceDigest`.
- `GATE-PG7-02-03`: Verbatim `PG7-01` `ForgetFence` freshness fields block publication whenever stale.
- `GATE-PG7-02-04`: S3 dedup canonicalization passes NFC, casefold, tag reordering, and empty `tags_empty_sentinel: true` vectors.
- `GATE-PG7-02-05`: Explicit user retrieval and `ForgetFence` invalidations pass 100% through active cooling windows.
- `GATE-PG7-02-06`: `OD-03` cost accounting excludes `security_invalidation_excluded_tokens` and passes `I-23`/`I-24` bilingual parity.
