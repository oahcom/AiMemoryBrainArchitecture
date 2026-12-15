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
        - "Issue #3365 (PG2-02); source revision 3f63f546a4313f268290abcd1398d328d57a6cdd; candidate zero-collision addendum; no normative approval asserted"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate pure-architecture addendum authored on release/2026-12-10; Owner C/H/I ratification and crate implementation verification remain pending."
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
    canonical_status: Non-Canonical
    canonical_scope: "streaming-multistage-inference-boundary-addendum"
    canonical_scope_id: "agent-integration/streaming-multistage-inference-boundary-addendum"
    canonical_scope_keywords:
      - "adapter-capability-tiers"
      - "capability-negotiation"
      - "c-dec-004"
      - "c-dec-006"
      - "streaming-inference-boundary"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    mirrors:
      - "docs/en/07-agent-integration/streaming-multistage-inference-boundary-addendum.md"
      - "docs/zh-CN/07-agent-integration/streaming-multistage-inference-boundary-addendum.md"
---
# Adapter Tier 1/2/3 Capability Negotiation, C-DEC-004/006 Telemetry, and Multi-Stage Streaming Inference Boundary Addendum (PG2-02)

> **Source revision:** `3f63f546a4313f268290abcd1398d328d57a6cdd`  
> **Tracked Issue:** `#3365` (`PG2-02`)  
> **Invariant Anchors:** `I-01`, `I-07`, `I-16`, `I-18` (strictly preserves the 24 frozen architectural invariants `I-01`–`I-24`; introduces no new invariant)  
> **Related Decisions:** `C-DEC-004` (Provider Capability Registry), `C-DEC-006` (W3C Trace Context vs. Session I Auth/Audit Orthogonality)

## 1. Scope, Zero-Collision Boundary, and Upstream PR Sequencing

This standalone pure-architecture addendum specifies the field-level protocol and governance contracts for Issue `#3365` (`PG2-02`) without modifying any in-flight locked files or runtime crates. It makes **no claim** of Rust/Cargo implementation, CI script modification, or Owner approval.

To maintain 100% zero file collision with concurrent pull requests on `release/2026-12-10`, back-porting cross-references or status updates into existing files is strictly sequenced as follows:

- `07-agent-integration/adapter-capability-tiers.md` and `07-agent-integration/telemetry-model.md` (and their bilingual mirrors): MUST wait until open PR `#3060` merges.
- `07-agent-integration/inference-boundary-model.md` and `07-agent-integration/applied-evidence-contract.md` (and their bilingual mirrors): MUST wait until open PR `#3242` and PR `#3362` merge.
- `13-engineering-decisions/decision-register.md` (`C-DEC-004` and `C-DEC-006` status transitions): MUST wait until open PR `#3240` merges.

## 2. Bidirectional Capability Negotiation and Anti-Silent-Downgrade Contract

### 2.1 Dual-Protocol Negotiation Modes (MCP `2025-11-25` and `2026-07-28`)

Because MCP `2026-07-28` (`SEP-2575` / `SEP-2322`) removes stateful `initialize` handshakes in favor of stateless `server/discover`, per-request `_meta` capability snapshots, and Multi-Round-Trip Requests (`MRTR` with `resultType: "input_required"`), capability negotiation MUST support both modes explicitly via `negotiation_mode`:

| Negotiation Mode | Protocol Basis | Negotiation Carrier | Re-Negotiation Trigger |
|---|---|---|---|
| `STATEFUL_LIFECYCLE_2025_11_25` | MCP `2025-11-25` Lifecycle | Session `initialize` / `initialized` exchange | Session reconnect, provider ceiling change, or adapter profile rotation |
| `STATELESS_DISCOVER_META_2026_07_28` | MCP `2026-07-28` (`SEP-2575` / `SEP-2322`) | `server/discover` manifest + per-request `_meta` capability snapshot | Every request boundary, MRTR continuation, or server manifest digest change |

### 2.2 Required Negotiation Result Fields and Anti-Silent-Downgrade Rule

Every completed capability negotiation result MUST carry the following closed required fields:

1. `capability_epoch` (`uint64`): Strictly monotonic per session (stateful mode) or per `(tenant_id, agent_session_id)` logical chain (stateless mode). Any tier transition MUST increment `capability_epoch` by at least `1`.
2. `effective_tier` (`enum: TIER_1 | TIER_2 | TIER_3`, aligned with `07-agent-integration/adapter-capability-tiers.md` §§2–5 / `#4246`): MUST satisfy the deterministic least-capable intersection equation:
   `effective_tier = least_capable(provider_ceiling, verified_adapter_profile, runtime_negotiated)` (equivalently `max_tier_number(...)` under numeric rank `TIER_1 = 1 < TIER_2 = 2 < TIER_3 = 3`)
   where **`TIER_1 > TIER_2 > TIER_3` in capability richness** (`TIER_1` = Full Attested / Full Inference-Context Boundary [highest capability], `TIER_2` = Structured Managed / Middleware, `TIER_3` = Minimal Baseline / Events & Active Recall [lowest capability]). Degradation MUST move strictly toward `TIER_3` and MUST NEVER escalate privilege toward `TIER_1`.
3. `downgrade_reason_code` (`enum`, required non-empty whenever `effective_tier` is less capable than `requested_tier` or `previous_effective_tier`, i.e., `tier_num(effective_tier) > tier_num(requested_tier)` or `tier_num(effective_tier) > tier_num(previous_effective_tier)`): MUST be drawn from the closed set `{PROVIDER_CEILING_EXCEEDED, ADAPTER_PROFILE_UNVERIFIED, RUNTIME_CAPABILITY_MISSING, STATELESS_META_MISMATCH, POLICY_FLOOR_ENFORCED, RELAY_VERIFICATION_FAILED}`.
4. `negotiation_mode` (`enum: STATEFUL_LIFECYCLE_2025_11_25 | STATELESS_DISCOVER_META_2026_07_28`).

**Anti-Silent-Downgrade Rule:** Silent downgrade is strictly prohibited. An adapter or runtime MUST NOT emit a lower `effective_tier` without simultaneously incrementing `capability_epoch`, populating a non-empty `downgrade_reason_code`, and emitting a structured downgrade audit event.

### 2.3 Three-Layer Provider Capability Registry (`C-DEC-004`)

`C-DEC-004` is realized as a strictly ordered three-layer resolution pipeline where lower layers MUST NOT widen upper-layer ceilings:

1. **Layer 1 — `Static Provider Ceiling`**: Governance-registered immutable upper bound for a model/provider family (e.g., whether streaming tool calls, MRTR `input_required`, or deterministic structured outputs are supported).
2. **Layer 2 — `Verified Adapter Profile`**: Cryptographically or conformance-verified capability profile of the concrete adapter binary/version; MUST NOT exceed Layer 1.
3. **Layer 3 — `Session/Request Negotiated Snapshot`**: Active runtime intersection bound to `capability_epoch` and carried in session state (`STATEFUL_LIFECYCLE_2025_11_25`) or request `_meta` (`STATELESS_DISCOVER_META_2026_07_28`); MUST NOT exceed `least_capable(Layer 1, Layer 2)` in capability richness (under `TIER_1 > TIER_2 > TIER_3`).

### 2.4 Tier 1 / Tier 2 / Tier 3 Minimum Falsifiable Conformance Matrix

| Capability Dimension | Tier 1 (Full Attested — Highest, per `adapter-capability-tiers.md`) | Tier 2 (Structured Managed / Middleware) | Tier 3 (Minimal Baseline — Lowest) |
|---|---|---|---|
| Capability Negotiation | Tier 2 + per-request `_meta` digest binding across MRTR stages | Tier 3 + three-layer `C-DEC-004` registry verification | Explicit `capability_epoch` + `negotiation_mode` + non-silent downgrade |
| Telemetry Envelope | Tier 2 + strict `C-DEC-006` auth/audit isolation attestation | Tier 3 + versioned extension namespaces + W3C `trace_context` | Closed core envelope (`additionalProperties: false`) |
| Task State Stream | Tier 2 + recovery snapshot `as_of_state_seq` fail-closed replay | Tier 3 + monotonic `state_seq` | Opaque `task_id` / `parent_task_id` |
| Environment Evidence | `direct_verified` or `relayed_verified` with signed provenance | `relayed_verified` with fail-closed downgrade to `agent_report` | Untrusted `agent_report` only |
| Inference Boundary | Per-boundary `AppliedAttestation` + `mrtr_result_type` chain closure | Multi-stage `turn_id` + `stage_index` correlation chain | Single-stage / Active-Recall boundary only (no guaranteed boundary attestation) |

## 3. Closed Core Telemetry Envelope and `C-DEC-006` Orthogonality Redline

### 3.1 Closed Core Envelope Schema

The logical telemetry envelope MUST use a **closed top-level schema** (`additionalProperties: false`). Arbitrary top-level key injection MUST be rejected fail-closed by schema validation. Required core fields are `envelope_version`, `event_id`, `emitted_at_utc`, `tenant_id`, `agent_session_id`, `agent_turn_id`, `capability_epoch`, `effective_tier`, `trace_context` (optional W3C object), `payload`, and `extensions` (optional map).

### 3.2 Extension Namespace Grammar

All non-core telemetry attributes MUST reside under `extensions` using keys matching the strict grammar:
`<namespace>/<family>@<major>.<minor>` (regex: `^[a-z][a-z0-9-]{1,31}/[a-z][a-z0-9._-]{1,63}@(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$`).

Extensions MUST NOT use the MCP reserved prefix `io.modelcontextprotocol/` or any top-level unnamespaced key. Unknown major versions MUST fail closed if marked critical, or be quarantined without mutating core semantics.

### 3.3 `C-DEC-006` Auth and Audit Orthogonality (`I-07`)

W3C `trace_context` (`traceparent` and `tracestate`, aligned with W3C Trace Context Level 1/2 and OpenTelemetry GenAI Agent Spans) is strictly observational correlation metadata. Under `I-07` and `C-DEC-006`:

- `traceparent` and `tracestate` MUST NOT be used as authentication credentials, authorization inputs, tenant selectors, or audit principal identifiers.
- Session I authentication, authorization, and immutable audit attribution MUST be derived exclusively from verified principal credentials and authority-bound session tokens, remaining completely invariant when `trace_context` is absent, spoofed, or stripped.

## 4. Task State Authority Stream and Environment Adapter Trust Downgrade

### 4.1 Monotonic Task State Sequencing

Every authoritative task state transition event MUST include a strictly monotonic `state_seq` (`uint64`, incremented by `1` per authoritative transition within a task). Every recovery snapshot MUST declare `as_of_state_seq` so consumers can deterministically discard stale events (`event.state_seq <= snapshot.as_of_state_seq`) and detect gaps (`event.state_seq > last_applied_seq + 1` MUST fail closed).

`task_id` and `parent_task_id` MUST remain **opaque identifiers**; downstream components MUST NOT parse hierarchy, tenant identity, or authorization scope from identifier string structure.

### 4.2 Environment Adapter Trust Tiers and Fail-Closed Downgrade

Environment observations MUST explicitly declare their provenance tier:

- `direct_verified`: Emitted directly by a verified host/sandbox environment adapter with intact cryptographic or local-trust binding.
- `relayed_verified`: Forwarded through an intermediary relay with an intact, verified relay signature chain anchored to a registered adapter key.
- `agent_report`: Unverified claim reported by the agent or an unauthenticated transport.

**Fail-Closed Downgrade Rule:** Whenever a `relayed_verified` payload has a missing, expired, untrusted, or invalid relay signature, the ingress boundary MUST immediately downgrade its classification to `agent_report`, emit `downgrade_reason_code = RELAY_VERIFICATION_FAILED`, and MUST NOT allow the payload to satisfy any environmental evidence predicate.

## 5. Multi-Stage and Streaming Inference Boundary Contract (MRTR Alignment)

To close multi-stage tool calling, streaming inference, and MCP `2026-07-28` MRTR intermediate states without altering `PG2-01` application-layer `AgentSessionId` / `AgentTurnId` semantics:

1. **Per-Boundary `AppliedAttestation`:** Each discrete inference boundary (initial prompt, each tool-call continuation, each MRTR `input_required` resumption, and final synthesis) MUST independently produce an `AppliedAttestation` bound to its exact input context digest and `capability_epoch`.
2. **Turn Correlation Chain:** Every boundary attestation MUST carry:
   - `turn_id` (bound to `PG2-01` `AgentTurnId`, unchanged in type or ownership);
   - `stage_index` (`uint32`, 0-based strictly monotonic sequence within `turn_id`);
   - `stage_kind` (`enum: initial_inference | tool_call_continuation | mrtr_input_required_resume | final_synthesis`);
   - `parent_inference_request_id` (`string | null`; MUST be `null` iff `stage_index == 0`, and MUST equal the immediate predecessor's `inference_request_id` for all `stage_index > 0`);
   - `mrtr_result_type` (`enum: complete | input_required`).
3. **Fail-Closed Chain Integrity:** Out-of-order `stage_index`, broken `parent_inference_request_id` links, or terminal completion claims emitted while `mrtr_result_type == input_required` MUST be rejected fail-closed (`I-16`, `I-18`).

## 6. Falsifiable Acceptance Checklist and External Standards

- [ ] Both `STATEFUL_LIFECYCLE_2025_11_25` and `STATELESS_DISCOVER_META_2026_07_28` (including `server/discover`, `_meta`, and MRTR `input_required`) are normatively specified, and silent downgrade is explicitly prohibited (`capability_epoch` + `downgrade_reason_code`).
- [ ] Three-layer `C-DEC-004` registry (`Static Provider Ceiling` → `Verified Adapter Profile` → `Session/Request Negotiated Snapshot`) and Tier 1/2/3 conformance matrix are verifiable.
- [ ] Closed core telemetry envelope (`additionalProperties: false`), `<namespace>/<family>@<major>.<minor>` extension grammar (excluding `io.modelcontextprotocol/`), and `C-DEC-006` W3C `trace_context` vs. Session I auth/audit orthogonality (`I-07`) are verifiable.
- [ ] `state_seq` / `as_of_state_seq`, opaque `task_id` / `parent_task_id`, `direct_verified` / `relayed_verified` → `agent_report` fail-closed downgrade, and per-boundary `AppliedAttestation` turn correlation chains are verifiable.
- [ ] Zero locked PR files modified (`#3060`, `#3242`, `#3362`, `#3240` sequencing explicitly recorded).

**Authoritative External Standards:** W3C Trace Context Level 1 & Level 2 (`https://www.w3.org/TR/trace-context/`, `https://www.w3.org/TR/trace-context-2/`), OpenTelemetry GenAI Agent Spans Semantic Conventions (`https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/gen-ai-agent-spans.md`), MCP Specification `2025-11-25` Lifecycle (`https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle`), MCP Specification `2026-07-28` Changelog (`SEP-2575` / `SEP-2322`, `https://modelcontextprotocol.io/specification/2026-07-28/changelog`) and Architecture (`https://modelcontextprotocol.io/specification/2026-07-28/architecture`), and A2A Protocol Specification (`https://a2a-protocol.org/latest/specification/`).
