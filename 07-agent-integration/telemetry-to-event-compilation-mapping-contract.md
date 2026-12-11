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
        - "14-ai-development/work-items/AID-2027-1054/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-11"
      last_verification_note: "Stage 1 pure-architecture contract for Issue #1185; Owner acceptance and Stage 2 runtime verification remain pending."
    usage_status: Active
    modification_status: Unchanged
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
    source: null
    en: "docs/en/07-agent-integration/telemetry-to-event-compilation-mapping-contract.md"
    zh-CN: "docs/zh-CN/07-agent-integration/telemetry-to-event-compilation-mapping-contract.md"
---

# C Telemetry to B Event and E Compilation Semantic Mapping Contract

- **Issue**: #1185 (cross-domain semantic closure; does not authorize Stage 2 implementation or schema DDL)
- **Owners**: C (telemetry envelope), B (Event/Claim epistemic semantics), E (deterministic compilation), H (wire schema), I (trust/authorization)

## 1. Authority Boundary & Core Invariants

1. Every C telemetry signal type MUST map deterministically to exactly one B Event classification or an explicit non-persistent disposition.
2. An Agent-reported `Outcome` or `Task State=completed` signal MUST NOT be promoted to `observed`, `outcome`, or `Verified` without independent corroborating Evidence.
3. Prospective signals (`Intent`, `Plan Summary`, `Pending Action`) MUST remain non-completed and MUST NOT emit completion memories by ingestion alone.
4. E compilation MUST preserve the immutable raw telemetry payload and provenance lineage, and MUST NOT mint canonical `Claim` or `Fact` identities outside B/D contracts.
5. Any signal lacking authenticated `Principal`, valid `Scope`, or monotonic sequence metadata MUST fail closed and MUST NOT be silently downgraded or ingested.

## 2. Deterministic Signal-to-Event Mapping Table

| C Telemetry Signal | B Event Classification | `source_kind` | Required Timestamps | Idempotency Tuple | Max Candidate Claim Status |
|---|---|---|---|---|---|
| `Task State` (transition/snapshot) | `reported` | `agent_telemetry` | `occurred_at`, `ingested_at` | `(scope, session, task, seq, state_hash)` | `Reported` |
| `Intent` | `planned` | `agent_telemetry` | `occurred_at`, `ingested_at` | `(scope, session, turn, intent_id, rev)` | `Reported` (prospective) |
| `Plan Summary` (create/revise) | `planned` | `agent_telemetry` | `occurred_at`, `ingested_at` | `(scope, session, plan_id, plan_rev)` | `Reported` (prospective) |
| `Pending Action` (emit/cancel/abandon) | `attempted` or `administrative` | `agent_telemetry` | `occurred_at`, `ingested_at` | `(scope, session, action_id, state_seq)` | `Reported` (prospective) |
| `Observation` (agent-reported) | `reported` | `agent_telemetry` | `observed_at`, `ingested_at` | `(scope, session, obs_id, payload_hash)` | `Reported` |
| `Observation` (env/tool-verified) | `observed` | `tool_or_env_evidence` | `observed_at`, `ingested_at` | `(scope, tool_call_id, evidence_hash)` | `Observed` |
| `Outcome` (agent-reported) | `reported` | `agent_telemetry` | `occurred_at`, `ingested_at` | `(scope, session, task, attempt_id)` | `Reported` |
| `Outcome` (env/tool-corroborated) | `outcome` | `tool_or_env_evidence` | `occurred_at`, `observed_at`, `ingested_at` | `(scope, task, attempt_id, evidence_hash)` | `Observed` / `Verified` |

## 3. Lifecycle, State Machine & Corroboration Rules

1. **Task State & Snapshots**: E MUST ingest `Task State` updates as an append-only event stream linked via `parent_event_id`; periodic snapshots SHOULD deduplicate by `state_hash` without overwriting prior history.
2. **Plan Revisions & Withdrawal**: Revising a `Plan Summary` or marking a `Pending Action` withdrawn/abandoned MUST emit a new append-only `planned` or `administrative` Event and MUST NOT imply execution.
3. **Independent Corroboration**: Independent corroboration requires an external, I-authorized tool receipt or environment witness whose `source_kind` is `tool_or_env_evidence`; self-attestation by the same Agent session MUST NOT satisfy corroboration.
4. **Contradiction & Unknowns**: Conflicting `Observation` or `Outcome` signals MUST be retained as distinct immutable Events with explicit conflict markers; E MAY surface candidate conflict annotations for downstream resolution.

## 4. Deterministic Fail-Closed Negative Assertions

- **NEG-01 (Plan-only)**: Ingesting `Intent` or `Plan Summary` MUST NOT produce an `outcome` Event or `Verified` Claim.
- **NEG-02 (Attempted-only)**: Ingesting `Pending Action` MUST NOT imply execution or produce a completion memory.
- **NEG-03 (Agent self-reported Outcome)**: An `Outcome` with `source_kind=agent_telemetry` MUST map to `reported`, never `observed` or `Verified`.
- **NEG-04 (Contradictory Observation)**: Contradictory `Observation` payloads MUST NOT overwrite prior Events and MUST fail promotion to `Verified`.
- **NEG-05 (Duplicate Snapshot)**: Replaying an identical `Task State` tuple MUST be idempotent and MUST NOT mint a duplicate Event.
- **NEG-06 (Missing Authority/Scope)**: Any telemetry envelope missing I-verified `Principal` or `Scope` MUST be rejected fail-closed.
