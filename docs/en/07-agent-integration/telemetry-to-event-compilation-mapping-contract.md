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
        - "07-agent-integration/telemetry-to-event-compilation-mapping-contract.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-11"
      last_verification_note: "English bilingual mirror pinned to root blob b4b24d7e7199cd3e61870c1f95d2403b163a16ad; Owner acceptance pending."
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
    canonical_status: Non-Canonical
    canonical_scope: "English mirror of 07-agent-integration/telemetry-to-event-compilation-mapping-contract.md"
    canonical_scope_id: "mirror/07-agent-integration/telemetry-to-event-compilation-mapping-contract"
    canonical_scope_keywords:
      - mirror
      - telemetry-mapping
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "07-agent-integration/telemetry-to-event-compilation-mapping-contract.md"
    en: null
    zh-CN: "docs/zh-CN/07-agent-integration/telemetry-to-event-compilation-mapping-contract.md"
---

# C Telemetry to B Event and E Compilation Semantic Mapping Contract

> Source: `07-agent-integration/telemetry-to-event-compilation-mapping-contract.md` · Source revision: `9c720d167818d868a28804b56be951050d797d7d`

- **Issue**: #1185 (Stage 1 pure-architecture cross-domain semantic closure; does not authorize Stage 2 implementation or schema DDL)
- **Owners**: C (telemetry envelope), B (Event/Claim epistemic authority), E (deterministic compilation & `Inferred` semantics), H (wire schema), I (trust/authorization)

## 1. Authority Boundary & Core Invariants

1. Every C telemetry signal type in `07-agent-integration/telemetry-model.md` §5 (§5.1–§5.10) MUST map deterministically to exactly one B Event classification or an explicit non-persistent disposition; any unmapped or unknown signal type MUST be dropped and counted, and MUST NOT be guessed.
2. **Epistemic authority**: Owner B owns `Claim` epistemic classification (`Reported`, `Observed`, `Inferred`, `Verified`); Owner C reports telemetry and MUST NOT classify Claims. `Reported` may originate from Agent or external sources; `Observed` requires environment/tool observation; `Inferred` belongs exclusively to Owner E compilation; `Verified` requires independent corroboration satisfying Issue `#1169` and `04-memory-compiler/extraction-and-normalization.md` §8.
3. Prospective signals (`Intent`, `Plan Summary`, `Pending Action`) MUST remain non-completed and MUST NOT emit completion memories by ingestion alone.
4. E compilation MUST preserve the immutable raw telemetry payload and provenance lineage via canonical B §2.3 Event fields (`source_type`, `source_id`, `payload_ref`, immutable Brain-acceptance `recorded_at`, `scope_refs`, `schema_version`, `retention_class`), distinguishing trusted Brain `recorded_at` from producer-reported timestamps, and MUST NOT mint canonical `Claim` or `Fact` identities outside B/D contracts.
5. Any signal lacking authenticated `Principal`, valid `Scope`, or monotonic sequence metadata MUST fail closed and MUST NOT be silently downgraded or ingested.

## 2. Deterministic Signal-to-Event Mapping Table (§5.1–§5.10)

Canonical `telemetry-model.md` source kinds (`agent`, `environment`, `user`, `tool`, `external`) map 1:1 to B §2.3 `source_type` (`agent_telemetry`, `environment_evidence`, `user_input`, `tool_evidence`, `external_evidence`).

| C Telemetry Signal (§5) | B Event Classification / Disposition | Canonical `source_type` | Timestamps (`producer` / `Brain`) | Idempotency Tuple | Max Candidate Claim Status |
|---|---|---|---|---|---|
| `Task State` (§5.1) | `reported` | `agent_telemetry` | `occurred_at` / `recorded_at` | `(scope_refs, task_ref, transition_id)` | `Reported` |
| `Intent` (§5.2) | `planned` | `agent_telemetry` | `occurred_at` / `recorded_at` | `(scope_refs, session_id, turn_id, intent_id, rev)` | `Reported` (prospective) |
| `Plan Summary` (§5.3) | `planned` | `agent_telemetry` | `occurred_at` / `recorded_at` | `(scope_refs, session_id, plan_id, plan_rev)` | `Reported` (prospective) |
| `Active Entities` (§5.4) | Non-persistent working-set hint (ephemeral) | `agent_telemetry` | `occurred_at` / `recorded_at` | `(scope_refs, session_id, turn_id, entity_set_hash)` | None (no durable Claim) |
| `Pending Action` (§5.5) | `attempted` or `administrative` | `agent_telemetry` | `occurred_at` / `recorded_at` | `(scope_refs, session_id, action_id, state_seq)` | `Reported` (prospective) |
| `Observation` (§5.6, agent) | `reported` | `agent_telemetry` | `observed_at` / `recorded_at` | `(scope_refs, session_id, obs_id, payload_hash)` | `Reported` |
| `Observation` (§5.6, env/tool) | `observed` | `environment_evidence` / `tool_evidence` | `observed_at` / `recorded_at` | `(scope_refs, tool_call_id, evidence_hash)` | `Observed` |
| `Outcome` (§5.7, agent) | `reported` | `agent_telemetry` | `occurred_at` / `recorded_at` | `(scope_refs, task_ref, attempt_id)` | `Reported` |
| `Outcome` (§5.7, corroborated) | `outcome` | `environment_evidence` / `tool_evidence` | `occurred_at`, `observed_at` / `recorded_at` | `(scope_refs, task_ref, attempt_id, evidence_hash)` | `Observed` (or `Verified` only if §3.3 + `#1169` pass) |
| `Uncertainty` (§5.8) | Non-persistent epistemic signal (or `reported` annotation) | `agent_telemetry` | `occurred_at` / `recorded_at` | `(scope_refs, session_id, turn_id, uncertainty_id)` | None (modifier only; `Inferred` via E) |
| `Risk Signal` (§5.9) | `administrative` (safety/policy audit) | `agent_telemetry` / `environment_evidence` | `occurred_at` / `recorded_at` | `(scope_refs, session_id, risk_id, seq)` | `Reported` / `Observed` |
| `Environment Delta` (§5.10) | `observed` (with immutable `payload_ref`) | `environment_evidence` | `observed_at` / `recorded_at` | `(scope_refs, env_id, delta_seq, evidence_hash)` | `Observed` |

## 3. Lifecycle, Mechanical Corroboration & Conflict Rules

1. **Task State & Snapshots**: E MUST ingest `Task State` transitions as an append-only stream deduplicated by `(task_ref, transition_id)` with explicit predecessor linkage (`parent_event_id` and monotonic sequence); periodic snapshots SHOULD support deterministic replay without overwriting prior transition history.
2. **Plan Revisions & Withdrawal**: Revising a `Plan Summary` or marking a `Pending Action` withdrawn/abandoned MUST emit a new append-only `planned` or `administrative` Event and MUST NOT imply execution.
3. **Mechanical Corroboration (`extraction-and-normalization.md` §8 & `#1169`)**: Promoting an `Outcome` to `observed`/`outcome` (or `Verified` under `#1169`) MUST verify all six fail-closed checks: (a) evidence integrity and source validity, (b) exact `scope_refs` and environment matching, (c) action and target matching, (d) Owner I-authorized execution actor, (e) successful completion proof, and (f) independently verified causal binding and temporal ordering; self-attestation by the same Agent session MUST NOT satisfy corroboration.
4. **Contradiction & Unknowns**: Conflicting `Observation` or `Outcome` signals MUST be retained as distinct immutable Events with explicit conflict markers; E MAY emit `Inferred` conflict annotations for downstream B/D resolution.

## 4. Deterministic Fail-Closed Negative Assertions

- **NEG-01 (Plan-only)**: Ingesting `Intent` or `Plan Summary` MUST NOT produce an `outcome` Event or `Verified` Claim.
- **NEG-02 (Attempted-only)**: Ingesting `Pending Action` MUST NOT imply execution or produce a completion memory.
- **NEG-03 (Agent self-reported Outcome)**: An `Outcome` with `source_type=agent_telemetry` MUST map to `reported`, never `observed` or `Verified`.
- **NEG-04 (Contradictory / Uncorroborated)**: Contradictory `Observation` payloads or missing 6-point corroboration MUST NOT overwrite prior Events and MUST fail promotion to `Verified`.
- **NEG-05 (Duplicate Transition)**: Replaying an identical `(task_ref, transition_id)` tuple MUST be idempotent and MUST NOT mint a duplicate Event.
- **NEG-06 (Unknown Signal / Missing Authority)**: Unmapped signal types MUST be dropped and counted, and envelopes missing I-verified `Principal` or `scope_refs` MUST fail closed.
