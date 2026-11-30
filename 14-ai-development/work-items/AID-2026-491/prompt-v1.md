# Executed prompt archive — AID-2026-491

Round 1 (dispatching session, 2026-11-30): fix the protection-fingerprint judgment hole.

Verbatim task content delivered to the implementation session:

> 包名 `FINGERPRINT-DRIFT`（续，你上一轮已经做完取证）。
>
> **先完整读你自己的报告 `D:\code\_aimb\round\FINGERPRINT-DRIFT.md`（§0–§8），不要重新取证 §1–§8 的内容——那些已经是实测结论。**
>
> 本轮的活：投递 → 按裁定开 PR
>
> 1. 持锁投 ChatGPT，开本包专属会话，投递内容必须把结论压缩成可判定的问题，逐个要它给判定和实现要求：
>    - (Q1) `TIGHTENED → exit 0` 是设计意图（`design §4.7` 明文 + 两条测试固化）。**在线路 A（基线滞后 16 vs 19）存在的前提下，这个设计是对的还是错的？**
>    - (Q2) 如果只把基线从 16 补到 19，那「下次再有人加 required context」还是会静默滞后。**要不要一条「基线 ≠ 线上即 fail」的判据？**
>    - (Q3) 同一字段的 4 个数字（16 / 19 / 20 / 19）。**哪一个是权威？**
>    - (Q4) `Protection fingerprint` 与 `Required context drift` 都**不在 required 内**。**要不要把它们加进 required？**
>    - (Q5) CI 凭据 403 导致 11 字段永远 UNVERIFIABLE、降级时恒 `return 2` 常态红。**这是不是必须修的**？
>    - (Q6) `protection-change-records/` 硬规则。**这条规则该进哪个门禁、怎么校验**？
> 2. **按回复逐字执行，开 PR**。硬约束：
>    - **不得把指纹改成「什么都接受」**
>    - 不得改 branch protection（需要就给我 body）
>    - 更新基线必须**每条 context 能指回引入它的 PR**
>    - 不得扩任何 ratchet baseline
>    - `strict=True`：push 前 `git fetch origin main` + `git merge --no-ff origin/main` + 验证 `git merge-base --is-ancestor origin/main HEAD` = 0
>    - 新增测试必须接线到某个 workflow
>    - PR body 必须过 `precheck_pr_body.py` rc=0
> 4. 负向验证：改完后造一个「基线=19、线上少一条」的 fixture，确认检查器**仍然** fail。

Round 2 (dispatching session, 2026-11-30, after `#1795` / `#1808` / `#1798` were observed open):

> **紧急协调，避免重复劳动。**
>
> `#1795`（已存在，DIRTY）是一次性补基线（16→19）+ 修 workflow 读取。**`#1795` 不修判据洞。**
> `#1808`（已存在，BEHIND）已把 `strict=false` 的误判纠正写进仓库。
>
> 所以你这一轮**不要**再开「同步基线」或「纠正 strict 描述」的 PR。**你的独占价值只剩一件事：判据洞。**
>
> 1. 投 ChatGPT（必须做），把问题收窄到判据层，并明确告知它 `#1795`/`#1808` 已存在。
> 2. **按裁定开 PR，但必须先读 `#1795` 的 diff**，确保与它**文件级不冲突**。
> 3. 硬约束不变：不得把指纹改成「什么都接受」；不得改 protection；不得扩 ratchet baseline；push 前 fetch + `merge --no-ff` + `is-ancestor` = 0；新增测试要接线到 workflow。

Round 3 (dispatching session, 2026-11-30): session restarted mid-work; instruction was to continue from the last checkpoint without repeating completed evidence work, then finish the claim, the work-item records, the push and the PR.
