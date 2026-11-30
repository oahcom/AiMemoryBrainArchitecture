---
document_metadata:
  steward: "user-authorized operator (delegated by account owner)"
  domain: ai-development
  role: work-record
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
        - "14-ai-development/work-items/AID-2026-429/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "Records the supplied reproduction, historical facts, and intended corrective design; patch execution and CI outcomes are not yet independently verified."
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: "Evidence and decision record for the Issue #1655 prompt snapshot path validation defect."
    canonical_scope_id: "ai-development/aid-2026-429/prompt-path-evidence"
    canonical_scope_keywords:
      - "manifest"
      - "blob-pin"
      - "fail-closed"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# AID-2026-429 Evidence

## 1. Reproduction

Issue #1655 reports that a declared `session_evidence[*].executed_prompt_snapshot_file` is omitted from path verification when neither `executed_prompt_sha256` nor `executed_prompt_bytes` is present.

The supplied local reproduction establishes:

- The AID-2026-261 manifest declares `14-ai-development/work-items/AID-2026-261/prompt-v1.md`.
- The record has neither digest nor byte-count metadata.
- The path does not exist in the audited HEAD tree.
- The same path is absent from the working directory.
- The supplied HEAD scan contains exactly one record with this no-digest/no-bytes shape.
- The checker reports `path_missing=0` and exits 0 before correction.

## 2. Historical context

The original AID-2026-261 record previously contained an all-zero SHA-256 sentinel and a zero-byte sentinel.

AID-2026-302 formally retired those fields. The current manifest retains the historical evidence states `NOT_VERIFIED` and `NOT_RECORDED`, but the snapshot path was left behind.

The retired sentinel is not evidence that prompt bytes were restored. The no-digest/no-bytes shape is not an alternative sentinel.

## 3. Decision

A non-empty snapshot path is an independent existence claim.

The checker must validate the path against the audited commit even when no digest or byte-count pin is usable.

A missing path-only declaration:

- Produces `PATH_MISSING prompt_snapshot`.
- Increments the existing `path_missing` counter.
- Returns exit code 1.
- Does not increment the digest/byte `pins` or `ok` counters.

The exact historical absent-prompt sentinel remains exempt. No broader exemption is authorized.

## 4. Baseline compatibility

The AID-2026-261 dangling declaration is removed in the same change set.

The baseline comments are corrected to describe the two sentinel fields as historical, retired declarations. No baseline entry is added, no measurement anchor is changed, and no workflow is modified.

The expected corrected candidate therefore does not introduce a new baseline diagnostic.

## 5. Local verification evidence

The coordinator reports the following results for the merged local candidate:

1. `scripts/ci/test_check_manifest_blob_pins.py`: 78 tests passed.
2. Manifest blob-pin gate: exit code 0.
3. Repository hygiene: 225 directories, 225 linked, zero violations.
4. Prompt-to-commit trace main summary: exit code 0.
5. Prompt-to-commit trace PR summary: exit code 0.
6. Prompt-to-commit trace ratchet: no violations.
7. Historical ratchet: exit code 0.

These are coordinator-reported local results. They are not represented as independently reproduced results.

GitHub CI remains pending. Independent exact-Head review, natural-person Owner acceptance, and PR merge remain unrecorded.

## 6. Non-claims

This record does not claim:

- Recovery of the original AID-2026-261 prompt bytes.
- Verification of the retired zero digest or zero-byte value.
- Resolution of unrelated ledger transition findings.
- A successful CI run before the implementation is executed.
- A merged PR or active main-branch enforcement before merge.

---

# 中文证据记录

## 1. 复现

Issue #1655 报告：当 `session_evidence[*].executed_prompt_snapshot_file` 有值，但 `executed_prompt_sha256` 和 `executed_prompt_bytes` 均不存在时，校验器会跳过路径验证。

已提供的本机事实证明：

- AID-2026-261 manifest 声明了一个快照路径。
- 该记录没有摘要或字节数。
- 路径在审计 HEAD 和工作目录中均不存在。
- 所提供的全仓扫描中，该形状恰好出现一次。
- 修复前 checker 返回 `path_missing=0` 和退出码 0。

## 2. 历史背景

AID-2026-261 原先存在全零 SHA-256 和零字节 sentinel。

AID-2026-302 已正式退役这两个字段。当前 manifest 仍保留 `NOT_VERIFIED` 和 `NOT_RECORDED`，但遗漏了孤立的快照路径声明。

退役 sentinel 不代表 prompt 字节已恢复；无摘要、无字节数的形状也不能成为替代豁免。

## 3. 裁决

非空快照路径本身就是独立存在性主张。

即使没有可用摘要或字节数，也必须检查被审计 commit 中是否存在对应 Git blob。

缺失时使用 `PATH_MISSING prompt_snapshot`，计入现有 `path_missing`，退出码为 1；不虚增 `pins` 和 `ok`。

只保留精确的历史 absent-prompt sentinel 豁免。

## 4. 棘轮兼容性

同一 PR 删除 AID-2026-261 的孤立路径，并修正 baseline 历史说明。

不增加 baseline 条目，不改变测量 anchor，不修改 workflow。

## 5. 验收证据

必须通过临时仓库测试证明缺失路径失败、正常路径通过、sentinel 豁免保持不变、非 sentinel 缺失路径仍失败，以及新诊断归入 blob scope。

## 6. 不作出的声明

本文件不声称恢复了 AID-2026-261 原始 prompt，不声称已验证退役 sentinel，不声称无关 ledger 问题已解决，也不声称 PR 已合并或 main 已启用新实现。
