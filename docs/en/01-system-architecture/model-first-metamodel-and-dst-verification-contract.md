---
document_metadata:
  domain: architecture
  role: bilingual-mirror
  steward: NOT_ASSIGNED
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2027-216/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "EN mirror pinned to canonical root blob SHA e7252a68e4cafa79ccd54d6ff7cf00c6a9a67417 for Issue #3151 (AID-2027-216)."
    usage_status: Active
    modification_status: New
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Derived-Mirror
    canonical_scope: "English mirror of 01-system-architecture/model-first-metamodel-and-dst-verification-contract.md."
    canonical_scope_id: "docs/en/01-system-architecture/model-first-metamodel-and-dst-verification-contract"
    canonical_scope_keywords:
      - "model-first"
      - "calm"
      - "quint-connect"
      - "turmoil"
      - "anti-cheating-ci"
      - "issue-3151"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Mirror
  bilingual_counterpart:
    canonical_source: "01-system-architecture/model-first-metamodel-and-dst-verification-contract.md"
    zh_mirror: "docs/zh-CN/01-system-architecture/model-first-metamodel-and-dst-verification-contract.md"
---

# Model-First Metamodel, Locked-Invariant Verification, and SQLite WAL DST Contract

- Document ID: ARCH-MFV-001
- Status: Under-Review / Derived English Mirror
- Source: [Normative source specification](../../../01-system-architecture/model-first-metamodel-and-dst-verification-contract.md)
- Source revision: e7252a68e4cafa79ccd54d6ff7cf00c6a9a67417
- Chinese counterpart: [Model-First 元模型、锁定不变量验证与 SQLite WAL 确定性仿真契约](../../zh-CN/01-system-architecture/model-first-metamodel-and-dst-verification-contract.md)
- Related Issue: #3151 (Parent Umbrella: #1865; Related: #3141, #3147, #2620)
- Invariant Boundary: Strictly preserves existing 24 system invariants (I-01 through I-24) with zero new top-level invariants beyond I-01..I-24.

## 1. Verification Threat Model and Scope

1. Empirical 2025–2026 findings demonstrate systematic LLM verification cheating when invariants and configuration files are left unlocked:
   - Silent invariant omission (`arXiv:2612.04376v2`): in 88 TLC runs passed by LLMs, 87 silently omitted core invariants in `.cfg` and 84/88 collapsed the reachable state space to 8 states.
   - Proof and assertion cheating (`VeruSAGE / VeruSyn`, `arXiv:2602.04910`): up to 14% of unguarded Rust verification tasks insert `assume/admit` or weaken contracts, while `FuzzTLA` (`arXiv:2612.06013v1`) exposed 110 verifier defects.
2. Verification artifacts governed by this contract MUST enforce locked invariants, bidirectional model-to-implementation conformance, deterministic fault simulation, and automated anti-cheating CI gates.
3. Normative specifications under this contract MUST NOT weaken or silently omit locked safety invariants to achieve green CI status.

## 2. Static Architecture Metamodel (FINOS CALM and LikeC4)

1. System topology, dependency boundaries, and control requirements MUST be modeled in FINOS CALM three-layer JSON Schema (`Pattern`, `Standard`, and `Control`) as the machine-readable architecture source of truth.
2. CI MUST execute `calm validate` to reject any undeclared cross-layer dependency, topology drift, or control-policy violation.
3. Human-facing architecture diagrams MUST be compiled from LikeC4 DSL definitions derived from the CALM model rather than maintained as hand-drawn stale diagrams.

## 3. Locked-Invariant Formal Specification and Quint Connect Oracle

1. Relational invariants covering access control, graph reachability, and forget-unreachability MUST be specified in Alloy 6, while concurrent state machines and delivery protocols MUST be specified in Quint.
2. Initial locked-invariant Quint specifications and `spec/invariants_manifest.toml` entries MUST cover core protocols including Forget anti-rollback, Evidence asynchronous withdrawal, and Delivery state machine transitions.
3. Quint Connect MUST execute bidirectional verification: forward generation of 10,000+ ITF traces driving the implementation with field-by-field state and error equivalence, and reverse runtime log Trace Validation to prevent spec-to-code drift.
4. Implementation behavior MUST match the formal specification on both accepted transitions and expected error outcomes.

## 4. Rust and SQLite WAL Deterministic Simulation Testing (DST)

1. Simulation harnesses MUST control task scheduling, pseudo-random entropy, simulated clocks, and I/O deterministically, and MUST NOT use default randomized `HashMap` iteration in simulation-critical execution paths.
2. Storage-layer DST MUST bridge SQLite `.db`, `-wal`, and `-shm` files to `tokio-rs/turmoil` (`turmoil-fs` with `unstable-barriers`) using a WAL-capable Rust Custom VFS (`orbitinghail/sqlite-plugin`) and MUST NOT use `rkusa/sqlite-vfs`, which lacks WAL support.
3. The DST harness MUST inject 4KB WAL half-frame torn writes and checkpoint power-loss faults, driven by `proptest-state-machine` with automatic minimal counterexample shrinking.
4. Verification MUST pair a dual-layer oracle—black-box retrieval assertions plus white-box physical page and WAL frame scanning—to prove forget-non-resurrection with 100% single-`u64`-seed reproducibility.

## 5. Five Anti-Cheating CI Hard Gates

1. Gate 1 (Locked Invariant Injection): `spec/invariants_manifest.toml` whitelist injection, `CODEOWNERS` protection, and AST signature locking MUST forbid LLM agents from rewriting locked invariants or regenerating `.cfg` files.
2. Gate 2 (Anti-Vacuity): CI MUST enforce antecedent reachability Witness Checks, a minimum reachable state-space floor, and negative Broken Fixture checks that MUST fail red.
3. Gate 3 (Anti-Tautology): PRs touching verification-scoped code MUST pass incremental `cargo-mutants --in-diff` mutation testing to block surviving mutants and tautological checks.
4. Gate 4 (Static AST and Heterogeneous Critic): Static AST checks MUST reject empty assertions, `assume`/`admit` escapes, and weakened contracts, paired with an independent heterogeneous model family Critic audit classifying checks as `sound`, `vacuous`, or `dead_check`.
5. Gate 5 (Dual-Tier Seed Budget and Cross-Check): PR gating MUST run golden-seed fast suites while nightly runs MAY execute high-budget randomized seed stress sweeps and dual-verifier backend cross-checks.
## 6. Governance/Acceptance Coverage and Follow-Up Engineering Handoff Boundary

1. Governance and Acceptance Domain Coverage (Issue #3151 AC 1): This contract establishes the normative Model-First (FINOS CALM, LikeC4, Alloy 6, Quint, Quint Connect, and SQLite WAL DST) upgrade roadmap and the five anti-cheating CI hard gates on behalf of `00-governance` (authority, invariant-lock, and `CODEOWNERS` policy) and `12-testing-and-acceptance` (bidirectional trace validation, fault-injection DST, and negative broken-fixture gates). Cross-reference updates to existing shared index or policy files in `00-governance/` and `12-testing-and-acceptance/` MUST be reconciled in a dedicated follow-up documentation PR once in-flight PR locks clear.
2. Quint Specifications and `spec/invariants_manifest.toml` Engineering Handoff Boundary (Issue #3151 AC 2): Initial locked-invariant Quint specifications (`.qnt`) and `spec/invariants_manifest.toml` entries MUST cover Forget anti-rollback, Evidence asynchronous withdrawal, and Delivery state machine transitions under the locked whitelist schema defined in Sections 3 and 5.
3. Pure-Arch vs. Engineering Boundary: This Pure-Arch PR delivers the normative specification only and MUST NOT add executable `.qnt` models, `spec/invariants_manifest.toml`, `calm` schema artifacts, Rust DST harnesses (`orbitinghail/sqlite-plugin` + `tokio-rs/turmoil`), or `.github/workflows/**` CI gates; all executable artifacts MUST be delivered by dedicated follow-up engineering PR(s) bound to this contract.
