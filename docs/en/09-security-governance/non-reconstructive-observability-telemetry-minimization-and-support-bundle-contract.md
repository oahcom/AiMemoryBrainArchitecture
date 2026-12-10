---
document_metadata:
  steward: "Architecture Governance"
  domain: security-governance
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
    source: "09-security-governance/non-reconstructive-observability-telemetry-minimization-and-support-bundle-contract.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/non-reconstructive-observability-telemetry-minimization-and-support-bundle-contract.md"
---
- Source: [`09-security-governance/non-reconstructive-observability-telemetry-minimization-and-support-bundle-contract.md`](../../../09-security-governance/non-reconstructive-observability-telemetry-minimization-and-support-bundle-contract.md)
- Source revision: d045828fcb0b16978d7589f530912e630d4a6584

# Non-Reconstructive Observability Telemetry Minimization, Support Bundle Gate & 5-Channel Completion Marker Contract (`SEC18-04`)

- **Tracking Issue**: `#3557` (`SEC18-04`) | **Invariants**: `I-13`, `I-20`, `I-22`, `I-23`, `I-24` | **Owners**: Primary `Owner I`; Co-sign `Owner A`, `Owner D`, `Owner E`, `Owner F`, `Owner G`, `Owner H`
- **Stage 1 Zero-Collision Delivery**: Standalone security contract closing `audit minimization completion marker` and observability reconstruction gaps in `09-security-governance/forget-retention-backup-and-erasure-policy.md` and `09-security-governance/global-forget-target-inventory-and-completion-evidence.md` (Stage 2 back-links deferred until overlapping open PRs land); orthogonal to `SEC17-02` (`#3497`) and `SEC16-06` (`#3489`).

## 1. `TelemetryMinimizationPolicyV1` & `TelemetryPipelineGuardV1`

- **4-Class Data Taxonomy**:
  - `CLASS_0_FORBIDDEN`: strictly barred from collection (`gen_ai.{input,output}.messages`, `system_instructions`, raw memory fragments, prompt/tool payloads, raw heap/memory dumps). `CRASH_DUMPS` MAY collect symbolized stack-frame metadata ONLY after stripping all raw memory/heap contents; any scan or redaction failure MUST fail closed (`ERR_OBS_FORBIDDEN_FIELD_DETECTED`).
  - `CLASS_1_BLINDED_ID`: permitted only as `HMAC-SHA256(epoch_salt, val)[0..16]` keyed by KMS crypto-shreddable rotating salt.
  - `CLASS_2_COARSE_NETWORK`: coarse CIDR/region only (no exact client IP or raw `Host` header).
  - `CLASS_3_SAFE_OPERATIONAL`: error codes, latency buckets, status enums.
- **Pipeline Controls**:
  - **Default-Deny Telemetry Allowlist**: Symmetric with Support Bundle (`unclassified_file_count == 0`), `STRUCTURED_LOGS`, `OTEL_TRACES`, and `PROMETHEUS_METRICS` MUST enforce an explicit schema allowlist (`unclassified_attribute_count == 0`); any unrecognized OTel attribute or unclassified telemetry field MUST be rejected fail-closed (`ERR_OBS_UNCLASSIFIED_TELEMETRY_FIELD`, `0` emitted).
  - `otel_baggage_allowlist`: strict allowlist blocking unauthorized `baggage` injection/routing (mitigating `CVE-2026-25528`).
  - `otlp_tls_verify_mode: STRICT_MTLS_OR_PINNED_CA`: empty cert/CA configuration MUST fail closed at startup (mitigating `CVE-2026-112006`).
  - Uncalibrated bounds (all `[TO_VALIDATE]`, `I-22`): per-label cardinality cap `5000`, `epoch_salt_rotation_window_hours: 24`, `observability_max_retention_days: 14`.

## 2. `SupportBundleSanitizationGateV1`

- `tenant_scope: SINGLE_TENANT_ONLY` (cross-tenant bundling prohibited); allowlist-first collection requiring `unclassified_file_count == 0`.
- Dual egress scan: regex secret patterns + Shannon entropy threshold (`>= 4.5 [TO_VALIDATE]`, mitigating `CVE-2026-77564`).
- Mandatory recipient public-key encryption & Owner I Gate (`I-13`): `plaintext_export_allowed: false`, `support_bundle_max_ttl_days: 7 [TO_VALIDATE]`. Export MUST verify Owner I authorization (`permission_epoch`) and recipient key validity at both request and final disclosure boundaries; unauthorized/revoked/indeterminate (`UNKNOWN`) state or failed scan/redaction MUST fail closed (`ERR_OBS_UNAUTHORIZED_EXPORT` / `ERR_OBS_UNVERIFIED_SUPPORT_BUNDLE`) with `0` bytes disclosed.

## 3. 5-Channel Signed `audit_minimization_completion_marker` (`I-20`)

- Must cover all 5 mandatory channels: `STRUCTURED_LOGS | OTEL_TRACES | PROMETHEUS_METRICS | CRASH_DUMPS | SUPPORT_BUNDLES`.
- Each channel attestation MUST bind `ForgetOperationId`, `TargetId`, `scope`, `authoritative_forget_fence_generation`, `inventory_epoch`, watermark/timestamp, `retention_disposition`, policy version digest, `epoch_salt` destruction/rotation proof, zero-hit scan signature, and authoritative issuer identity/signature.
- `audit_minimization_completion_marker` MUST NOT be emitted if any of the 5 channels is `MISSING`, `PENDING`, or `UNKNOWN`, and verifier checks MUST reject stale `authoritative_forget_fence_generation` or `inventory_epoch`.
- **Fail-Closed Error Codes**: `ERR_OBS_FORBIDDEN_FIELD_DETECTED`, `ERR_OBS_SALT_SHRED_UNVERIFIED`, `ERR_OBS_HIGH_CARDINALITY_PII_LABEL`, `ERR_OBS_UNVERIFIED_SUPPORT_BUNDLE`, `ERR_OBS_PIPELINE_TLS_OR_BAGGAGE_VIOLATION`, `ERR_OBS_CHANNEL_ATTESTATION_MISSING`, `ERR_OBS_UNAUTHORIZED_EXPORT`, `ERR_OBS_UNCLASSIFIED_TELEMETRY_FIELD`.

## 4. Falsifiable Red-Team Verification Gates (`GATE-SEC18-04-01`..`06`)

- `GATE-SEC18-04-01`: Injecting `gen_ai.input.messages` or raw memory text into logs/spans returns `ERR_OBS_FORBIDDEN_FIELD_DETECTED`; unrecognized OTel attributes or unclassified telemetry fields fail closed with `ERR_OBS_UNCLASSIFIED_TELEMETRY_FIELD`.
- `GATE-SEC18-04-02`: Malicious `baggage` headers or empty OTLP CA config fail closed with `ERR_OBS_PIPELINE_TLS_OR_BAGGAGE_VIOLATION`.
- `GATE-SEC18-04-03`: Unblinded user/tenant IDs or over-cardinality Prometheus labels return `ERR_OBS_HIGH_CARDINALITY_PII_LABEL`.
- `GATE-SEC18-04-04`: Support bundles with unclassified files, high-entropy secrets, or plaintext export return `ERR_OBS_UNVERIFIED_SUPPORT_BUNDLE`.
- `GATE-SEC18-04-05`: Issuing `audit_minimization_completion_marker` without all 5 channel attestations, fresh fence/inventory epochs, or verified `epoch_salt` shredding returns `ERR_OBS_CHANNEL_ATTESTATION_MISSING` / `ERR_OBS_SALT_SHRED_UNVERIFIED`.
- `GATE-SEC18-04-06`: Raw heap/memory dump or unredacted `CRASH_DUMPS` fails closed (`ERR_OBS_FORBIDDEN_FIELD_DETECTED`), unauthorized/revoked/`UNKNOWN` export fails closed (`ERR_OBS_UNAUTHORIZED_EXPORT`), and 100% EN/zh-CN parity (`I-23`/`I-24`) + `[TO_VALIDATE]` (`I-22`) pass.

## 5. Primary Normative References

- [OpenTelemetry — Handling Sensitive Data](https://opentelemetry.io/docs/security/handling-sensitive-data/) | [OTel Redaction Processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/processor/redactionprocessor/README.md) | [Prometheus Naming](https://prometheus.io/docs/practices/naming/) | [NIST SP 800-92](https://csrc.nist.gov/pubs/sp/800/92/final) | [GHSA-v34v-rq6j-cj6p / CVE-2026-25528](https://github.com/advisories/GHSA-v34v-rq6j-cj6p)
