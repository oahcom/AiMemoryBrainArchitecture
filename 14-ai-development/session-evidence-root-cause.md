---
document_metadata:
  domain: ai-development
  role: review-report
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# session-evidence.md 反复产红的根因分析

## 结论

`session-evidence.md` 每新增一个 work-item 就重新产出一批 GOV-DOC-002 错误，根因不是门禁失效，也不是语料整体错误。根因是**派工链路从未把权威元数据契约变成新文件的生成约束**：仓库里没有任何生成器，文件由被派工的 AI 子会话手写；同目录唯一可见的 YAML 是 `manifest.yaml`，11 个非法键正是它的字段改名映射；正确骨架（schema v3 + 模板）存在但没有任何面向 work-item 编写者的入口引用它。GOV-DOC-002 在 PR 阶段能报红，但它不在 required status checks，红着也能合。

| 角色 | 实际主体 | 结果 |
|---|---|---|
| 生成者 | 被派工的 AI 子会话（无生成器、无模板） | 按 `prompt-v1.md` 手写，把 `manifest.yaml` 字段映射进 `document_metadata` |
| 拦截者 | `scripts/check_document_management.py`（GOV-DOC-002，增量 `--require-changed`） | 每文件 11 条 DM-02 + 4 条 DM-01，全部命中 |
| 放行者 | GitHub branch protection `requiredStatusCheckContexts` | 名单只有 3 项，GOV-DOC-002 不在其中，红检查照常合并 |

证据：`scripts/ci/config/main-required-contexts.json:10-14`、`.github/workflows/document-management.yml:33,186`。

## 1. 谁生成这些文件

**没有生成器**。`scripts/**` 与 `.github/**` 全文检索 `session-evidence.md`，全部命中都是读路径、测试 fixture 或后缀校验，没有一处写文件：

| 位置 | 行为 |
|---|---|
| `scripts/ci/check_work_item_manifest_schema.py:391` | 校验 `session_evidence_ref` 必须以 `session-evidence*.md` 结尾 |
| `scripts/ci/reports/work-item-manifest-schema-violations.md:445` | 历史违规清单，读 |
| `scripts/ci/test_check_manifest_blob_pins.py:1978` | 单元测试 fixture |
| `scripts/ci/test_check_session_identity.py:421` | 单元测试 fixture |
| `scripts/test_check_work_item_manifest_schema.py:109` | fixture 里 `write_text("fixture session evidence\n")` |
| `scripts/ci/bind_session_evidence_input.py:54` | 只把 Check Run 输入摘要绑到 `RUNNER_TEMP/session-evidence-input.json`，不产生 Markdown |
| `scripts/check_session_evidence_workflow_shape.py` | 只校验 workflow YAML 形状 |

实际生成路径有三条，全部是"人/模型照着就近材料写"：

**路径一：提示词直接下指令。**
`14-ai-development/work-items/AID-2026-927/prompt-v1.md:30` 逐字要求「仓库既有 AID 目录的结构是 `manifest.yaml` + `prompt-v1.md` + `session-evidence.md`」，并规定「本任务不认领该 ID，故 `id_status` 必须写 `UNCLAIMED`」——11 个非法键里唯一被显式点名的那一个。同文件 `:58` 还要求给出「`manifest.yaml` 的字段取值（对齐 AID-2026-907 的既有字段集合，`status`、`id_status`、`risk`…）以及 `session-evidence.md` 的章节骨架」。
`14-ai-development/work-items/AID-2026-833/prompt-v1.md:30` 同样要求目录「需要 `manifest.yaml`、`session-evidence.md`、`prompt-v1.md`」。
两份提示词都没有出现 `document_metadata`，都没有指向 schema 或模板。

**路径二：就近复制 manifest 并改名。**
同一 work-item 目录里唯一的 YAML 是 `manifest.yaml`，它的字段集合是 `work_item_id / title / status / id_status / date / repository / base_branch / base_commit_sha / prompt_file`。生成者把它们映射进 `document_metadata`：

| manifest 字段（`AID-2026-927/manifest.yaml:1-20`） | 写进 `document_metadata` 的键 |
|---|---|
| `work_item_id` | `document_id` |
| `title` | `title` |
| `status` | `status` |
| `id_status` | `id_status` |
| `date` | `date` |
| `repository` | `repository` |
| `base_branch` | `base_branch` |
| `base_commit_sha` | `base_commit_sha` |
| `prompt_file` | `related_prompt` |
| （无对应字段） | `document_type`（常量补位） |
| （无对应字段） | `related_manifest`（补位） |

927 与 833 各自独立做了同一套映射——同一份"目录里有哪三个文件"的指令，得到同一个错误形状。

**路径三：不是抄多数派，而是复现旧约定。**
按 commit 统计 `14-ai-development/work-items/**/session-evidence*.md` 的 front matter 形状：

| commit | 文件数 | 四维 schema v3 | legacy（`document_id`） | 无 front matter |
|---|---:|---:|---:|---:|
| `d2776681fd^`（#2152 引入 927 之前） | 304 | 295 | 0 | 9 |
| `d2776681fd`（#2152） | 305 | 295 | 1 | 9 |
| `d57c03cc9d`（#2189 引入 833） | 318 | 305 | 2 | 11 |
| `46a1ffa1c3^`（#2215 修复之前） | 322 | 308 | 1 | 13 |
| `e816633736`（origin/main，今日） | 331 | 314 | 0 | 17 |

生成当时 295/304 的邻居是**正确**形状，两个新文件仍写成 legacy。所以"抄错邻居"不成立；成立的是"只抄了伸手可及的那一份 YAML"（路径二），加上提示词对 `id_status` 的点名（路径一）。

**正确骨架一直存在，只是没有入口引用它**：

- `00-governance/architecture-document-metadata.schema.yaml:27` `schema_version: "3"`；`:31` `domain`、`:47` `role`、`:60` `lifecycle`、`authority` 均为 required；`:10` 注释原文 "To fill in a document, copy `00-governance/templates/document-metadata-template.md`"。
- `00-governance/templates/document-metadata-template.md:2` 是可复制的四维块，`:36` 是正文里的待复制块。
- `14-ai-development/prompt-and-evidence-template.md:1-20` 自己就带正确的四维元数据。
- `00-governance/architecture-document-management-policy.md:66` 起：治理范围 = `scripts/check_bilingual_docs.py` 的 `NORMATIVE_ROOTS` 全部 Markdown，`14-ai-development/**` 在名单内——新 work-item 的 `session-evidence.md` 天生受治理，不需要任何人"登记"它。
- 但 `14-ai-development/ai-development-standard.md`、`README.md`、`iteration-lifecycle.md` 三份面向编写者的文件里，`document_metadata` 出现 **0** 次。

## 2. 927 与 833 的同形性

把 `d2776681fd:…/AID-2026-927/session-evidence.md`（17,653 B）与 `d57c03cc9d:…/AID-2026-833/session-evidence.md`（9,640 B）的原始字节放进隔离 fixture，跑 GOV-DOC-002，每个文件恰好 15 条：

| 字段 | 927 | 833 | 同形 |
|---|---|---|---|
| `document_metadata.document_id` | DM-02 unknown key | DM-02 unknown key | 是 |
| `document_metadata.title` | DM-02 unknown key | DM-02 unknown key | 是 |
| `document_metadata.document_type` | DM-02 unknown key | DM-02 unknown key | 是 |
| `document_metadata.status` | DM-02 unknown key | DM-02 unknown key | 是 |
| `document_metadata.id_status` | DM-02 unknown key | DM-02 unknown key | 是 |
| `document_metadata.date` | DM-02 unknown key | DM-02 unknown key | 是 |
| `document_metadata.repository` | DM-02 unknown key | DM-02 unknown key | 是 |
| `document_metadata.base_branch` | DM-02 unknown key | DM-02 unknown key | 是 |
| `document_metadata.base_commit_sha` | DM-02 unknown key | DM-02 unknown key | 是 |
| `document_metadata.related_prompt` | DM-02 unknown key | DM-02 unknown key | 是 |
| `document_metadata.related_manifest` | DM-02 unknown key | DM-02 unknown key | 是 |
| `domain` | DM-01 missing required field | DM-01 missing required field | 是 |
| `role` | DM-01 missing required field | DM-01 missing required field | 是 |
| `lifecycle` | DM-01 missing required field | DM-01 missing required field | 是 |
| `authority` | DM-01 missing required field | DM-01 missing required field | 是 |

- 非法键集合：927 = 11，833 = 11，交集 11，并集 11。
- 缺失必填字段集合：927 = 4，833 = 4，交集 4，并集 4。
- 总错误字段交集 15 / 并集 15，Jaccard = 15/15 = **1.0**。

这不是两次独立遗漏，而是同一个生成契约缺位下的确定性重复。门禁源码侧对应两处：`scripts/check_document_management.py:558-562`（DM-02 unknown key）与 `:938`（DM-01 missing required field）。

## 3. 为什么没在生成时拦住

1. **schema 存在，但没进入派工输入。** `00-governance/architecture-document-metadata.schema.yaml:27-60` 定义 v3 与四个 required 维度；派工提示词一个字节都没引用它（`AID-2026-927/prompt-v1.md`、`AID-2026-833/prompt-v1.md` 中 `document_metadata` 出现 0 次）。
2. **模板存在，但没有入口。** `00-governance/templates/document-metadata-template.md:2` 与 `14-ai-development/prompt-and-evidence-template.md:1-20` 都是可直接复制的正确形状；面向 work-item 编写者的三份标准文件（`ai-development-standard.md`、`README.md`、`iteration-lifecycle.md`）里 `document_metadata` 出现 0 次，等于"正确做法存在但没人被告知"。
3. **生成阶段没有机器约束。** 没有生成器（§1），因此在写盘那一刻没有任何 schema 校验会发生；唯一的邻近 YAML 是 `manifest.yaml`，它的字段就成了事实上的模板。
4. **落地后，"同名门禁"看不出来。** `.github/workflows/session-evidence.yml:110` 的 job 叫 `Session Evidence`，但 `scripts/governance/session_evidence/validate.py:1-11` 自述只证明结构、引用可解析、字节未变；该文件全文检索 `document_metadata` 为 0 处——它**从不读 front matter**。名字最像的那个门禁，对这类错误结构性失明。
5. **真正能拦的是 GOV-DOC-002，但它报红不等于阻断。** `scripts/ci/config/main-required-contexts.json:10-14` 的 required contexts 只有 `BMCP conformance suite (hard gate)`、`GOV-DOC-001 structural checks`、`rust-workspace-test` 三项。同文件 `:8` 的 `source` 注释还留着一条自我说明：「The 2026-12-01 AID-2026-600 record named GOV-DOC-002 metadata checks for the third context; the platform requires GOV-DOC-001 structural checks.」——连登记表都记录过 GOV-DOC-002 与 GOV-DOC-001 的混淆。
6. **"红着也能合"已被实测。** `MERGE_GATE_BYPASS_AUDIT.md`（opencode-supervisor 工作区文件，不在本仓库）`:21-31` 实读 `requiredStatusCheckContexts` 为上述 3 项、`isAdminEnforced=true`、`requiredApprovingReviewCount=null`；`:83` 近 30 个已合并 PR 的 head rollup = FAILURE 30/30；`:108` 今日 24 条红全部可回溯到"门禁红仍落地"的提交。本仓库内的独立复核是 `main-required-contexts.json:10-14`。
7. **没有"生产者 fail-closed"。** `#1953`（1,003 行）想加"配额耗尽判 INCOMPLETE"，已关闭未落地；`scripts/governance/session_evidence/validate.py` 全文 `quota` 出现 **0** 次。于是"证据被截断/未生成"与"证据完整"在门禁侧不可区分。

因果链：schema 存在 → 派工不引用 → 子会话就近抄 manifest → 无生成期校验 → GOV-DOC-002 报红 → 不在 required → 红着合入 → 下一个 work-item 重复。

**独立次要产红通道：编码。** `#2212`/`#2215` 修复期间，用 PowerShell 直接写文件产生的版本被判 `DM-01 not valid UTF-8: …/session-evidence.md`。这与 schema 误用是两种故障：

| 故障 | 触发条件 | 错误类别 | 修 schema 能否覆盖 |
|---|---|---|---|
| 元数据误用 | 把 manifest 字段写成 `document_metadata` | DM-01 + DM-02 | — |
| 编码损坏 | Windows 侧写文件不指定 UTF-8 | DM-01 | 否 |

## 4. 最小修复三选一（不拍板）

### A. 权威骨架模板前置

- **改什么**：新增一份"work-item session-evidence 骨架"（元数据块 + 必需章节标题），内容取 `00-governance/templates/document-metadata-template.md:36` 的四维块，落在 `14-ai-development/templates/work-item-session-evidence.template.md`；在 `14-ai-development/ai-development-standard.md` 与派工提示词骨架里各加一行"复制该模板，禁止把 `manifest.yaml` 字段映射进 `document_metadata`"。
- **谁引用**：派工提示词（每个 work-item 的 `prompt-v1.md` 由派工者生成，一处改即全量生效）、`ai-development-standard.md`。
- **漏什么**：靠自觉，模板被忽略时无信号；不覆盖编码通道；不改变 required 名单。
- **利弊**：改动最小、直击错误源头、与 schema v3 同源；但没有机器强制力。

### B. 本地"生成即校验"只读脚本

- **改什么**：新增 `scripts/ci/check_work_item_evidence_metadata.py`，读入 work-item 目录，用 `check_document_management.py` 的解析器（导入而非复制）对该文件跑 DM-01/DM-02/DM-15 + UTF-8 解码，打印字段级错误，只读、非零退出。
- **谁执行**：派工流程在交付前调用；也可作为 pre-commit。
- **漏什么**：不修复内容；不接入流程就等于没有；不改 branch protection。
- **利弊**：反馈路径最短（秒级、可复现、可进测试）；但依赖被调用。

### C. 落地 #1953 的配额校验

- **改什么**：在 `scripts/governance/session_evidence/validate.py` 实现"证据获取配额耗尽 ⇒ INCOMPLETE"判定，并补边界测试。
- **谁执行**：Session Evidence 门禁维护者；CI 执行。
- **漏什么**：不纠正 front matter（本次 15 条一条也不覆盖）；不覆盖编码通道。
- **利弊**：补的是"证据不完整"这一类，与 A/B 正交，不能互相替代。

三条作用域不同：A 约束生成输入，B 约束生成输出，C 约束证据完整性。**本文件不作选择。**

## 5. 度量

**指标：新 work-item 首次通过率（First-Pass Acceptance Rate, FPAR）。**

- 分子：统计窗口内，新 work-item 的 `session-evidence.md` 第一次 GOV-DOC-002 检查**无 DM-01/DM-02 错误**的数量。
- 分母：统计窗口内至少有 1 次 GOV-DOC-002 检查记录的新 work-item 数量，每个 AID 只计一次。
- 归属：按**首次检查时间**归窗，不按修复后合并时间。
- 排除：既有 work-item 的纯正文修改、重跑、历史批量重检。
- 数据缺失：没有可确认的首次检查记录时记 `N/A`，不得记 100%。

采集（Check Run 字段需按实际接口校准）：

```powershell
gh pr list --repo oahcom/AiMemoryBrainArchitecture --state merged --limit 100 `
  --json number,mergedAt,headRefOid | ConvertFrom-Json
gh api repos/oahcom/AiMemoryBrainArchitecture/commits/<HEAD_SHA>/check-runs
```

辅助指标：首次失败率、平均首次错误数、schema 错误率、编码错误率、修复后通过率（不替代 FPAR）。

预期（全部待校准）：A 落地后 FPAR 上升幅度 `[待实测校准]`；legacy 键错误下降幅度 `[待实测校准]`；模板引用覆盖率 `[待实测校准]`；采样窗口先按连续 10 个新 work-item `[待实测校准]`。

## 附：复现命令（Windows PowerShell，禁 WSL）

```powershell
$Repo = "D:\code\AiMemoryBrainArchitecture"
$Fixture = Join-Path $env:TEMP "se-root-cause-fixture"
$env:REPO_ROOT = $Repo; $env:FIXTURE_ROOT = $Fixture

@'
import os, pathlib, subprocess
repo = pathlib.Path(os.environ["REPO_ROOT"]); fx = pathlib.Path(os.environ["FIXTURE_ROOT"])
items = [("d2776681fd", "14-ai-development/work-items/AID-2026-927/session-evidence.md"),
         ("d57c03cc9d", "14-ai-development/work-items/AID-2026-833/session-evidence.md")]
for commit, rel in items:
    data = subprocess.check_output(["git", "-C", str(repo), "cat-file", "blob", f"{commit}:{rel}"])
    target = fx / rel; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(data)
    print(rel, len(data), "bytes")
'@ | python -X utf8 -

New-Item -ItemType Directory -Force "$Fixture\00-governance" | Out-Null
Copy-Item "$Repo\00-governance\*.yaml" "$Fixture\00-governance\" -Force
python -X utf8 "$Repo\scripts\check_document_management.py" --root $Fixture
```

判据：927 = 17,653 B / 15 errors；833 = 9,640 B / 15 errors；每文件 DM-02 = 11、DM-01 = 4；字段交集 15、并集 15、Jaccard = 1.0。`--root` 指向 fixture 时，`00-governance/*.yaml` 必须一起复制，否则门禁在加载 schema 阶段就退出（不是本次结论的一部分）。

**根因定性**：生成约束缺位是重复产红的直接原因；GOV-DOC-002 不在 required contexts 是错误能持续落地的配置层原因。两者缺一，锯齿都会继续。
