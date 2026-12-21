# Prompt Snapshot (v1) — Issue #4158

Fast, surgical implementation of remaining Issue `#4158` delta on `origin/release/2026-12-20`:

1. Create worktree `/home/ubuntu/worktrees/amba-issue-4158-sec` on branch `ci/issue-4158-persist-credentials` from `origin/release/2026-12-20`.
2. For the 13 read-only `.github/workflows/*.yml` files omitting `persist-credentials: false` on `actions/checkout`, verify none run `git push` or write to git remote, and add `persist-credentials: false` under `with:` of every `actions/checkout` step (preserving indentation and LF line endings). Do NOT touch any other workflow files or `14-ai-development/work-items/INDEX.md`.
3. Create a compliant Work Item directory `14-ai-development/work-items/AID-2028-014/` (`manifest.yaml`, `prompt-v1.md`, `session-evidence.md`).
4. Validate with `yaml.safe_load`, `scripts/ci/check_line_endings.py`, `scripts/ci/check_work_item_manifest_schema.py`, and `scripts/ci/check_work_item_claims.py`.
5. Commit, push `origin ci/issue-4158-persist-credentials`, and open a PR targeting `release/2026-12-20` with `Closes #4158` and the Work Item ID.
