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
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3228"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "English mirror of Forget T2 streaming verification, vector scan bounds, and AIMBV1 binary encoding contract (#3228)."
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
    source: "10-storage-consistency/forget-t2-streaming-and-vector-binary-encoding-contract.md"
    en: null
    zh-CN: "docs/zh-CN/10-storage-consistency/forget-t2-streaming-and-vector-binary-encoding-contract.md"
---
# Forget T2 Streaming Verification, Vector Scan Bounds, and Binary Encoding Contract

- Source: [Normative source specification](../../../10-storage-consistency/forget-t2-streaming-and-vector-binary-encoding-contract.md)
- Source revision: 0d4a1c28cf811934550a2d6f5b05a17bea2aa32d
- Chinese counterpart: [Forget T2 流式恒定内存验真、向量分区扫描容量边界与二进制编码契约](../../zh-CN/10-storage-consistency/forget-t2-streaming-and-vector-binary-encoding-contract.md)

**Authority & Scope:** Companion pure-architecture contract under `10-storage-consistency/` tracking Issue #3228 (pure-architecture replacement for #3136), anchored to `origin/release/2026-12-09` (`9d81638ecac5920e8da727368d603fe0273b8f14`). Couples schema evolution to B1 (#3225) and explicitly preserves A4 (#3222) `IndexWatermark` / `IndexAuthoritySnapshot` boundaries as a pure-architecture Owner D (Storage & Consistency) and Owner I (Security & Governance) contract without modifying `storage-physical-consistency-contract.md` or referencing implementation source trees as authority.

## 1. Forget T2 Streaming Constant-Memory Verification and Snapshot Concurrency

1. **Replacement of Whole-File Read (Owner D / Owner I Forget T2 Verification Boundary):** Whole-file memory buffering loads entire database files and sidecars into memory, creating OOM risk. Implementations MUST replace whole-file reading with a fixed **`64 KiB`** streaming buffer, an overlap window of `canary_len - 1` across chunk boundaries with deduplicated match-start offsets, and a maximum `canary` length cap of **`4096 B`** so peak verification memory remains strictly O(1).
2. **SQLite Snapshot & Write-Quiescence Precondition:** Before scanning any SQLite carrier, the verifier MUST satisfy one of two consistency preconditions: (a) execute an exclusive write-quiesce `wal_checkpoint(TRUNCATE)` (`busy == 0`, zero remaining WAL frames) and maintain a verifiable exclusive write-quiesce barrier across the entire `64 KiB` streaming scan window (rejecting concurrent writes, symmetric with Section 1.3(b)); or (b) materialize an isolated consistent snapshot copy (such as via `sqlite3_backup`) and run the streaming scan against that snapshot copy, eliminating any concurrent-write consistency gap during the scan.
3. **External File Primary Barrier & Secondary Integrity Check:** Because `(inode, mtime_ns, size_bytes)` alone cannot detect equal-length in-place overwrites with forged or restored `mtime`, scanning any external file carrier MUST satisfy one of two primary preconditions:
   - **(a) Immutable Snapshot Copy:** Create an immutable snapshot copy via an atomic CoW/filesystem snapshot or under a verifiable exclusive write-quiesce barrier held throughout copy acquisition, verify its digest, and run the `64 KiB` streaming scan on that snapshot; or
   - **(b) Exclusive Write-Quiesce Barrier:** Hold a verifiable exclusive write-quiesce barrier across the entire streaming scan window, rejecting concurrent writes.
   The `(inode, mtime_ns, size_bytes)` tuple is downgraded strictly to a **secondary integrity check**.
4. **Fail-Closed Concurrent Mutation Handling:** If the primary barrier fails, concurrent mutation is detected mid-scan, or any field of `(inode, mtime_ns, size_bytes)` changes between pre-scan and post-scan checks, the verifier MUST fail closed with `ConcurrentMutationDetected` (re-scanning only within bounded retries or blocking) and MUST NOT emit torn or overwritten verification results.

## 2. Vector Partition Scan Capacity Bounds (Owner D / Owner F Derived-Index Query Boundary)

1. **Explicit Request-Level `max_scan_docs` Bound:** Queries against the `vector_documents` partition under Owner F's derived-index projection boundary MUST enforce an explicit per-request `max_scan_docs` bound with frozen parameters:
   - `default = 4096`
   - `min = 1`
   - `hard_max = 16384`
2. **Fail-Closed Overflow Semantics:** When a partition scan exceeds `max_scan_docs` (or a caller requests `max_scan_docs < 1` or `> 16384`), the query MUST fail closed with `ScanLimitExceeded` and MUST NOT silently truncate and return partial results.
3. **Non-Bypassable Authority & Orthogonality:** Authorization, `Memory`/`Version`-level ForgetFence checks, and A4 (#3222) `IndexWatermark` / `IndexAuthoritySnapshot` validation remain mandatory and MUST NOT be bypassed by scan bounds or binary encoding.

## 3. Vector Binary Encoding (`AIMBV1`) and Lossless Dual-Format Rollback Boundary

1. **Frozen Binary Layout:** Vector embeddings MUST use a 12-byte fixed header followed immediately by a Little-endian IEEE-754 `f32` (`binary32`) array:
   - `magic = b"AIMBV1"` (6 bytes)
   - `format_version = 1u8` (1 byte)
   - `flags = 0u8` (1 byte)
   - `dim: u32 LE` (4 bytes)
   - Payload: `dim` Little-endian IEEE-754 `f32` values (`4 * dim` bytes)
2. **Capacity and Numeric Validation:** Implementations MUST enforce `max_dim = 16384`, maximum BLOB byte length **`65548 B`** (`12 + 16384 * 4`), exact length equality `byte_len == 12 + dim * 4`, and MUST reject any `NaN` or `Infinity` non-finite value.
3. **Single-Authority Writes & Dual-Format Read Compatibility:** New writes MUST write only the `AIMBV1` BLOB format (dual-writing JSON and BLOB is strictly forbidden; Owner D background Forget retry policies remain orthogonal). Read paths MAY decode legacy JSON rows until `user_version` upgrade completes under B1 (#3225).
4. **Lossless Rollback Boundary Around `MigrationCommitted`:**
   - **Before `MigrationCommitted` (Zero Post-Migration BLOB Writes):** Rollback MUST restore 100% losslessly from the verified pre-migration snapshot.
   - **After `MigrationCommitted` with New BLOB Writes:** Direct snapshot replay or in-place downgrade is strictly forbidden and MUST fail closed. Rollback after new BLOB writes MUST enter a `RestoreFenced` write-quiesce barrier and execute an explicit offline reverse-export tool that converts every BLOB record back to canonical JSON before switching schema version, guaranteeing zero data loss.

## 4. Machine-Checkable State Transitions and Negative Verification Matrix

### 4.1 Streaming Scan and Encoding Migration State Machine

| Current State | Event / Condition | Next State | Normative Outcome |
|---|---|---|---|
| `ScanArmed` | SQLite `wal_checkpoint(TRUNCATE)` (`busy == 0`, zero WAL frames) with full-scan exclusive write-quiesce barrier OR isolated `sqlite3_backup` snapshot, OR external atomic/quiesced immutable snapshot / full-scan exclusive write-quiesce barrier active; `canary <= 4096 B` | `ScanCompleted` | O(1) `64 KiB` scan finishes with secondary `(inode, mtime_ns, size_bytes)` unchanged |
| `ScanArmed` | Primary barrier lost, or `(inode, mtime_ns, size_bytes)` changed | `ConcurrentMutationDetected` | Fail closed; reject torn verification result |
| `MigrationPrepared` | JSON->BLOB upgrade not yet past `MigrationCommitted`, no new BLOB writes | `MigrationRolledBack` | 100% lossless rollback from pre-migration snapshot |
| `MigrationCommitted` | Post-commit new BLOB writes exist; direct downgrade attempted | `RestoreFenced` | Fail closed; require `RestoreFenced` + offline reverse-export to canonical JSON |

### 4.2 Negative Verification Matrix

| Case ID | Input Precondition | Violation / Fault Condition | Expected Fail-Closed Outcome |
|---|---|---|---|
| `VEC-NEG-01` | Forget T2 streaming verification invoked (Owner D/I boundary) | `canary` length `> 4096 B` | Reject (`InvalidCanaryLength`); fail closed before scanning |
| `VEC-NEG-02` | `canary` spans two `64 KiB` chunks | Overlap window (`canary_len - 1`) omitted or duplicate offset counted | Must detect exact cross-chunk boundary match once without OOM |
| `VEC-NEG-03` | External file scan without immutable copy or write-quiesce | Equal-length overwrite during scan or `(inode, mtime_ns, size_bytes)` drift | Fail closed (`ConcurrentMutationDetected`); no result emitted |
| `VEC-NEG-04` | Vector partition contains `> max_scan_docs` rows (Owner D/F query boundary) | Query exceeds `max_scan_docs` (default `4096`, hard max `16384`) | Reject (`ScanLimitExceeded`); MUST NOT silently truncate |
| `VEC-NEG-05` | Vector payload contains `NaN` or `Infinity` | Non-finite IEEE-754 `f32` element in BLOB | Reject (`NonFiniteVectorValue`); refuse persistence and search |
| `VEC-NEG-06` | Vector BLOB has wrong `magic`/`format_version`/`flags` or `byte_len != 12 + dim * 4` or `dim > 16384` | Header or length mismatch | Reject (`InvalidVectorBinaryFormat`); fail closed |
| `VEC-NEG-07` | Migration past `MigrationCommitted` with new BLOB writes | Attempt direct snapshot replay or in-place downgrade | Reject (`RestoreFenced`); require offline reverse-export to JSON |
