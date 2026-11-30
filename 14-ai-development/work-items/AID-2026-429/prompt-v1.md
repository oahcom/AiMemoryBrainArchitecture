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
      last_verification_note: "Records the supplied Issue #1655 reproduction and proposed implementation contract; local execution results remain pending."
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
    canonical_scope: "Implementation prompt and acceptance contract for AID-2026-429."
    canonical_scope_id: "ai-development/aid-2026-415/prompt-path-fail-closed"
    canonical_scope_keywords:
      - "manifest"
      - "blob-pin"
      - "fail-closed"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# AID-2026-429 — Implementation Prompt

## English

### Objective

Fix Issue #1655 in `oahcom/AiMemoryBrainArchitecture`.

The checker `scripts/ci/check_manifest_blob_pins.py` currently fails open when a `session_evidence` record declares a non-empty `executed_prompt_snapshot_file` but has neither `executed_prompt_sha256` nor `executed_prompt_bytes`.

A declared snapshot path is an independent existence claim. Validate it against the audited commit even when optional pin metadata is absent.

### Required behavior

1. A non-empty declared snapshot path must resolve to a Git blob in the audited commit.
2. A missing path without digest/byte metadata must fail with exit code 1.
3. The finding must increment the existing `path_missing` counter.
4. The exact diagnostic format is:

   `PATH_MISSING prompt_snapshot path=<path> field=session_evidence[<index>].executed_prompt_snapshot_file`

5. An existing path-only declaration must pass.
6. Do not create a synthetic digest pin or inflate the `pins` and `ok` counters.
7. Preserve the exact absent-prompt sentinel: non-empty path, 64 zeroes as the SHA-256 value, and integer zero bytes.
8. Do not exempt the no-digest/no-bytes shape.
9. Add the `prompt_snapshot` kind to the filter's blob missing kinds.
10. Preserve unresolved-ledger classification and all existing exit-code meanings.

### Required historical correction

Remove the dangling snapshot path declaration from AID-2026-261. Keep its `NOT_VERIFIED` and `NOT_RECORDED` evidence states. Do not claim that the prompt was recovered.

Correct the manifest blob-pin baseline comments to distinguish historical retired sentinel facts from active declarations. Do not add baseline entries.

### Tests

Add isolated temporary-Git-repository tests proving:

- A missing path-only declaration fails closed.
- An existing path-only declaration passes.
- The existing exact sentinel exemption remains valid.
- The new diagnostic is classified into blob scope.

Do not write tests whose assertions depend on the live full-repository scan or shared Git object-store concurrency.

### Constraints

- Base commit: `9d60851cdb3edb0dbff8ec9c92a6c1792223d0f5`.
- Use Windows PowerShell-compatible commands.
- Do not use WSL, bash, or Linux paths.
- Do not modify Issue #1655.
- Do not modify workflow files or branch protection.
- Do not add baseline entries.
- Do not rewrite historical ledger transition records.
- Do not merge the pull request.
- Do not claim tests have passed before execution.

## 中文

### 目标

修复 `oahcom/AiMemoryBrainArchitecture` 的 Issue #1655。

当前 `scripts/ci/check_manifest_blob_pins.py` 存在 fail-open：当 `session_evidence` 声明了非空的 `executed_prompt_snapshot_file`，但没有 `executed_prompt_sha256` 和 `executed_prompt_bytes` 时，校验器不检查该路径是否存在。

路径声明本身就是独立的存在性主张。即使没有可选摘要元数据，也必须针对被审计 commit 验证。

### 必须实现的行为

1. 非空快照路径必须解析为被审计 commit 中的 Git blob。
2. 没有摘要/字节数元数据且路径缺失时，返回退出码 1。
3. 计入现有 `path_missing`。
4. 使用规定的 `PATH_MISSING prompt_snapshot` 诊断格式。
5. 正常存在的纯路径声明必须通过。
6. 不制造合成摘要 pin，不虚增 `pins` 和 `ok`。
7. 保留严格的全零摘要、整数零字节 absent-prompt sentinel。
8. 不豁免无摘要、无字节数字段的路径声明。
9. 让过滤器将 `prompt_snapshot` 归入 blob scope。
10. 保留 unresolved-ledger 分类和现有退出码语义。

### 历史记录修正

从 AID-2026-261 删除已经不存在的快照路径声明，保留 `NOT_VERIFIED` 和 `NOT_RECORDED`。不得声称原始 prompt 已恢复。

修正 baseline 中已经过时的 sentinel 说明，不得增加 baseline 条目。

### 测试

在临时 Git 仓库中证明缺失路径失败关闭、正常路径通过、旧 sentinel 豁免不变、新诊断进入 blob scope。

不得依赖实时全仓扫描或共享 Git 对象库并发行为编写断言。

### 约束

使用 Windows PowerShell 兼容命令；不使用 WSL、bash 或 Linux 路径；不修改 Issue #1655、workflow、branch protection；不增加 baseline；不改写历史 ledger transition；不合并 PR；不提前宣称测试通过。
