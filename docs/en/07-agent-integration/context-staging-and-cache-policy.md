---
document_metadata:
  domain: "agent-integration"
  role: "design-specification"
  steward: "USER-PRINCIPAL-DELEGATED"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: "USER-PRINCIPAL-DELEGATED"
      decision_date: "2026-12-02"
      approved_version:
        scheme: "content-hash"
        value: "5d44c243eaf20a508bad366b243eaede8016a3a7966f7c8b2a326ea51b33bff7"
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Owner stage/degradation direction, 2026-12-01"
        - "Owner C/G/H joint design-direction approval 2026-12-02 (invariants approved; OPEN implementation details & verification remain Unverified)"
        - "Issue #3144 acceptance criterion 3 is requirement provenance, not approval evidence for the current version"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "The 2026-12-02 Owner C/G/H design-direction approval covers approved invariants only; the current full-document revision is pending independent reapproval; runtime implementation and provider-specific defenses remain unverified."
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
    canonical_status: "Non-Canonical"
    canonical_scope: "Agent integration context staging and cache policy"
    canonical_scope_id: null
    canonical_scope_keywords:
      - "context-staging"
      - "cache-policy"
      - "degradation"
      - "applied-evidence"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "07-agent-integration/context-staging-and-cache-policy.md"
    zh-CN: "docs/zh-CN/07-agent-integration/context-staging-and-cache-policy.md"
---

- Source: [Normative source specification](../../../07-agent-integration/context-staging-and-cache-policy.md)
- Source revision: d507b2c0276df732b5961b41edb5ea6998a9e6f9
- Chinese counterpart: [上下文分级退化与缓存策略档位](../../zh-CN/07-agent-integration/context-staging-and-cache-policy.md)
<!-- bilingual-pair: ../../zh-CN/07-agent-integration/context-staging-and-cache-policy.md -->

# Context Staging and Cache Policy

**Status:** Normative stable-prefix and layout invariants; candidate provider-specific defenses and CCL/L0–L3 policy; implementation unverified
**Domain:** Agent Integration
**Decision baseline:** Owner direction, 2026-12-01

## 1. Purpose and governing principles

[CANDIDATE] Context injection and context erasure are complementary operations. Memory representation and active-context presence may progressively degrade as task relevance, attention requirements, and cooling conditions change. This is a proposed lifecycle model, not an implementation claim.

[CANDIDATE] Four conceptual stages describe an individual memory entry's representation and presence in active context: Stage 0 through Stage 3.

[DECIDED] KV-Cache layout MUST preserve a stable prefix and place request-/time-varying information after it, subject to the deterministic context-construction ordering rules in Sections 4 and 12.1.

[CANDIDATE] Cache Policy Tiers provide three proposed operating profiles: High-Cache / Low-Cost, Balanced, and Low-Cache / High-Freedom.

[UNVERIFIED] The conceptual state graph, stage transitions, cache policies, thresholds, and operational guarantees described here are not established runtime behavior. No Stage implementation is claimed.

## 2. Four-stage context degradation

Token estimates are relative to the same entry's Stage 0 rendered representation. They are planning targets, not measured guarantees.

| Stage | Representation | Intended presence | Relative tokens |
|---|---|---|---:|
| S0 | Full content, applicable evidence and qualifiers | Active context | 100% |
| S1 | Conclusion and essential qualifiers | Active context, reduced representation | 20–40% |
| S2 | `[mem_id:title/tags]` pointer | Active context, pointer only | 5–15% |
| S3 | No active-context entry; memory remains in storage | Absent from active context | 0% |

[CANDIDATE] S0 preserves the full rendered representation, including applicable evidence references and epistemic qualifiers.

[CANDIDATE] S1 preserves the conclusion and essential qualifiers. Omitted supporting detail remains in the authoritative memory record. Summarization must not create stronger certainty than the available evidence supports.

[CANDIDATE] S2 retains a compact identifier, title, and tags. Expansion requires explicit retrieval and successful identity/provenance verification.

[CANDIDATE] S3 removes the entry from active context but does not constitute Forget. The underlying memory remains subject to the authoritative memory and retrieval mechanisms.

[OPEN] Attention thresholds, task-relevance scoring, cooling thresholds, and minimum semantic-preservation tests for each transition are unspecified.

## 3. Conceptual lifecycle state machine and context_version

[CANDIDATE] The following is a conceptual design graph only. It does not describe or assert the existence of an implemented state machine.

```text
S0 <-> S1 <-> S2 <-> S3
```

| Transition | Minimum proposed condition | Retrieval requirement |
|---|---|---|
| S0 → S1 | Reduced attention or task relevance; conclusion remains sufficient | No new retrieval |
| S1 → S0 | Renewed relevance; authoritative full content available | Successful retrieval |
| S1 → S2 | Detailed representation no longer justified | No new retrieval |
| S2 → S1 | Explicit expansion request | Successful retrieval and identity verification |
| S2 → S3 | Pointer no longer justified | No new retrieval |
| S3 → S2 | Explicit retrieval discovers the memory | Successful retrieval and identity verification |
| S3 → S0 | Explicit full restoration request | Successful retrieval and authoritative evidence verification |

[ CANDIDATE ] S3 → S0 must not be authorized solely by a historical identifier, stale cache entry, or previously rendered snapshot. Current authoritative content and applicable evidence must be available and verified.

[CANDIDATE] Every actual Stage transition should have an auditable `operation_records` entry containing entry identity, previous and next Stage, reason, triggering operation, evidence or retrieval reference, and resulting `context_version`.

### 3.1 Unique context_version increment rule

[CANDIDATE] `context_version` follows one rule: increment exactly once for each newly published active-context snapshot whose observable rendered content, entry membership, ordering, placement, or snapshot semantics differ from the currently published snapshot.

| Event | Increment? | Rule |
|---|---|---|
| Stage-only metadata changes | No | Stage metadata changes without changing rendered entries, ordering, placement, or snapshot semantics |
| Stage transition changes rendered representation | Yes | The resulting changed snapshot is published |
| Snapshot publication with changed observable content or semantics | Yes | One increment per successfully published changed snapshot |
| Snapshot publication identical to current snapshot | No | Re-publication alone is not a change |
| Placement change | Yes | Actual entry placement or resulting order changes, even if rendered text is unchanged |
| Placement request with no effective ordering change | No | The published snapshot remains equivalent |
| Internal lifecycle observation only | No | No observable snapshot change |

[CANDIDATE] The increment is assigned at successful publication, not merely when a transition is proposed or a snapshot is constructed. Multiple mutations incorporated into one publication produce one increment, not one increment per mutation.

[OPEN] Atomic publication, concurrent publishers, version persistence, and the relationship with ForgetFence currentness require a separate implementation contract.

## 4. Relationship to existing tier systems

Stage is an additional conceptual dimension, orthogonal to existing tier systems.

| Dimension | Status | Responsibility |
|---|---|---|
| `ContextTier P0..P3` | Existing | Context placement and ordering |
| `CapabilityTier Tier1..3` | Existing | Adapter delivery, attestation, and reconciliation guarantees |
| Stage 0..3 | Proposed | Memory representation and active-context presence |

[CANDIDATE] Stage must not change, substitute for, or implicitly derive either `ContextTier` or `CapabilityTier`. A Stage transition alone cannot promote or demote an entry between ContextTier values or change adapter capability.

Existing repository facts:

- `crates/memory-context/src/lib.rs:63`: `ContextTier { P0, P1, P2, P3 }`.
- `crates/memory-context/src/lib.rs:1560`: `build_context` sorts by tier ascending, priority descending, and entry ID ascending.
- `crates/memory-context/src/lib.rs:71`: `ContextCandidate` has no explicit Stage or lifetime field.
- `crates/memory-context/src/lib.rs:169-202`: Existing snapshot and reconciliation structures include `ContextSnapshot`, `ChangeSetDelta`, `EntryExpiry`, and `ContextAcknowledgements`.
- The crate currently has no Compaction type.
- `06-memory-context/context-edit-operations.md`: Compact differs from canonical consolidation; Remove differs from Forget; fidelity remains subject to validation.
- `06-memory-context/context-budget-and-sufficiency.md`: Existing concepts include per-tier reserved capacity, protected entries, P0–P2 placement, P3 deferral, redundancy cleanup, and Insufficient reporting.
- `07-agent-integration/adapter-capability-tiers.md`: Existing adapter capability guarantees, state machine, and unresolved wire-level issues.
- `07-agent-integration/applied-evidence-contract.md`: Existing AppliedAttestation, verification rules, and candidate delivery-side ForgetFence currentness carrier.

[CANDIDATE] Stage selects a proposed representation before context construction. It does not control final ordering.

[DECIDED] Context entries MUST preserve the authoritative committed order of the complete Context Snapshot defined by `06-memory-context/context-versioning.md`; the cache layer MUST NOT derive a second ordering.

[DECIDED] KV-Cache prefix construction MUST operate on that fully constructed Snapshot order. It MUST NOT pin, reorder, promote, demote, or otherwise move Context entries to manufacture a reusable prefix.

[DECIDED] A cache boundary MAY identify only an unchanged prefix of that committed order. It MUST NOT override Snapshot membership, entry position, or canonical serialization.

[CANDIDATE] Adapter capability determines delivery and reconciliation guarantees, not Stage.

## 5. Cache Policy Tiers

| Policy | Objective | Prefix policy | Mutation freedom |
|---|---|---|---|
| High-Cache / Low-Cost | Maximize reusable prefix hits | Preserve established prefix | Tail-only mutation |
| Balanced | Balance reuse and freshness | Preserve stable prefix where compatible | Controlled mutation |
| Low-Cache / High-Freedom | Prioritize current correctness | Prefix hits may be sacrificed | Broad controlled mutation |

### 5.1 Operation boundaries

The following matrix is a proposed policy boundary, subordinate to Section 4 and Section 8.

| Operation | High-Cache / Low-Cost | Balanced | Low-Cache / High-Freedom |
|---|---|---|---|
| Append to tail | Allowed | Allowed | Allowed |
| Tail rotation | Tail only | Conditional | Allowed |
| In-place replacement | Outside protected prefix only | Conditional | Versioned snapshot |
| Cross-region movement | Outside protected prefix only | Conditional | Allowed subject to build_context |
| Fine-grained reordering | No prefix mutation | Conditional; actual ordering rule still applies | No bypass of actual ordering rule |
| Middle deletion | Forbidden inside protected prefix | Conditional | Allowed subject to budget rules |
| Compaction / rewritten representation | Outside prefix or new boundary | Preserve essential evidence | Preserve provenance and version |
| S3 exit | Tail-only | Versioned snapshot | Versioned snapshot |

[CANDIDATE] High-Cache / Low-Cost prohibits position degradation and middle deletion inside the protected cache prefix.

[CANDIDATE] An entry requiring degradation must not be silently moved across entries to preserve or manufacture a cache prefix. It may change position only through a layout operation permitted by the existing construction and placement rules.

[CANDIDATE] Balanced permits prefix invalidation when a justified freshness or correctness benefit exceeds its expected cache cost. The resulting snapshot must be versioned.

[CANDIDATE] Low-Cache / High-Freedom permits greater cache mutation but does not authorize bypassing `build_context`, protected-entry, or budget constraints.

[OPEN] The provider-specific cache boundary, prefix identity, equality definition, and invalidation accounting are not specified.

[UNVERIFIED] No runtime cache-boundary detection or prefix-protection mechanism is claimed to exist.

## 6. Cache economics and invalidation cost

Definitions:

- `H`: Probability of successful reuse of the relevant cached prefix.
- `r`: Cached-prefix read cost multiplier.
- `w`: Uncached-prefix write cost multiplier.
- `B`: Base input-token cost per token.
- `P`: Rendered token count in the affected prefix.

[CANDIDATE] Expected normalized prefix cost:

```text
C/B = H·r + (1-H)·w
```

For the specified Anthropic 5-minute cache pricing assumptions:

```text
r = 0.1
w = 1.25

C/B = 0.1H + 1.25(1-H)
```

[CANDIDATE] Approximate cost of one prefix mismatch:

```text
MismatchCost ≈ P × 1.25 × B
```

[TO_VALIDATE] These coefficients are pricing assumptions for a specified Anthropic 5-minute cache tier, not universal provider guarantees.

[CANDIDATE] This model covers cached-prefix token cost only. It excludes tail tokens, output tokens, and unrelated provider charges.

[CANDIDATE] Policy selection should consider both expected prefix reuse and the token-weighted cost of invalidation.

[OPEN] The operational measurement window, estimation method for H, and decision thresholds for selecting a profile remain unspecified.

## 7. Low-token retrieval after Stage 3

[CANDIDATE] Stage 3 entries remain absent from active context and may be discovered through explicit retrieval.

[CANDIDATE] A relevant discovery may produce one compact notification:

```text
Available memory: [mem_id:title/tags]
```

[CANDIDATE] A successful retrieval requires an authoritative record to be returned and its identity and provenance to be verified. A search hit or historical identifier alone is not successful expansion.

[CANDIDATE] Retrieval notification is not automatic full-content injection and cannot independently authorize S3 → S0.

### 7.1 Deduplication

[CANDIDATE] Proposed notification key:

```text
context_version + scope + tag
```

[CANDIDATE] At most one notification may be emitted for the same key. A changed context version, scope, or tag creates a distinct key.

[OPEN] Scope canonicalization, tag normalization, case sensitivity, empty-tag handling, and notification-key persistence remain unspecified.

### 7.2 Cooling

[CANDIDATE] A notification that produces neither successful expansion nor relevant use may create a cooling record for the corresponding candidate and retrieval scope.

[CANDIDATE] The following outcomes must remain distinguishable:

- No matching memory found.
- A memory was found but authoritative retrieval failed.
- Authoritative retrieval succeeded but expansion was not requested.
- Expansion succeeded but no relevant use followed.
- Expansion and relevant use succeeded.

[CANDIDATE] Cooling must suppress repeated notifications only within its applicable scope and interval. It must not suppress explicit user-requested retrieval or override authoritative retrieval and ForgetFence rules.

[OPEN] Cooling duration, start event, expiry behavior, reset conditions, and cross-version persistence require a separate specification.

### 7.3 Token target

[CANDIDATE] A Stage 2 pointer should target approximately 8–16 tokens per entry, including identifier and title/tag representation.

[UNVERIFIED] Actual token counts depend on provider, tokenizer, serialization, and language. The target is not a runtime guarantee.

[CANDIDATE] Stage 3 lookup remains demand-driven. Background retrieval must not silently reintroduce full Stage 0 content.

## 8. Budget interaction and protected entries

[CANDIDATE] Stage degradation is subordinate to existing context-budget and sufficiency rules. It does not replace or weaken:

- Per-tier reserved capacity.
- Protected-entry requirements.
- P0–P2 placement and selection rules.
- P3 deferral rules.
- Redundancy cleanup constraints.
- Insufficient reporting when required context cannot fit.

[CANDIDATE] Budget pressure may propose S0 → S1 → S2 → S3 only when the transition is semantically valid and does not violate existing constraints.

[CANDIDATE] Stage degradation must never be used to silently discard required P0–P2 placement, protected entries, or required evidence.

[CANDIDATE] Stage-based reduction does not authorize moving a protected entry into P3, bypassing P3 deferral semantics, or suppressing an Insufficient result.

[CANDIDATE] If the required context cannot be satisfied after all permitted operations, the existing Insufficient behavior takes precedence over forced degradation or silent omission.

[OPEN] Stage-aware allocation, transition eligibility under budget pressure, and interaction with lifecycle cooling require explicit validation.

## 9. Applied evidence and reconciliation

[CANDIDATE] A staged snapshot remains subject to the existing AppliedAttestation and verification contract. A desired Stage or generated snapshot does not prove that an adapter applied it.

[CANDIDATE] Applied evidence should identify the exact applied snapshot/version and resulting rendered representation.

[CANDIDATE] Stage transitions must not weaken authoritative ForgetFence semantics. S3 removal is not proof of canonical erasure.

[OPEN] Wire-level representation of Stage, cache-policy selection, transition operations, and reconciliation evidence remains unresolved.

[OPEN] Delivery-side ForgetFence currentness and cache-prefix reuse require a separate contract decision. This document does not modify `applied-evidence-contract.md`.

## 10. Metadata usage boundary

The front matter retains `usage_status: Active`.

[CANDIDATE] `usage_status: Active` means this document is available for ongoing design work, review, reference, and proposed changes. It is a document-usage lifecycle field only.

[CANDIDATE] `usage_status: Active` does not mean that the document is Approved, normative, canonical, implemented, independently verified, or binding on runtime behavior.

The 2026-12-02 design direction was approved; that historical approval does not apply to this current revision, whose modification status is Pending-Reapproval (approval applicability: Not-Applicable-To-Current-Version). Its normative status is Normative; implementation verification remains Unverified and canonical status remains Non-Canonical.

## 11. Status summary and non-claims

| Item | Status |
|---|---|
| Four-stage conceptual degradation model | CANDIDATE |
| Injection and erasure as complementary operations | CANDIDATE |
| Monotonic stable-prefix layout principle | DECIDED / Normative (Issue #3144) |
| Three Cache Policy Tiers | CANDIDATE |
| Stage and context_version increment rules | CANDIDATE |
| Stage independence from ContextTier and CapabilityTier | CANDIDATE |
| committed Context Snapshot order precedence over cache optimization | DECIDED / Normative |
| Retrieval notification and deduplication | CANDIDATE |
| Stage 2 8–16 token target | CANDIDATE / UNVERIFIED |
| Cache cost coefficients | CANDIDATE / TO_VALIDATE |
| Cooling duration and thresholds | OPEN |
| Cache boundary implementation | OPEN |
| Stage-aware budget integration | OPEN |
| Stage implementation and wire format | OPEN |
| End-to-end adapter behavior | UNVERIFIED |
| KV-Cache stable-prefix layout (§12.1) and completeness precedence (§12.2) | DECIDED / Normative (Issue #3144); provider-specific defenses and remaining CCL/L0–L3 policy remain CANDIDATE |

This document contains normative stable-prefix/layout invariants and separately labeled candidate design areas. It does not claim runtime implementation, independent verification, or canonical authority.

The protocol index currently declares `canonical current version: NOT DECLARED` (`08-bmcp-protocol/protocol-index.md:114`). Nothing in this document changes that declaration or establishes BMCP 1.2.17 as canonical.

## 12. KV-Cache Four-Zone Prefix Layout, Anti-SpliceLeak Defense, and CCL/L0–L3 Degradation (Issue #3144)

[DECIDED] This section freezes the stable-prefix layout and no-head-truncation invariants required by Issue #3144. It does not claim that any runtime or provider-specific mechanism is implemented or independently verified. The provider-specific Anti-SpliceLeak defenses and CCL/L0–L3 policy below remain candidate design material unless explicitly marked DECIDED.

### 12.1 Four-Zone Deterministic Prefix Layout & Side-Channel Defense

- **Zone 0 (Tenant / Security-Domain Isolation Anchor) — DECIDED:** Every cache namespace and cache key MUST be bound to the authenticated `tenant_id`, `workspace_id`, `security_tier`, and policy/cache `epoch`. Cache entries MUST NOT be reused across distinct security domains. Implementations MUST derive a domain-separated key from authenticated scope values (a keyed HMAC is an acceptable mechanism); missing or ambiguous scope MUST disable cache reuse (fail closed). Vendor-specific key fields and deployment configuration remain adapter-specific.
- **Zone 1 (Immutable Prefix Zone, Breakpoint BP-1) — DECIDED:** The stable prefix MUST use a deterministic, versioned ordering: `Tools (lexicographically frozen) -> System Prompt -> Static Charter`. Dynamic timestamps and request-specific tool additions/removals MUST NOT be inserted inside Zone 1. Permission changes MUST be enforced at the authorization/decode boundary; a cached prefix MUST never grant authority. A runtime that cannot verify the exact prefix identity/version MUST disable reuse for that prefix.
- **Zone 2 (Append-Only Working Set, Breakpoints BP-2/BP-3) — DECIDED:** Within a cache epoch, new working-set entries MUST append after the existing stable prefix. In-place mutation of cached prefix bytes and sliding-window/head truncation are strictly prohibited. Any edit, deletion, reorder, or compaction that changes bytes at or before the cache boundary MUST invalidate/rebuild the affected suffix from the first changed position under a new cache epoch. All Zone 2 entries MUST use the canonical serialization defined by the governing Context contract.
- **Zone 3 (Volatile Suffix Zone, No Cache Breakpoint) — DECIDED:** Exact wall-clock timestamps, request-specific/ephemeral RAG evidence, `context_integrity_manifest`, and `user_query` MUST be placed after the stable prefix. Changes confined to Zone 3 MUST NOT mutate or reorder Zones 0–2.
- **[CANDIDATE] Anti-SpliceLeak Non-Prefix Fusion Defense (`arXiv:2606.21842`):** Whenever `LMCache`/`CacheBlend` shares public RAG document chunks across requests, deployments MUST enable **SpliceDefense**: **QCP (Quantized Chunk Padding)** to neutralize the +104ms Step-Wave chunk-length oracle plus **CTBF (Constant-Time Boundary Fusion)**. Medium-sensitivity multi-tenant pools MAY layer **PrefixWall** (`arXiv:2603.10726v2`, 32B metadata tagging) or **SafeKV** (`arXiv:2508.08438`, private-by-default with async privacy detection).

### 12.2 Context Codec Commitment-Level Compaction (CCL) & L0–L3 Budget Degradation

- **[CANDIDATE] CCL Semantic Atomization (`arXiv:2605.17304`):** Every compacted semantic atom MUST retain `atom_id`, `type`, `evidence_spans`, `confidence`, `risk`, and `conflict_set`. **High-risk atoms, unresolved conflicts, and low-confidence critical atoms MUST NOT undergo lossy compaction or silent reconciliation.** Large observations MUST be externalized as `artifact_uri + content_hash` for 100% round-trip recoverability.
- **[CANDIDATE] Budget Utilization Formula (`u`):** Over the active capacity dimensions of `budget_vector` (`token_cap`, `byte_cap`, `entry_cap`) defined in `06-memory-context/context-budget-and-sufficiency.md` §10.1, `u = max(used_tokens / token_cap, used_bytes / byte_cap, used_entries / entry_cap) * 100%`, where `used_tokens` uses the pinned `tokenizer_profile` or the §10.1 deterministic UTF-8 byte upper bound when `tokenizer_profile == UNKNOWN`. `latency_cap` is enforced separately as an execution-time SLA bound and is not folded into context-window capacity utilization `u`. Fail-closed rule: if any active capacity cap `<= 0` or any dimension exceeds `100%` (`u > 100%`), classify deterministically as `L3` (or emit `Insufficient` if mandatory P0 anchors cannot fit).
- **[CANDIDATE] L0–L3 Budget Degradation State Machine (strictly disjoint intervals on budget utilization `u`):**
  - `L0 (u < 70%)`: Normal append-only Zone 2 operation.
  - `L1 (70% <= u < 82%)`: Tail-zone tool-output externalization slimming (zero Zone 1/2 prefix disruption).
  - `L2 (82% <= u <= 92%)`: Atomic generational compaction (`cache_epoch++`, trading 1 cache-miss turn for 10–30 subsequent high-hit turns); compacted output MUST pass the two-stage `CompactionFidelityValidator` in `06-memory-context/context-budget-and-sufficiency.md` (`COMPACTION_VALIDATION_FAILED` fails closed).
  - `L3 (u > 92%)`: Hard-limit explicit truncation + mandatory Zone 3 injection of `context_integrity_manifest` (`completeness: FULL | COMPACTED | PARTIAL | DEGRADED`, `omitted_segments`, `unresolved_conflicts`, `epistemic_gaps`, `recoverable_handle`), paired with Compression-Aware Abstention (`arXiv:2608.29934`) to block truncation hallucination. Truncated/omitted slices MUST carry `TRUNCATED`/`OMITTED` markers (`context-versioning.md` §14.7) and are forbidden from Full `Applied`. Conformance tests MUST verify deterministic boundary assignment at exact `u = 70%` (`L1`), `u = 82%` (`L2`), and `u = 92%` (`L2`).
- **[DECIDED] Fragment-to-Manifest Completeness Mapping (exclusive precedence):** Aggregate `context_integrity_manifest.completeness` is derived deterministically from the segment states (`FULL | COMPACTED | TRUNCATED | OMITTED` in `context-versioning.md` §14.7), evaluating the following rules in order and stopping at the first match: (1) `DEGRADED` takes precedence over every other value if the segment inventory is empty/unknown, L3 hard-limit truncation occurred, unresolved epistemic/conflict gaps require Compression-Aware Abstention, a required P0 anchor is missing, or a required `recoverable_handle` is missing/invalid; (2) otherwise `PARTIAL` iff at least one segment is `TRUNCATED`/`OMITTED`, all required P0 anchors remain intact, and a valid `recoverable_handle` exists; (3) otherwise `COMPACTED` iff at least one segment is `COMPACTED` and no segment is `TRUNCATED`/`OMITTED`; (4) otherwise `FULL` iff at least one segment exists and every segment is `FULL`. This is an exclusive priority order: `DEGRADED > PARTIAL > COMPACTED > FULL`. `PARTIAL` and `DEGRADED` MUST NOT be treated as complete or promoted to Full `Applied`.
