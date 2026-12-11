---
document_metadata:
  domain: agent-integration
  role: design-specification
  steward: NOT_ASSIGNED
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
        - "14-ai-development/work-items/AID-2027-1068/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-11"
      last_verification_note: "English mirror of 07-agent-integration/telemetry-to-event-compilation-mapping-contract.md (blob 59d4a0ae46d87d025a1b332bcade7bb6f7e81499); Owner acceptance pending."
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
    canonical_scope: "Deterministic semantic mapping from C telemetry signals to B Event classifications and E compilation candidates (Issue #1185)"
    canonical_scope_id: "agent-integration/telemetry-to-event-compilation-mapping-contract"
    canonical_scope_keywords:
      - telemetry-mapping
      - event-classification
      - compilation-contract
      - epistemic-boundary
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "07-agent-integration/telemetry-to-event-compilation-mapping-contract.md"
    en: null
    zh-CN: "docs/zh-CN/07-agent-integration/telemetry-to-event-compilation-mapping-contract.md"
---

# C Telemetry to B Event and E Compilation Semantic Mapping Contract

> **Source**: `07-agent-integration/telemetry-to-event-compilation-mapping-contract.md`
> **Source revision**: `59d4a0ae46d87d025a1b332bcade7bb6f7e81499`

- **Issue**: #1185 (Stage 1 pure-architecture cross-domain semantic closure; does not authorize Stage 2 implementation or schema DDL)
- **Owners**: C (telemetry envelope), B (Event/Claim epistemic authority), E (deterministic compilation & `Inferred` semantics), H (wire schema), I (trust/authorization)

## 1. Authority Boundary & Core Invariants

1. Every C telemetry signal type in `07-agent-integration/telemetry-model.md` §5 (§5.1–§5.10) MUST map deterministically to exactly one B Event classification or an explicit non-persistent disposition; any unmapped or unknown signal type MUST be dropped and counted, and MUST NOT be guessed.
2. **Epistemic authority**: Owner B owns `Claim` epistemic classification (`Reported`, `Observed`, `Inferred`, `Verified`); Owner C reports telemetry and MUST NOT classify Claims. `Reported` originates from Agent, user, or external reports; `Observed` requires environment or tool observation; `Inferred` belongs exclusively to Owner E compilation; `Verified` requires independent mechanical corroboration satisfying `04-memory-compiler/extraction-and-normalization.md` §6.2 (`GATE-COMP-01` / `AF-04-PLAN-NO-PROMOTE`).
3. Prospective signals (`Intent`, `Plan Summary`, `Pending Action`) MUST remain non-completed and MUST NOT emit completion memories by ingestion alone.
4. E compilation MUST preserve the immutable raw telemetry payload and provenance lineage via canonical B §2.3 (`02-domain-model/phase-1-domain-model-freeze.md` §2.3) Event fields (`event_id`, `event_kind`, `source_type`, `source_id`, `payload_ref`, `event_time`, immutable Brain `recorded_at`, `scope_refs`, `classification`, `schema_version`, `retention_class`, and conditional `idempotency_key`), and MUST NOT mint canonical `Claim` or `Fact` identities outside B/D contracts.
5. Any signal lacking an I-authenticated `producer_id`, valid `scope`, or required schema version MUST fail closed and MUST NOT be silently downgraded or ingested.

## 2. Canonical B §2.3 Event Envelope & Source Taxonomy Mapping

`telemetry-model.md` §4 & §5.6 `source_kind` values normalize 1:1 to B §2.3 `source_type`: `agent` and `agent_report` → `agent_telemetry`; `environment` → `environment_evidence`; `user` → `user_input`; `tool` → `tool_evidence`; `external` → `external_evidence`.

| B §2.3 Event Field | Deterministic Construction from C Telemetry Envelope (§4) |
|---|---|
| `event_id` | Namespaced deterministic binding from `(producer_id, telemetry_id)` |
| `event_kind` | Canonical `signal_type` discriminator (§5.1–§5.10) |
| `source_type` | Normalized `source_kind` (`agent`/`agent_report` → `agent_telemetry`, `environment` → `environment_evidence`, `user` → `user_input`, `tool` → `tool_evidence`, `external` → `external_evidence`) |
| `source_id` | I-authenticated `producer_id` (plus `agent_id` / `agent_instance_id` provenance metadata) |
| `payload_ref` | Immutable content-addressed reference to the retained typed `payload` |
| `event_time` | Producer-reported `occurred_at` (or `observed_at` for Observation/Environment Delta); preserved `null` when unknown |
| `recorded_at` | Immutable Brain acceptance timestamp (authoritative; producer value ignored) |
| `scope_refs` | Authorized `scope` ownership namespace verified by Owner I |
| `classification` | Deterministic Phase 1 Event classification from §3 |
| `schema_version` | Validated canonical `schema_version` from envelope |
| `retention_class` | Policy-assigned retention class governed by Owner D/I |
| `idempotency_key` | Envelope `idempotency_key` when supplied on retryable writes, else §3 deterministic tuple |

## 3. Deterministic Signal-to-Event Mapping Table (§5.1–§5.10)

| C Telemetry Signal (§5) | B Event Classification / Disposition | Canonical `source_type` | `event_time` / `recorded_at` | Deterministic Idempotency Tuple | Max Candidate Claim Status |
|---|---|---|---|---|---|
| `Task State` (§5.1) | `reported` | `agent_telemetry` | `changed_at` or `occurred_at` / `recorded_at` | `(scope, producer_id, task_id, idempotency_key \| telemetry_id)` | `Reported` |
| `Intent` (§5.2) | `planned` | `agent_telemetry` | `occurred_at` / `recorded_at` | `(scope, producer_id, intent_id, status, idempotency_key \| telemetry_id)` | `Reported` (prospective) |
| `Plan Summary` (§5.3) | `planned` | `agent_telemetry` | `updated_at` or `occurred_at` / `recorded_at` | `(scope, producer_id, plan_id, plan_revision)` | `Reported` (prospective) |
| `Active Entities` (§5.4) | Non-persistent working-set hint (ephemeral) | `agent_telemetry` | `occurred_at` / `recorded_at` | `(scope, producer_id, telemetry_id)` | None (no durable Claim) |
| `Pending Action` (§5.5, `planned`/`ready`/`submitted`/`in_progress`/`awaiting_result`) | `attempted` | `agent_telemetry` | `occurred_at` / `recorded_at` | `(scope, producer_id, action_id, status, idempotency_key \| telemetry_id)` | `Reported` (prospective) |
| `Pending Action` (§5.5, `cancelled`/`unknown`) | `administrative` | `agent_telemetry` | `occurred_at` / `recorded_at` | `(scope, producer_id, action_id, status, idempotency_key \| telemetry_id)` | `Reported` (non-completion) |
| `Observation` (§5.6, `agent_report`/`user`/`external`) | `reported` | `agent_telemetry` / `user_input` / `external_evidence` | `observed_at` / `recorded_at` | `(scope, producer_id, observation_id)` | `Reported` |
| `Observation` (§5.6, `environment`/`tool`) | `observed` | `environment_evidence` / `tool_evidence` | `observed_at` / `recorded_at` | `(scope, producer_id, observation_id)` | `Observed` |
| `Outcome` (§5.7, `agent_report` or uncorroborated) | `reported` | `agent_telemetry` | `occurred_at` / `recorded_at` | `(scope, producer_id, outcome_id)` | `Reported` |
| `Outcome` (§5.7, `environment`/`tool` corroborated) | `outcome` | `environment_evidence` / `tool_evidence` | `occurred_at` or `observed_at` / `recorded_at` | `(scope, producer_id, outcome_id)` | `Observed` (or `Verified` only if §4.3 passes) |
| `Uncertainty` (§5.8) | `reported` (epistemic annotation) | `agent_telemetry` | `occurred_at` / `recorded_at` | `(scope, producer_id, telemetry_id)` | `Reported` (modifier; `Inferred` via E) |
| `Risk Signal` (§5.9, `agent`/`agent_report`) | `administrative` | `agent_telemetry` | `occurred_at` / `recorded_at` | `(scope, producer_id, risk_id, mitigation_state)` | `Reported` |
| `Risk Signal` (§5.9, `environment`/`tool`) | `administrative` | `environment_evidence` / `tool_evidence` | `occurred_at` / `recorded_at` | `(scope, producer_id, risk_id, mitigation_state)` | `Observed` |
| `Environment Delta` (§5.10, valid `base_state_ref`) | `observed` | `environment_evidence` | `observed_at` / `recorded_at` | `(scope, environment_id, base_state_ref, new_state_ref \| observation_id)` | `Observed` |

## 4. Lifecycle, Mechanical Corroboration & Conflict Rules

1. **Task State & Snapshots**: E MUST ingest `Task State` transitions as an append-only stream deduplicated by `(scope, producer_id, task_id, idempotency_key | telemetry_id)` with explicit predecessor linkage (`parent_event_id` and monotonic Brain acceptance order); periodic snapshots SHOULD support deterministic replay without overwriting prior transition history.
2. **Plan Revisions & Withdrawal**: Revising a `Plan Summary` or marking a `Pending Action` `cancelled`/`unknown` MUST emit a new append-only `planned` or `administrative` Event and MUST NOT imply execution.
3. **Mechanical Corroboration (`extraction-and-normalization.md` §6.2)**: Promoting a prospective signal or `Outcome` to `outcome` / `actual_outcome` (or `Verified`) MUST satisfy all six fail-closed predicates of `GATE-COMP-01` / `AF-04-PLAN-NO-PROMOTE`: (1) `evidence_span` passes `CanonicalSourceSpan` digest/bounds validation and is neither expired nor forgotten, (2) `scope_refs` and `environment_scope_ref` match the candidate proposition exactly, (3) `matched_action_id` and `matched_target_ref` deterministically match the candidate predicate and target identity, (4) `execution_actor_ref` is an Owner I-authorized/delegated executor for the action class and plan subject, (5) `completion_status == succeeded`, and (6) both signature/authority-verified `causal_plan_binding_id` resolution against the trusted execution-correlation ledger to the exact `proposition_ref` (or root `EventRef`) and trusted envelope `executed_at_utc >= plan_anchor_time_utc` pass; self-attestation by the same Agent session MUST NOT satisfy corroboration and any failure MUST fail closed with `PLAN_TO_OUTCOME_PROMOTION_REJECTED`.
4. **Contradiction & Environment Delta Guard**: Conflicting `Observation` or `Outcome` signals MUST be retained as distinct immutable Events with explicit conflict markers; an `Environment Delta` missing `environment_id` or `base_state_ref` MUST fail closed and MUST NOT synthesize a delta; E MAY emit `Inferred` conflict annotations for downstream B/D resolution.

## 5. Deterministic Fail-Closed Negative Assertions

- **NEG-01 (Plan-only)**: Ingesting `Intent` or `Plan Summary` MUST NOT produce an `outcome` Event or `Verified` Claim.
- **NEG-02 (Attempted-only)**: Ingesting `Pending Action` MUST NOT imply execution or produce a completion memory.
- **NEG-03 (Agent self-reported Outcome)**: An `Outcome` with `source_type=agent_telemetry` MUST map to `reported`, never `observed` or `Verified`.
- **NEG-04 (Contradictory / Uncorroborated)**: Contradictory `Observation` payloads or missing §6.2 6-predicate corroboration MUST NOT overwrite prior Events and MUST fail promotion with `PLAN_TO_OUTCOME_PROMOTION_REJECTED`.
- **NEG-05 (Duplicate Transition)**: Replaying an identical `(scope, producer_id, task_id, idempotency_key | telemetry_id)` tuple MUST be idempotent and MUST NOT mint a duplicate Event.
- **NEG-06 (Unknown Signal / Missing Authority)**: Unmapped signal types MUST be dropped and counted, and envelopes missing I-verified `producer_id` or `scope` MUST fail closed.
