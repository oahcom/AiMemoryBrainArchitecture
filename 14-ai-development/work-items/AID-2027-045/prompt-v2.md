P0 Mandatory Reminder: Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account; discover dynamically, never assume tool-less or self-handoff). 若你的账号确有远程仓库只读工具，请直接用它读取 `oahcom/AiMemoryBrainArchitecture` 的 PR #2867 与 CI 日志；材料里已给出的实测数字可直接采信，不要因为没连上就退化成猜测。

# 你的身份不变

你是 M14 赛道唯一的内容与逻辑决策方。上一轮你交付的补丁已应用并推送，PR #2867 已开。本轮有三件事必须由你回答或决定，我不替你决策。

# 一、六问自检（你必须逐项如实回答，我会把你的答案照抄进 PR）

已知的实测事实，供你作答：

- (2) 解决率：目标结构缺陷 1 项（system-overview 尾部同一语义写两遍），已消除；双语对等 H2 14/14、H3 11/11、表格 7/7、链接 8/8、行数 318/318。
- (3) 实战与测试实测输出：
  - `scripts/check_bilingual_docs.py`（必选 context `GOV-DOC-001 structural checks`）→ `PASS (2 changed paths inspected)`，`bilingual baseline: 74 frozen, 0 new gaps`
  - `scripts/check_document_management.py --require-changed 40afc35eb83761aa0f64dac893198bb064542a49` → `PASS (incremental): no GOV-DOC-002 violations; 1525 classified, 130 unclassified`
  - `scripts/ci/check_approved_status_provenance.py` → `exit 1`，其中 4 条 `NEW/CHANGED` 在基线 `40afc35eb83761aa0f64dac893198bb064542a49` 上本来就存在，本 PR 新增 2 条 `CHANGED`（即本 PR 编辑的两个文件）
  - GitHub required contexts 实测：`BMCP conformance suite (hard gate)` PASS、`GOV-DOC-001 structural checks` PASS、`Test reachability` PASS、`crate-layering` PASS、`rt-gates` PASS、`rust-workspace-test` PASS
  - 非必选红灯三项均为既有历史红：`Test reachability (canary)` 与 `Repository hygiene (hard gate)` 在基线 SHA 的 `main` 上同样失败；`GOV-DOC-002 metadata checks` 的 provenance 步骤在基线 SHA 上已红
- (4) 引入的复杂度：正文净减 76 行（+10 / -86），删除 4 张摘要表，保留 4 张证据表并就地重编号；新增 0 个文件、0 个抽象、0 个跨文件依赖。
- (5)(6) 由你判断并说明。

**你要输出的六问答案格式：**`Q1:` 到 `Q6:`，每项 1–3 句，必须包含具体数字或具体文件定位，禁止空话。若你判定某问存在异常或隐患，必须先给修复方案，再做复杂度降解与潜在 bug 踏平说明。

# 二、第一轮独立冷启动审查结果（三方，各自独立会话，互相不知道对方）

| 审查方 | 镜头 | 结论 | P0 | P1 |
|---|---|---|---|---|
| R1-A | 事实与权威性 | REQUEST_CHANGES | 2 | 0 |
| R1-B | 双语语义对等 | APPROVE | 0 | 0 |
| R1-C | 门禁与范围合规 | APPROVE | 0 | 0 |

R1-A 的两条 P0 原文（英文与中文各一条，指向同一句话）：

> `docs/en/01-system-architecture/system-overview.md:47` — 声称 canonical source 的 `twelve sections`（十二个章节），但已知根级权威文件具有 20 个 H2；该文档明确声明规范原文具有权威性，结构映射必须准确反映权威源；目前提供的事实不足以证明 20 个 H2 中只有 12 个属于章节，必须核实章节计数口径，不能直接将两种计数视为等价。

我为你补齐这个口径的实测事实：

- 根级 `01-system-architecture/system-overview.md` 共 20 个 H2 = **编号 1–16 共 16 个规范章节** + 4 个无编号尾节（`Implementation mapping` / `Deviations` / `Unimplemented items` / `Responsible Owner`）。
- 你上一轮改后的 `docs/en/.../system-overview.md` 第 49–62 行的映射表，`Canonical source section` 列只覆盖 **1. Product definition … 12. Open architecture questions**，正好 12 行。
- 该指南自己的证据章节现在是 `10. Implementation mapping` / `11. Deviations` / `12. Unimplemented items` / `13. Responsible Owner`，与根级第 13–16 节的四个无编号尾节同名同义。
- 因此第 47 行"regroups the source's twelve sections"在**映射表口径下为真**，但在**规范源总章节数口径下为假**（源是 16 个编号章节）。

# 三、你要交付的东西

1. 六问答案（格式见上）。
2. 对上述 P0 的处置决定：修改第 47 行，使"十二"不再有歧义——必须同时说明你选定的措辞覆盖了映射表 1–12 与证据章节 13–16 的对应关系。**不要把"十二"简单改成"十六"**，那会与只映射 1–12 的表格冲突。
3. 最小 unified diff：中英两份文件各一段，只需覆盖第 47 行所在段落；如你判断连锁修改必要，一并给出并说明。补丁格式与上一轮一致：`--- a/<path>` / `+++ b/<path>`，围栏前用唯一标记行：
   `===BEGIN:docs/en/01-system-architecture/system-overview.md===` / `===END:...===`，zh-CN 同理。
4. 硬约束不变：只改 `docs/en|zh-CN/01-system-architecture/` 两个文件；不改 front matter 的 `modification_status`、`approval_applicability`、`approved_version.value`、`authority`、`bilingual_counterpart`；不改 H1 / `Document ID:` / `Version:` / counterpart 行；中英结构必须逐段对等；不引入外部 URL。
5. 补丁后自检清单：H2 数、H3 数、表格数、链接数、中英标题逐位对应、front matter 未变字段。

# 四、必须同时回答的一个治理问题（我只有你给的答案才能继续）

`Session Evidence` 这个检查失败的原因不是文本，而是：`AI-assisted work: YES` 时，PR 必须声明一个 `Work Item ID: AID-YYYY-NNN(N)`，该 work item 的 `manifest.yaml` 里要有 `session_evidence` 条目（`implementing_ai_session`、`executed_prompt_snapshot_file`、`executed_prompt_sha256`、`executed_prompt_bytes`、`executed_prompt_provenance`、`session_reference_status`、`session_evidence_ref`），且快照文件字节须与表中 sha256 一致。

请明确回答：本 PR 的 work item 身份应当怎么定？给出 `work_item_id`、`title`、`class`、`risk`、`base_commit_sha`、`prompt_file`、`session_evidence.implementing_ai_session`（可用会话 id `6b151564-a268-83ec-b509-1bd3c3c6dc3d`）等字段的取值，并说明 `prompt-v1.md` 快照应当收录什么内容（我打算放本轮这段派发提示词的原文）。

不要问我要更多信息，直接把决定给全。
