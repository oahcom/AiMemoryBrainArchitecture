# Local OpenCode / Agent Launch Guide (Daily 22:00 CST Release Train)

- Guide ID: AI-PROMPT-LOCAL-LAUNCH-001
- Version: 1.0
- Status: ACTIVE

**中文对应文档 / Chinese counterpart:** [LOCAL-OPENCODE-LAUNCH-001.zh-CN.md](LOCAL-OPENCODE-LAUNCH-001.zh-CN.md)

## 1. Entry & Baseline Sync (Fail-Open)
Before picking up a task in a local OpenCode / Codex / Claude Code session:

1. Claim the target GitHub Issue atomically (also syncs `baseline-digest:baseline-digest.md` into `.aimba/baseline_digest.md` in Fail-Open mode):
   ```bash
   python3 scripts/ci/claim_issue.py \
     --issue <ISSUE_NUMBER> \
     --session <UNIQUE_SESSION_ID>
   ```
2. Read `.aimba/baseline_digest.md` (if present) for the latest `main` SHA, required checks, and active governance baseline.
3. Branch cleanly from `origin/main` using `git checkout -b feat/issue-<N>-<slug> origin/main`.

## 2. PR & Machine-Verifiable Review Gate
1. Open a Pull Request targeting `main` (never `release/*` directly).
2. Ensure all 6 required checks pass on the latest HEAD SHA:
   - `BMCP conformance suite (hard gate)`
   - `GOV-DOC-001 structural checks`
   - `Test reachability`
   - `rust-workspace-test`
   - `rt-gates`
   - `crate-layering`
3. Obtain **2 consecutive independent cold-start 6-dimension `APPROVE` reviews** (`worker_session`, `reviewer_1_session`, `reviewer_2_session` must be 3 distinct non-empty session IDs) and record the `AIMBA_REVIEW_EVIDENCE` block in the PR body/comments with `head_sha` matching the current PR HEAD.
4. Apply label `ready-for-release`.

## 3. Daily 22:00 CST Release Train Boarding
- Do **not** merge directly into `main` (`main` stays locked outside the post-release fast-forward window).
- At 22:00 CST daily, the `vm-43-ubuntu` release train merges all verified `ready-for-release` PRs into `release/YYYY-MM-DD` in speculative batches (auto-bisecting and ejecting any conflicting PR with `release-ejected`), fast-forwards `release/YYYY-MM-DD -> main`, creates tag `vYYYY.MM.DD` + GitHub Release notes, and triggers `baseline-digest.yml` to refresh all agents.
