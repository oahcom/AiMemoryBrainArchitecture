P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account; discover dynamically, never assume tool-less or self-handoff).

# 现状（PR #2883 已开，head `6fef66dddf9710531588a01072a3d21f097b8a37`）

CI 结果（实跑）：
- 6 项必需检查**全部 SUCCESS**：`rust-workspace-test`、`BMCP conformance suite (hard gate)`、`GOV-DOC-001 structural checks`、`rt-gates`、`crate-layering`、`Test reachability`。
- `Session Evidence` = **FAILURE**，失败步骤 7 `Validate session evidence`。
- 另有 3 条非必需红：`GOV-DOC-002 metadata checks`（step 10 steward census）、`Repository hygiene (hard gate)`、`Test reachability (canary)`（step 5 self-test）——都在 main 既有红名单里，与本次 diff 无关。

`Session Evidence` 日志原文（关键行）：
```
MISSING: PR description: missing Related issue(s)
Required PR fields:
- Related issue(s)
- AI-assisted work
- Session evidence reference(s)
Required per-Issue mapping table:
| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |
| #NNN | YES or NO | path, or N/A |
Exactly one row is required for each Related Issue.
```
校验器源码位置：`scripts/governance/session_evidence/validate.py`（`FIELD_ALIASES`、`PR_FIELD_GUIDANCE`、`PR_MAPPING_TABLE_GUIDANCE`、`_extract_field`）。请用 GitHub MCP 直接读该文件确认精确语法，不要只按上面摘录猜。

# 本轮要你交付（一次给全）

1. **重写 PR 正文**（英文，纯 Markdown，可直接 `--body-file` 落盘），必须：
   - 保留现有 Summary / Changed files / Convergence conclusions / Approval provenance / Scope exclusions 五节；
   - 新增合规字段：`## Related issue(s)`、`## AI-assisted work`、`## Session evidence reference(s)`，以及每个 Related Issue 一行映射表；
   - 保留独立一行 `BILINGUAL-MANIFEST: COMPLETE`；
   - 字段取值必须来自仓库中**真实存在**的 Issue 与**真实存在**的证据文件路径（先用 GitHub MCP 核实存在，再写）。如果某个值仓库里不存在，**不要编造**，直接说明缺什么、该由谁提供。
2. **如果 `Session evidence reference(s)` 需要一个本 PR 专属的证据文件**（例如 `14-ai-development/work-items/AID-*/` 下的清单），请给出该文件的完整内容与路径；本赛道已获授权修改 `14-ai-development/work-items/AID-*/`。若需要新建 AID 目录，说明命名依据（必须符合仓库既有 AID 规则，不得抢号）。
3. 说明你选择该 Issue 的依据（为什么是它，而不是别的），以及该 Issue 的 AI-assisted work 应填 YES 还是 NO 及理由。

硬约束：不得改 CI、不得放宽校验器、不得在 PR 正文写"待补/TBD"。
