---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-context
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-10"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3343"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "Pending independent architecture review and ratification for CM13-03 (#3343)."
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
    source: "06-memory-context/multi-slot-budget-u-layout-and-surgical-edit-contract.md"
    en: null
    zh-CN: "docs/zh-CN/06-memory-context/multi-slot-budget-u-layout-and-surgical-edit-contract.md"
---

# Multi-Slot Context Budget, Dual-Zone Prefix-Stable U-Shaped Layout, and Surgical Edit Contract

- Source: [Normative source specification](../../../06-memory-context/multi-slot-budget-u-layout-and-surgical-edit-contract.md)
- Source revision: 2bfe2bd960ef97e158fc7211e0b415bc757d0573
- Chinese counterpart: [多槽位上下文预算、双区前缀稳定 U 型布局与外科手术式编辑契约](../../zh-CN/06-memory-context/multi-slot-budget-u-layout-and-surgical-edit-contract.md)

## 1. Purpose, Scope, and Ownership

This specification establishes the standalone normative contract for **CM13-03** (`#3343`):

1. A **Five-Slot Token Budget Model** with hard floors, one-way elastic borrowing, KV prefix-cache reuse accounting, and four decidable multi-round retrieval sufficiency stopping conditions.
2. A **Dual-Zone Prefix-Stable U-Shaped Layout** (**Zone A** Prefix-Locked Primacy Zone + **Zone B** Volatile Suffix & Recency Tail) that simultaneously mitigates Lost-in-the-Middle degradation and preserves KV prefix-cache block hashes across turns while guaranteeing fail-closed invalidation on `ForgetFence` / `PermissionEpoch` advancement or `Redact`.
3. **Surgical Context Edit Primitives** (`Prune`, `Compress`, `Redact`, `Replace`) strictly preserving architecture invariants `I-07`, `I-08`, `I-14`, `I-19`, `I-20`, `I-23`, and `I-24`, including `CompactionFidelityReceipt` anti-drift verification (`COMPACTION_DRIFT_DETECTED`).
4. Normative boundary disambiguation for `ATTENTION-COST-001` (engineering task-switching cost vs. runtime LLM inference attention cost), `context-manager.md` (§10.3 superseding §3), and `context-staging-and-cache-policy.md` (`ForgetFence` prefix-cache handoff).

### 1.1 Ownership, Cross-Layer Arbitration, and Invariant Budget

- **Primary Owner**: **Owner G** (Memory Context).
- **Collaborating Owners**: **Owner H** (Prefix-cache & protocol delivery boundary), **Owner F** (Retrieval sufficiency & marginal gain), and **Owner A** (`ATTENTION-COST-001` domain boundary).
- **Single-Schema `AbstentionEnvelope` Arbitration**: When `Insufficiency-Abstain Escalation` triggers, this contract MUST emit the single canonical `AbstentionEnvelope` schema owned by **CM13-04** (`#3344`, defined in `02-domain-model/consolidation-salience-prospective-and-abstention-contract.md`) and MUST NOT define a duplicate abstention schema.
- **Invariant Budget**: This contract strictly adheres to the existing 24 architecture invariants (`I-01` through `I-24`) and introduces **zero** new top-level invariants. All normative requirements bind to `I-07`, `I-08`, `I-14`, `I-19`, `I-20`, `I-23`, and `I-24`.
- **Zero-Collision Delivery Boundary**: To prevent concurrent merge collisions with active context and governance PRs (`#3242`, `#3363`, `#3388`), in-place edits to `06-memory-context/{context-budget-and-sufficiency,context-edit-operations,context-manager,context-reconciliation}.md`, `01-system-architecture/ATTENTION-COST-001.*`, and `07-agent-integration/context-staging-and-cache-policy.md` are deferred to post-merge index and reconciliation sync.

## 2. Five-Slot Context Budget Model and Sufficiency Stopping Conditions

### 2.1 Five-Slot Budget Partitioning

Every inference context assembly request MUST partition its effective context window $B_{\text{total}}$ into five disjoint token slots:

$$B_{\text{total}} = B_{\text{P0\_anchor}} + B_{\text{P1\_task}} + B_{\text{P2\_ext}} + B_{\text{tool\_scratch}} + B_{\text{reserve}}$$

| Slot | Priority | Floor / Cap Policy | Elastic Borrowing Rule |
|---|---|---|---|
| `P0_anchor` | P0 (Hard) | Mandatory hard lower bound $B_{\text{P0\_anchor}} \ge B_{\text{P0\_min}}$ | **Non-borrowable**; never preempted by P1, P2, tool scratch, or prospective reminders |
| `P1_task` | P1 (High) | Task-active verified evidence, conflict markers, and current-turn citations | May receive one-way elastic spillover from `tool_scratch` and `P2_ext` |
| `P2_ext` | P2 (Medium) | Background context, secondary summaries, and bounded prospective reminders (`<= 15%` sub-cap) | Donor only (`P2_ext -> tool_scratch -> P1_task`) |
| `tool_scratch` | P2/Transient | Ephemeral tool outputs and intermediate staging notes | Receives from `P2_ext`; donates to `P1_task` (`P2_ext -> tool_scratch -> P1_task`) |
| `reserve` | P0 (Hard) | Mandatory hard lower bound $B_{\text{reserve}} \ge B_{\text{reserve\_min}}$ for system framing and model output headroom | **Non-borrowable**; assembly MUST fail closed or prune lower-priority slots before encroaching |

- **One-Way Elastic Borrowing Law**: Borrowing MUST flow strictly in the direction `P2_ext -> tool_scratch -> P1_task`. Reverse borrowing from `P1_task` into `P2_ext` or any borrowing out of `P0_anchor` or `reserve` is prohibited.
- **Prefix-Cache Accounting Fields**: Every `ContextBudgetVector` MUST carry two mandatory cache-economics fields:
  - `prefix_cache_min_reuse_ratio` (`float`, `[0.0, 1.0]`): minimum acceptable Zone A prefix token reuse ratio before triggering recomputation throttling.
  - `invalidation_cost_tokens` (`uint64`): estimated KV prefix tokens that would require full recomputation if Zone A is mutated.

### 2.2 Four Decidable Multi-Round Retrieval Sufficiency Stopping Conditions

Iterative retrieval-and-assembly loops MUST enforce a bounded round ceiling (default $R_{\max} \le 3$) and evaluate four mutually decidable stopping conditions after each round $r$:

1. **`Hard-Satisfied Stop`**: All required evidence predicates for the turn are satisfied with zero unresolved blocking gaps and no active sufficiency violation; proceed directly to context rendering.
2. **`Marginal-Gain Saturation Stop`**: Incremental utility gain falls below the configured saturation threshold ($\Delta U_r < \tau_{\text{gain}}$) or the retrieved candidate set reaches the marginal-return knee without closing any new evidence gap; halt further retrieval rounds.
3. **`Budget/Latency Ceiling Stop`**: Round count reaches $R_{\max}$, remaining token budget cannot admit another evidence block without violating `P0_anchor`/`reserve` floors, or remaining deadline budget is exhausted; halt retrieval immediately.
4. **`Insufficiency-Abstain Escalation`**: Retrieval terminates via saturation or ceiling while required evidence predicates remain unsatisfied, contradictory without resolution, or blocked by a stale index; the assembler MUST emit the canonical **CM13-04** `AbstentionEnvelope` (`INSUFFICIENT_ABSTAIN`, `CONFLICT_ABSTAIN`, or `STALE_INDEX_ABSTAIN`) rather than allowing silent unconstrained generation.

## 3. Dual-Zone Prefix-Stable U-Shaped Layout

To resolve the tension between U-shaped attention ergonomics (primacy + recency) and KV prefix-cache block-hash stability, every rendered context MUST be partitioned into two strictly ordered zones separated by an explicit immutable boundary marker `prefix_boundary_entry_id`:

### 3.1 Zone A — Prefix-Locked Primacy Zone

- **Contents**: P0 core anchors, stable identity/policy framing, and high-longevity canonical anchors placed at the head of the prompt.
- **Boundary Seal**: Terminated by `prefix_boundary_entry_id` and tagged with a monotonically increasing `prefix_epoch` and a cryptographic `zone_a_prefix_hash`.
- **Immutability Rule**: Once locked for a `prefix_epoch`, Zone A MUST NOT undergo insertion, deletion, in-place edit, or reordering unless at least one of the following two conditions holds:
  1. **Mandatory Security / Governance Invalidation (Highest Priority)**: Any entry in Zone A is intersected by a `ForgetFence` advancement (`I-20`), a `PermissionEpoch` revocation (`I-13`), or a `Redact` directive. In this case, Zone A MUST be invalidated immediately regardless of recomputation cost, `prefix_epoch` MUST increment monotonically, and a `PREFIX_CACHE_INVALIDATE` directive MUST be emitted to the staging/adapter layer.
  2. **Freshness-Justified Re-layout**: No security fence is violated, and expected freshness utility strictly exceeds the weighted recomputation penalty:
     $$\Delta U_{\text{freshness}} > \alpha \cdot P_{\text{recompute}}$$
     where $P_{\text{recompute}}$ is parameterized by `invalidation_cost_tokens` and $\alpha > 0$ is the policy-configured cache stability weight.

### 3.2 Zone B — Volatile Suffix and Recency Tail

- **Contents & U-Shaped Ordering**: All entries appended after `prefix_boundary_entry_id` reside in Zone B and MUST follow U-shaped salience ordering:
  - **Middle Band (Lower Salience)**: `P2_ext` background context, compacted summaries, and transient `tool_scratch` entries.
  - **Recency Tail (Highest Turn Salience)**: Current-turn high-priority `P1_task` verified evidence, active `conflict_markers` (`I-14`), and any `AbstentionEnvelope` / epistemic qualification directives.
- **Zero-Blast-Radius Guarantee**: Appending, pruning, compressing, or reordering entries strictly within Zone B MUST produce **zero** byte change to Zone A and MUST preserve `zone_a_prefix_hash` identically.

## 4. Surgical Context Edit Primitives (`I-07`, `I-08`, `I-19`, `I-20`)

All context edit operations operate exclusively on **Memory Context** representations and MUST NEVER mutate **Canonical Memory** (`I-07`) or substitute for Canonical Forget (`I-08`).

| Primitive | Allowed Scope | Canonical Memory Effect (`I-07`/`I-08`) | Mandatory Guardrails |
|---|---|---|---|
| `Prune` | Zone B (or Zone A only on freshness threshold) | **None** (`0` writes; never triggers Forget) | Removes low-utility context entries to reclaim token budget; records pruned entry IDs in context delta audit |
| `Compress` | Zone B (or Zone A on approved re-layout) | **None** (`0` writes) | MUST preserve `source_memory_version_refs`, `expansion_handle`, and `conflict_markers` (`I-19`); MUST emit `CompactionFidelityReceipt` |
| `Redact` | Zone A or Zone B (first-class primitive) | **None** directly; executes authorized suppression/masking | Deterministic mask token replacement; if target intersects Zone A, MUST advance `prefix_epoch` and emit `PREFIX_CACHE_INVALIDATE` (`I-20`) |
| `Replace` | Zone B (or Zone A on approved re-layout) | **None** (`0` writes) | Strictly **prohibited** from overwriting or collapsing unresolved `conflict_markers` (`I-14`); must cite superseding `source_memory_version_refs` |

### 4.1 `Compress` Anti-Semantic-Drift Verification (`CompactionFidelityReceipt`)

Every `Compress` operation MUST produce a structured `CompactionFidelityReceipt` prior to committing the compacted entry into a context version:

- **Required Fields**:
  - `compaction_op_id`: unique operation identifier
  - `source_memory_version_refs[]`: non-empty list of preserved canonical memory version references (`I-19`)
  - `expansion_handle`: resolvable handle permitting on-demand expansion when retained data permits (`I-19`)
  - `conflict_markers[]`: verbatim preservation of all unresolved conflict markers present in input entries (`I-14`)
  - `entity_and_numeric_conservation_ok` (`bool`): verified preservation of named entities, identifiers, units, and numeric bounds
  - `epistemic_non_escalation_ok` (`bool`): verified that no `Candidate`, `Intent`, `Plan`, or `Hypothetical` claim was promoted to `Verified` or factual certainty (`I-06`)
  - `conflict_preservation_ok` (`bool`): verified that no active contradiction was silently merged or dropped (`I-14`)
- **Fail-Closed Rejection**: If any of `entity_and_numeric_conservation_ok`, `epistemic_non_escalation_ok`, or `conflict_preservation_ok` evaluates to `false`, or if `source_memory_version_refs` / `expansion_handle` is missing, the operation MUST fail closed and return `COMPACTION_DRIFT_DETECTED` without committing the compacted entry.

## 5. Governance and Cross-Document Convergence Boundaries

1. **`ATTENTION-COST-001` Domain Boundary**: `01-system-architecture/ATTENTION-COST-001.{en,zh-CN}.md` evaluates engineering work-item/ticket context-switching cost and MUST NOT be conflated with runtime LLM inference token/attention budget governed by this specification and `06-memory-context/context-budget-and-sufficiency.md`. Any internal discrepancy between `AC8` status claims and section references (`§5` vs. `§6`) in `ATTENTION-COST-001` MUST be resolved explicitly without implying runtime LLM attention-budget coverage.
2. **`context-manager.md` Pipeline Precedence**: The 13-step orchestration pipeline (`§10.3`) normatively supersedes the legacy 11-step flow (`§3`), inserting explicit sufficiency stopping-condition evaluation (Section 2.2) and Zone A prefix-epoch / `ForgetFence` gating (Section 3.1) before delivery staging.
3. **Staging & Cache Policy Handoff**: `07-agent-integration/context-staging-and-cache-policy.md` MUST consume `prefix_epoch` and `PREFIX_CACHE_INVALIDATE` emitted by Zone A `ForgetFence` / `PermissionEpoch` / `Redact` events and refuse to serve cached prefixes bound to any superseded `prefix_epoch`.

## 6. Falsifiable Acceptance Gates (`G-CF-21` through `G-CF-25`)

| Gate ID | Verification Focus | Normative Pass Criterion |
|---|---|---|
| `G-CF-21` | Zone A Prefix-Hash Stability | Appending, pruning, or reordering entries in Zone B yields **0** byte diff and **0** hash change on `zone_a_prefix_hash`. |
| `G-CF-22` | `ForgetFence` & `Redact` Zone A Priority | Any `ForgetFence` advancement, `PermissionEpoch` revocation, or `Redact` intersecting Zone A increments `prefix_epoch` in 100% of cases, emits `PREFIX_CACHE_INVALIDATE`, and rejects reuse of the stale prefix. |
| `G-CF-23` | Dual-Zone U-Shaped Ordering | Rendered context places `P0_anchor` in Zone A, lower-salience `P2_ext`/`tool_scratch` in the Zone B middle band, and high-priority `P1_task` evidence + `conflict_markers` in the Zone B recency tail. |
| `G-CF-24` | Bounded Sufficiency Stopping & Abstention | Exceeding $R_{\max}$ or observing $\Delta U_r < \tau_{\text{gain}}$ halts retrieval in 100% of runs; unsatisfied evidence predicates emit the canonical CM13-04 `AbstentionEnvelope`. |
| `G-CF-25` | Compaction Anti-Drift Fail-Closed | Synthetic compaction outputs injecting epistemic escalation, dropped entities/numbers, or collapsed conflicts trigger `COMPACTION_DRIFT_DETECTED` in 100% of adversarial vectors and perform `0` canonical memory mutations (`I-07`/`I-08`/`I-19`). |

## 7. Primary External References

- Liu et al. (TACL 2024), *Lost in the Middle: How Language Models Use Long Contexts* (`arXiv:2307.03172`).
- Jiang et al. (ACL 2024), *LongLLMLingua: Accelerating and Enhancing LLMs in Long Context Scenarios via Prompt Compression*.
- Zheng et al. (NeurIPS 2024), *SGLang: Efficient Execution of Structured Language Model Programs (RadixAttention)* and *vLLM Automatic Prefix Caching*.
- Joren et al. (ICLR 2025), *Sufficient Context: A New Lens on Retrieval Augmented Generation Systems* (`arXiv:2411.06037`); Asai et al. (ICLR 2024), *Self-RAG* (`arXiv:2310.11511`).
