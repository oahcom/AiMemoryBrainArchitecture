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
- Source revision: b67716ff07f8a490e6fa0bf68d673ab184584a06
- Chinese counterpart: [离线防回滚、加密擦除与 SQLite 持久性契约](../../zh-CN/10-storage-consistency/offline-anti-rollback-erasure-and-durability-contract.md)

**Authority & Scope:** Companion pure-architecture specification under `10-storage-consistency/` closing Issue #3143 (umbrellas #1867, #1872; related #3064, #3094, #3096, #3102, #3114, #3128). Complements `09-security-governance/forget-anti-rollback-recovery-addendum.md`, `10-storage-consistency/storage-physical-consistency-contract.md`, and `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md` without modifying them. This specification defines normative contracts and falsifiable acceptance criteria only; it does not claim runtime implementation or executed test passes.

## 1. Authority Boundaries and Honest Security Model

1. **No Tenth Owner:** Per `01-system-architecture/system-boundaries.md` §16.3, **Owner D** remains the sole logical authority for `ForgetOperation`, `ForgetFence`, and monotonic `d_fence_generation`; **Owner I** governs the anti-rollback Witness control plane, retention policy, and restore adjudication; the storage execution role performs persistence, cryptographic erasure, and evidence emission only and MUST NOT mint or advance D logical generations.
2. **Honest Air-Gapped Isolation Boundary:** Under a permanently air-gapped single host subjected to a full physical snapshot rollback covering disk, OS Keychain/TPM state, and RAM simultaneously, no pure-software defense can detect rollback. The architecture explicitly bounds this threat to mandatory detection upon next online `CloudExternalWitness` reconciliation, or optional local multi-device LAN/BLE mutual attestation in Phase 2+.

## 2. Phase 1 Offline Scenario B Deadlock Resolution and Two-Layer Anti-Rollback

To eliminate permanent `QUARANTINED` deadlock when a Phase 1 Local-First single node (`brain.sqlite` + local hardware root) crashes between local D commit (`N+1`) and external Witness ACK (Scenario B in `forget-anti-rollback-recovery-addendum.md`), the system adopts **Dual-HWM decoupling**, **Ariadne deterministic roll-forward**, and a **Two-Layer Anti-Rollback Model** aligned with 2026 OS hardware constraints:

1. **OS Hardware Capability Alignment (Two-Layer Model):** Because Windows does not expose a general third-party TPM 2.0 NV monotonic counter lifecycle API (and NV flash has finite wear limits) and Apple Secure Enclave does not expose a general third-party monotonic counter API, anti-rollback is split into two explicit layers:
   - **Layer 1 (Device-Local Epoch & Ratchet):** Hardware-bound OS Keychain / DPAPI / Secure Enclave sealing key ratcheted forward on every epoch advance ($K_{\text{seal}, e+1} = \mathrm{KDF}(K_{\text{seal}, e}, \text{epoch}\|\text{digest})$) sealing the local epoch checkpoint and append-only local Merkle hash chain.
   - **Layer 2 (Online Cloud State-Root Anchoring):** External C2SP `tlog-witness` v1.1.0 quorum (`tlog-policy` $k$-of-$n$ co-signatures) governed by Owner I.
2. **Dual-HWM Decoupling:** Separate `local_hwm` ($N_{\text{local}}$, local irreversible puncture and Merkle log size) from `witnessed_hwm` ($N_{\text{wit}}$, externally co-signed checkpoint size). Offline operation permits $N_{\text{local}} \ge N_{\text{wit}}$; local Forget MUST NOT block on network I/O, while Global Forget Completion MUST still wait for $N_{\text{wit}} \ge N_{\text{local}}$ (or lease expiry/revocation per Owner I policy).
3. **Ariadne Deterministic Roll-Forward (`intent.wal`):** Before mutating `brain.sqlite` or ratcheting $K_{\text{seal}}$, the coordinator MUST persist `Intent(epoch+1, target_tags, new_log_leaf, new_pprf_digest)` via `write -> fsync -> atomic rename` to `intent.wal` outside the SQLite rollback journal. Upon crash recovery, a present unfinalized `intent.wal` permits **idempotent Roll-Forward ONLY** (re-apply puncture, advance $K_{\text{seal}}$, commit `local_hwm`, then unlink `intent.wal`). Rollback of a persisted `intent.wal` is MUST NOT, eliminating Scenario B offline self-deadlock while preserving monotonic non-resurrection.
4. **C2SP `tlog-witness` v1.1.0 Online Reconciliation (`409` Catch-Up vs. `422` Fail-Stop):** Upon reconnect, the node submits `POST /add-checkpoint`:
   - **`200 OK`:** Advance `witnessed_hwm = N_local`.
   - **`409 Conflict` with `server_size` ($\le N_{\text{local}}$):** Indicates a previously lost ACK; the client MUST recompute the Merkle consistency proof from `server_size` to $N_{\text{local}}$ and resubmit to converge automatically.
   - **`422 Unprocessable Entity`, `server_size > N_local`, or invalid consistency proof:** Proves host rollback or log fork; the node MUST immediately enter `QUARANTINE_FAIL_STOP` and reject all protected reads, writes, publication, indexing, and restore activation.

## 3. NIST SP 800-88 Rev.2 Cryptographic Erase, LinEra Lineage Erasure, and Rebound Restore

1. **NIST SP 800-88 Rev.2 (2025-09) Cryptographic Erase Boundary:** All persisted memory payloads MUST be encrypted via DEK envelope encryption. Physical erasure combines all-copy DEK destruction, `PRAGMA secure_delete = ON`, and derived index (FTS5 / vector) rebuild. Application-level overwrite/unlink (`BackupPurgeReceipt`) is recorded as logical/application evidence only and MUST NOT be claimed as physical media sanitization.
2. **LinEra Lineage-Complete Puncturable PRF + Fan-In Cap:** To prevent derived-memory leakage (summaries, facts, profiles), root key state $S$ is a GGM tree puncturable PRF (PPRF) sealed under $K_{\text{seal}, e}$. Every derived object $d$ with parent keys $k_{p_1}, \dots, k_{p_m}$ derives $k_d = \mathrm{HKDF}(k_{p_1} \| \dots \| k_{p_m} \| F(S, t_d); \texttt{"lf/lineage"} \| t_d)$ bound into AEAD Additional Data (AD). Forgetting source $t_s$ executes $\mathsf{Puncture}(S, t_s)$ and ratchets $K_{\text{seal}, e} \to K_{\text{seal}, e+1}$, rendering the entire derived closure (including historical backups and SQLite freelist pages) mathematically undecryptable. Compilation MUST enforce a **4-turn sliding-window lineage fan-in cap** to bound collateral erasure blast radius.
3. **Rebound Monotonic-Merge Restore Gate:** Regular backups MUST NOT include $S_e$ or $K_{\text{seal}, e}$. Restoring an older backup $B$ MUST NEVER roll back $S_{\text{cur}}$; the restore gate MUST filter-decrypt $B$ through $S_{\text{cur}}$ (silently dropping any punctured closure), verify `witnessed_hwm` and retention bounds, and append an `AUTHORIZED_RESTORE` audit record before activation.
4. **Retention Invariant & `ProjectionOwner::prove_erased` Receipt:** Before restore activation, the restore gate MUST validate finite, positive, catalog-evidenced `max_backup_retention_ttl` (unknown/unbounded/non-positive values fail closed) and — upon joint Owner D/I ratification — enforce `tombstone_retention_ttl > max_backup_retention_ttl`. Every storage projection (D1, D2 FTS5, D3 vector, D5 carrier) MUST implement `ProjectionOwner::prove_erased(target_scope_digest, d_fence_generation) -> ErasureProofReceipt` returning `(projection_id, d_fence_generation, verified_watermark, erased_or_punctured_digest, verified_at)`; missing or stale receipts fail closed.

## 4. Storage Protocol Closure and `SQLiteDurabilityProfile-V1` State Machine

### 4.1 Closed Protocol Discrepancies

| Discrepancy | Normative Architecture Resolution |
|---|---|
| `CommitReceipt` 14-field vs. 4-field gap | Canonical `CommitReceipt` freezes 14 fields (identity, scope, `d_fence_generation`, `commit_watermark`, digests, timestamps, authority signature); 4-field minimal receipt is strictly a non-authoritative internal projection and MUST NOT cross external or restore boundaries. |
| `CommitSequence` 5-tuple partial order vs. scalar `u64` | Cross-partition ordering uses the 5-tuple `(tenant_id, partition_id, epoch, commit_watermark, sub_seq)`; scalar `u64` is valid ONLY within a single `(tenant_id, partition_id, epoch)` scope and MUST NOT be compared across partitions or epochs. |
| `FileCasHwmCarrier` cross-process race | Bare read-modify-write file CAS is prohibited; HWM updates MUST use atomic `intent.wal` (`write -> fsync -> rename`) serialized under an exclusive advisory file lock (`flock`) or single-file `brain.sqlite` `BEGIN IMMEDIATE` transaction. |
| `single_uow_allowlist.txt` 5 production write exemptions | All 5 production write-transaction exemptions are classified as Phase-1 unfreeze-deferred implementation debt; no new exemptions MAY be added, and all Phase-1 D1/D2/D4 writes MUST converge onto unified `SqliteUnitOfWork`. |

### 4.2 `SQLiteDurabilityProfile-V1` Short-Transaction Intent/Lease State Machine

| Current State | Event / Trigger | Next State | Mandatory Durability & Fail-Closed Action |
|---|---|---|---|
| `IDLE` | Begin Forget / epoch advance | `INTENT_WRITTEN` | Persist `intent.wal` (`write -> fsync -> atomic rename`) before any DB or key mutation. |
| `INTENT_WRITTEN` | Acquire `BEGIN IMMEDIATE` + execute puncture & D1/D2/D4 commit | `COMMITTED_LOCAL` | Apply PPRF puncture, ratchet $K_{\text{seal}}$, commit `brain.sqlite` (`WAL`, `synchronous=FULL`), advance `local_hwm`, unlink `intent.wal`. |
| `INTENT_WRITTEN` | Process crash / power loss | `ROLL_FORWARD_RECOVERY` | On restart, MUST idempotently roll forward `intent.wal` to `COMMITTED_LOCAL`; rollback is MUST NOT. |
| `COMMITTED_LOCAL` | Online `POST /add-checkpoint` returns `200 OK` | `WITNESSED` | Persist co-signed checkpoint and advance `witnessed_hwm = N_local`. |
| `COMMITTED_LOCAL` | `409 Conflict` with `server_size <= N_local` | `COMMITTED_LOCAL` | Recompute Merkle consistency proof from `server_size` and retry submission. |
| `COMMITTED_LOCAL` / `WITNESSED` | `422 Unprocessable Entity`, `server_size > N_local`, invalid proof, or expired offline lease | `QUARANTINE_FAIL_STOP` | Immediately fail closed; reject protected reads, writes, publication, rebuild, and restore activation. |

### 4.3 Executable Acceptance Criteria (`SC-04`–`SC-18` Closure Matrix)

| Checkpoint | Fault / Verification Scenario | Falsifiable Pass Criterion | Status |
|---|---|---|---|
| `SC-04` | Dual-domain commit & 14-field `CommitReceipt` boundary | Every externalized commit emits all 14 canonical fields; 4-field projection rejected at restore/BMCP boundaries. | `NOT RUN` |
| `SC-05` | Cross-partition `CommitSequence` comparison | 5-tuple partial order rejects cross-partition/epoch scalar `u64` comparisons fail-closed. | `NOT RUN` |
| `SC-06` | Concurrent HWM advancement under multi-process contention | Serialized `intent.wal` / `BEGIN IMMEDIATE` produces zero lost updates or torn HWM files. | `NOT RUN` |
| `SC-10` | Crash after `intent.wal` write before `brain.sqlite` commit (Offline Scenario B) | Restart rolls forward deterministically to `COMMITTED_LOCAL` with zero permanent deadlock and zero resurrection. | `NOT RUN` |
| `SC-12` | Online reconnect after lost Witness ACK (`409`) vs. rollback fork (`422`) | `409` with `server_size <= N_local` converges via consistency proof; `422` or `server_size > N_local` enters `QUARANTINE_FAIL_STOP`. | `NOT RUN` |
| `SC-13` | Rebound restore of older backup $B$ + retention TTL gate | Backup $B$ filtered via $S_{\text{cur}}$ drops punctured closure; invalid/unbounded TTL or `tombstone_retention_ttl <= max_backup_retention_ttl` (post-ratification) fails closed. | `NOT RUN` |
| `SC-17` | LinEra PPRF puncture + `ProjectionOwner::prove_erased` across D1/D2/D3/D5 | Punctured source and derived closure undecryptable; all projections emit verifiable `ErasureProofReceipt` or fail closed. | `NOT RUN` |
| `SC-18` | `single_uow_allowlist.txt` zero-growth & Phase-1 UoW convergence | Zero new allowlist entries permitted; all 5 legacy exemptions tracked for external Rust implementation closure. | `NOT RUN` |
