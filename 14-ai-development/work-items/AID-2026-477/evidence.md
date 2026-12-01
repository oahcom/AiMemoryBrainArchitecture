---
document_metadata:
  domain: ai-development
  role: work-record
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
        - "14-ai-development/work-items/AID-2026-477/manifest.yaml"
        - "#1885"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "问题描述、实现范围和本地命令输出依据本工作项提供的执行事实记录；GitHub Actions CI、独立审查和 Owner 验收尚未完成，因此本记录保持 Unverified。"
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
    canonical_scope: "本文件记录 AID-2026-477 的 required-context 快照补齐、限期基线债务机制、实现范围、本地验证和未完成治理事项；治理声明块已由 AID-2026-512 / PR #1863 在 origin/main 收敛，本工作项不修改治理文档。"
    canonical_scope_id: "ai-development/aid-2026-477-required-context-baseline-debt-evidence"
    canonical_scope_keywords:
      - "AID-2026-477"
      - "Issue-1885"
      - "required-context"
      - "snapshot-convergence"
      - "baseline-debt"
      - "expiry"
      - "require-clean"
      - "main-branch-convergence"
      - "verification"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

## 1. 问题与触发事实

本工作项处理两个相互关联的问题。

第一，平台 required contexts 已为 22 条，但仓库 required-context 快照仍停留在 19 条，尚未纳入新增的三个平台上下文。治理声明块与平台集合的收敛已由 AID-2026-512 / PR #1863 在 `origin/main` 完成：声明块现为 23 行，包含 22 条平台 required contexts 以及 `Protection fingerprint`。因此，本工作项只补齐 `scripts/ci/config/main-required-contexts.json`，不修改治理声明文档。

第二，AID-2026-467 引入的 ratchet 使用 `NEW = V(candidate) - V(base)`，将已有 base 违规作为 `BASELINE` 信息报告，而不让这些既有违规直接阻塞候选变更。这个机制避免了历史漂移阻塞修复，但此前没有强制历史债务必须在期限内清除。实测 `--diff-base origin/main` 时有三条 `BASELINE missing_from_snapshot`，却仍然输出 `REQUIRED CONTEXT DRIFT: PASS (no NEW)`。没有到期规则的永久基线条目可能长期保留，因而不能保证主分支最终收敛。

Issue #1885 将该缺口明确为限期债务与主分支收敛问题。本轮 rebase 到 `origin/main` 的 `dac5e639d` 后，确认 AID-2026-512 / PR #1863 已经完成声明块收敛，AID-2026-477 的治理文档改动因此从交付范围中移除。

## 2. 债务定义与 fail-closed 规则

本工作项将 `DEBT` 定义为 ratchet 检测出的 pre-existing violations 与 candidate absolute violations 的交集。该定义区分历史上已存在、但候选状态仍然存在的债务与已经被候选修复的历史违规。

基线文件使用明确的债务条目记录，条目包含 `context`、`violation_type`、`reason`、`work_item_id` 和 UTC `expires_on`。到期日期按 UTC 日历日期比较，并且是 inclusive：条目在其 `expires_on` 当日仍有效，超过该日期即视为过期。

机制遵循以下四条 fail-closed 规则：

1. 候选状态中的债务没有匹配的基线条目时，检查失败。
2. 匹配的基线条目已超过 `expires_on` 时，检查失败。
3. 基线中存在不再对应当前债务的 stale 条目时，检查失败。
4. 基线文件缺失、格式错误、字段缺失、字段值无效或日期不可解析时，检查失败。

匹配且未过期的债务条目会作为已接受的限期债务报告，但不代表债务已经消失。`--require-clean` 则提供更严格的绝对清洁检查：即使债务有匹配且未过期的基线条目，仍然拒绝所有残留债务。主分支 push-only workflow job 使用这一入口，防止仅凭 ratchet 的 `no NEW` 长期维持带债状态。

## 3. 实现清单

- `scripts/ci/check_required_context_drift.py`：加入限期基线债务的判定与匹配，区分 ratchet debt 和候选绝对违规；对未声明、过期、stale、缺失或无效基线状态 fail closed；支持 `--require-clean` 拒绝所有残留债务。
- `scripts/ci/test_check_required_context_drift.py`：将回归测试扩展至 41 个用例，覆盖债务匹配、日期到期、stale 条目、无效或缺失基线状态以及 `--require-clean` 等行为。
- `.github/workflows/required-context-drift.yml`：增加仅在 main push 场景运行的 `Required context drift baseline` job，并调用 `--require-clean`。
- `scripts/ci/config/main-required-contexts.json`：将 required-context 快照从 19 条补齐至 22 条，按平台顺序追加 `Required context drift`、`Merge group coverage` 和 `Claim authority drift`。
- `scripts/ci/config/required-context-drift-baseline.yaml`：新增限期基线债务登记文件，使用明确字段记录债务原因、工作项归属和到期日期。
- `14-ai-development/work-items/AID-2026-477/manifest.yaml`：记录工作项元数据、范围、文件清单、验证、会话与审查状态。
- `14-ai-development/work-items/AID-2026-477/evidence.md`：记录问题、机制、实现和验证证据。
- `14-ai-development/work-items/AID-2026-477/session-evidence.md`：记录实现会话、轮次、输入输出摘要及执行责任边界。
- `14-ai-development/work-items/AID-2026-477/prompt-v1.md`：作为五轮真实提示词的逐字归档目标。
- `14-ai-development/work-items/INDEX.md`：追加 AID-2026-477 索引行。

### 治理声明块已由 AID-2026-512 收敛

`origin/main` 已包含 AID-2026-512 / PR #1863 对 `14-ai-development/PR-GOVERNANCE-001.md` 的声明块收敛。该声明块现有 23 行，包含 19 条原有声明以及 `Protection fingerprint`、`Required context drift`、`Merge group coverage`、`Claim authority drift`，顺序与当前平台声明顺序一致。

因此，AID-2026-477 不再修改 `14-ai-development/PR-GOVERNANCE-001.md`，也不把该文件列为本工作项的变更文件。本轮只将快照从 19 条补齐到 22 条，并实现 required-context baseline debt 的到期与 clean-state 守护机制。

## 4. Rebase 后已执行验证

以下为 rebase 到 `origin/main` 后提供的实际执行输出，按原始命令与输出记录：

```text
python scripts/ci/test_check_required_context_drift.py
  -> Ran 41 tests in 0.109s / OK

python scripts/ci/check_required_context_drift.py --offline
  -> mode=absolute / source=offline / declared_only=Protection fingerprint / REQUIRED CONTEXT DRIFT: PASS

python scripts/ci/check_required_context_drift.py
  -> mode=absolute / source=protection / declared_only=Protection fingerprint / REQUIRED CONTEXT DRIFT: PASS
  (no missing_from_snapshot, no extra_in_snapshot)

python scripts/ci/check_required_context_drift.py --diff-base origin/main
  -> mode=ratchet / source=protection / declared_only=Protection fingerprint
     BASELINE missing_from_snapshot: Claim authority drift
     BASELINE missing_from_snapshot: Merge group coverage
     BASELINE missing_from_snapshot: Required context drift
     REQUIRED CONTEXT DRIFT: PASS  (no NEW)

python scripts/ci/check_required_context_drift.py --require-clean
  -> mode=absolute / source=protection / REQUIRED CONTEXT DRIFT: PASS

python scripts/check_declared_check_contexts.py
  -> CONTEXT COUNTS: declared=23 required=22 produced=74
     required_not_declared=[] / declared_not_produced=[] / DECLARED CHECK CONTEXTS: PASS
```

这些输出表明本地 41 个测试通过；离线绝对模式、实时绝对模式、ratchet 模式、`--require-clean` 以及声明检查均通过。ratchet 输出中的三条 `BASELINE` 是本次观测到的历史债务，且没有 `NEW` 违规。`--require-clean` 的绝对模式结果为 PASS，表示当前候选状态没有残留的绝对 required-context drift。

声明检查也确认 `declared=23 required=22 produced=74`，且 `required_not_declared=[]`、`declared_not_produced=[]`。治理声明块由 AID-2026-512 / PR #1863 预先收敛，本工作项未修改治理文档。

以上是 rebase 后的本地验证结果，不代表 GitHub Actions 已针对最终 PR Head SHA 通过。

## 5. `claim-authority-drift.txt` 的边界

本轮没有修改 `scripts/ci/baselines/claim-authority-drift.txt`。该文件属于另一项治理检查的既有基线，不是本工作项 required-context drift detector 的配置输入。虽然本轮建立的限期债务机制在概念上可复用到其他 baseline 文件，但将其迁移到 claim-authority-drift 会扩大本轮审查范围，并引入另一套基线语义、到期策略和验证责任。因此，本轮只为 required-context drift 建立独立的 YAML 基线机制，不把其他基线文件一并改写。

## 6. 与 AID-2026-467 的关系

AID-2026-467 引入 `--diff-base` ratchet，以 `NEW = V(candidate) - V(base)` 识别候选变更新增的 required-context drift，并把已有 base 违规单独报告为 `BASELINE`。该设计解决了历史漂移阻止修复提交的 ratchet 问题，但它本身并不要求历史债务在某个期限内消失。

AID-2026-477 在 ratchet 之上补充债务生命周期：明确 `DEBT` 集合、为每条接受的债务设置到期日期、对失配或失效条目 fail closed，并通过 `--require-clean` 在 main push 场景强制检查绝对清洁状态。因此，本工作项不是替换 AID-2026-467 的差分判据，而是补上其历史债务收敛机制。

## 7. 尚未完成的验证与治理

本地验证已按上文记录通过，但以下事项尚未完成，不能从本地结果推导为已完成：

- GitHub Actions CI 尚未针对最终精确 PR Head SHA 取得并记录结果。
- 独立审查尚未完成，reviewer identity 与 review evidence 尚未指定。
- Owner 验收尚未取得。
- 合并尚未发生；不得将当前分支状态表述为 main 已收敛或工作项已完成治理验收。

PR 创建后应以实际 PR Head SHA 为准记录 CI 结果。独立审查应由非实现者完成并留下可追溯证据；Owner 验收应通过既定治理流程取得，不由实现记录代替。

## 8. 边界声明

本工作项不修改 `14-ai-development/PR-GOVERNANCE-001.md`。该文件的 `declared-check-contexts` 块已由 AID-2026-512 / PR #1863 在 `origin/main` 收敛至 23 行；本轮只补齐 `main-required-contexts.json` 快照，并实现债务到期与 clean-state 守护。

本工作项不修改 GitHub branch protection、required status-check 设置或 repository rulesets。快照补齐和本地检查通过不等同于平台保护规则变更。

本工作项也不声称 GitHub 平台已经强制执行所有本地检查，不声称 push-only workflow 已在 GitHub Actions 上成功运行，不声称独立审查或 Owner 验收已经完成。上述状态必须分别以实际平台结果、审查记录和 Owner 决定为依据。
