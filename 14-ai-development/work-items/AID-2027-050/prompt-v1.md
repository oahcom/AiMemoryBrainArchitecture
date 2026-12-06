【P0 铁律：先查 ALL_TOOLS，不许假设自己没工具】
开始任何分析前，先检查 ALL_TOOLS，直接调用已挂载的 GitHub MCP / 远程 VM MCP / SO MCP 去读 oahcom/AiMemoryBrainArchitecture 的 PR #2847 真实 diff、失败 check 的 job 日志、仓库文件（scripts/governance/session_evidence/validate.py、scripts/ci/check_approved_status_provenance.py、scripts/ci/claim_work_item_id.py、scripts/check_document_management.py、scripts/ci/check_pr_body_path_claims.py 等）。不要凭空猜测，不要要求我大段贴文件；取不到再用我下面给的事实。

# 任务：让 PR #2847 从「4 红」收敛到可发版（你出方案与正文，我只做机械执行）

## 冻结事实（我刚实测，均为原文）
- 仓库 oahcom/AiMemoryBrainArchitecture；PR #2847 标题 `docs(arch): converge Memory Brain and Storage contracts (#1867)`，`isDraft=true`，`mergeable=MERGEABLE`，`mergeStateStatus=BLOCKED`。
- 分支 `docs/arch-03-10-storage-convergence-1867`；head_sha `120f144b475a5e3da11fdd7dc43d04321a1951b1`；base `40afc35eb83761aa0f64dac893198bb064542a49`。
- diff 相对 base 恰好 6 个文件（全部 M）：`03-memory-brain/canonical-memory-store.md`、`10-storage-consistency/storage-physical-consistency-contract.md`、以及它们在 `docs/en/`、`docs/zh-CN/` 的镜像。6 个 commit，无越界路径。
- 本地 worktree `D:\code\wt-adopt-2847` 干净，HEAD 与远端一致。

## 失败项（`gh pr checks 2847` 原文，其余 24 项通过）
1. `GOV-DOC-002 metadata checks` fail
2. `Repository hygiene (hard gate)` fail
3. `Session Evidence` fail
4. `Test reachability (canary)` fail

### 1) GOV-DOC-002 实测输出（我在 worktree 本地跑 `python -X utf8 scripts/ci/check_approved_status_provenance.py`，exit 1，与 CI 完全一致）
```
NEW	APPROVED_WITHOUT_PROVENANCE	01-system-architecture/governance/TYPE_OWNERSHIP.en.md	0d1b14d9...
NEW	APPROVED_WITHOUT_PROVENANCE	01-system-architecture/governance/TYPE_OWNERSHIP.md	339b8ec3...
CHANGED	APPROVED_WITHOUT_PROVENANCE	03-memory-brain/canonical-memory-store.md	73258597a6cd1bd186074b53a80b2194326b781f021017fa86bec03cb8a4e528
CHANGED	APPROVED_WITHOUT_PROVENANCE	10-storage-consistency/storage-physical-consistency-contract.md	afd7cc2304f049ccf8530cec04771a61c8c7848464365ab9847b8e62d45cfbbb
CHANGED	APPROVED_WITHOUT_PROVENANCE	13-engineering-decisions/architecture-freeze-v3-contract.en.md	7d2efd83...
CHANGED	APPROVED_WITHOUT_PROVENANCE	13-engineering-decisions/architecture-freeze-v3-contract.md	95d6339f...
CHANGED	APPROVED_WITHOUT_PROVENANCE	docs/en/03-memory-brain/canonical-memory-store.md	73258597a6cd...
CHANGED	APPROVED_WITHOUT_PROVENANCE	docs/en/10-storage-consistency/storage-physical-consistency-contract.md	e75bc9b6dbd3...
CHANGED	APPROVED_WITHOUT_PROVENANCE	docs/zh-CN/03-memory-brain/canonical-memory-store.md	1c62e49a47b1...
CHANGED	APPROVED_WITHOUT_PROVENANCE	docs/zh-CN/10-storage-consistency/storage-physical-consistency-contract.md	1ed990f7d989...
```
- 其中 TYPE_OWNERSHIP 两条 + architecture-freeze-v3 两条 **在 main 40afc35e 上就已经红**（main 的 document-management.yml 最近 3 次全 failure，日志含同样 4 条）。
- 我们 6 个文档多出来的 6 条 CHANGED 是**本 PR 引起**：这 6 个文件 frontmatter 仍是 `lifecycle.approval.decision_status: Approved`，而 body 改了 → baseline 里登记的 body_sha256 对不上。
- `scripts/check_document_management.py` 的 `DECISION_STATUSES` 合法枚举只有 `{Draft, Under-Review, Approved, Rejected, Withdrawn, Revoked}`（没有 Pending-Reapproval；PR body 里说的 Pending-Reapproval 是 `modification_status`，不解决本 finding）。
- 该 gate 的 baseline 文件在 `scripts/ci/baselines/approved-without-provenance.txt`（shrink-only），approval record 目录在 `09-security-governance/approval-records/` —— **这两个路径都被本次任务边界禁止修改**。

### 2) Repository hygiene 唯一失败行
```
CLAIM_PATH_MISSING scripts/check_line_endings.py
PR body path claims: 7/8 claims verified (8 bare path, 0 path:line, 0 section), 1 violations
##[error]Process completed with exit code 1.
```
即 PR body 把 `scripts/check_line_endings.py` 当作存在的路径声明了，实际文件是 `scripts/ci/check_line_endings.py`（存在）。这是纯 PR body 问题，改文件不需要动。

### 3) Session Evidence 失败行（validate job）
```
MISSING: PR description: missing Work Item ID field and no AID-YYYY-NNN(N) identifier anywhere in the body (use NONE when the pull request has no work item)
##[error]Process completed with exit code 1.
```
该 workflow 的 `self-test (base)` / `self-test (head)` 都通过，只有 validate 挂。

### 4) Test reachability (canary) 失败行
```
TypeError: ReleaseTrainLockLifecycleTests.test_noop_rerun_keeps_already_released_today_branch_locked.<locals>.local_remote_run() got an unexpected keyword argument 'timeout'
```
- main 40afc35e 的 test-reachability.yml 最近一次就是 failure，日志同样 TypeError；再往前 f309b65/636494a 是 success。→ 与 base 同源噪音，**不许改任何测试脚本**。

## 硬边界（不可协商）
- 只允许改：6 个文档（`03-memory-brain/canonical-memory-store.md`、`10-storage-consistency/storage-physical-consistency-contract.md` 及 en/zh-CN 镜像）+ 新建本 PR 专属 `14-ai-development/work-items/<AID>/` 目录。
- 严禁改 `scripts/**`、`.github/**`、`crates/**`、`benchmarks/**`、任何测试、任何治理规则、别家 PR/WorkItem 文件、`09-security-governance/approval-records/**`、`scripts/ci/baselines/**`。
- PR body 可改（`gh pr edit`）。

## AID 现状（gh api 实测）
- 远端 `refs/heads/aid-claims/*` 共 348 条；其中 `AID-2027-001`…`AID-2027-021`、`AID-2027-038` 已被 claim。
- 树内已存在 `AID-2027-003/005/007/008/014` 目录。
- 树内 `AID-2026-*` 最大号 1013。
- claim 工具：`scripts/ci/claim_work_item_id.py`（create-only ref，201=CLAIMED，409/422=ALREADY_CLAIMED；exit 0/3/4/2）。
- Session Evidence 对 manifest 的必填字段实测：`implementing_ai_session, executed_prompt_snapshot_file, executed_prompt_sha256, executed_prompt_bytes, executed_prompt_provenance, session_reference_status, session_evidence_ref`，外加 `role`；evidence 文档要有 `## Session role / use case`、`## Session evidence reference(s)` 等段；PR body 需 `Related issue(s)`、`AI-assisted work: YES/NO`、`Session evidence reference(s)`（支持 `conversation:<uuid>` / `commit:<sha>` / `ci-run:<id>` 类型标识）、`Work Item ID`、以及三列表 `| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |` 且每个 Related Issue 恰好一行。

# 我要你输出什么（按序，能短则短，不要复述我给的日志）
1. **GOV-DOC-002 处置裁决**：给出最小且在边界内的修法（例如把这 6 个文档的 `decision_status` 改成哪个合法枚举值、或别的等价做法），说明为何它不是伪造审批；若你判定在边界内不可修，给出可核验的理由与「记录为 base 噪音」的准确措辞。同时明确 main 已红的 4 条不归本 PR。
2. **Session Evidence 方案**：用哪个 AID（给出编号 + 依据：claim 是否已被占用/是否撞树内目录；若走 2027 段请说明理由）、claim 的执行命令、需要提交到 head tree 的文件清单。每个文件给**完整内容**（manifest.yaml、evidence.md、session-evidence.md、prompt 快照），并明确哪些字段要我落盘后回填真实 sha256/bytes（写清字段名与格式）。
3. **PR body 全文**（我直接 `gh pr edit --body-file`）：必须修掉 `CLAIM_PATH_MISSING`（不声明不存在路径），含全部必填字段与三列表，含 `BILINGUAL-MANIFEST: COMPLETE`，且不许出现任何新的事实性夸大（不宣称实现/生产一致性/审批通过）。
4. **执行顺序**：先做什么后做什么（claim → 落盘 → 回填 sha → push → pr edit → 重跑 check → 视情况 ready-for-review），以及每一步的校验命令与判据（含你预期的 exit code）。
5. **风险点**：这次改动会不会让 head_sha 变化导致既有绿灯重跑；两轮冷启动审查要不要清零重来。

输出中文；路径、命令、SHA 保留原文。
