---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-382/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "Prompt snapshot is an authoring reference. Exact transmission provenance has not been independently verified."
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
    canonical_scope: "Implementation instructions for AID-2026-382: atomic work-item ID claims via create-only git refs."
    canonical_scope_id: "ai-development/aid-2026-382-prompt-v1"
    canonical_scope_keywords:
      - "AID-2026-382"
      - "prompt"
      - "aid-claims"
      - "create-only-ref"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# 任务 CLAIM-LEDGER：按 p76 实现 create-only git ref 占号

## 0. 角色与边界

你是实施子 Agent `CLAIM-LEDGER`。环境 Windows PowerShell 5.1，命令用 `;` 分隔，禁止 WSL。
仓库 `D:\code\AiMemoryBrainArchitecture`。主工作树不是 `main`，必须在 `origin/main` 的独立 worktree
`D:\code\_aimb\wt-ledger3` 里做。

## 1. 设计已裁定

权威规格：`D:\code\chatgpt-session-ops\scripts\accounts\acct2\replies\reply-6b0a78a3-173051.md`
（p76 全文，22 KB）。逐字执行，不得改写设计。

核心：

- 唯一原子原语 = GitHub create-only git ref：`refs/heads/aid-claims/AID-YYYY-NNN`。
  成功 201，已存在 409/422。不得用文件锁、Contents API `If-Match`、ref 更新、PR concurrency 替代。
- 不可变记录 `scripts/ci/aid-claims/records/AID-YYYY-NNN.yaml`；占号工具
  `scripts/ci/claim_work_item_id.py`；策略 `scripts/ci/aid-claims/schema.yaml`。
- 临界区只有 create-only 请求那一步；候选 commit、上传、开 PR 都不在临界区内。
- 状态机 `CLAIMED` / `MERGED` / `ABANDONED` / `EXPIRED`，四者都不释放编号（永久 tombstone）。
  禁止删除 claim ref、强推、改指向。
- 事件审计 `refs/heads/aid-claim-events/AID-YYYY-NNN/<event-id>`，同样 create-only。
- 与 `strict=false`、未启用 merge queue 可以共存，但 claim 校验必须是 required check，
  check name 固定 `Work item ID claim`，ledger 不可读时不得跳过或成功。
- 与 `check_work_item_uniqueness.py` 分工：它保留树内重复检查；claim checker 负责树外占号事实，
  不许两处判同一件事。
- 历史 340+ 项：先盘点、去重、分类，再批量导入；歧义与冲突必须先裁定，不得静默忽略。

## 2. 任务

1. `git fetch origin --prune --quiet`；记录 `origin/main` 完整 SHA。
2. 只读取证：`check_work_item_uniqueness.py` 能力边界；仓库内任何 ledger/claim 实现；
   branch protection `strict`、merge queue 状态、各 workflow `concurrency`；两次撞号事故证据
   （`#1495`/`79b38c944` 与 `#1467`）。
3. 投 ChatGPT 只在必要时（p76 未覆盖的实现细节）。不要重新问设计。
4. 按 p76 机械实现：`claim_work_item_id.py`（六步，仅 201 输出 CLAIMED）、
   `aid-claims/schema.yaml`、`records/`、`events/`、
   `.github/workflows/work-item-id-claim.yml`（check name 固定、四个 pull_request 事件、
   `contents: read` + `pull-requests: read`、完整历史、可读 `refs/heads/aid-claims/*`）、
   `migrate_work_item_claims.py`（`verify --input … --fail-on-collision --fail-on-ambiguous`）、
   测试（格式、状态、tombstone 不释放、ledger 不可读时 fail-closed、claim 与 manifest 不一致）。
5. 必须做真实并发实验，贴两次真实输出，逐条断言。
6. 跑全部测试，贴真实输出。
7. push（不 force）并开 PR：标题 `feat(gov): atomic work-item ID claims via create-only git refs
   (AID-2026-<扫描后空闲号>)`；body 含 `AI-assisted work: YES`、`Work Item ID:`、`Related issues:`、
   三列映射表（如需）、`Session evidence reference(s)`；取号前重新扫描；
   `implementing_ai_session` 必须是 `NOT_RECORDED`；`Related issue(s)` 必须是 Issue。
8. 轮询 16 项 declared context（60s × 30），到 16/16 后不要合并。
9. 交付 `D:\code\_aimb\round\CLAIM-LEDGER.md`。

硬约束：不 force、不 rebase、不合并、不改其他 PR、不动主工作树、不启用 merge queue、
不改 branch protection。
