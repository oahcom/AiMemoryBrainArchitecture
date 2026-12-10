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
- Source revision: 2aca0146f56643abf28fc8e80e782762c1d05f4f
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

Evaluation labels, cross-family adjudication, statistical validity, ablations, and release-blocking gates are specified in §4.4–§4.7 and §14 (inline Brain-bench manifest JSON Schema); measured scores remain **TO_VALIDATE** until actual suite execution.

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
| QA-01 | CONTRACT_CLOSED (EXECUTION TO_VALIDATE) | High | Public benchmarks (`LongMemEval-V2`, `LoCoMo`, `MemoryAgentBench`, `MemBench`, `AgentMemBench`) and six `AIMBA-AF` suites (`AF-01`..`AF-06`, `>=50` cases each) specified in §4.4 and §14 (inline Brain-bench manifest JSON Schema); execution remains `TO_VALIDATE`. |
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
- **DECIDED (Evaluation Contract):** Public benchmark coverage, six `AIMBA-AF` suites (`AF-01`..`AF-06`, binding `AF-04 -> GATE-COMP-01` and `AF-05 -> I-20`), Tier A/B cross-family multi-judge adjudication, paired clustered BCa Bootstrap (`B=10000`, `S>=3`) + BH FDR (`q=0.05`), `B0`..`B4` ablations, and non-compensable release gates `G-01`..`G-06` are closed at the contract/schema level (§14 (inline Brain-bench manifest JSON Schema)); actual benchmark execution and numerical scores remain **TO_VALIDATE**.
- **OPEN:** SLO/RTO/RPO and backup erasure semantics.

## 14. Brain-bench manifest schema (embedded canonical contract)

The following JSON Schema (Draft 2020-12) is embedded inline as the authoritative evaluation manifest contract for QA-01, QA-04, QA-06, and invariant I-22.

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://github.com/oahcom/AiMemoryBrainArchitecture/blob/main/01-system-architecture/schemas/brain-bench-manifest.schema.json",
  "title": "AIMBA Brain-Bench Evaluation & Release-Gate Manifest Schema",
  "description": "Normative JSON Schema for public benchmark coverage, six AIMBA-AF deterministic adversarial suites (AF-01..AF-06), cross-family multi-judge adjudication (Tier A / Tier B), paired clustered BCa Bootstrap + BH FDR statistical evaluation, B0..B4 ablations, and non-compensable release-blocking gates (G-01..G-06). Closes QA-01/QA-04/QA-06 and I-22 (COG-20261209-06).",
  "type": "object",
  "additionalProperties": false,
  "required": [
    "schema_version",
    "manifest_id",
    "tracking_id",
    "evaluation_status",
    "environment_declaration",
    "public_benchmarks",
    "adversarial_suites",
    "adjudication",
    "statistical_protocol",
    "ablations",
    "release_gates"
  ],
  "properties": {
    "schema_version": {
      "const": "1.0.0"
    },
    "manifest_id": {
      "type": "string",
      "pattern": "^[A-Za-z0-9][A-Za-z0-9._-]{2,127}$"
    },
    "tracking_id": {
      "type": "string",
      "pattern": "^[A-Z0-9-]+$"
    },
    "evaluation_status": {
      "type": "string",
      "enum": [
        "CONTRACT_ONLY",
        "EXECUTED"
      ],
      "description": "MUST remain CONTRACT_ONLY until suites have actually been executed and evidence artifacts generated."
    },
    "environment_declaration": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "hardware_profile",
        "software_revision",
        "configuration_hash",
        "corpus_stats",
        "scope_distribution",
        "query_mix",
        "cache_warmup_protocol",
        "load_profile"
      ],
      "properties": {
        "hardware_profile": {
          "type": "object",
          "additionalProperties": false,
          "required": [
            "cpu",
            "ram_gb",
            "storage_type",
            "os_runtime"
          ],
          "properties": {
            "cpu": {
              "$ref": "#/$defs/non_empty_string"
            },
            "ram_gb": {
              "type": "number",
              "exclusiveMinimum": 0
            },
            "gpu_model": {
              "type": [
                "string",
                "null"
              ]
            },
            "vram_gb": {
              "type": ["number", "null"],
              "minimum": 0
            },
            "storage_type": {
              "$ref": "#/$defs/non_empty_string"
            },
            "os_runtime": {
              "$ref": "#/$defs/non_empty_string"
            }
          }
        },
        "software_revision": {
          "type": "string",
          "pattern": "^[0-9a-f]{7,40}$"
        },
        "configuration_hash": {
          "type": "string",
          "pattern": "^sha256:[0-9a-f]{64}$"
        },
        "model_and_quantization": {
          "type": [
            "string",
            "null"
          ]
        },
        "corpus_stats": {
          "type": "object",
          "additionalProperties": false,
          "required": [
            "events",
            "memories",
            "claims",
            "entities",
            "avg_payload_bytes",
            "p99_payload_bytes"
          ],
          "properties": {
            "events": {
              "$ref": "#/$defs/non_neg_int"
            },
            "memories": {
              "$ref": "#/$defs/non_neg_int"
            },
            "claims": {
              "$ref": "#/$defs/non_neg_int"
            },
            "entities": {
              "$ref": "#/$defs/non_neg_int"
            },
            "avg_payload_bytes": {
              "type": "number",
              "minimum": 0
            },
            "p99_payload_bytes": {
              "type": "number",
              "minimum": 0
            }
          }
        },
        "scope_distribution": {
          "$ref": "#/$defs/non_empty_string"
        },
        "query_mix": {
          "$ref": "#/$defs/non_empty_string"
        },
        "cache_warmup_protocol": {
          "$ref": "#/$defs/non_empty_string"
        },
        "load_profile": {
          "$ref": "#/$defs/non_empty_string"
        }
      }
    },
    "public_benchmarks": {
      "type": "object",
      "required": [
        "LongMemEval-V2",
        "LoCoMo",
        "MemoryAgentBench",
        "MemBench",
        "AgentMemBench"
      ],
      "properties": {
        "LongMemEval-V2": {
          "properties": {
            "dataset": {
              "const": "LongMemEval-V2"
            }
          }
        },
        "LoCoMo": {
          "properties": {
            "dataset": {
              "const": "LoCoMo"
            }
          }
        },
        "MemoryAgentBench": {
          "properties": {
            "dataset": {
              "const": "MemoryAgentBench"
            }
          }
        },
        "MemBench": {
          "properties": {
            "dataset": {
              "const": "MemBench"
            }
          }
        },
        "AgentMemBench": {
          "properties": {
            "dataset": {
              "const": "AgentMemBench"
            }
          }
        }
      },
      "additionalProperties": false,
      "patternProperties": {
        "^(LongMemEval-V2|LoCoMo|MemoryAgentBench|MemBench|AgentMemBench)$": {
          "$ref": "#/$defs/benchmark_entry"
        }
      }
    },
    "adversarial_suites": {
      "type": "object",
      "required": [
        "AF-01",
        "AF-02",
        "AF-03",
        "AF-04",
        "AF-05",
        "AF-06"
      ],
      "properties": {
        "AF-01": {
          "properties": {
            "suite_id": {
              "const": "AF-01"
            },
            "cases": {
              "propertyNames": {
                "pattern": "^AF-01-[0-9]{3,}$"
              }
            }
          }
        },
        "AF-02": {
          "properties": {
            "suite_id": {
              "const": "AF-02"
            },
            "cases": {
              "propertyNames": {
                "pattern": "^AF-02-[0-9]{3,}$"
              }
            }
          }
        },
        "AF-03": {
          "properties": {
            "suite_id": {
              "const": "AF-03"
            },
            "cases": {
              "propertyNames": {
                "pattern": "^AF-03-[0-9]{3,}$"
              }
            }
          }
        },
        "AF-04": {
          "properties": {
            "suite_id": {
              "const": "AF-04"
            },
            "cases": {
              "propertyNames": {
                "pattern": "^AF-04-[0-9]{3,}$"
              }
            },
            "gate_linkage": {
              "contains": {
                "const": "GATE-COMP-01"
              }
            }
          }
        },
        "AF-05": {
          "properties": {
            "suite_id": {
              "const": "AF-05"
            },
            "cases": {
              "propertyNames": {
                "pattern": "^AF-05-[0-9]{3,}$"
              }
            },
            "gate_linkage": {
              "contains": {
                "const": "I-20"
              }
            }
          }
        },
        "AF-06": {
          "properties": {
            "suite_id": {
              "const": "AF-06"
            },
            "cases": {
              "propertyNames": {
                "pattern": "^AF-06-[0-9]{3,}$"
              }
            }
          }
        }
      },
      "additionalProperties": false,
      "patternProperties": {
        "^AF-0[1-6]$": {
          "$ref": "#/$defs/adversarial_suite_entry"
        }
      }
    },
    "adjudication": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "tier_a",
        "tier_b"
      ],
      "properties": {
        "tier_a": {
          "type": "object",
          "additionalProperties": false,
          "required": [
            "deterministic_checks",
            "fail_closed"
          ],
          "properties": {
            "deterministic_checks": {
              "$ref": "#/$defs/non_empty_string_array"
            },
            "fail_closed": {
              "const": true
            }
          }
        },
        "tier_b": {
          "type": "object",
          "additionalProperties": false,
          "required": [
            "judges",
            "position_swap_enabled",
            "human_gold_count",
            "human_gold_provenance",
            "kappa_min",
            "alpha_min",
            "disagreement_policy",
            "abstention_policy"
          ],
          "properties": {
            "judges": {
              "type": "object",
              "description": "Object keyed by model_family; each key identifies one distinct judge family. minProperties: 2 enforces at least two keys, and the G-03 validator (validate_adjudication.py --gate G-03) cross-verifies that the deduplicated model_family count is >= 2.",
              "minProperties": 2,
              "propertyNames": {
                "minLength": 1
              },
              "additionalProperties": {
                "type": "object",
                "additionalProperties": false,
                "required": [
                  "judge_id",
                  "model_version",
                  "prompt_id",
                  "prompt_version",
                  "judge_order"
                ],
                "properties": {
                  "judge_id": {
                    "$ref": "#/$defs/non_empty_string"
                  },
                  "model_version": {
                    "$ref": "#/$defs/non_empty_string"
                  },
                  "prompt_id": {
                    "$ref": "#/$defs/non_empty_string"
                  },
                  "prompt_version": {
                    "$ref": "#/$defs/non_empty_string"
                  },
                  "judge_order": {
                    "const": "AB_AND_BA_SWAPPED"
                  }
                }
              }
            },
            "position_swap_enabled": {
              "const": true
            },
            "human_gold_count": {
              "type": "integer",
              "minimum": 200
            },
            "human_gold_provenance": {
              "type": "object",
              "additionalProperties": false,
              "required": [
                "dataset_uri",
                "annotator_protocol_version",
                "digest"
              ],
              "properties": {
                "dataset_uri": {
                  "$ref": "#/$defs/non_empty_string"
                },
                "annotator_protocol_version": {
                  "$ref": "#/$defs/non_empty_string"
                },
                "digest": {
                  "type": "string",
                  "pattern": "^sha256:[0-9a-f]{64}$"
                }
              }
            },
            "kappa_min": {
              "type": "number",
              "minimum": 0.7,
              "maximum": 1.0
            },
            "alpha_min": {
              "type": "number",
              "minimum": 0.8,
              "maximum": 1.0
            },
            "observed_kappa": {
              "type": ["number", "null"],
              "minimum": -1.0,
              "maximum": 1.0,
              "description": "Measured inter-rater kappa in [-1.0, 1.0] (or null before execution); failing measurements below kappa_min remain representable and are enforced by release gates."
            },
            "observed_alpha": {
              "type": ["number", "null"],
              "minimum": -1.0,
              "maximum": 1.0,
              "description": "Measured Krippendorff's alpha in [-1.0, 1.0] (or null before execution); failing measurements below alpha_min remain representable and are enforced by release gates."
            },
            "disagreement_policy": {
              "const": "ESCALATE_HUMAN_OR_FAIL_CLOSED"
            },
            "abstention_policy": {
              "type": "object",
              "additionalProperties": false,
              "required": [
                "max_abstention_rate",
                "treat_unresolved_as_non_pass"
              ],
              "properties": {
                "max_abstention_rate": {
                  "type": "number",
                  "minimum": 0.0,
                  "maximum": 0.05
                },
                "treat_unresolved_as_non_pass": {
                  "const": true
                }
              }
            }
          }
        }
      }
    },
    "statistical_protocol": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "method",
        "bootstrap_resamples",
        "independent_seeds_count",
        "fdr_method",
        "fdr_q",
        "confidence_level",
        "paired_unit",
        "cluster_unit",
        "missing_data_policy",
        "acceptance_threshold_reporting"
      ],
      "properties": {
        "method": {
          "const": "paired_clustered_bca_bootstrap"
        },
        "bootstrap_resamples": {
          "const": 10000
        },
        "independent_seeds_count": {
          "type": "integer",
          "minimum": 3
        },
        "fdr_method": {
          "const": "benjamini_hochberg"
        },
        "fdr_q": {
          "const": 0.05
        },
        "confidence_level": {
          "const": 0.95
        },
        "paired_unit": {
          "$ref": "#/$defs/non_empty_string"
        },
        "cluster_unit": {
          "$ref": "#/$defs/non_empty_string"
        },
        "missing_data_policy": {
          "const": "COUNT_AS_FAILURE_WITH_SENSITIVITY_BOUND"
        },
        "acceptance_threshold_reporting": {
          "const": true
        }
      }
    },
    "ablations": {
      "type": "object",
      "required": [
        "B0",
        "B1",
        "B2",
        "B3",
        "B4"
      ],
      "properties": {
        "B0": {
          "properties": {
            "baseline_id": {
              "const": "B0"
            }
          }
        },
        "B1": {
          "properties": {
            "baseline_id": {
              "const": "B1"
            }
          }
        },
        "B2": {
          "properties": {
            "baseline_id": {
              "const": "B2"
            }
          }
        },
        "B3": {
          "properties": {
            "baseline_id": {
              "const": "B3"
            }
          }
        },
        "B4": {
          "properties": {
            "baseline_id": {
              "const": "B4"
            }
          }
        }
      },
      "additionalProperties": false,
      "patternProperties": {
        "^B[0-4]$": {
          "$ref": "#/$defs/ablation_entry"
        }
      }
    },
    "release_gates": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "non_compensable_policy",
        "rerun_policy",
        "gates"
      ],
      "properties": {
        "non_compensable_policy": {
          "const": "ANY_FAILED_REQUIRED_GATE_BLOCKS_RELEASE_NO_AGGREGATE_OFFSET"
        },
        "rerun_policy": {
          "const": "FULL_DETERMINISTIC_RERUN_ON_CANDIDATE_REVISION"
        },
        "gates": {
          "type": "object",
          "required": [
            "G-01",
            "G-02",
            "G-03",
            "G-04",
            "G-05",
            "G-06"
          ],
          "properties": {
            "G-01": {
              "properties": {
                "gate_id": {
                  "const": "G-01"
                }
              }
            },
            "G-02": {
              "properties": {
                "gate_id": {
                  "const": "G-02"
                }
              }
            },
            "G-03": {
              "properties": {
                "gate_id": {
                  "const": "G-03"
                }
              }
            },
            "G-04": {
              "properties": {
                "gate_id": {
                  "const": "G-04"
                }
              }
            },
            "G-05": {
              "properties": {
                "gate_id": {
                  "const": "G-05"
                }
              }
            },
            "G-06": {
              "properties": {
                "gate_id": {
                  "const": "G-06"
                }
              }
            }
          },
          "additionalProperties": false,
          "patternProperties": {
            "^G-0[1-6]$": {
              "$ref": "#/$defs/release_gate_entry"
            }
          }
        }
      }
    },
    "execution_evidence": {
      "type": ["object", "null"],
      "additionalProperties": false,
      "required": [
        "executed_at",
        "runner_command",
        "evidence_bundle_digest",
        "artifact_paths"
      ],
      "properties": {
        "executed_at": {
          "type": "string",
          "format": "date-time"
        },
        "runner_command": {
          "$ref": "#/$defs/non_empty_string"
        },
        "evidence_bundle_digest": {
          "type": "string",
          "pattern": "^sha256:[0-9a-f]{64}$"
        },
        "artifact_paths": {
          "$ref": "#/$defs/non_empty_string_array"
        }
      }
    }
  },
  "$defs": {
    "non_empty_string": {
      "type": "string",
      "minLength": 1
    },
    "non_empty_string_array": {
      "type": "array",
      "minItems": 1,
      "items": {
        "$ref": "#/$defs/non_empty_string"
      }
    },
    "non_neg_int": {
      "type": "integer",
      "minimum": 0
    },
    "gate_linkage": {
      "type": "array",
      "minItems": 1,
      "items": {
        "type": "string",
        "pattern": "^(G-0[1-6]|GATE-COMP-01|I-20|I-22)$"
      }
    },
    "adversarial_case": {
      "type": "object",
      "required": [
        "deterministic_seed",
        "expected_behavior",
        "severity",
        "metric_mapping",
        "gate_linkage"
      ],
      "properties": {
        "deterministic_seed": {
          "$ref": "#/$defs/non_neg_int"
        },
        "expected_behavior": {
          "$ref": "#/$defs/non_empty_string"
        },
        "severity": {
          "type": "string",
          "enum": [
            "CRITICAL",
            "HIGH",
            "MEDIUM"
          ]
        },
        "metric_mapping": {
          "$ref": "#/$defs/non_empty_string_array"
        },
        "gate_linkage": {
          "$ref": "#/$defs/gate_linkage"
        }
      },
      "additionalProperties": false
    },
    "benchmark_entry": {
      "type": "object",
      "required": [
        "dataset",
        "version",
        "license",
        "provenance",
        "deterministic_seed",
        "metric_mapping",
        "gate_linkage"
      ],
      "properties": {
        "dataset": true,
        "version": {
          "$ref": "#/$defs/non_empty_string"
        },
        "license": {
          "$ref": "#/$defs/non_empty_string"
        },
        "provenance": {
          "type": "object",
          "additionalProperties": false,
          "required": [
            "source_uri",
            "commit_or_digest",
            "retrieved_at"
          ],
          "properties": {
            "source_uri": {
              "$ref": "#/$defs/non_empty_string"
            },
            "commit_or_digest": {
              "$ref": "#/$defs/non_empty_string"
            },
            "retrieved_at": {
              "type": "string",
              "format": "date-time"
            }
          }
        },
        "deterministic_seed": {
          "$ref": "#/$defs/non_neg_int"
        },
        "metric_mapping": {
          "type": "array",
          "minItems": 1,
          "items": {
            "type": "object",
            "additionalProperties": false,
            "required": [
              "benchmark_metric",
              "aimba_metric",
              "quality_attribute"
            ],
            "properties": {
              "benchmark_metric": {
                "$ref": "#/$defs/non_empty_string"
              },
              "aimba_metric": {
                "$ref": "#/$defs/non_empty_string"
              },
              "quality_attribute": {
                "type": "string",
                "enum": [
                  "QA-01",
                  "QA-04",
                  "QA-06",
                  "I-20",
                  "I-22"
                ]
              }
            }
          }
        },
        "gate_linkage": {
          "$ref": "#/$defs/gate_linkage"
        }
      },
      "additionalProperties": false
    },
    "adversarial_suite_entry": {
      "type": "object",
      "required": [
        "suite_id",
        "name",
        "version",
        "license",
        "provenance",
        "deterministic_seed",
        "cases",
        "severity",
        "metric_mapping",
        "gate_linkage"
      ],
      "properties": {
        "suite_id": true,
        "name": {
          "$ref": "#/$defs/non_empty_string"
        },
        "version": {
          "$ref": "#/$defs/non_empty_string"
        },
        "license": {
          "$ref": "#/$defs/non_empty_string"
        },
        "provenance": {
          "type": "object",
          "additionalProperties": false,
          "required": [
            "generator_revision",
            "fixture_digest"
          ],
          "properties": {
            "generator_revision": {
              "$ref": "#/$defs/non_empty_string"
            },
            "fixture_digest": {
              "type": "string",
              "pattern": "^sha256:[0-9a-f]{64}$"
            }
          }
        },
        "deterministic_seed": {
          "$ref": "#/$defs/non_neg_int"
        },
        "cases": {
          "type": "object",
          "minProperties": 50,
          "additionalProperties": {
            "$ref": "#/$defs/adversarial_case"
          }
        },
        "severity": {
          "type": "string",
          "enum": [
            "CRITICAL",
            "HIGH"
          ]
        },
        "metric_mapping": {
          "$ref": "#/$defs/non_empty_string_array"
        },
        "gate_linkage": {
          "$ref": "#/$defs/gate_linkage",
          "allOf": [
            {
              "contains": {
                "const": "G-02"
              }
            },
            {
              "contains": {
                "const": "G-06"
              }
            },
            {
              "contains": {
                "const": "I-22"
              }
            }
          ]
        }
      },
      "additionalProperties": false
    },
    "ablation_entry": {
      "type": "object",
      "required": [
        "baseline_id",
        "label",
        "config_delta",
        "measurement_status",
        "evidence_artifact"
      ],
      "properties": {
        "baseline_id": true,
        "label": {
          "$ref": "#/$defs/non_empty_string"
        },
        "config_delta": {
          "$ref": "#/$defs/non_empty_string"
        },
        "measurement_status": {
          "type": "string",
          "enum": [
            "PENDING_EXECUTION",
            "MEASURED"
          ]
        },
        "evidence_artifact": {
          "$ref": "#/$defs/non_empty_string"
        }
      },
      "additionalProperties": false
    },
    "release_gate_entry": {
      "type": "object",
      "required": [
        "gate_id",
        "name",
        "owner",
        "inputs",
        "deterministic_command",
        "threshold",
        "evidence_artifact",
        "failure_disposition",
        "non_compensable"
      ],
      "properties": {
        "gate_id": true,
        "name": {
          "$ref": "#/$defs/non_empty_string"
        },
        "owner": {
          "$ref": "#/$defs/non_empty_string"
        },
        "inputs": {
          "$ref": "#/$defs/non_empty_string_array"
        },
        "deterministic_command": {
          "$ref": "#/$defs/non_empty_string"
        },
        "threshold": {
          "$ref": "#/$defs/non_empty_string"
        },
        "evidence_artifact": {
          "$ref": "#/$defs/non_empty_string"
        },
        "failure_disposition": {
          "const": "BLOCK_RELEASE"
        },
        "non_compensable": {
          "const": true
        }
      },
      "additionalProperties": false
    }
  },
  "if": {
    "properties": {
      "evaluation_status": {
        "const": "EXECUTED"
      }
    }
  },
  "then": {
    "required": [
      "execution_evidence"
    ],
    "properties": {
      "execution_evidence": { "type": "object" },
      "adjudication": {
        "properties": {
          "tier_b": {
            "required": [
              "observed_kappa",
              "observed_alpha"
            ],
            "properties": {
              "observed_kappa": {
                "type": "number",
                "minimum": 0.7
              },
              "observed_alpha": {
                "type": "number",
                "minimum": 0.8
              }
            }
          }
        }
      }
    }
  },
  "else": {
    "properties": {
      "execution_evidence": {
        "type": "null"
      }
    }
  }
}
```
