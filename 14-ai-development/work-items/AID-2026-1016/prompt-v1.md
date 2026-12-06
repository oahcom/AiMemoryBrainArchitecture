Executed prompt snapshot for PR #2861 (AID-2026-1016).
This file is a byte-identical concatenation of the three prompts dispatched, in send order.
Each section body below is exactly the text delivered to the implementing session; only the
section separators are added.

===== BEGIN SEND 1: p1-convergence.md =====
【P0 铁律 — 每次发给 ChatGPT 的提示词开头必须原样保留】
你当前会话已挂载 GitHub MCP、远程主机/VM 执行 MCP 以及会话编排 MCP（后两者具体工具命名空间因账号而异，请先自行检索你的工具列表 `ALL_TOOLS` 确认可用名称）。请直接使用这些工具读取精确仓库文件、Issue/PR/CI 状态并在远程节点实测验证，不要要求本地手工搬运大文件；如实测当前账号确实缺少活跃连接器，请如实报告，严禁猜测或自行交接。

---

# 任务：赛道 #1868-arch-04 —— 纯架构规范收敛（只动 `04-memory-compiler/**`）

你是本赛道唯一的规范正文作者与裁决方。本地编排器（Windows OpenCode）只做机械落盘与门禁执行，不撰写任何规范正文。

## 0. 冻结基线与车道

- 仓库 `oahcom/AiMemoryBrainArchitecture`，基线 `origin/main` = `40afc35eb83761aa0f64dac893198bb064542a49`
- 本地 worktree `D:\code\wt-arch-04-compiler`，分支 `docs/arch-04-compiler-convergence-1868`，HEAD = 上述 SHA，工作区干净
- **允许修改：`04-memory-compiler/**` 内的 Markdown。禁止：任何 Rust（`crates/**`、`Cargo.*`）、`00-governance/**`、`14-ai-development/**`、`scripts/**`、`.github/**`、`docs/**`**

## 1. 本地实测的边界（会影响你的方案，先读完再设计）

### 1.1 双语门禁的配对机制（读自 `scripts/check_bilingual_docs.py`）

- 规范根 `04-memory-compiler` 下的每个 `.md` 必须满足下列之一：
  - **镜像配对**：`docs/en/04-memory-compiler/X.md` 与 `docs/zh-CN/04-memory-compiler/X.md` 同时存在；
  - **并排配对**：同目录存在 `X.zh-CN.md`，且该文件至少含 1 个汉字。
- 改动时 `check_counterpart_requirement()`（`:1303-1363`）要求 **`source` 与全部 counterpart 同时在本次改动中**；`BILINGUAL-CATCH-UP` 仅对"恰好 1 个并排 counterpart"有效，对镜像配对无效。
- PR 正文必须含字面量 `BILINGUAL-MANIFEST: COMPLETE`（`:1399`），否则文档改动直接红。

**由此产生的硬事实**：`docs/**` 在禁改区，所以**镜像配对的文档在本车道内不可改**（改了源不更新镜像 = 门禁红；更新镜像 = 越界）。实测分类：

| 可改（并排配对，两侧都在车道内） | 不可改（镜像配对，counterpart 在 `docs/**`） |
|---|---|
| `decision-change-log` / `forget-fence-and-derived-registration` / `module-baseline-and-redlines` / `phase-1-event-store-contract` / 全部 `phase-3.6*`、`phase-3.7`、`phase-3.8*`（含 `-zh-CN.md` 变体） | `README.md`、`accepted-receipt-and-idempotency-contract.md`、`compiler-overview.md`、`compiler-state-and-producer-admission.md`、`extraction-and-normalization.md` |

### 1.2 元数据与内容哈希

`module-baseline-and-redlines.md:1-44` 这类文件带 YAML `document_metadata`，其中 `approval.approved_version.value` 是**内容哈希**（例：`90efc76004ff15af2edcea22f0ecd76c9168809cbfb4b5b01a1c2692badccd3f`）。`GOV-DOC-001 structural checks` 会校验元数据一致性。
**问题**：改正文必然改变内容哈希。你必须在方案里明确：是（a）不动 `approval` 块、只做追加式"归档/SUPERSEDED"标注（并说明为何不构成重新审批），还是（b）认为必须走 Owner 重审批 → 那么这些文件本轮**不改**，只出清单。不要假设重算哈希是可自决的。

### 1.3 现状规模（本地实测，`04-memory-compiler/*.md`）

`OPEN`/`BLOCKED` 出现次数（每文件）：

| 文件 | OPEN | BLOCKED |
|---|---|---|
| decision-change-log.md / .zh-CN.md | 54 / 55 | 19 / 18 |
| forget-fence-and-derived-registration.md / .zh-CN.md | 46 / 46 | 1 / 1 |
| accepted-receipt-and-idempotency-contract.md（不可改） | 23 | 1 |
| compiler-state-and-producer-admission.md（不可改） | 21 | 1 |
| compiler-overview.md（不可改） | 13 | 0 |
| module-baseline-and-redlines.md / .zh-CN.md | 11 / 11 | 1 / 1 |
| extraction-and-normalization.md（不可改） | 10 | 0 |
| README.md（不可改） | 12 | 0 |
| phase-3.6.2-jf10-cross-authority-recovery-protocol.md / .zh-CN.md | 7 / 7 | 3 / 3 |
| phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.md / .zh-CN.md | 4 / 4 | 0 |
| phase-3.8-e-publication-orchestration-retry-recovery-contract.md / .zh-CN.md | 3 / 3 | 0 |
| phase-3.6-bih-identity-consumer-acceptance.md / .zh-CN.md | 3 / 3 | 1 / 1 |
| phase-3.6-producer-publication-conformance.md / .zh-CN.md | 2 / 2 | 0 |
| phase-3.6.2-e-jf10-coc-bridge-producer-acceptance.md / .zh-CN.md | 2 / 2 | 1 / 1 |
| phase-3.6.4-e-prepared-participant-gid-producer-acceptance.md / .zh-CN.md | 1 / 1 | 0 |
| phase-3.7-e-local-lifecycle-...md / .zh-CN.md | 1 / 1 | 0 |
| 其余 phase-3.6.1/3.6.3/3.6.5/3.8.2/3.8.5/3.8.6 | 0 | 0–1 |

## 2. V3 冻结契约里与 compiler 直接相关的裁决（原文摘录，`13-engineering-decisions/architecture-freeze-v3-contract.md` 附录 D）

- **D.3 A 组（规则级冲突 1 条）**：`agent-integration -> memory-runtime`，`PERMITTED-BY-RULING`（与本模块无关，仅供上下文）
- **D.4 B 组（V3 要求、legacy 未登记，处置 `TO-BE-BASELINED-AS-IMPLEMENTED`）中属于 compiler 的**：
  - `memory-compiler -> memory-authorization`
  - `memory-compiler -> memory-store`
- **D.4 补充**：`memory-compiler -> memory-event-store` 在 legacy 只是 `declared_optional_edges`，而 V3 把它列为**必需**；编译器依赖变必需时按实现登记。
- **D.5 C 组（legacy 接受、V3 未列）中属于 compiler 的**：
  - `memory-compiler -> memory-storage`：处置 `OWNER-DECISION-REQUIRED`（V3 冻结决策三的 `memory-compiler` 依赖清单不含它）
  - `memory-compiler -> memory-event-store-sqlite`：双方一致要求移除，`DEP-ADAPTER-02` 禁止，保持现有 ratchet，无冲突
- 结论口径：**V3 依赖矩阵是唯一权威**；legacy 基线不得为过门禁而放宽。

## 3. 需要收敛的语义（`#1868` 与五个 fragment 的原文要求）

- `#637`：把 canonical commit digest 绑定到**精确的 staged derivative payload**。
- `#1122`：compiler 产出的 staged 值必须成为 canonical `Claim` / `MemoryVersion` 的构造输入，持久化内容不得与 compiler 的抽取/规范化结果分叉；发布证明必须认证"内容确实来自 staged 输出"。
- `#1123`：compiler admission/publication gate 必须**先于** canonical Memory 提交与 Context 交付；直接 `write_revision` 不得先于 compiler 准入。
- `#974`：`compile --store` 重跑必须给出确定语义（append / replay / refuse 三选一），且两个结局都不能是错的。
- `#1183`：恢复 Memory Compiler (E) 的规范支撑契约。
- `#2621`（本赛道的上位 Issue）：把已被 V3 冻结或历史淘汰的 `OPEN`/`BLOCKED` 条目**明确归档或标注 `SUPERSEDED`**，形成"当前有效规范 vs 历史归档"边界；重点清场 `04-memory-compiler`、`06-memory-context`、`07-agent-integration`。本车道只做 `04`。

## 4. 你要交付的东西（单围栏块，便于字节级提取）

```
## 收敛计划表
| 文件对（en/zh 或 .md/.zh-CN.md） | 要处置的条款（章节号或原文锚点） | 处置 | 依据（V3 行 / Issue） | 本轮是否执行 |
（处置词只用：ARCHIVE / SUPERSEDED / RESTATE-AS-CURRENT / OWNER-DECISION-REQUIRED / NO-CHANGE）

## 本轮补丁批次 1（≤3 个文件对，必须是并排配对、且你判定无需 Owner 重审批的）
对每个文件给出：
### FILE: <path>
```diff
<<<OLD
<逐字原文，含足够上下文保证唯一>
>>>NEW
<逐字替换文>
```
（中文侧同样给出，且语义必须与英文侧一致；不要只改一侧）

## 明确不做
（列出你判定必须 Owner 重审批 / 必须改 docs 镜像 / 属于别的模块的文件，及原因）

## 门禁预判
（这些改动会不会触发 check_document_management / GOV-DOC-001 的元数据或结构要求；如有风险，指明具体字段）
```

## 5. 硬约束

- 只输出 `04-memory-compiler/**` 内的改动；`docs/**` 的镜像一律不碰。
- 不得把 `OPEN` 批量替换成 `CLOSED` 之类机械改法；每条必须有依据。
- 不得改写既有 `approval` 块的内容哈希，除非你能证明该门禁允许；证明不了就选"不改该文件"。
- 中英两侧必须成对且语义一致；不许只改一侧后声称另一侧"稍后补"。
- 锚点必须逐字来自 `40afc35e` 的真实文件（用 GitHub MCP 读，不要凭记忆）。若你读到的内容与本文档描述不符，以你的实测为准并指出偏差。
- 无法验证的结论标 `UNVERIFIED`。

===== END SEND 1: p1-convergence.md =====

===== BEGIN SEND 2: p2-policy-remedy.md =====
【P0 铁律 — 每次发给 ChatGPT 的提示词开头必须原样保留】
你当前会话已挂载 GitHub MCP、远程主机/VM 执行 MCP 以及会话编排 MCP（后两者具体工具命名空间因账号而异，请先自行检索你的工具列表 `ALL_TOOLS` 确认可用名称）。请直接使用这些工具读取精确仓库文件、Issue/PR/CI 状态并在远程节点实测验证，不要要求本地手工搬运大文件；如实测当前账号确实缺少活跃连接器，请如实报告，严禁猜测或自行交接。

---

# 纠正：你的"0 补丁 / 必须 Owner 重审批"结论与仓库现行政策相反

你的 DM-10 读码是对的（`check_document_management.py:1509-1516` 确实要求改动后 `modification_status = Pending-Reapproval`、`approval_applicability = Not-Applicable-To-Current-Version`）。**但你把这个要求当成了"必须 Owner 重审批"，而政策原文说的恰恰是另一件事**：

## 实测的反证（`00-governance/architecture-document-management-policy.md`）

**Rule L1（:195）**：
> if content within `approval_scope` changes after `approved_version`, `modification_status` MUST become `Pending-Reapproval`, and `approval_applicability` MUST become `Not-Applicable-To-Current-Version`. The historical `Approved` record is preserved and MUST NOT be rewritten.

**Rule L3（:241）**：
> `Pending-Reapproval` MAY persist indefinitely. It is not a failure state, and nothing — no rule, no gate, no deadline — obliges a document to leave it.

**§4.3.1（:245）**：
> Approval applicability does not change a document's recorded content or its classification. For `normative_status: Normative`, content remains binding during `Pending-Reapproval`.

**变更记录 1.22（:511）**，直接否定"重算哈希"这条路：
> recomputing `approved_version` hashes would assert consent that cannot be verified.

**活先例**：`13-engineering-decisions/architecture-freeze-v3-contract.md:20` 当前本身就是 `modification_status: Pending-Reapproval`——V3 冻结契约自己在用这个状态运作。

## 因此合规路径是唯一的，而且不需要 Owner 先批准

1. 改正文（规范收敛）；
2. 同一次改动内把 `modification_status: Unchanged` 改为 `Pending-Reapproval`，`approval_applicability: Applicable-To-Current-Version` 改为 `Not-Applicable-To-Current-Version`；
3. `approved_version.value` **保持原值不动**（重算=伪造同意，被 1.22 明确禁止）；
4. 历史 `Approved` 记录保留不改写。

这不是"修改 Owner 批准记录"，这是 L1 强制的失效声明；也不是"需要重审批才能改"，L3 明确没人有义务让它离开该状态，规范在 `Pending-Reapproval` 期间对 Normative 文档仍然有约束力。

## 要求你重做本轮交付

在**上述合规模型**下，产出批次 1（≤3 个并排配对文件对），每条补丁必须包含：

1. 正文 OLD → NEW（逐字锚点，来自 `40afc35e` 实读）；
2. 元数据两行的 OLD → NEW（`modification_status`、`approval_applicability`）；
3. 中英两侧同步，语义一致；
4. 若你仍认为某文件不该动，必须给出比"Approved 即不可改"更强的理由（引用具体规则行），否则视为过度保守。

优先级建议（你可以改，但必须说明理由）：`module-baseline-and-redlines.md`（依赖矩阵要与 V3 §D.4/D.5 对齐：`memory-authorization`、`memory-store` 标为 V3 必需但未实现，`memory-storage` 标 `OWNER-DECISION-REQUIRED`，`memory-event-store` 说明 optional→必需）、`decision-change-log.md`（为 #637/#974/#1122/#1123 追加一条带日期的收敛条目，指明"Issue CLOSED ≠ 验收已满足"）、`phase-3.8-e-publication-orchestration-retry-recovery-contract.md`。

输出格式仍是单围栏块：

```
## 合规性确认
（一句话：你接受 L1/L3 模型，或给出逐条反驳）

## 批次 1
### FILE: <path>
```diff
<<<OLD ... >>>NEW
```
（每个文件对一组，中英都写；元数据行必须出现在 OLD/NEW 中）

## 未纳入本批的文件与理由
（只允许引用规则行号级理由）
```

===== END SEND 2: p2-policy-remedy.md =====

===== BEGIN SEND 3: p3-workitem.md =====
【P0 强制提醒（原样保留）】
请先检查 ALL_TOOLS，直接调用你已挂载的 GitHub MCP、远程节点/VM MCP（RMC / Node MCP）以及会话编排 MCP（SO MCP，具体前缀视当前账号而定）查看仓库、PR、CI、diff 与文件，禁止退化为无工具文本接力，禁止 OpenCode 自行编写规范文档或业务代码。

---

# 解锁：PR #2861 的 Session Evidence 由你补，且必须先过六问门禁

## 事实更新（已实测）

1. 车道例外已获授权：允许为 PR #2861 **单独**创建 `14-ai-development/work-items/AID-*/` 的会话证据清单；仍严禁改治理规则、脚本、`.github/**`、`crates/**`、`benchmarks/**`。
2. PR #2861 当前 `head_sha = d0ed228c88bdbddec2bdf4aa81a2bb919c83a088`，`mergeable = MERGEABLE`。
3. 已绿必需检查：`rust-workspace-test`、`BMCP conformance suite (hard gate)`、`crate-layering`、`rt-gates`、`GOV-DOC-001 structural checks`（本地等价 PASS）、`Test reachability`（canary 除外）。仅 `Session Evidence` 红。
4. 我本地复现了该校验器（`python -m scripts.governance.session_evidence.validate`，`AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC=2026-12-01T00:00:00Z`），真实报错链为：
   - `PR description: Work Item ID NONE is only valid when AI-assisted work is NO with N/A references; a pull request that declares AI-assisted work YES must name a work item, because its session evidence entry is validated against that work item's manifest`
5. 冻结 `head_sha` 不会因 PR body 或 `14-ai-development/**` 新文件自动改变——**任何新增提交都会改变 head，两轮审查必须在新 head 冻结后再跑**。

## 校验器硬性要求（我已读码，逐字给出，直接照着写，不要凭记忆）

**PR body 必填字段**（`_extract_field` 会**屏蔽反引号包裹的整值**，所以值不要整体加反引号）：
```
- Work Item ID: AID-2026-1016
- Related issue(s): #1868
- AI-assisted work: YES
- Session evidence reference(s): 14-ai-development/work-items/AID-2026-1016/session-evidence.md
```
Per-Issue 表一行：`| #1868 | LEGACY_UNDECLARED | N/A |`（#1868 是政策生效前的历史 Issue 且正文无声明；不要给它写 YES）。

**manifest.yaml**（`14-ai-development/work-items/AID-2026-1016/manifest.yaml`）`session_evidence` 条目必填键，缺一即红：
```yaml
session_evidence:
  - role: implementation_authoring
    issue_refs: []            # 允许为空（OD-A3：证据可只挂 PR 作用域）
    implementing_ai_session: "6b150ea2-9f84-83ee-8af6-4c45ceac088e"
    executed_prompt_snapshot_file: "14-ai-development/work-items/AID-2026-1016/prompt-v1.md"
    executed_prompt_sha256: "__PROMPT_SHA256__"
    executed_prompt_bytes: __PROMPT_BYTES__
    executed_prompt_provenance: VERIFIED
    session_reference_status: RECORDED
    session_evidence_ref: "14-ai-development/work-items/AID-2026-1016/session-evidence.md"
```
`__PROMPT_SHA256__` / `__PROMPT_BYTES__` 是**占位符**，由本地编排器在把真实 prompt 快照落盘后机械填入；你不要猜数字，也不要写 `0000…`。

**session-evidence.md** 必须有这些标题，且 `Actual AI input` 与 `AI-visible output` 两段非空：
```
## Session role / use case
## Actual AI input
## AI-visible output
（可再加：## Coordinator verification / ## Not verified）
```

## 六问门禁（必须先答，答完才算交付）

在给出文件前，逐条实证回答，不许空话：

1. **解决了什么问题**：`Session Evidence` 红的根因是什么（要指到校验器规则，不是"缺文件"）。
2. **解决率是多少**：这条路径能覆盖 PR #2861 的哪几项终态条件，哪些仍不在覆盖内（给比例与口径）。
3. **实战与测试有没有进行**：你实际执行/读到了什么（列出你通过 MCP 读到的 PR、check run 或文件）。
4. **引入了多少复杂度**：新增几个文件、几行、几个必填字段；是否引入新规则或新门禁。
5. **复杂度如何解决，有没有可能有隐藏 bug**：列出至少 2 个真实风险（例如：新 `AID` 需要 claim ref `refs/heads/aid-claims/<AID>`，否则 `Work item ID claim` 变红；manifest schema 有额外必填键；prompt 快照 sha 与实际字节不一致会触发 `check_11_prompt_snapshot_hashes`），并给出规避。
6. **是否所有新增逻辑都针对根因**：逐条说明每个文件/字段是否只服务于该根因，有没有夹带。

如果 1–6 有任何一项答"有隐患"，先给「复杂度降解与潜在 bug 踏平」方案，再给文件。

## 交付物（单围栏块）

```
## 六问自检
1..6 逐条

## 复杂度降解
（若需要；不需要则写 NONE）

## FILE: 14-ai-development/work-items/AID-2026-1016/manifest.yaml
<完整文件正文，YAML>

## FILE: 14-ai-development/work-items/AID-2026-1016/session-evidence.md
<完整文件正文，Markdown，含四个必需/建议标题>

## PR BODY 增量
（只给需要替换的那几行，标明替换哪一行；其余正文我不要你重写）
```

## 边界

- 不要动 `04-memory-compiler/**`（已冻结在该 head 上，改动会改变 head，重新触发全部 CI 与两轮审查）。
- 不要动任何脚本、workflow、治理规则、Rust。
- `work_item_id` 用 `AID-2026-1016`（我已确认 `refs/heads/aid-claims/AID-2026-1016` 与目录均不存在）。
- `class` 建议 `DOCS`（若无该枚举值，用仓库现有最接近的分类并在答案里说明依据），`risk` 必须给真实等级与理由。
- manifest 里不要声称任何实现已经完成；本轮是文档收敛。

===== END SEND 3: p3-workitem.md =====
