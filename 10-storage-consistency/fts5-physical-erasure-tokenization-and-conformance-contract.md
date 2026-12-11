---
document_metadata:
  domain: "consistency-recovery"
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
        - "Issue #3460 (SR19-06): FTS5 external-content physical erasure, SQLite >= 3.54.0 floor, tokenizer version lock, and SC/TAB conformance closure"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3460 (SR19-06); runtime conformance remains OPEN/Unverified."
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
    canonical_scope: "SQLite FTS5 external-content mode, two-stage physical erasure, SQLite >= 3.54.0 floor, tokenizer version lock, and SC-04..SC-18 / TAB-G1..G5 closure"
    canonical_scope_id: "consistency-recovery/fts5-physical-erasure-tokenization-conformance"
    canonical_scope_keywords:
      - "fts5"
      - "physical-erasure"
      - "tokenizer-version-lock"
      - "sqlite-3-54-0"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/10-storage-consistency/fts5-physical-erasure-tokenization-and-conformance-contract.md"
    zh-CN: "docs/zh-CN/10-storage-consistency/fts5-physical-erasure-tokenization-and-conformance-contract.md"
  steward: "Owner G (Primary: Storage / Consistency), Owner F (Memory Runtime), Owner D (Memory Brain / ForgetFence), Owner I (Security / Governance)"
---

# FTS5 Physical Erasure, Tokenization Version Lock, and Conformance Contract (`SR19-06`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3460` / `SR19-06`)
> **Authority & Boundaries**: Complements `10-storage-consistency/storage-physical-consistency-contract.md` (deferred Stage-2 back-link for zero file collision) and builds on `SR18-04` (`#3442` SQLite WAL/fsync durability). Strictly binds to canonical invariants `I-13`, `I-16`, `I-20`, `I-22`, and `GOV-DOC-001`/`GOV-DOC-002`; does **not** introduce new top-level invariants beyond `I-24`.

## 1. External-Content Mode & Runtime Floor (`SQLite >= 3.54.0`)

All Phase-1 full-text indexes MUST run in **External Content** mode (`content='<base_table>'`, `content_rowid='<rowid_col>'`) synchronized strictly via **same-transaction triggers** on the authoritative base table (`I-16`).
- **Forbidden Mode Combination**: Combining `contentless_delete=1` with `'secure-delete'` is strictly forbidden; any schema attempting this combination MUST fail admission at startup.
- **Minimum Runtime Floor**: Production and CI profiles MUST enforce `SQLite >= 3.54.0` to eliminate `CVE-2026-119374` (CWE-787 heap buffer overflow in `fts5DoSecureDelete()`). Startup MUST reject older SQLite builds fail-closed (`ERR_SQLITE_VERSION_UNSUPPORTED`).
- **Serial Startup Initialization**: Opening WAL mode and executing FTS5 schema/virtual-table initialization MUST run on a single serialized connection before admitting concurrent reader/writer pools.

## 2. Two-Stage Physical Erasure & Canary Verification (`I-20`)

Logical deletion or tombstoning alone does NOT satisfy `I-20` physical erasure for FTS5 inverted segments and WAL frames. Every forget-driven FTS5 erasure MUST execute two ordered stages:
1. **Stage 1 (Atomic Logical & Secure-Delete Transaction)**: Advance `authoritative_forget_fence_generation` (from Owner D), set FTS5 `'secure-delete' = 1` and `PRAGMA secure_delete = ON`, and execute base-table + trigger-driven FTS5 `DELETE` within the same ACID transaction.
2. **Stage 2 (Physical Compaction, WAL Truncation & Canary Audit)**:
   - Run FTS5 `'integrity-check'` as a mandatory pre-guard; any corruption halts compaction and triggers index rebuild from the authoritative base table.
   - Execute FTS5 `'merge'` / `'optimize'` to purge tombstone residuals from b-tree levels.
   - Execute `SR18-04` (`#3442`) WAL `TRUNCATE` checkpoint + durable `fsync` so pre-erasure WAL frames are physically reclaimed.
   - Verify via `fts5vocab` that every forgotten canary token has exact residual term count `= 0` before emitting a physical erasure completion receipt to Owner I.

## 3. Tokenizer Version Lock, CJK Policy & Index Bloat Cap

- **`fts5_index_meta` 5-Tuple Lock**: Every FTS5 index MUST persist a durable 5-tuple `tokenizer_version` record: `(tokenizer_name, tokenizer_version, unicode_normalization_form, case_folding_policy, stopword_and_stemming_profile)`. On startup, any mismatch against the active runtime configuration MUST block queries/writes fail-closed until a controlled full rebuild updates `fts5_index_meta`.
- **CJK Tokenization Policy**: Default CJK indexing uses `trigram`; 1–2 character CJK queries MUST route through a deterministic fallback path (bounded prefix/substring scan scoped by `scope_key`, `I-13`) rather than silently returning empty hits.
- **Index Bloat Cap (`I-22`)**: Physical FTS5 index size MUST remain `<= 10.0x` of indexed plaintext bytes. Indexing raw JSON blobs, Base64 payloads, binary attachments, or unnormalized opaque tokens into FTS5 columns is strictly forbidden.

## 4. `SC-04..SC-18` & `TAB-G1..G5` Conformance Closure Matrix

| Conformance Group | Normative Obligation | Owner Sign-Off |
|---|---|---|
| `SC-04..SC-08` (Sync & Atomicity) | External-content triggers commit atomically with base table; zero orphan FTS5 rowids on crash/rollback (`I-16`) | Owner G, Owner D |
| `SC-09..SC-13` (Erasure & Isolation) | Two-stage erasure + `SR18-04` WAL `TRUNCATE` + `fts5vocab == 0` canary; zero cross-`scope_key` leakage (`I-13`, `I-20`) | Owner G, Owner I |
| `SC-14..SC-18` (Tokenization & Bloat) | 5-tuple `fts5_index_meta` lock, CJK `trigram` + 1–2 char fallback, bloat `<= 10.0x`, zero raw JSON/Base64 (`I-22`) | Owner G, Owner F |
| `TAB-G1..G5` (Runtime & Recovery) | `SQLite >= 3.54.0` gate, single-conn serial WAL+FTS5 init, `'integrity-check'` pre-guard before `'merge'`/`'optimize'` | Owner G, Owner I |

## 5. Falsifiable Acceptance Gates (`GATE-SR19-06-01`..`06`)

- `GATE-SR19-06-01`: Startup against `SQLite < 3.54.0` or schema combining `contentless_delete=1` + `'secure-delete'` fails closed deterministically.
- `GATE-SR19-06-02`: Concurrent startup pool initialization executes WAL + FTS5 init serially on a single connection with zero `SQLITE_BUSY`/schema-race errors.
- `GATE-SR19-06-03`: Two-stage erasure followed by `SR18-04` WAL `TRUNCATE` yields `fts5vocab` count `== 0` and zero residual canary bytes in database/WAL files (`I-20`).
- `GATE-SR19-06-04`: Modifying any field of the `fts5_index_meta` 5-tuple triggers fail-closed rebuild detection before admitting queries.
- `GATE-SR19-06-05`: 1–2 char CJK queries hit the deterministic fallback with `scope_key` isolation (`I-13`), and index bloat remains `<= 10.0x` with raw JSON/Base64 rejected (`I-22`).
- `GATE-SR19-06-06`: Full `SC-04..SC-18` / `TAB-G1..G5` matrix and EN/zh-CN mirror parity pass `GOV-DOC-001` and `GOV-DOC-002`.
