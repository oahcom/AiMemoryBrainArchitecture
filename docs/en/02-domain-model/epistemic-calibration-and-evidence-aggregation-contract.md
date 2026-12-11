---
document_metadata:
  authority:
    canonical_conflict_status: None
    canonical_status: Non-Canonical
    normative_status: Informative
  bilingual_counterpart:
    source: 02-domain-model/epistemic-calibration-and-evidence-aggregation-contract.md
  domain: domain-model
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      last_verified_date: null
      verification_status: Unverified
    modification_status: Modified
    usage_status: Active
  role: design-specification
  steward: Architecture Governance (informative companion; Owner B primary; no tenth Owner exists outside Owners A-I)
---
# Epistemic Calibration, Ancestry-Deduplicated Evidence Aggregation, and Source Trust Contract
- Document ID: DOMAIN-EPISTEMIC-CAL-001 ; Version: 1.0
- Source: [Normative source specification](../../../02-domain-model/epistemic-calibration-and-evidence-aggregation-contract.md)
- Source revision: 1043104e86d6523a238fc153203c061ddcd8c0db
- Chinese counterpart: [认知校准、血缘去重证据聚合与信源信任契约](../../zh-CN/02-domain-model/epistemic-calibration-and-evidence-aggregation-contract.md) ; Status: Draft (Pure-Arch contract for `#3390` / CM14-02; pending Owner review) ; Owners: Owner B (primary: Domain Model); Owner E (compile-time calibration & extraction); Owner D (canonical provenance & conflict persistence); Owner F (read-only retrieval/ranking consumer) ; Linked Invariants: `I-05`, `I-06`, `I-14`, `I-23`, `I-24` (strictly preserves the 24 canonical invariants `I-01`–`I-24`; no new invariant is introduced) ; Companion Specifications: `02-domain-model/epistemic-and-temporal-semantics.md`
## 1. Purpose, Scope, and Ownership Boundaries
This specification defines the Phase-2 domain-model contracts for epistemic confidence calibration and drift gating, ancestry-deduplicated Subjective Logic evidence aggregation, deterministic GRADE certainty grading, and domain-isolated source trust discounting requested in Issue `#3390`. 1. **Ownership Partition**: Owner B governs the epistemic state machine and aggregation algebra; Owner E governs compile-time calibration profiles and extraction outputs; Owner D governs canonical provenance and `ACTIVE_CONFLICT` persistence; Owner F acts strictly as a read-only retrieval and ranking consumer and MUST NOT overwrite canonical truth or suppress conflicting evidence. No tenth Owner exists outside Owners A–I. 2. **Invariant Preservation**: All contracts operate strictly within `I-01`–`I-24` (`I-05`, `I-06`, `I-14`, `I-23`, `I-24`). No new invariant is introduced. 3. **Zero-Collision Companion Scope**: `02-domain-model/epistemic-and-temporal-semantics.md` is not modified in this change; deferred in-place cross-links are tracked in Section 7.
## 2. `CalibrationProfile` and Runtime Drift Gate
Raw confidence scores emitted by extractors MUST be calibrated before governing automatic epistemic promotion (`I-06`). **2.1 Admission Baseline:** A `CalibrationProfile` MUST satisfy all four admission thresholds on a held-out calibration split before activation:
| Metric | Threshold | Rationale |
| :--- | :--- | :--- |
| Calibration sample size ($N_{\text{cal}}$) | $N_{\text{cal}} \ge 200$ | Ensures statistical stability of bin estimates |
| Expected Calibration Error ($\text{ECE}$) | $\text{ECE} \le 0.05$ | Bounds average confidence-accuracy misalignment |
| Maximum Calibration Error ($\text{MCE}$) | $\text{MCE} \le 0.12$ | Bounds worst-case bin miscalibration |
| Brier Skill Score ($\text{BSS}$) | $\text{BSS} > 0$ | Confirms calibration improves over climatological baseline |
Any profile failing admission MUST NOT be activated for automatic promotion. **2.2 Drift State Machine (`CALIBRATED -> STALE`):** 1. **Drift Triggers**: A `CALIBRATED` profile MUST transition to `STALE` upon any of: Population Stability Index $\text{PSI} \ge 0.25$, Adaptive Conformal Inference (ACI) empirical coverage deviation exceeding configured tolerance, or an ADWIN changepoint trigger. 2. **Promotion Gate (`I-06`)**: While a `CalibrationProfile` is in `STALE` state, automatic epistemic promotion MUST be blocked. Recovery requires issuing and admitting a newly calibrated profile version.
## 3. Ancestry-Deduplicated Evidence Aggregation
Repeated retellings or syndicated copies of a single origin MUST NOT inflate epistemic belief. **3.1 Lineage Clustering and Dual Fusion Operators:** 1. **Ancestry Clustering (`I-05`)**: Incoming evidence opinions MUST be grouped by their `I-05` lineage original ancestry cluster (`ancestry_root_id`). 2. **Intra-Cluster Averaging Fusion ($\underline{\oplus}$)**: Multiple opinions sharing the same `ancestry_root_id` MUST be combined using Subjective Logic Averaging Fusion ($\underline{\oplus}$) so dependent copies cannot inflate belief mass. 3. **Inter-Cluster Cumulative Fusion ($\oplus$)**: Resulting cluster opinions from independent ancestry roots MUST be combined using Subjective Logic Cumulative Fusion ($\oplus$). **3.2 Conflict Persistence (`ACTIVE_CONFLICT`):** 1. **Conflict Threshold**: When aggregated evidence yields `conflict_index >= 0.25`, the domain model MUST persist an `ACTIVE_CONFLICT` record via Owner D retaining references to both conflicting evidence clusters (`I-14`). 2. **Read-Only Consumer Constraint**: Owner F retrieval and ranking layers MAY order or annotate results for presentation, but MUST NOT mutate canonical `ACTIVE_CONFLICT` state or drop either conflicting evidence reference.
## 4. Deterministic GRADE 4-Step Matrix
Certainty levels (`High`, `Moderate`, `Low`, `VeryLow`) MUST be computed deterministically via a 4-step GRADE matrix: 1. **Baseline Assignment**: Assign initial certainty from study/source design class. 2. **Five Downgrade Factors**: Evaluate `Risk of Bias`, `Inconsistency`, `Indirectness`, `Imprecision`, and `Publication Bias` (each lowering certainty by 0, 1, or 2 steps). 3. **Three Upgrade Factors**: Evaluate `Large Effect`, `Dose-Response`, and `Plausible Confounding`. 4. **Hard Bias Veto Lock (`upgrade_locked`)**: If `Risk of Bias` (or any configured critical downgrade criterion) sets `upgrade_locked = true`, the three upgrade factors MUST NOT be applied.
## 5. Domain-Isolated `SourceTrustRecord` and Non-Transitive Discounting
**5.1 Domain-Scoped Beta Trust:** Each `SourceTrustRecord` MUST store Beta trust parameters $(\alpha, \beta)$ and temporal decay $\lambda$ strictly scoped to a single `domain_scope`. A trust record from one `domain_scope` MUST NOT be implicitly reused across another `domain_scope`. **5.2 Non-Transitive Trust Discounting:** When discounting a claim opinion $\omega_C = (b_C, d_C, u_C, a_C)$ through a source trust opinion $T_S$ via Jøsang's trust discounting operator $T_S \otimes \omega_C = \omega' = (b', d', u', a')$, the operator MUST guarantee $b' \le b_C$ so transitive relaying never amplifies belief beyond the source claim.
## 6. Acceptance Gates (`GATE-EPI-CAL-01` .. `GATE-EPI-CAL-06`)
| Gate ID | Contract Scope | Pass Criteria |
| :--- | :--- | :--- |
| `GATE-EPI-CAL-01` | `CalibrationProfile` Admission | Enforces $N_{\text{cal}} \ge 200$, $\text{ECE} \le 0.05$, $\text{MCE} \le 0.12$, and $\text{BSS} > 0$ |
| `GATE-EPI-CAL-02` | Drift State Machine | `CALIBRATED -> STALE` on $\text{PSI} \ge 0.25$, ACI deviation, or ADWIN; `STALE` blocks auto-promotion (`I-06`) |
| `GATE-EPI-CAL-03` | Ancestry-Deduplicated Fusion | Intra-cluster Averaging Fusion ($\underline{\oplus}$) and inter-cluster Cumulative Fusion ($\oplus$) enforced |
| `GATE-EPI-CAL-04` | Conflict Persistence | `conflict_index >= 0.25` persists `ACTIVE_CONFLICT` via Owner D retaining both refs (`I-14`); Owner F read-only |
| `GATE-EPI-CAL-05` | GRADE 4-Step Matrix | Deterministic 5 downgrade + 3 upgrade factors with hard `upgrade_locked` bias veto |
| `GATE-EPI-CAL-06` | `SourceTrustRecord` Isolation | Strict `domain_scope` isolation (no cross-domain reuse) and $T_S \otimes \omega_C$ guaranteeing $b' \le b_C$ |
## 7. External Normative References and Deferred Cross-Link Backlog
**7.1 External Normative References:** - Chuan Guo et al., *On Calibration of Modern Neural Networks*, ICML 2017 (`https://arxiv.org/abs/1706.04599`) ; Yaniv Ovadia et al., *Can You Trust Your Model's Uncertainty?*, NeurIPS 2019 (`https://arxiv.org/abs/1906.02530`) ; Isaac Gibbs & Emmanuel Candès, *Adaptive Conformal Inference Under Distribution Shift*, NeurIPS 2021 (`https://arxiv.org/abs/2106.00170`) ; Anastasios N. Angelopoulos & Stephen Bates, *A Gentle Introduction to Conformal Prediction and Distribution-Free Uncertainty Quantification* (`https://arxiv.org/abs/2107.07511`) ; Albert Bifet & Ricard Gavaldà, *Learning from Time-Changing Data with Adaptive Windowing (ADWIN)*, SDM 2007 ; Audun Jøsang, *Subjective Logic* (Cumulative & Averaging Fusion, 2010; Trust Transitivity, TrustBus 2009) ; GRADE Working Group, *GRADE Handbook* (`https://gradepro.org/handbook/`) **7.2 Deferred In-Place Cross-Link Backlog:** To preserve zero-collision isolation against active PRs touching `02-domain-model/`, the following in-place cross-links are deferred to a follow-up index-sync PR:
- Link this contract from `02-domain-model/epistemic-and-temporal-semantics.md`.
