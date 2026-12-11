---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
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
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3143"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "English mirror of pure-architecture split 1/2 from PR #3244 (#3143)."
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
    normative_status: Normative
  bilingual_counterpart:
    source: "10-storage-consistency/offline-anti-rollback-erasure-and-durability-contract.md"
    en: null
    zh-CN: "docs/zh-CN/10-storage-consistency/offline-anti-rollback-erasure-and-durability-contract.md"
---
# Offline Anti-Rollback, Cryptographic Erasure, and Storage Durability Contract

- Source: [Normative source specification](../../../10-storage-consistency/offline-anti-rollback-erasure-and-durability-contract.md)
- Source revision: d7b5bc1b2f2e61c19e9d9de5e17933baf4fc29b2
- Chinese counterpart: [离线防回滚、加密擦除与存储持久性契约](../../zh-CN/10-storage-consistency/offline-anti-rollback-erasure-and-durability-contract.md)

**Authority & Scope:** Companion pure-architecture specification under `10-storage-consistency/` for Issue #3143 (umbrellas #1867, #1872; related #3064, #3094, #3096, #3102, #3114, #3128; atomic split 1/2 from PR #3244). Complements `09-security-governance/forget-anti-rollback-recovery-addendum.md`, `10-storage-consistency/storage-physical-consistency-contract.md`, and `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md` without modifying them. This specification defines normative contracts and falsifiable acceptance criteria only; concrete storage-engine implementations remain in external implementation repositories.

## 1. Authority Boundaries and Honest Security Model

1. **No Tenth Owner:** Per `01-system-architecture/system-boundaries.md` §16.3, **Owner D** remains the sole logical authority for `ForgetOperation`, `ForgetFence`, and monotonic `d_fence_generation`; **Owner I** governs the anti-rollback Witness control plane, retention policy, and restore adjudication; the storage execution role performs persistence, cryptographic erasure, and evidence emission only and MUST NOT mint or advance D logical generations.
2. **Honest Air-Gapped Isolation Boundary:** Under a permanently air-gapped single host subjected to a full physical snapshot rollback covering disk, OS Keychain/TPM state, and RAM simultaneously, no pure-software defense can detect rollback. The architecture explicitly bounds this threat to mandatory detection upon next online `CloudExternalWitness` reconciliation, or optional local multi-device LAN/BLE mutual attestation in Phase 2+.

## 2. Phase 1 Offline Scenario B Deadlock Resolution and Two-Layer Anti-Rollback

To eliminate permanent `QUARANTINE_FAIL_STOP` deadlock when a Phase 1 Local-First single node (primary authoritative storage unit + local hardware trust root) crashes between local D commit (`N+1`) and external Witness ACK (Scenario B in `forget-anti-rollback-recovery-addendum.md`), the system adopts **Dual-HWM decoupling**, **Ariadne idempotent epoch-CAS roll-forward**, **Cross-Platform Durable Atomic Publication Barrier**, and a **Two-Layer Anti-Rollback Model** aligned with platform hardware constraints:

**Offline terminal-state, LocalHardwareWitness activation, and admission-fence relationship:** `QUARANTINE_FAIL_STOP` is the exact storage-layer realization of the canonical `QUARANTINED` state defined by `09-security-governance/forget-anti-rollback-recovery-addendum.md`; the two names are 1:1 equivalent and denote one fail-stop quarantine state, while `RestoreFenced` is its mandatory storage admission fence, not another state. Local `witnessed_hwm` or locally restored OS Keychain state alone MUST NEVER authorize activation. Under the canonical `LocalHardwareWitness` (Phase 1 Local-first offline) profile, local-only restore verification MAY authorize activation offline ONLY when all three conditions are independently verified: (a) the device-local monotonic hardware trust root is intact and outside the primary-store/backup/restore domain; (b) the Owner-I-governed offline sync lease is valid, finite, positive, and unexpired, assessed using the bound non-rollbackable monotonic clock; and (c) an authenticated D-authoritative checkpoint/evidence identifying the authoritative ledger, generation or sequence, checkpoint identifier, and digest is independently obtained and verified against the restore candidate and the hardware witness binding. This allowance does not permit a local HWM or restored Keychain value to substitute for independent D-authoritative evidence. Any unverified or rollback-ambiguous restore, or any restore failing (a)–(c), MUST remain in `QUARANTINE_FAIL_STOP` (canonical `QUARANTINED`) with `RestoreFenced` asserted until online Witness reconciliation and explicit Owner D / Owner I authority-guided recovery succeed. Every following trigger MUST enter `QUARANTINE_FAIL_STOP` and simultaneously assert `RestoreFenced`: (d) rollback or fork (`server_size < N_wit,last` or `server_size > N_local`); (e) invalid proof, identity/log-origin/continuity mismatch, epoch-CAS digest mismatch, or Witness `422 Unprocessable Entity`; (f) missing, stale, rolled-back, unauthenticated, unavailable, inconsistent, or unbound Witness checkpoint or acknowledgement; (g) exhaustion of the bounded reconciliation budget (`WITNESS_RECONCILIATION_RETRY_EXHAUSTED`); or (h) unknown, unbounded, non-positive, or unattested backup-retention ceiling. While `QUARANTINE_FAIL_STOP` and `RestoreFenced` are active, restore activation, protected reads and writes, publication, index rebuilding, delivery, sync, and export MUST all be blocked; automatic un-fencing is prohibited.

1. **Two-Layer Hardware Alignment Model:** Because mainstream desktop/mobile platforms do not uniformly expose general third-party monotonic NV counters (and NV flash has finite wear limits), anti-rollback is split into two explicit layers:
   - **Layer 1 (Device-Local Epoch & Ratchet):** Hardware-bound OS Keychain / platform sealing key ratcheted forward on every epoch advance ($K_{\text{seal}, e+1} = \mathrm{KDF}(K_{\text{seal}, e}, \text{epoch}\|\text{digest})$) sealing the local epoch checkpoint and append-only local Merkle hash chain.
   - **Layer 2 (Online Cloud State-Root Anchoring):** External C2SP `tlog-witness` v1.1.0 quorum (`tlog-policy` $k$-of-$n$ co-signatures) governed by Owner I.
2. **Dual-HWM Decoupling & Strict Global Completion Rule:** Separate `local_hwm` ($N_{\text{local}}$, local irreversible puncture and Merkle log size) from `witnessed_hwm` ($N_{\text{wit}}$, externally co-signed checkpoint size). Offline operation permits $N_{\text{local}} \ge N_{\text{wit}}$ so local Forget MUST NOT block on network I/O. **Global Forget Completion** MUST be jointly determined by Owner D and every relevant execution Owner under an accepted completion-evidence contract; neither Owner D nor Owner I may declare it unilaterally. Owner D supplies the authoritative `ForgetOperation` / `ForgetFence` state and D-domain completion evidence; Owner I retains global authorization, retention/legal-hold, external-copy policy, target inventory, and completion-assessment coordination; every relevant execution Owner MUST supply its accepted erasure evidence. Witness acknowledgement ($N_{\text{wit}} \ge N_{\text{local}}$) bound to D ledger identity and checkpoint is necessary anti-rollback evidence but confers no unilateral completion authority. Completion MUST also respect Owner I's current `PermissionEpoch`, authorization, and revocation authority.
   - **All-device offline-lease-holder gate:** Owner I MUST NOT declare Global Forget Completion while any governed device holds an unexpired, unreconciled offline sync lease (`max_offline_witness_sync_lease_ms`). On each affected device, lease expiry or revocation MUST locally transition to `QUARANTINE_FAIL_STOP` and simultaneously assert `RestoreFenced`, blocking all normal reads, writes, sync, restore, and export until explicit authority-guided recovery. Lease expiry or revocation MUST NOT satisfy or auto-advance Global Forget Completion.
3. **Cross-Platform Durable Atomic Publication Barrier:** Both `DurableIntentRecord` (this contract) and the migration coordination record (schema-migration contract) MUST execute a 4-step durability barrier before any dependent irreversible mutation: (a) write a staging record and flush payload and metadata to non-volatile storage; (b) perform an atomic visibility swap replacing the target record; (c) flush the enclosing namespace/directory metadata to non-volatile storage; (d) if any durability step fails or cannot be guaranteed, abort fail-closed and MUST NOT proceed with irreversible state changes.
4. **Ariadne Idempotent Epoch-CAS Roll-Forward (`DurableIntentRecord`):** Before mutating the primary authoritative store or ratcheting $K_{\text{seal}}$, the coordinator MUST durably persist `Intent(intent_id, epoch+1, target_tags, new_log_leaf, new_pprf_digest)` with stable `intent_id = (d_ledger_id, epoch+1, intent_digest)` via the Durable Atomic Publication Barrier outside the primary store's transaction journal. Upon crash recovery, an unfinalized `DurableIntentRecord` permits **Roll-Forward ONLY** (rollback is MUST NOT) governed by an atomic epoch-CAS ratchet rule:
   - If `current_sealed_epoch == e`: execute ratchet $K_{\text{seal}, e} \to K_{\text{seal}, e+1}$ and atomically seal `(e+1, intent_digest)`.
   - If `current_sealed_epoch == e+1` AND stored `intent_digest == intent.digest`: treat the key ratchet as already applied (MUST NOT re-ratchet) and proceed idempotently to primary-store commit and `local_hwm` update keyed by `intent_id`.
   - If `current_sealed_epoch > e+1` OR `intent_digest` mismatches: immediately enter `QUARANTINE_FAIL_STOP`.
5. **C2SP `tlog-witness` v1.1.0 Online Reconciliation:** Upon reconnect, the node submits `POST /add-checkpoint`:
   - **`200 OK`:** Verify co-signature and D ledger/checkpoint binding, then advance `witnessed_hwm = N_local`.
   - **`409 Conflict` with $N_{\text{wit,last}} \le \text{server\_size} \le N_{\text{local}}$:** Fetch the Witness's latest signed checkpoint $C_{\text{wit}}(\text{server\_size})$, verify signature, log origin/identity, and Merkle consistency from $C_{\text{wit}}(N_{\text{wit,last}})$ to $C_{\text{wit}}(\text{server\_size})$ and from `server_size` to $N_{\text{local}}$ before resubmitting catch-up. Any mismatch enters `QUARANTINE_FAIL_STOP`.
   - **`server_size < N_wit,last`, `server_size > N_local`, `422 Unprocessable Entity`, or invalid proof/identity:** Immediately enter `QUARANTINE_FAIL_STOP` and reject all protected reads, writes, publication, indexing, and restore activation.
   - **Bounded reconciliation retry and terminal failure:** Witness reconciliation MUST use a finite budget of at most 5 total attempts (including the initial attempt), exponential backoff capped at 1 second per delay, and an absolute total deadline of 10 seconds per operation. On exhaustion, transition to `QUARANTINE_FAIL_STOP`, simultaneously assert and retain `RestoreFenced`, block all normal reads, writes, sync, restore, and export, and emit `WITNESS_RECONCILIATION_RETRY_EXHAUSTED`. Only explicit Owner D / Owner I authority-guided recovery after verification may clear the state; automatic retry loops, silent degradation, and automatic un-fencing are prohibited.

## 3. NIST SP 800-88 Rev.2 Cryptographic Erase, LinEra Lineage Erasure, and Rebound Restore

1. **NIST SP 800-88 Rev.2 (2025-09) Cryptographic Erase Boundary:** All persisted memory payloads MUST be encrypted via DEK envelope encryption. Physical erasure combines all-copy DEK destruction, storage-engine secure zeroization on delete, and derived full-text/vector index projection rebuild. Application-level overwrite/unlink (`BackupPurgeReceipt`) is recorded as logical/application evidence only and MUST NOT be claimed as physical media sanitization.
2. **LinEra Sound-Lineage Puncturable PRF + Fan-In Cap:** Root key state $S$ is a GGM tree puncturable PRF (PPRF) sealed under $K_{\text{seal}, e}$. Every derived object $d$ derives $k_d = \mathrm{HKDF}(k_{p_1} \| \dots \| k_{p_m} \| F(S, t_d); \texttt{"lf/lineage"} \| t_d)$ under five mandatory invariants: (a) every visible input that can influence $d$ MUST be recorded in its parent set; (b) parent tags MUST be deterministically sorted and deduplicated before HKDF; (c) AEAD Additional Data (AD) MUST bind both $t_d$ and the complete sorted parent tag set; (d) the **4-turn sliding-window fan-in cap** MUST constrain actual visible inputs exposed to the writer (never merely truncate recorded parents); (e) any object with missing, tampered, or unverifiable lineage MUST fail closed. Forgetting $t_s$ executes $\mathsf{Puncture}(S, t_s)$ and ratchets $K_{\text{seal}}$, rendering the entire derived closure mathematically undecryptable.
3. **Rebound Monotonic-Merge Restore Gate:** Regular backups MUST NOT include $S_e$ or $K_{\text{seal}, e}$. Restoring an older backup $B$ MUST NEVER roll back $S_{\text{cur}}$; the gate filter-decrypts $B$ through $S_{\text{cur}}$ to drop punctured closures. Before activation, the gate MUST ALSO: (a) obtain independent D-authoritative commit/checkpoint evidence surviving outside $B$'s rollback domain; (b) verify ledger identity, namespace, and checkpoint digest; (c) validate finite, positive, catalog-evidenced retention bounds and bind the D commit to verified Witness evidence; and (d) append `AUTHORIZED_RESTORE`. Under `LocalHardwareWitness`, offline activation MAY proceed without online `CloudExternalWitness` ACK ONLY when all three local conditions (intact hardware root, valid unexpired offline lease, authenticated D-authoritative checkpoint evidence) are verified with zero active-witness ACK-loss; if the active profile's required witness has not durably acknowledged `d_fence_generation = N+1` or experiences ACK-loss, the restore candidate MUST remain in `QUARANTINE_FAIL_STOP` with `RestoreFenced` asserted. Local `witnessed_hwm` or restored Keychain state alone MUST NEVER authorize activation.
4. **Retention Invariant & `ProjectionOwner::prove_erased` Receipt:** Before restore activation, the gate MUST validate finite, positive, catalog-evidenced `max_backup_retention_ttl` (unknown/unbounded/non-positive values fail closed) and — upon joint Owner D/I ratification — enforce `tombstone_retention_ttl > max_backup_retention_ttl`. Every storage projection (D1, D2 full-text, D3 vector, D5 carrier) MUST implement `ProjectionOwner::prove_erased(target_scope_digest, d_fence_generation) -> ErasureProofReceipt` returning `(projection_id, d_fence_generation, verified_watermark, erased_or_punctured_digest, verified_at)`; missing or stale receipts fail closed.

## 4. Storage Protocol Closure and `StorageDurabilityProfile-V1` State Machine

### 4.1 Closed Protocol Discrepancies

| Discrepancy | Normative Architecture Resolution |
|---|---|
| `Storage Durable Commit Receipt` 14-field vs. 4-field gap | Proposed `Storage Durable Commit Receipt` (storage-layer receipt distinct from Owner D's canonical logical `CommitReceipt` per `storage-physical-consistency-contract.md` §4.2; pending Owner D/I ratification) specifies 14 required non-empty fields: `(1) receipt_id`, `(2) operation_id`, `(3) tenant_id`, `(4) partition_id`, `(5) epoch`, `(6) commit_watermark`, `(7) sub_seq`, `(8) d_fence_generation`, `(9) request_digest`, `(10) payload_digest`, `(11) state_root_digest`, `(12) committed_at_ms`, `(13) issuer_id`, `(14) authority_signature`. The 4-field minimal struct is strictly an internal non-authoritative projection and MUST NOT cross external or restore boundaries. |
| `CommitSequence` 5-tuple partial order vs. scalar `u64` | Proposed cross-partition ordering (pending Owner D/I ratification) uses the 5-tuple `(tenant_id, partition_id, epoch, commit_watermark, sub_seq)`; scalar `u64` is valid ONLY within a single `(tenant_id, partition_id, epoch)` scope and MUST NOT be compared across partitions or epochs. |
| Cross-process HWM carrier race & lock order | Bare read-modify-write file CAS is prohibited. Phase 1 prefers a unified single-store write transaction (zero separate external lock); when an external intent-record mutual-exclusion lock is used, it MUST be acquired strictly BEFORE the primary-store write transaction boundary (never reverse), released on error/exit, and recovered via epoch-CAS roll-forward before serving traffic. |
| Single-UoW exemption convergence | New single-UoW exemptions MUST NOT be added, and all Phase-1 D1/D2/D4 writes MUST converge onto one unified single-UoW commit boundary. |

### 4.2 `StorageDurabilityProfile-V1` Short-Transaction Intent/Lease State Machine

| Current State | Event / Trigger | Next State | Mandatory Durability & Fail-Closed Action |
|---|---|---|---|
| `IDLE` | Begin Forget / epoch advance | `INTENT_WRITTEN` | Persist `DurableIntentRecord` (`intent_id`, `epoch+1`, digests) via Durable Atomic Publication Barrier before any store or key mutation. |
| `INTENT_WRITTEN` | Epoch-CAS ratchet + atomic D1/D2/D4 commit | `COMMITTED_LOCAL` | Execute idempotent epoch-CAS ratchet on $K_{\text{seal}}$, apply PPRF puncture, commit primary store with full durability, advance `local_hwm` keyed by `intent_id`, clear `DurableIntentRecord`. |
| `INTENT_WRITTEN` | Process crash / power loss | `ROLL_FORWARD_RECOVERY` | On restart, MUST idempotently roll forward `DurableIntentRecord` via epoch-CAS (never re-ratchet if `e+1` matches digest) to `COMMITTED_LOCAL`; rollback is MUST NOT. |
| `COMMITTED_LOCAL` | Online `POST /add-checkpoint` returns `200 OK` | `WITNESSED` | Verify co-signature and D ledger/checkpoint binding; advance `witnessed_hwm = N_local`. |
| `COMMITTED_LOCAL` | `409 Conflict` with `N_wit,last <= server_size <= N_local` | `COMMITTED_LOCAL` | Fetch Witness latest signed checkpoint, verify signature/origin + consistency from `N_wit,last` to `server_size` and `server_size` to `N_local`, then retry catch-up; mismatch fails closed to `QUARANTINE_FAIL_STOP`. |
| `COMMITTED_LOCAL` / `WITNESSED` | Hardware root missing/reset; offline lease expired/revoked/unverifiable; rollback/fork; invalid proof or Witness `422`; missing/stale/unbound Witness checkpoint or ACK; retry exhaustion (`WITNESS_RECONCILIATION_RETRY_EXHAUSTED`); or invalid retention ceiling. | `QUARANTINE_FAIL_STOP` = canonical `QUARANTINED` (assert `RestoreFenced`) | Immediately fail closed; block restore activation, protected reads/writes, publication, index rebuilding, delivery, sync, and export until explicit Owner D / Owner I authority-guided recovery; automatic un-fencing is prohibited; never satisfies Global Forget Completion. |

### 4.3 Falsifiable Acceptance Criteria (`SC-OAR-01`–`SC-OAR-08` Closure Matrix)

| Checkpoint | Fault / Verification Scenario | Falsifiable Pass Criterion | Status |
|---|---|---|---|
| `SC-OAR-01` | Dual-domain commit & 14-field `CommitReceipt` boundary | Every externalized storage commit emits all 14 proposed receipt fields; 4-field projection rejected at restore/BMCP boundaries. | `NOT RUN` |
| `SC-OAR-02` | Cross-partition `CommitSequence` comparison | 5-tuple partial order rejects cross-partition/epoch scalar `u64` comparisons fail-closed. | `NOT RUN` |
| `SC-OAR-03` | Concurrent HWM advancement & lock order under multi-process contention | Strict outer-lock-before-commit-boundary (or single-store UoW) yields zero lost updates, zero torn records, and zero AB-BA deadlocks. | `NOT RUN` |
| `SC-OAR-04` | Crash after `DurableIntentRecord` write or after $K_{\text{seal}}$ ratchet before store commit (Offline Scenario B) | Restart rolls forward idempotently via epoch-CAS without double-ratcheting, with zero permanent deadlock and zero resurrection. | `NOT RUN` |
| `SC-OAR-05` | Online reconnect: `409` catch-up vs. Witness rollback (`server_size < N_wit,last`) vs. `422` fork | Only `N_wit,last <= server_size <= N_local` with valid proof converges; Witness rollback, `server_size > N_local`, or `422` enters `QUARANTINE_FAIL_STOP`. | `NOT RUN` |
| `SC-OAR-06` | Rebound restore of older backup $B$ + independent D/Witness & retention TTL gate | Backup $B$ filtered via $S_{\text{cur}}$ drops punctured closure; missing independent D/Witness proof or invalid/unbounded TTL keeps candidate `QUARANTINE_FAIL_STOP`. | `NOT RUN` |
| `SC-OAR-07` | LinEra sound-lineage PPRF puncture + `ProjectionOwner::prove_erased` across D1/D2/D3/D5 | Punctured source and all derived closures undecryptable; missing lineage fails closed; all projections emit verifiable `ErasureProofReceipt`. | `NOT RUN` |
| `SC-OAR-08` | Single-UoW exemption zero-growth & Phase-1 UoW convergence | Zero new single-UoW exemptions permitted; all Phase-1 D1/D2/D4 mutations converge onto one unified UoW boundary. | `NOT RUN` |
