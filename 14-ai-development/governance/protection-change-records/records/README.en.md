---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference:
        - "Issue #1946 (AID-2026-552)"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-12-09"
      last_verification_note: "Append-only branch-protection change records ledger verified against Issue #1946."
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Branch Protection Change Records Ledger (PCR-2026-001 through PCR-2026-004)

This file stores the append-only YAML frontmatter (`pcr_records`) for historical and future branch-protection changes on `oahcom/AiMemoryBrainArchitecture`, verified fail-closed with bilingual parity by `scripts/governance/check_protection_change_records.py`.

```yaml pcr-ledger
pcr_records:
  - record_id: PCR-2026-001
    schema_version: 1
    repository: oahcom/AiMemoryBrainArchitecture
    branch: main
    observed_window_utc: "2026-11-28T00:00:00Z..2026-11-30T23:59:59Z"
    change_type: strict_status_checks_drift
    attribution_status: unattributable
    actor: null
    work_item_id: null
    reconciliation_pr: null
    before_state:
      strict: true
    after_state:
      strict: true
      observed_sequence:
        - true
        - false
        - true
    evidence_refs:
      - "Issue #1946: strict drifted true -> false -> true between 2026-11-28 and 2026-11-30"
      - "GET /orgs/oahcom/audit-log returns HTTP 404 on personal account"
    rationale: "Historical live drift recorded honestly as unattributable because GitHub personal accounts do not expose org audit logs."
  - record_id: PCR-2026-002
    schema_version: 1
    repository: oahcom/AiMemoryBrainArchitecture
    branch: main
    observed_window_utc: "2026-11-30T00:00:00Z..2026-12-01T00:00:00Z"
    change_type: required_contexts_expansion
    attribution_status: unattributable
    actor: null
    work_item_id: null
    reconciliation_pr: "#1795"
    before_state:
      required_context_count: 16
    after_state:
      required_context_count: 19
    evidence_refs:
      - "Issue #1946: required contexts grew 16 -> 19 without a pre-change protection record"
      - "PR #1795: post-hoc fingerprint baseline reconciliation"
    rationale: "Historical required-context expansion reconciled after the fact by PR #1795; original protection mutation actor is unattributable."
  - record_id: PCR-2026-003
    schema_version: 1
    repository: oahcom/AiMemoryBrainArchitecture
    branch: main
    observed_window_utc: "2026-11-30T00:00:00Z..2026-12-01T08:00:00Z"
    change_type: required_contexts_expansion
    attribution_status: unattributable
    actor: null
    work_item_id: null
    reconciliation_pr: "#1863"
    before_state:
      required_context_count: 19
    after_state:
      required_context_count: 22
    evidence_refs:
      - "Issue #1946: required contexts grew 19 -> 22 without a pre-change protection record"
      - "PR #1863: post-hoc fingerprint baseline reconciliation"
    rationale: "Historical required-context expansion reconciled after the fact by PR #1863; original protection mutation actor is unattributable."
  - record_id: PCR-2026-004
    schema_version: 1
    repository: oahcom/AiMemoryBrainArchitecture
    branch: main
    observed_window_utc: "2026-12-01T00:00:00Z..2026-12-01T08:23:46Z"
    change_type: required_contexts_expansion
    attribution_status: unattributable
    actor: null
    work_item_id: null
    reconciliation_pr: "#1916"
    before_state:
      required_context_count: 22
    after_state:
      required_context_count: 23
      added_contexts_group:
        - "Required context drift"
        - "Claim authority drift"
        - "Merge group coverage"
        - "Merge group payload dependencies"
    evidence_refs:
      - "Issue #1946: required contexts grew 22 -> 23; Repository hygiene (hard gate) failed until baseline re-sync"
      - "PR #1916: post-hoc fingerprint baseline reconciliation"
    rationale: "Historical required-context expansion reconciled after the fact by PR #1916; original protection mutation actor is unattributable."
```

## 2026-11-30 `main` Branch `strict=true` Transition Observation and Adjudication Record (Issue #1842)

*Authoritative language: English (this section is the normative record for Issue #1842).*

### Observed State

- At approximately `2026-11-30T14:45Z`, `GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection` returned `strict=true`, `enforce_admins=true`, 19 required status contexts, and `required_pull_request_reviews=null`.
- The observed `strict` flip occurred within the UTC interval `(2026-11-30T07:33:13Z, 2026-11-30T07:48:37Z)`.
- Decisive evidence that `strict` was not acting as a freshness gate prior to that flip: PR `#1685` remained fully green for 24 minutes with `behind=22` and merged.
- Attribution could not be established: `GET /orgs/oahcom/audit-log` returns HTTP 404 because `oahcom` is a personal account, and no local branch-protection `PATCH` was recorded in the operator workspace.

### Quantified Baseline (22 Merged PRs)

- `0 / 22` had `head == base`; `behind` per merge: min `0`, max `22`, mean `3.36`; `16 / 22` carried sync merges (`57` total).
- CI duration `D` (`n=13`): median `2.90 min`, mean `3.41 min`, max `6.50 min`.
- `main` advance interval `I`: median `4.9 h`, mean `7.3 h`; fraction of merges with `I < D + L` was `33%–40%` (expected `1.5` re-run rounds).

### External Adjudication (Verbatim)

Source: ChatGPT conversation `6b0d3afd-c5ec-83ec-82fd-4d55f6004e5b`, reply SHA-256 `e73b727bc057cbe89652dc3cf6167ea966c457651ac0a1894c7848c324028244`:

1. The two gates are partially overlapping and not duplicates.
2. Setting `strict` back to `false` is a substantive relaxation and is not approved.
3. `strict=true` is retained.
4. The livelock is to be solved with a merge queue plus CI optimisation, not by weakening the gate.
5. Any `strict` flip must leave a record.

### Scope Boundary

This addendum records the observed transition and adjudication only; it does not modify branch protection, repository rulesets, required status contexts, or `scripts/ci/check_branch_freshness.py`.
