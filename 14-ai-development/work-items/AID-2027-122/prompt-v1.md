当前时间 2026-12-10T01:10Z。立刻改用 `oachom-local` 的 Linux `/tmp/aimba-pr3347-fix`（**严禁使用 `D:\` 或 `/mnt/d/`**；如 `oachom-local` `/tmp` 也受限则改用 `vm-43-ubuntu` `/tmp/aimba-pr3347-fix`）完成 **PR #3347**（Issue #3226，最新 HEAD `2830ac6fdf2d36ac4f6b9cc2abc86d3659fa8319`）的 `Session Evidence` 根因修复与推送：
1. 在 `/tmp/aimba-pr3347-fix` 检出分支 `docs/wave-a8-storage-connection-restore-fence-issue-3226` 并确认相对 `origin/release/2026-12-10` `behind_by=0`（若落后则合并）。
2. 使用官方脚本 `scripts/ci/claim_work_item.py` 正式认领一个新的 `AID-2027-NNN` 绑定 PR #3347，生成合规 `manifest.yaml` / `prompt-v1.md` / `session-evidence.md`（如实引用 Issue #3226 中的真实证据 `commit:9d81638ecac5920e8da727368d603fe0273b8f14` 与现有 commit 元数据，严禁编造任何会话或评审 UUID）。
3. 使用 GraphQL `updatePullRequest` 补齐 PR #3347 正文的 `Related issue(s): #3226`、`AI-assisted work: YES`、`Work Item ID: AID-2027-NNN`、`Session evidence reference(s): 14-ai-development/work-items/AID-2027-NNN/session-evidence.md` 及 3 列映射表。
4. 本地运行 `GOV-DOC-001`、`Bilingual docs coverage`、`Session Evidence`（`scripts.governance.session_evidence.validate`）、`Repository hygiene`、`Source revision pointers` 全部通过后通过 SSH 正常推送（严禁 force-push，严禁发表评论或打 `ready-for-release` 标签）。
5. 回报最新 40 位 HEAD SHA、认领的 `AID-2027-NNN` 与本地全门禁结果。
