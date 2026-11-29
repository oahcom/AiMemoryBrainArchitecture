Work Item ID: AID-2026-350

Related issue(s): #1569

AI-assisted work: YES

Session evidence reference(s): 14-ai-development/work-items/AID-2026-350/session-evidence.md

## 变更目的

三条已裁决 HIGH 缺陷属于运行时语义，独立裁定方结论是**都不能在不改变产品语义的前提下修复**，必须由 Owner 裁定。这个结论此前只存在于仓库外的一次复核对话里，仓库内没有任何可引用记录说明"为什么不能直接修"。

本 PR 新增一份 `Informative` 裁决请求记录，只做三件事：

1. 逐条陈述事实（代码位置、规范位置、裁定结论）；
2. 每条给**一个**可回答的裁决问题；
3. 列出每个选项的后果，并声明裁决前实现冻结。

| 编号 | 位置 |
|---|---|
| `DEF-drift-03` | `crates/agent-integration/src/lib.rs:462`、`:474`；`crates/memory-context/src/delivery_lifecycle.rs:36`、`:53`、`:305` |
| `DEF-drift-04` | `crates/memory-compiler/src/admission.rs:665`、`:578` |
| `DEF-tests-01` | `crates/memory-compiler/src/lib.rs:653-656` |

## 范围外

- 不改 `crates/`、脚本、工作流、基线。
- 不实现这三条缺陷中的任何一条。
- 不声称任何批准或裁决已作出。

## 双语清单

BILINGUAL-MANIFEST: COMPLETE

本 PR 只新增 `14-ai-development/work-items/` 下的工作项文件（配对豁免路径），不改任何 `NORMATIVE_ROOTS` 规范文本，因此没有需要配对的规范改动。

## Issue 映射

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
|---|---|---|
| #1569 | YES | 14-ai-development/work-items/AID-2026-350/session-evidence.md |

## 本地门禁结果（仅本地，未声称 CI 已通过）

- `python scripts/check_document_management.py --require-changed origin/main` — `PASS (incremental): no GOV-DOC-002 violations; 916 classified, 366 unclassified`
- `python scripts/check_bilingual_docs.py` — `PASS (6 changed paths inspected)`
- `python scripts/check_traceability.py --index-only` — `PASS TRACEABILITY: 0 requirements / 170 work items / 0 errors / 133 warnings`

## 声明边界

不声称独立审查已完成、Owner 已接受、CI 已通过。三条缺陷仍为 HIGH 且未关闭。
