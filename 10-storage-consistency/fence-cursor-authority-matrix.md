---
document_metadata:
  domain: consistency-recovery
  role: review-report
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-02"
      last_verification_note: "Static source scan at 1a271c6e1ba8e23e55c02186e3825ae315fde7aa only; no runtime provenance, signature or D service evidence is claimed."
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
    canonical_scope: "Audit of who issues, holds, reads and compares logical Fence/Cursor values across the 13 crates"
    canonical_scope_id: "consistency-recovery/fence-cursor-authority-matrix"
    canonical_scope_keywords:
      - forget-fence
      - commit-cursor
      - d-sole-issuer
      - storage-projection
      - audit
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: "docs/en/10-storage-consistency/fence-cursor-authority-matrix.md"
    zh-CN: "docs/zh-CN/10-storage-consistency/fence-cursor-authority-matrix.md"
---

# Fence/Cursor Authority Matrix — Audit (CANDIDATE)

## 1. Scope and decision criteria

This audit is based on commit `1a271c6e1ba8e23e55c02186e3825ae315fde7aa` of `AiMemoryBrainArchitecture`.

The scan covers 13 Rust crates under `crates/**/*.rs`, using the regular expression `fence|Fence|FENCE|cursor|Cursor|CURSOR|next_seq|sequence|epoch|Epoch`. The scan produced 2,647 matching lines: memory-storage-sqlite (636), memory-event-store-sqlite (463), memory-authorization (416), memory-compiler (315), brain-cli (262), memory-context (189), bmcp-protocol (168), memory-storage (69), memory-store (58), memory-runtime (56), bmcp-server (7), agent-integration (7), and memory-domain (1).

The governing decision is AID-2026-707/prompt-v1.md:84-91: D is the sole issuer and authority for logical Fence/Cursor values. Storage may persist and enforce exact D-issued values but MUST NOT independently create, issue, or advance logical generation or cursor values. The additional normative requirements are recorded in `10-storage-consistency/storage-physical-consistency-contract.md:294-315,367`.

D is not an independent crate in this repository. The string constant `"D"` is not, by itself, proof of an authenticated D-issued value.

## 2. Authority matrix

| Issuer | Site (file:line) | Holder | Reader | Comparer | Persistence | Transaction boundary | Violates "D sole issuer" |
|---|---|---|---|---|---|---|---|
| SQLite storage (`Self::next_fence_sequence`) | `crates/memory-storage-sqlite/src/lib.rs:1098-1112` | `canonical_forget_fences.fence_sequence` | `is_fenced` at `lib.rs:170`; idempotency lookup at `lib.rs:1085` | `ensure_not_forgotten` at `lib.rs:187` | SQLite `canonical_forget_fences` | Inside the `forget_memory` transaction (`lib.rs:1055,1098-1112`) | **YES — VIOLATION.** Storage calculates `MAX(fence_sequence)+1` and returns it at `lib.rs:1124`. |
| SQLite storage (`Self::next_fence_sequence`) | `crates/memory-storage-sqlite/src/lib.rs:1194-1196` | `canonical_forget_fences.fence_sequence` | Idempotency lookup at `lib.rs:1177` | `ensure_not_forgotten` at `lib.rs:187` | SQLite `canonical_forget_fences` | Inside the `forget_version` transaction (`lib.rs:1128,1194-1196`) | **YES — VIOLATION.** Storage independently increments and assigns the returned logical sequence; existing rows are returned unchanged at `lib.rs:1175-1188`. |
| Caller-supplied authority values; storage persists them | `crates/memory-storage-sqlite/src/authoritative_fence.rs:87,94-110,158-194` | `authoritative_canonical_fences` and `canonical_authority_watermarks` | `read_watermarks` at `authoritative_fence.rs:64`; `canonical_authority_watermarks` at `:81`; `is_fenced` at `lib.rs:170` | Four-value idempotency comparison and watermark regression check at `authoritative_fence.rs:158-177` | SQLite `authoritative_canonical_fences`; `canonical_authority_watermarks` | Exact transaction boundary not established by supplied evidence | **UNVERIFIABLE.** Values are caller-supplied and persisted, but no signature, issuer credential, or D service verification exists at `authoritative_fence.rs:21-29,94-110`. |
| Caller-supplied index watermark | `crates/memory-storage-sqlite/src/fts5.rs:120,148-174` | `fts5_index_watermarks` | `fts5_watermark` at `fts5.rs` (production API listed at `lib.rs` export inventory) | Monotonic non-regression check at `fts5.rs:148-155` | SQLite `fts5_index_watermarks` | Exact transaction boundary not established by supplied evidence | **NO — NON-AUTHORITATIVE (physical bookkeeping).** The fields are index watermarks, not D logical Fence/Cursor issuance; no issuer column exists at `fts5.rs:62`. |
| Caller-supplied projection values | `crates/memory-storage-sqlite/src/projection_gate.rs:46,78-96` | `storage_projections` | `projection_gate` at `projection_gate.rs:127` | Strict generation increase and cursor/fence non-regression at `projection_gate.rs:78-86` | SQLite `storage_projections` | Exact transaction boundary not established by supplied evidence | **NO — NON-AUTHORITATIVE (physical bookkeeping).** The values are supplied by the caller; the table has no issuer column at `projection_gate.rs:89-96`. |
| SQLite storage (`MAX(generation)+1`) | `crates/memory-storage-sqlite/src/projection_gate.rs:204,234-246,266` | `storage_projections.generation` | `projection_gate` at `projection_gate.rs:127` | Required D cursor/fence compared against stored values at `projection_gate.rs:234-238,187-191` | SQLite `storage_projections` | Exact transaction boundary not established by supplied evidence | **NO — NON-AUTHORITATIVE (physical bookkeeping).** This is a locally allocated projection generation, distinct from the supplied `d_fence_generation` and `d_commit_cursor`; it is returned at `projection_gate.rs:266`. |
| Event-store SQLite (`fence_meta.next_seq`) | `crates/memory-event-store-sqlite/src/forget_fence.rs:102,125-150` | `forget_fence.fence_seq` and `fence_meta.next_seq` | `forget_fence.rs:116,228` | Local sequential allocation through `next_seq` | Independent SQLite fence database; `forget_fence` and `fence_meta` at `forget_fence.rs:64-74` | Inside the `record_forget` transaction (`forget_fence.rs:125-145`) | **YES — VIOLATION.** The event store independently allocates a logical fence sequence initialized at 1; the database is explicitly outside event-store backup/recovery at `forget_fence.rs:1-5`. |
| Caller-supplied projection with issuer string `"D"` | `crates/memory-event-store-sqlite/src/authoritative_fence.rs:411,427,492-550` | `authoritative_target_fences` | `is_namespace_fenced` at `authoritative_fence.rs:227`; `is_target_fenced` at `:385`; stored-row validation at `:475` | Regression and same-generation conflict checks at `:492-505` | SQLite `authoritative_target_fences` | Exact transaction boundary not established by supplied evidence | **UNVERIFIABLE.** The code checks the caller-supplied issuer string, but no cryptographic or credential verification establishes that D issued the values (`:58,427,475`). |
| Caller-supplied projection with issuer string `"D"` | `crates/memory-event-store-sqlite/src/authoritative_fence.rs:242,252` | Namespace-level `authoritative_target_fences` projection and watermarks | `is_namespace_fenced` at `authoritative_fence.rs:227` | Issuer equality check at `:252`; associated authority checks in the projection implementation | SQLite authoritative target-fence projection | Exact transaction boundary not established by supplied evidence | **UNVERIFIABLE.** The issuer check establishes string equality, not authenticated D provenance (`:58,252`). |
| Local admission implementation | `crates/memory-compiler/src/admission.rs:916-939` | `admission_meta.fence_generation` and `admission_meta.protocol_sequence` | `observe_fence` at `admission.rs:900-913` | `final_publication_gate` at `admission.rs:952-982` | SQLite `admission_meta`, initialized at `admission.rs:427-432` | Inside the `install_fence` transaction (`admission.rs:916-939`) | **YES — VIOLATION.** The implementation independently increments and returns `fence_generation`; its documentation explicitly states it is not a D service API (`admission.rs:944-946`). |
| MemoryStore delegation to SQLite storage | `crates/memory-store/src/lib.rs:180,193` | No independent holder; returns the underlying storage `i64` sequence | `brain-cli/src/main.rs:987-1005` | Inherited from the underlying SQLite implementation | Inherited `canonical_forget_fences` persistence | Inherited from W1/W2 | **YES — INHERITED VIOLATION.** The wrapper delegates to `self.storage.forget_memory` and `forget_version`; it does not independently issue values (`memory-store/src/lib.rs:180,193`). |
| Test substitute (`FakeStorage`) | `crates/memory-store/src/lib.rs:219,271-274,685,740` | In-memory `next_fence_sequence` | Test callers at `:685,740` | Test-local increment | In-memory test state | Test-only; no production transaction | **NO RUNTIME ISSUANCE.** Explicitly excluded from production authority conclusions by `#[cfg(test)]` at `memory-store/src/lib.rs:219`. |
| Test substitute (`trait_guarantees`) | `crates/memory-storage/tests/trait_guarantees.rs:605,649` | Test-local `next_sequence` | Test assertions at `:605,649` | `saturating_sub(1)` conversion | Test-local state | Test-only | **NO RUNTIME ISSUANCE.** The sequence is generated inside a test implementation, not a production issuer (`trait_guarantees.rs:605,649`). |
| Storage fence-state reader | `crates/memory-storage-sqlite/src/lib.rs:170-187` | Existing canonical and authoritative fence rows | `is_fenced` and `ensure_not_forgotten` | Target existence and parent-Version rejection checks | Reads `canonical_forget_fences` and `authoritative_canonical_fences` | Read transaction boundary not established by supplied evidence | **NO ISSUANCE.** This site reads and enforces existing fence state (`lib.rs:170-187`). |
| Storage idempotency readers | `crates/memory-storage-sqlite/src/lib.rs:1085,1177` | Existing `fence_sequence` | `forget_memory` and `forget_version` idempotency branches | Existing target-row match | SQLite `canonical_forget_fences` | Within the respective operation paths; exact read transaction boundary not separately established | **NO NEW ISSUANCE.** Existing stored sequences are returned unchanged (`lib.rs:1085,1175-1188,1177`). |
| Storage watermark reader | `crates/memory-storage-sqlite/src/authoritative_fence.rs:64,81` | `canonical_authority_watermarks` | `read_watermarks` and `canonical_authority_watermarks` | Used by authoritative fence application and projection checks | SQLite `canonical_authority_watermarks` | Read transaction boundary not established by supplied evidence | **NO ISSUANCE.** This site reads persisted authority watermarks (`authoritative_fence.rs:64,81`). |
| Storage projection gate reader/comparer | `crates/memory-storage-sqlite/src/projection_gate.rs:127,180-191` | `storage_projections` | `projection_gate` | Required D cursor/fence comparison; generation corruption check | SQLite `storage_projections` | Read transaction boundary not established by supplied evidence | **NO D ISSUANCE.** It evaluates serviceability against supplied requirements and persisted projection values (`projection_gate.rs:127,180-191`). |
| Event-store local fence reader | `crates/memory-event-store-sqlite/src/forget_fence.rs:116,228` | `forget_fence.fence_seq` and `fence_meta.next_seq` | Fence lookup and `is_fenced` family | Local sequence-based fence-state evaluation | Independent SQLite fence database | Read transaction boundary not established by supplied evidence | **NO ADDITIONAL ISSUANCE.** These are readers of the locally allocated sequence system (`forget_fence.rs:116,228`). |
| Event-store authoritative fence readers | `crates/memory-event-store-sqlite/src/authoritative_fence.rs:227,385` | `authoritative_target_fences` | `is_namespace_fenced`, `is_target_fenced` | Existing authoritative target-fence state | SQLite `authoritative_target_fences` | Read transaction boundary not established by supplied evidence | **NO ISSUANCE.** These functions read existing authoritative projection rows (`authoritative_fence.rs:227,385`). |
| Compiler authoritative fence reader/comparer | `crates/memory-compiler/src/authoritative_fence.rs:67,80,138` | Compiler fence-gate state | `AuthoritativeCompilerFenceGate::evaluate_scopes` and publication authority | Scope visibility and publication fence evaluation | Persistence location not established by supplied evidence | Transaction boundary not established by supplied evidence | **NO ISSUANCE ESTABLISHED.** These are evaluation/publication authority interfaces; their complete provenance and persistence behavior require further evidence (`authoritative_fence.rs:67,80,138`). |
| Authorization in-memory fence state | `crates/memory-authorization/src/forget_fence.rs:117-133` | `HashMap<AuthorizationResourceRef, ForgetFenceState>` | `ForgetFence::state` at `:133` | `set_state` at `:129` and state lookup | Process memory only; no persistent sequence | No database transaction | **NO — NON-AUTHORITATIVE (physical bookkeeping).** This is pure in-memory state and contains no persisted logical sequence (`forget_fence.rs:117-133`). |
| CLI authoritative restore parameter assembly | `crates/brain-cli/src/main.rs:1167-1185` | Constructed `AuthoritativeFenceProjection` | `run_restore_authoritative` | `AuthorityRestoreGate` and downstream restore validation | Persistence occurs through the event-store projection application path; exact boundary not established by supplied evidence | Exact transaction boundary not established by supplied evidence | **UNVERIFIABLE.** The CLI supplies `D_AUTHORITY_ISSUER` and operator-provided generation/epoch parameters; cursor and digest come from stored values (`main.rs:1170-1172,1179`). |

## 3. Unauthorized issuance sites

### VIOLATION — `crates/memory-storage-sqlite/src/lib.rs:1098-1112`

`forget_memory` obtains `MAX(fence_sequence)+1` from SQLite and persists the resulting value as a logical fence sequence. It returns that value at `lib.rs:1124`. This directly violates the D-only issuer requirement.

### VIOLATION — `crates/memory-storage-sqlite/src/lib.rs:1194-1196`

`forget_version` independently allocates the next logical fence sequence and persists it. The existing-row idempotency branch at `lib.rs:1175-1188` does not remove the unauthorized allocation in the new-row path.

### VIOLATION — `crates/memory-event-store-sqlite/src/forget_fence.rs:125-150`

`record_forget` reads and advances its independent `fence_meta.next_seq` counter and returns the locally allocated sequence at `:150`. This is a second local logical fence-sequence issuer, explicitly separated from event-store backup/recovery at `forget_fence.rs:1-5`.

### VIOLATION — `crates/memory-compiler/src/admission.rs:930-939`

`install_fence` independently increments `fence_generation` and `protocol_sequence`, persists them, and returns the receipt. The local fence generation is subsequently consumed by `final_publication_gate` at `admission.rs:952-982`. Its own documentation states that this is not a D service API at `admission.rs:944-946`.

### NON-AUTHORITATIVE (physical bookkeeping) — `crates/memory-storage-sqlite/src/projection_gate.rs:243-266`

`rebuild_projection_from_authority` allocates a local projection `generation` using `MAX(generation)+1`. The generated value is a storage projection identifier, distinct from the D-issued `d_fence_generation` and `d_commit_cursor` inputs checked at `projection_gate.rs:234-238`. It is not established as a logical D Fence/Cursor value.

### NON-AUTHORITATIVE (physical bookkeeping) — `crates/memory-storage-sqlite/src/fts5.rs:148-174`

`advance_fts5_watermark` persists caller-supplied index watermark fields after monotonicity checks. The table has no issuer column at `fts5.rs:62`; the fields describe index progress rather than an independently issued D logical Fence/Cursor.

### NON-AUTHORITATIVE (physical bookkeeping) — `crates/memory-storage-sqlite/src/projection_gate.rs:78-96`

`record_projection` persists caller-supplied projection generation, D cursor, and D fence fields. It enforces monotonicity but does not independently create the D authority values.

### NON-AUTHORITATIVE (physical bookkeeping) — `crates/memory-authorization/src/forget_fence.rs:117-133`

The authorization fence is a process-local `HashMap` state mechanism. It has no persistent sequence allocation and is not an independent logical Fence/Cursor issuer.

### NON-AUTHORITATIVE (physical bookkeeping) — `crates/memory-store/src/lib.rs:180,193`

`MemoryStore` is a thin delegation layer. It exposes the underlying storage-returned sequence but does not independently allocate it. The actual violations are W1/W2 at `memory-storage-sqlite/src/lib.rs:1098-1112,1194-1196`.

### UNVERIFIABLE — `crates/memory-storage-sqlite/src/authoritative_fence.rs:87-110,179-210`

The storage API accepts caller-supplied D authority fields and persists them. Its input validation and watermark checks do not establish the authenticity of the claimed issuer. Whether every caller supplies genuine D-issued values requires authenticated caller identity, signed issuance records, or equivalent verifiable provenance.

### UNVERIFIABLE — `crates/memory-event-store-sqlite/src/authoritative_fence.rs:58,427,475,507-550`

The event-store projection implementation checks `issuer == "D"`, but the issuer is a caller-supplied string. Establishing actual D issuance requires signature or credential verification evidence, which is absent from the supplied implementation facts.

### UNVERIFIABLE — `crates/memory-event-store-sqlite/src/authoritative_fence.rs:242-252`

The namespace-level projection path also checks the issuer string. The supplied evidence does not establish an authenticated D identity or signed authority provenance.

## 4. UNVERIFIABLE

The following questions cannot be decided from the supplied static implementation evidence.

1. **Authenticity of D-issued values.** Required evidence: a verifiable issuance mechanism, such as D signing keys, signature verification, authenticated service credentials, or an equivalent trusted issuer channel. Relevant sites: `memory-storage-sqlite/src/authoritative_fence.rs:87-110,158-194`; `memory-event-store-sqlite/src/authoritative_fence.rs:58,242-252,411-550`.

2. **Actual runtime provenance of authoritative projection inputs.** Required evidence: complete production call-site inventory, caller identity and authentication configuration, and runtime traces showing where `AuthoritativeCanonicalFence` and `AuthoritativeFenceProjection` values originate. Relevant sites: `memory-storage-sqlite/src/authoritative_fence.rs:21-29,87`; `memory-event-store-sqlite/src/authoritative_fence.rs:411`; `brain-cli/src/main.rs:1167-1185`.

3. **Whether the local admission fence is contractually a separate domain fence or the logical D Fence.** Required evidence: an explicit architecture decision defining the semantics and authority domain of `admission_meta.fence_generation`, together with an approved mapping to or separation from D logical Fence values. Relevant sites: `memory-compiler/src/admission.rs:916-939,944-982`.

4. **Exact transaction and atomicity boundaries for authoritative projection writes.** Required evidence: complete enclosing transaction implementations, connection ownership, commit/rollback behavior, and relevant cross-component coordination. Relevant sites: `memory-storage-sqlite/src/authoritative_fence.rs:179-210`; `memory-storage-sqlite/src/fts5.rs:148-174`; `memory-storage-sqlite/src/projection_gate.rs:78-96,234-266`; `memory-event-store-sqlite/src/authoritative_fence.rs:507-550`.

5. **Cross-service linearization and consistency guarantees.** Required evidence: an implemented D service API or an explicit cross-service coordination protocol, including its commit/visibility guarantees and failure/recovery semantics. The supplied facts establish that no D service implementation exists in this repository; relevant local implementation documentation is `memory-compiler/src/admission.rs:944-946`.

6. **Complete semantics of compiler-side authoritative publication interfaces.** Required evidence: complete implementations and callers establishing how compiler fence values are obtained, persisted, refreshed, and validated against D authority. Relevant sites: `memory-compiler/src/authoritative_fence.rs:67,80,138`.

7. **Whether the storage projection generation is consumed externally as logical authority.** Required evidence: complete call-site and API-consumer analysis demonstrating whether `rebuild_projection_from_authority`'s returned value is used solely as a physical projection generation or exposed as a logical Fence/Cursor value. Relevant sites: `memory-storage-sqlite/src/projection_gate.rs:204-266`.

8. **Full production reachability of all issuance and projection paths.** Required evidence: production call graph and runtime execution traces covering `forget_memory`, `forget_version`, `record_forget`, `install_fence`, `apply_authoritative_forget_fence`, `apply_projection`, and `apply_target_projection`. Relevant sites: `memory-storage-sqlite/src/lib.rs:1055-1196`; `memory-event-store-sqlite/src/forget_fence.rs:102-150`; `memory-compiler/src/admission.rs:916-939`; `memory-event-store-sqlite/src/authoritative_fence.rs:242-550`.

## 5. Verdict

**NO — the claim that D is the sole logical Fence/Cursor issuer is not satisfied by the audited code.** SQLite storage independently allocates and returns logical fence sequences at `memory-storage-sqlite/src/lib.rs:1098-1112,1194-1196`; the event-store SQLite implementation independently advances `fence_meta.next_seq` at `memory-event-store-sqlite/src/forget_fence.rs:125-150`; and the compiler admission implementation independently advances `fence_generation` at `memory-compiler/src/admission.rs:930-939`. Furthermore, the authoritative projection paths establish only caller-supplied issuer-string equality, not authenticated D provenance, at `memory-storage-sqlite/src/authoritative_fence.rs:94-110` and `memory-event-store-sqlite/src/authoritative_fence.rs:427,475`.
