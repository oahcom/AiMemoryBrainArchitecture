---
document_metadata:
  steward: "Architecture Governance"
  domain: security-governance
  role: normative-standard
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
      last_verification_note: "Normative architecture contract; implementation, crash-injection and production conformance have not been demonstrated."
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
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/signed-audit-ledger-witness-checkpoint-and-failclosed-recovery-contract.md"
---

- Source: [Normative source specification](../../../09-security-governance/signed-audit-ledger-witness-checkpoint-and-failclosed-recovery-contract.md)
- Source revision: 26f850a50e1961fb577000d58979370744bb4729


# Signed Append-Only Audit Ledger, Independent Witness Checkpoint & `AUDIT_UNAVAILABLE` Fail-Closed Recovery Contract (SEC17-02)

## 1. Scope, Authority & Zero-Overlap Boundaries
- **Closure**: Stage 1 zero-collision normative contract resolving RFC 9162 Merkle integrity, C2SP
  synchronous Witness cosigning, `AUDIT_UNAVAILABLE` fail-closed recovery, and `I-20` erasure obligations.
- **Owners**: **Owner I** (audit policy), **Owner G** (authoritative Storage/Context state and receipts),
  **Owner D** (Memory Brain).
- **Inherited baseline**: This contract supplements, and MUST NOT weaken,
  `09-security-governance/audit-and-exception-governance.md` §1 (especially L29, L37–49, L64, L85). RFC 8785
  JCS, trusted-key lifecycle, synchronous independent Witness anchoring, zero-uncheckpointed-suffix, and
  fail-closed semantics remain mandatory. `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, and `I-24` are binding.
- **Zero-overlap boundary**: No duplication of `SEC16-06` (#3489) subject export or `SEC15-04` (#3449) TEE
  RATS. This is a documentation-only architecture contract; it does not assert deployed enforcement.

## 2. Signed Entry Encoding, Hashing & Signature Contract
### 2.1 Exact field partition
Every `SignedAuditEntryEnvelope` MUST distinguish the following disjoint field sets:
- **Leaf Canonical Payload**: the complete immutable event payload, including `sequence_number` (1-indexed
  and strictly contiguous), `event_id`, `recorded_at_utc`, `event_class`, `commit_phase`,
  `idempotency_key_hash`, `actor_ref_hash`, `scope_ref_hash`, `permission_epoch` / `fence_generation` where
  applicable, `decision_outcome`, `reason_code`, and `zero_pii_payload_digest`. Typed values and explicit
  null/absence rules MUST be schema-defined. Raw PII, memory plaintext, prompts, embeddings, credentials,
  and raw email addresses MUST NOT appear.
- **Chain/tree binding fields**: `prev_entry_digest_sha256` and `merkle_root_sha256`. These are not members
  of the Leaf Canonical Payload and MUST NOT be serialized into `entry_bytes`. The genesis
  `prev_entry_digest_sha256` is exactly 32 zero bytes (`00` repeated 32 times); each later value equals the
  immediately preceding entry's `leaf_digest_sha256`. `merkle_root_sha256` is the RFC 9162 root for the
  stated tree prefix and is never included in a leaf payload or used to compute its own leaves.
- **Signature fields**: `signer_key_id`, `signer_key_version`, and `signature`. None of these three fields
  enters `entry_bytes` or any Merkle leaf/root calculation. The key ID and
  version are nevertheless cryptographically bound by the signature input below.

### 2.2 Normative deterministic computation order
Implementations MUST perform these steps in order and MUST reject alternate encodings:
1. Validate the schema, field types, timestamp representation, sequence continuity, and the disjoint field
   partition above. Construct the Leaf Canonical Payload only.
2. Serialize that payload as RFC 8785 JSON Canonicalization Scheme (JCS), including its UTF-16 code-unit
   property ordering and RFC-defined number/string rules; the resulting exact octet string is `entry_bytes`.
   This explicitly inherits `audit-and-exception-governance.md` §1 L37–39. No ordinary JSON serializer, map
   iteration order, whitespace variant, or ad-hoc canonicalizer is interchangeable.
3. Compute `leaf_digest_sha256 = SHA-256(0x00 || entry_bytes)`. For the RFC 9162 Merkle tree, compute
   internal nodes as `SHA-256(0x01 || left_hash || right_hash)`; apply RFC 9162 tree-shape rules. Compute
   `merkle_root_sha256` from the ordered leaf digests for the declared tree prefix. Do not feed the root
   back into `entry_bytes`.
4. Resolve an `ACTIVE` Phase-1 `TrustedKey` and its exact `signer_key_id`, `signer_key_version`, algorithm
   allowlist, and revocation status. Construct signature input as RFC 8785 JCS of exactly
   `{leaf_digest_sha256, sequence_number, prev_entry_digest_sha256, signer_key_id, signer_key_version}`;
   sign those bytes. The `signature` value is not part of its own input, `entry_bytes`, or
   `merkle_root_sha256`.
5. Persist the immutable entry, chain binding, signature, and the checkpoint material that covers the entry;
   synchronously obtain the required independent Witness cosignature. A protected operation MUST NOT commit
   state or return success until the durable ledger and Witness checkpoint both cover its sequence. Any
   failed validation, signing, persistence, or Witness step fails closed.

The entry's `prev_entry_digest_sha256` binds the previous leaf digest; the signed tuple binds that
predecessor and the sequence to the signer identity/version. The Witness checkpoint binds the resulting tree
root. This separation prevents circular hashing while making payload, order, signer, and externally
witnessed tree head independently verifiable. Historical verification MUST apply the inherited `ACTIVE` /
normal `RETIRED` / `REVOKED` rules in the baseline; a `REVOKED` or unknown key is never accepted.

## 3. Independent Witness Checkpoint Contract (C2SP Signed Note)
- **Trust tiers**: Phase 1 (`DECIDED`) requires at least one synchronous Witness in an independent host,
  KMS/HSM, and storage trust domain. Phase 2 (`CANDIDATE`) may add an M-of-N quorum and public monitoring;
  it MUST NOT weaken Phase-1 guarantees.
- **Exact field mapping & canonical wire encoding**: The C2SP Signed Note `origin` (line 1) is the
  configured immutable log-origin identifier. Line 2 `tree_size` MUST equal `covered_ledger_sequence` and
  MUST be encoded as canonical ASCII decimal with no leading zeros (`0` or `[1-9][0-9]*`; leading zeros,
  signs, whitespace, or non-ASCII digits MUST be rejected). Line 3 `root_hash` carries `ledger_root_digest`
  (the 32-byte RFC 9162 `merkle_root_sha256`) encoded as canonical RFC 4648 standard Base64 with standard `=`
  padding (strictly 44 ASCII characters); non-canonical padding, non-zero trailing bits, URL-safe variants,
  or whitespace MUST be rejected. The note's origin, tree size, and root MUST match the requested ledger
  prefix exactly.
- **Algorithm-independent extension authentication, timestamp binding & signer identity**: C2SP
  `cosignature/v1` MUST authenticate the signature header, the exact
  `timestamped_signature.timestamp` value (an integer Unix-second timestamp), and the complete Signed Note
  body, including every extension line. The verifier MUST treat the C2SP cosignature timestamp as
  authoritative. It MUST accept `signed_at_utc` only in the exact RFC 3339 UTC whole-second form
  `YYYY-MM-DDTHH:MM:SSZ` (no fractional seconds, numeric offset, or alternate spelling), convert it to an
  integer UTC Unix epoch second without rounding, and assert strict equality with
  `timestamped_signature.timestamp`. Any mismatch, sub-second value/deviation, parse ambiguity, or
  non-canonical timestamp MUST fail closed and reject the checkpoint.
  1. **Phase 1 (`DECIDED`)** MUST use C2SP `Ed25519` `cosignature/v1` and verify that the signed input
     cryptographically binds the signature header, `timestamped_signature.timestamp`, and the complete
     Signed Note body including all extension lines. The verifier MUST resolve the actual successfully
     verified C2SP cosigner identity, key ID, and key version through an independently provisioned trust-anchor
     registry. It MUST assert that `witness_key_id` exactly identifies the key ID used by that verified
     cosigner and `witness_key_version` exactly equals the independently authenticated version registered
     for that key and cosigner identity. A key registered at an older version MUST NOT be relabelled as a
     newer version; any signer, key-ID, or version mismatch MUST fail closed.
  2. **Phase 2 (`CANDIDATE`)** algorithms that do not sign C2SP extension lines (including `ML-DSA-44`,
     which signs the structured `cosigned_message` formed from the first three Note lines) MUST NOT rely on
     unsigned extension lines. Their separate RFC 8785 JCS-canonicalized companion envelope MUST be signed
     by the same Witness trust-anchor key identity and exact key version that cosigned this checkpoint. It
     MUST contain the following authenticated checkpoint metadata fields
     `{ext_version, origin, tree_size, root_hash, checkpoint_seq, signed_at_utc, witness_key_id,
     witness_key_version}`. The verifier MUST require exact equality with the C2SP checkpoint tuple
     `(origin, tree_size, root_hash)`, the authoritative `timestamped_signature.timestamp` after the same
     strict whole-second UTC conversion, and the independently verified trust-anchor signer identity, key ID,
     and key version. A different key, key version, checkpoint tuple, or timestamp MUST fail closed.
  3. Checkpoint extension lines MUST appear in strict fixed order, LF-delimited, one `key=value` per line
     with no trailing whitespace: `ext_version=1`, `checkpoint_seq=<[1-9][0-9]*>`,
     `signed_at_utc=<YYYY-MM-DDTHH:MM:SSZ>`, `witness_key_id=<[A-Za-z0-9._:-]+>`, and
     `witness_key_version=<[1-9][0-9]*>`. Unknown, duplicated, missing, out-of-order, or malformed extension
     lines MUST be rejected fail-closed.
- **Trust-anchor verification**: Before signing, the Witness MUST authenticate the log signer and the note
  signer against independently provisioned trust anchors; enforce algorithm allowlists, exact key versions,
  validity windows, and revocation status; verify canonical C2SP note encoding; verify all entry signatures
  and the RFC 9162 inclusion/append-only consistency proof from its last trusted checkpoint; and reject
  origin substitution, size regression, root mismatch, gaps, or equivocation. Trust anchors MUST NOT be
  fetched solely from the primary mutable ledger being witnessed.
- **Monotonicity and durable cosigning**: The Witness MUST serialize updates to its per-origin
  `checkpoint_seq`, `tree_size`, and root. Before returning any cosignature, it MUST durably write the
  complete signed note and anti-rollback state, `fsync` the file/database transaction and containing
  directory (or equivalent durable metadata), and verify the durable commit. Only then may it return the
  signed note. A crash or uncertain durability result MUST return no success/cosignature and MUST be
  reconciled from durable state before retry.
- **Equivocation**: Any rollback, same `tree_size` with a different root, same `checkpoint_seq` with
  different signed content, invalid consistency proof, or origin/key substitution MUST emit
  `ERR_AUDIT_EQUIVOCATION_DETECTED`, preserve both signed statements and proof material, and enter
  `QUARANTINED_EQUIVOCATION`. Automatic recovery is forbidden.

## 4. Five-State Fail-Closed & I-16 Orphan-Recovery Protocol
The state machine is exactly `HEALTHY`, `DEGRADED_PROBING`, `FAIL_CLOSED_AUDIT_UNAVAILABLE`,
`RECOVERING_RECONCILE`, and `QUARANTINED_EQUIVOCATION`. No state permits asynchronous in-memory audit
buffering or an unanchored protected-state commit.

| State | Entry trigger | Permitted operations | Forbidden operations | Exit condition |
|---|---|---|---|---|
| `HEALTHY` | Startup or successful verified recovery with ledger and Witness current | Normal protected operations after synchronous ledger+Witness durability; bounded synchronous micro-batches | Commit/return success before durable Witness coverage; async/best-effort queue | Any ledger, KMS, signer, disk, or Witness uncertainty -> `DEGRADED_PROBING` |
| `DEGRADED_PROBING` | Transient dependency fault or uncertain append/checkpoint result | Read-only diagnostics; bounded probes; reconcile durable append/checkpoint outcome | Protected state mutation; success response; queueing or bypassing audit | Verified healthy dependencies and no ambiguous write -> `HEALTHY`; persistent/uncertain failure -> `FAIL_CLOSED_AUDIT_UNAVAILABLE`; orphan found -> `RECOVERING_RECONCILE`; equivocation -> quarantine |
| `FAIL_CLOSED_AUDIT_UNAVAILABLE` | Durability, KMS, signer, ledger, or Witness unavailable/failed | Preserve DENY; emergency `REVOKED` tombstone in its independent authority; diagnostics and bounded recovery probes | Protected ALLOW/state mutation; successful completion claim; in-memory fallback; normal key rotation or Forget completion without witnessed audit | Dependencies restored -> `RECOVERING_RECONCILE`; equivocation -> quarantine |
| `RECOVERING_RECONCILE` | Restart, uncertain commit, or discovery of a Witness-signed pre-commit orphan | Linearizable Owner G receipt/state queries; isolate stale writers; append recovery evidence; read-only probes | Blind replay, duplicate state mutation, guessed outcome, or return to healthy with unresolved orphan | Every orphan conclusively reconciled, ledger/Witness current, and recovery checks pass -> `HEALTHY`; undecidable query stays here; equivocation -> quarantine |
| `QUARANTINED_EQUIVOCATION` | Rollback, fork, conflicting checkpoint, invalid proof/signature, or trust-anchor violation | Preserve immutable evidence; alert; read-only forensic export under authorization | All protected writes, automatic recovery, deleting or replacing conflicting evidence | Only an independently authorized incident-resolution decision plus verified new trust/ledger genesis may leave quarantine; never automatic |

### 4.1 Owner G atomic commit and idempotency scope
- **Atomic receipt**: Owner G MUST commit the protected state transition and its durable idempotency receipt
  in one atomic transaction/commit boundary. The receipt binds the tenant/security scope, operation
  namespace and type, immutable logical operation identifier, `idempotency_key_hash`, request-payload
  digest, outcome, and committed state version/sequence. A receipt MUST NOT exist without its state
  transition, nor a committed transition without its receipt.
- **Key uniqueness**: `idempotency_key` is unique within the tuple `(tenant_or_security_scope,
  operation_namespace, operation_type)` for the same logical operation. Reuse with a different
  request-payload digest is a hard conflict and MUST fail closed; a retry with the same key and digest
  returns the original recorded outcome and MUST NOT reapply the mutation. The raw key is not written to the
  audit ledger.
- **Retention**: Receipt retention duration and safe-expiry/reuse policy are `TO_VALIDATE`. Until that
  policy is validated and approved, receipts MUST be retained for the full lifetime of the associated audit
  evidence and any longer replay, backup, or recovery horizon; expiry MUST NOT permit a delayed retry to
  repeat a state change.

### 4.2 Linearizable orphan reconciliation (I-16)
When a Witness-signed `PRE_COMMIT_INTENT` exists but the caller cannot determine whether Owner G committed,
enter `RECOVERING_RECONCILE` and use a linearizable/serializable authoritative Owner G query keyed by the
full idempotency scope and request digest:
1. **Committed receipt found**: Owner G proves the matching atomic state+receipt commit. Append
   `RECOVERY_COMMIT_CONFIRMED`, transition the recovery record to confirmed, and perform zero repeated state
   mutations. A conflicting digest is a hard integrity failure and quarantines.
2. **Authoritative proof of not committed**: Owner G proves no matching commit/receipt exists, and the
   original writer/process/lease is fenced or otherwise isolated so it cannot commit later. Atomically
   record an abort/tombstone for that idempotency scope at Owner G, append `RECOVERY_COMPENSATED_ABORT`, and
   perform no protected operation. This prevents a delayed orphan writer from committing after compensation.
3. **Query unavailable or indeterminate**: Do not infer absence from timeout, stale replica, cache miss, or
   eventual-consistency read. Remain in `RECOVERING_RECONCILE`, reject the retry with fail-closed
   unavailability, and make no state change until an authoritative result is available.

The recovery audit event is append-only; it never edits or deletes the original `PRE_COMMIT_INTENT`.
`RECOVERING_RECONCILE -> HEALTHY` is allowed only when all known orphans have one authoritative terminal
outcome, stale writers are fenced, every recovery event is durably ledgered and Witness-covered, the latest
checkpoint is monotonic and current, and fresh dependency probes pass. Any ambiguity keeps the system in
recovery.

### 4.3 Fail-closed ingress and bounded work
Unauthenticated deny floods MAY be reduced only at the ingress boundary into `DENY_RATE_LIMIT_AGGREGATE`;
this aggregation MUST NOT hide authenticated security-critical decisions or alter a DENY. Authenticated
critical decisions MUST never be dropped. Bounded synchronous micro-batching MAY be used only when every
caller blocks until its own sequence is durably covered by the Witness. `T_batch_max_ms`,
`N_batch_max_entries`, probe budgets, retry budgets, and all latency/retention SLOs remain `TO_VALIDATE`
under `I-22`. Disk `ENOSPC`, KMS/signing failure, or Witness unavailability returns `AUDIT_UNAVAILABLE` and
causes zero Owner D/G protected-state mutation, except the independently durable emergency `REVOKED`
tombstone required by the inherited baseline.

## 5. I-20 Subject-Pepper Erasure Across Every Copy and Representation
- **Authoritative custody**: `subject_audit_pepper_epoch` key material MUST be generated, versioned, and
  held by an authoritative KMS/HSM key object with a stable non-secret epoch identifier. Raw key material
  MUST NOT be stored in audit entries, application databases, source control, or ordinary backups. Access is
  least-privilege, audited, and scoped to the subject and epoch.
- **Complete replica inventory**: The governed inventory MUST enumerate, per epoch, the primary KMS/HSM
  object, read-only/region replicas, process and service memory caches, derived key caches, backup copies,
  immutable/WORM backup envelopes, disaster-recovery snapshots, and any escrow/export or recovery copy. Each
  item has an owner, location/class, replication lineage, status, and independently verifiable
  destruction/expiry evidence.
- **Cross-epoch enumeration and destruction**: A Forget request MUST enumerate every epoch ever used for
  that subject, including rotated, retired, restored, and replicated epochs; enumerate all governed audit
  indexes, derived records, and secondary representations keyed or linkable through those epochs; then
  execute a coordinated destroy/revoke-and-zeroize protocol across every listed replica. This includes cache
  invalidation and memory zeroization, read-only replica deletion, backup/snapshot expiry or cryptographic
  erasure through destruction of the sole wrapping/key-encryption material, and prevention of restore from
  resurrecting destroyed key material.
- **Independent proof and fail-closed uncertainty**: Each replica authority MUST return a signed
  destruction/absence proof bound to the subject-scoped epoch identifier, replica identity, inventory
  version, operation ID, and completion time, without disclosing key material or forgotten PII. An
  independent verifier MUST reconcile the complete inventory against all proofs. Any missing, unreachable,
  stale, or unknown replica/copy keeps the subject operation in `ERASURE_PENDING_VERIFICATION`; no
  erasure-complete claim is permitted until every governed copy is proven destroyed or irreversibly
  cryptographically erased. Retention exceptions, if any, follow the separately governed PolicyException
  process and MUST NOT be represented as physical erasure.
- **Cryptographic preservation boundary**: Pepper destruction makes subject-derived HMAC references
  unlinkable; it MUST NOT rewrite, delete, or re-sign historical ledger leaves. The original `entry_bytes`,
  leaf digests, Merkle roots, signatures, and Witness notes remain byte-for-byte verifiable. No secondary
  representation may retain a reversible subject mapping after successful erasure.

## 6. Falsifiable Verification Gates
| Gate ID | Falsifiable acceptance criterion |
|---|---|
| `GATE-SEC17-02-01` | RFC 8785 test vectors and adversarial serializer variants produce one exact `entry_bytes`; leaf/internal-node hashes match RFC 9162; tamper, reorder, delete, and truncate are detected. |
| `GATE-SEC17-02-02` | Verify C2SP `cosignature/v1` binding of the signature header, integer Unix-second `timestamped_signature.timestamp`, and complete Signed Note body; require exact whole-second UTC equality between canonical `signed_at_utc` and the authoritative C2SP timestamp; require `witness_key_id`/`witness_key_version` to match the actually verified cosigner and independent trust-anchor registry; and require the Phase-2 JCS companion envelope to be signed by that same key identity/version and exactly match all required metadata, C2SP `(origin, tree_size, root_hash)`, and timestamp. Tests MUST demonstrate 100% rejection of an old key impersonating a new `witness_key_version`, any timestamp mismatch or sub-second deviation, and any Phase-2 companion-envelope signer-identity/version or root/tuple mismatch; existing canonical encoding, trust-anchor, monotonicity, consistency-proof, fsync-before-response, and rollback/fork quarantine checks MUST also pass. |
| `GATE-SEC17-02-03` | Injected `ENOSPC`, KMS/signing outage, or Witness blackhole returns `AUDIT_UNAVAILABLE`; no protected Owner D/G state mutation and no async in-memory fallback occur; DENY and emergency revocation baseline semantics remain intact. |
| `GATE-SEC17-02-04` | Crash before/after Owner G atomic commit, retry, delayed writer, stale replica, and indeterminate query tests prove linearizable reconciliation; committed path has zero duplicate mutation; not-committed path fences writer and records abort tombstone; unknown path remains `RECOVERING_RECONCILE`; key scope/retention obey §4.1. |
| `GATE-SEC17-02-05` | Inventory includes every subject epoch and all governed indexes, derived records, caches, read-only replicas, backups, WORM copies, and DR snapshots; independent destruction proofs cover every copy; unknown copy remains `ERASURE_PENDING_VERIFICATION`; after erasure all subject mappings are unlinkable while every historical Merkle root, signature, and Witness checkpoint still verifies 100%. |
| `GATE-SEC17-02-06` | All performance, retry, probe, batch, and receipt-retention parameters are `TO_VALIDATE`; no new invariant ID is introduced; EN/zh-CN semantic and stable-identifier parity passes under `I-23`/`I-24`; Pure-Arch boundaries remain unchanged. |

**Non-claims**: This contract specifies architecture and acceptance obligations; it does not claim
implementation or runtime test completion. All unmeasured thresholds and receipt-retention duration remain
`TO_VALIDATE`.
