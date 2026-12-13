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
- Source revision: 3f89111b3f824c977da7c0112f83d9ed2e6aac3f

# Telemetry Operational Bounds, OTel GenAI Crosswalk, Pre-Export Redaction & `I-06` Epistemic Guardrail Contract (`PG4-04`)

- **Tracking Issue**: `#3426` (`PG4-04`)
- **Stage 1 Zero-Collision Delivery**: Standalone specification closing `CANDIDATE`/`TO_VALIDATE` gaps in `07-agent-integration/telemetry-model.md` (Stage 2 back-links deferred until overlapping open PRs land).
- **Invariants**: `I-06`, `I-12`, `I-13`, `I-20`, `I-22`, `I-23`, `I-24`.
- **Owners**: Primary `Owner C` (Agent Integration); Co-sign `Owner I` (Security & Governance), `Owner D` (Memory Brain).

## 1. Minimum / Enhanced Profiles & OTel GenAI / W3C Crosswalk

1. **Minimum Core Fields**: `event_id` (UUIDv7/ULID), `traceparent` (W3C 55-char), `emitted_at_utc_ms`, `agent_id`/`agent_version` (`gen_ai.agent.*`), `session_id` (scope-local pseudonym mapped to `gen_ai.conversation.id`), `scope_ref_digest` (`sha256:<hex>`), `operation_kind ∈ {INVOKE_AGENT, MODEL_CALL, TOOL_CALL, MEMORY_RETRIEVAL, ACTION_SUBMIT}`, and `epistemic_class`. Conditionally required: `tool_call_id`/`tool_name`, `outcome_status`/`verified_outcome_digest`.
2. **Enhanced Extension Guardrail**: Arbitrary untyped Agent-native objects MUST NOT be passed through. Every `extensions` key MUST match `^x\.[a-z][a-z0-9_-]{1,23}\.[a-z][a-z0-9_.-]{1,63}$`, values MUST be scalars or flat homogeneous scalar arrays, with `<= 16` extension keys per event and nesting depth `<= 1`.

## 2. Tiered Operational Bounds, Retention & Activation SLO (`I-20`, `I-22`)

| Tier | Covered Events | Sampling Policy | Payload Cap (Min / Enh) | Operational Default Retention Ceiling *(Non-Normative; Subject to Owner I Policy)* | Activation SLO (`I-22` Baseline-Bound) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `T0_CRITICAL` | `CONFIRMED_OUTCOME`, `PENDING_ACTION`, security/Forget audit | `ALWAYS_ON` (100%) | `8 KiB` / `32 KiB` | `<= 90d` (redacted audit `<= 365d`) | `P50 <= 150ms`, `P95 <= 500ms`, `P99 <= 1500ms` |
| `T1_OPERATIONAL` | `OBSERVATION`, `TOOL_CALL`, `MEMORY_RETRIEVAL`, `MODEL_CALL` summaries | TraceID tail-sampling (errors/slow 100%, normal `10%-100%`) | `4 KiB` / `16 KiB` | `<= 30d` | `P50 <= 500ms`, `P95 <= 2000ms`, `P99 <= 5000ms` |
| `T2_DIAGNOSTIC` | High-frequency heartbeats, `PLAN` drafts | Rate-limited or `1%-10%` (`<= 1 event / 5s` per Agent) | `2 KiB` / `4 KiB` | `<= 7d` | Drop-first under backpressure (`dropped_t2_events_total`); never block main path |

- **Batch & Attribute Caps**: Single OTLP batch `<= 2 MiB` (50% headroom under default 4 MiB gRPC limit); attribute count `<= 32` (Min) / `<= 64` (Enh). Oversized payload truncation MUST emit `payload_truncated=true` and `original_payload_sha256`.
- **Retention & Legal-Hold Authority Deferral (`I-20`)**: Authoritative retention ceilings, legal holds, and privacy exceptions are owned exclusively by `Owner I` (`09-security-governance/`). The per-tier durations above (`90d` / `365d` / `30d` / `7d`) are non-normative operational telemetry defaults only; whenever an authoritative `Owner I` policy or active legal hold specifies a stricter or overriding retention rule, the telemetry pipeline MUST enforce `Owner I`'s directive.
- **Forget Coupling & Provisional Owner D / Owner I Authority Deferral (`I-20`)**: Owner C does NOT own Forget lifecycle or governance policy and does NOT unilaterally publish, normatively establish, or claim bilateral ratification of any joined Owner D / Owner I contract (noting that `14-ai-development/work-items/AID-2026-001/owner-d-i-forget-authority-matrix.md` is a `PROPOSED` clarification per its §4.1/§6 and awaits bilateral exact-version D/I ratification). As provisional, non-normative deferral context aligned with `03-memory-brain/forget-fence-operation-and-publication-gate.md`, `09-security-governance/global-forget-target-inventory-and-completion-evidence.md`, and the proposed D/I matrix: **`Owner D`** (`03-memory-brain/`) exclusively owns canonical Forget domain semantics and lifecycle truth (`ForgetOperation` / `ForgetOperationId`, canonical lifecycle state transitions, D-domain completion predicate, sole `ForgetFence` / `ForgetFenceCursor` issuance, `ProducerRegistrationHighWater` / `WorkItemBarrier`, and D-side canonical dependency inventory, `FGT_FAM_01`) and does NOT define global target-inventory policy, regulatory completion SLAs, `PermissionEpoch`, or cross-system governance completion; **`Owner I`** (`09-security-governance/`) exclusively owns security/governance policy and cross-system evidence/completion criteria (requester authentication & authorization / `PermissionEpoch`, privacy/retention/legal-hold/exception policy, regulatory/policy completion SLAs per `09-security-governance/global-forget-legal-hold-and-completion-envelope-v2-contract.md`, global closed-world `ProducerDomainInventoryEpoch` & `TargetInventorySeal` (`FGT_FAM_06`), independent anti-rollback witness/anchor (`FGT_FAM_07`), per-target evidence requirements (§6), and cross-system governance completion evaluation (§7)) and does NOT mint/advance D's `ForgetFence` or redefine D's canonical lifecycle states. Strictly within Owner C's telemetry layer, once Owners D and I bilaterally ratify their respective authoritative directives and policies, Owner C's telemetry pipeline MUST defer to and consume Owner D's canonical `ForgetOperation` / `ForgetFence` directives together with Owner I's governance policy, `TargetInventorySeal`, `PermissionEpoch`, and Owner I-mandated completion SLA deadline (`24h` is recorded here solely as a non-normative operational telemetry default pending authoritative Owner I SLA policy binding and bilateral exact-version D/I ratification).
- **Pseudonym-Salt Crypto-Shredding vs. Physical Telemetry Deletion Boundary (`I-20`)**: Destroying or rotating a `pseudonym-salt` (`epoch_salt`) MUST NOT be unconditionally equated with physical deletion (`PhysicalErasureComplete`) of persisted telemetry sink data. Per `09-security-governance/non-reconstructive-observability-telemetry-minimization-and-support-bundle-contract.md` (`SEC18-04`), `09-security-governance/forget-retention-backup-and-erasure-policy.md`, and `09-security-governance/cryptographic-erasure-key-hierarchy-and-media-proof-contract.md` (`SEC15-01`), `pseudonym-salt` crypto-shredding breaks identifier linkability for blinded pseudonyms (`session_id`, `CLASS_1_BLINDED_ID`) ONLY; it MAY satisfy non-reconstructive observability unlinkability ONLY when (a) all persisted telemetry records covered by that salt strictly passed pre-export zero-plaintext redaction (`Redaction Gate` / `SEC18-04`) and contain zero recoverable subject payload, plaintext, PII, or unblinded cross-scope identifiers, AND (b) Owner I's governing retention/erasure policy explicitly permits salt-unlinkability in lieu of immediate sink purge for that target class. Whenever persisted telemetry sink records contain recoverable/non-blinded data or Owner I's policy requires physical erasure of sink/backup copies, Owner C's authority is strictly bounded to telemetry export-side bounded sink cooperation (fencing/halting export writes, coordinating sink-side purge workflows, and reporting telemetry channel state and per-target evidence); the authoritative `SEC15-01` 3-tier key-hierarchy contract, retention/legal-hold/privacy policy, audit governance, and global completion acceptance are owned by `Owner I` (primary), while physical storage/media and per-subject non-derived DEK cryptographic erasure execution (including all 5 mandatory pre-checks and irrevocable KMS destruction proof `CRYPTO_PURGED_ATTESTED` — never `PendingDeletion`/`DESTROY_SCHEDULED`) are executed by `Owner G` (co-owner, Storage & Media) under `Owner I`'s `SEC15-01` contract and security/compliance policy. Owner C MUST NOT directly execute `SEC15-01` DEK/KMS cryptographic erasure and MUST NOT claim `PhysicalErasureComplete` from `pseudonym-salt` shredding or telemetry-side cooperation alone; any persisted sink/backup copy retained under an approved Owner I exception MUST be reported as `PolicyException` / `ApprovedRetentionException` (mutually exclusive with `PhysicalErasureComplete`).
- **Forget Operational Failure-Recovery & Evidence Binding**: Telemetry Forget execution MUST fail closed on partial deletion across heterogeneous sinks, unavailable/unresponsive sinks, failed `pseudonym-salt` unlinkability or upstream `Owner G` `SEC15-01` DEK cryptographic erasure, or uncertain completion status. Every telemetry reconciliation record and completion receipt MUST conform to Owner I's canonical per-target evidence schema (`09-security-governance/global-forget-target-inventory-and-completion-evidence.md` §6 for per-target evidence, §7 for I-domain global completion aggregation, and §8 where H-domain adapter ACK mapping applies), binding `ForgetOperationId`, `TargetId` (registered sink/salt-store identity), inventory seal ID/version, exact `ScopeRef` coverage, explicitly scoped `action` (distinguishing Owner C's `pseudonym_salt_shred_unlinkability` and `telemetry_sink_deletion` export-side cooperation from `Owner G`'s authoritative `sec15_01_dek_crypto_erasure` / KMS destruction proof so salt-shredding or telemetry-side receipts can never be misclassified as `Owner G` physical/DEK erasure), D `ForgetFence` reference, conditional `PermissionEpoch` (required for permission-sensitive actions; never replaces D's `ForgetFence`), capability/evidence-contract version, attempt ID, per-target status (`Pending | Confirmed | Failed | Unknown | PolicyException`), timestamp, authenticated producer/owner identity, integrity proof, verifier, and audit correlation (alongside operational diagnostics `sink_id`, `failure_class`, `attempt_count`, `last_error_code`). For `action=pseudonym_salt_shred_unlinkability`, receipts MUST additionally bind all applicable `SEC18-04` channel-attestation fields and verification rules (`authoritative_forget_fence_generation`, `inventory_epoch`, `retention_disposition`, policy version digest, `epoch_salt` destruction/rotation proof, zero-hit scan signature, and authoritative issuer identity/signature, rejecting stale `authoritative_forget_fence_generation` or `inventory_epoch` per `09-security-governance/non-reconstructive-observability-telemetry-minimization-and-support-bundle-contract.md` §3); any missing, stale, or unverifiable `SEC18-04` channel evidence MUST remain `Unknown` or `Failed` (NEVER `Confirmed`). A telemetry-local `Confirmed` receipt attests solely to Owner C telemetry-subsystem export-side cooperation/channel status for its declared `action` scope and NEVER constitutes `Owner G` `SEC15-01` physical/DEK erasure or KMS destruction proof, D-domain canonical Forget completion, I-domain global Forget completion, or unproven `PhysicalErasureComplete`. Any missing, incomplete, or unverifiable evidence MUST map fail-closed to `Unknown` or `Failed` (NEVER `Confirmed`), and retry exhaustion MUST escalate unresolved telemetry targets to `Owner I`'s cross-system completion tracking and exception governance (referencing Owner D's immutable `ForgetOperationId` and `ForgetFence`) rather than silently succeeding.
- **Measurement Honesty (`I-22`)**: Every `telemetry_to_activation_slo_ms` claim MUST bind to a reproducible hardware and load profile.

## 3. `I-06` Epistemic Mutual Exclusion & Pre-Export `Redaction Gate`

1. **Single Exclusive Enum**: `epistemic_class ∈ {PLAN, PENDING_ACTION, OBSERVATION, CONFIRMED_OUTCOME}`:
   - `PENDING_ACTION`: MUST carry `submission_ack_id` and `action_intent_digest`; MUST NOT carry `verified_outcome_digest` or `VERIFIED_SUCCESS/FAILURE`, and MUST NOT be implicitly upgraded by OTel `SpanStatus=OK/UNSET`.
   - `CONFIRMED_OUTCOME`: MUST carry both `verified_outcome_digest` and non-empty `verification_source`; absence forces downgrade to `OBSERVATION` with `epistemic_downgraded_reason=MISSING_VERIFICATION_EVIDENCE`.
2. **Pre-Export Zero-Plaintext Redaction (`I-12`, `I-13`)**: Exporting raw memory plaintext, full `gen_ai.input/output.messages`, secrets, or PII is prohibited by default. The pre-export `Redaction Gate` MUST strip raw cross-scope identifiers, set `redaction_applied=true` and `redaction_policy_version`, and fail closed (drop sensitive fields) if safe replacement cannot be guaranteed.

## 4. Falsifiable Verification Gates (`GATE-INT-TEL-01..06`)

- `GATE-INT-TEL-01`: Undeclared top-level fields, arbitrary nested Agent-native objects, or extension keys outside `^x\..*` are rejected at 100%.
- `GATE-INT-TEL-02`: Bidirectional mapping between all 5 `operation_kind` values and OTel GenAI / W3C `traceparent` has zero semantic loss and zero status auto-upgrade.
- `GATE-INT-TEL-03`: Negative cases (`PENDING_ACTION` with `verified_outcome_digest`, or `CONFIRMED_OUTCOME` lacking `verification_source`) are 100% rejected or downgraded (`I-06`).
- `GATE-INT-TEL-04`: Under oversize payload and backpressure injection, `T0_CRITICAL` maintains 100% sampling with truncation digests, while `T2` sheds first without blocking execution.
- `GATE-INT-TEL-05`: Injecting raw memory plaintext, cross-scope raw IDs, and PII/secrets yields `0` plaintext leakage in exported telemetry (`I-12`/`I-13`).
- `GATE-INT-TEL-06`: `T0/T1/T2` operational default retention ceilings explicitly defer authoritative retention/legal-hold/exception ownership to `Owner I`, Forget coupling defers Forget lifecycle and governance authority to `Owner D` and `Owner I` (referencing the `PROPOSED` D/I authority matrix provisionally without claiming unilateral normative publication or bilateral D/I ratification, while binding Owner C's telemetry layer to consume bilaterally ratified `Owner D` lifecycle/`ForgetFence` directives and `Owner I` governance/SLA/§6–§7 policies), forbids unconditionally equating `pseudonym-salt` crypto-shredding with physical deletion of persisted telemetry data (confining `Owner C` to export-side bounded sink cooperation, channel state/evidence reporting, and identifier-unlinkability on strictly pre-redacted zero-plaintext records under `Owner I` policy, while reserving the authoritative `SEC15-01` 3-tier key-hierarchy contract and security/compliance governance to `Owner I` (primary) and physical/per-subject non-derived DEK cryptographic erasure execution and KMS destruction proofs to `Owner G` (co-owner, Storage & Media) under `Owner I` policy/compliance audit), binds telemetry-local receipts to Owner I's §6 per-target evidence schema (including action-scoped `action` and conditional `PermissionEpoch`, distinct from D-domain completion, §7 I-domain global completion, and §8 H-adapter mapping), maps missing/unverifiable/partial/failed-shred outcomes fail-closed to `Unknown`/`Failed` (`I-20`), `telemetry_to_activation_slo_ms` is baseline-bound (`I-22`), and EN/zh-CN parity is 100% (`I-23`/`I-24`).

## 5. Primary Normative References

- [OpenTelemetry GenAI Attributes Registry](https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/)
- [OpenTelemetry — OTLP Specification](https://opentelemetry.io/docs/specs/otlp/)
- [W3C Trace Context](https://www.w3.org/TR/trace-context/)
- [NIST SP 800-92 Rev. 1 (IPD) — Cybersecurity Log Management Planning Guide](https://csrc.nist.gov/pubs/sp/800/92/r1/ipd)
- [NIST SP 800-122 — Guide to Protecting the Confidentiality of PII](https://csrc.nist.gov/pubs/sp/800/122/final)
- [Google SRE Workbook — Implementing SLOs](https://sre.google/workbook/implementing-slos/)
