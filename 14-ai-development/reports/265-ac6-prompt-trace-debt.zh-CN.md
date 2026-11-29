---
document_metadata:
  domain: ai-development
  role: review-report
  steward: "AID-2026-327 delegated operator session"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      evidence_reference: []
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "本文每个数字都是执行其引用的命令得到的工具输出，并在审计 commit 上重跑过；它不是批准。Issue #265 AC6 的验收结论未在此记录：裁定会话给出 [x]，代行 Owner 记录了 [ ] 的异议，两段原文都在下方逐字保留。"
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Issue #265 AC6：prompt-to-commit 追溯债务边界

Work Item ID: AID-2026-327
Issue: #265 第 6 条验收标准「Prompt-to-commit traceability is available」
审计 commit：`e89e08286763910ab416efa6f795c19fbcf39ecb`（2026-11-29 的 `origin/main`）
执行方：本车道负责测量与机械分类；验收裁定由项目 ChatGPT 裁定会话给出，原文逐字引用如下。

## 范围

本文只回答一个问题：在未通过严格 `TRACEABLE` 契约的 manifest 中，哪些是「证据存在但未钉住」，哪些是「证据或 commit 端点确实不存在」。

本文不重新推导检查器契约，也不修复它所测量的债务。检查器（`scripts/ci/check_prompt_commit_trace.py`）与 ratchet baseline 在本文范围内冻结。

## 方法

以下所有数字均可用下列命令在 `e89e0828` 的 worktree 上复现：

```
python scripts/ci/check_prompt_commit_trace.py --commit e89e0828 --base e89e0828 --audit-only
python scripts/ci/check_prompt_commit_trace.py --commit e89e0828 --base e89e0828 --audit-only --json
python scripts/ci/check_manifest_blob_pins.py --commit HEAD
```

对失败集合的分类只使用这些原语：

- prompt 路径声明：顶层 `prompt_file`、嵌套 `prompt.prompt_file`、`session_evidence[*].executed_prompt_snapshot_file`；
- 存在性：`git cat-file -e e89e0828:<path>`；
- 字节：`git show e89e0828:<path>`、`git rev-parse e89e0828:<path>`；
- 摘要：对上述字节计算 `hashlib.sha256`。

本文没有任何 prompt 文本、摘要或字节数由手工撰写；每个摘要都是审计 commit 中真实存在的 blob 的 SHA-256。

## 实测状态

```
PROMPT-COMMIT-TRACE manifests=185
PRIMARY NO_TRACE=170
PRIMARY DIGEST_UNPINNED=0
PRIMARY DIGEST_MISMATCH=0
PRIMARY COMMIT_UNREACHABLE=0
PRIMARY TRACEABLE=15
```

三个债务桶（`DIGEST_UNPINNED`、`DIGEST_MISMATCH`、`COMMIT_UNREACHABLE`）为空，这是 `#1618` 达成的状态。finding 级计数器不为空，原因是缺少 implementation commit 的 manifest 在 pin 状态被考虑之前就已判为 `NO_TRACE`：

```
FINDING digest_absent=87
FINDING digest_not_verified=3
FINDING digest_unpinned=54
FINDING digest_head_mismatch=1
FINDING digest_pinned_mismatch=1
FINDING commit_absent=157
FINDING commit_pending=12
```

这些 finding 是潜在缺陷，不是已解决项：只要其中某个 manifest 补上 implementation commit，它的 pin 缺陷就会立即上升为 primary 状态。

### 推进说明：在 `6efc76b7` 上重测

本文写作期间主干多次前进（`e89e0828` → `e7119117` → `349e8402` → `d73d52bd9` → `6efc76b7`）。用同样三条命令在 `6efc76b7` 上重跑：

```
PROMPT-COMMIT-TRACE manifests=190
PRIMARY NO_TRACE=175
PRIMARY DIGEST_UNPINNED=0
PRIMARY DIGEST_MISMATCH=0
PRIMARY COMMIT_UNREACHABLE=0
PRIMARY TRACEABLE=15
```

四类变成 B1 13、B2 1、B3 160、B4 1。主干新增的记录全部落入 B3（声明了且文件存在，但没有 implementation commit），因此 B3 的子分变为 31 已钉住、53 有 digest 无 pin、76 无 digest。类边界没有移动。这些数字是某一 commit 的快照，用上面三条命令可在任意 tip 刷新。

## `NO_TRACE` 记录的分类

在 `e89e0828` 上失败的 170 份记录分类如下；推进说明给出了同一分类在当前 tip 上的数字。

| 类 | 定义 | 计数 |
|---|---|---|
| B1 | 完全没有声明任何 prompt 文件字段 | 13/170 |
| B2 | 声明了 prompt 路径，但该路径在审计 commit 上不存在 | 1/170 |
| B3 | 声明了且文件存在，但没有 implementation commit | 155/170 |
| B4 | 声明了且文件存在，implementation commit 可达，但顶层 digest 未记录 | 1/170 |

B1（13 份）：`AID-2026-001`、`AID-2026-004`、`AID-2026-005`、`AID-2026-006`、`AID-2026-008`、`AID-2026-009`、`AID-2026-029`、`AID-2026-030`、`AID-2026-093`、`AID-2026-095`、`AID-2026-110`、`AID-2026-113`、`FIX-2026-P1-T1`。

B2（1 份）：`AID-2026-261` 声明 `session_evidence[0].executed_prompt_snapshot_file` = `14-ai-development/work-items/AID-2026-261/prompt-v1.md`。`git cat-file -e e89e0828:14-ai-development/work-items/AID-2026-261/prompt-v1.md` 退出码为 128。该工单目录只有 `evidence.md`、`manifest.yaml`、`session-evidence.md`。

B3（155 份）按缺失内容再分：

| 子类 | 计数 |
|---|---|
| digest 与不可变 pin 均已验证，只缺 implementation commit | 26 |
| 有 digest，但没有不可变 pin | 53 |
| 没有 digest | 76 |

B4（1 份）：`AID-2026-064` 声明 `prompt_file` = `14-ai-development/work-items/AID-2026-064/prompt-v1.md`（7130 字节），记录 `prompt_sha256: NOT_VERIFIED`，并记录 `session_evidence[0].executed_prompt_sha256` = `f169ed7738a1ed56a67e371ffdf57de944c4db9b344b9732001e51edfe052672`，与文件字节完全一致。其 `implementation_commit_sha` 可解析且是审计 commit 的祖先。

### 交叉核对：finding 计数不等于分类计数

`digest_unpinned=54` 是对全部 185 份 manifest 的 finding 级计数；B3 中「有 digest、无不可变 pin」的子类是 170 份失败集合的类级计数，等于 53。差的那一份是 `AID-2026-001`：它属于 B1，携带 64 位十六进制 `prompt_sha256` 却没有任何 prompt 文件声明，因此该 digest 没有可比对的 artifact。这两个数字不得写成同一个集合。

### 可补 / 不可补的边界

一条记录落在哪一类，决定了它能否闭合、以及靠什么工作闭合。可补那一列里没有任何一项需要撰写 prompt：下面的修复要么登记 Git 中已经存在的事实，要么如实登记某事实不存在。

| 类 | 计数 | 可补 | 闭合条件 |
|---|---|---|---|
| B3 | 155 | 可补，靠登记真实 commit | 补上该工单真正实施 commit 的 `implementation.implementation_commit_sha`；其中 76 条无 digest 的还要用该路径上已存在的 prompt 文件字节算出 `prompt_sha256`，53 条有 digest 无 pin 的要用 `git rev-parse <commit>:<path>` 取 `prompt_file_blob_sha` |
| B2 | 1 | 仅当字节在别处仍存在 | 要么交出声明所指的真实执行快照，要么改正声明使其不再指向没有对象的路径；无法解析的路径算不出 digest |
| B1 | 13 | 不可补 | 从未记录过任何 prompt 文件，没有 blob 可哈希；只能如实保留为缺失 |
| B4 | 1 | 不可补，补钉也不行 | 文件存在且 commit 可达，但 provenance 明确写着该文件是执行后写入；补钉等于主张一个记录本身否认的执行前身份 |

因此不能把这批失败记录读成「只有 13 条可补」。最大的 B3 共 155/170，是完全可补的，且修复是对既有 commit 与哈希做登记，不是重建已丢失的证据。真正不可补的是 B1（13 条）、B4（1 条），以及 B2 的字节（除非快照在别处存活）。

### 为什么不能说这批记录「证据从未存在」

> 不能将 170 份 NO_TRACE manifest 统一描述为「执行证据从未存在」。其中 156 份声明了 prompt 文件路径，且对应文件在审计 commit 上实际存在；这些记录的主要阻塞点是缺少可验证的 implementation commit，或缺少有效的顶层 digest，而不是 prompt 文件本身不存在。只有 13 份没有声明任何 prompt 文件字段，另有 1 份声明的 prompt 路径在审计 commit 上不存在。需要特别区分：文件存在仅证明对应 artifact 存在，不自动证明它是执行前不可变快照，也不自动建立 prompt-to-implementation 的完整追溯关系。

## 结论边界

在 `scripts/ci/check_prompt_commit_trace.py` 已冻结的契约下，Prompt-to-commit traceability 已具备可执行的检查与验证机制。`TRACEABLE` 要求顶层存在有效的 64 位十六进制 `prompt_sha256`、存在 `implementation_commit_sha`、至少一个不可变 prompt 文件 pin（`prompt_file_blob_sha` 或 `prompt_file_commit_sha`）通过验证，并且 implementation commit 是指定审计 base 的祖先。在 `e89e0828` 上，185 份 manifest 中有 15 份达到 `TRACEABLE`（8.1%），另有 170 份为 `NO_TRACE`；这一结论证明的是机制可用性，不代表历史记录已经实现全面覆盖，也不代表全部追溯债务已经解决。这 170 份记录可以机械区分为四类：B1（13 份）没有声明任何 prompt 文件字段；重新开启追溯的条件是补充真实存在的 prompt 文件声明、有效的顶层 digest、经过验证的不可变文件 pin，以及可达的 implementation commit。B2（1 份）声明的 prompt 路径在审计 commit 上不存在；重新开启条件是该声明路径能够解析为实际 Git 对象，并同时满足 digest、pin 和 implementation commit 祖先关系的验证要求。B3（155 份）声明的 prompt 文件实际存在，但 implementation trace 尚不完整：其中已经完成 digest 与 pin 固定的 26 份只需补齐可达的 implementation commit；已有 digest 但没有不可变 pin 的 53 份，必须同时取得可验证的文件 pin 和可达的 implementation commit；没有 digest 的 76 份，必须依据真实 prompt 证据取得 digest、完成不可变文件 pin，并补齐可达的 implementation commit。B4（1 份，即 AID-2026-064）具有实际存在的 prompt 文件和可达的 implementation commit，但缺少经过验证的顶层 digest；由于其 provenance 明确指出该文件是在执行后写入，且不能证明其为执行前不可变快照，因此仅补写 digest 和 blob pin 不构成可接受的重新开启条件。只有取得能够证明实际执行 prompt 在执行前身份的真实证据，并独立验证其 provenance 分类后，才允许重新评估。Finding 层面的 54 条 `digest_unpinned` 是独立的审计统计维度，不得与 B3 中 53 份「有 digest 但无 pin」的 manifest 子类直接混为一谈。此外，AID-2026-261 暴露了一个 fail-open 门禁缺陷：当 SHA-256 和字节数缺失时，已声明的 snapshot 路径可能完全逃逸检查。该缺陷需要独立修复并增加回归测试。本次裁定不修改检查器逻辑、不修改 baseline、不编造 prompt 文本或历史 digest。所有重新开启追溯的判定必须基于实际 Git 对象和可独立验证的 provenance，不得从证据缺失中推断历史事实，也不得通过机械固定执行后生成的 artifact 来制造执行前追溯关系。

## AC6 判定（裁定会话）

> [x] Prompt-to-commit traceability is available. The checker implements and exercises the frozen TRACEABLE contract, including digest validation, immutable prompt-file pin verification, and implementation-commit ancestry verification. Current coverage is 15/185 manifests (8.1%); the remaining 170 NO_TRACE manifests are explicitly classified with mechanically verifiable reopening conditions. This acceptance establishes mechanism availability, not universal manifest coverage or completion of all historical traceability debt.

## Owner 异议（代行）

代行 Owner 不接受上节裁定，维持 AC6 为 `[ ]`。原文记录如下：

> 若「available」只指「工具存在」，那么一个**零份** manifest 可追溯、但校验器实现完整的仓库也会通过——这个谓词不具区分力。治理验收里的「可用」必须是「对受治理对象可用」。当前 15/185 = 8.1%，且 156 条的阻塞点是**可补的** implementation commit 而非不可得证据，所以缺口不是「能力」，是「未完成的工作」。
>
> 因此 AC6 维持 `[ ]`；若 Owner 另行解释为机制可用性，须改验收依据重新裁决，不能事后把新读法塞进原 AC。

两方立场同时保留：上方裁定会话的 `[x]` 与本节的 `[ ]`。本记录不在两者之间作选择。

## 已登记缺陷：已声明的 snapshot 路径可逃逸 blob-pin 校验

**已声明的 executed-prompt snapshot 路径可能在缺少 SHA-256 和字节数时静默逃逸 blob-pin 校验。** Manifest 可以声明一个在目标 Git commit 上不存在的 `session_evidence[*].executed_prompt_snapshot_file`，而不触发相应验证失败。检查器不得将可选 pin 元数据缺失视为忽略显式路径声明的许可；所有已声明的 prompt 路径都必须独立通过存在性验证，否则应 fail closed。

证据：在 `e89e0828` 上，`check_manifest_blob_pins.py --commit HEAD` 报告 `pins=352 ok=352 mismatch=0 path_missing=0 incomplete=0 unbound=0`，而 `AID-2026-261` 声明的 snapshot 路径 `git cat-file -e` 退出码为 128。该声明没有被计数，因为 pin 抽取只对携带 `executed_prompt_sha256` 或 `executed_prompt_bytes` 的记录执行。

`#1645`（`d73d52bd9`，generalise the absent-prompt snapshot sentinel rule）缩小了但没有关闭这个缺口。它把硬编码的 `AID-2026-261` 例外换成形状判定：任何 `executed_prompt_sha256` 为 64 个 0、`executed_prompt_bytes` 为 `0` 的容器都算合法的 absent-prompt sentinel。`AID-2026-261` 这两个字段都没有，所以它既不是 sentinel，也仍然不被抽取。在 `d73d52bd9` 上重跑：`pins=360 ok=360 mismatch=0 path_missing=0 incomplete=0 unbound=0`，而声明路径仍然退出 128。完全不带 digest 的声明依旧不可见。

## 非声明

- 本文不声称 170 份 `NO_TRACE` 中任何一份是可追溯的。它只声称这 170 份已按成因分类。
- 本文不声称已存在的 prompt 文件就是执行时使用的 prompt。文件存在只证明某个 commit 上存在该 artifact，不建立执行前 provenance。正因如此 `AID-2026-064` 保持不补钉。
- 本文不修复、也不撰写任何 prompt 文本、摘要或字节数。它不修改任何 manifest 与 baseline。
- 15/185 这一覆盖率是本次审计 commit 的属性，不是目标值，也不是下限。
- 本文同时记录 AC6 上两个互不兼容的立场：裁定会话的 `[x]` 与代行 Owner 的 `[ ]`，且不在两者之间作出选择。二者都不被呈现为项目已作出的决定。
