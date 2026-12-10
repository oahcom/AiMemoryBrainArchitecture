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
    source: "09-security-governance/policy-exception-breakglass-dual-control-and-expiry-contract.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/policy-exception-breakglass-dual-control-and-expiry-contract.md"
---
- Source: [`09-security-governance/policy-exception-breakglass-dual-control-and-expiry-contract.md`](../../../09-security-governance/policy-exception-breakglass-dual-control-and-expiry-contract.md)
- Source revision: 5f2d724fb766cad696024cd8eaa8d4c5efcfafbc

# Runtime `PolicyException`, Break-Glass Dual-Control & Automatic Fail-Closed Expiry Contract (`SEC17-06`)

- **Tracking Issue**: `#3501` (`SEC17-06`)
- **Stage 1 Zero-Collision Delivery**: Standalone security contract closing lifecycle, witness-precondition, dual-control, and non-waivable redline gaps in `09-security-governance/audit-and-exception-governance.md` and `09-security-governance/forget-retention-backup-and-erasure-policy.md` (Stage 2 back-links deferred until overlapping open PRs land).
- **Non-Overlap Boundary**: Orthogonal to `SEC15-06` (`#3451` forget/legal-hold dual-track isolation) and `PG4-01` (`#3423` DM-14 document approval invalidation).
- **Invariants**: `I-12`, `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`.
- **Owners**: Primary `Owner I`; Co-signers `Owner A`, `Owner D`.

## 1. `PolicyExceptionEnvelope` Closed Schema & Dual-Control Quorum

- **Required Fields**: `exception_id`, `idempotency_key` (`I-16`), `exception_class` (`RETENTION_EXTENSION_BOUNDED | DEGRADED_PREFLIGHT_WINDOW | EMERGENCY_FORENSIC_READ_SCOPED | KEY_GRACE_EXTENSION_BOUNDED`), `mode` (`STANDARD_EXCEPTION | BREAK_GLASS`), `target_scope_ref`, `non_waivable_invariants_checked: ["I-12", "I-13", "I-20"]`, `approver_quorum[]`, `activated_at_utc`, `expires_at_utc`, `audit_witness_receipt_ref` (aligned with `SEC17-02`), `postmortem_ticket_ref`.
- **Single-Tenant Explicit Scope**: `target_scope_ref` MUST bind a single explicit `tenant_id` and an explicit `operation_allowlist`; wildcard `*`, `ALL`, or cross-tenant scopes are rejected (`ERR_EXCEPTION_SCOPE_VIOLATION`).
- **M-of-N Cryptographic Dual Control**: `len(approver_quorum) >= 2` distinct natural-person principals spanning at least 2 independent governance roles; `requester` MUST NOT appear in `approver_quorum` (`ERR_SELF_APPROVAL_FORBIDDEN`, `ERR_QUORUM_INSUFFICIENT`).
- **Bounded TTL**: `BREAK_GLASS <= 72h [TO_VALIDATE]`, `STANDARD_EXCEPTION <= 30d [TO_VALIDATE]`; unexpiry or auto-renewal requests are rejected at admission.
- **Synchronous Witness Precondition**: Activation MUST commit synchronous audit persistence and advance the Witness checkpoint (`audit_witness_receipt_ref`) prior to entering `ACTIVE`.

## 2. `NonWaivableRedlineMatrix` (Evaluated Prior to Exception Lookup)

| Rule ID | Invariant / Dependency | Prohibited Action | Fail-Closed Error Code |
| --- | --- | --- | --- |
| `RL-01` | `I-12` | Promoting untrusted memory/data to instruction, policy, or approval authority | `ERR_REDLINE_I12_NON_WAIVABLE` |
| `RL-02` | `I-13` | Cross-tenant access or wildcard `*` scope expansion | `ERR_REDLINE_I13_NON_WAIVABLE` |
| `RL-03` | `I-20` | Silently resurrecting forgotten/tombstoned memory into active retrieval or context | `ERR_REDLINE_I20_NON_WAIVABLE` |
| `RL-04` | `AUDIT_UNAVAILABLE` | Activating or exercising any exception when audit sink or Witness checkpoint is unavailable/stale | `ERR_REDLINE_AUDIT_UNAVAILABLE` |

## 3. `AutomaticFailClosedExpiryAndPostMortemContract`

- **Per-Request PEP Verification**: On every guarded request, the Policy Enforcement Point (PEP) locally enforces `now_utc < expires_at_utc`; control-plane disconnection MUST fail closed deterministically at expiry, and clock skew exceeding `max_clock_skew_ms [TO_VALIDATE]` MUST also fail closed.
- **No Persistent Break-Glass Flags**: Auto-renewal and persistent configuration toggles are strictly prohibited.
- **Asymmetric 1-of-N Emergency Circuit-Breaker**: Any single authorized principal MAY transition an active exception to `REVOKED_EARLY` (propagation target `<= 30s [TO_VALIDATE]`), advancing the Witness checkpoint (revocation is strictly easier than activation).
- **Independent Post-Mortem Closure**: Every activated exception binds a `postmortem_ticket_ref` requiring closure by an independent reviewer (`reviewer != requester` and `reviewer not in approver_quorum`) within `BREAK_GLASS <= 5d [TO_VALIDATE]` / `STANDARD_EXCEPTION <= 14d [TO_VALIDATE]`; overdue scopes block new exception admissions (`ERR_POSTMORTEM_OVERDUE_BLOCK`).

## 4. Falsifiable Acceptance Gates (`GATE-SEC17-06-01`..`06`)

1. **`GATE-SEC17-06-01`**: Self-approval, single-approver (`len < 2`), or same-role dual-signature envelopes are 100% rejected (`ERR_SELF_APPROVAL_FORBIDDEN` / `ERR_QUORUM_INSUFFICIENT`).
2. **`GATE-SEC17-06-02`**: Wildcard `tenant_id: "*"`, `operation_allowlist: ["*"]`, or cross-tenant token exercise returns `ERR_EXCEPTION_SCOPE_VIOLATION` / `ERR_REDLINE_I13_NON_WAIVABLE`.
3. **`GATE-SEC17-06-03`**: Injecting `I-12` elevation or `I-20` forgotten-memory recall under an active `BREAK_GLASS` token returns `ERR_REDLINE_I12_NON_WAIVABLE` / `ERR_REDLINE_I20_NON_WAIVABLE`.
4. **`GATE-SEC17-06-04`**: Audit sink timeout or stale `witness_checkpoint_seq` blocks activation with `ERR_REDLINE_AUDIT_UNAVAILABLE` and never transitions to `ACTIVE`.
5. **`GATE-SEC17-06-05`**: Missing `expires_at_utc`, over-limit TTL, or auto-renewal is rejected; under control-plane partition at `now_utc == expires_at_utc + 1ms`, PEP rejects locally 100%.
6. **`GATE-SEC17-06-06`**: 1-of-N `REVOKED_EARLY` advances Witness, original-approver self-closure of post-mortem is rejected, all numeric durations/SLAs carry `[TO_VALIDATE]` (`I-22`), and `docs/{en,zh-CN}/` maintain 1:1 parity (`I-23`/`I-24`).
