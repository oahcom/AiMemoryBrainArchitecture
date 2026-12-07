---
document_metadata:
  domain: ai-development
  role: guide
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-12-07"
      last_verification_note: "Metadata aligned with the repository document-management schema."
    usage_status: Active
    modification_status: Modified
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---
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
2. Read `.aimba/baseline_digest.md` (if present) for the latest active `release/YYYY-MM-DD` SHA, required checks, and active governance baseline.
3. Branch cleanly from the latest release baseline using `git checkout -b feat/issue-<N>-<slug> origin/release/YYYY-MM-DD`. Never use `origin/main` as the development baseline.

## 2. PR & Machine-Verifiable Review Gate

1. Open a Pull Request targeting the latest active `release/YYYY-MM-DD` branch. Never target `main`; only the Release Train promotes the release branch to `main`.
2. Ensure all six required checks pass on the latest PR HEAD SHA:
   - `BMCP conformance suite (hard gate)`
   - `GOV-DOC-001 structural checks`
   - `Test reachability`
   - `rust-workspace-test`
   - `rt-gates`
   - `crate-layering`
3. Complete two consecutive independent cold-start 6-dimension reviews. `worker_session`, `reviewer_1`, and `reviewer_2` must be distinct UUIDs that genuinely exist in the `so-mcp` SQLite database; each of the two reviewers must be created through a fresh cold-start `session.create`.
4. Each reviewer prompt must contain `oahcom/AiMemoryBrainArchitecture`, `PR #<N>`, the exact 40-character `head_sha`, and a review-intent term (such as `review`). The reviewer must inspect that exact HEAD.
5. Each reviewer must end their ordinary response body with a standalone line `Final Verdict: APPROVE` or `Final Verdict: REJECT`; this line must not be inside a code block or quote block. The PR is eligible for the release train only if both consecutive independent reviewers return `Final Verdict: APPROVE`. When issuing `APPROVE`, do not write any non-`APPROVE` `Status:`, `Conclusion:`, `Decision:`, or `结论:` key-value line, and do not include prohibited negative phrases such as `cannot approve` or `不予批准`. After collecting the three UUIDs, the coordinator may write the following evidence only to a PR comment (`pr.comments`), never to the PR body:
   `<!-- AIMBA_REVIEW_EVIDENCE: {"head_sha":"<40-char-sha>","worker_session":"<uuid>","reviewer_1":"<uuid>","reviewer_2":"<uuid>","verdict":"APPROVE_2X"} -->`
6. Normative documentation must be supplied as semantically aligned English/Chinese pairs; the PR body must contain `BILINGUAL-MANIFEST: COMPLETE`.
7. Add `ready-for-release` only after all requirements above are met. Freeze the branch immediately after applying this label; pushing again is strictly forbidden.

### Re-boarding after `release-ejected`

After ejection with `release-ejected`, complete these steps in order:
1. Rebase onto the latest `origin/release/YYYY-MM-DD`, resolve conflicts, and fix any issues introduced by conflict resolution. Never rebase onto `origin/main`.
2. Push the repaired branch to create a new exact `head_sha`.
3. Rerun all six required CI checks against the new HEAD and confirm every check passes.
4. Repeat the 2/2 independent cold-start reviews against the new exact `head_sha`; reviewer prompts must include the repository, PR number, new SHA, and `review` intent.
5. Have the coordinator write a PR comment in `pr.comments` containing the new matching `head_sha` and the three genuine, distinct UUIDs.
6. Remove `release-ejected` and reapply `ready-for-release`; freeze the branch again and do not push afterward.

## 3. Daily 22:00 CST Release Train Boarding
- Do **not** merge directly into `main` (`main` stays locked outside the post-release fast-forward window).
- At 22:00 CST daily, the `vm-43-ubuntu` release train merges all verified `ready-for-release` PRs into `release/YYYY-MM-DD` in speculative batches (auto-bisecting and ejecting any conflicting PR with `release-ejected`), fast-forwards `release/YYYY-MM-DD -> main`, creates tag `vYYYY.MM.DD` + GitHub Release notes, and triggers `baseline-digest.yml` to refresh all agents.
