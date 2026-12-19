在 vm-43-ubuntu 上通过 RMC 负责 oahcom/AiMemoryBrainArchitecture 的零重叠纯业务主线 Issue #3381（Domain 09-security-governance：[SEC13-02] 闭合 DG-OPEN-01/02：联合单调 Epoch 校验向量（守 CA-01）与每次复权强制新建不可变溯源契约（零碰撞增补））的架构规范设计与 PR 交付（当前日期 2026-12-10）：
1. 复核无已有 Open/Merged PR 覆盖 Issue #3381 或目标路径，获取 origin/release/2026-12-10 最新 HEAD SHA。
2. 阅读 Issue #3381 正文与验收标准，在独立临时 worktree /var/tmp/wt-issue-3381 创建分支 feat/issue-3381-joint-epoch-reinstatement-provenance。
3. 编写 3 份 1:1:1 RFC 2119 对齐的 Draft / Candidate 独占增补规范文件（闭合 DG-OPEN-01/02 与 RT-JE-01..08，守 CA-01，零修改 crates/**、INDEX.md 或锁定文件），整单净增行数严格 <= +470 行。
4. 推送分支并针对 release/2026-12-10 开启 PR，按 PR #3169（AID-2027-101）先例顶行写 Tracks #3381.，规范 Related issue(s) 与 manifest.yaml session_evidence[0].issue_refs 绑定政策前 09-security-governance 伞单 #1872（LEGACY_UNDECLARED | N/A），不编辑 Issue #3381 正文。
5. 原子认领 AID-2027-126 并补齐 manifest.yaml、prompt-v1.md、session-evidence.md，本地跑通全部仓库校验器与 scripts.governance.session_evidence.validate 后推送；严禁合并或自行贴标，完成后清理临时 worktree。
