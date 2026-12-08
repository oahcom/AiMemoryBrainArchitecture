---
document_metadata:
  steward: "Owner I (Security & Governance)"
  domain: security-governance
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Owner I (Security & Governance)"
      decision_date: "2026-12-09"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3146"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-09"
      last_verification_note: "English mirror of audit and exception governance contract (#3146)."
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
    source: "09-security-governance/audit-and-exception-governance.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/audit-and-exception-governance.md"
---
# Audit and Exception Governance

- Source: [Normative source specification](../../../09-security-governance/audit-and-exception-governance.md)
- Source revision: 462fd4960bd1faed181dc68e5655ba1042b81b54
- Chinese counterpart: [审计与例外治理规范](../../zh-CN/09-security-governance/audit-and-exception-governance.md)

**Authority & Scope:** Normative audit-ledger and time-bounded exception governance contract under `09-security-governance/` tracking Issue #3146 (Parent Umbrella #1872; related: #2915, #3064). Satisfies the pre-signoff reference in `security-and-identity-overview.md` without modifying existing `09-security-governance/` files owned by concurrent PRs.

## 1. Mandatory Append-Only Audit Ledger Contract

All security-critical decisions (canonical memory writes, Forget fence issuance, restore activation/quarantine, key rotation/revocation, permission grants/revocations, and exception approvals) MUST emit an append-only audit record:

1. **Minimum Required Fields:** `audit_id`, `occurred_at_utc`, `principal_ref`, `actor_ref`, `action`, `resource_ref`, `scope_refs`, `permission_epoch`, `decision` (`ALLOW | DENY | QUARANTINE`), `reason_code`, and `policy_version`.
2. **Zero Protected Payload Leakage:** Audit records MUST NOT contain raw memory content, unredacted secrets, bearer tokens, or private keys; references MUST use opaque IDs and content digests.
3. **Fail-Closed Audit Write Semantics:** On an allow/mutation path, failure to durably record the mandatory audit entry MUST fail closed (`AUDIT_UNAVAILABLE`) and abort the operation. On a deny/reject path, failure to write the audit entry MUST preserve the original deterministic rejection code and increment the mandatory `security_audit_write_failure_total` alert metric.

## 2. Exception Governance and Anti-Permanent-Waiver Rules

Security exceptions (e.g., temporary legacy compatibility waivers or offline physical-erasure residual exceptions) are strictly bounded and auditable:

1. **Named Approver & Provenance Binding:** Every exception MUST record an explicit named `approver_identity` (Owner I + domain Owner co-sign for R3 boundaries), `rationale`, `affected_scope`, `mitigating_controls`, and exact `expires_at_utc`. Permanent or open-ended exceptions are strictly prohibited.
2. **Automatic Fail-Closed Expiry:** When `current_time_utc >= expires_at_utc` or when `revocation_status == REVOKED`, the exception MUST cease to apply automatically and fail closed (`EXCEPTION_EXPIRED` / `EXCEPTION_REVOKED`). Renewal requires a new append-only approval record (`DG-OPEN-02`), never silent in-place extension.
3. **Residual Forget Exception Constraints:** Residual offline-carrier exceptions MUST bind to a specific `forget_fence_generation`, carry an asymmetric signed evidence envelope with `key_id` (eliminating single-fingerprint symmetric lock-in), and enforce mandatory Fence-out quarantine upon target reconnection.

## 3. Falsifiable Audit and Exception Acceptance Vectors

| Vector ID | Scenario | Expected Fail-Closed Outcome |
|---|---|---|
| `AUD-EX-01` | Mandatory audit sink unavailable during a `VALIDATED` memory write or grant | Operation aborted fail-closed with `AUDIT_UNAVAILABLE`; zero state mutation. |
| `AUD-EX-02` | Exception record omits `expires_at_utc` or specifies an unbounded expiry | Exception admission rejected fail-closed with `EXCEPTION_UNBOUNDED_REJECTED`. |
| `AUD-EX-03` | Request relies on an expired exception (`now >= expires_at_utc`) | Fail-closed rejection with `EXCEPTION_EXPIRED`; zero silent grace pass-through. |
| `AUD-EX-04` | Audit payload contains raw secret or memory text | Redaction/schema gate rejects or strips protected content before sink write; zero leakage. |
