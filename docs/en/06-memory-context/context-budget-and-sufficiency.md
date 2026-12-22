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

<!-- source-revision: 4219295fb3c04fb3ec5cdb948d410574b2263a9f -->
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

Tokenizer/model identity is a rendering constraint, not a canonical-memory dependency. Conservative byte/count upper-bound fallback (`BYTE_RATIO_FALLBACK`, §10.1) applies **only** when a registered `tokenizer_profile` (`adapter_tokenizer_profile_id`) is declared and neither `EXACT_PREFLIGHT_API` nor `LOCAL_BPE_ESTIMATE` is available (degrading strictly along `EXACT_PREFLIGHT_API -> LOCAL_BPE_ESTIMATE -> BYTE_RATIO_FALLBACK` with audit emission; no direct opt-in or bypass to `BYTE_RATIO_FALLBACK` while an exact or local tokenizer is available); any unregistered, `"UNKNOWN"`, null, or omitted `tokenizer_profile` MUST fail closed immediately with `ERR_UNKNOWN_TOKENIZER_PROFILE` and MUST NOT fall back.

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
- **Abstained (`ContextOutcome::Abstained`):** governed by the single canonical `AbstentionEnvelope` contract owned by `CM13-04` (`02-domain-model/consolidation-salience-prospective-and-abstention-contract.md` §6) and the `Insufficiency-Abstain Escalation` emission rule in `CM13-03` (`06-memory-context/multi-slot-budget-u-layout-and-surgical-edit-contract.md` §1.1, §2.2); emitted when deterministic evidence predicates or mandatory budget/hard-gate ceilings leave required evidence predicates unsatisfied, unresolved-conflicted, or stale-index-blocked (`epistemic_sufficiency` in `INSUFFICIENT_ABSTAIN | CONFLICT_ABSTAIN | STALE_INDEX_ABSTAIN` with non-empty `abstention_reason_codes[]` and `required_evidence_gaps[]`), without defining a duplicate abstention schema or fabricating sufficiency (explicitly distinct from `Insufficient` and `Unknown`).

Sufficiency is task/profile/time-specific. It is not a truth guarantee, Agent readiness signal or permission to act. Agent decides whether it has enough information and whether to act under its own policy.

## 7. Overflow policy

Deterministic overflow degradation MUST follow the fixed L1–L5 order aligned with `06-memory-context/task-requirement-graph-and-marginal-coverage-budget-contract.md` §3 (recomputing canonical UTF-8 bytes, active-mode tokens, $T_{\text{eff}}$, the dual-track hard conjunction, and mandatory floor satisfiability from scratch after every mutation):

1. Recompute estimates using the target rendering profile.
2. **L1 (`P3`):** Drop redundant / low-marginal-value `P3_BACKGROUND` items first.
3. **L2 (`P2`):** Evict or trim redundant `P2_EVIDENCE_ANCHOR` excerpts (including optional relation/evidence expansion) while preserving required provenance handles and uncertainty.
4. **L3:** Execute Stage-1 + Stage-2 fidelity-validated surgical compaction (`§10.2`, delegated to `CM16-04`).
5. **L4 (`P1`):** Defer eligible `P1_CORE_GOAL` facets (writing `OverflowPlan`, recomputing the dual-track budget, and re-verifying `P0_MANDATORY` and `I-14` `CONFLICT_DISCLOSURE` coverage; optionally requesting narrower candidates from F or deferring refresh if safe).
6. **L5:** If mandatory `P0_MANDATORY` or `I-14` `CONFLICT_DISCLOSURE` still exceeds budget after L1–L4 are exhausted, fail closed with `ERR_MANDATORY_BUDGET_EXHAUSTED` and report `Insufficient` with exact gaps—or escalate to `ContextOutcome::Abstained` by emitting the single canonical `CM13-04` `AbstentionEnvelope` (`02-domain-model/consolidation-salience-prospective-and-abstention-contract.md` §6; `Insufficiency-Abstain Escalation` per `06-memory-context/multi-slot-budget-u-layout-and-surgical-edit-contract.md` §1.1, §2.2) whenever exhausting L1–L4 against `P0_anchor`/`reserve` floors leaves required evidence predicates unsatisfied (`INSUFFICIENT_ABSTAIN`), unresolved-conflicted (`CONFLICT_ABSTAIN`), or blocked by a stale index (`STALE_INDEX_ABSTAIN`), populating non-empty `abstention_reason_codes[]` and `required_evidence_gaps[]`; NEVER silently drop `P0`, `CONFLICT_DISCLOSURE`, risk, uncertainty, or provenance, and never mislabel sufficiency.

## 8. Metrics and decisions

Measure token/byte/count utilization, stage latency, coverage by dimension, omitted requirements, compaction ratio/cost, semantic regression, redundancy, stale-entry rate and task outcome correlation. Test multi-entity planning, environment simulation, conflicts, temporal change, long histories, partial index outage and strict caps.

- **DECIDED:** vector budgets and multi-dimensional sufficiency; hard constraints precede ranking.
- **CANDIDATE:** marginal coverage optimization and tier reserves.
- **TO_VALIDATE:** weights, thresholds, tokenizer variance, compaction fidelity and latency.
- **DECIDED:** the shared typed `TaskRequirementProfile` schema (`aimba/task-requirement-profile/v1`), C/F/G field ownership with unknown-field fail-closed rejection, unified unknown-tokenizer fallback and `ERR_UNKNOWN_TOKENIZER_PROFILE` trigger, planning-estimate vs. post-render exact measurement binding, and G/H rendering plus BMCP/Adapter serialization contract bindings are normatively specified in §10.1 and aligned with `06-memory-context/task-requirement-graph-and-marginal-coverage-budget-contract.md` §3.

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
- exact `ContextVersion`, `requirement_profile` version (`profile_id`), versioned `RenderingProfile` identity (`rendering_profile_id`, `rendering_profile_revision`, `adapter_tokenizer_profile_id`), and `comparability_status` (`COMPARABLE` | `NON_COMPARABLE_PROFILE_REVISION`);
- per-dimension coverage and omissions;
- per-index/per-partition IndexWatermark vector and completeness gaps;
- canonical commit/fence references and current PermissionEpoch decision;
- budget vector (planning estimate vs. post-render exact token/byte measurements, `rendering/tokenizer_profile`, managed-region digest, entries, relation/provenance bounds, latency/CPU), durably bound to the committed `ContextVersion` and delivery evidence so historical budget decisions remain reproducible post hoc;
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
| `mandatory_anchors` | Typed critical entity/relation & P0 anchor list (`anchor_id`, `anchor_kind` ∈ `{ENTITY, RELATION, SCOPE, ENVIRONMENT, RISK_CONFLICT}`, `canonical_key`, `required_relation_endpoints[]?`, `constraint_refs[]`) | Protected P0 anchors and Issue #1199 critical entities/relations (Scope, Environment, task invariants, critical entities/relations, and critical risk/conflict refs); unknown `anchor_kind` or a `RELATION` anchor missing `required_relation_endpoints[]` fails closed |
| `tokenizer_profile` | Registered `adapter_tokenizer_profile_id` (non-empty) | Must reference a registered tokenizer profile; `"UNKNOWN"`, unregistered, null, or omitted values fail closed with `ERR_UNKNOWN_TOKENIZER_PROFILE` |
| `budget_vector` | Total token cap, byte cap, entry cap, latency cap | Drives deterministic 25/45/20/10 reserve partitioning |
| `freshness_bounds` | Per-partition watermark + max staleness | Evaluated against F per-partition `IndexWatermark` and D/I authorities |
| `fidelity_policy` | Stage-1 & Stage-2 thresholds | Pins `p_contra < 0.20`, `p_entail >= 0.85`, and `stage1_budget_ms < 5` |
| `explicit_omissions` | Typed omission-declaration list (may be empty `[]`) | Explicit non-silent omission declarations (scope/dimension/category exclusions and reason codes); prohibited from waiving protected `P0`, risk, uncertainty, or provenance requirements |
| `source_provenance` | Typed multi-producer facet-bound provenance list (`entries[]`: `{producer_module, owned_facets[], source_refs[], captured_at}`) | Immutable per-facet attribution recording `Owner C` and `Owner F` (Agent/telemetry and runtime retrieval/ranking) provenance entries independently with deterministic facet-to-`source_ref` binding and revision lineage; prohibits silent cross-owner overwrites |

**C/F/G Field Ownership & Strict Unknown-Field Fail-Closed Rejection (`additionalProperties: false`):**

| Owner Module | Normative Owned Fields in `aimba/task-requirement-profile/v1` | Cross-Module Boundary |
|---|---|---|
| `Owner C` (Agent Integration) | `task_class`, `environment_ref`, `required_dimensions` (Agent/telemetry requirement inputs), `mandatory_anchors` (task/Agent invariants), `explicit_omissions` (proposals), `source_provenance` (Agent/telemetry facets) | Supplies Agent-side telemetry, task requirement inputs, and non-silent omission proposals; cannot weaken `Owner G` budget caps, `P0` protection, or silently redefine `Owner G` sufficiency results |
| `Owner F` (Memory Runtime) | `freshness_bounds` (paired with per-partition `IndexWatermark`), `source_provenance` (runtime retrieval/ranking facets) | Consumes `TaskRequirementProfile` for candidate retrieval/ranking and supplies immutable retrieval/activation proposals and per-partition watermarks; cannot assert Context membership, authorization, or silently redefine `Owner G` sufficiency results |
| `Owner G` (Memory Context) | `schema_id`, `profile_id`, `tokenizer_profile`, `budget_vector`, `fidelity_policy` (G-owned compaction fidelity boundary per §9.3/§10.2), final merged `required_dimensions`, `mandatory_anchors`, validated `explicit_omissions`, and deterministically merged/frozen `source_provenance` | Authoritative schema validator, compaction fidelity arbiter (§9.3/§10.2), and sufficiency arbiter; enforces fail-closed multi-producer `source_provenance` merge-freeze, compiles `TaskRequirementProfile` into `RequirementNode`s, rejects any omission targeting `P0`/risk/uncertainty/provenance, and re-verifies D/I authorities before Context publication |

- **Multi-Producer `source_provenance` Merge-Freeze & Fail-Closed Binding (#1199 P1-01):** `Owner C` and `Owner F` MUST each emit distinct `source_provenance` entries scoped strictly to their respective `owned_facets[]` (`Owner C`: `task_class`, `environment_ref`, `required_dimensions`, `mandatory_anchors`, `explicit_omissions` proposals; `Owner F`: `freshness_bounds` / per-partition `IndexWatermark` and runtime retrieval/ranking metadata), each carrying `producer_module`, `owned_facets[]`, `source_refs[]`, and `captured_at`. During merge and freeze prior to `profile_id` digest binding, `Owner G` MUST deterministically verify facet-to-`source_ref` binding across every populated profile facet and MUST fail closed (`ERR_INVALID_PROFILE_PROVENANCE`, never silently overwriting) upon any duplicate facet claim, unauthorized cross-owner facet write, conflicting overwrite, or missing provenance entry.
- **Deterministic `TaskRequirementProfile` -> `RequirementNode` Mapping Contract (#1199 Resolution #1 / `task-requirement-graph-and-marginal-coverage-budget-contract.md` §1):** `Owner G` MUST deterministically compile core `TaskRequirementProfile` fields into independent DAG `RequirementNode` records (`requirement_id`, `requirement_kind`, `priority_tier`, `min_coverage_floor`, `dependency_edges[]`, `uncertainty_disclosure_required`):
  1. `mandatory_anchors`: Each `SCOPE`, `ENVIRONMENT`, task-invariant, or critical `ENTITY`/`RELATION` anchor maps to `requirement_kind: MANDATORY_SAFETY_CONSTRAINT` (`priority_tier: P0_MANDATORY`, non-suppressible `min_coverage_floor = 1.0`); each `RISK_CONFLICT` anchor maps to `requirement_kind: CONFLICT_DISCLOSURE` (`priority_tier: P0_MANDATORY`, `min_coverage_floor = 1.0`, `uncertainty_disclosure_required = true`). For `anchor_kind == RELATION`, `dependency_edges[]` MUST deterministically reference the `requirement_id`s of its `required_relation_endpoints[]` `ENTITY` nodes.
  2. `required_dimensions`: Primary semantic/entity/relation/environment task facets map to `ACTIVE_GOAL_FACET` (`priority_tier: P1_CORE_GOAL`), evidence/provenance facets map to `EVIDENCE_PROVENANCE` (`priority_tier: P2_EVIDENCE_ANCHOR`), risk/conflict/uncertainty facets map to `CONFLICT_DISCLOSURE` (`priority_tier: P0_MANDATORY`, `uncertainty_disclosure_required = true`), and optional background facets map to `BACKGROUND_SUPPORT` (`priority_tier: P3_BACKGROUND`), each carrying its profile-bound `min_coverage_floor` (`[TO_VALIDATE]`) and deterministic `dependency_edges[]` to prerequisite `P0_MANDATORY` anchor nodes.
  3. `freshness_bounds`: Maps per-partition `IndexWatermark` and max-staleness constraints to `requirement_kind: TEMPORAL_ANCHOR` (`priority_tier: P1_CORE_GOAL`, or `P0_MANDATORY` when bound to a P0 anchor), linked via `dependency_edges[]` from dependent `ACTIVE_GOAL_FACET` and `EVIDENCE_PROVENANCE` nodes.
  4. `explicit_omissions`: MUST NEVER suppress, weaken, or waive any `P0_MANDATORY` or `CONFLICT_DISCLOSURE` `RequirementNode`; valid non-P0 omissions are recorded as explicit exclusion annotations rather than silently dropped, and any dependency cycle or unmapped required facet MUST fail closed prior to Stage A/B optimization.
- **Unknown-Field Fail-Closed Rejection**: `aimba/task-requirement-profile/v1` enforces `additionalProperties: false`. Any unknown, undeclared, or unversioned field MUST be rejected fail-closed with `ERR_UNKNOWN_PROFILE_FIELD` prior to planning or candidate admission; unknown or mismatched `schema_id` values MUST fail closed with `ERR_UNSUPPORTED_PROFILE_SCHEMA_VERSION` (see below).
- **Deterministic Profile Normalization & Schema-Version Compatibility (#1199 Owner Decision):** Before validation, `profile_id` digest binding, or planning, `Owner G` MUST canonically normalize every `aimba/task-requirement-profile/v1` payload: NFC UTF-8 normalization for string values, stripping non-semantic trailing whitespace in identifiers, deterministic lexicographical sorting and deduplication of set-valued fields (`required_dimensions`, `mandatory_anchors`, `explicit_omissions`, `source_provenance` entries sorted by `(producer_module, owned_facets[], captured_at)` with sorted/deduplicated `owned_facets[]` and `source_refs[]`), and RFC 8785 (JCS) canonical key ordering so that semantically equivalent profiles from `Owner C` / `Owner F` yield identical canonical form and digest. Compatibility is determined strictly by the declared `schema_id` version: within `v1`, exact schema compliance is required (`additionalProperties: false`); any unrecognized or mismatched major/minor `schema_id` version MUST fail closed with `ERR_UNSUPPORTED_PROFILE_SCHEMA_VERSION` (no silent coercion or best-effort cross-version downgrade).

**Unified Unknown-Tokenizer Trigger (`ERR_UNKNOWN_TOKENIZER_PROFILE`) & Deterministic Byte Upper Bound (`BYTE_RATIO_FALLBACK`, aligned with `06-memory-context/task-requirement-graph-and-marginal-coverage-budget-contract.md` §3):**
- **Fail-Closed Unregistered Profile (`ERR_UNKNOWN_TOKENIZER_PROFILE`)**: An unregistered, `"UNKNOWN"`, null, or omitted `tokenizer_profile` (`adapter_tokenizer_profile_id`) MUST fail closed immediately with `ERR_UNKNOWN_TOKENIZER_PROFILE` and MUST NOT silently fall back.
- **Registered Profile Fallback (`BYTE_RATIO_FALLBACK`)**: Only a registered `tokenizer_profile` (`adapter_tokenizer_profile_id`) degrades strictly along `EXACT_PREFLIGHT_API -> LOCAL_BPE_ESTIMATE -> BYTE_RATIO_FALLBACK` (with audit emission; no direct opt-in or bypass to `BYTE_RATIO_FALLBACK` while an exact or local tokenizer is available), entering `BYTE_RATIO_FALLBACK` **only** when neither `EXACT_PREFLIGHT_API` nor `LOCAL_BPE_ESTIMATE` is available, using the unified conservative UTF-8 script-bucket byte upper bound:

`tokens_payload_upper_bound = max(ceil(ascii_bytes / 2.5 + code_bytes / 1.8 + cjk_bytes / 1.5 + other_bytes / 1.0), ceil(canonical_utf8_bytes / rho_min))`
`tokens_upper_bound = tokens_payload_upper_bound + T_framing`  (reconciled symmetrically against total rendered-request ceiling `T_eff` and payload ceiling `T_payload_eff = max(0, T_eff - T_framing)`: admission requires `tokens_payload_upper_bound <= T_payload_eff`, equivalently `tokens_upper_bound <= T_eff`, and fails closed if `T_framing > T_eff`)

- **Deterministic Single-Pass UTF-8 Script Bucketing Precedence** (every byte in `canonical_utf8_bytes` is assigned to exactly one bucket so `ascii_bytes + code_bytes + cjk_bytes + other_bytes == canonical_utf8_bytes`):
  1. `code_bytes`: Highest-precedence deterministic spans covering (a) fenced code blocks (` ``` ` / `~~~` delimited spans) and structured JSON/YAML/schema fields, plus (b) remaining whitespace-delimited contiguous ASCII runs (`0x00..0x7F`) whose ASCII punctuation/symbol byte density (`0x21..0x2F`, `0x3A..0x40`, `0x5B..0x60`, `0x7B..0x7E`) is `>= 25%`.
  2. `ascii_bytes`: All remaining plain ASCII UTF-8 bytes (`0x00..0x7F`) outside `code_bytes` spans.
  3. `cjk_bytes`: UTF-8 bytes in CJK Unified Ideographs and CJK punctuation ranges (`U+2E80..U+9FFF`, `U+F900..U+FAFF`, `U+3000..U+303F`).
  4. `other_bytes`: All remaining UTF-8 bytes (including emoji, combining marks, and other non-Latin scripts), conservatively billed at `1.0` byte/token.
- `rho_min`: **Required** registered per-`(adapter_tokenizer_profile_id, rendering_profile_revision)` conservative minimum bytes/token floor (`canonical_utf8_bytes / token`, numeric baseline `[TO_VALIDATE]` pending implementation-phase corpus calibration). Every registered profile MUST pin `rho_min` with `calibration_status: VALIDATED`, `calibrated_at`, `calibration_corpus_digest`, and `calibration_expires_at` calibrated against an adversarial worst-case corpus (CJK, emoji, combining marks, dense code/punctuation) before `BYTE_RATIO_FALLBACK` admission (matching `T_eff = floor((B_canon / rho_min)(1 - m_var))` in `task-requirement-graph-and-marginal-coverage-budget-contract.md` §3). If `calibration_expires_at` or `calibration_corpus_digest` is missing, or `now >= calibration_expires_at` (evaluated against the authoritative UTC runtime clock), the entry is deterministically `EXPIRED`. Any unvalidated, `EXPIRED`, missing, null, `rho_min <= 0`, or non-finite `rho_min`, as well as any missing, null, `NaN`, non-finite, `m_var < 0`, or `m_var >= 1` value, MUST fail closed with `ERR_INVALID_BUDGET_PARAMETER`.
- `T_framing`: Deterministic non-negative integer overhead produced authoritatively by `Owner H` (`inference-request assembler` per `07-agent-integration/applied-evidence-contract.md`) for the active `rendering_profile_revision`, accounting once for role headers, delimiters, tool-schema wrappers, protocol special tokens, and `context_integrity_manifest` outside item payloads (repeated serialization MUST NOT double-count framing tokens) and reserved out of `T_eff` to form `T_payload_eff = max(0, T_eff - T_framing)` so planning payload ceilings and total rendered-request ceilings share one consistent accounting boundary. If `Owner H` cannot deterministically produce `T_framing` for the active `rendering_profile_revision`, planning and admission MUST fail closed with `ERR_INVALID_BUDGET_PARAMETER`.

**Versioned `RenderingProfile` Contract & Profile-Change Semantics (#1199 Resolution #2 & #6):**
- Every budget planning pass and committed `ContextVersion` MUST bind an immutable, versioned `RenderingProfile` descriptor containing: `rendering_profile_id`, `rendering_profile_revision`, `adapter_tokenizer_profile_id`, `renderer_version`, `canonical_serialization_profile_id`, `byte_token_measurement_boundary` (post-assembly UTF-8 request `R` per `07-agent-integration/applied-evidence-contract.md`), `framing_overhead_spec` (`T_framing` authority), `fallback_mode_policy` (`EXACT_PREFLIGHT_API -> LOCAL_BPE_ESTIMATE -> BYTE_RATIO_FALLBACK` + calibrated `rho_min`), and `measurement_status` (`PLANNING_ESTIMATE` | `POST_RENDER_EXACT`).
- **Revision-Bump & Profile-Change Governance (#1199 Resolution #6):**
  1. Any change to `adapter_tokenizer_profile_id`, `renderer_version`, canonical managed-region serialization rules, `framing_overhead_spec`, or calibrated `rho_min` MUST increment `rendering_profile_revision`.
  2. When active `profile_id` or `rendering_profile_revision` differs from a cached plan, cached planning estimates MUST be invalidated and `Owner G` MUST trigger fresh re-planning and `Owner G <-> Owner H` post-render exact re-measurement prior to inference admission.
  3. **Historical `ContextVersion` Immutability:** Profile or renderer changes MUST NEVER mutate historical `ContextVersion` records in place; historical versions remain immutable audit snapshots bound to their original `(profile_id, rendering_profile_id, rendering_profile_revision)` and MUST NOT be delivered as active context under a mismatched profile without re-planning/re-validation.
  4. **Comparability Marking:** Cross-version budget or sufficiency comparisons across differing `(profile_id, rendering_profile_id, rendering_profile_revision)` tuples MUST be explicitly labeled `comparability_status: NON_COMPARABLE_PROFILE_REVISION`.

**Planning-Estimate vs. Post-Render Exact Measurement Binding & G/H + BMCP/Adapter Serialization Contracts:**
- Planning-phase counts (`LOCAL_BPE_ESTIMATE` and `BYTE_RATIO_FALLBACK`) are conservative planning upper bounds only (`measurement_status: PLANNING_ESTIMATE`) and MUST NOT be reported as final inference consumption.
- Prior to inference admission, `Owner G` MUST bind the post-render exact token and canonical UTF-8 byte measurement (`measurement_status: POST_RENDER_EXACT`) reported by `Owner H` over the final rendered/serialized payload; if post-render exact usage exceeds `(B_canon, T_eff)`, the runtime MUST re-enter deterministic `L1–L5` overflow degradation rather than emitting an over-budget payload.
- **Durable Persistence Binding (#1199 AC #5):** The committed `ContextVersion` and its delivery evidence MUST durably persist and bind the `requirement_profile` version (`profile_id`), versioned `RenderingProfile` identity (`rendering_profile_id`, `rendering_profile_revision`, `adapter_tokenizer_profile_id`), post-render exact token and canonical UTF-8 byte measurements, and the managed-region digest so that every historical budget decision can be audited and reproduced post hoc.
- **ChangeSet Commit-Time Hard Budget Enforcement Boundary (#1152):** Post-render exact measurement and `ContextVersion` persistence alone do NOT substitute for ChangeSet commit-time hard budget enforcement. This specification (§10.1) and Issue `#1152` normatively define the commit-time budget check, which `Owner G` MUST execute at the atomic ChangeSet commit boundary governed by `06-memory-context/context-versioning.md` §14.6 (ChangeSet admission vs. transactional integrity) over canonical snapshot bytes defined by `06-memory-context/context-versioning.md` §14.7.1 (`ContextSnapshotCanonicalization-V1`): bind `ContextBudget` to the Context identity/version policy, independently recompute actual committed entry counts and rendered canonical UTF-8 bytes directly from the committed entries (MUST NOT trust caller-supplied `budget_summary`), derive the persisted `budget_summary` exclusively from actual committed content, and fail-closed reject any over-budget ChangeSet prior to atomic `ContextVersion` publication. Consistent with the `not yet enforced` commit-admission status in `06-memory-context/context-versioning.md` §14.6 and Issue `#1152`, executable Rust runtime enforcement of this commit-time gate is not delivered in this pure-architecture repository (`0 crates/**`) and is a mandatory downstream implementation-repository delivery gate (`GATE-CTX-01` / `GATE-CM17-05-05`).
- Authoritative cross-layer bindings: `06-memory-context/task-requirement-graph-and-marginal-coverage-budget-contract.md` §3 (`CrossTokenizerBudgetAccountingContract`) and `07-agent-integration/inference-boundary-model.md` & `07-agent-integration/applied-evidence-contract.md` define the `Owner G <-> Owner H` `RenderingProfile` and post-render byte/token measurement boundary; `08-bmcp-protocol/protocol-index.md` & `08-bmcp-protocol/canonical-declaration-jcs-and-receipt-crypto-profile-contract.md` govern canonical declaration digest and cryptographic receipt serialization (not tokenizer counting).

**Exact tier reserve accounting and overflow:** Given total integer token budget `B`:
- `P0 = floor(B * 0.25)`, `P1 = floor(B * 0.45)`, `P2 = floor(B * 0.20)`, `Headroom = B - (P0 + P1 + P2)` (exactly 10% plus any deterministic integer floor remainder, guaranteeing `P0 + P1 + P2 + Headroom == B` with zero drift).
- Unused `P0` capacity MAY lend downward only within the same planning pass without lowering `P0` protection priority; `Headroom` MUST NOT be consumed by speculative P2 expansion.
- On overflow (fixed L1–L5 deterministic order aligned with §7 and `task-requirement-graph-and-marginal-coverage-budget-contract.md` §3): (1) recompute under target rendering profile, (2) **L1 (`P3`)**: drop redundant/low-marginal-value `P3_BACKGROUND` items, (3) **L2 (`P2`)**: evict/trim redundant `P2_EVIDENCE_ANCHOR` excerpts while preserving provenance handles and uncertainty, (4) **L3**: apply Stage-1 + Stage-2 fidelity-validated surgical compaction (`§10.2`), (5) **L4 (`P1`)**: defer eligible `P1_CORE_GOAL` facets and write `OverflowPlan` with full dual-track recomputation, (6) **L5**: return `ERR_MANDATORY_BUDGET_EXHAUSTED` and emit `Insufficient` with exact gap list if `P0_MANDATORY` or `I-14` `CONFLICT_DISCLOSURE` still exceeds budget — **never silently drop P0, `CONFLICT_DISCLOSURE`, risk, uncertainty, or provenance**.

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

- **`GATE-CTX-01` (Profile & Budget — including `#1199` Resolution 7 cross-owner conformance suite):** Schema tests validate `aimba/task-requirement-profile/v1` (including `explicit_omissions`, `source_provenance`, and `additionalProperties: false`); cross-owner conformance and property tests verify `max(ceil(ascii/2.5 + code/1.8 + cjk/1.5 + other/1.0), ceil(canonical_utf8_bytes / rho_min)) + T_framing`, exact `25/45/20/10` reserve accounting, unknown tokenizer (`ERR_UNKNOWN_TOKENIZER_PROFILE`), changed renderer, protocol overhead (`T_framing`), Unicode script-bucket/CJK/emoji accounting, profile-version mismatch, rounding, and overflow cases.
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
