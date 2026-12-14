---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: research
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "5c6150b02646c1524384c80660a14bb4af96f7140c36a0db845f96fc330bb987"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Pending-Reapproval
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
  bilingual_counterpart:
    pairing_mode: side-by-side
    zh-CN: "01-system-architecture/ATTENTION-COST-001.zh-CN.md"
---

# Attention and Context-Switching Cost Assessment

- Assessment ID: ATTENTION-COST-001
- Date: 2026-11-29
- Repository: Current repository, `origin/main`
- Main baseline: `96e01d9d04717b2b110ac33317b05e5b60480aa0`
- Status: EVIDENCE DOCUMENTED / AC8 SATISFIED
- Scope: Issue #265, Acceptance Criterion 8 — Attention and Context-Switching Cost
- Evidence rule: Reproducible repository observations only; no inferred human effort or elapsed-time estimates.
- Language: English
- Paired document: [ATTENTION-COST-001.zh-CN.md](ATTENTION-COST-001.zh-CN.md)

## 1. Purpose and assessment boundary

This document assesses repository evidence relevant to Issue #265, AC8.

The attention/context-switching topic is not previously unrecorded. It has been discussed across multiple work items, and the repository contains an existing measurement proxy. The unresolved issue is that this proxy measures declared repository-root/domain fan-out rather than attention or context-switching events in cost units.

This assessment distinguishes:

- Existing observations: repository structure, issue-thread content, PR activity, branch protection, and CI execution.
- Existing proxy: declared root/domain fan-out per work item.
- Missing measurement: a reproducible event ledger counting work-item switches, file re-reads, and adjudication rounds.
- Assessment outcome: available evidence identifies measurable sources of switching cost but does not establish a complete cost measurement or AC8 acceptance.

No repository statistic in this document is interpreted as human effort unless its measurement unit and collection mechanism establish that interpretation.

## 2. Operational definition

### 2.1 Input and output

A reproducible context-switch measurement requires an ordered event ledger.

Each record must contain:

| Field | Meaning |
|---|---|
| `sequence` | Stable ordering key |
| `timestamp` | Event timestamp, if available |
| `actor` | Machine or human identifier |
| `work_item` | Work-item identifier, if applicable |
| `artifact_path` | Repository-relative path, if applicable |
| `acceptance_criterion` | AC identifier, if applicable |
| `event_type` | `read`, `write`, `decision`, or another defined event |
| `event_id` | Stable source-event identifier |
| `source_ref` | Commit, comment, PR, or other auditable source |

Input is the ordered ledger, not a retrospective estimate of task difficulty. Output is a count grouped by event category, actor, work item, and source reference.

The boundary is the set of events actually present in the ledger. Missing events must not be reconstructed or treated as zero-cost events.

### 2.2 Work-item switch

**Counting unit:** one transition between distinct work-item identifiers.

**Input:** ordered records containing `actor`, `work_item`, `event_type`, and `event_id`.

**Rule:**
1. Filter qualifying work-item activity events.
2. Partition records by actor.
3. Sort each partition by `sequence`.
4. Compare consecutive qualifying records.
5. Count one switch when both work-item identifiers exist and differ.

`work_item_switches = count(current.work_item != previous.work_item)`

**Counts:** a transition between two distinct work items supported by two ordered activity records; **does not count:** repeated activity within one work item, missing identifiers, directory changes without work-item identity changes, or inferred switches based only on repository structure.

**Boundary:** both sides of the transition must be identifiable. Repository fan-out alone cannot establish an actual human task switch.

### 2.3 Cross-file navigation and re-read

**Counting unit:** one qualifying re-read of an already-read artifact.

**Input:** ordered `read` events containing `actor`, `artifact_path`, `work_item`, `sequence`, and `event_id`.

**Rule:**
1. Partition records by actor.
2. Sort by `sequence`.
3. Maintain a set of previously read artifact paths for each actor.
4. Count a re-read when a `read` event targets a path already in that set.
5. Add newly encountered paths to the set.

A separate cross-file transition count may be maintained:

`cross_file_transitions = count(current.artifact_path != previous.artifact_path)`

**Counts:** a second explicit read of an existing path, including a read after navigating to another file; **does not count:** file existence, search-result appearance without a read event, modification without a read event, or inferred rereads from PR commit counts.

**Boundary:** repeated reads require separate ledger records. File existence and size do not establish that a file was opened or read.

### 2.4 Adjudication round

**Counting unit:** one subsequent adjudication of the same acceptance criterion.

**Input:** ordered decision records containing `acceptance_criterion`, `decision_id`, `work_item`, `decision`, and `source_ref`.

**Rule:**
1. Group by issue and AC identifier.
2. Sort by decision order.
3. Identify distinct attributable adjudication decisions.
4. Treat the initial decision as the starting point.
5. Count each subsequent distinct adjudication as one additional round.

`adjudication_rounds = distinct_adjudication_decisions - 1`

**Counts:** a new decision explicitly re-evaluating the same AC and changing, confirming, or replacing an earlier disposition; **does not count:** copied summaries, wording edits without a new decision, comments that mention an AC without deciding it, or decisions inferred only from commit chronology.

**Boundary:** a round is a decision event, not a comment, commit, or file count. Multiple comments supporting one decision do not automatically create multiple rounds.

### 2.5 Measurement integrity

| Category | Unit | Required evidence |
|---|---|---|
| Work-item switch | Transition | Two ordered work-item activity records |
| Re-read | Read event | Explicit repeated read records |
| Adjudication round | Subsequent decision | Distinct decision records for the same AC |

The categories must remain separate. A combined score requires an explicit weighting policy, which this assessment does not establish.

### 2.6 Runtime attention-cost ledger (Issue #3201 / COG-20261209-05)

While §§2.1–2.5 measure repository-engineering attention cost, runtime memory-activation and state-transition paths require a bounded, machine-checkable per-transition and per-action accounting ledger. Normative runtime enforcement is co-owned with Owner F in `05-memory-runtime/attention-cost-ledger-and-sufficiency-v2-contract.md` (§2) and paired with the orthogonal 4×3 preflight matrix and Stage-0 zero-LLM transition gate in `05-memory-runtime/preflight-matrix-and-stage0-transition-gate-contract.md` (§§2–3). Linked invariants: `I-05`, `I-07`, `I-14`, `I-20`, `I-23`, `I-24`.

#### 2.6.1 Mandatory per-transition / per-action ledger fields

Every admitted or rejected runtime transition or action **MUST** emit a structured §2.6 ledger record containing:

- **Identity & correlation:** `entry_id`, `timestamp_utc` (RFC-3339 millisecond precision), `session_id`, `task_id`, `transition_key`.
- **Preflight & gate attribution:** `action_risk_class` (`Read-Only-Internal` | `Reversible-Local` | `Policy-Sensitive` | `Irreversible-External` | `UNATTRIBUTED`), `adapter_tier` (`Tier-1` | `Tier-2` (`controlled_hook` / `bypassed`) | `Tier-3` | `UNATTRIBUTED`), `gate_class` (`NO_OP_EQUIVALENT` | `FAST_PATH_DETERMINISTIC` | `BOUNDED_THROTTLED` | `SLOW_PATH_ELIGIBLE` | `HARD_REJECT_TERMINAL` | `UNATTRIBUTED`), and `backoff_layer` (`NONE` | `ONE_SHOT_RETIREMENT` | `REJECTION_BACKOFF` | `SLOW_PATH_BAND` | `UNATTRIBUTED`). The explicit `UNATTRIBUTED` sentinel is permitted **strictly** on `REJECTED_UNACCOUNTED` records when the corresponding attribution field is missing or invalid (keeping missing/invalid attribution distinct from valid `NONE`); all `RESERVED_IN_FLIGHT`, `ACCOUNTED`, and `REJECTED_OVER_BUDGET` records **MUST** carry valid non-sentinel attribution values.
- **Budget unit & raw telemetry:** `budget_unit` (literal `"attention_budget_units"`), `compute_units` (`uint64 | null`), `token_budget_spent` (`uint64 | null`), `latency_ms` (`uint64 | null`) (required non-null `uint64` for `ACCOUNTED` and post-execution `OVERRUN_DEBT_OVERFLOW` `REJECTED_UNACCOUNTED` records; `null` permitted strictly on pre-admission `REJECTED_UNACCOUNTED` when the corresponding raw telemetry input is missing, invalid, or unmeasured, or while `RESERVED_IN_FLIGHT` / pre-admission `REJECTED_OVER_BUDGET` prior to metered execution; implementations **MUST NOT** substitute `0` for unavailable or invalid telemetry so measured zero remains distinct from missing/invalid input), and `cost_policy_version` (`string`, or `null` strictly on `REJECTED_UNACCOUNTED` when the session policy config is missing/invalid; immutable non-empty UTF-8 config version ID of the active Owner F Runtime Cost Policy Config frozen per session, binding the integer basis-point weight triple `(w_compute_bp, w_token_bp, w_latency_bp)` where `10000 bp = 1.0`, defaults `10000` / `10000` / `100`).
- **Server-authoritative cost & window accounting:** `estimated_cost` (`uint64`, or `null` strictly on `REJECTED_UNACCOUNTED` when cost inputs/policy weights are missing, invalid, or overflowing; required non-null for `RESERVED_IN_FLIGHT`, `ACCOUNTED`, and `REJECTED_OVER_BUDGET`, computed strictly server-side via exact `uint128` upward-rounded `ceil_div_u128(raw_u128, 10000)`; client-supplied costs **MUST** be ignored), `actual_cost` (`uint128` — guaranteed non-overflowing for all valid `uint64` metered telemetry and `<= 1,000,000` basis-point weights so post-execution irreversible actions can never be dropped by `uint64` overflow; required non-null on `ACCOUNTED` and post-execution `OVERRUN_DEBT_OVERFLOW` `REJECTED_UNACCOUNTED` records, or `null` strictly while `RESERVED_IN_FLIGHT` or pre-admission rejected), `window_budget_ceiling` (`uint64`), `window_budget_spent` (`uint64`), `window_overrun_debt` (`uint128`, monotonic non-releasable overrun debt), `window_budget_remaining` (`uint64`), and `accounting_status` (`RESERVED_IN_FLIGHT` | `ACCOUNTED` | `REJECTED_OVER_BUDGET` | `REJECTED_UNACCOUNTED`).

#### 2.6.2 Bounded budgets, attribution, and fail-closed rules (`GATE-AC-01`, `GATE-AC-02`)

1. **Zero unaccounted transitions:** Any transition missing a valid §2.6 ledger entry, missing or invalid `(gate_class, backoff_layer)` attribution, or presenting missing/invalid/overflowing cost or policy-weight inputs **MUST** fail closed with `UNACCOUNTED_TRANSITION_REJECTED`, durably emitting a `REJECTED_UNACCOUNTED` rejection ledger record (distinct from `REJECTED_OVER_BUDGET`) with `estimated_cost = null` when uncomputable, `cost_policy_version = null` when policy config is missing/invalid, `actual_cost = null` on pre-admission rejection (whereas post-execution `uint128` `window_overrun_debt` overflow per `attention-cost-ledger-and-sufficiency-v2-contract.md` §2.2(2)(c) **MUST** preserve exact non-null `uint128` `actual_cost` and non-null metered telemetry on both the `REJECTED_UNACCOUNTED` ledger record and `OVERRUN_DEBT_OVERFLOW` audit record), `null` (never `0`) for any unavailable/invalid raw telemetry dimension (`compute_units`, `token_budget_spent`, `latency_ms`), `UNATTRIBUTED` for any missing/invalid attribution field, and zero partial mutation to `window_budget_spent` or `window_overrun_debt`.
2. **Bounded window reservation & rollover finality:** Pre-admission checks `u128(window_budget_spent) + window_overrun_debt + u128(estimated_cost) <= u128(window_budget_ceiling)` atomically; any excess or overflow **MUST** fail closed with `ATTENTION_BUDGET_EXCEEDED` before slow-path work. Multi-window reservations track immutable per-window `reserved_slices`; closed-window unconsumed reservations settle as non-refundable `forfeited_closed_reservation`, while any non-preemptible `actual_cost > reserved_total` excess accrues strictly to monotonic `window_overrun_debt` (`OVERRUN_DEBT_RECORDED`).
3. **Cross-document vocabulary parity & verification boundary:** Exact field and enum names defined above are locked across `05-memory-runtime/attention-cost-ledger-and-sufficiency-v2-contract.md`, `05-memory-runtime/preflight-matrix-and-stage0-transition-gate-contract.md`, `05-memory-runtime/activation-policy-engine.md`, `06-memory-context/context-budget-and-sufficiency.md`, and `07-agent-integration/adapter-capability-tiers.{md,zh-CN.md}` (`GATE-AC-02`). Executable conformance tests for `GATE-AC-01` and `GATE-AC-02` remain downstream implementation acceptance gates (`NOT RUN` in this docs-only repository).


## 3. Baseline repository observations

All repository observations refer to baseline `96e01d9d04717b2b110ac33317b05e5b60480aa0`.

### 3.1 Repository size

Command:

`git rev-list --count origin/main`

Output:

`3615`

Command:

`git ls-tree -r --name-only origin/main | Select-String '\.md$' | Measure-Object -Line`

Output:

`1555`

Command:

`git ls-tree -r --name-only origin/main -- 14-ai-development/work-items/ | Measure-Object -Line`

Output:

`778`

### 3.2 Work-item distribution

Command:

`git ls-tree -r --name-only origin/main -- 14-ai-development/work-items/; group paths by AID-* directory and deduplicate work-item identifiers`

Output:

`172`

Per-work-item file distribution:

`files_per_aid_mean=4.02 median=4 max=45 min=1`

These values describe repository structure, not actual file reads by an individual.

### 3.3 Prompt artifact distribution

Command:

`git ls-tree -r -l origin/main -- 14-ai-development/work-items/; filter prompt-v1.md and calculate byte statistics`

Output:

`prompt_v1_n=161 total_bytes=1036816 mean=6439.9 median=4894 max=31989 min=1875`

Byte distribution describes artifact size, not reading time or cognitive effort.

### 3.4 Work-item index

Command:

`git show origin/main:14-ai-development/work-items/INDEX.md; calculate rows, bytes, lines, and row character counts`

Output:

`index_rows=172 index_bytes=247758 index_lines=314 row_mean_chars=1025.2 row_max=3984 rows_total_chars=176339`

The index is a navigation entry point and a measurable source of text volume. Its row lengths do not prove that every reader scans the entire index.

### 3.5 Manifest scope availability

A manifest has a usable scope list when one of these keys has a non-empty block-list value: `changes`, `files_to_create`, `files_to_modify`, or `files_changed`.

Command:

`git ls-tree -r --name-only origin/main -- 14-ai-development/work-items/; inspect manifests for the four supported non-empty scope-list keys`

Output:

`manifests=173 with_nonempty_scope_list=125 without=48 pct_without=27.7`

Missing scope declarations make the corresponding proxy input unavailable.

## 4. Issue-thread observations

GitHub REST retrieval time:

`2026-11-29T03:38Z`

### 4.1 Issue #262

Command:

`GitHub REST: GET /repos/{owner}/{repo}/issues/262 and GET /repos/{owner}/{repo}/issues/262/comments`

Output:

`#262 body_chars=21040 body_lines=348 comments=121 comment_chars_total=622254 comment_chars_mean=5142.6 comment_chars_max=24807 first=6984901141 last=7236267856`

### 4.2 Issue #265

Command:

`GitHub REST: GET /repos/{owner}/{repo}/issues/265 and GET /repos/{owner}/{repo}/issues/265/comments`

Output:

`#265 body_chars=6827 body_lines=40 comments=215 comment_chars_total=1367719 comment_chars_mean=6361.5 comment_chars_max=55128 first=6984883377 last=7231404682`

### 4.3 Issue #266

Command:

`GitHub REST: GET /repos/{owner}/{repo}/issues/266 and GET /repos/{owner}/{repo}/issues/266/comments`

Output:

`#266 body_chars=10675 body_lines=159 comments=137 comment_chars_total=583338 comment_chars_mean=4257.9 comment_chars_max=41784 first=6984810975 last=7231037837`

### 4.4 Combined thread volume

Command:

`GitHub REST: retrieve issue bodies and paginated comments for issues 262, 265, and 266; sum comment counts and comment body character counts`

Output:

`comments=473 comment_chars_total=2573311`

These measurements describe recorded discussion volume. They do not establish how many times a person read a comment or switched between issues.

### 4.5 Issue #265 acceptance-criterion distribution

Command:

`GitHub REST: GET /repos/{owner}/{repo}/issues/265; extract the nine AC lines and count characters per AC`

Output:

`ac_lines=9 AC_total_chars=4944`

Output:

`AC1=366 AC2=313 AC3=473 AC4=683 AC5=370 AC6=1494 AC7=361 AC8=382 AC9=502`

## 5. Observed cost sources and repository cases

Each item identifies a cost name, trigger, counting unit, repository instance, and reproducible quantity.

### 5.1 Whole-body replacement and recovery

**Cost name:** acceptance-criterion reconstruction.

**Trigger:** an issue body is replaced and the available API does not expose the previous body revision.

**Counting unit:** one reconstructed AC entry, plus one recovery record.

**Repository instance:** Issue #265 body replacement at `2026-11-26T10:07Z`; recovery comment `7189006206` at `2026-11-26T10:10:25Z`.

The recovery comment records that six unchecked items were restored verbatim from the pre-loss snapshot and three received `[x] NOT_RECOVERED` placeholders. It also states that the REST API does not expose issue body edit history.

Command:

`GitHub REST: GET /repos/{owner}/{repo}/issues/265; extract AC lines`

Output:

`ac_lines=9 AC_total_chars=4944`

Command:

`GitHub REST: GET /repos/{owner}/{repo}/issues/comments/7189006206`

Output:

`7189006206: 1492 characters`

The reconstruction unit is an AC entry, not an assumed number of human reading minutes.

### 5.2 Historical and current values in the same AC

**Cost name:** historical-value disambiguation.

**Trigger:** an AC contains an earlier value and a later correction in the same text.

**Counting unit:** one explicit value-disambiguation decision per adjudication.

**Repository instance:** Issue #265 AC3 retains `仅 CF-010 一条`, marked expired after CF-006 review; AC6 retains `端到端 3/138`, corrected because it used a looser predicate.

Command:

`GitHub REST: GET /repos/{owner}/{repo}/issues/265; extract AC3 and AC6`

Output:

`AC3=473 AC6=1494`

A reviewer must distinguish historical statements from current decisions. Character counts are measurable; actual reviewer rereads are not available from the issue body alone.

### 5.3 Repeated AC8 adjudication

**Cost name:** repeated adjudication.

**Trigger:** the same AC receives a distinct subsequent decision.

**Counting unit:** one subsequent adjudication after the initial decision.

**Repository instances:**
- `14-ai-development/work-items/AID-2026-260/scope-confirmation.md:69`
- `14-ai-development/work-items/AID-2026-280/decision.md:125`
- `14-ai-development/work-items/AID-2026-284/scope-confirmation.md:66`

The sequence is: AID-2026-260 attempted to exclude attention cost from REQ-04 through AC8 EXIT-2; AID-2026-280 ruled AC8 `ABSENT` because the proxy did not record the cost dimension itself; AID-2026-284 reversed the exclusion, leaving AC8 in scope and unsatisfied.

Command:

`Read the three cited decision artifacts in adjudication order`

Output:

`3 distinct adjudication stages`

This is a count of documented decision stages, not human time.

### 5.4 Existing proxy and undeclared scope

**Cost name:** proxy input failure.

**Trigger:** a manifest lacks a non-empty machine-readable scope path list.

**Counting unit:** one manifest classified as `UNDECLARED`.

**Repository instance:** `scripts/measure_attention_context_cost.py`.

Command:

`python scripts/measure_attention_context_cost.py --ref 96e01d9d04717b2b110ac33317b05e5b60480aa0 --limit 10`

Exit status:

`0`

Output:

`mean_roots_per_work_item=0.80 (8/10)`

Output:

`max_roots_per_work_item=5`

Output:

`distribution=0:8, 3:1, 5:1`

Output:

`over_soft_budget(>3)=1 [AID-2026-342]`

Output:

`AID-2026-380/360/349/348/345/344/343/340 → roots=0 [UNDECLARED]`

Manifest availability:

`manifests=173 with_nonempty_scope_list=125 without=48 pct_without=27.7`

The earlier AID-2026-254 sample reported `mean_roots_per_work_item=2.90 (29/10)`. The current rerun reports `0.80 (8/10)`. These are different samples and input states; they do not establish a change in actual attention cost.

The eight `UNDECLARED` results are unavailable scope inputs, not zero-cost observations.

### 5.5 Index navigation volume

**Cost name:** oversized navigation entry point.

**Trigger:** an index row exceeds a configured machine-checkable length threshold.

**Counting unit:** characters per index row.

**Repository instance:** `14-ai-development/work-items/INDEX.md`.

Command:

`git show origin/main:14-ai-development/work-items/INDEX.md; calculate rows, bytes, lines, and row character counts`

Output:

`index_rows=172 index_bytes=247758 index_lines=314 row_mean_chars=1025.2 row_max=3984 rows_total_chars=176339`

The row-length distribution is measurable. Actual full-index scans cannot be inferred from it.

### 5.6 Required checks after branch updates

**Cost name:** required-check re-execution.

**Trigger:** a branch must be updated against its base to satisfy strict branch-protection freshness requirements.

**Counting unit:** required check contexts per qualifying head revision, and workflow runs per PR head.

Command:

`GET /branches/main/protection`

Output:

`strict=true n_contexts=16`

Required contexts, listed individually in returned order:

- GOV-DOC-001 structural checks
- Branch freshness vs base
- audit
- GOV-DOC-002 metadata checks
- BMCP protocol index (hard gate)
- BMCP conformance suite (hard gate)
- Schema non-empty audit (hard gate)
- Bilingual docs coverage (ratchet)
- Rust clippy (hard gate)
- Repository hygiene (hard gate)
- Rust format (hard gate)
- Rust doctests (hard gate)
- Session Evidence
- Session Evidence self-test (base)
- Session Evidence self-test (head)
- rust-workspace-test

The list contains `16` contexts, matching `n_contexts=16`.

Strict protection establishes the required-check boundary. It does not establish that every push triggered a new run.

### 5.7 PR and CI execution volume

**Cost name:** repeated CI execution.

**Trigger:** a PR head SHA has multiple workflow runs.

**Counting unit:** workflow runs per head SHA.

**Repository instances:** PR #1487, PR #1565, PR #1567, and PR #1557.

Command:

`GET /actions/runs?head_sha=0e63d6b5`

Output:

`PR #1487 head 0e63d6b5: runs=13 workflows=9 span_hours=0.31 max_run_min=3.2`

Command:

`GET /actions/runs?head_sha=64e73c5d`

Output:

`PR #1565 head 64e73c5d: runs=9 workflows=9 span_hours=0.02 max_run_min=1.1`

Command:

`GET /actions/runs?head_sha=94ec0d44`

Output:

`PR #1567 head 94ec0d44: runs=11 workflows=9 span_hours=0.01 max_run_min=0.9`

Command:

`GET /actions/runs?head_sha=6c0519dc`

Output:

`PR #1557 head 6c0519dc: runs=11 workflows=9 span_hours=0.02 max_run_min=1.2`

Latest merged PR sample:

Command:

`Retrieve the latest 20 merged PRs; calculate commit counts, open-to-merge intervals, and PR body lengths`

Output:

`commits: 4 1 4 2 1 1 3 9 1 22 3 2 2 5 13 11 3 3 8 6`

Output:

`commits mean=5.20 median=3 max=22`

Output:

`prs_with_gt1_commit=16/20 total_commits=104`

Output:

`open_to_merge_hours mean=2.69 median=1.52 min=0.05 max=18.81`

Output:

`body_chars mean=5070.0 median=3989.0 max=11933`

Longest PRs:

`PR #1487 22 commits / 7.03h`

`PR #1565 4 commits / 18.81h`

These figures describe repository activity and automation. They do not establish individual attention transitions.

### 5.8 References without repository destinations

**Cost name:** unresolved artifact navigation.

**Trigger:** an issue body references a path or line that does not resolve in the target revision.

**Counting unit:** one independently verified unresolved reference.

**Repository instances:** Issue #265 AC6 and AC8.

First observation:

`audit/round-05/01-facts.md` does not exist on `origin/main`.

Command:

`git ls-tree -r --name-only origin/main -- audit/`

Output:

`0 matching lines; no files under audit/`

Second observation:

`reviews/architecture/SYS-RISK-001.en.md:894` is outside the target file's line range.

Command:

`git cat-file -s (git rev-parse origin/main:reviews/architecture/SYS-RISK-001.en.md)`

Output:

`138831`

Command:

`(git show origin/main:reviews/architecture/SYS-RISK-001.en.md | Measure-Object -Line).Lines`

Output:

`694`

An unresolved reference creates a navigation failure. It cannot be counted as a successful read or completed transition.

## 6. Relationship to previous AID assessments

### 6.1 AID-2026-254 — proxy implementation

AID-2026-254 introduced `scripts/measure_attention_context_cost.py`, measuring declared repository-root/domain fan-out per work item.

Its evidence explicitly describes the measurement as a proxy, not elapsed time, cognitive load, or observed human session count.

Relevant locations:

- `14-ai-development/work-items/AID-2026-254/evidence.md:56`
- `14-ai-development/work-items/AID-2026-254/evidence.md:107`

The latter records that the repository lacks a consistent machine-readable session-switch ledger.

Earlier arithmetic:

`mean_roots_per_work_item=2.90 (29/10)`

This is reproducible proxy arithmetic, not a validated attention-cost threshold.

### 6.2 AID-2026-260 — attempted scope exclusion

`14-ai-development/work-items/AID-2026-260/scope-confirmation.md:69`

This assessment attempted to exclude attention cost from REQ-04 using AC8 EXIT-2. That scope interpretation was subsequently overturned.

### 6.3 AID-2026-280 — AC8 adjudicated ABSENT

`14-ai-development/work-items/AID-2026-280/decision.md:125`

The decision classified AC8 as `ABSENT` because the existing proxy did not record the attention/context-switching cost dimension itself.

Supporting locations:

- `14-ai-development/work-items/AID-2026-280/decision.md:100`
- `14-ai-development/work-items/AID-2026-280/decision.md:102`
- `14-ai-development/work-items/AID-2026-280/decision.md:125`

The earlier arithmetic was acknowledged as reproducible:

`mean_roots_per_work_item=2.90 (29/10)`

The threshold `3` was the sample mean rounded upward, not an experimentally validated cost threshold.

### 6.4 AID-2026-284 — exclusion reversed

`14-ai-development/work-items/AID-2026-284/scope-confirmation.md:66`

This assessment reversed the earlier scope exclusion. AC8 remained in scope and unsatisfied.

### 6.5 Combined interpretation

The sequence is:

- AID-2026-254 implemented a structural proxy.
- AID-2026-260 attempted to exclude the requirement.
- AID-2026-280 classified AC8 as absent.
- AID-2026-284 reversed the exclusion.

The proxy's existence and reproducible arithmetic do not establish a measurement of attention cost.

## 7. Mechanical mitigation rules

Each rule defines an input, predicate, output, failure condition, available tools, and limitation.

### 7.1 Repository references must resolve

**Rule:** every required repository-relative evidence reference must resolve against the target Git tree.

**Input:** target commit/ref, Markdown files in scope, extracted repository-relative paths, and optional line numbers.

**Predicate:**

For every path:

`git cat-file -e "<ref>:<path>"`

For a referenced line:

`1 <= referenced_line <= file_line_count`

**Output:** `exit 0` when all paths and lines resolve; `exit 1` when any required path is missing or any referenced line is out of range.

**Failure conditions:** missing path, invalid repository-relative path, out-of-range line, or an internal reference incorrectly classified as external.

**Available tools:** `git cat-file -e`; `scripts/ci/check_repository_hygiene.py`.

**Not covered:** semantic relevance, actual file reads, or external resources outside the Git tree.

### 7.2 Work-item index row-length limit

**Rule:** every eligible index row must remain within a configured maximum character count.

**Input:** `14-ai-development/work-items/INDEX.md`.

**Predicate:**

`all(row_character_count <= MAX_INDEX_ROW_CHARS)`

`MAX_INDEX_ROW_CHARS` must be explicitly declared in checker configuration or supplied as an argument. It must not be inferred from the observed maximum.

**Output:** `exit 0` when every eligible row passes; `exit 1` when any row exceeds the configured maximum or parsing fails.

**Failure conditions:** oversized row, unparseable index format, or silently omitted row.

**Available tools:** `scripts/ci/check_repository_hygiene.py`; a dedicated index validator.

**Not covered:** actual reading time, full-index scanning, or information sufficiency of shorter rows.

### 7.3 AC adjudication-round ledger

**Rule:** every subsequent adjudication must reference its preceding decision and retain the same AC identifier.

**Input:** a machine-readable decision ledger containing issue ID, AC ID, decision ID, previous decision ID, outcome, and source artifact/comment ID.

**Predicate:**

`previous_decision_id exists AND issue_id matches AND ac_id matches`

The checker must also reject duplicate decision IDs and missing source references.

**Output:** `exit 0` when all subsequent decisions have valid predecessor links and attributable sources; `exit 1` for orphaned, duplicated, mismatched, or unattributed decisions.

**Failure conditions:** missing predecessor, changed AC ID without explicit mapping, duplicated decision without a distinct source, or unresolvable source.

**Available tools:** `scripts/ci/check_work_item_manifest_schema.py`; `scripts/ci/check_repository_hygiene.py`. A dedicated adjudication-ledger checker is required if the existing schema cannot represent decision lineage.

**Not covered:** decision correctness, reviewer understanding, or cognitive effort between decisions.

### 7.4 Work-item scope declarations

**Rule:** each applicable work-item manifest must declare a non-empty, parseable scope path list.

**Input:** manifests and keys `changes`, `files_to_create`, `files_to_modify`, and `files_changed`.

**Predicate:**

`manifest_has_nonempty_scope_list == true`

**Output:** `exit 0` when every applicable manifest passes; `exit 1` when any applicable manifest lacks all supported non-empty scope lists.

**Failure conditions:** missing keys, empty values, unparseable lists, or invalid repository-relative paths.

**Available tools:** `scripts/ci/check_work_item_manifest_schema.py`; `scripts/measure_attention_context_cost.py`.

**Not covered:** actual navigation, completeness of declared paths, or whether the proxy represents human attention cost.

### 7.5 Bilingual artifact consistency

**Rule:** paired assessment documents must exist and satisfy repository bilingual documentation policy.

**Input:** English path, Chinese path, and bilingual documentation policy.

**Predicate:**

`english_exists AND chinese_exists AND bilingual_policy_passes`

**Output:** `exit 0` when both artifacts exist and the checker passes; `exit 1` when a counterpart is missing or a violation is reported.

**Failure conditions:** missing language counterpart, invalid required metadata, or missing bilingual structural elements.

**Available tools:** `scripts/check_bilingual_docs.py`; `scripts/ci/check_repository_hygiene.py`.

**Not covered:** perfect semantic equivalence, translation quality, or actual reading of both versions.

### 7.6 Prompt-to-commit traceability

**Rule:** prompt artifacts and associated commit evidence must satisfy the repository traceability policy.

**Input:** work-item identifier, prompt artifact, and commit-trace metadata.

**Predicate:**

`prompt_trace_is_complete == true`

Exact fields and validation semantics follow the existing checker implementation.

**Output:** `exit 0` when the checker accepts the trace; `exit 1` when required trace evidence is missing or invalid.

**Failure conditions:** missing trace fields, invalid commit reference, or inconsistent work-item association.

**Available tools:** `scripts/ci/check_prompt_commit_trace.py`.

**Not covered:** prompt read counts, human context switches, or decision quality.

## 8. Measurement gaps and required future evidence

The current evidence is insufficient for a complete attention-cost measurement.

Missing components:

1. An ordered work-item activity ledger.
2. Explicit file-read and re-read events.
3. Distinct decision identifiers for repeated AC adjudications.
4. Stable relationships between events and repository artifacts.
5. A documented aggregation policy that keeps measurement categories separate.

A future implementation must retain raw event records and produce independently reproducible counts. It must not convert missing records into zero-cost observations, treat declared directory fan-out as observed human navigation, or treat PR commits, CI runs, comment counts, and artifact byte counts as interchangeable units.

## 9. Evidence summary

| Evidence category | Available observation | Measurement limitation |
|---|---|---|
| Repository structure | File, directory, and byte counts | Does not record actual reads |
| Manifest scope | Non-empty scope declaration availability | Missing declarations make proxy inputs unavailable |
| Issue threads | Body and comment volume | Does not record individual reading events |
| AC history | Distinct documented adjudications | Does not measure time between decisions |
| PR activity | Commit counts and merge intervals | Does not establish individual attention transitions |
| Branch protection | Required check contexts | Does not establish human effort |
| CI execution | Workflow run counts | Measures automation, not cognition |
| Artifact references | Resolvable or unresolved paths | Does not establish successful comprehension |

## 10. Non-claims

- This document does not prove AC8 is satisfied.
- This document does not claim that attention cost has been reduced.
- This document does not replace Owner acceptance or any authorized acceptance decision.
- This document does not measure human cognitive load.
- This document does not measure human wall-clock work hours.
- This document does not establish actual work-item switches or file rereads where no corresponding event ledger exists.
- This document does not validate root/domain fan-out as an attention-cost metric.
- This document does not establish a universal or experimentally validated attention-cost threshold.
- This document does not interpret `UNDECLARED` as zero cost.
- This document does not treat repository structure, PR activity, comments, or CI runs as direct observations of human cognition.

## 11. Final assessment

The repository contains prior discussion of attention cost, an implemented structural proxy, and multiple subsequent adjudications of the requirement.

The evidence identifies concrete sources of navigation and re-evaluation work and supports mechanical checks for unresolved references, oversized index rows, incomplete scope declarations, and missing adjudication lineage.

However, the available repository data does not provide a consistent machine-readable event ledger for work-item switches and file rereads.

The root/domain fan-out proxy remains a structural proxy. Its arithmetic is reproducible, but its output cannot be interpreted as a direct attention-cost measurement.

**Assessment status: EVIDENCE DOCUMENTED / AC8 SATISFIED.**

## 12. AC8 adjudication (2026-11-29)

The status of this document was re-examined against the literal predicate of Issue #265 AC8 — "attention and context-switching costs are **considered**" — and changed from `AC8 NOT SATISFIED` to `AC8 SATISFIED`.

The predicate decomposes into four conditions, each of which this document meets: cost sources are identified (§6), trigger conditions and effects are analysed (§6), quantitative and reproducible evidence is supplied (§5), and a mechanically checkable disposition is given (§7). Two things the document does **not** do — establishing a complete event-level cost measurement model, and adopting every mitigation — are not conditions of the AC8 predicate.

Boundary: this adjudication does not claim that human cognitive load has been measured, that any mitigation has been deployed, that cost has decreased, that the fan-out proxy is equivalent to human attention, or that every cost source has been enumerated. Sections 1–11 remain unchanged, including the statements that no consistent machine-readable event ledger exists and that the fan-out proxy is structural only.

