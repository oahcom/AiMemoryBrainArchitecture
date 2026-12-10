---
document_metadata:
  domain: architecture
  role: design-specification
  steward: "Owner A (Primary, System Architecture/Release Governance); Owner C/D/E/F/G/H/I (Cross-Domain Co-Review)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2027-461/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Stage 1 candidate architecture contract for Issue #3766 (CM19-06); Owner adjudication and runtime verification pending (Root blob 94c37892af81eca99e2b98d5522e4b7f94de26c2)."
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
    canonical_scope: "cross-component-failure-isolation-telemetry-push-pull-and-boundary-conformance-contract"
    canonical_scope_id: "architecture/cross-component-failure-isolation-telemetry-push-pull-and-boundary-conformance-contract"
    canonical_scope_keywords:
      - "cm19-06"
      - "failure-isolation"
      - "push-first"
      - "a-dev-01"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "01-system-architecture/cross-component-failure-isolation-telemetry-push-pull-and-boundary-conformance-contract.md"
    zh-CN: "docs/zh-CN/01-system-architecture/cross-component-failure-isolation-telemetry-push-pull-and-boundary-conformance-contract.md"
---

# Cross-Component 7-Axis Failure Isolation, Push-First/Bounded-Pull Telemetry, and A-DEV-01 Boundary Conformance Contract

- Source: [Normative source specification](../../../01-system-architecture/cross-component-failure-isolation-telemetry-push-pull-and-boundary-conformance-contract.md)
- Source revision: 94c37892af81eca99e2b98d5522e4b7f94de26c2
- Owner: Owner A (Primary, System Architecture/Release Governance); Owner C/D/E/F/G/H/I (Cross-Domain Co-Review)
- Status: **CANDIDATE (Stage 1 Architecture Contract)** — Tracks Issue `#3766` (`CM19-06`); invariants `I-01`, `I-03`, `I-06`, `I-07`, `I-10`, `I-12`, `I-13`, `I-15`, `I-16`, `I-17`, `I-18`, `I-22`, `I-23`, `I-24`.
- Baseline anchors: `01-system-architecture/system-boundaries.md`, `01-system-architecture/system-overview.md`, `01-system-architecture/component-interactions.md`.

## 1. Scope, Non-Overlap Boundary, and Baseline Anchors

This Stage 1 pure-architecture contract closes the `CM19-06` normative gaps for Issue `#3766` on baseline `origin/release/2026-12-10 @ acf223d17` (invariants `I-01`, `I-03`, `I-06`, `I-07`, `I-10`, `I-12`, `I-13`, `I-15`, `I-16`, `I-17`, `I-18`, `I-22`, `I-23`, `I-24`). It strictly preserves the 24 canonical invariants (`I-01`–`I-24`) and does not modify runtime code (`rust-impl-out-of-scope`) or contested upstream files touched by concurrent open PRs.

- **Non-overlap boundary**: Does not duplicate CM16-05 (#3494 proactive pre-activation/DF-06), CM16-06 (#3495 workload corpus & ablation), or CM18-06 (#3661 attention cost & SLO tiering). Focuses exclusively on formalizing `system-boundaries.md §6` Push-First + bounded Pull/Heartbeat telemetry liveness, `§9` 7-axis failure isolation & non-fabrication matrix, and `§10` + `A-DEV-01` declarative boundary acceptance conformance vectors.

### 1.1 Exact Baseline Gap Anchors

- `01-system-architecture/system-boundaries.md` §6 L180–L187 & `SB-03` L232 (`CANDIDATE` Push-First + bounded Pull lacks allowlist, rate/heartbeat limits, and anti-introspection denylist), §9 L204–L212 (7-axis failure isolation has natural-language entries only), §10 L214–L224 (9 boundary acceptance criteria lack declarative test vectors).
- `01-system-architecture/system-overview.md` §12 L191–L199 & §14 L216 (`A-DEV-01` `NOT ESTABLISHED`) + `01-system-architecture/component-interactions.md` §4.1–§4.9 L151–L213 & §7 L245–L252 (local failure behaviors and 7-axis external failures lack unified error codes and non-fabrication constraints).

## 2. Production Failure Modes Prevented

1. **FM-01 (Unbounded Pull degrading into private Agent/CoT introspection)**: Absence of field allowlist and rate limits leads to high-frequency pulling of hidden reasoning chains/heap memory and promoting prospective `plan`/`intent` to facts (violates `I-03`/`I-06`/`I-13`).
2. **FM-02 (LLM/Compiler failure blocking synchronous Event persistence)**: Ingress gateway synchronously waits on model extraction, exhausting thread pools and dropping/rejecting persistent events (violates `§9 L206–L207`).
3. **FM-03 (Brain fabricating fresh environment state on Environment Adapter failure)**: Failure to expose `ENVIRONMENT_OBSERVATION_STALE` on disconnect, optimistically fabricating current world state from expired snapshots or `pending_actions` (violates `I-06`/`I-15`).
4. **FM-04 (Skill Library failure cascading to Canonical Memory / Retrieval)**: Memory read path strongly depends synchronously on skill-library resolution, dragging down global memory service on skill-library outage (violates `§3.4`/`§9 L211`/`I-01`/`I-03`).

## 3. Normative Field-Level Contracts

### 3.1 `BoundedTelemetryPushPullLivenessContract` (Closes `§6` and `SB-03`)

Primary channel MUST be `push_first`; secondary `bounded_pull_and_heartbeat` MUST be restricted to `liveness_probe`, `sequence_gap_reconciliation`, and `reconnect_applied_version_sync`. Rate, burst, backoff, heartbeat interval/timeout, and max payload bytes are marked `[TO_VALIDATE]` (`I-22`).

Strict `allowed_pull_fields[]` allowlist + `forbidden_introspection_fields[]` denylist MUST be enforced (explicitly forbidding `hidden_chain_of_thought`, `raw_reasoning_tokens`, `private_agent_heap`, `raw_model_kv_cache`, `secret_credentials_or_tokens`); hitting a forbidden field MUST immediately fail closed (`ERR_CM19_06_INTROSPECTION_FORBIDDEN`).

Monotonic `stream_seq` MUST be enforced: out-of-order stale packets MUST be marked `OUT_OF_ORDER_IGNORED` without overwriting newer state, gaps marked `GAP_INCOMPLETE`, and timeouts marked `HEARTBEAT_STALE` / `ENVIRONMENT_OBSERVATION_STALE`.

### 3.2 `SevenAxisFailureIsolationMatrixContract` (Closes `§9` and `component-interactions.md §4`)

Structured coverage of all 7 axes (`AXIS-01-LLM`, `AXIS-02-COMPILER`, `AXIS-03-INDEX-CACHE`, `AXIS-04-AGENT-ADAPTER`, `AXIS-05-ENV-ADAPTER`, `AXIS-06-SKILL-LIBRARY`, `AXIS-07-GOVERNANCE`) MUST define primary/co-owners, `allowed_degradation`, `forbidden_cascade`, `non_fabrication_invariant`, and `fail_closed_mandatory`.

`AXIS-07-GOVERNANCE` MUST enforce `fail_closed_mandatory: true` and `allowed_degradation: []`; `AXIS-03` lagging behind `ForgetFence`/`PermissionEpoch` and `AXIS-05` with `live_freshness_required=true` MUST also fail closed.

### 3.3 `BoundaryAcceptanceAndADEV01ConformanceContract` (Closes `§10` 9 Criteria and Normative `A-DEV-01`)

Declarative positive/negative conformance vector inventory `BA-01..BA-09` MUST cover `system-boundaries.md §10 #1–#9` 1-to-1 (direct Canonical write denial, prospective non-promotion, `I-12` data non-escalation, multi-environment isolation, Context edit non-Canonical mutation, `Applied` explicit ACK requirement, Skill non-executable boundary, Governance fail-closed, LLM/Compiler outage non-blocking Event persistence).

Closes the architectural specification-layer responsibility matrix for `A-DEV-01` (physical crate symbol mapping remains tracked by `A-OPEN-01` during implementation).

## 4. Fail-Closed Error Codes and Falsifiable Acceptance Gates

- **Canonical error codes**: `ERR_CM19_06_INTROSPECTION_FORBIDDEN`, `ERR_CM19_06_PULL_RATE_LIMIT_EXCEEDED`, `ERR_CM19_06_ENV_STATE_STALE`, `ERR_CM19_06_DIRECT_CANONICAL_WRITE_DENIED`, `ERR_CM19_06_PROSPECTIVE_PROMOTION_DENIED`, `ERR_CM19_06_UNTRUSTED_DATA_ELEVATION`, `ERR_CM19_06_ENV_ISOLATION_VIOLATION`, `ERR_CM19_06_GOVERNANCE_FAIL_CLOSED`

1. **`GATE-CM19-06-01`**: Requesting any denylisted/non-allowlisted introspection field or exceeding max_pull_rate_per_min on Pull interface 100% triggers fail-closed denial and audit log.
2. **`GATE-CM19-06-02`**: When LLM and Memory Compiler dependencies are chaos-severed, synchronous Event Ingress persistence acceptance remains 100% unblocked with zero loss of accepted events.
3. **`GATE-CM19-06-03`**: When Environment Adapter is chaos-severed past heartbeat_timeout_ms, 100% exposes ENVIRONMENT_OBSERVATION_STALE with zero fabricated fresh state; live_freshness_required=true 100% returns ERR_CM19_06_ENV_STATE_STALE.
4. **`GATE-CM19-06-04`**: When Skill Library is severed, Canonical Read/Write and Retrieval remain 100% available with zero auto skill execution; when Governance is severed, all protected R/W/mutations 100% fail closed.
5. **`GATE-CM19-06-05`**: All 9 boundary acceptance positive/negative vector sets BA-01..BA-09 100% pass with zero deviation from authoritative Owners A–I mapping.
6. **`GATE-CM19-06-06`**: Stage 1 spec & docs/{en,zh-CN}/ mirrors satisfy I-23/I-24; all rate/heartbeat thresholds marked [TO_VALIDATE] per I-22.

## 5. External Authoritative References

- [Michael Nygard, Release It! 2nd Ed.](https://pragprog.com/titles/mnee2/release-it-second-edition/)
- [Circuit Breaker — Martin Fowler](https://martinfowler.com/bliki/CircuitBreaker.html)
- [AWS Builders' Library: Avoiding fallback in distributed systems](https://builder.aws.com/content/3EuS9Sakq7L3VLQIF3qzfMfke1Y/avoiding-fallback-in-distributed-systems)
- [AWS Builders' Library: Static stability using Availability Zones](https://builder.aws.com/content/3K9SiqiJ369TGkkGzqPM95BuYWI/static-stability-using-availability-zones)
- [Google SRE Ch. 22: Addressing Cascading Failures](https://sre.google/sre-book/addressing-cascading-failures/)
- [OpenTelemetry Collector Architecture](https://opentelemetry.io/docs/collector/architecture/)
