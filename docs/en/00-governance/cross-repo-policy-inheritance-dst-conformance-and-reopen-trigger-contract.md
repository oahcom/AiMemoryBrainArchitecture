---
document_metadata:
  domain: "security-governance"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3634 (PG6-06): English mirror of cross-repo policy inheritance SHA pinning, LIMITATION reopen triggers, and formal/DST conformance baseline contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3634 (PG6-06); downstream runtime and DST conformance remain OPEN/Unverified."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "Immutable 40-char SHA policy inheritance manifest, non-P0 LIMITATION A+I governance with RTG-01..05 reopen triggers, and formal-vs-DST separation"
    canonical_scope_id: "security-governance/cross-repo-policy-inheritance-dst-reopen-triggers"
    canonical_scope_keywords:
      - "policy-inheritance"
      - "reopen-triggers"
      - "dst-conformance"
      - "pg6-06"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "00-governance/cross-repo-policy-inheritance-dst-conformance-and-reopen-trigger-contract.md"
    en: null
    zh-CN: "docs/zh-CN/00-governance/cross-repo-policy-inheritance-dst-conformance-and-reopen-trigger-contract.md"
  steward: "Owner A (Primary: Release Governance), Owner C, Owner D, Owner F, Owner G, Owner H, Owner I"
---
# Cross-Repo Policy Inheritance SHA Pinning, `LIMITATION` Reopen Triggers, and Formal/DST Conformance Baseline Contract (`PG6-06`)
- Source: [Normative Root Specification](../../../00-governance/cross-repo-policy-inheritance-dst-conformance-and-reopen-trigger-contract.md)
- Source revision: d5116f8efd74c2a08e6dc3299f70138c3c3a437e
- Chinese counterpart: [跨仓策略继承 SHA 锚定、`LIMITATION` 重开触发器与形式化/DST 一致性基线契约](../../zh-CN/00-governance/cross-repo-policy-inheritance-dst-conformance-and-reopen-trigger-contract.md)
> **Status**: `Under-Review` / `Unverified` (Issue `#3634` / `PG6-06`); Primary `Owner A`, Co-signers `Owner C, D, F, G, H, I`; Binds `I-16, I-20, I-22, I-23, I-24` (strictly `I-01..I-24`, `0 crates/**`).
## 1. Authority, Scope, and Two-Stage Integration Boundaries
1. **Stage-1 Standalone Landing**: Zero-collision standalone contract + EN/zh-CN mirrors. **Stage-2 Deferred Back-Links**: `00-governance/templates/repository-policy-inheritance.md`, `00-governance/reports/bilingual-baseline-remediation-report.md` (`F-02`), `00-governance/architecture-document-management-policy.md` (`historical-archive@1` & full-tree honesty), `13-engineering-decisions/architecture-freeze-v3-contract.md` (freeze vs. runtime acceptance).
2. **Non-Overlapping Delegation**: Delegates existing baselines to `PG3-01 (#3396)`, `PG3-02 (#3397)`, `PG3-06 (#3401)`, `PG4-01`.
## 2. `CrossRepoPolicyInheritanceManifestV1`
Downstream repos inheriting policies MUST publish `CrossRepoPolicyInheritanceManifestV1`; any missing/malformed field or weakening MUST fail closed:
- `schema_version` (`"CrossRepoPolicyInheritanceManifestV1"` MUST match); `upstream_repo` (`oahcom/AiMemoryBrainArchitecture`); `upstream_branch` (`^origin/release/[0-9]{4}-[0-9]{2}-[0-9]{2}$`, lineage only, MUST NOT be used alone as mutable pin).
- `pinned_commit_sha` (`^[0-9a-f]{40}$`; floating refs/short SHAs/tags/`HEAD` forbidden -> `ERR_GOV_INHERIT_UNPINNED_REF`).
- `bound_assets` (non-empty `{path, sha256, mode}`: normalized relative path, no `..`/abs/symlink escape, 64-hex `sha256`, `mode: "STRICT_READONLY"` -> `ERR_GOV_INHERIT_ASSET_DIGEST_MISMATCH`).
- `override_policy` (`"DENY_WEAKENING"`: MAY tighten, MUST NEVER weaken/skip/disable upstream gate -> `ERR_GOV_INHERIT_SELF_EXEMPTION_DENIED`).
- `archive_profile` (`"historical-archive@1"` MUST match); `as_of_utc` (`YYYY-MM-DDTHH:MM:SSZ`, exceeding `max_as_of_age_hours [TO_VALIDATE]` -> `ERR_GOV_INHERIT_STALE_AS_OF`); `max_upstream_lag_days` (Int `[TO_VALIDATE]` -> `ERR_GOV_INHERIT_LAG_EXCEEDED`).
- `full_tree_unverified_honesty` (`"EXPLICIT_NOT_VERIFIED"` | `"FULL_TREE_VERIFIED"`): MUST declare `"EXPLICIT_NOT_VERIFIED"` when unverified; `"FULL_TREE_VERIFIED"` MUST include `full_tree_scan_evidence {scanned_commit_sha, scan_scope, verifier_digest, scanned_at_utc}` with `scanned_commit_sha == pinned_commit_sha` (else `ERR_GOV_INHERIT_ASSET_DIGEST_MISMATCH`).
## 3. `LimitationAndReopenTriggerStateMachineV1`
### 3.1 Closed States, Immutable Binding, and Anti-Self-Exemption
- **States**: `OPEN | LIMITATION_CANDIDATE | LIMITATION_BOUNDED | REOPENED_BLOCKING | CLOSED_VERIFIED`. Immutable `limitation_record_id`, `record_revision_sha256` (severity, bounded scope, mitigation, excluded paths, `baseline_security_digest`), and `severity` (`P0 | P1 | P2 | P3`). Mutation invalidates prior approvals.
- **No P0 Downgrade**: `forbid_p0_as_limitation: true`. `P0` MUST NOT enter `LIMITATION_CANDIDATE`/`LIMITATION_BOUNDED`; missing/inconsistent severity MUST fail closed (`ERR_GOV_INHERIT_SELF_EXEMPTION_DENIED`).
- **Three Preconditions for `LIMITATION_BOUNDED`**: (1) `bounded_impact_scope` (blast radius + excluded remediation paths), (2) `verifiable_mitigation` (machine-checkable guardrail), (3) `expiry_review_window_days [TO_VALIDATE]` + `expires_at_utc` (permanent waivers forbidden).
- **3-Party Distinct Approval**: Joint sign-off by Owner A (`approver_owner_a`) and Owner I (`approver_owner_i`), distinct from `proposer_principal`: `len({proposer_principal, approver_owner_a, approver_owner_i}) == 3`, both bound to same `(limitation_record_id, record_revision_sha256)` (violation -> `ERR_GOV_INHERIT_SELF_EXEMPTION_DENIED`).
### 3.2 Allowed State Transitions (Fail-Closed)
Unlisted transitions MUST be rejected fail-closed: `OPEN -> LIMITATION_CANDIDATE` (`severity != P0`, immutable `record_revision_sha256`); `OPEN -> CLOSED_VERIFIED` (3rd-party evidence); `LIMITATION_CANDIDATE -> LIMITATION_BOUNDED` (revalidate `severity != P0` at final approval + 3 preconditions + `len==3` + 0 active `RTG-01..05`); `LIMITATION_CANDIDATE -> OPEN` (rejected/P0 escalated/remediable); `LIMITATION_BOUNDED -> REOPENED_BLOCKING` (any `RTG-01..05` fires or eval fails closed); `LIMITATION_BOUNDED -> CLOSED_VERIFIED` (verified fix); `REOPENED_BLOCKING -> OPEN` (queued, still blocking); `REOPENED_BLOCKING -> CLOSED_VERIFIED` (resolved & verified).
### 3.3 Five Automatic Reopen Triggers (`RTG-01..05`) & Fail-Closed Evaluator
If any signal is unreachable/missing/indeterminate, evaluator MUST NOT pass silently and MUST fail closed (`ERR_GOV_INHERIT_REOPEN_TRIGGER_ACTIVE`). Active trigger in `LIMITATION_BOUNDED` forces `REOPENED_BLOCKING` + release block:
- `RTG-01`: `now_utc >= expires_at_utc` (or missing/malformed) -> auto-reopen to `REOPENED_BLOCKING`. `RTG-02`: Upstream `origin/release/YYYY-MM-DD` vs `pinned_commit_sha` lag > `max_upstream_lag_days [TO_VALIDATE]` (`ERR_GOV_INHERIT_LAG_EXCEEDED`) -> auto-reopen.
- `RTG-03`: 6 platform required CI checks (`app_id=15368`: `rust-workspace-test`, `BMCP conformance suite (hard gate)`, `GOV-DOC-001 structural checks`, `Test reachability`, `rt-gates`, `crate-layering`) + `DstSeedEnvelopeV1` oracles (`I-16`, `I-20`, `RT-01..20`, `NT-01/06/10`): `completed` + `{failure, timed_out, action_required}` or `oracle_status == FAIL` -> auto-reopen; `queued`/`in_progress` -> hold without false reopen; `{cancelled, skipped, neutral, stale}`/missing -> fail closed.
- `RTG-04`: Mitigation check fails/skipped/removed or `override_policy` violates `DENY_WEAKENING` -> auto-reopen (`ERR_GOV_INHERIT_REOPEN_TRIGGER_ACTIVE`). `RTG-05`: `current_security_digest != baseline_security_digest` (`09-security-governance/**` + security `bound_assets`) without fresh `Owner A + Owner I` re-attestation -> auto-reopen.
## 4. `DeclarativeFormalAndDstConformanceBaselineV1`
### 4.1 Hard Separation & 4.2 Formal vs. DST (`DstSeedEnvelopeV1`)
- **Non-Implication**: `formal_spec_pass.implies_rt_nt_pass == false`. Formal model checking (TLA+/Alloy; `FORMAL_MODEL_CHECKED`) MUST NEVER substitute for `RT-01..20` or `NT-01/06/10` (mapping `formal_spec_pass` to `RT/NT` -> `ERR_GOV_INHERIT_DST_ENVELOPE_INCOMPLETE`).
- **`DstSeedEnvelopeV1` Required Fields** (missing/dirty/wrong flag -> `ERR_GOV_INHERIT_DST_ENVELOPE_INCOMPLETE`): `upstream_spec_commit_sha` (`^[0-9a-f]{40}$` == `pinned_commit_sha`), `downstream_impl_commit_sha` (`^[0-9a-f]{40}$`, clean), `prng_seed` (u64/16-hex), `fault_schedule_digest` (`^[0-9a-f]{64}$`), `invariant_oracle_set` (non-empty array), `virtual_time_budget_hours` (`[TO_VALIDATE]`), `min_seeds_per_release_gate` (`[TO_VALIDATE]`), `formal_spec_pass_implies_rt_nt_pass` (MUST be `false`).
## 5. Standard Fail-Closed Error Codes
- `ERR_GOV_INHERIT_UNPINNED_REF` (unpinned/non-40-hex `pinned_commit_sha`); `ERR_GOV_INHERIT_ASSET_DIGEST_MISMATCH` `bound_assets` missing/escape/non-`STRICT_READONLY`/SHA-256 mismatch or unsubstantiated `FULL_TREE_VERIFIED` -> block gate.
- `ERR_GOV_INHERIT_LAG_EXCEEDED` (lag > `max_upstream_lag_days [TO_VALIDATE]` -> `RTG-02`); `ERR_GOV_INHERIT_STALE_AS_OF` `as_of_utc` malformed/future/older than `max_as_of_age_hours [TO_VALIDATE]` -> fail gate.
- `ERR_GOV_INHERIT_SELF_EXEMPTION_DENIED` (P0 waiver/missing severity/`len != 3`/revision mismatch/weakening); `ERR_GOV_INHERIT_REOPEN_TRIGGER_ACTIVE` Active/indeterminate `RTG-01..05` in `LIMITATION_BOUNDED` -> fail gate + `REOPENED_BLOCKING`.
- `ERR_GOV_INHERIT_DST_ENVELOPE_INCOMPLETE`: Incomplete `DstSeedEnvelopeV1` or `formal_spec_pass` -> `RT/NT` mapping -> keep `Unverified`.
## 6. Falsifiable Acceptance Gates (`GATE-PG6-06-01`..`06`)
- `GATE-PG6-06-01` (40-hex SHA, `STRICT_READONLY` SHA-256, `FULL_TREE_VERIFIED` evidence -> `UNPINNED_REF`/`ASSET_DIGEST_MISMATCH`); `GATE-PG6-06-02` Lag & `as_of_utc` freshness -> `ERR_GOV_INHERIT_LAG_EXCEEDED` / `ERR_GOV_INHERIT_STALE_AS_OF`.
- `GATE-PG6-06-03` (no P0 downgrade + `len==3` -> `SELF_EXEMPTION_DENIED`); `GATE-PG6-06-04` `RTG-01..05` auto-reopen & fail-closed evaluator -> `ERR_GOV_INHERIT_REOPEN_TRIGGER_ACTIVE`.
- `GATE-PG6-06-05` (Formal-vs-DST & `DstSeedEnvelopeV1` -> `DST_ENVELOPE_INCOMPLETE`); `GATE-PG6-06-06` Bilingual parity (`I-23/I-24`), `[TO_VALIDATE]` (`I-22`), Stage-2 path validity -> 0 CI violations.
## 7. Primary External Standards and References
- [OPA Management Bundles](https://openpolicyagent.org/docs/management-bundles) | [Conftest Sharing](https://www.conftest.dev/sharing/) | [SLSA v1.0 Provenance](https://slsa.dev/spec/v1.0/provenance) | [OpenSSF Scorecard](https://github.com/ossf/scorecard/blob/main/docs/checks.md) | [AWS Formal Methods](https://www.amazon.science/publications/how-amazon-web-services-uses-formal-methods) | [FoundationDB Paper](https://www.foundationdb.org/files/fdb-paper.pdf) | [TigerBeetle VOPR](https://github.com/tigerbeetle/tigerbeetle/blob/main/docs/internals/vopr.md) | [TigerBeetle Protocol-Aware DST](https://tigerbeetle.com/blog/2026-08-20-protocol-aware-dst) | [Antithesis DST](https://antithesis.com/docs/resources/deterministic_simulation_testing/)
