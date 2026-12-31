---
document_metadata:
  domain: "memory-brain"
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
        - "Issue #3440 (SR18-02): Index watermark contiguity (no-gap-skipping), E/F/G consumer conformance matrix, and RYW vs ForgetFence contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3440 (SR18-02); runtime conformance remains OPEN/Unverified."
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
    canonical_status: "Candidate"
    canonical_scope: "Downstream index watermark contiguity (no-gap-skipping), E/F/G consumer conformance matrix, and Read-Your-Writes vs ForgetFence fail-closed arbitration"
    canonical_scope_id: "memory-brain/index-watermark-contiguity-consumer-conformance"
    canonical_scope_keywords:
      - "memory-brain"
      - "index-watermark"
      - "no-gap-skipping"
      - "ryw-forget-fence"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/03-memory-brain/index-watermark-contiguity-and-consumer-conformance-contract.md"
    zh-CN: "docs/zh-CN/03-memory-brain/index-watermark-contiguity-and-consumer-conformance-contract.md"
  steward: "Architecture Governance"
---

# Index Watermark Contiguity, Consumer Conformance Matrix, and RYW ForgetFence Contract (`SR18-02`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3440` / `SR18-02`)
> **Authority & Boundaries**: Subordinate to the sole authoritative four-axis `IndexWatermark` and verification state-machine SSOT in `10-storage-consistency/authoritative-four-axis-watermark-and-version-fence-contract.md` (`#3222`) and active `05-memory-runtime/` contracts (`05-memory-runtime/retrieval-engine.md`, `05-memory-runtime/fence-aware-retrieval-and-cache-convergence-contract.md`, `05-memory-runtime/phase-3.5-forget-suppression-and-cursor-consumption.md`); complements `03-memory-brain/commit-cursor-semantics.md` (deferred Stage-2 back-link for zero file collision) while preserving its §2/§3/§4/§6/§7/§8 ownership and typed-cursor invariants, and aligns directly with `03-memory-brain/canonical-delta-api-and-snapshot-replay-contract.md` (`#3411` / `SR17-02`, Canonical Delta API, `SnapshotBootstrapHandshake`, operational `watermark_health` sub-status, and read-mode contract), `03-memory-brain/commit-cursor-contiguity-and-consumer-conformance-contract.md` (`#3737` / `SR24-01`, commit cursor allocation and E/F/G staging conformance), and `01-system-architecture/forget-fence-and-completion-contract.md` for scoped `ForgetFenceCursor` lineage semantics, with zero overlap against `#3374` (global ForgetFence propagation) and `#3254`. Strictly binds to canonical invariants `I-01`, `I-13`, `I-16`, `I-20`, `I-23`/`I-24`, and `GOV-DOC-001`/`GOV-DOC-002`; does **not** introduce `traceability-invariant`.

## 1. Partition Watermark State Machine (`IndexWatermark`) and Ownership

Consistent with `10-storage-consistency/authoritative-four-axis-watermark-and-version-fence-contract.md` (`#3222`, sole SSOT for the four-axis `IndexWatermark` `(applied_through, applied_fence_cursor, permission_epoch, applied_lifecycle_cursor)` + local derived metadata `index_generation`, `schema_version`, `has_gap` and verification FSM `UnverifiedReported -> AuthorityVerified | GapBlocked | FenceRejected | FailClosedUnavailable`), `05-memory-runtime/` active contracts, and `03-memory-brain/commit-cursor-semantics.md` §2, §6, and §8, **`Owner F` (Memory Runtime) maintains local per-partition `IndexWatermark` projection state** while consuming Owner D/I authoritative axes (`Owner E` supplies source/outbox progress separately without owning `IndexWatermark`, and `Owner G` consumes `Owner F`'s verified `IndexWatermark` while maintaining `ContextVersion` and durable projection checkpoints). This document does **not** define a forked `IndexWatermark` schema or verification FSM.

Keyed strictly by `(scope_key, index_channel_id, partition_id)` (where `index_channel_id` maps 1:1 to `index_id` and `highest_contiguous_cursor` is the SSOT four-axis `IndexWatermark.applied_through: CanonicalCommitCursor` within one exact `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` partition), `Owner F` MUST preserve all four SSOT axes (`#3222` §1) together with the following gap-tracking operational fields:
- **`highest_contiguous_cursor`** (`applied_through: CanonicalCommitCursor`): Highest contiguously applied commit cursor with zero missing predecessors; this is the **sole authoritative visible watermark** (`I-01`). Advancing by `max(applied_cursor)` or comparing cursors across distinct partitions is strictly forbidden.
- **`highest_observed_applied_cursor`**: Highest out-of-order applied `CanonicalCommitCursor` within the same partition; diagnostic and gap-tracking only, NEVER exposed as a safe read watermark.
- **`coverage_version` & `schema_version`**: Established `IndexWatermark` metadata identifying the index coverage generation and schema version for which `highest_contiguous_cursor` is valid.
- **`in_flight_gaps`**: Ordered list of `{ gap_start_seq, gap_end_seq, opened_at_ms, gap_state }`, where `gap_state` is one of `OPEN | RESOLVED_APPLIED | RESOLVED_COMMITTED_NO_OP | TIMED_OUT`.
- **`max_gap_wait_ms`**: Finite positive wait budget before an unresolved `OPEN` gap transitions the partition to `STALLED_GAP`.
- **`acknowledged_forget_fences`**: Map of durably applied and acknowledged typed `ForgetFenceCursor` entries on this partition, keyed strictly by fence lineage `(fence_scope_key, forget_operation_id, target_set_digest)` with entry value `{ fence_scope_key, forget_operation_id, fence_generation, target_set_digest, acknowledged_at_ms }` (`03-memory-brain/commit-cursor-semantics.md` §2/§7 and `01-system-architecture/forget-fence-and-completion-contract.md`; `I-20`). A single scalar `forget_fence_cursor` field MUST NOT be used when multiple active fences can concurrently target the same partition. Each lineage advances independently with strictly non-decreasing `fence_generation` within the exact same `fence_scope_key`; acknowledging one lineage MUST NEVER overwrite, evict, or regress any sibling active lineage, and `ForgetFenceCursor` MUST NEVER be derived from or numerically equated to `CanonicalCommitCursor`, `IndexWatermark`, or `PermissionEpoch`.
- **`watermark_health`** (subordinate consumer-local operational gap-healing sub-status aligned with `SR17-02` §4 & `SR24-01` §4; never replacing the `#3222` §5.1 verification FSM): `HEALTHY | LAGGING | GAP_HEALING | STALLED_GAP | REBUILDING` (`GAP_HEALING`/`STALLED_GAP`/`REBUILDING` map to `has_gap == true` / `GapBlocked` in `#3222` §5.1 and MUST NOT admit `AuthorityVerified` production reads; `DEGRADED_STALE` remains strictly an orthogonal read-response `freshness_status`).

## 2. Strict No-Gap-Skipping Rule and Committed `NO_OP` Coverage Semantics

Consumers MUST NEVER advance `highest_contiguous_cursor` across an unresolved gap on timeout. Consistent with `03-memory-brain/commit-cursor-semantics.md` §3, §4, and §6:
- **Rejected, aborted, or rolled-back canonical transactions NEVER receive a committed `CanonicalCommitCursor` and NEVER produce a sequence gap.**
- An observed gap `[gap_start_seq, gap_end_seq]` within `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` ALWAYS represents unaccounted-for **committed** canonical transaction(s), never a skipped aborted transaction.
- **`ABORTED` tombstones MUST NOT be emitted or accepted to fill or close an `IndexWatermark` gap.** Any `ABORTED`-typed tombstone or credential purporting to skip an aborted transaction MUST be rejected fail-closed.

A gap `[gap_start_seq, gap_end_seq]` within `(scope_key, index_channel_id, partition_id)` may close ONLY via two legal paths:
1. Receiving and idempotently applying the missing committed event(s) (`RESOLVED_APPLIED`), or
2. Receiving an explicit `Owner D`-signed **`committed NO_OP` coverage credential** (`RESOLVED_COMMITTED_NO_OP`) bound to the exact `consumer_id`, `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` partition, and committed sequence range `[gap_start_seq, gap_end_seq]`. This credential strictly attests that the covered **already-committed** canonical transaction(s) produced zero relevant index mutations for this exact `consumer_id` and partition (`commit-cursor-semantics.md` §6). Unsigned, cross-partition, cross-consumer (mismatched `consumer_id`), `ABORTED`-typed, or unverifiable credentials MUST be rejected fail-closed.

If `opened_at_ms + max_gap_wait_ms` expires without either legal closure path, `watermark_health` MUST transition to `STALLED_GAP` (freezing `highest_contiguous_cursor`) and trigger full or range `REBUILDING` from a consistent canonical snapshot cursor plus exclusive replay.

### 2.1 `Owner D`-Signed `CommittedNoOpCoverageCredential` Verification Contract

Every `committed NO_OP` coverage credential accepted to close a gap MUST satisfy the following normative schema, byte-level framing, `TrustedKey` lifecycle, and fail-closed verification rules:
- **Canonical Signed Payload**: `{ schema_version: "sr18-02.committed_noop_credential.v1", issuer_id, key_id, consumer_id, authority_identity, epoch_or_incarnation, tenant_id, shard_id, gap_start_seq, gap_end_seq, issued_at_ms, signature_alg: "Ed25519", signature }`, where `gap_start_seq <= gap_end_seq`, `gap_start_seq` / `gap_end_seq` / `issued_at_ms` are unsigned 64-bit integers (`0 <= v <= 2^64 - 1`, `issued_at_ms > 0`), `issuer_id` MUST match the authoritative `Owner D` identity for `partition.authority_identity`, and `signature` is a 64-byte raw `Ed25519` signature encoded in wire/JSON transport as a **128-character lowercase hexadecimal string** (`^[0-9a-f]{128}$`, decoded strictly to 64 bytes; uppercase, `0x` prefix, base64, or non-64-byte lengths MUST be rejected).
- **Canonical Signed-Byte Representation**: Domain-separated prefix `b"AMBA-SR18-02-COMMITTED-NOOP-V1\x00"` (31 bytes) followed immediately by the ordered concatenation of all 12 non-signature fields:
  1. Every string field (`schema_version`, `issuer_id`, `key_id`, `consumer_id`, `authority_identity`, `epoch_or_incarnation`, `tenant_id`, `shard_id`, `signature_alg`) MUST be non-empty, ASCII-control-free, Unicode **NFC-normalized** UTF-8, encoded as a **big-endian `uint32` byte-length prefix** (`>I`, 4 bytes) followed by exact UTF-8 bytes.
  2. Every integer field (`gap_start_seq`, `gap_end_seq`, `issued_at_ms`) MUST be encoded without length prefix as an **8-byte big-endian unsigned `uint64`** (`>Q`).
  3. **Golden Positive Interoperability Vector (`Ed25519`)**: For `(schema_version="sr18-02.committed_noop_credential.v1", issuer_id="owner-d-authority-01", key_id="key-2026-12-11-active", consumer_id="owner-f-index-main", authority_identity="auth-01", epoch_or_incarnation="epoch-07", tenant_id="tenant-alpha", shard_id="shard-00", gap_start_seq=101, gap_end_seq=101, issued_at_ms=1796970000000, signature_alg="Ed25519")` with raw Ed25519 public key `be7bd6d4018af91c23ddac699312b91c50b603232034b0efcf11e64e709c1472`, the canonical preimage is `228` bytes with `SHA-256 = 365245b274627bfe110a1dee18b3d75afe2211a80a13ae4aa9154a4cad5f53f8` and valid `signature = f95d3b92a4c8a1b54413f4cfefb3d0b1c7880f7367e6c71ba02fd86863e13db4b3fd3d823b466f5c524d5838a1cf42bc9040633c0a6e2ed5283676690628940f` (MUST verify `PASS`).
- **Trusted Verification-Key Authority & `TrustedKey` Lifecycle**: `Owner F` and any verifying consumer MUST resolve `(issuer_id, key_id)` exclusively from the authoritative `Owner I` / `Owner D` key-trust registry (`09-security-governance/threat-model-and-adversarial-test-plan.md` §3, `09-security-governance/audit-and-exception-governance.md` §2; never from an unauthenticated inline public key). Acceptance is bound strictly to `TrustedKey.state`:
  - **Accepted states**: `ACTIVE` or `GRACE` (within the finite rotation grace window) **only if** `not_before <= verify_now_ms <= not_after` and `not_before <= issued_at_ms <= not_after`.
  - **Rejected states**: `REVOKED` (immediate reject regardless of timestamps), `RETIRED` (rejected for all live/unapplied credentials), `UNKNOWN`, wrong-`issuer_id`, or any key outside `[not_before, not_after]` (not-yet-valid `verify_now_ms < not_before` or expired `verify_now_ms > not_after`).
- **Fail-Closed Verification Failure Behavior**: Missing fields, `ABORTED` markers, malformed/non-NFC/non-lowercase-128-hex `signature`, wrong `issuer_id`, `UNKNOWN` / `REVOKED` / `RETIRED` / not-yet-valid / expired `key_id`, `Ed25519` signature mismatch, payload-tampered fields, cross-partition tuple mismatch, or mismatched `consumer_id` MUST be rejected fail-closed with `REJECTED_INVALID_NOOP_CREDENTIAL`, leaving `highest_contiguous_cursor` unchanged and keeping the gap `OPEN` (or transitioning to `STALLED_GAP` on timeout).

## 3. E / F / G Downstream Consumer Conformance Matrix

| Obligation | Normative Requirement across `Owner E` (Producer/Outbox), `Owner F` (`IndexWatermark` Authority), and `Owner G` (Projection/Context Consumer) |
|---|---|
| Durable Checkpoint | Atomically commit local state/index/projection delta together with its durable cursor checkpoint (`Owner F` commits `IndexWatermark` and `acknowledged_forget_fences`; `Owner E`/`Owner G` commit their respective outbox/projection checkpoints) |
| Monotonicity (`I-01`) | `highest_contiguous_cursor` (and each consumer's persisted contiguous cursor) MUST be strictly non-decreasing across restarts within each partition |
| Idempotent Replay (`I-16`) | Replaying duplicate or crash-recovered batches yields byte-identical index/projection state, `acknowledged_forget_fences`, and contiguous cursor |
| Forget Priority (`I-20`) | Forget events MUST be applied with priority across every applicable `(fence_scope_key, forget_operation_id, target_set_digest)` lineage without overwriting sibling lineages, and no active lineage in `acknowledged_forget_fences` may lag behind visible reads or downstream exposures |
| Scope Isolation (`I-13`) | Consumers MUST NEVER share `in_flight_gaps`, merge watermarks, compare `fence_generation` across scopes, or reuse cursors across distinct `scope_key` values or partitions |

## 4. Read-Your-Writes (RYW) and Fail-Closed Multi-Lineage Typed ForgetFence Arbitration

Read requests may supply `min_required_commit_cursor` (partition-scoped `CanonicalCommitCursor`) and `ryw_mode` (`STRICT_RYW` [unified with `SR17-02` `STRICT_CONSISTENT`] `| BOUNDED_WAIT_OR_STALE_FLAG` [unified with `SR17-02` `BOUNDED_STALE_ALLOWED`]):
- **Unconditional Multi-Lineage Typed ForgetFence Hard Reject (`I-20`)**: `ForgetFenceCursor` is compared strictly within identical `(fence_scope_key, forget_operation_id, target_set_digest)` lineage per `03-memory-brain/commit-cursor-semantics.md` §2/§7 and `01-system-architecture/forget-fence-and-completion-contract.md`. Let `active_forget_fences` be the authoritative set of all active `ForgetFenceCursor` lineages from `Owner D` applicable to the target partition/scope. Typed ForgetFence parity holds **if and only if** `active_forget_fences` is authoritatively verifiable AND **for every** `active_fence` in `active_forget_fences`, `partition.acknowledged_forget_fences` contains an entry `ack` keyed by the exact `(active_fence.fence_scope_key, active_fence.forget_operation_id, active_fence.target_set_digest)` with matching `ack.fence_scope_key == active_fence.fence_scope_key`, `ack.forget_operation_id == active_fence.forget_operation_id`, `ack.target_set_digest == active_fence.target_set_digest`, and `ack.fence_generation >= active_fence.fence_generation`. Regardless of `ryw_mode`, whenever `active_forget_fences` is unverifiable or **any** active lineage is missing, has a mismatched or incomparable `(fence_scope_key, forget_operation_id, target_set_digest)`, or satisfies `ack.fence_generation < active_fence.fence_generation`, the partition read MUST fail closed immediately with `REJECTED_FORGET_FENCE`. Acknowledging one active lineage MUST NEVER satisfy, overwrite, or mask a missing or lagging sibling lineage, and downgrading to `freshness_status = DEGRADED_STALE` (or informal `STALE_FLAG`) to serve stale results is strictly prohibited.
- **RYW Wait/Degrade Semantics (ONLY when full multi-lineage typed ForgetFence parity holds; unified with `SR17-02` §4)**:
  - `STRICT_RYW` (`STRICT_CONSISTENT`): Waits (or executes bounded `RETRIEVAL_READ_THROUGH` with `DELETE`/`TOMBSTONE`/`POLICY_REVOKE` masking) up to the request deadline for `highest_contiguous_cursor >= min_required_commit_cursor` (within the exact same partition); if unmet at deadline, MUST fail closed with `INDEX_STALE_RETRYABLE` (never stale data).
  - `BOUNDED_WAIT_OR_STALE_FLAG` (`BOUNDED_STALE_ALLOWED`): Waits up to the bounded wait budget; if unmet on expiry AND full multi-lineage typed ForgetFence parity holds, may return results explicitly tagged `freshness_status = DEGRADED_STALE` (canonical tag; supersedes informal `STALE_FLAG`), `served_cursor = highest_contiguous_cursor` (`applied_through`), and `lag_commits`; a lagging index MUST NOT masquerade as `FRESH`.

## 5. Falsifiable Acceptance Gates (`GATE-SR-WMK-01`..`06`)

1. **`GATE-SR-WMK-01`**: Injecting out-of-order `seq=102, 103` while delaying `seq=101` keeps `highest_contiguous_cursor == 100` and records `in_flight_gaps = [{ gap_start_seq: 101, gap_end_seq: 101, gap_state: OPEN }]`.
2. **`GATE-SR-WMK-02`**: Letting `seq=101` exceed `max_gap_wait_ms` transitions to `STALLED_GAP` without advancing past `100`; the §2.1 golden `Ed25519` vector verifies `PASS` under an `ACTIVE` (or in-window `GRACE`) key, while injecting an `ABORTED` tombstone, unsigned credential, non-canonical encoding/hex, forged `Ed25519` signature, payload-tampered credential, wrong `issuer_id`, `UNKNOWN`/`REVOKED`/`RETIRED`/expired/not-yet-valid (`< not_before`) `key_id`, cross-partition tuple mismatch, or mismatched-`consumer_id` credential for `seq=101` is rejected fail-closed (`REJECTED_INVALID_NOOP_CREDENTIAL`) 100% of the time with `highest_contiguous_cursor == 100`, and advancement occurs ONLY after a verified `Owner D` `committed NO_OP` coverage credential bound to the exact `consumer_id` and partition (`RESOLVED_COMMITTED_NO_OP`) or snapshot+replay `REBUILDING` completes.
3. **`GATE-SR-WMK-03`**: Replaying a batch `3x` across crash restarts yields byte-identical index/projection state, `acknowledged_forget_fences`, and `highest_contiguous_cursor` (`I-16`).
4. **`GATE-SR-WMK-04`**: With two concurrent active fence lineages `L1 = (scope_A, op_1, gen=2, digest_1)` and `L2 = (scope_A, op_2, gen=1, digest_2)` on the same partition, acknowledging only `L2` (or lagging `L1` at `gen=1`) causes both `STRICT_RYW` and `BOUNDED_WAIT_OR_STALE_FLAG` to return `REJECTED_FORGET_FENCE` 100% of the time; acknowledging `L1` at `gen=2` preserves `L2` without overwrite and unlocks reads ONLY when every active lineage satisfies exact `(fence_scope_key, forget_operation_id, target_set_digest)` parity; attempting a `fence_generation` regression on `L1` or supplying a mismatched `fence_scope_key`, `forget_operation_id`, or `target_set_digest` on the stored `ack` is rejected fail-closed 100% of the time.
5. **`GATE-SR-WMK-05`**: Stalling one `scope_key` in `STALLED_GAP` causes zero watermark stall on all other `scope_key` partitions (`I-13`).
6. **`GATE-SR-WMK-06`**: `docs/en/` and `docs/zh-CN/` mirrors achieve 100% semantic, RFC2119, field, and gate-ID parity with the canonical root contract (`I-23`/`I-24`, `GOV-DOC-001`/`GOV-DOC-002`).
