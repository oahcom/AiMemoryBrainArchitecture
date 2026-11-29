---
document_metadata:
  domain: ai-development
  role: work-record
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
        - "14-ai-development/work-items/AID-2026-381/evidence.md"
        - "#1129"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "The digest and byte count are recorded in the manifest. Provenance is NOT_VERIFIED."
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
    canonical_scope: "Executed prompt snapshot for AID-2026-381."
    canonical_scope_id: "ai-development/aid-2026-381-executed-prompt"
    canonical_scope_keywords:
      - "AID-2026-381"
      - "executed prompt"
      - "prompt snapshot"
      - "execution provenance"
      - "#1129"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

---

# Author the minimal fix for #1129 (partial-scope read discloses hidden scope membership)

You are writing the patch. I will apply it verbatim. Give a unified diff plus the test, nothing else.

## The defect, demonstrated

A memory is created with `scope_refs = [s1, s2]`. A reader holding only `s1` calls `read_memory(&memory_id, &[s1])` and gets back the whole `Memory`, whose `scope_refs` still lists `["s1", "s2"]`. Probe output against `origin/main` `da83ba235`:

```
PROBE reader holding [s1] sees scope_refs=["s1", "s2"]
```

## The code

`crates/memory-storage-sqlite/src/lib.rs`, `impl MemoryStorage for SqliteMemoryStorage`, currently:

```rust
    fn read_memory(
        &self,
        memory_id: &OpaqueId,
        scope: &[ScopeRef],
    ) -> Result<Option<Memory>, StorageError> {
        Self::validate_scope_set(scope)?;
        let row = self
            .connection
            .query_row(
                "SELECT scope_json, memory_json FROM memories WHERE memory_id = ?1",
                params![memory_id.as_str()],
                |row| Ok((row.get::<_, String>(0)?, row.get::<_, String>(1)?)),
            )
            .optional()
            .map_err(|_| StorageError::TransactionUnavailable)?;
        let Some((scope_json, memory_json)) = row else {
            return Ok(None);
        };
        Self::scope_allowed(&scope_json, scope)?;
        // A forgotten memory is invisible on every read path, not only on version reads.
        if Self::is_fenced(&self.connection, "Memory", memory_id.as_str())? {
            return Ok(None);
        }
        let memory: Memory = Self::decode(&memory_json)?;
        memory.validate().map_err(|_| StorageError::InvalidSchema)?;
        if &memory.memory_id != memory_id {
            return Err(StorageError::InvalidSchema);
        }
        Ok(Some(memory))
    }
```

Relevant existing helpers in the same file: `scope_allowed(stored_json, requested)` (returns `Ok(())` iff `scopes_intersect(&stored, requested)`), `scopes_intersect`, `scope_set_contains_all`, `Self::decode`, `Self::encode`.

`Memory` is `memory_domain::Memory` with `scope_refs: Vec<ScopeRef>`; `Memory::validate()` runs after decoding.

## What the patch must do

1. In `read_memory`, return a `Memory` whose `scope_refs` are reduced to those the caller actually holds 鈥?i.e. those present in the caller's `scope` slice 鈥?and only those. The reader must not be able to distinguish "one hidden scope" from "three hidden scopes": no count, no placeholder, no ordering that reveals how many were removed.
2. Do not change any public signature. Do not touch the stored row. Do not change `scope_allowed` semantics.
3. `Memory::validate()` must still pass on the returned value; check what it requires of `scope_refs` and keep it satisfied (the intersection is non-empty by construction because `scope_allowed` already passed).
4. Keep the existing behaviour for a reader that holds every scope: the returned value must be identical to today's.

## The test

Add one test to the crate's existing test module in `crates/memory-storage-sqlite/src/lib.rs` (follow the file's existing test style and helpers), named:

`read_memory_reduces_scope_refs_to_the_callers_scopes`

It must:
- create a memory with two scopes `s1`, `s2`;
- read it with `[s1]` only, and assert the returned `scope_refs` are exactly `[s1]`;
- read it with `[s1, s2]` and assert both are present;
- read it with `[s2]` only and assert exactly `[s2]`.

Plus one assertion that a reader holding `[s1]` cannot learn the size of the hidden set: create a second memory with `[s1, s2, s3]`, read it with `[s1]`, and assert the returned `scope_refs` are exactly `[s1]` 鈥?the same value as the two-scope case.

## Output format

```
### diff
<unified diff for crates/memory-storage-sqlite/src/lib.rs>

### why this is minimal
<three sentences, no more>

### what this does not fix
<two sentences>
```

---

## Follow-up

The test you gave creates the three-scope memory with `store.create_memory(three_scope_memory, &[s1.clone(), scope()],)`. `scope()` is `s1` again, so the call passes `[s1, s1]` while the memory declares `[s1, s2, s3]`. Re-issue only that one test function, corrected so the create call passes the same three scopes the memory declares, and so the final assertion compares a reader holding `[s1]` against a two-scope memory and a three-scope memory that were created the same way. Keep the same test name. Output only the corrected Rust function, no diff, no commentary.
