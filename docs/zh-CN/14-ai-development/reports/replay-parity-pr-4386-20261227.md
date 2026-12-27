---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/replay-parity-pr-4386-20261227.md"
    en: "docs/en/14-ai-development/reports/replay-parity-pr-4386-20261227.md"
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
        - "14-ai-development/reports/replay-parity-pr-4386-20261227.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-27"
      last_verification_note: "PR #4386 的 GOV-DOC-001 失败根因记录：main 缺少 declaration_applicable() push 守卫；修复见 main PR #4924。"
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
    canonical_scope: "PR #4386 相对 origin/main 的 GOV-DOC-001 根因与重放对齐记录。"
    canonical_scope_id: "ai-development/replay-parity-pr-4386-20261227"
    canonical_scope_keywords:
      - "replay-parity"
      - "pr-pr"
      - "release-2026-12-27"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# GOV-DOC-001 根因修复记录 — PR #4386（2026-12-27）

- **源提交**：PR `#4386`（`6c8107309877159554d9603da61aa033482e3441`，父提交 `94951218fc3e4d5bd213f6e1a1fcdf35ff823921`）
- **目标 Main 基线**：`origin/main`（`c44baccb30642f1b17e3bf8bd81142e51f2e2375`）
- **发布基线**：`release/2026-12-27`（`23f8733e924451ce7f54b2dfbc985272b63ca115`）

## 实测事实

- `git merge-tree --write-tree --merge-base=6c8107309877159554d9603da61aa033482e3441^ origin/main 6c8107309877159554d9603da61aa033482e3441` 退出码 `0`，结果树 `36803dc6eda9b4ab488638a79d3421a4937f2715`；该提交本身可干净重放。
- staging chunk 的 GOV-DOC-001 失败（run `52116807070`，job `161152206414`）来自 `test_root_departures_push_skips_while_pull_request_rejects_d7_d8`：main 的 `scripts/check_bilingual_docs.py::check_normative_root_departures` 只有 `if exception: return []`，未调用 `declaration_applicable()`，导致 push 事件仍上报 departures 而非 `[]`。
- release 侧 `scripts/bilingual_pairing.py` 已有 `if exception or not declaration_applicable(): return []`；main 单体脚本缺少该守卫。
- 根因修复：main PR `https://github.com/oahcom/AiMemoryBrainArchitecture/pull/4924` 为 main 的 `check_normative_root_departures` 补充 `declaration_applicable()` 守卫。在 main 上叠加 #4386 测试文件验证：`push`、`pull_request`、未设置 `GITHUB_EVENT_NAME` 三种情况均 40 项测试通过；main 自有套件 68 项测试通过。
