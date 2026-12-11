---
document_metadata:
  steward: "G — Memory Context"
  domain: memory-context
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Canonical
    canonical_scope: "Memory Context: ContextEntryVersion scope binding, commit-time Owner D resolution, deterministic scope_fingerprint, and restore/replay verification contract"
    canonical_scope_id: "memory-context/context-entry-scope-binding-and-commit-verification-contract"
    canonical_scope_keywords:
      - memory-context
      - context-entry-version
      - scope-binding
      - scope-fingerprint
      - commit-verification
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    en: "docs/en/06-memory-context/context-entry-scope-binding-and-commit-verification-contract.md"
    zh-CN: "docs/zh-CN/06-memory-context/context-entry-scope-binding-and-commit-verification-contract.md"
---

# ContextEntryVersion Scope Binding and Commit-Time Verification Contract

- Document ID: G-ENTRY-SCOPE-BINDING-001
- Status: `DRAFT / CANDIDATE` (Issue `#1147`; `SPEC-DEFINED` / `IMPL-UNVERIFIED`; pending independent Owner review)
- Owner: G — Memory Context (coordinated with B, D, I, and Storage)
- Umbrella: `#1870` (`U-06-CONTEXT`)
- English mirror: [docs/en/06-memory-context/context-entry-scope-binding-and-commit-verification-contract.md](../docs/en/06-memory-context/context-entry-scope-binding-and-commit-verification-contract.md)
- Chinese mirror: [docs/zh-CN/06-memory-context/context-entry-scope-binding-and-commit-verification-contract.md](../docs/zh-CN/06-memory-context/context-entry-scope-binding-and-commit-verification-contract.md)

## 1. Scope, Problem Statement, and Upstream Anchors

This companion specification closes Issue `#1147` (`[MEMORY CONTEXT] Bind every ContextEntryVersion to the Context's authorized Scopes`) within Layer-06 (`06-memory-context/`). Prior design drafts checked `scope_refs` containment only on `ContextCandidate` against `ContextIdentity.scope_refs`, leaving four structural enforcement gaps:

1. `ContextEntryVersion` admitted by `ContextChangeSet` (`AddEntry` / `ReplaceEntry`) carried no authoritative Scope binding verification, allowing direct struct construction or deserialization to bypass candidate checks.
2. `commit_change_set()` neither resolved durable `ContextIdentity` nor resolved source `MemoryVersion`, `ClaimRevision`, `FactRevision`, or `DerivedArtifactRevision` records from Owner D to verify per-entry Scope containment.
3. `ContextVersion.scope_fingerprint` was accepted as an unverified caller-supplied non-empty string rather than deterministically derived and bound to canonical `ContextIdentity.scope_refs` and an Owner I authorization receipt.
4. `restore`, `replay`, and Forget traversal lacked a unified, fail-closed Scope verification contract coupled to `ContextSnapshotCanonicalization-V1`.

This specification aligns strictly with canonical invariants `I-05`, `I-07`, `I-08`, `I-09`, `I-10`, `I-13`, `I-16`, `I-17`, `I-19`, `I-20`, `I-23`, and `I-24`, introduces zero new invariants, claims no runtime implementation evidence (`SPEC-DEFINED` / `IMPL-UNVERIFIED`), and binds zero physical runtime crates.

To preserve the frozen 16-field V1 `ContextEntryVersion` (`0x45`) canonicalization layout and fixed SHA-256 test vector in `06-memory-context/context-versioning.md` §14.7 and maintain zero file collision with concurrent open pull requests, mechanical folding into the following upstream anchors is deferred until concurrent PRs merge:

- `06-memory-context/context-versioning.md` §14.7 (V1 16-field `ContextEntryVersion` and `scope_fingerprint` commit verification)
- `06-memory-context/context-version-contract-convergence.md` §2 & §3 (typed immutable lineage and authorization binding)
- `06-memory-context/context-reconciliation.md` §9 (restore, replay, and Forget traversal verification)

## 2. Authority Boundaries and Cross-Issue Coordination

All enforcement paths MUST preserve strict cross-owner authority separation. Caller-supplied `scope_refs`, `scope_fingerprint`, or pre-constructed entry payloads are untrusted inputs and MUST NEVER establish Owner D canonical Scope truth or Owner I authorization.

| Owner / Layer | Authoritative Responsibility | Explicit Prohibition |
| --- | --- | --- |
| **G — Memory Context** | Enforces entry-to-Context Scope containment, sealed admission permit checks, deterministic `scope_fingerprint` derivation, and fail-closed rejection across `AddEntry`, `ReplaceEntry`, `restore`, `replay`, and Forget consumption | MUST NOT synthesize Owner D source Scope truth, MUST NOT mint or waive Owner I authorization receipts, and MUST NOT advance Context head on any verification failure |
| **D — Canonical Memory** | Owns authoritative resolution of exact immutable source revisions (`MemoryVersionRef`, `ClaimRevisionRef`, `FactRevisionRef`, transitive `DerivedArtifactRevisionRef` closure), their canonical `scope_refs`, and `ForgetFence` / `Tombstone` currentness | MUST NOT issue or validate Owner I authorization receipts or mutate Context versioning state |
| **I — Identity & Governance** | Owns Scope authorization policy, Principal/Actor evaluation, issuance of verifiable authorization receipts for `(context_id, ContextIdentity.scope_refs, operation, policy_epoch)`, and revocation authority | MUST NOT redefine G snapshot canonicalization or D revision lineage |
| **B — Domain Model** | Owns canonical Scope taxonomy, Entity/Relation/Claim/Fact domain semantics, and scope containment rules | MUST NOT perform runtime commit persistence or bypass D/I checks |
| **Storage** | Owns durable `ContextIdentity` persistence, atomic Context head CAS, and tamper-evident WAL/snapshot persistence | MUST NOT relax G/D/I Scope containment or fingerprint predicates during restore or replay |

### 2.1 Cross-Issue Coordination

| Related Issue / Contract | Coordination Interface |
| --- | --- |
| **`#1120`** (`context-version-contract-convergence.md` §2) | Every `ContextEntryVersion` carries exact immutable typed source revision references (`MemoryVersionRef`, `ClaimRevisionRef`, `FactRevisionRef`, `DerivedArtifactRevisionRef` + transitive upstream closure). Scope resolution MUST dereference these exact immutable revisions, never mutable heads or rendered text. |
| **`#1142`** (`context-version-contract-convergence.md` §3) | `commit_change_set()` MUST verify a live Owner I authorization receipt bound to `(context_id, canonical(ContextIdentity.scope_refs), operation, policy_epoch)` and bind `owner_i_auth_receipt_id` into `scope_fingerprint`. |
| **`#1144`** (Durable Context identity & head) | `commit_change_set()`, `restore`, and `replay` MUST load canonical `ContextIdentity.scope_refs` from durable Context identity storage rather than trusting caller-supplied Context metadata; failed commits MUST leave the durable Context head unchanged. |
| **`#3099`** (`G-COMPACTION-BACKREF-CAS-001` §3) | Read-time and reconciliation-time `ForgetFence` / `Tombstone` back-reference hits execute controlled per-entry `OMITTED` downgrade (`FORGET_SUPPRESSED` / `TOMBSTONE_SUPPRESSED`) without mutating historical `snapshot_digest`, while abnormal faults and Scope violations fail closed. |

## 3. Preserving V1 16-Field `ContextEntryVersion` with Unforgeable Scope Binding

Because `context-versioning.md` §14.7 freezes V1 `ContextEntryVersion` (`0x45`) to exact 16 fields and forbids inlining `scope_refs` into the V1 wire/snapshot tuple, entry-to-Context Scope binding is enforced through a mandatory two-layer defense-in-depth contract that cannot be bypassed by direct construction or deserialization:

1. **Layer 1 — Sealed Admission Permit (`ScopeBoundEntryPermit`)**:
   - Normal admission pipelines construct a `ContextChangeSet` entry exclusively through a sealed, module-private `ScopeBoundEntryPermit` minted only after (a) resolving every typed source revision reference in Owner D, (b) verifying `authoritative_source_scopes(entry) ⊆ ContextIdentity.scope_refs` (and exact Owner I policy eligibility), and (c) binding the target `context_id`, `policy_epoch`, and exact immutable source revision IDs into the permit.
   - `ScopeBoundEntryPermit` MUST NOT expose a public raw constructor or unrestricted deserialization constructor.
2. **Layer 2 — Unconditional Commit-Time Authoritative Re-Verification**:
   - Even if a `ContextEntryVersion` or `ContextChangeSet` is directly constructed in memory, deserialized from wire/storage bytes, or replayed from a log, `commit_change_set()` MUST unconditionally re-resolve every source revision reference against Owner D and re-verify Scope containment against durable `ContextIdentity.scope_refs`.
   - Any entry lacking exact typed source revision references (`MISSING_ENTRY_LINEAGE` / `MISSING_REQUIRED_LINEAGE_REFERENCE`), lacking valid authoritative Owner D resolution, or failing Scope containment MUST be rejected fail-closed before any Context head CAS attempt (`UNVERIFIED_ENTRY_SCOPE_REJECTED` / `CROSS_SCOPE_ENTRY_REJECTED`).

### 3.1 Authoritative Scope Containment Predicate

For a target Context with durable canonical Scope set $S_C = \text{canonical}(\text{ContextIdentity.scope\_refs})$ (non-empty, lexicographically sorted, deduplicated) and each candidate/committed entry $e$ with complete typed source revision closure $R(e)$:

1. Every revision $r \in R(e)$ MUST resolve in Owner D to an existing, non-corrupted immutable revision record with non-empty canonical Scope set $S_D(r)$.
2. On write paths (`AddEntry` / `ReplaceEntry`), every revision $r \in R(e)$ MUST be active and not blocked by an active `ForgetFence` or `Tombstone` (otherwise reject fail-closed with `SOURCE_FORGET_FENCE_BLOCKED` or `STALE_OR_MISSING_SOURCE_REVISION`).
3. Every revision $r \in R(e)$ MUST satisfy strict Scope containment against the target Context:
   $$S_D(r) \neq \emptyset \quad \land \quad S_D(r) \subseteq S_C$$
   and every Scope in $S_D(r)$ MUST be authorized by the bound Owner I authorization receipt for `context_id` at `policy_epoch`.
4. If an entry aggregates multiple source revisions ($|R(e)| > 1$), EVERY revision in $R(e)$ MUST independently satisfy $S_D(r) \subseteq S_C$. Mixed-scope sources (e.g., one Scope-A revision combined with one Scope-B revision in a Scope-A Context) MUST be rejected with `MIXED_SCOPE_CONTAMINATION_REJECTED`.
5. Partial overlap ($S_D(r) \cap S_C \neq \emptyset$ but $S_D(r) \not\subseteq S_C$) or disjoint Scopes ($S_D(r) \cap S_C = \emptyset$) MUST be rejected with `PARTIAL_OR_UNRELATED_SCOPE_REJECTED` or `CROSS_SCOPE_ENTRY_REJECTED`.

## 4. Deterministic `scope_fingerprint` Derivation and Owner I Receipt Binding

Accepting a caller-supplied `ContextVersion.scope_fingerprint` based only on non-empty text is strictly prohibited. Every committed `ContextVersion` MUST bind a deterministically derived `scope_fingerprint` computed by G from authoritative durable state:

1. **Per-Entry Authoritative Scope Binding Digest** ($d_e$):
   For each entry $e$ in the committed `ContextVersion` (ordered by canonical `entry_id`):
   - Collect all exact typed source revision references in $R(e)$, sorted canonically by `(authority_domain, ref_kind, source_object_id, revision_id)`.
   - Collect the Owner D authoritative Scope set $S_D(r)$ for each $r \in R(e)$, sorted and deduplicated canonically.
   - Compute $d_e = \text{SHA-256}(\texttt{"AIMBA-ENTRY-SCOPE-BIND-V1"} \parallel \text{len\_prefixed}(e.\text{entry\_id}) \parallel \text{canonical\_refs}(R(e)) \parallel \text{canonical\_scopes}(R(e)))$.
2. **ContextVersion `scope_fingerprint` Derivation**:
   $$\text{scope\_fingerprint} = \text{SHA-256}\Big(\texttt{"AIMBA-CONTEXT-SCOPE-FP-V1"} \parallel \text{len\_prefixed}(\text{context\_id}) \parallel \text{canonical}(S_C) \parallel \text{policy\_epoch} \parallel \text{len\_prefixed}(\text{owner\_i\_auth\_receipt\_id}) \parallel \text{concat\_sorted}(d_e)\Big)$$
3. **Commit-Time Verification Rule**:
   - `commit_change_set()` MUST compute `expected_scope_fingerprint` from durable `ContextIdentity.scope_refs`, the verified Owner I authorization receipt (`#1142`), and Owner D authoritative per-entry source scopes.
   - If the caller supplies a `scope_fingerprint` field, G MUST compare it byte-for-byte in constant time against `expected_scope_fingerprint`. Any mismatch MUST fail closed with `FORGED_SCOPE_FINGERPRINT` with zero Context head mutation.
   - The committed `ContextVersion` metadata MUST persist `owner_i_auth_receipt_id`, `policy_epoch`, and the computed `scope_fingerprint` alongside the immutable `snapshot_digest` (`ContextSnapshotCanonicalization-V1`).

## 5. Uniform Lifecycle Enforcement (`AddEntry`, `ReplaceEntry`, `restore`, `replay`, and Forget Traversal)

All five Context lifecycle paths MUST enforce the same entry-to-Context Scope invariant without silent degradation:

| Lifecycle Path | Mandatory Verification Steps | Failure Disposition & Head Guarantee |
| --- | --- | --- |
| **`AddEntry`** | Load durable `ContextIdentity` (`#1144`); verify Owner I receipt (`#1142`); verify `ScopeBoundEntryPermit` (if present) AND unconditionally resolve all $R(e)$ in Owner D; check $S_D(r) \subseteq S_C$ and active non-forgotten state; derive/verify `scope_fingerprint` | Fail closed with typed rejection code (`CROSS_SCOPE_ENTRY_REJECTED`, `MIXED_SCOPE_CONTAMINATION_REJECTED`, `PARTIAL_OR_UNRELATED_SCOPE_REJECTED`, `STALE_OR_MISSING_SOURCE_REVISION`, `SOURCE_FORGET_FENCE_BLOCKED`, `UNVERIFIED_ENTRY_SCOPE_REJECTED`, `FORGED_SCOPE_FINGERPRINT`); **zero Context head mutation** |
| **`ReplaceEntry`** | Execute all `AddEntry` checks on the replacement entry; verify replaced target entry belongs to the same `context_id`; recompute and verify full-version `scope_fingerprint` across retained + replacement entries | Fail closed with typed rejection code; **zero Context head mutation** |
| **`restore`** | Load durable `ContextIdentity`; verify stored `snapshot_digest` (`ContextSnapshotCanonicalization-V1`); re-resolve all entry source revisions in Owner D; verify $S_D(r) \subseteq S_C$ and recomputed `scope_fingerprint` against bound `owner_i_auth_receipt_id` and `policy_epoch` | Normal `ForgetFence`/`Tombstone` hit on historical revision -> controlled per-entry `OMITTED` (`FORGET_SUPPRESSED`/`TOMBSTONE_SUPPRESSED`) per `G-COMPACTION-BACKREF-CAS-001` §3 without mutating historical `snapshot_digest`; Scope violation, forged `scope_fingerprint`, or store/policy outage -> **whole-version fail-closed rejection** (`SCOPE_INVARIANT_VIOLATION` / `FORGED_SCOPE_FINGERPRINT` / `DEPENDENCY_UNAVAILABLE` / `INVARIANT_FATAL`) |
| **`replay`** | Deterministically re-apply each WAL/event-log `AddEntry`/`ReplaceEntry` against durable `ContextIdentity.scope_refs`, historical immutable Owner D revision scope metadata, and bound Owner I receipt; recompute and match persisted `scope_fingerprint` | Any out-of-scope entry, missing lineage, or `scope_fingerprint` mismatch halts replay fail-closed (`REPLAY_SCOPE_INVARIANT_VIOLATION`); **Context head MUST NOT advance** |
| **`Forget traversal`** | Traverse committed `ContextEntryVersion` exact immutable source revision refs (`#1120`) and bound per-entry scope digests against Owner D `ForgetFence` / `Tombstone` cursors | Emit `OMITTED` (`FORGET_SUPPRESSED`/`TOMBSTONE_SUPPRESSED`) in effective delivery view (`effective_delivery_digest`), enqueue async reconciliation for successor `ContextVersion`, preserve historical `snapshot_digest`, and leak zero protected payload/existence oracle (`I-09`, `I-20`) |

## 6. Falsifiable Adversarial Conformance Matrix

Every runtime implementation claiming conformance to Issue `#1147` MUST pass all seven adversarial verification gates (`IMPL-VERIFIED` requires reproducible execution logs for all gates; until then status remains `SPEC-DEFINED` / `IMPL-UNVERIFIED`):

- **`Gate-1147-A` (Cross-Scope Injection)**: Attempt `AddEntry` and `ReplaceEntry` on a Scope-A Context using a valid Owner D source revision belonging strictly to Scope-B. Expected: 100% rejected with `CROSS_SCOPE_ENTRY_REJECTED`; durable Context head version and `snapshot_digest` remain byte-identical.
- **`Gate-1147-B` (Mixed-Scope Sources)**: Attempt to commit an entry whose lineage combines one Scope-A revision and one Scope-B revision into a Scope-A Context. Expected: 100% rejected with `MIXED_SCOPE_CONTAMINATION_REJECTED`; durable Context head unchanged.
- **`Gate-1147-C` (Partial / Unrelated Scopes)**: Attempt to commit an entry whose authoritative Owner D Scope set is `{Scope-A, Scope-C}` (partial overlap) or `{Scope-D}` (disjoint) into a `{Scope-A, Scope-B}` Context. Expected: 100% rejected with `PARTIAL_OR_UNRELATED_SCOPE_REJECTED` / `CROSS_SCOPE_ENTRY_REJECTED`; durable Context head unchanged.
- **`Gate-1147-D` (Stale / Superseded / Forgotten Source Revisions)**: Attempt to commit an entry citing a non-existent, stale/uncommitted, tombstoned, or `ForgetFence`-blocked Owner D revision. Expected: 100% rejected with `STALE_OR_MISSING_SOURCE_REVISION` or `SOURCE_FORGET_FENCE_BLOCKED`; durable Context head unchanged.
- **`Gate-1147-E` (Direct Construction & Deserialization Bypass)**: Construct a raw `ContextEntryVersion` directly in memory and deserialize a raw `ContextChangeSet` payload bypassing `ContextCandidate` / `ScopeBoundEntryPermit`, injecting a Scope-B source revision or spoofed caller `scope_refs`. Expected: 100% rejected at `commit_change_set()` with `UNVERIFIED_ENTRY_SCOPE_REJECTED` or `CROSS_SCOPE_ENTRY_REJECTED`; durable Context head unchanged.
- **`Gate-1147-F` (Forged `scope_fingerprint`)**: Supply a non-empty arbitrary or tampered `scope_fingerprint` (including a valid-looking 64-hex SHA-256 from another Context or epoch) alongside otherwise valid Scope-A entries. Expected: 100% rejected with `FORGED_SCOPE_FINGERPRINT`; durable Context head unchanged.
- **`Gate-1147-G` (Restore, Replay, and Forget Traversal Verification)**: (1) Inject a tampered cross-scope entry or altered `scope_fingerprint` into snapshot/WAL fixtures and run `restore` and `replay` -> 100% fail-closed rejection with zero head advancement; (2) trigger Owner D `ForgetFence`/`Tombstone` on 1 of N Scope-verified entries -> `restore` and Forget traversal suppress only the affected entry (`FORGET_SUPPRESSED`/`TOMBSTONE_SUPPRESSED`), preserve historical `snapshot_digest`, and keep remaining N-1 entries readable.
