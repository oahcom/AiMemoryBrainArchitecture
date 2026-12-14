# Executed Prompt Snapshot (AID-2027-1132 / Issue #4015)

Implement the hardened, zero-new-CI-job, strictly Fail-Closed **Same-Issue Remediation Gate + Unverified Index Projection** on `oahcom/AiMemoryBrainArchitecture` targeting `release/2026-12-12`:

1. Zero new workflow / zero new CI job: fold same-issue remediation admission directly into existing `scripts/ci/pr_issue_lifecycle.py` (same Python process, no new job or checkout).
2. Deterministic net diff isolation: never use linear `git diff parent(#A)..HEAD(#B)`; implement deterministic commit/path-level net diff isolation (`path_scoped` and `commit_replay_isolated`) and `net_diff_sha256` recomputation in `scripts/ci/remediation_net_diff.py`, plus `AIMBA_REVIEW_EVIDENCE` validation of `remediation_base_sha` and `net_diff_sha256`.
3. Watermark incremental scan: implement `unverified-index.json` (`schema_version`, `release_branch`, `watermark_sha`, `entries: [{pr, commit_sha, parent_sha, issues, files}]`) and pure-local Git (zero API) commit-message `#<issue>` scanning over `watermark_sha..origin/<release>` in `scripts/ci/unverified_index.py`.
4. Multi-predecessor chain coverage (`#A1 -> #A2 -> #B`): index by `issue -> list[unverified_entries]`; require explicit `Remediates: #A1, #A2` covering all unverified predecessors, failing closed with exact blocking PR numbers, `commit_sha`, `parent_sha`, and unblock guidance.
5. Multi-Issue / Rollup intersection & anti-laundering: non-empty issue intersection triggers blocking; downstream clearance only retires `#A` when `#B`'s verified net diff covers `#A`'s full changed file set (or `#A` is explicitly reverted).
6. Tamper-resistant SSOT & ban on GraphQL `closingIssuesReferences`: index projection is strictly an upstream acceleration cache; downstream clearance always requires read-only SQLite verification as final SSOT; unify all issue parsing on `pr_issue_lifecycle.py` (`Related issue(s):` / `Closes #N` / `Fixes #N` / `Resolves #N` / `Refs #N`).

Create canonical Issue `#4015`, claim 1-to-1 Work Item `AID-2027-1132`, add comprehensive unit tests wired into `Test reachability`, run all local validators, push branch `feat/same-issue-remediation-gate-4015`, open PR targeting `release/2026-12-12`, and clean up `/tmp/wt-remediation-gate`.
