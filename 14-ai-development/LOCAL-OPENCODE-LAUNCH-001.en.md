# Local OpenCode / Agent Launch Guide (Daily 22:00 CST Release Train)

- Guide ID: AI-PROMPT-LOCAL-LAUNCH-001
- Version: 2.0
- Status: ACTIVE

**中文对应文档 / Chinese counterpart:** [LOCAL-OPENCODE-LAUNCH-001.zh-CN.md](LOCAL-OPENCODE-LAUNCH-001.zh-CN.md)

## 1. Auto-Loading and Issue Claim

1. OpenCode loads the three guardrail documents from root `opencode.json`. If relative paths are ignored, follow the manual fallback in `OPENCODE-AGENT-GUARDRAILS-001`.
2. Atomically claim the target Issue and sync the baseline in Fail-Open mode:
   ```bash
   python3 scripts/ci/claim_issue.py --issue <N> --session <UUID>
   ```
3. Read `.aimba/baseline_digest.md` if present and verify the latest `origin/main` baseline and governance requirements.
4. Create a clean branch: `git checkout -b feat/issue-<N>-<slug> origin/main`.

## 2. PR and Required Checks

1. Open a PR targeting `main`; never commit or merge directly to `main`, and never target `release/*` directly.
2. Verify all six checks pass on the latest HEAD:
   - `BMCP conformance suite (hard gate)`
   - `GOV-DOC-001 structural checks`
   - `Test reachability`
   - `rust-workspace-test`
   - `rt-gates`
   - `crate-layering`
3. Submit bilingual documentation changes as matched pairs and put `BILINGUAL-MANIFEST: COMPLETE` in the PR body.
4. Before applying `ready-for-release`, complete six-dimension reviews by one worker and two independent cold-start reviewers, with two consecutive zero-defect `APPROVE` rounds.
5. Each reviewer prompt must explicitly contain `oahcom/AiMemoryBrainArchitecture`, PR `#<N>`, the exact 40-character `head_sha`, and the review-intent term `review`. Each reviewer must inspect that exact PR HEAD; a different or abbreviated SHA does not satisfy this requirement.
6. Each reviewer must end their ordinary response body with exactly one standalone line: `Final Verdict: APPROVE` or `Final Verdict: REJECT`. This line must not appear inside a code block or quote block. When issuing `APPROVE`, the reviewer must not include any non-`APPROVE` `Status:`, `Conclusion:`, `Decision:`, or `结论:` key-value line, or prohibited negative phrases such as `cannot approve` or `不予批准`.
7. After collecting the three distinct session UUIDs, the coordinator posts the complete `AIMBA_REVIEW_EVIDENCE` comment only to `pr.comments`, never to the PR body. Only two consecutive independent `Final Verdict: APPROVE` results qualify the PR for boarding.
8. After applying `ready-for-release`, immediately freeze the branch. Do not push again.

## 3. Eleven-Field Machine-Verifiable Review Evidence

The three session UUIDs must be distinct: `worker_session`, `reviewer_1`, and `reviewer_2`. Both reviewers must have cold-start `session.create` records in `so-mcp`. Evidence must bind to the exact current PR HEAD.

**Post the complete `AIMBA_REVIEW_EVIDENCE` HTML comment as a PR Conversation comment.** `scripts/ci/release_train.py` scans only `pr.comments`; PR body evidence is not accepted.

Keep `AIMBA_REVIEW_EVIDENCE` as one compact JSON line with no raw newlines; encode reply newlines as `\n` and escape `-->` inside reply values. The five parser-required fields are `head_sha`, `worker_session`, `reviewer_1`, `reviewer_2`, and `verdict`; the six production provenance/fallback fields are `reviewer_1_prompt_sha256`, `reviewer_2_prompt_sha256`, `reviewer_1_reply_sha256`, `reviewer_2_reply_sha256`, `reviewer_1_reply`, and `reviewer_2_reply`. See `OPENCODE-AGENT-GUARDRAILS-001` for the exact JSON template; digests must match actual prompts and replies. Any HEAD change requires a fresh review.

## 4. Daily 22:00 CST Release Train

- `main` remains locked outside the release-train window. Never merge directly.
- The release train validates required checks and comment evidence for `ready-for-release` PRs. Ineligible PRs must not be promoted.
- The release train performs speculative integration, failure bisection and ejection, then follows the established governance process for release and baseline refresh. Documentation must never be presented as proof of an actual release or machine verification.

### Re-boarding after `release-ejected`

After a PR is removed from the release train with `release-ejected`, complete these six steps in order:

1. Rebase the PR branch onto the latest `origin/main`, resolve all conflicts, and fix any issues introduced or exposed by conflict resolution.
2. Push the repaired branch to the PR branch to establish a new exact 40-character `head_sha`.
3. Rerun all six required CI checks against the new HEAD and confirm that every check passes.
4. Repeat the 2/2 independent cold-start reviews against the new exact `head_sha`. Each reviewer prompt must explicitly contain `oahcom/AiMemoryBrainArchitecture`, PR `#<N>`, the new exact 40-character SHA, and the review-intent term `review`; each reviewer must inspect that exact HEAD and provide the required standalone final verdict.
5. The coordinator posts an updated `AIMBA_REVIEW_EVIDENCE` comment in `pr.comments`, matching the new `head_sha` and containing three genuine, distinct UUIDs: `worker_session`, `reviewer_1`, and `reviewer_2`.
6. Remove `release-ejected` and reapply `ready-for-release`. Immediately freeze the branch again. Do not push after reapplying `ready-for-release`.
