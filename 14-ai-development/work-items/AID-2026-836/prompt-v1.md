【PR #2682 已判定为不可救：`mergeable=CONFLICTING`、`mergeStateStatus=DIRTY`、`checks=FAILURE`、head `9fa35e08f1`。不要再在它上面挣扎，也不要再 force push。】

## 你要做的是"重开一条干净的分支"，代码内容复用，身份换 3 位
1. **先取证再动手**：`git fetch origin` 后比对 `origin/fix/...`（#2682 分支）的 head 与你最后一次提交 `cceffe0a`，说明你的改动是否被外部提交覆盖/丢失。把结论写进新 PR 的 `## Provenance`。证据不足就写 `UNKNOWN`，不要猜。
2. **新建分支**（从最新 `origin/main`，不要 rebase 旧分支）：
   `fix/2026-12-04-aid-width-v2`
   用 `git diff cceffe0a -- <你改过的 12 处文件>` 或 `git cherry-pick`（只挑你自己那一个提交）把**同一批修改**带过来；逐处确认 12 个 BROKEN 点仍是原样修法。
3. **工作项改用空闲的三位数 AID**（关键，别再试 909，已被占）：
   - 用 `git ls-remote origin "refs/heads/aid-claims/*"` **全量**取回，解析出所有 `AID-YYYY-NNN`；
   - 再 `git grep -h -o "AID-2026-[0-9]\\{3\\}" origin/main -- 14-ai-development/work-items/INDEX.md` 取已渲染的号；
   - 在 `836–839, 900–989` 里取**不在上述任一集合**的最小号；
   - 取号后**立刻自检**：建该目录 + 最小 manifest → `python scripts/ci/check_repository_hygiene.py --base <origin/main 全SHA> --head <HEAD>` 必须 rc=0 → 再删临时内容或正式写入。
   - manifest 必须有 `session_reference_status`，`prompt-v1.md` 用本任务书逐字。
4. **验证 chain（必做，逐条贴真实输出）**：
```
python scripts/ci/check_traceability.py --index-only
python scripts/ci/check_work_item_uniqueness.py            （无参形态；若需 base/head 按 workflow 真实调用）
python scripts/ci/check_repository_hygiene.py --base <origin/main 全SHA> --head <HEAD>
python -X utf8 scripts/render_work_item_index.py --check
```
   另外**必须**证明 Session Evidence 不再因号宽红：按 `.github/workflows/` 里 `Session Evidence` 的真实调用跑一次（对齐 trusted-base 校验器），贴退出码。
5. push 新分支（**严禁 force push**）→ 开新 PR（base `main`）。标题 `fix(ci): accept 3-or-4 digit AID identifiers across gates (AID-2026-9XX)`。
   正文：`## Summary`、`## Provenance`（#2682 被外部改写的结论）、`## Per-site judgement`（12 BROKEN + 21 OK 表格，沿用你上一轮结果）、`## Regression tests`、`## Verification`（四条命令 + Session Evidence 的退出码）、`## Not touched`、`## Breaking change`、`## Related issue(s)`（`#2682` + 空映射表头）、三行 trailer（围栏外）。
6. **若新分支也被外部 force push 或追加非你的提交** → 立即停手回报，不要对抗。

## 回报（≤10 行）
#2682 被改写的取证结论 / 新分支头 / 采用的三位数 AID 与准入自检结果 / 12 处是否原样带过来 / 四条命令 + Session Evidence 的退出码 / 新 PR 号 / claim / mergeable / `cmd usage = NONE`。
