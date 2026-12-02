---
document_metadata:
  domain: consistency-recovery
  role: design-specification
  steward: "user-authorized operator (delegated by account owner)"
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
      last_verification_note: "Candidate gap analysis and minimal Port design only; no backend conformance, crash-recovery or erasure evidence is claimed."
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: "FTS5 admission gap analysis and minimal memory-storage retrieval Port design candidate"
    canonical_scope_id: "consistency-recovery/fts5-port-gap-and-design"
    canonical_scope_keywords:
      - fts5
      - external-content-index
      - retrieval-port
      - forget-erasure
      - storage-consistency
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

CANDIDATE Architecture Review Draft

**Status:** CANDIDATE
**Evidence baseline:** `origin/main = 91c1645bfc`
**Evidence date:** 2026-12-02
**Scope:** `memory-storage` public Port, SQLite FTS5 retrieval projection, Forget-erasure consistency, and FTS5 architectural admission.
**Implementation constraint:** This design does not modify `crates/`, does not provide Rust implementation patches, and does not claim that any unfulfilled acceptance checkpoint has passed.

**Evidence labels**

| Label | Meaning |
|---|---|
| Measured | Directly confirmed by the repository facts supplied for this review |
| Inferred | Architectural conclusion or target design derived from measured facts |
| Pending calibration | Not yet measured; requires subsequent experiments |
| UNVERIFIABLE | Insufficient current evidence to determine acceptance |

---

## 1. Review Conclusion and Design Boundaries

### 1.1 Overall Conclusion

FTS5 = TO_VALIDATE

**Measured conclusion:** The current FTS5 implementation provides SQLite retrieval functionality, watermarks, Strict/NonStrict consistency modes, Scope filtering, and Fence suppression logic. However, it does not provide a public retrieval Port consumable through `memory-storage`.

Three independent architectural blockers remain:

1. **Missing Port:** `MemoryStorage` is the only public Storage trait in `memory-storage`. There is no retrieval or indexing interface. The current CLI directly invokes methods on the concrete `SqliteMemoryStorage` type.
2. **Non-compliant index shape:** The current `memories_fts` table is a self-contained FTS5 virtual table. It has no `content=` or `content_rowid=` binding and duplicates claims JSON.
3. **Incomplete Forget physical-erasure path:** Forget only suppresses retrieval through query predicates. There is no per-record FTS5 index deletion path. A full-table DELETE during rebuild cannot prove physical-erasure consistency for individual Forget operations.

Consequently:

- Existing `fts5.rs` unit tests cannot substitute for SC-04..18 backend-wide evidence.
- The current index implementation cannot be considered compliant with the Owner's external-content index requirement.
- Logical invisibility cannot be equated with completed physical erasure.
- Adding a Port is architectural completion, not automatic authorization to promote FTS5.
- FTS5 remains `TO_VALIDATE` whenever any mandatory promotion condition fails or remains UNVERIFIABLE.

### 1.2 The Owner Ruling Is the Governing Constraint

**Measured:**

The Owner's original FTS5 ruling states:

> FTS5 remains an external-content index candidate and may be merged with concurrent tests.

Automatic promotion from `TO_VALIDATE` to `DECIDED` requires all three conditions:

1. All SC-04..18 checkpoints pass.
2. All TAB-G1..G5 gates pass.
3. Forget-erasure consistency passes.

These conditions form a logical AND, not an alternative selection.

**Interpretation:**

- Passing SC-04..18 cannot substitute for the external-content index requirement.
- Document freeze under TAB-G1..G5 cannot substitute for runtime consistency evidence.
- Passing FTS5 unit tests cannot substitute for Forget physical-erasure proof.
- An individually CLOSED checkpoint cannot establish that the entire SC range has passed.
- FTS5 remains `TO_VALIDATE` if any mandatory condition fails or is UNVERIFIABLE.

### 1.3 Design Boundaries

This design specifies only:

- The public Port to be added to `memory-storage`.
- External-content index semantics required of the SQLite FTS5 implementation.
- Incremental projection, rebuild, and watermark semantics.
- Scope, Fence, Forget, and partition-isolation requirements.
- How callers consume the abstract Port.
- How tests and acceptance evidence are attributed.
- Machine-verifiable criteria for automatic promotion.

This design does not specify:

- Any change to D's Fence/Cursor issuance authority.
- Any change to I's PermissionEpoch authority.
- Any change to E's compilation acceptance authority.
- Any change to G's ContextVersion, Delivery, or Applied authority.
- A replacement protocol for cross-resource transactions.
- Direct modifications to the current `crates/`.
- Performance or physical-page-reclamation guarantees without measurements.

**Hard constraint: D remains the sole logical Fence/Cursor issuer.** FTS5 watermarks may record applied authoritative cursors but must never independently generate or advance logical Fence authority.

---

## 2. Port Gap Analysis

The following assessment is based on the repository facts supplied for this review.

| Capability | Current `fts5.rs` state | Current public `memory-storage` Port state | Gap | Required completion |
|---|---|---|---|---|
| Schema initialization | Provides `init_fts5_schema(&Connection)` | No index Schema method | SQLite-specific initialization is outside the public Port lifecycle contract | Add an index initialization method with idempotency, Schema version, and failure semantics |
| Single-record index write | Provides `upsert_fts5_entry`; actual operation is plain INSERT | No index-write method | Method name does not match behavior; repeated writes may create duplicate records | Add idempotent projection writes addressed through external-content table rowids |
| Incremental indexing | Provides individual writes and watermark advancement | No incremental projection method | Applied cursors cannot be expressed through an abstract Port | Add incremental application with authoritative cursors and projection changes |
| Full rebuild | Provides `rebuild_fts5_index`, performing a full-table DELETE followed by a memories scan | No rebuild method | Rebuild cannot be invoked by generic consumers; full clearing increases concurrency risks | Add partition-scoped rebuild with explicit snapshot and switching boundaries |
| Watermark read | Provides `fts5_watermark` | None | Callers cannot inspect index progress through the Port | Add a watermark read method |
| Watermark write | Provides `advance_fts5_watermark` | None | No public cursor advancement protocol | Add a constrained advancement method |
| Watermark anti-rollback | Checks generation and canonical cursor rollback | None | Anti-rollback semantics are not part of the public contract | Include generation, canonical cursor, lifecycle cursor, and Schema version in the public contract |
| Strict retrieval | Returns `StaleVersion` when watermark is missing or Schema is incompatible | None | No generic retrieval entry point | Add a retrieval method with a consistency mode |
| NonStrict retrieval | Continues retrieval and marks results `Partial` | None | Partial-result semantics cannot be consumed consistently across implementations | Include completeness in the response type |
| Scope filtering | Filters before SQL LIMIT and performs application-level fallback checks | No retrieval Port | Security filtering rules are absent from the public contract | Require SQL-side filtering before LIMIT and application-level fallback checks |
| Fence filtering | Performs SQL and application-level checks for both Memory and Version fences | `MemoryStorage` provides Forget but no index integration | Forget is not linked to index lifecycle | Add projection invalidation and erasure obligations after Forget |
| Forget consistency | Individual Forget leaves physical FTS content present | Forget returns the original fence sequence | Only logical suppression is guaranteed; physical index deletion is not | Add projection-deletion semantics and an atomicity or recoverable-handoff protocol |
| Partition isolation | Request and watermark include `partition_id` | No index partition concept | Partition isolation is not a generic contract | Bind every Port method explicitly to a partition |
| Error semantics | SQLite methods use the existing storage error system | 13 `StorageError` variants | Index unavailability, lag, and partial-result semantics are not explicitly distinguished | Prefer existing variants; introduce dedicated variants only when necessary |
| Transaction boundaries | Individual writes use Immediate; rebuild deletes and rebuilds in one transaction, then advances watermark separately | Existing MemoryStorage has commit/publication methods but no index transaction contract | Projection data and watermark are not guaranteed to share one commit boundary | Incremental application and watermark advancement must share a transaction; rebuild requires atomic switching |
| External-content binding | No `content=` or `content_rowid=` | No index-shape requirement | Violates the external-content admission requirement | Bind FTS5 to the canonical content table |
| Content authority | FTS5 stores claims JSON itself | Memory/Version are existing storage data objects | Duplicate content authority and residual-data risks | Eliminate duplicated content storage and retain only derived index data |
| Consumability | Public methods are attached to `SqliteMemoryStorage` | Only `MemoryStorage` exists | CLI directly depends on the concrete SQLite type | Add an independent `MemorySearchPort` implemented by SQLite |
| Automatic-promotion evidence | 27 FTS5 unit tests | No unified acceptance interface | Unit-test names conflict numerically with backend SC identifiers | Separate index-specific tests from backend SC evidence and maintain independent Gate checklists |

### 2.1 Specific Assessment of the Existing Implementation

**Measured:**

- Current `upsert_fts5_entry` does not implement actual UPSERT semantics.
- Current rebuild has only one full-table `DELETE FROM memories_fts`.
- Watermark advancement occurs after the rebuild transaction commits.
- Search applies filtering in both SQL and application code.
- The CLI is the only known consumer.
- Neither `memory-context` nor `memory-compiler` has a recorded FTS5 or retrieval-Port consumer.

**Inferred:**

The existing implementation can serve as a functional prototype for a SQLite adapter, but it cannot be considered a completed cross-module Port.

---

## 3. Minimal Port Design

### 3.1 Trait Name and Boundary

**Target public trait: `MemorySearchPort`.**

A separate trait is preferred over adding retrieval methods directly to the existing `MemoryStorage` trait for the following reasons:

1. `MemoryStorage` currently handles Memory lifecycle, version commits, publication, Forget, and change retrieval.
2. FTS5 is a rebuildable derived retrieval projection, not authoritative Memory storage.
3. A retrieval index may lag, become invalid, require rebuilding, or become temporarily unavailable. Its lifecycle differs from Memory commits.
4. A separate trait prevents SQLite-specific capabilities from becoming mandatory capabilities of every Storage backend.
5. Future non-FTS5 retrieval implementations can follow the same retrieval contract.

**Inferred:** `SqliteMemoryStorage` may implement both `MemoryStorage` and `MemorySearchPort`. This does not make their transaction or authority semantics identical.

### 3.2 Public Value Types

The following public value types are proposed:

| Type | Target fields/semantics | Constraints |
|---|---|---|
| `SearchIndexWatermark` | Partition, generation, applied canonical cursor, applied lifecycle cursor, Schema version | Records applied positions only; does not issue authoritative cursors |
| `SearchConsistencyMode` | Strict, NonStrict | Corresponds to the two existing consistency modes |
| `SearchCompleteness` | Complete, Partial | Explicitly identifies response completeness |
| `MemorySearchRequest` | Partition, query, limit, consistency | Must include explicit authorization Scope input |
| `MemorySearchHit` | Memory ID, Version ID, matched content result or content reference | Content must originate from the canonical table, not FTS-owned content |
| `MemorySearchResponse` | Hits, completeness, applied watermark | Returns retrieval results and index progress |
| `SearchProjectionChange` | Projection operation, Memory/Version identifiers, rowid or stable mapping identifier, authoritative change cursor | Must support idempotent replay |
| `SearchRebuildRequest` | Partition, target canonical cursor, target lifecycle cursor | Bound to a consistent authoritative snapshot |
| `SearchIndexStatus` | Watermark, Schema compatibility, serviceability | Supports Strict decisions and operational inspection |

**Pending calibration:** The actual mapping between `memory_id`, `version_id`, and canonical table rowids, as well as the suitability of the current memories/versions schema for direct FTS5 external-content binding, has not been supplied. Therefore, no specific rowid mapping field may be presented as an existing repository fact.

### 3.3 Method Contracts

The following table describes target method parameters and return semantics. It is not Rust implementation code.

| Method | Parameter semantics | Return semantics | Mandatory guarantees |
|---|---|---|---|
| `initialize_search_index` | Schema version and index configuration | Initialization result | Idempotent; must not overwrite authoritative data; incompatible Schema must fail closed |
| `apply_search_projection` | Partition, projection-change set, authoritative cursor, lifecycle cursor | New watermark | Changes and watermark must commit in the same Immediate transaction |
| `rebuild_search_index` | Partition, canonical cursor, lifecycle cursor | Rebuilt watermark | Must use one authoritative snapshot; must not expose a partial index |
| `read_search_watermark` | Partition | `Option<SearchIndexWatermark>` | Explicitly returns None when absent |
| `advance_search_watermark` | Partition and target watermark | Committed watermark | Rejects generation/cursor rollback; cannot independently fabricate authoritative progress |
| `search_memories` | Retrieval request and caller-authorized Scope | Retrieval response | Scope, Lifecycle, and Fence filtering precede LIMIT; returns completeness |
| `delete_search_projection` | Partition, Memory/Version identifier, Forget fence | Deletion result and applied position | Idempotent; must not make forgotten data visible again |
| `search_index_status` | Partition | Index status | Distinguishes missing, lagging, Schema-incompatible, and serviceable states |

### 3.4 Method Responsibilities

#### A. `initialize_search_index`

**Target semantics:**

- Initialize the external-content FTS5 Schema.
- Verify the FTS5 virtual table's `content=` and `content_rowid=` bindings.
- Verify that the required synchronization mechanism exists.
- Verify the index Schema version.
- Must not automatically declare the watermark caught up.
- Must not generate new Fence/Cursor values during initialization.

**Acceptance:**

- Repeated initialization does not recreate or damage the existing index.
- Incorrect external-content bindings fail closed.
- Schema incompatibility cannot silently be treated as a normal index under NonStrict mode.

#### B. `apply_search_projection`

**Target semantics:**

- Apply incremental changes in authoritative change order.
- Give every change a stable identity to support idempotent replay.
- Update the index and watermark in the same transaction.
- Never mark an unapplied projection position as applied.
- Process Forget by deleting the index entry or performing equivalent external-content synchronization.

**Critical transaction boundary:**

The following steps must execute in the same SQLite `Immediate` transaction:

1. Validate partition and target cursor.
2. Validate the current authoritative visibility of the relevant Memory/Version.
3. Apply INSERT, UPDATE, or DELETE projection changes.
4. Apply necessary deletion commands or trigger effects.
5. Update the corresponding watermark.
6. Commit the transaction.

If any step fails, both index changes and watermark updates must roll back together.

#### C. `rebuild_search_index`

**Target semantics:**

Rebuild is a derived-index recovery operation, not a rewrite of Memory truth.

Rebuild must:

- Obtain a consistent canonical/lifecycle snapshot.
- Exclude Forgotten and fenced Memory/Version records.
- Handle concurrent inserts, updates, and Forget operations during rebuilding.
- Prevent an older rebuild result from overwriting a newer watermark.
- Ensure that the rebuilt result and watermark correspond to the same provable snapshot position.

**Transaction ruling:**

The current implementation performs:

`DELETE + scan + INSERT + COMMIT`, followed by a separate watermark advancement.

This introduces an intermediate state in which index data has committed but the watermark has not advanced.

The target design should prefer:

- Completing rebuild data and watermark updates in the same transaction; or
- Building a shadow index and atomically switching the index and watermark in one transaction.

Rebuild data commit and watermark advancement must not remain two independent success steps without a recovery protocol.

If rebuilding requires a long-running transaction, a verifiable generation/shadow-index switching protocol must be introduced. A single full-table DELETE is insufficient.

#### D. `read_search_watermark` and `advance_search_watermark`

**Target semantics:**

The watermark must preserve at least:

- `partition_id`
- `generation`
- `applied_canonical_cursor`
- `applied_lifecycle_cursor`
- `schema_version`

It must reject:

- Generation rollback.
- Canonical cursor rollback.
- Lifecycle cursor rollback.
- Unverified Schema-version changes.
- Treating a local SQLite auto-increment sequence as D's authoritative cursor.

`advance_search_watermark` should be available only through an internal transactional path, or must require verifiable evidence of applied projection changes. It must not be an unrestricted interface for arbitrary callers.

**Important distinction:** Watermark monotonicity constrains index projection progress. It does not grant logical Fence issuance authority.

#### E. `search_memories`

**Target semantics:**

- Strict: Missing, stale, or incompatible watermarks must return an error. Incomplete indexes must never be presented as complete.
- NonStrict: Available results may be returned, but completeness must explicitly be `Partial`.
- Scope: Filter before SQL LIMIT.
- Lifecycle: Exclude Forgotten records.
- Fence: Apply authoritative Fence checks at both Memory and Version levels.
- Retain application-level secondary validation.
- Read returned content from the canonical content table.
- Preserve the current 1..=1000 limit protection unless a later API version explicitly changes it.

Strict completeness must be defined relative to the request's specified authoritative snapshot and watermark semantics. The mere presence of a watermark cannot establish completeness.

### 3.5 Error Type Mapping

**Ruling: Prefer reusing the existing `StorageError` in the first phase. Do not immediately add variants.**

| Failure semantics | Preferred existing variant | Mapping rationale |
|---|---|---|
| Not found or currently invisible | `NotFoundOrNotVisible` | Matches existing read semantics |
| Watermark or generation rollback | `StaleVersion` | Represents stale version/progress |
| Invalid or incompatible Schema | `InvalidSchema` | Existing Schema error |
| Scope mismatch | `ScopeMismatch` | Existing authorization-scope error |
| Insufficient permission | `PermissionDenied` | Existing permission semantics |
| Access after Forget | `Forgotten` | Existing terminal-state semantics |
| Projection transaction cannot start or complete | `TransactionUnavailable` | Matches existing transaction errors |
| Watermark/index-state conflict | `PublicationStateConflict` or `StaleVersion` | Must be selected according to the actual conflict semantics, not mixed arbitrarily |
| Conflicting replay content | `IdempotencyConflict` | Existing idempotency-conflict semantics |

A generic `SearchError` is not recommended. Partial results must not be represented as errors. Partial is a normal response-completeness state.

If later evidence demonstrates the need to distinguish:

- An unavailable index.
- An existing but lagging index.

Dedicated variants such as `SearchIndexUnavailable` and `SearchIndexLagging` may be introduced in a separate API version.

Adding enum variants affects existing exhaustive-match consumers. It cannot be described as universally source-compatible for all existing Rust callers. Compatibility risks must be controlled through:

1. An explicit versioning policy.
2. Updating all exhaustive matches.
3. Adding serialization-compatibility tests, if this type has a serialization contract.
4. Preserving the original 13 variants and their original semantics.

**Inferred:** Reusing existing errors in the first phase is more favorable to stability of the current public surface.

### 3.6 Mandatory External-Content Index Shape

Current implementation does not conform

**Target: FTS5 is an external-content index, not an independent content source of truth.**

The implementation must satisfy:

- Use FTS5 `content=` to bind the canonical content table.
- Use an explicit `content_rowid=` binding to that table's stable rowid.
- Stop duplicating claims JSON in FTS5-owned content storage.
- Maintain only the inverted index required for retrieval.
- Treat Memory/Version content in the canonical table as authoritative.
- Provide complete index synchronization for external-content table INSERT, UPDATE, and DELETE operations.
- Ensure that old tokens are no longer retrievable after Forget.

**Measured gap:** Current `memories_fts` has neither `content=` nor `content_rowid=` and duplicates claims JSON in `content_text`.

**Inferred:** This duplication must be eliminated. If it cannot be eliminated immediately, it must explicitly be downgraded to a non-authoritative derived copy and must not be described as satisfying the external-content ruling.

---

## 4. Forget-Erasure Consistency

### 4.1 Three Operations Must Be Distinguished

External-content FTS5 contains two different data objects:

1. The canonical external-content table, which stores actual Memory/Version content.
2. The FTS5 inverted index, which stores structures used for full-text matching.

Deleting an external-content row does not necessarily mean that the corresponding tokens have been removed from the inverted index. Deleting inverted-index entries does not mean that canonical content has been deleted.

| Operation | Object | Actual semantics | Physical-erasure evidence strength |
|---|---|---|---|
| `DELETE FROM memories_fts` | FTS5 virtual table | Must not be treated as a general per-record deletion protocol for external-content mode; actual SQLite/FTS5 behavior must be verified | Insufficient by itself |
| FTS5 `'delete'` command | Inverted index | Removes corresponding index entries using the original rowid and original indexed-column values | Can establish logical index-entry deletion; cannot establish that database files, WAL, old pages, or media copies are unrecoverable |
| `VACUUM` | SQLite database file | Rebuilds the database file and may reclaim reusable space | Provides file-rebuild/reclamation evidence; does not establish media-level secure erasure |

### 4.2 Standard Deletion Semantics for External-Content Mode

The standard external-content deletion process is:

1. While the external-content row is still readable, obtain its original rowid and all original indexed-column values.
2. Issue the special `'delete'` command against the FTS5 virtual table.
3. Delete the canonical external-content row.
4. Both operations must execute within the same SQLite transaction.
5. Before commit, verify that both changes succeeded.

The original column values are important: FTS5 needs the original indexed token information to reverse the corresponding inverted-index entries.

The external-content row must not be deleted first, followed by an assumption that FTS5 can derive old tokens from content that has already disappeared.

Automatic synchronization may be implemented through DELETE triggers on the external-content table, or through equivalent operations executed by Storage within the same transaction. Multiple competing deletion-authority paths must not be introduced.

### 4.3 Residual Data and Ghost Rowid Risks

#### A. `DELETE FROM memories_fts`

**Target ruling: Ordinary DELETE must not be used as the standard Forget implementation.**

Ordinary SQL DELETE cannot replace the special deletion protocol for external-content mode.

In external-content mode, the content table and FTS virtual table are not two ordinary tables that can be independently deleted without regard to synchronization. Virtual-table content retrieval is governed by the external-content table, while MATCH uses the FTS index.

The following must therefore be checked independently:

- Whether the canonical content row exists.
- Whether FTS MATCH still returns the rowid.
- Whether old index entries remain in FTS structures.
- Whether rebuilding produces a consistent result after deletion.

**Ghost Rowid risk:**

If the canonical row is deleted but index deletion is not completed, stale index entries may remain associated with a missing external-content row. In that case:

- MATCH may still match an old index entry.
- External-content retrieval may return NULL or empty values.
- JOIN against the canonical table may produce no corresponding record.
- Query-layer JOIN or Fence filtering alone cannot prove that old tokens have been physically removed from the index structures.

#### B. FTS5 `'delete'` Tombstone

**Target ruling: The standard index-deletion mechanism for external-content Forget.**

The FTS5 special deletion command requires:

- The rowid being deleted.
- The original values of all indexed columns.
- The same column semantics used during the original indexing operation.

It removes the corresponding index entries but does not perform canonical content-table deletion.

**Ghost Rowid risk:**

After successful execution and commit, normal MATCH queries should no longer find the old rowid through the deleted index entry.

However, this does not establish that:

- Old tokens are unrecoverable from all historical database pages.
- No historical copy exists in WAL.
- Internal FTS5 segment merging has completed.
- Filesystem snapshots, backups, or historical copies contain no old content.

This is therefore index-layer deletion evidence, not media-level secure-erasure proof.

#### C. `VACUUM`

**Target ruling: A supplementary operation for file-space reconstruction and residual-data investigation, not a replacement for Forget.**

`VACUUM` rebuilds the database file and may reclaim released page space.

The following must be distinguished:

- Logical deletion.
- SQLite page reclamation.
- Database-file reconstruction.
- WAL cleanup.
- Backup cleanup.
- Actual unrecoverability on the filesystem and underlying media.

`VACUUM` cannot replace FTS5 `'delete'`, because it does not repair incorrect index-synchronization semantics.

Successful VACUUM execution alone cannot establish that all physical-erasure obligations have been satisfied.

**Pending calibration:** Residual bytes after FTS5 segment merging, page-reclamation ratios before and after VACUUM, WAL residuals, and backup residuals must be measured experimentally.

### 4.4 Executable SQLite Verification Experiment

The following experiment uses an independent temporary database and fixture. It does not depend on internal repository table definitions that were not supplied.

The experiment verifies external-content index synchronization semantics. It does not establish that the current repository implementation has completed migration.

**Step 1: Create the test database and external-content table.**

```bash
sqlite3 fts5_external_content_probe.db
```

Execute in the sqlite3 session:

```sql
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE documents (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    body TEXT NOT NULL
);

CREATE VIRTUAL TABLE documents_fts USING fts5(
    title,
    body,
    content='documents',
    content_rowid='id',
    tokenize='unicode61'
);

CREATE TRIGGER documents_ai
AFTER INSERT ON documents
BEGIN
    INSERT INTO documents_fts(rowid, title, body)
    VALUES (new.id, new.title, new.body);
END;

CREATE TRIGGER documents_ad
AFTER DELETE ON documents
BEGIN
    INSERT INTO documents_fts(
        documents_fts,
        rowid,
        title,
        body
    )
    VALUES (
        'delete',
        old.id,
        old.title,
        old.body
    );
END;

CREATE TRIGGER documents_au
AFTER UPDATE ON documents
BEGIN
    INSERT INTO documents_fts(
        documents_fts,
        rowid,
        title,
        body
    )
    VALUES (
        'delete',
        old.id,
        old.title,
        old.body
    );

    INSERT INTO documents_fts(rowid, title, body)
    VALUES (new.id, new.title, new.body);
END;
```

**Step 2: Insert test data.**

```sql
INSERT INTO documents(id, title, body)
VALUES (
    1,
    'alpha-secret-title',
    'alpha-secret-body'
);

INSERT INTO documents(id, title, body)
VALUES (
    2,
    'unrelated-document',
    'unrelated-content'
);

SELECT rowid, title, body
FROM documents_fts
WHERE documents_fts MATCH 'alpha-secret-body';
```

Assertions:

- Rowid 1 matches.
- Rowid 2 does not match.
- The canonical table contains two records.

**Step 3: Verify Forget deletion.**

```sql
BEGIN IMMEDIATE;

DELETE FROM documents
WHERE id = 1;

COMMIT;
```

Check:

```sql
SELECT count(*)
FROM documents
WHERE id = 1;
```

Expected: `0`.

Check FTS:

```sql
SELECT count(*)
FROM documents_fts
WHERE documents_fts MATCH 'alpha-secret-body';
```

Expected: `0`.

Check the unrelated record:

```sql
SELECT count(*)
FROM documents_fts
WHERE documents_fts MATCH 'unrelated-content';
```

Expected: `1`.

These assertions verify synchronized external-content and index deletion, not file-level physical erasure.

**Step 4: Verify transaction rollback.**

Reinsert rowid 1:

```sql
INSERT INTO documents(id, title, body)
VALUES (
    1,
    'alpha-secret-title',
    'alpha-secret-body'
);
```

Execute without committing:

```sql
BEGIN IMMEDIATE;

DELETE FROM documents
WHERE id = 1;

ROLLBACK;
```

Check:

```sql
SELECT count(*)
FROM documents
WHERE id = 1;

SELECT count(*)
FROM documents_fts
WHERE documents_fts MATCH 'alpha-secret-body';
```

Expected:

- Canonical table count is `1`.
- FTS match count is `1`.

This experiment verifies that external-content and FTS deletion operations can be rolled back together.

**Step 5: Verify FTS5 integrity.**

```sql
INSERT INTO documents_fts(documents_fts)
VALUES ('integrity-check');
```

Expected: no error.

**Step 6: Verify the state after VACUUM.**

```sql
PRAGMA wal_checkpoint(TRUNCATE);

VACUUM;

SELECT count(*)
FROM documents
WHERE id = 1;

SELECT count(*)
FROM documents_fts
WHERE documents_fts MATCH 'alpha-secret-body';

SELECT count(*)
FROM documents_fts
WHERE documents_fts MATCH 'unrelated-content';

INSERT INTO documents_fts(documents_fts)
VALUES ('integrity-check');
```

Expected:

- Canonical rowid 1 still exists because it was restored by the rollback in Step 4.
- FTS still matches `alpha-secret-body`.
- The unrelated record remains searchable.
- The integrity check succeeds.

Important: Rowid 1 here represents data restored by transaction rollback in Step 4, not data resurrected after a successful Forget.

### 4.5 Residual Verification After Actual Forget

Run this experiment separately. Do not combine it with the preceding transaction-rollback experiment.

```sql
BEGIN IMMEDIATE;

DELETE FROM documents
WHERE id = 1;

COMMIT;

PRAGMA wal_checkpoint(TRUNCATE);

VACUUM;

SELECT count(*)
FROM documents
WHERE id = 1;

SELECT count(*)
FROM documents_fts
WHERE documents_fts MATCH 'alpha-secret-body';

INSERT INTO documents_fts(documents_fts)
VALUES ('integrity-check');
```

Expected:

| Check | Expected |
|---|---|
| Canonical rowid 1 | Absent |
| FTS MATCH for old token | No match |
| FTS integrity-check | No error |

Then close sqlite3:

```sql
.quit
```

Record the database file at the filesystem level:

```bash
ls -l fts5_external_content_probe.db
```

**Interpretation limitations:**

This experiment can establish only that:

1. Forget deleted the canonical row.
2. FTS5 special deletion was synchronized.
3. MATCH no longer finds the old index entry.
4. The database file was rebuilt after VACUUM.

It cannot establish unrecoverability from underlying flash storage, filesystem snapshots, backups, or historical WAL copies.

### 4.6 Requirements for the Target Repository Implementation

The target implementation must provide the following acceptance sequence:

1. Write a Memory/Version.
2. Verify that FTS can retrieve it.
3. Execute Forget.
4. Verify that the Memory/Version is no longer visible.
5. Verify that FTS MATCH does not return the old content.
6. Verify that unrelated Memory remains searchable.
7. Verify idempotent repeated Forget.
8. Inject a failure before transaction commit.
9. Verify consistent state after transaction rollback.
10. Crash the process after commit.
11. Verify after restart that old content is still unretrievable.
12. Run the index integrity check.
13. Rebuild the index.
14. Verify again that forgotten content does not reappear.

**Critical criterion:** Returning the original fence sequence from Forget proves only the existing Forget idempotency semantics. It does not independently prove that physical deletion from the FTS5 index has completed.

---

## 5. SC-04..18 / TAB-G1..G5 Acceptance Mapping

### 5.1 Prohibition Against Confusing the Two SC Numbering Systems

**Measured:**

Tests such as `sc_04_scope_isolation` in `fts5.rs` test FTS5 Scope/Fence projection behavior.

SC-04..18 in the Owner contract are backend-wide durability, transaction, recovery, and cross-resource checkpoints.

Although they share numeric identifiers, they are not the same acceptance items.

Therefore:

- `sc_04_scope_isolation` is not proof of SC-04.
- `sc_05_matching_scope` is not proof of SC-05.
- `sc_06_fence_suppresses_before_retrieval` is not proof of SC-06.
- The remaining similarly numbered tests cannot establish equivalent mappings.
- Any attempt to count FTS5 unit tests directly as backend SC closure evidence must be rejected.

### 5.2 Individual SC-04..18 Mapping

| Checkpoint | Related Port methods | Required tests/evidence | FTS5 assessment | Additional requirements |
|---|---|---|---|---|
| SC-04 | `apply_search_projection`, `rebuild_search_index` | WAL/log framing, log-before-data, commit marker, durable-flush fault injection | UNVERIFIABLE | Backend-wide device durability-barrier and fault-injection evidence |
| SC-05 | `rebuild_search_index` | Checkpoint atomicity, contiguous valid log-prefix replay, truncation and gap fault tests | UNVERIFIABLE | Backend checkpoint/replay evidence |
| SC-06 | `rebuild_search_index`, `search_index_status` | Torn writes, incomplete transactions, corruption fail-closed, restore crash-cut tests | UNVERIFIABLE | Backend-wide crash-recovery and restore-activation evidence |
| SC-07 | `apply_search_projection`, `read_search_watermark` | Existing TAB-001, TEC-006, SC-07 closure evidence | UNVERIFIABLE for FTS5 | If the new Port is included in the same interface contract, add index-field binding and error-semantics validation |
| SC-08 | `apply_search_projection` | Same-change replay returns the same result; different digest conflicts; repeated writes create no duplicate index entries | Can provide dedicated evidence; cannot replace backend SC-08 | Add index-projection idempotency integration tests |
| SC-09 | `apply_search_projection`, `search_memories` | Concurrent write/retrieval isolation, conflict serialization, absence of write skew | UNVERIFIABLE | Backend concurrency-isolation evidence plus FTS projection concurrency tests |
| SC-10 | `search_memories`, `read_search_watermark` | Read-your-writes, commit visibility, replica applied-position/current-Fence tests | UNVERIFIABLE | Proof covering all authoritative read paths and replica visibility |
| SC-11 | `apply_search_projection`, `read_search_watermark` | Prove that only D cursors are consumed and no local logical Fence is created | Can provide dedicated evidence; existing backend closure remains governed by Owner evidence | Add negative tests preventing local sequences from impersonating D cursors |
| SC-12 | `search_memories`, `search_index_status`, `rebuild_search_index` | Missing/stale/corrupt/underscoped states fail closed; rebuild uses D authority | UNVERIFIABLE | End-to-end stale-projection blocking and recovery tests |
| SC-13 | `rebuild_search_index`, `search_index_status` | Restore validates D Fence, I PermissionEpoch, and independent anti-rollback anchors | UNVERIFIABLE | Backend-wide anti-rollback/restore evidence |
| SC-14 | `apply_search_projection` | Storage persists only identities and cursors supplied by D | FTS5 can provide dedicated evidence; backend SC-14 is already CLOSED | Add negative tests proving that index projection cannot create D authoritative facts |
| SC-15 | No direct method | E Accepted/compiler state/compile intent ownership and atomicity tests | UNVERIFIABLE (not an FTS5 responsibility) | Independent proof of the E boundary |
| SC-16 | `search_memories` | Retrieval responses must not be interpreted as G Delivered/Accepted/Applied | FTS5 can provide interface-boundary evidence; backend SC-16 is already CLOSED | Explicitly define that SearchHit is not a G state receipt |
| SC-17 | `apply_search_projection` | GID participant, prepare/terminal record, decision authority, and replay tests | UNVERIFIABLE | Backend-wide COC/GID protocol freeze and fault-injection proof |
| SC-18 | `search_index_status`, `rebuild_search_index` | Backup, replica rollback, failover, and RPO/RTO repeatability tests | UNVERIFIABLE | Production workload and recovery evidence |

**Assessment rules:**

SC-08, SC-11, SC-14, and SC-16 may receive dedicated evidence through FTS5 Port tests. This does not automatically change the Owner contract's backend-wide acceptance records.

SC-04, SC-05, SC-06, SC-09, SC-10, SC-12, SC-13, SC-15, SC-17, and SC-18 cannot be proven for the entire backend through FTS5 unit tests.

The existing CLOSED record for SC-07 is existing backend evidence, not automatically inherited proof for the new Port.

### 5.3 TAB-G1..G5 Mapping

| Checkpoint | Port-related content | Required tests/evidence | Current measured status | Review criterion |
|---|---|---|---|---|
| TAB-G1 Contract Freeze | `MemorySearchPort`, all methods and type contracts | Interface boundaries, ownership, terminology, Fence and Scope responsibilities documented and accepted | Existing PASS/CLOSED | New Port design must receive corresponding Owner acceptance; existing closure cannot simply be reused |
| TAB-G2 Data and Persistence Freeze | External-content table, rowid mapping, Forget, retention and deletion semantics | Canonical content uniqueness, lifecycle, deletion, and recovery tests | Existing PASS/CLOSED | The new index model must preserve existing Memory ownership |
| TAB-G3 API and Protocol Freeze | Method signatures, versions, errors, idempotency, and compatibility policy | Port contract tests, error mapping, repeated-call and Schema compatibility tests | Existing PASS/CLOSED | New public Port requires explicit versioning and caller contracts |
| TAB-G4 Security and Governance Freeze | Scope, Fence, Forget, and audit responsibilities | Scope escalation, Forget residuals, concurrent Fence, and recovery fail-closed tests | Existing PASS/CLOSED | Forget physical consistency requires independent evidence |
| TAB-G5 Evidence and Release Freeze | All Port and backend acceptance evidence | CI, integration, fault injection, operational checks, Owner sign-off, and release gates | Existing PASS/CLOSED | New evidence must satisfy the release threshold for this candidate version |

**Important clarification:**

TAB-G1..G5 PASS/CLOSED represents the existing frozen state supplied in this review. It does not mean that the new Port has been accepted by its Owners or that its implementation has passed acceptance.

### 5.4 Current Backend Acceptance Baseline

**Measured:**

- SC-07, 08, 09, 11, 14, 15, and 16: Existing evidence CLOSED.
- SC-04, 05, 06, 10, 12, 13, 17, and 18: EVIDENCE_REQUIRED and currently FAIL.
- TAB-G1..G5: Existing PASS/CLOSED.
- FTS5: TO_VALIDATE.
- Forget physical-erasure consistency: Not proven.

Therefore, this design must not state that all SC-04..18 checkpoints have passed or that FTS5 is already DECIDED.

---

## 6. Promotion Criteria and Machine-Checkable Checklist

### 6.1 Overall Boolean Expression

**Target automatic-promotion condition:**

\[
FTS5\_DECIDED =
SC\_04\_18\_ALL\_PASS
\land TAB\_G1\_G5\_ALL\_PASS
\land FORGET\_ERASURE\_PASS
\]

Where:

- `SC_04_18_ALL_PASS`: Every SC-04..18 checkpoint has Owner-approved PASS evidence.
- `TAB_G1_G5_ALL_PASS`: Every TAB-G1..G5 gate has valid CLOSED evidence, and the new Port changes have completed the applicable acceptance responsibilities.
- `FORGET_ERASURE_PASS`: Index/canonical-content deletion consistency has passed integration, fault-injection, and residual-data verification.

If any condition is FAIL or UNVERIFIABLE, the overall result cannot be DECIDED.

### 6.2 Command-Level Checks

The following commands are candidate acceptance entry points. They verify facts that can be checked through the current repository. Successful command execution must not be equated with complete architectural acceptance.

#### A. Baseline and Port Existence

```bash
git rev-parse origin/main
```

Expected baseline:

```text
91c1645bfc
```

Current status: PASS — baseline supplied as measured

Check public traits:

```bash
rg -n 'pub trait (MemoryStorage|MemorySearchPort)' \
  crates/memory-storage/src
```

Current expected result:

- `MemoryStorage` exists.
- `MemorySearchPort` does not exist.

Current status: FAIL — new Port not yet established

#### B. External-Content Shape

Inspect the current FTS Schema:

```bash
rg -n -A12 \
  'CREATE VIRTUAL TABLE.*memories_fts' \
  crates/memory-storage-sqlite/src/fts5.rs
```

Target acceptance:

- `content=` must exist.
- `content_rowid=` must exist.
- Stable rowid mapping must exist.
- Claims JSON must not remain duplicated as independent content truth.

Current status: FAIL — current DDL has no external-content binding

#### C. Forget Index-Deletion Path

```bash
rg -n \
  "documents_fts|memories_fts|'delete'|DELETE FROM memories_fts|forget_memory|forget_version|VACUUM" \
  crates/memory-storage-sqlite/src/fts5.rs
```

Note: This is a search entry point, not complete proof. Acceptance must also establish that:

- The actual Forget call chain triggers index deletion.
- Deletion uses original indexed values.
- Index deletion and canonical deletion are atomic or have a provable recovery-handoff protocol.
- Old tokens remain unretrievable after restart.
- Unrelated Memory remains searchable.

Current status: FAIL — no per-record Forget index physical-deletion path identified

#### D. FTS5 Test Entry Point

```bash
cargo test -p memory-storage-sqlite fts5 -- --nocapture
```

This command is only a candidate test entry point. Whether it filters and covers all `f_tc_`, `sc_`, and `idx_` tests must be determined from the actual Cargo test-matching results.

Current evidence:

- The 27 `fts5.rs` unit-test names have been supplied.
- They cannot substitute for backend SC-04..18 acceptance.

Current status: UNVERIFIABLE — no execution result supplied in this review

#### E. External-Content Deletion Tests

```bash
sqlite3 fts5_external_content_probe.db \
  "INSERT INTO documents_fts(documents_fts) VALUES ('integrity-check');"
```

Expected: no error.

However, this single command only verifies that the integrity check executes. It cannot prove that the complete Forget workflow is correct.

The target CI must add a dedicated test collection covering at least:

- External-content insert.
- External-content update.
- External-content delete.
- No MATCH after Forget.
- Survival of unrelated records.
- Transaction rollback.
- Process crash recovery.
- No resurrection after rebuild.
- Multi-partition isolation.
- Concurrent writes and Forget.

Current status: FAIL — the supplied 27 tests do not establish the complete Forget-erasure chain

### 6.3 SC-04..18 Automated Decision Entry Point

The final CI should maintain a separate machine-readable acceptance manifest:

`artifacts/storage-consistency/sc-acceptance.yaml`

Each item must contain at least:

- Checkpoint ID.
- Status.
- Test command.
- Evidence artifact.
- Evidence digest.
- Backend profile.
- Owner approval.
- Run timestamp.

Decision rules:

| Status | Machine semantics |
|---|---|
| PASS | Successful test result, corresponding evidence file, valid digest, and responsible-party approval exist |
| FAIL | The test explicitly fails, or an established fact violates the acceptance condition |
| UNVERIFIABLE | Test, evidence file, execution environment, or required Owner confirmation is missing |

Missing evidence must never be converted into PASS.

Final YAML validation should use strict PowerShell or Python checks:

- Exactly 15 IDs must exist for SC-04..18.
- Each ID must occur exactly once.
- Every status must be one of `PASS`, `FAIL`, or `UNVERIFIABLE`.
- Any PASS without supporting evidence must fail validation.
- All required evidence must exist and have matching digests.

### 6.4 TAB-G1..G5 Automated Decision Entry Point

Maintain:

`artifacts/storage-consistency/tab-gates.yaml`

Each item must contain:

- Gate ID.
- Closure status.
- Contract document.
- Owner acceptance.
- Evidence references.
- Reviewed revision.
- Evidence digest.

The current baseline is all five TAB gates PASS/CLOSED.

However, machine verification must also establish whether those records cover the revision containing the new Port design.

**Pending calibration:** The supplied material does not identify the path of an existing machine-readable TAB Gate registry in the repository. Therefore, no existing file path can be specified as a verified command target.

### 6.5 Forget Automated Decision Entry Point

Maintain an independent manifest:

`artifacts/storage-consistency/forget-erasure.yaml`

It must cover the following checks:

| Check | PASS criterion |
|---|---|
| Canonical deletion | Canonical row is no longer visible after Forget |
| FTS MATCH | Old token no longer matches |
| Rowid consistency | No valid index match remains for the old rowid |
| Unrelated survival | Unrelated Memory remains searchable |
| Transaction rollback | Canonical and FTS states remain consistent after rollback |
| Commit recovery | Crash recovery after commit does not resurrect old content |
| Rebuild | Rebuild does not restore forgotten content |
| Repeated Forget | Original fence sequence is returned and no index entry is recreated |
| Partition isolation | Valid data in other partitions is unaffected |
| Integrity | FTS5 integrity-check succeeds |

Evidence of physical file residuals must be recorded separately. MATCH returning no results cannot substitute for file-level residual measurements.

### 6.6 Final Decision Table

| Condition | Current conclusion | Blocking reason |
|---|---|---|
| All SC-04..18 PASS | FAIL | Eight EVIDENCE_REQUIRED checkpoints currently FAIL |
| All TAB-G1..G5 PASS | PASS — existing records | New Port still requires confirmation of applicable scope |
| Forget-erasure consistency | FAIL | Per-record physical index-deletion path is not established |
| External-content shape | FAIL | Current implementation is a self-contained FTS5 virtual table |
| Search Port | FAIL | No public retrieval trait currently exists |
| Automatic promotion | NOT ELIGIBLE | Mandatory conditions have not all passed |

**Final ruling: Keep FTS5 = TO_VALIDATE.**

---

## 7. `[Pending Calibration]` Checklist

This section explicitly distinguishes facts already known from values that have not yet been measured. No pending metric may be represented as an existing performance or physical-erasure guarantee.

| ID | What to measure | How to measure | Source of acceptance threshold | Current status |
|---|---|---|---|---|
| CAL-01 | FTS segment size before and after individual Forget | Record actual FTS5 file and internal segment state before and after deletion | Forget acceptance objective and measured SQLite behavior | Pending calibration |
| CAL-02 | Residual old-token behavior after `'delete'` | Execute MATCH, integrity checks, and index-structure inspection | Old content must not remain searchable | Pending calibration |
| CAL-03 | Old-token residual bytes after segment merging | Execute deletion, merging, and file inspection on an identical dataset | Owner Forget-erasure requirements and media threat model | Pending calibration |
| CAL-04 | Database file size before and after VACUUM | Record database size using the same fixture | Predeclared space-reclamation requirements | Pending calibration |
| CAL-05 | Page-reclamation ratio before and after VACUUM | Record `page_count`, `freelist_count`, page size, and file size | SQLite page-reclamation objective and operational policy | Pending calibration |
| CAL-06 | Old-content residuals in WAL | Inspect WAL checkpoint state and files before and after deletion | WAL lifecycle and backup policy | Pending calibration |
| CAL-07 | Old-content residuals in backups and snapshots | Inspect backups, snapshots, and recovery copies after Forget | Forget retention and recovery policy | Pending calibration |
| CAL-08 | Individual incremental-write latency | Repeat tests with fixed dataset size, concurrency, Scope, and cursor position | Business SLO, not supplied | Pending calibration |
| CAL-09 | Strict retrieval latency | Repeat queries with different watermark lag conditions | Business retrieval SLO, not supplied | Pending calibration |
| CAL-10 | NonStrict retrieval latency | Measure responses with missing and lagging watermarks | Business retrieval SLO, not supplied | Pending calibration |
| CAL-11 | Rebuild duration | Measure different partitions and dataset sizes | Recovery RTO, not supplied | Pending calibration |
| CAL-12 | Write-blocking time during rebuild | Run concurrent writes and rebuilds; record lock waits and commit latency | Business availability SLO, not supplied | Pending calibration |
| CAL-13 | Watermark lag | Compare D canonical cursor against the index applied cursor | Strict completeness contract | Pending calibration |
| CAL-14 | Concurrent Forget/Search race conditions | Run concurrent retrieval, Forget, and rebuild operations and inspect results | Fence authority and fail-closed contract | Pending calibration |
| CAL-15 | Multi-partition rebuild isolation | Rebuild multiple partitions concurrently and verify index states | Partition-isolation contract | Pending calibration |
| CAL-16 | FTS availability during fault recovery | Terminate processes at different projection-transaction failure points and recover | SC-06, SC-10, SC-18 | Pending calibration |
| CAL-17 | External-content rowid mapping stability | Check rowid binding after version updates, rebuild, recovery, and migration | External-content Schema contract | Pending calibration |
| CAL-18 | FTS5 integrity-check duration | Execute integrity checks at different dataset sizes | Operational inspection time budget, not supplied | Pending calibration |
| CAL-19 | Transactional atomicity of deletion and watermark | Inject failures during index deletion, canonical deletion, and watermark updates | Transaction atomicity contract | Pending calibration |
| CAL-20 | File-level unrecoverability | Perform forensic recovery tests under the declared device, filesystem, and backup model | Owner Forget threat model and compliance requirements | Pending calibration |

### 7.1 Threshold-Setting Rules

Numbers without an authoritative source cannot become acceptance thresholds.

Specific requirements:

1. Performance thresholds must come from approved business SLOs.
2. RTO/RPO thresholds must come from a declared recovery profile.
3. File-residual thresholds must come from an Owner-approved Forget threat model.
4. Scope/Fence correctness uses zero unauthorized access and zero resurrection as its security criteria.
5. Concurrency correctness uses repeatable fault injection and state-consistency criteria.
6. Watermark correctness uses authoritative-cursor matching and monotonicity criteria.

**A measured value cannot be independently promoted to a PASS threshold merely because an experiment produced it.**

---

## 8. Final Architectural Ruling

### 8.1 Required Target Architecture

1. Add an independent `MemorySearchPort` to `memory-storage`.
2. Implement this Port in SQLite Storage.
3. Convert FTS5 to an external-content index.
4. Make canonical Memory/Version content the sole source of truth.
5. Maintain transactional atomicity between incremental indexing and watermark updates.
6. Maintain provable consistency between rebuilds and watermark switching.
7. Make Strict/NonStrict, Scope, and Fence semantics part of the public contract.
8. Close the Forget path through transactional index deletion or a provable recovery handoff.
9. Stop the CLI from directly depending on concrete SQLite FTS5 methods; consume the abstract Port instead.
10. Archive backend SC-04..18 evidence separately from FTS5-specific evidence.
11. Keep existing TAB-G1..G5 CLOSED records consistent with the Owner acceptance scope of the new Port.
12. Maintain independent, reproducible reports for all pending calibration metrics.

### 8.2 Prohibited Incorrect Conclusions

The following statements are prohibited:

- "The 27 FTS5 unit tests pass, therefore SC-04..18 pass."
- "Scope filtering is correct, therefore Forget physical erasure is complete."
- "Rebuild performs a full-table DELETE, therefore every Forget has already erased its index data."
- "NonStrict returns results, therefore a missing watermark is not a risk."
- "The watermark increased, therefore D Fence advanced correctly."
- "TAB-G1..G5 are CLOSED, therefore the new Port does not require Owner review."
- "VACUUM succeeded, therefore the underlying media is unrecoverable."
- "FTS5 uses external-content" when the actual DDL still lacks `content=`.

### 8.3 Final Status

    **FTS5 Architectural Status**
    TO_VALIDATE

  | Dimension | Target state |
  |---|---|
  | Port | Independent retrieval Port |
  | Index | External-content |
  | Content authority | Canonical Memory/Version |
  | Watermark | Authoritative cursor, monotonic advancement |
  | Scope/Fence | Pre-retrieval filtering and fallback validation |
  | Forget | Transactional index deletion |
  | Recovery | Repeatable fault injection |
  | Evidence | Separate SC, TAB, and Forget acceptance |

  **This design proposes a candidate target architecture only. It does not declare implementation completion or authorize automatic promotion by the Owner.**
