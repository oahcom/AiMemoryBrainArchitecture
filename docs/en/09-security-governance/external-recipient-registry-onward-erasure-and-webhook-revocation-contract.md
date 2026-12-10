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
    source: "09-security-governance/external-recipient-registry-onward-erasure-and-webhook-revocation-contract.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/external-recipient-registry-onward-erasure-and-webhook-revocation-contract.md"
---

- Source: [09-security-governance/external-recipient-registry-onward-erasure-and-webhook-revocation-contract.md](../../../09-security-governance/external-recipient-registry-onward-erasure-and-webhook-revocation-contract.md)
- Source revision: 50d1e168c76fffb80b15664bc800307eeb803ba1

# External Recipient Registry, Onward Erasure Signed Receipts & Egress Circuit-Breaker Revocation Contract (`SEC18-06`)

- **Tracking Issue**: `#3559` (`SEC18-06`, closes `external-recipient proof OPEN`)
- **Stage 1 Zero-Collision Delivery**: Standalone security contract closing onward external-recipient erasure proof gaps in `09-security-governance/forget-retention-backup-and-erasure-policy.md`, `09-security-governance/global-forget-target-inventory-and-completion-evidence.md`, and `09-security-governance/scope-and-revocation-policy.md` (Stage 2 back-links deferred until overlapping open PRs land).
- **Non-Overlap Boundary**: Explicitly delegates inference-provider KV-cache/ZDR erasure to `SEC15-05` (`#3450`) and GDPR Art. 15/20 DSAR self-service export to `SEC16-06` (`#3489`).
- **Invariants**: `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`.
- **Owners**: Primary `Owner I`; Co-sign `Owner H`, `Owner C`, `Owner D`, `Owner G`, `Owner A`.

## 1. `ExternalRecipientRegistryEntry`

- `recipient_class ∈ {WEBHOOK, SYNC_TARGET, ANALYTICS_PROCESSOR, THIRD_PARTY_STORAGE, ONWARD_SUBPROCESSOR, HUMAN_EXPORT_CHANNEL}`.
- **Scope Boundary Locks**: `is_inference_provider: false`, `is_dsar_self_service_export: false`.
- **Network Security**: HTTPS only, `allow_redirects: false`, `dns_pinning_required: true`, strict block on private/loopback/link-local/IMDS CIDRs (mitigating `CVE-2021-22214`, `CVE-2026-29606`, `CVE-2026-136347`).
- Timing parameters (`I-22`): `erasure_sla_seconds [TO_VALIDATE]`, `max_receipt_clock_skew_seconds [TO_VALIDATE]`.

## 2. `OnwardErasureDispatchEnvelope` & `SignedErasureReceipt`

- **6-State `RecipientErasureState`**: `PENDING_DISPATCH | DISPATCHED_AWAITING_RECEIPT | VERIFIED_CONFIRMED | UNKNOWN | POLICY_EXCEPTION | REVOKED_UNVERIFIED`.
- **No Bare HTTP 200 OK Confirmation**: A bare HTTP `200 OK` MUST NEVER advance state to `VERIFIED_CONFIRMED`. Confirmation requires a raw-byte cryptographic receipt conforming to RFC 9421 or Standard Webhooks satisfying:
  - Explicit signature-algorithm allowlist (unknown `auth_algo` fails closed, mitigating `CVE-2026-73314`).
  - Anti-replay `receipt_id` and clock-skew window validation.
  - Complete coverage of dispatched targets in `erased_selector_digests`.

## 3. `EgressCircuitBreakerRevocation` & `HumanExportBoundaryRecord`

- **Circuit-Breaker Thresholds** (all `[TO_VALIDATE]`, `I-22`): `consecutive_erasure_failures >= 3`, `invalid_signature_attempts >= 1`, `ssrf_or_redirect_violations >= 1`, `block_new_egress_within_seconds <= 60`.
- **`HumanExportBoundaryRecord`**: Hard-locked `revocable_technically: false` and terminal state restricted strictly to `POLICY_EXCEPTION` (`VERIFIED_CONFIRMED` forbidden).
- **Fail-Closed Error Codes**: `ERR_EXT_RECIPIENT_UNREGISTERED`, `ERR_EXT_SCOPE_DELEGATION_VIOLATION`, `ERR_EXT_SSRF_BLOCKED_IP`, `ERR_EXT_REDIRECT_FORBIDDEN`, `ERR_EXT_RECEIPT_ALGO_UNSUPPORTED`, `ERR_EXT_RECEIPT_SIG_INVALID`, `ERR_EXT_RECEIPT_SELECTOR_MISMATCH`, `ERR_EXT_HUMAN_EXPORT_CONFIRMED_FORBIDDEN`, `ERR_EXT_RECIPIENT_REVOKED_EGRESS_DENIED`.

## 4. Falsifiable Red-Team Verification Gates (`GATE-SEC18-06-01..06`)

- `GATE-SEC18-06-01`: Unregistered recipients or redirecting/private-IP webhooks return `ERR_EXT_RECIPIENT_UNREGISTERED` / `ERR_EXT_REDIRECT_FORBIDDEN` / `ERR_EXT_SSRF_BLOCKED_IP` and trip the egress circuit breaker.
- `GATE-SEC18-06-02`: Bare HTTP `200 OK` or unsupported-algorithm receipts remain `DISPATCHED_AWAITING_RECEIPT` or return `ERR_EXT_RECEIPT_ALGO_UNSUPPORTED` (never `VERIFIED_CONFIRMED`).
- `GATE-SEC18-06-03`: Forged receipts with missing `erased_selector_digests` or invalid signatures return `ERR_EXT_RECEIPT_SELECTOR_MISMATCH` / `ERR_EXT_RECEIPT_SIG_INVALID`.
- `GATE-SEC18-06-04`: Attempting to transition `HUMAN_EXPORT_CHANNEL` to `VERIFIED_CONFIRMED` returns `ERR_EXT_HUMAN_EXPORT_CONFIRMED_FORBIDDEN`.
- `GATE-SEC18-06-05`: Revoked recipients attempting new egress receive `ERR_EXT_RECIPIENT_REVOKED_EGRESS_DENIED` within SLA.
- `GATE-SEC18-06-06`: 100% EN/zh-CN mirror parity (`I-23`/`I-24`) with all uncalibrated parameters marked `[TO_VALIDATE]` (`I-22`).

## 5. Primary Normative References

- [GDPR (EU) 2016/679 — Articles 17 & 19](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:02016R0679-20160504)
- [CJEU Case C-129/21 (Proximus NV)](https://eur-lex.europa.eu/legal-content/EN/TXT/PDF/?uri=CELEX:62021CJ0129)
- [IETF RFC 9421 — HTTP Message Signatures](https://www.rfc-editor.org/info/rfc9421/)
- [Standard Webhooks Specification](https://github.com/standard-webhooks/standard-webhooks/blob/main/spec/standard-webhooks.md)
- [NVD — CVE-2026-73314](https://nvd.nist.gov/vuln/detail/CVE-2026-73314)
