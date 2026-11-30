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
        - "14-ai-development/work-items/AID-2026-417/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "事实来自操作者提供的实测记录；本文作者未独立执行仓库检查或重新读取 GitHub API。"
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
    canonical_scope: "DEF-gates-22 双 claim 账本权威、DEF-gates-23 trace ratchet 历史债务可见性、DEF-gates-25 分支保护声明与实际 payload 一致性"
    canonical_scope_id: "GOVERNANCE-GATE-DECISION-REQUEST-2026-11-29"
    canonical_scope_keywords:
      - "DEF-gates-22"
      - "DEF-gates-23"
      - "DEF-gates-25"
      - "work-item-claims"
      - "aid-claims"
      - "Prompt-to-commit trace"
      - "NO_TRACE"
      - "branch protection"
      - "strict"
      - "required contexts"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 治理门禁缺陷裁决请求（DEF-gates-22 / 23 / 25）

**文档性质：** 提交给 Owner 的治理缺陷裁决请求，记录三项已经实测、但其权威口径或目标治理状态尚待明确的缺陷。

**事实基线：** `main`，提交 `b6196c47da929d137e751671787484e489d7d23b`。

**事实来源：** 操作者提供的仓库检查结果、PR #1640 检查输出、合并后 trace ratchet 输出及 GitHub branch protection API 实测记录。

**文件效力：** 本文件原始部分保留 2026-11-29 的事实、问题与备选项，作为历史决策请求快照；2026-11-30 的正式裁决见文末 §5 及其引用的规范性 Owner ruling / ADR-10。原始选项不得再解释为当前未决事项。

## §1. DEF-gates-22 —— 双 claim 账本具有互不相认的认领权威

**事实：**

- `scripts/ci/check_work_item_uniqueness.py` 读取 `refs/heads/work-item-claims` 上的 YAML 账本：
  `14-ai-development/work-items/registry/work-item-claims.yaml`。
- 该检查上下文为 required。
- PR #1640 使用仓库自带命令：

  `scripts/ci/claim_work_item.py --id AID-2026-350 --pull-request 1640`

  认领成功，产生提交：
  `e6a377d1dfb2871f337686fb46c38fd886c5d6f7`。

- 上述 required 门禁变绿。
- 另一个检查 `scripts/ci/check_work_item_claims.py` 读取 Git ref：

  `refs/heads/aid-claims/<AID>`

- 该检查上下文非 required。
- 同一 PR 上，该检查报告：

  `VIOLATION: UNCLAIMED_ID AID-2026-350 (14-ai-development/work-items/AID-2026-350/manifest.yaml): no refs/heads/aid-claims/AID-2026-350; claim the id before adding the record`

  `WORK ITEM ID CLAIM: VIOLATION (base=15fb2013... head=017f48c7... claim_refs=3 checked=0 violations=1 mode=changed)`

- 全仓共有 190 个工作项，`aid-claims/` 下只有 3 个 ref。
- 因此，同一认领语义存在两套互不相认的账本：required 的 YAML 账本可以认领成功，而非 required 的 Git ref 检查仍然报告未认领。

**已观察到的治理后果：**

同一工作项 ID 的认领权威分裂。一个 required 检查通过，并不保证另一套认领检查通过；后者可以持续报告违反认领要求。

**待 Owner 裁决的问题：**

工作项 ID 的唯一正式认领权威应当是哪一套账本？

**选项及后果：**

- **选项 A：** `refs/heads/work-item-claims` 上的 YAML 账本为唯一正式认领权威。

  后果：required 的 YAML 认领流程成为唯一正式认领依据；`aid-claims/<AID>` 不再独立构成认领成立条件，相关检查及其治理地位需要与该权威口径一致。

- **选项 B：** `refs/heads/aid-claims/<AID>` 为唯一正式认领权威。

  后果：Git ref 认领成为唯一正式认领依据；现有 YAML 账本及其 required 检查需要与这一权威口径协调，不能继续出现两个账本分别给出相反结论的情况。

- **选项 C：** 两套账本分别承担不同、明确划分的治理职责，不再把它们都解释为同一项认领成立条件。

  后果：必须明确两套账本的职责边界、写入顺序及各自检查失败的含义；不能将其中一套通过解释为另一套也已通过。

## §2. DEF-gates-23 —— Prompt-to-commit trace ratchet 只检查 PR 增量且非 required

**事实：**

- `Prompt-to-commit trace (ratchet)` 检查上下文非 required。
- PR #1640 引入 `AID-2026-350` 时，检查输出：

  `RATCHET NEW_FINDINGS:AID-2026-350:NO_TRACE`

- 当时 base 为 `15fb2013`，该 base 不包含 `AID-2026-350`。
- 合并后，对同一条命令再次运行，base 为 `9ff0221f1`，head 为 `b6196c47`。
- 合并后的输出为：

  `PRIMARY NO_TRACE=181 / TRACEABLE=15 / EXIT=0`

- 合并后没有出现 `RATCHET` 行。
- 原因是 base 已经包含 `AID-2026-350`，该项不再属于新增项，因而不再触发增量 ratchet。
- 当前输出仍报告 `PRIMARY NO_TRACE=181`，但原先针对新引入 `AID-2026-350` 的 `NEW_FINDINGS` 记录已经不再出现。

**已观察到的治理后果：**

一个新引入的 NO_TRACE 工作项可以在 PR 阶段被 ratchet 识别，但合并后因为进入 base 而退出增量检测窗口。历史债务仍存在，却不再以原来的新增违规形式出现在 ratchet 输出中。

由于该上下文非 required，增量检查也不构成合并阻断条件。

**待 Owner 裁决的问题：**

Prompt-to-commit trace 的 NO_TRACE 债务应采用哪一种持续可见性口径？

**选项及后果：**

- **选项 A：** 继续采用仅检查 PR 新增项的增量 ratchet。

  后果：新引入的 NO_TRACE 在首次引入时被识别；合并后不再作为新增违规重复报告。历史债务的持续可见性不由该 ratchet 保证。

- **选项 B：** 对尚未解决的历史 NO_TRACE 保持持续可见性，不因 base 前移而自动消失。

  后果：已经进入 base 的 NO_TRACE 仍能作为未解决债务被识别；需要明确债务的识别、解除及历史记录规则，以避免仅依赖增量窗口。

- **选项 C：** 同时保留新增违规检测和历史债务检测，分别报告两个维度。

  后果：新引入项与历史遗留项具有不同的报告语义；需要分别定义两种检测结果及其解除条件，不能把历史债务误报为本次新增。

## §3. DEF-gates-25 —— PR-GOVERNANCE-001 的保护强度声明与实际 protection payload 不符

**事实：**

- `14-ai-development/PR-GOVERNANCE-001.md` 写明：

  `strict: true`

  并陈述：

  `16 platform-required contexts (the governance declaration lists 17 contexts; Protection fingerprint is not yet platform-required)`

- 操作者实测：

  `GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection`

  返回：

  `strict: false`

- 同一实际 protection payload 中 required contexts 为 17 个。
- 当前声明块：

  `<!-- declared-check-contexts -->`

  包含 19 条，其中：
  - 17 个 required contexts；
  - `Protection fingerprint`；
  - `Work-item claim uniqueness`。

- 现有 `scripts/check_declared_check_contexts.py` 只比对 context 名称集合。
- 当前检查关系为：

  `required ⊆ declared ⊆ produced`

- 该检查不校验 `strict`，也不校验治理文档中的 required context 数量陈述。
- 因而，context 名称集合检查通过，不能证明 `strict` 或数量陈述准确。

**已观察到的治理后果：**

治理文档声称的保护强度与实际 API payload 不一致。阅读治理文档并据此判断分支保护强度的人，可能高估当前实际保护状态。

同时，现有声明门禁不能发现这一类差异。

**待 Owner 裁决的问题：**

`main` 分支的目标保护状态应以当前实测 protection payload 为准，还是应以治理文档所声明的保护强度为目标？

**选项及后果：**

- **选项 A：** 当前实测 protection payload 是治理状态的事实依据；治理文档应准确记录实际值。

  后果：文档中的 `strict`、required contexts 数量及声明数量应与实际 payload 分别一致；当前 `strict: false` 和 17 个 required contexts 是记录现状的依据，不代表 Owner 已批准该保护强度作为永久目标。

- **选项 B：** 治理文档所述保护强度代表预期目标；实际保护配置应按该目标协调。

  后果：需要明确目标 `strict` 值和 required contexts 数量，并通过正式授权调整实际 protection payload；不能仅修改文档来声称目标已经实现。

- **选项 C：** 明确区分当前实测状态与目标治理状态，分别记录。

  后果：文档同时保留实际值和目标值，二者之间的差异作为待完成事项记录；不能把目标值描述成已经生效的保护配置。

## §4. 裁决前冻结与文件效力

**裁决前冻结声明：**

DEF-gates-22、DEF-gates-23 和 DEF-gates-25 分别存在尚待 Owner 明确的治理口径或目标状态。

在 Owner 对 §1、§2、§3 分别作出明确裁决之前，涉及这些缺陷的治理实现和配置变更冻结。

该冻结包括但不限于：

- 不合并、替换或删除任一 claim 账本的权威地位。
- 不改变两套认领机制的正式语义或认领责任边界。
- 不改变 trace ratchet 的历史债务处理语义或 required 状态。
- 不以单纯清除历史输出的方式处理 NO_TRACE 债务。
- 不改变 `main` 的 branch protection 配置。
- 不通过仅修改文档数字来宣称保护强度已经达到某个目标。
- 不以只校验 context 名称集合的通过结果，推断 `strict` 或数量陈述已经得到验证。

上述冻结不妨碍事实核对、证据收集和裁决讨论。

**非规范声明：**

本文件是提交 Owner 的 Informative 裁决请求，不是规范、设计决议、实现契约或规范性解释文件。

本文中的事实基线为指定的 `main` 提交及操作者提供的实测记录。本文作者没有独立重新执行上述操作，不将操作者提供的测量描述为作者独立验证的结果。

本文列出的选项仅用于明确待裁决问题及各自后果，不表示任何选项已被采纳、批准或优先认可。

本文件不构成对现有规范、治理声明、工作项认领机制、CI 门禁或 branch protection 配置的修改、豁免、替代或补充。

本文件不授权任何实现变更。相关规范及既有治理约束的效力不因本文件的创建而改变。

## §5. Owner ruling disposition — 2026-11-30

The three questions above have been adjudicated. The controlling normative records are:

- `14-ai-development/adr/OWNER-RULING-GATES-22-23-25-AND-ADR10.md`
- `14-ai-development/adr/ADR-010-DUAL-AUTHORITY-WORK-ITEM-CLAIMS.md`

1. **DEF-gates-22:** adopt PR #1733 DUAL-AUTHORITY. `aid-claims/<AID>` is the sole create-only allocation authority (A); `work-item-claims.yaml` is a read-only projection and historical ledger (B). Preserve every `HISTORICAL_RESERVED` record. A-only is projection-incomplete; B-only/D-only remains reserved.
2. **DEF-gates-23:** retain the PR-delta ratchet, but do not represent it as a complete historical-debt inventory. Historical `NO_TRACE` remains visible in full audit output until explicitly resolved; base advancement is not resolution.
3. **DEF-gates-25:** distinguish measured protection state from target state. Do not claim an API setting is effective without exact payload readback. No branch-protection mutation is included in this change.

The original measurements and alternatives above remain preserved as historical evidence; they are not fresh measurements or unresolved decision choices. This disposition does not assert remote claim creation, B projection, branch-protection mutation, CI success, independent review, or acceptance.
