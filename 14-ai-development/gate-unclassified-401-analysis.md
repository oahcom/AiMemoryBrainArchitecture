---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: review-report
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-02"
      last_verification_note: "所有数字由本机只读复跑 scripts/check_document_management.py 与 collect_governed() 得到；未由独立评审者复核。"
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---
# GOV-DOC-002 未分类文档缺口取证与恢复路径分析（401/407）

- **文档 ID：** DOC-GOV-UNCLASS-401-ANALYSIS
- **版本：** 1.0
- **状态：** DRAFT / NON-NORMATIVE（分析材料，不构成政策裁定，不授权任何门禁改动）
- **取证基线：** `0895681296`（401 份）、`7ecd1d5955`（407 份）与 `97f68978`（407 份）
- **取证日期：** 2026-12-02
- **只读声明：** 本文只读取证。除本文两份文件外，未修改仓库任何内容。

## 1. 结论摘要

1. `check_document_management.py` 的 exit 2 不是规则违规，而是**全树完整性缺口**：1387 份已分类文档零违规，407 份受治理文档没有 `document_metadata` 块，因此运行结果是 INCOMPLETE（2），不是 FAIL（1）。
2. 401 与 407 的差额来自 `0895681296..7ecd1d5955` 的 7 个提交：新增 AID-2026-943/944/945 各 2 份 Markdown（prompt-v1、session-evidence），共 6 份，全部未带元数据，逐份可枚举。所以"401"不是稳定常数，每次合并未分类文档都会上涨。反过来，`7ecd1d5955..97f68978` 之间又合入 6 份受治理文档且全部带元数据，因此 unclassified 停在 407 不动——**只有不带元数据的文档合入才会推高这个数字**。
3. 把 `unclassified` 从"仅打印、仍 exit 0"升级为 INCOMPLETE/exit 2 的是 `19b82f74c2`（2026-11-21，GOV-DOC-002 v1.4）。该提交之后的分类口径没有实质变化。
4. 407 份的构成不是"一堆没写元数据的架构文档"，而是四个性质完全不同的群体：89 份双语镜像、223 份历史证据/研究/缺口登记、16 份提示词、24 份已由 scope registry 显式声明为 backlog 的 `docs/`；剩下 55 份才是真正需要补写元数据的现行架构文档。
5. 关键机制约束：**backlog 仍然计入 unclassified**（`docs/` 已声明 backlog，其 24 份照旧被计数）。因此"把目录改成 backlog"不能降低这个数字，只有补元数据、或改成 `excluded: not-documentation`（声明其不是文档）才能降。而 `docs/en`、`docs/zh-CN` 被 DM-14 强制 governed，镜像无法排除。
6. 三条路径的取舍见第 6 节。本文不拍板，只给区间、前置条件与风险。

## 2. 判定逻辑（文件:行号）

以 `7ecd1d5955` 的 `scripts/check_document_management.py` 为准。

### 2.1 `classified` 的口径

- `check_document()` 在 `scripts/check_document_management.py:980`。
- 分类判定只有一条：`read_metadata(text)` 能否解析出 YAML front matter 里的 `document_metadata:` 映射块。解析成功 → 返回 `(errors, meta)`，`meta is not None` → 计入 `classified`。
- 缺失该块 → `scripts/check_document_management.py:992-995` 返回 `([], None)`，注释写明 "Not yet classified"。
- 块存在但不可解析 → 返回 `[DM-01 frontmatter unparseable: ...], None`：既进 `unclassified`，又额外产生一条真实 error。

即：`classified` = **有可解析的 `document_metadata` 块**，与内容质量、审批状态、steward 是否齐备无关。

### 2.2 `governed` 的口径

`collect_governed()` 在 `scripts/check_document_management.py:2056`。治理集由三部分并成：

1. `NORMATIVE_ROOTS`（`:50`）：从 `check_bilingual_docs.NORMATIVE_ROOTS` 导入的 13 个顶层目录（`00-governance` … `14-ai-development`），再追加 `docs/en`、`docs/zh-CN` 两个镜像根。导入而非复制，是为了两个门禁不可能对"哪些目录受治理"产生分歧。
2. `GOVERNED_FILES`（`:60`）：逐文件例外，目前仅 `docs/governance/documentation-gaps.md`。
3. `backlog:` 根：`00-governance/document-scope-registry.yaml` 中声明为 backlog 的目录（当前只有 `docs`，声明 27 份）。

`excluded:` 的目录不扫描。唯一合法的排除类型是 `not-documentation`（`EXCLUSION_KINDS`，`:71`）；`not-yet-migrated` 被显式拒绝，理由写在 `:61-70`：把"尚未迁移"做成排除，会让"我们还没分类这些"与"这些不是架构"变得无法区分。

### 2.3 `unclassified` 的收集与出口

- 收集：`:2641-2666`。`meta is None` → `unclassified.append(rel)`。只有在 `rel in required`（增量集）或 `--strict` 时才同时记一条 DM-01 error。
- 出口：`:2831-2836`

  ```
  if unclassified and not incremental:
      print(f"INCOMPLETE: no rule violations in {len(docs)} classified documents, "
            f"but {len(unclassified)} governed documents are still unclassified")
      return 2
  ```

- 增量模式（`--require-changed origin/main`）不走这条出口，只检查变更集。这就是为什么每个 PR 的增量门禁可以是绿的，而全树运行为红。
- 会计恒等式在 `:2780`：`classified + unclassified == governed`。任何"少算了"都会被这条等式兜住。

### 2.4 两个容易被误读的地方

- **backlog ≠ 豁免。** backlog 目录被扫描、被计数，缺元数据的文件照旧进 `unclassified`。实证：`docs/` 是 backlog，其下 24 份仍在 407 里。
- **镜像不能排除。** DM-14 在 `:2326` 硬性要求 `docs/en`、`docs/zh-CN` 永远属于 governed。镜像要离开统计，只能补元数据或删除文件。

## 3. 401 → 407 的漂移来源

| 基线 | governed | classified | unclassified |
|---|---:|---:|---:|
| `0895681296` | 1788 | 1387 | **401** |
| `7ecd1d5955` | 1794 | 1387 | **407** |
| `97f68978`（取证期间 origin/main 前移到此） | 1800 | 1393 | **407** |

`git diff --name-status 0895681296..origin/main` 中新增的 `.md` 恰好 6 个：

```
A 14-ai-development/work-items/AID-2026-943/prompt-v1.md
A 14-ai-development/work-items/AID-2026-943/session-evidence.md
A 14-ai-development/work-items/AID-2026-944/prompt-v1.md
A 14-ai-development/work-items/AID-2026-944/session-evidence.md
A 14-ai-development/work-items/AID-2026-945/prompt-v1.md
A 14-ai-development/work-items/AID-2026-945/session-evidence.md
```

结论：+6 全部来自工单证据包的正常增长，不是规则变更。`7ecd1d5955..97f68978` 期间另有 6 份受治理文档合入（各入口文档补全，均带元数据），governed 与 classified 同步 +6，unclassified 保持 407 —— 说明计数对"带元数据的合入"不敏感，只对缺元数据的合入敏感。**这个数字的默认方向是上涨**，除非新增门禁（如"新增受治理 Markdown 必须带元数据"）把入口收窄。

## 4. 规则演进：谁把 warning 升级成 INCOMPLETE

`git log -20 origin/main -- scripts/check_document_management.py` 最近五条：

| commit | 日期 | author | subject | 与分类口径的关系 |
|---|---|---|---|---|
| `f299f8221c` | 2026-12-01 | oahcom | fix(ci): preserve GOV-DOC-002 diagnostics on malformed metadata (#1927) | 仅修 advisory 的 prose-only-status 普查（吞掉 `ParseError` 以免普查崩溃），不改分类 |
| `0b915a05c4` | 2026-11-29 | oahcom | make DM-15b compare the steward census on every run (#1602) | `DM-15 steward adoption baseline: 355 ...` 这行出现的直接原因 |
| `16771216e8` | 2026-11-28 | Review Probe | merge | — |
| `9f5d4c3ec9` | 2026-11-27 | oahcom | extend DM-12 for extra mirrors and source-less groups | 镜像声明规则，不改分类 |
| `02577a5326` | 2026-11-27 | oahcom | merge | — |

升级点本身：

- **`19b82f74c2`**，2026-11-21 12:28 +0800，subject `docs(governance): GOV-DOC-002 v1.4 - fourth review counterexamples`，Git author 字段为 `unknown <1491856051>`（本地未归属身份）。
- 改动前（`19b82f74c2^`）该处只打印 `adoption backlog: <preview>`，无 error 时照常 `PASS` 并 `return 0`。
- 改动后新增 `INCOMPLETE: no rule violations in N classified documents, but M governed documents are still unclassified` 并 `return 2`。这一行为一直保留到今天。
- 分类口径的机械部分（`NORMATIVE_ROOTS`、`collect_governed`、`backlog_counts`、`EXCLUSION_KINDS`）最后一次实质改动同样停在 2026-11-21（v1.3 / v1.8 / v1.10 / v1.12 / v1.13 一串自评审反例提交），之后只有诊断类改动。

**身份边界：** 能确定的是 commit hash、时间、subject 与 Git author 字段；不能确定 `unknown <1491856051>` 对应的真实治理责任人，也不能从 author 字段推断该升级是否取得了正式政策授权——后者需要独立证据。不要把"Git author 未归属"写成"该规则没有 Owner"。

## 5. 407 份的构成

### 5.1 按目录聚类（逐文件统计，Top 8）

| # | 目录 | 份数 |
|---:|---|---:|
| 1 | `14-ai-development/work-items` | 155 |
| 2 | `docs/en` | 45 |
| 3 | `docs/zh-CN` | 44 |
| 4 | `13-engineering-decisions/technology-research` | 33 |
| 5 | `13-engineering-decisions/domain-model-research` | 24 |
| 6 | `14-ai-development`（根） | 20 |
| 7 | `14-ai-development/prompts` | 16 |
| 8 | `docs/architecture-convergence` | 12 |

其余：`14-ai-development/governance-register` 11、`06-memory-context` 9、`docs/research` 7、`14-ai-development/adr` 6、`00-governance/templates` 4、`14-ai-development/research` 4、`08-bmcp-protocol` 3、`docs` 根 2、`00-governance` 根 2、`docs/governance` 2、`04-memory-compiler` 2、`02-domain-model` 2、`00-governance/reports` 2、`docs/glossary` 1、`00-governance/drafts` 1。

### 5.2 按性质拆分

| 性质 | 份数 | 说明 |
|---|---:|---|
| 双语镜像 | 89 | `docs/en` 45 + `docs/zh-CN` 44。逐对核对：44 对 en/zh 同缺，另有 1 个孤儿 `docs/en/14-ai-development/AI-EXEC-001.md` 无 zh 侧。**没有一例是"中文侧已分类、镜像侧漏登记"**——是整对没登记。 |
| 历史/档案类 | 223 | work-items 155（旧工作项证据包：prompt-vN、`r3-evidence/execution-record-001..018`、erratum 等）+ 13-engineering-decisions 两个 research 目录 57（TECH-REALITY-001-A/C、DOMAIN-REALITY-001-B 底稿）+ governance-register 11（GAP-EXEC / GOV-NC 缺口登记）。 |
| 已声明 backlog | 24 | `docs/` 下 registry 已声明为 backlog 的 27 份中的未分类部分（architecture-convergence 12、research/product-first 7、`docs` 根 2、governance 2、glossary 1）。政策上不是缺陷，但数字上仍计 unclassified。 |
| 提示词 | 16 | `14-ai-development/prompts`（owners/A..I/owner-session-vN、global/*）。 |
| 现行架构文档 | 55 | `14-ai-development` 根 20、`06-memory-context` 9、`00-governance` 9（含 4 个 templates、2 reports、1 draft）、`adr` 6、`research/phase-0` 4、`08-bmcp-protocol` 3、`02-domain-model` 2、`04-memory-compiler` 2。 |

合计 407。

### 5.3 其中多少"本不该受治理"

- **镜像 89 份**：不是"多余副本"，但它们的治理属性由 DM-14 强制赋予，不能靠排除解决。要离开统计只有两条路：补元数据，或连源文档一起移出 `docs/en`、`docs/zh-CN`（后者等于改 DM-14，属政策变更）。
- **历史/档案 223 份**：这是最像"本不该按现行规范治理"的一群。但"不是当前规范"不等于"不是治理资产"——它们仍是可追溯证据。把它们声明成 `not-documentation` 是不诚实的（它们是文档，只是档案）。当前 scope registry 没有 `archive:` 状态，`not-yet-migrated` 又被明确拒绝，所以这一群**没有现成的合法出口**。
- **提示词 16 份**：顶层 `prompts/` 已登记为 `excluded: not-documentation`（理由是"运行时被工具消费的提示词文本"），而 `14-ai-development/prompts` 在治理根内部，于是同类物被两套口径切开。这是一个**口径一致性审查需求**，但目录名相似不等于文档性质相同：`14-ai-development/prompts/owners/*` 可能承担 Prompt ID 与执行记录职责。在判定职责前，不能仅凭目录名与扩展名认定它们具备同样的排除资格。
- **生成物**：逐文件读前 6 行后，未分类集中只有 1 份正文出现 "generated" 字样（`TECH-REALITY-001-C/inference-boundary-and-trust-model.md`，正文提及而非生成标记）。仓库里真正的生成物是 `14-ai-development/work-items/INDEX.md`（`scripts/render_work_item_index.py` 生成，已分类）与 `14-ai-development/reports/steward-adoption-baseline.json`（非 Markdown，不受本门禁管）。
  **表述边界：** 基于当前逐文件抽查与已知生成物清单，尚未发现生成物构成本次未分类计数的实质来源；这是当前证据范围内的排除性判断，不等于对全部生成物来源的完整证明，也不应据此扩大本次取证范围。

## 6. 三条回到 exit 0 的路径

三条路径都按"到全树 exit 0"计，不含 Owner 裁决与 PR Review 等待时间；所有数字均为 `[待实测校准]`。

### 6.1 路径 A：407 份全部登记

给每一份补 `document_metadata` 四维块。写块本身不难（`00-governance/templates/document-metadata-template.md` 可复制），难点在三处：

1. 每份要判定 `domain` / `role` / `lifecycle` / `authority` 的真实取值，不能为了消数字而抬高。
2. 89 份镜像要与源保持 `domain`/`role`/`normative_status` 一致，并保持 44 对镜像关系与 1 个孤儿的来源说明。
3. 223 份历史记录必须统一落在 `Draft` + `Unverified` + `Non-Canonical` + `archival.*`，steward 必须真实可核，不能编造审批、验收或 Owner 责任证据。

工作量区间：**23–40 小时**（55 份约 3–5h、89 份镜像 4–7h、223 份历史 11–19h、24 份 backlog 1–2h、16 份 prompts 1–2h、批次整合与修正 3–5h）。纯逐文件登记工时下限可记 20–34 小时。 `[待实测校准]`

- 利：不改门禁语义、不需要政策裁定、不制造"口径例外"，一次把基线做实，后续只需守住入口。
- 弊：工作量最大，且历史语义污染风险最高（补元数据 ≠ 完成 steward adoption；355 份 missing steward 是独立问题，`97f68978` 时为 351，不会因 exit 0 消失）。

### 6.2 路径 B：降级为 warning

把 `:2831` 的 INCOMPLETE 退回 notice，或加 `--allow-unclassified` 开关。改动本身很小：约 10–30 行 + 测试。区间 **1–3 小时工程工作**，但要额外承担：CI 消费者是否依赖 exit 2 的排查、政策文本修订、`ParseError` 产生的 DM-01 仍须单独检查。 `[待实测校准]`

- 利：最快回到 exit 0，工程成本最低。
- 弊：本质是撤销 `19b82f74c2` 那次治理强化，让政策 §8 要求的"adoption gap 必须可见"重新变成不可见；未分类数字不变、元数据完整性不变、后续增长更容易被忽略。适合作为门禁策略讨论的反事实比较项，不适合作为当前恢复方案。

### 6.3 路径 C：登记必治子集 + 显式豁免

只给"必治"部分补元数据，其余走排除。这条路径必须显式覆盖 89 份镜像，否则**即使其余全部完成也到不了 exit 0**（407 − 79 − 223 − 16 = 89，差额正是镜像）。

修正后的完整拆分：

| 子项 | 份数 | 处置 | 估算 |
|---|---:|---|---:|
| C0 | 89 | 镜像补元数据，保持 44 对关系 + 1 个孤儿来源核实 | 4–7h |
| C1 | 79 | 55 份现行文档 + 24 份已声明 backlog | 4–7h |
| C2 | 223 | 历史档案：需要政策承认的 `archive:` 状态（registry schema + DM-14 适配），或移出治理目录 | 6–12h |
| C3 | 16 | prompts 口径裁定与一致性处理 | 0.5–2h |
| — | — | 集成测试、迁移验证 | 2–4h |

合计 **16.5–32 小时**，不含政策评审往返。 `[待实测校准]`

前置政策条件（缺一项，C2 就无法落地）：是否承认独立 archival 类别；archive 是否仍在 governed 内；archive 是否要最小元数据与 steward；archive 是否允许缺 lifecycle/authority；双语 archive 是否仍受 DM-14 约束；prompts 是否单列政策。

- 利：政策意义最强——区分"现行规范 / 历史记录 / 研究材料 / 工具消费型提示词 / 镜像"，而不是一刀切。
- 弊：需要改 scope registry 与 DM-14，属政策变更；"移出治理目录"还要验证链接、证据引用、work-items 索引与镜像关系，不能按文件操作时间估。**不要**把 archive 设计成隐式 exclusion。

### 6.4 一句话利弊

- A：不动规则、最诚实，但工时最大且要防历史语义污染。
- B：一行开关换 exit 0，代价是把可见的债重新盖住。
- C：方向最对，但要先改政策才能改数字，且必须把 89 份镜像算进去。

## 7. 与 #2218 / #2224 / #2225 / #2226 的关系

取证期间 `origin/main` 从 `7ecd1d5955` 前移到 `97f68978`。按 squash 合并记录核对，四条 PR 在取证完成前**已全部落入 main**：

| PR | 合并提交 | 改动 | 与本车道的关系 |
|---|---|---|---|
| #2218 | `6665159451` | `07-agent-integration` 三对文档、`14-ai-development/reports/steward-adoption-baseline.json`、AID-2026-827（manifest/prompt/evidence）、`work-items/INDEX.md` | 与 DM-15 steward 基线同文件（census 355 → 351）；AID-2026-827 三件已带元数据，未推高 unclassified |
| #2224 | `56803a11f6` | `08-bmcp-protocol/protocol-index.md` + `.zh-CN` + `docs/en`、`docs/zh-CN` 镜像 4 份 | 改已分类文档与其镜像，不碰判定逻辑 |
| #2225 | `0895681296` | `.github/workflows/bilingual-docs.yml`、`gates.yml`、`rust-phase1.yml` | 无交集。**注意：本车道任务书引用的 "main = 0895681296" 正是 #2225 的合并提交** |
| #2226 | `522405fa31` | `.github/workflows/arch-gates.yml`、`scripts/ci/*`（crate layering、api snapshot） | 无交集 |

实测影响：这四条合计使 governed 1794 → 1800、classified 1387 → 1393，unclassified 保持 407。即它们没有恶化缺口，也没有修复缺口。

四条都**没有**改 `scripts/check_document_management.py`，也没有改 `00-governance/document-scope-registry.yaml`，因此与本文无撞车。唯一需要协调的是 #2218 重写过 `steward-adoption-baseline.json`：后续任何 DM-15 相关改动都要以合并后的基线为起点。

## 8. 必须写明的四条治理边界

1. **INCOMPLETE ≠ 规则违规。** 1387 份已分类文档零违规；407 份尚未分类；整体采用度不完整。不得表述为"407 个 DM 违规"。
2. **backlog ≠ exclusion。** 声明为 backlog 只表示它是一个被点名的缺口，不表示退出 governed 统计。
3. **metadata 完整 ≠ authority 完整。** 给历史文件补元数据，不得制造不存在的审批、验收、批准或 Owner 责任证据。
4. **全树 exit 0 ≠ steward adoption 完成。** DM-15 的 355 份 missing steward（`97f68978` 时 351）是独立问题。

## 9. 评审修正记录

本文初稿经外部评审会话（ChatGPT，acct6，会话 `6b0feb4e-a1a4-83e8-a6d1-839b22e1796b`）复核，采纳三处修正：

1. 路径 C 初稿漏算 89 份强制 governed 镜像，已补为 C0；否则 C 无法达到 exit 0。
2. "Markdown 侧没有生成物"由断言降级为当前证据范围内的排除性判断。
3. Git author 未归属不得推导为"该规则没有治理责任人"或"未经授权"。
4. prompts 口径不一致由"已证实的违规"降级为"待裁定的口径一致性审查需求"。

## 10. 附录：取证命令

```powershell
git fetch origin --prune
git worktree add C:\Users\Administrator\AppData\Local\Temp\opencode\c400 origin/main
cd C:\Users\Administrator\AppData\Local\Temp\opencode\c400
python scripts/check_document_management.py                 # 全树：407 unclassified, exit 2
git log -20 origin/main -- scripts/check_document_management.py
git log -S "governed documents are still unclassified" -- scripts/check_document_management.py
git diff --name-status 0895681296..origin/main -- '*.md'
git fetch origin refs/pull/2218/head:refs/remotes/pr/2218
git diff --name-only origin/main...refs/remotes/pr/2218
```

逐目录聚类与性质拆分由一次性只读脚本调用 `collect_governed()` + `check_document()` 复算，结果与门禁自报的 407 一致（`classified + unclassified == governed`：`7ecd1d5955` 为 `1387 + 407 = 1794`，`97f68978` 为 `1393 + 407 = 1800`，其中后者含本文两份文件）。
