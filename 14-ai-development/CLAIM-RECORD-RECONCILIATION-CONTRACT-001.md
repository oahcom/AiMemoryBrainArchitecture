# Claim-Record Reconciliation & PR-to-AID Cardinality Contract (`#1759`)

- **Document ID**: `CLAIM-RECORD-RECONCILIATION-CONTRACT-001`
- **Issue**: `#1759` (*chore(governance): reconcile the ledger-only, ref-only and multi-AID claim records*)
- **Status**: Normative (Pure-Arch Governance Convergence)
- **Target Branch**: `release/2026-12-12`
- **Executable Gate**: `scripts/ci/reconcile_claim_authorities.py`

<!-- BEGIN_ISSUE_1759_CLAIM_RECONCILIATION_CONTRACT -->

## 1. Dual-Authority Reconciliation Scope

Work-item claim identity spans three independently inspectable Git sources:
1. **Authority A (Claim Refs)**: immutable create-only refs `refs/heads/aid-claims/AID-*`.
2. **Authority B (Claim Ledger)**: append-only ledger records on `work-item-claims`.
3. **Target Tree Manifests**: `14-ai-development/work-items/AID-*/manifest.yaml`.

Reconciliation MUST remain **strictly read-only** by default (`--dry-run`). No historical claim ref, ledger row, or manifest may be silently deleted or rewritten merely to hide measured drift.

## 2. Six Exception Slices & Deterministic Classification

Every discrepancy discovered during a fresh dual-authority inventory MUST be classified into one or more of the six deterministic slices:

| Slice | Code | Definition | Default Disposition |
| --- | --- | --- | --- |
| Slice A | `A_ONLY` | Claim ref exists in Authority A without a B ledger projection or tree manifest. | `PENDING_OWNER_DECISION` (project or explicitly release with append-only history). |
| Slice B | `TREE_ONLY` | Manifest directory exists in target tree without a corresponding B ledger row. | `PENDING_OWNER_DECISION` (historical backfill or pre-registry exemption). |
| Slice C | `NULL_PR` | Ledger row has `pull_request: null` (legacy plain-commit anchor, bootstrap sentinel, or recoverable PR). | `PENDING_OWNER_DECISION` (preserve null, abandon bootstrap sentinel with history, or backfill verified PR). |
| Slice D | `MULTI_AID_PR` | One Pull Request is associated with more than one `AID-*` work item. | `HISTORICAL_BATCH_ALLOWLISTED` (`#354`, `#625`, `#1056`, `#1067`) or `CARDINALITY_VIOLATION` / `PENDING_OWNER_DECISION`. |
| Slice E | `STALE_CLAIMED_IN_TREE` | Ledger row remains `CLAIMED` even though its work-item manifest is already present in the target tree. | `PENDING_OWNER_DECISION` (keep reservation-only semantics or emit append-only `CLAIMED -> MERGED` transition). |
| Slice F | `ABANDONED_WITHOUT_HISTORY` | Ledger row has status `ABANDONED` without an append-only history transition record and reason. | `PENDING_OWNER_DECISION` (reconstruct verified previous status/timestamp/reason without fabrication). |

## 3. PR-to-AID Cardinality Enforcement

- **Default rule (1:1 cardinality)**: Every new Pull Request MUST own at most **one** `AID-*` work item across Authority A and Authority B.
- **Explicit historical allowlist**: Only verified legacy batch-registration PRs (`#354`, `#625`, `#1056`, `#1067`) and explicitly frozen pending-adjudication historical PRs (`#1329`, `#1661`, `#1663`, `#1685`) are recognized in the historical inventory.
- **Fail-closed enforcement**: Any newly introduced Pull Request associated with `>= 2` distinct `AID-*` IDs MUST fail `--check-cardinality` with `PR_AID_CARDINALITY_VIOLATION`.

## 4. Twelve Explicit Owner Adjudication Questions (`#1759`)

The reconciler tracks all 12 outstanding Owner decisions explicitly as `PENDING_OWNER_DECISION` until an audited Owner ruling lands:
- `Q01`: Slice A six ref-only records (project vs. explicit release).
- `Q02`: `AID-2026-447` / `AID-2026-449` shared issue `#719` & branch `fix/branch-freshness-doctrine`.
- `Q03`: `AID-2026-448` / `AID-2026-450` null-issue reservations.
- `Q04`: Slice B 17 tree-only records (ledger backfill vs. pre-registry exemption).
- `Q05`: Slice C seven migrated plain-commit anchor records (`AID-2026-004/005/006/008/009/011/014`).
- `Q06`: Bootstrap-only sentinels `AID-2026-262` / `AID-2026-263`.
- `Q07`: `AID-2026-313` attribution to PR `#1458`.
- `Q08`: Historical batch-registration PRs (`#354`, `#625`, `#1056`, `#1067`).
- `Q09`: `AID-2026-151` / `AID-2026-174` / `AID-2026-188` renumbering under PR `#1329` / `#1337`.
- `Q10`: Shared-PR records under PR `#1661` (`AID-2026-409`/`420`) and PR `#1663` (`AID-2026-412`/`414`).
- `Q11`: Distinctness of `AID-2026-427` / `AID-2026-431` under PR `#1685`.
- `Q12`: Post-merge `CLAIMED -> MERGED` lifecycle semantics (47 stale rows) and `ABANDONED` history for `AID-2026-187`, `AID-2026-333`, `AID-2026-406`.

## 5. Auditable, Resumable Migration Protocol

Any future authorized migration applying Owner decisions MUST:
1. Run read-only `--dry-run` first and pin both `authority_a_fingerprint` and `authority_b_commit_sha`.
2. Emit an idempotent, checkpointed migration plan (`checkpoint_id`, `step_id`, `work_item_id`, `precondition`, `append_only_action`, `owner_decision_ref`).
3. Refuse to execute any step whose `owner_decision_ref` is `PENDING_OWNER_DECISION` (fail-closed).
4. Re-run post-migration read-only verification proving zero unapproved cardinality violations and zero unexplained authority drift.

<!-- END_ISSUE_1759_CLAIM_RECONCILIATION_CONTRACT -->
