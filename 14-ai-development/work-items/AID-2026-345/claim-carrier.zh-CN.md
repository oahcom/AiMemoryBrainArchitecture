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
        - "14-ai-development/work-items/AID-2026-345/manifest.yaml"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Every verdict in this record was produced by running scripts/ci/verify_claim_carrier.py and the prompt-commit trace checker locally; they are not CI results. Anchor drift is recorded, not repaired."
    usage_status: Active
    modification_status: Active-Modified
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
    canonical_scope: "AID-2026-345 claim-carrier record for Issue #262 AC6: per-anchor verification of issue comment 7153382475."
    canonical_scope_id: "ai-development/aid-2026-345-claim-carrier"
    canonical_scope_keywords:
      - "AID-2026-345"
      - "Issue #262"
      - "AC6"
      - "claim carrier"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: "14-ai-development/work-items/AID-2026-345/claim-carrier.en.md"
    zh-CN: "14-ai-development/work-items/AID-2026-345/claim-carrier.zh-CN.md"
  steward: "user-authorized operator (delegated by account owner)"
---
# #262 AC6 断言复核载体（claim carrier）

本文把 Issue #262 评论 `7153382475` 里那 22 条断言的复核结果，从「只存在于一条评论」变成**树内可重跑**的载体。载体由三部分组成，本文是其中的说明与逐条核对记录：

| 文件 | 作用 |
|---|---|
| `reviews/architecture/claim-verification/claims.yaml` | 逐锚点数据：`assertion` 是评论原文的逐字片段，`quote` 是 `path_line` 处的整行原文，`verdict` 是判定 |
| `scripts/ci/verify_claim_carrier.py` | 失败关闭的校验器（规则 C1–C7） |
| `tests/claim_carrier/test_verify_claim_carrier.py` | 13 条用例，含 10 个变异，证明校验器不是橡皮章 |

```console
$ python scripts/ci/verify_claim_carrier.py --root .
CLAIM CARRIER PASS  anchors=28  verified=19  mismatch=1  partial=1  not_reproducible=7  C1-C7 satisfied
```

## 1. 这个载体做什么，不做什么

**做**：把每条断言的锚点（文件 + 行号 + 整行引文）钉死在树里，并在每次运行时重新从工作树取那一行来比对。锚点漂移、引文改字、行号越界、路径消失、`counts` 与实测不符，都会让校验器 exit 1。

**不做**：它不重新推导语义判定。`VERIFIED` / `MISMATCH` / `PARTIAL` 是对源码判读的结论，校验器只能证明「这条结论所依据的那一行确实如所引」。语义层面的判读仍由人做，这一点写在下面的 Non-claims 里。

## 2. 规则

| 规则 | 检查内容 |
|---|---|
| `C1_SCHEMA` | 字段齐全、`verdict` 在枚举内、`id` 唯一 |
| `C2_PATH_EXISTS` | `path_line` 的文件在 `--root` 下存在，且不越出根目录 |
| `C3_LINE_IN_RANGE` | `1 <= 行号 <= 文件行数` |
| `C4_QUOTE_MATCHES_LINE` | `quote` 与那一行**整行等价**（NFKC 归一 + 去行尾空白），不是包含匹配 |
| `C5_VERDICT_CONSISTENCY` | `VERIFIED`/`MISMATCH`/`PARTIAL` 必须有 `path_line`；`NOT_REPRODUCIBLE` 必须有说明为何不可复现的 `note` |
| `C6_COUNTS_DECLARED` | 文件头 `counts:` 必须等于实际统计 |
| `C7_COMMENT_DECLARATION` | 评论自述的 `22 = 18+1+1+2` 必须自洽，且 `anchor_rows` 必须等于磁盘上的行数 |

`C4` 是关键规则。用「包含即可」的话，一个真前缀就能通过——所以变异 M2 专门把引文截成 `pub struct C`（23 字符里的 12 个），它必须红。

`C5` 对「全仓 0 命中」这类无锚点断言留了一个窄口子：`VERIFIED` 配 `NO_PATH` 是允许的，但 `note` 里必须写下实际执行的 `git grep` 命令。既无锚点又无检索记录的 `VERIFIED` 仍然失败。

### 失败关闭的证明（8 个变异，全部 exit 1）

| 变异 | 改动 | exit | 首行错误 |
|---|---|---|---|
| M1 | `C-01` 引文改一个字 | 1 | `C4_QUOTE_MATCHES_LINE C-01 crates/memory-context/src/lib.rs:119 reads 'pub struct ContextEntry {', quote is 'pub struct ContextEntryZ {'` |
| M2 | `C-01` 引文截为真前缀 | 1 | `C4_QUOTE_MATCHES_LINE C-01 crates/memory-context/src/lib.rs:119 reads 'pub struct ContextEntry {', quote is 'pub struct C'` |
| M3 | 行号改成 999999 | 1 | `C3_LINE_IN_RANGE C-01 crates/memory-context/src/lib.rs has 4586 lines, cited 999999` |
| M4 | 路径改成不存在的文件 | 1 | `C2_PATH_EXISTS C-01 no such file: nope/not-here.md` |
| M5 | `verdict` 改成 `LOOKS_FINE` | 1 | `C1_SCHEMA C-01 \`verdict\` not in ['VERIFIED', 'MISMATCH', 'PARTIAL', 'NOT_REPRODUCIBLE']: 'LOOKS_FINE'` |
| M6 | `counts.verified` 从 19 改成 20 | 1 | `C6_COUNTS_DECLARED verified declared 20, actual 19` |
| M7 | `C-01` 改成 `VERIFIED` + `NO_PATH` | 1 | `C5_VERDICT_CONSISTENCY C-01 VERIFIED without a path_line` |
| M8 | `anchor_rows` 从 28 改成 29 | 1 | `C7_COMMENT_DECLARATION anchor_rows declared 29, actual 28` |

基线（未变异）为 `exit 0`。

## 3. 22 条断言：声明与实测的差别

评论 `7153382475` 自述的分布是 **22 条 = VERIFIED 18 / MISMATCH 1 / 主成立子错 1 / NOT_REPRODUCIBLE 2**。但正文只逐条展开了 §二 的 7 组、§三的 C3/C4/C5，`C11` 只出现在分布表里，没有写出断言内容。

所以本载体**按锚点展开**，共 28 行，而不是硬凑成 22 行：

```
comment_declaration: total 22 = 18 + 1 + 1 + 2      （评论自述，C7 校验其自洽）
anchor_rows: 28
counts: verified 19 / mismatch 1 / partial 1 / not_reproducible 7
```

两个数字都不改：22 是评论的声明，28 是本载体实际锚点数。差额来自「一组断言跨多个 `path:line`」（例如 §二.1 一句话里有 3 个锚点），以及 `C11` 无内容可核。

判定口径：`VERIFIED` 指**该锚点当前在 main 上仍然命中**，不指「语义结论被我重新推导过」。

## 4. 逐条核对（28 个锚点）

| id | 评论位置 | 锚点 | 判定 |
|---|---|---|---|
| C-01 | §二.1 | `memory-context/src/lib.rs:119` | VERIFIED |
| C-02 | §二.1 | `memory-context/src/lib.rs:1789` | NOT_REPRODUCIBLE |
| C-03 | §二.1 | `memory-context/src/lib.rs:1570` | NOT_REPRODUCIBLE |
| C-04 | §二.2 | `memory-context/src/lib.rs:134` | VERIFIED |
| C-05 | §二.2 | `memory-context/src/lib.rs:1594` | NOT_REPRODUCIBLE |
| C-06 | §二.3 | `brain-cli/src/main.rs:747` | VERIFIED |
| C-07 | §二.3 | `brain-cli/src/main.rs:749` | VERIFIED |
| C-08 | §二.3 | `agent-integration/src/lib.rs:429` | VERIFIED |
| C-09 | §二.3 | `brain-cli/src/main.rs:387` | VERIFIED |
| C-10 | §二.4 | `memory-context/src/lib.rs:2262` | NOT_REPRODUCIBLE |
| C-11 | §二.4 | `memory-context/src/lib.rs:169` | VERIFIED |
| C-12 | §二.5 | `memory-storage-sqlite/src/lib.rs:249` | VERIFIED |
| C-13 | §二.5 | `brain-cli/src/main.rs:713` | VERIFIED |
| C-14 | §二.5 | `brain-cli/src/main.rs:846` | VERIFIED |
| C-15 | §二.6 | `brain-cli/src/main.rs:778` | VERIFIED |
| C-16 | §二.6 | `brain-cli/src/main.rs:217` | VERIFIED |
| C-17 | §二.7 | `NO_PATH`（`git grep` 判定） | VERIFIED |
| C-18 | §二.7 | `NO_PATH`（`git grep` 判定） | VERIFIED |
| C-19 | §二.7 | `memory-storage/src/lib.rs:7` | VERIFIED |
| C-20 | §三.1 | `memory-storage/src/lib.rs:11` | MISMATCH |
| C-21 | §三.1 | `memory-storage-sqlite/src/lib.rs:298` | VERIFIED |
| C-22 | §三.1 | `memory-storage-sqlite/src/lib.rs:317` | VERIFIED |
| C-23 | §三.2 | `memory-compiler/src/lib.rs:653` | PARTIAL |
| C-24 | §三.2 | `memory-compiler/src/publication_authority.rs:133` | VERIFIED |
| C-25 | §三.2 | `memory-compiler/src/publication_authority.rs:10` | VERIFIED |
| C-26 | §三.3 | `NO_PATH` | NOT_REPRODUCIBLE |
| C-27 | §四 引文 | `14-ai-development/PR-GOVERNANCE-001.md:140` | NOT_REPRODUCIBLE |
| C-28 | §一 分布表 | `NO_PATH` | NOT_REPRODUCIBLE |

逐条的完整 `note` 在 `claims.yaml` 里。

## 5. 漂移明细（7 条 NOT_REPRODUCIBLE 的来源）

**5 条是锚点漂移**，行号按车道规则**没有改**，只记录事实：

| id | 原行号 | 当前该行内容 | 语义现在在哪 |
|---|---|---|---|
| C-02 | `memory-context/src/lib.rs:1789` | `    pub rendered_bytes: usize,` | `ContextEntryVersion` 移到 1808 |
| C-03 | `memory-context/src/lib.rs:1570` | `        let bytes = candidate.rendered_content.len();` | 丢弃 `memory_lifecycle` 的构造点在 1584，`build_context` 在 1524 |
| C-05 | `memory-context/src/lib.rs:1594` | `            epistemic_qualifiers: candidate.epistemic_qualifiers,` | 唯一非测试 `ContextSnapshot` 构造点在 1608-1616，`tombstones: Vec::new()` 在 1612 |
| C-10 | `memory-context/src/lib.rs:2262` | `                }` | `snapshot_hash` 移到 2291 |
| C-27 | `PR-GOVERNANCE-001.md:140` | （空行） | 该英文段移到 139，中文段在 141 |

前四条同源：`#1443`（`257736c0f`，`fix(memory-context): verify ContextEntryVersion content_hash …`）在 `memory-context/src/lib.rs` 里新增 36 行、删 7 行，把 1789 之后的所有锚点整体推后（`+14 / +19 / +29` 不等）。评论读的是 `a1533c67`，在该 ref 上四个锚点全部命中——**漂移发生在复核之后，不是复核写错**。

第五条来自 `PR-GOVERNANCE-001.md` 自身改动（+15/−6），评论引用的第 140 行现在是空行。

**2 条本来就无锚点**：C-26（评论自述该命题不属被复核对象，仓内无锚点）、C-28（`C11` 只有编号，正文从未写出其断言）。

## 6. prompt→commit 实测

评论 `7153382475` 之后的更正（`7231404682`，位于 Issue #265）把口径收紧为「同时满足 digest 校验 + 不可变 pin + 实际 commit 可达」，得出 **0/144**。该数字在它声明的基线上可复现：

```console
$ python scripts/ci/check_prompt_commit_trace.py --root . --commit 4e56895c --base 4e56895c \
    --emit-baseline "$T/snap.json"
$ python scripts/ci/check_prompt_commit_trace.py --root . --commit 4e56895c --base 4e56895c \
    --baseline 14-ai-development/work-items/AID-2026-291/baseline.json \
    --base-snapshot "$T/snap.json" --json
manifest_count 144
primary_status {"NO_TRACE": 136, "DIGEST_UNPINNED": 5, "DIGEST_MISMATCH": 1,
                "COMMIT_UNREACHABLE": 2, "TRACEABLE": 0}
matrix PINNED_OK×REACHABLE = 0 ；HEAD_MATCH×REACHABLE = 3
```

`HEAD_MATCH×REACHABLE = 3` 正是早先被写成「端到端 3/138」的那个弱口径数字：它只说明「文件字节一致 + commit 可达」，缺不可变 pin。严格 `TRACEABLE` 是 **0/144**。

**但 main 已经动了。** 在本分支的基线 `3b2456d28` 上，同样两条命令给出：

```console
manifest_count 175
primary_status {"NO_TRACE": 161, "DIGEST_UNPINNED": 5, "DIGEST_MISMATCH": 1,
                "COMMIT_UNREACHABLE": 4, "TRACEABLE": 4}
matrix PINNED_OK×REACHABLE = 4 ；HEAD_MATCH×REACHABLE = 3
```

即：严格 `TRACEABLE` 现在是 **4/175**，不是 0/144。四天前在 `f732d3a4` 上同一命令是 **4/172**——分子不动、分母在涨，因为新增的 manifest 没有新增 pin。所以「0/144」是一个**带基线的事实**，不是一个可以随手引用的现状数字；引用时必须带 `4e56895c`。

## 7. 这对 AC6 意味着什么

本载体让 AC6 的复核**可重跑**，但没有让 AC6 成立：

- 22 条断言的复核现在有树内载体、有失败关闭的校验器、有变异证明——**载体这一项补上了**。
- 但 `counts` 是 19/1/1/7，不是评论声明的 18/1/1/2：7 条在当前 main 上不可复现，其中 5 条是 `#1443` 造成的行号漂移。
- prompt→commit 严格 `TRACEABLE` 在 current main 上是 **4/175**，仍是 2.3%，且与 `4e56895c` 的 0/144 不是同一口径下的同一数字。

因此 AC6 的 `[ ]` **不应因为本目录而变成 `[x]`**。缺的东西在 Issue 里写明：根本原因与优先级的证据要成立，需要的是「断言在当前 main 上可复现」+「执行级证据」，而不是「复核记录有了载体」。

## 8. 复现命令

```console
$ python scripts/ci/verify_claim_carrier.py --root .
CLAIM CARRIER PASS  anchors=28  verified=19  mismatch=1  partial=1  not_reproducible=7  C1-C7 satisfied   exit 0

$ python -m unittest tests.claim_carrier.test_verify_claim_carrier -v
Ran 13 tests ... OK                                                                                      exit 0

$ git grep -n AlreadyExists -- .          # 4 处，全在 AID-2026-069 的散文里；crates/ 内 0
$ git grep -n list_changes -- crates/     # 3 处定义；生产调用点 0
```
