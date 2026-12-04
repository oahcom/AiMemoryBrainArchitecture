---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: "2026-12-03"
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-998/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-03"
      last_verification_note: "The task snapshot is reproduced below as received; the platform-transmitted bytes are not independently verified."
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
    canonical_scope_keywords:
      - "AID-2026-998"
      - "required context"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-998 — executed prompt snapshot

Subagent brief received by this lane (verbatim):

---

You are a subagent spawned by another session.
**Windows PowerShell，禁止 WSL**。仓库 `D:\code\AiMemoryBrainArchitecture`，worktree `D:\code\_aimb_pf`。

**目标：修 main 上 `Protection fingerprint` 与 `Required context drift baseline` 两条 FAILURE。只开一条 PR（或判定无需 PR）。**

1. `git fetch origin main`；worktree @ `origin/main`。
2. 取两条的**当前**失败原文（用 REST 取 job 日志：`/actions/jobs/<id>/logs` 会 302 到 blob，**重定向后必须去掉 Authorization 头**，否则 401；或用 GraphQL check run 的 `output.summary`/`annotations`）。不要用旧结论。
3. 本地复现：
   - `python -X utf8 scripts\ci\check_protection_fingerprint.py --repo oahcom/AiMemoryBrainArchitecture --branch main`
   - `python -X utf8 scripts\ci\check_required_context_drift.py --require-clean`（可能需要 `GITHUB_TOKEN`，从 `git -C C:\Users\Administrator\amb remote get-url origin` 解析）
   记 exit 与关键输出。

### 已知背景（验证是否仍适用）
- `#2314` 已把 `strict` 从 `REQUIRED_POLICY_BOOLEANS` 移除，只保留 `enforce_admins`，并新增 recorded↔live 逐位比对。若现在又红，大概率是**新引入了位漂移**（live 与 `baselines/protection-fingerprint.json` 不一致）或 **REST 403 配额**。
- `Required context drift` 曾因 `HTTP 403 API rate limit exceeded for installation` 判 INCOMPLETE；`#2375` 已加 1s/4s/16s 退避 + GraphQL 回退。若现在又红，先确认是不是「重试后仍 403」。

### 裁决
- 若是**真位漂移**（recorded ≠ live）→ 以 **live 为准**更新 `baselines/protection-fingerprint.json`，并在 PR body 逐位列出 from→to 与原因；**不许**改 `REQUIRED_POLICY_BOOLEANS` 放宽不变式。
- 若是**配额 403** → 不要改判定，只把该 job 的 token 用法改为 GraphQL 优先（若已有 `github_api.py` 就复用），并确认重试实际生效。
- 若两条在本地都 exit 0 → **不开 PR**，只回报「平台侧瞬时/旧 run」，并给最新 run id 与结论。

### 验证
两条脚本本地 exit 0；自测全绿；`cargo fmt --all -- --check` exit 0（不碰 Rust）。

### 交付（仅当确实需要改）
补 AID + claim → push `lane-ci/protection2` → 开 PR（body 用 `chatgpt_send.py --new`）→ 三绿 → squash 合并 → 等下一个 push run 确认两条 success（给 run id）。

**轮询 ≥120 秒；`CARGO_TARGET_DIR=D:\code\_aimb_pf\target`。**

**回报（≤8 行）**：两条当前失败原文关键行；本地 exit；定性（真漂移/配额/旧 run）；若有改动则给文件与 from→to；PR 号 + head sha；merge sha；**合并后两条 run id 与 conclusion**。
