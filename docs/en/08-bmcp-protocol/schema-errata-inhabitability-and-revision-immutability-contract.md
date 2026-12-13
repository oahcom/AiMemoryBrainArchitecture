---
document_metadata:
  domain: protocol
  role: normative-standard
  steward: "Owner H (BMCP Protocol)"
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
        - "14-ai-development/work-items/AID-2027-523/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "English mirror synchronized 1:1 with canonical root blob SHA 2c9a91d4eee422a3e6ef18fa03e7ca6752735cd4 for Issue #3727 (AID-2027-523)."
    usage_status: Active
    modification_status: Pending-Reapproval
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: "08-bmcp-protocol/schema-errata-inhabitability-and-revision-immutability-contract.md"
    en: null
    zh-CN: "docs/zh-CN/08-bmcp-protocol/schema-errata-inhabitability-and-revision-immutability-contract.md"
---

# BMCP Schema Errata Governance, Non-Empty Inhabitability Witness Gate & Digest-Preserving Revision Immutability Contract

- Source: [Normative source specification](../../../08-bmcp-protocol/schema-errata-inhabitability-and-revision-immutability-contract.md)
- Source revision: 2c9a91d4eee422a3e6ef18fa03e7ca6752735cd4
- **Work Item:** `AID-2027-523` (Refs `#3727`, Wave `PG7-04`)
- **Primary Owner:** Owner H (BMCP Protocol); co-signatories Owner A, Owner I
- **Related Invariants:** `I-05`, `I-14`, `I-16`, `I-22`, `I-23`, `I-24` (strictly within `I-01`–`I-24`; zero invariants beyond `I-01`–`I-24`)
- **Delegation Boundaries:** `PG3 #3399` (`1.2.0–1.2.16` retirement & `LegacyCompatGrant`); `PG6 #3628` (`CANONICAL_CURRENT` unique declaration); `PG7-03` (`recovery-cutoff 1.0.5 <-> 1.2.17` equivalence & `storage-prepared-participant-proof`)

## 1. Context & Empirical Baseline Defects

1. In-place byte mutation of frozen `1.2.17` artifacts (`08-bmcp-protocol/errata/1.2.17-errata-01-owner-snapshot-i-inventory-epoch-alias.en.md`, `sha256: 61f5f659f98e6e77d8a3335fb57104e0668f1aec9e19d378b0e12171bf018381`) altered frozen bytes without bumping revision or ID, violating `exact-artifact-file-bytes` immutability in `08-bmcp-protocol/version-release-policy.yaml` (immutability policy sections).
2. `ownerSnapshot/allOf[0]` required `inventory_epoch_ref` while closed `ownerSpecificHighWatersI` required `producer_domain_inventory_epoch_ref`, rendering `COC_RECOVERY_CUTOFF_BATCH` uninhabitable; `08-bmcp-protocol/schema-nonempty-audit.md` (audit findings sections) drifted and missed `oneOf`/`allOf`/`propertyNames` intersection witnesses (including `bmcp.recovery-cutoff-1.0.3..1.0.5` `secondary_high_waters`).
3. `08-bmcp-protocol/protocol-index.md` (divergence records section) records Divergence 2 (`1.2.13–1.2.17` copy-pasted `/description` drift) and Divergence 3 (`1.2.15` stale reference).

## 2. Digest-Preserving Revision Immutability & `errata_record_schema`

1. Any `DECIDED` or `CANONICAL` frozen schema file MUST NOT be mutated in place; any byte-digest change on a frozen artifact MUST fail closed with `ERR_BMCP_FROZEN_ARTIFACT_MUTATION`.
2. Corrections to published schemas MUST follow Path 1 (`CONTIGUOUS_PATCH_BUMP`, e.g. `1.2.18`), preserving `exact-artifact-file-bytes` SHA-256 immutability and contiguous patch ordering.
3. Path 2 (`-errata.<N>` filename suffix paired with integer ledger field `errata_revision`) MAY be used only after explicit Phase-1 freeze adjudication; implementations MUST NOT rely on SemVer `+errata.N` build metadata for version precedence (SemVer 2.0.0 Rule 10) and MUST record `supersedes_sha256` and `replacement_sha256`.
4. The historical `1.2.17-errata-01` incident is sealed once as `LEGACY_IN_PLACE_ERRATUM_GRANDFATHERED`; any subsequent attempt to reuse an in-place erratum exemption MUST be rejected with `ERR_BMCP_LEGACY_ERRATUM_REUSE_FORBIDDEN`.

## 3. `InhabitabilityWitnessManifest` Gate

1. Before merge, every new schema revision or erratum MUST provide an `InhabitabilityWitnessManifest` covering every `oneOf`, `anyOf`, `allOf`, `if-then` branch, and `propertyNames` intersection (including `allOf` conjunctions over closed objects with `additionalProperties: false` or `unevaluatedProperties: false`).
2. Each covered branch MUST include at least one positive valid witness (matching exclusively the target branch under `oneOf`) and at least one targeted negative regression witness.
3. Any `oneOf`, `anyOf`, `allOf`, `if-then`, or `propertyNames` branch or conjunction lacking a valid positive witness (unsatisfiable) MUST fail with `ERR_BMCP_BRANCH_UNINHABITABLE`, and any `oneOf` positive witness matching multiple branches MUST fail with `ERR_BMCP_WITNESS_AMBIGUOUS_MATCH`.
4. Both the `ownerSnapshot/allOf[0]` x closed `ownerSpecificHighWatersI` (`COC_RECOVERY_CUTOFF_BATCH`) `allOf` unsatisfiability case and the `bmcp.recovery-cutoff-1.0.3..1.0.5` `secondary_high_waters` unsatisfiable branch MUST be registered as permanent negative regression baselines (cross-referenced to `PG7-03`).

## 4. `description_divergence_record` Adjudication Protocol

1. Structural JSON Pointer constraints MUST take absolute precedence over `/description` prose, and `/description` text MUST NOT be blindly copy-pasted across schema revisions.
2. Any conflict between `/description` prose and structural JSON Pointer semantics MUST emit `ERR_BMCP_DESCRIPTION_COPY_DRIFT` and open a `DIVERGENT` record (`OPEN -> ADJUDICATED -> RESOLVED_IN_NEXT_REVISION`) requiring Owner H sign-off.
3. Any frozen release containing an unadjudicated `DIVERGENT` record MUST be blocked with `ERR_BMCP_UNADJUDICATED_DIVERGENCE_OPEN`.

## 5. Fail-Closed Error Codes

| Error Code | Trigger Condition | Mandatory Disposition |
| --- | --- | --- |
| `ERR_BMCP_FROZEN_ARTIFACT_MUTATION` | Frozen schema file byte SHA-256 changed in place | Block merge |
| `ERR_BMCP_DIGEST_CHAIN_BROKEN` | Errata ledger `supersedes_sha256` mismatches frozen digest | Block release |
| `ERR_BMCP_LEGACY_ERRATUM_REUSE_FORBIDDEN` | Attempt to reuse `LEGACY_IN_PLACE_ERRATUM_GRANDFATHERED` beyond `1.2.17-errata-01` | Permanent reject |
| `ERR_BMCP_BRANCH_UNINHABITABLE` | Any `oneOf`/`anyOf`/`allOf`/`if-then`/`propertyNames` branch or closed-object conjunction lacks valid positive witness | Block merge |
| `ERR_BMCP_WITNESS_AMBIGUOUS_MATCH` | `oneOf` positive witness matches more than one branch | Block merge |
| `ERR_BMCP_DESCRIPTION_COPY_DRIFT` | `/description` conflicts with structural JSON Pointer semantics | Mark `DIVERGENT`; block silent pass |
| `ERR_BMCP_UNADJUDICATED_DIVERGENCE_OPEN` | Open `DIVERGENT` record present at frozen release gate | Block release |

## 6. Falsifiable Acceptance Gates (`GATE-PG7-04-01..06`)

1. `GATE-PG7-04-01`: Frozen artifact byte immutability check (in-place mutation MUST return `ERR_BMCP_FROZEN_ARTIFACT_MUTATION`).
2. `GATE-PG7-04-02`: Errata path legality check (`CONTIGUOUS_PATCH_BUMP` default; `+errata.N` precedence ban; `LEGACY_IN_PLACE_ERRATUM_GRANDFATHERED` reuse ban).
3. `GATE-PG7-04-03`: Full-branch `InhabitabilityWitnessManifest` completeness check across `oneOf`/`anyOf`/`allOf`/`if-then`/`propertyNames` (including `allOf` closed-object unsatisfiability and `recovery-cutoff` negative baselines).
4. `GATE-PG7-04-04`: `oneOf` single-branch witness exclusivity check (multi-branch match MUST return `ERR_BMCP_WITNESS_AMBIGUOUS_MATCH`).
5. `GATE-PG7-04-05`: `/description` vs JSON Pointer consistency and `DIVERGENT` adjudication state gate.
6. `GATE-PG7-04-06`: Bilingual mirror 1:1:1 parity and `schema-nonempty-audit.md` freshness check (`I-23`/`I-24`).
