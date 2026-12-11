---
document_metadata:
  domain: architecture
  role: normative-standard
  steward: "Owner A (System Architecture / Release Governance)"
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
        - "14-ai-development/work-items/AID-2027-524/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "English mirror synchronized 1:1 with canonical root blob SHA e85d164ad263a1b5fba92ef92458ec199723c684 for Issue #3728 (AID-2027-524)."
    usage_status: Active
    modification_status: Pending-Reapproval
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: "00-governance/governance-register-anchor-refresh-and-object-reconciliation-contract.md"
    en: null
    zh-CN: "docs/zh-CN/00-governance/governance-register-anchor-refresh-and-object-reconciliation-contract.md"
---

# Governance Register Append-Only Anchor-Refresh, Object-Level Reconciliation & 6-State Epistemic Migration Contract

- Source: [Normative source specification](../../../00-governance/governance-register-anchor-refresh-and-object-reconciliation-contract.md)
- Source revision: e85d164ad263a1b5fba92ef92458ec199723c684
- **Work Item:** `AID-2027-524` (Refs `#3728`, Wave `PG7-05`)
- **Primary Owner:** Owner A (System Architecture / Release Governance); co-signatories Owners B–I
- **Related Invariants:** `I-05`, `I-14`, `I-15`, `I-22`, `I-23`, `I-24` (strictly within `I-01`–`I-24`; zero invariants beyond `I-01`–`I-24`)
- **Delegation Boundaries:** `PG3 #3396` (governance metadata umbrella & base register layout); `PG5 #3480` (validation lifecycle & calibration approval gates)

## 1. Context & Empirical Baseline Defects

1. `00-governance/reports/f06-object-reconciliation.md` (reconciliation report section) records real `body_sha256` drift on Issue `#266` (`d9841460... -> aaa599cc...`) without an append-only anchor-refresh ledger, 7 `msg_sha256` collision groups spanning 25 rows, and retraction of a stale "14 unassigned PRs" claim in favor of 12 `PROPOSED` PRs (`#48`, `#271-#281`).
2. `00-governance/bilingual-governance-migration-register.md` (migration-debt section) leaves migration-debt vs. exemption boundaries ambiguous.
3. `00-governance/registry-migration/policy.md` (epistemic migration rules) lacks explicit prohibitions against silent downgrades and comment-based field reconstruction across the 6-state epistemic migration model.

## 2. Append-Only Anchor-Refresh Ledger (`anchor_refresh_entry`)

1. Historical anchor digests MUST NOT be overwritten in place; any Issue or document anchor change (such as `#266` `body_sha256` drift) MUST be recorded as an append-only `anchor_refresh_entry`.
2. Each `anchor_refresh_entry` MUST preserve `prior_body_sha256`, `new_body_sha256`, and all four RFC 3339 UTC timestamps (`observed_at_utc`, `effective_at_utc`, `recorded_at_utc`, `adjudicated_at_utc`, per `I-15`).
3. Every entry MUST declare the closed classification-isolation enum `UNCHANGED | REFERRED_OUT` and MUST NOT smuggle classification changes during anchor refresh (`ERR-PG705-A01..A04`).

## 3. Git Object-Level Reconciliation & Immutable Retraction (`ObjectReconciliationRecord`)

1. The sole primary key of `ObjectReconciliationRecord` MUST be the 40-hex Git commit/object `sha`; joining or merging records by `msg_sha256` MUST NOT be permitted.
2. State transitions MUST follow `UNASSIGNED -> PROPOSED -> REGISTERED`, and promotion to `REGISTERED` MUST require Owner A sign-off with `Accountable_Owner != NOT_ASSIGNED`.
3. Historical assertions MUST NOT be deleted in place; withdrawals MUST append an immutable `retraction_record` carrying `retracts_record_id`, `retraction_reason_code`, `evidence_ref`, and `retracted_at_utc`.
4. Every reconciliation record MUST enforce `MIGRATION_DEBT_NOT_EXEMPTION` (`ERR-PG705-B01..B04`); migration debt MAY be tracked for remediation scheduling but MUST NOT be treated as a rule exemption.

## 4. 6-State Epistemic Migration Closed Contract (`epistemic_migration_contract`)

1. Migration batches MUST preserve the closed 6-state epistemic set (`KNOWN`, `KNOWN_EMPTY`, `UNKNOWN`, `UNDECIDED`, `UNCONFIRMED`, `NOT_APPLICABLE`) and MUST NOT perform any of six prohibited silent distortions (`ERR-PG705-E01..E07`):
2. `UNKNOWN` MUST NOT be silently converted to `NOT_APPLICABLE`, and `UNCONFIRMED` MUST NOT be silently downgraded to `UNKNOWN`.
3. Combined `ARCH/R3` records MUST NOT be split without explicit adjudication, and `executed_prompt_sha256` MUST NOT be aliased as another artifact's digest.
4. Explicit `Accountable_Owner` MUST NOT be replaced by `attribution`-inferred fallback, and structured governance fields MUST NOT be reconstructed from YAML trailing `#` comments.

## 5. Fail-Closed Error Codes

| Error Code | Trigger Condition | Mandatory Disposition |
| --- | --- | --- |
| `ERR-PG705-A01..A04` | In-place anchor overwrite / missing 4-axis UTC timestamps / unauthorized classification change / broken chain head | Reject anchor-ledger write |
| `ERR-PG705-B01..B04` | Non-40-hex `sha` key or `msg_sha256` join / `NOT_ASSIGNED` promoted to `REGISTERED` / deletion without `retraction_record` / debt treated as exemption | Block reconciliation ingest |
| `ERR-PG705-E01..E07` | Violation of closed 6-state set or any of the 6 silent-tampering bans | Fail-closed reject migration batch |

## 6. Falsifiable Acceptance Gates (`GATE-PG7-05-01..06`)

1. `GATE-PG7-05-01`: Append-only anchor refresh and 4-axis RFC 3339 UTC timestamp completeness check (reproducing `#266` drift).
2. `GATE-PG7-05-02`: 40-hex Git `sha` primary-key uniqueness and `msg_sha256` join ban test (covering the 7-group / 25-row collision baseline).
3. `GATE-PG7-05-03`: `PROPOSED -> REGISTERED` Owner A sign-off and non-`NOT_ASSIGNED` enforcement check.
4. `GATE-PG7-05-04`: Immutable `retraction_record` audit chain and `MIGRATION_DEBT_NOT_EXEMPTION` assertion check.
5. `GATE-PG7-05-05`: Negative-vector coverage for all 6 silent-tampering bans (MUST return `ERR-PG705-E01..E07`).
6. `GATE-PG7-05-06`: Bilingual mirror 1:1:1 parity check (`I-23`/`I-24`).
