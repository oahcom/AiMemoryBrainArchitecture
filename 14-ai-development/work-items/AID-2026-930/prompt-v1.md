---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Executed prompt set (AID-2026-930)

One prompt was dispatched to the implementing executor session for this Work Item.
It is preserved below as a verbatim snapshot of the task the executor received.
The implementation scope and constraints documented in this Work Item are
derived from that dispatched prompt.

Provenance is `NOT_VERIFIED` in the strict sense: the dispatch channel does not emit
a signed receipt, so this record preserves the prompt snapshot but does not
constitute third-party attestation that those bytes were the only instruction.
The immutable identity of this snapshot is determined by its Git blob object.

## Dispatched prompt (verbatim)

```text
把 PR #2165 的唯一一条 **required** 红修掉。环境：Windows，**禁止 WSL / bash / `/tmp` / `/mnt/*`**；一律 `powershell -NoProfile -Command`；临时目录 `C:\Users\Administrator\AppData\Local\Temp\opencode`。

## 现状（实测，不必重测前提，但要自己复核）
- PR #2165，分支 `fix/dm10-approval-drift`，head `cb928b87ab`，base `291db55df8`，当前 `mergeStateStatus=blocked`。
- 唯一 required 红：`GOV-DOC-001 structural checks`。真因原文：
  ```
  ##[error]Bilingual guide/spec files changed but PR body lacks the explicit COMPLETE manifest status or a fully documented approved exception.
  ##[error]Normative source files changed but PR body lacks 'BILINGUAL-MANIFEST: COMPLETE' or a fully documented 'BILINGUAL-EXCEPTION: APPROVED':
   05-memory-runtime/runtime-overview.md,
   09-security-governance/forget-retention-backup-and-erasure-policy.md,
   09-security-governance/global-forget-target-inventory-and-completion-evidence.md
  ```
  即：改了 9 份文档（3 篇 × 源/en/zh-CN）却没在 PR 正文写 `BILINGUAL-MANIFEST: COMPLETE`。
- 另有一条非 required（但别留着）：`Repository hygiene (hard gate)`
  ```
  ##[error]index membership violation: directory present, no index entry: 14-ai-development/work-items/AID-2026-930
  ```
  因为该分支只加了 `14-ai-development/work-items/AID-2026-930/session-evidence.md`，**没有 manifest.yaml、没有 INDEX 行**。
- `Branch freshness vs base` 也红（落后 13 个提交、动 10 个 guarded path），必须 rebase 到当前 `origin/main`（先 `git fetch origin`，用最新 tip）。

## 要做的事
在**你自己的 worktree** 里（共享 checkout `D:\code\AiMemoryBrainArchitecture` 只读；`git worktree add --force -B dm10fix <你的目录> cb928b87ab`）：

1. **rebase 到最新 `origin/main`**。冲突只允许按语义解（9 份文档只改了 front matter 两行：`approval_applicability: Not-Applicable-To-Current-Version` 与 `modification_status: Pending-Reapproval`）；如果 main 已把某份改成同样的值，取 main 的；如果 main 又改了正文，保留 main 正文 + 我们的元数据降级。**不要**扩大到其它文件。
2. **补 `14-ai-development/work-items/AID-2026-930/manifest.yaml`**：
   - 必须满足 `14-ai-development/work-items/work-item-manifest.schema.yaml` 的必填键；形状照抄仓内既有合规样例（`git show origin/main:14-ai-development/work-items/AID-2026-920/manifest.yaml`，以及 `AID-2026-926`、`AID-2026-927` 若存在）。
   - `work_item_id: AID-2026-930`；`title` 取该 commit 的 subject；`class`/`risk`/`risk_rationale` 取值必须从仓内既有闭集里选最贴近的，并在证据里写「取值 → 统计依据」；`sponsor`/`accountable_owner` 用 `USER-PRINCIPAL-DELEGATED`，`acceptance_authority: NOT_ASSIGNED`，`attribution` 用仓内既有串。
   - `base_commit_sha` **必须**用 `git log --diff-filter=A --format=%H -- 14-ai-development/work-items/AID-2026-930/session-evidence.md` 找到 add commit，取其父提交（`<commit>^`），逐字写进证据。
   - `session_evidence` 指向已存在的 `14-ai-development/work-items/AID-2026-930/session-evidence.md`；`documentation`/`implementation`/`scope`/`evidence` 依据该 PR 的真实改动面填写（9 份文档 + 该 evidence 文件），不得编造不存在的路径。
3. **INDEX.md 追加一行**（只追加，不改别人行）：格式照抄相邻行。若该行需要 prompt 摘要而 AID-2026-930 没有 `prompt-v1.md`，先读 `scripts/ci/check_work_item_manifest_schema.py` 与现有无 prompt 的样例，按它们支持的「无 prompt」表达写，**不要虚构 sha256/blob**。
4. **PR #2165 正文补 `BILINGUAL-MANIFEST: COMPLETE`**（该 PR 确实同时改了 en/zh-CN 镜像，所以声明为真）。用 API `PATCH /repos/oahcom/AiMemoryBrainArchitecture/pulls/2165`，token 在 `D:\code\_aimb\token.txt`；正文保留原有全部内容，只在合适位置插入这一行，并在末尾追加一节说明本次补了什么（manifest、INDEX 行、bilingual manifest 声明）。
5. 本地验证并贴原句：
   ```
   python -X utf8 scripts/check_document_management.py --require-changed origin/main
   python -X utf8 scripts/ci/check_work_item_manifest_schema.py --tree HEAD --all-manifests --schema-driven
   python -X utf8 scripts/ci/check_repository_hygiene.py --base origin/main --head HEAD
   python -X utf8 scripts/check_bilingual_docs.py   # 需要 BASE_SHA/HEAD_SHA/PR_BODY；PR_BODY 用你改写后的正文
   ```
   只要**你自己这条 AID-2026-930 不再新增任何 finding** 就算过；main 侧既有红如实标注，不要去修别人的。

## 边界
- 不改 `scripts/ci/**`、`.github/**`、任何 baseline / allowlist / required-context 配置、`14-ai-development/reports/*.json`。
- 不碰别人 AID 目录下的文件；不改 9 份文档之外的正文。
- 可以 push 你自己的分支（`--force-with-lease`），**不要 merge**。
- 内容判断（manifest 该填什么、bilingual 声明怎么写）交 ChatGPT（`chatgpt-session-ops`），你只做机械执行与验证。

## 交回
1. 新 head（分支名 + sha，父提交 = 最新 origin/main）；
2. `git diff --stat origin/main..HEAD`；
3. 上面 4 条验证命令的真实 exit code 与关键原句；
4. `AID-2026-930` 的「字段 → 取值 → 依据」表（写进该 evidence 文件，并在回报里贴出）；
5. CI 在新 head 上的 required contexts 状态（等跑完再看，或明确说明尚未跑完）。

中文报告，命令与日志原文保留。
```

## Executor obligations that shaped the implementation

The dispatched prompt constrained execution to Windows PowerShell and explicitly
prohibited WSL, Bash, and Unix-style temporary paths. It required an isolated
worktree for implementation and treated the shared checkout as read-only.

The permitted scope covered the nine affected documents and the registration
files belonging to AID-2026-930, including its manifest, index entry, and session
evidence. Changes to unrelated work items and unrelated document bodies were
outside the permitted scope.

The prompt explicitly prohibited modifications to `scripts/ci/**`, `.github/**`,
baseline and allowlist files, required-context configuration, and
`14-ai-development/reports/*.json`. These restrictions are reflected in
`scope.in_scope`, `scope.out_of_scope`, and `scope.contract` in the Work Item
manifest.

The prompt snapshot is preserved as a Git-tracked file. Its immutable identity
is determined by the Git blob object; no separate `prompt_file_blob_sha` pin is
declared in the manifest.
