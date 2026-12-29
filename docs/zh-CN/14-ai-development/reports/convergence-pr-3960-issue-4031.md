---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/convergence-pr-3960-issue-4031.md"
    en: "docs/en/14-ai-development/reports/convergence-pr-3960-issue-4031.md"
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
        - "14-ai-development/reports/convergence-pr-3960-issue-4031.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-29"
      last_verification_note: "Explicit-parent replay for PR #3960 onto main 1708328fe0: 12 conflicts (8/12 exact main/release parity), 2 dead refactored modules omitted, 0 merge-back conflicts; 87 targeted DSSE/redteam/hygiene tests passed."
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
    canonical_scope: "Conflict-resolved combine replay verification record for PR #3960 onto origin/main."
    canonical_scope_id: "ai-development/convergence-pr-3960-issue-4031-release-2026-12-29"
    canonical_scope_keywords:
      - "convergence-verification"
      - "pr-3960"
      - "issue-4031"
      - "release-2026-12-29"
      - "cherry-pick-conflict-after-main-hotfix"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 收敛核验记录：PR #3960（Issue #4031）

- **目标历史 PR**：`#3960`（`3b6ee2232eac6120c3d5ae6b43f4c18a6624576a`）——`feat(sec12-06): add APR-2026 v2 DSSE validator and 9-vector CVE redteam gate (Refs #4031)`
- **对应证明 PR**：`#4635`（已合并）
- **关联 Issue**：`#4031`
- **Track 分类**：`cherry_pick_conflict_after_main_hotfix`
- **核验基线**：`origin/main` @ `1708328fe0f65dd84aa6a0f6d6261d8f68dee3b8`；`origin/release/2026-12-29` @ `c0c375c4ee0044c0b4669a7a4a3726326333a10a`
- **源提交父提交**：`a320fe3c4cab768b4cf9a40d61991399b72eb11c`
- **直接 cherry-pick**：退出码 `1`；12 个冲突路径：`.github/workflows/pr-gate.yml`、`.github/workflows/repository-hygiene.yml`、`14-ai-development/work-items/AID-2027-1218/manifest.yaml`、`14-ai-development/work-items/AID-2027-1218/session-evidence.md`、`scripts/ci/aggregate_gov_doc_001_verdict.sh`、`scripts/ci/approval_dsse_crypto.py`、`scripts/ci/approval_dsse_selftest.py`、`scripts/ci/check_approval_dsse.py`、`scripts/ci/check_repository_hygiene.py`、`scripts/ci/hygiene_review_parser.py`、`scripts/ci/run_pr_gate_segments_456.sh`、`scripts/ci/test_check_approval_dsse_security.py`。
- **冲突路径比较**：main 与 release 在 `12` 个冲突路径中有 `8` 个 `(mode, blob)` 完全一致。`#3960` 引入的全部核心 APR-2026 v2 DSSE 校验器、信任根、红队单测及 `G1 APR-v2 DSSE Anti-Tamper Gate` 均已由 `#4322`、`#4563/#4568`、`#4701`、`#4722`、`#4858` 在 `origin/main` 上完全超集覆盖。全部 12 个冲突路径均保留当前 `origin/main` 版本（不回退任何 main 安全护栏及 `aggregate_gov_doc_001_verdict.sh` 删除），且不复活已在双分支重构删除的两个废弃模块（`scripts/ci/hygiene_review_contract.py`、`scripts/ci/hygiene_work_items.py`）。
- **main 侧合并净差异**：合成提交 `218451e75bf396dbf7a5d53be34cea996c8ec523`，树 `aa5376118c82f388e29e00045b55b635bd9480c6`；仅 1 个文件新增 `1` 行、删除 `0` 行（`.github/workflows/ci-docs-protocol-hygiene.yml` 接入 `test_check_repository_hygiene_trusted_roots.py`，该行已在 `origin/release/2026-12-29` 存在）。
- **增量回合合并**：对 `origin/release/2026-12-29` 冲突数为 `0`；回合树：`d2e164f3249b32421f2f2c940c82660a3d20ca2c`。
- **定向测试**：`scripts/ci/check_approval_dsse.py --self-test` 通过 8/8；`test_check_approval_dsse.py` + `test_check_approval_dsse_security.py` + `test_bmcp_transport_security_controls.py` 通过 71/71；`scripts/test_check_repository_hygiene_trusted_roots.py` 通过 8/8（共 87 项全部通过）。
- **承载 PR 范围**：本协调 PR 仅新增本三语核验记录。上述 main 侧合成净差异是回放证据，不是承载 PR 分支中的生产代码修改。
