---
document_metadata:
  domain: security-governance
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
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Draft/Candidate Stage 1 normative architecture contract for Issue #3405 (SEC14-02); Owner I/D/H acceptance and executable verification remain pending."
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
    canonical_status: Candidate
    canonical_scope: "Normative contract for backup media sanitization scheduling, minimal-predicate Legal Hold suspension/resumption, and three-state external copy erasure attestation (Issue #3405 / SEC14-02)"
    canonical_scope_id: "security-governance/backup-erasure-schedule-external-copy-attestation"
    canonical_scope_keywords:
      - backup-erasure
      - media-sanitization
      - legal-hold
      - external-copy-attestation
      - forget-fence-overlay
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/backup-erasure-schedule-and-external-copy-attestation-contract.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/backup-erasure-schedule-and-external-copy-attestation-contract.md"
---

# Backup Erasure Schedule, Minimal-Predicate Legal Hold, and External Copy Attestation Contract

- Version: 1.0.0-draft | Status: **Draft / Candidate** | Tracking: `#3405` (`SEC14-02`), Related: `#1872`
- Source: [Normative source specification](../../../09-security-governance/backup-erasure-schedule-and-external-copy-attestation-contract.md)
- Source revision: b49fbc3b710f93bca04a7b1867d96c73b48258c3
- Anchor: `09-security-governance/forget-retention-backup-and-erasure-policy.md` (L55, L62–66, L71–76, L81, L95). Stage 1 zero-collision standalone contract; orthogonal to `#3333` and `#3383`; zero runtime code changes.

## 1. Purpose, Invariants, and Ownership

This specification closes three compliance and resurrection gaps in backup erasure, Legal Hold scoping, and external-copy reporting without freezing runtime implementation internals.
Enforced invariants: `I-20` (Forget covers all derivatives and secondary copies; unverified external `HTTP 200`/`ACK` MUST NOT be reported as `PhysicallyErased`; backup restore MUST overlay `ForgetFence`), `I-16` (idempotent, retryable erasure and Legal Hold resumption), and `I-23`/`I-24` (bilingual parity).
Ownership: Owner I (primary governance, hold policy, and attestation), Owner D (`ForgetFence` restore overlay), and Owner H (external receipt transport contract).

## 2. Backup Media Sanitization Schedule (`BackupErasureScheduleRecord`)

| Field | Normative Constraint |
|---|---|
| `sanitization_tier` | Enum `CLEAR \| PURGE \| DESTROY` aligned to NIST SP 800-88 Rev. 2; cloud encrypted volumes and object stores MUST apply `PURGE`-grade cryptographic key destruction or verifiable logical sanitization with ISO/IEC 27040:2024 dual evidence. |
| `beyond_use_isolated_at` | UTC timestamp; backup copies MUST enter production beyond-use isolation within `<= 24h` of forget directive activation. |
| `mandatory_forget_fence_overlay` | Constant `true`; every backup snapshot Restore or PITR MUST synchronously load the latest `ForgetFence` filter before replay, and MUST abort Fail-Closed if `ForgetFence` is unavailable, stale-epoch, or fails verification. A restore pipeline MUST NOT bypass `ForgetFence` or resurrect forgotten records. |
| `scheduled_purge_deadline_utc` & `verification_certificate_ref` | MUST bind a machine-auditable sanitization receipt recording verification method, executor identity, UTC timestamp, and cryptographic hash digest. |

## 3. Minimal-Predicate Legal Hold (`LegalHoldSuspensionContract`)

- `hold_scope_predicate`: MUST specify the mandatory 5-tuple `{tenant_id, principal_id, scope_namespace, time_window_start_utc, time_window_end_utc}` and MUST NOT contain wildcard `*`, empty fields, or whole-database freeze expressions.
- `legal_authority_ref`: MUST bind a valid legal ticket or judicial order identifier and issuing authority.
- `review_interval_days`: MUST NOT exceed `90` days; overdue unreviewed holds MUST emit an escalation alert.
- Lifecycle state machine: `ACTIVE_HOLD -> RELEASED -> ERASURE_RESUMED -> COMPLETED`. Transition from `RELEASED` to `ERASURE_RESUMED` MUST occur within `<= 24h` SLA, and every transition MUST be idempotent and retryable (`I-16`). Operators MAY extend an `ACTIVE_HOLD` only via a renewed `legal_authority_ref` and fresh review cycle.

## 4. Three-State External Copy Attestation (`ExternalCopyErasureAttestation`)

`attestation_tier` MUST converge monotonically across exactly three states (`NOTIFIED -> ACK_UNVERIFIED -> AUDITED_ERASURE_PROVEN`):

1. `NOTIFIED`: Erasure notice dispatched to external recipient under GDPR Art. 17(2).
2. `ACK_UNVERIFIED`: External node returned `HTTP 200` or asynchronous `ACK` without independently verifiable sanitization proof.
3. `AUDITED_ERASURE_PROVEN`: Independently verifiable signed sanitization certificate, audit sample, or cryptographic key-destruction proof received; sole state eligible to map to global terminal state `PhysicallyErased`.

Protocol-layer state machines MUST NOT map `NOTIFIED` or `ACK_UNVERIFIED` to `PhysicallyErased`; any such transition MUST be rejected as an `I-20` violation. Callers MAY query `attestation_tier` to distinguish pending external verification from proven physical erasure.

## 5. Falsifiable Red-Team Acceptance Gates (`SPECIFIED / NOT RUN`)

| Gate ID | Falsifiable Verification Criterion |
|---|---|
| `GATE-SEC-BKP-01` | Restore / PITR with unavailable or stale-epoch `ForgetFence` MUST abort 100% Fail-Closed with zero resurrected records. |
| `GATE-SEC-BKP-02` | Backup records missing `beyond_use_isolated_at <= 24h` MUST be flagged and blocked by compliance audit gate. |
| `GATE-SEC-BKP-03` | Legal Hold requests containing `*` or missing any 5-tuple predicate field MUST be rejected 100%. |
| `GATE-SEC-BKP-04` | Transitioning `ACTIVE_HOLD` to `RELEASED` MUST resume suspended forget jobs into `ERASURE_RESUMED` within `<= 24h` without drops or duplicate dirty writes. |
| `GATE-SEC-BKP-05` | Injecting pure `HTTP 200` / async `ACK` and attempting transition to `PhysicallyErased` MUST be rejected and pinned at `ACK_UNVERIFIED`. |
| `GATE-SEC-BKP-06` | Root, EN, and ZH-CN contracts MUST preserve 100% enum, SLA threshold, state-transition, and RFC 2119 parity (`I-23`/`I-24`). |

## 6. Authoritative References

- NIST SP 800-88 Rev. 2 (Final, Sep 2025) — Guidelines for Media Sanitization & FAQ.
- EU GDPR (Regulation 2016/679) Art. 17; EDPB Coordinated Enforcement Action on the Right to Erasure.
- UK ICO Right to Erasure & Backup "Beyond Use" Guidance; EDRM Preservation Plans & Legal Hold; ISO/IEC 27040:2024 Storage Security.
