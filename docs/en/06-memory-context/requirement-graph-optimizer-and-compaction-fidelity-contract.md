---
document_metadata:
  authority:
    canonical_conflict_status: None
    canonical_status: Non-Canonical
    normative_status: Informative
  bilingual_counterpart:
    source: 06-memory-context/requirement-graph-optimizer-and-compaction-fidelity-contract.md
    zh-CN: docs/zh-CN/06-memory-context/requirement-graph-optimizer-and-compaction-fidelity-contract.md
  domain: memory-context
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      last_verified_date: null
      verification_status: Unverified
    modification_status: Modified
    usage_status: Superseded
  role: design-specification
  steward: "Architecture Governance"
---
# Task Requirement Graph, Submodular CELF Budget Optimizer, Fail-Closed Compaction Fidelity, and Six-Stage Overflow Contract
- Document ID: MC-REQ-OPT-001
- Source: [Normative source specification](../../../06-memory-context/requirement-graph-optimizer-and-compaction-fidelity-contract.md)
- Source revision: 082ca75e8801cc4f8b95648ad35f5c6a1eb4e14a
- Chinese counterpart: [任务需求图、次模 CELF 预算优化器、Fail-Closed 压缩保真与 6 阶段溢出契约](../../zh-CN/06-memory-context/requirement-graph-optimizer-and-compaction-fidelity-contract.md) ; Status: Superseded (by `CM17-05` & `06-memory-context/context-budget-and-sufficiency.md` under `MG-OPEN-01` / `#4461`; historical `CM14-04` draft `#3393`) ; Owner: Owner G (Memory Context — primary), Owner I (`POLICY_SAFETY` filter), Owner C (Task intent & telemetry), Owner F (Candidate recall), Owner H (Wire protocol & rendered token accounting)

> **SUPERSEDED (`MG-OPEN-01`, `#4461`):** This `CM14-04` (`MC-REQ-OPT-001`) draft is **Superseded / Non-Canonical / Informative**. The sole normative authority for Stage B optimization, dual-track budget accounting, quota split, 5-stage `L1–L5` overflow degradation, and deterministic 4-tuple tie-breaking is `06-memory-context/task-requirement-graph-and-marginal-coverage-budget-contract.md` (`CM17-05`) together with `06-memory-context/context-budget-and-sufficiency.md` (with L3 surgical compaction delegated to `CM16-04`). Do not implement the retired `CM14-04` static multipliers (`1.25/1.50/2.00`), monotone submodular CELF claim, separate `8%` reserve bucket, or 6-stage `FAIL_CLOSED_ESCALATE` ladder.
## 1. Scope, `MG-OPEN-01` Closure, and Cross-Owner Boundary
This specification closes **`MG-OPEN-01`** (tracked by **CM14-04 `#3393`**) via a standalone zero-collision normative contract under `06-memory-context/`, deferring cross-reference updates in `06-memory-context/context-budget-and-sufficiency.md` behind in-flight PRs `#3363`/`#3242` and touching zero `crates/**` or CI implementation files. ; **Invariant Preservation**: This contract strictly preserves the frozen 24 system invariants (`I-01` through `I-24`) and MUST NOT introduce any new invariant identifier. It enforces **`I-07`** (Memory Context edits never mutate Canonical Memory), **`I-08`** (context pruning/overflow never triggers Canonical Forget), and **`I-19`** (verifiable compaction fidelity and source expandability). ; **Cross-Owner Responsibility Boundary**: ; **Owner G (Memory Context)** owns `TaskRequirementGraph` assembly, the deterministic CELF budget optimizer, `CompactionFidelityValidator`, and `OverflowPlanner`. ; **Owner I (Security Governance)** owns the `POLICY_SAFETY` hard pre-filter; items denied by Owner I MUST NOT enter optimization candidates. ; **Owner C (Agent Integration)** supplies structured task intent and runtime telemetry inputs. ; **Owner F (Memory Runtime)** supplies fence-compliant candidate recall sets. ; **Owner H (BMCP Protocol)** owns wire serialization and rendered token accounting.
## 2. Ten-Dimensional `TaskRequirementGraph` and Five-Dimensional `BudgetVector`
### 2.1 Ten-Dimensional `TaskRequirementGraph` DAG
Every context assembly invocation MUST construct a directed acyclic `TaskRequirementGraph` spanning ten canonical requirement dimensions:
| Dim # | Dimension Identifier | Authoritative Producer | Role in Assembly |
| --- | --- | --- | --- |
| 1 | `POLICY_SAFETY` | Owner I | Mandatory safety/policy hard constraints (`P0`) |
| 2 | `TASK_OBJECTIVE` | Owner C | Primary user/agent goal and acceptance frame (`P0`) |
| 3 | `CONSTRAINTS_NEGATIONS` | Owner C / Owner G | Explicit prohibitions, negations, and boundary rules (`P0`) |
| 4 | `ACTIVE_ENTITY_STATE` | Owner F | Current entity states required for task execution |
| 5 | `TEMPORAL_VALIDITY_WINDOW` | Owner F | Valid-time and freshness constraints for claims |
| 6 | `CONFLICT_UNCERTAINTY_ANCHOR` | Owner F / Owner G | Active contradictions and unresolved epistemic gaps |
| 7 | `RECALLED_CANDIDATE_EVIDENCE` | Owner F | Scored episodic/semantic candidate memories |
| 8 | `PROCEDURAL_TOOL_CONTEXT` | Owner C | Active tool schemas and bounded scratchpad references |
| 9 | `PROVENANCE_EXPANSION_HANDLE` | Owner G | Expandable `source_ref` pointers preserving audit lineage |
| 10 | `TELEMETRY_RENDER_METADATA` | Owner H | Wire framing, tokenizer profile, and render accounting |
### 2.2 Five-Dimensional `BudgetVector` and Script-Stratified Tokenizer Safety Multipliers
Every optimization run MUST enforce a five-dimensional `BudgetVector`: `(max_tokens, max_items, max_ref_depth, max_render_bytes, max_assembly_latency_ms)`. ; **Script-Stratified `tokenizer_safety_multiplier`**: Offline token estimation MUST multiply raw token estimates by a script-stratified safety factor so model-specific tokenizer divergence cannot trigger silent inference-window truncation: ; Latin / ASCII-dominant text: **`1.25`** ; Mixed-script and source code: **`1.50`** ; CJK and complex non-Latin scripts: **`2.00`** ; **Zero Uncalibrated Raw Estimation**: Assembly MUST NOT admit any non-empty candidate into budget accounting using an uncalibrated (`1.00`) raw token estimate.
## 3. Deterministic Monotone Submodular CELF Optimizer
Candidate selection under the `BudgetVector` knapsack constraint MUST execute a deterministic monotone submodular maximization algorithm accelerated with Cost-Effective Lazy Forward (**CELF**) evaluation: ; **Non-Negotiable Hard Reserve Quotas**: Under every candidate distribution, the optimizer MUST reserve at least **`P0_RESERVE >= 25%`** of effective token budget for `P0` (`POLICY_SAFETY`, `TASK_OBJECTIVE`, `CONSTRAINTS_NEGATIONS`) and at least **`CONFLICT_UNCERTAINTY_RESERVE >= 8%`** for active `CONFLICT_UNCERTAINTY_ANCHOR` items so unilateral high-scoring summaries cannot crowd out unresolved contradictions or uncertainty. ; **Deterministic Four-Tuple Tie-Breaking Order**: Whenever two candidate items yield identical marginal utility per token, the optimizer MUST break ties strictly in the total order: ; 1. `marginal_gain_per_token DESC` ; 2. `priority_tier ASC` ; 3. `canonical_recency_seq DESC` ; 4. `stable_item_id ASC` ; **Reproducibility Invariant**: Identical `(TaskRequirementGraph, BudgetVector, candidate_set)` inputs MUST produce bit-identical selected item sequences across independent runs.
## 4. Fail-Closed `CompactionFidelityValidator` (`I-07` / `I-19`)
Every compacted or summarized context item MUST pass a two-tier fail-closed `CompactionFidelityValidator` prior to context admission: ; **Tier-1 Structured Zero-Loss Slot Check**: The validator MUST verify zero loss across six mandatory slots: ; 1. Subject / entity identity ; 2. Negation / prohibition polarity ; 3. Numeric values and measurement units ; 4. Temporal validity boundaries ; 5. Unresolved conflict markers ; 6. Original expandable `source_ref` pointer (`I-19`) ; **Tier-2 Atomic-Fact NLI Consistency Check**: The validator MUST verify atomic-fact entailment consistency between the compacted text and its source evidence (modeled on FActScore / MiniCheck / SummaC / AlignScore protocols) to prevent unsupported claims or epistemic escalation. ; **Fail-Closed Fallback**: If either Tier-1 or Tier-2 validation fails, the assembler MUST fall back to the uncompressed original item or surface `UNCOMPRESSIBLE` to the overflow planner; it MUST NOT silently emit a distorted or unverified summary. ; **Zero Canonical Write-Back (`I-07`)**: `CompactionFidelityValidator` and all context edit primitives MUST operate exclusively on Memory Context views and MUST NOT invoke any write or mutation interface targeting Canonical Memory.
## 5. Six-Stage Deterministic `OverflowPlanner` (`I-08`)
When required items exceed `BudgetVector`, `OverflowPlanner` MUST execute a fixed six-stage deterministic degradation ladder in strict sequential order:
| Stage | Action | Mandatory Guardrail |
| --- | --- | --- |
| `Stage 1` | Prune low-priority redundant items | Retain all `P0`, `POLICY_SAFETY`, and conflict anchors |
| `Stage 2` | Collapse low-priority verbose details | Preserve expandable `source_ref` handles |
| `Stage 3` | Apply fidelity-validated compaction to non-`P0` items | Every compacted output MUST pass `CompactionFidelityValidator` |
| `Stage 4` | Shrink candidate retrieval window | Keep `P0_RESERVE >= 25%` and `CONFLICT_UNCERTAINTY_RESERVE >= 8%` intact |
| `Stage 5` | Retain `P0` + `CONFLICT_UNCERTAINTY_ANCHOR` items only | Zero non-essential context retained |
| `Stage 6` | Return `FAIL_CLOSED_ESCALATE` | MUST return explicit escalation envelope; MUST NOT silently drop `P0` |
- **Zero Silent `P0` / `POLICY_SAFETY` Drop**: No stage in `OverflowPlanner` MAY silently discard `P0` or `POLICY_SAFETY` items; reaching Stage 6 with unsatisfied `P0` budget MUST return `FAIL_CLOSED_ESCALATE`. ; **Strict Separation from Canonical Forget (`I-08`)**: Every item pruned or collapsed during overflow MUST be tagged exclusively as a Memory Context view transition and MUST NEVER trigger Canonical Memory deletion, archival, or `ForgetFence` advancement.
## 6. Falsifiable Acceptance Gates (`GATE-CTX-OPT-01..06`)
| Gate ID | Verification Focus | Falsifiable Pass Criterion |
| --- | --- | --- |
| `GATE-CTX-OPT-01` | Script-stratified tokenizer safety multiplier | Every non-empty budget calculation applies `1.25` (Latin) / `1.50` (Mixed/Code) / `2.00` (CJK/Complex); zero uncalibrated raw estimates |
| `GATE-CTX-OPT-02` | Hard quotas & deterministic tie-breaking | `P0_RESERVE >= 25%` and `CONFLICT_UNCERTAINTY_RESERVE >= 8%` hold across all candidate distributions; 4-tuple tie-breaking is 100% deterministic |
| `GATE-CTX-OPT-03` | Fail-closed compaction fidelity (`I-19`) | Dropping any of the 6 zero-loss slots or missing expandable `source_ref` triggers deterministic fail-closed rejection |
| `GATE-CTX-OPT-04` | Canonical write isolation (`I-07`) | Zero write-interface references to Canonical Memory exist on any compaction or context-edit path |
| `GATE-CTX-OPT-05` | Six-stage overflow & forget separation (`I-08`) | Reaching Stage 6 returns `FAIL_CLOSED_ESCALATE`; zero silent `P0` drops and zero Canonical Forget triggers |
| `GATE-CTX-OPT-06` | Cross-owner boundary & Pure-Arch hygiene | Owner G/I/C/F/H boundaries explicit, EN/ZH mirrors 1:1 synchronized, zero `crates/**`, and zero new invariants beyond `I-24` |
## 7. Primary External Literature References
- Sviridenko (2004), *A note on maximizing a submodular set function subject to a knapsack constraint* ; Lee et al. (SODA 2009), *Non-monotone Submodular Maximization under Matroid and Knapsack Constraints* ; Lin & Bilmes (ACL 2011), *A Class of Submodular Functions for Document Summarization* ; Leskovec et al. (KDD 2007), *Cost-effective Outbreak Detection in Networks* (CELF) ; Jiang et al., *LLMLingua* (EMNLP 2023), *LongLLMLingua* (arXiv:2310.06839), and *LLMLingua-2* (arXiv:2403.12968) ; Min et al., *FActScore* (EMNLP 2023); Tang et al., *MiniCheck* (arXiv:2404.10774); Laban et al., *SummaC* (arXiv:2111.09525); Zha et al., *AlignScore* (arXiv:2305.15425); NAACL 2024 Findings (`2024.findings-naacl.247`); OpenAI `tiktoken`
