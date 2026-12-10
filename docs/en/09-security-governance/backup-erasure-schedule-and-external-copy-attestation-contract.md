---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance (candidate Pure-Arch companion contract; Owner adjudication pending; no runtime implementation asserted)"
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
        - "AID-2027-157; candidate Pure-Arch companion contract; no normative Owner approval asserted"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate Pure-Arch companion contract; Owner approval and implementation verification are pending."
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
    canonical_scope: "SEC14-02 backup media sanitization schedule, minimal-predicate Legal Hold suspension/resumption, and three-tier external copy erasure attestation companion contract"
    canonical_scope_id: "security-governance/backup-erasure-schedule-and-external-copy-attestation-contract"
    canonical_scope_keywords:
      - "backup-sanitization"
      - "legal-hold"
      - "external-copy-attestation"
      - "forget-fence"
      - "sec14-02"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/backup-erasure-schedule-and-external-copy-attestation-contract.md"
---

# Backup Erasure Schedule, Minimal-Predicate Legal Hold, and External Copy Attestation Contract (SEC14-02)

- Source: [Normative source specification](../../../09-security-governance/backup-erasure-schedule-and-external-copy-attestation-contract.md)
- Source revision: 4fcd271d310db8bbaa47f4636fc4c84f2c8089fa

> **Candidate Pure-Arch Companion Contract**: Pending Owner adjudication. Preserves invariants `I-01`–`I-24` (zero `I-25`, zero `crates/**`).

## 1. Scope, Baseline Anchors, and Zero-Collision Boundary

This Pure-Arch companion contract closes the `SEC14-02` compliance and anti-resurrection gaps tracked by Issue `#3405` (Parent Umbrella `#1872`, invariants `I-16`, `I-20`, `I-23`, `I-24`). It strictly preserves the 24 frozen architectural invariants (`I-01`–`I-24`), does not introduce any new invariant identifier, and does not modify runtime code (`crates/**`).

- **Anchored upstream baseline**: `09-security-governance/forget-retention-backup-and-erasure-policy.md` (L55, L62–66, L71–76, L81, L95).
- **Zero-collision boundary**: Direct edits to `forget-retention-backup-and-erasure-policy.md` are deferred until concurrent open PRs on that file land; this standalone companion contract is 100% file-disjoint from all concurrent PRs.
- **Primary owners**: Owner I (Lead: erasure governance, sanitization tiers, external attestation) + Owner D (`ForgetFence` restore overlay) + Owner H (external receipt transport contract).

## 2. Threat Model and Gap Closure Summary

1. **Unbounded backup "beyond use" isolation and restore resurrection**: Existing policy mandates periodic backup rotation without binding NIST SP 800-88 Rev. 2 sanitization tiers, a hard `<= 24h` beyond-use isolation SLA, or Fail-Closed abort when `ForgetFence` is unavailable during Restore/PITR.
2. **Over-broad or zombie Legal Holds**: Without a mandatory minimal-scope predicate, wildcard `*` holds can freeze entire repositories and stall lawful erasure indefinitely.
3. **False `PhysicallyErased` reporting on external copies (`I-20` violation)**: Downstream third-party or external retrieval replicas returning `HTTP 200` or asynchronous `ACK` MUST NOT be promoted to `PhysicallyErased` without independently verifiable sanitization or cryptographic key-destruction proof.

## 3. Field-Level Normative Contracts

### 3.1 `BackupErasureScheduleRecord`

Every backup medium or immutable snapshot carrying subject memory data MUST maintain a machine-auditable `BackupErasureScheduleRecord`:

| Field | Type / Constraint | Normative Rule |
| --- | --- | --- |
| `sanitization_tier` | `CLEAR \| PURGE \| DESTROY` | Strictly mapped to NIST SP 800-88 Rev. 2. Cloud encrypted volumes and object storage MUST use `PURGE`-grade cryptographic key destruction or verifiable logical sanitization backed by ISO/IEC 27040:2024 dual evidence. |
| `beyond_use_isolated_at` | RFC 3339 UTC timestamp | Hard SLA: MUST complete "beyond production use" isolation within `<= 24h` from effective Forget instruction timestamp. |
| `mandatory_forget_fence_overlay` | Constant `true` | Every snapshot Restore or PITR MUST synchronously load the latest `ForgetFence` filter prior to replay. If `ForgetFence` is unreachable, stale, or fails signature verification, Restore MUST **Fail-Closed abort** with zero forgotten records resurrected. |
| `scheduled_purge_deadline_utc` | RFC 3339 UTC timestamp | Bounded deterministic media purge deadline; missed deadlines trigger P0 compliance escalation. |
| `verification_certificate_ref` | Immutable digest/URI | Binds machine-verifiable sanitization receipt (method, executor identity, UTC timestamp, cryptographic hash). |

### 3.2 `LegalHoldSuspensionContract`

A Legal Hold MAY suspend erasure strictly within a minimal, bounded, auditable envelope:

- **`hold_scope_predicate` (Mandatory 5-tuple)**: `{tenant_id, principal_id, scope_namespace, time_window_start_utc, time_window_end_utc}`. **Wildcards (`*`), empty strings, or whole-store/whole-tenant freezes are strictly prohibited** and MUST be rejected at admission.
- **`legal_authority_ref`**: MUST bind a legal ticket / judicial order identifier and issuing authority identity.
- **`review_interval_days`**: Hard upper bound `<= 90` days; overdue review automatically raises an escalation alert without extending scope.
- **Idempotent State Machine (`I-16`)**: `ACTIVE_HOLD -> RELEASED -> ERASURE_RESUMED -> COMPLETED`.
  - Transition from `RELEASED` to `ERASURE_RESUMED` MUST automatically resume queued Forget operations within `<= 24h` SLA.
  - All transitions MUST be idempotent and retry-safe with zero dropped erasure jobs and zero duplicate dirty writes.

### 3.3 `ExternalCopyErasureAttestation` (Strict Three-Tier Monotonic Convergence)

To uphold `I-20` and GDPR Art. 17(2) auditability, external copy erasure status MUST converge monotonically across exactly three tiers:

| Tier | Semantics | Allowed Mapping to Global `PhysicallyErased` |
| --- | --- | --- |
| 1. `NOTIFIED` | Erasure notification dispatched to external controller/replica. | **PROHIBITED** (hard protocol rejection) |
| 2. `ACK_UNVERIFIED` | External endpoint returned `HTTP 200` or asynchronous `ACK` without independent sanitization proof. | **PROHIBITED** (hard protocol rejection) |
| 3. `AUDITED_ERASURE_PROVEN` | Signed sanitization certificate, independent sampling audit, or verified cryptographic key-destruction proof received. | **ALLOWED** |

Any state transition attempting to map `NOTIFIED` or `ACK_UNVERIFIED` directly to `PhysicallyErased` MUST be rejected as an `I-20` violation.

## 4. Falsifiable Red-Team Acceptance Gates (`GATE-SEC-BKP-01..06`)

| Gate ID | Verification Scenario | Pass Criterion |
| --- | --- | --- |
| `GATE-SEC-BKP-01` | Restore / PITR while `ForgetFence` is unreachable or returns a stale epoch | 100% Fail-Closed abort; zero forgotten records resurrected |
| `GATE-SEC-BKP-02` | Backup record missing `beyond_use_isolated_at` beyond `24h` post-Forget | Compliance audit gate flags red and blocks closure |
| `GATE-SEC-BKP-03` | Legal Hold request containing `*` or omitting any of the 5 predicate fields | 100% admission rejection |
| `GATE-SEC-BKP-04` | Transition `ACTIVE_HOLD -> RELEASED` with queued Forget tasks and retry faults | Queued tasks enter `ERASURE_RESUMED` within `<= 24h`; zero lost jobs, zero dirty writes (`I-16`) |
| `GATE-SEC-BKP-05` | External replica returns plain `HTTP 200 ACK` and caller attempts `PhysicallyErased` promotion | Protocol rejects promotion and locks state at `ACK_UNVERIFIED` (`I-20`) |
| `GATE-SEC-BKP-06` | Bilingual parity audit across root, `docs/en`, and `docs/zh-CN` | 100% parity on field enums, SLA thresholds, and state transitions (`I-23`/`I-24`) |

## 5. Authoritative References

- NIST SP 800-88 Rev. 2 (Guidelines for Media Sanitization)
- ISO/IEC 27040:2024 (Storage Security)
- GDPR Article 17(2) & EDPB Coordinated Enforcement Framework on Right to Erasure
