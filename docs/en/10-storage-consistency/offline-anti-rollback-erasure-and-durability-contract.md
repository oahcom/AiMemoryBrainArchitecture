---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-09"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3143"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-09"
      last_verification_note: "English mirror of offline anti-rollback, cryptographic erasure, and SQLite durability contract (#3143)."
    usage_status: Active
    modification_status: Pending-Reapproval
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
# Offline Anti-Rollback, Cryptographic Erasure, and SQLite Durability Contract

- Source: [Normative source specification](../../../10-storage-consistency/offline-anti-rollback-erasure-and-durability-contract.md)
- Source revision: 9149f5f6f1e5c5c2b53b3290efd2da0c478c8068
- Chinese counterpart: [离线防回滚、加密擦除与 SQLite 持久性契约](../../zh-CN/10-storage-consistency/offline-anti-rollback-erasure-and-durability-contract.md)

**Authority & Scope:** Companion pure-architecture specification under `10-storage-consistency/` closing Issue #3143 (umbrellas #1867, #1872; related #3064, #3094, #3096, #3102, #3114, #3128). Complements `09-security-governance/forget-anti-rollback-recovery-addendum.md`, `10-storage-consistency/storage-physical-consistency-contract.md`, and `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md` without modifying them. This specification defines normative contracts and falsifiable acceptance criteria only; it does not claim runtime implementation or executed test passes.

## 1. Authority Boundaries and Honest Security Model

1. **No Tenth Owner:** Per `01-system-architecture/system-boundaries.md` §16.3, **Owner D** remains the sole logical authority for `ForgetOperation`, `ForgetFence`, and monotonic `d_fence_generation`; **Owner I** governs the anti-rollback Witness control plane, retention policy, and restore adjudication; the storage execution role performs persistence, cryptographic erasure, and evidence emission only and MUST NOT mint or advance D logical generations.
2. **Honest Air-Gapped Isolation Boundary:** Under a permanently air-gapped single host subjected to a full physical snapshot rollback covering disk, OS Keychain/TPM state, and RAM simultaneously, no pure-software defense can detect rollback. The architecture explicitly bounds this threat to mandatory detection upon next online `CloudExternalWitness` reconciliation, or optional local multi-device LAN/BLE mutual attestation in Phase 2+.

## 2. Phase 1 Offline Scenario B Deadlock Resolution and Two-Layer Anti-Rollback

To eliminate permanent `QUARANTINE_FAIL_STOP` deadlock when a Phase 1 Local-First single node (`brain.sqlite` + local hardware root) crashes between local D commit (`N+1`) and external Witness ACK (Scenario B in `forget-anti-rollback-recovery-addendum.md`), the system adopts **Dual-HWM decoupling**, **Ariadne idempotent epoch-CAS roll-forward**, **Cross-Platform Durable Rename**, and a **Two-Layer Anti-Rollback Model** aligned with 2026 OS hardware constraints:

**Offline terminal-state, LocalHardwareWitness activation, and admission-fence relationship:** `QUARANTINE_FAIL_STOP` is the exact storage-layer realization of the canonical `QUARANTINED` state defined by `09-security-governance/forget-anti-rollback-recovery-addendum.md` (the LocalHardwareWitness, retention, and quarantine provisions at lines 79, 84, 134, and 137); the two names are 1:1 equivalent and denote one fail-stop quarantine state, while `RestoreFenced` is its mandatory storage admission fence, not another state. Local `witnessed_hwm` or locally restored OS Keychain state alone MUST NEVER authorize activation. Under the canonical `LocalHardwareWitness` (Phase 1 Local-first offline) profile, local-only restore verification MAY authorize activation offline ONLY when all of the following are independently verified: (a) the device-local monotonic hardware trust root is intact and outside the SQLite/backup/restore domain; (b) the Owner-I-governed offline sync lease is valid, finite, positive, and unexpired, with its expiry assessed using the bound non-rollbackable monotonic clock; and (c) an authenticated D-authoritative checkpoint/evidence identifying the authoritative ledger, generation or sequence, checkpoint identifier, and digest is independently obtained and verified against the restore candidate and the hardware witness binding. This LocalHardwareWitness allowance does not require an online CloudExternalWitness ACK merely to avoid a cloud deadlock; it does not permit a local HWM or restored Keychain value to substitute for the independent D-authoritative evidence. Any unverified or rollback-ambiguous restore, or any restore for which hardware-root integrity, a valid unexpired offline lease, or independent D-authoritative checkpoint/evidence cannot be verified, MUST remain in `QUARANTINE_FAIL_STOP` (canonical `QUARANTINED`) with `RestoreFenced` asserted until online Witness reconciliation and explicit Owner D / Owner I authority-guided verification, reconciliation, and recovery succeed. The two state names have identical Owner D / Owner I authority-guided recovery semantics. Every following trigger MUST enter `QUARANTINE_FAIL_STOP` and simultaneously assert `RestoreFenced`: (d) rollback or fork, including Witness `server_size < N_wit,last` or `server_size > N_local`; (e) invalid proof, identity/log-origin/continuity mismatch, epoch-CAS digest mismatch, or Witness `422 Unprocessable Entity`; (f) a missing, stale, rolled-back, unauthenticated, unavailable, inconsistent, or unbound Witness checkpoint, or a missing, timed-out, unreachable, unauthenticated, or unverifiable Witness acknowledgement; (g) exhaustion of the bounded reconciliation budget (`WITNESS_RECONCILIATION_RETRY_EXHAUSTED`); or (h) an unknown, unbounded, non-positive, or unattested backup-retention ceiling. While `QUARANTINE_FAIL_STOP` (canonical `QUARANTINED`) and `RestoreFenced` are active, restore activation, protected reads and writes, publication, index rebuilding, delivery, sync, and export MUST all be blocked. Only explicit Owner D / Owner I authority-guided verification, reconciliation, and recovery may release the single quarantine state and lift `RestoreFenced`; automatic un-fencing is prohibited. This equivalence does not transfer or alter Owner D authority over `ForgetOperation`, `ForgetFence`, or `d_fence_generation`, nor Owner I authority over `PermissionEpoch`, Witness control plane, authorization, or revocation.

1. **OS Hardware Capability Alignment (Two-Layer Model):** Because Windows does not expose a general third-party TPM 2.0 NV monotonic counter lifecycle API (and NV flash has finite wear limits) and Apple Secure Enclave does not expose a general third-party monotonic counter API, anti-rollback is split into two explicit layers:
   - **Layer 1 (Device-Local Epoch & Ratchet):** Hardware-bound OS Keychain / DPAPI / Secure Enclave sealing key ratcheted forward on every epoch advance ($K_{\text{seal}, e+1} = \mathrm{KDF}(K_{\text{seal}, e}, \text{epoch}\|\text{digest})$) sealing the local epoch checkpoint and append-only local Merkle hash chain.
   - **Layer 2 (Online Cloud State-Root Anchoring):** External C2SP `tlog-witness` v1.1.0 quorum (`tlog-policy` $k$-of-$n$ co-signatures) governed by Owner I.
2. **Dual-HWM Decoupling & Strict Global Completion Rule:** Separate `local_hwm` ($N_{\text{local}}$, local irreversible puncture and Merkle log size) from `witnessed_hwm` ($N_{\text{wit}}$, externally co-signed checkpoint size). Offline operation permits $N_{\text{local}} \ge N_{\text{wit}}$ so local Forget MUST NOT block on network I/O. **Global Forget Completion** MUST be jointly determined by Owner D and every relevant execution Owner under a completion-evidence contract accepted by all affected Owners; neither Owner D nor Owner I may declare it unilaterally. Owner D supplies the authoritative `ForgetOperation` / `ForgetFence` state and the D-domain completion predicate and evidence. Owner I retains global authorization, retention/legal-hold, external-copy policy, the global Forget target inventory, global completion criteria, and completion-assessment coordination authority. Every relevant execution Owner MUST supply its required accepted completion/erasure evidence. The independent Witness acknowledgement ($N_{\text{wit}} \ge N_{\text{local}}$), bound to D ledger identity and checkpoint, is necessary anti-rollback evidence but confers no independent authority to declare Global Forget Completion. Completion MUST also respect Owner I's current `PermissionEpoch`, authorization, and revocation authority.

**All-device offline-lease-holder gate:** Owner I MUST NOT declare Global Forget Completion while any governed device holds an unexpired, unreconciled offline sync lease (`max_offline_witness_sync_lease_ms`). Completion MUST wait until every governed device holding an active offline lease has either reconciled and attested the Forget fence or its bounded offline lease has expired or been revoked. On each affected device, lease expiry or revocation MUST locally transition to `QUARANTINE_FAIL_STOP` and simultaneously assert `RestoreFenced`, blocking all normal reads, writes, sync, restore, and export until explicit authority-guided recovery. Lease expiry or revocation is never a Forget acknowledgement or completion proof, and MUST NOT satisfy or auto-advance Global Forget Completion.
3. **Cross-Platform Durable Rename Contract:** Both `intent.wal` (this spec) and `.migration_state.json` (SQLite migration spec) MUST execute a 4-step durable rename barrier before any dependent irreversible mutation: (a) write temp file and flush file data/metadata (`fsync(2)` on Linux, `fcntl(F_FULLFSYNC)` on macOS, `FlushFileBuffers` on Windows); (b) atomic rename (`rename(2)` on POSIX, `MoveFileExW(MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH)` on Windows); (c) sync parent directory entry (`fsync(dir_fd)` on Linux, `fcntl(dir_fd, F_FULLFSYNC)` on macOS, or verified Windows `MOVEFILE_WRITE_THROUGH` / directory handle flush); (d) if any durability step fails or cannot be guaranteed, abort fail-closed and MUST NOT proceed with irreversible state changes.
4. **Ariadne Idempotent Epoch-CAS Roll-Forward (`intent.wal`):** Before mutating `brain.sqlite` or ratcheting $K_{\text{seal}}$, the coordinator MUST durably persist `Intent(intent_id, epoch+1, target_tags, new_log_leaf, new_pprf_digest)` with stable `intent_id = (d_ledger_id, epoch+1, intent_digest)` via the Cross-Platform Durable Rename Contract into `intent.wal` outside the SQLite rollback journal. Upon crash recovery, a present unfinalized `intent.wal` permits **Roll-Forward ONLY** (rollback is MUST NOT) governed by an atomic epoch-CAS ratchet rule:
   - If `current_sealed_epoch == e`: execute ratchet $K_{\text{seal}, e} \to K_{\text{seal}, e+1}$ and atomically seal `(e+1, intent_digest)`.
   - If `current_sealed_epoch == e+1` AND stored `intent_digest == intent.digest`: treat the key ratchet as already applied (MUST NOT re-ratchet) and proceed idempotently to `brain.sqlite` commit and `local_hwm` update keyed by `intent_id`.
   - If `current_sealed_epoch > e+1` OR `intent_digest` mismatches: immediately enter `QUARANTINE_FAIL_STOP`.
5. **C2SP `tlog-witness` v1.1.0 Online Reconciliation (Monotonic Lower-Bound `409` vs. `422` Fail-Stop):** Upon reconnect, the node submits `POST /add-checkpoint`:
   - **`200 OK`:** Verify co-signature and D ledger/checkpoint binding, then advance `witnessed_hwm = N_local`.
   - **`409 Conflict` with $N_{\text{wit,last}} \le \text{server\_size} \le N_{\text{local}}$:** First fetch the Witness's latest signed checkpoint $C_{\text{wit}}(\text{server\_size})$, verify its cryptographic signature, exact log origin/identity, and Merkle consistency proof from previously trusted $C_{\text{wit}}(N_{\text{wit,last}})$ to $C_{\text{wit}}(\text{server\_size})$; then verify the Merkle consistency proof from `server_size` to $N_{\text{local}}$ before resubmitting catch-up. Any signature, origin, or continuity mismatch enters `QUARANTINE_FAIL_STOP`.
   - **`server_size < N_wit,last` (Witness rollback), `server_size > N_local`, `422 Unprocessable Entity`, or invalid proof/identity:** Immediately enter `QUARANTINE_FAIL_STOP` and reject all protected reads, writes, publication, indexing, and restore activation.
   - **Bounded reconciliation retry and terminal failure:** Witness reconciliation / anti-rollback verification MUST use a finite budget of at most 5 total attempts (including the initial attempt), exponential backoff capped at 1 second per delay, and an absolute total deadline of 10 seconds per reconciliation operation. No retry may extend that deadline or reset the attempt budget. On exhaustion, transition to `QUARANTINE_FAIL_STOP` and simultaneously assert and retain `RestoreFenced`; block all normal reads, writes, sync, restore, and export, and emit the stable terminal audit/error code `WITNESS_RECONCILIATION_RETRY_EXHAUSTED`. Only explicit Owner D / Owner I authority-guided reconciliation and recovery after successful verification may clear `QUARANTINE_FAIL_STOP` and lift `RestoreFenced`; automatic retry loops, silent degradation, and automatic un-fencing are prohibited.

## 3. NIST SP 800-88 Rev.2 Cryptographic Erase, LinEra Lineage Erasure, and Rebound Restore

1. **NIST SP 800-88 Rev.2 (2025-09) Cryptographic Erase Boundary:** All persisted memory payloads MUST be encrypted via DEK envelope encryption. Physical erasure combines all-copy DEK destruction, `PRAGMA secure_delete = ON`, and derived index (FTS5 / vector) rebuild. Application-level overwrite/unlink (`BackupPurgeReceipt`) is recorded as logical/application evidence only and MUST NOT be claimed as physical media sanitization.
2. **LinEra Sound-Lineage Puncturable PRF + Fan-In Cap:** Root key state $S$ is a GGM tree puncturable PRF (PPRF) sealed under $K_{\text{seal}, e}$. Every derived object $d$ derives $k_d = \mathrm{HKDF}(k_{p_1} \| \dots \| k_{p_m} \| F(S, t_d); \texttt{"lf/lineage"} \| t_d)$ under five mandatory sound-lineage invariants: (a) every visible input that can influence $d$ MUST be recorded in its parent set; (b) parent tags MUST be deterministically sorted and deduplicated before HKDF; (c) AEAD Additional Data (AD) MUST bind both $t_d$ and the complete sorted parent tag set; (d) the **4-turn sliding-window fan-in cap** MUST constrain actual visible inputs exposed to the writer (never merely truncate recorded parents); (e) any object with missing, tampered, or unverifiable lineage MUST fail closed. Forgetting $t_s$ executes $\mathsf{Puncture}(S, t_s)$ and ratchets $K_{\text{seal}}$, rendering the entire derived closure mathematically undecryptable.
3. **Rebound Monotonic-Merge Restore Gate (Independent D & Witness Precondition):** Regular backups MUST NOT include $S_e$ or $K_{\text{seal}, e}$. Restoring an older backup $B$ MUST NEVER roll back $S_{\text{cur}}$; the gate filter-decrypts $B$ through $S_{\text{cur}}$ to drop punctured closures. Before activation, the gate MUST ALSO: (a) obtain independent D-authoritative commit/checkpoint evidence surviving outside $B$'s rollback domain; (b) verify ledger identity, namespace, and checkpoint digest; (c) bind D's commit to current independent Witness state ($N_{\text{wit}}$) and retention bounds; and (d) append `AUTHORIZED_RESTORE`. Local `witnessed_hwm` or locally restored Keychain state alone MUST NEVER authorize activation; offline/unverified restores MUST remain `QUARANTINE_FAIL_STOP` until online reconciliation succeeds.
4. **Retention Invariant & `ProjectionOwner::prove_erased` Receipt:** Before restore activation, the gate MUST validate finite, positive, catalog-evidenced `max_backup_retention_ttl` (unknown/unbounded/non-positive values fail closed) and — upon joint Owner D/I ratification — enforce `tombstone_retention_ttl > max_backup_retention_ttl`. Every storage projection (D1, D2 FTS5, D3 vector, D5 carrier) MUST implement `ProjectionOwner::prove_erased(target_scope_digest, d_fence_generation) -> ErasureProofReceipt` returning `(projection_id, d_fence_generation, verified_watermark, erased_or_punctured_digest, verified_at)`; missing or stale receipts fail closed.

## 4. Storage Protocol Closure and `SQLiteDurabilityProfile-V1` State Machine

### 4.1 Closed Protocol Discrepancies

| Discrepancy | Normative Architecture Resolution |
|---|---|
| `CommitReceipt` 14-field vs. 4-field gap | Canonical `CommitReceipt` freezes 14 required non-empty fields: `(1) receipt_id`, `(2) operation_id`, `(3) tenant_id`, `(4) partition_id`, `(5) epoch`, `(6) commit_watermark`, `(7) sub_seq`, `(8) d_fence_generation`, `(9) request_digest`, `(10) payload_digest`, `(11) state_root_digest`, `(12) committed_at_ms`, `(13) issuer_id`, `(14) authority_signature`. The 4-field minimal struct is strictly an internal non-authoritative projection and MUST NOT cross external or restore boundaries. |
| `CommitSequence` 5-tuple partial order vs. scalar `u64` | Cross-partition ordering uses the 5-tuple `(tenant_id, partition_id, epoch, commit_watermark, sub_seq)`; scalar `u64` is valid ONLY within a single `(tenant_id, partition_id, epoch)` scope and MUST NOT be compared across partitions or epochs. |
| `FileCasHwmCarrier` cross-process race & lock order | Bare read-modify-write file CAS is prohibited. Phase 1 prefers single-file `brain.sqlite` `BEGIN IMMEDIATE` (zero separate file lock); when an external `flock(intent.wal.lock)` is used, it MUST be acquired strictly BEFORE `brain.sqlite BEGIN IMMEDIATE` (never reverse), released on error/exit, and recovered via epoch-CAS roll-forward before serving traffic. |
| `scripts/ci/single_uow_allowlist.txt` 5 production exemptions | The 5 legacy exemptions registered in `scripts/ci/single_uow_allowlist.txt` are classified as Phase-1 unfreeze-deferred external implementation debt; zero new exemptions MAY be added, and all Phase-1 D1/D2/D4 writes MUST converge onto unified `SqliteUnitOfWork`. |

### 4.2 `SQLiteDurabilityProfile-V1` Short-Transaction Intent/Lease State Machine

| Current State | Event / Trigger | Next State | Mandatory Durability & Fail-Closed Action |
|---|---|---|---|
| `IDLE` | Begin Forget / epoch advance | `INTENT_WRITTEN` | Persist `intent.wal` (`intent_id`, `epoch+1`, digests) via Cross-Platform Durable Rename before any DB or key mutation. |
| `INTENT_WRITTEN` | Epoch-CAS ratchet + `BEGIN IMMEDIATE` D1/D2/D4 commit | `COMMITTED_LOCAL` | Execute idempotent epoch-CAS ratchet on $K_{\text{seal}}$, apply PPRF puncture, commit `brain.sqlite` (`WAL`, `synchronous=FULL`), advance `local_hwm` keyed by `intent_id`, unlink `intent.wal`. |
| `INTENT_WRITTEN` | Process crash / power loss | `ROLL_FORWARD_RECOVERY` | On restart, MUST idempotently roll forward `intent.wal` via epoch-CAS (never re-ratchet if `e+1` matches digest) to `COMMITTED_LOCAL`; rollback is MUST NOT. |
| `COMMITTED_LOCAL` | Online `POST /add-checkpoint` returns `200 OK` | `WITNESSED` | Verify co-signature and D ledger/checkpoint binding; advance `witnessed_hwm = N_local`. |
| `COMMITTED_LOCAL` | `409 Conflict` with `N_wit,last <= server_size <= N_local` | `COMMITTED_LOCAL` | Fetch Witness latest signed checkpoint, verify signature/origin + consistency from `N_wit,last` to `server_size` and `server_size` to `N_local`, then retry catch-up; mismatch fails closed to `QUARANTINE_FAIL_STOP`. |
| `COMMITTED_LOCAL` / `WITNESSED` | Any of: OS Keychain lacks monotonic rollback resistance; hardware trust root reset/unavailable; offline lease expired/revoked/unverifiable without authenticated `CloudExternalWitness` reconciliation; rollback/fork (`server_size < N_wit,last` or `server_size > N_local`); invalid proof or identity/log-origin/continuity mismatch; epoch-CAS digest mismatch; Witness `422`; missing/stale/rolled-back/unauthenticated/unavailable/inconsistent/unbound Witness checkpoint or missing/timed-out/unreachable/invalid Witness acknowledgement; bounded retry exhaustion (`WITNESS_RECONCILIATION_RETRY_EXHAUSTED`); or unknown/unbounded/non-positive/unattested backup-retention ceiling. | `QUARANTINE_FAIL_STOP` = canonical `QUARANTINED` (one 1:1-equivalent state; simultaneously assert `RestoreFenced`) | Immediately fail closed; block restore activation, protected reads/writes, publication, index rebuilding, delivery, sync, and export until explicit Owner D / Owner I authority-guided verification and recovery release the single quarantine state and lift `RestoreFenced`; automatic un-fencing is prohibited; never satisfies Global Forget Completion. |

### 4.3 Executable Acceptance Criteria (`SC-04`–`SC-18` Closure Matrix)

| Checkpoint | Fault / Verification Scenario | Falsifiable Pass Criterion | Status |
|---|---|---|---|
| `SC-04` | Dual-domain commit & 14-field `CommitReceipt` boundary | Every externalized commit emits all 14 frozen fields; 4-field projection rejected at restore/BMCP boundaries. | `NOT RUN` |
| `SC-05` | Cross-partition `CommitSequence` comparison | 5-tuple partial order rejects cross-partition/epoch scalar `u64` comparisons fail-closed. | `NOT RUN` |
| `SC-06` | Concurrent HWM advancement & lock order under multi-process contention | Strict `flock -> BEGIN IMMEDIATE` (or single-file UoW) yields zero lost updates, zero torn files, and zero AB-BA deadlocks. | `NOT RUN` |
| `SC-10` | Crash after `intent.wal` write or after $K_{\text{seal}}$ ratchet before SQLite commit (Offline Scenario B) | Restart rolls forward idempotently via epoch-CAS without double-ratcheting, with zero permanent deadlock and zero resurrection. | `NOT RUN` |
| `SC-12` | Online reconnect: `409` catch-up vs. Witness rollback (`server_size < N_wit,last`) vs. `422` fork | Only `N_wit,last <= server_size <= N_local` with valid proof converges; Witness rollback, `server_size > N_local`, or `422` enters `QUARANTINE_FAIL_STOP`. | `NOT RUN` |
| `SC-13` | Rebound restore of older backup $B$ + independent D/Witness & retention TTL gate | Backup $B$ filtered via $S_{\text{cur}}$ drops punctured closure; missing independent D/Witness proof or invalid/unbounded TTL keeps candidate `QUARANTINE_FAIL_STOP`. | `NOT RUN` |
| `SC-17` | LinEra sound-lineage PPRF puncture + `ProjectionOwner::prove_erased` across D1/D2/D3/D5 | Punctured source and all derived closures undecryptable; missing lineage fails closed; all projections emit verifiable `ErasureProofReceipt`. | `NOT RUN` |
| `SC-18` | `scripts/ci/single_uow_allowlist.txt` zero-growth & Phase-1 UoW convergence | Zero new allowlist entries permitted; all 5 legacy exemptions tracked for external Rust implementation closure. | `NOT RUN` |
