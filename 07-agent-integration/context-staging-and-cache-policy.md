---
document_metadata:
  domain: agent-integration
  role: design-specification
  steward: USER-PRINCIPAL-DELEGATED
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
        - "Owner stage/degradation direction, 2026-12-01"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Owner direction recorded; no implementation or independent verification."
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
    canonical_scope: "Agent integration context staging and cache policy"
    canonical_scope_id: null
    canonical_scope_keywords:
      - context-staging
      - cache-policy
      - degradation
      - applied-evidence
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: "docs/en/07-agent-integration/context-staging-and-cache-policy.md"
    zh-CN: "docs/zh-CN/07-agent-integration/context-staging-and-cache-policy.md"
---

# Context Staging and Cache Policy

**Status:** Draft / Informative / Unverified  
**Domain:** Agent Integration  
**Decision baseline:** Owner direction, 2026-12-01

## 1. Purpose and governing principles

[DECIDED] Context injection and context erasure are simultaneous operations. Memory must progressively degrade as task relevance, attention requirements, and cooling state change; it must not be modeled as an all-or-nothing retention decision.

[DECIDED] Four lifecycle stages define the representation and presence of an individual memory entry in active context: Stage 0 through Stage 3.

[DECIDED] Cache layout follows a monotonic stability principle: information that changes least appears earliest; information that changes more frequently or is more likely to degrade appears later.

[CANDIDATE] Cache Policy Tiers provide three configurable operating profiles: High-Cache / Low-Cost, Balanced, and Low-Cache / High-Freedom.

[TO_VALIDATE] These policies specify target behavior, not implemented or independently verified runtime guarantees.

## 2. Four-stage context degradation

Token estimates below are relative to the same entry's Stage 0 rendered representation. They are planning ranges, not measured guarantees.

| Stage | Representation | Active-context position | Relative tokens | Typical transition trigger |
|---|---|---|---:|---|
| S0 | Full content, detailed evidence and qualifiers | High-attention / high-priority region | 100% | Initial activation; verified reactivation |
| S1 | One-line conclusion with reduced supporting detail | Lower-priority region, after stable prefix | 20–40% | Attention decreases; task advances; evidence can be summarized without losing required meaning |
| S2 | `[mem_id:title/tags]` pointer only | Low-priority tail / reference region | 5–15% | Detailed representation is no longer needed, but discoverability remains useful |
| S3 | No entry in active context; memory remains in the memory store | Absent from active context | 0% | Cooling or task completion makes even a pointer unnecessary |

[CANDIDATE] Stage 0 preserves the full rendered representation, including applicable evidence references and epistemic qualifiers.

[CANDIDATE] Stage 1 preserves the conclusion and essential qualifiers. Detailed evidence is omitted from the rendered entry, not deleted from its authoritative memory record.

[CANDIDATE] Stage 2 retains only a compact identifier, title, and tags. Expansion requires an explicit retrieval operation.

[DECIDED] Stage 3 removes the entry from active context but does not constitute Forget. The underlying memory remains searchable through the active retrieval mechanism.

[TO_VALIDATE] Stage transitions must preserve memory identity and sufficient provenance to prevent a degraded rendering from being mistaken for a new canonical memory.

## 3. Lifecycle state machine

[DECIDED] The permitted conceptual state graph is:

```text
S0 <-> S1 <-> S2 <-> S3
```

| Transition | Condition | Retrieval evidence required? | Context version |
|---|---|---|---|
| S0 → S1 | Attention decreases; conclusion remains sufficient | No new retrieval required | New version if rendered snapshot changes |
| S1 → S0 | Renewed attention or task relevance | Yes, authoritative content must be available | New version if rendered snapshot changes |
| S1 → S2 | Detailed content no longer justified | No | New version |
| S2 → S1 | Pointer expansion requested and memory retrieved | Yes | New version |
| S2 → S3 | Pointer no longer justified | No | New version |
| S3 → S2 | Retrieval explicitly discovers the memory | Yes | New version |
| S3 → S0 | Direct restoration of full representation | Yes, successful retrieval and authoritative evidence verification | New version |

[DECIDED] S3 → S0 without retrieval evidence is prohibited. A historical identifier, stale cache entry, or previously rendered snapshot is not sufficient evidence for direct restoration.

[DECIDED] Every stage transition must be represented in `operation_records`.

[CANDIDATE] A transition record should contain at least: entry identity, previous stage, next stage, transition reason, triggering operation, evidence or retrieval reference, and resulting context version.

[DECIDED] A transition that changes the rendered active snapshot produces a new `context_version`. An internal lifecycle observation that changes neither rendered entries nor snapshot semantics does not independently require a new version.

[DECIDED] S3 is a context Remove operation, not a Forget operation. Forget requires the separate authoritative forgetting and fence semantics; context removal must never be treated as proof of canonical erasure.

[TO_VALIDATE] The exact atomicity and ordering relationship between stage transitions, snapshot publication, operation records, and ForgetFence currentness requires separate validation.

## 4. Relationship to existing tier systems

The repository already has two independent tier systems. Stage introduces a third, orthogonal dimension.

| Dimension | Existing/new | Meaning | Primary responsibility |
|---|---|---|---|
| `ContextTier P0..P3` | Existing | Context ordering dimension | Placement and ordering |
| `CapabilityTier Tier1..3` | Existing | Adapter capability level | Delivery, attestation, reconciliation guarantees |
| `Stage 0..3` | New | Memory-entry lifecycle and representation | Progressive degradation and active-context removal |

[DECIDED] Stage is not `ContextTier`. Stage is not `CapabilityTier`.

[DECIDED] No numeric or one-to-one mapping between these three dimensions is implied.

Existing repository facts:

- `crates/memory-context/src/lib.rs:63`: `ContextTier { P0, P1, P2, P3 }`.
- `crates/memory-context/src/lib.rs:1560`: `build_context` sorts by tier ascending, priority descending, and entry ID ascending.
- `crates/memory-context/src/lib.rs:71`: `ContextCandidate` contains identity, lifecycle, tier, priority, rendered content, evidence, qualifiers, and content hash, but no explicit degradation-stage or lifetime field.
- `crates/memory-context/src/lib.rs:169-202`: `ContextSnapshot`, `ChangeSetDelta`, `EntryExpiry`, and `ContextAcknowledgements` define existing snapshot and reconciliation structures.
- The crate currently has no Compaction type.
- `06-memory-context/context-edit-operations.md:64-67,86,88`: Compact is distinct from canonical consolidation; Remove is distinct from Forget; fidelity remains TO_VALIDATE.
- `06-memory-context/context-budget-and-sufficiency.md:22,52,75,79`: reserved per-tier capacity, protected entries, P0–P2 placement, P3 deferral, redundancy cleanup, and Insufficient behavior are existing documented concepts.
- `07-agent-integration/adapter-capability-tiers.md:62-63,85,104,122,157-174,187,212,226`: existing adapter capability guarantees, state machine, Session H checklist, and OPEN wire-level issues.
- `07-agent-integration/applied-evidence-contract.md`: existing AppliedAttestation, verification rules, and candidate delivery-side ForgetFence currentness carrier.

[CANDIDATE] Stage determines representation before placement; `ContextTier` determines placement after representation selection. A Stage 1 entry may still occupy P0 if its current task importance justifies it. A Stage 0 entry may occupy a lower tier when its priority requires that placement.

[CANDIDATE] Adapter capability determines what delivery and reconciliation claims can be made about the resulting snapshot; it does not determine the memory's Stage.

## 5. Cache Policy Tiers

Three profiles define the permitted mutation boundary.

| Policy | Primary objective | Prefix rule | Mutation freedom |
|---|---|---|---|
| High-Cache / Low-Cost | Maximize reusable prefix hits | Strictly preserve established prefix | Tail-only rotation |
| Balanced | Balance prefix reuse and context freshness | Preserve stable prefix where practical | Controlled movement and replacement |
| Low-Cache / High-Freedom | Maximize representation and placement accuracy | Prefix hits may be sacrificed deliberately | Broad controlled mutation |

### 5.1 Operation boundary matrix

The following matrix defines policy boundaries for the active rendered context.

| Operation | High-Cache / Low-Cost | Balanced | Low-Cache / High-Freedom |
|---|---|---|---|
| Append to tail | Allowed | Allowed | Allowed |
| Tail rotation | Allowed; tail only | Allowed | Allowed |
| In-place replacement | Forbidden inside protected prefix; conditional at tail | Conditional; same slot and compatible rendering | Allowed with versioned snapshot |
| Cross-region position degradation | Forbidden inside cached prefix; allowed only outside it | Conditional; prefix movement must be justified | Allowed |
| Fine-grained reordering | Forbidden inside cached prefix | Conditional; stable prefix retained | Allowed |
| Middle deletion | Forbidden inside cached prefix | Conditional; only when removal is necessary and versioned | Allowed |
| Compaction / rewritten representation | Conditional; only outside prefix or at a new cache boundary | Conditional; preserve essential evidence and record the change | Allowed; provenance and versioning required |
| S3 exit from active context | Conditional; tail-only removal, never middle-prefix removal | Allowed with versioned snapshot | Allowed with versioned snapshot |

[DECIDED] Under High-Cache / Low-Cost, position degradation inside the cached prefix is forbidden.

[DECIDED] Under High-Cache / Low-Cost, middle deletion inside the cached prefix is forbidden.

[CANDIDATE] For High-Cache / Low-Cost, an entry requiring degradation must first be positioned outside the protected prefix through an independently permitted layout operation, or wait until a new cache boundary is established. It must not silently invalidate the existing prefix.

[CANDIDATE] Balanced permits prefix mutation only when the expected freshness or correctness benefit justifies the additional cache cost. The mutation must be explicit and versioned.

[CANDIDATE] Low-Cache / High-Freedom permits deliberate prefix mutation when correctness, current task relevance, or representation fidelity takes priority over cache reuse.

[TO_VALIDATE] Cache boundary identification, prefix protection, and mutation accounting require implementation-level definition.

## 6. Cache economics and invalidation cost

Let:

- `H` = probability that the relevant cached prefix is reused successfully.
- `r` = cached-prefix read cost multiplier.
- `w` = uncached-prefix write cost multiplier.
- `B` = base input-token cost per token.
- `P` = number of rendered tokens in the affected cached prefix.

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

[CANDIDATE] One cache-prefix mismatch has an approximate cost:

```text
MismatchCost ≈ P × 1.25 × B
```

[TO_VALIDATE] These coefficients are pricing assumptions for the specified Anthropic 5-minute cache tier, not universal provider guarantees.

[DECIDED] This model describes expected cost for cached-prefix tokens only. It excludes tail-token costs, generated output tokens, and unrelated provider charges.

[CANDIDATE] Policy selection should account for expected prefix reuse probability and the token-weighted cost of invalidation, rather than treating cache hit rate as an isolated optimization target.

## 7. Low-token retrieval after Stage 3

[DECIDED] Stage 3 entries are absent from active context. They remain discoverable through explicit retrieval tools.

[CANDIDATE] A retrieval subsystem may emit one explicit, low-token signal when a relevant Stage 3 memory is discovered:

```text
Available memory: [mem_id:title/tags]
```

[CANDIDATE] The signal is a retrieval notification, not automatic full-content injection.

[CANDIDATE] Deduplication key:

```text
context_version + scope + tag
```

The same key may produce at most one notification. A new context version, scope, or tag establishes a distinct notification key.

[CANDIDATE] If a retrieval notification produces no successful expansion or relevant use, record a cooling entry so the same candidate is not repeatedly surfaced during the applicable cooling interval.

[TO_VALIDATE] Cooling duration, expiry behavior, and whether an unsuccessful lookup is distinguished from an unsuccessful expansion require separate specification.

[CANDIDATE] A Stage 2 pointer index should target approximately 8–16 tokens per entry, including its compact identifier and title/tag representation. Actual tokenization is provider- and tokenizer-dependent.

[CANDIDATE] Stage 3 lookup should remain demand-driven. Background retrieval must not silently reintroduce full Stage 0 content.

## 8. Budget interaction and protected entries

[DECIDED] Context degradation does not override existing budget sufficiency and protected-entry semantics.

Existing documented constraints include per-tier reserved capacity, protected entries, P0–P2 selection, P3 deferral, and Insufficient reporting instead of silent P0 loss.

[CANDIDATE] Budget pressure may trigger S0 → S1 → S2 → S3 only when the corresponding lifecycle transition is semantically valid. Token reduction alone does not authorize deletion of required evidence or protected content.

[DECIDED] An implementation must not silently discard protected P0 content to satisfy a budget.

[TO_VALIDATE] Stage-aware budget allocation and the interaction between protected entries and lifecycle cooling require explicit validation.

## 9. Applied evidence and reconciliation

[CANDIDATE] A staged snapshot remains subject to the existing AppliedAttestation and verification contract. The existence of a desired stage or a generated snapshot does not prove that an adapter applied it.

[CANDIDATE] Applied evidence should identify the exact applied snapshot/version and the resulting rendered representation, so that a degraded entry is not confused with a full-content delivery.

[DECIDED] Stage transitions must not weaken authoritative ForgetFence semantics. A memory removed from active context by S3 is not thereby proven forgotten.

[OPEN] Wire-level representation of Stage, cache-policy selection, transition operations, and reconciliation evidence remains unresolved.

[OPEN] The relationship between delivery-side ForgetFence currentness and cache-prefix reuse requires a separate contract decision.

## 10. Decision status and non-claims

| Item | Status |
|---|---|
| Four-stage degradation direction | DECIDED |
| Simultaneous injection and erasure principle | DECIDED |
| Monotonic cache-layout principle | DECIDED |
| Three configurable cache policy profiles | CANDIDATE |
| Policy operation boundaries in Section 5 | CANDIDATE, with explicit hard prohibitions |
| Stage-to-context-version rules | CANDIDATE |
| Retrieval notification and deduplication | CANDIDATE |
| 8–16 token Stage 2 index target | CANDIDATE |
| Cache cost model and specified coefficients | CANDIDATE / TO_VALIDATE |
| Stage-aware implementation and wire format | OPEN |
| Cooling interval and operational thresholds | TO_VALIDATE |
| End-to-end adapter behavior | TO_VALIDATE |

This document records a proposed agent-integration design. It does not claim implementation, independent verification, approval, or canonical authority.

The protocol index currently declares `canonical current version: NOT DECLARED` (`08-bmcp-protocol/protocol-index.md:114`). Nothing in this document changes that declaration or establishes BMCP 1.2.17 as canonical.

---
