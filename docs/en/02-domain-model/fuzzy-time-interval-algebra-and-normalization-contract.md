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

## 1. `FuzzyTimeValueAndGranularityContract`

- **Canonical 11-Field Structure**: `lower_bound`, `upper_bound` (outer support), `core_lower_bound`, `core_upper_bound` (nullable inner core), `bound_closure ∈ {CLOSED_OPEN, CLOSED_CLOSED, OPEN_UNBOUNDED_START, OPEN_UNBOUNDED_END}`, `precision` (13-level enum: `CENTURY, DECADE, YEAR, SEASON, QUARTER, MONTH, MONTH_PART, WEEK, DAY, DAY_PART, HOUR, MINUTE, SECOND`), `timezone_mode ∈ {EXPLICIT_IANA, FIXED_OFFSET, FLOATING_LOCAL, UNKNOWN_TZ}`, `timezone` (null only under `FLOATING_LOCAL` / `UNKNOWN_TZ`), `certainty ∈ {EXACT, APPROXIMATE, UNCERTAIN, APPROXIMATE_AND_UNCERTAIN}`, `edtf_repr` (ISO 8601-2 / EDTF), `source_text` (immutable verbatim phrase).
- **Anti-False-Precision**: Collapsing imprecise phrases into synthetic point instants without explicit evidence is forbidden; `source_text` and `precision` MUST survive serialization and compaction.
- **Fail-Closed Error Codes**: `ERR_FUZZY_TIME_INVALID_BOUNDS`, `ERR_FUZZY_TIME_FALSE_PRECISION`, `ERR_FUZZY_TIME_MISSING_SOURCE_TEXT`, `ERR_FUZZY_TIME_INVALID_EDTF`, `ERR_FUZZY_TIME_TZ_CONFLICT`.

## 2. `UncertainAllenIntervalAlgebraContract` (`I-14`)

- **3-Valued Logic**: `AllenFuzzyTruth ∈ {DEFINITELY_TRUE, POSSIBLY_OVERLAPPING, DEFINITELY_FALSE}` evaluated across all 13 Allen interval relations over `[lower_bound, upper_bound)` and `[core_lower_bound, core_upper_bound)`.
- **Conservative Timezone Expansion**: `UNKNOWN_TZ` operands apply conservative `[-12h, +14h]` outer expansion before relation evaluation.
- **Conflict Classification (`I-14`)**: `HARD_CONFLICT`, `POTENTIAL_CONFLICT_NEEDS_DISAMBIGUATION`, `NO_CONFLICT`, `UNCOMPARABLE_MISSING_TZ`. `POSSIBLY_OVERLAPPING` MUST NOT be silently escalated to `HARD_CONFLICT` or dropped to `NO_CONFLICT`.
- **Fail-Closed Error Codes**: `ERR_ALLEN_UNBOUNDED_OPERAND`, `ERR_ALLEN_CONFLICT_ESCALATION_VIOLATION`, `ERR_ALLEN_INCOMPATIBLE_CLOSURE`.

## 3. `RelativeTimeNormalizationAndCalibrationContract` (`I-16`, `I-22`)

- **Compile-Time Anchor Immutability**: Relative phrases normalize strictly against compile-time `anchor_reference_time` (`EVENT_TIME | OBSERVATION_TIME | EXPLICIT_CONTEXT_ANCHOR`); query-clock recomputation is forbidden (`ERR_NORM_QUERY_CLOCK_ANCHOR_FORBIDDEN`).
- **Calendar & DST Determinism**: Explicit `hemisphere_policy` and pinned `tzdb_version`; DST enforces `REJECT_NONEXISTENT_SPRING_GAP` (`ERR_NORM_DST_NONEXISTENT_LOCAL_TIME`) and `WIDEN_AMBIGUOUS_FALLBACK_FOLD`.
- **Calibration Metrics (`I-22`)**: Separate `false_conflict_rate [TO_VALIDATE]`, `missed_conflict_rate [TO_VALIDATE]`, 4-class `normalization_error_rate [TO_VALIDATE]`, and `conflict_detection_overhead_ms [TO_VALIDATE]`.

## 4. Falsifiable Acceptance Gates (`GATE-CM17-01-01`..`06`)

- `GATE-CM17-01-01`: Schema validation covers all 11 fields, 13-level `precision`, `timezone_mode`, and fail-closed rejection of synthetic false precision.
- `GATE-CM17-01-02`: All 13 Allen relations emit deterministic `AllenFuzzyTruth` across exact, fuzzy, and `UNKNOWN_TZ` (`[-12h, +14h]`) pairs.
- `GATE-CM17-01-03`: Conflict classifier preserves `POTENTIAL_CONFLICT_NEEDS_DISAMBIGUATION` without silent escalation or erasure (`I-14`).
- `GATE-CM17-01-04`: Compile-time `anchor_reference_time` immutability and DST gap/fold rules pass deterministic replay (`I-16`).
- `GATE-CM17-01-05`: Zero overlap with `CM15-06 (#3422)`; all numeric thresholds tagged `TO_VALIDATE` (`I-22`).
- `GATE-CM17-01-06`: Bilingual `docs/en/` & `docs/zh-CN/` parity (`I-23`/`I-24`) and Stage-1 zero-collision standalone creation pass.
