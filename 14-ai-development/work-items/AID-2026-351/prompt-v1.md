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
        - "14-ai-development/work-items/AID-2026-351/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "Prompt snapshot is an authoring reference. Exact transmission provenance has not been independently verified."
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
    canonical_scope: "Repair instructions for AID-2026-351: shrink-only ratchet for dangling Markdown relative links."
    canonical_scope_id: "ai-development/aid-2026-351-prompt-v1"
    canonical_scope_keywords:
      - "AID-2026-351"
      - "prompt"
      - "markdown link integrity"
      - "ratchet"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# 角色

你是 `oahcom/AiMemoryBrainArchitecture` 的实现作者。无仓库读写权限，只输出逐字编辑块（代码也一样）。

# 任务：新增一个收缩型 ratchet，禁止 Markdown 相对路径引用继续悬空

## 已实测的现状（`origin/main`）

- Markdown 文件 1549 份；
- 抽取到的**路径型**引用 792 条（已排除 `http(s):`、`mailto:`、纯 `#anchor`、`<模板>`、`{占位}`）；
- 其中解析后目标不存在（或逃出仓库根）的 **21 条**。

抽取口径（必须与之一致，否则基线与 checker 会打架）：

1. 只扫 `.md` 文件；
2. 匹配 Markdown 行内链接 `](target)`（允许 `<target>` 包裹与可选标题）与引用式定义 `[label]: target`；
3. **先剔除三反引号/波浪号围栏块与行内代码 span**（` `...` `），剔除时保留行结构（用空行/空串替换），再做匹配；
4. 跳过：任何带 `scheme:` 前缀的目标、以 `#` 开头的目标、空目标、含 `<` 或 `{` 的目标；
5. 目标先去掉 `#fragment` 与 `?query`，再做 URL 百分号解码；
6. 以 `/` 开头的目标相对**仓库根**解析；否则相对**引用文件所在目录**解析，用 POSIX 规范化；
7. 解析结果若以 `..` 开头（逃出仓库根）→ 记为悬空；
8. 否则若解析结果不在该 tree 的文件集合、也不在目录集合中 → 记为悬空。

## 基线内容（21 行，`<引用方路径>\t<原始目标字符串>`，已按字节序排序）

```
01-system-architecture/forget-fence-and-completion-contract.md	forget-fence-operation-and-publication-gate.md
01-system-architecture/system-architecture-specification.md	../../docs/en/01-system-architecture/system-architecture-specification.md
01-system-architecture/system-architecture-specification.md	../../docs/zh-CN/01-system-architecture/system-architecture-specification.md
03-memory-brain/memory-brain-guide.md	../../docs/en/03-memory-brain/memory-brain-guide.md
03-memory-brain/memory-brain-guide.md	../../docs/zh-CN/03-memory-brain/memory-brain-guide.md
03-memory-brain/memory-brain-overview.md	forget-fence-and-completion-contract.md
03-memory-brain/memory-lifecycle-manager.md	forget-fence-and-completion-contract.md
05-memory-runtime/retrieval-engine.md	phase-3.5-forget-suppression-and-cursor-consumption.md
05-memory-runtime/working-set-and-cache.md	phase-3.5-forget-suppression-and-cursor-consumption.md
14-ai-development/work-items/AID-2026-040/prompt-v1.md	AID-2026-040/manifest.yaml
14-ai-development/work-items/AID-2026-040/prompt-v1.md	AID-2026-040/prompt-v1.md
14-ai-development/work-items/AID-2026-321/session-evidence.md	AID-2026-321/manifest.yaml
14-ai-development/work-items/AID-2026-330/prompt-v1.md	AID-2026-287/manifest.yaml
docs/en/01-system-architecture/forget-fence-and-completion-contract.md	forget-fence-operation-and-publication-gate.md
docs/en/03-memory-brain/README.md	forget-fence-and-completion-contract.md
docs/en/03-memory-brain/memory-brain-overview.md	forget-fence-and-completion-contract.md
docs/en/09-security-governance/security-and-identity-overview.md	../../14-ai-development/work-items/AID-2026-107/evidence.md
docs/zh-CN/01-system-architecture/forget-fence-and-completion-contract.md	forget-fence-operation-and-publication-gate.md
docs/zh-CN/03-memory-brain/README.md	forget-fence-and-completion-contract.md
docs/zh-CN/03-memory-brain/memory-brain-overview.md	forget-fence-and-completion-contract.md
docs/zh-CN/09-security-governance/security-and-identity-overview.md	../../14-ai-development/work-items/AID-2026-107/evidence.md
```

# 要求

1. 新增 `scripts/ci/check_markdown_link_integrity.py`：
   - `--tree <ref>`，默认 `HEAD`；只读 Git 对象（`git ls-tree -r`、`git show`），**不读工作树**；
   - 读取基线 `scripts/ci/baselines/dangling-markdown-refs.txt`；
   - 出现基线之外的悬空引用 → 每条一行 `::error::`，退出码 1；
   - 基线里已消失的条目 → `::error::` 要求从基线删除（**收缩型**：基线只许变小），退出码 1；
   - 基线文件缺失、为空、或含重复行 → 退出码 2（INCOMPLETE，不许静默通过）；
   - `--write-baseline`：只允许**收缩**。当前集合若含基线之外的条目 → 拒绝写入并退出 2；否则写出去掉已消失条目的新基线。与 `scripts/check_bilingual_docs.py` 的 `write_baseline()` 保持同一套语义与措辞风格（先读那个文件的实现）；
   - 只用标准库；不引入第三方依赖；不改任何既有脚本。
2. 新增 `scripts/ci/test_check_markdown_link_integrity.py`（`unittest`，纯函数级，不跑 git、不联网），至少覆盖：
   - 围栏代码块里的链接不被抽取；
   - 行内代码 span 里的链接不被抽取；
   - `http(s)` / `mailto:` / `#anchor` / `<template>` 被跳过；
   - 相对路径按引用文件目录解析（同一目标在不同目录下结论不同）；
   - 逃出仓库根的 `../..` 目标被判悬空；
   - 基线之外的悬空被报错、基线内且仍悬空的通过、基线内但已消失的被报错；
   - 基线为空/缺失时返回 INCOMPLETE。
3. 新增 `scripts/ci/baselines/dangling-markdown-refs.txt`（`|CREATE`，内容就是上面那 21 行，**逐字**，LF 结尾）。
4. 新增 `.github/workflows/markdown-link-integrity.yml`：
   - 触发：`pull_request`、`merge_group`、`push` 到 `main`；
   - job 名 `markdown-link-integrity`，step 名（即 required context 名）`Markdown link integrity (ratchet)`；
   - 步骤：`python scripts/ci/test_check_markdown_link_integrity.py` 然后 `python scripts/ci/check_markdown_link_integrity.py --tree "$GITHUB_SHA"`；
   - 权限、`actions/checkout` 版本、Python 版本、`fetch-depth` 与仓库既有 workflow 保持一致（先读 `.github/workflows/gates.yml` 的 `bilingual` job 照抄结构）。
5. 不要动 `NORMATIVE_ROOTS`、不要动既有基线、不要新增环境变量开关。

# 输出契约

```
===FILE: <仓库根相对路径>|CREATE===
---NEW---
<完整文件内容>
===END===
```

规则：`OLD` 只在 `|REPLACE===` 时出现，且必须逐字可匹配。不要输出计划，不要声称跑过测试。若你认为某条规则会误伤，先给一句反驳再给块。
