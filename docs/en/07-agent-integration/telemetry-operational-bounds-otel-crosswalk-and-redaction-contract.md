---
document_metadata:
  steward: "Architecture Governance"
  domain: agent-integration
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "07-agent-integration/telemetry-operational-bounds-otel-crosswalk-and-redaction-contract.md"
    en: null
    zh-CN: "docs/zh-CN/07-agent-integration/telemetry-operational-bounds-otel-crosswalk-and-redaction-contract.md"
---

- Source: [07-agent-integration/telemetry-operational-bounds-otel-crosswalk-and-redaction-contract.md](../../../07-agent-integration/telemetry-operational-bounds-otel-crosswalk-and-redaction-contract.md)
- Source revision: a66d3388d1b265009d3774ebb96ec0012961839d

# Telemetry Operational Bounds, OTel GenAI Crosswalk, Pre-Export Redaction & `I-06` Epistemic Guardrail Contract (`PG4-04`)

- **Tracking Issue**: `#3426` (`PG4-04`)
- **Stage 1 Zero-Collision Delivery**: Standalone specification closing `CANDIDATE`/`TO_VALIDATE` gaps in `07-agent-integration/telemetry-model.md` (Stage 2 back-links deferred until overlapping open PRs land).
- **Invariants**: `I-06`, `I-12`, `I-13`, `I-20`, `I-22`, `I-23`, `I-24`.
- **Owners**: Primary `Owner C` (Agent Integration); Co-sign `Owner I` (Security & Privacy), `Owner D` (Governance).

## 1. Minimum / Enhanced Profiles & OTel GenAI / W3C Crosswalk

1. **Minimum Core Fields**: `event_id` (UUIDv7/ULID), `traceparent` (W3C 55-char), `emitted_at_utc_ms`, `agent_id`/`agent_version` (`gen_ai.agent.*`), `session_id` (scope-local pseudonym mapped to `gen_ai.conversation.id`), `scope_ref_digest` (`sha256:<hex>`), `operation_kind ∈ {INVOKE_AGENT, MODEL_CALL, TOOL_CALL, MEMORY_RETRIEVAL, ACTION_SUBMIT}`, and `epistemic_class`. Conditionally required: `tool_call_id`/`tool_name`, `outcome_status`/`verified_outcome_digest`.
2. **Enhanced Extension Guardrail**: Arbitrary untyped Agent-native objects MUST NOT be passed through. Every `extensions` key MUST match `^x\.[a-z][a-z0-9_-]{1,23}\.[a-z][a-z0-9_.-]{1,63}$`, values MUST be scalars or flat homogeneous scalar arrays, with `<= 16` extension keys per event and nesting depth `<= 1`.

## 2. Tiered Operational Bounds, Illustrative Retention Examples & Activation SLO (`I-20`, `I-22`)

**Authority boundary — Forget and retention:** The canonical Owner D design reference is `03-memory-brain/forget-fence-operation-and-publication-gate.md` §§1–3 and §8; the canonical Owner I design reference is `09-security-governance/forget-retention-backup-and-erasure-policy.md` §§2–3, §7 and §§10–11. Both source documents currently record `decision_status: Under-Review` and `approval_applicability: Not-Applicable-To-Current-Version`; they are boundary references, not ratified current-version SLAs or retention/legal-hold policy. The `14-ai-development/work-items/AID-2026-001/owner-d-i-forget-authority-matrix.md` §§1–4 proposes the D/I responsibility split, while §6 explicitly says it is not evidence of D/I approval. In `00-governance/implementation-evidence/2026-11-26-a-i-storage-acceptance-matrix.md`, the historical proposed I-20 row is `BLOCKED`; the later “I-01…I-24 final delegated authority-mapping adjudication” records Owner I as authority and D/E/F/G/H/Storage as dependents, with I-20 `VERIFIABLE` (§I-20 row). That status means the mapping is traceable, not accepted: §156 disclaims domain-owner acceptance, and the proxy dispositions for Owners D and I remain `CONDITIONAL` (§“2026-11-26 cross-Owner dispositions”). This does not demonstrate exact-version bilateral D/I approval. Accordingly, this C-owned telemetry crosswalk does **not** establish or override a normative Forget deletion SLA, crypto-shredding deadline, global retention period, backup disposition, legal-hold rule, exception or completion predicate. Any concrete durations shown here—including `<= 24h`, `90d`, `365d`, `30d` and `7d`—are **non-normative operational defaults/examples only**, subject to the applicable Owner D and Owner I ratified policies and exact-version approvals when established. They MUST NOT be interpreted as C-owned normative targets or as evidence that Forget is complete.

| Tier | Covered Events | Sampling Policy | Payload Cap (Min / Enh) | Illustrative Retention Example (Non-Normative) | Activation SLO (`I-22` Baseline-Bound) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `T0_CRITICAL` | `CONFIRMED_OUTCOME`, `PENDING_ACTION`, security/Forget audit | `ALWAYS_ON` (100%) | `8 KiB` / `32 KiB` | `<= 90d` (redacted audit `<= 365d`) | `P50 <= 150ms`, `P95 <= 500ms`, `P99 <= 1500ms` |
| `T1_OPERATIONAL` | `OBSERVATION`, `TOOL_CALL`, `MEMORY_RETRIEVAL`, `MODEL_CALL` summaries | TraceID tail-sampling (errors/slow 100%, normal `10%-100%`) | `4 KiB` / `16 KiB` | `<= 30d` | `P50 <= 500ms`, `P95 <= 2000ms`, `P99 <= 5000ms` |
| `T2_DIAGNOSTIC` | High-frequency heartbeats, `PLAN` drafts | Rate-limited or `1%-10%` (`<= 1 event / 5s` per Agent) | `2 KiB` / `4 KiB` | `<= 7d` | Drop-first under backpressure (`dropped_t2_events_total`); never block main path |

- **Batch & Attribute Caps**: Single OTLP batch `<= 2 MiB` (50% headroom under default 4 MiB gRPC limit); attribute count `<= 32` (Min) / `<= 64` (Enh). Oversized payload truncation MUST emit `payload_truncated=true` and `original_payload_sha256`.
- **Measurement Honesty (`I-22`)**: Every `telemetry_to_activation_slo_ms` claim MUST bind to a reproducible hardware and load profile.

## 3. `I-06` Epistemic Mutual Exclusion & Pre-Export `Redaction Gate`

1. **Single Exclusive Enum**: `epistemic_class ∈ {PLAN, PENDING_ACTION, OBSERVATION, CONFIRMED_OUTCOME}`:
   - `PENDING_ACTION`: MUST carry `submission_ack_id` and `action_intent_digest`; MUST NOT carry `verified_outcome_digest` or `VERIFIED_SUCCESS/FAILURE`, and MUST NOT be implicitly upgraded by OTel `SpanStatus=OK/UNSET`.
   - `CONFIRMED_OUTCOME`: MUST carry both `verified_outcome_digest` and non-empty `verification_source`; absence forces downgrade to `OBSERVATION` with `epistemic_downgraded_reason=MISSING_VERIFICATION_EVIDENCE`.
2. **Pre-Export Zero-Plaintext Redaction (`I-12`, `I-13`)**: Exporting raw memory plaintext, full `gen_ai.input/output.messages`, secrets, or PII is prohibited by default. The pre-export `Redaction Gate` MUST strip raw cross-scope identifiers, set `redaction_applied=true` and `redaction_policy_version`, and fail closed (drop sensitive fields) if safe replacement cannot be guaranteed.

## 4. Forget Telemetry Failure Recovery & Observability

This section governs only telemetry sinks and telemetry-owned pseudonym material; it does not define the global Forget state machine or completion predicate.

1. **Authority and scope:** Process a telemetry cleanup request only when it is bound to the D-issued `ForgetOperationId` / `ForgetFence` reference and the applicable I authorization, inventory and retention disposition. Keep the operation and target scope stable across attempts. Do not infer authority from a telemetry event or caller-supplied status.
2. **Partial deletion:** Track each registered telemetry sink/backend independently. Record `Confirmed`, `Pending`, `Failed` or `Unknown` per target with a non-PII receipt/reference. A partial success remains partial; never collapse missing, failed or unverified targets into success, and never report global Forget completion from telemetry evidence.
3. **Unavailable sink/backend:** Keep affected data suppressed from new export and ordinary access while the target is unavailable. Persist a minimal, non-reconstructive retry intent outside the unavailable target, retry idempotently using the same operation/target identity, and retain attempt/receipt history. Do not mark deletion complete merely because a request was queued or a sink stopped responding.
4. **Failed salt rotation / crypto-shredding:** Report `Failed` or `Unknown` unless the responsible key-management authority supplies verifiable destruction evidence bound to the exact key version and scope. A requested or attempted rotation is not proof of destruction; preserve suppression, retain the failure evidence, and retry only through the authorized idempotent recovery path. Do not claim crypto-shredding while replicas, escrow or alternate recoverable key paths remain unaccounted for.
5. **Retry and dead-letter escalation:** Apply a bounded, observable retry policy without inventing a new Forget deadline. Exhausted or permanently rejected work MUST enter a durable dead-letter queue with its operation ID, target identity, last known disposition and non-sensitive failure class; alert the telemetry steward and escalate unresolved authority/policy decisions to Owners D and I. Replay revalidates current D fence and I authorization/policy before acting.
6. **Uncertain completion and reporting:** Timeout, lost acknowledgement, unavailable backend, missing receipt or ambiguous key-destruction result remains `Unknown`/incomplete. Report the per-target disposition and evidence reference back to the D/I Forget verification path, including operation/fence reference, target-set digest, attempt count, last attempt time and sanitized failure reason. Emit privacy-safe counters for target outcomes, retries, dead-letter backlog and unknown completion; never include raw subject identifiers, payloads, secrets or reconstructive hashes.

## 5. Falsifiable Verification Gates (`GATE-INT-TEL-01..06`)

- `GATE-INT-TEL-01`: Undeclared top-level fields, arbitrary nested Agent-native objects, or extension keys outside `^x\..*` are rejected at 100%.
- `GATE-INT-TEL-02`: Bidirectional mapping between all 5 `operation_kind` values and OTel GenAI / W3C `traceparent` has zero semantic loss and zero status auto-upgrade.
- `GATE-INT-TEL-03`: Negative cases (`PENDING_ACTION` with `verified_outcome_digest`, or `CONFIRMED_OUTCOME` lacking `verification_source`) are 100% rejected or downgraded (`I-06`).
- `GATE-INT-TEL-04`: Under oversize payload and backpressure injection, `T0_CRITICAL` maintains 100% sampling with truncation digests, while `T2` sheds first without blocking execution.
- `GATE-INT-TEL-05`: Injecting raw memory plaintext, cross-scope raw IDs, and PII/secrets yields `0` plaintext leakage in exported telemetry (`I-12`/`I-13`).
- `GATE-INT-TEL-06`: Tier sampling/backpressure behavior, batch/attribute bounds, and baseline-bound `telemetry_to_activation_slo_ms` (`I-22`) are reproducible and declared with 100% EN/zh-CN parity (`I-23`/`I-24`); Forget/retention policy remains delegated to Owners D/I.

## 6. Primary Normative References

- [OpenTelemetry GenAI Attributes Registry](https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/)
- [OpenTelemetry — OTLP Specification](https://opentelemetry.io/docs/specs/otlp/)
- [W3C Trace Context](https://www.w3.org/TR/trace-context/)
- [NIST SP 800-92 Rev. 1 (IPD) — Cybersecurity Log Management Planning Guide](https://csrc.nist.gov/pubs/sp/800/92/r1/ipd)
- [NIST SP 800-122 — Guide to Protecting the Confidentiality of PII](https://csrc.nist.gov/pubs/sp/800/122/final)
- [Google SRE Workbook — Implementing SLOs](https://sre.google/workbook/implementing-slos/)
