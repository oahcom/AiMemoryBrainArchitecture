【P0 工具发现提醒（ALL_TOOLS / 实时 MCP 优先）】
请先检查工具注册表 ALL_TOOLS，优先直接调用已挂载的 GitHub MCP、远程 VM/Node 执行 MCP（RMC：oachom-local / vm-43-ubuntu）与 session orchestration MCP（so-mcp）获取 oahcom/AiMemoryBrainArchitecture PR #2850 的实时正文、`05-memory-runtime` 文档源码与审查记录；以真实工具输出为唯一事实来源，禁止假设无工具，禁止编造实测结果。

## 1. 你的角色

你是本任务唯一逻辑主导者：根因判定与**正文文字**全部由你产出。我是机械执行层（落盘、提交、push、跑命令），不改写你的文字。

## 2. 本轮触发事件

L0 第 17 轮旁听在 PR #2850 抓出一处**真实文档内部矛盾**：`§1.2` 审批表述自相矛盾。要求在冻结 HEAD 前一次性消除（中英双语同步），然后重置复审连胜计数、重新做两轮独立冷启动复审。

## 3. 我已经改过的地方（已落盘，未提交）

两个文件的 frontmatter：

```diff
-      decision_status: "Approved"
+      decision_status: "Under-Review"
```

其余字段（`approver: "USER-PRINCIPAL-DELEGATED"`、`decision_date: "2026-12-02"`、`approved_version{scheme: content-hash, value: da8512553f03a2cfff9cd5b6e44016b8a4f1ec69890978271c9ddf9527b8cd07 / 993be1c1a7c0bd8845de18bcb23b1279d592c214fac42644d4f42322a82d0fdf}`、`approval_applicability: "Not-Applicable-To-Current-Version"`、`modification_status: "Pending-Reapproval"`）原样保留。

本地复验（真实输出）：`check_approved_status_provenance.py --baseline-base 40afc35…` 由 6 条 finding 降到 4 条（剩下的 4 条是 `13-engineering-decisions/*` 与 `01-system-architecture/governance/TYPE_OWNERSHIP.*`，base/head 字节相同，属主干既有红）；`check_document_management.py --require-changed 40afc35…` exit 0；`check_bilingual_docs.py`（带 PR_BODY/BASE_SHA/HEAD_SHA）exit 0；`check_line_endings.py` exit 0；`git diff --check` exit 0。

## 4. 矛盾原文（逐字，行号为当前工作树文件行号）

### 4.1 英文 `05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md`

L57:
```
The current metadata of the core specifications records Approved / Canonical / Normative status, with evidence verification still Unverified. The Phase 3.8.1-R amendment records Approved (Design Only) / Non-Canonical / Normative status, with implementation and closure evidence still Unverified.
```

L70（§1.2 首段）:
```
This amendment is **Approved (Design Only) / Unverified / Non-Canonical** (Owner F/R 2026-12-02; §1.3 closure conditions & implementation remain pending/Unverified). Its normative status describes the requirements this amendment proposes for runtime behavior; it does not make this document a canonical authority over BMCP or D-owned state.
```

L79（§1.2 末段）:
```
No Owner approver or approval date is supplied. No implementation verification is supplied. This document MUST NOT be described as approved, certified, verified, implemented, or accepted by an Owner.
```

L581（变更记录行）:
```
| 2026-12-01 | BMCP 1.2.17 | Initial Phase 3.8.1-R runtime-side amendment defining F's normative consumption and enforcement of D-authoritative `ForgetFenceGeneration` and `forgetFenceCurrentnessProof` across activation, retrieval, scheduling, Working Set, and cache paths. Approved (Design Only, Owner F/R 2026-12-02); Unverified; Non-Canonical; §1.3 closure conditions and implementation remain unverified. |
```

### 4.2 中文 `…-convergence.zh-CN.md`

L57:
```
核心设计规范的当前元数据记录为 Approved / Canonical / Normative，但证据验证仍为 Unverified。Phase 3.8.1-R 修订记录为 Approved（仅设计阶段）/ Non-Canonical / Normative，其实现和闭合证据仍为 Unverified。
```

L70（§1.2 首段）:
```
本修订的状态为 **Approved (Design Only) / Unverified / Non-Canonical**（Owner F/R 2026-12-02 设计阶段批准；§1.3 闭合条件与实现仍待完成/Unverified）。其规范性状态描述的是本修订针对运行时行为提出的要求；这并不使本文件成为凌驾于 BMCP 或 D 所拥有状态之上的规范权威。
```

L79（§1.2 末段）:
```
未提供 Owner 审批人或批准日期。未提供实现验证。本文件 MUST NOT 被描述为已获 Owner 批准、已认证、已验证、已实现或已被 Owner 接受。
```

L557（§"本修订不主张"清单第 2 项，中文独有位置）:
```
2. **本修订已获得 Owner 批准。** 本修订不声称已获得 Owner D、Owner F、Owner H 或任何其他 Owner 的批准；未提供审批人或批准日期。
```

L583（变更记录行）:
```
| 2026-12-01 | BMCP 1.2.17 | 初始 Phase 3.8.1-R 运行时侧修订，定义 F 在激活、检索、调度、Working Set 和缓存路径中，对 D 权威 `ForgetFenceGeneration` 和 `forgetFenceCurrentnessProof` 的规范性消费与强制执行。Approved（仅设计阶段，Owner F/R 2026-12-02）；Unverified；Non-Canonical；§1.3 闭合条件与实现验证仍未完成。 |
```

### 4.3 矛盾点（我的观察，供你核验，不代替你的判定）

- L70 声明 "Approved (Design Only)" 且带 Owner 与日期；L79 同时声明 "No Owner approver or approval date is supplied" 且 "MUST NOT be described as approved"。同一节内直接互斥。
- L57 与 L581 仍以 "Approved (Design Only)" 描述当前修订，与 frontmatter 新的 `decision_status: "Under-Review"` 不一致。
- 中文 L557 第 2 项说"未提供审批人或批准日期"，与中文 L70 的"Owner F/R 2026-12-02 设计阶段批准"互斥。

## 5. 你必须产出（逐条，不得省略）

1. **矛盾判定**：这是否构成真实内部矛盾？列出全部互斥句对（可补充我未列出的）。
2. **精确替换文本**：对上面每一处（EN L57 / L70 / L79 / L581；ZH L57 / L70 / L79 / L557 / L583）给出 `原文 → 新文` 的完整可落盘文本块。要求：
   - 中英双语**语义等价**，句数/结构尽量对齐；
   - 与 `decision_status: "Under-Review"` 一致：当前版本处于复审中，2026-12-02 设计阶段批准属于**上一版本（`approved_version` 哈希所指内容）的历史记录**，不适用于当前正文；
   - 不得新增任何"已获批准/已验证/已实现"的表述；不得删除 `MUST NOT be described as approved…` 这类限制句（可改写但不能弱化）；
   - 保留 `§1.3` 引用、保留 normative keyword 段不动；
   - 不得改动 L70/L79 之外的 normative 段落。
3. **是否需要连带修改**：`§1.1` L57、变更记录 L581/L583 是否必须一起改（给出结论与理由）；若你认为还需改其它行（例如 §"本修订不主张"清单其他项），一并给出原文与新文。
4. **一致性自检清单**：改完后如何用命令/文本比对证明"EN 与 ZH 无残留 Approved（Design Only）表述、frontmatter 与正文一致"。给出可执行命令与期望输出（PowerShell 形态，可用 `Select-String`）。
5. **提交信息**：给出单一 commit message（英文，符合仓库 `docs(runtime): …` 风格）。
6. **六问自检**：逐条回答（解决了什么问题 / 解决率 / 实战与测试（含真实退出码占位）/ 引入复杂度 / 复杂度如何降解与隐藏 bug（元数据漂移、双语不一致、链接断裂、Session Evidence 校验失败）/ 是否全部针对根因）。
7. **下一轮自包含提示词**：代码块形式，供我原样投递下一轮（含本轮结论、已执行命令与退出码占位、下一步动作）。

## 6. 边界与纪律

- 允许改：`05-memory-runtime/**`；本 PR 专属 `14-ai-development/work-items/AID-2027-051/**`（已按 Owner 指令认领，含 `manifest.yaml`、`prompt-v1.md`、`session-evidence.md`，`INDEX.md` 由生成器刷新）。
- 禁止改：`scripts/**`、`.github/**`、`crates/**`、其他 WorkItem、任何测试脚本。
- 不得声称执行过未执行的命令；不确定标 `UNVERIFIED`。
- 简体中文回答；代码/路径/日志保持原文。
