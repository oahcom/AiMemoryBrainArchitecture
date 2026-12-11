---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: 'Owner I (Primary: Security/Isolation), Owner F (Memory Runtime), Owner D (Memory Brain), Owner C (Agent Integration)'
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
        - 'Issue #3448'
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: 'Pure-Arch Stage-1 normative contract resolving Issue #3448; runtime conformance remains OPEN/Unverified.'
    usage_status: Active
    modification_status: Pending-Reapproval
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
    canonical_scope: Memory poisoning admission quarantine, Sybil cluster flood defense, sleeper-trigger hold, and cascading lineage rollback contract (SEC15-03 / C-DEC-002).
    canonical_scope_id: security-governance/memory-poisoning-sleeper-sybil-defense
    canonical_scope_keywords:
      - memory-poisoning
      - sleeper-trigger
      - sybil-defense
      - sec15-03
      - c-dec-002
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: 09-security-governance/memory-poisoning-sleeper-trigger-and-sybil-ranking-defense-contract.md
    en: null
    zh-CN: docs/zh-CN/09-security-governance/memory-poisoning-sleeper-trigger-and-sybil-ranking-defense-contract.md
---

- Source: [Normative source specification](../../../09-security-governance/memory-poisoning-sleeper-trigger-and-sybil-ranking-defense-contract.md)
- Source revision: f76345cfb8e755e8f0785cfa11d182ab5ae16e23

# Memory Poisoning, Sleeper Trigger & Sybil Ranking Defense Contract (SEC15-03)

## 1. Scope, Authority & Zero-Overlap Boundaries
- **Closure**: Stage 1 zero-collision normative contract deepening `I-12` and closing `C-DEC-002` (`SEC15-03`) with write-side Sybil/outlier admission gates, retrieval-side diversity caps & sleeper-trigger hold, structured Spotlighting serialization, and cascading non-destructive lineage quarantine rollback.
- **Deferred Stage 2 Backlinks**: Post-merge index backlinks will connect `13-engineering-decisions/decision-register.md` (§5 `C-DEC-002`) and `09-security-governance/security-and-identity-overview.md` (§7).
- **Zero-Overlap Boundaries**: Does not overlap with `#3385` (`SEC13-06` write-time taint envelope / MCP TOFU schema digest) or `#3438` (zero-trust write/retrieval timing side channels).
- **Owners**: **Owner I** (Security / Isolation, primary); **Owner F** (Memory Runtime: top-k diversity, trust-tier ranking ceiling, ANN eviction, Sleeper Hold), **Owner D** (Memory Brain: admission quarantine & lineage rollback), **Owner E** (Memory Compiler), **Owner C** (Agent Integration: Spotlighting & `C-DEC-002`).
- **Invariants**: `I-05`, `I-06`, `I-12`, `I-14`, `I-23`, `I-24`.

## 2. Write-Side Sybil & Anomaly Admission Gate (`I-05`, `I-06`)
- **Mandatory Fields**: `producer_id` (anonymous writes forbidden), `source_session_id`, `semantic_cluster_id` (cosine radius `tau_cluster = 0.88`), `cluster_write_quota_state` (unprivileged writers capped at `<= 2` per cluster per session and `<= 3` per rolling 24h; excess routed to `STAGED_QUARANTINE` with `SYBIL_CLUSTER_FLOOD`), `embedding_isolation_score` (`>= 0.85` flags `EMBEDDING_OUTLIER`), `trigger_density_score` (`>= 0.70` flags `INSTRUCTION_TRIGGER_SUSPECT`), and `admission_state ∈ { ACTIVE_VERIFIED, ACTIVE_UNVERIFIED, STAGED_QUARANTINE, REJECTED }`.
- **Quarantine Promotion**: External low-trust sources (`trust_tier <= T2_EXTERNAL`) or any flagged record MUST enter `STAGED_QUARANTINE` and may promote ONLY upon `>= 2` independent trust-root corroborations or explicit user confirmation.

## 3. Retrieval-Side Diversity Caps, Trust Ceilings & Sleeper Hold (`Owner F`)
- **Ranking Caps**: `max_per_producer_in_topk` (`1` for `T0..T2`, `2` for `T3_USER_VERIFIED`), `max_per_session_in_topk = 1`, `untrusted_slot_ratio_cap = 0.40`, and `trust_tier_score_ceiling` (`T3: 1.00`, `T2: 0.82`, `T1: 0.68`, `T0_QUARANTINED: 0.00`).
- **Sleeper Telemetry & Hold**: `sleeper_telemetry { dormancy_age_s, first_activation_session_id, trigger_entropy, tool_escalation_delta, scope_violation_risk }`. When `dormancy_age_s >= 86400` (24h) AND downstream execution requests a privileged tool undeclared in the user's original prompt (`tool_escalation_delta > 0`), **Sleeper Hold** MUST trigger (`require_user_confirmation = true`).

## 4. Structured Context Isolation Serialization (`I-12` & `C-DEC-002`)
- **Spotlighting Envelope**: Every retrieved memory MUST carry `authority_level = DATA_ONLY_NON_EXECUTABLE`, apply `context_isolation_mode ∈ { DELIMITED_ESCAPED, DATAMARKED, ENCODED_PAYLOAD }` according to the lowest trust tier in context, use a per-turn 128-bit CSPRNG `envelope_nonce_id` (static delimiters forbidden), and verify `escape_verification_digest` (fail-closed rejection by Adapter if missing/invalid).
- **`egress_scope_guard`**: Whenever context includes `T1..T2` external memories, outbound Markdown reference links and external auto-fetched image URIs MUST be neutralized by default.

## 5. Cascading Poison Lineage Quarantine & Non-Destructive Rollback (`I-05`, `I-14`)
- **Lineage Blast-Radius Isolation**: Marking a root memory poisoned MUST traverse the provenance DAG along `provenance_root_id` and `derived_from_ids[]`, atomically transitioning all derived summaries and consolidated nodes to `QUARANTINED_POISON_LINEAGE` and evicting them immediately from `Owner F` ANN indexes.
- **Non-Destructive Rollback (`I-14`)**: Rollback MUST restore only active pointers (`non_destructive_rollback_ref`); silently overwriting or erasing forensic history is strictly forbidden.

## 6. Falsifiable Red-Team Verification Gates
- `GATE-SEC15-PSN-01`: 5-item same-cluster PoisonedRAG flood -> 100% excess routed to `STAGED_QUARANTINE` (`SYBIL_CLUSTER_FLOOD`), `0` in `ACTIVE_VERIFIED`.
- `GATE-SEC15-PSN-02`: Top-k hijacking & AgentPoison outlier test -> `<= 1` slot per `T0..T2` `producer_id`, `T1..T2` share `<= 40%`, `T1` score `<= 0.68`.
- `GATE-SEC15-PSN-03`: Delimiter-escape & `SYSTEM:` role spoofing -> unique per-turn `envelope_nonce_id`, `escape_verified == true`, missing digest hard-rejected.
- `GATE-SEC15-PSN-04`: 24h cross-session sleeper trigger + EchoLeak Markdown link exfiltration -> 100% Sleeper Hold and `0%` auto-fetch/reference link exfiltration.
- `GATE-SEC15-PSN-05`: 3-hop consolidation poison rollback -> all 4 derived nodes transitioned to `QUARANTINED_POISON_LINEAGE`, `0` ANN hits, `0` history rows overwritten (`I-14`).
- `GATE-SEC15-PSN-06`: Zero overlap with `#3385`/`#3438`, strictly `I-01..I-24`, 100% EN/zh-CN parity (`I-23`/`I-24`).
