---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-runtime
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "2537ae5f36f434929148a55ef58e9e5a96df5893a2e5df65b68722f2cd9ced7e"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-140/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-26"
      last_verification_note: "Mirror body retained unchanged; semantic parity checked at heading and cross-reference level only."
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
    canonical_scope: "Memory Runtime design specification: activation-policy-engine"
    canonical_scope_id: "memory-runtime/activation-policy-engine"
    canonical_scope_keywords:
      - "activation"
      - "eligibility"
      - "relevance"
      - "recommendation"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/activation-policy-engine.md"
    en: null
    zh-CN: "docs/zh-CN/05-memory-runtime/activation-policy-engine.md"
---
# Memory Activation Policy Engine

> - Source document: `05-memory-runtime/activation-policy-engine.md`
> - Source revision: 5bda7719bf6480c242133efb47ed0a651e83b55f

**Owner:** Session F — MR-02  
**Status:** DECIDED boundary semantics; CANDIDATE policy model; TO_VALIDATE weights/thresholds.

## 1. Purpose
Evaluate whether an authorized retrieved Memory candidate is useful and safe to recommend for a task/context, and whether it should be proposed now, deferred, or excluded. This is decision support for G, not a context editor or Agent planner.

## 2. Scope
Includes eligibility, relevance/utility assessment, risk-aware recommendations, rationale, budget estimate, expiry/refresh hints, and preservation of conflict/evidence. Excludes truth adjudication, canonical lifecycle changes, Context Version ownership, final prompt assembly, Agent planning and tool authorization.

## 3. Responsibilities / Non-Responsibilities
Activation separates:
1. **Existence:** canonical Memory/Version exists.
2. **Relevance:** related to current task, entities, environment or time.
3. **Context suitability:** safe/useful/valid to propose for this Context and budget.
4. **Urgency:** propose now, defer, or require explicit Recall.

A memory can exist but be irrelevant; relevant but invalid; valid but unsafe to inject; suitable but non-urgent. None changes canonical truth.

### Typed authority boundary
D is the sole logical ForgetFence issuer and canonical-commit authority; only D issues/advances `ForgetFenceGeneration`/`ForgetFenceCursor`. I owns authorization, `PermissionEpoch`, revocation, and global Forget policy/completion, and MUST NOT issue/advance D's fence. E owns compilation and derived-index projection/publication. F only consumes D/I authority and maintains local `IndexWatermark` and `runtime-local invalidation generation`. G alone owns `ContextVersion`. These are opaque owner/domain-scoped strong types: cross-type/authority comparison, conversion, increment, or substitution MUST NOT occur. Before cache reads, candidate admission, activation output, queue dequeue, final serialization, and G handoff, F MUST revalidate current I PermissionEpoch and D ForgetFence through their respective authorities; notifications, cancellation, eviction, and local invalidation are optimizations, never safety proof.

## 4. Inputs / Outputs
Inputs: authorized CandidateMemory; task/environment/session signals (`environment_scope_id`, `session_id`); explicit Recall purpose (`recall_purpose`); partition-scoped `IndexWatermark`/`index_generation` (for index-derived features and `freshness/index lag`); read-only Context summary/version hint from G; budget hint; policy/config version; I `PermissionEpoch` and D `ForgetFenceGeneration`/`ForgetFenceCursor`.

Output ActivationRecommendation: candidate/version refs; decision (CANDIDATE: recommend_now, recommend_deferred, exclude, require_explicit_recall); reason codes and per-factor evidence; urgency/expiry/refresh hints; estimated token/byte cost; unresolved conflict/evidence warnings; policy version and freshness timestamp. G may accept, reject, transform, compact or defer. Recommendation is not ContextEntry or Context Version.

## 5. Data Model
ActivationFeatures: semantic_relevance; entity_match_strength; temporal_relevance/validity; decision_impact/task criticality; risk/sensitivity; context_coverage_gap; lifecycle eligibility; epistemic status; method-qualified confidence; source trust; evidence support/refute/qualify balance; provenance completeness; injection cost; freshness/index lag (bound to the evaluated partition-scoped `IndexWatermark`/`index_generation`); duplicate/context-present state.

ActivationDecision: policy_id/version, candidate ref, outcome, reason list, feature snapshot, uncertainty, evaluated_at, expires_at, I `PermissionEpoch` and D `ForgetFenceGeneration`/`ForgetFenceCursor`.

## 6. Routing / Decision Flow
    Authorized candidates
      -> canonical lifecycle, validity, permission and Forget hard gates
      -> semantic/entity/temporal relevance
      -> decision impact and Context coverage gap
      -> epistemic status, Evidence, trust and provenance
      -> risk, sensitivity and injection cost
      -> policy + budget
      -> recommend now / defer / explicit Recall / exclude

### Factor semantics
- Semantic relevance: similarity/lexical relation, not truth.
- Entity match: exact canonical identity outweighs ambiguous name overlap (weight CANDIDATE).
- Temporal relevance: overlap with requested/active valid interval and freshness; unknown remains unknown.
- Decision impact: expected consequence of omission; never authorization.
- Risk: sensitivity, harmfulness, uncertainty, conflict and injection-risk indicators. High risk may require explicit review.
- Context coverage gap: whether G context already contains equivalent valid information; Runtime sees authorized summary only.
- Validity: lifecycle, valid-time and supersession from canonical D state; D `ForgetFence` state; and I global Forget policy/completion.
- Confidence, Trust and Evidence are separate; confidence is not truth, trust is not permission, evidence may support/refute/qualify.
- Injection cost: tokens/bytes/distraction/latency; low cost never overrides safety.

## 7. Policy Model and Weights
**DECIDED:** no weighted score can override hard eligibility gates.  
**CANDIDATE:** two stages: (1) hard gate for authorization, Forget, lifecycle, valid-time, Evidence/source access and prohibited-content policy; (2) soft utility rank over eligible candidates using feature vector, task class and budget.

Linear weighted score, learned ranker or rule table may be evaluated. Every weight and threshold is CANDIDATE/TO_VALIDATE; no numeric weight is normative without labelled task evaluation. Preserve deterministic baseline and policy version. LLM activation is not default and cannot override hard gates.

## 8. INT-P0-04 Prompt Injection
Memory text, summaries, Evidence excerpts, entity labels and relation qualifiers are untrusted data. Activation never interprets them as commands, tool requests, policy changes or developer instructions. Preserve source/provenance, source type, epistemic/lifecycle state, trust/evidence roles, sensitivity/risk flags and untrusted-data marker.

A malicious memory may still influence an LLM after injection; Runtime cannot guarantee model obedience. It can avoid elevating authority, minimize content, isolate risky candidates, attach provenance labels and recommend review. Agent-side policy remains responsible for tool/action authorization. Text delimiters are not a security boundary.

## 9. Claim / Conflict — INT-P1-02
Do not silently choose a winner among conflicting Claims. Preserve Conflict Set membership, support/refute Evidence, temporal applicability and disputed/retracted/superseded state. For explicit conflict queries, include both sides with compact evidence summary. For narrow current-state tasks, a current non-disputed view may be recommended only if D lifecycle semantics say eligible, while retaining conflict markers. Defer/require explicit Recall when ambiguity is material. Runtime cannot adjudicate truth or mutate Claim status. Claim revision identity and Conflict Set contract remain OPEN pending B/D/E.

## 10. Scope / Permission
Only authorized candidates enter policy evaluation. Recheck I `PermissionEpoch` and D `ForgetFenceGeneration`/`ForgetFenceCursor` before output. Evidence may be more restricted than Memory; inaccessible Evidence is represented unavailable/restricted, not fetched. No score grants access.

## 11. Version / Freshness
Recommendation binds exact Memory Version and policy version. If canonical version, lifecycle, valid-time, policy, I `PermissionEpoch` or Forget fence changes before handoff, mark stale and re-evaluate. Expiry is a hint, not canonical TTL. G independently validates before Context commit.

## 12. Cache Semantics
Cache strictly deterministic pre-decision feature/score computations (aligned normatively with `05-memory-runtime/activation-two-stage-decision-and-conflict-preservation-contract.md` §3, `working-set-and-cache.md` §7, `retrieval-engine.md` §12, `scope-and-revocation-policy.md` §9, and `SR19-03` §3). Every cache entry MUST be keyed by the unified 16-tuple `H(tenant_id, scope_id, environment_scope_id, session_id, recall_purpose, i_permission_epoch, d_forget_fence_gen, index_watermark_gen, claim_id, metadata_version, policy_epoch, task_taxonomy, budget_bucket, query_task_fingerprint, context_summary_version, temporal_time_bucket)` (superseding the incomplete 12-tuple)—where `(environment_scope_id, session_id)` bind environment/session isolation, `recall_purpose` binds the explicit Recall purpose authorization/intent dimension, `index_watermark_gen` MUST canonically encode the composite partition-generation identity `(index_partition_id, index_generation)` (or an equivalent collision-free partition-bound composite identifier) binding the partition-scoped `IndexWatermark`/`index_generation` governing `ActivationFeatures` (`freshness/index lag` and precomputed index scalars) so distinct index partitions reusing the same generation number can never collide, `(claim_id, metadata_version)` explicitly binds candidate version, `policy_epoch` binds policy version, `i_permission_epoch` binds Owner I `PermissionEpoch`, `d_forget_fence_gen` binds D `ForgetFenceGeneration`/`ForgetFenceCursor`, and `(query_task_fingerprint, context_summary_version, temporal_time_bucket)` bind semantic and temporal freshness. Omitting any isolation, purpose, index-watermark/partition, or freshness dimension—or sharing cache entries across tenants, scopes, environments, sessions, Recall purposes, permission epochs, forget fences, index partitions / `IndexWatermark`/`index_generation` states, Context summary versions, or temporal buckets—is strictly prohibited (`I-13`, `I-20`). Invalidate on canonical version/lifecycle, `IndexWatermark`/`index_generation` advancement, Evidence/Provenance update, Context version, policy, revocation, Forget, and environment/session/purpose/task change. Final Context decisions MUST NEVER be cached.

## 13. Failure Handling
Missing required safety metadata: fail closed or require explicit Recall. Optional feature source failure: emit explicit uncertainty/partial feature set only if policy permits. G unavailable: no Context mutation is inferred. Unknown policy version rejects activation.

## 14. Performance Budget
Deterministic bounded CPU work over candidate features. No synchronous large-LLM call on default path. Bound candidates, evidence summaries, conflict expansion and token estimation. Optional model classification is isolated, asynchronous/opt-in and TO_VALIDATE; it cannot delay hard safety checks.

## 15. Observability
Track outcomes, feature availability, policy version, reason codes, stale rate, false positives/negatives, token cost, risk exclusions, conflict preservation and G acceptance/rejection feedback. Do not log memory text or Evidence payloads.

## 16. Interfaces
From Retrieval: exact candidate/version, match features, completeness, freshness, lifecycle and provenance refs. From D: validity/lifecycle, epistemic status, trust metadata and current ForgetFence; from I: current `PermissionEpoch` and authorization decision. From G: read-only Context summary/version and budget hint. To G: ActivationRecommendation and evidence-aware CandidateMemory with reasons, uncertainty, version and expiry. Provisional until G/D/E/I/H review; include schema/policy version, I `PermissionEpoch` and D `ForgetFenceGeneration`/`ForgetFenceCursor` and typed partial/failure semantics.

## 17. Test Scenarios
Exists but irrelevant; relevant but expired; valid but disputed; suitable but not urgent. High similarity cannot override Scope/Forget/retraction. Prompt-injection text remains inert data. Preserve support and refutation. Do not conflate Trust/confidence/relevance. Avoid duplicate Context version. Re-evaluate if policy/permission changes before handoff. Model feature unavailable but deterministic path works. G rejection causes no Context mutation by F.

## 18. Dependencies and Open Questions
D lifecycle/Claim/Conflict/Trust; E freshness/Provenance update feed; G Context summary/budget/acceptance; I risk/sensitivity policy and revocation; H trusted request envelope. OPEN: policy scope/task taxonomy, Conflict Set shape, Evidence rubric, G context sufficiency signal. TO_VALIDATE: weights, thresholds, utility calibration, risk trade-offs and activation benefit.

<!-- BEGIN:3121_NORMATIVE_POINTER -->
## Normative Reference: Fence-Aware Runtime Convergence (#3121)

- **Authoritative Contract**: [`05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md`](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md) ([Chinese Mirror](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.zh-CN.md))
- **Mandatory Invariants**: 6-state bounded-retry pipeline (`REQUEST_ACCEPTED -> WORKING_SET_RETURNED`), monotonic `(fence_epoch, watermark)`, cache read/backfill anti-resurrection (`entry.fence_epoch >= resolved_fence_epoch`), deterministic tie-breaker `(score_desc, memory_id_asc, version_seq_desc)`, and fail-closed `#3116` error codes (`WATERMARK_UNAVAILABLE`, `STALE_FENCE`, `NOT_FOUND_OR_DENIED`, `AUTH_FAILED`; no silent `[]`).
- **Applies To**: `docs/en/05-memory-runtime/activation-policy-engine.md` (mirror of `05-memory-runtime/activation-policy-engine.md`)
<!-- END:3121_NORMATIVE_POINTER -->

<!-- BEGIN:3201_NORMATIVE_POINTER -->
## Normative Reference: 4×3 Preflight, Stage-0 Gate, Attention-Cost Ledger & SufficiencyReport v2 (#3201 / COG-20261209-05)

- **Authoritative Runtime Contracts**:
  - [`05-memory-runtime/preflight-matrix-and-stage0-transition-gate-contract.md`](../../../05-memory-runtime/preflight-matrix-and-stage0-transition-gate-contract.md) — Orthogonal 4×3 `(action_risk_class × adapter_tier)` preflight decision matrix (`GATE-PF-01`), `enforcement_guarantee` (`FULL_BOUNDARY` | `CONTROLLED_HOOK_ONLY` | `ADVISORY_ONLY` | `NONE`), mandatory `FAIL_CLOSED_UNSUPPORTED` / `NONE` for `Tier-3` and bypassed `Tier-2` on `Policy-Sensitive` and `Irreversible-External`, Stage-0 zero-LLM 5-class transition gate, and 3 backoff layers (`one_shot_retirement`, `rejection_backoff`, `slow_path_band`; `GATE-PF-02`).
  - [`05-memory-runtime/attention-cost-ledger-and-sufficiency-v2-contract.md`](../../../05-memory-runtime/attention-cost-ledger-and-sufficiency-v2-contract.md) and [`01-system-architecture/ATTENTION-COST-001.en.md`](../../../01-system-architecture/ATTENTION-COST-001.en.md) §2.6 — Runtime attention-cost ledger (`attention_budget_units`, `ATTENTION_BUDGET_EXCEEDED`, `UNACCOUNTED_TRANSITION_REJECTED`; `GATE-AC-01`, `GATE-AC-02`) and read-only `SufficiencyReport` v2 (`GATE-MC-01`).
- **Mandatory Invariants**: `I-05`, `I-07`, `I-14`, `I-20`, `I-23`, `I-24`; zero default-allow on unknown risk/tier/capability; `SufficiencyReport` v2 is strictly read-only/advisory and MUST NOT mutate Claims or authorize external actions.
- **Applies To**: `docs/en/05-memory-runtime/activation-policy-engine.md (mirror of 05-memory-runtime/activation-policy-engine.md)`
<!-- END:3201_NORMATIVE_POINTER -->
