---
document_metadata:
  steward: "Architecture Governance"
  domain: testing-acceptance
  role: index
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verification_note: "Canonical Layer-12 testing and acceptance authority index (DOC-TEST-000, Issue #3112 AC-1/AC-2/AC-3); awaiting Owner A and Owners B-I ratification."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Canonical
    canonical_scope: "Layer-12 testing and acceptance canonical root index and authority hierarchy (DOC-TEST-000)"
    canonical_scope_id: "testing-acceptance/layer-12-canonical-index"
    canonical_scope_keywords:
      - layer-12
      - testing-acceptance
      - canonical-root
      - verdict-state-machine
      - invariant-coverage
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: null
    en: "docs/en/12-testing-and-acceptance/README.md"
    zh-CN: "docs/zh-CN/12-testing-and-acceptance/README.md"
---

# Layer-12 Testing & Acceptance Canonical Authority Index

- Document ID: DOC-TEST-000
- Version: 1.0
- Related Issue: `#3112` (coordinated with `#2620`; pure-architecture convergence, `0 crates/**`)
- Coordinator: A — Principal Integration
- Contributors: Owners B/C/D/E/F/G/H/I, Architecture Governance, Testing/QA
- Authoritative root: `12-testing-and-acceptance/README.md` (registered in `NORMATIVE_ROOTS` and `00-governance/document-scope-registry.yaml`)
- English mirror: [Layer-12 Testing & Acceptance Canonical Authority Index](../docs/en/12-testing-and-acceptance/README.md)
- Chinese counterpart: [Layer-12 测试与验收权威根目录索引](../docs/zh-CN/12-testing-and-acceptance/README.md)
- Status: `Draft` / `TO_VALIDATE` (canonical Layer-12 root entry; does not claim any unclosed `RT` as `PROVEN` or any test as `PASS`)

## 1. Purpose & Elimination of Rootless Governance Fracture

`12-testing-and-acceptance/` is the sole canonical root for Layer-12 testing, conformance, fault-injection, and acceptance governance, registered in `scripts/bilingual_config.py` (`NORMATIVE_ROOTS`) and `00-governance/document-scope-registry.yaml`. Every mirror under `docs/en/12-testing-and-acceptance/` and `docs/zh-CN/12-testing-and-acceptance/` is strictly anchored to its root counterpart by exact 40-hex Git blob `Source revision` pointers, eliminating the historical `NO_AUTHORITATIVE_SOURCE` orphan state.

## 2. Consolidated Authority Hierarchy (Four Legacy Sources + Active Schemas)

The four previously scattered testing and acceptance sources—plus the active De-Rust (`#4131`) machine-verifiable verdict contracts—are unified under one explicit precedence hierarchy (historical records are preserved without deletion):

| Asset tier | Repository path | Authority role & boundary |
|---|---|---|
| **L12-0 Canonical Root Index** | [`12-testing-and-acceptance/README.md`](README.md) (`DOC-TEST-000`) + mirrors `docs/{en,zh-CN}/12-testing-and-acceptance/README.md` | Authoritative Layer-12 root entry point and precedence map (this document). |
| **L12-1 Conformance & Verdict Guide** | [`12-testing-and-acceptance/cross-module-conformance-guide.md`](cross-module-conformance-guide.md) (`DOC-TEST-001`) + mirrors | Authoritative Layer-12 root for the unified Three-Axis Verdict State Machine, `AV-01..AV-06` anti-vacuous redlines, `TC-01..TC-12` suites, critical fault-injection scenarios, and PASS evidence fields. |
| **L12-2 Bidirectional Invariant Matrix** | [`12-testing-and-acceptance/invariant-coverage-matrix.md`](invariant-coverage-matrix.md) (`DOC-TEST-002`) + mirrors | Authoritative Layer-12 root for per-invariant `I-01..I-24` ↔ `TC-01..TC-12` ↔ `RT-01..RT-20` bidirectional traceability and falsifiable pure-architecture closure criteria. |
| **L12-3 Governance ADR & Evidence Schemas** | [`13-engineering-decisions/layer-12-testing-and-acceptance-governance.en.md`](../13-engineering-decisions/layer-12-testing-and-acceptance-governance.en.md), [`00-governance/schemas/verification-evidence-envelope.schema.yaml`](../00-governance/schemas/verification-evidence-envelope.schema.yaml), [`13-engineering-decisions/core-invariants-formal-verification-and-dst-contract.md`](../13-engineering-decisions/core-invariants-formal-verification-and-dst-contract.md) | Engineering decision record, `in-toto`/`SLSA` + `DSSE-v1` evidence envelope schema, and dual-key `TLA+`/`Quint` + DST proof contract. |
| **L12-4 Live RT Evidence Ledger & Verdict v2** | [`13-engineering-decisions/rt-evidence-ledger.en.md`](../13-engineering-decisions/rt-evidence-ledger.en.md), `scripts/ci/rt_verdict_v2.py`, `scripts/ci/schemas/rt_verdict_v2.schema.json`, `scripts/ci/rt_gates_provenance.py` | Single authoritative source for live `RT-01..RT-20` verdicts, baseline SHAs, and fail-closed three-axis CI checks (replaces Rust-era `scripts/ci/rt_contract.json`, `scripts/ci/rt_gates.json`, and `scripts/ci/check_rt_gates.py` retired in `#4131` De-Rust). |
| **L12-5 Adversarial Scenario Catalogue** | [`docs/architecture-convergence/ARCH-CONVERGENCE-001-ADVERSARIAL-TEST-MATRIX.md`](../docs/architecture-convergence/ARCH-CONVERGENCE-001-ADVERSARIAL-TEST-MATRIX.md) | Cross-layer fault-injection and adversarial scenario catalog (`Draft` / `Unverified`) feeding `DOC-TEST-001` test design. |
| **L12-6 Historical Storage Acceptance Record** | [`00-governance/implementation-evidence/2026-11-26-a-i-storage-acceptance-matrix.md`](../00-governance/implementation-evidence/2026-11-26-a-i-storage-acceptance-matrix.md) | Historical storage acceptance work record (`work-record`); does not constitute normative approval or live runtime PASS evidence. |

## 3. Unified Verdict Model Summary

All Layer-12 assessments use the single Three-Axis Verdict State Machine defined normatively in `DOC-TEST-001` §1 and `13-engineering-decisions/layer-12-testing-and-acceptance-governance.en.md`:

- **Axis 1 (Design Readiness)**: `TO_VALIDATE` → `DESIGN_FROZEN` (requires domain Owner + Architecture Governance sign-off bound to an exact 40-hex `spec_commit_sha`).
- **Axis 2 (Execution & Evidence Integrity)**: `NOT_RUN` | `BLOCKED` | `FAIL` | `PASS` (fail-closed under `AV-01..AV-06`; zero-test exit-0, skipped tests, `UNKNOWN` SHA, or mock/production-boundary bypasses force `BLOCKED`).
- **Axis 3 (Proof Depth / Coverage)**: `UNVERIFIED` | `TESTED` (legacy ledger `PARTIAL`) | `DST_CHECKED` | `PROVEN` (`PROVEN` requires `Axis 1 == DESIGN_FROZEN` + `Axis 2 == PASS` + `evidence_freshness == FRESH` + dual-key formal & DST proof).

## 4. Non-Claims & Pure-Architecture Boundary

- This document is `Canonical` in `NORMATIVE_ROOTS` with `decision_status: Draft` and `verification_status: Unverified`, awaiting Owner A and Owners B–I ratification.
- Zero Rust code (`crates/**`), zero benchmark code (`benchmarks/**`), and zero CI workflow files (`.github/**`) are modified by this contract; no unclosed `RT` is claimed `PROVEN` and no test suite is claimed `PASS`.
