在 /home/ubuntu/.worktrees/wt-trackaf-claim-fix 基于最新 origin/release/2026-12-10 提交 Option B Work-item claim uniqueness (CLAIM_INVALID) 根因豁免 PR：
1. 将当前远端损坏的 AID-2027-171、AID-2027-210、AID-2027-211、AID-2027-215 的精确 40 位 tip SHA 写入 scripts/ci/baselines/aid-claim-orphan-refs.txt（按精确 SHA 钉死）。
2. 在 scripts/ci/check_work_item_uniqueness.py 中为 AID-2027-201 的精确 40 位 SHA (bcdc260a9e1281533e4cf3f8ca861bf27d926cb5) 增加按精确 SHA 钉死的基线豁免（legacy lowercase status: claimed）。
3. 本地运行 check_work_item_uniqueness.py 核实全仓 CLAIM_INVALID = 0 且退出码 0，申领 1-to-1 AID-2027-422 3 件套并跑通 4 项本地校验，推送并创建 Non-Draft PR 指向 release/2026-12-10（严禁合并，严禁修改 crates/** 与 14-ai-development/work-items/INDEX.md）。
