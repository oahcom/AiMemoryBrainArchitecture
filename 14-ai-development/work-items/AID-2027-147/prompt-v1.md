在 `oachom-local` 独立完成零碰撞 Pure-Arch Issue PG3-02 (#3397) + PG3-03 (#3398) 的 PR 交付（targeting `release/2026-12-10`）：
1. 读取 Issue #3397 与 #3398 完整需求，核对全仓 Open PR 文件清单确保 100% 零文件碰撞。
2. 基于最新 `origin/release/2026-12-10` 创建轻量 git worktree，采用独立新增契约文档 + `docs/{en,zh-CN}/` 镜像策略完成规范编写（严禁触碰在途 PR 锁定文件、`architecture-invariants.md`、`decision-register.md`、`README.md` 与 `crates/**`；严禁新增 `I-25`，严格保持 24 条不变量）。
3. 分配全新未占用 `AID-2027-147`，创建 `manifest.yaml`、`prompt-v1.md`、`session-evidence.md`，绑定 Pre-2026-12-01 Parent Umbrella（#1865, #1873，`LEGACY_UNDECLARED | N/A`）。
4. 跑通全部本地校验与 `session_evidence.validate` 后推送并创建 PR targeting `release/2026-12-10`。
