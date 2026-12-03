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
        - "14-ai-development/work-items/AID-2026-016/prompt-v3.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "This file is the prompt snapshot recorded for the third AID-2026-016 segment. Its SHA-256 digest and byte count are measured over the final file, including this document_metadata frontmatter. The earlier implementation-dispatch delivery in the same session was sent from an ephemeral file whose exact bytes were not retained, so prompt provenance remains NOT_VERIFIED."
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
    canonical_scope: "Informative snapshot of the delivery prompt recorded for the third AID-2026-016 segment (memory-context content-hash integrity and rendered-byte budget selection)."
    canonical_scope_id: "ai-development/aid-2026-016-prompt-v3"
    canonical_scope_keywords:
      - "implementation-prompt"
      - "prompt-provenance"
      - "memory-context"
      - "content-hash-integrity"
      - "rendered-byte-budget"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    en: null
    zh-CN: null
---

你在继续同一工作项（AID-2026-016 第三段，memory-context 两条缺陷补丁已应用）。现在只缺**仓库门禁能过的最终文案**。不要重写代码，不要再分析缺陷。只输出下面 3 个 SECTION，块外不要任何文字。

硬性事实（照抄，勿改）：
- 目标 PR 的 base 是 `main`。
- 本次会话模型 ChatGPT，账号 acct5，会话 id `6b0ea4d5-ddbc-83ec-88f8-f95be3386856`。
- 实际改动路径恰为 5 个：
  - `crates/memory-context/src/lib.rs`
  - `crates/memory-context/tests/context_build_hash_and_byte_budget.rs`
  - `14-ai-development/work-items/AID-2026-016/manifest.yaml`
  - `14-ai-development/work-items/AID-2026-016/session-evidence-3.md`
  - `14-ai-development/work-items/AID-2026-016/prompt-v3.md`
- 执行方会用真实测量值替换 `{{...}}` 占位（head sha、测试计数、clippy 行、prompt 的 sha256/bytes）。

=== SECTION: pr_body ===

输出完整 PR 正文，必须满足下列机器门禁，逐字包含这四行（值固定，不要加粗、不要放进表格）：

```
- Work Item ID: AID-2026-016
- Related issue(s): NONE
- AI-assisted work: YES
- Session evidence reference(s): 14-ai-development/work-items/AID-2026-016/session-evidence-3.md
```

约束：
- `Related issue(s)` 只能出现这唯一一处字段，值恰为 `NONE`；正文其他任何位置都不要再写 `NONE`、`None`、`None.`。
- 必须保留 per-Issue 映射表表头与分隔行，且**不要数据行**：
```
| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |
```
- 必须有 `## Summary`、`## Changes`、`## Documented assertions vs implementation`、`## Verification`、末尾 `Disposition: MERGE`。
- `## Verification` 正文只放一行 `{{VERIFICATION_BLOCK}}`（执行方替换为真实命令输出）。
- `## Changes` 下 `Changed paths` 恰好列出上面 5 个路径（用反引号包裹可以；这些路径在 head 都真实存在）。
- 偏差表沿用你上一轮的 D1/D2/D3 三态判定（D1 CONFIRMED_DRIFT、D2 CONFIRMED_DRIFT、D3 UNVERIFIABLE），但引用规则必须改成：
  - 文档引用只用这些 `path:line`：`06-memory-context/context-architecture.md:26`、`06-memory-context/context-budget-and-sufficiency.md:75`、`:79`、`:120`、`docs/en/06-memory-context/memory-context-guide.md:24`。
  - 代码引用**只用裸路径** `crates/memory-context/src/lib.rs` 与符号名（`build_context`、`validate_snapshot`、`select_within_budget`），**不要写代码行号**。
  - 不要写 `§` 段引用；任何 `path:line` 后面不要紧跟反引号引用。
  - 不要写任何不存在的路径 token（例如不要写 `selector.rs`）。
- 说明两条修复各自的**可证伪负向测试名**：
  - `build_context_replaces_forged_hash_with_rendered_content_hash`
  - `validate_snapshot_rejects_a_forged_hash_after_materialization`
  - `byte_budget_overflow_selects_a_smaller_complete_candidate`
- 说明预算裁决理由：条目数与 rendered bytes 任一超限都走同一个确定性选择器；无任何完整候选可装入时返回 `ByteBudgetExceeded { actual: 最小候选完整字节数, limit }`；空选择若由零边际覆盖导致，不算字节错误。

=== SECTION: manifest_entry ===

输出要追加到 `14-ai-development/work-items/AID-2026-016/manifest.yaml` 的 `session_evidence:` 列表末尾的**一个列表项**，YAML，2 空格缩进，字段恰为：
`role`、`issue_refs`（空列表，因为本 PR 的 Related issue(s) 是 NONE，属于 PR-only entry）、`implementing_ai_session`、`executed_prompt_snapshot_file`、`executed_prompt_sha256`、`executed_prompt_bytes`、`executed_prompt_provenance`、`session_reference_status`、`session_evidence_ref`。
取值：
- `implementing_ai_session: "ChatGPT-{{SESSION_ID}}-acct5"`
- `executed_prompt_snapshot_file: "14-ai-development/work-items/AID-2026-016/prompt-v3.md"`
- `executed_prompt_sha256: "{{PROMPT_SHA256}}"`
- `executed_prompt_bytes: {{PROMPT_BYTES}}`
- `executed_prompt_provenance: NOT_VERIFIED`
- `session_reference_status: RECORDED`
- `session_evidence_ref: "14-ai-development/work-items/AID-2026-016/session-evidence-3.md"`
`role` 用一句英文说明这是本工作项第三段实现会话。`issue_refs: []`。

=== SECTION: session_evidence ===

输出 `14-ai-development/work-items/AID-2026-016/session-evidence-3.md` 的**最终全文**（含 YAML frontmatter），保留并只保留这三个二级标题（逐字）：
```
## Session role / use case
## Actual AI input
## AI-visible output
```
- 三个段落都必须非空，且不能以 `Summary:` 开头。
- `Actual AI input` 必须写明执行提示词快照 `14-ai-development/work-items/AID-2026-016/prompt-v3.md`，SHA-256 `{{PROMPT_SHA256}}`，`{{PROMPT_BYTES}}` 字节，并简述任务（两条缺陷）。
- `AI-visible output` 必须列出实际产物（lib.rs 补丁、`crates/memory-context/tests/context_build_hash_and_byte_budget.rs`、PR 正文），并给占位：`{{HEAD_SHA}}`、`{{TEST_COMMAND}}`、`{{TEST_COUNT_LINE}}`、`{{CLIPPY_LINE}}`。
- frontmatter 参考既有 `session-evidence.md` 的 `document_metadata` 结构，`canonical_status: Non-Canonical`、`normative_status: Informative`、`bilingual_counterpart: {en: null, zh-CN: null}`、`steward: "user-authorized operator (delegated by account owner)"`。

只输出 4 个 SECTION（pr_body、manifest_entry、session_evidence、fix_delta_test）。

=== SECTION: fix_delta_test ===

补丁应用后，`cargo test -p memory-context --lib` 出现一个失败（真实输出）：

```
---- pr433_tests::delta_rejects_mismatched_identity_and_non_monotonic_versions stdout ----
thread 'pr433_tests::delta_rejects_mismatched_identity_and_non_monotonic_versions' panicked at crates\memory-context\src\lib.rs:4583:9:
assertion `left == right` failed
  left: Err(ContentHashMismatch { entry_id: OpaqueId("a"), declared: "sha256:6db7d803e74f1ffa7d8f5adc0bf95b3e15bf4c8373fffadf546227cc6c6742cb", actual: "sha256:d67e2e944994496c8d8ec76eed0cf9f09679448d584b532bebf941852a37f5ed" })
 right: Err(VersionDidNotAdvance(10))
```

该测试当前原文（位于 `crates/memory-context/src/lib.rs` 的 `#[cfg(test)] mod pr433_tests` 内）：

```rust
    #[test]
    fn delta_rejects_mismatched_identity_and_non_monotonic_versions() {
        let old = build_context(
            identity(),
            10,
            budget(),
            vec![candidate("a", ContextTier::P0, 1, "before")],
        )
        .unwrap();
        let mut other = old.clone();
        other.identity.context_id = id("other-context");
        other.context_version = 11;
        assert_eq!(
            delta(&old, &other),
            Err(ContextError::ContextIdentityMismatch)
        );
        let mut regressed = old.clone();
        regressed.context_version = 9;
        assert_eq!(
            delta(&old, &regressed),
            Err(ContextError::ContextVersionRegression { from: 10, to: 9 })
        );
        let mut reused = old.clone();
        reused.entries[0].rendered_content = "changed".into();
        reused.entries[0].rendered_bytes = 7;
        reused.rendered_bytes = 7;
        assert_eq!(
            delta(&old, &reused),
            Err(ContextError::VersionDidNotAdvance(10))
        );
    }
```

请给出**该测试函数的完整替换文本**，要求：
- 保留三个断言的原意（identity mismatch、version regression、version did not advance）。
- 第三个断言里被修改的 entry 必须同时更新 `content_hash = content_hash_for("changed")`，使 `validate_snapshot` 通过、`delta` 仍返回 `VersionDidNotAdvance(10)`。
- 不要改测试名，不要改其它测试。
- 只输出这个函数（不要 ``` 围栏）。

