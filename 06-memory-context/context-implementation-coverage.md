---
document_metadata:
  domain: memory-context
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"

  lifecycle:
    approval:
      decision_status: Approved
      approver: "Architecture Governance"
      decision_date: "2026-12-09"
      approved_version:
        scheme: content-hash
        value: "42b1b8fefdd0e29696f1bec813d6ca715a94adfc7bd33c54c50bee0ea2909b00"
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-12-09"
      last_verification_note: "Section 6 was re-audited against origin/release/2026-12-09 at 5dd3778303cdde9f59add7840b835cb4f4d0170d; the six contract-to-implementation statuses are source-line evidence only and do not claim runtime conformance."
    usage_status: Active
    modification_status: Unchanged

  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Informative

  bilingual_counterpart:
    source: null
    en: "docs/en/06-memory-context/context-implementation-coverage.md"
    zh-CN: "docs/zh-CN/06-memory-context/context-implementation-coverage.md"
---

# Memory Context Implementation Coverage

- Work Item: GAP-02 / GAP-BASELINE-001
- Owner: G — Memory Context Architect
- Prompt: CHATGPT-OWNER-G-001 v1.0
- Source tree: `b9ddd241a18a00b3b8f3b0ce2e176b6f859bc0da`
- Assessment ref: `main` (read-only source inspection)
- Rust source blob: `crates/memory-context/src/lib.rs` = `8e15e7b6c279183b0adaaca0557506e305739db7`
- Implementation commit: `46c4b67728db8c8b58e4d8e96b277cc75ddc1f35`; Clippy/API follow-up: `aad4a6dff0daf5c263beaaa31b72a40347bddddf`
- Status: implementation mapping; no self-approval
- Scope: the 19 Markdown artifacts in `06-memory-context/` at the source SHA (README, 17 distinct English design/review artifacts, and the Chinese peer of the Phase 3.8.22 contract). The paired Phase 3.8.22 files are one semantic contract, not two independent requirements.

## 1. Reading the status

- **IMPLEMENTED**: an executable function/type is identified together with an existing or added test name. This means only the stated reference-model behavior is executable.
- **PARTIAL**: executable behavior exists, but a documented dimension, state, or evidence boundary is absent.
- **NOT IMPLEMENTED**: no executable model covers the concern. The fourth column identifies whether G can implement it locally or an external authority/implementation is required.

The Rust crate remains private/staged. Round 6 added a pure in-memory `ChangeSet` editor with base-version preconditions, all-or-nothing staging, typed errors, operation records and membership tombstones. Round 7 adds a task-specific sufficiency outcome evaluator: it measures only Evidence refs and explicit Environment identity; unsupported dimensions remain Unknown. It does not provide durable atomic persistence, transport, authorization, D/I queries, publication, a requirement graph, candidate optimizer, overflow planner or compaction. The Python Applied ledger remains a single-node SQLite reference prototype whose gates are caller-supplied. Neither reference path is production distributed concurrency or end-to-end delivery.

## 2. Source inventory

| # | Source artifact | Source blob at base |
|---:|---|---|
| 1 | `README.md` | `684490d1c4e2c3aeb0236a9083abf9a144f2744c` |
| 2 | `context-architecture.md` | `56fcc0ea112d423ef69a3f00e9d626bf4230ca0e` |
| 3 | `context-budget-and-sufficiency.md` | `a2f96a88f3123862ea263da11366dda4207d5b0a` |
| 4 | `context-edit-operations.md` | `10c94e85dfe89d20dcdb202cafc2bef767f076fc` |
| 5 | `context-manager.md` | `ecc0549137a1738c197d02d12d94a1eb971ed6b5` |
| 6 | `context-reconciliation.md` | `87063aceebed1c30b7840045ada8e3f348732688` |
| 7 | `context-versioning.md` | `1bfe7f1891e1f9da1ff7508f4e25a11bbf7f649b` |
| 8 | `phase-3.6-applied-forget-reconciliation-contract.md` | `aa3afa73d8a76cc6f025839c52bfbff6a983046a` |
| 9 | `phase-3.6.2-g-jf10-coc-bridge-applied-evidence-acceptance.md` | `25c1da1f6769165881d217bb0bb492a997e0e14c` |
| 10 | `phase-3.6.3-g-coc-durable-protocol-applied-boundary-acceptance.md` | `84c184c2c1476e0cf1b51d56ff80021213ae5b48` |
| 11 | `phase-3.6.4-g-prepared-participant-gid-applied-acceptance.md` | `60dc4f43cc03e720e1c2552d77ddabe9947e8e86` |
| 12 | `phase-3.6.5-g-restore-reconciliation-consumer-acceptance.md` | `0910fea807b96a896e361cd2722e4c94df55187b` |
| 13 | `phase-3.7-g-local-lifecycle-producer-derivative-queue-recall-context-restore.md` | `c1de241ec69834377d9b0e24aa4770a809796d4b` |
| 14 | `phase-3.8.4-g-c-provider-outcome-consumer-review.md` | `b29160ac66fa8e989675f57fddb216aaec874f8a` |
| 15 | `phase-3.8.5-g-storage-logical-serialization-topology-impact-review.md` | `0e93acea1ebd7f1e6e86b429ef3ad2a652052c41` |
| 16 | `phase-3.8.6-g-review-storage-serialization-anchor.md` | `edc4c7210a0706381ba3eb3efd87119c2ad8721e` |
| 17 | `phase-3.8.18-g-exact-review-h-unified-1.2.14-csubmitoutcome-1.0.1-fullpath.md` | `1894860c76336f8739d354b72beed3992cffd17e` |
| 18 | `phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md` | `833815e37ac8d7505d93a0a115421dafe3eb08ad` |
| 19 | `phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.zh-CN.md` | `47423d6f95e613b2f1556f5e359da85d7820617b` |

## 3. Row-by-row concern mapping

Superseded by: ## Implementation mapping

| Concern | Design source (file + section) | Current implementation status | Blocking attribution |
|---|---|---|---|
| README scope/index and ownership map | README §1–§4 | PARTIAL — index only; no executable behavior itself | 不在范围 |
| Brain-owned desired Context membership is distinct from canonical Memory | context-architecture.md §1–§2 | PARTIAL — `ContextEntry` and `ContextSnapshot`; JSON snapshot round-trip is verified by `delivery_intent_snapshot_json_round_trips_to_equivalent_snapshot`; no canonical-store adapter | D |
| Context identity binds scope, Agent, instance, session, task, environment and purpose | context-architecture.md §3 | PARTIAL — `ContextIdentity::validate`; `empty_identity_scope_purpose_and_schema_version_are_rejected` checks required identity fields and `candidate_scope_must_be_contained_by_identity_scope` checks scope containment; no dedicated missing/ambiguous environment test | I |
| Environment-dependent identity must fail closed | context-architecture.md §3 | NOT IMPLEMENTED — Rust identity has optional environment but no environment-dependency predicate | I |
| P0–P3 are prioritization tiers, not trust or instruction levels | context-architecture.md §4, §6 | PARTIAL — `ContextTier`; test `sorting_uses_tier_then_descending_priority_then_entry_id` verifies tier, descending priority and entry-ID order; no instruction-boundary enforcement | I |
| Planner consumes authorized candidates; F owns retrieval/ranking | context-architecture.md §5, §9 | PARTIAL — `build_context` consumes caller-provided candidates; no F adapter or retrieval | I |
| Editor, versioner, reconciler, budget manager and delivery coordinator are logical modules | context-architecture.md §5 | PARTIAL — budget/snapshot/delivery primitives exist; module-level workflows do not | 本线程可做 |
| Structured provenance, epistemic qualifiers and lifecycle travel with entries | context-architecture.md §6 | PARTIAL — `ContextCandidate`/`ContextEntry` retain source/evidence/qualifier fields; `build_context_rejects_candidates_without_lineage` and `build_context_rejects_whitespace_only_rendered_content` verify input rejection; no provenance authorization validator | D |
| Memory content cannot become instruction/tool authorization | context-architecture.md §6 | NOT IMPLEMENTED — data structures do not enforce downstream prompt-region separation | I |
| Context, Entry and Delivery lifecycles remain separate | context-architecture.md §7 | PARTIAL — `non_active_non_consolidated_lifecycles_are_rejected` verifies candidate lifecycle admission; Context/Entry/Delivery still have no independent lifecycle machines | 本线程可做 |
| Forget/revocation tombstone blocks active and pending projections | context-architecture.md §8 | PARTIAL — serializable snapshot-local `ContextTombstone`; `remove_tombstone_is_visible_to_later_reconcile` proves a removed membership cannot silently re-enter through Reconcile; no durable tombstone-first projection or pending-delivery invalidation | D |
| Adapter per-session clear states and reconnect | context-architecture.md §8 | NOT IMPLEMENTED — no Adapter/session runtime | 不在范围 |
| Budget is a vector, not a single Top-K | context-budget-and-sufficiency.md §1–§2 | IMPLEMENTED — `ContextBudget` keeps entry and rendered-byte limits (`entry_budget_error_reports_actual_candidate_count`, `byte_budget_error_reports_accumulated_rendered_bytes`, `exact_entry_and_byte_budget_boundaries_succeed`), and `BudgetVector` in `budget.rs` adds the six remaining dimensions: `tokens`, `relation_fan_out`, `provenance_depth`, `latency_micros`, `cpu_micros`, `tier_entries`. Each breach is a typed `BudgetVectorError` carrying `actual`/`limit`; `None` is unbounded, `Some(0)` is exhausted, an unlisted tier is unbounded. 10 tests including `dimensions_are_independent_so_satisfying_one_does_not_mask_another_overflow`, `an_exhausted_budget_of_zero_is_not_unbounded`, `unlisted_tier_is_unbounded_while_a_listed_tier_is_capped` | 本线程可做 |
| Task-specific sufficiency spans ten dimensions | context-budget-and-sufficiency.md §3 | PARTIAL — `SufficiencyRequirement`/`SufficiencyDimension` and `assess_sufficiency`; Evidence and Environment are measurable from current snapshot fields, while the other eight dimensions correctly return Unknown; no requirement graph or semantic evidence model | D |
| Planning algorithm preserves mandatory anchors, evidence, conflicts and uncertainty | context-budget-and-sufficiency.md §4 | PARTIAL — candidate admission and stable ordering exist; no requirement-graph optimizer or conflict-aware coverage tests | D |
| Candidate-set selection optimizes marginal coverage under vector constraints | context-budget-and-sufficiency.md §5 | IMPLEMENTED — `select_candidates` in `selector.rs` filters hard constraints (authorization, Forget, temporal validity, environment match, required evidence) before ranking, so a failing candidate lands in `excluded` with the name of the first unmet constraint and consumes no budget; each pick scores only dimensions not already covered, with penalties for redundancy, byte cost and uncertainty, and selection stops when the best marginal score is not positive. 15 tests including `hard_constraint_violation_excludes_candidate_before_ranking`, `excluded_candidates_consume_no_budget`, `subsequent_selection_scores_only_new_dimensions`, `selection_is_deterministic_across_repeated_calls` | 本线程可做 |
| Compaction preserves lineage, qualifiers and conflicts | context-budget-and-sufficiency.md §5, §9.3 | NOT IMPLEMENTED — the sufficiency evaluator landed; no Compaction model or fidelity validator exists | D |
| Sufficiency outcomes and safe overflow degradation | context-budget-and-sufficiency.md §6–§7 | PARTIAL — four exclusive outcomes and mandatory/advisory/Unknown decision rule are executable; no overflow planner or budget degradation workflow | 本线程可做 |
| Budget/sufficiency observability | context-budget-and-sufficiency.md §8–§9.4 | IMPLEMENTED — `build_budget_sufficiency_report` in `observability.rs` consumes the domain `SufficiencyReport` together with the budget, usage, exclusions, assessment and watermark vector, and projects them into `BudgetSufficiencyReport` carrying all seven §9.4 groups: (1) utilization and per-dimension omissions keyed by the first unmet constraint, (2) the exact ContextVersion and the requirement-profile digest, (3) exclusion counts by constraint, (4) `canonical_commit_ref`, `forget_fence_ref` and `permission_epoch`, (5) `budget` + `budget_usage` + `token_estimate_profile` + `rendered_bytes` + `entries`, (6) `compacted_sources` + `validation_profile` + `digest_profile`, and (7) `blocked` / `deferred` as `BlockedRefs`. Privacy reduction holds as §9.4 asks: the requirement profile is reduced to a SHA-256 digest, requirement ids and `Unknown { reason }` text are dropped, excluded candidates contribute a label and a count and never an id, `BlockedRefs` exposes no total-count accessor (only `visible()`, `has_redactions()` and `disclosed_count()`), and each unmeasured dimension keeps `None` rather than being defaulted to zero — `budget: None` means no vector was supplied, `budget_usage: None` means not measured, and `sufficiency_currentness_established` defaults `false` so "not established" is never reported as "established absence". Tests `the_report_carries_all_four_section_9_4_field_groups`, `blocked_and_deferred_never_disclose_unauthorized_counts`, `budget_usage_none_is_distinct_from_measured_zero`, `unestablished_currentness_is_not_reported_as_established_absence`, `the_report_is_identical_across_two_runs_over_the_same_inputs`, `exclusion_counts_sum_to_the_number_of_excluded_candidates` | 本线程可做 |
| ChangeSet common envelope, preconditions and all-or-nothing staging | context-edit-operations.md §1 | IMPLEMENTED — `ChangeSet`/`apply_change_set` bind `base_version`, reject stale snapshots and apply to a private clone; tests `stale_base_is_rejected_without_changing_snapshot`, `any_failing_operation_discards_the_entire_staged_set`, `change_set_rejects_duplicate_operation_ids`; in-memory only, durable T1 is separate | 本线程可做 |
| Add exact canonical reference with lineage and duplicate prevention | context-edit-operations.md §2 Add | PARTIAL — candidate intake still validates lineage and duplicate membership; no dedicated Add operation or canonical-reference adapter (Reconcile can materialize a desired new membership through Replace without a predecessor) | D |
| Update only Context metadata/rendering, not canonical Memory | context-edit-operations.md §2 Update | IMPLEMENTED — `ChangeSetOperation::Update` changes the Context entry only and rejects entry/memory/version identity changes; test `update_preserves_memory_version_and_rejects_version_changes` | 本线程可做 |
| Remove membership without canonical Forget | context-edit-operations.md §2 Remove | IMPLEMENTED — `ChangeSetOperation::Remove` removes only snapshot membership and appends a reasoned tombstone; test `remove_tombstone_is_visible_to_later_reconcile` | D |
| Replace atomically while retaining old membership tombstone | context-edit-operations.md §2 Replace | IMPLEMENTED — `ChangeSetOperation::Replace` swaps the staged membership and appends the old membership tombstone in the same result; test `replace_tombstones_old_membership_in_the_same_result` | D |
| Reorder requires exact same-Context membership set | context-edit-operations.md §2 Reorder | IMPLEMENTED — `ChangeSetOperation::Reorder` accepts only an exact permutation; test `reorder_rejects_non_permutation` | 本线程可做 |
| Expire removes active membership and preserves tombstone | context-edit-operations.md §2 Expire | IMPLEMENTED — version-deadline `Expire` removes due membership and appends an `Expired` tombstone; test `expire_uses_target_version_and_preserves_expiration_tombstone` | 本线程可做 |
| Compact operation and lineage-safe output | context-edit-operations.md §2 Compact | NOT IMPLEMENTED — the sufficiency evaluator landed; no Compact operation or lineage-safe output exists | D |
| Reconcile operation and compensating ChangeSet | context-edit-operations.md §2 Reconcile | IMPLEMENTED — `Reconcile` compiles desired state into Update/Remove/Replace/Reorder operations, checks tombstones and applies atomically; tests `reconcile_emits_updates_replacements_and_a_valid_final_order`, `remove_tombstone_is_visible_to_later_reconcile` | D |
| Operation conflict, audit and error taxonomy | context-edit-operations.md §3–§5 | PARTIAL — typed stale-base/missing/duplicate/reorder/version/budget errors and per-operation records/tombstone reasons exist; no durable audit journal or privacy-safe external error projection | I |
| Context Manager component responsibility boundaries | context-manager.md §1–§2 | PARTIAL — data primitives and reference workflows only; no coordinator/ports/services | D |
| Manager main workflow: resolve identity, authorize, load, consume, validate, plan, edit, commit, deliver, reconcile, observe | context-manager.md §3 | PARTIAL — build and local ChangeSet pieces exist; no executable end-to-end workflow | D |
| T1 atomic Context commit | context-manager.md §4 | PARTIAL — in-memory `apply_change_set` is all-or-nothing against a base version; durable transactional commit/persistence is not implemented here and belongs to D | D |
| T2 delivery attempt is separate from T1 | context-manager.md §4 | NOT IMPLEMENTED — private intent only; no send/retry state | 不在范围 |
| T3 Adapter application is external | context-manager.md §4 | NOT IMPLEMENTED — no Adapter application | 不在范围 |
| T4 reconciliation is resumable saga | context-manager.md §4, §6 | PARTIAL — per-entry classification model only; no durable saga journal | D |
| F collaboration: candidates are proposals, incompleteness is not absence | context-manager.md §5 | PARTIAL — candidate intake only; no F interface/watermark vector | 不在范围 |
| Failure behavior and error categories | context-manager.md §6, §8 | PARTIAL — some fail-closed errors exist; full taxonomy and privacy-safe error projection absent | I |
| State ownership and observability | context-manager.md §7, §9 | IMPLEMENTED — `summarize_delivery_lifecycle` returns `DeliveryLifecycleReport`, which tallies the five delivery states on separate axes plus `unknown_deliveries` and `late_acks`, so Context, Entry and Delivery lifecycles stay distinct rather than folded into one counter. Counts only: no delivery identifier enters the report, which is what §9 asks of metric labels. Tests `delivery_states_are_tallied_on_separate_axes_and_never_folded_together`, `an_observed_delivery_without_a_record_is_reported_unknown_not_guessed`, `the_delivery_report_carries_counts_only_and_no_delivery_identifiers` | 本线程可做 |
| Reconciliation triggers and authoritative signal ownership | context-reconciliation.md §1–§2 | NOT IMPLEMENTED — the cited `ContextLedger`/`reconcile_entry` reference model is not on the assessed mainline. A local `ChangeSet` editor does exist (`apply_change_set`/`commit_change_set`); what is absent is the authoritative trigger and signal-ownership model that would tell it when to reconcile. | D |
| Stale/ReconcileRequired/Reconciled/Blocked/Closed distinctions | context-reconciliation.md §3 | PARTIAL — entry classification exists; no Context/reconciliation-run state machine | 本线程可做 |
| Reconciliation algorithm: trigger, exact Context resolution, tombstone-first, load, reauthorize, canonical check, watermark compare, classify, compensate, CAS, deliver, audit | context-reconciliation.md §4 | PARTIAL — local tombstone-aware Reconcile and base-version staging exist; authoritative trigger, reauthorization, canonical/watermark validation, durable saga, delivery and audit remain absent | D |
| Forget/revocation invalidation and adapter target states | context-reconciliation.md §5 | PARTIAL — in-memory tombstone only; no durable target evidence or adapter clear | D |
| Offline reconnect, cache invalidation and safe replacement | context-reconciliation.md §5–§6 | NOT IMPLEMENTED — no reconnect/Adapter runtime | D |
| Reconciliation audit and typed cursor separation | context-reconciliation.md §7–§9 | NOT IMPLEMENTED — no durable run record/vector validator | D |
| Immutable ContextVersion and ChangeSet history | context-versioning.md §1–§4 | PARTIAL — `ContextSnapshot` carries `context_version`, `zero_context_version_is_rejected` rejects zero and `delivery_intent_targets_snapshot_context_version` binds the delivery target; immutable version history and ChangeSet history/editor remain absent | 不在范围 |
| Context/Entry/Delivery/Applied distinct objects | context-versioning.md §5–§6 | PARTIAL — Snapshot and DeliveryIntent exist; `delivery_intent_targets_snapshot_context_version` verifies the target binding; no durable Context/Applied objects | 本线程可做 |
| Snapshot/Delta semantics and exact-base application | context-versioning.md §7 | PARTIAL — `apply_change_set` applies against an exact base version and stages a new snapshot; tests `stale_base_is_rejected_without_changing_snapshot` and `any_failing_operation_discards_the_entire_staged_set`; no durable Delta history/replay | D |
| CAS, idempotency, atomic ChangeSet, no implicit merge | context-versioning.md §8 | PARTIAL — `commit_change_set` has in-memory base-version CAS/idempotency and `apply_change_set` rejects stale bases without merge; no durable atomic Context commit or durable idempotency record | I |
| Delivery lifecycle, late ACK and supersession | context-versioning.md §9 | PARTIAL — `DeliveryLifecycle` in `crates/memory-context/src/delivery_lifecycle.rs` is a five-state machine (Pending/Delivered/Acknowledged/Superseded/Abandoned) with terminal states that reject all transitions, and an ACK consumer that distinguishes accepted, duplicate, late (superseded), stale-attempt and unknown-delivery ACKs, recording each rather than dropping it; no persistence, no supersession cascade, no production caller | 本线程可做 |
| Rollback, compensation and replay | context-versioning.md §10 | PARTIAL — tombstones and immutable in-memory history; no durable replay/rebuild | D |
| Full/Partial/Bypassed/Unknown coverage semantics | context-versioning.md §11, §14.3 | PARTIAL — Applied ledger requires all supplied gates true; no full region extraction or coverage proof | D |
| Typed cursor separation and producer admission | context-versioning.md §13.1–§13.2 | NOT IMPLEMENTED — no D registration or typed cursor validator | D |
| Protected publication order and atomic visibility gate | context-versioning.md §13.3 | NOT IMPLEMENTED — no accepted executable cross-owner gate exists in the assessed implementation. | D |
| Applied state machine and exact evidence mapping | context-versioning.md §14.1–§14.4 | PARTIAL — `GAppliedLedger.evaluate`; tests `test_new_complete_success_commits_one_full_applied_record`, `test_non_accepted_c_outcomes_never_create_applied`, `test_missing_or_failed_authority_gate_blocks_commit`; gates are caller-supplied and no current-use revalidation | D |
| Applied idempotency, conflict and restart readback | phase-3.6-applied-forget-reconciliation-contract.md §Applied; phase-3.8.22 §4–§6 | IMPLEMENTED — `GAppliedLedger.evaluate`, `read`, `conflict_count`; tests `test_same_identity_and_same_evidence_is_idempotent`, `test_same_identity_changed_evidence_is_conflict_and_original_is_unchanged`, `test_restart_reads_original_record_and_replay_returns_same_id` | 不在范围 |
| Historical Applied versus current-use after Forget/revocation | phase-3.6-applied-forget-reconciliation-contract.md §Current Use; phase-3.8.22 §8 | NOT IMPLEMENTED — no current-use guard exists: `current_use_allowed` and `test_current_use_requires_every_currentness_gate` appear nowhere in the workspace (this row previously asserted both, which was false); no persistent invalidation event, no owner lookups | D |
| COC JF-10 bridge, recovery batch and causal terminal proof | phase-3.6.2 §1–§4; phase-3.6.3 §1–§4 | NOT IMPLEMENTED — no accepted executable cross-owner gate exists in the assessed implementation. | 不在范围 |
| PreparedParticipant/GID/native XID and visibility receipt join | phase-3.6.4 §1–§6 | NOT IMPLEMENTED — no accepted executable cross-owner gate exists in the assessed implementation. | D |
| Restore reconciliation before Context serving | phase-3.6.5 §1–§4 | NOT IMPLEMENTED — no G restore/replay integration; restore receipt cannot authorize serving | D |
| Local lifecycle, producer/derivative, queue, recall, Context and restore states | phase-3.7 §1–§8 | PARTIAL — ChangeSet/reconcile reference pieces exist; no durable producer/queue/recall/restore ledgers | D |
| Producer registration before queue/lease/source dereference | phase-3.7 §2, §10.1 | NOT IMPLEMENTED — no D producer registry receipt or queue admission | D |
| Derivative dependency registration before visibility | phase-3.7 §3, §10.1 | NOT IMPLEMENTED — no dependency receipt or publication gate | D |
| Delivery queue attempt identity, retries and ACK separation | phase-3.7 §4 | PARTIAL — `DeliveryLedger` in `crates/memory-context/src/delivery_ledger.rs` types `DeliveryId`/`DeliveryAttemptId`, attempt retry chains and ACK-to-delivery separation; no durable persistence, no ACK consumer, no production caller | 本线程可做 |
| Recall candidate canonical validation and sufficiency | phase-3.7 §5 | PARTIAL — candidate validation in Rust and reconciliation model; no F watermark vector or live D/I revalidation | D |
| Context and Applied lifecycle separation | phase-3.7 §6 | PARTIAL — model separates Context version and Applied ledger; no integrated lifecycle state machine | 本线程可做 |
| Restore/reconnect quarantine and current-state reconciliation | phase-3.7 §7 | NOT IMPLEMENTED — no restore fence, ledger replay or Adapter reconnect | D |
| Required race/fault conformance matrix | phase-3.7 §8–§9 | PARTIAL — 61 Rust unit tests, six cross-crate integration tests and eight Applied tests; no deterministic multi-owner race harness | D |
| C Provider outcome × side-effect mapping | phase-3.8.4 §1–§6 | PARTIAL — Applied ledger rejects non-accepted outcomes; tests `test_non_accepted_c_outcomes_never_create_applied`; no side-effect dimension or C record verification | 不在范围 |
| Storage logical serialization topology and visible-object admission | phase-3.8.5 §1–§4 | NOT IMPLEMENTED — no accepted executable cross-owner gate exists in the assessed implementation. | D |
| Per-authority Storage serialization anchor is not ContextVersion/AppliedCursor | phase-3.8.6 §1–§4 | PARTIAL — documented separation only; no typed runtime validator | 本线程可做 |
| H Unified 1.2.14 × CSubmitOutcome 1.0.1 full-path exact joins | phase-3.8.18 §1–§7 | PARTIAL — Applied prototype has a coarse evidence mapping; no production schema digest/signature/authority callback verification | D |
| Outcome/side-effect contradictions, UNKNOWN and IN_DOUBT handling | phase-3.8.18 §2–§4 | PARTIAL — coarse C outcome fail-closed; no paired side-effect state machine | 本线程可做 |
| Applied identity/evidence revision uniqueness and immutable conflict behavior | phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md §3–§5 | PARTIAL — one identity/one digest conflict model; no separate evidence revision sequence/source pin model | D |
| Atomic Applied commit and unique constraints | phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md §5 | PARTIAL — SQLite transaction + primary key in `GAppliedLedger`; tests `test_new_complete_success_commits_one_full_applied_record`, `test_same_identity_and_same_evidence_is_idempotent`; no multi-replica guarantee | 不在范围 |
| Crash/retry/restore fencing and current-use invalidation | phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md §6–§8 | PARTIAL — close/reopen readback test `test_restart_reads_original_record_and_replay_returns_same_id`; no process crash injection, restore fence or high-water reconciliation | D |
| Machine-readable Applied record and adversarial conformance | phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md §9–§11 | NOT IMPLEMENTED — no generated schema/SDK or complete 18-case durable crash suite | D |
| Existing 8-case Applied reference-model evidence | phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md §13; phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.zh-CN.md corresponding section | IMPLEMENTED — `GAppliedLedger`; tests `test_new_complete_success_commits_one_full_applied_record`, `test_same_identity_and_same_evidence_is_idempotent`, `test_same_identity_changed_evidence_is_conflict_and_original_is_unchanged`, `test_non_accepted_c_outcomes_never_create_applied`, `test_missing_or_failed_authority_gate_blocks_commit`, `test_restart_reads_original_record_and_replay_returns_same_id`, `test_different_logical_identity_gets_a_distinct_record`, `test_identity_requires_exact_typed_field_set` | 本线程可做 |


## 4. Scope and test evidence

This round adds the in-memory ChangeSet editor and its regression tests. The assessed mainline base is `b9ddd241a18a00b3b8f3b0ce2e176b6f859bc0da`; implementation commit is `46c4b67728db8c8b58e4d8e96b277cc75ddc1f35`; updated Rust source blob is `d405f7927235a3cb75dbd2eb1942bf75b167643f`. The 19 design/source artifacts in §2 are unchanged at the base SHA. The crate now has 61 unit tests: `build_context_order_is_deterministic_across_repeated_calls`, `sorting_uses_tier_then_descending_priority_then_entry_id`, `entry_budget_error_reports_actual_candidate_count`, `byte_budget_error_reports_accumulated_rendered_bytes`, `exact_entry_and_byte_budget_boundaries_succeed`, `duplicate_entry_ids_are_rejected`, `duplicate_memory_version_membership_is_rejected`, `non_active_non_consolidated_lifecycles_are_rejected`, `candidate_scope_must_be_contained_by_identity_scope`, `empty_identity_scope_purpose_and_schema_version_are_rejected`, `zero_context_version_is_rejected`, `zero_entry_or_byte_budget_is_rejected`, `delivery_intent_visibility_is_always_private_pending_gate`, `delivery_intent_targets_snapshot_context_version`, `delivery_intent_snapshot_json_round_trips_to_equivalent_snapshot`, `build_context_rejects_candidates_without_lineage`, `build_context_rejects_whitespace_only_rendered_content`, `snapshot_accessors_report_entry_count_and_emptiness`, `build_context_rendered_byte_total_matches_entry_sum`, `validate_snapshot_rejects_inconsistent_bytes_and_empty_entry_content`, `context_version_id_rejects_empty`, `change_set_id_rejects_empty`, `context_head_rejects_genesis_with_nonzero_sequence`, `context_head_rejects_version_with_zero_sequence`, `entry_version_rejects_zero_revision`, `entry_version_rejects_rendered_byte_mismatch`, `change_set_rejects_duplicate_operation_ids`, `change_set_rejects_empty_operations`, `change_set_rejects_precomputed_target_version_when_prepared`, `change_set_rejects_payload_hash_mismatch`, `rollback_from_genesis_is_rejected`, `rollback_rejects_empty_reason`, `rollback_rejects_empty_created_at`, `rollback_rejects_duplicate_target_entry_ids`, `rollback_rejects_noop_diff`, `rollback_sets_all_declared_change_set_fields`, `rollback_adds_missing_target_entry`, `rollback_removes_entries_absent_from_target`, `rollback_replaces_changed_entry_with_target_revision`, `rollback_operation_ids_are_deterministic`, `commit_rejects_stale_policy_epoch`, `commit_rejects_wrong_base_version`, `commit_rejects_context_mismatch`, `commit_rejects_snapshot_hash_mismatch`, `commit_rejects_budget_summary_mismatch`, `commit_returns_version_with_caller_metadata_and_computed_sequence`, `commit_is_idempotently_replayed_for_same_principal_and_key`, `supersede_version_increments_sequence_and_preserves_other_fields`, `supersede_version_rejects_sequence_overflow`, `snapshot_hash_is_independent_of_entry_order`, `change_set_rejects_duplicate_operation_ids`, `stale_base_is_rejected_without_changing_snapshot`, `any_failing_operation_discards_the_entire_staged_set`, `remove_tombstone_is_visible_to_later_reconcile`, `reorder_rejects_non_permutation`, `replace_tombstones_old_membership_in_the_same_result`, `update_preserves_memory_version_and_rejects_version_changes`, `rendered_byte_budget_is_revalidated_after_update`, `expire_uses_target_version_and_preserves_expiration_tombstone`, `reconcile_materializes_new_desired_membership_through_replace`, `reconcile_emits_updates_replacements_and_a_valid_final_order`. Executed exactly as `cargo test -p memory-context` with Rust `rustc 1.100.0 (0ef1bc386 2026-11-09)` and Cargo `1.100.0 (3acc79c0c 2026-11-05)`: 61 unit tests passed, 6 integration tests passed, and 0 doc tests failed (the command completed successfully). The exact summaries were `test result: ok. 61 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.02s`, `test result: ok. 5 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.03s`, `test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s`, and `test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s`. Integration inventory: `e2e_negative_paths.rs` — `foreign_scope_cannot_read_or_populate_context`, `candidate_lifecycle_is_refused_by_context_after_store_round_trip`, `stale_revision_is_rejected_and_current_version_remains_n_plus_one`, `entry_budget_overflow_reports_actual_and_limit_after_store_reads`, `file_backed_sqlite_survives_storage_handle_restart`; `e2e_store_to_context.rs` — `sqlite_store_read_current_builds_context_from_persisted_revision`. Eleven new unit tests cover the ChangeSet envelope and six operations; the original 50 Rust unit-test names, including the 20 builder tests, remain unchanged. Seven rows move from NOT IMPLEMENTED to IMPLEMENTED (envelope, Update, Remove, Replace, Reorder, Expire, Reconcile); four move to PARTIAL (local tombstone vs durable invalidation, typed local audit/error surface, T1 durability boundary, and durable CAS/idempotency). Compact and sufficiency remain out of scope. The checked-in pre-round-6 table at this base contains 77 concern rows (38 NOT IMPLEMENTED / 37 PARTIAL / 2 IMPLEMENTED), not 83; after this round it contains 77 rows: 27 NOT IMPLEMENTED / 41 PARTIAL / 9 IMPLEMENTED. The separate Python Applied Ledger reference suite remains eight tests (`test_new_complete_success_commits_one_full_applied_record`, `test_same_identity_and_same_evidence_is_idempotent`, `test_same_identity_changed_evidence_is_conflict_and_original_is_unchanged`, `test_non_accepted_c_outcomes_never_create_applied`, `test_missing_or_failed_authority_gate_blocks_commit`, `test_restart_reads_original_record_and_replay_returns_same_id`, `test_different_logical_identity_gets_a_distinct_record`, `test_identity_requires_exact_typed_field_set`); its recorded execution is `python3 -m unittest discover -s 06-memory-context/reference-model -p 'test_g_applied_ledger.py' -v`: `Ran 8 tests in 0.009s` — `OK` (Linux, Python 3.14.4). No durable persistence, Compact or sufficiency evaluator was added.


### Round 7 — sufficiency outcome evaluator

Assessed base: `0cce40aae5c642f30fabef7b844ac8397322684b`; implementation commit: `ad7a05843ebdcbcaaec2a51d9a6ace307ae1054d`; documentation follow-up: `d236fcc94b230c2ca57e720ebc607bf8a1f72590`; Rust source blob: `4fad76242c6426f594904d0f0c9f8871670aecc4`; command: `cargo test -p memory-context`. The evaluator adds `SufficiencyRequirement`, the ten named `SufficiencyDimension` variants plus a forward-compatible unknown dimension, `SufficiencyAssessment`, and the four outcomes. It currently measures distinct Evidence refs and explicit Environment identity only. The other eight dimensions return Unknown because this snapshot schema does not carry their structured evidence; no text inference is attempted. Any unjudgeable requirement takes precedence over known gaps, so Unknown is never downgraded to Insufficient. An empty requirement set is Unknown, not vacuously Sufficient. Seven new tests: `all_mandatory_requirements_met_are_sufficient`, `one_unmet_mandatory_requirement_is_named_in_insufficient_outcome`, `unmet_advisory_requirement_is_conditional_not_insufficient`, `empty_requirement_set_is_unknown_not_vacuously_sufficient`, `unknown_dimension_returns_unknown_and_never_insufficient`, `unknown_evidence_takes_precedence_over_a_known_mandatory_gap`, and `four_outcomes_are_mutually_exclusive_and_exhaustive_for_the_decision_rule`. Exact result: 68 unit tests, 5 negative-path integration tests, 1 store-to-context integration test, 0 doc tests; all passed. The 77-row map is now 25 NOT IMPLEMENTED / 43 PARTIAL / 9 IMPLEMENTED. Requirement Graph, candidate optimizer, Compact, fidelity validator and overflow planner remain NOT IMPLEMENTED.

## 5. Assessment boundary

`IMPLEMENTED` means only the reference behavior identified by the concrete function/type and test in that row; it does not mean production persistence, distributed concurrency, cross-owner authorization, Adapter delivery, or end-to-end completion. `PARTIAL` names the missing dimension. `NOT IMPLEMENTED` does not mean impossible; attribution identifies the next responsibility boundary.

## Implementation mapping

| Spec concern | Crate(s) | Entry point | Status |
|---|---|---|---|
| Identity and context identity | memory-context | `ContextIdentity`, `ContextBudget`, `ContextTier`, `ContextSnapshot`, `validate_snapshot` | IMPLEMENTED (reference behavior only) |
| Budget vector and independent dimensions | memory-context | `src/budget.rs`: `BudgetVector`, `BudgetUsage`, `BudgetVectorError` | IMPLEMENTED (six additional dimensions) |
| Candidate selection and budget enforcement | memory-context | `ContextCandidate`, `select_within_budget`, `SelectionCoverage`, `SelectionBudgetUsage`, `SelectionOutcome`, `build_context` | IMPLEMENTED (reference behavior only) |
| Sufficiency assessment and reporting | memory-context | `assess_sufficiency`, `SufficiencyAssessment`, `src/sufficiency_report.rs`: `SufficiencyReport`, `DimensionCoverage` | IMPLEMENTED (reference behavior only) |
| Change-set editing and validation | memory-context | `ChangeSet`, `ChangeSetOperation`, `apply_change_set`, `ChangeSetId` | IMPLEMENTED (in-memory behavior) |
| Tombstones and removal semantics | memory-context | `TombstoneKind`, `ContextTombstone`, `EntryExpiry`, `ExpiryPolicy` | IMPLEMENTED (reference behavior only) |
| Delivery lifecycle | memory-context | `src/delivery_lifecycle.rs`: `DeliveryLifecycle`, ACK consumption, `DeliveryLifecycleReport` | IMPLEMENTED (lifecycle reference behavior) |
| Delivery attempt ledger and retry chain | memory-context | `src/delivery_ledger.rs`: `DeliveryId`, `DeliveryAttemptId`, retry chain | PARTIAL (no durable T2 state) |
| Observability and budget sufficiency | memory-context | `src/observability.rs`: `BudgetSufficiencyReport`, `build_budget_sufficiency_report`, `summarize_delivery_lifecycle` | IMPLEMENTED (reporting behavior only) |
| Applied ledger and application evidence | UNMAPPED | `06-memory-context/reference-model/g_applied_ledger.py` | UNMAPPED |
| Reconciliation and authoritative state recovery | UNMAPPED | UNMAPPED | NOT IMPLEMENTED |
| Versioning, commit and rollback planning | memory-context | `ContextVersion`, `ContextHead`, `CanonicalWatermark`, `commit_change_set`, `snapshot_hash`, `plan_rollback`, `supersede_version` | PARTIAL (no persistent atomic commit or restore reconciliation) |
| Producer admission and publication ordering | UNMAPPED | UNMAPPED | NOT IMPLEMENTED |

## Deviations

| Spec statement | Observed implementation | Deviation class (NONE / PARTIAL / DIVERGENT) | Basis |
|---|---|---|---|
| Identity-dependent operations must fail closed when environmental identity dependencies are unavailable. | Context identity types exist, but environmental identity fail-closed enforcement is not established. | PARTIAL | NOT VERIFIED |
| Memory content must not become instructions or tool authorization. | Context construction and delivery preparation exist; the required instruction and authorization boundary is not established. | PARTIAL | NOT VERIFIED |
| Budget dimensions must be independently enforced during candidate selection. | Independent budget dimensions and hard-constraint exclusion have reference tests. | NONE | `crates/memory-context/tests/budget_vector.rs`: `dimensions_are_independent_so_satisfying_one_does_not_mask_another_overflow`; `hard_constraint_violation_excludes_candidate_before_ranking` |
| Sufficiency and coverage reports must preserve independent dimensions and omissions. | Structured sufficiency reports and budget observability are implemented and tested. | NONE | `crates/memory-context/tests/sufficiency_report.rs`: `the_report_carries_all_four_section_9_4_field_groups` |
| Change-set editing must preserve validation and tombstone visibility. | Change-set application and tombstone reconciliation behavior have reference tests. | NONE | `crates/memory-context/tests/e2e_negative_paths.rs`: `remove_tombstone_is_visible_to_later_reconcile` |
| Delivery lifecycle and retry attempts must be independently represented. | Five lifecycle states, ACK consumption, and a retry-chain ledger exist; durable T2 attempt state is not established. | PARTIAL | `crates/memory-context/tests/delivery_lifecycle.rs`; `crates/memory-context/tests/delivery_attempt_ledger.rs` |
| Applied evidence must represent actual adapter application and remain recoverable. | Python `GAppliedLedger` provides eight Applied reference cases; Rust T3 adapter apply and T4 recoverable saga are not established. | PARTIAL | `06-memory-context/reference-model/g_applied_ledger.py`; `06-memory-context/reference-model/test_g_applied_ledger.py` |
| Versioning and commits must preserve canonical state and support recovery. | Versioning, commit, rollback planning, and stale-base rejection exist; persistent T1 submission and restore reconciliation are not established. | PARTIAL | `crates/memory-context/tests/e2e_negative_paths.rs`: `stale_base_is_rejected_without_changing_snapshot` |
| Producers and publication must follow authoritative admission and ordering gates. | Typed admission and producer/dependency registration are not established. | PARTIAL | NOT VERIFIED |

## Unimplemented items

| Item | Why not implemented | Owner of the gap | Blocking milestone |
|---|---|---|---|
| Environmental identity fail-closed enforcement | Environmental identity dependency enforcement is not established. | CRATES/Context | MO-1 |
| Memory-content instruction and tool-authorization isolation | The required security boundary is not established by context construction and delivery preparation. | CRATES/AgentIntegration | MO-1 |
| Compaction, fidelity validator, Requirement Graph and Overflow Planner | No verified implementation entry point or test evidence. | CRATES/Compiler | MO-2 |
| Persistent T1 commit and durable storage | Existing commit and versioning behavior does not establish persistent atomic submission. | CRATES/Storage | MO-1 |
| T2 delivery-attempt durability and T3 adapter application | The reference delivery ledger does not establish durable attempt state or actual Applied adapter execution. | CRATES/Runtime | MO-2 |
| T4 recoverable saga and authoritative reconciliation triggers | Recoverable cross-participant execution and authoritative recovery triggers are not established. | CRATES/Runtime | MO-2 |
| Typed cursor, producer admission and dependency registration | Typed admission and producer/dependency registration are not established. | CRATES/BMCP | MO-3 |
| Protected publication ordering, current-use guard and COC JF-10 bridge | Cross-owner enforcement, current-use protection and the COC JF-10 bridge are not established. | Architecture Owner | MO-4 |
| PreparedParticipant/GID join and restore reconciliation | Cross-participant joining and recovery reconciliation are not established. | CRATES/Context | MO-4 |
| Durable audit and machine-readable Applied record | Durable audit evidence and a machine-readable Applied record are not established. | CRATES/Context | MO-4 |

## Responsible Owner

| Area | Responsible Owner | Evidence of ownership |
|---|---|---|
| Context implementation and context-specific reference behavior | CRATES/Context | Owner Ruling 2026-12-01; `crates/memory-context/` |
| Runtime delivery, adapter application and Applied evidence | CRATES/Runtime | Owner Ruling 2026-12-01; `crates/agent-integration/` |
| Storage and persistence implementation | CRATES/Storage | Owner Ruling 2026-12-01; `crates/memory-store/` |
| Architecture-level cross-owner decisions and gates | Architecture Owner | Owner Ruling 2026-12-01; `crates/agent-integration/`; `crates/memory-store/` |
| Reference-model ownership and implementation-boundary accountability | CRATES/Context | Owner Ruling 2026-12-01; `06-memory-context/reference-model/` |
| Entry-document governance and bilingual documentation gates | ARCH_DOC; META_GOV | Owner Ruling 2026-12-01; `scripts/check_bilingual_docs.py` |

## 6. #3049 contract-to-implementation correction and Context boundary

**Evidence baseline:** `origin/release/2026-12-09` at `5dd3778303cdde9f59add7840b835cb4f4d0170d` (which descends from the requested freeze `36b6d6d1f6d469f480019e85dad4ece090461d46`). PR #3049 is merged and its normative convergence is controlling contract text; neither that merge nor a contract declaration proves that the Rust implementation has passed the contract. The relevant normative sources are `context-version-contract-convergence.md` and `context-versioning.md` §14.7.1.

| Contract concern | Current implementation evidence | Status |
|---|---|---|
| Ordered `ContextSnapshotCanonicalization-V1` SHA-256 digest | `crates/memory-context/src/lib.rs:2498-2512` sorts by `entry_id`, serializes with `serde_json`, then emits `fnv1a64:` from a 64-bit FNV-1a loop. This is legacy behavior, not the ordered, domain-separated `sha256:` V1 profile (`context-versioning.md:580-596`; `context-version-immutability-decision.md:72,76`). | PARTIAL |
| `ContextReadFence` (including the contract's consistent-read guarantees) | Repository-wide `git grep ContextReadFence -- crates/` at this baseline returned no matches. Contract presence in #3010/#3049 is not implementation evidence. | NOT IMPLEMENTED |
| Scope-scoped durable idempotency | `lib.rs:2247-2250` stores records in a process-local `HashMap`; `lib.rs:2297-2299` constructs its key as `(ActorRef.actor_id, idempotency_key)`, omitting the contract-required `context_id` and `operation_family` dimensions from `(principal, context_id, operation_family, caller_key)` (`context-version-contract-convergence.md:332-345,360-364`). A conforming key MUST include both dimensions. The map and insert at `lib.rs:2374-2381` remain process-local and do not provide Storage-owned durable uniqueness, atomicity, or recovery. | PARTIAL |
| Idempotent replay before stale-base rejection | `lib.rs:2285-2287` returns `BaseVersionMismatch` before the idempotency lookup at `lib.rs:2297-2306`. A retry after the first commit advances the head can therefore fail on the stale base before the existing replay is returned. | PARTIAL |
| Authenticated Principal and I-issued Capability integration | Neither `Principal` nor `Capability` occurs under `crates/memory-context` at this baseline. `lib.rs:2297-2298` keys the local map with `ActorRef.actor_id`; an ActorRef is not authenticated Principal evidence or an I-issued authorization decision (`context-version-contract-convergence.md:270-306,332-350`). | NOT IMPLEMENTED |
| Build-time source/evidence/fence/currentness verification | `lib.rs:90-115` checks basic candidate shape and only requires non-empty `source_refs`; `lib.rs:1607-1633` invokes that check; `lib.rs:1754-1769` copies source/evidence refs into entries without resolving exact immutable revisions or checking live authority state. `orthogonal/forget_currentness.rs:42-70` is a supplied read-only view, not an authoritative live fence integrated into build/commit. Compare `context-version-contract-convergence.md:63-81,221-228,234-260`. | PARTIAL |

The statuses above describe the observed implementation only. `IMPLEMENTED` is not inferred from a normative clause, merged PR, type name, local reference model, or historical test inventory. No runtime gap is closed by this documentation correction.

### Context boundary: five non-equivalence red lines

The following distinctions are mandatory and MUST NOT be collapsed across layers:

1. `ContextTombstone` (deletion of a Context entry) **≠** `CanonicalForgetTombstone` (Canonical Forget).
2. Canonical Forget **≠** Physical Erasure.
3. HMAC Anchor validation passing **≠** independent Restore Anti-Rollback freshness validation passing.
4. Compiler Publication Gate passing **≠** authorization to read Context.
5. Adapter receiving ACK **≠** Agent having Applied the change.

These are separate facts, authorities, and acceptance predicates. Passing one does not imply, authorize, attest, or substitute for another.

<!-- BEGIN_ISSUE_3125_C2_CONTRACT -->
## Commit 1 MVCC Contract Coverage Alignment (Issue #3125 Commit 2)

- **Upstream Contract Reference**: Aligns coverage tracking with the converged Fence-Checked MVCC execution state machine (`BASE_SNAPSHOT_LOADED -> BUDGET_EVALUATED -> EDITS_STAGED -> RECONCILED -> VERSION_COMMITTED`, terminal `ABORTED`) defined in `context-version-contract-convergence.md`.
- **Canonical Error Mapping**: Coverage rows MUST track `#3116` canonical codes (`STALE_FENCE`, `BUDGET_EXCEEDED`, `RECONCILE_UNRESOLVABLE_CONFLICT`, `RECONCILE_CONFLICT_RETRY`, `VERSION_CONFLICT`) and zero-side-effect abort invariants (`No-Emit / No-Partial-Index / No-Leak-Lock`).
- **Scope Boundary**: Pure-architecture coverage index only; implementation gaps and cross-layer non-equivalence items remain governed by `#3061` with zero modifications to implementation code.
<!-- END_ISSUE_3125_C2_CONTRACT -->
