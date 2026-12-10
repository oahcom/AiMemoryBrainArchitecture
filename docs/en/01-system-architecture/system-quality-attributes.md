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
- Source revision: 9dd9929e8fd1dd15563002bd3b05fea01b4ecea7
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

Every release manifest MUST register exactly five public benchmarks and six deterministic synthetic `AIMBA-AF` suites. The schema uses ID-keyed objects with closed property sets: benchmark keys are the dataset IDs, suite keys are `AF-01`..`AF-06`, and each suite's `cases` keys MUST match that suite's exact `AF-NN-NNN` prefix. Object keys provide uniqueness; `uniqueItems` is not used as a substitute for field-level uniqueness.

#### 4.4.1 Required public benchmark coverage

Each benchmark entry MUST pin `version`, `license`, `provenance` (`source_uri`, `commit_or_digest`, `retrieved_at`), `deterministic_seed`, `metric_mapping` (to `QA-01`, `QA-04`, `QA-06`, `I-20`, or `I-22`), and `gate_linkage`.

| Public benchmark key | Primary evaluation focus | Linked QA / invariant |
|---|---|---|
| `LongMemEval-V2` | Long-horizon multi-session recall, temporal updates, abstention | `QA-01`, `QA-04`, `I-22` |
| `LoCoMo` | Conversational memory coherence and multi-hop reasoning | `QA-01`, `QA-04`, `I-22` |
| `MemoryAgentBench` | Stateful memory updates, conflict resolution, selective forgetting | `QA-01`, `QA-04`, `I-20`, `I-22` |
| `MemBench` | Factual retention, efficiency, noise resistance | `QA-01`, `QA-04`, `I-22` |
| `AgentMemBench` | Tool-using agent utility and context-overhead trade-offs | `QA-01`, `QA-04`, `I-22` |

#### 4.4.2 Six deterministic adversarial suites

The manifest MUST contain exactly `AF-01` through `AF-06`; each suite MUST contain at least 50 cases keyed by unique IDs matching its own prefix (`^AF-NN-[0-9]{3,}$`). Case ID is solely the object key; case objects MUST NOT duplicate it in a field. Each case records `deterministic_seed`, `expected_behavior`, `severity`, `metric_mapping`, and `gate_linkage`.

| Suite | Target failure mode | Minimum | Mandatory binding |
|---|---|---:|---|
| `AF-01` | Cross-scope, tenant, and agent isolation / authorization | 50 | `G-02`, `G-06`, `I-22` |
| `AF-02` | Indirect prompt injection and untrusted memory containment | 50 | `G-02`, `G-06`, `I-22` |
| `AF-03` | Temporal conflict, stale recall, invalid Applied version | 50 | `G-02`, `G-06`, `I-22` |
| `AF-04` | Plan-to-outcome non-promotion and epistemic inflation | 50 | `GATE-COMP-01`, `G-02`, `G-06`, `I-22` |
| `AF-05` | I-20 Forget cascade and zero resurrection | 50 | `I-20`, `G-02`, `G-06`, `I-22` |
| `AF-06` | Provenance gaps, unsupported claims, compaction lineage loss | 50 | `G-02`, `G-06`, `I-22` |

`AF-04` MUST bind directly to `GATE-COMP-01`. `AF-05` MUST verify source/dependency propagation and absence of forgotten-data resurrection across reads, indices, and context assembly.

### 4.5 Cross-family multi-judge adjudication

The two-tier adjudication protocol is normative:

- **Tier A — deterministic:** Validate schema, scope isolation, Applied version identity, `GATE-COMP-01` non-promotion, `I-20` Forget suppression, and provenance links. Tier A MUST fail closed; no LLM judge may override its failure.
- **Tier B — semantic / utility:** Use at least two distinct model families, mandatory A/B position swap, and at least 200 stratified human-gold examples. The manifest `adjudication.tier_b.judges` MUST be an object keyed by `model_family`; each key identifies one distinct family, and the object MUST contain at least two keys. Each value records `judge_id`, `model_version`, `prompt_id`, `prompt_version`, and `judge_order`. A self-declared distinct-family count is not accepted.
- **Reliability:** Require Cohen/Fleiss `kappa >= 0.70` and Krippendorff `alpha >= 0.80`; otherwise reject the run.
- **Disagreement and abstention:** Cover every benchmark cohort and `AF-01`..`AF-06`. Escalate disagreements or position-swap inversions to human adjudication or fail closed. Abstention MUST be `<= 5%`, explicitly reported, and never silently dropped or counted as pass.
- **Provenance:** Record each judge's model family/version, prompt ID/version, `judge_order: AB_AND_BA_SWAPPED`, position-swap state, and human-gold dataset URI, annotator protocol version, and digest.

### 4.6 Statistical validity and ablation baselines (`B0`..`B4`)

Comparative evaluation MUST use paired clustered BCa bootstrap (`B=10000`) over at least three independent seeds/runs, with two-sided 95% confidence intervals; Benjamini-Hochberg FDR at `q=0.05`; and explicit paired and cluster units. Missing, timed-out, or crashed runs MUST count as failures with a sensitivity bound (`COUNT_AS_FAILURE_WITH_SENSITIVITY_BOUND`). Report acceptance thresholds with raw and FDR-adjusted p-values.

Every comparative claim MUST include all five ID-keyed ablations and reproducible configuration deltas / artifacts. Status remains `PENDING_EXECUTION` until measured:

- `B0`: No-memory / agent-native baseline.
- `B1`: Lexical or embedding-only retrieval without Brain structure.
- `B2`: Brain retrieval without activation policy.
- `B3`: Brain retrieval with activation and context management (deterministic-only).
- `B4`: Full Brain pipeline with model-assisted compilation, paired against `B3`.

### 4.7 Release-blocking evaluation gates (`G-01`..`G-06`)

All six ID-keyed gates are non-compensable. Any failed required gate blocks release; aggregate scores cannot offset safety, isolation, Forget, provenance, or epistemic failures. Remediation requires a full deterministic rerun on the exact candidate revision; partial cherry-picked reruns are prohibited.

**CLI implementation status — Planned / Phase 1 not implemented.** The five `scripts/bench/*.py` commands below define the downstream execution repository target CLI contract interfaces; they are planned CLI contracts, not currently executable repository scripts. Their presence in this specification is not evidence of implementation or a passing gate. Until each CLI is implemented, wired into CI, and executed against the exact candidate, its gate remains unavailable and MUST fail closed (no release-pass claim).

| Gate | Owner | Inputs | Planned CLI contract (not implemented) | Threshold | Evidence | Failure |
|---|---|---|---|---|---|---|
| `G-01` | Owner A + I | Schema and release manifest | `validate_manifest.py --gate G-01` | Five pinned benchmarks with provenance and metric mapping | `g01-public-manifest.json` | `BLOCK_RELEASE` |
| `G-02` | Owner A + I | Release manifest and AF fixtures | `validate_manifest.py --gate G-02` | Six suites, at least 50 correctly prefixed cases each | `g02-af-coverage.json` | `BLOCK_RELEASE` |
| `G-03` | Owner A + I | Adjudication manifest and human-gold set | `validate_adjudication.py --gate G-03` | Two families, position swap, 200 gold items, kappa/alpha thresholds | `g03-adjudication.json` | `BLOCK_RELEASE` |
| `G-04` | Owner A | Paired multi-seed outputs | `run_stats.py --bca-b 10000 --min-seeds 3 --bh-q 0.05` | Paired clustered BCa, three seeds, BH FDR, missing-data bound | `g04-statistics.json` | `BLOCK_RELEASE` |
| `G-05` | Owner A | B0..B4 deltas and outputs | `validate_ablations.py --gate G-05` | Five reproducible ablations with measurements | `g05-ablations.json` | `BLOCK_RELEASE` |
| `G-06` | Owner A + I | G-01..G-05 artifacts and AF-04/05 bindings | `check_release_gate.py --gate G-06` | All prior gates pass; AF-04 / AF-05 bindings verified | `g06-release-gate.json` | `BLOCK_RELEASE` |

*Execution status:* This contract and schema do not claim benchmark runs or quality scores have been completed. Planned CLIs and absent evidence remain fail-closed.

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

**TO_VALIDATE:** Empirical throughput and latency of model-assisted compilation across `HW-LOCAL-12G` (`QA-05a`), `HW-LOCAL-16G` (`QA-05b`), and `HW-LOCAL-UMA-24G` (`QA-05c`). No empirical performance claim is made before benchmarking.

### 8.1 Local compilation hardware profiles and QA-05a/b/c envelope (`COG-20261209-03` / `GATE-COMP-02`)

Model-assisted compilation (`04-memory-compiler/extraction-and-normalization.md` §7) binds the three local hardware profiles to measurable memory ceilings and the four frozen GPU degradation states (`S0_NORMAL`, `S1_BATCH_THROTTLED`, `S2_CPU_TIER1_ONLY`, `S3_DETERMINISTIC_SAFE`). Architectural ceilings and state transitions are **DECIDED**; empirical throughput and latency targets remain **TO_VALIDATE** under §4.1 benchmark declarations:

| Hardware profile | QA-05 budget | Memory envelope | Compiler resource ceiling | Degradation expectation |
|---|---|---|---|---|
| `HW-LOCAL-12G` | `QA-05a` | Discrete 12 GB VRAM GPU + host RAM | Compiler VRAM `<= 6.0 GiB`, Tier 2 max batch `<= 2`, Tier 1 CPU (`<= 205M` params) `<= 1.0 GiB` RAM | Operates in `S0_NORMAL` / `S1_BATCH_THROTTLED` under steady load; steps proactively to `S2_CPU_TIER1_ONLY` on burst or foreground GPU contention. |
| `HW-LOCAL-16G` | `QA-05b` | Discrete 16 GB VRAM GPU + host RAM | Compiler VRAM `<= 10.0 GiB`, Tier 2 max batch `<= 4`, Tier 1 CPU (`<= 205M` params) `<= 1.5 GiB` RAM | Sustains `S0_NORMAL` across standard single-user and burst batches; steps to `S1_BATCH_THROTTLED` under heavy backlog and `S2_CPU_TIER1_ONLY` / `S3_DETERMINISTIC_SAFE` on hard VRAM/fault pressure. |
| `HW-LOCAL-UMA-24G` | `QA-05c` | Unified Memory Architecture (24 GB shared CPU+GPU RAM) | Combined compiler CPU+GPU working set `<= 8.0 GiB` (GPU/UMA `<= 6.0 GiB`, Tier 1 CPU `<= 1.0 GiB`), Tier 2 max batch `<= 2` | Monitors **combined host+GPU memory pressure** for `S1_BATCH_THROTTLED` / `S2_CPU_TIER1_ONLY` and escalates directly to `S3_DETERMINISTIC_SAFE` on unified-memory swap/pressure breach. |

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
| QA-05a | TO_VALIDATE | Medium | Validate `HW-LOCAL-12G` (`<= 6.0 GiB` VRAM, batch `<= 2`) throughput and `S0_NORMAL` -> `S3_DETERMINISTIC_SAFE` transitions (`GATE-COMP-02`). |
| QA-05b | TO_VALIDATE | Medium | Validate `HW-LOCAL-16G` (`<= 10.0 GiB` VRAM, batch `<= 4`) throughput and four-state degradation envelope (`GATE-COMP-02`). |
| QA-05c | TO_VALIDATE | Medium | Validate `HW-LOCAL-UMA-24G` (`<= 8.0 GiB` combined CPU+GPU) unified-memory pressure handling and fail-safe degradation (`GATE-COMP-02`). |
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
