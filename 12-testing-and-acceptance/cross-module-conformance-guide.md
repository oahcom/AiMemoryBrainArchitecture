---
document_metadata:
  steward: "Architecture Governance"
  domain: testing-acceptance
  role: guide
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verification_note: "Canonical root source for DOC-TEST-001 under newly registered 12-testing-and-acceptance/ normative root (Issue #3112 AC-1); awaiting Owner A and Owners B-I ratification."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Canonical
    canonical_scope: "Layer-12 testing and acceptance conformance guide (DOC-TEST-001)"
    canonical_scope_id: "testing-acceptance/cross-module-conformance-guide"
    canonical_scope_keywords:
      - conformance
      - fault-injection
      - layer-12
      - test-evidence
      - rt-gates
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: null
    en: "docs/en/12-testing-and-acceptance/cross-module-conformance-guide.md"
    zh-CN: "docs/zh-CN/12-testing-and-acceptance/cross-module-conformance-guide.md"
---

# Cross-Module Conformance & Fault-Injection Guide

- Document ID: DOC-TEST-001
- Version: 1.2
- Coordinator: A — Principal Integration
- Contributors: B/C/D/E/F/G/H/I, Storage/Consistency, Testing/QA, Engineering
- Authoritative root: `12-testing-and-acceptance/cross-module-conformance-guide.md` (registered in `NORMATIVE_ROOTS` and `00-governance/document-scope-registry.yaml`)
- English mirror: [Cross-Module Conformance & Fault-Injection Guide](../docs/en/12-testing-and-acceptance/cross-module-conformance-guide.md)
- Chinese counterpart: [跨模块一致性与故障注入指南](../docs/zh-CN/12-testing-and-acceptance/cross-module-conformance-guide.md)
- Status: TO_VALIDATE test design; no test is claimed executed or passed

## 1. What counts as test evidence

### 1.1 Unified Three-Axis Verdict State Machine (Canonical Convergence)

To eliminate divergence across legacy `DOC-TEST-001`, `13-engineering-decisions/rt-evidence-ledger.{md,en.md}`, and `scripts/ci/schemas/rt_verdict_v2.schema.json`, every Layer-12 test suite and `RT-01..RT-20` gate MUST be evaluated across three orthogonal axes (fail-closed):

| Axis | Allowed states | Unique transition & fail-closed rules |
|---|---|---|
| **Axis 1: Design Readiness** | `TO_VALIDATE` → `DESIGN_FROZEN` | Orthogonal to Axis 2. `TO_VALIDATE` allows Axis 2 to record `PASS` for candidate runs, but MUST NEVER promote Axis 3 to `PROVEN`. Transition to `DESIGN_FROZEN` requires domain Owner + Architecture Governance sign-off bound to an exact 40-hex `spec_commit_sha`. |
| **Axis 2: Execution & Evidence Integrity** | `NOT_RUN` \| `BLOCKED` \| `FAIL` \| `PASS` | `NOT_RUN` applies strictly when target 40-hex `subject_commit_sha` has not been executed. `FAIL` requires a reproducible counterexample. `PASS` requires versioned test code/procedure, declared environment, deterministic fixture, expected & actual results, redacted logs/artifacts, reproducible rerun, and all anti-vacuous redlines `AV-01..AV-06`. Missing dependency/path, 0-test exit-0 (`AV-01`), skipped tests (`AV-02`), `UNKNOWN`/non-40-hex SHA (`AV-03`), 0-assertion or missing negative/reachability witnesses (`AV-04`), production-boundary mock bypass (`AV-05`), or stale `spec_commit_sha` (`AV-06`) MUST fail closed to `BLOCKED`. |
| **Axis 3: Proof Depth / Coverage** | `UNVERIFIED` \| `TESTED` \| `DST_CHECKED` \| `PROVEN` | Regular executable tests cap at `TESTED` (legacy ledger `PARTIAL`). Deterministic simulation testing alone caps at `DST_CHECKED`. Promotion to `PROVEN` is permitted ONLY when `Axis 1 == DESIGN_FROZEN` AND `Axis 2 == PASS` (`AV-01..AV-06` green) AND `evidence_freshness == FRESH` (`commit_sha == ledger_baseline_sha`) AND dual-key formal (`TLA+`/`Quint` zero counterexamples) + DST zero-violation evidence exist. |

### 1.2 Deterministic Legacy & Machine-Contract Mapping

| Legacy / Machine Source | Source State | Canonical Three-Axis / CI Gate Mapping |
|---|---|---|
| Legacy `DOC-TEST-001` v1.0 | `TO_VALIDATE` | Axis 1 `TO_VALIDATE` (retired from Axis 2 execution states) |
| Legacy `DOC-TEST-001` v1.0 | `NOT_RUN` / `BLOCKED` / `FAIL` / `PASS` | Axis 2 `NOT_RUN` / `BLOCKED` / `FAIL` / `PASS` (subject to `AV-01..AV-06`) |
| `rt-evidence-ledger.md` | `UNVERIFIED` / `PARTIAL` / `PROVEN` | Axis 3 `UNVERIFIED` / `TESTED` / `PROVEN` |
| `rt_verdict_v2.schema.json` | `claim_status` (`VERIFIED`/`UNVERIFIED`/`FALSIFIED`) + `evidence_freshness` (`FRESH`/`STALE`) | Drives fail-closed `gate_action` (`PASS`/`BLOCK_RELEASE`/`FAIL`) and `exit_code` (`0`/`1`/`2`, matching `rt_verdict_v2.py`); see deterministic matrix below |

The table below defines the normative 1:1 deterministic state mapping across `rt_verdict_v2.schema.json`, `00-governance/schemas/verification-evidence-envelope.schema.yaml` (`axis_verdicts`, `anti_vacuous_checks`, `redaction_verified`), and the Three-Axis Verdict State Machine:

| `rt_verdict_v2` (`claim_status` + `evidence_freshness`) | `gate_action` / `exit_code` | Axis 1 (`Design Readiness` / `axis_1_spec_readiness`) | Axis 2 (`Execution & Evidence Integrity` / `axis_2_execution_integrity`) | Axis 3 (`Proof Depth` / `axis_3_proof_depth`) & `PROVEN` Promotion Gate |
|---|---|---|---|---|
| `FALSIFIED` + `FRESH` or `STALE` | `FAIL` / `1` | Orthogonal (`TO_VALIDATE` or `DESIGN_FROZEN`) | `FAIL` (reproducible counterexample) | `UNVERIFIED` (or capped below `PROVEN`; falsified claims forbid promotion) |
| `UNVERIFIED` + `FRESH` (`unexpected_unverified > 0`) | `FAIL` / `1` | Orthogonal | `BLOCKED` (unexpected unverified gate) | `UNVERIFIED` (forbids `PROVEN`) |
| `UNVERIFIED` + `FRESH` (`unexpected_unverified == 0`) | `BLOCK_RELEASE` / `2` | Orthogonal | `NOT_RUN` (if `subject_commit_sha` never ran) or `BLOCKED` (if any `AV-01..AV-06` fails, empty/incomplete gates, or missing deps) | `UNVERIFIED` (or `TESTED`/`DST_CHECKED` for partial valid subsets; forbids `PROVEN`) |
| `VERIFIED` + `STALE` (or `AV-06_spec_commit_sha_fresh == false`) | `BLOCK_RELEASE` / `2` | Orthogonal | `BLOCKED` (fail-closed per `AV-06` staleness rule) | Downgraded to `UNVERIFIED` (forbids `PROVEN`) |
| `VERIFIED` + `FRESH` (all 20 gates `PASS`, `AV-01..AV-06 == true`, `redaction_verified == true`) | `PASS` / `0` | `TO_VALIDATE` | `PASS` | Capped at `TESTED` (regular tests) or `DST_CHECKED` (DST alone); `TO_VALIDATE` MUST NEVER promote to `PROVEN` |
| `VERIFIED` + `FRESH` (all 20 gates `PASS`, `AV-01..AV-06 == true`, `redaction_verified == true`) | `PASS` / `0` | `DESIGN_FROZEN` (Owner + Arch Gov sign-off bound to 40-hex `spec_commit_sha`) | `PASS` | `TESTED` / `DST_CHECKED`; promotes to **`PROVEN`** ONLY when BOTH zero-counterexample `TLA+`/`Quint` formal proof AND zero-violation DST evidence (`dst_provenance`) exist |

Cross-references: [`12-testing-and-acceptance/README.md`](README.md) (`DOC-TEST-000`), [`12-testing-and-acceptance/invariant-coverage-matrix.md`](invariant-coverage-matrix.md) (`DOC-TEST-002`), and `13-engineering-decisions/layer-12-testing-and-acceptance-governance.en.md`.

Static document consistency is not runtime conformance. A test plan does not prove a test passed. A documented architecture or transaction boundary does not establish that the runtime implements that boundary.

Every evidence record must include test ID/version, contract revision/commit, code/procedure revision, environment and dependency versions, deterministic fixture/seed, exact command, expected result, actual result, logs/traces/artifact reference, timestamp, reviewer, verification_kind where applicable, and rerun result. Secrets and forgotten payloads must be redacted.

For RT-01 through RT-20, PASS requires independently reviewable execution evidence. The default executable-test evidence includes the actual test output containing `test result: ok.` and its associated command, revision, environment, and artifact reference. Where a test uses a different verification method, the evidence must satisfy its declared `verification_kind` and include the equivalent reproducible result and artifacts. A planned test, source-code inspection, document consistency check, or unverified assertion is not PASS.

## 2. Test suites and owners

| Suite | Accountable owner | Required collaborators |
|---|---|---|
| TC-01 Domain identity and references | B | D/E/F/G |
| TC-02 Scope/identity/permission | I | B/C/D/E/F/G/H |
| TC-03 Event Accepted/idempotency | E | C/H/I/Storage |
| TC-04 Canonical commit/revision/lifecycle | D | B/E/Storage |
| TC-05 Typed cursors/watermarks | D issues CanonicalCommitCursor and ForgetFence; E handles ingress/publication; G handles Context; A coordinates | D/E/F/G/Storage |
| TC-06 Forget/anti-resurrection | I | D/E/F/G/H/Storage |
| TC-07 Retrieval freshness/cache | F | D/E/I/G |
| TC-08 Context CAS/reconciliation/delivery | G | D/F/H/C/I |
| TC-09 Applied final-request attestation | H | C/G/I |
| TC-10 Provenance/lifecycle/temporal | B | D/E/F/I |
| TC-11 Adapter/security prompt boundary | C | H/I/Agent runtime |
| TC-12 Workload/performance | Engineering | D/E/F/G/Storage |

A suite remains BLOCKED if its required contract or implementation is absent. That is a dependency status, not a negative quality verdict on an unavailable component.

## 3. Critical scenarios

### Domain and identity
- Immutable version references continue to resolve after a newer version commits.
- Cross-Scope references are rejected without explicit sharing authorization.
- Fact/Claim identity tests remain BLOCKED until the ADR is approved.
- Entity merge/split preserves old references and explicit mappings.
- Authenticated transport identity takes precedence over any payload-supplied identity; mismatches are rejected.

### Ingestion and compilation
- No Accepted receipt before Event and recoverable compile intent are durable.
- Duplicate delivery is idempotent; same key with different payload digest is a conflict.
- Worker crash, lease expiry, retry, DLQ, and replay do not duplicate canonical effects.
- Model outage does not lose accepted Events.

### Cursors, Forget, and anti-resurrection
- Typed cursors cannot be compared or coerced across namespaces.
- D is the sole issuer of CanonicalCommitCursor and ForgetFence. Other modules consume these authoritative values and do not independently issue replacements.
- Watermark advances only a contiguous accounted-for prefix. An index watermark is derived progress and is distinct from CanonicalCommitCursor and ForgetFenceGeneration.
- Forget Fence installation, producer admission, dependency registration, and final publication share one authoritative linearization boundary.
- Crash at each linearization boundary does not expose a forgotten derivative.
- Index rebuild and cache refill cannot resurrect suppressed content.
- Backup restore applies Forget fences before restored data is queryable.

### Context and Adapter
- Concurrent Context edits use one authoritative version sequence.
- Stale ChangeSet is rejected or reconciled.
- Delivery/Applied states cannot be conflated.
- Tier 1 Applied binds to the final request actually submitted.
- Offline reconnect reconciles current ContextVersion, PermissionEpoch, and ForgetFenceGeneration.
- Prompt-injection payload remains data inside the managed region.

### Security and operations
- Cross-user/Agent/environment query returns no protected content, count, or existence leak.
- Revoked permission blocks queued/leased work at execution.
- Unknown/unsupported Forget targets are not counted as successful without an approved exception.
- Performance results declare hardware, corpus, concurrency, and percentile method.

The SQLite write contract uses one authoritative `SqliteUnitOfWork`. It acquires the write transaction with `BEGIN IMMEDIATE`, exposes the active transaction as `&mut ActiveWriteTx`, and permits commit only to the holder of that active transaction. Independent module-level transactions must not split a correctness-critical state transition across separate commit boundaries.

Canonical Memory and D-issued cursor/fence state remain authoritative. Indexes and caches are derived data and cannot override canonical state or weaken Forget suppression.

## 4. Evidence standard for PASS

A PASS requires:
1. Exact contract revision and owner approvals.
2. Executable test or reproducible manual procedure.
3. Declared environment and deterministic fixtures.
4. Expected and actual result.
5. Logs/traces/artifacts with sensitive data redacted.
6. Reviewer and repeatable rerun evidence.

For RT-01 through RT-20, the evidence record must additionally identify the applicable `verification_kind` and provide the corresponding actual execution result. For executable tests, preserve the actual `test result: ok.` output rather than reporting only an exit code or a green summary. For other verification kinds, preserve their declared equivalent evidence.

A design review, document diff, or green static lint is not sufficient for concurrency, crash recovery, security, or performance claims. Matching English and Chinese documents is documentation conformance, not runtime conformance.

## 5. Execution order

1. Resolve blocking domain/identity contracts.
2. Implement the single SqliteUnitOfWork transaction boundary, durable acceptance, canonical commit, D-issued cursors and Forget fences, and shared producer/Forget linearization.
3. Integrate indexes, caches, Context and Adapter proof while keeping indexes and caches derived.
4. Run security and anti-resurrection fault suites.
5. Run representative performance/resource benchmarks after correctness-critical behavior stabilizes.

## 6. Layer-12 consolidated authority index

With `12-testing-and-acceptance/` registered in `NORMATIVE_ROOTS` and `00-governance/document-scope-registry.yaml`, the previously scattered testing and acceptance assets are consolidated under one explicit precedence hierarchy (historical records are preserved without deletion):

| Asset tier | Repository path | Authority role & boundary |
|---|---|---|
| **L12-0 Canonical Root Index (Root)** | `12-testing-and-acceptance/README.md` (`DOC-TEST-000`) + mirrors `docs/{en,zh-CN}/12-testing-and-acceptance/README.md` | Authoritative Layer-12 root entry point unifying all Layer-12 testing and acceptance assets. |
| **L12-A Conformance Guide (Root)** | `12-testing-and-acceptance/cross-module-conformance-guide.md` (`DOC-TEST-001`) + mirrors `docs/{en,zh-CN}/12-testing-and-acceptance/cross-module-conformance-guide.md` | Authoritative Layer-12 root for the unified Three-Axis Verdict State Machine, `AV-01..AV-06` redlines, `TC-01..TC-12` suites, critical fault-injection scenarios, and PASS evidence fields (this document). |
| **L12-B Bidirectional Invariant Matrix (Root)** | `12-testing-and-acceptance/invariant-coverage-matrix.md` (`DOC-TEST-002`) + mirrors `docs/{en,zh-CN}/12-testing-and-acceptance/invariant-coverage-matrix.md` | Authoritative Layer-12 root for `I-01..I-24` ↔ `TC-01..TC-12` ↔ `RT-01..RT-20` bidirectional traceability and falsifiable pure-architecture closure criteria. |
| **L12-C Governance & Verdict State Machine** | `13-engineering-decisions/layer-12-testing-and-acceptance-governance.{md,en.md}`, `00-governance/schemas/verification-evidence-envelope.schema.yaml` | Engineering decision record and `in-toto`/`SLSA` + `DSSE-v1` evidence envelope schema for the three-axis verdict state machine and `AV-01..AV-06`. |
| **L12-D Live RT Evidence Ledger & Verdict v2** | `13-engineering-decisions/rt-evidence-ledger.{md,en.md}`, `scripts/ci/rt_verdict_v2.py`, `scripts/ci/schemas/rt_verdict_v2.schema.json`, `scripts/ci/rt_gates_provenance.py` | Single authoritative source for live `RT-01..RT-20` verdicts, baseline SHAs, and fail-closed three-axis CI checks (replaces Rust-era `scripts/ci/rt_contract.json` and `scripts/ci/rt_gates.json` retired in `#4131` De-Rust). |
| **L12-E Adversarial Scenario Catalogue** | `docs/architecture-convergence/ARCH-CONVERGENCE-001-ADVERSARIAL-TEST-MATRIX.md` | Cross-layer fault-injection and adversarial scenario catalog (`Draft` / `Unverified`) feeding `DOC-TEST-001` test design. |
| **L12-F Historical Storage Acceptance Record** | `00-governance/implementation-evidence/2026-11-26-a-i-storage-acceptance-matrix.md` | Historical storage acceptance work record (`work-record`); does not constitute normative approval or live runtime PASS evidence. |

See [`12-testing-and-acceptance/invariant-coverage-matrix.md`](invariant-coverage-matrix.md) (`DOC-TEST-002`) and [`docs/architecture-convergence/ARCH-CONVERGENCE-001-ADVERSARIAL-TEST-MATRIX.md`](../docs/architecture-convergence/ARCH-CONVERGENCE-001-ADVERSARIAL-TEST-MATRIX.md) for the bidirectional invariant traceability matrix and adversarial fault-injection scenarios.
