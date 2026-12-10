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
        - 'Issue #3450'
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: 'Pure-Arch Stage-1 normative contract resolving Issue #3450; runtime conformance remains OPEN/Unverified.'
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
    canonical_scope: External inference provider prompt/KV-cache isolation, ZDR admission gating under C-DEC-003, and external forget escalation contract (SEC15-05).
    canonical_scope_id: security-governance/inference-provider-cache-isolation-external-forget
    canonical_scope_keywords:
      - kv-cache-isolation
      - zdr-admission
      - external-forget
      - sec15-05
      - c-dec-003
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: 09-security-governance/inference-provider-cache-isolation-and-external-forget-escalation-contract.md
    en: null
    zh-CN: docs/zh-CN/09-security-governance/inference-provider-cache-isolation-and-external-forget-escalation-contract.md
---

- Source: [Normative source specification](../../../09-security-governance/inference-provider-cache-isolation-and-external-forget-escalation-contract.md)
- Source revision: dfa0f823478de11bd5686bdf213a56230e4e3af9

# Inference Provider KV-Cache Partitioning, ZDR Admission & External Forget Escalation Contract (SEC15-05)

## 1. Scope, Authority & Zero-Overlap Boundaries
- **Closure**: Stage 1 zero-collision normative contract closing `SEC15-05` (`#3450`) by governing external inference-provider prompt/KV-cache isolation, Zero Data Retention (ZDR) admission gating under `C-DEC-003`, and post-adapter external forget escalation with residual-risk disclosure.
- **Deferred Stage 2 Backlinks**: Post-merge index backlinks will connect `09-security-governance/forget-retention-backup-and-erasure-policy.md` (§4, §9), `09-security-governance/global-forget-target-inventory-and-completion-evidence.md` (§8), and `13-engineering-decisions/decision-register.md` (§5 `C-DEC-003`).
- **Zero-Overlap Boundaries**: Does not overlap with `#3405`, `#3383`, or `#3386`.
- **Owners**: **Owner I** (Security / Isolation, primary); **Owner C** (Agent Integration), **Owner H** (Protocol / Egress Gateway), **Owner D** (Memory Brain).
- **Invariants Bound**: `I-13`, `I-16`, `I-18`, `I-20`, `I-23`, `I-24`.

## 2. ProviderCacheIsolationPolicy
- `cross_tenant_prefix_sharing = FORBIDDEN` across all external inference gateways.
- **Opaque 4-Tuple Cache Salt**: Every cacheable prompt request MUST derive `cache_salt = HMAC-SHA256(gateway_secret, tenant_id || '|' || scope_fingerprint || '|' || permission_epoch || '|' || forget_fence_generation)`. Plaintext `tenant_id` or raw scope identifiers MUST NEVER be transmitted in provider cache keys.
- **Mandatory Bypass (`cache_control_directive = BYPASS_NO_STORE`)**: Enforced whenever any of the following holds:
  1. Payload classification is `HIGH_SENSITIVITY`;
  2. `now_utc < last_forget_fence_commit_utc + max_kv_cache_ttl_sec`;
  3. Target provider does not support caller-supplied `cache_salt` isolation;
  4. Provider attestation tier is `STANDARD_RETENTION` or `UNATTESTED`.

## 3. ProviderRetentionAttestationProfile & Pre-Egress Gate
- **Attestation Tier Ceiling**:
  - `ZDR_CONTRACTUAL_VERIFIED` -> max `HIGH_SENSITIVITY`
  - `ZDR_API_FLAG_ONLY` -> max `CONFIDENTIAL`
  - `STANDARD_RETENTION` -> max `INTERNAL`
  - `UNATTESTED` -> `NONE` (egress blocked)
- **Required Profile Fields**: `feature_eligibility_allowlist` (stateful endpoints such as `/v1/files` and hosted containers blocked by default), `implicit_caching_disabled_verified`, `abuse_monitoring_exception`, and `attestation_expires_at_utc` (expired attestation auto-downgrades to `UNATTESTED`).
- **Fail-Closed Pre-Egress Enforcement**: Any request exceeding the provider's attested ceiling, targeting a non-allowlisted feature, or carrying an expired attestation MUST fail closed with `C-DEC-003: HANDOFF_REJECTED`.

## 4. External Forget Escalation State Machine & Residual-Risk Disclosure
- **State Machine**: `PENDING -> WITHDRAWAL_SENT -> DELIVERY_ACKED -> ERASURE_ATTESTED | UNREACHABLE_RETRYING -> ESCALATED_SLA_BREACH -> POLICY_EXCEPTION_DISCLOSED`.
- **Mandatory SLAs**:
  - Initial withdrawal dispatch `<= 15m` from ForgetFence commit;
  - Exponential retry backoff schedule: `[60s, 300s, 900s, 3600s, 14400s, 43200s]`;
  - Maximum retry window `72h`, after which `UNREACHABLE_RETRYING` transitions to `ESCALATED_SLA_BREACH` alerting **Owner I**;
  - `7d` post-`DELIVERY_ACKED` without provider erasure proof escalates to `ESCALATED_SLA_BREACH`;
  - Formal subject/controller disclosure `<= 30d` (aligned with GDPR Art. 17(2)/19).
- **ExternalForgetResidualRiskDisclosure**: Emits `statement_code = ADAPTER_CLEARED_NOT_PROVIDER_ERASED` with `provider_physical_erasure_verified = false` unless the state reaches `ERASURE_ATTESTED`. A provider HTTP 200 withdrawal response MUST NEVER be treated as physical erasure proof.

## 5. Falsifiable Verification Gates
- `GATE-SEC15-EXT-01`: Verify `cache_salt` uses 4-tuple HMAC-SHA256 with zero plaintext `tenant_id` and blocks cross-tenant prefix sharing.
- `GATE-SEC15-EXT-02`: Verify `BYPASS_NO_STORE` triggers on `HIGH_SENSITIVITY`, within `max_kv_cache_ttl_sec` post-ForgetFence, unsupported salt, or `STANDARD_RETENTION`/`UNATTESTED`.
- `GATE-SEC15-EXT-03`: Verify expired `attestation_expires_at_utc` downgrades to `UNATTESTED` and triggers `C-DEC-003: HANDOFF_REJECTED`.
- `GATE-SEC15-EXT-04`: Verify stateful features (`/v1/files`, containers) not in `feature_eligibility_allowlist` are rejected pre-egress.
- `GATE-SEC15-EXT-05`: Verify escalation transitions follow exact backoff `[60s..43200s]`, `72h` unreachable escalation, `7d` post-ACK escalation, and `<= 30d` disclosure.
- `GATE-SEC15-EXT-06`: Verify `ADAPTER_CLEARED_NOT_PROVIDER_ERASED` keeps `provider_physical_erasure_verified = false` on HTTP 200 without `ERASURE_ATTESTED`.
