---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "Prepared from coordinator-supplied implementation inputs, repository change facts and measured command outputs. The original AI session transcript and independently verifiable prompt execution provenance were not supplied."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

## Session role / use case

IMPLEMENTER.

本次 AI-assisted implementation 对应 PR #1801，仓库为
`oahcom/AiMemoryBrainArchitecture`，分支为
`fix/main-health-push-claim`。

本分支最终只承担一个实现目标：为
`scripts/ci/claim_work_item.py` 增加 `--repair-projection`，使已经存在且有效
的 A claim authority 能够在不重新创建 A 的情况下，幂等补齐 B ledger
projection。

分支重建后的基线为 `origin/main` commit `99c035a0a`，其上游包含
`3f4c0e113 fix(ci): avoid double-blocking authoritative work-item claims (#1784)`。

原先提出的 post-merge own-claim 豁免修改已经被 #1784 在 main 上的实现取代。
相关 24 行修改及 294 行测试文件均已丢弃，没有进入当前 PR 分支。

本 PR 没有关联 Issue。问题来自 main 上 required-context 五红排查；
本轮为 PR 补建 `AID-2026-473`，使 `AI-assisted work: YES` 对应正式
work-item manifest 和 session evidence。

## Actual AI input

本轮实际输入包括 main 上 required-context 五红排查输出，以及 `scripts/ci/check_work_item_uniqueness.py` 和 `scripts/ci/claim_work_item.py` 中涉及 claim 判定、既有 A authority 加载和 `project_a_claim()` 调用路径的源码片段。实现依据还包括 `claimfix-prompt.md` 对 `--repair-projection` 的明确要求，涵盖真实 A ref 对象 SHA 获取、A record 字段校验、B projection 幂等修复及失败退出码。分支重建时实测确认，main 的 `3f4c0e113`（PR #1784）已经重写 `check()`，带 `--registry-ref` 时统一执行 A/B/D projection 判定。原 post-merge own-claim 豁免补丁因此失去适用对象，其 24 行修改和 294 行测试文件均被丢弃，未进入当前分支。

### 1. Main 上 required-context 五红排查材料

本轮输入包含 main 上 required-context 五红排查结论，以及由此识别的
work-item claim projection 不完整问题。

相关问题表现为 `WORK_ITEM_PROJECTION_INCOMPLETE`：A authority 已经落地，
B ledger projection 没有完成，后续认领命令无法继续修复。

### 2. `check_work_item_uniqueness.py` 源码上下文

输入涉及：

`scripts/ci/check_work_item_uniqueness.py`

重点源码路径为 `check()` 的 registry-backed 判定与 A/B/D projection
检查逻辑。

本轮重新核对了 main 上
`3f4c0e113 fix(ci): avoid double-blocking authoritative work-item claims (#1784)`
的实际效果：

- `check()` 已被重写。
- 只有 `not registry_ref`，即 legacy 模式，才计算阻塞集合。
- 带 `--registry-ref` 时统一进入 A/B/D projection 判定。
- 因此，原先针对 post-merge push 缺少 PR 身份而提出的 own-claim
  豁免补丁在当前 main 上已经没有适用对象。

这一上游变化是本轮重建分支时剔除原豁免实现及其测试的直接依据。

### 3. `claim_work_item.py` 源码上下文

输入涉及：

`scripts/ci/claim_work_item.py`

重点包括：

- 既有 A claim 的加载与 ref 获取逻辑。
- `refs/heads/aid-claims/<id>` 的读取方式。
- A claim record 的解析与校验。
- `project_a_claim()` 的调用位置及其对 B projection 的写入行为。
- CLI 在 A 已存在时的拒绝路径。

原 CLI 在 A 已存在时直接输出 `CLAIM REFUSED` 并返回 1。
`project_a_claim()` 只在 A 创建操作返回 HTTP 201 后才可达。

因此，A 已经成功落地但 B 未完成投影时，正常 CLI 路径既不允许重新创建 A，
也无法重新进入 B projection 阶段，形成
`WORK_ITEM_PROJECTION_INCOMPLETE` 死锁。

### 4. `claimfix-prompt.md` 的实现要求

输入还包括 `claimfix-prompt.md` 中针对 projection repair 的要求：

- 增加显式 `--repair-projection` CLI 参数。
- 使用既有 `refs/heads/aid-claims/<id>`，不重新分配 A。
- 通过 `git fetch` 获取既有 ref，并使用真实 ref 对象 SHA。
- 校验 `schema_version == 1`。
- 校验 `work_item_id` 与调用方请求的 ID 一致。
- 校验 `status == CLAIMED`。
- 校验 `pull_request_number` 为 null 或正整数，并与调用方
  `--pull-request` 一致。
- 复用 `project_a_claim()` 幂等完成 B projection。
- B projection 冲突时退出 2，不覆盖现有 B。
- A authority 缺失或畸形时退出 2，不创建 B。
- 保留原有正常 claim 行为，不改变 claim 权限或工作流。

### 5. 本轮分支重建与上游替代结论

本轮输入明确给出了重建后的唯一基线：

`origin/main` = `99c035a0a`

以及以下已实测事实：

- main 上的 `3f4c0e113` 已重写 `check_work_item_uniqueness.py` 的
  `check()`。
- 带 `--registry-ref` 时不再执行旧的阻塞集合 own-claim 判定。
- 原 post-merge 豁免补丁的 24 行改动及 294 行测试文件已被丢弃。
- 当前分支只有一个实现 commit，即 `claim_work_item.py` 的
  `--repair-projection` 新增实现。
- 当前分支不包含 `check_work_item_uniqueness.py` 的豁免修改。

### 6. 实际执行结果输入

提供的验证输入包括：

```text
python -m pytest -q scripts/ci/test_work_item_claims.py scripts/ci/test_claim_work_item_id.py scripts/ci/test_work_item_uniqueness.py

105 passed, 3 subtests passed (620s)
```

```text
check_repository_hygiene.py --base <origin/main> --head <HEAD>

::error lines: 0
review_contract_new_findings=0
review_contract_baseline_growth=0
directories=245 linked=245
```

```text
python scripts/ci/check_work_item_uniqueness.py --base origin/main --head HEAD --registry-ref refs/remotes/origin/work-item-claims --remote origin --pull-request 1801 --repository oahcom/AiMemoryBrainArchitecture

WORK-ITEM UNIQUENESS: PASS (… introduced=1 …)
```

```text
python scripts/ci/claim_work_item.py --id AID-2026-473 --repository oahcom/AiMemoryBrainArchitecture --pull-request 1801 --repair-projection

CLAIMED AID-2026-473; existing A authority; B projection updated
```

```text
python scripts/ci/check_line_endings.py

2469 files inspected, 0 violations
```

## AI-visible output

本轮实际产出是在 `scripts/ci/claim_work_item.py` 中新增 `--repair-projection`，通过加载并校验既有 A authority，复用 `project_a_claim()` 幂等补齐 B projection；B 冲突、A 缺失或 A record 畸形时均以 exit 2 失败，且不覆盖 B 或创建新 B。为 PR #1801 建立了 `AID-2026-473` 的 `manifest.yaml`、`session-evidence.md`、`prompt-v1.md` 三份记录，并在 `14-ai-development/work-items/INDEX.md` 增加对应索引行。回归测试实测结果为 **105 passed, 3 subtests passed**。Repository hygiene 检查结果为 **0 error**、`review_contract_new_findings=0`、`review_contract_baseline_growth=0`、`directories=245 linked=245`。Work-item uniqueness 检查结果为 **WORK-ITEM UNIQUENESS: PASS**，并确认 `introduced=1`。

### 1. `--repair-projection` implementation

本次实现只修改：

`scripts/ci/claim_work_item.py`

新增 `--repair-projection` 参数及对应处理路径。

该路径通过 `load_existing_a_claim()`：

1. 对既有 `refs/heads/aid-claims/<id>` 执行 `git fetch`。
2. 取得该 ref 的真实 ref 对象 SHA，而不是重新构造或推测 SHA。
3. 读取并校验既有 A claim record：
   - `schema_version == 1`；
   - `work_item_id` 与请求 ID 匹配；
   - `status == CLAIMED`；
   - `pull_request_number` 为 null 或正整数；
   - `pull_request_number` 与调用方 `--pull-request` 一致。
4. 复用 `project_a_claim()` 幂等补齐 B projection。

退出码语义：

| 情况 | 行为 |
| --- | --- |
| A 存在且有效，B projection 成功补齐 | 正常成功 |
| B projection 已存在但冲突 | exit 2，不覆盖 |
| A authority 缺失 | exit 2，不创建 B |
| A record 畸形或校验失败 | exit 2，不创建 B |

修复路径不重新分配 A，不 POST 新 A ref，不覆盖冲突的 B projection。

### 2. 原 post-merge 豁免实现的剔除

原先提出的 `check_work_item_uniqueness.py` post-merge own-claim
豁免实现没有进入当前分支。

main commit `3f4c0e113`（PR #1784）已经通过重写 `check()`，
使带 `--registry-ref` 的执行直接采用 A/B/D projection 判定，
不再使用旧的阻塞集合 own-claim 判定。

因此：

- 原豁免补丁的 24 行改动已丢弃。
- 原 294 行测试文件已丢弃。
- 两者均未进入当前 PR 分支。
- 当前 PR 不修改 `check_work_item_uniqueness.py`。

### 3. Work-item 记录产出

本轮为 PR #1801 建立：

`14-ai-development/work-items/AID-2026-473/manifest.yaml`

新增或更新的工作项记录包括：

- `manifest.yaml`：记录工作项范围、风险、实现身份、prompt 固定值、
  review 状态、实现文件和验证结果。
- `prompt-v1.md`：记录本次实现 prompt snapshot。
- `session-evidence.md`：记录实际输入、实现产出及执行证据。
- `14-ai-development/work-items/INDEX.md`：增加 AID-2026-473 索引行。

Prompt snapshot 固定值：

```text
Path: 14-ai-development/work-items/AID-2026-473/prompt-v1.md
Bytes: 6431
SHA-256: aff95201faee79657512e08e58c6f0c6f7c285849da728a282ce8e47536858dd
Blob: 70e6b04ec24affacdcc818c660c57586c10dfee8
Provenance: NOT_VERIFIED
```

A claim authority 与 B projection 状态：

```text
A ref: refs/heads/aid-claims/AID-2026-473
pull_request_number: 1801
source_branch: fix/main-health-push-claim
B projection: written by claim_work_item.py --repair-projection
```

### 4. 实测验证结果

回归测试：

```text
python -m pytest -q scripts/ci/test_work_item_claims.py scripts/ci/test_claim_work_item_id.py scripts/ci/test_work_item_uniqueness.py

105 passed, 3 subtests passed (620s)
```

Repository hygiene：

```text
check_repository_hygiene.py --base <origin/main> --head <HEAD>
```

结果：

```text
::error lines: 0
review_contract_new_findings=0
review_contract_baseline_growth=0
directories=245 linked=245
```

Work-item uniqueness：

```text
python scripts/ci/check_work_item_uniqueness.py --base origin/main --head HEAD --registry-ref refs/remotes/origin/work-item-claims --remote origin --pull-request 1801 --repository oahcom/AiMemoryBrainArchitecture
```

结果：

```text
WORK-ITEM UNIQUENESS: PASS (… introduced=1 …)
```

当前工作项 projection repair：

```text
python scripts/ci/claim_work_item.py --id AID-2026-473 --repository oahcom/AiMemoryBrainArchitecture --pull-request 1801 --repair-projection
```

结果：

```text
CLAIMED AID-2026-473; existing A authority; B projection updated
```

相同修复路径此前也已对 `AID-2026-450`、`AID-2026-447`、
`AID-2026-449` 实际执行成功。

Line endings：

```text
python scripts/ci/check_line_endings.py

2469 files inspected, 0 violations
```

### 5. 实现范围确认

当前 PR 的实现范围只有 `scripts/ci/claim_work_item.py` 的
`--repair-projection`。

原 post-merge 豁免补丁与 294 行测试文件因 main 上的 #1784 已经取代
该逻辑而被丢弃，未进入当前分支。

没有新增或修改 claim 权限，没有修改 workflow，没有放松结构性校验或
治理阈值。

## Verification and provenance boundary

Prompt snapshot 的路径、字节数、SHA-256 和 blob 值已记录。

原始 AI 会话身份及可独立验证的 prompt-to-execution provenance 未提供，
因此 `executed_prompt_provenance` 保持 `NOT_VERIFIED`。
