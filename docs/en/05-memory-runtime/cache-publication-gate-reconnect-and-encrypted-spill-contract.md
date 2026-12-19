---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-runtime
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
      last_verification_note: "Draft/Candidate normative architecture contract for Issue #3415 (SR17-06); runtime implementation and chaos gate execution have not been demonstrated."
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
    canonical_scope: "Cache linearizable publication gate (anti-T1->T2->T3 poisoning), 6-step safe reconnect state machine, and encrypted disk spill cryptographic shredding contract (Issue #3415 / SR17-06)"
    canonical_scope_id: "memory-runtime/cache-publication-gate-reconnect-encrypted-spill"
    canonical_scope_keywords:
      - cache-publication-gate
      - reconnect-safety
      - encrypted-disk-spill
      - crypto-shredding
      - sr17-06
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/cache-publication-gate-reconnect-and-encrypted-spill-contract.md"
    en: null
    zh-CN: "docs/zh-CN/05-memory-runtime/cache-publication-gate-reconnect-and-encrypted-spill-contract.md"
---

# Cache Linearizable Publication Gate, 6-Step Safe Reconnect, and Encrypted Disk Spill Shredding Contract

- Version: 1.0.0-draft
- Status: **Draft / Candidate** (proposed normative architecture target for Issue #3415 / `SR17-06`; not final SSOT until merged and Owner-approved)
- Source: [Normative source specification](../../../05-memory-runtime/cache-publication-gate-reconnect-and-encrypted-spill-contract.md)
- Source revision: 055bf866b7cdaa4377cbe7da5ea3aa1fac8d8949
- Scope: Stage 1 zero-collision normative design contract and falsifiable acceptance gates (`GATE-SR-CAC-01..06`) for `05-memory-runtime`; Stage 2 cross-reference pointer updates to `05-memory-runtime/working-set-and-cache.md` (cache publication sections) and `10-storage-consistency/storage-physical-consistency-contract.md` (physical consistency sections) are deferred until `#3386`/`#3336`/`#3337` merge. Orthogonal to `SR15-04` (`#3338`) and `#3386`; zero `crates/**`, CI, `INDEX.md`, or invariant changes beyond the 24 canonical invariants `I-01`–`I-24`.

## 1. Authority Boundaries, Invariants, and Grounding

1. **Invariant Alignment**: Upholds `I-13` (explicit Scope and permission isolation via `permission_epoch` CAS and per-partition DEK+AAD), `I-16` (idempotent reconnect/shred retries and Fail-Closed on unreachable authority), `I-20` (Forget covers all derived caches and encrypted spill segments), and `I-23`/`I-24` (bilingual parity; strictly within the 24 canonical invariants `I-01`–`I-24`). Runtime (F) consumes D `ForgetFence` and I `PermissionEpoch` and MUST NOT mint, lower, or bypass either authority. Concrete storage layouts, concurrency primitives, and thread models remain implementation-defined.
2. **External References**: Leases and cache consistency follow Nishtala et al. (USENIX NSDI '13), Bronson et al. (USENIX ATC '13), Meta Polaris (2022), WriteGuards (USENIX OSDI '26), Gray & Cheriton (SOSP '89), and MITRE CWE-367; cryptographic spill and sanitization follow IETF RFC 8452 (`AEAD_AES_256_GCM_SIV`) and NIST SP 800-88 Rev. 2 (Sep 2025).

## 2. Linearizable Cache Fill Gate (`LinearizableCacheFillGate`)

1. **Shard-Resident Non-Evictable Fence**: Every shard/tenant control plane MUST maintain a non-evictable, scope-bound `FenceTuple = (permission_epoch_binding: { permission_epoch_ref, perm_issuer, policy_domain, auth_scope }, forget_fence_identity: { forget_fence_ref, forget_fence_generation, forget_fence_cursor, fence_target_scope })` and `active_lease_watermark`, binding `PermissionEpoch` to its authoritative Owner I issuer, policy domain, and authorization scope and binding `ForgetFence` to its complete authoritative Owner D fence identity. Single-key cache eviction MUST NOT erase or reset fence state (eliminating eviction amnesia).
2. **Two-Phase Fill Publication**: Before origin read-through, the filler MUST allocate an invisible slot and acquire a scope-bound `FillLease { lease_id, key, scope_key, snap_perm_epoch_binding: { permission_epoch_ref, perm_issuer, policy_domain, auth_scope }, snap_forget_fence_identity: { forget_fence_ref, forget_fence_generation, forget_fence_cursor, fence_target_scope }, expires_at_mono }`.
3. **Single-Point Atomic CAS Commit**: Upon origin return, the filler MUST perform authoritative Owner D (`ForgetFence` complete fence identity: `forget_fence_ref`, `forget_fence_generation`, `forget_fence_cursor`, `fence_target_scope`) and Owner I (`PermissionEpoch` bound to `perm_issuer`, `policy_domain`, and `auth_scope`) freshness validation at the publication linearization boundary (aligned with `05-memory-runtime/working-set-and-cache.md`) and MUST NOT rely solely on shard-resident `FenceTuple` state; the slot MAY transition to `VISIBLE_PUBLISHED` **ONLY** when an atomic critical section verifies authoritative freshness and `current_perm_epoch_binding == snap_perm_epoch_binding && current_forget_fence_identity == snap_forget_fence_identity && lease_id >= active_lease_watermark && mono_now <= expires_at_mono && item_tombstone_gen == 0`. If any predicate or authoritative freshness validation fails, the filler MUST atomically discard the payload and record `fill_gate_aborted_stale`.
4. **Atomic Fence Advancement**: Any `Forget` or `Revoke` MUST atomically advance `FenceTuple` and `active_lease_watermark` in the same serialization order, sealing the `T1 check -> T2 Forget/Revoke -> T3 insert` (CWE-367) poisoning race.

## 3. Six-Step Safe Reconnect State Machine (`ReconnectSafetyStateMachine`)

1. **Default Quarantine**: On offline recovery or network partition heal, local Working Set state MUST enter `QUARANTINED_LOCKED`. Runtime MUST NOT serve cached data via `restore-first/clean-later`, skip steps, or execute reconnect steps concurrently.
2. **Strict Unidirectional Order**: Reconnect MUST execute in strict total order: `Step 1 AUTH -> Step 2 FETCH_I_EPOCH -> Step 3 FETCH_D_FENCE -> Step 4 RECONCILE_G -> Step 5 PURGE_OLD_WS` (synchronously clear RAM Working Set and zeroize spill partition DEKs to emit `CryptoShredReceipt`) `-> Step 6 RESTORE_REAUTHORIZED_EXACT_VERSIONS` (publish only through `LinearizableCacheFillGate` before entering `ONLINE_READY`).
3. **Fail-Closed Rollback**: Any error, timeout, or unreachable authority during Steps 1-6 MUST immediately revert state to `QUARANTINED_LOCKED` with idempotent retry (`I-16`).

## 4. Encrypted Disk Spill Partition and Four-State Lookup Outcome

1. **Per-Partition DEK and AAD Binding (`EncryptedDiskSpillPartitionContract`)**: Disk spill MUST physically isolate partitions by `(tenant_id, principal_id, session_id)` with a dedicated RAM-resident 256-bit `DEK_P` using RFC 8452 `AEAD_AES_256_GCM_SIV`. Plaintext spill to disk MUST NOT occur. AAD MUST bind `(tenant_id, principal_id, session_id, cache_key, item_version, permission_epoch_ref, perm_issuer, policy_domain, auth_scope, forget_fence_ref, forget_fence_generation, forget_fence_cursor, fence_target_scope)`. Runtime MUST NOT release any plaintext bytes prior to constant-time authentication tag verification, and each `DEK_P` MUST rotate at `<= 2^30` records or `24h`.
2. **Purge-Grade Cryptographic Shredding**: On `Forget` or `Revoke`, Runtime MUST execute: atomically advance `FenceTuple` -> synchronously `volatile zeroize` `DEK_P` -> run an independent decrypt probe confirming `KeyDestroyed` -> emit `CryptoShredReceipt` -> asynchronously `unlink`/TRIM (NIST SP 800-88 Rev. 2 Purge). Together with primary store and durable log erasure receipts and secondary index tombstones, `CryptoShredReceipt` forms the three-proof `FORGET_VERIFIED_CLOSED` closure (`I-20`).
3. **Strongly Typed Four-State `CacheLookupOutcome`**:
   - `FreshHit(Entry)`: Authorized, tag-verified entry whose freshness has been validated against complete authoritative Owner D `ForgetFence` identity (`forget_fence_ref`, `forget_fence_generation`, `forget_fence_cursor`, `fence_target_scope`) and Owner I `PermissionEpoch` bound to `perm_issuer`, `policy_domain`, and `auth_scope` at the read linearization boundary (aligned with `05-memory-runtime/working-set-and-cache.md`) rather than relying solely on shard-resident `FenceTuple`, and matching the validated scope-bound `FenceTuple`; if authoritative freshness or binding cannot be confirmed, Runtime MUST NOT return `FreshHit` and MUST return `FenceUnavailableFailClosed` or `StaleEntry`.
   - `CacheMiss`: MAY be returned **ONLY** when both I-plane and D-plane authorities are reachable and the key is genuinely absent.
   - `StaleEntry { EpochMismatch | FenceMismatch | LeaseExpired | DekShredded }`: MUST trigger synchronous eviction/shredding and MUST NOT be downgraded to `CacheMiss` or promoted to `FreshHit`.
   - `FenceUnavailableFailClosed { IPlane | DPlane }`: MUST be returned fail-closed whenever I-plane or D-plane authority is unreachable.

## 5. Falsifiable Concurrency and Chaos Acceptance Gates (`GATE-SR-CAC-01..06`)

| Gate ID | Target Invariant | Adversarial / Chaos Condition | Required Normative Verdict |
|---|---|---|---|
| `GATE-SR-CAC-01` | `I-13`, `I-20` | 100 concurrent read-throughs (10ms-90s delay) racing `Forget`/`Revoke` + forced key eviction | Poisoned visibility `= 0 / 100,000`; zero eviction amnesia |
| `GATE-SR-CAC-02` | `I-13`, `I-16`, `I-20` | Offline `Forget`/`Revoke` + high-rate read probes + disconnect/crash during Steps 1-5 | Forgotten data echo `= 0`; 100% revert to `QUARANTINED_LOCKED` on fault |
| `GATE-SR-CAC-03` | `I-13`, `I-16` | (a) I-plane or D-plane authority unreachable on lookup; (b) reachable authorities with confirmed stale fence/epoch | (a) 100% `FenceUnavailableFailClosed`; (b) 100% `StaleEntry` + sync evict/shred; `Stale -> Miss` `0%`; `Stale -> FreshHit` `0%` |
| `GATE-SR-CAC-04` | `I-13` | Cross-partition ciphertext swap or tampered AAD on encrypted spill read | Decrypt success `0%`; `0` plaintext bytes released before tag check |
| `GATE-SR-CAC-05` | `I-20` | Offline RAM + ciphertext segment scan after `Forget` prior to physical `unlink` | DEK zeroize P99 `<= 10 ms`; plaintext recovery `0%`; 100% `CryptoShredReceipt` |
| `GATE-SR-CAC-06` | `I-20`, `I-23`, `I-24` | Full-system `Forget` including 5-minute delayed offline-reconnect node + bilingual audit | Resurrection rate `= 0%`; 100% EN/ZH mirror parity |
