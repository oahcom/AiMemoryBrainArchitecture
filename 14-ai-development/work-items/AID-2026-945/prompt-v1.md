# AID-2026-945 Prompt Snapshot (v1)

Remediate Issue #1878 ("治理缺陷：required context 判定读取事件载荷 PR body 快照，rerun 不复算当前状态"):

1. `.github/workflows/repository-hygiene.yml`: subscribe `pull_request` to `types: [opened, synchronize, reopened, edited, ready_for_review]` and pass `--live-pr` to `scripts/ci/pr_context.py --github-env`.
2. `.github/workflows/bilingual-docs.yml`: pass `--live-pr` to `scripts/ci/pr_context.py --github-env`.
3. `scripts/ci/pr_context.py`: add `_fetch_pull_request(number)` fetching live `GET /repos/{owner}/{repository}/pulls/{number}` with fail-closed `PrContextError` and `--live-pr` opt-in on `resolve_context(live_pr: bool = False)`.
4. `scripts/ci/test_pr_context.py`: add `test_pull_request_live_pr_fetches_live_body` and `test_pull_request_live_pr_fails_closed_on_api_error`.
