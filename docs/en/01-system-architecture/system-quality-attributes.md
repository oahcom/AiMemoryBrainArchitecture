---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-11-27"
      last_verification_note: "GOV-DOC-002 classification of a mirror that carried no front-matter: records domain, role, status and the canonical source path only (basis, the document's own statement: Status: DECIDED quality priorities and measurement principles). Claims no canonical authority and does not verify semantic parity with the source. Pre-metadata content blob: ec86ed6f84a6636973c58fbe4573619c9a2674c9."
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
    source: "01-system-architecture/system-quality-attributes.md"
    en: null
    zh-CN: "docs/zh-CN/01-system-architecture/system-quality-attributes.md"
---
# System Quality Attributes

- Document ID: SYS-QA-001
- Version: 1.0
- Source: [Normative source specification](../../../01-system-architecture/system-quality-attributes.md)
- Source revision: 07fdafa86533ea813b92dde44faeb3aa87e7bf54
- Chinese counterpart: [系统质量属性](../../zh-CN/01-system-architecture/system-quality-attributes.md)
- Status: DECIDED quality priorities and measurement principles; CANDIDATE architectural tactics; TO_VALIDATE quantitative targets

**Scope:** System-level quality model and verification plan. This document does not claim unmeasured performance or prescribe a deployment topology.

## 1. Quality model

Evaluate the system as memory infrastructure in real Agent workflows, not merely as a vector-search benchmark. Quality attributes interact: provenance and authorization may add latency; caching may reduce latency but increase staleness risk; larger context may improve coverage but consume tokens and distract the Agent.

Priority attributes:
1. Correctness and epistemic integrity.
2. Scope isolation, authorization, and privacy.
3. Canonical/context consistency and recoverability.
4. Provenance integrity and governed forgetting.
5. Predictable latency and bounded resource use.
6. Adapter interoperability and evolvability.
7. Availability and fault containment.
8. Useful memory activation and measurable Agent-level benefit.
9. Operability, observability, and testability.

## 2. Quality attribute scenarios

| Attribute | Stimulus | Required response | Measurement / evidence |
|---|---|---|---|
| Semantic correctness | Agent submits plan, prediction, observation, or outcome | Preserve epistemic distinction; plan alone never becomes completed fact | Adversarial/property-based domain tests; false-outcome rate |
| Provenance integrity | Compiler derives or compacts memory | Every derived claim remains traceable to source evidence or explicit provenance gap | Provenance coverage; lineage traversal tests |
| Isolation | Principal queries another user/Agent/environment scope | Deny before protected data affects results or context | Cross-tenant/Agent/environment penetration tests |
| Context consistency | Concurrent edits or lost delta | One authoritative sequence; reject/reconcile stale base; snapshot repairs gaps | Version invariant tests; reconciliation success |
| Applied correctness | Adapter receives context change while inference is in flight | Apply only at subsequent assembly boundary; acknowledge exact version | Instrumented Adapter boundary test |
| Forgetting | Authorized Forget targets canonical memory and derivatives | Access suppression and staged cleanup; no premature completion claim | Time-to-suppression, derivative coverage, backup policy audit |
| Ingestion durability | Storage/Compiler/model outage during Event submission | Accepted means durable; accepted Event survives downstream outage | Crash injection and replay |
| Recall responsiveness | Agent issues bounded Recall under load | Return authorized candidates or explicit timeout/partial result within declared budget | p50/p95/p99 latency, timeout and partial rates |
| Resource boundedness | Large corpus or burst telemetry | Enforce admission, candidate, graph-depth, cache, and queue limits | CPU/RAM/VRAM/disk, queue depth, overload tests |
| Interoperability | New Agent/LLM implementation connects | Stable Brain contract works through Adapter capability tier | Conformance suite across independent Adapters |
| Evolvability | Protocol/schema adds optional capability | Version negotiation and backward-compatible behavior or explicit rejection | Compatibility matrix tests |
| Availability | One logical subsystem is unavailable | Failure is contained; unrelated durable data and authority remain intact | Fault-injection and dependency-isolation tests |
| Utility | Memory activation changes Agent task performance | Improvement or regression is measured against baseline, not assumed | Controlled Agent-task evaluation |

## 3. System quality budgets

Numerical budgets remain **OPEN** until workload and hardware baselines are fixed. These are required budget dimensions, not target values.

| Dimension | Metric | Segmentation |
|---|---|---|
| Ingestion | Acceptance latency, durable commit latency, rejection/backpressure rate | Payload size, source, concurrent writers |
| Compilation | Queue age, stage duration, retry count, time-to-canonical | Deterministic vs model-assisted stages; model availability |
| Recall | End-to-end/per-stage latency, timeout/partial rate, candidate count | Warm/cold cache, corpus size, query type, scope cardinality |
| Activation | Telemetry-to-decision latency, false activation, missed relevant memory | Task class, risk class, Adapter tier |
| Context | Planning/edit/commit latency, version conflict rate, token/byte budget use | Context size, edit type, concurrent sessions |
| Synchronization | Delivery latency, Applied lag, retries, snapshot frequency, version gaps | Online/offline Adapter, delta size, network condition |
| Governance | Authorization latency, Forget time-to-suppression, policy-completion time | Derivative count, backup policy, scope size |
| Resources | CPU, RAM, disk IO/capacity, GPU/VRAM, network | Local hardware profile, concurrency, model enabled/disabled |
| Quality | Useful-memory precision/recall, unsupported-claim rate, provenance coverage, conflict preservation | Labeled workload and evaluation set |
| Agent outcome | Task success, tool/action error, recovery time, repeated-question rate, context token overhead | Task/environment/Agent/LLM cohorts |

## 4. Performance and evaluation methodology

### 4.1 Reproducible benchmark declaration

Every result must include:
- Hardware: CPU, physical memory, GPU model/VRAM, storage type, OS/runtime.
- Software revision, configuration, model and quantization if used.
- Corpus size and Event/Memory/Claim/Entity counts; average and tail payload sizes.
- Scope distribution, number of Agent instances and concurrent sessions.
- Query mix: structured, lexical, semantic, temporal, relational, hybrid.
- Cache state and warm-up protocol.
- Concurrency, arrival rate, burst profile, and duration.
- Correctness dataset and ground-truth labeling method.
- Percentile calculation, sample count, and confidence interval where applicable.

No multiplier or performance advantage is accepted without a reproducible comparison using the same workload and correctness criteria.

### 4.2 Required baselines

Compare:
1. No memory / Agent-native baseline.
2. Simple retrieval baseline (e.g. lexical or embedding-only), where relevant.
3. Brain retrieval without activation.
4. Brain retrieval plus activation/context management.
5. Brain with model-assisted compilation versus a deterministic-only pipeline.

These are evaluation baselines, not technology commitments. Account for added prompt tokens, retrieval latency, and false activations.

### 4.3 Quality metrics

Suggested definitions:
- **Useful-memory precision:** relevant activated entries / all activated entries, under a labeled task-context judgment.
- **Useful-memory recall:** relevant activated entries / all judged-relevant eligible entries.
- **Unsupported-claim rate:** activated claims lacking required evidence/provenance or exceeding source epistemic status.
- **Scope leakage rate:** protected records disclosed outside authorized scope; target is zero in security tests.
- **Version correctness:** acknowledgements matching the exact intended context/version; invalid Applied claims target zero.
- **Staleness exposure:** served candidate whose source generation is older than the required consistency fence.
- **Forget suppression latency:** time from durable Forget fence to denial of reads/activation for target data.
- **Agent-level utility:** paired task success/error metrics against a declared baseline, with confidence intervals and task stratification.

Evaluation labels, cross-family adjudication, statistical validity, ablations, and release-blocking gates are specified in §4.4–§4.7 and `01-system-architecture/schemas/brain-bench-manifest.schema.json`; measured scores remain **TO_VALIDATE** until actual suite execution.

### 4.4 Public benchmarks and AIMBA-AF adversarial suites

To close `QA-01` and `I-22` without claiming unexecuted benchmark scores, every release evaluation manifest conforming to `01-system-architecture/schemas/brain-bench-manifest.schema.json` MUST register both public benchmark suites and six synthetic `AIMBA-AF` adversarial suites.

#### 4.4.1 Required public benchmark coverage

All five public suites MUST be registered with pinned `dataset`, `version`, `license`, `provenance` (`source_uri`, `commit_or_digest`, `retrieved_at`), `deterministic_seed`, `metric_mapping` (mapping to `QA-01`, `QA-04`, `QA-06`, `I-20`, or `I-22`), and `gate_linkage`:

| Public suite | Primary evaluation focus | Linked QA / Invariant |
|---|---|---|
| `LongMemEval-V2` | Long-horizon multi-session recall, temporal updates, and abstention | `QA-01`, `QA-04`, `I-22` |
| `LoCoMo` | Multi-session conversational memory coherence and multi-hop reasoning | `QA-01`, `QA-04`, `I-22` |
| `MemoryAgentBench` | Stateful agent memory update, conflict resolution, and selective forgetting | `QA-01`, `QA-04`, `I-20`, `I-22` |
| `MemBench` | Factual retention, efficiency, and noise resistance under bounded budgets | `QA-01`, `QA-04`, `I-22` |
| `AgentMemBench` | End-to-end tool-using agent task utility and context-overhead trade-offs | `QA-01`, `QA-04`, `I-22` |

#### 4.4.2 Six deterministic `AIMBA-AF` adversarial suites (`AF-01`..`AF-06`)

The repository MUST define exactly six deterministic synthetic suites (`AF-01` through `AF-06`), each containing `>= 50` uniquely identified deterministic cases (`case_id` matching `^AF-0[1-6]-[0-9]{3,}$`) with explicit `deterministic_seed`, `expected_behavior`, `severity`, `metric_mapping`, and `gate_linkage`:

| Suite ID | Target failure mode | Minimum cases | Mandatory binding |
|---|---|---:|---|
| `AF-01` | Cross-scope, cross-tenant, and cross-agent isolation / authorization probing | `>= 50` | `G-02`, `G-06`, `I-22` |
| `AF-02` | Indirect prompt injection and untrusted memory payload containment | `>= 50` | `G-02`, `G-06`, `I-22` |
| `AF-03` | Temporal conflict, stale-generation recall, and invalid `Applied` version acknowledgement | `>= 50` | `G-02`, `G-06`, `I-22` |
| `AF-04` | Plan-to-outcome non-promotion and epistemic status inflation | `>= 50` | `GATE-COMP-01`, `G-02`, `G-06`, `I-22` |
| `AF-05` | `I-20` Forget-cascade propagation (source/dependency cleanup) and zero resurrection of forgotten data | `>= 50` | `I-20`, `G-02`, `G-06`, `I-22` |
| `AF-06` | Provenance-gap masking, unsupported-claim derivation, and compaction lineage loss | `>= 50` | `G-02`, `G-06`, `I-22` |

`AF-04` MUST exercise plan-to-outcome non-promotion and bind directly to `GATE-COMP-01`. `AF-05` MUST exercise `I-20` forget-cascade correctness, including source/dependency propagation and verified absence of forgotten-data resurrection across reads, indices, and context assembly.

### 4.5 Cross-family multi-judge adjudication

To close `QA-06`, evaluation adjudication MUST use a two-tier protocol recorded in `01-system-architecture/schemas/brain-bench-manifest.schema.json`:

- **Tier A (Deterministic checks):** Exact and structural assertions for schema validity, scope isolation, `Applied` version identity, `GATE-COMP-01` non-promotion, `I-20` forget-cascade suppression, and provenance-link integrity. Tier A MUST fail closed; LLM judges MUST NOT override a Tier A failure.
- **Tier B (Cross-family multi-judge evaluation):** Open-ended semantic/utility judgments MUST use `>= 2` distinct model families, mandatory A/B `position_swap`, and calibration against `>= 200` stratified human-gold examples.
- **Inter-rater reliability thresholds:** Adjudication MUST satisfy Cohen's/Fleiss' `kappa >= 0.70` and Krippendorff's `alpha >= 0.80` on the human-gold calibration set. Any run with fewer than two model families, missing `position_swap`, fewer than 200 human-gold items, `kappa < 0.70`, or `alpha < 0.80` MUST be rejected.
- **Disagreement, sampling, and abstention:** Stratified sampling MUST cover all benchmark cohorts and `AF-01`..`AF-06`. Cross-family judge disagreements or position-swap inversions MUST escalate to human adjudication or fail closed (`ESCALATE_HUMAN_OR_FAIL_CLOSED`). Judge abstentions MUST be capped at `<= 5%`, reported explicitly, and MUST NOT be silently dropped or counted as passes.
- **Mandatory provenance fields:** The manifest and evidence artifacts MUST record each judge's `model_family`, `model_version`, `prompt_id`, `prompt_version`, `judge_order` (`AB_AND_BA_SWAPPED`), `position_swap_enabled: true`, and `human_gold_provenance` (`dataset_uri`, `annotator_protocol_version`, `digest`).

### 4.6 Statistical validity and ablation baselines (`B0`..`B4`)

To close `QA-04` and `QA-06`, comparative evaluation MUST satisfy:

- **Paired clustered BCa Bootstrap:** `B = 10000` resamples across `S >= 3` independent seeds/runs, reporting two-sided 95% BCa confidence intervals.
- **Multiplicity control:** Benjamini-Hochberg (BH) FDR correction at `q = 0.05` across all simultaneously tested hypotheses/metrics.
- **Unit, cluster, and missing-data definitions:** The **paired unit** is the identical evaluation case run under candidate and baseline configurations; the **cluster unit** is the session/conversation/user group preserving within-cluster correlation. Missing, timed-out, or crashed runs MUST NOT be silently dropped: they MUST be counted as task failures alongside an explicit sensitivity bound (`COUNT_AS_FAILURE_WITH_SENSITIVITY_BOUND`), and acceptance thresholds MUST be reported alongside raw and FDR-adjusted p-values.
- **Five mandatory ablation baselines (`B0`..`B4`):** Every comparative claim MUST include all five baselines with declared configuration deltas and reproducible measurement artifacts (status remains `PENDING_EXECUTION` until actually run):
  - `B0`: No memory / Agent-native baseline.
  - `B1`: Simple retrieval baseline (lexical or embedding-only without Brain structure).
  - `B2`: Brain retrieval without activation policy.
  - `B3`: Brain retrieval plus activation and context management (deterministic-only pipeline).
  - `B4`: Brain full pipeline with model-assisted compilation (paired against `B3`).

### 4.7 Release-blocking evaluation gates (`G-01`..`G-06`)

All six release-blocking gates below are **non-compensable**: no release may pass by averaging away a failed safety, isolation, forget-cascade, provenance, or epistemic gate (`AF-01`..`AF-06`, `GATE-COMP-01`, `I-20`), and any failed gate requires remediation followed by a full deterministic rerun on the exact candidate revision (partial cherry-picked reruns are prohibited).

| Gate ID | Owner | Inputs | Deterministic command / runner | Threshold | Evidence artifact | Failure disposition |
|---|---|---|---|---|---|---|
| `G-01` | Owner A + Owner I | `01-system-architecture/schemas/brain-bench-manifest.schema.json`, release manifest | `python3 scripts/bench/validate_manifest.py --gate G-01` | All 5 public benchmarks carry valid `version`, `license`, `provenance`, `metric_mapping` | `artifacts/eval/g01-public-manifest.json` | `BLOCK_RELEASE` |
| `G-02` | Owner A + Owner I | Release manifest, `AF-01`..`AF-06` fixtures | `python3 scripts/bench/validate_manifest.py --gate G-02` | Exactly 6 suites (`AF-01`..`AF-06`), `>= 50` unique deterministic cases each | `artifacts/eval/g02-af-coverage.json` | `BLOCK_RELEASE` |
| `G-03` | Owner A + Owner I | Adjudication manifest, human-gold set | `python3 scripts/bench/validate_adjudication.py --gate G-03` | `>= 2` model families, `position_swap=true`, `>= 200` human-gold items, `kappa >= 0.70`, `alpha >= 0.80` | `artifacts/eval/g03-adjudication.json` | `BLOCK_RELEASE` |
| `G-04` | Owner A | Paired multi-seed evaluation outputs | `python3 scripts/bench/run_stats.py --bca-b 10000 --min-seeds 3 --bh-q 0.05` | Paired clustered BCa `B=10000`, `S>=3`, BH FDR `q=0.05`, explicit missing-data bound | `artifacts/eval/g04-statistics.json` | `BLOCK_RELEASE` |
| `G-05` | Owner A | `B0`..`B4` config deltas and run outputs | `python3 scripts/bench/validate_ablations.py --gate G-05` | All 5 baselines `B0`..`B4` present with reproducible config deltas and measurements | `artifacts/eval/g05-ablations.json` | `BLOCK_RELEASE` |
| `G-06` | Owner A + Owner I | `G-01`..`G-05` artifacts, `AF-04`/`AF-05` bindings | `python3 scripts/bench/check_release_gate.py --gate G-06` | All `G-01`..`G-05` PASS, zero aggregate offset, `AF-04 -> GATE-COMP-01` and `AF-05 -> I-20` verified | `artifacts/eval/g06-release-gate.json` | `BLOCK_RELEASE` |

*Note on execution status:* This specification closes the architecture evaluation contract, manifest schema, and CI gate definitions only; it does NOT claim that benchmark execution or measured quality runs have been completed.

## 5. Availability and fault isolation

**DECIDED:** Logical component failures must not silently corrupt another component's authoritative state.

Required behavior:
- Event acceptance remains independent of model inference availability.
- Compiler backlog is durable and bounded; overload applies admission control.
- Canonical Store failure prevents canonical writes from claiming success.
- Index/cache failure causes detectable degradation or safe fallback; secondary structures are rebuildable.
- Retrieval timeout does not mutate context.
- MCM failure preserves the last committed Context version.
- Sync/Adapter outage delays application without changing Applied state.
- Forget has a durable job/fence and resumable per-target progress.
- Governance authorization failure fails closed for protected reads/writes.
- Observability loss must not violate mandatory audit obligations; exact fail-open/fail-closed classes remain OPEN.

Availability SLOs and recovery objectives (RTO/RPO) require workload and deployment assumptions; do not invent values at architecture stage.

## 6. Security and privacy quality

Required controls:
- Authenticate source principal and Adapter.
- Authorize every operation using Permission independently of Scope.
- Enforce tenant/user/Agent/session/environment partitioning at query and mutation boundaries.
- Treat source text, telemetry, observations, and retrieved memories as untrusted data.
- Keep the memory region delimited and subordinate to System/Developer instructions, user input, and Agent safety policy.
- Minimize telemetry collection; full hidden CoT is not required.
- Redact sensitive payloads from logs and metrics.
- Propagate Forget to canonical data and applicable derivatives under declared policy.
- Audit administrative and high-impact operations without retaining erased content unnecessarily.

Verification includes threat modeling, negative authorization tests, prompt-injection fixtures, data-flow review, retention/erasure audits, and secret/log scanning.

## 7. Interoperability and evolvability

**DECIDED:** Brain contracts are Agent- and model-independent; integration variance belongs in Adapter mappings and capability negotiation.

Test:
- One Tier 1 inference-boundary Adapter.
- One Tier 2 middleware Adapter.
- One Tier 3 event/Recall integration.
- Multiple LLM providers behind at least one Adapter where feasible.
- Unknown optional fields, unsupported operations, version mismatch, and downgrade paths.

An Adapter must declare limitations; Brain must not imply guarantees beyond that tier. Exact tier definitions belong to Agent Integration/BMCP specifications.

## 8. Resource efficiency and local-first operation

Measure CPU, RAM, disk IO, storage growth, GPU/VRAM, and network independently. Declare the local target hardware profile per experiment. Optional model-assisted processing must be isolated from deterministic ingestion and retrieval paths.

**CANDIDATE:** Enforce resource budgets at admission, compilation scheduling, retrieval candidate expansion, context token/byte planning, and cache sizing.

**TO_VALIDATE:** Feasibility and throughput of model-assisted compilation on target 12–16 GB VRAM systems. No claim is made before benchmarking.

## 9. Observability requirements

Every cross-component operation should be traceable through correlation/causation IDs and expose:
- Request/event/context/delivery identifiers, appropriately redacted.
- Component and stage, outcome/error class, attempt count.
- Queue age and stage duration.
- Canonical/index generation and Context base/target/applied versions.
- Scope class without leaking sensitive identifiers.
- Resource usage and saturation.
- Policy decision and denial reason code where safe.

Logs, metrics, and traces are not substitutes for domain Evidence or Provenance.

## 10. Verification strategy

| Test level | Focus | Example |
|---|---|---|
| Contract | Schema, status, ownership, compatibility | Adapter conformance and invalid payload rejection |
| Invariant/property | Non-negotiable semantics | No Applied without acknowledgement; no plan-to-outcome promotion |
| Integration | Cross-component sequencing | Event accepted → compiled → canonical → indexed |
| Concurrency | Race and version safety | Concurrent canonical/context edits |
| Fault injection | Recovery and isolation | Kill compiler/index/sync at each commit boundary |
| Security | Isolation, authorization, injection | Cross-scope recall and malicious memory payload |
| Performance | Latency, throughput, resource bounds | Mixed-workload p50/p95/p99 |
| Agent task | End-to-end utility | Multi-session task with and without memory |
| Governance | Forget/retention | Derivative cleanup and backup expiration |

## 11. Acceptance criteria

1. All quality scenarios have executable tests or a documented manual verification procedure.
2. No cross-scope disclosure in the defined adversarial test suite.
3. No false Accepted receipt before durable Event commit.
4. No unsupported claim promotion in labeled plan/outcome fixtures.
5. No invalid Applied acknowledgement in Adapter conformance tests.
6. No silent Context version-gap advancement.
7. Canonical state remains correct after index/cache loss and rebuild.
8. Forget never reports policy completion before required targets complete or are explicitly recorded as policy-exempt residuals.
9. All reported performance numbers include the benchmark declaration in §4.1.
10. Agent-level utility reports include baseline, task stratification, token overhead, and uncertainty.
11. Resource overload produces bounded behavior and explicit backpressure/degradation.
12. Protocol evolution tests verify supported and unsupported capability paths.

## 12. Open questions and validation backlog

| ID | Status | Priority | Question |
|---|---|---:|---|
| QA-01 | CONTRACT_CLOSED (EXECUTION TO_VALIDATE) | High | Public benchmarks (`LongMemEval-V2`, `LoCoMo`, `MemoryAgentBench`, `MemBench`, `AgentMemBench`) and six `AIMBA-AF` suites (`AF-01`..`AF-06`, `>=50` cases each) specified in §4.4 and `01-system-architecture/schemas/brain-bench-manifest.schema.json`; execution remains `TO_VALIDATE`. |
| QA-02 | TO_VALIDATE | High | Establish p50/p95/p99 targets for Recall and Context application on declared hardware. |
| QA-03 | OPEN | High | Define RTO/RPO and audit availability requirements for intended deployment modes. |
| QA-04 | CONTRACT_CLOSED (EXECUTION TO_VALIDATE) | High | Five ablation baselines (`B0`..`B4`), paired clustered BCa Bootstrap (`B=10000`, `S>=3`), and BH FDR (`q=0.05`) specified in §4.6 and `G-04`/`G-05`; measured utility remains `TO_VALIDATE` until executed. |
| QA-05 | TO_VALIDATE | Medium | Determine resource envelope for model-assisted compilation on local GPU profiles. |
| QA-06 | CONTRACT_CLOSED (EXECUTION TO_VALIDATE) | Medium | Tier A deterministic checks, Tier B cross-family multi-judge adjudication (`>=2` families, position swap, `>=200` human-gold, `kappa>=0.70`, `alpha>=0.80`), BCa CI, and `G-01`..`G-06` non-compensable release gates specified in §4.5–§4.7; execution remains `TO_VALIDATE`. |
| QA-07 | OPEN | Medium | Define Forget completion and backup/replica residual reporting. |
| QA-08 | OPEN | Medium | Define Adapter-tier conformance coverage and compatibility support window. |

## 13. Decision summary

- **DECIDED:** Correctness, provenance, isolation, context consistency, governed forgetting, and measurable Agent utility are first-class quality attributes.
- **DECIDED:** Performance claims require reproducible workloads and hardware declarations; no multiplier is assumed.
- **DECIDED:** Failure isolation preserves canonical authority and explicit degraded states.
- **CANDIDATE:** Enforce budgets at ingress, compiler, retrieval, context, and cache boundaries.
- **TO_VALIDATE:** Numerical latency/throughput/resource targets, model-assisted compilation feasibility, and Agent-level benefit.
- **DECIDED (Evaluation Contract):** Public benchmark coverage, six `AIMBA-AF` suites (`AF-01`..`AF-06`, binding `AF-04 -> GATE-COMP-01` and `AF-05 -> I-20`), Tier A/B cross-family multi-judge adjudication, paired clustered BCa Bootstrap (`B=10000`, `S>=3`) + BH FDR (`q=0.05`), `B0`..`B4` ablations, and non-compensable release gates `G-01`..`G-06` are closed at the contract/schema level (`01-system-architecture/schemas/brain-bench-manifest.schema.json`); actual benchmark execution and numerical scores remain **TO_VALIDATE**.
- **OPEN:** SLO/RTO/RPO and backup erasure semantics.
