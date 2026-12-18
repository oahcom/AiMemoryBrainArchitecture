---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: "docs/en/09-security-governance/audit-and-exception-governance.md"
    zh-CN: "docs/zh-CN/09-security-governance/audit-and-exception-governance.md"
---

# Audit and Exception Governance

- **Scope & Non-Claims**: Candidate specification (`PROPOSED` / `Draft`) for `#3146` (umbrella `#1872`; cross-refs `#2915`, `#3101`, `#3064`; referenced by `security-and-identity-overview.md` §8, `global-forget-target-inventory-and-completion-evidence.md` §11, `forget-retention-backup-and-erasure-policy.md`). Governs tamper-evident audit evidence, key lifecycle, and `PolicyException` risk acceptance; does **not** claim Owner approval, canonical ratification, or deployed `crates/**` enforcement.

## 1. Tamper-Evident Audit Ledger Contract

All security-critical decisions—authorization grants/denials, privileged long-term memory writes (`TM-01`), `PermissionEpoch` transitions (`DG-OPEN-01`), reinstatement rejections (`DG-OPEN-02`), Forget evaluations, key rotations/revocations, and `PolicyException` lifecycle events—MUST emit append-only structured records:

| Field | Normative Requirement |
|---|---|
| `event_id`, `recorded_at_utc` | Monotonic/unique ID and UTC timestamp |
| `actor_ref`, `scope_ref` | Typed `ActorRef` / `ScopeRef` (raw unvalidated strings forbidden) |
| `permission_epoch` / `fence_generation` | Disjoint typed namespaces; MUST NOT be compared or substituted across domains |
| `decision`, `reason_code` | Explicit outcome (`ALLOW` \| `DENY` \| `UNKNOWN` \| `POLICY_EXCEPTION`) and machine-readable reason |
| `canonical_digest`, `record_signature` | `canonical_digest = SHA-256(JCS(record_payload))` over **RFC 8785 JCS (UTF-16 code-unit sorted)** `record_payload` (exact §1 fields excluding `canonical_digest` and `record_signature`); `record_signature = Sign(signer_key, JCS({canonical_digest, sequence_number, previous_record_digest, signer_key_id, signer_key_version}))` |
| `sequence_number`, `previous_record_digest` | Strictly contiguous per-ledger sequence integer and SHA-256 hash-chain link to the immediately preceding record's `canonical_digest` (fixed genesis sentinel at sequence `0`) |
| `signer_key_id`, `signer_key_version` | Bound to an `ACTIVE` Phase 1 `TrustedKey` at signing time (`threat-model-and-adversarial-test-plan.md` §3); historical audit verification accepts normally `RETIRED` keys solely under §1.1 |
| `pii_redaction_invariant` | Zero raw forgotten memory plaintext, credentials, or unredacted user secrets |

### 1.1 Ledger Continuity and Independent Anti-Rollback Checkpoints

- **Hash-Chain Continuity & Independent Monotonic Witness Checkpoints**: Every record MUST bind `(sequence_number, previous_record_digest)` into a contiguous hash chain (or equivalent Merkle append-only log). Signed checkpoints MUST bind `checkpoint_payload = {checkpoint_seq, covered_ledger_sequence, ledger_root_digest, signed_at_utc, signer_key_id, signer_key_version}` (where `covered_ledger_sequence` is the highest ledger-record `sequence_number` covered by `ledger_root_digest`, monotonically non-decreasing with `checkpoint_seq`) with `checkpoint_signature = Sign(signer_key, JCS(checkpoint_payload))` using RFC 8785 JCS and an `ACTIVE` Phase 1 `TrustedKey` (verified against `algorithm_allowlist`, `key_version`, and `revocation_status` per `threat-model-and-adversarial-test-plan.md` §3), anchored synchronously at an independent Witness outside the primary mutable audit store (e.g., WORM/external witness) so every committed ledger head is Witness-anchored (`covered_ledger_sequence >= sequence_number`) with no uncheckpointed mutable suffix. The independent Witness MUST persist a strictly monotonic highest `checkpoint_seq` and reject any non-monotonic update, `covered_ledger_sequence` regression, or equivocation (same `checkpoint_seq` with a different `ledger_root_digest` or `covered_ledger_sequence`).
- **Fail-Closed Continuity & Anti-Rollback Verification**: Audit verifiers MUST verify every record's `canonical_digest` and `record_signature` against the Phase 1 `TrustedKey` registry (`algorithm_allowlist`, `key_version`, and `revocation_status` per `threat-model-and-adversarial-test-plan.md` §3), query the independent Witness for the latest trusted checkpoint, and distinguish normal rotation retirement (`RETIRED`, non-compromised) from security revocation (`REVOKED`): key retirement MUST anchor an authenticated, anti-rollback-protected pre-retirement Witness checkpoint recording both `retired_at_checkpoint_seq` and `retired_at_ledger_sequence = covered_ledger_sequence` at `retired_at <= not_after`, and a `RETIRED` key remains valid solely for verifying (a) historical audit records whose `recorded_at_utc` falls within `[not_before, retired_at)` and whose `sequence_number <= retired_at_ledger_sequence` is independently proven included in that pre-retirement Witness checkpoint (or an earlier Witness checkpoint with `checkpoint_seq <= retired_at_checkpoint_seq` at/before `retired_at`) and (b) historical Witness checkpoints whose `signed_at_utc` falls within `[not_before, retired_at)` and whose `checkpoint_seq <= retired_at_checkpoint_seq` (with `covered_ledger_sequence <= retired_at_ledger_sequence`) in the contiguous Witness chain, while any `RETIRED`-key signature on a post-cutover record (`sequence_number > retired_at_ledger_sequence`, including backdated `recorded_at_utc <= retired_at` inserted into a later checkpoint), on a post-cutover checkpoint (`checkpoint_seq > retired_at_checkpoint_seq`, including backdated `signed_at_utc <= retired_at`), outside `[not_before, retired_at)`, or used for new signing MUST be rejected. Verifiers MUST reject sequence gaps, record deletion, truncation, reordering, equivocation/forking, invalid `record_signature` or `checkpoint_signature`, unknown/`REVOKED` record or checkpoint signer, out-of-window or post-cutover `RETIRED` signer, older valid-signature checkpoint replay, or root mismatch fail-closed (`DENY_AUDIT_CONTINUITY_VIOLATION`).

### 1.2 Audit Ledger Write Unavailability (Fail-Closed Contract)

- **Pre-Commit Durability Gate (`AUDIT_UNAVAILABLE`)**: Every protected-state `ALLOW` decision, privileged long-term memory write (`TM-01`), `PermissionEpoch` transition (`DG-OPEN-01`), normal key rotation (`ACTIVE`/`GRACE`/`RETIRED`), Forget completion claim, and `PolicyException` approval or activation MUST durably persist its signed audit record to the append-only ledger and synchronously advance the independent Witness checkpoint (`covered_ledger_sequence >= sequence_number`) before committing state or returning success. If the audit ledger or independent Witness is unavailable, unwritable, or fails durability verification, the operation MUST abort fail-closed with `AUDIT_UNAVAILABLE` and MUST NOT commit un-audited or un-anchored state or silently degrade to best-effort/in-memory-only logging.
- **Strict `DENY` & Emergency Revocation Preservation**: Audit ledger write unavailability MUST NEVER convert a `DENY` (or `UNKNOWN` / `Reopened`) decision into `ALLOW` (or `Confirmed` / `Completed`), and MUST NOT block emergency security revocation (`REVOKED`). Enforcement MUST keep the `DENY` outcome intact, and for emergency `REVOKED` MUST immediately persist a monotonic revocation tombstone in the independent durable `TrustedKey` security-control authority (immediately enforcing `DENY_KEY_REVOKED` on subsequent verifications, never restoring `ACTIVE` upon audit recovery) and queue the immutable signed revocation audit record for reconciliation, while signaling `AUDIT_UNAVAILABLE` fail-closed.
- **Bounded Retry & Idempotency Boundary**: Transient audit-write failures MAY execute a bounded retry budget keyed by immutable `(event_id, canonical_digest)` so idempotent retries neither mutate the signed payload/timestamp nor produce duplicate logical ledger entries. Once the bounded retry budget is exhausted, the caller MUST fail closed with `AUDIT_UNAVAILABLE`.

## 2. `PolicyException` Audit Extension and Fail-Closed Lifecycle

Normative baseline fields (exact operation/`TargetId`/`ScopeRef`/residual data class, unmet requirement & impossibility, rationale/legal basis & risk assessment, class-specific approval matrix, validity/revocation bounds, compensating controls, and `risk_owner`/`user_disclosure`) are defined once in `global-forget-target-inventory-and-completion-evidence.md` §11 and inherited verbatim without duplication. This specification adds the audit-ledger cryptographic bindings and fail-closed lifecycle rules:

- **Audit-Ledger Extensions**: Every `PolicyException` record binds an immutable `exception_id`, a cryptographically signed audit record, and an RFC 8785 JCS `audit_evidence_digest` linked to the append-only audit ledger (§1). Wildcard targets are forbidden; missing or malformed §11/audit fields invalidate the exception fail-closed and force `Reopened`.
- **Separation of Duties & Finite Bounds**: `requester != independent_reviewer`; Owner I alone MUST NOT accept legal/privacy risk. Every exception requires `effective_time` (`issued_at`) and finite `hard_expiry` (`expires_at > issued_at`); perpetual or unbounded exceptions MUST NOT be approved.
- **Minimal State Machine & Atomic Reopen (`I-FGT-10`)**: `Requested -> Approved -> Active -> (Resolved | Expired | Revoked)`. At `now_utc >= expires_at` or `Revoked`, `CompletedWithPolicyException` MUST atomically transition to `Reopened` (`Pending` / `Unknown`), requiring technical confirmation or a freshly approved, audited exception.
- **Strict Non-Equivalence & Mutual Exclusivity**: `PolicyException` MUST NOT map to technical `Confirmed` or `PhysicallyErased`. `PhysicalErasureComplete` and `ApprovedRetentionException` are strictly mutually exclusive (`XOR`); `ApprovedRetentionException` contributes only to `CompletedWithPolicyException`. Immutable/WORM backups stay `BackupPending` or approved `PolicyException` until verified expiry/crypto-erasure; offline/`UNKNOWN`/`UNSUPPORTED` H adapter ACKs stay `Unknown` until independent approval and compensating controls are registered.

## 3. Key Lifecycle and Break-Glass Governance

| Control | Phase 1 (`DECIDED` Boundary) | Phase 2 (`CANDIDATE`) |
|---|---|---|
| Registration & algorithm pinning | Manual/config `TrustedKey` registry (`key_version`, `public_key_material`, `algorithm_allowlist`) | Automated KMS & issuer federation |
| Rotation & grace window | New signing and live protected request authorization use an `ACTIVE` key; prior unrevoked key enters finite registered `GRACE` (restricted strictly to offline historical archive/recovery replay verification per `scope-and-revocation-policy.md` §16–§17, `principal-actor-and-authorization-contract.md` Elements 3–4, and `#3220` A1—requiring all four conditions: (1) verification inside the registered rotation-overlap grace boundary, (2) an authenticated integrity-bound historical operation timestamp, (3) the credential's signed `not_before`/`not_after` interval covering that historical timestamp (within `[not_before, grace_entered_at_utc)`), and (4) an independent Witness pre-GRACE existence proof anchored at `GRACE` entry (`checkpoint_seq <= grace_entered_at_checkpoint_seq`, `sequence_number <= grace_entered_at_ledger_sequence` per §1.1, preventing backdated forging by an unrevoked `GRACE` key)—denied for new signing and live protected requests, with `REVOKED` strictly overriding grace), then `RETIRED` (`retired_at <= not_after` anchored by an authenticated pre-retirement Witness checkpoint recording `retired_at_checkpoint_seq` and `retired_at_ledger_sequence = covered_ledger_sequence`; historical audit verify-only for records at `sequence_number <= retired_at_ledger_sequence` and checkpoints at `checkpoint_seq <= retired_at_checkpoint_seq` within `[not_before, retired_at)` per §1.1, denied for new signing/live credentials); audit event emitted | Zero-downtime multi-region rotation |
| Revocation | `REVOKED` (compromise/emergency, with `revoked_at`, reason) invalidates key immediately regardless of `not_after`; logged to audit ledger | Federated CRL/OCSP distribution |
| Emergency break-glass | Time-boxed (`expires_at`), dual-party approved, post-incident audit within 24h; MUST NOT disable Forget suppression or tenant isolation | Automated break-glass workflow |

## 4. Acceptance Criteria (`NOT RUN`) and Owners

| Check ID | Verification Target | Expected Fail-Closed Outcome | Status |
|---|---|---|---|
| `AUD-EXC-01` | `PolicyException` missing any mandatory field (`expires_at`, `risk_owner`, `compensating_controls`, `independent_reviewer`) | Rejected fail-closed; operation stays `Pending` / `Unknown` | `NOT RUN` |
| `AUD-EXC-02` | Self-approval attempt (`requester == independent_reviewer`) | Rejected (`DENY_SOD_VIOLATION`) | `NOT RUN` |
| `AUD-EXC-03` | `PolicyException` reaches `expires_at` (`I-FGT-10`) | `CompletedWithPolicyException` atomically reopens to `Reopened` | `NOT RUN` |
| `AUD-EXC-04` | Label `ApprovedRetentionException` target as `PhysicalErasureComplete` or unconditional `Completed` | Rejected (`DENY_MUTUALLY_EXCLUSIVE_OUTCOME`) | `NOT RUN` |
| `AUD-EXC-05` | Adapter returns `UNSUPPORTED` or `UNKNOWN` without active `PolicyException` | Target remains `Unknown`; completion blocked | `NOT RUN` |
| `AUD-EXC-06` | Audit record emitted for Forget / revocation / denial | Contains RFC 8785 JCS digest, `signer_key_id`, `key_version`, zero raw forgotten plaintext/secrets | `NOT RUN` |
| `AUD-EXC-07` | Audit ledger unavailable during protected `ALLOW`, privileged write (`TM-01`), or `PolicyException` activation | Operation aborts fail-closed with `AUDIT_UNAVAILABLE` before state commit; bounded retries deduplicate by immutable `(event_id, canonical_digest)` | `NOT RUN` |
| `AUD-EXC-08` | Audit ledger unavailable during a `DENY` decision or an emergency key revocation (`REVOKED`) followed by a verification attempt | `DENY` remains strictly `DENY` (MUST NOT flip to `ALLOW`); emergency `REVOKED` persists its monotonic tombstone in the independent authority, immediately enforces `DENY_KEY_REVOKED` (never restoring `ACTIVE` upon recovery), queues the immutable signed revocation audit record for reconciliation, and surfaces `AUDIT_UNAVAILABLE` fail-closed | `NOT RUN` |
| `AUD-EXC-09` | Audit ledger verification across normal rotation (`ACTIVE -> GRACE -> RETIRED`) vs. tampering (invalid/unknown/`REVOKED`-key signature, post-cutover `RETIRED`-key record with backdated `recorded_at_utc <= retired_at` at `sequence_number > retired_at_ledger_sequence`, or post-cutover `RETIRED`-key checkpoint with backdated `signed_at_utc <= retired_at` at `checkpoint_seq > retired_at_checkpoint_seq`), record deletion, committed-tail/post-checkpoint suffix truncation, reordering, fork, older valid-signature checkpoint replay, or same-`checkpoint_seq` conflicting-root equivocation | Historical records (`sequence_number <= retired_at_ledger_sequence`, `recorded_at_utc` in `[not_before, retired_at)`, proven included in the authenticated pre-retirement Witness checkpoint) and historical checkpoints (`checkpoint_seq <= retired_at_checkpoint_seq`, `covered_ledger_sequence <= retired_at_ledger_sequence`, `signed_at_utc` in `[not_before, retired_at)`) signed by a normally rotated `RETIRED` key pass verification; backdated/post-cutover `RETIRED`-key record or checkpoint signatures, `REVOKED`/unknown/out-of-window or exact-boundary (`>= retired_at` or `>= not_after`) signers, tampering, committed-tail truncation, hash-chain/sequence break, latest-checkpoint anti-replay, or root mismatch are rejected fail-closed (`DENY_AUDIT_CONTINUITY_VIOLATION`) | `NOT RUN` |

**Owners**: Audit & `PolicyException` policy -> Owner I / Architecture Owner (`PROPOSED` / `Draft`); audit signing & key-revocation enforcement -> `CRATES/memory-authorization` (`OPEN`, blocking `MO-2`); legal-hold/retention approvals -> Legal / Privacy Officer & Risk Owner.
