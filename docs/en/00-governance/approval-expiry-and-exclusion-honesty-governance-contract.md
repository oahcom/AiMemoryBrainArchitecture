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
- Source revision: 94a2fa95e8dd985c4282ad3e89c7b138a761abde

- Contract ID: GOV-APR-001 (tracks Issue `#3423` / `PG4-01`)
- Status: **NORMATIVE — ZERO-COLLISION STAGE-1 CONTRACT** (`canonical_status: Non-Canonical` pending Stage-2 owner ratification)
- Owner: A — Principal Integration / Architecture Governance
- Upstream Folding (Stage 2 Deferred): `00-governance/architecture-document-management-policy.md` (approval-lifecycle, DM-14 exclusion, and ratification sections)

## 1. DM-14 Exclusion Honesty Governance

Every entry in `00-governance/document-scope-registry.yaml` under `excluded` MUST declare a bounded, auditable justification using the closed five-value `exclusion_category` enumeration:

1. `EXTERNAL_VENDOR_ARTIFACT`: third-party vendor payload not authored by this architecture.
2. `GENERATED_READONLY_MIRROR`: deterministic read-only build projection regenerated from canonical sources.
3. `HISTORICAL_IMMUTABLE_ARCHIVE`: sealed historical record frozen against post-hoc rewriting.
4. `THIRD_PARTY_STANDARD_EXCERPT`: verbatim excerpt from an external standard body.
5. `REGULATORY_LEGAL_VERBATIM`: verbatim statutory or legal text whose bytes cannot be altered.

Each exclusion record MUST carry all nine required fields: `exclusion_id` (`EXC-YYYY-NNNN`), `target_path` (exact path or single-directory prefix; wildcard `**` is FORBIDDEN), `exclusion_category`, `rationale_en`, `rationale_zh`, `expiry_date` (`<= 90` days from `granted_at`, except `HISTORICAL_IMMUTABLE_ARCHIVE` and `REGULATORY_LEGAL_VERBATIM` which MUST carry an annual `review_milestone`), `compensating_control`, `approving_owner` (named human steward), and `granted_at` (RFC 3339 UTC). Lazy or evasive rationales (`not done yet`, `wip`, `todo`, `tbd`, `temporary`, `暂未完成`) are strictly FORBIDDEN.

Exclusion coverage MUST obey a monotonic ratchet defined over governed documents: `R_current = active_exclusions / total_governed_docs <= R_ceiling = min(R_baseline, 5.0%)`. Any PR whose `active_exclusions / total_governed_docs` ratio exceeds `R_ceiling` MUST fail closed.

## 2. Pending-Reapproval Severity Matrix and Release-Train Blocking

When a governed document changes after prior ratification, `reapproval_severity` MUST be classified into exactly one of three tiers alongside `stale_age_days`:

| `reapproval_severity` | Normative Scope Change | `stale_age_days` Threshold | Release-Train / Promotion Effect |
| --- | --- | --- | --- |
| `COSMETIC_NON_NORMATIVE` | Typos, punctuation, formatting only | `<= 30` days warning | Non-blocking |
| `CLARIFICATION` | Non-breaking examples or explanatory prose | `> 14` days warning | Escalate to Steward |
| `NORMATIVE_BREAKING` (`Canonical`) | Any edit touching RFC 2119 keywords, tables, gates, or `canonical_status` | `> 14` days or crossing freeze | `RELEASE_TRAIN_BLOCKING` |
| `NORMATIVE_BREAKING` (`Candidate`) | Any edit touching RFC 2119 keywords, tables, gates, or `canonical_status` | `> 30` days | `PROMOTION_BLOCKED` |

Any edit touching RFC 2119 normative tokens, contract tables, gate definitions, or `canonical_status` MUST automatically elevate `reapproval_severity` to `NORMATIVE_BREAKING`. For `Canonical` documents, `NORMATIVE_BREAKING` with `stale_age_days > 14` or crossing a release freeze boundary MUST trigger `RELEASE_TRAIN_BLOCKING` while preserving Layer-3 binding force without silent waiver. For `Candidate` documents, `NORMATIVE_BREAKING` with `stale_age_days > 30` MUST trigger `PROMOTION_BLOCKED` until owner re-ratification completes.

## 3. Orthogonal Machine Verification vs. Owner Ratification

Document verification and human governance ratification MUST remain strictly orthogonal state machines:

- **`machine_verified`**: `{PASS, FAIL, NOT_RUN}` with `verified_commit_sha`, `verified_at`, and `verifier_id`. Automated CI jobs MAY write only to `machine_verified`.
- **`owner_ratified`**: `{RATIFIED, PENDING_REAPPROVAL, REVOKED}` with `ratified_scope_digest`, `ratified_by` (named human owner), `ratified_at`, and `approval_evidence_ref`.

Automated bots, CI workflows, and merge scripts MUST NEVER write `owner_ratified = RATIFIED`. Passing automated checks MUST NOT auto-promote `PENDING_REAPPROVAL` to `RATIFIED`.

## 4. Machine-Verifiable Acceptance Gates (`GATE-GOV-APR-01..06`)

| Gate ID | Verification Rule | Failure Disposition |
| --- | --- | --- |
| `GATE-GOV-APR-01` | Every exclusion entry uses the 5-value enum, all 9 required fields, valid `EXC-YYYY-NNNN`, and bans `**` wildcards. | Hard fail |
| `GATE-GOV-APR-02` | Rejects lazy rationale phrases and enforces `expiry_date <= 90d` or annual `review_milestone`. | Hard fail |
| `GATE-GOV-APR-03` | Enforces exclusion ratchet `active_exclusions / total_governed_docs <= min(R_baseline, 5.0%)`. | Hard fail |
| `GATE-GOV-APR-04` | Auto-elevates RFC 2119/table/gate/`canonical_status` edits to `NORMATIVE_BREAKING`. | Hard fail |
| `GATE-GOV-APR-05` | Blocks release promotion when `Canonical` + `NORMATIVE_BREAKING` exceeds 14d or freeze (`RELEASE_TRAIN_BLOCKING`) and blocks promotion when `Candidate` + `NORMATIVE_BREAKING` exceeds 30d (`PROMOTION_BLOCKED`). | `RELEASE_TRAIN_BLOCKING` / `PROMOTION_BLOCKED` |
| `GATE-GOV-APR-06` | Rejects any bot/CI identity writing `owner_ratified = RATIFIED` or conflating verification axes. | Hard fail |

Invariant boundary: top-level architectural invariants remain strictly frozen at `I-01..I-24`, prohibiting any unregistered 25th invariant ID.
