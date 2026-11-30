---
document_metadata:
  steward: "A - Principal Integration / Architecture Governance"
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
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "No approval record exists in this repository; recorded as NOT_RECORDED rather than inferred."
    usage_status: Active
    modification_status: Unchanged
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
Windows PowerShell，禁止 WSL（不得 wsl/wsl.exe/bash -lc，不得 /mnt /tmp /home）。临时目录 `C:\Users\Administrator\AppData\Local\Temp\opencode`。

你是执行子代理，**不写任何分析、方案、映射或报告正文**——全部由 ChatGPT 产出，你只编排+落盘+验证+开 PR。

## 第一步（立刻，防掐断）
写 `C:\Users\Administrator\AppData\Local\Temp\opencode\laneG2-state.md`，记录 worktree / branch / 当前批次 / 已完成文件数 / 两个待清零数字（365 与 523）。被掐断后从这个文件续跑，不要从头开始。

## 目标
- **AC2**：365 份 governed 文档无元数据块 → `365 = REQUIRED + EXEMPT`；REQUIRED 全部有有效元数据，EXEMPT 全部有可审计理由，无未分类，复扫与逐文件清单一致。
- **AC3**：523 份缺 `steward` → `steward missing = 0`，每个 steward 可追溯到权威来源。**禁止**统一填 Owner 或虚构名字；追不到的单列 `NEEDS_AUTHORITY`。

## 执行
1. `git -C D:\code\AiMemoryBrainArchitecture worktree add C:\tmp\laneG2 -b docs/266-ac2-ac3-classification origin/main`（已存在先 `worktree remove --force`）。
2. `python scripts\check_document_management.py --list-missing --json > C:\Users\Administrator\AppData\Local\Temp\opencode\dm-missing.json`，分出 365 组与 523 组，存 `laneG2-ac2.json` / `laneG2-ac3.json`。
3. 分批（20–40 份/批）投 ChatGPT：
   ```
   cd D:\code\chatgpt-session-ops
   python scripts\chatgpt_send.py --account acct2 --new <prompt 文件>
   ```
   要求逐文件输出：AC2 → `REQUIRED`（补的 front-matter YAML 全文）或 `EXEMPT`（引用具体规则的理由）；AC3 → `steward` 角色名 + 可追溯依据。
   回复在 `D:\code\chatgpt-session-ops\scripts\accounts\acct2\replies\`，用 `Get-ChildItem -Recurse -Filter "reply-<conv8>-*.md"` 找；`<WritingBlock>`/`<CodeBlock>` 标签剥掉再落盘。
4. 每批落盘 → 重跑 `check_document_management.py --list-missing --json` → 两个数字写进 `laneG2-batch-<n>.md`。数字必须单调下降；不降就回投同一会话修正。
5. 全量校验：`python scripts\check_document_management.py --root .` 及 CI 该 job 的其它文档门禁（先读 `.github/workflows/document-management.yml`）。
6. 开 PR：`python D:\code\.tmp\aid\newpr.py <head> <title> <bodyfile>`，正文含 `## Related issue(s)` + `- #266`、`| #266 | LEGACY_UNDECLARED | N/A |`、`## AI-assisted work` YES、`- Work Item ID: <AID>`、`## Session evidence reference(s)`、AC2/AC3 前后数字表。
7. CI：`gq.py checks` / `ann.py <sha>` / `jlog.py <job_id> "<正则>"`；红项判「本 PR 引入 / base 存量」并本地复现。绿后 `pr.py merge <PR> squash`。
8. 合并后 `pr.py comment 266 <file>` 写真实数字与 `NEEDS_AUTHORITY` 名单。

## 纪律
不编 steward；不为清零放宽规则；数字带精确 SHA；非 ChatGPT 产出不提交；每批更新状态文件。

## 回报
PR 号、merge commit、`365 = REQUIRED + EXEMPT` 分解、`steward missing` 最终值、`NEEDS_AUTHORITY` 名单、AC2/AC3 取值。
