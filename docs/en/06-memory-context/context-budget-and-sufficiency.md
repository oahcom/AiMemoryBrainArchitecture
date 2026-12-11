---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-context
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference:
        - "Issue #3200 (COG-20261209-04)"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "EN mirror aligned with 06-memory-context/context-budget-and-sufficiency.md (Issue #3200); implementation unverified."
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "06-memory-context/context-budget-and-sufficiency.md"
    en: null
    zh-CN: "docs/zh-CN/06-memory-context/context-budget-and-sufficiency.md"
---

<!-- source-revision: b0af4798c20ea1069d0e18dda4b8b017ed9f12b4 -->
<!-- bilingual-pair: ../../zh-CN/06-memory-context/context-budget-and-sufficiency.md -->

# Context Budget and Sufficiency

**Status:** DECIDED multi-dimensional policy; CANDIDATE optimization; TO_VALIDATE thresholds

**Owner:** Session G

## 1. Purpose

Budget Manager allocates a bounded managed region while preserving task-required coverage, provenance and uncertainty. Sufficiency asks whether selected Context covers information dimensions required for a task—not whether highest-scoring K memories were selected.

A Context may fit budget and still be insufficient. It may be sufficient for one task and insufficient for another. No universal score or Top-K threshold is assumed.

## 2. Budget dimensions

Budget is a vector:
- token budget under target tokenizer/model profile;
- serialized byte budget and transport/package limits;
- maximum Entry count and distinct canonical refs;
- maximum relation fan-out and provenance depth;
- planning/commit/delivery latency budget;
- refresh frequency and CPU/memory cost;
- compaction cost and expected expansion cost;
- per-tier reserved capacity and protected-entry constraints.

Tokenizer/model identity is a rendering constraint, not a canonical-memory dependency. Unknown tokenizer means conservative byte/count estimates and non-exact token estimates.

## 3. Sufficiency dimensions

Planner declares a task-specific requirement profile and evaluates:
1. **Semantic coverage:** required concepts, facts, procedures or constraints.
2. **Entity coverage:** task-critical entities and disambiguating identities.
3. **Relation coverage:** required relationships/dependencies, not just entity names.
4. **Environment coverage:** correct world/save/tenant/project state.
5. **Temporal validity:** current valid-time; exclude stale/superseded revisions.
6. **Evidence coverage:** critical claims retain supporting evidence/provenance refs and epistemic labels.
7. **Risk coverage:** relevant hazards, irreversible consequences and privacy/security warnings as data.
8. **Uncertainty coverage:** unresolved conflicts, missing observations and confidence limitations.
9. **Freshness/completeness:** canonical/index watermarks current enough; truncation and lag surfaced.
10. **Non-redundancy:** paraphrases do not consume budget without coverage gain.

Each requirement is satisfied, partial, missing, conflicted or unknown, with source refs and rationale.

## 4. Planning algorithm

1. Build a requirement graph from structured task/intent/telemetry and explicit Agent requirements; do not infer private CoT.
2. Identify mandatory anchors: Scope, environment identity, task invariants, critical risk and uncertainty.
3. Request F candidates with scoped filters and coverage categories.
4. Reauthorize and canonical-validate each candidate; reject stale/retracted/forgotten/ineligible versions.
5. Estimate cost and marginal coverage gain for candidate sets.
6. Select under vector constraints, considering relation/evidence dependencies and redundancy.
7. Preserve conflicting claims as alternatives with dispute markers where relevant.
8. Compact only when coverage and traceability survive validation.
9. Place selected entries into P0–P2; defer remaining eligible refs to P3.
10. Emit sufficiency report: omissions, uncertainty, freshness and budget utilization.

Relevance is one input. It cannot compensate for wrong environment, invalid time, missing evidence or denied permission.

## 5. Optimization and compaction

**CANDIDATE:** maximize weighted requirement coverage/marginal utility while penalizing redundancy, latency, token/byte cost, compaction loss and uncertainty hiding. Authorization, Forget, temporal validity, environment match and required evidence are hard constraints before ranking.

Compaction must preserve exact canonical refs/source membership, critical names/quantities/units/time qualifiers/conditions/exceptions, uncertainty and conflict. It must not upgrade reported/inferred claims to verified language or merge inconsistent claims into one synthetic fact. Retain expansion refs subject to current authorization. Record algorithm/model version, input/output hashes, cost and validation outcome. Reject compaction if semantic fidelity cannot be established.

## 6. Sufficiency outcomes

- **Sufficient:** all hard requirements met; no blocking coverage gap; freshness and authorization acceptable.
- **Conditionally sufficient:** core requirements met; named non-critical gaps/uncertainty surfaced.
- **Insufficient:** mandatory requirement missing, stale, materially conflicted or unsupported by evidence.
- **Unknown:** retrieval completeness, canonical freshness, environment identity or required metadata cannot be established.

Sufficiency is task/profile/time-specific. It is not a truth guarantee, Agent readiness signal or permission to act. Agent decides whether it has enough information and whether to act under its own policy.

## 7. Overflow policy

1. Recompute estimates using target rendering profile.
2. Remove redundant P2 entries and move low marginal value to P3.
3. Compact eligible groups with fidelity validation.
4. Reduce optional relation/evidence expansion while retaining required refs and uncertainty.
5. Ask F for narrower candidates or defer refresh if safe.
6. If hard requirements still exceed budget, report Insufficient and exact gaps; do not silently drop P0 or mislabel sufficiency.

## 8. Metrics and decisions

Measure token/byte/count utilization, stage latency, coverage by dimension, omitted requirements, compaction ratio/cost, semantic regression, redundancy, stale-entry rate and task outcome correlation. Test multi-entity planning, environment simulation, conflicts, temporal change, long histories, partial index outage and strict caps.

- **DECIDED:** vector budgets and multi-dimensional sufficiency; hard constraints precede ranking.
- **CANDIDATE:** marginal coverage optimization and tier reserves.
- **TO_VALIDATE:** weights, thresholds, tokenizer variance, compaction fidelity and latency.
- **DECIDED:** the shared typed `TaskRequirementProfile` schema (`aimba/task-requirement-profile/v1`) is normatively specified in §10.1. **OPEN:** implementation integration with F/C; rendering/token accounting with H.

## 9. Phase 3.5 candidate integrity, typed freshness and producer constraints

### 9.1 Runtime candidate admission

F RetrievalResult and ActivationRecommendation are immutable proposals, not Context membership or authorization. G requires exact typed MemoryRef/MemoryVersionRef, ScopeRefs, activation reason, source/evidence refs, epistemic/lifecycle/temporal metadata, uncertainty, completeness/truncation, canonical source references and per-index/per-partition IndexWatermark. G independently re-resolves canonical identity/version/lifecycle with D and current permission/fence with I/D before inclusion.

A single maximum IndexWatermark cannot represent a multi-partition result. Sufficiency records a vector of per-index/per-partition watermarks, contiguous-gap state, freshness requirement and completeness outcome. Missing or lagging partition data is Partial/Unknown; omission is not proof of nonexistence. F cache/index freshness never overrides D canonical retraction, supersession or ForgetFence.

### 9.2 Hard constraints before optimization

The following are admission constraints, not weighted preferences: authenticated identity; complete required Scope including EnvironmentRef; current I PermissionEpoch/authorization; current D ForgetFence and source-lineage eligibility; canonical MemoryVersion/lifecycle/temporal validity; required Evidence/Provenance authorization; classification; and task/environment match. A high relevance score, P0 priority, evidence summary or sufficient token budget cannot compensate for any failed hard constraint.

### 9.3 Compaction as a registered derivative

Compaction is a G-owned derived artifact. Its source set includes every input ContextEntry, exact canonical MemoryVersion, Evidence/Provenance refs and transitive lineage. G records algorithm/model/profile version, canonical input/output digests, omissions/loss, validation outcome and expansion refs. It registers producer work and complete dependency lineage with D before publication, rechecks I PermissionEpoch and D ForgetFence at the final visibility gate, and keeps output private if any receipt/gate is missing or unknown.

Compaction cannot convert disputed/reported/inferred material into verified statements, merge conflicting Claims into a synthetic fact, remove required risk/uncertainty qualifiers or sever provenance. A compacted projection changes desired Context content and therefore participates in a new immutable ContextVersion; it never creates or updates Canonical Memory.

### 9.4 Budget reporting and safe degradation

The sufficiency report adds:
- exact ContextVersion and requirement-profile version;
- per-dimension coverage and omissions;
- per-index/per-partition IndexWatermark vector and completeness gaps;
- canonical commit/fence references and current PermissionEpoch decision;
- budget vector (token estimate/profile, bytes, entries, relation/provenance bounds, latency/CPU);
- compacted source membership and validation/digest profile;
- blocked/deferred refs without leaking unauthorized existence or counts.

If D/I currentness or F completeness cannot be established, mark Unknown/Insufficient for affected requirements and do not publish a Context that implies complete coverage. If hard requirements exceed budget, report the exact safe omissions/gaps; never silently drop protected P0, risk, uncertainty or provenance requirements.

## 10. Shared `TaskRequirementProfile`, Two-Stage `CompactionFidelityValidator`, and Acceptance Gates (Issue #3200)

Linked invariants: `I-05`, `I-07`, `I-14`, `I-15`, `I-19`, `I-20`, `I-23`, `I-24`; flow constraint: `DF-03`. `I-07` compaction fidelity is a **hard preservation boundary**, not a best-effort quality score.

### 10.1 Shared `TaskRequirementProfile` (`aimba/task-requirement-profile/v1`)

All compiler, context, and runtime modules MUST consume one shared typed `TaskRequirementProfile` identified by schema ID `aimba/task-requirement-profile/v1`:

| Field | Type / Constraint | Normative Semantics |
|---|---|---|
| `schema_id` | `"aimba/task-requirement-profile/v1"` | Exact pinned schema identifier; unknown schema IDs fail closed |
| `profile_id` | `OpaqueId` | Stable profile revision identity bound into sufficiency reports and audit logs |
| `task_class` | Closed enum | Task category governing mandatory coverage dimensions and latency bounds |
| `environment_ref` | Typed `EnvironmentRef` | Must satisfy `EnvMatchFailClosed` (`caller_env_ref == context.environment_ref`) |
| `required_dimensions` | Non-empty set of §3 dimensions | Mandatory semantic, entity, relation, temporal, evidence, risk, and uncertainty requirements |
| `mandatory_anchors` | Typed anchor list | Protected P0 anchors (Scope, Environment, task invariants, critical risk/conflict refs) |
| `tokenizer_profile` | Known profile ID or `UNKNOWN` | Controls exact vs. conservative byte upper-bound accounting |
| `budget_vector` | Total token cap, byte cap, entry cap, latency cap | Drives deterministic 25/45/20/10 reserve partitioning |
| `freshness_bounds` | Per-partition watermark + max staleness | Evaluated against F per-partition `IndexWatermark` and D/I authorities |
| `fidelity_policy` | Stage-1 & Stage-2 thresholds | Pins `p_contra < 0.20`, `p_entail >= 0.85`, and `stage1_budget_ms < 5` |

**Unknown tokenizer deterministic byte upper bound:** When `tokenizer_profile == UNKNOWN` (or tokenizer binary is unavailable), token count MUST be estimated using the conservative UTF-8 script-bucket byte upper bound:

`tokens_upper_bound = ceil(ascii_bytes / 2.5 + code_bytes / 1.8 + cjk_bytes / 1.5 + other_bytes / 1.0) + T_framing`

- `ascii_bytes`: UTF-8 bytes in plain ASCII prose (`0x00..0x7F` outside code/punctuation-dense blocks).
- `code_bytes`: UTF-8 bytes inside structured code, JSON/YAML, identifiers, or symbol-dense syntax.
- `cjk_bytes`: UTF-8 bytes in CJK Unified Ideographs and CJK punctuation ranges (`U+2E80..U+9FFF`, `U+F900..U+FAFF`, `U+3000..U+303F`).
- `other_bytes`: All remaining UTF-8 bytes (including emoji, combining marks, and other non-Latin scripts), conservatively billed at `1.0` byte/token.
- `T_framing`: Deterministic non-negative integer overhead for role headers, delimiters, tool-schema wrappers, and `context_integrity_manifest`.

**Exact tier reserve accounting and overflow:** Given total integer token budget `B`:
- `P0 = floor(B * 0.25)`, `P1 = floor(B * 0.45)`, `P2 = floor(B * 0.20)`, `Headroom = B - (P0 + P1 + P2)` (exactly 10% plus any deterministic integer floor remainder, guaranteeing `P0 + P1 + P2 + Headroom == B` with zero drift).
- Unused `P0` capacity MAY lend downward only within the same planning pass without lowering `P0` protection priority; `Headroom` MUST NOT be consumed by speculative P2 expansion.
- On overflow: (1) recompute under target profile, (2) evict redundant P2 to P3, (3) apply Stage-1 + Stage-2 validated compaction (`§10.2`), (4) if mandatory P0 or hard requirements still exceed budget, emit `Insufficient` with exact gap list — **never silently drop P0, risk, uncertainty, or provenance**.

### 10.2 Two-Stage `CompactionFidelityValidator` (I-07 Hard Boundary)

Every compaction output MUST pass both stages sequentially before candidate admission into a new `ContextVersion`:

1. **Stage 1 — Deterministic Symbolic Validation (`stage1_budget_ms < 5`, hard timeout):**
   - Verifies required CCL atom fields (`atom_id`, `type`, `evidence_spans`, `confidence`, `risk`, `conflict_set`), complete source-span coverage, intact canonical `MemoryVersion` provenance/lineage, deterministic ordering, and preservation of all protected facts (entity identities, quantities, units, temporal qualifiers, conditions, exceptions, and unresolved conflict sets).
   - Enforces I-07 invariants: no upgrading reported/inferred claims to verified facts, no merging conflicting claims into a synthetic consensus, and no lossy compaction of high-risk/low-confidence critical atoms.
   - Any Stage-1 failure, missing metadata, or execution latency `>= 5ms` (exceeding `stage1_budget_ms`) immediately fails closed with `COMPACTION_VALIDATION_FAILED` (e.g., `failure_reason: STAGE1_TIMEOUT`; Stage 2 is skipped).
2. **Stage 2 — Lightweight NLI Semantic Validation (Fail-Closed):**
   - Evaluates contradiction probability `p_contra` and entailment probability `p_entail` against pinned source spans.
   - **Fail-closed rejection rule:** MUST reject and return `COMPACTION_VALIDATION_FAILED` whenever `p_contra >= 0.20` **OR** `p_entail < 0.85`.
   - Missing scores, `NaN`/out-of-range values (`[0.0, 1.0]`), validator timeout, or NLI service unavailability MUST ALSO fail closed with `COMPACTION_VALIDATION_FAILED`.

**Validator report fields & admission mapping:** Every run emits an immutable `CompactionValidationReport` containing `validator_version`, `calibration_profile_id`, `stage1_latency_ms`, `stage1_checks`, `p_contra`, `p_entail`, `verdict` (`PASS` | `COMPACTION_VALIDATION_FAILED`), `input_digest`, `output_digest`, and `failure_reason`. Only `verdict == PASS` (both stages passed) admits the compacted projection to candidate `ContextVersion` staging; `COMPACTION_VALIDATION_FAILED` blocks admission and preserves uncompacted candidates or emits `Insufficient`.

### 10.3 Falsifiable Acceptance / CI Gates (`GATE-CTX-01` .. `GATE-CTX-03`)

**Delivery boundary:** `GATE-CTX-01..03` are mandatory downstream implementation-phase acceptance gates for the Rust/crate implementation that consumes these contracts. They require executable schema/property, symbolic/NLI, fallback, retention, and ForgetFence tests plus CI integration in that implementation workstream. They are **not delivered or claimed as executed by this `0 crates/**` documentation-only PR**; this PR records their normative acceptance criteria only. The downstream implementation PR(s) MUST wire the executable suites into CI and demonstrate all three gates before claiming implementation conformance.

- **`GATE-CTX-01` (Profile & Budget):** Schema tests validate `aimba/task-requirement-profile/v1`; property tests verify `ceil(ascii/2.5 + code/1.8 + cjk/1.5 + other/1.0) + T_framing` and exact `25/45/20/10` reserve accounting including unknown-tokenizer, rounding, and overflow cases.
- **`GATE-CTX-02` (Fidelity Fail-Closed):** Stage-1 deterministic symbolic tests verify `< 5ms` target and I-07 field/provenance checks; Stage-2 boundary tests prove rejection at `p_contra >= 0.20` or `p_entail < 0.85`, and prove missing/invalid scores or validator outage return `COMPACTION_VALIDATION_FAILED`.
- **`GATE-CTX-03` (Snapshot Fallback & Retention):** Defined in `06-memory-context/context-versioning.md` §7.1; boundary tests cover all six OR fallback predicates (`C_fence | C_integrity | C_schema | C_span(>50) | C_bytes(>=0.70) | C_replay(>50ms)`), the `100-entry / 24h / max(4xSnapshot, 16MiB)` retention caps, and immediate `ForgetFence` truncation with zero cross-fence Delta.

## 11. `SufficiencyReport` v2 Read-Only Metacognitive Extension (Issue #3201 / COG-20261209-05)

Extending §6 (Sufficiency outcomes) and §9.4 (Budget reporting and safe degradation), Context and Memory Runtime share the versioned **`SufficiencyReport` v2 (`schema_version: "2.0"`)** contract co-defined in [`05-memory-runtime/attention-cost-ledger-and-sufficiency-v2-contract.md`](../../../05-memory-runtime/attention-cost-ledger-and-sufficiency-v2-contract.md) §3 and aligned with [`01-system-architecture/ATTENTION-COST-001.en.md`](../../../01-system-architecture/ATTENTION-COST-001.en.md) §2.6 (`GATE-AC-02`, `GATE-MC-01`):

- **Required `metacognitive_signals` fields:**
  - `gap_taxonomy[]`: typed gap descriptors (`gap_class`, `severity`, `detection_evidence`, `affected_dimension`, `policy_safe_summary`) supporting the exact seven named classes: `COVERAGE_OMISSION`, `FRESHNESS_LAG`, `FENCE_OR_AUTH_SUPPRESSION` (non-leaking), `CONFLICT_UNRESOLVED`, `PROVENANCE_INCOMPLETE`, `CAPACITY_TRUNCATION`, and `ENVIRONMENT_OR_SCOPE_MISMATCH`.
  - `parametric_confabulation_risk`: `{ score_bp: 0..=10000, normalized_score: 0.0..=1.0, band: LOW | MODERATE | HIGH | CRITICAL, uncertainty_state: MEASURED | INDETERMINATE }`; missing inputs or `INDETERMINATE` **MUST** fail closed to `band = CRITICAL` and `advisory_epistemic_posture = UNKNOWN_FAIL_CLOSED`.
  - `advisory_epistemic_posture`: `GROUNDED_SUFFICIENT` | `GROUNDED_WITH_GAPS` | `CONTESTED_UNCERTAIN` | `INSUFFICIENT_ABSTAIN` | `UNKNOWN_FAIL_CLOSED`.
  - `read_only_attestation`: literal `true`.
- **Non-Overreach Invariant (`I-05`, `I-07`, `I-14`, `I-20`, `I-23`, `I-24`):** `SufficiencyReport` v2 is strictly read-only and advisory; it **MUST NOT** mutate Canonical Claims, promote reported/inferred claims into verified facts, override Owner D `ForgetFence` or Owner I `PermissionEpoch` authority, or authorize external actions.
