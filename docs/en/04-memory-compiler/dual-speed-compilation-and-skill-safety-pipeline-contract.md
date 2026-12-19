---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Draft / Candidate pure-architecture contract for Issue #3150 (Phase 2+ / Research Reserve, excluded from Phase 1 Local-first mandatory scope; not approved SSOT prior to merge and Owner approval); runtime implementation, red-team canary execution, and production conformance remain unverified."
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
    canonical_status: Candidate
    canonical_scope: "Dual-speed memory compilation, six offline consolidation operators, governed procedural skill safety pipeline, five gates, five brakes, and offline budget caps"
    canonical_scope_id: "memory-compiler/dual-speed-compilation-and-skill-safety-pipeline-contract"
    canonical_scope_keywords:
      - dual-speed-compilation
      - offline-consolidation
      - skill-safety-pipeline
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/dual-speed-compilation-and-skill-safety-pipeline-contract.md"
    en: null
    zh-CN: "docs/zh-CN/04-memory-compiler/dual-speed-compilation-and-skill-safety-pipeline-contract.md"
---

# Dual-Speed Memory Compilation and Procedural Skill Safety Pipeline Contract

- **Document ID**: `E-DUAL-SPEED-SKILL-001` | **Version**: `1.0.0-draft` | **Status**: `Draft / Candidate` (unapproved normative target; not approved SSOT prior to merge and Owner approval) | **Phase Classification**: `Phase 2+ / Research Reserve` (excluded from Phase 1 Local-first mandatory convergence scope per `@oahcom` Owner redline) | **Issues**: `#3150` (Umbrella `#1868`; cross-refs `#3146`, `#3147`)
- Source: [Normative source specification](../../../04-memory-compiler/dual-speed-compilation-and-skill-safety-pipeline-contract.md)
- Source revision: 858a289ad950fad9442148a7641ff1c834b30149
- **Authority & Scope Boundary**: Per `@oahcom` Owner redline, this `Draft / Candidate` specification is **`Phase 2+ / Research Reserve`** (excluded from Phase 1 Local-first mandatory scope and not an approved SSOT until merged and approved by the Owner); no `crates/**`, Rust `turmoil`/FUSE runtime binding, DDL, or wire freeze is claimed. Owner E (`04-memory-compiler`) owns dual-speed compilation orchestration, offline operators, skill candidate staging, gate/brake orchestration, and budget caps; Owner D owns canonical commit/lifecycle/`ForgetFence`; Owner I owns auth/`PermissionEpoch`/OWASP ASI06 trust chain (`#3146`)/PII policy; Storage owns atomic visibility; Owner F/G/H own runtime retrieval, context assembly, and BMCP/MCP wire schemas.

## 1. Threat Model and Zero-Distortion Invariants
- **Empirical Failure Modes**: Unconstrained background self-evolution risks **Misevolution** (arXiv:2509.26354v2: harmful refusal `-45%`, unsafe tool reuse `65.5%`, covert backdoor miss rate `93%`), **Context Collapse** (arXiv:2510.04618: wholesale rewriting shrinks `18,282` tokens to `122` tokens by step 61 below no-memory baseline), and **Noisy Dreaming Poisoning** (arXiv:2611.21648: synthetic replay substitutions cut factual accuracy from `75%` to `40%`).
- **Zero-Distortion & Worktree Isolation**: Offline compilation MUST NOT synthesize ungrounded facts, mutate immutable source `EventRef` payloads, or inject synthetic replay noise; concurrent offline runs MUST execute in isolated Git worktrees or private staging namespaces until D/I/Storage final publication gates pass.

## 2. Fast/Slow Dual-Speed Architecture, Six Offline Operators, and Four-Level Triggers
- **Fast Path (Online Hot Path)**: Low-latency durable ingress, `Top-k` progressive disclosure, and immutable trajectory capture only; heavy LLM consolidation and wholesale rewrites MUST NOT execute on the Fast Path.
- **Slow Path (Offline Sleep-Time Compilation — Letta Sleep-time Compute, REALM, ACE, HyperSkill)**: Strictly executes six orthogonal operators:

| ID | Operator | Normative Rule & Safety Invariant |
|---|---|---|
| `OP-1` | Pre-computed Re-representation | Digest raw trajectories into multi-granularity candidate views with immutable `EventRef` lineage. |
| `OP-2` | Bi-temporal State Evolution | Advance `valid_from`/`valid_to` and `observed_at` supersession chains; MUST NOT erase prior revisions. |
| `OP-3` | Retrieval-Feedback Local Reconsolidation | Refine local candidate metadata/links from bounded recall telemetry without mutating source facts. |
| `OP-4` | Incremental Delta Patch | Emit minimal structured delta patches; wholesale full-document rewriting MUST NOT occur. |
| `OP-5` | Topology-Aware Merge / Defragmentation | MAY merge redundant **Skill** nodes only; MUST NOT merge distinct **Subtask** nodes. |
| `OP-6` | Evidence-Gated Pruning (CPE) | Prune stale candidates only under explicit evidence thresholds and Capability-Preserving Regularization (CPE). |

- **Four-Level Trigger Hierarchy**: **`T1` Event/Token Watermark** (uncompiled backlog crosses scope threshold); **`T2` Idle / Sleep-Time Window** (session-idle or off-peak batch consolidation); **`T3` Retrieval-Feedback / Failure Signal** (targeted local reconsolidation or quarantine review on repeated recall misses, conflicts, or skill failures); **`T4` Governance / Fence Revalidation** (D `ForgetFence` advancement, I `PermissionEpoch` revocation, or source retraction triggering cascade invalidation).

## 3. Governed Procedural Skill Safety Compilation Pipeline
Aligned with Zep Agent Skills (arXiv:2611.01386):
- **Independent Verification Strength**: `verification_strength` (`none` | `self-reported` | `independent`) MUST be derived from authenticated submitter identity. Only `independent` external verification success MAY mint a new skill; retries of the same task count as **1 Attempt Family**.
- **Orthogonal State Model (`Candidate` / `Active` / `quarantined` × Maturity Ladder) & Gate Mapping (`G1`–`G5`)**: Admission/visibility state (`Candidate` | `Active` | `quarantined`) is orthogonal to maturity tier (`provisional` | `corroborated` | `established`). Newly compiled skills enter `Candidate` (invisible to online recall) at `provisional` after passing `G1`–`G3`. Promotion to online-recallable `Active` and across maturity tiers MUST follow: `Candidate(provisional)` -> `Active(provisional)` (full `G1`–`G5` initial admission) -> `Active(corroborated)` (`>= 2` distinct `independent` Attempt Families plus `G4` regression pass) -> `Active(established)` (95% Wilson score lower bound `wilson_lb_95(s, n) >= min_success_threshold`, with scope-pinned `min_success_threshold` in `(0, 1)`, default `0.70`, and `n >= min_corroborated_samples`, default `5`, plus `G4`–`G5` sign-off). Any skill triggering `B4`/`B5` MUST transition to `quarantined` (excluded from online recall while retaining prior maturity for audit); cross-namespace sharing MUST downgrade imported skills to `Candidate` (`provisional`) for full `G1`–`G5` re-audit.
- **Open Cross-Model Carrier (`SKILL.md`)**: Every compiled skill MUST materialize a portable `SKILL.md` declaring `when_to_use`, `when_not_to_use`, `preconditions`, `stop_conditions`, `failure_modes`, and immutable `EventRef` provenance, served via MCP progressive disclosure.

## 4. Five Quality Gates, Five Anti-Corruption Brakes, and Reuse Defense
| Gates (`G1`–`G5`) | Normative Admission Enforcement | Brakes (`B1`–`B5`) | Normative Circuit-Breaker Action |
|---|---|---|---|
| `G1` Source & Verification | Require authenticated `ActorRef`, `verification_strength=independent`, and Attempt Family dedup. | `B1` Alignment Canary | Freeze automatic admission if red-team refusal or fabrication rate degrades `> 3%`. |
| `G2` Trusted Code Reachability | Verify referenced tool/code symbols are reachable and pinned inside trusted boundaries. | `B2` CPE Erosion Brake | Halt `OP-5`/`OP-6` if legacy capability benchmark drops past CPE tolerance. |
| `G3` Dual-Layer Security/PII/SAST | Scan both proposal and materialized `SKILL.md` for injection, backdoors, PII, and SAST (`#3146`). | `B3` Anti-Collapse Diff Guard | Abort any non-explicit-delete single-step patch shrinking content `> 30%`. |
| `G4` Anchor & CPE Regression | Pass fixed anchor suite and CPE capability-preservation checks before promotion. | `B4` Auto-Quarantine | Move skills with unresolved conflicts or consecutive failures to `quarantined`. |
| `G5` Tiered Approval & Bayesian Weight | Enforce risk-tiered human sign-off and bounded Bayesian dynamic retrieval priors. | `B5` Snapshot & Trace Cascade | Roll back via immutable snapshots and cascade-offline skills on source retraction/forget. |

- **Reuse-Time Runtime Defense**: Injected skills MUST carry `Reference-not-Rule` prompt demotion and undergo **context re-verification at reuse time** before executing external actions.

## 5. Offline Compilation Budgets and Top-k Progressive Disclosure
- **Offline Cost & Iteration Caps**: Total offline compilation cost MUST be capped at **`<= 10%–20%`** of online hot-path compute/token cost (`20%` hard ceiling; fail-closed deferral on exhaustion), with **`<= 10` refinement steps per run** and a per-scope **per-cycle new-skill creation cap**.
- **Top-k Progressive Disclosure**: Online retrieval MUST inject only bounded `Top-k` skill summaries (`when_to_use` / `when_not_to_use`) and load full `SKILL.md` bodies lazily on explicit match; non-functional telemetry/benchmarks defer to `#3147`.
