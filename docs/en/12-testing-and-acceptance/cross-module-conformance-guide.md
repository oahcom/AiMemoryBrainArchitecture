---
document_metadata:
  steward: "A — Principal Integration"
  domain: testing-acceptance
  role: guide
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verification_note: "Pinned to 13-engineering-decisions/layer-12-conformance-and-rt-traceability-convergence.md blob 0bca6b9d9d935734f4506f797cd6375e53abd03c (#3112)."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "NO_AUTHORITATIVE_SOURCE"
    source_absence_reason: "No 1:1 root-level copy exists: published as the docs/en and docs/zh-CN mirror pair; Layer-12 convergence root is 13-engineering-decisions/layer-12-conformance-and-rt-traceability-convergence.md."
    en: null
    zh-CN: "docs/zh-CN/12-testing-and-acceptance/cross-module-conformance-guide.md"
---




# Cross-Module Conformance & Fault-Injection Guide

- Document ID: DOC-TEST-001
- Version: 1.0
- Coordinator: A — Principal Integration
- Contributors: B/C/D/E/F/G/H/I, Storage/Consistency, Testing/QA, Engineering
- Source: [Layer-12 Conformance Root](../../../13-engineering-decisions/layer-12-conformance-and-rt-traceability-convergence.md)
- Source revision: 0bca6b9d9d935734f4506f797cd6375e53abd03c
- Chinese counterpart: [跨模块一致性与故障注入指南](../../zh-CN/12-testing-and-acceptance/cross-module-conformance-guide.md)
- Status: TO_VALIDATE test design; no test is claimed executed or passed

## 1. What counts as test evidence

Allowed result states:
- NOT_RUN — no execution evidence.
- BLOCKED — cannot execute because an implementation/dependency is absent.
- FAIL — reproducible counterexample.
- PASS — only with versioned test code/procedure, declared environment, deterministic fixture, expected and actual results, logs/artifact reference, and reproducible rerun.
- TO_VALIDATE — candidate test design or contract awaiting review.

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

See the [A owner branch conformance plan](https://github.com/oahcom/AiMemoryBrainArchitecture/blob/session-a-integration-2026-11-16/reviews/integration/cross-module-conformance-plan.md) for the detailed test catalogue.
## 6. Layer-12 Convergence & RT-01..RT-20 Traceability (`#3112`)

- **Governed convergence index**: `13-engineering-decisions/layer-12-conformance-and-rt-traceability-convergence.en.md` (source revision `f2ed0f5dd5e217a38d4ba360ed25b0677721e368`).
- **Unified verdict crosswalk**: `TO_VALIDATE` / `NOT_RUN` -> `UNVERIFIED`; `PASS` (partial) / `BLOCKED` -> `PARTIAL`; `PASS` (full invariant closure) -> `PROVEN` (`coverage_complete: true` in `scripts/ci/rt_contract.json`).
- **Four-source acceptance index**: Unifies this guide (`DOC-TEST-001`), `13-engineering-decisions/rt-evidence-ledger.en.md`, `00-governance/implementation-evidence/2026-11-26-a-i-storage-acceptance-matrix.md`, and `docs/architecture-convergence/ARCH-CONVERGENCE-001-ADVERSARIAL-TEST-MATRIX.md`.
