# AID-2026-541 — declared check-context sync / 声明检查上下文同步

Session evidence record for AID-2026-541. It records the exact commands and raw output that
produced the change in this pull request, so a later reader can re-run them instead of trusting a
summary. 本文件是 AID-2026-541 的会话证据记录，保存产生本 PR 变更的原始命令与原始输出，供后续读者重跑核验，而不是相信摘要。

## Work item and claim / 工作项与认领

- Work item ID: `AID-2026-541`
- Allocation authority: create-only A claim ref `refs/heads/aid-claims/AID-2026-541`, then the B
  projection in the `work-item-claims` ledger. 分配权威是 create-only 的 A claim ref，随后是 B 投影。
- Tool: `scripts/ci/claim_work_item.py` (exit 0, `CLAIMED AID-2026-541; A authority; B projection updated`).
- Base commit: `3d39fdedb59f06a4d7568d8849ee3bcc98b0317f` (`origin/main` at claim time).

## Observed defect / 观测到的缺陷

`main` requires 22 status contexts while the governance declaration listed 21. The two missing
names were `Claim authority drift` and `Merge group coverage`; both are produced by workflows that
already subscribe to `merge_group`, so the gap was a declaration gap, not a wiring gap.
`main` 要求 22 条状态上下文，而治理声明只列了 21 条；缺失的两条是 `Claim authority drift` 与
`Merge group coverage`，两者所在的 workflow 早已订阅 `merge_group`，因此这是声明缺口而非接线缺口。

Before the change / 修前：

```text
CONTEXT COUNTS: declared=21 required=22 produced=72
required_not_declared=['Claim authority drift', 'Merge group coverage']
declared_not_produced=[]
::error::main requires 'Claim authority drift', but 14-ai-development/PR-GOVERNANCE-001.md does not declare it
::error::main requires 'Merge group coverage', but 14-ai-development/PR-GOVERNANCE-001.md does not declare it
DECLARED CHECK CONTEXTS: VIOLATION
```

After the change / 修后：

```text
CONTEXT COUNTS: declared=23 required=22 produced=72
required_not_declared=[]
declared_not_produced=[]
::notice::23 declared, 22 required, all produced
DECLARED CHECK CONTEXTS: PASS
```

Merge-queue wiring for the platform-required set, same tree / 同一棵树上平台必需集合的 merge_group 接线：

```text
OK  Merge group coverage  .github/workflows/merge-group-coverage.yml:19  merge_group=.github/workflows/merge-group-coverage.yml:10 (checks_requested)
OK  Claim authority drift  .github/workflows/claim-authority-drift.yml:32  merge_group=.github/workflows/claim-authority-drift.yml:19 (checks_requested)
PLATFORM REQUIRED CONTEXTS: 22
DECLARED BUT NOT PLATFORM-REQUIRED: 1
REQUIRED CONTEXT MERGE_GROUP WIRING: PASS (22 platform-required contexts)
```

## Scope / 范围

In scope: two added lines inside the `declared-check-contexts` fenced block of
`14-ai-development/PR-GOVERNANCE-001.md`. 范围内：仅在该文件的声明围栏内新增两行。

Explicit non-goals: no branch-protection write, no required-set change, no `strict` change, no
checker change, no edit to any other declaration entry, no repair of the two unrelated red checks
recorded in the round report. 明确非目标：不写分支保护、不改必需集合、不改 `strict`、不改检查器、
不改其它声明条目、不修本轮报告中记录的两条无关红项。

## Reproduction / 复现

```text
python scripts/check_declared_check_contexts.py            # expect: DECLARED CHECK CONTEXTS: PASS
python scripts/check_required_contexts_merge_group.py      # expect: REQUIRED CONTEXT MERGE_GROUP WIRING: PASS (22 platform-required contexts)
python scripts/check_traceability.py --index-only          # expect: PASS TRACEABILITY
```
