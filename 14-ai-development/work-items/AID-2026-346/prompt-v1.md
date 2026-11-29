---
document_metadata:
  domain: ai-development
  role: reference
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
        - "14-ai-development/work-items/AID-2026-346/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Snapshot bytes are pinned in the adjacent manifest; provenance is recorded as NOT_VERIFIED."
    usage_status: Active
    modification_status: Active-Modified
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
    canonical_scope: "Task input for AID-2026-346: implement the p75 Session identity preflight ruling."
    canonical_scope_id: "ai-development/aid-2026-346-prompt-snapshot"
    canonical_scope_keywords:
      - "AID-2026-346"
      - "session identity preflight"
      - "prompt snapshot"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# 任务：实现 p75 裁决（Session identity preflight）

## 仓库事实（origin/main = 0194920a0b5e9c297d5baf92b236741386260404，2026-11-28 fetch）

`scripts/ci/check_session_identity.py`（634 行）现状：
- L50-57 `UUID_RE` / `CONV_RE`；L91-96 `is_parseable_session(value)`
- L59-63 `SENTINELS = {NOT_RECORDED, NOT_AVAILABLE, NOT_EXPOSED_BY_PLATFORM}`
- L64 `VALID_STATUSES = {RECORDED, NOT_RECORDED}`
- L76-88 `@dataclass Violation(code, path, entry_index, detail)`，`.identity` = `f"{code} {path}#{entry_index}"`
- L114-207 `_entry_violations(manifest_path, entry_index, entry) -> list[Violation]`（纯函数、无 IO、不做 Git）
- L210-260 `scan_tree(root) -> (violations, no_evidence_section)`
- L379-420 `_extract_work_items_archive(root, ref) -> Path`（git archive 只解 work-items 子树）
- L553-630 `main()`：`--baseline` / `--write-baseline` / `--bootstrap-baseline` / `--base-ref` / `--root`

`.github/workflows/session-identity-ratchet.yml`（51 行）：单 job `session-identity-ratchet`；on = pull_request(opened/synchronize/reopened/ready_for_review) + push main；`permissions: contents: read`；concurrency 用 `github.event.pull_request.head.sha || github.sha`；steps = checkout fetch-depth 0 → setup-python 3.12 → pip PyYAML==6.0.2 → `unittest discover -s scripts/ci -p 'test_check_session_identity.py' -v` → `check_session_identity.py --baseline ...`。

`scripts/ci/test_check_session_identity.py`（27 tests 全绿）：helpers `write_manifest(name, content)` / `write_session(name, value, status="RECORDED")` / `write_baseline(entries=())` / `run_checker(*args)`（自动带 `--root`、`--baseline`）/ `git(*args)` / `commit_base_tree()`（git init + commit work-items，返回 base SHA）。

## 实测（已在 origin/main worktree 跑过）
- 单测：`Ran 27 tests in 7.584s / OK`
- `python scripts/ci/check_session_identity.py --baseline scripts/ci/baselines/session-identity.txt` → `SESSION IDENTITY: 89 violations, 89 baselined, 0 new` + `SESSION IDENTITY INVENTORY: no_evidence_section=39`
- baseline 文件实际 **89 条**：SESSION_UNPARSEABLE 63 / SESSION_SENTINEL_MISMATCH 13 / SESSION_STATUS_INVALID 2 / SESSION_RECORDED_SENTINEL 11
- ⚠️ p75 写的 91 已过期：#1550（当前 main tip）已把 AID-2026-297 改为 `NOT_RECORDED` 并缩减基线，91→89。**请裁定验收断言改为 `89 baselined, 0 new`，并确认 baseline 仍只允许缩减。**
- 历史旧哨兵审计（p75 第 4 节命令）：`NOT_AVAILABLE` 1 条 = AID-2026-100#1（status 也是 NOT_AVAILABLE → STATUS_INVALID）；`NOT_EXPOSED_BY_PLATFORM` 2 条 = AID-2026-260#1、AID-2026-284#1（status 均 RECORDED → RECORDED_SENTINEL）。合计 3 条，全部已在 baseline 内。

## 已定裁决（p75，逐字执行，不要再改）
1. 新增 required `Session identity preflight`；ratchet 保持非 required；不把 ratchet 升为第 17 条。
2. 前置检查只判 PR **新增或修改** 的 identity 记录；89 条历史债务不得阻断无关 PR。
3. 必须复用 ratchet 同一套解析 + 状态规则，**禁止第二份正则**。
4. 正则逐字：`^(?:[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[48][0-9a-fA-F]{3}-[89abAB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}|conv_[0-9a-fA-F]{32,})$`，IGNORECASE。
5. 哨兵最终只留 `NOT_RECORDED`；但**必须先迁完历史 NOT_AVAILABLE / NOT_EXPOSED_BY_PLATFORM 再收紧**（阶段 2）。
6. 文件分工：`scripts/ci/check_session_identity.py` = 唯一规则来源；workflow = `.github/workflows/session-identity-ratchet.yml`；baseline = `scripts/ci/baselines/session-identity.txt` 只允许缩减。

## 阶段 1（本 PR）范围
只做：preflight 判定逻辑 + workflow job + 测试。**不改 `SENTINELS`、不改 baseline、不动历史记录**（3 条旧哨兵留阶段 2）。

## 请交付（逐字正文，不要伪代码、不要"建议"）

### A. 判定逻辑完整实现正文
在 `check_session_identity.py` 新增（函数名/签名你定），硬要求：
- 复用 `is_parseable_session`、`SENTINELS`、`VALID_STATUSES`、`_entry_violations`；不得复制正则。
- 输入 base ref + head 工作树，输出**仅针对「新增或修改」的 session_evidence 条目**的违规。
- 必须给「新增或修改」的确定性判定方式。我倾向：base 侧复用 `_extract_work_items_archive`，按 (work_item 目录名, entry_index) 对齐，比较 `implementing_ai_session` + `session_reference_status` 原始值；新增目录 / 新增条目 / 值变更 → 纳入判定。请确认或改。
- 必须包含「编造 UUID 但 evidence 无对应记录」的判定。请明确 evidence 的唯一解析来源与算法（候选：PR body 的 `Session evidence reference(s)` 字段 / 仓库内其它已 recorded 记录 / 工作项目录内 evidence 文件），并给确定性实现。若认为该负例在 preflight 内不可确定性实现，逐字说明替代判据与对应负例断言。
- CLI 参数、退出码（0 PASS / 1 FAIL / 2 无法判定）、stdout 逐行格式全部给全；说明 `main()` argparse 如何扩展（新 flag 还是子命令）。

### B. preflight job 完整 YAML 正文
写在 `session-identity-ratchet.yml` 内的新 job：`name` 逐字 `Session identity preflight`；fetch-depth、python 版本、PyYAML 版本、base ref 取法（`github.event.pull_request.base.sha` vs merge-base）、命令、timeout、permissions 全部写明。同时说明 ratchet job 是否需要改（尽量不改）。

### C. 测试用例清单 + 逐字测试正文
必须覆盖：
- 负例 5 类（新增记录）：人类可读标签 / 含空格 / `NOT_AVAILABLE` / `NOT_EXPOSED_BY_PLATFORM` / 编造 UUID 但 evidence 无对应记录。
- 正例 4 类：UUID v4 / UUID v8 / `conv_` 前缀 / `NOT_RECORDED`。
- 另加：当前 main 89 条历史债务必须 PASS（历史不阻断）；修改既有条目值 → 纳入判定；baseline 不被扩充。
测试复用现有 helpers（`write_session` / `write_baseline` / `run_checker` / `git` / `commit_base_tree`），给可直接落盘的全文（append 到 `test_check_session_identity.py`，或新文件并说明文件名与 discover 是否命中）。

### D. 阶段 2 分批迁移计划
按 AID 分批把 3 条旧哨兵（AID-2026-100 / AID-2026-260 / AID-2026-284）迁到真实 ID 或 `NOT_RECORDED`，再收紧 `SENTINELS`。每批给：改动文件、改后值、baseline 缩减条数、验收命令与期望输出（含 `SESSION IDENTITY:` 行）。

## 输出格式
四个 fenced code block（A/B/C/D），块外只写必要裁定句。最后一行：`下一步唯一动作 + 验收命令`。
