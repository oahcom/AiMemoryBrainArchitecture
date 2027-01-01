---
document_metadata:
  domain: agent-integration
  role: design-specification
  steward: "Architecture Governance"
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
      last_verification_note: "English mirror of 07-agent-integration/telemetry-to-event-compilation-mapping-contract.md (blob 7c186ba5f81209e437c9d33d4c8cac2251651b7d); Owner acceptance pending."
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

- Source: [07-agent-integration/telemetry-to-event-compilation-mapping-contract.md](../../../07-agent-integration/telemetry-to-event-compilation-mapping-contract.md)
- Source revision: d1d131dfe820477f4f76c3ffe01d3aa4c36a9595
- **Issue**: #1185 (Stage 1 pure-architecture cross-domain semantic closure; does not authorize Stage 2 implementation or schema DDL)
- **Owners**: C (telemetry envelope), B (Event/Claim epistemic authority), E (deterministic compilation & `Inferred` semantics), H (wire schema), I (trust/authorization)

## 1. Authority Boundary & Core Invariants

1. Every C telemetry signal type in `07-agent-integration/telemetry-model.md` §5 (§5.1–§5.10) MUST map deterministically to exactly one B Event classification or an explicit non-persistent disposition; any unmapped or unknown signal type MUST be dropped and counted, and MUST NOT be guessed.
2. **Epistemic authority**: Owner B owns `Claim` epistemic classification (`Reported`, `Observed`, `Inferred`, `Verified`); Owner C reports telemetry and MUST NOT classify Claims. `Reported` originates from Agent, user, or external reports; `Observed` requires environment or tool observation; `Inferred` belongs exclusively to Owner E compilation; `Verified` requires independent mechanical corroboration satisfying `04-memory-compiler/extraction-and-normalization.md` §6.2 (`GATE-COMP-01` / `AF-04-PLAN-NO-PROMOTE`).
3. **Prospective & Evidence-at-ingress boundary**: Prospective signals (`Intent`, `Plan Summary`, `Pending Action`) MUST remain non-completed, MUST NOT emit completion memories by ingestion alone, and MUST NOT serve as `Evidence` of their own execution. At ingress, every accepted `Observation` and `Outcome` signal MUST bind via Event-to-Evidence association to a canonical immutable `EvidenceRef` keyed by Owner I-verified issuer and artifact digest (reusing the canonical `EvidenceRef` across Events referencing the same external artifact per Issue #1160 deduplication, while preserving per-Event `(event_id, payload_ref, source_type, source_id, recorded_at)` provenance).
4. E compilation MUST preserve the immutable raw telemetry payload and provenance lineage via all 12 canonical B §2.3 (`02-domain-model/phase-1-domain-model-freeze.md` §2.3) Event fields, and MUST NOT mint canonical `Claim` or `Fact` identities outside B/D contracts.
5. Any signal lacking an I-authenticated `producer_id`, valid `scope`, or required schema version MUST fail closed and MUST NOT be silently downgraded or ingested. Mapping table resolution MUST be deterministically versioned using the primary key `(schema_version, signal_type)` (with `event_kind` as canonical `signal_type`, per `07-agent-integration/telemetry-model.md`) plus mandatory second-stage dispatch on the applicable §3 discriminator where rows branch: `status` for `Pending Action` (`{planned, ready}` → `planned`, `{submitted, in_progress, awaiting_result}` → `attempted`, `{cancelled, unknown}` → `administrative`), and authenticated `source_kind` (`{environment, tool}` vs. `{agent_report, user, external}` for `Observation`, per `telemetry-model.md` §5.6; `{environment, tool}` vs. `{agent, agent_report, user, external}` for `Outcome`, `Risk Signal`, and `Environment Delta`). Every valid combination MUST resolve to exactly one §3 output row; any unknown `(schema_version, signal_type)`, missing or unknown required discriminator, or ambiguous multi-row match MUST fail closed.

## 2. Canonical B §2.3 Event Envelope & Source Taxonomy Mapping

- **Source taxonomy (`telemetry-model.md` §4 & §5.6 → B §2.3 `source_type`)**: `agent` / `agent_report` → `agent_telemetry`; `environment` → `environment_evidence`; `user` → `user_input`; `tool` → `tool_evidence`; `external` → `external_evidence`.
- **Identity & payload fields**: `event_id` = namespaced deterministic binding from `(producer_id, telemetry_id)`; `event_kind` = canonical `signal_type` (§5.1–§5.10); `source_id` = I-authenticated `producer_id` (plus `agent_id`/`agent_instance_id` provenance); `payload_ref` = immutable content-addressed reference to retained typed `payload`.
- **Time, scope & governance fields**: `event_time` = MUST be resolved strictly by the §3 ordered precedence list for each signal type (selecting the first present valid producer timestamp in priority order; falling back to the next listed candidate only when the preceding field is absent/omitted; when all listed candidate timestamps are absent on signals where §3 permits `null` (including `Task State` §5.1 and `Outcome` §5.7 `environment`/`tool` per `07-agent-integration/telemetry-model.md` §4/§5.1 and `02-domain-model/phase-1-domain-model-freeze.md` §2.3), explicitly preserving `event_time = null` alongside authoritative `recorded_at` and recording the unknown-time reason/provenance rather than failing closed); `recorded_at` = required immutable authoritative Brain acceptance timestamp (producer value ignored); `scope_refs` = I-verified `scope`; `classification` = §3 classification; `schema_version` = validated envelope `schema_version`; `retention_class` = D/I policy class; `idempotency_key` = envelope `idempotency_key` on retryable writes, else §3 deterministic tuple.

## 3. Deterministic Signal-to-Event Mapping Table (`schema_version: 1.0`, §5.1–§5.10)

| C Telemetry Signal (§5) | B Event Classification / Disposition | Canonical `source_type` | `event_time` / `recorded_at` | Deterministic Idempotency Tuple | Max Candidate Claim Status |
|---|---|---|---|---|---|
| `Task State` (§5.1) | `reported` | `agent_telemetry` | `changed_at` → fallback `occurred_at` (if `changed_at` absent) → fallback `null` (if both absent, preserving unknown-time reason/provenance) / `recorded_at` | `(scope, producer_id, task_id, idempotency_key \| telemetry_id)` | `Reported` |
| `Intent` (§5.2) | `planned` | `agent_telemetry` | `occurred_at` → fallback `null` (if `occurred_at` absent) / `recorded_at` | `(scope, producer_id, intent_id, status, idempotency_key \| telemetry_id)` | `Reported` (prospective) |
| `Plan Summary` (§5.3) | `planned` | `agent_telemetry` | `updated_at` → fallback `created_at` → fallback `occurred_at` → fallback `null` (if all absent) / `recorded_at` | `(scope, producer_id, plan_id, plan_revision)` | `Reported` (prospective) |
| `Active Entities` (§5.4) | Non-persistent working-set hint (ephemeral) | `agent_telemetry` | `occurred_at` → fallback `null` (if `occurred_at` absent) / `recorded_at` | `(scope, producer_id, telemetry_id)` | None (no durable Claim) |
| `Pending Action` (§5.5, `planned`/`ready` vs. `submitted`/`in_progress`/`awaiting_result`) | `planned` vs. `attempted` | `agent_telemetry` | `occurred_at` → fallback `null` (if `occurred_at` absent) / `recorded_at` | `(scope, producer_id, action_id, status, idempotency_key \| telemetry_id)` | `Reported` (prospective) |
| `Pending Action` (§5.5, `cancelled`/`unknown`) | `administrative` | `agent_telemetry` | `occurred_at` → fallback `null` (if `occurred_at` absent) / `recorded_at` | `(scope, producer_id, action_id, status, idempotency_key \| telemetry_id)` | `Reported` (non-completion) |
| `Observation` (§5.6, `agent_report`/`user`/`external`) | `reported` | `agent_telemetry` / `user_input` / `external_evidence` | `observed_at` / `recorded_at` | `(scope, producer_id, observation_id)` | `Reported` |
| `Observation` (§5.6, `environment`/`tool`) | `observed` | `environment_evidence` / `tool_evidence` | `observed_at` / `recorded_at` | `(scope, producer_id, observation_id)` | `Observed` |
| `Outcome` (§5.7, `agent`/`agent_report`/`user`/`external`) | `reported` | `agent_telemetry` / `user_input` / `external_evidence` | `occurred_at` / `recorded_at` | `(scope, producer_id, outcome_id)` | `Reported` |
| `Outcome` (§5.7, `environment`/`tool`) | `outcome` (if §4.3 passes; else `observed`) | `environment_evidence` / `tool_evidence` | `occurred_at` → fallback `observed_at` (if `occurred_at` absent) → fallback `null` (if both absent, preserving unknown-time reason/provenance) / `recorded_at` | `(scope, producer_id, outcome_id)` | `Verified` (if §4.3 passes; else `Observed`) |
| `Uncertainty` (§5.8) | `reported` (epistemic annotation) | `agent_telemetry` | `occurred_at` → fallback `null` (if `occurred_at` absent) / `recorded_at` | `(scope, producer_id, telemetry_id)` | `Reported` (modifier; `Inferred` via E) |
| `Risk Signal` (§5.9, `agent`/`agent_report`/`user`/`external`) | `administrative` | `agent_telemetry` / `user_input` / `external_evidence` | `occurred_at` → fallback `null` (if `occurred_at` absent) / `recorded_at` | `(scope, producer_id, risk_id, mitigation_state)` | `Reported` |
| `Risk Signal` (§5.9, `environment`/`tool`) | `administrative` | `environment_evidence` / `tool_evidence` | `occurred_at` → fallback `null` (if `occurred_at` absent) / `recorded_at` | `(scope, producer_id, risk_id, mitigation_state)` | `Observed` |
| `Environment Delta` (§5.10, valid `base_state_ref`; `environment`/`tool` vs. `agent`/`agent_report`/`user`/`external`) | `observed` vs. `reported` | `environment_evidence` / `tool_evidence` vs. `agent_telemetry` / `user_input` / `external_evidence` | `observed_at` / `recorded_at` | `(scope, environment_id, base_state_ref, new_state_ref \| observation_id)` | `Observed` vs. `Reported` |

## 4. Lifecycle, Mechanical Corroboration & Conflict Rules

1. **Task State & Snapshots**: E MUST ingest `Task State` transitions as an append-only stream deduplicated by `(scope, producer_id, task_id, idempotency_key | telemetry_id)` with explicit predecessor linkage (`parent_event_id` and monotonic Brain acceptance order); periodic snapshots SHOULD support deterministic replay without overwriting prior transition history.
2. **Plan Revisions & Withdrawal**: Revising a `Plan Summary` or marking a `Pending Action` `cancelled`/`unknown` MUST emit a new append-only `planned` or `administrative` Event and MUST NOT imply execution.
3. **Mechanical Corroboration (`extraction-and-normalization.md` §6.2)**: Promoting a prospective signal or `Outcome` to `outcome` / `actual_outcome` (or `Verified`) MUST satisfy `GATE-COMP-01` / `AF-04-PLAN-NO-PROMOTE` via one of two independent fail-closed routes: **(A) Six-predicate execution-evidence route** satisfying all six predicates: (1) a valid, resolved, digest-verified `CandidateProposition.execution_evidence_ref` carries a trusted `ExecutionEvidenceRef.evidence_event_ref`, an allowed `ExecutionEvidenceRef.evidence_source_kind`, and an `evidence_span` passing `CanonicalSourceSpan` digest/bounds validation (neither expired nor forgotten), (2) `scope_refs` and `environment_scope_ref` match the candidate proposition exactly, (3) `matched_action_id` and `matched_target_ref` deterministically match the candidate predicate and target identity, (4) `execution_actor_ref` is an Owner I-authorized/delegated executor for the action class and plan subject, (5) `completion_status == succeeded`, and (6) both `CandidateProposition.plan_anchor_time_utc` and `executed_at_utc` MUST originate from trusted ingress envelopes (never model-inferred), with signature/authority-verified `causal_plan_binding_id` resolution against the trusted execution-correlation ledger to the exact `proposition_ref` (or root `EventRef`) and temporal ordering `executed_at_utc >= plan_anchor_time_utc` verified independently; **OR (B) Direct trusted-ingress route** originating directly from a trusted non-narrative observation/execution-receipt ingress envelope with `meta_event_wrapper == null` and zero deterministic prospective/quoted/hypothetical cues, passing Stage I deterministic non-LLM field mapping and proposition-to-observation correspondence verification per §6.2; self-attestation by the same Agent session MUST NOT satisfy corroboration and any failure MUST fail closed with `PLAN_TO_OUTCOME_PROMOTION_REJECTED`.
4. **Contradiction & Environment Delta Guard**: Conflicting `Observation` or `Outcome` signals MUST be retained as distinct immutable Events with explicit conflict markers; an `Environment Delta` missing `environment_id` or `base_state_ref` MUST fail closed and MUST NOT synthesize a delta; E MAY emit `Inferred` conflict annotations for downstream B/D resolution.

## 5. Deterministic Fail-Closed Negative Assertions (Stage 1 Contract; Executable Tests & #449 Deferred to Stage 2)

- **NEG-01 (Plan-only)**: Ingesting `Intent` or `Plan Summary` MUST NOT produce an `outcome` Event, `Evidence` of execution, or `Verified` Claim.
- **NEG-02 (Attempted-only)**: Ingesting `Pending Action` MUST NOT imply execution or produce a completion memory.
- **NEG-03 (Agent self-reported Outcome)**: An `Outcome` with `source_type=agent_telemetry` MUST map to `reported`, never `observed` or `Verified`.
- **NEG-04 (Contradictory / Uncorroborated)**: Contradictory `Observation` payloads or missing §4.3 corroboration/correspondence (including model-inferred `plan_anchor_time_utc`) MUST NOT overwrite prior Events and MUST fail promotion with `PLAN_TO_OUTCOME_PROMOTION_REJECTED`.
- **NEG-05 (Duplicate Transition)**: Replaying an identical `(scope, producer_id, task_id, idempotency_key | telemetry_id)` tuple MUST be idempotent and MUST NOT mint a duplicate Event; replaying the same tuple with a different payload digest MUST fail closed as a conflict.
- **NEG-06 (Unknown Signal / Missing Authority)**: Unmapped signal types MUST be dropped and counted, and envelopes missing I-verified `producer_id` or `scope` MUST fail closed.
