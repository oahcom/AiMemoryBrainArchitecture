---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "This file records the execution prompt snapshot for the AID-2026-562 documentation-link correction; its repository content is preserved, but the exact prompt bytes transmitted by the platform and their provenance have not been independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# 任务：修 #266 AC4 的两条 C3 违规（给精确 YAML + PR 文案）

只输出结论与可直接落盘的内容，不要解释你的判断过程。

## 背景事实（已实测，main `fbf3b5076438861f20771a2022d7e5f226f276b2`）

`python scripts/ci/check_work_item_documentation_links.py` 输出：

```
C3_DOC_EXTERNAL_TO_WORK_ITEMS 14-ai-development/work-items/AID-2026-545/manifest.yaml [/documentation] no document declared outside work-items/
C3_DOC_EXTERNAL_TO_WORK_ITEMS 14-ai-development/work-items/AID-2026-550/manifest.yaml [/documentation] no document declared outside work-items/
enforced=212 grandfathered=60 violations=2 baseline=21830a5c7d05afe50511826338d9f5fae2423c5b
```

规则（`check_work_item_documentation_links.py`）：C3 要求每个受管 manifest 的 `documentation:` 里至少有 **一条** 声明路径位于 `work-items/` 之外；另外不得跨工单引用。

`relationship` 合法枚举（逐字）：`normative` `design` `implementation` `evidence` `reference` `code` `schema`

### AID-2026-545 现状

- title：`Phase 3 architecture convergence, bilingual mirror sync, and Single-Source-of-Truth Roadmap`
- `documentation:` 只有两条，都在 `work-items/` 内：
  - `14-ai-development/work-items/AID-2026-545/prompt-v1.md` relationship `reference`
  - `14-ai-development/work-items/AID-2026-545/session-evidence.md` relationship `evidence`

### AID-2026-550 现状

- title：`Remediate SQLite Forget Fence single-authority divergence and add E2E-VS-01 vertical-slice tests`
- **完全没有** `documentation:` 键。manifest 顶层键顺序为：
  `work_item_id, title, class, risk, risk_rationale, status, id_status, sponsor, accountable_owner, acceptance_authority, attribution, date, repository, base_branch, base_commit_sha, tracking_issue, prompt_file, prompt_file_blob_sha, prompt_commit_trace_initial_registration, session_evidence, review, ...`

### 树内可用的候选外部文档（已确认存在）

- `ARCHITECTURE_ROADMAP.md`（根目录，545 的 Single-Source-of-Truth Roadmap 对象）
- `01-system-architecture/forget-fence-and-completion-contract.md`（550 的 Forget Fence 规范对象）
- `13-engineering-decisions/technology-architecture-blueprint.md`（提到 E2E-VS-01）

## 需要你产出（四段，各自独立代码块，标签分别是 `YAML-545`、`YAML-550`、`AID`、`PRBODY`）

### 1. `YAML-545`

给出把 AID-2026-545 的 `documentation:` 列表改成的**完整替换块**（含原有两条 + 新增项）。只写 `documentation:` 这一段，缩进用 2 空格。

### 2. `YAML-550`

给出**插入到 AID-2026-550 manifest 的完整 `documentation:` 段**，并明确说明插入位置（放在哪个已有顶层键之前或之后，例如「放在 `session_evidence:` 之后、`review:` 之前」）。

### 3. `AID`

这次要开一个新工作项才符合仓库治理。请给出：

- 建议的 `work_item_id` 用 `AID-2026-562`（下一个可用号，已扫描远端 claim refs 最高为 560）。
- `title`（中英各一句，符合仓库既有风格：英文标题 + 中文括号）
- `class`、`risk`、`risk_rationale`
- `tracking_issue`：`1875`
- `implementation.summary` 一句话
- `evidence` 两条（registration / implementation）的 `description`

不要给完整 YAML 文件，只给上面这些字段的值。

### 4. `PRBODY`

PR 正文。要求：

- 首行 `Work Item ID: AID-2026-562`（值**不要**加反引号，反引号会导致解析失败）。
- 结构：问题 → 改动 → 本地实测（写：`check_work_item_documentation_links.py` 从 `violations=2` 变为 `violations=0`，main `fbf3b50764` 为审计点）→ 未主张什么（至少两条，例如「未主张 AC4 因此整体闭合——另有 AC2/AC3 在 PR #1862 上」「未主张该规则覆盖了文档内容的相关性，只覆盖了声明存在性」）。
- 200–350 字，中文。
