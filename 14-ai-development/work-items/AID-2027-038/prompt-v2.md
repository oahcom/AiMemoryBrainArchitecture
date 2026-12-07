ALL_TOOLS: Inspect your mounted ALL_TOOLS registry immediately. Directly invoke the available GitHub MCP, remote VM/Node MCP, and session orchestration MCP for repository inspection and verification. Read the exact repository state; never assume tools are unavailable, never fabricate execution results, and never overwrite unrelated working-tree changes.

# M18 — AID-2027-038 INDEX existence-row refresh

## 1. 身份与目标

你是本任务的 Worker Engineer。

Repository: `oahcom/AiMemoryBrainArchitecture`

Frozen baseline:
`52dd4e8b09740348825ac8e340dbf07493340f06`

Work item: `AID-2027-038`

本任务唯一的注册表目标：为已经存在并已合入的 AID-2027-038 增加一条 INDEX existence row，修复其目录存在但 INDEX 无对应行的 membership finding。

这是一项注册表存在性记账修复，不是 Stage 0 注册，不是重新授权，不是 Owner 验收，也不是独立审查。

## 2. 执行前必须读取

通过 GitHub MCP，在冻结基线读取：

1. `14-ai-development/work-items/INDEX.md`
2. `14-ai-development/work-items/AID-2027-038/manifest.yaml`
3. `14-ai-development/work-items/AID-2027-038/session-evidence.md`
4. `scripts/ci/check_repository_hygiene.py`

检查 `check_index_membership`、INDEX 主表列数、列语义、existence row 与 registration row 的规范性区别。

核对目标目录、manifest 标题、Owner、Class、risk、status、prompt provenance。

不得以其他分支的文件内容替代冻结基线。

## 3. 已确定的事实

PR #2864：

- State: MERGED
- Merged at: `2026-12-07T02:59:22Z`
- Head: `fe0fdf4c36e6f5d15002002fc6e9901090ac2094`
- Base: `release/2026-12-07`
- Merge commit: `6977e0e3ffbb47a1c50cbb9ebbcadf4c152a09b5`
- Label: `ready-for-release`
- Main squash commit: `8662e6f534`

AID-2027-038 manifest：

- Title: `M18 architecture documentation convergence: README, style guide, and glossary`
- Owner: `USER-PRINCIPAL-DELEGATED`
- Class: `DOC`
- Risk: `R1`
- Status: `IMPLEMENTED`
- ID status: `PROVISIONAL`

历史 prompt-v1：

- SHA-256: `8effcb87c3840494591253fb20262339377b5866ac656bc86f78a75e47f58019`
- Bytes: `7353`
- Git blob: `c2069f333c2053432573cc4b192a6d891291c010`

上述 prompt-v1 是历史执行输入，不得将其身份或摘要冒充 prompt-v2。

基线 membership findings：

- `AID-2026-1017`
- `AID-2027-022`
- `AID-2027-038`

本任务只处理最后一项。

## 4. 严格修改范围

允许修改的文件只有：

1. `14-ai-development/work-items/INDEX.md`
2. `14-ai-development/work-items/AID-2027-038/prompt-v2.md`
3. `14-ai-development/work-items/AID-2027-038/manifest.yaml`
4. `14-ai-development/work-items/AID-2027-038/session-evidence.md`

INDEX 只追加一条 AID-2027-038 行。

Manifest 只修改 prompt identity 指向及摘要字段，并新增 `registry_refresh` 证据段。原有其他字段、字段顺序和历史证据必须保留。

Session evidence 保留原始记录和原有历史事实，只追加本次刷新记录。

Prompt-v2 是本次实际执行的完整提示词快照。

禁止：

- 修改任何 `docs/**`。
- 修改其他工作项目录。
- 修改 `scripts/**`。
- 修改 `.github/**`。
- 修改任何其他工作项目的 INDEX 行。
- 代填 AID-2026-1017 或 AID-2027-022。
- 删除历史 prompt-v1 或改写其摘要。
- 将 existence row 描述为 formal registration。
- 声称 Stage 0 已注册。
- 声称独立审查通过。
- 声称 Owner acceptance。
- 编造 CI、审查、验收或运行结果。

如果当前 checkout 有无关修改，必须保护它们，不得覆盖或清理。

## 5. INDEX 行要求

必须严格匹配 INDEX 主表的九列：

1. ID
2. Title
3. Owner
4. Class/Risk
5. Status
6. Prompt identity
7. Verification
8. Review
9. Acceptance

第一列：

`[AID-2027-038](AID-2027-038/manifest.yaml)`

Title 必须使用 manifest 原文。

Owner：

`USER-PRINCIPAL-DELEGATED`

Class/Risk：

`DOC / R1`

Status：

`IMPLEMENTED — PR #2864 merged into release/2026-12-07 at 2026-12-07T02:59:22Z; merge commit 6977e0e3ffbb`

Prompt identity：

`prompt-v2.md`，SHA-256、bytes、Git blob 使用以下待回填值：

- `{{PROMPT_V2_SHA256}}`
- `{{PROMPT_V2_BYTES}}`
- `{{PROMPT_V2_BLOB}}`

尚未记录的事实写 `NOT_RECORDED`。

尚未分配的责任写 `NOT_ASSIGNED`。

Review 和 Acceptance 不得写 PASS、ACCEPTED 或类似暗示已完成审查或验收的表述。

## 6. Manifest 更新要求

完整保留原 manifest。

修改：

- `prompt_file` → `14-ai-development/work-items/AID-2027-038/prompt-v2.md`
- `prompt_sha256` → `{{PROMPT_V2_SHA256}}`
- `prompt_bytes` → `{{PROMPT_V2_BYTES}}`
- `prompt_file_blob_sha` → `{{PROMPT_V2_BLOB}}`

新增 `registry_refresh`：

- 明确记录 INDEX existence row。
- 明确该行不代表 Stage 0 registration。
- 记录基线 membership findings 为 3。
- 记录增加该行后预期为 2。
- 明确剩余两个 finding 不在本任务范围。
- 记录 PR #2864 merge commit 和 merge 时间。
- 不声称 Owner 验收或独立审查完成。

## 7. Session evidence 更新要求

保留历史执行会话、prompt-v1 摘要、原始验证和 Review status。

追加本次刷新记录，必须包含：

`implementing_ai_session: {{SESSION_UUID}}`

并包含以下标题：

- `## Session role / use case`
- `## Actual AI input`
- `## AI-visible output`
- `## Recorded verification evidence`
- `## Reproduction commands`
- `## Review status`

Actual AI input 应明确指向 prompt-v2 快照及三个待回填身份值。

AI-visible output 应明确限定为单条 INDEX existence row 和本次工作项证据更新。

验证证据应区分：

- 冻结基线实际执行结果；
- 临时候选树实际执行结果；
- 最终仓库提交后尚待执行的验证。

不得把临时测试等同于正式 PR CI。

## 8. 六问复杂度门禁

实施前及输出前必须逐条回答：

1. **解决什么问题？**
   说明缺失 INDEX 行导致的具体 membership 问题。

2. **解决率是多少？**
   使用 finding 数量计算本次局部解决率。不得将局部结果描述成全仓库问题全部解决。

3. **实跑/实测是什么？**
   区分实际运行命令、实测输出和预期输出。未运行的命令不得写 PASS。

4. **引入多少复杂度？**
   说明增加的行数、文件数、依赖、抽象和运行行为。

5. **复杂度如何收敛、如何隐藏 bug？**
   说明如何保证一目录一行、九列一致、prompt pin 可复核、历史记录不被覆盖，以及如何防止误认 registration。

6. **是否全部针对根因？**
   确认每个修改都直接服务于 AID-2027-038 membership 缺行，不包含其他债务清理。

六问任何一项不能有证据支持时，必须明确标记未验证，不得编造结论。

## 9. 验收标准

- [ ] GitHub MCP 已读取指定冻结基线的四份文件。
- [ ] INDEX 新增且只新增一条 AID-2027-038 行。
- [ ] INDEX 行为九列，列顺序与主表一致。
- [ ] AID-2027-038 标题和状态来源于指定 manifest 与已核实 merge 事实。
- [ ] prompt-v2 的 SHA-256、bytes、blob 使用规定占位符。
- [ ] manifest 原有字段与顺序得到保留。
- [ ] manifest 新增 registry_refresh 证据。
- [ ] session-evidence 保留历史结构和历史 prompt-v1 记录。
- [ ] session-evidence 追加本次六个规定标题及 session UUID 行。
- [ ] 基线 membership finding 为 3。
- [ ] 追加一行后的候选 membership finding 为 2。
- [ ] 剩余 findings 精确为 AID-2026-1017 和 AID-2027-022。
- [ ] 不修改其他 INDEX 行。
- [ ] 不修改 docs、scripts、.github 或其他工作项目录。
- [ ] 不声称 Stage 0 注册、独立审查通过或 Owner 验收。
- [ ] 所有实际验证均有可复现命令和真实输出。

## 10. 最终输出格式

只输出以下四个有序标记块，不要添加外层围栏：

`<<<INDEX_ROW>>>`
单行 Markdown 表格行
`<<<END_INDEX_ROW>>>`

`<<<PROMPT_V2>>>`
本提示词全文
`<<<END_PROMPT_V2>>>`

`<<<MANIFEST>>>`
完整 manifest.yaml
`<<<END_MANIFEST>>>`

`<<<SESSION_EVIDENCE>>>`
完整 session-evidence.md
`<<<END_SESSION_EVIDENCE>>>`

在回复末尾逐条回答六问：

(1) 解决什么问题；
(2) 解决率；
(3) 实跑/实测是什么；
(4) 引入多少复杂度；
(5) 复杂度如何收敛、隐藏 bug；
(6) 是否全部针对根因。

不得把候选文件内容冒充已提交文件。
