---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "Prompt text as transmitted to the adjudicating ChatGPT session. Bytes and digest are measured from the committed blob; the platform-side transmission record is not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# 裁决请求：恒红 advisory 检查器的处置（包 ADVISORY-RED）

## 0 已实测事实（已复核，不要重新论证）

仓库 `oahcom/AiMemoryBrainArchitecture`，当前 `origin/main = 7dd452452`。

### A 线：`Owner governance traceability (advisory)` —— 6/6 open PR 恒红

- 检查器 `scripts/ci/check_owner_governance_traceability.py`，workflow `.github/workflows/owner-governance-traceability.yml`。
- 只在 `pull_request` 触发，**无 `paths:` 过滤，无 `continue-on-error`**，跑裸命令：
  `python3 scripts/ci/check_owner_governance_traceability.py --baseline scripts/ci/baselines/owner-governance-traceability.txt`
- 基线语义是 **exact-set 双向 ratchet**（脚本 666-695 行）：`actual != expected` 就 rc=1，新增算红，修好也算红（stale）。
- **workflow 不传 `--require-changed`**。检查器支持 `--require-changed REF`（639-645 行：只保留 `finding.path` 或 `finding.files` 落在 `git diff --name-only REF...HEAD` 里的 finding），但 CI 没用。
- 基线文件自 `#1815`（cf71e7e01）生成后**一次都没更新**。
- 我在 `origin/main` 的干净 worktree 上本地跑，直接 rc=1，6 条 NEW、0 条 STALE：

```
NEW STEWARD_UNAUTHORIZED 14-ai-development/reports/262-ac6-b-group-c11-disposition.en.md
NEW STEWARD_UNAUTHORIZED 14-ai-development/reports/262-ac6-priority-and-exhaustiveness-status.en.md
NEW STEWARD_UNAUTHORIZED 14-ai-development/reports/262-ac6-r29-c3-c4-correction.en.md
NEW STEWARD_UNAUTHORIZED 14-ai-development/work-items/AID-2026-490/evidence.md
NEW STEWARD_UNAUTHORIZED 14-ai-development/work-items/AID-2026-490/prompt-v1.md
NEW STEWARD_UNAUTHORIZED 14-ai-development/work-items/AID-2026-490/session-evidence.md
EXIT=1
```

- 同一 6 条出现在 PR #1877 的真实 CI 日志里（job 142201228517，`##[error]Process completed with exit code 1.`），**逐字相同**。
- 这 6 条是**真 finding，不是树的噪声**：`steward:` 值 `R29 Authority Maintainer (delegated)` 与 `B-group authority owner (delegated)` 不在 `ALLOWED_STEWARDS`（27-31 行）里。
- 这些文件由 `#1827`（defb3278f）一次性落地。

**根因**：全树 exact-set ratchet 被挂在了一个不传 `--require-changed` 的 PR workflow 上，且基线唯一一次生成后再未同步。任一条件单独存在都不会恒红；叠加后 100% 恒红，与 PR 内容完全无关。

**内部先例**：`00-governance/architecture-document-management-policy.md:347` 已经裁定「积压可以继续未分类，但禁止增长」，其实现就是 `--require-changed <ref>`；`.github/workflows/document-management.yml:167-190` 已有完整接线模板（`BASE_SHA` / `github.event.before` 选 REF，空增量 exit 3 降级为 notice）。`check_document_management.py` 用了这个开关，`check_owner_governance_traceability.py` 实现了却没人接线。

### B 线：`required-context-audit` —— 与 A 同类但方向相反（恒绿）

- 当前它是**恒绿**，不是恒红：workflow 把 `exit 2`（INCOMPLETE）显式改写成 `exit 0`（`.github/workflows/required-context-audit.yml:57-60`）；脚本 `--all-open` 分支算了 `worst` 却 `return 0`（`check_required_context_execution.py:953-989`）。
- 本地 `--pr 1877` 实测 rc=2（`mergeable_state remained unknown after retries` / `Reason: unknown-state`），CI check-run 却是 `success` + 一条 notice。
- 任务书原本说它「5/6 红、main 上也红」——我复核后该现象已消失（`1bbb292ce` 之后），最近 30 次 run 全 success。
- **已有 `#1891`（AID-2026-542）专包在修 fail-closed，本包不碰 B 线。**

## 1 请裁决（要逐字结论，不要泛泛而谈）

### Q1 恒红 advisory 该怎么修？请对以下路径给取舍并选一条

- (a) 补 baseline：承认现状，只报新增
- (b) 修检查器/workflow 使它在 PR 上下文取到输入
- (c) 改成只在自己的 push 上跑，不在 PR 上跑
- (d) 下线

我的倾向：**（b）的具体形态 = PR 上带 `--require-changed <base>` 跑增量（复用 document-management 的模板），同时保留全树 exact-set 作为非 PR 的独立 run**。请确认或推翻，并说明若选 (b)，全树 ratchet 应该挂在哪个事件上才不会又变成恒红。

### Q2 哪一条不可接受？

我的判断：**把 baseline 补到能吸收全部现状，等于把检查器变成永远绿的空壳**——那是 `security-through-no-signal`。请确认或推翻。

如果确认，请顺带裁定：这 6 条 `steward` 值本身（`R29 Authority Maintainer (delegated)` / `B-group authority owner (delegated)`）该不该进 `ALLOWED_STEWARDS`？还是应该留在 baseline 里当已知例外？判据是什么？

### Q3 要不要立一条通用门禁

「任何检查器如果在连续 N 个 PR 上红且原因相同，必须自动降级或报警」。

- 这条能不能**机械校验**（可判定、可复现、不靠人看）？如果能，判据怎么写才不引入新的恒红/恒绿？
- 如果不能，替代物是什么（例如：advisory 必须打印它「上次通过」的 commit / 必须在 N 次后自动开 issue）？

### Q4 实现约束（我的硬约束，请在你的方案里避开）

- 不得把 advisory 改成 `continue-on-error: true` 消红（掩盖）
- 不得把 baseline 扩到覆盖全部现状
- 不得调 `PUT /merge`；不得改 branch protection
- 必须保留负向验证能力：构造一个「应该被抓到」的输入，修完仍要能抓到

## 2 我要的交付形态

请给出**可直接执行的实现指令**，逐字到：
1. 改哪个文件的哪几行、改成什么（YAML / Python 片段请给完整可粘贴内容）
2. 新增/修改的测试断言（含负向用例：一个真正该被抓住的新 steward 违规，在 PR 增量模式下必须 rc=1）
3. 基线文件是否需要动、动哪里、为什么
4. 若涉及新脚本/新 config，给出路径与内容
5. 你认为这次改动**不能**解决什么（诚实列出残余风险）

不要给「可以考虑」「建议评估」这类空话；给判定的那一条。
