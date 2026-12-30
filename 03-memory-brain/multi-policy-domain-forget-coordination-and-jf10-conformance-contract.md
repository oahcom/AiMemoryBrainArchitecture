---
document_metadata:
  domain: "memory-brain"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3525 (SR22-02): MultiPolicyDomainForgetCoordinatorContract and D36AndJF10ConformanceVectorMatrix"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3525 (SR22-02); runtime conformance remains OPEN/Unverified."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Candidate"
    canonical_scope: "Non-atomic two-phase multi-PolicyDomain forget coordinator, CrossDomainForgetReceipt, cross-domain quarantine with single-domain liveness, and D36 / JF10-01..13 vector matrix"
    canonical_scope_id: "memory-brain/multi-policy-domain-forget-coordination-jf10"
    canonical_scope_keywords:
      - "multi-policy-domain"
      - "forget-coordination"
      - "jf10"
      - "d36"
      - "sr22-02"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/03-memory-brain/multi-policy-domain-forget-coordination-and-jf10-conformance-contract.md"
    zh-CN: "docs/zh-CN/03-memory-brain/multi-policy-domain-forget-coordination-and-jf10-conformance-contract.md"
  steward: "Architecture Governance"
---

# Multi-PolicyDomain Forget Coordination and `D36` / `JF10-01..13` Conformance Contract (`SR22-02`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3525` / `SR22-02`)
> **Authority & Boundaries**: Complements `03-memory-brain/forget-fence-operation-and-publication-gate.md` (§Phase 3.6.2 — D exact-version acceptance of JF-10 prepared participant ↔ COC bridge, §D-owned accepted semantics, §Enumerated exceptions / closure conditions) via deferred Stage-2 back-links for zero file collision. Pairs with `09-security-governance/multi-policy-domain-forget-atomicity-and-saga-compensation-contract.md` (`SEC19-01`, `#3581`, Owner I cryptographic trust-root & forward-only saga security layer). Strictly binds to `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`; does **not** introduce new invariants beyond `I-01..I-24`.

## 1. `MultiPolicyDomainForgetCoordinatorContract` (`I-13`, `I-16`, `I-20`, `I-22`)

- **Non-Atomicity Honesty Clause & Cross-Domain 2PC Ban**: Aligned with `09-security-governance/multi-policy-domain-forget-atomicity-and-saga-compensation-contract.md` (`SEC19-01`) and `03-memory-brain/forget-fence-operation-and-publication-gate.md` (§7.1 & Phase 3.6.2), this contract is the **sole Phase 1 normative cross-`PolicyDomain` forget coordination contract** and enforces the hard invariant that **synchronous cross-`PolicyDomain` XA/2PC (including `POSTGRES_NATIVE_2PC`) is strictly FORBIDDEN across all phases (`I-13`)**. All multi-`PolicyDomain` forget and compensation flows strictly use asynchronous forward-only Saga compensation plus idempotent fencing/outbox ledgers (`SEC19-01` & `03-memory-brain/multi-policy-domain-jf10-atomicity-and-xid-recovery-contract.md` `SR17-01`): `PHASE_1_ALL_DOMAINS_FENCE_INSTALLED -> PHASE_2_PER_DOMAIN_BARRIER_DRAIN` (if any domain fails Phase 1 fence installation, Phase 2 MUST NOT start and disposition enters forward-only quarantine `PARTIAL_DOMAIN_FAILED_QUARANTINED`; Phase 2 quorum-sealed extensions in `SR17-01` remain `PHASE2_DEFERRED` / `BLOCKED / NOT ACCEPTED` for Phase 1).
- **`CrossDomainForgetReceipt` Normative Fields**: `composite_forget_id`, `idempotency_key` (`I-16`), `target_subject_ref`, `quarantine_epoch`, `participating_policy_domains[]` (`domain_id`, `forget_fence_generation`, `domain_barrier_state`, `drain_proof_digest`, `last_verified_at`), `composite_disposition ∈ {PENDING_FENCE_INSTALL, FENCED_DRAINING, PARTIAL_DOMAIN_FAILED_QUARANTINED, ALL_DOMAINS_DRAINED_PROVEN}`, `bounds_profile` (all uncalibrated timeout/retry thresholds marked `[TO_VALIDATE]`, `I-22`), and `receipt_version`.
- **Cross-Domain Quarantine & Single-Domain Liveness**: Whenever any participating domain is incomplete or `PARTIAL_DOMAIN_FAILED_QUARANTINED`, all cross-domain reads/joins MUST fail closed with `ERR_CROSS_DOMAIN_FORGET_QUARANTINE`, while healthy single-domain local reads remain available (`I-13`).

## 2. `D36AndJF10ConformanceVectorMatrix` (14 Declarative Vectors)

- **`D36`**: Multi-domain baseline forget -> Phase 1 all-domain fence install -> Phase 2 per-domain drain -> `ALL_DOMAINS_DRAINED_PROVEN` (`I-20`).
- **`JF10-01`..`04` (Phase 1 / Timeout / Partial Failure)**: `JF10-01` single-domain Phase 1 timeout -> stays pre-Phase 2 `PARTIAL_DOMAIN_FAILED_QUARANTINED`; `JF10-02` partial fence install crash -> no Phase 2 start; `JF10-03` coordinator restart mid-Phase 1 -> idempotent resume (`I-16`); `JF10-04` duplicate `idempotency_key` replay -> converges to single receipt (`I-16`).
- **`JF10-05`..`09` (Cross-Domain Isolation & Races)**: `JF10-05` cross-domain join during `FENCED_DRAINING` -> `ERR_CROSS_DOMAIN_FORGET_QUARANTINE`; `JF10-06` cross-domain read during `PARTIAL_DOMAIN_FAILED_QUARANTINED` -> `ERR_CROSS_DOMAIN_FORGET_QUARANTINE`; `JF10-07` healthy single-domain local read during partial quarantine -> remains available (`I-13`); `JF10-08` late derived write from lagged domain -> blocked by `forget_fence_generation` (`I-20`); `JF10-09` concurrent `PermissionEpoch` revocation + forget -> fail-closed convergence (`I-13`/`I-20`).
- **`JF10-10`..`13` (Drain Proof, Retry Cap & Audit)**: `JF10-10` missing/mismatched `drain_proof_digest` -> rejects `ALL_DOMAINS_DRAINED_PROVEN`; `JF10-11` stale `receipt_version` overwrite -> rejected; `JF10-12` `bounds_profile` retry exhaustion -> `PARTIAL_DOMAIN_FAILED_QUARANTINED` with alert (`I-22`); `JF10-13` post-heal retry on quarantined domain -> monotonic transition to `ALL_DOMAINS_DRAINED_PROVEN` with zero leakage (`I-16`/`I-20`).

## 3. Falsifiable Acceptance Gates (`GATE-SR22-02-01`..`06`)

- `GATE-SR22-02-01`: Non-Atomicity Honesty Clause explicitly present; zero cross-`PolicyDomain` XA/2PC dependencies.
- `GATE-SR22-02-02`: Phase 1 fence install failure in any domain blocks Phase 2 and enters quarantine.
- `GATE-SR22-02-03`: Under `PARTIAL_DOMAIN_FAILED_QUARANTINED`, cross-domain reads return `ERR_CROSS_DOMAIN_FORGET_QUARANTINE` while healthy single-domain reads remain available.
- `GATE-SR22-02-04`: All 14 vectors (`D36` + `JF10-01..13`) carry falsifiable preconditions, fault points, and receipt assertions with zero empty shells.
- `GATE-SR22-02-05`: All uncalibrated `bounds_profile` thresholds explicitly marked `TO_VALIDATE` (`I-22`).
- `GATE-SR22-02-06`: Bilingual `docs/en/` & `docs/zh-CN/` parity and zero Stage-1 write conflict (`I-23`/`I-24`).
