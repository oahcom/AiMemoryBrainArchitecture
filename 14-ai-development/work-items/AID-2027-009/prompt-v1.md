---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-04"
      last_verification_note: null
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# AID-2027-009 Executed prompt — RT-02 contract command repair

This file is the snapshot of the instruction this run actually executed.
Environment: Windows, PowerShell only (no WSL, no `cmd /c`); repository
`oahcom/AiMemoryBrainArchitecture`; base `origin/main` = `cf56bcadeeae654f8a1d3d3404f73f6e2330d0fc`.

## Turn 1 — task

```text
你是被另一个会话派生的子代理。
Windows PowerShell，禁止 WSL。禁止 `cmd /c`；命令 `> log 2>&1` 取 `$LASTEXITCODE`。先查磁盘，<5GB 先清自己的 target。**本地不跑 `cargo test --workspace`。**

# 缺陷（已实测，别重新论证）
`rt_contract.json` 里 `RT-02` 的 command 指向一个**已过期用例名**：实跑 `exit 0` 但 `0 passed; 1 filtered out` —— 也就是**这条门在跑空气**。这比红更糟：它看起来绿。

# 执行
1. `git fetch origin main`；找到 `rt_contract.json` 实际路径（`git ls-files | Select-String rt_contract`）。
2. 读 `RT-02` 的现有 command 与 `required_paths`；`git grep -n` 找到该门真正对应的测试（契约原文：`FTS writes gated by current D Authority; no local projection self-decision`，归属 `#2181`/`#2182`），确认**存在的**用例名。
3. 把 command 改成**真实存在**的用例名（保持同一 crate/test target 风格，别改判定语义）；若确实**不存在**对应测试 → **停手回报**「能力缺失，不是名字过期」，不要造测试来凑。
4. 用门禁自带的运行入口验证**只跑 RT-02**：`python -X utf8 scripts/ci/check_rt_gates.py --run --only RT-02`（若无 `--only` 就查 `--help` 找等价参数；都没有就**回报**，不许跑全量骗数字）。要求输出里 `RT-02` 为 **passed** 且 `passed >= 1`。
5. **不要手写 `rt_gates.json` 的 status** —— 已确认 PASSED 只能由 `--run` 现场产出，手写既不生效也是自证。
6. 证据先上分支（front matter：`role: work-record`、`domain: ai-development`、`steward`、无 BOM、先 commit 再验、重算三钉；`implementing_ai_session` 用**单个 UUID**，`executed_prompt_provenance: VERIFIED`）→ 开 PR → `bind_claim_to_pull_request.py` → `--repair-projection` → 换 AID。
7. 撞车检查：`#2718`（RT-13 contract）、`#2724`（门禁可观测性）、`#2727`（RT-04）都在改 `scripts/ci/**`；与它们改同一文件就**先回报**。

# 红线
不造假测试、不改判定语义、不手写 status、不改别人 PR/分支、不 force push、不写等待脚本。

# 回报（4 行）
RT-02 现有 command 与真实用例名；`--run --only RT-02` 的真实输出与 exit code；`git diff --stat`；PR 号 + AID。
```

## Turn 2 — collision release and delivery order

```text
**放行，继续做完。**

理由：`#2718` 只动 `rt_contract.json` 的 RT-13 块（约 236 行），你只动 RT-02 块（51/63 行），3-way 合并不会冲突；两条 PR 都是我们自己的，且合并顺序任意。若 #2718 先合、你 rebase 时有任何异常，回报后再处理。

继续：
1. 证据三件套（`manifest.yaml` / `prompt-v1.md` / `session-evidence.md` + INDEX 行）：front matter 13 叶子、`role: work-record`、`domain: ai-development`、`steward` 非 `owner`、`implementing_ai_session` **单个 UUID**、`executed_prompt_provenance: VERIFIED`、**无 BOM**、先 commit 再验、重算三钉。
2. push（**不 force**）→ 开 PR → `bind_claim_to_pull_request.py` → `claim_work_item.py --repair-projection`（要见 `B projection updated`）→ body 换 AID。
3. body 必须写清两件事：
   - **`RT-02` 原本在跑空气**的实证：旧名 `exit 0` + `0 passed; 1 filtered out`；新名 `exit 0` + `1 passed`；
   - **`rt_gates.json` 的 status 未手写**（PASSED 只能由 `--run` 产出），本 PR 只让 command 指向真实用例。
4. 顺带把你那个「20 条 gate 的临时 registry + 19 条 stub」的验证手法写进 body 一句话（说明 `path_missing=19` 是构造出来的，不是仓库现状，避免评审误读）。

# 回报（3 行）
PR 号 + AID；`--run --only` 等价验证的 RT-02 结论（PASSED + 1 passed）；`pr-status`。
```

## Session identity

Single session UUID for this run: `0d7693cd-7c8c-449a-a43c-6e70178f4e22`.
