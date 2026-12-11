---
document_metadata:
  domain: "domain-model"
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
        - "Issue #3536 (CM17-01): English mirror of fuzzy time interval algebra, 3-valued Allen logic, and compile-time normalization contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3536 (CM17-01); runtime verification remains OPEN/Unverified."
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
    canonical_scope: "11-field FuzzyTimeValue (13-level precision), 3-valued AllenFuzzyTruth over 13 relations with UNKNOWN_TZ expansion, and compile-time anchor normalization"
    canonical_scope_id: "domain-model/fuzzy-time-interval-algebra-normalization"
    canonical_scope_keywords:
      - "fuzzy-time"
      - "allen-interval-algebra"
      - "compile-time-normalization"
      - "cm17-01"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "02-domain-model/fuzzy-time-interval-algebra-and-normalization-contract.md"
    en: null
    zh-CN: "docs/zh-CN/02-domain-model/fuzzy-time-interval-algebra-and-normalization-contract.md"
  steward: "Owner B (Primary: Domain Model), Owner D, Owner E, Owner F, Owner G, Owner I"
---

# Fuzzy Time Interval Algebra, 3-Valued Allen Logic, and Compile-Time Normalization Contract (`CM17-01`)

- Source: [Canonical root contract](../../../02-domain-model/fuzzy-time-interval-algebra-and-normalization-contract.md)
- Source: [02-domain-model/fuzzy-time-interval-algebra-and-normalization-contract.md](../../../02-domain-model/fuzzy-time-interval-algebra-and-normalization-contract.md)
- Source revision: b6cb8e1528d9b28937fe5c650c33bb8186ee42c7
- Chinese counterpart: [模糊时间区间代数、三值 Allen 逻辑与编译期归一化契约](../../zh-CN/02-domain-model/fuzzy-time-interval-algebra-and-normalization-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3536` / `CM17-01`; delegates `AS_OF`/`BELIEF_DIFF` to `CM15-06 #3422`; binds to `I-01`, `I-02`, `I-12`, `I-14`, `I-16`, `I-22`, `I-23`, `I-24`; introduces no new invariants).

## 1. `FuzzyTimeValue` & 3-Valued Allen Algebra

- 11-field structure with 13-level `precision`, `timezone_mode`, `certainty`, `edtf_repr`, immutable `source_text` (both `source_text` and `precision` MUST survive serialization and compaction), and 5 fail-closed error codes (`ERR_FUZZY_TIME_*`).
- `AllenFuzzyTruth ∈ {DEFINITELY_TRUE, POSSIBLY_OVERLAPPING, DEFINITELY_FALSE}` over all 13 Allen relations, `UNKNOWN_TZ` `[-12h, +14h]` expansion, `I-14` conflict classes (`POSSIBLY_OVERLAPPING` MUST NOT be silently escalated or dropped), and 3 `ERR_ALLEN_*` codes.

## 2. Compile-Time Normalization & Acceptance Gates (`GATE-CM17-01-01`..`06`)

- Immutable `anchor_reference_time` (`ERR_NORM_QUERY_CLOCK_ANCHOR_FORBIDDEN`), `hemisphere_policy` + pinned `tzdb_version`, DST gap rejection (`ERR_NORM_DST_NONEXISTENT_LOCAL_TIME`) / fold widening, and `TO_VALIDATE` calibration metrics (`I-22`).
- `GATE-CM17-01-01..06` verify 11-field schema, 13-relation 3-valued Allen truth, `POTENTIAL_CONFLICT_NEEDS_DISAMBIGUATION` preservation, replay-deterministic DST/anchor normalization, `CM15-06` separation + `TO_VALIDATE`, and `I-23`/`I-24` parity.
