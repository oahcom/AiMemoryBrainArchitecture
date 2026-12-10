---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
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
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3344"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "Pending independent architecture review and ratification for CM13-04 (#3344)."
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
    source: "02-domain-model/consolidation-salience-prospective-and-abstention-contract.md"
    en: null
    zh-CN: "docs/zh-CN/02-domain-model/consolidation-salience-prospective-and-abstention-contract.md"
---

# Offline Consolidation, Non-Destructive Salience Decay, Prospective Trigger, and Metacognitive Abstention Contract

- Source: [Normative source specification](../../../02-domain-model/consolidation-salience-prospective-and-abstention-contract.md)
- Source revision: 862ff6eb6fdd078e9989b023dbb48645ba4707c0
- Chinese counterpart: [离线巩固、非破坏性显著性衰减、前瞻记忆触发与元认知拒答契约](../../zh-CN/02-domain-model/consolidation-salience-prospective-and-abstention-contract.md)

## 1. Purpose, Scope, and Ownership

This specification establishes the standalone normative contract for **CM13-04** (`#3344`):

1. **Offline Episodic-to-Semantic Consolidation**: Closes the persisted lifecycle semantics for `Consolidated` (`lifecycle-model.md` L184) via idempotent `ConsolidationJob` execution with strict non-destructive source preservation and Candidate-only admission.
2. **ACT-R / FSRS Non-Destructive Salience Decay**: Defines the runtime/projection-derived `SalienceProfile` strictly isolated from Canonical Memory version chains (`I-07`) and Forget/Archive governance (`I-08`, `I-20`).
3. **Prospective Memory Trigger Contract**: Defines the `ProspectiveTrigger` finite state machine and `ProspectiveTriggerContract` with strict non-executable payload enforcement (`I-06`, `I-12`), anti-storm cooldown/fire-count bounds, and a `<= 15%` Context sub-budget cap.
4. **Provenance DAG Monotonic Non-Increasing Support Propagation**: Binds derived support strength to GRADE `strength_tier` with shared-source diamond-DAG deduplication so multi-path derivations never inflate `independent_support_count`.
5. **Single Canonical `AbstentionEnvelope` Schema & `V1` Snapshot Byte-Freeze**: Establishes the sole canonical `AbstentionEnvelope` schema (emitted by CM13-03 `#3343` and evaluated by CM13-06), adds first-class `InsufficientEvidence` / `AbstainRecommended` outcomes, and freezes `ContextSnapshotCanonicalization-V1` with zero byte changes (reserving new fields strictly in the `V2` evolution slot).

### 1.1 Ownership and Invariant Budget

- **Primary Owner**: **Owner B** (Domain Model).
- **Collaborating Owners**: **Owner D** (Consolidation persistence & lifecycle phase), **Owner G** (Context isolation, `<= 15%` prospective sub-budget, and `V2` snapshot slot), and **Owner A** (`component-interactions.md` outcome taxonomy).
- **Invariant Budget**: This contract strictly binds to the existing 24 architecture invariants (`I-01` through `I-24`)—specifically `I-05`, `I-06`, `I-07`, `I-08`, `I-12`, `I-14`, `I-15`, `I-16`, `I-20`, `I-23`, and `I-24`—and introduces **zero** new top-level invariants.
- **Zero-Collision Delivery Boundary**: To prevent concurrent merge collisions with active domain-model and context PRs (`#3209`, `#3235`, `#3242`), in-place edits to `02-domain-model/{lifecycle-model,relationships-and-provenance}.md`, `06-memory-context/{context-architecture,context-versioning}.md`, and `01-system-architecture/component-interactions.md` are deferred to post-merge reconciliation sync.

## 2. Offline Episodic-to-Semantic Consolidation Contract

### 2.1 Persisted `Consolidated` Phase Ruling

`Consolidated` is normatively ruled a **persisted lifecycle phase** (closing `lifecycle-model.md` L184 `OPEN`):

- Transitioning episodic memories into a consolidated semantic synthesis MUST execute via an explicit, auditable `ConsolidationJob` and MUST NOT mutate, overwrite, or delete any source episodic memory record (`I-05`, `I-15`).
- Every newly derived semantic artifact MUST enter the lifecycle strictly in `Candidate` state and undergo standard admission/verification policy before promotion; consolidation MUST NOT auto-promote outputs to `Verified` (`I-06`).
- Consolidation MUST NOT inflate the count of independent primary sources; downstream support accounting traces through the provenance DAG to distinct underlying evidence roots (Section 5).

### 2.2 `ConsolidationJob` Schema

| Field | Type / Enum | Normative Constraint |
|---|---|---|
| `consolidation_job_id` | `string` (UUIDv7/ULID) | Globally unique job identifier |
| `idempotency_key` | `string` | Deterministic deduplication key over `(scope_id, sorted(source_memory_version_refs), policy_version)` (`I-16`) |
| `trigger_kind` | `IMPORTANCE_THRESHOLD \| EPISODE_COUNT_THRESHOLD \| SCHEDULED_IDLE \| EXPLICIT_COMMAND` | Closed trigger taxonomy |
| `source_memory_version_refs[]` | `array<MemoryVersionRef>` | Mandatory non-empty list of immutable source episodic version references (`I-05`); missing list MUST fail closed |
| `derivation_kind` | Literal `"consolidation"` | Fixed provenance edge classification |
| `consolidation_outcome` | `CREATED_CANDIDATE \| NO_OP_DUPLICATE \| REJECTED_INSUFFICIENT_SOURCES \| FAILED_RETRYABLE` | Auditable terminal outcome |

## 3. ACT-R / FSRS Non-Destructive Salience Decay (`I-07`, `I-08`, `I-20`)

Salience decay models **retrieval accessibility and ranking priority only**—never truth value, retention legality, or logical deletion.

### 3.1 `SalienceProfile` Projection Schema

`SalienceProfile` is strictly a **Runtime / Projection derived record**:

| Field | Type / Constraint | Semantics |
|---|---|---|
| `decay_model_id` | `ACT_R_BOUNDED_V1 \| FSRS_DSR_V1` | Closed supported decay model identifier |
| `stability_s` | `float > 0` | FSRS memory stability (interval at 90% retrievability) or bounded equivalent |
| `difficulty_d` | `float` (bounded) | FSRS item difficulty parameter |
| `retrievability_r` | `float` in `(0, 1]` | Instantaneous recall probability under elapsed time $\Delta t$ |
| `base_level_activation_b` | `float` | ACT-R bounded base-level activation $B_i = \ln(\sum t_j^{-d})$ (default $d = 0.5$) |
| `salience_floor` | `float > 0` (strictly positive) | Non-zero lower bound guaranteeing no memory decays to unreachable zero solely by time |
| `last_reinforced_at` | `Timestamp` (UTC) | Timestamp of last verified access or reinforcement event |

### 3.2 Hard Isolation Guardrails

1. **Zero Canonical Write (`I-07`)**: Updating `SalienceProfile` MUST perform **0** writes to the Canonical Memory version chain and MUST NOT create a new canonical memory version.
2. **Zero Forget / Archive Trigger (`I-08`, `I-20`)**: Salience falling to `salience_floor` or below any ranking cutoff MAY ONLY demote the item to `P3` or evict it from active Memory Context; it MUST NEVER transition canonical lifecycle to `Archived` or `Forgotten`, and MUST NEVER advance `ForgetFence`.
3. **Strict Floor Invariant**: Even under extreme elapsed time ($\Delta t \to 10^6\text{s}$ or greater), effective salience MUST remain $\ge \text{salience\_floor} > 0$.

## 4. Prospective Memory Trigger Contract

### 4.1 `ProspectiveTrigger` State Machine

Every prospective memory trigger MUST follow the closed five-state lifecycle:

```text
Armed -> Fired | Expired | Cancelled | Superseded
```

- `Expired`, `Cancelled`, and `Superseded` are terminal states.
- A `Fired` trigger returns to `Armed` only when `fire_count < max_fire_count`, `now < expires_at`, and `cooldown_ms` has elapsed; once `fire_count == max_fire_count`, it transitions terminally to `Expired`.

### 4.2 `ProspectiveTriggerContract` Schema and Guardrails

| Field | Type / Constraint | Normative Rule |
|---|---|---|
| `trigger_id` | `string` | Globally unique trigger identifier |
| `bound_memory_version_ref` | `MemoryVersionRef` | Immutable reference to the underlying `GOAL` / prospective memory version |
| `trigger_mode` | `EVENT_FOCAL \| TIME_WINDOW \| CONDITION_MONITORED` | Closed dual-pathway prospective trigger taxonomy |
| `cooldown_ms` | `uint64 > 0` | Mandatory anti-storm debounce interval between firings |
| `max_fire_count` | `uint32 >= 1` | Hard ceiling on total firings; attempts exceeding `max_fire_count` MUST be rejected |
| `expires_at` | `Timestamp` (UTC) | Mandatory bounded TTL; triggers MUST NOT remain armed indefinitely |
| `action_payload_class` | Literal `"DESCRIPTIVE_REMINDER_ONLY"` | **Non-executable iron law** (`I-06`, `I-12`): any non-descriptive or executable tool/command payload MUST be rejected fail-closed |

- **Context Sub-Budget Cap**: Fired prospective reminders injected into Memory Context reside in `P2_ext` and MUST NOT exceed **15%** of the active Context token budget; they MUST NEVER preempt `P0_anchor` or `reserve` slots.

## 5. Provenance DAG Monotonic Non-Increasing Support Propagation

1. **GRADE `strength_tier` Binding**: Derived support strength MUST bind to the frozen GRADE `strength_tier` taxonomy (`HIGH > MODERATE > LOW > INSUFFICIENT`) defined in `epistemic-and-temporal-semantics.md`, closing the `TO_VALIDATE` gap in `relationships-and-provenance.md`.
2. **Monotonic Non-Increasing Propagation Rule**: For any derived node $v$ with parent set $P(v)$ in the provenance DAG, its propagated support grade MUST NOT exceed the conservative upper bound of its supporting parents:
   $$\text{grade}(v) \le \text{conservative\_bound}(\{\text{grade}(p) : p \in P(v)\})$$
   No synthesis, consolidation, or summarization edge may fabricate a higher GRADE tier than its underlying verified evidence (`I-05`, `I-06`).
3. **Shared-Source Diamond-DAG Deduplication**: `independent_support_count` MUST be computed over the deduplicated set of distinct root primary `Evidence` / source entities reachable in the provenance DAG, never by counting incoming derivation edges. If `1` primary source converges onto a derived claim through `k >= 2` derivation paths (diamond DAG), `independent_support_count` MUST equal `1`.

## 6. Single Canonical `AbstentionEnvelope` Schema and `V1` Freeze

### 6.1 Outcome Taxonomy Extension

Cross-component retrieval and assembly outcomes (`component-interactions.md` §7) normatively include two first-class metacognitive states:
- `InsufficientEvidence`: required evidence predicates are unmet or blocked by staleness.
- `AbstainRecommended`: structured predicate evaluation recommends abstention or qualified partial response rather than unconstrained generation.

### 6.2 Canonical `AbstentionEnvelope` Schema (Sole Owner: CM13-04)

This schema is the **single authoritative definition** shared across CM13-03 (`#3343`, emitter) and CM13-06 (evaluator):

| Field | Type / Enum | Normative Semantics |
|---|---|---|
| `epistemic_sufficiency` | `SUFFICIENT \| PARTIAL_QUALIFIED \| INSUFFICIENT_ABSTAIN \| CONFLICT_ABSTAIN \| STALE_INDEX_ABSTAIN` | Closed five-state epistemic sufficiency classification |
| `abstention_reason_codes[]` | `array<string>` | Structured machine-readable reason codes (non-empty whenever `epistemic_sufficiency != SUFFICIENT`) |
| `independent_support_count` | `uint32` | Deduplicated root primary-source count from the provenance DAG (Section 5) |
| `highest_grade_tier` | `HIGH \| MODERATE \| LOW \| INSUFFICIENT` | Highest verified GRADE tier among surviving non-fenced supporting evidence |
| `contradicting_evidence_count` | `uint32` | Count of active unresolved contradicting evidence roots (`I-14`) |
| `required_evidence_gaps[]` | `array<string>` | Explicit list of missing predicates/scopes required to reach `SUFFICIENT` |

- **Anti-Over-Abstention Guardrail**: Abstention MUST be driven by deterministic evidence predicates (`independent_support_count`, `highest_grade_tier`, `contradicting_evidence_count`, `required_evidence_gaps`, and freshness fences), never by uncalibrated LLM self-reporting. When all required predicates are satisfied with zero blocking conflicts or staleness, `epistemic_sufficiency` MUST evaluate to `SUFFICIENT` (`0` spurious abstentions).

### 6.3 `ContextSnapshotCanonicalization-V1` Byte-Freeze

- `ContextSnapshotCanonicalization-V1` (`context-versioning.md` §14.7.1) is the normative canonicalization profile whose canonical digest bytes are **strictly frozen** (`0` byte changes permitted); transport/wire encoding remains implementation-level `CANDIDATE` (`context-versioning.md` §14.7.1).
- All `SalienceProfile`, `ProspectiveTrigger`, and `AbstentionEnvelope` metadata bindings MUST be reserved exclusively for a separately versioned **`V2` evolution profile** (`context-versioning.md` §14.7) and MUST NOT alter any `ContextSnapshotCanonicalization-V1` (§14.7.1) canonical byte sequence or SHA-256 test vector.

## 7. Falsifiable Acceptance Gates (`Gate-CM13-04-A` through `Gate-CM13-04-C`)

| Gate ID | Verification Focus | Normative Pass Criterion |
|---|---|---|
| `Gate-CM13-04-A` | Consolidation & Non-Destructive Decay Isolation | Any consolidation output missing `source_memory_version_refs` or mutating a source episodic record fails closed; extreme decay ($\Delta t \to 10^6\text{s}$) asserts Canonical writes `= 0`, `Archived`/`Forgotten` transitions `= 0`, and `salience >= salience_floor > 0` (`I-07`/`I-08`/`I-20`). |
| `Gate-CM13-04-B` | Diamond-DAG Deduplication & Metacognitive Abstention | `1` root source converging via `3` derivation paths asserts `independent_support_count == 1` and `0` GRADE escalation; truncated/conflicting/unsupported scenarios emit `*_ABSTAIN` in 100% of cases; sufficient evidence sets yield `0` spurious abstentions. |
| `Gate-CM13-04-C` | Prospective Debounce & `V1` Freeze | Exceeding `max_fire_count` or submitting any non-`"DESCRIPTIVE_REMINDER_ONLY"` payload is rejected 100% (`I-06`/`I-12`); `ContextSnapshotCanonicalization-V1` fixed SHA-256 test vectors exhibit `0` regressions. |

## 8. Primary External References

- Anderson et al. (Psychological Review 2004), *An Integrated Theory of the Mind (ACT-R)*.
- Ye et al. (ACM KDD 2022), *A Stochastic Shortest Path Algorithm for Optimizing Spaced Repetition Scheduling (FSRS)*.
- Park et al. (ACM UIST 2023), *Generative Agents: Interactive Simulacra of Human Behavior* (`arXiv:2304.03442`).
- Kirichenko et al. (2025), *AbstentionBench* (`arXiv:2506.09038`); Wen et al. (TACL 2024), *Know Your Limits* (`arXiv:2407.18418`).
- Scullin et al. (2013), *Dynamic Multiprocess Framework of Prospective Memory*; Laird (2022), *Soar Cognitive Architecture* (`arXiv:2205.03854`).
