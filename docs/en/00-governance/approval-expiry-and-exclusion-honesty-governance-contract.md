---
document_metadata:
  steward: "A — Principal Integration / Architecture Governance"
  domain: security-governance
  role: normative-standard
  bilingual_counterpart:
    source: "00-governance/approval-expiry-and-exclusion-honesty-governance-contract.md"
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: NOT_RECORDED
      decision_date: NOT_RECORDED
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/architecture-document-management-policy.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Initial normative contract authored for release/2026-12-10; awaiting owner ratification."
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: "Governance: approval expiry, DM-14 exclusion honesty, and machine-vs-owner ratification separation"
    canonical_scope_id: "security-governance/approval-expiry-exclusion-honesty"
    canonical_scope_keywords:
      - approval-expiry
      - exclusion-honesty
      - ratification-separation
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
---

# Approval Expiry, Exclusion Honesty, and Ratification Separation Contract

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [00-governance/approval-expiry-and-exclusion-honesty-governance-contract.md](../../../00-governance/approval-expiry-and-exclusion-honesty-governance-contract.md)
- Source revision: 146ccc9f0b3db30a596f6691647dbb7c4ffb63c3

- Contract ID: GOV-APR-001 (tracks Issue `#3423` / `PG4-01`)
- Status: **NORMATIVE — ZERO-COLLISION STAGE-1 CONTRACT** (`canonical_status: Non-Canonical` pending Stage-2 owner ratification)
- Owner: A — Principal Integration / Architecture Governance
- Upstream Folding (Stage 2 Deferred): `00-governance/architecture-document-management-policy.md` (approval-lifecycle, DM-14 exclusion, and ratification sections)

## 1. DM-14 Exclusion Honesty Governance

Aligned with `00-governance/document-scope-registry.yaml`, directory-level `excluded:` MUST be restricted solely to `kind: not-documentation` paths (such as `.github`, `.governance`, `reviews`, `benchmarks`, `crates`, `experiments`, `prompts`, `recovery`, `scripts`, `tests`, `tools`); architecture documents or `not-yet-migrated` directories MUST NEVER be placed under `excluded:` (unmigrated directories use `backlog:` / `categorized_scopes:`, while document-level `evidence_exemptions:` waive only specific `DM-*` metadata checks on exact paths such as `AID-*/prompt-v1.md` and remain governed, scanned, and counted). Every `excluded` entry MUST declare a bounded justification from the closed five-value `exclusion_category` enum:

1. `EXTERNAL_VENDOR_ARTIFACT`: third-party vendor payload not authored by this architecture.
2. `GENERATED_READONLY_MIRROR`: deterministic read-only build projection regenerated from canonical sources.
3. `HISTORICAL_IMMUTABLE_ARCHIVE`: sealed historical record frozen against post-hoc rewriting.
4. `THIRD_PARTY_STANDARD_EXCERPT`: verbatim excerpt from an external standard body.
5. `REGULATORY_LEGAL_VERBATIM`: verbatim statutory or legal text whose bytes cannot be altered.

Each exclusion record MUST carry all nine required fields: `exclusion_id` (`EXC-YYYY-NNNN`), `target_path` (exact path or single-directory prefix; wildcard `**` is FORBIDDEN), `exclusion_category`, `rationale_en`, `rationale_zh`, `expiry_date`, `review_milestone`, `compensating_control`, `approving_owner` (named human steward), and `granted_at` (RFC 3339 UTC). `expiry_date` and `review_milestone` are mutually exclusive: non-exempt categories (`EXTERNAL_VENDOR_ARTIFACT`, `GENERATED_READONLY_MIRROR`, `THIRD_PARTY_STANDARD_EXCERPT`) MUST set `expiry_date <= granted_at + 90` days and `review_milestone: null`; exempt immutable categories (`HISTORICAL_IMMUTABLE_ARCHIVE`, `REGULATORY_LEGAL_VERBATIM`) MUST set `expiry_date: null` and an annual `review_milestone <= granted_at + 365` days (setting both non-null, leaving both `null`, or invalid values MUST fail closed). Lazy rationales (`not done yet`, `wip`, `todo`, `tbd`, `temporary`, `暂未完成`) are FORBIDDEN.

Exclusion coverage MUST obey a monotonic ratchet: `R_current = active_exclusions / total_governed_docs <= R_ceiling = min(R_baseline, 5.0%)`, where `R_baseline` is sourced authoritatively from the locked baseline ratio in `00-governance/document-scope-registry.yaml`, durably persisted across evaluations, and governed by a monotonic non-increasing update rule (lowered only via ratified registry updates and never raised by PRs). Exceeding `R_ceiling` MUST fail closed.

## 2. Pending-Reapproval Severity Matrix and Release-Train Blocking

When a governed document changes after prior ratification, `reapproval_severity` MUST be classified into one of three tiers alongside `stale_age_days` (preserving `00-governance/architecture-document-management-policy.md` `Layer-3` & `DM-10`: `Pending-Reapproval` MAY persist indefinitely without altering `Normative`/`Informative` binding force, provided `approval_applicability: Not-Applicable-To-Current-Version` is recorded whenever body text changed since `approved_version`, and `Non-Canonical` documents MUST NEVER be treated as `Canonical` regardless of tier):

| `reapproval_severity` | Normative Scope Change | `stale_age_days` Threshold | Release-Train / Promotion Effect |
| --- | --- | --- | --- |
| `COSMETIC_NON_NORMATIVE` | Typos, punctuation, formatting only | Any | `NON_BLOCKING` (closes on `machine_verified = PASS`; does not alter `Non-Canonical` status) |
| `CLARIFICATION` (`Canonical`) | Non-breaking examples or explanatory prose | `> 30` days | `ADVISORY_WARNING` (non-blocking; no silent elevation) |
| `NORMATIVE_BREAKING` (`Canonical`) | Any edit touching RFC 2119 keywords, tables, gates, or `canonical_status` | `> 14` days or crossing freeze | `RELEASE_TRAIN_BLOCKING` |
| `NORMATIVE_BREAKING` (`Candidate`) | Any edit touching RFC 2119 keywords, tables, gates, or `canonical_status` | `> 30` days | `PROMOTION_BLOCKED` |
| Any (`Non-Canonical`) | Any tier under `Non-Canonical` | Any | `AUDIT_LOG_ONLY` |

Under the legacy Rule L1/L3 baseline, `Pending-Reapproval` could persist indefinitely without release gating; this contract preserves `Layer-3`/`DM-10` normative binding force and indefinite persistence for non-blocking tiers (`COSMETIC_NON_NORMATIVE` closing on `machine_verified = PASS`, `CLARIFICATION > 30` days emitting `ADVISORY_WARNING`, and `Non-Canonical` emitting `AUDIT_LOG_ONLY`) while enforcing release-train blocking on `NORMATIVE_BREAKING`. Any edit touching RFC 2119 normative tokens, contract tables, gate definitions, or `canonical_status` MUST elevate `reapproval_severity` to `NORMATIVE_BREAKING`. For `Canonical` documents, `NORMATIVE_BREAKING` with `stale_age_days > 14` or crossing a release freeze MUST trigger `RELEASE_TRAIN_BLOCKING` without silent waiver. For `Candidate` documents, `NORMATIVE_BREAKING` with `stale_age_days > 30` MUST trigger `PROMOTION_BLOCKED` until owner re-ratification completes.

## 3. Orthogonal Machine Verification vs. Owner Ratification

Document verification and human governance ratification MUST remain strictly orthogonal state machines:
- **`machine_verified`**: `{PASS, FAIL, NOT_RUN}` with `verified_commit_sha`, `verified_at`, and `verifier_id`. Automated CI jobs MAY write only to `machine_verified`.
- **`owner_ratified`**: `{RATIFIED, PENDING_REAPPROVAL, REVOKED}` with `ratified_scope_digest` (`SHA256` over the canonical document/subtree at `approved_version`), `ratified_by` (authorized named human steward verified against governance steward authority), `ratified_at`, and `approval_evidence_ref`.

Automated bots, CI workflows, and merge scripts MUST NEVER write `owner_ratified = RATIFIED` or auto-promote `PENDING_REAPPROVAL`. Missing or unverified human `approval_evidence_ref` or a mismatched `ratified_scope_digest` MUST fail closed to `PENDING_REAPPROVAL`; any `REVOKED` state, unauthorized `ratified_by`, or expired/revoked attestation MUST hard-fail (`owner_ratified != RATIFIED`) and block promotion.

## 4. Machine-Verifiable Acceptance Gates (`GATE-GOV-APR-01..06`)

| Gate ID | Verification Rule | Failure Disposition |
| --- | --- | --- |
| `GATE-GOV-APR-01` | Enforces `kind: not-documentation` on `excluded`, 5-value enum, required fields, `EXC-YYYY-NNNN`, and bans `**` wildcards. | Hard fail |
| `GATE-GOV-APR-02` | Rejects lazy rationales and enforces unambiguous `expiry_date <= 90d` vs annual `review_milestone <= 365d`. | Hard fail |
| `GATE-GOV-APR-03` | Enforces locked monotonic `R_baseline` and ratchet `active_exclusions / total_governed_docs <= min(R_baseline, 5.0%)`. | Hard fail |
| `GATE-GOV-APR-04` | Auto-elevates RFC 2119/table/gate/`canonical_status` edits to `NORMATIVE_BREAKING`, enforcing `Layer-3`/`DM-10` and `Non-Canonical` boundaries. | Hard fail |
| `GATE-GOV-APR-05` | Blocks release promotion when `Canonical` + `NORMATIVE_BREAKING` exceeds 14d or freeze (`RELEASE_TRAIN_BLOCKING`) and `Candidate` exceeds 30d (`PROMOTION_BLOCKED`). | `RELEASE_TRAIN_BLOCKING` / `PROMOTION_BLOCKED` |
| `GATE-GOV-APR-06` | Rejects bot `owner_ratified = RATIFIED` writes and fails closed on `REVOKED`, digest mismatch, or unauthorized `ratified_by`. | Hard fail |

Invariant boundary: top-level architectural invariants remain strictly frozen at `I-01..I-24`, prohibiting any unregistered 25th invariant ID.
