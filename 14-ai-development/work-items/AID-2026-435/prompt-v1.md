# main 红灯裁决请求：Prompt-to-commit trace (ratchet)

## 事实
- 仓库 oahcom/AiMemoryBrainArchitecture，main 当前 `5da5425e47077e8aec0c8618b198e56fdb454225`（其后还有 `2d06cfb1f` 也红）。
- 红灯上下文：`Prompt-to-commit trace (ratchet)`，`failure`。
- 该上下文的逐提交历史（同一 context）：

| commit | 结果 | 标题 |
|---|---|---|
| 4b6ff4d20 | **success** | fix(governance): correct blob pin classification and manifest metadata (#1713) |
| 33cc43dea | **failure** | fix(gov): audit nested prompt evidence and use merge-base ratchets (#1695) |
| 5da5425e4 | failure | fix(governance): ignore Markdown code examples … (#1715) |
| 2d06cfb1f | failure | feat(work-items): insert the derived registration date into the 71 derivable manifests |

即：**33cc43dea（PR #1695）是首个转红的提交**，之后一直红。

## 失败步骤（.github/workflows/gates.yml，historical ratchet 自测）
```
REGRESSION_HEAD=bdb4b0d4
REGRESSION_BASE=460f437e
git show "$REGRESSION_BASE:14-ai-development/work-items/AID-2026-291/baseline.json" > historical-committed-baseline.json
python scripts/ci/check_prompt_commit_trace.py --commit "$REGRESSION_BASE" --base "$REGRESSION_BASE" --emit-baseline historical-base-snapshot.json > historical-base-snapshot.stdout.json
python scripts/ci/check_prompt_commit_trace.py --commit "$REGRESSION_HEAD" --base "$REGRESSION_BASE" --baseline historical-committed-baseline.json --base-snapshot historical-base-snapshot.json
# rc != 0 -> ::error::historical ratchet invocation exited 1
```

## CI 日志尾部（5da5425e4，job 141626576739）
```
PROMPT-COMMIT-TRACE manifests=135
PRIMARY NO_TRACE=126
PRIMARY DIGEST_UNPINNED=3
PRIMARY DIGEST_MISMATCH=1
PRIMARY COMMIT_UNREACHABLE=2
PRIMARY TRACEABLE=3
FINDING digest_absent=14
FINDING digest_not_verified=3
FINDING digest_unpinned=56
FINDING digest_head_mismatch=3
FINDING digest_pinned_mismatch=3
FINDING commit_absent=114
FINDING commit_pending=12
FINDING commit_unreachable=5
RATCHET NEW_FINDINGS:AID-2026-101:digest_head_mismatch,digest_pinned_mismatch
RATCHET NEW_FINDINGS:AID-2026-102:digest_head_mismatch,digest_pinned_mismatch
##[error]historical ratchet invocation exited 1
```

## 本地复现（worktree 干净检出 5da5425e4，Windows）
同上两条命令，结果一致：`rc=1`，同样两行 `RATCHET NEW_FINDINGS:AID-2026-101/102`。
把 `scripts/` 整体回退到父提交 33cc43dea 再跑：**仍然 rc=1，同样两行**。
把 `scripts/governance/session_evidence/validate.py` 单独回退到 33cc43de 再跑：**仍然同样两行**。

## 需要你给出（要能直接照抄）
1. 根因：为什么 #1695 之后该 fixture 会为 AID-2026-101 / AID-2026-102 产生 `digest_head_mismatch` + `digest_pinned_mismatch`（指出具体代码路径与语义变化）。
2. 修复方案二选一并给唯一结论：
   a) 改 checker（给逐文件补丁原文）；或
   b) 改 fixture 期望/baseline（给完整文件内容与提交信息）。
   要求：不得削弱门禁，不得把 NEW_FINDINGS 变成静默忽略，不得回退 #1695 的合法语义。
3. 修复分支名、提交信息原文、PR 正文原文（要满足 Session Evidence 字段要求：Work Item ID、Related issue(s)、AI-assisted work、Session evidence reference(s)、Per-Issue 表格）。
4. 合并命令（squash 的 commit_title）与合并后需要复核的上下文列表。
5. 若你认为必须先 revert 33cc43dea 恢复 main 绿，给出 revert 的确切命令与后续重做计划。

只输出结论、补丁原文、命令，不要风险提示。